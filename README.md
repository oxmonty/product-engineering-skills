# product-engineering-skills

[![skills.sh](https://badgen.net/badge/skills.sh/oxmonty%2Fproduct-engineering-skills/black?icon=vercel)](https://skills.sh/oxmonty/product-engineering-skills) [![Downloads](https://badgen.net/github/assets-dl/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases) [![Latest release](https://badgen.net/github/release/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases/latest)

Agent skills for turning product ideas into a roadmap and shipping them in epics.

## Install

```sh
npx skills add oxmonty/product-engineering-skills --all -g
```

## Usage

> “My job is to write loops.”
>
> Boris Cherny, creator of Claude Code at Anthropic, describing his own workflow at [Acquired Unplugged (11:35)](https://www.youtube.com/watch?v=RkQQ7WEor7w&t=695s).

Kicking off an epic with `/epic E1` starts the build loop. The agent works through the stories, checks the changes against the spec, fixes what fails, and repeats until the work is ready for handoff or it needs a decision from you.

This puts more work into planning. You spend time deciding what belongs in the MVP, weighing tradeoffs, and breaking the spec into epics with clear outcomes. That can mean a longer planning session up front. When the agent hands the work back, try the workflow yourself, check it against the epic’s requirements, and send back anything that’s missing or works differently than you expected.

| Step | Command (Codex / Claude Code) | What to do |
| --- | --- | --- |
| 1 | `$mvp` / `/mvp` | Start with your notes or an existing repo to create a roadmap and PRD. |
| 2 | `$epic E1` / `/epic E1` | Build the first epic from its spec. |
| 3 (optional) | `$spike` / `/spike` | Test a design choice that's blocking the build and record the decision in the PRD. |
| 4 (optional) | `$delegate` / `/delegate` | Assign bounded tasks to available subagents and verify their results. |
| 5 | `$handoff` / `/handoff` | Try the finished workflow yourself. |
| 6 | `$regression` / `/regression` | Write and run the checks named at kickoff to verify the epic's acceptance criteria. |
| 7 | `$wrap-up` / `/wrap-up` | Record the evidence and update the roadmap. |

`/handoff` replaces `/demo-ideas`. Rerun the install command to add it to an existing setup.

## Generated documents

| Document | Path relative to your project root | When it’s written |
| --- | --- | --- |
| [Roadmap](ROADMAP.md) | `ROADMAP.md` | `/mvp` creates the epic index and MVP cut. `/wrap-up` records confirmed progress. |
| [Product requirements document](docs/plans/2026-07-15-prd.md) | `docs/plans/<date>-prd.md` | `/mvp` writes the product spec. Later decisions update the relevant sections. |
| [Epic file](docs/epics/E01-walking-skeleton.md) | `docs/epics/E<nn>-<slug>.md` | `/mvp` creates one file per epic with its stories and spec link. `/epic` records acceptance and exit criteria at kickoff. |
| [Epic write-up](docs/write-ups/E05-mvp-entrypoint.md) | `docs/write-ups/E<nn>-<slug>.md` | `/wrap-up` offers this after an epic completes. It records what shipped, how to try it, and the evidence from verification. |

## License

[MIT license](LICENSE)
