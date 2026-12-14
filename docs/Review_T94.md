# Code review: T-94 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`ac9daaf` (no conflicts). Source: `dd32e20..ac9daaf` (reviewed); fixes `60e7d62`, `134bcf1`, `d0a743b`, `13c5278`;
integration branch at `13c5278`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-94, with the grilling record `docs/T-86_Grilling.md`.

## Standards

No ticket/ADR IDs or AI material in the source or its commit messages; project scoping kept.

| # | Finding | Outcome |
|---|---|---|
| S1 | Combined endpoint rebuilt the classification and border paths by hand, without the event guard | Fixed `60e7d62` (`_apply_classification`, `_apply_border` for all three endpoints; test) |
| S2 | Checks of the single calls skipped; unchecked lock (500); page before not locked | Fixed `d0a743b` (locks, re-check, 409 "Das Dokument hat sich geändert."; tests) |
| S3 | "Page before" loop written twice | Fixed `d0a743b` (`_pages_before`) |
| S4 | One lock per changed page | Fixed `134bcf1`, `d0a743b` (`lock_pages`, one query) |
| S5 | `before` re-bound; classification strings | Fixed `134bcf1`, `d0a743b` (`akt.Classification`) |
| S6 | Two refusal texts inline | Fixed `d0a743b` (all in `JOIN_REFUSALS`) |
| S7 | Kind names in backend and frontend | Kept: separate layers |
| S8 | Project scoping | No finding |
| S9 | No progress while the combined call runs | Fixed `13c5278` (button disabled, `aria-busy`) |
| S10 | Shadowed names `change`, `document` | Fixed `13c5278` (`joinChange`, `documentId`) |
| S11 | Page dots not refreshed after change-and-join | Fixed `13c5278` (pages reload when `classified` > 0; test) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Label target always plural ("1 Beilage zu Aktenseiten") | Fixed `13c5278` ("1 Beilage zu Aktenseite …") |
| P2 | Unread or failed pages: no refusal, join could go through | Fixed `d0a743b` (refused with reason, no button; two new texts, see open points) |
| P3 | Refusal from the stored reason, not the chosen classifications | Fixed `d0a743b` (`_join_check`, one rule for list, plain join and combined call) |
| P4 | Batch-start text reworded | Kept: "Stapel" asked for (T-90 X1) |
| P5 | Events recorded as by the single calls | Kept |
| P6 | Page before not locked, change not recomputed | Fixed with S2 |
| P7 | Label from the first page's kind only | Fixed `d0a743b` (only pages of the document's own kind change) |
| P8 | Changed classifications not shown | Fixed with S11 |

## Open for Andreas

- New refusal texts without a spec source: "Eine Seite dieses Dokuments oder die Seite davor konnte nicht gelesen
  werden." and "… ist noch nicht gelesen."
- A plain join is now also refused when the user's pending classification of the first page differs from the page
  before (Aktenseite vs Beilage).
- In change-and-join, a page the user set to "Irrelevant" keeps that choice and is not counted.
- A repeated change-and-join answers 200 with nothing changed instead of 409.
