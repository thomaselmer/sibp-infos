# paragraph82b — agent guide

Supports certified offices, inspectors (Prüfer) and companies through the recurring §82b review
(wiederkehrende Prüfung) in Austria. This repository holds the concept, the decisions and the project documents;
the application sources live in the submodule `the-real-and-final-paragraph82b/`.

This file states the rules for agents completely. Decisions with background are in `decisions/`.

## Layout
| Path | Content |
|---|---|
| `infos/` | Thomas's concept — see "Concept area" below |
| `decisions/` | ADRs `ADR-paragraph-82b-NNNN` |
| `docs/` | Project documents: `Architecture.md` (software architecture), `Data_Model.md` (data model), `Job_Graph.md` (how the scheduling core links jobs); final result only; the matching `.html` (`Architecture.html`, `Data_Model.html`) shows the history of versions and changes and is published as an artifact; `Job_Graph.html` shows the same diagrams as `Job_Graph.md`, published as an artifact; `docs/agents/` maps the agent skills onto this repository |
| `ideas/` | Ideas `I-<n>` that need further thought before they become a task |
| `GLOSSARY.md` | Terms of the domain and the processing, each mapped to its concept term |
| `TASKS.md` | Open work, on the branch `tracker` in `../paragraph_82b-tracker` (see "Tasks") |
| `the-real-and-final-paragraph82b/` | Application sources (submodule) |

## Concept area `infos/`
- `infos/CLAUDE.md` governs all work in `infos/` and takes precedence there over this file: session start,
  planning phase, one focus per session, IDs (`D`, `V`, `A`, `P`) instead of paths, frontmatter, filing rules,
  handover, and the protection rule for that file.
- Thomas decides the content of the concept. Agents mark proposals as such until Thomas confirms them.
- Files in `infos/` are German and keep their own structure and naming; the rules in this file about language,
  file names and ADRs do not apply there.
- Never change files in `infos/` as a side effect of other work.

## Core rules
1. **Never invent.** Do not make up facts, requirements, names, paths, versions, APIs, behaviour or decisions.
   If information is missing, look it up in `infos/`, `decisions/` and `docs/`; if it is still missing, ask.
2. **Suggest, people decide.** Unclear decisions get options labelled `Suggestion:` with trade-offs; a suggestion
   is never treated as fact. Only people accept decisions; agents write ADRs only as `Proposed`.
3. **No AI material in the source submodule.** `the-real-and-final-paragraph82b/` holds only product artifacts —
   what would be there if no AI had been used. No AI instruction files, plans or notes, and no trace of AI tools,
   this repository's ADR IDs or its paths in files, commit messages, branch names, PR descriptions or code
   comments there. Exception: a `Co-Authored-By` line naming the AI model in a commit message is allowed. Keep its
   README and other product artifacts consistent in the same task.
4. **One source of truth.** Agent instructions live in `AGENTS.md` files; tool-specific files (e.g. `CLAUDE.md`)
   only point to them. Exception: `infos/CLAUDE.md`, which stays as it is.
5. **English** for all files outside `infos/`.
6. **Confidential data.** All data of this project is confidential. Never write secrets (passwords, tokens, keys,
   connection strings), real personal, customer or financial data, or excerpts from real documents or databases
   into any file, commit or external service. Refer to them by name instead (e.g. "see variable `DB_URL`").
   Examples and tests use made-up data; golden dataset comparisons run locally, and their data stays outside Git
   (`docs/Architecture.md`, section 11). When unsure, ask.
7. **Local development only.** Agents develop and test only locally; they do not change, deploy to or query shared
   or live environments.
8. **Engineering quality.**
   - No duplication: search for existing implementations and reuse them; report duplication you find.
   - Use the most efficient and suitable algorithms, data structures and methods (no N+1 queries, no needless
     re-computation, requests or re-renders).
   - No unintended side effects: check the coupled parts of a change and name them in the completion report.
   - User experience first: fast, smooth, with clear loading, empty and error states. A change that degrades UX
     or performance is not complete.

## Git
- Only people commit on `dev` and `main`. Each person has a branch of their own (e.g. `andreas`), created from
  `dev`, and is responsible for it (ADR-paragraph-82b-0002).
