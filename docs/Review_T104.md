# Code review: T-104, group "Abgebrochen (n)"

Date: 2026-12-16, finished 2026-12-17. Two axes, run separately (skill `code-review`). Source: `85007b2..9ee8369` (reviewed), fixes
`9ee8369..e07c9a5`, checked by a fresh reviewer; its findings fixed in `e07c9a5..8a78419`. Documents: Architecture v53. `scripts/checks.sh` green at `8a78419` (unit 245, integration 347 passed and 1 skipped,
frontend 339), whole Playwright suite 70 passed. Seen in a browser on the local e2e stack (made-up data) at 1280
and 390 px, light and dark, menus open. Spec: `docs/Remove_Files.md`, ticket T-104. All four criteria met.

## Standards

| # | Finding | Outcome |
|---|---|---|
| S1 | Three texts still described the clearing or the old groups (`give_up_uploads`, `TreeNode`, the reload rule) | Fixed |
| S2 | `_UNSTARTED_GROUPS` holds broken-off files too; the group was chosen by the status text | Fixed: `_GROUPS_WITHOUT_BATCH`, chosen with `is_abandoned` |
| S3 | `GLOSSARY.md` had no term for these files | Added: "Broken-off file (abgebrochen)" |
| S4 | The test of the lock order no longer checked that both files stay | Fixed |
| S5 | The end-to-end check of the pill never showed the new group | Fixed: it opens the group, with its hint |
| S6 | `Data_Model.md` changed without a new version | Not changed: no table or rule of the model changed, only a sentence that had become wrong; the change itself is in Architecture v53 |
| S7 | `isBrokenOff` is asked four times in `UploadTree.tsx` | Not changed: four different small things of one row |
| S8 | Some frontend tests of T-110 still put broken-off files below "Noch nicht gestartet" | Not changed: they test the removal, which works the same in both groups |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | A removal in another tab did not reach open pages; "Alle entfernen" there was then refused | Fixed: the status counts broken-off files |
| P2 | Since the files now stay, one that goes on by itself after others took its storage put the project over its limit | Fixed: it counts again only while there is room, otherwise it stays in the group with the reason |
| P3 | The hint did not help with files from a folder: chosen singly they count as new files | Fixed in the words: "dieselben Dateien oder Ordner". How files are matched is unchanged |

## Choices left open by the spec

- Inside the group the files stand below their uploads and folders, as in "Noch nicht gestartet", so the user sees what
  to choose again.
- "Alle entfernen" is the entry of the group's "…" menu, like "Entfernen" of every other row.
- The hint stands beside the group's name, so it shows while the group is closed.
## Check of the fixes

| # | Finding | Outcome |
|---|---|---|
| N1 | A file given up while the api checked it could still pass the storage limit, since "now" was taken before the check | Fixed, with a test: making a file ready takes the project's lock after the check and looks then |
| N2 | The same in the report "alive" | Fixed |
| N3 | Wording of the lock rule and of `lost`; the new count optional in the frontend's type | Fixed |

## Noted

- Folders are matched by path: a file from a broken-off folder that is chosen singly forms a new upload, and the old row
  stays until it is removed.
- A tab that is sending files itself sees changes of other tabs in the group only at its next arrival or at the end, as
  before.
- `Architecture.html` (v53): the artifact was updated on 2026-12-17.
