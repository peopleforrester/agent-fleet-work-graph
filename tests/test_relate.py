# ABOUTME: Tests for the twin in Relate: queries/load.cypher builds the graph twin/model.py describes,
# ABOUTME: and each committed question answers exactly on a small snapshot and runs on the committed one.
from conftest import ask, open_twin, statements

from twin.model import COLUMNS, build_graph

SMALL = {
    "generated_at": "2026-12-14T16:03:26Z",
    "network": {
        "lines": [
            {"platform": "A", "stations": ["north", "south"]},
            {"platform": "B", "stations": ["south", "east"]},
        ]
    },
    "history": {
        "columns": COLUMNS,
        "destinations": [
            {"name": "north", "station": "north"},
            {"name": "south-repo", "station": "south"},
            {"name": "east", "station": "east"},
        ],
        "platforms": ["A", "B"],
        "statuses": ["departed", "cancelled", "missed"],
        "kinds": ["dispatched", "security"],
        "reasons": ["merged", "blocked", "usage-limit", "question"],
        "rows": [
            [101, 1000, 1600, 0, 0, 0, 0, 0, 1],
            [102, 1000, 1100, 0, 0, 1, 0, 1, 1],
            [103, 1000, 1400, 0, 0, 1, 1, 2, 2],
            [104, 2000, 2300, 1, 0, 0, 0, 0, 1],
            [105, 2000, 2050, 1, 1, 1, 0, 1, 1],
            [106, 3000, 3100, 2, 1, 2, 0, 3, 1],
            [107, 3000, 3200, 2, 1, 1, 0, 1, 1],
        ],
    },
}

KEY = "coalesce(toString({n}.id), {n}.name, {n}.status)"
RELS = (
    f"MATCH (a)-[x]->(b) RETURN type(x) AS type, labels(a)[0] AS a_label, {KEY.format(n='a')} AS a,"
    f" labels(b)[0] AS b_label, {KEY.format(n='b')} AS b"
)


def rels_in(conn):
    return {(r["type"], r["a_label"], r["a"], r["b_label"], r["b"]) for r in conn.execute(RELS)}


def rels_of_model(snapshot):
    graph = build_graph(snapshot["history"], snapshot["network"])
    return {(r.type, r.start.label, r.start.key, r.end.label, r.end.key) for r in graph.rels}


def test_statements_splits_the_loader_into_network_and_runs():
    network, runs = statements("UNWIND $lines AS l\nRETURN l;\n\nUNWIND $rows AS r\nRETURN r;\n")
    assert network == "UNWIND $lines AS l\nRETURN l"
    assert runs == "UNWIND $rows AS r\nRETURN r"


def test_the_loader_builds_the_graph_the_model_describes():
    conn = open_twin(SMALL)
    assert rels_in(conn) == rels_of_model(SMALL)
    run = conn.execute("MATCH (r:Run {id: 103}) RETURN r").single()["r"]
    assert dict(run.items()) == {
        "id": 103, "start": 1000, "end": 1400, "destination": "north", "attempt": 2
    }


def test_the_loader_builds_the_committed_snapshot_as_the_model_does(committed, committed_twin):
    assert rels_in(committed_twin) == rels_of_model(committed)


def test_stranded_districts_are_the_ones_no_other_line_serves():
    conn = open_twin(SMALL)
    assert ask(conn, "stranded-districts", line="A") == [
        {"district": "north", "runs": 3, "runs_on_line": 3}
    ]
    assert ask(conn, "stranded-districts", line="B") == [
        {"district": "east", "runs": 2, "runs_on_line": 2}
    ]


def test_stalls_groups_every_run_that_did_not_depart_by_district_reason_and_kind():
    rows = ask(open_twin(SMALL), "stalls")
    assert [(r["district"], r["reason"], r["kind"], r["runs"]) for r in rows] == [
        ("east", "blocked", "dispatched", 1),
        ("east", "question", "dispatched", 1),
        ("north", "blocked", "dispatched", 1),
        ("north", "usage-limit", "security", 1),
        ("south", "blocked", "dispatched", 1),
    ]


def test_fail_alike_ranks_district_pairs_by_shared_stop_reasons():
    conn = open_twin(SMALL)
    rows = ask(conn, "fail-alike", min_runs=1)
    assert [(r["district"], r["other"], r["shared_reasons"], r["overlap"]) for r in rows] == [
        ("east", "south", 1, 0.5),
        ("north", "south", 1, 0.5),
        ("east", "north", 1, 0.333),
    ]
    assert [(r["district"], r["other"]) for r in ask(conn, "fail-alike", min_runs=2)] == [
        ("east", "north")
    ]


def test_district_to_merged_traces_a_districts_runs_by_destination_outcome_and_reason():
    rows = ask(open_twin(SMALL), "district-to-merged", district="south")
    assert rows == [
        {"destination": "south-repo", "outcome": "cancelled", "reason": "blocked", "runs": 1,
         "most_attempts": 1, "median_seconds": 50},
        {"destination": "south-repo", "outcome": "departed", "reason": "merged", "runs": 1,
         "most_attempts": 1, "median_seconds": 300},
    ]


def test_every_question_answers_on_the_committed_snapshot(committed_twin):
    answers = {
        "stranded-districts": ask(committed_twin, "stranded-districts", line="PPRO"),
        "stalls": ask(committed_twin, "stalls"),
        "fail-alike": ask(committed_twin, "fail-alike", min_runs=20),
        "district-to-merged": ask(committed_twin, "district-to-merged", district="talks"),
    }
    assert {name: bool(rows) for name, rows in answers.items()} == dict.fromkeys(answers, True)
    merged = sum(r["runs"] for r in answers["district-to-merged"] if r["reason"] == "merged")
    assert merged > 0
