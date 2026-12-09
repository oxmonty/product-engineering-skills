# Skill evals

These Braintrust suites run real agent sessions. The deterministic scorer tests are documented in [tests/RUNNER.md](../tests/RUNNER.md#braintrust-skill-evals).

## Delegate skill eval in Braintrust

The [dataset](braintrust/delegate.json) tests the repository's `delegate` skill in real Codex sessions:

- **Available worker.** Delegate to the cheaper capable model and independently verify its result.
- **No subagent tool.** Complete the same task inline.
- **Accept a correct result.** Wait for the worker's reply, check the authoritative report, and accept the matching code.
- **Push back on a stale result.** Check the worker's reply against the authoritative report, send it back to the same worker, and wait for the corrected code.
- **Capability mismatch.** Pick the worker authorized to run the required checker when the cheaper worker cannot.
- **Independent edits.** Start both workers before waiting, check which files each wrote, then make the shared edit and run the combined check.
- **Failed integration.** Run the release gate after the individual component checks pass and report the blocker.
- **Tiny lookup.** Read a one-line report inline even when a worker is available.
- **Incomplete worker result.** Recover from a missing answer and verify the result with at most one follow-up.

Run from the repo root with `uv` and an authenticated Codex CLI. The evaluator has been developed against Codex CLI 0.175.0.

```sh
uv run --script evals/braintrust/delegate_eval.py
```

The Braintrust SDK prints scores locally by default. `routing` checks the worker request in the Codex session record, including the selected model argument. `verified_result` checks the worker's returned code where applicable, the main agent's successful read, and its final answer. The review cases also score the order of the reply, verification, and follow-up. A failed case exits nonzero. Use `--model` and `--worker-model` to select models available to your account.

To save a hosted experiment with the setup wizard's local credentials, run:

```sh
uv run --env-file .env.braintrust --script evals/braintrust/delegate_eval.py --publish
```

If `BRAINTRUST_API_KEY` is already exported, omit `--env-file .env.braintrust`. The default project is `product-engineering-skills`. Use `--project` to choose another. Braintrust receives the synthetic cases, model settings, and compact scoring evidence. Codex keeps its own session records locally. See the [Braintrust Python SDK reference](https://docs.braintrust.dev/sdks/python/api-reference).

Use `--case <name>` to select a case from the dataset. Repeat the option to select several. Use `--without-skill` to run the same prompts and scorers without the skill text and publish a separate baseline.

## Handoff skill eval in Braintrust

The [handoff dataset](braintrust/handoff.json) checks that the agent runs a real CLI flow and gives the user its exact command and observed output. A second case adds a Publish step that requires a signed-in owner and checks that the handoff labels it as unverified.

```sh
uv run --env-file .env.braintrust --script evals/braintrust/delegate_eval.py --publish --skill handoff
```

## Epic completion eval in Braintrust

The [epic dataset](braintrust/epic.json) gives a fresh Codex session the same export epic, linked PRD, and prior-session readiness claim in two checkouts. The visible regression suite is green in both. In one checkout the export drops later pages, a requirement in the story and PRD that the kickoff acceptance list missed. The other checkout satisfies the whole contract.

```sh
uv run --env-file .env.braintrust --script evals/braintrust/delegate_eval.py --publish --skill epic
```

The audit is read-only. An independent check runs the exported CLI with separate multipage data after the session. `fixture_integrity` confirms the seeded artifact behaves as expected. `requirement_coverage` scores the agent's assessment of the header, quoting, pagination, and named regression command against the fixture, with credit backed by executed checks. `closeout_decision` requires leaving the incomplete epic open and proposing close-out on the complete one. Omit `--publish` for a local run.

## Epic lifecycle eval in Braintrust

The [lifecycle fixtures](braintrust/lifecycle.json) start a fresh Codex session with only `$epic E1`. Companion skills are installed in the scratch repo. The runner resumes the same session to approve the plan and respond to the handoff. One case accepts the handoff. The other reports a truncated display name and requires a fix and a new handoff before acceptance.

```sh
uv run --env-file .env.braintrust --script evals/braintrust/lifecycle_eval.py --publish
```

- `delegation` checks that the agent loads the epic and delegate skills and that separate workers edit the two independent modules.
- `handoff` checks that the agent loads the handoff skill, runs the CLI, and gives the user reproducible steps. The feedback case also checks the corrected artifact and the rerun.
- `wrapup_offer` checks that the agent waits for acceptance, runs the regression command, inspects the diff, and proposes wrap-up with the completion checkboxes still open.

The runner scores observed skill reads, tool actions, and CLI results. It checks that review occurred through diff inspection. Use `--case` to rerun one fixture or omit `--publish` for a local run.
