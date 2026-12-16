# Findings pool

Small, clear findings, worked in pool sessions Andreas starts. Rule: ai-workspace `docs/agents.md`, section
"Findings" (ADR-global-0032).

Format: `- [[ui-question] ]<what is wrong and what fixed means> — <where seen>, <step: retro|review|acceptance|implementation|prototype> <task ID>, <who> <date>`
(the `[ui-question] ` prefix only on UI questions)

## Open

- [ui-question] One person icon marks both the user's own border and the "von Ihnen geändert" count of a node; fixed: the two read apart at a glance — `Pages.tsx` `UserMark`, review T-95 (slice review FP7), Andreas 2026-12-14
- One state, two labels: "Fehlgeschlagen" (reasons) and "Lesen fehlgeschlagen" (classification) for a failed reading; fixed: one label for the state everywhere — `Pages.tsx`, review T-95 (slice review FS10), Andreas 2026-12-14
- `useLoad` drops stale answers but does not abort their requests; fixed: a superseded request is aborted — `frontend/lib/load.ts`, review T-90 X2, Andreas 2026-12-14
- The first `POST /uploads` takes no abort signal, so "Abbrechen" while preparing waits for the answer; fixed: the stop aborts it too — `lib/api.ts` `upload`, review T-89 X2, Andreas 2026-12-14
- Frontend lint does not run: `npm test` has no lint step and the ESLint config is in the old `.eslintrc` format the installed ESLint ignores; fixed: a lint script that runs the react-hooks rules — `frontend/`, review T-89 X3 / T-92 X1, Andreas 2026-12-14
- `ruff check .` in `backend/` reports 58 errors outside `app` and `tests` (mostly migrations); fixed: clean, or the paths excluded on purpose — `backend/`, review T-91 X1, Andreas 2026-12-14
- With "Nach Stapel" off, nothing on the upload page opens by itself at first sight; fixed: the off view opens what the on view opens (newest batch's folders) — `unterlagen/page.tsx` `firstViewKeys`, review T-95 X1, Andreas 2026-12-14
- The upload page keeps every arrived `File` of the visit in memory for the thumbnail line; fixed: only what the visible tiles need is kept — `lib/useUpload.ts`, review T-89 P11, Andreas 2026-12-14
- The status poll runs three count queries; fixed: one aggregate — `backend/app/api/main.py` `_status`, review T-91 S10, Andreas 2026-12-14
- `useUpload` copies the arrived array once per arrival; fixed: no per-arrival copy — `lib/useUpload.ts`, review T-89 X1, Andreas 2026-12-14
- [ui-question] In "Ihre Uploads" a folder or batch shows its state as a coloured dot (worst state of its pages) while a file shows a status badge ("verarbeitet"): two looks for similar information; fixed: one way to show a row's state — `components/UploadTree.tsx` `StateDot`, acceptance T-90, Andreas 2026-12-14
- [ui-question] In "Dokumente" the closed band of the last batch keeps square corners and its own bottom line, so it sticks out of the card's rounded bottom corner; fixed: the last band follows the card's corners, closed and open, menus in the list not cut off — `frontend/app/globals.css` `.documents .batch-band`, seen on dev, acceptance T-109, Andreas 2026-12-16
- [ui-question] "n wartend · anzeigen" does not hit the waiting changes: it opens their rows but jumps to the top of the list, and on the upload page n counts borders that "Ihre Uploads" does not show; fixed: it brings a waiting change itself into view, and every change counted can be reached — `unterlagen/page.tsx` and `verarbeitung/page.tsx` `showWaiting`, `ActionBar.tsx` (changes "Scrolling" in `Waiting_Changes.md`), seen on dev, acceptance T-109, Andreas 2026-12-16
- Two points Andreas accepted for now still lack Thomas's final confirmation: the correction workflow as built (change a page's classification, "Vorschlag", "Änderungen anwenden") and a PDF split into several documents (deviation from the concept, A03); fixed: Thomas has confirmed both, or the changes Thomas wants are tasks — `docs/Grouping_and_Classification.md`, `docs/Processing_Page_Redesign.md`, acceptance T-46, T-21, Andreas 2026-12-16
