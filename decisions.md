<!-- ABOUTME: Decisions taken in agent-fleet-work-graph, newest first, each with its reason. -->
<!-- ABOUTME: Read before changing the stack, the model or the test commands. -->

# Decisions

## 2026-12-07 · No E2E command: every test runs on local data (#2)

Issue #2 asks for an `E2E command:` line wherever the repo has end-to-end,
browser or integration tests against a real service. The repo has none. All
nine tests live in `tests/test_model.py`. Each one builds Agent City's
`board.json` blocks in memory or writes a small file under pytest's `tmp_path`
fixture. The code under test, `twin/model.py`, imports only `json`,
`dataclasses`, `pathlib` and `typing`, and reads a single file from the path in
its argument. No test reaches a network service, a browser, a cluster,
`~/repos` or a live `board.json`.

So AGENTS.md declares no `E2E command:` line, and the light `Test command:`
alone gates `main`. Declare one with the first test that loads a live
`board.json` from Agent City or drives the Relate page in a browser.

## 2026-12-07 · Python with uv for the model and its tests; pytest 9.2.0 and ruff 0.17.6 (#1)

Issue #1 asks for a `Test command:` before any other work runs here, and the
repo held only its README. The build plan
(`talks/2026-12-05_relate-hackathon-entry-ideas.md` in the talks knowledge
repo) puts Relate in the page through WASM and uses Python for tests, so the
first code is `twin/model.py`: pure functions that turn Agent City's
`board.json` (its `history` and `network` blocks, as `exporter/board.py` in
`agent-departure-board` writes them) into the Line, District, Run, Outcome,
Reason and Kind graph of the plan's model. It has no Relate dependency, so
the build can load its output through WASM or the Python package.

Dev dependencies, pinned exactly on 2026-12-07, the versions uv resolved as
current that day: pytest 9.2.0 runs the tests and ruff 0.17.6 lints. Both
match the tools `agent-departure-board` already uses. Python 3.14 matches
that repo's `.python-version`.

The `OVERLAPPED` relationship and the four questions are the build's, not
this issue's. No `E2E command:` is declared: no end-to-end, browser or
integration tests exist yet.
