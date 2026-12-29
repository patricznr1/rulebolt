# Security

## Report a problem

Please use **Security → Report a vulnerability** in this repository, not a public issue.

## What counts

- RuleBolt runs something, sends something or stores a secret it should not.
- A project's `.rulebolt.json` weakens a rule.
- Input that makes RuleBolt let a call through because it crashed.

A command that gets past a rule is a normal bug. Please open an issue with the
[missed command form](https://github.com/patricznr1/rulebolt/issues/new?template=missed.yml).
The known gaps are in [docs/limits.md](docs/limits.md).

## What RuleBolt does on your machine

It reads the tool call from Claude Code, its own rules and its two settings files. It writes a log in its own data
folder without the commands. It makes no network connections and needs no packages besides Python.
