# paragraph82b

Supports certified offices, inspectors and companies through the recurring §82b review in Austria. This repository
holds the concept, the decisions and the project documents; the application sources are in the submodule
`the-real-and-final-paragraph82b/`.

## Task list checks

`TASKS.md` is the task list. It lies on the branch `tracker`, together with `TASKS_Done.md`, `tracker.toml` and the
tooling `tools/tracker/`; no working branch holds them. Check it out once beside your clone, from its top level
(`<clone>`: the folder name of your clone):

```
git worktree add ../<clone>-tracker tracker
```

Every worktree of the clone reads that one folder. Tickets are changed with
`python3 ../<clone>-tracker/tools/tracker/task.py <command>` (`--help` lists the commands), which commits each change
on `tracker` and pushes it. You may edit the folder by hand; commit your edits there before the next `task.py` call.

`tools/tracker/` checks the list: stale or missing `Blocked by` edges, status markers, specs that are not grilled; lines
over 300 characters only give a warning. Hooks can refuse an agent start for a ticket that is not ready, a merge while a
merged ticket is not reviewed or that brings in commits its review did not cover, an agent's own writes into the tracker
folder and pushes of other work to the branch `tracker`, and a commit that adds a task file to a working branch. Your
own commands in a terminal meet only the last one. Rules and what to do after a refusal: `docs/agents/issue-tracker.md`.

The hooks are optional and off until you switch them on for your clone. From the top level of your clone (or any
of its worktrees) run once:

```
python3 ../<clone>-tracker/tools/tracker/install.py .
```

This writes only personal or git-ignored files, so `git status` stays clean: `.claude/settings.local.json` and
`.codex/config.toml` (hooks for Claude Code and Codex, listed in the clone's `info/exclude`) and a pre-commit hook in
the clone's shared git hooks folder, which every worktree of the clone uses. The hooks run the tracker folder's
copy. The command is safe to repeat. It leaves `core.hooksPath` alone; if that is set for your clone, the command
tells you which call to add to the hook there by hand.

Codex runs a new or changed hook only after you trust it: open `/hooks` in Codex and trust the hooks of
`.codex/config.toml`.

Without the install, run the check by hand: `python3 ../<clone>-tracker/tools/tracker/check_tasks.py`.

## Prototype screenshots

`tools/prototype_render/` renders design-canvas prototypes locally and screenshots them at desktop and phone width,
light and dark; see its `README.md`.
