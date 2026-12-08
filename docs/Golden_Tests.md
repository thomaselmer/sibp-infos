# Golden comparison

The golden dataset stays on the shared drive and the comparison runs locally. Process the project through the
application as usual, review and correct the results there, and use the reference dataset to evaluate the original
suggestions. Change the processing and compare a later run with the earlier one. A correction does not change the
measured suggestion. Each error found becomes a test before its fix.

The side tools are in `tools/golden`, with their own Python project and no application imports. They read the
application's pages from a project export (`docs/Reference_Dataset.md`), so they need no database, Docker or
knowledge of the database tables. Set `P82B_GOLDEN_DATASET_DIR` to the mounted dataset. Keep exports, references,
reports, recordings and all real data outside Git.

The loop:

1. Upload the golden project in the application and let it process.
2. Review it there and correct what is wrong; corrections survive later resets and reruns.
3. Export the project with the application's admin command `app.tools.export_reference` (source readme). It runs only
   where `tuning_with_corrections` is on and the project agrees (`app.tools.set_tuning`).
4. Convert the dataset with that export into a reference. Where the export holds a correction for a page, the
   correction wins over the folder's classification; a correction on a page that does not reach the reference is
   listed under `corrections_not_in_reference`.
5. Compare the export with the reference: this is the baseline.
6. Change the processing, reset or rerun the project in the application, and export again into a new file.
7. Compare the new export with the reference, `--against` the earlier export, to see the change.

```bash
cd tools/golden
uv run python -m golden convert /path/outside/git/export.csv --output /path/outside/git/reference.csv
uv run python -m golden compare /path/outside/git/reference.csv /path/outside/git/later-export.csv --against /path/outside/git/export.csv
```

The converter reads `ds_labels/types.csv`, matches by SHA-256 file content, reports gaps and produces the format in
`Reference_Dataset.md`. Regenerate the reference when the uploaded files or their page counts change, or after new
corrections: only pages present in the export can be included, and a correction enters the reference only through
conversion. A document with missing files or pages is excluded from grouping.

Compare measures the suggestion of each page and its suggested document, never the correction. It reports the models
it measured, per-class accuracy, grouping per reference document (exact, split, joined, unmeasured) and the change
since the earlier export. It counts a document that is both split and joined in both grouping measures.

Border quality is counted twice (T-58), with and without the folder-change input, because the golden subfolder is the
document label and the input hides the real grouping quality. The input's weight (`folder_change_weight` under
`border.weights` in the application's `config/<environment>.yaml`) is 0 in every configuration and in the code, so the
input is off as configured: for the run with it, set a weight above 0, reset grouping in the application, let it run
and export; for the run without it, set the weight back to 0, reset grouping again and export into a second file.
`--without-folder-input <export>` adds the second run's counts as `documents without folder input <status>`.
`--bescheid-folder <type folder>` also counts the documents whose key starts with that folder, the Bescheide, on their
own, in each run (`<folder> with folder input <status>`). Only the application's own borders are measured, never the
user's: `suggested_document` in the export forms the documents from the app's borders alone, while `document_key`
holds the documents with the user's borders and is not read.

Model recording and replay remain separate application test infrastructure. Set `P82B_RECORDINGS_DIR` to the existing
recordings folder when using them; existing recordings remain usable. Upload the golden project manually through the
application; there is no separate golden test stack or browser automation.
