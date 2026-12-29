# Configuration

RuleBolt works without any configuration. When a rule does not suit you, change its level.

| Level | What happens |
|---|---|
| `block` | The call does not run. The agent reads why, and what to do instead. |
| `ask` | Claude Code asks you. You decide. |
| `warn` | The call runs. The agent reads the warning. |
| `off` | The rule is silent. |

## Your own settings

They live outside your projects. `/rulebolt:status` shows the exact path. Create the file there:

```json
{
  "rules": {
    "RB-FS-002": "off",
    "RB-GIT-002": "block"
  }
}
```

Your own settings may change every rule in both directions.

### Try it without stopping anything

```json
{ "mode": "observe" }
```

RuleBolt then only tells you what it would have done.

## Settings for a project

Put a `.rulebolt.json` in the project's root and commit it, so that everyone who has RuleBolt gets the same rules:

```json
{
  "rules": {
    "RB-GIT-002": "block",
    "RB-TEST-003": "ask"
  }
}
```

**A project can only make rules stricter.** A setting that would loosen a rule is ignored. Otherwise any
repository you clone could loosen your rules with this file. It can still switch RuleBolt off through
[its Claude Code settings](limits.md#a-project-can-switch-rulebolt-off).

The agent cannot edit these files with its own tools: `RB-SELF-001` stops that.

## Mistakes in a settings file

An unknown rule, an unknown level or broken JSON makes RuleBolt ask you on every call until it is fixed.
It never ignores the mistake silently.

## What is stored

RuleBolt writes one line per answer into its own data folder: time, rule, level and tool.
**The command itself is never stored,** because commands can contain secrets. Nothing leaves your machine.
