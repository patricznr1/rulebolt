"""Claude Code hook: reads one PreToolUse event from stdin, prints the decision."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from .engine import Verdict, data_dir, decide, load_config

MAX_LOG_BYTES = 1_000_000


def message(verdict: Verdict) -> str:
    if verdict.problem:
        return f"RuleBolt could not check this call: {verdict.problem}. Please look at it yourself."
    parts = []
    for finding in verdict.findings:
        rule = finding.rule
        parts.append(
            f"{rule['id']} {rule['title']}\n"
            f"  Found:   {finding.evidence}\n"
            f"  Why:     {rule['why']}\n"
            f"  Instead: {rule['instead']}"
        )
    return "\n\n".join(parts)


def answer(verdict: Verdict, mode: str = "enforce") -> Dict[str, Any]:
    if verdict.level == "off":
        return {}
    text = message(verdict)
    if mode == "observe" and verdict.findings:
        rules = ", ".join(f"{f.rule['id']} ({f.level})" for f in verdict.findings)
        return {"systemMessage": f"RuleBolt is observing. It would have acted on: {rules}"}
    output: Dict[str, Any] = {"hookEventName": "PreToolUse"}
    if verdict.level == "warn":
        output["additionalContext"] = text
    else:
        output["permissionDecision"] = "deny" if verdict.level == "block" else "ask"
        output["permissionDecisionReason"] = text
    return {"hookSpecificOutput": output}


def log(verdict: Verdict, tool: str, mode: str) -> None:
    """Rule, level and tool only. Commands can contain secrets, so they stay out."""
    folder = data_dir()
    if folder is None or verdict.level == "off":
        return
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "log.jsonl"
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            path.replace(folder / "log.old.jsonl")
        with path.open("a", encoding="utf-8") as handle:
            for rule, level in [(f.rule["id"], f.level) for f in verdict.findings] or [("unchecked", "ask")]:
                record = {"time": int(time.time()), "rule": rule, "level": level, "tool": tool, "mode": mode}
                handle.write(json.dumps(record) + "\n")
    except OSError:
        pass  # a full disk must not stop the check itself


def project_dir(event: Dict[str, Any]) -> Optional[Path]:
    value = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd")
    return Path(value) if isinstance(value, str) and value else None


def handle(raw: str) -> Dict[str, Any]:
    """Never raises. If the check itself breaks, a person decides."""
    try:
        event = json.loads(raw)
        tool, data = event["tool_name"], event.get("tool_input") or {}
        config = load_config(project_dir(event))
        verdict = decide(tool, data, config)
        log(verdict, tool, config.mode)
        return answer(verdict, config.mode)
    except Exception as error:  # noqa: BLE001 - every failure ends in a question
        return answer(Verdict("ask", problem=f"{type(error).__name__}: {error}"))


def main() -> int:
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    sys.stdout.write(json.dumps(handle(raw)))
    return 0
