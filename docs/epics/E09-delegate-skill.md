# E9: delegate skill

Bounded work goes to the lowest-cost capable worker available in the current harness, with verification in the main agent. → [delegate](../plans/2026-07-15-prd.md#delegate)

## Stories

- [x] Tier-selection rules and verify-by-owner discipline as a full skill
- [x] Placeholder skill replaced with a delegation workflow

## Acceptance criteria

- An authorized worker is selected from available models or configured agent profiles based on the task's required capability, access, and cost.
- Model selection uses the harness's supported controls. Work runs inline when no suitable worker can be identified.
- Parallel writers have disjoint file ownership and the main agent verifies each result before integration.
- A revision brief identifies the mismatch, names the authoritative source, and replaces stale instructions. The main agent verifies fresh evidence before accepting the correction.

## Exit criteria

- Artifact: `skills/delegate` in the released bundle
- Regression: local CI plus the [delegate evals](../../evals/README.md#delegate-skill-eval-in-braintrust) for worker routing, verification, and revision
- Demo: a fan-out session with labeled workers and main-agent review of the results
