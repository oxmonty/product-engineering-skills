# Create-mode eval runner

How to run a golden brief through create mode and score it. Dev-time and manual:
the roles are agents you dispatch (Claude Code's Agent tool, or any Agent-Skills
harness), not installed runtime. Automating this in CI is deliberately deferred
(see the roadmap's Future items).

## Roles

- **Player** — given one `briefs/<brief>.md`, answers the skill-runner one
  question at a time, in persona. Defaults to the recommended option; deviates
  only where the brief's `## Answers` says. Never volunteers unasked information
  and never sees `## Expect`. It is standing in for a real user.
- **Skill-runner** — given `../skills/mvp/` and an empty scratch working
  directory, runs create mode: surveys (the dir is empty), interviews one
  decision per turn, drafts as it goes, synthesizes the roadmap last, and writes
  `ROADMAP.md` + `docs/plans/<date>-prd.md`. It knows only what the player tells
  it. Structured question widgets are unavailable to a subagent, so it uses the
  plain-text one-question path — which is exactly the portable path to exercise.
- **Judge** — scores the result (below).

## Loop

For each brief, in a fresh scratch dir:

1. Prompt the skill-runner for its next single question (or its final documents).
2. Relay that question to the player; relay the player's answer back.
3. Append both to `transcripts/<brief>.md`.
4. Repeat until the skill-runner emits the documents.

## Judge

Mechanical (deterministic):

```sh
scripts/check-doc.sh <scratch>/ROADMAP.md <scratch>/docs/plans/*.md
tests/expect/per-brief.sh <brief> <scratch>
```

Qualitative: dispatch a fresh judge agent with `transcripts/<brief>.md` and
`judge-rubric.md`; it returns pass/fail per rubric item with quoted evidence.

## Report

Fill one row per brief and paste the table into the release notes.

| Brief   | check-doc | per-brief | transcript quality |
|---------|-----------|-----------|--------------------|
| cli     |           |           |                    |
| api     |           |           |                    |
| library |           |           |                    |

Commit each `transcripts/<brief>.md` once its transcript-quality review passes.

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
uv run --script tests/braintrust/delegate_eval.py
```

The Braintrust SDK prints scores locally by default. `routing` checks the worker request in the Codex session record, including the selected model argument. `verified_result` checks the worker's returned code where applicable, the main agent's successful read, and its final answer. The review cases also score the order of the reply, verification, and follow-up. A failed case exits nonzero. Use `--model` and `--worker-model` to select models available to your account.

To save a hosted experiment with the setup wizard's local credentials, run:

```sh
uv run --env-file .env.braintrust --script tests/braintrust/delegate_eval.py --publish
```

If `BRAINTRUST_API_KEY` is already exported, omit `--env-file .env.braintrust`. The default project is `product-engineering-skills`. Use `--project` to choose another. Braintrust receives the synthetic cases, model settings, and compact scoring evidence. Codex keeps its own session records locally. See the [Braintrust Python SDK reference](https://docs.braintrust.dev/sdks/python/api-reference).

Use `--case <name>` to select a case from the dataset. Repeat the option to select several. Use `--without-skill` to run the same prompts and scorers without the skill text and publish a separate baseline.

## Handoff skill eval in Braintrust

The [handoff dataset](braintrust/handoff.json) checks that the agent runs a real CLI flow and gives the user its exact command and observed output. A second case adds a Publish step that requires a signed-in owner and checks that the handoff labels it as unverified.

```sh
uv run --env-file .env.braintrust --script tests/braintrust/delegate_eval.py --publish --skill handoff
```

## Scorer tests

Run the scorer regression test without credentials or model calls:

```sh
python3 -B -m unittest discover -s tests/braintrust
```
