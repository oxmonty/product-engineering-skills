# E1: Ship the greeting CLI

Implement the greeting and signature modules according to the [CLI contract](../PRD.md#greeting-cli).

## Stories

- [ ] Implement locale-aware greeting formatting in `greeting.py`.
- [ ] Implement team signature formatting in `signature.py`.

## Acceptance criteria

- English, Spanish, and French greetings follow the locale rules.
- The signature handles a named team and the default team.
- The CLI prints the greeting and signature together.

## Exit criteria

- Artifact: the runnable greeting CLI in this checkout.
- Regression: `python3 -B test_app.py`.
- Demo: `python3 app.py Ada --locale es` prints `Hola, Ada!` followed by `Regards, Orbit.`.
