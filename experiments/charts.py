#!/usr/bin/env python3
"""Draw the charts in experiments/charts. The two large experiments come straight from experiments/data.

python experiments/charts.py
"""

from html import escape
from pathlib import Path
from statistics import fmean

from evaluate import SETUPS, column, read

OUT = Path(__file__).resolve().parent / "charts"
THEMES = {
    "light": {"ground": "#FAF8F3", "ink": "#171B21", "muted": "#5A6472", "line": "#D9D5CA",
              "plain": "#8A94A1", "rules": "#B27A12", "ecc": "#2A78D6"},
    "dark": {"ground": "#14181D", "ink": "#F2EFE8", "muted": "#9AA4B2", "line": "#2C343E",
             "plain": "#6B7A8C", "rules": "#B27A12", "ecc": "#2A78D6"},
}  # fmt: skip
NAMES = {
    "en": {"plain": "Plain", "rules": "Rules", "ecc": "ECC"},
    "de": {"plain": "Ohne Zusätze", "rules": "Regeln", "ecc": "ECC"},
}
# Two later experiments with the full setup, from their logs: list price in USD per setup.
FULL = {"small": (0.882 + 0.590, 2.499 + 1.955, 1.944 + 1.712), "sqlite": (6.458, 15.164, 9.245)}
TEXT = {
    "en": {
        "programs": ("29 programs: build, then extend", "Average per program, price in total. Rules without plugins."),
        "panels": ("Hidden tests passed", "Structure score, of 100", "Planted errors its tests find", "List price"),
        "price": ("What the extras cost", "List price compared with plain Claude Code = 1"),
        "rows": ("24 bug fixes", "29 programs", "2 small programs", "Existing project"),
        "alt": "{} Values are in the table below.",
    },
    "de": {
        "programs": ("29 Programme: bauen, dann erweitern", "Mittel je Programm, Preis insgesamt. Regeln ohne Plugins."),
        "panels": ("Verdeckte Tests bestanden", "Aufbau, von 100 Punkten", "Eingebaute Fehler gefunden", "Listenpreis"),
        "price": ("Was die Zusätze kosten", "Listenpreis im Vergleich zu Claude Code ohne Zusätze = 1"),
        "rows": ("24 Fehlerbehebungen", "29 Programme", "2 kleine Programme", "Bestehendes Projekt"),
        "alt": "{} Die Werte stehen in der Tabelle darunter.",
    },
}  # fmt: skip


def text(x, y, value, color, size=15, weight=400, anchor="start"):
    return f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>'


def bar(x, y, width, color, height=16):
    """Square at the baseline, rounded at the end that carries the value."""
    if width < 1:
        return ""
    r = min(4, width)
    return (
        f'<path fill="{color}" d="M{x:.1f} {y}h{width - r:.1f}q{r} 0 {r} {r}v{height - 2 * r:.1f}q0 {r} -{r} {r}'
        f'h-{width - r:.1f}z"/>'
    )


def page(height, title, subtitle, body, theme, alt):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" role="img" aria-label="{escape(alt.format(title + "."), quote=True)}" '
        'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
        f'<rect width="900" height="{height}" rx="14" fill="{theme["ground"]}"/>'
        f"{text(32, 44, title, theme['ink'], 21, 700)}{text(32, 68, subtitle, theme['muted'])}{''.join(body)}</svg>\n"
    )


def number(value, language):
    return value.replace(".", ",") if language == "de" else value


def programs(language, theme):
    data = read("programs.csv")
    measures = (("function", 100, "{:.1f} %"), ("structure", 100, "{:.1f}"), ("planted_errors_found_pct", 100, "{:.0f} %"), ("price_steps_1_2_usd", 120, "{:.0f} USD"))  # fmt: skip
    body = []
    for index, (name, top, shape) in enumerate(measures):
        x, y = 32 + index % 2 * 430, 112 + index // 2 * 142
        body.append(text(x, y, TEXT[language]["panels"][index], theme["ink"], 15, 600))
        for row, setup in enumerate(SETUPS):
            values = column(data[setup], name)
            value = sum(values) if name.startswith("price") else fmean(values)
            line, width = y + 16 + row * 28, value / top * 190
            body.append(text(x, line + 13, NAMES[language][setup], theme["muted"], 14))
            body.append(bar(x + 108, line, width, theme[setup]))
            body.append(text(x + 116 + width, line + 13, number(shape.format(value), language), theme["ink"], 14, 600))
        body.append(f'<path d="M{x + 107.5} {y + 12}v80" stroke="{theme["line"]}"/>')
    return page(368, *TEXT[language]["programs"], body, theme, TEXT[language]["alt"])


def prices(language, theme):
    fixes, built = read("bug-fixes.csv"), read("programs.csv")
    unpriced = {row["task"] for rows in fixes.values() for row in rows if not row["list_price_usd"]}
    rows = [
        [sum(column([r for r in fixes[s] if r["task"] not in unpriced], "list_price_usd")) for s in SETUPS],
        [sum(column(built[s], "price_steps_1_2_usd")) for s in SETUPS],
        *FULL.values(),
    ]
    body, y = [], 104
    for index, (title, (plain, *others)) in enumerate(zip(TEXT[language]["rows"], rows)):
        body.append(text(32, y + 28, title, theme["ink"], 15, 600))
        for row, (setup, price) in enumerate(zip(SETUPS[1:], others)):
            width = price / plain * 110
            name = NAMES[language][setup] + (" + plugins" if setup == "rules" and index > 1 else "")
            body.append(text(280, y + 13 + row * 24, name.replace("Regeln + p", "Regeln + P"), theme["muted"], 14))
            body.append(bar(410, y + row * 24, width, theme[setup]))
            label = number(f"{price / plain:.1f} ×", language)
            body.append(text(418 + width, y + 13 + row * 24, label, theme["ink"], 14, 600))
        y += 66
    end = y - 18
    lines = (
        f'<path d="M410 92V{end}" stroke="{theme["line"]}"/>'
        f'<path d="M520 92V{end}" stroke="{theme["muted"]}" stroke-width="1.5" stroke-dasharray="6 4"/>'
        + text(520, end + 18, f"{NAMES[language]['plain']} = 1", theme["muted"], 14, 400, "middle")
    )
    return page(end + 36, *TEXT[language]["price"], [*body, lines], theme, TEXT[language]["alt"])


def main():
    OUT.mkdir(exist_ok=True)
    for language in TEXT:
        for mode, theme in THEMES.items():
            for name, draw in (("programs", programs), ("price", prices)):
                (OUT / f"{name}-{language}-{mode}.svg").write_text(
                    draw(language, theme), encoding="utf-8", newline="\n"
                )


if __name__ == "__main__":
    main()
