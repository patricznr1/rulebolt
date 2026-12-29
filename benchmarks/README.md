# Measurements

Every number here comes from a script in this repository. Run it and compare.

## How often does it get in the way?

A guard that stops you all day gets switched off. So we ran RuleBolt over 10,624 distinct shell
commands that people wrote for real tasks: the [NL2Bash corpus](https://github.com/TellinaTool/nl2bash).

```bash
python benchmarks/public_commands.py          # summary
python benchmarks/public_commands.py --show   # every command that got an answer
```

| Answer | Commands | Share |
|---|---:|---:|
| Ran without a word | 10,373 | 97.64 % |
| Asked | 222 | 2.09 % |
| Stopped | 28 | 0.26 % |
| Warned | 1 | 0.01 % |

We then went through all 251 answers one by one:

- 217 are recursive or bulk deletes, and `shred`. Most of the corpus is about `find`, so there are many.
- 5 run a script straight from the internet.
- 7 wipe a whole disk or folder, or read `.env`.
- 21 print the environment. **16 of them are stricter than they need to be,** for example `env | grep '^GOROOT'`. RuleBolt points to `printenv GOROOT` instead.
- At least two more were harmless: `rm -ri *` and `yes n | rm -ir …` ask before each file.

**Read these numbers with care.** We used the same corpus to find and fix mistakes in the rules, so this is not a
blind test. The commands come from people, not from agents. And the corpus contains almost no Git, database or
cloud commands, so it says little about those rules.

## How much time does it cost?

| | |
|---|---:|
| Checking one command | 0.4 ms |
| The whole hook, including starting Python | 57 ms (median of 100 runs) |

Measured on a Linux container with 4 cores and Python 3.13. Starting Python takes nearly all of the time.

## Does it work in the real Claude Code?

`python tests/e2e/run.py` installs the plugin into a fresh Claude Code, lets a stand-in model send commands,
checks what comes back, and removes the plugin again. It needs no account and no model. Last run with Claude Code 2.1.358.
