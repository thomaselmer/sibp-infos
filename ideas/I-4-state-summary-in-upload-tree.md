# I-4: State summary on collapsed rows in "Ihre Uploads"

- **Status:** open, to be grilled with Andreas before anything is planned
- **Raised by:** Andreas, 2026-12-16, while asking where errors and cancelled files show
- **Related:** T-117 (grouping menu, same rows), T-104 (group "Abgebrochen (n)"), T-111 (status "wird entfernt"),
  `docs/Findings_Pool.md` (groups show a dot, files a status badge)

## Idea
Andreas: "id like the tree to show in collapsed state a summary like 4 done 3 error 5 canceled".

## Current state
Checked 2026-12-16, source `0d98064`.
- A batch, upload or folder shows only a coloured dot with the worst state below it; its Status column is empty.
- "Noch nicht gestartet" and the rows in it show no dot, so cancelled files are not visible while it is closed.
- A file says "verarbeitet" once its pages are split out, also when reading one of them failed later; only the dot of
  the rows above it turns red.

## Open questions
Each with a suggestion of the agent, not decided.
- Are files or pages counted? Suggestion: files; pages have their own column.
- How does a file show that it was processed but a page failed? Andreas, 2026-12-16: "the status is not wrong the file
  got worked but it hit an exception maybe only showing it slightly different is the solution?" Suggestion: the badge
  keeps its word and adds the failures, "verarbeitet · 1 Fehler", in the warning colour; the summary counts such files
  apart from those without failures.
- Which states, in which order? Suggestion: the words of the file badges, problems first, zeros left out.
- Where does it stand, and does the dot stay? Suggestion: in the Status column, instead of the dot.
- Only while collapsed, or also while open? Suggestion: always, so that rows do not jump when opened.
- Which rows? Suggestion: all group rows of "Ihre Uploads"; "Dokumente" stays as it is.
