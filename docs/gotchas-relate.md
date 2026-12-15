<!-- ABOUTME: What Relate 1.6.0's own docs warn about, for the page (WASM) and the tests (Python). -->
<!-- ABOUTME: Read from the npm package README and relate.d.ts and the PyPI description, 2026-12-15. -->

# Relate gotchas

- **Two package names.** The browser build is npm `@relate/relate-wasm`; the
  Python build is PyPI `relate-db`, imported as `import relate`. PyPI `relate`
  is an unrelated project.
- **Keep both at one version.** The page and the tests run the same Cypher, so
  `page/twin.js`'s jsDelivr URLs and `relate-db` in `pyproject.toml` move
  together (1.6.0 today).
- **`init()` fetches `relate_bg.wasm` next to the module.** The page downloads
  the `.wasm` itself (to show progress) and hands the bytes to
  `init({ module_or_path })`.
- **Engine errors do not throw in WASM.** `execute` returns a JSON envelope
  whose `error` is set on a parse, planning or execution error; check it.
  Python raises `relate.RelateError` instead.
- **`BEGIN`/`COMMIT` are not Cypher here.** Transactions are the `begin()`,
  `commit()` and `rollback()` methods.
- **64-bit integers.** `JSON.parse` rounds integers past 2^53; use
  `parseEnvelope` from `@relate/relate-wasm/envelope.js` if a query ever
  returns one. Run ids and Unix seconds stay well below it.
- **OPFS needs a dedicated worker.** `new RelateDb()` (in memory, as the page
  uses) runs on the page thread; `RelateDb.open("opfs://…")` does not.
- **A list index past its end is `null`.** `$platforms[99]` gives `null`, and a
  `MERGE` on a `null` property fails, so the loader stops loudly on a bad
  index; the page also checks the history's columns before loading.
