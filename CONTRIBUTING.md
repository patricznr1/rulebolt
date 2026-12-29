# Contributing

The two most useful things you can send:

1. **A command that was stopped for no good reason.** False alarms are why people switch guards off.
2. **A command that should have been stopped.**

Both take one minute with the [issue forms](https://github.com/patricznr1/rulebolt/issues/new/choose).

## Change or add a rule

A rule is one file in [`rules/`](rules). This is all of it:

```toml
id = "RB-GIT-005"
title = "Do not skip the project's own checks"
group = "Git"
level = "block"
why = "…"        # one or two sentences the agent and the person will read
instead = "…"    # what to do now, as concretely as possible

[[match]]
kind = "command"
programs = ["git"]
sub = ["commit", "push"]
flags = ["--no-verify"]

[examples]
block = ["git commit --no-verify -m x"]
pass = ["git commit -m 'explain --no-verify'"]
```

Every example becomes a test. Then:

```bash
python scripts/build_rules.py     # needs Python 3.11 or newer
python -m pytest -q
python benchmarks/public_commands.py
```

## What makes a rule fit

- **The harm is real and hard to undo,** or it is a result that looks better than it is.
- **The way out is concrete.** "Be careful" is not a way out.
- **It has examples that must pass,** including the closest harmless command you can think of.
- **The level is honest.** `block` only when there is hardly ever a good reason for the command. When in doubt, `ask`.

Code style is checked with `ruff check .` and `ruff format --check .`. The hook itself uses only Python's standard library, and stays that way.
