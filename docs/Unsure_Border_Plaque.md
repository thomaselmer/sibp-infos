# Unsure border: plaque between documents, "Passt"

Acceptance finding on T-92/T-93 (Andreas on dev, 2026-12-14): "Grenze bitte prüfen" sits on one document and cannot
be cleared. Settled in a grilling on 2026-12-14 and built as a fix-now item of T-93 (first registered as T-106,
taken back under the findings rule, ADR-global-0032).

Fact (code): only borders where the app starts a document with a score below `border.unsure_below` are marked; each
mark lies between two document rows of one batch; batch starts are fixed and never unsure.

| # | Decision | Andreas |
|---|---|---|
| 0 | Confirming an unsure border stores a border correction with the app's value; it survives resets and reruns; "Vorschlag" takes it back | "a yes" |
| 1 | No extra row (it doubles the list length): the line between the two document rows turns gold and a plaque "Grenze prüfen" sits on it, half in each row, in the Zustand column | "i dont like that … it doubles list length", then "a" |
| 2 | The document rows lose the gold edge and "Grenze bitte prüfen"; only the plaque remains | "2 yes" |
| 3 | The plaque opens a menu (arrow keys like the other menus): "Passt – hier beginnt ein neues Dokument" and "Zusammenführen" (as "Mit vorigem zusammenführen", same refusals and change-and-join offers) | "3 yes" |
| 4 | "Passt" takes effect at once (no waiting mark, no apply); plaque and gold line go. "Zusammenführen" waits for apply as today; meanwhile the line stays gold and the plaque shows the clock | "4 yes" |
| 5 | After "Passt" the lower document shows the chip "Ihre Trennung" when open; "Trennung: Vorschlag (…)" brings the plaque back; right after the click a short "Rückgängig" sits where the plaque was (this page view only) | "5 yes" |
| 6 | No mark in the page strip; the plaque on the document's edge is enough | "6 yes" |
| 7 | A border to a folded Beilage: the badge turns gold, "Beilage · Grenze prüfen", and opens the same menu; when the document is open the plaque sits on the line between document and Beilage and the badge is normal | "7 i think thats a little too subtle" (gold dot), then "a" |
| 8 | Below 860 px (rows become cards, no Zustand column) the plaque sits at the right on the line between the cards, 44 px hit area | "8 yes" |

## Review of the build (2026-12-14)

Sorted (Andreas 2026-12-14: "yes"): 12 fix now (1–8, 10, 11, 13, 14), 2 kept by decision: 9 b — the chip "Ihre
Trennung" shows on closed rows too, as the other chips; 12 a — a confirmation is a user split and moves past a page
that becomes irrelevant. Fact found: the border between a document and its first Beilage, and a batch start, are fixed
and never unsure; the folded-Beilage badge applies only between two Beilagen of one document.

## After the first look on dev (2026-12-14)

Broken layout seen by Andreas ("are you kidding?"): the open menu lay under the next plaque, menu items wrapped,
"Rückgängig" floated beside the chip; the plaque had never been looked at in a browser before the push. Wording
decided: a confirmed border's chip reads "Bestätigt" and its menu "Bestätigung zurücknehmen" instead of
"Ihre Trennung" / "Trennung: Vorschlag (Trennung)" (Andreas: "yes, build Bestätigt and Bestätigung zurücknehmen").

## Border menu wording (2026-12-14)

The reset entry "Trennung: Vorschlag (Trennung)" (kind name equal to the value, seen after a join) is replaced. Andreas
asked for "short but informative texts", rejected word variants, liked the approach "choose a state, as in the
classification menu" ("i like 1 best but still would like some symbols mixed in") and accepted ("yes"):

- Icons the app already uses: ⤒ (join button icon) = together, ┃ (gold split line) = split, person icon = the user's;
  new: ✦ marks the app's suggestion.
- User's join where the app splits: chip "👤 ⤒ Zusammen"; menu "✓ ⤒ Zusammen" / "┃ Getrennt ✦ Vorschlag".
- User's split where the app joins: chip "👤 ┃ Getrennt"; menu "✓ ┃ Getrennt" / "⤒ Zusammen ✦ Vorschlag".
- Confirmed unsure split: chip "👤 ┃ Bestätigt"; menu "✓ ┃ Getrennt · bestätigt" / "↺ Bestätigung zurücknehmen".
- Classification menu the same way: "Aktenseite ✦ Vorschlag" instead of "Aktenseite · Vorschlag"; the separate entry
  "Einstufung: Vorschlag (X)" goes, choosing the marked entry restores the suggestion.
