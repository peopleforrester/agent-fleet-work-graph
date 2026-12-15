# ABOUTME: Unit tests for the twin's model: decoding Agent City's compact history and network
# ABOUTME: into the Line, District, Run, Outcome, Reason and Kind graph that Relate loads.
import json

import pytest

from twin.model import Node, Rel, Run, build_graph, decode_history, load_board

COLUMNS = ["train", "start", "end", "destination", "platform", "status", "kind", "reason", "attempt"]


def history(rows):
    """A history block in the shape Agent City's board.json serves."""
    return {
        "columns": COLUMNS,
        "destinations": [
            {"name": "hecaton", "station": "hecaton"},
            {"name": "agent-fleet-work-graph", "station": "talks"},
        ],
        "platforms": ["CERTKRAKEN", "PPRO"],
        "statuses": ["departed", "cancelled"],
        "kinds": ["dispatched", "security"],
        "reasons": ["merged", "usage-limit"],
        "rows": rows,
    }


NETWORK = {
    "lines": [
        {"platform": "CERTKRAKEN", "stations": ["hecaton", "talks"]},
        {"platform": "PPRO", "stations": ["talks"]},
    ],
    "trains": [],
}


def test_decode_history_resolves_every_index_to_its_name():
    runs = decode_history(history([[101, 1000, 1600, 1, 0, 0, 0, 0, 1]]))
    assert runs == [
        Run(
            id=101,
            start=1000,
            end=1600,
            destination="agent-fleet-work-graph",
            district="talks",
            line="CERTKRAKEN",
            status="departed",
            kind="dispatched",
            reason="merged",
            attempt=1,
        )
    ]


def test_decode_history_keeps_a_run_still_moving_without_an_end():
    (run,) = decode_history(history([[102, 2000, None, 0, 1, 1, 1, 1, 2]]))
    assert run.end is None
    assert (run.district, run.line, run.status, run.kind, run.reason, run.attempt) == (
        "hecaton", "PPRO", "cancelled", "security", "usage-limit", 2
    )


def test_decode_history_refuses_a_column_layout_it_does_not_know():
    bad = history([])
    bad["columns"] = COLUMNS[:-1]
    with pytest.raises(ValueError, match="columns"):
        decode_history(bad)


def test_decode_history_refuses_an_issue_column_the_snapshot_does_not_carry():
    bad = history([[101, 1000, 1600, 1, 0, 0, 0, 0, 1, 3]])
    bad["columns"] = [*COLUMNS, "issue"]
    with pytest.raises(ValueError, match="'issue'"):
        decode_history(bad)


def test_decode_history_refuses_an_index_past_its_list():
    with pytest.raises(ValueError, match="destination index 7"):
        decode_history(history([[103, 1000, 1600, 7, 0, 0, 0, 0, 1]]))


def test_build_graph_links_each_run_to_its_line_district_outcome_reason_and_kind():
    graph = build_graph(history([[101, 1000, 1600, 1, 0, 0, 0, 0, 1]]), NETWORK)
    run = Node("Run", "101")
    assert Rel("ON", run, Node("Line", "CERTKRAKEN")) in graph.rels
    assert Rel("TO", run, Node("District", "talks")) in graph.rels
    assert Rel("ENDED", run, Node("Outcome", "departed")) in graph.rels
    assert Rel("STOPPED_FOR", run, Node("Reason", "merged")) in graph.rels
    assert Rel("OF_KIND", run, Node("Kind", "dispatched")) in graph.rels
    assert graph.runs[101].start == 1000


def test_build_graph_takes_line_service_from_the_network_only():
    graph = build_graph(history([]), NETWORK)
    serves = {(r.start.key, r.end.key) for r in graph.rels if r.type == "SERVES"}
    assert serves == {("CERTKRAKEN", "hecaton"), ("CERTKRAKEN", "talks"), ("PPRO", "talks")}


def test_build_graph_holds_each_node_once():
    rows = [[101, 1000, 1600, 1, 0, 0, 0, 0, 1], [102, 1100, 1700, 1, 0, 0, 0, 0, 1]]
    graph = build_graph(history(rows), NETWORK)
    labels = sorted(n.label for n in graph.nodes)
    assert labels.count("Line") == 2
    assert labels.count("District") == 2
    assert labels.count("Run") == 2
    assert labels.count("Outcome") == 1


def test_load_board_reads_history_and_network_from_a_board_json_file(tmp_path):
    path = tmp_path / "board.json"
    path.write_text(
        json.dumps({"history": history([[101, 1000, 1600, 0, 1, 0, 0, 0, 1]]), "network": NETWORK})
    )
    graph = load_board(path)
    assert Rel("ON", Node("Run", "101"), Node("Line", "PPRO")) in graph.rels
    assert Rel("SERVES", Node("Line", "PPRO"), Node("District", "talks")) in graph.rels


def test_load_board_refuses_a_file_without_history(tmp_path):
    path = tmp_path / "board.json"
    path.write_text(json.dumps({"network": NETWORK}))
    with pytest.raises(ValueError, match="history"):
        load_board(path)
