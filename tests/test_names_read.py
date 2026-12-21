"""The read of 200 and the review list (docs/product-names.md sections 1 and 6; docs/product-names-plan.md Tasks 20 and
21): the draw and a second one of the same run, the two local pages and their marking script, the readers' marks files,
the owner's list and answers, the tally and its four results, the marks' one put in the archive, and the `names read`
and `names review` commands.

The marking script, offline/names/marks.js, runs under Node (tests/marks_harness.js) over the page as `names.read` makes
it, and the CSV it gives goes back through the reader the commands use. The runs behind the commands are made by the
batch's own code against the batch tests' stand-in client, as the release tests' are. No test reaches AWS: each command
is given an archive stand-in, and GROCERY_AWS_ARN is removed, so one forgotten stops before any call. Products, names,
searches and answers are synthetic, and every time is fixed."""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

import duckdb
import pytest

from basket.check import strip_tags
from basket.extract import copy_sql, write_csv
from collector.store import RETENTION_DAYS, MemoryStore
from names import searches as names_searches
from names.__main__ import main
from names.batch import MODELS, run
from names.inputs import EMPTY, MAKER, NAME, Seen, Snapshot, grow, write_snapshot
from names.read import (ANSWER_COLUMNS, BRAND_MARKS, BRAND_WORDS, MARK_WORDS, MARKS, PASS_WRONG, READ_SEED, READ_SIZE,
                        READERS, SPOT_SEED, SPOT_SIZE, AlreadyRead, BadMarks, Tally, answers_template, by_pair,
                        draw_read, list_report, marks_body, marks_template, owner_list, put_marks, read_answers,
                        read_data, read_marks, read_page, review_page, review_template, tally, tally_report)
from names.release import held, merge_into, release_body, run_of, unheld
from names.searches import HELD_OUT, TUNING, Search, ShortDraw, freeze_body, ordered
from shopper.history import REGISTRY, REGISTRY_NULLABLE, Covered, covered_path, read_covered
from shopper.product import _names
from shopper.readings import Reading, page_problems, shown_name
from test_names_batch import ANSWER, COMMIT, OPUS, SONNET, FakeClient, Sleeps, succeeded
from test_names_check import CHECKED, REFUSAL, a_check, edit_lines, said
from test_names_release import a_release
from test_store import lock_of

ROOT = Path(__file__).resolve().parents[1]
DAY = date(2026, 11, 29)                                        # the run's registry day
BEFORE = date(2026, 11, 28)
NOW = datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc)        # 01:30 on 2 December in Israel
LATER = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
STAYS = "A note goes into the archive as typed and stays there ten years."
TICKS = ("wrong", "missing", "guess", "style", "adds_kind")


@pytest.fixture(autouse=True)
def no_arn(monkeypatch):
    """A command whose archive stand-in was forgotten stops with NoArn, never a put."""
    monkeypatch.delenv("GROCERY_AWS_ARN", raising=False)


def code(n: int) -> str:
    return f"729{n:010d}"


CODES = [code(n) for n in range(READ_SIZE, 0, -1)]      # a draw: not in barcode order


def product(barcode, names, size=None) -> Covered:
    return Covered(code=barcode, title=max(names.values(), key=len), names=names, size=size, first_covered=DAY,
                   last_wide=dict.fromkeys(names, DAY))


def reading(barcode, en="Peanut snack", brand="", size=None, he=()) -> Reading:
    return Reading(barcode, en, tuple(he), brand, size)


def snapshot(values) -> Snapshot:
    """Each product's names and manufacturer strings, as (names, makers) by barcode."""
    return Snapshot({barcode: tuple(sorted([*(Seen(NAME, text, DAY, "shufersal") for text in names),
                                            *(Seen(MAKER, text, DAY, "shufersal") for text in makers)]))
                     for barcode, (names, makers) in values.items()})


def write_marks(path, codes, changes=None) -> Path:
    """A marks file: every row's brand right and nothing else marked, but as `changes` give a barcode's columns."""
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(MARKS)
        for n, barcode in enumerate(codes, start=1):
            cells = {**dict.fromkeys(MARKS, ""), "n": n, "barcode": barcode, "brand": "right",
                     **(changes or {}).get(barcode, {})}
            writer.writerow([cells[column] for column in MARKS])
    return path


def write_answers(path, codes, listed, changes=None) -> Path:
    """The owner's answers to the rows `listed`: every one fine with no note, but as `changes` give a barcode's
    (answer, note)."""
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(ANSWER_COLUMNS)
        for barcode in listed:
            writer.writerow([codes.index(barcode) + 1, barcode, *(changes or {}).get(barcode, ("fine", ""))])
    return path


def marks_of(codes, changes=None) -> dict[str, dict]:
    """A reader's marks as `read_marks` gives them: nothing marked and the brand right, but as `changes`."""
    return {barcode: {**dict.fromkeys(TICKS, False), "brand": "right", "note": "", **(changes or {}).get(barcode, {})}
            for barcode in codes}


def answers_of(flagged, spot, wrong=(), unsettled=()) -> dict[str, dict]:
    """The owner's answers as `read_answers` gives them."""
    return {barcode: {"answer": "wrong" if barcode in wrong else "unsettled" if barcode in unsettled else "fine",
                      "note": "", "asked": "flagged" if barcode in flagged else "spot"}
            for barcode in [*flagged, *spot]}


# the draw

def test_the_draw_leaves_out_trial_tuning_and_held_products():
    readings = {code(n): reading(code(n)) for n in range(1, 261)}
    exclude, held_back = {code(n) for n in range(1, 31)}, {code(n) for n in range(31, 51)}
    found = draw_read(readings, exclude, held_back)
    assert found == ordered([code(n) for n in range(51, 261)], READ_SEED)[:READ_SIZE] and len(found) == 200
    assert not set(found) & (exclude | held_back)
    assert draw_read(dict(reversed(readings.items())), exclude, held_back) == found       # whatever the input's order
    assert len(draw_read(readings, exclude, {code(n) for n in range(31, 61)})) == 200     # exactly 200 left
    with pytest.raises(ShortDraw, match="199 products to draw from, not 200"):
        draw_read(readings, exclude, {code(n) for n in range(31, 62)})


# the pages

HOSTILE = {"&": 'שוקו & "חלב"', "<b>": "<b>מותג</b><script>alert(1)</script>", "bell": "חלב\x07טרי",
           "override": "חלב\u202eטרי"}


def odd_products():
    """Four products whose names, manufacturer strings and brands are hostile or odd, one kind each."""
    covered, values, readings = {}, {}, {}
    for n, text in enumerate(HOSTILE.values(), start=1):
        covered[code(n)] = product(code(n), {"ramilevy": f"שם {text}"})
        values[code(n)] = ([f"שם {text}", f"קודם {text}"], [f"יצרן {text}"])
        readings[code(n)] = reading(code(n), en=f"M&M {n}", brand=f"מותג {text}")
    return list(covered), covered, snapshot(values), readings


def test_the_page_escapes_every_value_and_sits_outside_site():
    codes, covered, snap, readings = odd_products()
    other = {barcode: reading(barcode, brand=f"אחר {text}") for barcode, text in zip(codes, HOSTILE.values())}
    read, review = (read_page(codes, covered, snap, readings, run_id="r"),
                    review_page(codes, covered, snap, readings, other, run_id="r"))
    for page in (read, review):
        assert page.startswith('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n')
        assert "<b>מותג" not in page and "<script>alert" not in page
        assert "M&amp;M 1" in page and "M&M" not in page
        for text in HOSTILE.values():
            shown = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            for value in (f"שם {shown}", f"קודם {shown}"):          # a chain's name: the product page's own span
                assert f'<span class="as-listed" lang="he" dir="rtl">{value}</span>' in page
            for value in (f"יצרן {shown}", f"מותג {shown}"):
                assert f"<bdi>{value}</bdi>" in page
            assert (f"<bdi>אחר {shown}</bdi>" in page) == (page is review)


def test_a_page_is_one_file_with_nothing_fetched():
    codes, covered, snap, readings = odd_products()
    script = (ROOT / "offline" / "names" / "marks.js").read_text(encoding="utf-8")
    assert "</script" not in script.lower() and "<!--" not in script
    for page in (read_page(codes, covered, snap, readings, run_id="r"),
                 review_page(codes, covered, snap, readings, readings, run_id="r")):
        assert page.count("<script>") == 1 and f"<script>\n{script}</script>" in page
        own = page.replace(script, "")
        assert not re.search(r"\b(?:src|href|action|srcset)=|url\(|@import|https?:", own)


def full_row():
    """A product with everything a row can show: two published names, one the registry lacks, two manufacturer strings,
    a size from the chains, and a reading with a count the page adds."""
    item = product(code(1), {"shufersal-deal": "טורטיה 6 יחידות", "ramilevy": "טורטיה מלאה 6",
                             "osherad": "טורטיה מלאה 6"}, (Decimal("480"), "gml"))
    snap = snapshot({code(1): (["טורטיה 6 יחידות", "טורטיה מלאה 6", "טורטיה  מלאה 6", "טורטיות מקמח מלא"],
                               ["אסם השקעות", "Osem", "לא ידוע"])})
    return item, snap, reading(code(1), en="Whole wheat tortillas", brand="אסם", size=(Decimal("6"), "units"))


def bare_row():
    item = product(code(2), {"ramilevy": "חלב"})
    return item, snapshot({code(2): (["חלב"], [])}), reading(code(2), en="Milk", he=("חלבון",))


def one_page(row) -> str:
    item, snap, found = row
    return read_page([item.code], {item.code: item}, snap, {item.code: found}, run_id="r")


def test_a_row_shows_the_product_as_its_page_will():
    item, _, found = row = full_row()
    page = one_page(row)
    shown = shown_name(found, item)[0]
    assert shown == "Whole wheat tortillas, 6 pack"                          # the premise: a count added
    assert page.count(_names(item, shown)) == 1                              # the product page's own string
    assert ('<li class="english">English name written by AI <span class="by-ai" lang="en">Whole wheat tortillas, 6 '
            "pack</span></li>") in page
    # beside it: the name the registry lacks (once normalised, so not the one with a second space), the makers (no
    # placeholder), the chains' size and the reading's brand and size
    assert ('<div><dt>Another name also given to the model</dt><dd><span class="as-listed" lang="he" dir="rtl">'
            "טורטיות מקמח מלא</span></dd>") in page
    assert "טורטיה  מלאה 6" not in page and "לא ידוע" not in page
    assert "<dd><bdi>Osem</bdi>, <bdi>אסם השקעות</bdi></dd>" in page
    assert "480 g/ml</bdi></dd>" in page and "<bdi>6 units</bdi></dd>" in page and "<bdi>אסם</bdi></dd>" in page
    assert '<article data-n="1" data-barcode="7290000000001">' in page


def test_a_row_says_none_for_what_is_empty():
    page = one_page(bare_row())
    assert "also given to the model" not in page                             # no line for no other name
    assert len(re.findall(r"<dt>[^<]*</dt><dd>none</dd>", page)) == 4        # makers, chains' size, brand, its size
    assert "חלבון" not in page                                               # a Hebrew name of the model's is no page's