- The strip's gap mark uses the chip's text as tooltip and accessible name.

## Closed batches (2026-12-15)

Batches in "Dokumente" fold again, collapsed at the start, as decided for T-21 ("this was grilled sometime already").
A closed batch shows a gold pill "n Grenzen prüfen" when unsure borders lie inside; a click opens the batch
(Andreas: "yes show unsure borders on a closed batch"). Other batch-level summaries stay open (Review_T92 P1).

## Final review of the border UI branch (2026-12-15)

All cases of the border UI are permanent Playwright tests (Andreas: "i want every case tested before you present another
solution to me"). Final review sorted (Andreas: "ok"): 7 fix now (README, re-renders of the whole list on a save, the API
states a confirmation, duplicate CSS, first view without flicker and one shared hook, `menuitemradio`, e2e waits ignore
endless animations), 1 drop (closing a batch drops an open "Rückgängig"), and the first view of "Dokumente": all batches
closed at the start, as decided for T-21.

## Confirmation after a rerun (2026-12-15)

A confirmation holds while the app still makes its split and the border is still unsure. When a rerun keeps the app's
split but makes it sure, the confirmation reads as the user's split, "Getrennt" (Andreas: "getrennt wie gebaut").

## Decision 4 changed (2026-12-15)

After "Zusammenführen" on an unsure border, the gold pill and gold line go at once; the border shows the user's choice
as a waiting join (chip "👤 🕐 ⤒ Zusammen") with "Rückgängig", as after "Passt". Gold means "still to decide", a chip
means "decided" (Andreas, on dev: "for combine it does not look that good and the decision pill stays"; proposal: "yes").

## Border decisions live on the border (2026-12-15)

Andreas on dev, image of a "Bestätigt" chip in the row above the next plaque: "there are 4 cases … an unsure border
which is either settled or combined, as well as both cases either applied or pending changes". Decided:

1. "Passt" waits for apply like "Zusammenführen" (replaces the "at once" of decision 4). Andreas: "yes let it wait,
   this leaves a possibility for unsure borders still open for future jobs".
2. While waiting, the pill stays on the line: neutral, with the clock and the choice ("🕐 ┃ Getrennt" /
   "🕐 ⤒ Zusammen"); the line stays thin gold; a click opens "Getrennt" / "Zusammen" and "↺ Zurücknehmen". No separate
   "Rückgängig", no border chips in the Zustand column. ("2 yes")
3. Applied split: the pill stays on the line, grey, "✓ Getrennt"; its menu offers "Zusammen" (waits again). ("3 yes")
4. Applied join: the pill moves inward, onto the gap between the two pages in the open document's strip, grey,
   "✓ ⤒ Zusammen"; its menu offers "Getrennt" (waits again); not shown while the document is closed. ("4 yes")
5. The same for borders the app drew as sure and the user changed, but told apart by tone: a resolved unsure border in
   a silent grey; a decision of the user's alone, with no evidence behind it, stays gold. Andreas: "yes but maybe let
   them look slightly different to still be able to tell hard user decisions apart maybe a uncertain border resolved
   in a silent tone like the grey and if its only the users decision with no evidence behind it maybe keep it gold".

## Back to the app's decision, reading direction (2026-12-15)

Andreas on dev: "also theres no way back to the apps decision" and "id like the vertical pills being written from
bottom to top (180 deg rotation)". Built, and confirmed with "ok":

1. Every pill with a user decision offers "↺ Entscheidung aufheben"; it removes the user's border.
2. Removing it waits for apply only when the applied grouping differs from the app's. When nothing changes in the
   documents (an applied "Passt" on a split the app drew too), it applies at once and "Grenze prüfen" returns.
3. "↺ Zurücknehmen" stays only for a change that waits on a border applied before; it returns to that border.
4. On a sure border, while the user's decision stands, the menu notes "Vorschlag der App: Getrennt" instead of the
   app's own entry. While its removal waits, the app's entry is back, checked and marked "✦ Vorschlag", with no
   note (Andreas: "leave it as is").
5. The pill in the page strip reads bottom to top (rotated 180°), solid, with readable contrast.
