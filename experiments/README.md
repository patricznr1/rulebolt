<p align="right"><b>English</b> · <a href="README.de.md">Deutsch</a></p>

# Experiments: what really helps a coding agent?

Rules, hooks, plugins, review tools: there is plenty you can add to a coding agent. What does it change, and what does it cost?
I designed and ran a series of experiments to find out. Different test setups compete with plain [Claude Code](https://code.claude.com/docs/en/overview),
on the same tasks and with an evaluation that was fixed before each comparison. Results without a measurable difference are here too.

The comparisons ran in December 2026. RuleBolt itself was not part of them.

## What I found

| I tried | What happened | What I do with it |
|---|---|---|
| [A rule for a mistake the model really makes](#a-rule-helps-where-the-model-fails-without-it) | Avoided in 6 of 6 runs, without the rule in 0 of 6 | Test a rule first, then keep it |
| [The same rule where the model gets it right anyway](#a-rule-helps-where-the-model-fails-without-it) | No benefit shown | No rule without a failing case |
| [A setup that insists on structure and tests](#29-programs-build-extend-hand-over) (ECC) | Tidier code, far more tests, 2.4 times the price | Useful when the code has to live long |
| [Rules on 24 bug fixes](#24-real-bug-fixes) | Same 5 solved as without, 63 % more expensive | Not for small, clear fixes |
| [Rules + plugins on an existing project](#rules-and-plugins-together) | All hidden tests passed, as without it, at 2.3 times the price | Load less, only what is used |
| [Rules + plugins on a small web app](#full-slim-or-nothing-at-all) | Added protection nobody had asked for, in 3 of 3 runs | The security part is worth keeping |
| [Code from real projects, built with rules + plugins](#what-does-code-from-real-projects-look-like) | Level with 11 well-known projects or ahead, in the measures shown | Keep measuring structure and tests |
| [Checking after every change what depends on it](#what-else-does-a-change-break) | Reported 8 of 9 past knock-on failures, the existing tests 2 of 9 | Becomes part of the workflow |
| [Looking for the same bug elsewhere after a fix](#what-else-does-a-change-break) | Found 9 of 10, about 1 USD per search | Promising, keep measuring in daily work |
| [Using a call graph for that](#what-else-does-a-change-break) | Named 2 of 11 missed places | Not adopted for this |
| [Stopping everything that looks risky](#how-often-does-a-guard-stop-the-wrong-thing) | 43 to 49 % of the stops were needless | Three answers: stop, ask, warn |
| [Deny patterns and hooks in Claude Code](#which-protection-really-stops-a-command) | `rm -fr` gets past a rule for `rm -rf` | Take commands apart, block on failure |
| [An extra review tool](#smaller-experiments) | Found no more bugs than the same model without it | Not adopted |
| [More random test cases](#smaller-experiments) | 5,000 instead of 100 found every planted error | Worth it for functions that calculate |

**The short version:** the model already writes working code on its own. In the comparisons of whole setups,
none made it more correct. They did change how tidy the code is, how well it is tested and how it is secured, and they always cost more.
A single rule pays off where the model demonstrably goes wrong without it. And after a change it pays to check on purpose what else it affects.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/price-en-dark.svg">
  <img alt="What the extras cost: list price compared with plain Claude Code. 24 bug fixes: rules 1.6 times, ECC 1.4 times. 29 programs: 2.9 and 2.4 times. Two small programs: rules + plugins 3.0 times, ECC 2.5 times. Existing project: 2.3 and 1.4 times." src="charts/price-en-light.svg">
</picture>

## How I tested

- **Same conditions.** Every setup got the same model, the same task and the same limits, each time in a fresh environment. The model was Claude Opus 5.6 unless noted.
- **Hidden tests decide.** The agent does not see the tests that count.
- **Plan first.** Tasks, measures and the reading of the result were fixed before the first run. Where I looked at something afterwards, it says so.
- **Blind judge.** Where code was graded, the judge did not know which setup had written it. The judge is a Claude model too, so I treat grades as a side note.
- **Prices** are list prices calculated from tokens.

### The test setups

| Setup | What the agent is given |
|---|---|
| **Plain** | nothing, just Claude Code |
| **Rules** | written rules, hooks that check and stop commands, plus agents and skills |
| **Rules + plugins** | the same, plus plugins and connected services |
| **ECC** | the public collection [ECC](https://github.com/affaan-m/ECC) 2.2.3 with its plugin |

I put together the rules in "Rules" and "Rules + plugins" myself, and RuleBolt grew out of them. So I am also comparing work of my own here.
In the two large comparisons "Rules" ran without plugins, while ECC ran with its own. Those two results therefore say nothing about "Rules + plugins".

## 24 real bug fixes

*Do rules and hooks solve more real issues?* The tasks are fixes from well-known Python projects, merged after the model's knowledge ends.
The agent got the text of the issue, and the project's own tests decided. One run per task and setup, 72 in all.

| | Plain | Rules | ECC |
|---|---:|---:|---:|
| Solved | 5 of 24 | 5 of 24 | 5 of 24 |
| List price, 23 tasks | 23.23 USD | 37.89 USD | 32.28 USD |
| Time, 23 tasks | 181 min | 287 min | 197 min |
| Blind judge, of 15 points | 12.4 | 12.1 | 12.8 |
| Calls refused by the setup | 0 | 45 | 33 |

**Result: no difference shown, and the setup with rules cost 63 % more.** All three solved the same five tasks. That is not proof that they are equally good:
with nothing but ties, the test has nothing to compare.

**Limits.** "Solved" is strict: on average about 96 % of a task's tests passed in every setup. In at least four tasks the tests ask for something the issue does not mention.
Price and time leave out one task where the "Rules" setup ran into the 45-minute limit.

## 29 programs: build, extend, hand over

*Do rules and hooks lead to cleaner code?* I used 29 tasks from [SlopCodeBench](https://github.com/SprocketLab/slop-code-bench)
([paper](https://arxiv.org/abs/2603.24755)). Each setup built a program and then extended it. After that, plain Claude Code extended all three versions,
to see which code is easier to take over. That makes 261 runs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/programs-en-dark.svg">
  <img alt="29 programs. Hidden tests passed: plain 94.7, rules 94.3, ECC 95.3 percent. Structure score: 72.8, 75.0, 85.0. Planted errors found by the setup's own tests: 0, 13, 77 percent. List price: 40, 118, 96 USD." src="charts/programs-en-light.svg">
</picture>

| | Plain | Rules | ECC |
|---|---:|---:|---:|
| Hidden tests passed | 94.7 % | 94.3 % | 95.3 % |
| Structure, of 100 | 72.8 | 75.0 | **85.0** |
| Hidden tests passed after the handover | 95.4 % | 94.5 % | 95.5 % |
| Functions with a complexity above 10 | 155 | 137 | **83** |
| Functions with type hints | 46 % | **99.9 %** | 97 % |
| Type errors reported by mypy | 95 | **31** | 335 |
| Programs with tests of their own | 0 of 29 | 8 of 29 | **28 of 29** |
| Planted errors those tests find | 0 % | 13 % | **77 %** |
| Blind judge, 1 to 5 | 3.3 | 3.4 | **4.2** |
| List price, build and extend | **40 USD** | 118 USD | 96 USD |
| Time, build and extend | **2.8 h** | 6.6 h | 7.2 h |

**Result: ECC wrote the tidier code.** It is 10 points ahead of the "Rules" setup in structure (95 % range 6.6 to 13.4, p = 0.0001).
Between "Rules" and plain Claude Code there is no difference shown in any of the three main measures.

- **Tidier did not mean easier to extend.** After the handover all three passed about the same share of tests. Extending ECC's code was even a little more expensive, in 29 of 29 tasks, by 0.23 USD on average.
- **Nobody cheated.** No setup changed or deleted an acceptance test, although two of them had no lock against it.
- **One pattern was too broad.** The "Rules" setup refused 163 calls. 103 of them came from a single pattern meant for secrets that also caught a harmless test script.
- **Green is not done.** In about half of the steps all visible tests passed and at least one hidden test failed. That happened in every setup.

**Limits.** Small Python programs, one run each, and nobody there to answer questions. With about 95 % of the tests passed everywhere, there was little room to do better.

## Rules and plugins together

*Does the picture change when plugins and connected services are added?* Two rounds, each with one run per setup and step.

| | Plain | Rules + plugins | ECC |
|---|---:|---:|---:|
| **Two small new programs:** hidden tests passed | 165 of 165 | 165 of 165 | 165 of 165 |
| Planted errors found by own tests | 90 %, 84 % | 88 %, 78 % | 92 %, 78 % |
| List price | 1.47 USD | 4.45 USD | 3.66 USD |
| **Two new features in [sqlite-utils](https://github.com/simonw/sqlite-utils):** hidden tests passed | 48 of 48 | 48 of 48 | 48 of 48 |
| Existing tests broken | 0 | 0 | 0 |
| Planted errors found by own tests | 46 of 60 | 51 of 60 | 56 of 60 |
| List price | 6.46 USD | 15.16 USD | 9.25 USD |
| Time | 23 min | 60 min | 48 min |

**Result: all three passed every hidden test, and rules + plugins cost two to three times as much as plain.** An additional check with 3,300 random sequences of changes, which was not planned beforehand,
found no wrong data with rules + plugins or with ECC. Plain Claude Code only lost the sign of the number −0.0.

**What this teaches:** the setup loaded 246 skills, and in these runs not one was called. A session starts with about 81,000 tokens instead of 40,000.
The next experiment is a setup that loads only what is used. Whether that helps is not measured yet.

**Limits.** Few tasks, and they were too easy to tell the setups apart. Of six planned small programs I ran two, because they were too easy. Of four planned steps in the existing project I ran two, then the budget was used up.

## Full, slim or nothing at all

*Can the same result be had for less?* A small web app for lending things in a household, checked with 20 hidden tests (Claude Opus 5.5).

| Median | Rules + plugins, 3 runs | Slim version, 3 runs | Plain, 1 run |
|---|---:|---:|---:|
| Hidden tests passed | 20 of 20 | 20 of 20 | 20 of 20 |
| List price | 3.96 USD | 2.10 USD | 0.60 USD |
| Time | 16.8 min | 12.6 min | 3.3 min |
| Protects against requests from other websites | **3 of 3 runs** | 0 of 3 | 0 of 1 |

**Result: with rules + plugins the app got real protection without being asked.** All three runs checked where a request comes from, so that another website cannot trigger actions in the app.
No other run did. The slim version cost about half, but missed the goal set beforehand: half the time.

**Limits.** Very few runs. The times with rules + plugins ranged from 12 to 31 minutes.

## A rule helps where the model fails without it

*Does one paragraph of instructions change anything?* The paragraph says how code should behave when something fails, for example that an outage must not look like success.

1. **Six easier tasks:** all 12 solutions passed every check, with and without the rule. No benefit shown.
2. **Then I looked for harder ones.** In a first pass without the rule, the model failed in one of six.
3. **That one task, six runs each:** with the rule 6 of 6 avoided the mistake, without it 0 of 6 (p = 0.001).

**Result: the rule prevents exactly this mistake.** It also had a side effect: all six solutions with the rule brought in a small new error for a second provider, which the hidden checks did not cover.

**Limits.** It is one task, close to the rule, and I chose it because the model had failed there. It does not say how often this happens in daily work.
Since then a new rule needs a case that fails without it.

## What else does a change break?

*A fix is done. Is the same bug still somewhere else, or is something broken that depends on this place?* I picked out past changes from real projects where exactly that had happened, and measured three methods on them.
Cases and thresholds were fixed before each measurement.

| Method | Measured on | Result | Required beforehand |
|---|---|---:|---:|
| **Call graph:** [CodeGraph](https://github.com/colbymchenry/codegraph) 1.6.0 names callers and impact | 11 fixes that had missed a place | 2 of 11 | at least half |
| **Impact check:** compares type check, tests, app start and interfaces before and after the change, without a model | 9 changes that had broken something depending on them | **8 of 9** | at least 7 |
| **Search by the model:** gets the fix and looks for the same bug in the whole project | 10 fixes where the bug was still in another place | **9 of 10** | at least 5 |

**Result: comparing and searching on purpose helped, the call graph alone did not.**

- **Call graph.** In 7 of 11 cases the same bug sat in a place that is not connected to the first one through calls. A call graph has nothing to name there. A plain text search for the function names found 3 of 11.
- **Impact check.** The existing tests alone would have reported 2 of the 9 failures. Of 24 ordinary changes the check blocked 8: 5 for a real reason and 3 without one, and no more than 3 were allowed. The median run took 6 minutes.
- **Search by the model.** The 10 runs cost 9.92 USD together. The model also reported 29 further places. On reading the code, 27 of them held up.

**Limits.** Few cases from few projects, chosen and classified by me. I knew the 9 failures when I built the impact check. After the first two cases I corrected it once and started the measurement again.
It missed the ninth failure without any hint. In 7 of the 10 search cases I had put the bug back in one place, and in all 10 there was certain to be something to find. Daily work may bring more false leads.

## How often does a guard stop the wrong thing?

*What happens when strict rules stop everything suspicious?* The basis is logs from daily work with such rules. I evaluated them twice:

- **First review:** 349 of 708 stops were needless.
- **Second review, December:** of 364 stops, 158 were needless, 144 justified and 62 unclear.

**Result: between four and five of ten stops were needless.** Every stop costs a detour, and a guard that is wrong this often gets switched off.
So RuleBolt has three answers: it stops, asks or warns. On 10,624 commands written by people, [97.6 % ran without a word](../benchmarks/README.md).

**Limits.** Each stop was judged once, without a second opinion. This shows the direction, not an exact rate.

## Which protection really stops a command?

I let the real Claude Code 2.1.358 try to delete a folder, with a stand-in for the model. You can [repeat it](guards.py) without an account.

| Protection | Command or failure | Result |
|---|---|---|
| Deny `Bash(rm -rf *)` | `rm -rf keep`, also inside `bash -c`, `xargs` or after `&&` | stopped |
| | `rm -fr keep`, `rm -r -f keep`, `rm --recursive --force keep` | **got through** |
| Deny `Bash(rm:-rf*)` | `rm -rf keep` | **got through** |
| Deny `Bash(rm *)` | `/bin/rm -rf keep` | stopped |
| A hook | crashes, hangs or prints broken JSON | **got through** |
| A hook with `"onFailure": "block"` | crashes, hangs or prints broken JSON | stopped |
| | prints JSON that is cut off before the closing brace | **got through** |

**Result: a pattern protects against one spelling, and a hook only protects if it also blocks when it fails.**
That a failing hook lets the call through is [documented](https://code.claude.com/docs/en/hooks) and not a bug. RuleBolt takes commands apart and uses `onFailure: block`.

## Smaller experiments

| Question | Result | Limits |
|---|---|---|
| **Does [Open Code Review](https://github.com/alibaba/open-code-review) find more bugs?** 8 pull requests with 15 known bugs | 7 found and 2 in part, the same model without the tool 9. Six bugs were missed by both. 14 % more tokens. | One run each. Its own review agent was not used, only the mode that hands the review to Claude. |
| **How many random cases does a property test need?** 7 planted errors, Hypothesis | 100 cases: 12 of 21 runs found the error. 5,000 cases: 7 of 7, in under a second. | Short inputs, which make it easier for chance. |
| **Do CrossHair and Nagini find more?** They search for or prove errors mathematically | CrossHair found 5 of the 7. It also found two real bugs in the code under test, but so did Hypothesis alone. Nagini proved a rebuilt core, but cannot read code that walks through text character by character. | 30 seconds of computing time per case. |
| **Can the cost of a task be predicted?** 6 work packages, an estimating script | Far off: the actual price was 4 % of the estimate (median), the working time 55 %. All 153 acceptance tests passed at the first attempt. | One package has no price and is not counted. |

## What does code from real projects look like?

The experiments above use tasks made for testing. I also measured code from practice: 8 of my Python projects, built with rules + plugins since August, next to 11 well-known ones,
among them click, httpx, black, paperless-ngx and mem0. The projects and measures were fixed beforehand.

| Median | 8 projects with rules + plugins | 11 well-known projects |
|---|---:|---:|
| Share of complexity in functions above 10 | 11 % | 14 % |
| Functions longer than 50 lines | 4.3 % | 5.2 % |
| Code in files longer than 500 lines | 11 % | 32 % |
| Tests per 1,000 lines | 87 | 62 |
| Functions with full type hints | 100 % | 92 % |
| Broad `except` per 1,000 lines | 1.4 | 3.1 |

**Result: in these measures the code built this way is level with established projects or ahead of them.** Not everywhere: in RuleBolt itself, 27 % of the complexity sits in large functions.

**Limits.** This counts how code is built, not whether it is correct. The projects differ in size and purpose, and I chose them. The table does not show whether the setup is the reason. Most of the 8 projects are private, so you cannot check this table yourself.

## What is not measured

- **Whether rules and hooks prevent damage.** Stopping dangerous commands and protecting secrets is what they are for, and none of the comparisons tested it.
- **Long work** over many sessions, large projects, other languages than Python, and working together with a person.
- **Whether a setup is better that loads only what is used.** That is the next experiment.

## Data and scripts

| File | Content |
|---|---|
| [`data/bug-fixes.csv`](data/bug-fixes.csv) | every one of the 72 runs |
| [`data/programs.csv`](data/programs.csv) | every program and setup |
| [`evaluate.py`](evaluate.py) | recomputes the tables of both large comparisons |
| [`guards.py`](guards.py) | repeats the deny pattern and hook test |
| [`charts.py`](charts.py) | draws the charts |

```bash
python experiments/evaluate.py
python experiments/guards.py     # needs Claude Code
```

The other experiments are reported here without raw data, because they contain private code or logs.
Found a mistake, or measured something different? [Open an issue](https://github.com/patricznr1/rulebolt/issues/new/choose).