def test_the_definitions_stand_at_the_head_of_the_page_and_in_the_data():
    item, snap, found = full_row()
    page = one_page(full_row())
    data = read_data([item.code], {item.code: item}, snap, {item.code: found})
    assert set(MARK_WORDS) == set(TICKS) and tuple(BRAND_WORDS) == BRAND_MARKS
    assert data["marks"] == MARK_WORDS and data["brand"] == BRAND_WORDS and data["columns"] == list(MARKS)
    head = page[:page.index("<article")]
    for mark, words in {**MARK_WORDS, **BRAND_WORDS}.items():
        assert f"<dt>{mark}</dt><dd>{words}</dd>" in head
    assert STAYS in head and STAYS in data["how"]                            # said where the notes are typed
    assert 'name="note" rows="1" placeholder="stays ten years, as typed"' in page
    assert MARK_WORDS["wrong"].startswith("the name says something the product is not")
    assert "also mark wrong" in BRAND_WORDS["other_brand"] and "also mark wrong" in BRAND_WORDS["invented"]


def test_the_local_pages_words_are_plain():
    """No "we", "our" or "us" and no banned phrase, in the pages' own words, the data's and the script's."""
    item, snap, found = bare_row()
    rows = ([item.code], {item.code: item}, snap)
    script = (ROOT / "offline" / "names" / "marks.js").read_text(encoding="utf-8")
    said = " ".join(re.findall(r'"([^"]*)"', script))
    data = read_data(*rows, {item.code: found})
    for text in (strip_tags(read_page(*rows, {item.code: found}, run_id="r").replace(script, "")),
                 strip_tags(review_page(*rows, {item.code: found}, {item.code: found}, run_id="r").replace(script, "")),
                 said, data["how"], " ".join([*data["marks"].values(), *data["brand"].values()])):
        assert page_problems(text) == []


def test_the_data_holds_the_page_s_content():
    item, snap, found = full_row()
    bare, _, second = bare_row()
    both = Snapshot({**snap.seen, **bare_row()[1].seen})
    data = read_data([bare.code, item.code], {item.code: item, bare.code: bare}, both,
                     {item.code: found, bare.code: second})
    assert data["products"] == [
        {"n": 1, "barcode": bare.code, "english": "Milk", "names": {"Rami Levy": "חלב"}, "also_given": [],
         "manufacturers": [], "chains_size": "none", "brand": "none", "size": "none"},
        {"n": 2, "barcode": item.code, "english": "Whole wheat tortillas, 6 pack",
         "names": {"Osher Ad": "טורטיה מלאה 6", "Rami Levy": "טורטיה מלאה 6", "Shufersal Deal": "טורטיה 6 יחידות"},
         "also_given": ["טורטיות מקמח מלא"], "manufacturers": ["Osem", "אסם השקעות"], "chains_size": "480 g/ml",
         "brand": "אסם", "size": "6 units"}]
    assert set(data) == {"how", "marks", "brand", "columns", "products"}


# the review page

def review_products():
    """Six held products: three of the pair Osem and Bamba, one of them in other capitals; two of another; one alone."""
    opus = {1: "Osem", 2: "מאמ", 3: "OSEM", 4: "עלית", 5: "Osem", 6: "מאמ"}
    sonnet = {1: "Bamba", 2: "MAM", 3: "Bamba", 4: "Elite", 5: "bamba", 6: "mam"}
    covered = {code(n): product(code(n), {"ramilevy": f"מוצר {n}"}) for n in opus}
    snap = snapshot({code(n): ([f"מוצר {n}"], ["יצרן"]) for n in opus})
    first = {code(n): reading(code(n), en=f"Product {n}", brand=brand) for n, brand in opus.items()}
    second = {code(n): reading(code(n), en=f"Other {n}", brand=brand) for n, brand in sonnet.items()}
    return covered, snap, first, second


def test_the_review_page_shows_both_brands():
    covered, snap, opus, sonnet = review_products()
    page = review_page(held(opus, sonnet), covered, snap, opus, sonnet, run_id="r")
    row = page[page.index(f'data-barcode="{code(4)}"'):].split("</article>")[0]
    assert ("<div><dt>Brand, as Opus read it</dt><dd><bdi>עלית</bdi></dd></div><div><dt>Brand, as Sonnet read it</dt>"
            "<dd><bdi>Elite</bdi></dd></div>") in row
    assert _names(covered[code(4)], "Product 4") in row and "Other 4" not in page       # Opus's name, as if unheld
    assert "<dd><bdi>יצרן</bdi></dd>" in row


def test_the_review_page_and_its_csv_go_by_brand_pair_the_largest_first():
    covered, snap, opus, sonnet = review_products()
    groups = by_pair(held(opus, sonnet), opus, sonnet)
    assert groups == [[code(1), code(3), code(5)], [code(2), code(6)], [code(4)]]        # alike once normalised
    order = [barcode for group in groups for barcode in group]
    page = review_page(held(opus, sonnet), covered, snap, opus, sonnet, run_id="r")
    rows = re.findall(r'<article data-n="(\d+)" data-barcode="(\d+)">', page)
    assert [barcode for _, barcode in rows] == order
    # n is the CSV's row, its header row 1, as `names release` counts rows when it refuses one
    lines = review_template(order).splitlines()
    assert lines[0] == "barcode,decision" and all(lines[int(n) - 1] == f"{barcode}," for n, barcode in rows)
    assert re.findall(r"<section>\n<h2>(.*?)</h2>", page) == [
        "Opus: <bdi>Osem</bdi>, Sonnet: <bdi>Bamba</bdi> (3 products)",
        "Opus: <bdi>מאמ</bdi>, Sonnet: <bdi>MAM</bdi> (2 products)",
        "Opus: <bdi>עלית</bdi>, Sonnet: <bdi>Elite</bdi> (1 product)"]
    assert unheld(review_template(order).encode(), order) == set()                       # nothing decided yet
    # whatever the order of the input, two pairs of one size go by their first barcodes
    assert by_pair(held(opus, sonnet)[::-1], opus, sonnet) == groups
    assert by_pair([code(4), code(2)], opus, sonnet) == [[code(2)], [code(4)]]


# the marks files

def test_the_templates_hold_numbers_and_empty_cells_alone():
    assert marks_template([code(9), code(3)]) == (",".join(MARKS) + f"\n1,{code(9)},,,,,,,\n2,{code(3)},,,,,,,\n")
    assert MARKS == ("n", "barcode", "wrong", "missing", "guess", "style", "brand", "adds_kind", "note")
    # the owner's: the list's rows alone, in the list's order, each numbered by the draw
    assert answers_template([code(9), code(3), code(5)], [code(5), code(9)]) == (
        f"n,barcode,answer,note\n3,{code(5)},,\n1,{code(9)},,\n")


def test_a_marks_file_is_read_by_n_with_its_empty_rows_passed_over(tmp_path):
    codes = [code(3), code(1), code(2)]
    path = tmp_path / "marks.csv"
    path.write_bytes("\ufeff".encode() + (
        f'{",".join(MARKS)}\r\n3,{code(2)},x,,,,other_brand,,"חלב, ""טרי""\r\nשורה"\r\n\r\n,,,,,,,,\r\n'
        f"1,{code(3)},,X,x,X,left_out,x,\r\n2,{code(1)},,,,,none,,\r\n").encode())
    none = dict.fromkeys(TICKS, False)
    assert read_marks(codes, path) == {
        code(3): {"wrong": False, "missing": True, "guess": True, "style": True, "adds_kind": True,
                  "brand": "left_out", "note": ""},
        code(1): {**none, "brand": "none", "note": ""},
        code(2): {**none, "wrong": True, "brand": "other_brand", "note": 'חלב, "טרי"\r\nשורה'}}
    assert list(read_marks(codes, path)) == codes                                        # in the draw's order


BAD_FILES = {
    "utf-16": (lambda text: text.encode("utf-16"), "not a CSV in UTF-8"),
    "Windows Hebrew": (lambda text: text.replace("right,,", "right,,חלב", 1).encode("cp1255"), "not a CSV in UTF-8"),
    "lone carriage returns": (lambda text: text.replace("\n", "\r").encode(), "not a CSV in UTF-8"),
    "empty": (lambda text: b"", "the first row is not n,barcode,wrong,"),
    "another header": (lambda text: text.replace("adds_kind", "kind").encode(), "the first row is not n,barcode,"),
    "semicolons": (lambda text: text.replace(",", ";").encode(), "the first row is not n,barcode,"),
    "a barcode as a number": (lambda text: text.replace(code(2), "7.29E+12").encode(),
                              r"row 2: barcode '7\.29E\+12' is not the draw's 7290000000002: a spreadsheet may have "
                              "turned the barcodes into numbers"),
    "a barcode of another row": (lambda text: text.replace(code(2), code(3)).encode(), "row 2: barcode"),
    "a comma in a note": (lambda text: text.replace("right,,\n2", "right,,a, b\n2").encode(), "10 cells, not 9"),
    "a mark of another kind": (lambda text: text.replace(f"{code(2)},,", f"{code(2)},yes,").encode(),
                               "row 2, wrong: 'yes' is neither x nor empty"),
    "a space for a mark": (lambda text: text.replace(f"{code(2)},,,", f"{code(2)},, ,").encode(),
                           "row 2, missing: ' ' is neither x nor empty"),
    "a brand not of the list": (lambda text: text.replace("right", "correct", 1).encode(),
                                "row 1, brand: 'correct' is not one of right, common_word,"),
    "a row not read yet": (lambda text: text.replace("right", "").encode(),
                           "row 1 .7290000000001. has no brand mark: it is not read yet"),
    "a row missing": (lambda text: re.sub(r"\n2,.*", "", text).encode(), "no row 2 .7290000000002."),
    "a row twice": (lambda text: (text + text.splitlines()[2] + "\n").encode(), "row 2 is there twice"),
    "another row": (lambda text: (text + f"4,{code(4)},,,,,right,,\n").encode(), "'4' is no row of the draw"),
}


@pytest.mark.parametrize("name", BAD_FILES)
def test_a_marks_file_of_another_form_is_refused(tmp_path, name):
    codes = [code(1), code(2), code(3)]
    text = "\n".join([",".join(MARKS), *(f"{n},{barcode},,,,,right,," for n, barcode in enumerate(codes, 1))]) + "\n"
    path = tmp_path / "marks.csv"
    path.write_text(text, encoding="utf-8")
    assert set(read_marks(codes, path)) == set(codes)                        # the premise: as written it is read
    change, message = BAD_FILES[name]
    path.write_bytes(change(text))
    with pytest.raises(BadMarks, match=message) as refused:
        read_marks(codes, path)
    assert str(refused.value).startswith(f"{path}: ")


