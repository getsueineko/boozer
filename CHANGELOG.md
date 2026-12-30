# Changelog

## [Unreleased]

### Fixed
- Show formulae from third-party taps: `brew leaves` full names are matched against `full_name`, with the short name taken from `name`; removed the redundant full-name map and per-formula re-fetch.
- Render list labels via `rich.text.Text` so brackets in formula descriptions/names cannot trigger Rich `MarkupError`.
- Decode subprocess output with `errors="replace"` so non-UTF-8 `--help` output no longer crashes.
- Run `--help` only from `$(brew --prefix)/opt/<name>/{bin,sbin}` (formula-named binary, or a single executable), with `stdin=DEVNULL` and no `-h` fallback.
- Preserve list highlight after search: `_populate` is async, awaits `clear()`, and mounts all rows with one `extend()`.
- Use brew's `outdated` flag for the EXPIRED banner, and include brew's `revision` in `latest_version` (so `1.0_1 -> 1.0_2` is shown correctly; revision 0 or missing adds no suffix).
- Debounce selection lookups for both size and examples (~200 ms): requests only start after the selected formula stays highlighted for `SELECT_DEBOUNCE`; cached results are shown immediately while missing examples show loading. Avoid duplicate in-flight requests, remove the duplicate `_select` call, and cache the Cellar path.
- While the examples panel is open, keep all results (examples, help, or empty) cached; returning to an in-flight formula shows loading without restarting its request. Reopening the panel drops non-example fallbacks so a failed LLM lookup is retried, while successful examples stay cached for the session.
- Key the examples disk cache by `full_name` and version.
- Only enable the mock backend when `BREW_TUI_MOCK` is `1`, `true`, or `yes`.

### Changed
- Removed the "Installs (90d)" field from the model, detail panel, and mock data (the real `brew info --json=v2 --installed` response has no analytics).
- Renamed "Required by" to "Build dependency of" and limited it to build dependencies; mock no longer lists `deno` as a leaf.
- Added `rich` to runtime dependencies and `pytest` to dev dependencies.
- Documented `expired_panel.py` and `markup.py` in the README layout.
