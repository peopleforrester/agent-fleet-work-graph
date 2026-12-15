# ABOUTME: Builds the scrubbed run-history snapshot the Relate page loads, from Agent City's public
# ABOUTME: history.json and board.json, and refuses any snapshot holding a hostname, IP or port.
"""The committed snapshot, `data/snapshot.json`: the history as served and the line network.

Agent City scrubs its history before serving it (private repos appear only as their group).
This module keeps the history whole, keeps only the `lines` of the board's network, and checks
every string in the result for a hostname, an IP address or a port before it is written.

Run `uv run python -m twin.snapshot` to fetch both files and rewrite the snapshot.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

from twin.model import decode_history

SITE = "https://confchallenge.michaelrishiforrester.com"
SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "snapshot.json"

_LEAKS = [
    (what, re.compile(pattern, re.IGNORECASE))
    for what, pattern in [
        ("URL", r"[a-z][a-z0-9+.-]*://"),
        ("IPv4 address", r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),
        ("IPv6 address", r"(?:[0-9a-f]{1,4}:){7}[0-9a-f]{1,4}|[0-9a-f]*::[0-9a-f]"),
        ("hostname", r"\blocalhost\b|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}\b"),
        ("port", r"(?:\]|\b[a-z][a-z0-9.-]*):\d{2,5}\b"),
    ]
]


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in (*_strings(k), *_strings(v))]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    return []


def leaks(value: Any) -> list[str]:
    """Every string in `value` that holds a URL, an IP address, a hostname or a port."""
    found = []
    for text in _strings(value):
        for what, pattern in _LEAKS:
            if pattern.search(text):
                found.append(f"{what} in {text!r}")
    return found


def build_snapshot(history: dict[str, Any], board: dict[str, Any]) -> dict[str, Any]:
    """The snapshot of a history and a board; refuse a layout the model cannot read, or a leak."""
    decode_history(history)
    snapshot = {
        "generated_at": board["generated_at"],
        "history": history,
        "network": {"lines": board["network"]["lines"]},
    }
    found = leaks(snapshot)
    if found:
        raise ValueError(f"the snapshot is not scrubbed: {'; '.join(found[:5])}")
    return snapshot


def write_snapshot(snapshot: dict[str, Any], path: Path) -> None:
    """Write the snapshot with one history row per line, so a refresh diffs by run."""
    head = {k: v for k, v in snapshot.items() if k != "history"}
    history = {k: v for k, v in snapshot["history"].items() if k != "rows"}
    rows = ",\n".join(json.dumps(row, separators=(",", ":")) for row in snapshot["history"]["rows"])
    names = ",\n".join(f"{json.dumps(k)}:{json.dumps(v)}" for k, v in history.items())
    text = json.dumps(head)[:-1] + ',\n"history":{\n' + names + ',\n"rows":[\n' + rows + "\n]}}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _fetch(name: str) -> dict[str, Any]:
    print(f"fetching {name} ...", file=sys.stderr, flush=True)
    with urllib.request.urlopen(f"{SITE}/{name}", timeout=60) as response:
        body = response.read()
    print(f"fetched {name}: {len(body):,} bytes", file=sys.stderr, flush=True)
    return json.loads(body)


def main() -> None:
    snapshot = build_snapshot(_fetch("history.json"), _fetch("board.json"))
    write_snapshot(snapshot, SNAPSHOT)
    runs = len(snapshot["history"]["rows"])
    print(f"wrote {SNAPSHOT}: {runs:,} runs, board of {snapshot['generated_at']}", file=sys.stderr)


if __name__ == "__main__":
    main()
