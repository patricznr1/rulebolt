"""Every example in rules/*.toml is a test."""

import pytest
from build_rules import load
from helpers import as_call

from rulebolt.engine import decide

RULES = load()
HITS = [(rule["id"], text) for rule in RULES for text in rule["examples"]["block"]]
PASSES = [(rule["id"], text) for rule in RULES for text in rule["examples"]["pass"]]


def found(text):
    return {finding.rule["id"] for finding in decide(*as_call(text)).findings}


@pytest.mark.parametrize("rule, text", HITS)
def test_example_is_caught(rule, text):
    assert rule in found(text)


@pytest.mark.parametrize("rule, text", PASSES)
def test_example_passes(rule, text):
    assert rule not in found(text)
