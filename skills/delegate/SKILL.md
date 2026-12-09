---
name: delegate
description: Delegate bounded coding, research, or review tasks to the lowest-cost capable subagent available in the current harness. Use when the user asks to delegate, fan out, parallelize, use subagents, or delegate with judgement (dwj). The main agent owns design, integration, and verification.
---

# Delegate with judgement

1. **Decide what to delegate.** Keep requirements, architectural decisions, integration, and final sign-off with the main agent. Delegate work with a clear outcome and enough independent scope to justify the overhead. Give each writer distinct file ownership. Run dependent edits in order.
2. **Check the current harness.** Use an authorized subagent tool and the models or agent profiles the session actually exposes. Use the project's or user's configured worker profiles where they fit. If the tool supports model or effort selection, choose a supported value explicitly when needed to avoid unintended inheritance. If delegation is unavailable, or a suitable worker cannot be identified, work inline. Never guess model IDs, costs, or permissions.
3. **Match the worker to the task.** Pick the lowest-cost known-capable option with the required tools and access. Use lighter workers for mechanical edits and scoped searches, and more capable workers for substantive implementation or subtle review. Use lower reasoning effort for routine work where the harness supports it. Account for retries and duplicated context when judging cost.
4. **Give a bounded brief.** Name the task, relevant files or symbols, allowed edits, required outcome, verification command or evidence, and what to return. Run independent tasks in parallel when useful. Label workers by role and report the effective model where the harness exposes it. If the harness substitutes a worker, check that it still fits before fanning out further.
5. **Verify as the owner.** Inspect results and diffs against the brief and run the relevant checks. Accept the result when the evidence agrees. If it does not, give the same worker a self-contained follow-up task. State what failed, name the authoritative source or check, and explicitly replace any earlier instruction that would send it back to the stale source. Specify what the worker is authorized to inspect or change and ask for the corrected result with fresh evidence. Resume a finished worker for a new turn where supported. Wait for the revision and verify it against the source before accepting it. If the worker remains blocked or returns another incorrect result, finish inline when possible or report the gap. Stay within the task's permissions throughout.

## Harness setup

- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents#choose-a-model) supports model selection through its native tool and agent definitions.
- [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) supports configured agents and session-specific model and reasoning options.
- [Pi](https://pi.dev/#why-pi) uses extensions or packages for subagents. Use the installed extension's tool schema when present.
