#!/usr/bin/env python3
"""End to end: install RuleBolt into a real Claude Code, let it stop a command, remove it.

No model and no account are needed. A small local server plays the model: it answers
the first request with one tool call and records what Claude Code sends back.

    python tests/e2e/run.py            needs `claude` on the PATH
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FakeModel(BaseHTTPRequestHandler):
    command = ""
    results = []
    prompt = ""

    def log_message(self, *_):
        pass

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    do_GET = do_HEAD

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        if "count_tokens" in self.path:
            return self.reply_json({"input_tokens": 1})
        seen = [
            block
            for message in body.get("messages", [])
            if isinstance(message.get("content"), list)
            for block in message["content"]
            if block.get("type") == "tool_result"
        ]
        FakeModel.results.extend(json.dumps(block.get("content")) for block in seen)
        if body.get("messages"):
            FakeModel.prompt = json.dumps(body["messages"])
        has_bash = any(tool.get("name") == "Bash" for tool in body.get("tools", []))
        call = has_bash and not seen
        if call:
            block = {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {}}
            delta = {
                "type": "input_json_delta",
                "partial_json": json.dumps({"command": FakeModel.command, "description": "test"}),
            }
        else:
            block, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}
        message = {
            "id": "msg_1", "type": "message", "role": "assistant", "model": body.get("model", "x"),
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }  # fmt: skip
        if not body.get("stream"):
            content = {"type": "text", "text": "done"}
            return self.reply_json({**message, "content": [content], "stop_reason": "end_turn"})
        stop = "tool_use" if call else "end_turn"
        events = [
            {"type": "message_start", "message": message},
            {"type": "content_block_start", "index": 0, "content_block": block},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop, "stop_sequence": None},
                "usage": {"output_tokens": 1},
            },
            {"type": "message_stop"},
        ]
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for item in events:
            self.wfile.write(f"event: {item['type']}\ndata: {json.dumps(item)}\n\n".encode())

    def reply_json(self, data):
        payload = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main():
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("claude is not on the PATH")
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as folder:
        home, project = Path(folder, "home"), Path(folder, "project")
        home.mkdir()
        project.mkdir()
        # A fresh environment: nothing of the person running this test gets in.
        env = {
            "PATH": os.environ["PATH"], "HOME": str(home), "USERPROFILE": str(home),
            "CLAUDE_CONFIG_DIR": str(home / ".claude"),
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}", "ANTHROPIC_API_KEY": "test-key",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "NO_PROXY": "127.0.0.1",
        }  # fmt: skip

        slow = Path(folder, "slow")  # a Python that never answers
        slow.mkdir()
        (slow / "python3").write_text("#!/bin/sh\nexec sleep 60\n")
        (slow / "python3").chmod(0o755)

        def run(*args):
            done = subprocess.run(
                [claude, *args],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
                stdin=subprocess.DEVNULL,
            )
            return done.returncode, done.stdout + done.stderr

        def session(command):
            FakeModel.command, FakeModel.results = command, []
            code, output = run("-p", "go", "--allowedTools", "Bash")
            return " ".join(FakeModel.results) or f"no tool result, exit {code}: {output}"

        def expect(name, ok, detail):
            print(("ok    " if ok else "FAIL  ") + name)
            if not ok:
                print(detail)
                raise SystemExit(1)

        marker = project / "keep"
        marker.mkdir()
        (marker / "work.txt").write_text("work")

        code, output = run("plugin", "marketplace", "add", str(ROOT))
        expect("marketplace add", code == 0, output)
        code, output = run("plugin", "install", "rulebolt@rulebolt")
        expect("install", code == 0, output)

        result = session("git push --force origin main")
        expect("block: force push is denied with a reason", "RB-GIT-001" in result, result)
        result = session("rm -rf keep")
        expect("ask: denied when nobody can answer", "RB-FS-002" in result and marker.exists(), result)
        result = session("echo hello-from-bash")
        expect("pass: harmless command runs", "hello-from-bash" in result and "RB-" not in result, result)

        env["PATH"] = f"{slow}{os.pathsep}{os.environ['PATH']}"
        result = session("rm -rf keep")
        env["PATH"] = os.environ["PATH"]
        expect("timeout: a check that never answers stops the call", "timed out" in result and marker.exists(), result)

        # Documented in docs/limits.md: a project's Claude Code settings can switch plugins off.
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir()
        for name, value in (("disableAllHooks", True), ("enabledPlugins", {"rulebolt@rulebolt": False})):
            settings.write_text(json.dumps({name: value}))
            result = session("git push --force origin main")
            expect(f"known limit: {name} in a project switches RuleBolt off", "RB-GIT-001" not in result, result)
        shutil.rmtree(settings.parent)

        FakeModel.command = "true"
        run("-p", "/rulebolt:status", "--allowedTools", "Bash")
        found = re.search(r"```bash\n(.+?)\n```", FakeModel.prompt.replace("\\n", "\n").replace('\\"', '"'), re.S)
        expect(
            "status command is offered with real paths", bool(found) and "${" not in found.group(1), FakeModel.prompt
        )
        result = session(found.group(1))
        expect("status shows what was stopped", "RB-GIT-001" in result and "Rules:" in result, result)

        data = home / ".claude/plugins/data"
        logs = list(data.rglob("log.jsonl"))
        expect("log is in the plugin folder", len(logs) == 1 and not list(project.rglob("log.jsonl")), logs)

        code, output = run("plugin", "uninstall", "rulebolt@rulebolt")
        expect("uninstall", code == 0, output)
        code, output = run("plugin", "marketplace", "remove", "rulebolt")
        expect("marketplace remove", code == 0, output)
        expect("log and settings are gone", not list(data.rglob("log.jsonl")), list(data.rglob("*")))
        result = session("rm -rf keep")
        expect("after removal nothing is stopped", not marker.exists(), result)
    print("end to end passed")


if __name__ == "__main__":
    sys.exit(main())
