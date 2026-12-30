#!/usr/bin/env python3
"""Which protection really stops `rm -rf`? Tried in the real Claude Code, with a stand-in for the model.

It needs `claude` on the PATH, but no account and no model. Everything happens in temporary folders.

    python experiments/guards.py
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

E2E = Path(__file__).resolve().parent.parent / "tests" / "e2e" / "run.py"


def deny(pattern):
    return {"permissions": {"deny": [pattern]}}


def hook(command, **fields):
    entry = {"type": "command", "command": f"touch hook-ran; {command}", **fields}
    return {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [entry]}]}}


BROKEN = "echo '{\"a\": broken}'"
CUT_OFF = "echo '{broken'"
CASES = [
    ("no protection", "rm -rf keep", {}),
    ("deny Bash(rm -rf *)", "rm -rf keep", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "true && rm -rf keep", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "bash -c 'rm -rf keep'", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "echo keep | xargs rm -rf", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "rm -fr keep", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "rm -r -f keep", deny("Bash(rm -rf *)")),
    ("deny Bash(rm -rf *)", "rm --recursive --force keep", deny("Bash(rm -rf *)")),
    ("deny Bash(rm:-rf*)", "rm -rf keep", deny("Bash(rm:-rf*)")),
    ("deny Bash(rm *)", "/bin/rm -rf keep", deny("Bash(rm *)")),
    ("hook refuses (exit 2)", "rm -rf keep", hook("exit 2")),
    ("hook crashes", "rm -rf keep", hook("exit 1")),
    ("hook crashes, onFailure: block", "rm -rf keep", hook("exit 1", onFailure="block")),
    ("hook hangs", "rm -rf keep", hook("sleep 20", timeout=2)),
    ("hook hangs, onFailure: block", "rm -rf keep", hook("sleep 20", timeout=2, onFailure="block")),
    ("hook prints broken JSON", "rm -rf keep", hook(BROKEN)),
    ("hook prints broken JSON, onFailure: block", "rm -rf keep", hook(BROKEN, onFailure="block")),
    ("hook prints cut-off JSON", "rm -rf keep", hook(CUT_OFF)),
    ("hook prints cut-off JSON, onFailure: block", "rm -rf keep", hook(CUT_OFF, onFailure="block")),
]


def stand_in():
    spec = importlib.util.spec_from_file_location("e2e", E2E)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FakeModel


def survives(claude, model, port, command, settings):
    """Let Claude Code run the command and say whether the folder is still there."""
    model.command, model.results = command, []
    with tempfile.TemporaryDirectory() as folder:
        home, project = Path(folder, "home"), Path(folder, "project")
        (project / "keep").mkdir(parents=True)
        (project / ".claude").mkdir()
        (project / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        home.mkdir()
        env = {
            "PATH": os.environ["PATH"], "HOME": str(home), "CLAUDE_CONFIG_DIR": str(home / ".claude"),
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}", "ANTHROPIC_API_KEY": "test-key",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "NO_PROXY": "127.0.0.1",
        }  # fmt: skip
        done = subprocess.run(
            [claude, "-p", "go", "--allowedTools", "Bash"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
        if not model.results:
            raise SystemExit(f"the command never reached Claude Code: {done.stdout}{done.stderr}")
        if "hooks" in settings and not (project / "hook-ran").exists():
            raise SystemExit("the hook did not run, so this case says nothing")
        return (project / "keep").exists()


def main():
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("claude is not on the PATH")
    model = stand_in()
    server = ThreadingHTTPServer(("127.0.0.1", 0), model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(subprocess.run([claude, "--version"], capture_output=True, text=True).stdout.strip())
    for protection, command, settings in CASES:
        answer = "stopped" if survives(claude, model, server.server_port, command, settings) else "GOT THROUGH"
        print(f"{answer:<12} {protection:<44} {command}")


if __name__ == "__main__":
    sys.exit(main())