- Agents work on the branch of the person they work for, or on feature branches created from it. Push, merge and
  commit attribution follow that person's choice; ask them when it is not known.
- Never commit to `dev`, `main` or another person's branch.
- The source submodule follows the same Git rules (`dev` from `main`, personal branches from `dev`).
- Each agent session works in a git worktree of its own, for this repository and for the submodule; the main
  checkouts belong to the person. Stage only your own changes: other sessions may have open work in the same files.
- Before a deployment-triggering push, inspect the entire outgoing commit range and diff against the destination;
  show the person all included work and coupled changes before they approve the push.
- A push of `andreas` in the submodule deploys to dev (`.github/workflows/deploy-dev.yaml`): push it only when the
  person says so.
- Finished work stays on its own branch until the person approves the push of `andreas` in the submodule; then
  fast-forward or merge and push in one go. The approval names the commit range; when the range has grown since, show
  it again. Tell other sessions working on `andreas` before moving it.

## Architecture
- Modular monolith: one Python codebase, run as the processes `api`, `orchestrator` and `worker`; modules use
  each other only through their public interfaces (ADR-paragraph-82b-0004).
- Event-driven job pool, not a pipeline; any stage can be reset by invalidating its jobs (ADR-paragraph-82b-0003).
- Hosting: containers with Docker Compose on rented servers of a European provider or the company's own hardware;
  environments local, dev, prod (ADR-paragraph-82b-0005).
- AI: model configurable per job type (start: OpenAI API); flows with LangChain and LangGraph inside the worker
  (ADR-paragraph-82b-0006).
- Runtime: orchestrator processes host one engine per project; Redis carries jobs and results; workers use object
  storage, never the database (ADR-paragraph-82b-0007).
- Tenants: shared schema, the project is the unit of separation (Row Level Security on project access)
  (ADR-paragraph-82b-0008).
- Testing: the golden dataset lives on a shared Alpsoft drive (path from an environment variable), never in Git;
  side tools outside the source check it; every error found becomes a test first, then a fix (`docs/Architecture.md`, section 11).
- Details: `docs/Architecture.md`.

## Decisions (ADRs)
- **Threshold:** an ADR only when a decision is hard to reverse, would surprise a reader without context, and
  resulted from a real trade-off. Other decisions change this file or a document directly after a person approves
  them; the reason goes into the commit message.
- **New ADR:** next free number (never reused), file `decisions/ADR-paragraph-82b-NNNN-<short-kebab-title>.md` with
  the sections Status, Date, Decided by, Context, Decision, Alternatives considered, Consequences. Write only what is
  known; unknown parts stay `TBD — ask`. Status `Proposed`.
- **Change an accepted ADR:** typo → fix; amendment → edit and add `(amended <YYYY-MM-DD>)` where it changed;
  replacement → new ADR with `Replaces: <old ID>`, old one archived; no longer valid → archive. Archive =
  move to `decisions/history/` with status `Archived <YYYY-MM-DD>; was Accepted`.

## Tasks
Tasks are tracked in `TASKS.md` (sections In progress, Blocked, Open, Done). Open concept questions stay in
`infos/` under its own rules.

**Where tickets live.** `TASKS.md`, `TASKS_Done.md`, `tracker.toml` and `tools/tracker/` lie on the branch `tracker`,
checked out once in `../paragraph_82b-tracker` beside the main checkout (`<checkout>-tracker`); working branches hold
none of them. Every worktree reads that one folder. Change tickets only with
`python3 ../paragraph_82b-tracker/tools/tracker/task.py <command>` (`task.py --help`); each change is committed
there and pushed at once. Never edit, stage or commit in the tracker folder yourself; when `task.py` names
uncommitted hand edits there, stop and tell Andreas or Thomas. Specs keep no status line: the spec's status is a
`[spec: …]` marker in its tracker entry, and its tickets name that entry with `Spec: T-<n>`.
1. **Start.** Clarify the goal and how to tell it is done; ask if unclear. Add the task to **In progress**:
   `task.py add T- "<title>"`, then `task.py claim <id>` (`- [ ] T-<n> <title> — started <YYYY-MM-DD>`; IDs
   sequential, never reused).
