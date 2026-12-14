# paragraph82b

Supports certified offices, inspectors and companies through the recurring §82b review in Austria. This repository
holds the concept, the decisions and the project documents; the application sources are in the submodule
`the-real-and-final-paragraph82b/`.

## Task list checks

`TASKS.md` is the task list. `tools/tracker/` checks it: stale or missing `Blocked by` edges, status markers,
specs that are not grilled, lines over 300 characters. Hooks can refuse a commit with errors in the list, an agent
start for a ticket that is not ready, and a merge while a merged ticket is not reviewed. Rules and refusals:
`docs/agents/issue-tracker.md`.

The hooks are optional and off until you switch them on for your clone. From the top level of your clone (or any
of its worktrees) run once:

```
python3 tools/tracker/install.py .
```

This writes only personal or git-ignored files, so `git status` stays clean: `.claude/settings.local.json` and
`.codex/config.toml` (hooks for Claude Code and Codex, listed in the clone's `info/exclude`) and a pre-commit hook in
the clone's shared git hooks folder, which every worktree of the clone uses. The command is safe to repeat. It
leaves `core.hooksPath` alone; if that is set for your clone, the command tells you which call to add to the
hook there by hand.

Codex runs a new or changed hook only after you trust it: open `/hooks` in Codex and trust the hooks of
`.codex/config.toml`.

Without the install, run the check by hand: `python3 tools/tracker/check_tasks.py`.

## Prototype screenshots

`tools/prototype_render/` renders design-canvas prototypes locally and screenshots them at desktop and phone width,
light and dark; see its `README.md`.
