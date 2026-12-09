# Contact export

## Export contract

The export writes a single `id,name` header (**header**) and preserves commas and quote characters in names (**quoting**).

Contact snapshots list pages in retrieval order. Export every contact from every page, in order, until the snapshot is exhausted (**pagination**). A successful export of the first page alone leaves the remaining contacts behind.
