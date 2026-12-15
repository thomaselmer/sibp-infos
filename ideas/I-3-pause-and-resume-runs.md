# I-3: Pause and resume runs

- **Status:** open, to be grilled with Andreas before anything is planned
- **Raised by:** Andreas, 2026-12-15, in the T-105 grilling (`docs/Remove_Files_Grilling.md`, round 3)
- **Related:** T-105 (removing a batch pauses it while the user decides, and needs a way to resume it), T-107 (waiting
  for a model that does not answer), T-44 (fair queues), `docs/Data_Model.md` "Cancel"

## Idea
Andreas: "this will also need the support of restarting a paused batch, with this functionality the system can maybe
even support start and resume of runs in general, note that as idea which needs grilling especially around enlarging
batches if paused and more is uploaded".

## Current state
- The source has no pause, resume or cancel of a run or batch (checked 2026-12-15, source `848ee0b`).
- `docs/Data_Model.md` describes "Cancel": the pool is cleared and the orchestrator adds nothing new; no cancel of
  single jobs (Andreas, 2026-11-17).
- A batch is formed when "Verarbeitung starten" is pressed; files that become ready later wait for the next one.

## Open questions
- Files uploaded while a batch is paused: do they enlarge the paused batch or form the next one? (named by Andreas)
- What is paused: a batch, a run, or the whole project?
- How do pause and "Cancel" relate: two actions or one?
