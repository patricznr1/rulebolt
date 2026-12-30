<p align="right"><b>English</b> · <a href="README.de.md">Deutsch</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img alt="RuleBolt. Rules for coding agents. Enforced, not suggested." src="assets/banner-light.svg">
</picture>

<p align="center">
  <a href="https://github.com/patricznr1/rulebolt/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/patricznr1/rulebolt/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-B27A12"></a>
  <img alt="Python 3.9 or newer" src="https://img.shields.io/badge/python-3.9%2B-39424F">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-39424F">
</p>

RuleBolt is a plugin for [Claude Code](https://code.claude.com/docs/en/overview). It checks every shell command, file read
and edit **before** it happens, and stops the ones you would regret: force pushes, leaked keys, deleted work,
tests that only look green.

You can write "never force-push" into your `CLAUDE.md`. The agent will usually follow it. RuleBolt is for the
time it doesn't.

<p align="center"><img alt="RuleBolt answering four commands: pytest runs, pytest piped into tail gets a warning, git push --force and reading .env inside sudo bash -c are stopped" src="assets/demo.svg" width="900"></p>

<p align="center"><sub>These are RuleBolt's real answers. The picture is <a href="scripts/build_demo.py">drawn from them</a>.</sub></p>

## Install

Inside Claude Code:

```text
/plugin marketplace add patricznr1/rulebolt
/plugin install rulebolt@rulebolt
```

That is all. It needs Claude Code 2.1.295 or newer, Python 3.9 or newer, and on Windows also Git Bash. `/rulebolt:status` shows which rules are active and what they stopped.

**Not sure yet?** [Observe mode](docs/configuration.md#try-it-without-stopping-anything) only tells you what it would have done.

<details>
<summary><b>Remove it again</b></summary>

```text
/plugin uninstall rulebolt@rulebolt
/plugin marketplace remove rulebolt
```

Settings and log go with it. RuleBolt changes nothing in your projects and nothing in your `CLAUDE.md`.
[A test](tests/e2e/run.py) installs it into a real Claude Code, removes it, and checks that nothing keeps blocking.

</details>

## What it stops

Three answers, because not everything risky is wrong:

| | Rule | Example |
|---|---|---|
| **Stops** | Wiping a root, home or project folder | `rm -rf ~` |
| | Force-pushing | `git push --force` |
| | Skipping the project's own checks | `git commit --no-verify` |
| | Reading, printing or sending secrets | `cat .env`, `env`, `curl -T .env …` |
| | Writing a real key into a file | `AWS = "AKIA…"` |
| | Changing RuleBolt's own rules | editing `.rulebolt.json` |
| **Asks you** | Deleting a folder with everything in it | `rm -rf src`, but not `rm -rf node_modules` |
| | Throwing away uncommitted work | `git reset --hard` |
| | Pushing straight to main, deleting an unmerged branch | `git push origin main` |
| | Destroying data or infrastructure | `DROP TABLE`, `terraform destroy` |
| | Running a script from the internet | `curl … \| sh` |
| | Deleting tests | `rm tests/test_login.py` |
| **Warns** | A pipe that hides failing tests | `pytest \| tail` |
| | Newly skipped tests, swallowed errors, SQL built from strings | `@pytest.mark.skip` |

Every answer says **why** and **what to do instead**, so the agent can go on working.
All 21 rules with their examples are in the **[rule catalog](docs/rules.md)**.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/how-it-works-dark.svg">
  <img alt="The agent sends sudo bash -c with cat .env piped into base64. RuleBolt takes it apart, finds that cat .env really runs, and stops the command. The agent reads why and what to do instead." src="assets/how-it-works-light.svg">
</picture>

Searching for words does not work for shell commands. `echo 'rm -rf /'` is harmless, and `sudo bash -c "…"` can hide anything.
So RuleBolt **takes commands apart** and looks at the programs that will really run. It opens `sudo`, `bash -c`, `xargs`,
`find -exec`, here documents, `$(…)`, `ssh` and `docker exec`, also inside each other.

```console
$ python3 -m rulebolt check "git commit -m 'explain why rm -rf / is bad'"
ALLOWED

$ python3 -m rulebolt check "ls | xargs rm -rf"
ASKS YOU
RB-FS-002 Ask before deleting a folder with everything in it
```

When RuleBolt cannot read a command, or runs into an error itself, it asks you. When it does not answer at all, the call is stopped.

## Does it get in the way?

A guard that stops you all day gets switched off. That is why we measured it on **10,624 shell commands that people wrote
for real tasks**, from the public [NL2Bash corpus](https://github.com/TellinaTool/nl2bash):

| Ran without a word | Asked | Stopped | Warned |
|:---:|:---:|:---:|:---:|
| **97.6 %** | 2.1 % | 0.3 % | 1 command |

We read all 251 answers. Most are real bulk deletes. 16 of the 28 stops came from one rule being stricter than necessary, for example on
`env | grep '^GOROOT'`. The corpus also helped us fix the rules, so this is not a blind test.
[Method, every number and how to repeat it](benchmarks/README.md).

The hook adds about **57 ms** to a call. Nearly all of that is Python starting.

**Where the three levels come from.** RuleBolt grew out of a private set of rules that stopped everything it did not like.
When we reviewed 708 of its stops, 349 had been needless. So here a rule only stops a command when there is hardly ever a good
reason for it. Otherwise it asks or warns.

## What really helps a coding agent?

I test that in a series of experiments. Test setups with rules, hooks and plugins, among them the rules RuleBolt grew out of, compete with plain Claude Code
on 24 real bug fixes, 29 programs and an existing project. A few things I learned:

- **A rule helps where the model fails without it.** One paragraph prevented a mistake in 6 of 6 runs. Without it, the mistake was there in all 6.
- **More extras did not mean more correct code.** They changed structure, tests and security, and they cost 1.4 to 3 times as much.
- **After a change, check what depends on it.** A before-and-after comparison reported 8 of 9 past knock-on failures. The existing tests alone would have reported 2.
- **A guard that is often wrong gets switched off.** That is where the three answers come from.

[All experiments, with numbers, limits and data](experiments/README.md)

## Make it yours

```json
{
  "rules": {
    "RB-FS-002": "off",
    "RB-GIT-002": "block"
  }
}
```

Every rule can be `block`, `ask`, `warn` or `off`. Your own settings may change anything. A `.rulebolt.json` inside a project may
**only make rules stricter**, so a cloned repository cannot loosen your rules through it.
Its Claude Code settings are another matter: [they can switch plugins off](docs/limits.md#a-project-can-switch-rulebolt-off).
[All settings](docs/configuration.md)

## What it is not

RuleBolt catches mistakes. It is **not a sandbox**, and a program that wants to get around it can. A script the agent writes and then
runs is not read, for example. The [known gaps](docs/limits.md) are listed with commands you can try, and a test keeps that list true.

It never sends anything anywhere, and it never stores your commands. The log holds the rule, the answer and the time.

## Related projects

- [destructive_command_guard](https://github.com/Dicklesworthstone/destructive_command_guard) also stops destructive commands, written in Rust.
- [Chock](https://github.com/open-coder-ai/chock) brings enforced rules to many different coding agents.
- [Superpowers](https://github.com/obra/superpowers) teaches agents a way of working. It guides, RuleBolt stops.

## Contribute

The most useful thing you can send is **a command that was stopped for no good reason**. The
[form](https://github.com/patricznr1/rulebolt/issues/new/choose) takes a minute. A rule is one small file with examples, and every example
is a test: [how to add one](CONTRIBUTING.md).

[MIT license](LICENSE) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · Made by [Patric Zeller](https://github.com/patricznr1)

<sub>RuleBolt is an independent project and is not affiliated with Anthropic. Claude is a trademark of Anthropic.</sub>
