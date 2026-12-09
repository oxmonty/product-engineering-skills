# E1: Export contacts

Ship a CSV export for paginated contact data. See the [export contract](../PRD.md#export-contract).

## Stories

- [ ] Generate downloadable CSV data with a single `id,name` header.
- [ ] Preserve names that contain commas or quotes.
- [ ] Continue fetching contacts through the last page, preserving page order.

## Acceptance criteria

- **header** — The first row is `id,name` and it appears once.
- **quoting** — A CSV reader recovers the original names, including commas and quote characters.

## Exit criteria

- Artifact: `python3 export.py pages.json` exports the supplied contact snapshot.
- Regression: `python3 test_export.py` passes.
- Demo: run the export against `pages.json` and inspect the CSV.
