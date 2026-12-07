# Golden comparison

The golden dataset stays on the shared drive and the comparison runs locally. Process the project through the
application as usual, review and correct the results there, and use the reference dataset to evaluate the original
suggestions. Change the processing and compare a later run with the earlier one. A correction does not change the
measured suggestion. Each error found becomes a test before its fix.

The side tools are in `tools/golden`, with their own Python project and no application imports. Set
`P82B_GOLDEN_DATASET_DIR` to the mounted dataset and use a local custom-format PostgreSQL dump. The dump reader
restores it in a temporary local Docker container, which it removes after reading. Keep dumps, references, reports,
recordings and all real data outside Git.

```bash
cd tools/golden
uv run python -m golden convert /path/to/local.dump --output /path/outside/git/reference.csv --project "project name"
uv run python -m golden compare /path/outside/git/reference.csv /path/to/later.dump --against /path/to/earlier.dump --project "project name"
```

The project argument may be omitted when the dump contains exactly one project. The converter reads
`ds_labels/types.csv`, matches by SHA-256 file content, reports gaps and produces the format in
`Reference_Dataset.md`. Regenerate the reference when the uploaded files or their page counts change: only pages
present in the conversion dump can be included. A document with missing files or pages is excluded from grouping.
Comparison reports per-class accuracy, grouping where document results exist, and changes since the earlier dump.
It counts a document that is both split and joined in both grouping measures.
The current dump adapter has no document data: grouping remains
unmeasured until the application stores it. The application export planned in T-61 will replace this adapter.

Model recording and replay remain separate application test infrastructure. Set `P82B_RECORDINGS_DIR` to the existing
recordings folder when using them; existing recordings remain usable. Upload the golden project manually through the
application; there is no separate golden test stack or browser automation.