BAD_ANSWERS = {
    "utf-16": (lambda text: text.encode("utf-16"), "not a CSV in UTF-8"),
    "empty": (lambda text: b"", "the first row is not n,barcode,answer,note"),
    "a reader's header": (lambda text: text.replace("n,barcode,answer,note", ",".join(MARKS)).encode(),
                          "the first row is not n,barcode,answer,note"),
    "a barcode as a number": (lambda text: text.replace(code(2), "7.29E+12").encode(),
                              r"row 2: barcode '7\.29E\+12' is not the draw's 7290000000002: a spreadsheet may have "
                              "turned the barcodes into numbers"),
    "a comma in a note": (lambda text: text.replace("fine,\n", "fine,a, b\n", 1).encode(), "5 cells, not 4"),
    "a row not judged": (lambda text: text.replace("wrong", "").encode(),
                         "row 2 .7290000000002. has no answer: it is not judged yet"),
    "spaces for an answer": (lambda text: text.replace("wrong", "  ").encode(),
                             "row 2 .7290000000002. has no answer: it is not judged yet"),
    "another answer": (lambda text: text.replace("wrong", "not sure").encode(),
                       "row 2, answer: 'not sure' is not one of fine, wrong, unsettled"),
    "a row missing": (lambda text: re.sub(r"\n2,.*", "", text).encode(), "no row 2 .7290000000002."),
    "a row twice": (lambda text: (text + text.splitlines()[1] + "\n").encode(), "row 4 is there twice"),
    "a row not in the list": (lambda text: (text + f"3,{code(3)},fine,\n").encode(),
                              "row 3 .7290000000003. is not in the owner's list"),
    "a row of no draw": (lambda text: (text + f"6,{code(6)},fine,\n").encode(), "'6' is no row of the draw"),
}


@pytest.mark.parametrize("name", BAD_ANSWERS)
def test_an_answers_file_of_another_form_is_refused(tmp_path, name):
    codes = [code(n) for n in range(1, 6)]
    path = write_answers(tmp_path / "owner-answers.csv", codes, [code(4), code(2)], {code(2): ("wrong", "")})
    assert set(read_answers(codes, path, [code(4)], [code(2)])) == {code(4), code(2)}      # the premise
    change, message = BAD_ANSWERS[name]
    path.write_bytes(change(path.read_text(encoding="utf-8-sig")))
    with pytest.raises(BadMarks, match=message) as refused:
        read_answers(codes, path, [code(4)], [code(2)])
    assert str(refused.value).startswith(f"{path}: ")


def test_the_owner_s_answers_are_read_in_any_case_with_their_notes(tmp_path):
    codes = [code(n) for n in range(1, 6)]
    path = write_answers(tmp_path / "owner-answers.csv", codes, [code(5), code(2), code(4)],
                         {code(5): (" Wrong ", "לא, זה חלב"), code(2): ("UNSETTLED", " x "), code(4): ("fine\t", "")})
    assert read_answers(codes, path, [code(2), code(4)], [code(5)]) == {
        code(2): {"answer": "unsettled", "note": " x ", "asked": "flagged"},
        code(4): {"answer": "fine", "note": "", "asked": "flagged"},
        code(5): {"answer": "wrong", "note": "לא, זה חלב", "asked": "spot"}}


def test_a_marks_file_that_cannot_be_read_is_refused_with_a_plain_line(data, tmp_path, capsys):
    """Missing, or an error of the disk's (a folder in its place stands for a permission refused)."""
    folder = tmp_path / "marks.csv"
    folder.mkdir()
    for path, reason in ((folder, "Is a directory"), (tmp_path / "none.csv", "No such file or directory")):
        with pytest.raises(BadMarks) as refused:
            read_marks(CODES, path)
        assert str(refused.value) == f"{path}: cannot be read ({reason}); nothing was written or put"
    codes = drawn(data)
    write_marks(folder_of(data) / "marks-fable.csv", codes)
    capsys.readouterr()
    for command in ("list", "tally", "put"):
        assert names(data, "read", command, run_dir(data), *READ_BY) == 1
        assert f"{folder_of(data) / 'marks-sonnet.csv'}: cannot be read (No such file" in capsys.readouterr().err
    write_marks(folder_of(data) / "marks-sonnet.csv", codes)
    answers = folder_of(data) / "owner-answers.csv"
    answers.mkdir()
    assert names(data, "read", "tally", run_dir(data), *READ_BY) == 1
    assert f"{answers}: cannot be read (Is a directory)" in capsys.readouterr().err
    assert names(data, "read", "list", run_dir(data), *READ_BY) == 1
    assert f"{answers}: cannot be written (Is a directory)" in capsys.readouterr().err


def test_a_swapped_brand_must_be_wrong(tmp_path):
    """A swapped or invented brand makes the name wrong (design, section 1)."""
    codes = CODES[:3]
    for brand in ("other_brand", "invented"):
        good = write_marks(tmp_path / "marks.csv", codes, {codes[0]: {"brand": brand, "wrong": "x"}})
        assert read_marks(codes, good)[codes[0]]["brand"] == brand
        bad = write_marks(tmp_path / "marks.csv", codes, {codes[0]: {"brand": brand}})
        with pytest.raises(BadMarks, match=f"row 1, brand: {brand} makes the name wrong, and wrong is not marked"):
            read_marks(codes, bad)


# the readers and the owner's list

def test_the_readers_are_the_models_the_batch_names():
    assert READERS == {"fable": "claude-fable-5-2", "opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5"}
    # a reader is refused by the id a run's record gives, so the two lists must give one id for one name
    assert {name: MODELS[name] for name in ("opus", "sonnet")} == {name: READERS[name] for name in ("opus", "sonnet")}


def test_the_owner_s_list_is_what_either_reader_calls_wrong_and_20_others():
    every = {"missing": True, "guess": True, "style": True, "adds_kind": True, "brand": "left_out", "note": "odd"}
    first = marks_of(CODES, {CODES[150]: {"wrong": True}, CODES[3]: {"wrong": True}, CODES[60]: every})
    second = marks_of(CODES, {CODES[90]: {"wrong": True}, CODES[3]: {"wrong": True}, CODES[61]: every})
    flagged, spot = owner_list(CODES, first, second)
    assert flagged == [CODES[3], CODES[90], CODES[150]]                       # in the draw's order, not a barcode's
    left = [barcode for barcode in CODES if barcode not in flagged]
    assert (SPOT_SEED, SPOT_SIZE) == ("q50-spot", 20)
    assert spot == ordered(left, "q50-spot")[:20] and len(spot) == 20
    assert owner_list(CODES, second, first) == (flagged, spot)                # whichever reader comes first
    # nothing else asks for the owner: the same list with every other mark on every row
    assert owner_list(CODES, *(marks_of(CODES, {barcode: {**every, "wrong": marks[barcode]["wrong"]}
                                                for barcode in CODES}) for marks in (first, second))) == (flagged, spot)


def test_the_owner_s_list_takes_fewer_random_rows_when_fewer_are_left():
    wrong = marks_of(CODES, {barcode: {"wrong": True} for barcode in CODES[:185]})
    flagged, spot = owner_list(CODES, wrong, marks_of(CODES))
    assert flagged == CODES[:185] and spot == ordered(CODES[185:], SPOT_SEED) and len(spot) == 15


def test_the_list_as_printed():
    names_of = [{"Rami Levy": "חלב\u202e", "Osher Ad": "חלב טרי", "Yochananof": "חלב טרי"}, {"Rami Levy": "במבה"}]
    products = [{"n": n, "barcode": code(n), "english": english, "names": published, "also_given": ["אחר"],
                 "manufacturers": ["יצרן"], "chains_size": "none", "brand": "מותג", "size": "none"}
                for n, english, published in zip((1, 2), ("Milk", "Peanut\x07 snack"), names_of)]
    marks = {"fable": marks_of([code(1), code(2)], {code(1): {"wrong": True, "note": "לא חלב"},
                                                    code(2): {"style": True, "note": "seen"}}),
             "sonnet": marks_of([code(1), code(2)], {code(1): {"brand": "none"}})}
    # a name is printed as Python quotes it, as `names tune report` prints one: no control character reaches the screen
    assert list_report(products, marks, [code(1)], [code(2)]).splitlines() == [
        "1 called wrong by either reader:",
        f"row 1, {code(1)}", "  'חלב\\u202e': Rami Levy", "  'חלב טרי': Osher Ad, Yochananof", "  English: 'Milk'",
        "  fable: brand right; wrong; note 'לא חלב'", "  sonnet: brand none",
        "1 at random from the rest, which neither called wrong:",
        f"row 2, {code(2)}", "  'במבה': Rami Levy", "  English: 'Peanut\\x07 snack'"]


# the tally

FLAGGED, SPOTS = CODES[:9], CODES[50:70]


@pytest.mark.parametrize("wrong, unsettled, spot_wrong, spot_unsettled, result", [
    (0, 0, 0, 0, "passed"),
    (4, 0, 0, 0, "passed"),                   # the limit itself
    (5, 0, 0, 0, "failed"),
    (5, 4, 0, 0, "failed"),                   # whatever the unsettled come to
    (4, 0, 1, 0, "failed"),                   # a spot row wrong counts among the 5
    (3, 0, 1, 0, "void"),                     # 4 wrong in all, one of them a name both readers passed
    (0, 0, 1, 0, "void"),
    (0, 9, 1, 0, "void"),                     # void now, though the unsettled could make it failed
    (0, 0, 1, 1, "void"),
    (4, 1, 0, 0, "open"),                     # 5 if it is wrong
    (0, 5, 0, 0, "open"),
    (3, 1, 0, 0, "passed"),                   # 4 if it is wrong
    (0, 4, 0, 0, "passed"),
    (0, 0, 0, 1, "open"),                     # void if it is wrong
    (4, 0, 0, 1, "open"),                     # failed if it is wrong
])
def test_the_tally_s_result(wrong, unsettled, spot_wrong, spot_unsettled, result):
    assert PASS_WRONG == 4
    answers = answers_of(FLAGGED, SPOTS, wrong=(*FLAGGED[:wrong], *SPOTS[:spot_wrong]),
                         unsettled=(*FLAGGED[wrong:wrong + unsettled], *SPOTS[spot_wrong:spot_wrong + spot_unsettled]))
    marks = {"fable": marks_of(CODES), "sonnet": marks_of(CODES)}
    found = tally(marks, answers)
    assert (found.result, found.wrong, found.unsettled, found.spot_wrong, found.flagged, found.spot) == (
        result, wrong + spot_wrong, unsettled + spot_unsettled, spot_wrong, 9, 20)
    # the owner's answers alone give it: no mark of a reader's does
    every = {barcode: {**dict.fromkeys(TICKS, True), "brand": "invented"} for barcode in CODES}
    assert tally({"fable": marks_of(CODES, every), "sonnet": marks_of(CODES, every)}, answers).result == result


