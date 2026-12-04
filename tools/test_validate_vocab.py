from datetime import date

import validate_vocab as vv

TODAY = date(2026, 12, 5)
HEADER = "word,type,article,plural,meaning,topic,date_learned\n"


def row(**kw):
    base = {"word": "Tisch", "type": "noun", "article": "der", "plural": "Tische",
            "meaning": "table", "topic": "home", "date_learned": "2026-12-05"}
    base.update(kw)
    return base


def test_valid_noun_and_verb():
    rows = [row(), row(word="arbeiten", type="verb", article="", plural="", meaning="to work", topic="job")]
    assert vv.validate_rows(rows, TODAY) == []


def test_noun_needs_article_and_plural():
    problems = vv.validate_rows([row(article="", plural="")], TODAY)
    assert any("article" in p for p in problems) and any("plural" in p for p in problems)


def test_dash_means_no_plural():
    assert vv.validate_rows([row(word="Milch", article="die", plural="-")], TODAY) == []


def test_non_noun_must_not_have_article():
    problems = vv.validate_rows([row(word="gut", type="adjective", article="das", plural="")], TODAY)
    assert problems and "only nouns" in problems[0]


def test_bad_type_date_and_future_date():
    problems = vv.validate_rows([row(type="thing"), row(word="Haus", article="das", plural="Häuser",
                                                        date_learned="2027-01-01"),
                                 row(word="Auto", article="das", plural="Autos", date_learned="5/12/26")], TODAY)
    text = "\n".join(problems)
    assert "type 'thing'" in text and "in the future" in text and "not YYYY-MM-DD" in text


def test_duplicates_are_case_insensitive_but_articles_differ():
    rows = [row(), row(word="tisch"), row(word="See", article="der", plural="Seen"),
            row(word="See", article="die", plural="Seen", meaning="sea")]
    problems = vv.validate_rows(rows, TODAY)
    assert len(problems) == 1 and "duplicate of line 2" in problems[0]


def test_missing_meaning_and_topic():
    problems = vv.validate_rows([row(meaning="", topic=" ")], TODAY)
    assert any("meaning" in p for p in problems) and any("topic" in p for p in problems)


def test_header_and_main_exit_codes(tmp_path, capsys):
    good = tmp_path / "vocab.csv"
    good.write_text(HEADER + "Tisch,noun,der,Tische,table,home,2026-12-05\n", encoding="utf-8")
    assert vv.main([str(good)], today=TODAY) == 0
    bad = tmp_path / "bad.csv"
    bad.write_text("word,meaning\nTisch,table\n", encoding="utf-8")
    assert vv.main([str(bad)], today=TODAY) == 1
    assert "header must be" in capsys.readouterr().out
    assert vv.main([str(tmp_path / "missing.csv")], today=TODAY) == 1


def test_empty_file_with_header_is_valid(tmp_path):
    f = tmp_path / "vocab.csv"
    f.write_text(HEADER, encoding="utf-8")
    assert vv.main([str(f)], today=TODAY) == 0
