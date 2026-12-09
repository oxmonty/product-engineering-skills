# product-engineering-skills

[![skills.sh](https://badgen.net/badge/skills.sh/oxmonty%2Fproduct-engineering-skills/black?icon=vercel)](https://skills.sh/oxmonty/product-engineering-skills) [![Downloads](https://badgen.net/github/assets-dl/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases) [![Latest release](https://badgen.net/github/release/oxmonty/product-engineering-skills)](https://github.com/oxmonty/product-engineering-skills/releases/latest)

Agent skills for turning product ideas into a roadmap and shipping them in epics.

## Install

```sh
npx skills add oxmonty/product-engineering-skills --all -g
```

For Claude Code's managed plugin, run `/plugin marketplace add oxmonty/product-engineering-skills` and then `/plugin install product-engineering-skills@product-engineering-skills`. For Claude on the web, import a `.skill` bundle from [GitHub Releases](https://github.com/oxmonty/product-engineering-skills/releases/latest).

## Use

1. Run `/mvp` with your notes or an existing repo to create a roadmap and PRD.
2. Run `/epic E1` to build the first epic from its spec.
3. Follow `/handoff` to try the finished workflow yourself.
4. Run `/wrap-up` to record the evidence and update the roadmap.

Use `/delegate` for bounded work, `/spike` to test a design choice, and `/regression` to verify behavior as it evolves.

`/handoff` replaces `/demo-ideas`. Rerun the install command to add it to an existing setup.

See the [roadmap](ROADMAP.md) and [PRD](docs/plans/2026-07-15-prd.md) for the full workflow.

[MIT license](LICENSE)
