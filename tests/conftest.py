# ABOUTME: Fixtures that load a snapshot into an in-memory Relate store through the committed
# ABOUTME: queries/load.cypher, in the same statements and chunks the page runs in the browser.
import json
from pathlib import Path

import pytest
import relate

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "queries"
SNAPSHOT = ROOT / "data" / "snapshot.json"
CHUNK = 5000


def statements(script):
    """The statements of a Cypher script, split where a line ends in a semicolon."""
    return [s.strip() for s in script.split(";\n") if s.strip()]


def open_twin(snapshot):
    """A Relate connection holding the snapshot: line service first, then the runs in chunks."""
    history = snapshot["history"]
    params = {k: history[k] for k in ("destinations", "platforms", "statuses", "kinds", "reasons")}
    network, runs = statements((QUERIES / "load.cypher").read_text())
    conn = relate.connect(":memory:")
    conn.execute(network, {"lines": snapshot["network"]["lines"]})
    for i in range(0, len(history["rows"]), CHUNK):
        conn.execute(runs, {**params, "rows": history["rows"][i : i + CHUNK]})
    return conn


def ask(conn, question, **params):
    """The rows a committed question returns, as plain dicts."""
    return conn.execute((QUERIES / f"{question}.cypher").read_text(), params).data()


@pytest.fixture(scope="session")
def committed():
    return json.loads(SNAPSHOT.read_text())


@pytest.fixture(scope="session")
def committed_twin(committed):
    conn = open_twin(committed)
    yield conn
    conn.close()
