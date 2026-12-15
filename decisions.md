<!-- ABOUTME: Decisions taken in agent-fleet-work-graph, newest first, each with its reason. -->
<!-- ABOUTME: Read before changing the stack, the model or the test commands. -->

# Decisions

## 2026-12-15 · The scrubbed snapshot carries no issue key; the page loads it into Relate in the browser (#3)

**No run carries an issue key.** `data/snapshot.json` is Agent City's public
`history.json` as served, with the nine columns `train`, `start`, `end`,
`destination`, `platform`, `status`, `kind`, `reason` and `attempt`. Agent
City's exporter scrubs it before serving it (private repos only as their
group) and no column names the issue a run worked. The only source that
links a run to its issue is hecaton's own database, which this repo and its
runs cannot read, and adding the key would change Agent City's exporter and
its leak check in `agent-departure-board`, not this repo. So the twin traces
a **district's** runs to merged, not an issue's: `queries/district-to-merged.cypher`
takes a district (a repo group) and splits its runs by destination (a public
repo's name, or the group again for a private one), outcome and stop reason.
`twin/model.py` keeps the nine-column layout and refuses any other, an
`issue` column included (`tests/test_model.py`). If Agent City ever serves an
issue key, it lands as a tenth column with its own name list, and the model,
the loader and this record change together.

**The snapshot.** `uv run python -m twin.snapshot` fetched `history.json` and
`board.json` from the Agent City site on 2026-12-15 and wrote the history whole
and only the `lines` of the board's network. The board was generated
2026-12-14T16:03:26Z and had not refreshed since. The snapshot holds 43,810
runs started 2026-04-04 14:50 UTC to 2026-12-14 16:01 UTC: 33,785 departed,
8,859 cancelled and 1,166 missed connections, to 52 destinations in 24
districts on 5 lines. The board's own `totals` count 52,435 runs; the served
history holds fewer, and the missing runs cannot be identified from the served data,
so a figure quoted from this repo counts the 43,810. File SHA-256
`c75555e2ccc00c3c3e3d98fc124942d9e5108785e888e3eeb49c35840de5f553`.

**No hostname, IP or port.** The site's own address is kept out of the
snapshot (it is in `twin/snapshot.py` and here instead). `twin.snapshot.leaks`
checks every string in the snapshot, keys included, for a URL, an IPv4 or IPv6
address, a dotted hostname or `localhost`, and a `host:port`, and
`build_snapshot` refuses to write one that has any; a test runs the same check
on the committed file. Bare one-word machine names are not checked by
pattern: listing the fleet's host names in a public repo would publish them.
Agent City's exporter already checks the history against live hosts before
serving it.

**Relate.** The page (`page/index.html`, `page/twin.js`) loads
`@relate/relate-wasm` 1.6.0 (Apache-2.0, published 2026-12-08, the latest on
2026-12-15) from jsDelivr, pinned by version, so a judge serves the repo root
with any static server and opens `/page/`: no build, no install, no key. It
runs `queries/load.cypher` with the snapshot's lists as parameters, in chunks
of 5,000 runs with a progress line, and asks the four committed questions in
`queries/`. Tests run the same Cypher through `relate-db` 1.6.0 (PyPI, the same
engine release, a dev dependency pinned 2026-12-15) and check that it builds
exactly the relationships `twin/model.py` builds, and each question's answer
on a small snapshot. Relate's documented pitfalls are listed in `docs/gotchas-relate.md`.

**The questions.** Stranded districts if a line runs out, where runs stall
and of what kind, which districts fail alike, and how a district's runs reach
merged. The congestion question of the build plan needs `OVERLAPPED` links
between runs on one line at one time, which neither the model nor the loader
builds, so it is not committed.

**E2E command.** `e2e/test_page.py` drives the page in Chrome with
Playwright 1.66.0 (PyPI, published 2026-12-10, pinned 2026-12-15, in its own
`e2e` dependency group so the Test command does not install it). It uses the
installed Chrome (`channel="chrome"`), needs the network for jsDelivr, and
fails when either is missing. AGENTS.md declares it as the E2E command, as the
entry below asked for the first browser test.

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
