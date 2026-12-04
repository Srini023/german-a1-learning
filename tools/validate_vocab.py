#!/usr/bin/env python3
"""validate_vocab: check vocab.csv so the word list stays clean as it grows.

Rules
  * header must be exactly: word,type,article,plural,meaning,topic,date_learned
  * type is one of: noun, verb, adjective, adverb, phrase, other
  * nouns need article der/die/das and a plural ("-" if the noun has no plural)
  * non-nouns must leave article and plural empty
  * meaning and topic are required; date_learned is YYYY-MM-DD and not in the future
  * no duplicates: the same word with the same type and article appears once

Exit codes: 0 = valid, 1 = problems found (one line per problem). Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date

HEADER = ["word", "type", "article", "plural", "meaning", "topic", "date_learned"]
TYPES = {"noun", "verb", "adjective", "adverb", "phrase", "other"}
ARTICLES = {"der", "die", "das"}


def validate_rows(rows: list[dict[str, str]], today: date) -> list[str]:
    problems: list[str] = []
    seen: dict[tuple[str, str, str], int] = {}
    for line, row in enumerate(rows, start=2):  # line 1 is the header
        word = (row.get("word") or "").strip()
        kind = (row.get("type") or "").strip()
        article = (row.get("article") or "").strip()
        plural = (row.get("plural") or "").strip()
        where = f"line {line} ({word or 'empty word'})"
        if not word:
            problems.append(f"{where}: word is empty")
        if kind not in TYPES:
            problems.append(f"{where}: type '{kind}' must be one of {', '.join(sorted(TYPES))}")
        if kind == "noun":
            if article not in ARTICLES:
                problems.append(f"{where}: noun needs article der/die/das, got '{article}'")
            if not plural:
                problems.append(f"{where}: noun needs a plural ('-' if none)")
        elif article or plural:
            problems.append(f"{where}: only nouns have article/plural")
        for field in ("meaning", "topic"):
            if not (row.get(field) or "").strip():
                problems.append(f"{where}: {field} is empty")
        raw_date = (row.get("date_learned") or "").strip()
        try:
            learned = date.fromisoformat(raw_date)
            if learned > today:
                problems.append(f"{where}: date_learned {raw_date} is in the future")
        except ValueError:
            problems.append(f"{where}: date_learned '{raw_date}' is not YYYY-MM-DD")
        key = (word.lower(), kind, article)
        if word and key in seen:
            problems.append(f"{where}: duplicate of line {seen[key]}")
        seen.setdefault(key, line)
    return problems


def validate_file(path: str, today: date) -> list[str]:
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != HEADER:
            return [f"header must be {','.join(HEADER)}, got {','.join(reader.fieldnames or [])}"]
        return validate_rows(list(reader), today)


def main(argv: list[str] | None = None, today: date | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate vocab.csv")
    ap.add_argument("path", nargs="?", default="vocab.csv")
    args = ap.parse_args(argv)
    try:
        problems = validate_file(args.path, today or date.today())
    except OSError as exc:
        print(f"validate_vocab: {exc}", file=sys.stderr)
        return 1
    for p in problems:
        print(p)
    if problems:
        print(f"{len(problems)} problem(s) in {args.path}")
        return 1
    print(f"{args.path}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
