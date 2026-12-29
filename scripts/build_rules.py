#!/usr/bin/env python3
"""Compile rules/*.toml into rulebolt/rules.json and docs/rules.md.

TOML is for people: comments, readable patterns, examples next to each rule.
JSON is for the hook: it loads fast and needs nothing but Python itself.

    python scripts/build_rules.py          write the file
    python scripts/build_rules.py --check  fail if it is out of date
"""

import json
import re
import sys
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "rulebolt" / "rules.json"
CATALOG = ROOT / "docs" / "rules.md"
REQUIRED = {"id", "title", "group", "level", "why", "instead", "match", "examples"}
MATCH_KEYS = {
    "command": set(
        [
            "kind",
            "programs",
            "sub",
            "flags",
            "short",
            "not_flags",
            "not_short",
            "value_flags",
            "windows_flags",
            "no_args",
            "needs_args",
            "arg",
            "not_arg",
            "target",
            "unless_all_targets",
            "unless_text",
            "piped",
            "unless_piped_to",
            "piped_from",
            "writes",
            "pattern_first",
            "ignore_values_of",
        ]
    ),
    "path": {"kind", "tools", "path"},
    "content": {"kind", "path", "not_path", "content", "secret"},
}


def fill(value, shared):
    if isinstance(value, str):
        for name, pattern in shared.items():
            value = value.replace("{" + name + "}", pattern)
        return value
    if isinstance(value, list):
        return [fill(item, shared) for item in value]
    if isinstance(value, dict):
        return {key: fill(item, shared) for key, item in value.items()}
    return value


def load():
    shared = tomllib.loads((ROOT / "rules" / "_shared.toml").read_text(encoding="utf-8"))
    rules = []
    for path in sorted((ROOT / "rules").glob("RB-*.toml")):
        rule = tomllib.loads(path.read_text(encoding="utf-8"))
        missing = REQUIRED - set(rule)
        if missing or rule["id"] != path.stem:
            raise SystemExit(f"{path.name}: missing {sorted(missing)} or id does not match the file name")
        if rule["level"] not in ("warn", "ask", "block"):
            raise SystemExit(f"{path.name}: unknown level {rule['level']}")
        if not rule["examples"].get("block") or not rule["examples"].get("pass"):
            raise SystemExit(f"{path.name}: needs examples that match and examples that pass")
        rule["match"] = fill(rule["match"], shared)
        for match in rule["match"]:
            unknown = set(match) - MATCH_KEYS[match["kind"]]
            if unknown:
                raise SystemExit(f"{path.name}: unknown match keys {sorted(unknown)}")
            for key in (
                "arg",
                "not_arg",
                "target",
                "unless_all_targets",
                "unless_text",
                "writes",
                "path",
                "not_path",
                "content",
            ):
                if key in match:
                    re.compile(match[key])
        rules.append(rule)
    return rules


def catalog(rules):
    """The rule catalog. Every example in it is also a test."""
    out = [
        "# Rule catalog",
        "",
        "Generated from [`rules/`](../rules) by `python scripts/build_rules.py`. Do not edit by hand.",
        "Every example on this page is also a test.",
    ]
    for group in dict.fromkeys(rule["group"] for rule in rules):
        out += ["", f"## {group}"]
        for rule in (r for r in rules if r["group"] == group):
            out += ["", f"### {rule['id']}: {rule['title']}", "", f"Level: **{rule['level']}**", ""]
            out += [rule["why"], "", f"**Instead:** {rule['instead']}", ""]
            for title, key in (("Matches", "block"), ("Passes", "pass")):
                examples = rule["examples"][key]
                out += [f"<details><summary>{title} ({len(examples)})</summary>", "", "```text"]
                out += examples
                out += ["```", "", "</details>", ""]
    return "\n".join(out).rstrip() + "\n"


def main():
    rules = load()
    files = {CATALOG: catalog(rules)}
    for rule in rules:
        rule.pop("examples")
    files[TARGET] = json.dumps({"rules": rules}, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        for path, text in files.items():
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{path.relative_to(ROOT)} is out of date. Run: python scripts/build_rules.py")
        print(f"{len(rules)} rules, up to date")
        return
    for path, text in files.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(rules)} rules written")


if __name__ == "__main__":
    main()
