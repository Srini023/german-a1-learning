from collections import Counter
from pathlib import Path

import progress as pg

README = "# Title\n\n<!-- progress:start -->\nold\n<!-- progress:end -->\n\nFooter\n"
HEADER = "word,type,article,plural,meaning,topic,date_learned\n"


def make_repo(tmp_path: Path, vocab_rows: str = "", tests: dict | None = None) -> Path:
    (tmp_path / "README.md").write_text(README, encoding="utf-8")
    (tmp_path / "vocab.csv").write_text(HEADER + vocab_rows, encoding="utf-8")
    weekly = tmp_path / "tests" / "weekly"
    weekly.mkdir(parents=True)
    for name, text in (tests or {}).items():
        (weekly / name).write_text(text, encoding="utf-8")
    return tmp_path


def test_iso_week_and_words_per_week(tmp_path):
    repo = make_repo(tmp_path, "Tisch,noun,der,Tische,table,home,2026-12-05\n"
                               "gut,adjective,,,good,general,2026-12-06\n"
                               "Haus,noun,das,Häuser,house,home,2026-12-08\n")
    assert pg.iso_week("2026-12-05") == "2026-W49"
    assert pg.words_per_week(repo / "vocab.csv") == Counter({"2026-W49": 2, "2026-W50": 1})


def test_parse_test_handles_umlaut_percent_and_bullets():
    t = pg.parse_test("Date: 2026-12-12\n- Lesen: 80%\n- Hören: 75\nSchreiben: 70\nSprechen: 85\nOverall: 78\n", 1)
    assert t.date == "2026-12-12" and t.overall == 78
    assert t.scores == {"Lesen": 80, "Hoeren": 75, "Schreiben": 70, "Sprechen": 85}
    assert t.passed


def test_target_needs_every_section():
    t = pg.parse_test("Lesen: 90\nHoeren: 65\nSchreiben: 90\nSprechen: 90\nOverall: 84\n", 2)
    assert not t.passed


def test_update_readme_keeps_surroundings():
    out = pg.update_readme(README, "TABLE")
    assert out.startswith("# Title") and "TABLE" in out and "old" not in out and out.endswith("Footer\n")


def test_missing_markers_is_an_error(tmp_path, capsys):
    repo = make_repo(tmp_path)
    (repo / "README.md").write_text("# no markers\n", encoding="utf-8")
    assert pg.main([], root=repo) == 1
    assert "markers" in capsys.readouterr().err


def test_main_writes_then_check_passes_then_detects_stale(tmp_path, capsys):
    repo = make_repo(tmp_path, "Tisch,noun,der,Tische,table,home,2026-12-05\n",
                     {"week-01.md": "Date: 2026-12-12\nLesen: 80\nHoeren: 75\nSchreiben: 72\nSprechen: 85\nOverall: 78\n"})
    assert pg.main(["--check"], root=repo) == 1          # never generated yet
    assert pg.main([], root=repo) == 0
    readme = (repo / "README.md").read_text(encoding="utf-8")
    assert "| 1 | 2026-12-12 | 80 | 75 | 72 | 85 | 78 | yes |" in readme
    assert "<rect" in (repo / "docs" / "progress.svg").read_text(encoding="utf-8")
    assert pg.main(["--check"], root=repo) == 0
    with (repo / "vocab.csv").open("a", encoding="utf-8") as fh:
        fh.write("Haus,noun,das,Häuser,house,home,2026-12-08\n")
    assert pg.main(["--check"], root=repo) == 1
    assert "out of date" in capsys.readouterr().out


def test_empty_state_renders():
    assert "No weekly tests yet" in pg.render_table(Counter(), [])
    assert "No words logged yet" in pg.render_svg(Counter())
