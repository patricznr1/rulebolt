"""The hook answers in Claude Code's format, and never crashes."""

import json
import os
import subprocess
import sys

import pytest
from helpers import ROOT

from rulebolt import hook
from rulebolt.engine import load_config


def event(command, **more):
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, **more})


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path / "project"))
    monkeypatch.delenv("RULEBOLT_DATA", raising=False)
    (tmp_path / "data").mkdir()
    (tmp_path / "project").mkdir()
    return tmp_path


def decision(command):
    return hook.handle(event(command)).get("hookSpecificOutput", {}).get("permissionDecision")


def test_block_ask_warn_pass():
    assert decision("rm -rf /") == "deny"
    assert decision("rm -rf src") == "ask"
    warned = hook.handle(event("pytest | tail"))["hookSpecificOutput"]
    assert "permissionDecision" not in warned and "RB-TEST-001" in warned["additionalContext"]
    assert hook.handle(event("ls")) == {}


@pytest.mark.parametrize("raw", ["", "{", "[]", "{}", '{"tool_name": "Bash", "tool_input": 5}'])
def test_broken_input_asks_a_person(raw):
    assert hook.handle(raw)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_own_config_can_loosen(clean):
    (clean / "data/config.json").write_text('{"rules": {"RB-FS-002": "off"}}')
    assert decision("rm -rf src") is None


def test_project_config_can_only_tighten(clean):
    project = clean / "project/.rulebolt.json"
    project.write_text('{"rules": {"RB-FS-001": "off", "RB-FS-002": "block"}, "mode": "observe"}')
    assert decision("rm -rf /") == "deny"
    assert decision("rm -rf src") == "deny"


def test_wrong_config_asks_instead_of_guessing(clean):
    (clean / "data/config.json").write_text('{"rules": {"RB-FS-999": "off"}}')
    answer = hook.handle(event("ls"))["hookSpecificOutput"]
    assert answer["permissionDecision"] == "ask" and "RB-FS-999" in answer["permissionDecisionReason"]


def test_observe_reports_without_stopping(clean):
    (clean / "data/config.json").write_text('{"mode": "observe"}')
    answer = hook.handle(event("rm -rf /"))
    assert "hookSpecificOutput" not in answer and "RB-FS-001" in answer["systemMessage"]


def test_log_never_contains_the_command(clean):
    hook.handle(event("echo $API_KEY hunter2"))
    text = (clean / "data/log.jsonl").read_text()
    assert "RB-SEC-003" in text and "hunter2" not in text


def test_secret_in_a_file_is_not_repeated():
    key = "ghp_" + "A" * 36
    raw = json.dumps({"tool_name": "Write", "tool_input": {"file_path": "a.py", "content": key}})
    answer = json.dumps(hook.handle(raw))
    assert "deny" in answer and key not in answer


def test_edit_that_only_keeps_an_old_match_passes():
    data = {"file_path": "tests/test_a.py", "old_string": "it.skip('a')", "new_string": "it.skip('a') // x"}
    assert hook.handle(json.dumps({"tool_name": "Edit", "tool_input": data})) == {}


def test_huge_command_asks():
    assert decision("echo " + "a" * 300_000) == "ask"


def test_defaults_load_without_any_file(monkeypatch):
    monkeypatch.delenv("CLAUDE_PLUGIN_DATA")
    assert load_config(None).mode == "enforce"


def test_launcher_runs_the_hook():
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)}
    done = subprocess.run(
        ["sh", str(ROOT / "hooks/run.sh")], input=event("git push --force"), capture_output=True, text=True, env=env
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.skipif(os.name == "nt", reason="needs a POSIX PATH")
def test_launcher_without_python_says_so(tmp_path):
    env = {"PATH": str(tmp_path), "CLAUDE_PLUGIN_ROOT": str(ROOT)}
    done = subprocess.run(["/bin/sh", str(ROOT / "hooks/run.sh")], input="{}", capture_output=True, text=True, env=env)
    assert done.returncode == 0 and "not protecting" in json.loads(done.stdout)["systemMessage"]


def test_runtime_needs_only_the_standard_library():
    code = "import sys; import rulebolt.hook; print([m for m in sys.modules if 'site-packages' in str(getattr(sys.modules[m], '__file__', ''))])"
    done = subprocess.run([sys.executable, "-S", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert done.stdout.strip() == "[]", done.stderr
