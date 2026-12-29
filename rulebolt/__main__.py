"""Command line: check a command, list the rules, show what was stopped."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .engine import LEVELS, data_dir, decide, load_config, load_rules
from .hook import main as hook_main
from .hook import message

COLORS = {"block": "31", "ask": "33", "warn": "36", "off": "32"}
WORDS = {"block": "BLOCKED", "ask": "ASKS YOU", "warn": "WARNS", "off": "ALLOWED"}


def _paint(text: str, level: str) -> str:
    return f"\x1b[1;{COLORS[level]}m{text}\x1b[0m" if sys.stdout.isatty() else text


def check(args: argparse.Namespace) -> int:
    tool = "PowerShell" if args.powershell else "Bash"
    verdict = decide(tool, {"command": args.command}, load_config(Path.cwd()))
    print(_paint(WORDS[verdict.level], verdict.level))
    if verdict.level != "off":
        print(message(verdict))
    return {"off": 0, "warn": 0, "ask": 3, "block": 2}[verdict.level]


def rules(_: argparse.Namespace) -> int:
    config = load_config(Path.cwd())
    for rule in load_rules():
        level = config.levels[rule["id"]]
        changed = "" if level == rule["level"] else f"  (default: {rule['level']})"
        print(f"{rule['id']:<13} {_paint(f'{level:<6}', level)} {rule['title']}{changed}")
    return 0


def status(_: argparse.Namespace) -> int:
    folder, config = data_dir(), load_config(Path.cwd())
    counts = Counter(config.levels.values())
    print(f"RuleBolt {__version__}, mode: {config.mode}")
    print("Rules: " + ", ".join(f"{counts[level]} {level}" for level in reversed(LEVELS) if counts[level]))
    print(f"Your settings: {folder / 'config.json' if folder else 'not available outside Claude Code'}")
    seen: Counter = Counter()
    for name in ("log.old.jsonl", "log.jsonl"):
        if folder and (folder / name).exists():
            for line in (folder / name).read_text(encoding="utf-8").splitlines():
                try:
                    record = json.loads(line)
                    seen[(record["rule"], record["level"])] += 1
                except (ValueError, KeyError):
                    continue
    if not seen:
        print("Nothing stopped yet.")
    for (rule, level), number in seen.most_common():
        print(f"{number:>6}  {rule:<13} {level}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="rulebolt", description="Rules for coding agents that are enforced.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="name", required=True)
    commands.add_parser("hook", help="read a Claude Code hook event from stdin")
    one = commands.add_parser("check", help="show what would happen to a command, without running it")
    one.add_argument("command")
    one.add_argument("--powershell", action="store_true")
    commands.add_parser("rules", help="list all rules and their level")
    commands.add_parser("status", help="show settings and what was stopped so far")
    args = parser.parse_args()
    if args.name == "hook":
        return hook_main()
    return {"check": check, "rules": rules, "status": status}[args.name](args)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
