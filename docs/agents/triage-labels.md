# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Labels are markers in square brackets in a `TASKS.md` entry; `wontfix` is set only by Andreas.

`ready-for-agent` is not written any more: the status markers replace it. A ticket cut from a grilled spec is
`[status: ready]`; a ticket whose spec is not grilled yet is `[status: new]`. When a skill says to apply
`ready-for-agent`, write `[status: ready]` instead (stages, gate and overrides: `issue-tracker.md`). The checker
reports `[ready-for-agent]` as a status written without `status:`.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use.

`[side-tool]` marks work whose code belongs in this repository outside the application source.
