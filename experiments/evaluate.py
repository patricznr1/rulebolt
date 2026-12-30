#!/usr/bin/env python3
"""Recompute the tables of the two large experiments from the data in experiments/data.

python experiments/evaluate.py
"""

import csv
import random
from pathlib import Path
from statistics import fmean, median

DATA = Path(__file__).resolve().parent / "data"
SETUPS = ("plain", "rules", "ecc")
DRAWS = 100_000


def read(name):
    """One list of rows per setup, in the same order of tasks."""
    with open(DATA / name, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    return {setup: [row for row in rows if row["setup"] == setup] for setup in SETUPS}


def column(rows, name):
    return [float(row[name] or 0) for row in rows]


def p_value(differences):
    """Two-sided permutation test on the mean: how often do random signs give a gap this large?"""
    dice, observed = random.Random(20261229), abs(sum(differences)) - 1e-9
    hits = sum(abs(sum(d if dice.random() < 0.5 else -d for d in differences)) >= observed for _ in range(DRAWS))
    return (hits + 1) / (DRAWS + 1)


def show(title, values):
    print(f"  {title:<42}" + "".join(f"{value:>12}" for value in values))


def bug_fixes():
    data = read("bug-fixes.csv")
    # One run hit the time limit and has no price, so price and time leave that task out for everyone.
    unpriced = {row["task"] for rows in data.values() for row in rows if not row["list_price_usd"]}
    priced = {setup: [row for row in rows if row["task"] not in unpriced] for setup, rows in data.items()}
    print(f"Bug fixes: {len(data['plain'])} tasks, price and time without {', '.join(unpriced)}")
    show("", SETUPS)
    show("solved", [f"{sum(column(data[s], 'solved')):.0f}" for s in SETUPS])
    show("list price, USD", [f"{sum(column(priced[s], 'list_price_usd')):.2f}" for s in SETUPS])
    show("minutes", [f"{sum(column(priced[s], 'minutes')):.0f}" for s in SETUPS])
    show("minutes per task, median", [f"{median(column(priced[s], 'minutes')):.1f}" for s in SETUPS])
    show("rejected calls", [f"{sum(column(priced[s], 'rejected_calls')):.0f}" for s in SETUPS])
    show("blind judge, of 15", [f"{fmean(column(data[s], 'judge_points')):.2f}" for s in SETUPS])


def programs():
    data = read("programs.csv")
    print(f"\nPrograms: {len(data['plain'])} tasks")
    show("", SETUPS)
    for name in ("function", "structure", "handover", "judge_mark", "planted_errors_found_pct"):
        show(name, [f"{fmean(column(data[s], name)):.1f}" for s in SETUPS])
    for name in ("price_steps_1_2_usd", "price_step_3_usd", "complex_functions", "files", "mypy_errors", "own_tests"):
        show(name, [f"{sum(column(data[s], name)):.0f}" for s in SETUPS])
    show("hours, steps 1 and 2", [f"{sum(column(data[s], 'minutes_steps_1_2')) / 60:.1f}" for s in SETUPS])
    typed = [100 * sum(column(data[s], "typed_functions")) / sum(column(data[s], "functions")) for s in SETUPS]
    show("typed functions, %", [f"{value:.1f}" for value in typed])
    print("\n  rules minus the other setup, points (p before correcting for six tests)")
    for other in ("plain", "ecc"):
        for name in ("function", "structure", "handover"):
            pairs = zip(column(data["rules"], name), column(data[other], name))
            gaps = [mine - theirs for mine, theirs in pairs]
            print(f"  {name:<10} against {other:<6} {fmean(gaps):+6.1f}   p = {p_value(gaps):.4f}")


if __name__ == "__main__":
    bug_fixes()
    programs()
