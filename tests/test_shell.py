"""The shell reader finds programs, not words."""

import random

import pytest
from helpers import ROOT  # noqa: F401 - puts the package on the path

from rulebolt.shell import parse


def programs(text, powershell=False):
    return [command.words for command in parse(text, powershell)]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("a; b && c || d | e & f", [("a",), ("b",), ("c",), ("d",), ("e",), ("f",)]),
        ("echo 'a; b'", [("echo", "a; b")]),
        ('echo "a && b"', [("echo", "a && b")]),
        ("echo a \\\n  b", [("echo", "a", "b")]),
        ("ls # rm -rf /", [("ls",)]),
        ("A=1 B=2 make", [("make",)]),
        ("sudo -u root env X=1 timeout -k 3 5 nice -n 5 make", [("make",)]),
        ("bash -lc 'make all'", [("make", "all")]),
        ("bash -c \"bash -c 'make all'\"", [("make", "all")]),
        ("eval 'make all'", [("make", "all")]),
        ("$(make all)", [("make", "all"), ("$(make all)",)]),
        ("$'\\x6dake' all", [("make", "all")]),
        ("ma''ke", [("make",)]),
        ("if make; then ls; fi", [("make",), ("ls",)]),
        ("(cd x; make)", [("cd", "x"), ("make",)]),
        ("ls | parallel -j 4 make", [("ls",), ("make",)]),
        ("ls | xargs --replace make {}", [("ls",), ("make", "{}")]),
        ("command -v make", [("command", "-v", "make")]),
        ("kubectl exec pod -- make", [("make",)]),
        ("ssh -p 22 host 'make all'", [("make", "all")]),
    ],
)
def test_programs(text, expected):
    assert programs(text) == expected


def test_heredoc_is_data_for_cat_and_code_for_bash():
    assert programs("cat <<EOF\nmake\nEOF") == [("cat",)]
    assert ("make",) in programs("bash <<EOF\nmake\nEOF")
    assert ("make",) in programs("cat <<EOF | sh\nmake\nEOF")
    assert ("make",) in programs("cat <<EOF\n$(make)\nEOF")
    assert ("make",) not in programs("cat <<'EOF'\n$(make)\nEOF")


def test_single_quotes_stay_literal():
    assert programs("echo '$KEY'") != programs('echo "$KEY"')


def test_pipeline_survives_a_line_break():
    first, second = parse("make |\n  tail")
    assert (first.pipeline, first.stage, second.stage) == (second.pipeline, 0, 1)


def test_too_deep_is_an_error_not_a_guess():
    text = "make"
    for _ in range(20):
        text = "$(" + text + ")"
    with pytest.raises(OverflowError):
        parse(text)


@pytest.mark.parametrize("powershell", [False, True])
def test_any_input_ends(powershell):
    """20,000 random lines: the reader always comes back and never crashes."""
    pick = random.Random(7)
    pieces = list("'\"`\\$(){}<>|&;#\n \t-=/*~") + ["<<", "<<<", "$((", "${", "rm", "-rf", "EOF", "sh -c", "ä", "$'"]
    for _ in range(20_000):
        text = "".join(pick.choice(pieces) for _ in range(pick.randint(0, 25)))
        try:
            parse(text, powershell)
        except OverflowError:
            pass
