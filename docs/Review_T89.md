# Code review: T-89 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
(fast-forward). Source: since `c9af9a9` up to `aab3494` (reviewed); fixes `5cd11cf`, `b50ae72`, `b663d5c`, `05ec9f7`;
integration branch at `05ec9f7`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-89, with the grilling record `docs/T-86_Grilling.md`.

## Standards

No AI material, ticket or ADR IDs in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | Literal colour on `.arrived-tile`, outside the token blocks | Fixed `b663d5c` (`--on-paper`, light and dark) |
| S2 | Literal 11px font size | Fixed `b663d5c` (`--t-11`) |
| S3 | `Co-Authored-By` trailer in the commit message | Drop: allowed by Core rule 3 |
| S4 | Aborted transfer rejected without a reason, swallowed by a bare `catch` | Fixed `5cd11cf` (`AbortError`) |
| S5 | Abort listener never removed | Fixed `5cd11cf` |
| S6 | Arrived list copied on every arrival (O(n²)); formatting | Fixed `5cd11cf` (one append-only list) |
| S7 | Upload bookkeeping in six refs read during render, `exhaustive-deps` disabled | Fixed `b50ae72` (`useUpload` hook) |
| S8 | Comma-expression stop handler; dead `busy` class | Fixed `b50ae72`, `b663d5c` |
| S9 | Reason "schon vorhanden" built in the page | Fixed `b50ae72` (`refusals()` in `api.ts`) |
| S10 | Tile width and gap repeated in TSX and CSS | Fixed `b663d5c` (one source, passed as custom properties) |
| S11 | Object URLs, re-renders, loading/empty/error states | No finding |
| S12 | `role="menu"` without arrow keys and focus handling | Fixed `05ec9f7` (WAI-ARIA menu button) |
| S13 | Optional chaining on `matchMedia`/`scrollIntoView` for tests | Drop: harmless guard |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | "anzeigen" only when something was refused | Kept: nothing to list otherwise |
| P2 | Cancelled count wrong when the file was stored but its check call aborted | Fixed `5cd11cf` (exact count, test) |
| P3 | "+ n" only scrolls; "Noch nicht gestartet" arrives with T-90 | Deferred to T-90 |
| P4 | The whole drop zone no longer opens the picker on click | Open for Andreas |
| P5 | Refused names lost when an upload throws | Fixed `b50ae72` |
| P6 | "Wird abgebrochen …" and gone report for in-flight files on stop | Kept: harmless, consistent with T-10 |
| P7 | Quota explanation moved into the card hint; warning callout below the quota line | Open for Andreas |
| P8 | PDF tile shows "0 Seiten" while the page count is unknown | Fixed `b663d5c` |
| P9 | Photo tile fades in empty, image pops in later | Fixed `b663d5c` (fade on load) |
| P10 | Tile size in two places | Fixed `b663d5c` (see S10) |
| P11 | Arrived `File` references kept for the page visit | Open for Andreas (memory on very large folders) |

## Side findings (for the sorting at the end)

| # | Finding | Suggested outcome |
|---|---|---|
| X1 | `useUpload` copies the arrived array once per arrival (small, only the fitting tiles render) | pool |
| X2 | The first `POST /uploads` takes no abort signal: "Abbrechen" while preparing waits for the answer | pool |
| X3 | Frontend has no lint step in `npm test`, so `react-hooks` rules are not checked | pool |
