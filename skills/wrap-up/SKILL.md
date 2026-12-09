---
name: wrap-up
description: Close out a working session against a living ROADMAP.md — diff what actually happened against the roadmap, propose tick-offs with executed evidence, apply non-accretive doc updates including the open-questions decision log, summarize the session, and offer the closing commit. Use when the user says "wrap up", "wu", "close out", "end of day", "finish up", "update the roadmap and wrap", or signals they are done working for now.
---

# Wrap-up

Close the day so the documents remain the single source of truth and nothing the session did is lost or overclaimed. This is the user-invoked face of the collection's update mode; the full editing philosophy lives with the `mvp` skill (`skills/mvp/references/editing-rules.md` in the source repo). The operative rules are inlined below so this skill stands alone wherever it's copied.

## Steps

1. **Read the roadmap in full** (and the PRD, if any decision changed this session). It is the shared memory; do not work from recollection of it.
2. **Diff reality against the roadmap.** Four buckets: work landed but unticked; ticks proposed earlier but unconfirmed; open questions the session resolved; decisions that changed.
3. **Propose ticks — evidence or nothing.** One line of *executed* evidence per candidate: a command that ran, a green CI run URL, a commit hash. Before tick confirmation for a runnable artifact, reuse the current `/handoff` and its outcome. If none exists, invoke `/handoff`; if the skill is unavailable, run one representative flow, give the user the exact steps and expected results with any verification gaps, and pause for them to try it or skip. Resolve in-scope feedback and refresh affected steps before asking for ticks. An epic-completing tick requires the regression checks named at kickoff to run and pass. Surface missing checks as unfinished work for `/regression`. Ask confirm-all / pick / none via the structured question tool (plain-text lettered fallback elsewhere). The user is the verifier of record.
4. **Tick confirmed boxes only** — `- [ ]` becomes `- [x]`; nothing else on the line changes. Mis-scoped stories are a separate, explicitly-narrated edit, never folded into a tick.
5. **Apply non-accretive updates.** Changed decision → rewrite the owning section as if it were always the decision, then propagate to linked stories and echoes (grep for the old term). Resolved open question → record the answer on the question (decision + evidence — the Open Questions section is the decision log) and fold the decision into its owning section.
6. **Offer the epic write-up.** If an epic completed this session, offer to draft `docs/write-ups/E<nn>-<slug>.md`: a dated, append-only narrative with a fixed header set — the bundled `assets/write-up-template.md` pins the exact shape; omit a section only when it genuinely doesn't apply, never invent new top-level headers:
   - `## What shipped` — leading with what it enables for the developer and the end user, not the mechanics, intelligible to both a junior and a staff engineer;
   - `## Try it yourself` — reuse the handoff from step 3: prerequisites, exact steps, expected results, and any remaining verification gaps;
   - `## Validation notes` — the developer's handover: how to re-verify what shipped — the regression command, the benchmark command and its budget, the linter, whatever applies from the epic's exit criteria — and what healthy output looks like;
   - `## Evidence` — the executed proof: commands, CI runs, commits, the regression suite's green run, and the benchmark numbers where the epic named a benchmark — recorded here, they are the baseline later epics regress against;
   - `## Decisions made along the way` — including any spike's decision matrix and its keep-or-discard call (omit if none);
   - `## What surprised` (omit if none);
   - `## Left open` (omit if none).

   Answer follow-up questions in the same conversation. Write-ups are dated, append-only history and exempt from the living-doc linter.
7. **Verify.** Run `scripts/check-doc.sh` on the touched docs if the project has it (never on write-ups); otherwise run the accretion grep and confirm roadmap links resolve.
8. **Summarize in chat**: shipped, ticked, reopened, still open, and what tomorrow starts with. The narrative lives here, in git, and in write-ups — never in the spec body.
9. **Offer the closing commit** (add / commit / push, imperative message; commit-only and skip are always options). If the conversation has grown long, recommend the user run `/compact` — you cannot compact it for them. If an epic completed, suggest starting the next one in a fresh session: the documents are the handoff — `/epic` re-reads the roadmap, the epic file, and the write-ups — so no separate handoff document is needed.