def test_the_tally_counts_each_reader_s_marks_by_name():
    codes = CODES[:5]
    marks = {"sonnet": marks_of(codes, {codes[0]: {"wrong": True, "brand": "invented"},
                                        codes[1]: {"missing": True, "guess": True, "style": True},
                                        codes[2]: {"adds_kind": True, "brand": "none"}}),
             "fable": marks_of(codes, {codes[1]: {"missing": True}, codes[3]: {"style": True, "brand": "common_word"},
                                       codes[4]: {"style": True}})}
    no_brands = dict.fromkeys(BRAND_MARKS, 0)
    assert tally(marks, answers_of(codes[:1], codes[1:], unsettled=codes[:1])) == Tally(
        wrong=0, unsettled=1, spot_wrong=0, flagged=1, spot=4, result="passed", readers={
            "sonnet": {"wrong": 1, "missing": 1, "guess": 1, "style": 1, "adds_kind": 1,
                       "brand": {**no_brands, "invented": 1, "none": 1, "right": 3}},
            "fable": {"wrong": 0, "missing": 1, "guess": 0, "style": 2, "adds_kind": 0,
                      "brand": {**no_brands, "common_word": 1, "right": 4}}})


@pytest.mark.parametrize("wrong, unsettled, said", [
    (FLAGGED[:6], FLAGGED[6:8], "failed: the owner calls 6 of 200 wrong, 4 at most"),
    (SPOTS[:1], (), "void: the owner calls 1 of the 20 random names wrong, which both readers had passed, so the names "
                    "the owner never saw may hold more"),
    (FLAGGED[:3], FLAGGED[3:5], "open: the owner calls 3 of 200 wrong, 4 at most, and 2 are unsettled: 5 if they are "
                                "wrong"),
    ((), SPOTS[:1], "open: an unsettled name is one of the 20 random ones, and the read is void if it is wrong"),
    (FLAGGED[:4], (), "passed: the owner calls 4 of 200 wrong, 4 at most"),
    (FLAGGED[:3], FLAGGED[3:4], "passed: the owner calls 3 of 200 wrong, 4 at most, and 1 unsettled would not change "
                                "that"),
])
def test_the_tally_as_printed(wrong, unsettled, said):
    marks = {"fable": marks_of(CODES, {CODES[0]: {"wrong": True, "brand": "other_brand"}}), "sonnet": marks_of(CODES)}
    lines = tally_report(tally(marks, answers_of(FLAGGED, SPOTS, wrong, unsettled)), 200).splitlines()
    assert lines[:2] == [
        "fable: 1 wrong, 0 missing, 0 guess, 0 style, 0 adds_kind; brand: 199 right, 0 common_word, 1 other_brand, 0 "
        "left_out, 0 invented, 0 none",
        "sonnet: 0 wrong, 0 missing, 0 guess, 0 style, 0 adds_kind; brand: 200 right, 0 common_word, 0 other_brand, 0 "
        "left_out, 0 invented, 0 none"]
    spots = len(set(wrong) & set(SPOTS))
    assert lines[2:] == [f"owner: {len(wrong)} wrong, {len(unsettled)} unsettled, of the 9 a reader called wrong and "
                         f"20 random others ({spots} of those wrong)", said]


# the marks' record

DRAWN = {"v": 1, "run": "233000Z-batch-a001", "brands_run": "233100Z-batch-b002", "registry_day": "2026-11-29",
         "readings_sha256": "a" * 64, "seed": READ_SEED, "codes": CODES[:3]}
CHECK = {"run": "233500Z-batch-e005", "readings_sha256": "b" * 64, "count": 3}
DRAWN_AGAIN = {**DRAWN, "draw": 2, "checker": "claude-opus-5-5", "held_back": CHECK}


def body_of(drawn=DRAWN, made=LATER, note="לא, זה חלב") -> bytes:
    codes = drawn["codes"]
    marks = {"fable": marks_of(codes, {codes[0]: {"wrong": True, "note": note}}), "sonnet": marks_of(codes)}
    return marks_body(drawn, marks, answers_of(codes[:1], codes[2:], wrong=codes[:1]), run_day=date(2026, 12, 2),
                      made=made)


