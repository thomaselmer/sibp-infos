# Waiting changes findable (T-70)

Status: ticketed — grilled (docs/Waiting_Changes.md, Andreas 2026-12-08)

Spec for T-70 `[ready-for-agent]`. Decisions: grilling with Andreas on 2026-12-07 (entry T-70 in `TASKS.md`).
Terms: `GLOSSARY.md` (correction, waiting change, waiting mark, apply changes). Builds on T-46 to T-51 (tree, dots,
corrections, apply) and T-54 ("Ohne Dokument").

## Problem Statement

On the processing page a user corrects a page's classification, applies it, and then sets the page back to
"Vorschlag". The page now waits for "Änderungen anwenden", and the apply button counts it, but nothing in the tree
shows which page it is: the tree marks only pages that carry the user's choice, and the page no longer does. The
user cannot find the waiting change without opening page after page. The same will happen with border changes
(T-55).

## Solution

Every page with a waiting change shows a waiting mark (a clock) on its classification dot, independent of the user
mark. Every node above it (batch, folder, file, document) shows a waiting count with the clock while it is above
zero, beside the existing count of pages the user changed. Next to the apply button a small link "N wartend ·
anzeigen" opens every node that holds waiting changes, so the marked pages are in view. Both views of the tree
(Upload and Dokumente) do this; in the Dokumente view pages without a document are listed under "Ohne Dokument"
(T-54).

## User Stories

1. As a user, I want a page with a waiting change to show a waiting mark, so that I can see which pages "Änderungen
   anwenden" will hand to processing.
2. As a user, I want the waiting mark also on a page I set back to "Vorschlag" after applying, so that undoing an
   applied change is visible too.
3. As a user, I want the waiting mark and the user mark to be independent, so that a page can show that it carries
   my choice, that it waits, both, or neither.
4. As a user, I want the waiting mark's tooltip and accessible label to say "Wartet auf „Änderungen anwenden“", so
   that I understand it without guessing.
5. As a user, I want every node above a waiting page to show how many waiting changes it holds, so that I can follow
   the counts down to the page.
6. As a user, I want the waiting count only while it is above zero, so that the tree stays quiet when nothing waits.
7. As a user, I want the count of pages I changed to stay as it is beside the waiting count, so that I still see my
   work after applying.
8. As a user, I want a link "N wartend · anzeigen" next to the apply button, so that I can find the waiting pages
   without applying them.
9. As a user, I want that link to open every node that holds waiting changes, so that the marked pages are in view
   at once.
10. As a user, I want the link to leave nodes without waiting changes as they are, so that the tree does not fill
    with pages I do not need.
11. As a user, I want the apply button to keep its count and behaviour, so that applying works as before.
12. As a user, I want the marks and counts in the Upload view, so that I find waiting pages by upload folder and file.
13. As a user, I want the marks and counts in the Dokumente view, including pages under "Ohne Dokument", so that I
    find waiting pages where I work with documents.
14. As a user, I want marks and counts to update when I change, undo or apply, so that what I see matches the state.
15. As a user, I want the waiting mark gone from a page once its change is applied, so that applied changes stop
    looking open.
16. As a user, I want the waiting mark gone when I undo a change before applying it, so that nothing shows as waiting
    when nothing will be applied.
17. As a user, I want the waiting mark and count to work on a phone and with a screen reader, so that I can check
    on the go and without seeing the icons.
18. As a user, I want the same waiting mark and count for border changes later (T-55), so that every kind of change
    is found the same way.

## Implementation Decisions

- **API, tree in both shapes:** every node of the Upload tree (batch, folder, file) and every batch and document of
  the Dokumente tree carries a waiting count beside the existing count of changed pages; it counts the pages below
  whose waiting mark is set. "Ohne Dokument" (T-54) carries its count like a document. The page items keep their
  waiting mark as today. The tree's revision string already includes the waiting mark, so changes reach the browser.
- **Attachments (amended 2026-12-08, Andreas):** a main document's count of changed pages and its waiting count
  include its attachments, so every node above a waiting page counts it in the Dokumente view too; the batch adds up
  only its top-level documents and "Ohne Dokument".
- **Scrolling (added 2026-12-08, Andreas):** "N wartend · anzeigen" also scrolls the "Seiten" card into view.
- **Page dot:** shows the waiting mark (clock) whenever the page's waiting mark is set, independent of the user mark;
  tooltip and accessible label "Wartet auf „Änderungen anwenden“", combined with the existing label.
- **Node counts:** the existing count of changed pages stays; a waiting count with the clock and the label
  "N Seiten warten auf „Änderungen anwenden“" shows only while above zero.
- **Showing waiting pages:** a link "N wartend · anzeigen" beside the apply button, shown while the count of waiting
  changes is above zero (the same number as the button). It opens every node with a waiting count above zero, in the
  view the user is in; it closes nothing.
- **Open state of nodes:** lifted out of the single node so the page can open nodes; opening and closing by hand
  behave as before.
- **Kinds of change:** the waiting count and mark are not tied to classification; T-55 adds border changes to the
  same count and mark.
- No new event, no change to "Änderungen anwenden" itself.

## Testing Decisions

- Good tests check what the user and the API's callers see, not component state or query shapes.
- **Seam 1, API:** the tree in both shapes with made-up projects: correct a page, apply, set it back to
  "Vorschlag": the page counts as waiting on every node and document above it; undoing before applying counts
  nothing; applying clears the counts; "Ohne Dokument" counts its pages. Prior art: the processing tree integration
  tests.
- **Seam 2, processing page:** component tests with Mock Service Worker: the clock on a waiting page with and
  without the user mark; counts only above zero; the link opens exactly the nodes with waiting changes, in both
  views; the apply button unchanged; accessible labels. Prior art: the processing page tests.
- Made-up data only.

## Out of Scope

- Border changes (T-55 adds them to the same count and mark).
- A separate list or filter of waiting pages.
- Changing how "Änderungen anwenden" works or what it counts.
- Corrections kept through resets (T-62).

## Further Notes

- Blocked by T-54, so the Dokumente view can show waiting pages without a document.
- Work in worktrees of their own on branches from `andreas`; no AI material or reference to this repository in the
  submodule's files or commits.
