# German A1 learning log

![CI](https://github.com/Srini023/german-a1-learning/actions/workflows/ci.yml/badge.svg)

I am learning German for a move to Europe, about 30 minutes a day alongside a full-time SRE job, working
towards the **Goethe-Zertifikat A1: Start Deutsch 1** and then A2. I take the exam when my weekly tests show
I am ready, not on a fixed date.

Every study day is logged here, every new word goes into a validated vocabulary file, and CI checks both
on every push.

## Progress

<!-- progress:start -->
**Words learned:** 35  |  **Weekly tests taken:** 0  |  **Target:** 75% overall, 70% per section

_No weekly tests yet._

![Progress](docs/progress.svg)
<!-- progress:end -->

## How it works

| Piece | What it does |
| --- | --- |
| [`logs/`](logs) | One file per study day: topic, what I practised, new words, notes |
| [`tests/weekly/`](tests/weekly) | One file per weekly A1-level test: scores for Lesen, Hören, Schreiben, Sprechen |
| [`vocab.csv`](vocab.csv) | Every word: type, article, plural, meaning, topic, date learned |
| [`tools/validate_vocab.py`](tools/validate_vocab.py) | Checks the vocabulary: nouns need der/die/das and a plural, no duplicates, valid dates |
| [`tools/progress.py`](tools/progress.py) | Builds the progress table above and the chart in `docs/progress.svg` |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Runs the tests, the vocabulary check, and fails if the progress table is out of date |

**My targets are higher than the exam pass mark:** at least 75% overall and 70% in every section in weekly
tests, and 80% in a full practice test before I book the exam.

## Daily routine

1. A 30-minute session with an AI tutor: warm-up, one topic, practice, summary.
2. The session summary is logged in `logs/`, new words are added to `vocab.csv`.
3. `python3 tools/validate_vocab.py && python3 tools/progress.py` before each push; CI checks the same.

## Run the checks locally

```bash
python3 -m pytest -q tools
python3 tools/validate_vocab.py
python3 tools/progress.py          # regenerate the table and chart
python3 tools/progress.py --check  # what CI runs
```
