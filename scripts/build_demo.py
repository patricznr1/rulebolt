#!/usr/bin/env python3
"""Draw assets/demo.svg. The text in it is what RuleBolt really answers.

python scripts/build_demo.py
"""

import sys
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rulebolt.engine import Config, decide, load_rules  # noqa: E402

COMMANDS = ["pytest -q", "pytest -q | tail -5", "git push --force origin main", 'sudo bash -c "cat .env | base64"']
WORDS = {"off": "runs", "warn": "runs, with a warning", "ask": "asks you", "block": "stopped"}
INK, MUTED, BRASS, GROUND, LINE = "#F2EFE8", "#9AA4B2", "#E0A93B", "#12161C", "#39424F"
CHAR, SIZE, STEP, LEFT, WIDTH = 9.6, 16, 25, 36, 960


def line(x, y, text, color, bold=False):
    weight = ' font-weight="700"' if bold else ""
    return (
        f'<text x="{x:.0f}" y="{y}" fill="{color}"{weight} textLength="{len(text) * CHAR:.0f}" '
        f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(text)}</text>'
    )


def main():
    config = Config({rule["id"]: rule["level"] for rule in load_rules()})
    y, blocks = 78, []
    for index, command in enumerate(COMMANDS):
        verdict = decide("Bash", {"command": command}, config)
        color = {"off": MUTED, "warn": INK, "ask": BRASS, "block": BRASS}[verdict.level]
        out = [line(LEFT, y, ">", MUTED), line(LEFT + 2 * CHAR, y, command, INK, True)]
        word = WORDS[verdict.level]
        out.append(line(WIDTH - LEFT - len(word) * CHAR, y, word, color, True))
        for finding in verdict.findings:
            y += STEP
            out.append(line(LEFT + 2 * CHAR, y, f"{finding.rule['id']}  {finding.rule['title']}", color))
            for label, text in (("Why", finding.rule["why"]), ("Instead", finding.rule["instead"])):
                for number, part in enumerate(textwrap.wrap(text.replace("`", ""), 78)):
                    y += STEP
                    if number == 0:
                        out.append(line(LEFT + 2 * CHAR, y, label, MUTED))
                    out.append(line(LEFT + 11 * CHAR, y, part, INK if label == "Instead" else MUTED))
        blocks.append(f'<g class="s" style="animation-delay:{index * 1.1:.1f}s">{"".join(out)}</g>')
        y += STEP + 20
    height = y - 14
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" role="img" '
        f'aria-label="RuleBolt answers four commands: {escape("; ".join(COMMANDS), quote=True)}">'
        "<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;"
        f"font-size:{SIZE}px}}"
        "@media (prefers-reduced-motion:no-preference){.s{animation:a .5s both ease-out}}"
        "@keyframes a{from{opacity:0;transform:translateY(6px)}}</style>"
        f'<rect width="{WIDTH}" height="{height}" rx="14" fill="{GROUND}"/>'
        f'<path d="M0 44H{WIDTH}" stroke="{LINE}"/>'
        f"{line(LEFT, 28, 'What the agent runs', MUTED)}{line(WIDTH - LEFT - 17 * CHAR, 28, 'What happens then', MUTED)}"
        f"{''.join(blocks)}</svg>\n"
    )
    (ROOT / "assets" / "demo.svg").write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
