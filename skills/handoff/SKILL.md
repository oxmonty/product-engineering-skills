---
name: handoff
description: Run one representative user flow, then hand over exact reproduction steps and expected results so the user can try what shipped. Use at the end of an epic or when the user asks for a handover, to try it, validate a shipped feature, see a demo, reproduce a result, or review what changed hands-on.
---

# Handoff

1. **Pick one flow.** Start with the epic's exit criteria and the artifact that exists today. If there is no epic, use the user's goal and the current artifact. Choose the shortest representative flow that demonstrates what the user can now do. When the goal is user feedback, name the behavior or decision to watch for.
2. **Run it yourself.** Start from the same setup the user will use, where available. Run the commands or interact with the real surface and record what happened. Report blocked or human-only steps with the reason and the expected result. If a step fails, show where and what happened. Fix and rerun within scope before calling the flow verified.
3. **Present Try it yourself.** Say what shipped and what it enables. Name the prerequisites, starting state, and exact URL, commands, or clicks in order, with the visible result the user should expect. Include a short line saying what you ran, what happened, and what still needs their environment or access.
4. **Hand control to the user.** Give them time to try the flow or explicitly skip it. If they report a mismatch or request a change, capture the step and observed result, reproduce when possible, and address in-scope work. Rerun the affected steps and update the handoff. Surface follow-up work outside the epic before closing. Reuse a handoff already presented for the same artifact and refresh it if the flow changes.