2. **Blocked** on an answer → `task.py line <id> "<the exact question>"`, `task.py move <id> Blocked`.
3. **Pause.** Leave it in **In progress** with one indented `Next:` line (`task.py line <id> "Next: …"`). Entries
   stay short; longer material goes into a document in `docs/` linked from the entry.
4. **Finish.** See below, then `task.py close <id> "<one-line outcome>"` (the Done line
   `- [x] T-<n> <title> — done <YYYY-MM-DD> — <one-line outcome>`; it keeps the last 10 Done entries).

Core rules of the tracker (full text, commands, status markers and what to do after a refusal:
`docs/agents/issue-tracker.md`):
- **Claim:** move the entry to **In progress**, drop its done blockers from `Blocked by`; no open blocker.
- **Close:** `task.py close` clears the ID from every `Blocked by` in the same commit as the Done line.
- **Parent:** a parent entry does not repeat the state of its children.
- **Edges** only as `Blocked by: T-<n>`; keep each `TASKS.md` line within 300 characters (longer ones
  only warn; shorten them with `task.py reword`).
- **Status:** a ticket cut from a spec carries one marker `[status: new|ready|merged|reviewed|accepted ...]`,
  forward only (`task.py status`); `ready` or later needs a grilled spec entry. Only Andreas or Thomas accept a
  ticket or write an override, in their own words. A ticket is started only when it is `ready` or later; otherwise report to them.
- **Merge:** no `git merge` while a merged ticket on the branch is not `reviewed`.

## Finishing a task
- Verify the result against the goal; report what was checked and which parts are coupled.
- Run `git status` in this repository and in the submodule; report any AI material in the submodule.
- Decisions above the threshold → ADR as `Proposed`; others are approved by a person in chat.

## Tech stack
Python/FastAPI, SQLAlchemy, Next.js/TypeScript, PostgreSQL with pgvector. Details follow in the submodule.

## Agent skills

### Skill flow (fixed)

Work follows the skills' main flow: decisions are grilled (`grilling` with `domain-modeling`), never asked in ad-hoc
question dialogs; then `to-spec`, `to-tickets`, `implement` with `tdd`, `code-review` and `retro`, as the size of the
work calls for. A step is left out only when the person the agent works for explicitly says so; record their words in
the task entry.

- Before each grilling round, look up every noun of the round's questions in `GLOSSARY.md`, `docs/Data_Model.md` and
  `decisions/`, and in the source code on the person's branch (`andreas` for Andreas), not the main checkout; correct
  the questions where the model or the code already decides.

- Before replacing an earlier spec or implementation, compare its documented decisions and relevant changes in
  other worktrees with the new spec. Carry forward relevant accepted decisions unless superseded; flag omissions or
  conflicts. Do not copy another session's edits or treat an uncommitted proposal as accepted.
- Before specifying developer or evaluation work, identify its actor, destination, dependencies and whether ordinary
  product users need it. Settle the product-versus-side-tool boundary with the person before ticketing.
- Before a deployment-triggering push, run `scripts/checks.sh` in the source submodule: the deployment workflow's
  checks, without the host's `.env`, on test services of their own.
- Before asking to push a visible UI change, look at screenshots of every changed state on the local e2e stack
  (`frontend/e2e/stack.sh`, made-up data) at 1280 and 390 px, menus open, and say in the question that you did. In a
  code review, a UI change not seen in a browser is an open finding.
- Before building a control with several states, grill a state table (each state, how it looks, what leads out of it,
  the way back) and show it as a clickable prototype (`prototype`).

### Project skills

- `apple-design` (vendor `emilkowalski`, kept in ai-workspace under `projects/finance-app/skills/emilkowalski/`): for UI
  design and redesign work (Andreas, 2026-12-14).

### Issue tracker

Tasks in `TASKS.md` on the branch `tracker` are the issue tracker; no GitHub issues or pull requests. See
`docs/agents/issue-tracker.md`.

### Triage labels

The five default roles, written as markers in a task entry. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` at the root, ADRs in `decisions/`. See `docs/agents/domain.md`.

## Related
The earlier module prototype (`AlpsoftGmbH/paragraph_82b`) serves only as reference for concepts and comparison.
