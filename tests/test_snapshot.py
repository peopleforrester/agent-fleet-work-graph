# ABOUTME: Tests for the scrubbed snapshot: the leak check, building and writing a snapshot, and
# ABOUTME: the committed data/snapshot.json itself, which must hold no hostname, IP or port.
import json

import pytest

from twin.model import COLUMNS, load_board
from twin.snapshot import SNAPSHOT, build_snapshot, leaks, write_snapshot


def history(destination="agent-fleet-work-graph"):
    return {
        "columns": COLUMNS,
        "destinations": [{"name": destination, "station": "talks"}],
        "platforms": ["CERTKRAKEN"],
        "statuses": ["departed"],
        "kinds": ["dispatched"],
        "reasons": ["merged"],
        "rows": [[101, 1000, 1600, 0, 0, 0, 0, 0, 1], [102, 1100, 1700, 0, 0, 0, 0, 0, 2]],
    }


def board():
    return {
        "generated_at": "2026-12-14T16:03:26.907702Z",
        "departures": [{"train": 101, "departure": "2026-12-14T17:01:46+01:00"}],
        "network": {"lines": [{"platform": "CERTKRAKEN", "stations": ["talks"]}], "trains": []},
    }


@pytest.mark.parametrize(
    "text, what",
    [
        ("https://example.org/board.json", "URL"),
        ("ran on 100.64.0.7", "IPv4 address"),
        ("fd7a:115c:a1e0::1", "IPv6 address"),
        ("2001:0db8:0000:0000:0000:ff00:0042:8329", "IPv6 address"),
        ("build-box.example.net", "hostname"),
        ("localhost", "hostname"),
        ("db:5432", "port"),
        ("[::1]:8080", "port"),
    ],
)
def test_leaks_flags_a_url_address_hostname_or_port(text, what):
    assert any(found.startswith(what) for found in leaks({"rows": [[1, text]]}))


@pytest.mark.parametrize(
    "text",
    [
        "2026-12-14T16:03:26.907702Z",
        "2026-12-14T17:01:46.737023+01:00",
        "16:03:26",
        "CODEX/AGY",
        "Unleash_an_Agent_Watch_It_Burn",
        "lab_system",
        "usage-limit",
    ],
)
def test_leaks_passes_times_lines_repos_and_reasons(text):
    assert leaks({"name": text}) == []


def test_leaks_reads_keys_as_well_as_values():
    assert leaks({"10.0.0.1": 1}) == ["IPv4 address in '10.0.0.1'"]


def test_build_snapshot_keeps_the_history_whole_and_only_the_network_lines():
    snapshot = build_snapshot(history(), board())
    assert snapshot == {
        "generated_at": "2026-12-14T16:03:26.907702Z",
        "history": history(),
        "network": {"lines": [{"platform": "CERTKRAKEN", "stations": ["talks"]}]},
    }


def test_build_snapshot_refuses_a_history_with_a_hostname():
    with pytest.raises(ValueError, match="hostname in 'runner.example.com'"):
        build_snapshot(history(destination="runner.example.com"), board())


def test_build_snapshot_refuses_a_layout_the_model_cannot_read():
    bad = history()
    bad["columns"] = [*COLUMNS, "issue"]
    with pytest.raises(ValueError, match="columns"):
        build_snapshot(bad, board())


def test_write_snapshot_writes_json_that_reads_back_and_loads(tmp_path):
    path = tmp_path / "data" / "snapshot.json"
    snapshot = build_snapshot(history(), board())
    write_snapshot(snapshot, path)
    assert json.loads(path.read_text()) == snapshot
    assert path.read_text().count("\n[10") == 2
    assert sorted(load_board(path).runs) == [101, 102]


def test_the_committed_snapshot_holds_no_url_address_hostname_or_port(committed):
    assert leaks(committed) == []


def test_the_committed_snapshot_is_the_history_as_served_with_no_issue_key(committed):
    assert sorted(committed) == ["generated_at", "history", "network"]
    assert committed["history"]["columns"] == COLUMNS
    assert "issue" not in json.dumps(committed["history"]["columns"])
    assert all(len(row) == len(COLUMNS) for row in committed["history"]["rows"])


def test_the_committed_snapshot_loads_into_the_model_with_every_run():
    graph = load_board(SNAPSHOT)
    rows = json.loads(SNAPSHOT.read_text())["history"]["rows"]
    assert len(graph.runs) == len(rows) > 40000
