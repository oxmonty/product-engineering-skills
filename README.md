# product-engineering-skills

[![skills.sh](https://badgen.net/badge/skills.sh/oxmonty%2Fproduct-engineering-skills/black?icon=vercel)](https://skills.sh/oxmonty/product-engineering-skills) [![Downloads](https://badgen.net/github/assets-dl/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases) [![Latest release](https://badgen.net/github/release/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases/latest)

An opinionated set of agent skills for turning product ideas into production software, one epic at a time.

> “My job is to write loops.” — Boris Cherny, creator of Claude Code at Anthropic, describing his own workflow at [Acquired Unplugged (11:35)](https://www.youtube.com/watch?v=RkQQ7WEor7w&t=695s).

## Install

```sh
npx skills add oxmonty/product-engineering-skills --all -g
```

## Usage

Kicking off an epic with `/epic E1` starts the loop. 

The agent works through the stories, checks the changes against the spec, fixes what fails, and repeats until the work is ready for handoff or it needs a decision from you.

This admittedly takes work away from developing, and puts more work into planning, QA testing, and refining. 

You spend time deciding what belongs in the MVP, weighing tradeoffs, and breaking the spec into epics with clear outcomes. You can do this by either bringing your own notes, or through conversing with the agent on what you want to build from the get-go. That does mean a longer planning session up front, your work begins again when the agent hands the work back, try the workflow yourself using `/handoff` or `$handoff`, check it against the epic’s requirements, and send back anything that’s missing or works differently than you expected before `$wrap-up` or `/wrap-up` and moving to the next epic.

| Command | When | Does |
| --- | --- | --- |
| `$mvp` / `/mvp` | You have product notes or an existing repo to plan from. | Creates a roadmap and product requirements document (PRD). |
| `$epic E1` / `/epic E1` | An epic is ready to build. | Works through its stories and verifies the result against the spec. |
| `$spike` / `/spike` | An open design choice is blocking progress. | Tests the options and records the decision in the PRD. |
| `$delegate` / `/delegate` | An epic has bounded tasks a subagent can take on. | Assigns work to available subagents and reviews their results. The epic can invoke it as needed. |
| `$handoff` / `/handoff` | A finished workflow is ready for you to try. | Runs the workflow and gives you steps to reproduce it. |
| `$regression` / `/regression` | An epic needs repeatable checks for its acceptance criteria. | Writes and runs those checks. |
| `$wrap-up` / `/wrap-up` | You’re ready to close out a session or an epic. | Records verification evidence and updates the roadmap. |

## Generated documents

| Document | Path relative to your project root | When it’s written |
| --- | --- | --- |
| [Roadmap](ROADMAP.md) | `ROADMAP.md` | `/mvp` creates the epic index and MVP cut. `/wrap-up` records confirmed progress. |
| [Product requirements document](docs/plans/2026-07-15-prd.md) | `docs/plans/<date>-prd.md` | `/mvp` writes the product spec. Later decisions update the relevant sections. |
| [Decision log](docs/plans/2026-07-15-prd.md#open-questions) | **Open questions** in `docs/plans/<date>-prd.md` | `/spike` and `/wrap-up` record resolved questions and the evidence behind each decision. |
| [Epic file](docs/epics/E01-walking-skeleton.md) | `docs/epics/E<nn>-<slug>.md` | `/mvp` creates one file per epic with its stories and spec link. `/epic` records acceptance and exit criteria at kickoff. |
| [Epic write-up](docs/write-ups/E12-spike-skill.md) | `docs/write-ups/E<nn>-<slug>.md` | `/wrap-up` offers this after an epic completes. It records what shipped, how to try it, and the verification evidence. When the project keeps write-ups, spike decision matrices go under **Decisions made along the way**. |

## License

Licensed under the [MIT license](LICENSE).
