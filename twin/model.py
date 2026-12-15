# ABOUTME: Decodes Agent City's compact run history and line network (board.json) into graph
# ABOUTME: nodes and relationships: Runs ON Lines, TO Districts, ENDED, STOPPED_FOR and OF_KIND.
"""The twin's model, as pure functions over the board.json Agent City serves.

`history` holds every run as a row of indexes into name lists; `network` lists the
stations each line serves. A district is a destination's station, the repo group.
No column carries an issue key (decisions.md), so a district is the finest trace of a
run's work, and a layout with an `issue` column is refused like any other.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

COLUMNS = ["train", "start", "end", "destination", "platform", "status", "kind", "reason", "attempt"]


@dataclass(frozen=True)
class Node:
    """A graph node, identified by its label and key."""

    label: str
    key: str


@dataclass(frozen=True)
class Rel:
    """A directed relationship between two nodes."""

    type: str
    start: Node
    end: Node


@dataclass(frozen=True)
class Run:
    """One run of the fleet, a train in the city, with every index resolved to its name."""

    id: int
    start: int
    end: int | None
    destination: str
    district: str
    line: str
    status: str
    kind: str
    reason: str
    attempt: int


@dataclass
class Graph:
    """The twin's nodes and relationships, and the runs whose properties the Run nodes carry."""

    nodes: set[Node] = field(default_factory=set)
    rels: set[Rel] = field(default_factory=set)
    runs: dict[int, Run] = field(default_factory=dict)

    def link(self, type_: str, start: Node, end: Node) -> None:
        self.nodes.update((start, end))
        self.rels.add(Rel(type_, start, end))


def _pick(names: list[Any], index: int, column: str) -> Any:
    if not 0 <= index < len(names):
        raise ValueError(f"{column} index {index} is outside its list of {len(names)}")
    return names[index]


def decode_history(history: dict[str, Any]) -> list[Run]:
    """Resolve each compact history row into a Run; refuse a layout or index it cannot read."""
    if history.get("columns") != COLUMNS:
        raise ValueError(f"history columns {history.get('columns')!r} are not {COLUMNS!r}")
    runs = []
    for train, start, end, dest_i, line_i, status_i, kind_i, reason_i, attempt in history["rows"]:
        dest = _pick(history["destinations"], dest_i, "destination")
        runs.append(
            Run(
                id=int(train),
                start=int(start),
                end=None if end is None else int(end),
                destination=dest["name"],
                district=dest["station"],
                line=_pick(history["platforms"], line_i, "platform"),
                status=_pick(history["statuses"], status_i, "status"),
                kind=_pick(history["kinds"], kind_i, "kind"),
                reason=_pick(history["reasons"], reason_i, "reason"),
                attempt=int(attempt),
            )
        )
    return runs


def build_graph(history: dict[str, Any], network: dict[str, Any]) -> Graph:
    """Build the twin: line service from the network, and each run's links from the history."""
    graph = Graph()
    for line in network["lines"]:
        for station in line["stations"]:
            graph.link("SERVES", Node("Line", line["platform"]), Node("District", station))
    for run in decode_history(history):
        node = Node("Run", str(run.id))
        graph.runs[run.id] = run
        graph.link("ON", node, Node("Line", run.line))
        graph.link("TO", node, Node("District", run.district))
        graph.link("ENDED", node, Node("Outcome", run.status))
        graph.link("STOPPED_FOR", node, Node("Reason", run.reason))
        graph.link("OF_KIND", node, Node("Kind", run.kind))
    return graph


def load_board(path: Path) -> Graph:
    """Read a board.json snapshot and build the twin from its history and network."""
    board = json.loads(Path(path).read_text())
    for key in ("history", "network"):
        if key not in board:
            raise ValueError(f"{path} has no {key!r} block")
    return build_graph(board["history"], board["network"])
