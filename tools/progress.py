#!/usr/bin/env python3
"""progress: turn vocab.csv and weekly test results into a README table and an SVG chart.

Inputs
  * vocab.csv                    - words learned, with date_learned
  * tests/weekly/week-NN.md      - lines like "Lesen: 80", "Hoeren: 75", "Schreiben: 70",
                                   "Sprechen: 85", "Overall: 78", "Date: 2026-12-12"
Outputs
  * docs/progress.svg            - bar chart of words learned per ISO week, with overall test score
  * README.md                    - the table between <!-- progress:start --> and <!-- progress:end -->

`--check` regenerates in memory and exits 1 if the committed files are stale (used in CI).
Targets: weekly test >= 75 overall and >= 70 per section. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

SECTIONS = ["Lesen", "Hoeren", "Schreiben", "Sprechen"]
OVERALL_TARGET, SECTION_TARGET = 75, 70
START, END = "<!-- progress:start -->", "<!-- progress:end -->"


@dataclass
class WeekTest:
    week: int
    date: str = ""
    scores: dict[str, int] = field(default_factory=dict)
    overall: int | None = None

    @property
    def passed(self) -> bool:
        return (self.overall is not None and self.overall >= OVERALL_TARGET
                and all(self.scores.get(s, 0) >= SECTION_TARGET for s in SECTIONS))


def iso_week(d: str) -> str:
    y, w, _ = date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def words_per_week(vocab_path: Path) -> Counter:
    if not vocab_path.exists():
        return Counter()
    with vocab_path.open(encoding="utf-8", newline="") as fh:
        return Counter(iso_week(r["date_learned"]) for r in csv.DictReader(fh) if r.get("date_learned"))


def parse_test(text: str, week: int) -> WeekTest:
    t = WeekTest(week)
    for line in text.splitlines():
        m = re.match(r"\s*[-*]?\s*(Date|Overall|Lesen|Hoeren|Hören|Schreiben|Sprechen)\s*:\s*(\S+)", line)
        if not m:
            continue
        key, value = m.group(1).replace("ö", "oe"), m.group(2).rstrip("%")
        if key == "Date":
            t.date = value
        elif value.isdigit():
            if key == "Overall":
                t.overall = int(value)
            else:
                t.scores[key] = int(value)
    return t


def load_tests(folder: Path) -> list[WeekTest]:
    tests = []
    for f in sorted(folder.glob("week-*.md")):
        m = re.match(r"week-(\d+)\.md$", f.name)
        if m:
            tests.append(parse_test(f.read_text(encoding="utf-8"), int(m.group(1))))
    return tests


def render_table(words: Counter, tests: list[WeekTest]) -> str:
    total = sum(words.values())
    lines = [f"**Words learned:** {total}  |  **Weekly tests taken:** {len(tests)}  |  "
             f"**Target:** {OVERALL_TARGET}% overall, {SECTION_TARGET}% per section", ""]
    if tests:
        lines += ["| Week | Date | Lesen | Hören | Schreiben | Sprechen | Overall | Target met |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for t in tests:
            cells = [str(t.scores.get(s, "-")) for s in SECTIONS]
            lines.append(f"| {t.week} | {t.date or '-'} | " + " | ".join(cells)
                         + f" | {t.overall if t.overall is not None else '-'} | {'yes' if t.passed else 'no'} |")
    else:
        lines.append("_No weekly tests yet._")
    lines += ["", "![Progress](docs/progress.svg)"]
    return "\n".join(lines)


def render_svg(words: Counter) -> str:
    weeks = sorted(words)
    w, h, pad = 640, 240, 40
    if not weeks:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f'<text x="{w // 2}" y="{h // 2}" text-anchor="middle" font-family="sans-serif" '
                f'font-size="14" fill="#666">No words logged yet</text></svg>\n')
    peak = max(words.values())
    bar_w = (w - 2 * pad) / len(weeks)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
             f'font-family="sans-serif" font-size="11">',
             f'<text x="{pad}" y="20" font-size="13" fill="#222">Words learned per week</text>',
             f'<line x1="{pad}" y1="{h - pad}" x2="{w - pad}" y2="{h - pad}" stroke="#999"/>']
    for i, wk in enumerate(weeks):
        bh = (h - 2 * pad - 10) * words[wk] / peak
        x = pad + i * bar_w + bar_w * 0.15
        y = h - pad - bh
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.7:.1f}" height="{bh:.1f}" fill="#3b6ea5"/>')
        parts.append(f'<text x="{x + bar_w * 0.35:.1f}" y="{y - 4:.1f}" text-anchor="middle" fill="#222">'
                     f'{words[wk]}</text>')
        parts.append(f'<text x="{x + bar_w * 0.35:.1f}" y="{h - pad + 14}" text-anchor="middle" fill="#555">'
                     f'{wk[5:]}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def update_readme(readme: str, table: str) -> str:
    if START not in readme or END not in readme:
        raise ValueError("README.md is missing the progress markers")
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{table}\n{END}{tail}"


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description="Update README progress table and docs/progress.svg")
    ap.add_argument("--check", action="store_true", help="exit 1 if README or SVG are out of date")
    args = ap.parse_args(argv)
    root = root or Path(".")
    words = words_per_week(root / "vocab.csv")
    tests = load_tests(root / "tests" / "weekly")
    readme_path, svg_path = root / "README.md", root / "docs" / "progress.svg"
    try:
        new_readme = update_readme(readme_path.read_text(encoding="utf-8"), render_table(words, tests))
    except (OSError, ValueError) as exc:
        print(f"progress: {exc}", file=sys.stderr)
        return 1
    new_svg = render_svg(words)
    if args.check:
        old_svg = svg_path.read_text(encoding="utf-8") if svg_path.exists() else ""
        stale = [p.name for p, new in ((readme_path, new_readme), (svg_path, new_svg))
                 if (readme_path.read_text(encoding="utf-8") if p == readme_path else old_svg) != new]
        if stale:
            print(f"progress: out of date: {', '.join(stale)} - run: python3 tools/progress.py")
            return 1
        print("progress: up to date")
        return 0
    readme_path.write_text(new_readme, encoding="utf-8")
    svg_path.parent.mkdir(exist_ok=True)
    svg_path.write_text(new_svg, encoding="utf-8")
    print(f"progress: {sum(words.values())} words, {len(tests)} tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
