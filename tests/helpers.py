"""Shared by the tests: read the examples that sit next to each rule."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def as_call(example):
    """`Read: .env`, `Write: a.py << text`, `PowerShell: gci` or a plain shell command."""
    match = re.match(r"^(Read|Write|Edit|PowerShell): (.*)$", example, re.S)
    if not match:
        return "Bash", {"command": example}
    tool, rest = match.groups()
    if tool == "PowerShell":
        return tool, {"command": rest}
    path, _, text = rest.partition(" << ")
    # `{36}` stands for that many characters, so that no key-shaped text sits in this repository
    text = re.sub(r"\{(\d+)\}", lambda m: "A" * int(m.group(1)), text)
    if tool == "Read":
        return tool, {"file_path": path}
    return tool, {"file_path": path, ("content" if tool == "Write" else "new_string"): text}
