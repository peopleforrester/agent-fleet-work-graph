# agent-fleet-work-graph
Last Train to Merged: Inside a Coding-Agent Fleet. A graph twin of Agent City in Relate, built from a coding-agent fleet's scrubbed run history, for the Relate hackathon.

## Open the twin

To open the twin, serve the repo root with any static server and open `/page/` in a browser.

```sh
python3 -m http.server 8000
# then open http://localhost:8000/page/
```

The page loads Relate (WebAssembly, `@relate/relate-wasm` 1.6.0 from jsDelivr) and the
scrubbed run history in `data/snapshot.json` into an in-memory graph, then asks it the
questions in `queries/`. No install, no server of its own and no key.

## What is in it

- `data/snapshot.json`: 43,810 runs from Agent City's public history (2026-04-04 to
  2026-12-14), private repos only as their group, with no hostname, IP or port. Runs carry
  no issue key, so a district (a repo group) is the finest trace (`decisions.md`).
- `queries/load.cypher`: the loader. `(:Line)-[:SERVES]->(:District)`, and each
  `(:Run)` `ON` a Line, `TO` a District, `ENDED` at an Outcome, `STOPPED_FOR` a Reason and
  `OF_KIND` a Kind.
- `queries/*.cypher`: the questions: stranded districts if a line runs out, where runs
  stall, which districts fail alike, and how a district's runs reach merged.
- `twin/model.py`: the same graph in Python; the tests check the loader against this model.
- `twin/snapshot.py`: `uv run python -m twin.snapshot` refreshes the snapshot and refuses
  one that holds a hostname, IP or port.

## Tests

`uv run ruff check . && uv run pytest` runs the model, snapshot and Relate tests (Python
`relate-db`, the same engine). `uv run --group e2e pytest e2e` drives the page in Chrome.
