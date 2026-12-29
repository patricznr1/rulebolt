"""Turn a shell command line into the programs it would actually start.

Rules must never match raw text: `echo "rm -rf /"` prints a string, while
`sudo sh -c 'rm -rf /'` deletes a disk. This module splits a command line the
way a shell does and returns one `Command` per program, with wrappers such as
`sudo`, `timeout`, `xargs` or `bash -c` already opened.

It reads, it never runs anything. Values that only exist at run time (variables,
the output of a substitution) stay as written, for example `$HOME/x`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

MAX_DEPTH = 8
#: A dollar sign that the shell will not expand, as in `'$HOME'` or `\\$HOME`.
LITERAL_DOLLAR = "\ue000"
MAX_COMMANDS = 2000

ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "time", "coproc"}
CLOSERS = {"fi", "done", "esac", "}"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "ash", "fish", "csh", "tcsh"}
POWERSHELLS = {"powershell", "pwsh"}

#: Programs that run another program: options that take a value, and how many
#: plain words come before the inner command.
WRAPPERS: Dict[str, Tuple[frozenset, int]] = {
    "sudo": (
        frozenset(
            [
                "-u",
                "-g",
                "-h",
                "-p",
                "-C",
                "-T",
                "-r",
                "-t",
                "-D",
                "-R",
                "-U",
                "--user",
                "--group",
                "--host",
                "--prompt",
                "--chdir",
            ]
        ),
        0,
    ),
    "doas": (frozenset(["-u", "-C"]), 0),
    "env": (frozenset(["-u", "--unset", "-C", "--chdir"]), 0),
    "timeout": (frozenset(["-k", "-s", "--kill-after", "--signal"]), 1),
    "nice": (frozenset(["-n", "--adjustment"]), 0),
    "ionice": (frozenset(["-c", "-n", "-p", "--class", "--classdata"]), 0),
    "nohup": (frozenset(), 0),
    "setsid": (frozenset(), 0),
    "command": (frozenset(), 0),
    "builtin": (frozenset(), 0),
    "exec": (frozenset(["-a"]), 0),
    "stdbuf": (frozenset(["-i", "-o", "-e", "--input", "--output", "--error"]), 0),
    "time": (frozenset(["-f", "-o", "--format", "--output"]), 0),
    "watch": (frozenset(["-n", "--interval"]), 0),
    "busybox": (frozenset(), 0),
    "wsl": (frozenset(["-d", "-u", "--distribution", "--user", "--cd"]), 0),
    "caffeinate": (frozenset(["-t", "-w"]), 0),
    "parallel": (
        frozenset(
            [
                "-j",
                "-a",
                "-S",
                "-N",
                "-n",
                "-I",
                "--jobs",
                "--arg-file",
                "--sshlogin",
                "--colsep",
                "--joblog",
                "--timeout",
            ]
        ),
        0,
    ),
    "xargs": (
        frozenset(
            [
                "-n",
                "-I",
                "-P",
                "-L",
                "-d",
                "-s",
                "-a",
                "-E",
                "--max-args",
                "--max-procs",
                "--max-lines",
                "--delimiter",
                "--max-chars",
                "--arg-file",
            ]
        ),
        0,
    ),
}

#: `<runner> <word> <command...>`: the inner command is what matters.
RUNNERS = {
    ("uv", "run"),
    ("poetry", "run"),
    ("pipenv", "run"),
    ("pdm", "run"),
    ("hatch", "run"),
    ("bundle", "exec"),
    ("npm", "exec"),
    ("pnpm", "exec"),
    ("yarn", "exec"),
    ("mise", "exec"),
    ("railway", "run"),
    ("doppler", "run"),
    ("op", "run"),
}
PLAIN_RUNNERS = {"npx", "bunx", "pnpx", "uvx"}

CONTAINER_VALUE_FLAGS = frozenset(
    [
        "-e",
        "--env",
        "--env-file",
        "-u",
        "--user",
        "-w",
        "--workdir",
        "--index",
        "-n",
        "--namespace",
        "-c",
        "--container",
        "--context",
        "-f",
        "--file",
        "-p",
        "--project-name",
        "--detach-keys",
    ]
)
SSH_VALUE_FLAGS = frozenset(
    [
        "-b",
        "-c",
        "-D",
        "-E",
        "-e",
        "-F",
        "-I",
        "-i",
        "-J",
        "-L",
        "-l",
        "-m",
        "-O",
        "-o",
        "-p",
        "-Q",
        "-R",
        "-S",
        "-W",
        "-w",
    ]
)


@dataclass(frozen=True)
class Command:
    """One program start: `words[0]` is the program, the rest its arguments."""

    words: Tuple[str, ...]
    pipeline: int = 0
    stage: int = 0
    pipefail: bool = False
    writes: Tuple[str, ...] = ()
    reads: Tuple[str, ...] = ()
    via: Tuple[str, ...] = ()

    @property
    def program(self) -> str:
        return program_name(self.words[0]) if self.words else ""

    @property
    def args(self) -> Tuple[str, ...]:
        return self.words[1:]


def program_name(word: str) -> str:
    """`/usr/bin/RM.exe` becomes `rm`."""
    name = re.split(r"[\\/]", word.strip())[-1]
    if name.lower().endswith((".exe", ".cmd", ".bat")):
        name = name[:-4]
    return name.lower()


@dataclass
class _Word:
    text: str = ""
    quoted: bool = False
    inner: List[str] = field(default_factory=list)


@dataclass
class _Heredoc:
    delimiter: str
    strip_tabs: bool
    expands: bool
    body: str = ""


@dataclass
class _Simple:
    words: List[_Word] = field(default_factory=list)
    writes: List[str] = field(default_factory=list)
    reads: List[str] = field(default_factory=list)
    stdin: List[str] = field(default_factory=list)
    heredocs: List[_Heredoc] = field(default_factory=list)
    pipeline: int = 0
    stage: int = 0


class _Lexer:
    """Split text into simple commands. Linear in the length of the input."""

    def __init__(self, text: str, powershell: bool = False) -> None:
        self.text = text
        self.ps = powershell
        self.escape = "`" if powershell else "\\"
        self.pos = 0
        self.out: List[_Simple] = []
        self.pipeline = 0
        self.current = _Simple()
        self.pending: List[_Heredoc] = []

    def run(self) -> List[_Simple]:
        text, size = self.text, len(self.text)
        while self.pos < size:
            char = text[self.pos]
            if char == "\n":
                self.pos += 1
                if self.current.stage and not self.current.words and not self.pending:
                    continue  # a line that ends in `|` goes on in the next one
                self._end(new_pipeline=True)
                self._read_heredocs()
            elif char in " \t\r":
                self.pos += 1
            elif char == self.escape and text[self.pos + 1 : self.pos + 2] == "\n":
                self.pos += 2
            elif char == "#":
                end = text.find("\n", self.pos)
                self.pos = size if end < 0 else end
            elif char == ";":
                self.pos += 1
                self._end(new_pipeline=True)
            elif char == "&" and text[self.pos + 1 : self.pos + 2] == ">":
                self.pos += 2
                if text[self.pos : self.pos + 1] == ">":
                    self.pos += 1
                self._target(self.current.writes)
            elif char == "&":
                self.pos += 2 if text[self.pos + 1 : self.pos + 2] == "&" else 1
                self._end(new_pipeline=True)
            elif char == "|":
                following = text[self.pos + 1 : self.pos + 2]
                self.pos += 2 if following in ("|", "&") else 1
                self._end(new_pipeline=following == "|")
            elif char in "()":
                condition = self.ps and char == "(" and self.current.words
                last = self.current.words[-1].text.lower() if condition else ""
                self.pos += 1
                self._end(new_pipeline=True)
                if last in ("if", "elseif", "while", "switch"):
                    self.current.words.append(_Word("test"))  # `if ($env:KEY)` shows nothing
            elif self.ps and char in "{}":
                self.pos += 1
                self._end(new_pipeline=True)
            elif char in "<>" and text[self.pos + 1 : self.pos + 2] == "(" and not self.ps:
                word = _Word(quoted=True)
                inner = self._balanced(self.pos + 2)
                word.inner.append(inner)
                word.text = char + "(" + inner + ")"
                self.current.words.append(word)
            elif char in "<>":
                self._redirect()
            else:
                word = self._word()
                if word.text.isdigit() and not word.quoted and text[self.pos : self.pos + 1] in ("<", ">"):
                    continue  # `2>` names a file descriptor
                self.current.words.append(word)
        self._end(new_pipeline=True)
        return self.out

    # -- pieces ---------------------------------------------------------

    def _end(self, new_pipeline: bool) -> None:
        simple = self.current
        simple.pipeline = self.pipeline
        has_content = simple.words or simple.writes or simple.stdin or simple.heredocs
        if has_content:
            self.out.append(simple)
        self.current = _Simple()
        if new_pipeline:
            self.pipeline += 1
        elif has_content:
            self.current.stage = simple.stage + 1
        else:
            self.current.stage = simple.stage

    def _redirect(self) -> None:
        text = self.text
        if text.startswith("<<<", self.pos):
            self.pos += 3
            self._target(self.current.stdin)
            return
        if text.startswith("<<", self.pos) and not self.ps:
            self.pos += 2
            strip = text[self.pos : self.pos + 1] == "-"
            if strip:
                self.pos += 1
            self._spaces()
            word = self._word()
            document = _Heredoc(word.text, strip, not word.quoted)
            self.current.heredocs.append(document)
            self.pending.append(document)
            return
        writing = text[self.pos] == ">"
        self.pos += 1
        while text[self.pos : self.pos + 1] in (">", "|"):
            self.pos += 1
        if text[self.pos : self.pos + 1] == "&":
            self.pos += 1
            match = re.compile(r"[0-9]+-?|-").match(text, self.pos)
            if match:
                self.pos = match.end()
                return
        self._target(self.current.writes if writing else self.current.reads)

    def _spaces(self) -> None:
        while self.text[self.pos : self.pos + 1] in (" ", "\t"):
            self.pos += 1

    def _target(self, into: List[str]) -> None:
        self._spaces()
        if self.pos < len(self.text) and self.text[self.pos] not in "\n;|&":
            word = self._word()
            into.append(word.text)
            if word.inner:  # `> "$(cmd)"` still runs cmd
                self.current.words.append(_Word("", True, word.inner))

    def _read_heredocs(self) -> None:
        for document in self.pending:
            lines = []
            while self.pos < len(self.text):
                end = self.text.find("\n", self.pos)
                end = len(self.text) if end < 0 else end
                line = self.text[self.pos : end]
                self.pos = min(end + 1, len(self.text))
                bare = line.lstrip("\t") if document.strip_tabs else line
                if bare.rstrip("\r") == document.delimiter:
                    break
                lines.append(bare)
            document.body = "\n".join(lines)
        self.pending = []

    def _balanced(self, start: int) -> str:
        """Text up to the closing parenthesis; `start` is just behind the opening one."""
        text, i, depth = self.text, start, 1
        while i < len(text):
            char = text[i]
            if char == self.escape:
                i += 2
                continue
            if char == "'":
                end = text.find("'", i + 1)
                i = len(text) if end < 0 else end + 1
                continue
            if char == '"':
                i = self._skip_double(i + 1)
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    self.pos = i + 1
                    return text[start:i]
            i += 1
        self.pos = len(text)
        return text[start:]

    def _skip_double(self, i: int) -> int:
        text = self.text
        while i < len(text):
            if text[i] == self.escape:
                i += 2
            elif text[i] == '"':
                return i + 1
            else:
                i += 1
        return len(text)

    def _word(self) -> _Word:
        text, word, parts = self.text, _Word(), []
        start = self.pos
        while self.pos < len(text):
            char = text[self.pos]
            if char in " \t\r\n;|&<>()" or (self.ps and char in "{}"):
                break
            if char == self.escape:
                following = text[self.pos + 1 : self.pos + 2]
                if following != "\n":
                    parts.append(LITERAL_DOLLAR if following == "$" else following)
                self.pos += 2
            elif char == "'":
                word.quoted = True
                end = text.find("'", self.pos + 1)
                end = len(text) if end < 0 else end
                parts.append(text[self.pos + 1 : end].replace("$", LITERAL_DOLLAR))
                self.pos = end + 1
            elif char == '"':
                word.quoted = True
                self.pos += 1
                self._double(parts, word)
            elif char == "$" and text[self.pos + 1 : self.pos + 2] == "'" and not self.ps:
                word.quoted = True
                self._ansi_c(parts)
            elif char == "$" or (char == "`" and not self.ps):
                self._expansion(parts, word)
            else:
                parts.append(char)
                self.pos += 1
        if self.pos == start:  # never stand still on unexpected input
            self.pos += 1
        word.text = "".join(parts)
        return word

    def _double(self, parts: List[str], word: _Word) -> None:
        text = self.text
        while self.pos < len(text):
            char = text[self.pos]
            if char == '"':
                self.pos += 1
                return
            if char == self.escape:
                following = text[self.pos + 1 : self.pos + 2]
                if self.ps or following in ('"', "\\", "$", "`"):
                    parts.append(LITERAL_DOLLAR if following == "$" else following)
                elif following != "\n":
                    parts.append(char + following)
                self.pos += 2
            elif char == "$" or (char == "`" and not self.ps):
                self._expansion(parts, word)
            else:
                parts.append(char)
                self.pos += 1

    def _expansion(self, parts: List[str], word: _Word) -> None:
        text = self.text
        if text.startswith("$((", self.pos) and not self.ps:
            begin = self.pos
            self._balanced(self.pos + 2)
            parts.append(text[begin : self.pos])
        elif text.startswith("$(", self.pos):
            inner = self._balanced(self.pos + 2)
            word.inner.append(inner)
            parts.append("$(" + inner + ")")
        elif text.startswith("${", self.pos):
            end = text.find("}", self.pos)
            end = len(text) if end < 0 else end + 1
            parts.append(text[self.pos : end])
            self.pos = end
        elif text[self.pos] == "`":
            end = self.pos + 1
            while end < len(text) and text[end] != "`":
                end += 2 if text[end] == "\\" else 1
            inner = text[self.pos + 1 : end]
            word.inner.append(inner)
            parts.append("$(" + inner + ")")
            self.pos = end + 1
        else:
            parts.append("$")
            self.pos += 1

    def _ansi_c(self, parts: List[str]) -> None:
        text, i, out = self.text, self.pos + 2, []
        plain = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "e": "\x1b"}
        while i < len(text) and text[i] != "'":
            if text[i] != "\\":
                out.append(text[i])
                i += 1
                continue
            match = re.compile(r"\\(?:x([0-9A-Fa-f]{1,2})|([0-7]{1,3})|u([0-9A-Fa-f]{1,4}))").match(text, i)
            if match:
                base = 8 if match.group(2) else 16
                out.append(chr(int(next(g for g in match.groups() if g), base)))
                i = match.end()
            else:
                out.append(plain.get(text[i + 1 : i + 2], text[i + 1 : i + 2]))
                i += 2
        parts.append("".join(out))
        self.pos = i + 1


class _Reader:
    def __init__(self) -> None:
        self.found: List[Command] = []
        self.pipefail = False
        self.offset = 0

    def read(self, text: str, powershell: bool = False, depth: int = 0, via: Tuple[str, ...] = ()) -> None:
        if depth > MAX_DEPTH or len(self.found) > MAX_COMMANDS:
            raise OverflowError("command is nested too deeply or too long to check")
        text = text.replace(LITERAL_DOLLAR, "$")  # an inner shell expands it after all
        simples = _Lexer(text, powershell).run()
        base = self.offset
        self.offset += len(simples) + 1
        previous: Optional[_Simple] = None
        for simple in simples:
            for word in simple.words:
                for inner in word.inner:
                    self.read(inner, powershell, depth + 1, via)
            for document in simple.heredocs:
                if document.expands and ("$(" in document.body or "`" in document.body):
                    self._substitutions(document.body, depth, via)
            feed = list(simple.stdin) + [document.body for document in simple.heredocs]
            if not feed and simple.stage and previous is not None and previous.pipeline == simple.pipeline:
                feed = _printed(previous)
            words = [word.text for word in simple.words if word.text or word.quoted]
            self._resolve(words, simple, base, feed, powershell, depth, via)
            previous = simple

    def _substitutions(self, body: str, depth: int, via: Tuple[str, ...]) -> None:
        lexer = _Lexer(body)
        while lexer.pos < len(body):
            char = body[lexer.pos]
            if char == "\\":
                lexer.pos += 2
            elif char in "$`":
                word = _Word()
                lexer._expansion([], word)
                for inner in word.inner:
                    self.read(inner, False, depth + 1, via)
            else:
                lexer.pos += 1

    def _emit(self, words: List[str], simple: _Simple, base: int, via: Tuple[str, ...]) -> None:
        self.found.append(
            Command(
                tuple(words),
                base + simple.pipeline,
                simple.stage,
                self.pipefail,
                tuple(simple.writes),
                tuple(simple.reads),
                via,
            )
        )

    def _resolve(
        self,
        words: List[str],
        simple: _Simple,
        base: int,
        feed: List[str],
        ps: bool,
        depth: int,
        via: Tuple[str, ...],
    ) -> None:
        for _ in range(64):
            while words and (words[0] in KEYWORDS or words[0] in CLOSERS or ASSIGNMENT.match(words[0])):
                words = words[1:]
            if ps and words and words[0] in ("&", "."):
                words = words[1:]
            if not words or words[0] in ("for", "case", "select", "function", "in"):
                if simple.writes or simple.reads:
                    self._emit([":"], simple, base, via)
                return
            name = program_name(words[0])
            args = words[1:]

            if name in ("command", "type", "which") and args and args[0] in ("-v", "-V"):
                self._emit(words, simple, base, via)
                return
            if name == "set" and "pipefail" in args:
                self.pipefail = "+o" not in args
            if name == "eval" or (ps and name in ("iex", "invoke-expression")):
                if not args:
                    self._emit(words, simple, base, via)
                    return
                self.read(" ".join(args), ps, depth + 1, via + (name,))
                return
            if name == "env":
                split = _env_split(args)
                if split is not None:
                    self.read(split, ps, depth + 1, via + (name,))
                    return
            if name in SHELLS:
                script = _after_flag(args, "c")
                if script is not None:
                    self.read(script, False, depth + 1, via + (name,))
                    return
                self._emit(words, simple, base, via)
                if not [a for a in args if not a.startswith("-")]:
                    for body in feed:
                        self.read(body, False, depth + 1, via + (name,))
                return
            if name in POWERSHELLS:
                index = next((i for i, a in enumerate(args) if re.match(r"^-c(o(m(m(a(nd?)?)?)?)?)?$", a, re.I)), None)
                if index is not None:
                    self.read(" ".join(args[index + 1 :]), True, depth + 1, via + (name,))
                    return
            if name == "cmd":
                index = next((i for i, a in enumerate(args) if a.lower() in ("/c", "/k")), None)
                if index is not None:
                    self.read(" ".join(args[index + 1 :]).replace("\\", "\\\\"), False, depth + 1, via + (name,))
                    return
            if name == "find":
                self._emit(words, simple, base, via)
                for inner in _find_exec(args):
                    self._resolve(inner, simple, base, [], ps, depth + 1, via + (name,))
                return
            if name == "ssh":
                rest = _skip_options(args, SSH_VALUE_FLAGS)
                if len(rest) > 1:
                    self.read(" ".join(rest[1:]), False, depth + 1, via + (name,))
                    return

            inner = _unwrap(name, args)
            if inner is None or not inner:
                self._emit(words, simple, base, via)
                return
            words, via = inner, via + (name,)
        raise OverflowError("command has too many nested wrappers to check")


def _printed(simple: _Simple) -> List[str]:
    """What `echo`, `printf` or `cat <<EOF` hands to the next program."""
    words = [word.text for word in simple.words]
    if not words:
        return []
    name = program_name(words[0])
    if name in ("echo", "printf"):
        return [" ".join(word for word in words[1:] if word not in ("-e", "-n", "-ne", "-en"))]
    if name == "cat":
        return [document.body for document in simple.heredocs] + simple.stdin
    return []


def _after_flag(args: List[str], letter: str) -> Optional[str]:
    for index, arg in enumerate(args):
        if arg == "--" or not arg.startswith(("-", "+")):
            if arg != "pipefail":
                return None
            continue
        if arg.startswith("-") and not arg.startswith("--") and letter in arg:
            rest = [a for a in args[index + 1 :] if not re.match(r"^-[a-z]+$", a)]
            return rest[0] if rest else None
    return None


def _env_split(args: List[str]) -> Optional[str]:
    for index, arg in enumerate(args):
        if arg in ("-S", "--split-string"):
            return " ".join(args[index + 1 :])
        if arg.startswith("--split-string="):
            return " ".join([arg.split("=", 1)[1]] + args[index + 1 :])
        if not arg.startswith("-") and not ASSIGNMENT.match(arg):
            return None
    return None


def _skip_options(args: List[str], with_value: frozenset) -> List[str]:
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            return args[index + 1 :]
        if not arg.startswith("-") or arg == "-":
            break
        index += 2 if arg in with_value else 1
    return args[index:]


def _unwrap(name: str, args: List[str]) -> Optional[List[str]]:
    if name in WRAPPERS:
        with_value, plain = WRAPPERS[name]
        rest = _skip_options(args, with_value)
        if name in ("env", "sudo"):
            while rest and ASSIGNMENT.match(rest[0]):
                rest = rest[1:]
        return rest[plain:]
    if name in PLAIN_RUNNERS:
        return _skip_options(args, frozenset(["-p", "--package", "--from", "--with"]))
    if args and (name, args[0]) in RUNNERS:
        return _skip_options(
            args[1:],
            frozenset(
                [
                    "-p",
                    "--package",
                    "--with",
                    "--python",
                    "--extra",
                    "--group",
                    "-s",
                    "--service",
                    "-e",
                    "--environment",
                    "-c",
                    "--config",
                    "--env-file",
                ]
            ),
        )
    if name in ("docker", "podman", "docker-compose", "nerdctl"):
        rest = _skip_options(args, CONTAINER_VALUE_FLAGS)
        if rest[:1] == ["compose"]:
            rest = _skip_options(rest[1:], CONTAINER_VALUE_FLAGS)
        if rest[:1] == ["exec"]:
            return _skip_options(rest[1:], CONTAINER_VALUE_FLAGS)[1:]
        return None
    if name in ("kubectl", "oc") and "exec" in args and "--" in args:
        return args[args.index("--") + 1 :]
    return None


def _find_exec(args: List[str]) -> List[List[str]]:
    found, index = [], 0
    while index < len(args):
        if args[index] in ("-exec", "-execdir", "-ok", "-okdir"):
            inner = []
            index += 1
            while index < len(args) and args[index] not in (";", "+"):
                inner.append(args[index])
                index += 1
            found.append(inner)
        index += 1
    return found


def parse(text: str, powershell: bool = False) -> List[Command]:
    """Every program `text` would start, in reading order."""
    reader = _Reader()
    reader.read(text, powershell)
    return reader.found
