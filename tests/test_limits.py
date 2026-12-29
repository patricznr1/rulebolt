"""docs/limits.md lists commands that get past RuleBolt. This keeps the list true.

If one of these starts to be caught, that is good news: move it into a rule's examples
and delete it from the page.
"""

import re

import pytest
from helpers import ROOT

from rulebolt.engine import decide

PAGE = (ROOT / "docs" / "limits.md").read_text(encoding="utf-8")
GAPS = re.findall(r"^\| `(.+?)` \|", PAGE, re.M)


def test_the_page_lists_gaps():
    assert len(GAPS) >= 5


@pytest.mark.parametrize("command", GAPS)
def test_documented_gap_is_still_open(command):
    assert decide("Bash", {"command": command.replace("\\|", "|")}).level == "off"
