# E8: handoff skill

Every shipped epic gets a runnable flow the user can try and give feedback on. → [handoff](../plans/2026-07-15-prd.md#handoff)

## Stories

- [x] Reads the intended workflow and actual build state to produce runnable steps
- [x] Placeholder skill replaced with a runnable workflow

## Acceptance criteria

- `/handoff` runs one flow from the epic's exit criteria against the current artifact.
- It gives the user prerequisites, exact steps, expected results, and any verification gaps.
- In-scope feedback is reproduced where possible and affected steps are run again after a change.
- `/epic` presents the handoff and `/wrap-up` reuses it when writing up the same artifact.

## Exit criteria

- Artifact: `skills/handoff` in the released bundle
- Regression: local CI and bundle checks. Exercise both a runnable flow and a human-only step, then report a mismatch and verify that the changed step is rerun.
- Demo: follow the Try it yourself steps for a finished epic
