# Features — paragraph82b

- The processing page shows each page’s classification and reading state.
- On the processing page, users can correct a read page’s classification and restore the app’s suggestion.
- Page classification corrections can be applied together, updating affected embeddings.
- Convert the golden dataset to a reference and compare processing suggestions against a project export of the application; corrections from the export go into the reference.
- The processing page groups read pages into documents within each upload batch and marks uncertain borders.
- A user's corrections of page classifications are kept as data of their own and survive resets of reading.
- Documents follow fixed borders (batch, PDF start and end, evaluated pages vs. plans and photos); irrelevant pages belong to no document; plans and photos are nested under the document before them.
- An admin can export one project as a reference dataset (`app.tools.export_reference`), where tuning with corrections is allowed and the project agrees.
- Each upload batch ends with "Ohne Dokument": pages without a document and why; pages over the tier are shown as "über dem Tarif" without a count.
- Retry failed steps and choose what a run does (new work, failed steps, waiting changes) on the processing page.
- Uploads survive interruptions: progress is shown, a warning appears before leaving the page, an interrupted upload continues by name and size without duplicates, and abandoned uploads show as "abgebrochen" at once and are cleaned up.
- On the processing page, pages waiting for "Änderungen anwenden" show a clock, every node above them counts them, and "N wartend · anzeigen" opens them.
- A switch "Nach Stapel" on both pages: off shows folders across batches ("Ihre Uploads") and one list in Akt order ("Dokumente"); the setting is kept in the browser.
- In an open document the page strip splits between two pages ("Hier trennen") and the row joins it with the one before ("Mit vorigem zusammenführen"); each decision on a border shows as a pill on that border and can be taken back ("Entscheidung aufheben").
- A join refused between Aktenseiten and Beilagen offers "n X zu Y ändern und zusammenführen", which changes the pages and joins in one step.
