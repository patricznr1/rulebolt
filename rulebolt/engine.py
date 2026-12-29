"""Decide what happens to one tool call.

Levels, from weakest to strongest: off, warn, ask, block.
The strongest matching rule wins; every matching rule is reported.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from functools import cache, lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .shell import LITERAL_DOLLAR, Command, parse

LEVELS = ("off", "warn", "ask", "block")
SHELL_TOOLS = ("Bash", "PowerShell", "Monitor")
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
PATH_FIELDS = ("file_path", "notebook_path", "path")
MAX_COMMAND_CHARS = 200_000

Rule = Dict[str, Any]


@dataclass(frozen=True)
class Finding:
    rule: Rule
    level: str
    evidence: str


@dataclass(frozen=True)
class Verdict:
    level: str = "off"
    findings: Tuple[Finding, ...] = ()
    problem: str = ""


@cache
def _regex(pattern: str) -> "re.Pattern[str]":
    return re.compile(pattern, re.IGNORECASE)


@lru_cache(maxsize=1)
def load_rules() -> Tuple[Rule, ...]:
    path = Path(__file__).with_name("rules.json")
    return tuple(json.loads(path.read_text(encoding="utf-8"))["rules"])


# -- configuration ------------------------------------------------------


def _read_config(path: Path) -> Dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return {}
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    rules = data.get("rules", {})
    if not isinstance(rules, dict):
        raise ValueError(f'"rules" in {path.name} must be an object')
    known = {rule["id"] for rule in load_rules()}
    for name, level in rules.items():
        if name not in known:
            raise ValueError(f"{path.name} names an unknown rule: {name}")
        if level not in LEVELS:
            raise ValueError(f"{path.name}: {name} must be one of {', '.join(LEVELS)}")
    if data.get("mode", "enforce") not in ("enforce", "observe"):
        raise ValueError(f'{path.name}: "mode" must be "enforce" or "observe"')
    return data


def data_dir() -> Optional[Path]:
    value = os.environ.get("RULEBOLT_DATA") or os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(value) if value else None


@dataclass(frozen=True)
class Config:
    levels: Dict[str, str]
    mode: str = "enforce"


def load_config(project: Optional[Path]) -> Config:
    """Your own config may change any rule. A project's config may only tighten.

    A cloned repository is not trusted: if its config could switch rules off,
    every malicious repository would ship one that does.
    """
    levels = {rule["id"]: rule["level"] for rule in load_rules()}
    folder = data_dir()
    own = _read_config(folder / "config.json") if folder else {}
    levels.update(own.get("rules", {}))
    if project:
        for name, level in _read_config(project / ".rulebolt.json").get("rules", {}).items():
            if LEVELS.index(level) > LEVELS.index(levels[name]):
                levels[name] = level
    return Config(levels, own.get("mode", "enforce"))


# -- matching -----------------------------------------------------------


def _plain(args: Sequence[str], value_flags: Iterable[str]) -> List[str]:
    """Arguments without options and without the values of the given options."""
    values, out, index, ended = set(value_flags), [], 0, False
    while index < len(args):
        arg = args[index]
        if not ended and arg in ("--", "--end-of-options"):
            ended = True
        elif not ended and arg.startswith("-") and arg != "-":
            if arg in values:
                index += 1
        else:
            out.append(arg)
        index += 1
    return out


def _options(args: Sequence[str], value_flags: Iterable[str]) -> List[str]:
    values, out, index = set(value_flags), [], 0
    letters = {value[1] for value in values if re.match(r"^-[A-Za-z]$", value)}
    while index < len(args) and args[index] not in ("--", "--end-of-options"):
        arg = args[index]
        if arg.startswith("-") and arg != "-":
            cluster = re.match(r"^-[A-Za-z]+$", arg)
            cut = next((i for i, c in enumerate(arg) if cluster and i and c in letters), None)
            out.append(arg if cut is None else arg[: cut + 1])  # in `-en` the `n` is the value of `-e`
            if arg in values:
                index += 1
        index += 1
    return out


def _without_values(args: Sequence[str], flags: Sequence[str]) -> List[str]:
    out, index = [], 0
    while index < len(args):
        if args[index].lower() in flags:
            index += 2
            continue
        if not args[index].lower().startswith(tuple(flag + "=" for flag in flags)):
            out.append(args[index])
        index += 1
    return out


def _has_flag(options: Sequence[str], long: Sequence[str], short: str) -> bool:
    for option in options:
        lowered = option.lower()
        for name in long:
            name = name.lower()
            if lowered == name or lowered.startswith((name + "=", name + ":")):
                return True
        if short and re.match(r"^-[A-Za-z]+$", option) and set(option[1:]) & set(short):
            return True
    return False


GIT_GLOBAL = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env")


def _command_matches(match: Dict[str, Any], command: Command, peers: Sequence[Command]) -> bool:
    if not command.words:
        return False
    if "writes" in match:
        return any(_regex(match["writes"]).search(target) for target in command.writes)
    if "programs" in match and not any(
        re.fullmatch(pattern, command.program, re.IGNORECASE) for pattern in match["programs"]
    ):
        return False

    value_flags = tuple(match.get("value_flags", ())) + (GIT_GLOBAL if command.program == "git" else ())
    args = list(command.args)
    if "windows_flags" in match and not any(a.lower() in match["windows_flags"] for a in args):
        return False

    if "sub" in match:
        plain = _plain(args, value_flags)
        chosen = next((s for s in match["sub"] if plain[: len(s.split())] == s.split()), None)
        if chosen is None:
            return False
        for word in chosen.split():
            args = args[args.index(word) + 1 :]
    options, plain = _options(args, value_flags), _plain(args, value_flags)

    if ("flags" in match or "short" in match) and not _has_flag(
        options, match.get("flags", ()), match.get("short", "")
    ):
        return False
    if (
        ("not_flags" in match or "not_short" in match)
        and _has_flag(options, match.get("not_flags", ()), match.get("not_short", ""))
        and not any(option.startswith("--no-dry") for option in options)
    ):
        return False
    if match.get("no_args") and plain:
        return False
    if match.get("needs_args") and not plain:
        return False
    if "ignore_values_of" in match:
        args = _without_values(args, match["ignore_values_of"])
    if "arg" in match and not any(_regex(match["arg"]).search(arg) for arg in args):
        return False
    if "not_arg" in match and any(_regex(match["not_arg"]).search(arg) for arg in args):
        return False
    if match.get("pattern_first") and not _has_flag(options, ("--regexp", "--file"), "ef"):
        plain = plain[1:]  # `grep PATTERN file`: the pattern is not a file
    if "unless_text" in match and _regex(match["unless_text"]).search(" ".join(command.words) + " "):
        return False
    if "target" in match and not any(_regex(match["target"]).search(arg) for arg in plain):
        return False
    if "unless_all_targets" in match and plain:
        if all(_regex(match["unless_all_targets"]).search(arg) for arg in plain):
            return False

    later = [p for p in peers if p.pipeline == command.pipeline and p.stage > command.stage]
    earlier = [p for p in peers if p.pipeline == command.pipeline and p.stage < command.stage]
    if match.get("piped") and (not later or command.pipefail):
        return False
    if "unless_piped_to" in match and later:
        if any(re.search(match["unless_piped_to"], " ".join(p.words)) for p in later):
            return False
    if "piped_from" in match and not any(p.program in match["piped_from"] for p in earlier):
        return False
    return True


def _new_texts(tool: str, data: Dict[str, Any]) -> List[Tuple[str, str]]:
    """(new, old) for every piece of text a write tool is about to store."""
    if tool == "Write":
        return [(str(data.get("content", "")), "")]
    if tool == "NotebookEdit":
        return [(str(data.get("new_source", "")), "")]
    edits = data.get("edits") if isinstance(data.get("edits"), list) else [data]
    return [(str(e.get("new_string", "")), str(e.get("old_string", ""))) for e in edits if isinstance(e, dict)]


def _short(text: str, limit: int = 120) -> str:
    text = " ".join(text.replace(LITERAL_DOLLAR, "$").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _match_rule(rule: Rule, tool: str, data: Dict[str, Any], commands: Sequence[Command]) -> Optional[str]:
    for match in rule["match"]:
        kind = match["kind"]
        if kind == "command" and tool in SHELL_TOOLS:
            for command in commands:
                if _command_matches(match, command, commands):
                    return _short(" ".join(command.words))
        elif kind == "path" and tool in match["tools"]:
            for name in PATH_FIELDS:
                value = data.get(name)
                if isinstance(value, str) and _regex(match["path"]).search(value.replace("\\", "/")):
                    return _short(value)
        elif kind == "content" and tool in WRITE_TOOLS:
            path = str(data.get("file_path", data.get("notebook_path", ""))).replace("\\", "/")
            if "path" in match and not _regex(match["path"]).search(path):
                continue
            if "not_path" in match and _regex(match["not_path"]).search(path):
                continue
            pattern = re.compile(match["content"], re.MULTILINE)
            for new, old in _new_texts(tool, data):
                hit = pattern.search(new)
                if hit and len(pattern.findall(new)) > len(pattern.findall(old)):
                    return path if match.get("secret") else _short(hit.group(0), 80)
    return None


def decide(tool: str, data: Dict[str, Any], config: Optional[Config] = None) -> Verdict:
    config = config or load_config(None)
    commands: Sequence[Command] = ()
    if tool in SHELL_TOOLS:
        text = data.get("command")
        if not isinstance(text, str):
            return Verdict()
        if len(text) > MAX_COMMAND_CHARS:
            return Verdict("ask", problem="this command is too long to check")
        try:
            commands = parse(text, powershell=tool == "PowerShell")
        except (OverflowError, RecursionError) as error:
            return Verdict("ask", problem=str(error))
    findings = []
    for rule in load_rules():
        level = config.levels[rule["id"]]
        if level == "off":
            continue
        evidence = _match_rule(rule, tool, data, commands)
        if evidence is not None:
            findings.append(Finding(rule, level, evidence))
    superseded = {name for f in findings for name in f.rule.get("supersedes", ())}
    findings = [f for f in findings if f.rule["id"] not in superseded]
    findings.sort(key=lambda f: -LEVELS.index(f.level))
    return Verdict(findings[0].level if findings else "off", tuple(findings))