def test_the_marks_body_holds_the_marks_the_answers_and_the_tally():
    codes, body = DRAWN["codes"], body_of()
    record = json.loads(body)
    none = {**dict.fromkeys(TICKS, False), "brand": "right", "note": ""}
    marks = {"fable": marks_of(codes, {codes[0]: {"wrong": True, "note": "לא, זה חלב"}}), "sonnet": marks_of(codes)}
    assert record == {
        "v": 2, "run": "233000Z-batch-a001", "run_day": "2026-12-02", "readings_sha256": "a" * 64,
        "brands_run": "233100Z-batch-b002", "seed": "q50-read", "size": 3, "draw": 1, "spot_seed": "q50-spot",
        "readers": {"fable": "claude-fable-5-2", "sonnet": "claude-sonnet-5-5"},
        "rows": [{"n": 1, "barcode": codes[0], "fable": {**none, "wrong": True, "note": "לא, זה חלב"}, "sonnet": none,
                  "owner": {"answer": "wrong", "note": "", "asked": "flagged"}},
                 {"n": 2, "barcode": codes[1], "fable": none, "sonnet": none},            # not on the owner's list
                 {"n": 3, "barcode": codes[2], "fable": none, "sonnet": none,
                  "owner": {"answer": "fine", "note": "", "asked": "spot"}}],
        "tally": asdict(tally(marks, answers_of(codes[:1], codes[2:], wrong=codes[:1]))),
        "made": "2026-12-03T08:00:00+00:00"}
    assert record["tally"]["result"] == "passed" and record["tally"]["wrong"] == 1
    assert body == (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()
    with pytest.raises(ValueError, match="time zone"):
        body_of(made=datetime(2026, 12, 3, 8, 0))


def test_the_second_draw_s_record_names_the_check():
    first, second = json.loads(body_of()), json.loads(body_of(DRAWN_AGAIN))
    assert second == {**first, "draw": 2, "checker": "claude-opus-5-5", "held_back": CHECK}


def test_marks_are_put_once_under_the_lock():
    store, day, run_id = MemoryStore(), date(2026, 12, 2), "233000Z-batch-a001"
    first, other = body_of(), body_of(note="another")
    key = put_marks(store, day, run_id, 1, first, LATER)
    assert key == "names/reads/2026-12-02/233000Z-batch-a001.json" and store.objects[key].body == first
    assert lock_of(store, key) == ("GOVERNANCE", LATER + timedelta(days=RETENTION_DAYS))
    for body in (first, other):
        with pytest.raises(AlreadyRead, match=f"the archive holds {key} already"):
            put_marks(store, day, run_id, 1, body, LATER)
    assert list(store.objects) == [key] and store.objects[key].body == first
    # the run's second draw has a record of its own, put once too
    again = put_marks(store, day, run_id, 2, other, LATER)
    assert again == "names/reads/2026-12-02/233000Z-batch-a001-2.json" and store.objects[again].body == other
    with pytest.raises(AlreadyRead, match=f"the archive holds {again} already"):
        put_marks(store, day, run_id, 2, first, LATER)
    assert put_marks(store, day, "233200Z-batch-c003", 1, other, LATER) not in (key, again)     # another run's read


# the marking script, under Node

class _Dom(HTMLParser):
    """A page's body as tests/marks_harness.js takes it: [tag, attributes, children], its script left out."""
    VOID = frozenset({"input", "br", "meta"})

    def __init__(self):
        super().__init__()
        self.open, self.body = [], None

    def handle_starttag(self, tag, attrs):
        node = [tag, {name: value or "" for name, value in attrs}, []]
        if self.open:
            self.open[-1][2].append(node)
        if tag == "body":
            self.body = node
        if tag not in self.VOID and (self.open or tag == "body"):
            self.open.append(node)

    def handle_endtag(self, tag):
        if self.open:
            assert self.open.pop()[0] == tag

    def handle_data(self, data):
        if self.open and self.open[-1][0] != "script":
            self.open[-1][2].append(data)


def marked(page, *steps, storage=None, clipboard="works") -> dict:
    """The page after its script and `steps` (tests/marks_harness.js)."""
    parser = _Dom()
    parser.feed(page)
    parser.close()
    payload = {"dom": parser.body, "storage": {} if storage is None else storage, "clipboard": clipboard,
               "steps": steps}
    done = subprocess.run(["node", "tests/marks_harness.js"], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=ROOT, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def plain_page(codes, run_id="r") -> str:
    covered = {barcode: product(barcode, {"ramilevy": f"מוצר, {barcode}"}) for barcode in codes}
    snap = snapshot({barcode: ([f"מוצר, {barcode}"], []) for barcode in codes})
    return read_page(codes, covered, snap, {barcode: reading(barcode) for barcode in codes}, run_id=run_id)


NOTE = 'חלב, "טרי"\nשורה שנייה'
THREE = [code(3), code(1), code(2)]
STEPS = [["mark", code(3), "brand", "other_brand"], ["mark", code(3), "wrong", True],
         ["mark", code(1), "brand", "none"], ["mark", code(1), "note", NOTE], ["mark", code(1), "adds_kind", True],
         ["mark", code(2), "brand", "right"], ["mark", code(2), "missing", True], ["mark", code(2), "guess", True],
         ["mark", code(2), "style", True], ["mark", code(2), "style", False]]
NONE = dict.fromkeys(TICKS, False)
MARKED = {code(3): {**NONE, "wrong": True, "brand": "other_brand", "note": ""},
          code(1): {**NONE, "adds_kind": True, "brand": "none", "note": NOTE},
          code(2): {**NONE, "missing": True, "guess": True, "brand": "right", "note": ""}}


def test_the_page_s_csv_comes_back_the_same_through_the_reader(tmp_path):
    page = plain_page(THREE)
    before = marked(page, ["copy"])
    assert before["box"] == marks_template(THREE)                         # nothing marked: the template as written
    after = marked(page, *STEPS, ["copy"])
    assert after["copied"] == after["box"] and after["told"].startswith("Copied")
    path = tmp_path / "marks-owner.csv"
    path.write_text(after["box"], encoding="utf-8")
    assert read_marks(THREE, path) == MARKED
    assert '"חלב, ""טרי""\nשורה שנייה"' in after["box"]
    assert marked(page, *STEPS)["box"] == ""                              # the button alone fills the box


@pytest.mark.parametrize("note", ["a, b", 'the "brand"', "one\ntwo", '"', "שם, אחר", "plain", " x "])
def test_a_note_comes_back_as_typed(tmp_path, note):
    steps = [["mark", barcode, "brand", "right"] for barcode in THREE]
    path = tmp_path / "marks-owner.csv"
    path.write_text(marked(plain_page(THREE), *steps, ["mark", code(1), "note", note], ["copy"])["box"],
                    encoding="utf-8")
    assert [marks["note"] for marks in read_marks(THREE, path).values()] == ["", note, ""]


def test_a_row_not_read_stays_empty_and_is_refused_by_the_reader(tmp_path):
    result = marked(plain_page(THREE), *STEPS[:2], *STEPS[5:], ["copy"])          # code(1) not read
    assert result["progress"] == "2 of 3 read"
    path = tmp_path / "marks-owner.csv"
    path.write_text(result["box"], encoding="utf-8")
    assert f"2,{code(1)},,,,,,,\n" in result["box"]
    with pytest.raises(BadMarks, match=f"row 2 .{code(1)}. has no brand mark: it is not read yet"):
        read_marks(THREE, path)


def test_marks_kept_are_put_back():
    page = plain_page(THREE)
    first = marked(page, *STEPS)
    assert first["kept"].startswith("Marks are kept in this browser")
    assert list(first["stored"]) == ["names read r"]
    again = marked(page, ["copy"], storage=first["stored"])
    assert again["progress"] == "3 of 3 read" and again["box"] == marked(page, *STEPS, ["copy"])["box"]
    # one more mark leaves the others as they were
    more = marked(page, ["mark", code(2), "wrong", True], ["copy"], storage=first["stored"])
    assert more["box"] == again["box"].replace(f"3,{code(2)},,x,x", f"3,{code(2)},x,x,x") != again["box"]
    before, after = (json.loads(result["stored"]["names read r"]) for result in (first, more))
    assert set(before) == set(THREE) and after == {**before, code(2): {**before[code(2)], "wrong": "x"}}
    # another run's page has marks of its own, and neither takes the other's
    other = marked(plain_page(THREE, "s"), ["mark", code(1), "brand", "right"], storage=first["stored"])
    assert other["progress"] == "1 of 3 read" and set(other["stored"]) == {"names read r", "names read s"}
    assert other["stored"]["names read r"] == first["stored"]["names read r"]


@pytest.mark.parametrize("storage", ["blocked", "full"])
def test_a_page_whose_storage_is_refused_still_works_and_says_so(storage):
    page = plain_page(THREE)
    assert "will not survive a reload" in marked(page, storage=storage)["kept"]      # before any mark is made
    result = marked(page, *STEPS, ["copy"], storage=storage)
    assert "will not survive a reload" in result["kept"] and result["progress"] == "3 of 3 read"
    assert result["box"] == marked(page, *STEPS, ["copy"])["box"]


@pytest.mark.parametrize("clipboard", ["refuses", "missing"])
def test_a_refused_clipboard_leaves_the_csv_in_the_box_and_says_so(clipboard):
    page = plain_page(THREE)
    result = marked(page, *STEPS, ["copy"], clipboard=clipboard)
    assert result["copied"] is None and result["box"] == marked(page, *STEPS, ["copy"])["box"]
    assert "copy it from there" in result["told"] and not result["told"].startswith("Copied")


def review_of(*, run_id="r", release_id=None):
    covered, snap, opus, sonnet = review_products()
    order = [barcode for group in by_pair(held(opus, sonnet), opus, sonnet) for barcode in group]
    return review_page(order, covered, snap, opus, sonnet, run_id=run_id, release_id=release_id), order


def test_the_review_page_s_csv_is_read_by_unheld():
    page, order = review_of()                                             # pairs: 1, 3 and 5; 2 and 6; 4
    assert marked(page, ["copy"])["box"] == review_template(order)
    result = marked(page, ["mark", code(1), "decision", "show"], ["mark", code(4), "decision", "hold"], ["copy"])
    assert result["progress"] == "2 of 6 decided"
    assert result["box"].splitlines() == ["barcode,decision", f"{code(1)},show", f"{code(3)},", f"{code(5)},",
                                          f"{code(2)},", f"{code(6)},", f"{code(4)},hold"]
    assert unheld(result["box"].encode(), order) == {code(1)}


def test_a_pair_s_menu_leaves_a_decided_row_alone():
    page, order = review_of()
    steps = (["mark", code(3), "decision", "hold"], ["pair", 0, "show"])
    result = marked(page, *steps, ["copy"])
    assert unheld(result["box"].encode(), order) == {code(1), code(5)} and f"{code(3)},hold" in result["box"]
    assert result["progress"] == "3 of 6 decided"                         # the other pairs' rows as they were
    assert marked(page, *steps, ["pair", 0, "hold"], ["pair", 0, ""], ["copy"])["box"] == result["box"]
    assert marked(page, ["copy"], storage=result["stored"])["box"] == result["box"]        # kept, as a row's own is


def test_a_pair_s_menu_never_shows_a_decision_its_rows_do_not_hold():
    """The menu goes back to its first choice once applied: "hold" after "show" sets nothing, so it must not read
    "hold" over rows the CSV gives as "show"."""
    page, order = review_of()
    for steps in ((), (["pair", 0, "show"],), (["pair", 0, "show"], ["pair", 0, "hold"]), (["pair", 2, "hold"],)):
        assert marked(page, *steps)["pairs"] == ["", "", ""]
    # so the same choice can be made again, for a row cleared since
    again = marked(page, ["pair", 0, "show"], ["mark", code(3), "decision", ""], ["pair", 0, "show"], ["copy"])
    assert unheld(again["box"].encode(), order) == {code(1), code(3), code(5)}


def test_the_review_page_s_marks_are_kept_by_run_and_release():
    keys = [list(marked(review_of(run_id=run_id, release_id=release)[0])["stored"])
            for run_id, release in (("r", None), ("s", None), ("r", "2026-12-03.1"), ("r", "2026-12-04.1"))]
    assert keys == [["names review r"], ["names review s"], ["names review r 2026-12-03.1"],
                    ["names review r 2026-12-04.1"]]
    page, _ = review_of(release_id="2026-12-03.1")
    assert "review-2026-12-03.1.csv" in page and "review.csv" not in page and "review.csv" in review_of()[0]


# the commands

TRIAL, TUNED, HELD_BACK = range(1, 51), range(51, 61), range(61, 71)      # the trial's, the tuning and held-out halves
APART = {71: "בוטנים", 72: "במבה", 73: "במבה", 74: "במבה", 75: "בוטנים", 76: "במבה"}  # held: Sonnet's brand, not Opus's
BY_PAIR = (72, 73, 74, 76, 71, 75)                                        # the held, the larger brand pair first
EVERY = range(1, 481)                                                     # 404 of them can be drawn: two reads' worth
SECRET = "חיפוש סודי"                                                     # every synthetic search's text starts so
READ_BY = ("--readers", "fable", "sonnet")
OF_THE_READ = ("list", "tally", "put")                                    # the commands that take the readers


def registry(day=DAY, numbers=EVERY) -> dict[str, Covered]:
    """The day's products: each under two names, the second changed on DAY; every fifth with a size."""
    word = "גדול" if day == DAY else "ישן"
    return {code(n): product(code(n), {"shufersal-deal": f"חטיף בוטנים {n}", "ramilevy": f"במבה {word} {n}"},
                             (Decimal("80"), "gml") if n % 5 == 0 else None) for n in numbers}


def write_registry(data, day, covered) -> None:
    """The products as the build's registry file holds them: a row per product and store type."""
    path = covered_path(data / "tables", day)
    rows = [(barcode, column, name, None if item.size is None else str(item.size[0]),
             None if item.size is None else item.size[1], day.isoformat(), DAY.isoformat(), DAY.isoformat())
            for barcode, item in covered.items() for column, name in item.names.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name("rows.csv")
    write_csv(rows, staged, REGISTRY)
    with duckdb.connect() as con:
        con.execute(copy_sql(staged, path, REGISTRY, REGISTRY_NULLABLE))
    staged.unlink()


def a_run(data, role, model, brands, inputs, made, tag) -> Path:
    """A run made by the batch's own code over every product; its answers the batch tests' passing one, with the brand
    `brands` gives it."""
    fake = FakeClient({code(n): succeeded({**ANSWER, "brand": brands.get(n, "")}, model=model) for n in EVERY})
    folder = data / "names" / "runs" / "2026-12-02" / f"{made:%H%M%S}Z-batch-{tag}"
    run(fake, [code(n) for n in EVERY], inputs, model, role, Decimal("90"), folder, lambda: made, commit=COMMIT,
        clean=True, read_all=True, sleep=Sleeps(), arguments={"products": "all", "role": role})
    return folder


SHOWN_RUN, BRANDS_RUN, SECOND_RUN = "233000Z-batch-a001", "233100Z-batch-b002", "233200Z-batch-c003"


@pytest.fixture(scope="module")
def made(tmp_path_factory) -> Path:
    """--data with two registry days, the trial's list, a frozen test, a shown run of Opus and a brands run of Sonnet
    over one snapshot, a second shown run, and a living snapshot grown since."""
    data = tmp_path_factory.mktemp("read") / "data"
    covered = registry()
    for day in (BEFORE, DAY):
        write_registry(data, day, registry(day))
    makers = {barcode: {"shufersal": {"אסם השקעות"}} for barcode in covered}
    inputs, _ = grow(grow(EMPTY, registry(BEFORE), makers, BEFORE)[0], covered, makers, DAY)
    living = data / "names" / "snapshot.jsonl.gz"
    living.parent.mkdir(parents=True)
    living.write_bytes(write_snapshot(inputs))
    shown = a_run(data, "shown", OPUS, dict.fromkeys(APART, "אסם"), inputs, NOW, "a001")
    a_run(data, "brands", SONNET, APART, inputs, NOW + timedelta(minutes=1), "b002")
    second = a_run(data, "shown", OPUS, dict.fromkeys(APART, "אסם"), inputs, NOW + timedelta(minutes=2), "c003")
    for folder in (shown, second):
        merge_into(folder, None, living)
    living.write_bytes(write_snapshot(grow(inputs, {code(1): product(code(1), {"osherad": "שם מאוחר"})}, {},
                                           date(2026, 12, 5))[0]))
    (data / "names" / "trial-exclude.txt").write_text("".join(f"{code(n)}\n" for n in TRIAL))
    halves = {**{code(n): TUNING for n in TUNED}, **{code(n): HELD_OUT for n in HELD_BACK}}
    searches = [Search(f"{barcode}-everyday", barcode, 1, "everyday", "2-4", f"{SECRET} {barcode}")
                for barcode in halves]
    (data / "names" / "searches").mkdir()
    (data / "names" / "searches" / "freeze.json").write_bytes(
        freeze_body(BEFORE, covered, "0" * 64, list(halves), {}, searches, halves, {}))
    return data


@pytest.fixture
def data(made, tmp_path, monkeypatch) -> Path:
    """A copy of `made` of a test's own, its freeze the frozen one."""
    copy = tmp_path / "data"
    shutil.copytree(made, copy)
    frozen = (copy / "names" / "searches" / "freeze.json").read_bytes()
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", hashlib.sha256(frozen).hexdigest())
    return copy


def nowhere(environ, local_env):
    raise AssertionError("the archive was asked")


def names(data, *argv, archive=nowhere) -> int:
    return main(["--data", str(data), *map(str, argv)], environ={}, archive=archive, now=lambda: LATER)


def run_dir(data, run_id=SHOWN_RUN) -> Path:
    return data / "names" / "runs" / "2026-12-02" / run_id


def folder_of(data, run_id=SHOWN_RUN, draw=1) -> Path:
    return data / "names" / "read" / (run_id if draw == 1 else f"{run_id}-{draw}")


def drawn(data, run_id=SHOWN_RUN) -> list[str]:
    """The run's draw made by its command; its products in order."""
    assert names(data, "read", "draw", run_dir(data, run_id), run_dir(data, BRANDS_RUN)) == 0
    return json.loads((folder_of(data, run_id) / "draw.json").read_text())["codes"]


def check_of_the_runs(data, held_back, tag="e005") -> Path:
    """A check run of the shown run's names that doubts those of `held_back` and passes one other, made once a tag."""
    folder = run_dir(data, f"{CHECKED:%H%M%S}Z-batch-{tag}")
    if not folder.exists():
        a_check(run_dir(data), run_dir(data, BRANDS_RUN), {**{barcode: said("doubtful") for barcode in held_back},
                                                          code(300): said("fits")}, tag=tag)
    return folder


def draw_again(data, held_back, tag="e005") -> int:
    """`names read draw --draw 2` of the shown run, after a check that holds `held_back`; its exit code."""
    return names(data, "read", "draw", run_dir(data), run_dir(data, BRANDS_RUN), "--draw", "2", "--check",
                 check_of_the_runs(data, held_back, tag))


def second_codes(data) -> list[str]:
    return json.loads((folder_of(data, draw=2) / "draw.json").read_text())["codes"]


def files(root) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_the_draw_command(data, capsys):
    before = files(data)
    codes = drawn(data)
    out = capsys.readouterr().out
    left = [code(n) for n in EVERY if n not in {*TRIAL, *TUNED, *HELD_BACK, *APART}]
    assert codes == ordered(left, READ_SEED)[:READ_SIZE]
    body = (folder_of(data) / "draw.json").read_bytes()
    assert json.loads(body) == {
        "v": 1, "run": SHOWN_RUN, "brands_run": BRANDS_RUN, "registry_day": "2026-11-29", "seed": "q50-read",
        "readings_sha256": hashlib.sha256((run_dir(data) / "readings.jsonl").read_bytes()).hexdigest(), "codes": codes}
    assert "200 of 404 products drawn" in out and str(folder_of(data) / "draw.json") in out
    assert set(files(data)) - set(before) == {folder_of(data) / "draw.json"}         # under data/names/read/ alone
    assert SECRET not in out and SECRET not in body.decode()                         # no search is printed or written
    assert drawn(data) == codes and (folder_of(data) / "draw.json").read_bytes() == body       # the same again is fine
    (folder_of(data) / "draw.json").write_bytes(body + b"\n")
    assert names(data, "read", "draw", run_dir(data), run_dir(data, BRANDS_RUN)) == 1
    assert "holds another draw" in capsys.readouterr().err
    assert (folder_of(data) / "draw.json").read_bytes() == body + b"\n"


@pytest.mark.parametrize("kind, numbers", [("trial", TRIAL), ("tuning", TUNED), ("held-out", HELD_BACK),
                                           ("held", APART)])
def test_the_draw_command_leaves_out_each_kind(data, kind, numbers):
    """Every one of the 404 left is drawn over two runs but four, so a kind let in would show."""
    both = {*drawn(data), *drawn(data, SECOND_RUN)}
    assert not both & {code(n) for n in numbers}, kind
    # and none of them would be passed over by chance: each kind has a product in the first 200 of a draw with it in
    others = [code(n) for n in EVERY if n in numbers or n not in {*TRIAL, *TUNED, *HELD_BACK, *APART}]
    assert set(ordered(others, READ_SEED)[:READ_SIZE]) & {code(n) for n in numbers}


def test_a_second_run_s_draw_shares_no_product_with_the_first_s(data, capsys):
    first = drawn(data)
    second = drawn(data, SECOND_RUN)
    assert len(second) == READ_SIZE and not set(first) & set(second)
    assert drawn(data) == first                                # the first again, the second's there: the same bytes
    capsys.readouterr()
    third = run_dir(data, "233300Z-batch-d004")
    shutil.copytree(run_dir(data), third)
    record = json.loads((third / "record.json").read_text())
    (third / "record.json").write_text(json.dumps({**record, "run": third.name}))
    assert names(data, "read", "draw", third, run_dir(data, BRANDS_RUN)) == 1
    assert "4 products to draw from, not 200" in capsys.readouterr().err       # both reads' products left out
    assert not folder_of(data, third.name).exists()


def test_the_second_draw_leaves_out_a_name_the_check_never_sent(data, capsys):
    first = drawn(data)
    unsent, doubted = ordered(set(CAN_BE_DRAWN) - set(first), READ_SEED)[:2]        # it would draw both
    # the brands run's name of one in other words, so it is in doubt, and the check sent others alone
    edit_lines(run_dir(data, BRANDS_RUN),
               lambda line: line["answer"].update(en="Salted nuts") if line["barcode"] == unsent else None)
    capsys.readouterr()
    assert draw_again(data, [doubted]) == 0
    assert " held back (1 never sent to it), " in capsys.readouterr().out
    assert not {unsent, doubted} & set(second_codes(data))
    assert json.loads((folder_of(data, draw=2) / "draw.json").read_bytes())["held_back"]["count"] == 2


def test_the_second_draw_reads_the_first_s_file_as_every_command_does(data, capsys):
    """A file of another run's in its place would leave this run's own first 200 to be drawn again."""
    drawn(data)
    drawn(data, SECOND_RUN)
    first, check = folder_of(data) / "draw.json", check_of_the_runs(data, OUT_ANYWAY)
    own = json.loads(first.read_bytes())
    for body, message in ((json.loads((folder_of(data, SECOND_RUN) / "draw.json").read_bytes()),
                           f"{first}: holds draw 1 of run {SECOND_RUN}, not draw 1 of run {SHOWN_RUN}"),
                          ({**own, "draw": 2}, f"{first}: holds draw 2 of run {SHOWN_RUN}, not draw 1"),
                          ({**own, "readings_sha256": "0" * 64}, "not the readings the draw was made from")):
        first.write_text(json.dumps(body))
        capsys.readouterr()
        assert names(data, "read", "draw", run_dir(data), run_dir(data, BRANDS_RUN), "--draw", "2", "--check",
                     check) == 1
        assert message in capsys.readouterr().err
        assert not folder_of(data, draw=2).exists()


OUT_ANYWAY = [code(1)]            # a check that changes no draw: the name it holds is left out as the trial's
CAN_BE_DRAWN = [code(n) for n in EVERY if n not in {*TRIAL, *TUNED, *HELD_BACK, *APART}]        # 404


def test_the_second_draw_of_a_run(data, capsys):
    first = drawn(data)
    held_back = ordered(set(CAN_BE_DRAWN) - set(first), READ_SEED)[:3]       # the first three it would draw
    check = check_of_the_runs(data, held_back)
    before = files(data)
    capsys.readouterr()
    assert draw_again(data, held_back) == 0
    out, codes = capsys.readouterr().out, second_codes(data)
    assert codes == ordered(set(CAN_BE_DRAWN) - set(first) - set(held_back), READ_SEED)[:READ_SIZE]
    assert len(codes) == 200 and not set(codes) & {*first, *held_back}
    path = folder_of(data, draw=2) / "draw.json"
    assert json.loads(path.read_bytes()) == {
        **json.loads((folder_of(data) / "draw.json").read_bytes()), "codes": codes, "draw": 2,
        "checker": "claude-opus-5-5",
        "held_back": {"run": check.name, "count": 3,
                      "readings_sha256": hashlib.sha256((check / "readings.jsonl").read_bytes()).hexdigest()}}
    assert f"200 of 201 products drawn, in {path}: " in out
    assert f"the 3 the check {check.name} (claude-opus-5-5) held back (0 never sent to it), and any earlier" in out
    assert set(files(data)) - set(before) == {path}
    body = path.read_bytes()
    assert draw_again(data, held_back) == 0 and path.read_bytes() == body                 # the same again is fine
    capsys.readouterr()
    for changed, tag in ((held_back[:2], "e006"), (held_back, "e007")):                   # another list, another check
        assert draw_again(data, changed, tag) == 1
        assert f"{path}: holds another draw" in capsys.readouterr().err and path.read_bytes() == body


def test_the_second_draw_leaves_out_a_name_the_check_did_not_finish(data):
    first = drawn(data)
    refused, passed = ordered(set(CAN_BE_DRAWN) - set(first), READ_SEED)[:2]        # it would draw both
    check = a_check(run_dir(data), run_dir(data, BRANDS_RUN), {refused: REFUSAL, passed: said("fits")})
    assert names(data, "read", "draw", run_dir(data), run_dir(data, BRANDS_RUN), "--draw", "2", "--check", check) == 0
    assert refused not in second_codes(data) and passed in second_codes(data)


def test_the_first_draw_is_the_same_after_the_second(data, capsys):
    first = drawn(data)
    body, said = (folder_of(data) / "draw.json").read_bytes(), capsys.readouterr().out
    assert set(json.loads(body)) == {"v", "run", "brands_run", "registry_day", "readings_sha256", "seed", "codes"}
    assert draw_again(data, OUT_ANYWAY) == 0
    capsys.readouterr()
    assert drawn(data) == first and (folder_of(data) / "draw.json").read_bytes() == body
    assert capsys.readouterr().out == said and "200 of 404 products drawn" in said        # from as many products


def test_the_second_draw_leaves_out_another_run_s_and_another_run_s_leaves_out_both(data, capsys):
    drawn(data)
    drawn(data, SECOND_RUN)
    capsys.readouterr()
    assert draw_again(data, OUT_ANYWAY) == 1                                         # 404 less two reads' 200
    assert "4 products to draw from, not 200" in capsys.readouterr().err
    assert not folder_of(data, draw=2).exists()
    shutil.rmtree(folder_of(data, SECOND_RUN))
    assert draw_again(data, OUT_ANYWAY) == 0
    assert names(data, "read", "draw", run_dir(data, SECOND_RUN), run_dir(data, BRANDS_RUN)) == 1
    assert "4 products to draw from, not 200" in capsys.readouterr().err


def test_the_second_draw_needs_the_first_and_a_check_of_the_two_runs(data, capsys):
    runs, check = (run_dir(data), run_dir(data, BRANDS_RUN)), check_of_the_runs(data, [code(301)])
    empty = check_of_the_runs(data, [], "e006")
    others = a_check(run_dir(data, SECOND_RUN), run_dir(data, BRANDS_RUN), {code(301): said("doubtful")}, tag="e007")
    assert names(data, "read", "draw", *runs, "--draw", "2", "--check", check) == 1
    assert f"{folder_of(data) / 'draw.json'}: no draw of this run" in capsys.readouterr().err
    drawn(data)
    kept = files(data)
    capsys.readouterr()
    for given, message in ((("--draw", "2"), "draw 2 needs --check"),
                           (("--check", check), "draw 1 takes no --check"),
                           (("--draw", "1", "--check", check), "draw 1 takes no --check"),
                           (("--draw", "2", "--check", empty), f"{empty}: the check held no name back"),
                           (("--draw", "2", "--check", others), f"{others}: a check of the names of run {SECOND_RUN}"),
                           (("--draw", "2", "--check", runs[0]), "a run of role shown, not check")):
        assert names(data, "read", "draw", *runs, *given) == 1
        assert message in capsys.readouterr().err
    with pytest.raises(SystemExit) as stopped:
        names(data, "read", "draw", *runs, "--draw", "3")
    assert stopped.value.code == 2 and "invalid choice" in capsys.readouterr().err
    assert files(data) == kept


def test_a_draw_file_of_another_run_or_of_another_draw_is_refused(data, capsys):
    """As one copied from another folder would be: a record of its marks would be locked for ten years under a run or a
    draw that is not its own."""
    drawn(data)
    drawn(data, SECOND_RUN)
    others = (("page",), ("data",), *((command, *READ_BY) for command in OF_THE_READ))
    first, second = folder_of(data) / "draw.json", folder_of(data, draw=2) / "draw.json"
    own = first.read_bytes()
    second.parent.mkdir()
    again = {**json.loads(own), "draw": 2, "checker": "claude-opus-5-5", "held_back": CHECK}
    for path, body, draw, message in (
            (first, (folder_of(data, SECOND_RUN) / "draw.json").read_bytes(), "1", f"holds draw 1 of run {SECOND_RUN}"),
            (second, own, "2", f"holds draw 1 of run {SHOWN_RUN}, not draw 2"),
            (first, json.dumps(again).encode(), "1", f"holds draw 2 of run {SHOWN_RUN}, not draw 1")):
        path.write_bytes(body)
        capsys.readouterr()
        for argv in others:
            assert names(data, "read", argv[0], run_dir(data), *argv[1:], "--draw", draw) == 1
            assert f"{path}: {message}" in capsys.readouterr().err


def test_the_commands_read_a_shown_run_a_brands_run_and_the_run_s_own_snapshot(data, capsys):
    shown, brands = run_dir(data), run_dir(data, BRANDS_RUN)
    for argv in (("read", "draw"), ("review", "page"), ("review", "template")):
        assert names(data, *argv, brands, shown) == 1
        assert "a run of role brands, not shown" in capsys.readouterr().err
        assert names(data, *argv, shown, shown) == 1
        assert "a run of role shown, not brands" in capsys.readouterr().err
    codes = drawn(data)
    for argv in (("page",), ("data",), *((command, *READ_BY) for command in OF_THE_READ)):
        assert names(data, "read", argv[0], brands, *argv[1:]) == 1
        assert "a run of role brands, not shown" in capsys.readouterr().err
    for reader in ("fable", "sonnet"):
        write_marks(folder_of(data) / f"marks-{reader}.csv", codes)
    kept = files(data)
    (shown / "snapshot.jsonl.gz").write_bytes((data / "names" / "snapshot.jsonl.gz").read_bytes())   # grown since
    changed = files(data)
    for argv in (("read", "draw", shown, brands), ("read", "page", shown), ("read", "data", shown),
                 ("read", "list", shown, *READ_BY), ("review", "page", shown, brands),
                 ("review", "template", shown, brands)):
        assert names(data, *argv) == 1
        assert "its SHA-256 is not the run's record's" in capsys.readouterr().err
    (shown / "snapshot.jsonl.gz").write_bytes(kept[shown / "snapshot.jsonl.gz"])
    path = covered_path(data / "tables", DAY)
    path.unlink()                                             # the day before's is there: it is not taken instead
    for argv in (("read", "draw", shown, brands), ("read", "page", shown), ("review", "page", shown, brands)):
        assert names(data, *argv) == 1
        assert f"{path}: no registry for 2026-11-29, the run's day" in capsys.readouterr().err
    assert set(files(data)) == set(changed) - {path}          # nothing written


def rows_of(data):
    """What the pages are made of, read as the commands should: the run's day's registry and the run's own snapshot."""
    shown, brands = run_of(run_dir(data), "shown"), run_of(run_dir(data, BRANDS_RUN), "brands")
    covered = read_covered(covered_path(data / "tables", DAY))
    makers = {barcode: {"shufersal": {"אסם השקעות"}} for barcode in covered}
    inputs, _ = grow(grow(EMPTY, registry(BEFORE), makers, BEFORE)[0], covered, makers, DAY)
    return covered, inputs, shown.readings, brands.readings


def test_the_page_command(data, capsys):
    codes = drawn(data)
    write_registry(data, date(2026, 11, 30), registry(BEFORE))                        # a newer day's: not the run's
    capsys.readouterr()
    assert names(data, "read", "page", run_dir(data)) == 0
    page, owner = folder_of(data) / "read.html", folder_of(data) / "marks-owner.csv"
    out = capsys.readouterr().out
    assert str(page) in out and f"{owner}: written, empty" in out
    covered, inputs, shown, _ = rows_of(data)
    assert page.read_text(encoding="utf-8") == read_page(codes, covered, inputs, shown, run_id=SHOWN_RUN)
    assert "במבה ישן" in page.read_text(encoding="utf-8")            # the day before's name, also given to the model
    assert owner.read_bytes() == "\ufeff".encode() + marks_template(codes).encode()
    owner.write_bytes(b"marks made\n")
    page.write_text("an old page")
    assert names(data, "read", "page", run_dir(data)) == 0
    assert f"{owner}: there already, left as it is" in capsys.readouterr().out
    assert owner.read_bytes() == b"marks made\n" and page.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert not any("site" in path.relative_to(data).parts for path in files(data))


def test_the_data_command_holds_nothing_of_the_marks(data, capsys):
    codes = drawn(data)
    path = folder_of(data) / "read-data.json"
    assert names(data, "read", "data", run_dir(data)) == 0
    first = path.read_bytes()
    assert str(path) in capsys.readouterr().out
    covered, inputs, shown, _ = rows_of(data)
    assert json.loads(first) == read_data(codes, covered, inputs, shown)
    assert not (folder_of(data) / "marks-owner.csv").exists()
    write_marks(folder_of(data) / "marks-owner.csv", codes, {codes[0]: {"wrong": "x", "note": "the owner's own"}})
    path.unlink()
    assert names(data, "read", "data", run_dir(data)) == 0
    assert path.read_bytes() == first


def test_the_read_commands_need_the_draw_and_the_readings_it_was_made_from(data, capsys):
    others = (("page",), ("data",), *((command, *READ_BY) for command in OF_THE_READ))
    for argv in others:
        assert names(data, "read", argv[0], run_dir(data), *argv[1:]) == 1
        assert "no draw of this run: names read draw first" in capsys.readouterr().err
    assert not folder_of(data).exists()
    drawn(data)
    readings = run_dir(data) / "readings.jsonl"
    readings.write_bytes(b"".join(readings.read_bytes().splitlines(keepends=True)[1:]))
    capsys.readouterr()
    for argv in others:
        assert names(data, "read", argv[0], run_dir(data), *argv[1:]) == 1
        assert "not the readings the draw was made from" in capsys.readouterr().err


def test_the_page_and_the_data_of_the_second_draw(data, capsys):
    first = drawn(data)
    assert draw_again(data, OUT_ANYWAY) == 0
    before, codes = files(data), second_codes(data)
    assert not set(codes) & set(first)
    for command in ("page", "data"):
        assert names(data, "read", command, run_dir(data), "--draw", "2") == 0
    folder = folder_of(data, draw=2)
    assert set(files(data)) - set(before) == {folder / name for name in ("read.html", "marks-owner.csv",
                                                                         "read-data.json")}
    covered, inputs, shown, _ = rows_of(data)
    assert json.loads((folder / "read-data.json").read_bytes()) == read_data(codes, covered, inputs, shown)
    assert (folder / "read.html").read_text(encoding="utf-8") == read_page(codes, covered, inputs, shown,
                                                                           run_id=SHOWN_RUN)


def test_the_readers_are_two_and_neither_wrote_or_checked_the_names(data, capsys):
    codes = drawn(data)
    check = check_of_the_runs(data, OUT_ANYWAY)                  # by Fable, as its record and its lines then say
    for name in ("record.json", "readings.jsonl"):
        (check / name).write_text((check / name).read_text().replace("claude-opus-5-5", "claude-fable-5-2"))
    assert draw_again(data, OUT_ANYWAY) == 0
    for folder, own in ((folder_of(data), codes), (folder_of(data, draw=2), second_codes(data))):
        for reader in READERS:                                    # every file is there: the names alone are refused
            write_marks(folder / f"marks-{reader}.csv", own)
    kept = files(data)
    capsys.readouterr()
    for command in OF_THE_READ:
        for readers, message in ((("fable", "opus"), "opus (claude-opus-5-5) wrote the names"),
                                 (("opus", "sonnet"), "opus (claude-opus-5-5) wrote the names"),
                                 (("fable", "fable"), "two different models, not fable twice")):
            assert names(data, "read", command, run_dir(data), "--readers", *readers) == 1
            assert message in capsys.readouterr().err
        for readers in (("fable", "sonnet"), ("sonnet", "fable")):
            assert names(data, "read", command, run_dir(data), "--draw", "2", "--readers", *readers) == 1
            assert "fable (claude-fable-5-2) checked the names" in capsys.readouterr().err
        for given in ((), ("--readers", "fable"), ("--readers", "fable", "haiku")):
            with pytest.raises(SystemExit) as stopped:
                names(data, "read", command, run_dir(data), *given)
            assert stopped.value.code == 2 and "--readers" in capsys.readouterr().err
    assert files(data) == kept


def test_the_list_command(data, capsys):
    codes, folder = drawn(data), folder_of(data)
    write_marks(folder / "marks-fable.csv", codes, {codes[40]: {"wrong": "x", "note": "לא"}, codes[7]: {"style": "x"}})
    write_marks(folder / "marks-sonnet.csv", codes, {codes[4]: {"wrong": "x", "brand": "other_brand"}})
    capsys.readouterr()
    assert names(data, "read", "list", run_dir(data), *READ_BY) == 0
    out = capsys.readouterr().out
    flagged = [codes[4], codes[40]]
    spot = ordered([barcode for barcode in codes if barcode not in flagged], SPOT_SEED)[:20]
    n = int(codes[4][3:])
    assert out.splitlines()[:7] == [
        "2 called wrong by either reader:", f"row 5, {codes[4]}", f"  'במבה גדול {n}': Rami Levy",
        f"  'חטיף בוטנים {n}': Shufersal Deal", "  English: 'Peanut snack'", "  fable: brand right",
        "  sonnet: brand other_brand; wrong"]
    assert re.findall(r"^row (\d+), (\d+)$", out, re.M) == [(str(codes.index(barcode) + 1), barcode)
                                                           for barcode in [*flagged, *spot]]
    head, rest = out.split("20 at random from the rest, which neither called wrong:\n")
    assert head.count("  fable: ") == head.count("  sonnet: ") == 2 and "brand" not in rest     # no marks on these
    answers = folder / "owner-answers.csv"
    assert answers.read_bytes() == "\ufeff".encode() + answers_template(codes, [*flagged, *spot]).encode()
    assert f"{answers}: written, empty" in out
    answers.write_bytes(b"answered\n")
    assert names(data, "read", "list", run_dir(data), *READ_BY) == 0
    assert f"{answers}: there already, left as it is" in capsys.readouterr().out
    assert answers.read_bytes() == b"answered\n"


def mark(data, wrong=0, spot_wrong=0, unsettled=0, draw=1) -> tuple[list[str], dict, dict]:
    """Both readers' marks of a draw of the shown run, 9 rows called wrong between them, and the owner's answers: of
    those, `wrong` wrong and `unsettled` unsettled, and `spot_wrong` of the random ones wrong. The draw's products, the
    marks and the answers as they are read."""
    codes, folder = drawn(data), folder_of(data, draw=draw)
    if draw == 2:
        assert draw_again(data, OUT_ANYWAY) == 0
        codes = second_codes(data)
    changes = {"fable": {barcode: {"wrong": "x"} for barcode in codes[:7]},
               "sonnet": {codes[7]: {"wrong": "x"}, codes[8]: {"wrong": "x", "brand": "invented"},
                          codes[9]: {"style": "x", "note": "as typed"}}}
    marks = {name: read_marks(codes, write_marks(folder / f"marks-{name}.csv", codes, change))
             for name, change in changes.items()}
    flagged, spot = owner_list(codes, *marks.values())
    said = {**dict.fromkeys([*flagged[:wrong], *spot[:spot_wrong]], ("wrong", "לא")),
            **dict.fromkeys(flagged[wrong:wrong + unsettled], ("unsettled", ""))}
    path = write_answers(folder / "owner-answers.csv", codes, [*flagged, *spot], said)
    return codes, marks, read_answers(codes, path, flagged, spot)


def test_the_tally_command(data, capsys):
    mark(data, wrong=6, unsettled=2)
    capsys.readouterr()
    before = files(data)
    assert names(data, "read", "tally", run_dir(data), *READ_BY) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == ("fable: 7 wrong, 0 missing, 0 guess, 0 style, 0 adds_kind; brand: 200 right, 0 common_word, 0 "
                      "other_brand, 0 left_out, 0 invented, 0 none")
    assert out[1].startswith("sonnet: 2 wrong, 0 missing, 0 guess, 1 style")
    assert out[2:] == [
        "owner: 6 wrong, 2 unsettled, of the 9 a reader called wrong and 20 random others (0 of those wrong)",
        "failed: the owner calls 6 of 200 wrong, 4 at most", STAYS]          # before a put, while it can be changed
    assert files(data) == before                                             # printed alone
    # the same files, the readers named the other way round
    assert names(data, "read", "tally", run_dir(data), "--readers", "sonnet", "fable") == 0
    assert capsys.readouterr().out.splitlines() == [out[1], out[0], *out[2:]]


@pytest.mark.parametrize("answers, result", [({"wrong": 4}, "passed"), ({"wrong": 5}, "failed"),
                                             ({"wrong": 5, "unsettled": 1}, "failed"), ({"spot_wrong": 1}, "void")])
def test_the_put_command(data, capsys, answers, result):
    """A read that did not pass is put like one that did."""
    _, marks, given = mark(data, **answers)
    store, asked = MemoryStore(), []

    def archive(environ, local_env):
        asked.append((environ, local_env, capsys.readouterr().out))
        return store

    capsys.readouterr()
    put = ("read", "put", run_dir(data), *READ_BY)
    assert names(data, *put, archive=archive) == 0
    key = f"names/reads/2026-12-02/{SHOWN_RUN}.json"
    assert list(store.objects) == [key] and f"put {key}, locked" in capsys.readouterr().out
    found = json.loads((folder_of(data) / "draw.json").read_bytes())
    body = store.objects[key].body
    assert body == marks_body(found, marks, given, run_day=date(2026, 12, 2), made=LATER)
    assert json.loads(body)["tally"]["result"] == result
    # no name and no manufacturer string of any product
    for text in ("חטיף", "במבה", "אסם", "Peanut"):
        assert text not in body.decode()
    ((environ, local_env, said),) = asked
    assert environ == {} and local_env == data.parent / "scripts" / "local.env"
    # before the archive is asked: the tally, and that the notes go in as typed and stay
    assert f"\n{result}: " in said and STAYS in said
    assert names(data, *put, archive=archive) == 1
    assert "already: a draw's marks are put once; nothing was put" in capsys.readouterr().err
    assert len(store.objects) == 1


def test_an_open_read_is_not_put(data, capsys):
    mark(data, wrong=4, unsettled=1)
    capsys.readouterr()
    assert names(data, "read", "tally", run_dir(data), *READ_BY) == 0
    assert "\nopen: the owner calls 4 of 200 wrong, 4 at most, and 1 is unsettled: 5 if it is wrong\n" in (
        capsys.readouterr().out)
    assert names(data, "read", "put", run_dir(data), *READ_BY) == 1                       # `nowhere` would raise
    assert ("an open read is not put: its answers can still change, and the record cannot; nothing was put"
            in capsys.readouterr().err)


def test_the_second_draw_s_list_tally_and_put(data, capsys):
    """Each from the second draw's own folder, and a record of its own beside the first's."""
    store = MemoryStore()
    mark(data, wrong=5)
    assert names(data, "read", "put", run_dir(data), *READ_BY, archive=lambda *_, **__: store) == 0
    codes, marks, given = mark(data, wrong=1, draw=2)
    folder = folder_of(data, draw=2)
    capsys.readouterr()
    assert names(data, "read", "tally", run_dir(data), *READ_BY, "--draw", "2") == 0
    out = capsys.readouterr().out
    assert "\npassed: the owner calls 1 of 200 wrong, 4 at most\n" in out
    assert out.startswith("draw 2, of the names left after a check by claude-opus-5-5\n")
    (folder / "owner-answers.csv").rename(folder / "answered.csv")
    assert names(data, "read", "list", run_dir(data), *READ_BY, "--draw", "2") == 0
    flagged, spot = owner_list(codes, *marks.values())
    assert (folder / "owner-answers.csv").read_bytes() == (
        "\ufeff".encode() + answers_template(codes, [*flagged, *spot]).encode())
    (folder / "answered.csv").rename(folder / "owner-answers.csv")
    capsys.readouterr()
    assert names(data, "read", "put", run_dir(data), *READ_BY, "--draw", "2", archive=lambda *_, **__: store) == 0
    assert capsys.readouterr().out.startswith("draw 2, of the names left after a check by claude-opus-5-5\n")
    first, second = (f"names/reads/2026-12-02/{SHOWN_RUN}{end}.json" for end in ("", "-2"))
    assert sorted(store.objects) == sorted((first, second))
    found = json.loads((folder / "draw.json").read_bytes())
    assert store.objects[second].body == marks_body(found, marks, given, run_day=date(2026, 12, 2), made=LATER)
    record = json.loads(store.objects[second].body)
    assert (record["run"], record["draw"], record["checker"], record["held_back"]["count"]) == (
        SHOWN_RUN, 2, "claude-opus-5-5", 1)
    assert json.loads(store.objects[first].body)["draw"] == 1


def test_put_reads_the_marks_before_the_archive_is_asked(data, capsys):
    codes, _, given = mark(data)
    folder, flagged = folder_of(data), list(given)[:9]
    good = (folder / "marks-sonnet.csv").read_bytes()
    write_marks(folder / "marks-sonnet.csv", codes, {codes[7]: {"brand": ""}})
    capsys.readouterr()
    assert names(data, "read", "put", run_dir(data), *READ_BY) == 1                       # `nowhere` would raise
    assert f"row 8 ({codes[7]}) has no brand mark" in capsys.readouterr().err
    (folder / "marks-sonnet.csv").write_bytes(good)
    write_answers(folder / "owner-answers.csv", codes, given, {flagged[2]: ("", "")})
    assert names(data, "read", "put", run_dir(data), *READ_BY) == 1
    assert f"row 3 ({flagged[2]}) has no answer: it is not judged yet" in capsys.readouterr().err
    # the list is made again from the marks: an answers file of another list's is refused
    *others, last = given
    write_answers(folder / "owner-answers.csv", codes, others)
    assert names(data, "read", "put", run_dir(data), *READ_BY) == 1
    assert f"owner-answers.csv: no row {codes.index(last) + 1} ({last})" in capsys.readouterr().err


def test_the_review_commands(data, capsys):
    shown, brands, folder = run_dir(data), run_dir(data, BRANDS_RUN), folder_of(data)
    codes = [code(n) for n in BY_PAIR]
    assert names(data, "review", "page", shown, brands) == 0                 # no draw is needed
    covered, inputs, opus, sonnet = rows_of(data)
    page = folder / "review.html"
    assert page.read_text(encoding="utf-8") == review_page(codes, covered, inputs, opus, sonnet, run_id=SHOWN_RUN)
    assert f"{page}: 6 held products" in capsys.readouterr().out
    assert names(data, "review", "template", shown, brands) == 0
    whole = folder / "review.csv"
    assert whole.read_bytes() == "\ufeff".encode() + review_template(codes).encode()
    assert f"{whole}: written, empty" in capsys.readouterr().out
    whole.write_bytes(b"decided\n")
    assert names(data, "review", "template", shown, brands) == 0
    assert f"{whole}: there already, left as it is" in capsys.readouterr().out and whole.read_bytes() == b"decided\n"
    # narrowed to what a release still holds, a barcode of an earlier month's list left out
    release = data / "names" / "releases" / "2026-12-03.1.json"
    release.parent.mkdir()
    release.write_bytes(release_body(a_release(id="2026-12-03.1", held=(codes[1], codes[4], code(300)))))
    for command in ("page", "template"):
        assert names(data, "review", command, shown, brands, "--release", release) == 0
    left = [codes[4], codes[1]]                  # two pairs of one product each, by barcode
    assert page.read_text(encoding="utf-8") == review_page(left, covered, inputs, opus, sonnet, run_id=SHOWN_RUN,
                                                           release_id="2026-12-03.1")
    narrowed = folder / "review-2026-12-03.1.csv"
    assert narrowed.read_bytes() == "\ufeff".encode() + review_template(left).encode()
    assert whole.read_bytes() == b"decided\n"
    narrowed.write_bytes(narrowed.read_bytes().replace(f"{left[0]},".encode(), f"{left[0]},show".encode()))
    assert names(data, "release", "change", release, "--unhold", narrowed) == 0         # a batch the release accepts
    assert not any("site" in path.relative_to(data).parts for path in files(data))


def test_each_file_is_written_whole(data, monkeypatch):
    renamed, real = [], os.replace
    monkeypatch.setattr(os, "replace", lambda source, target: (renamed.append(Path(target).name), real(source, target)))
    codes = drawn(data)
    for name in ("fable", "sonnet"):
        write_marks(folder_of(data) / f"marks-{name}.csv", codes)
    shown, brands = run_dir(data), run_dir(data, BRANDS_RUN)
    for argv in (("read", "page", shown), ("read", "data", shown), ("read", "list", shown, *READ_BY),
                 ("review", "page", shown, brands), ("review", "template", shown, brands)):
        assert names(data, *argv) == 0
    assert renamed == ["draw.json", "read.html", "marks-owner.csv", "read-data.json", "owner-answers.csv",
                       "review.html", "review.csv"]
