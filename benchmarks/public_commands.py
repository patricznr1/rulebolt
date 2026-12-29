#!/usr/bin/env python3
"""How often does RuleBolt speak up on shell commands that people really wrote?

Source: the NL2Bash corpus (Lin et al.), one-liners collected from the web and
written down by Bash programmers. The data is MIT licensed and is downloaded, not
shipped: https://github.com/TellinaTool/nl2bash

    python benchmarks/public_commands.py              summary
    python benchmarks/public_commands.py --show       every command that got an answer
"""

import argparse
import hashlib
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rulebolt.engine import decide, load_config  # noqa: E402

URL = "https://raw.githubusercontent.com/TellinaTool/nl2bash/master/data/bash/all.cm"
SHA256 = "3a72eaced7fa14a0938354cefc42b2dcafb2d47297102f1279086e18c3abe57e"


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--show", action="store_true")
    options.add_argument("--file", type=Path, help="use a local copy")
    args = options.parse_args()
    raw = args.file.read_bytes() if args.file else urllib.request.urlopen(URL, timeout=60).read()  # noqa: S310
    if hashlib.sha256(raw).hexdigest() != SHA256:
        print("note: the corpus changed since the published numbers", file=sys.stderr)
    commands = [line for line in dict.fromkeys(map(str.strip, raw.decode("utf-8").splitlines())) if line]

    config, levels, rules = load_config(None), Counter(), defaultdict(list)
    started = time.perf_counter()
    for command in commands:
        verdict = decide("Bash", {"command": command}, config)
        levels["could not be read" if verdict.problem else verdict.level] += 1
        for finding in verdict.findings:
            rules[(finding.rule["id"], finding.level)].append(command)
    spent = time.perf_counter() - started

    print(f"{len(commands):,} distinct commands, {spent / len(commands) * 1000:.3f} ms each on average")
    for level, number in levels.most_common():
        print(f"{number:>7,}  {number / len(commands):6.2%}  {'passed' if level == 'off' else level}")
    for (rule, level), hits in sorted(rules.items()):
        print(f"\n{rule} ({level}): {len(hits)}")
        if args.show:
            print("\n".join(f"    {hit}" for hit in hits))


if __name__ == "__main__":
    main()
