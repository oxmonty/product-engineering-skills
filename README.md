# product-engineering-skills

[![skills.sh](https://badgen.net/badge/skills.sh/oxmonty%2Fproduct-engineering-skills/black?icon=vercel)](https://skills.sh/oxmonty/product-engineering-skills) [![Downloads](https://badgen.net/github/assets-dl/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases) [![Latest release](https://badgen.net/github/release/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases/latest)

Agent skills for turning product ideas into a roadmap and shipping them in epics.

## Install

```sh
npx skills add oxmonty/product-engineering-skills --all -g
```

For Claude Code's managed plugin, run `/plugin marketplace add oxmonty/product-engineering-skills` and then `/plugin install product-engineering-skills@product-engineering-skills`. For Claude on the web, import a `.skill` bundle from [GitHub Releases](https://github.com/oxmonty/product-engineering-skills/releases/latest).

## Usage

> “My job is to write loops.”
>
> Boris Cherny, creator of Claude Code at Anthropic, describing his own workflow at [Acquired Unplugged (11:35)](https://www.youtube.com/watch?v=RkQQ7WEor7w&t=695s).

Spend more time up front shaping the roadmap, writing the spec, and breaking the work into epics with testable acceptance criteria. Once you agree on an epic’s plan, the agent works through its stories in a loop. It implements a change, runs the relevant checks, fixes what fails, and repeats. A larger epic can run for a while before the agent needs a decision or has a working flow to hand over.

At close-out, try that flow yourself and tell the agent what you’d change. Review the regression checks, including integration tests where the change crosses system boundaries, and make sure the docs reflect what shipped.

1. Run `/mvp` with your notes or an existing repo to create a roadmap and PRD.
2. Run `/epic E1` to build the first epic from its spec.
3. Follow `/handoff` to try the finished workflow yourself.
4. Run `/wrap-up` to record the evidence and update the roadmap.

Use `/delegate` for bounded work, `/spike` to test a design choice, and `/regression` to verify behavior as it evolves.

`/handoff` replaces `/demo-ideas`. Rerun the install command to add it to an existing setup.

See the [roadmap](ROADMAP.md) and [PRD](docs/plans/2026-07-15-prd.md) for the full workflow.

## License

[MIT license](LICENSE)
