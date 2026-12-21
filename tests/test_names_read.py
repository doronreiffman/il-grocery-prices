"""The read of 200 and the review list (docs/product-names.md sections 1 and 6; docs/product-names-plan.md Task 20): the
draw, the two local pages and their marking script, the marks files, the settled tally, the marks' one put in the
archive, and the `names read` and `names review` commands.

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
from names.batch import run
from names.inputs import EMPTY, MAKER, NAME, Seen, Snapshot, grow, write_snapshot
from names.read import (BRAND_MARKS, BRAND_WORDS, MARK_WORDS, MARKS, PASS_WRONG, READ_SEED, READ_SIZE, AlreadyRead,
                        BadMarks, Tally, by_pair, differences, draw_read, marks_body, marks_template, put_marks,
                        read_data, read_marks, read_page, review_page, review_template, tally)
from names.release import held, merge_into, release_body, run_of, unheld
from names.searches import HELD_OUT, TUNING, Search, ShortDraw, freeze_body, ordered
from shopper.history import REGISTRY, REGISTRY_NULLABLE, Covered, covered_path, read_covered
from shopper.product import _names
from shopper.readings import Reading, page_problems, shown_name
from test_names_batch import ANSWER, COMMIT, OPUS, SONNET, FakeClient, Sleeps, succeeded
from test_names_release import a_release
from test_store import lock_of

ROOT = Path(__file__).resolve().parents[1]
DAY = date(2026, 11, 29)                                        # the run's registry day
BEFORE = date(2026, 11, 28)
NOW = datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc)        # 01:30 on 2 December in Israel
LATER = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
READER = "claude-fable-5-2"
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


def write_marks(path, codes, changes=None, only=None, header=MARKS) -> Path:
    """A marks file: every row's brand right and nothing else marked, but as `changes` give a barcode's columns."""
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for n, barcode in enumerate(codes, start=1):
            if only is None or barcode in only:
                cells = {**dict.fromkeys(MARKS, ""), "n": n, "barcode": barcode, "brand": "right",
                         **(changes or {}).get(barcode, {})}
                writer.writerow([cells[column] for column in MARKS])
    return path


def three(tmp_path, codes, owner=None, agent=None, settled=None) -> tuple[Path, Path, Path]:
    """Both readers' files and the settled one, which holds the rows `settled` gives."""
    return (write_marks(tmp_path / "owner.csv", codes, owner), write_marks(tmp_path / "agent.csv", codes, agent),
            write_marks(tmp_path / "settled.csv", codes, settled, only=settled or {}))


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

def test_the_marks_template_holds_numbers_and_empty_cells_alone():
    assert marks_template([code(9), code(3)]) == (",".join(MARKS) + f"\n1,{code(9)},,,,,,,\n2,{code(3)},,,,,,,\n")
    assert marks_template([code(9), code(3), code(5)], only=[code(5)]) == ",".join(MARKS) + f"\n3,{code(5)},,,,,,,\n"
    assert MARKS == ("n", "barcode", "wrong", "missing", "guess", "style", "brand", "adds_kind", "note")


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
    good = write_marks(tmp_path / "good.csv", codes)
    for owner, agent in ((path, good), (good, path)):
        with pytest.raises(BadMarks):
            differences(codes, owner, agent)
        with pytest.raises(BadMarks):
            tally(codes, owner, agent, write_marks(tmp_path / "settled.csv", codes, only=[]))


def test_a_marks_file_that_cannot_be_read_is_refused_with_a_plain_line(data, tmp_path, capsys):
    """Missing, or an error of the disk's (a folder in its place stands for a permission refused)."""
    folder = tmp_path / "marks.csv"
    folder.mkdir()
    for path, reason in ((folder, "Is a directory"), (tmp_path / "none.csv", "No such file or directory")):
        with pytest.raises(BadMarks) as refused:
            read_marks(CODES, path)
        assert str(refused.value) == f"{path}: cannot be read ({reason}); nothing was written or put"
    codes = drawn(data)
    for name in ("owner", "agent"):
        write_marks(folder_of(data) / f"marks-{name}.csv", codes)
    settled = folder_of(data) / "marks-settled.csv"
    settled.mkdir()
    capsys.readouterr()
    assert names(data, "read", "tally", run_dir(data)) == 1
    assert f"{settled}: cannot be read (Is a directory)" in capsys.readouterr().err
    assert names(data, "read", "differences", run_dir(data)) == 1
    assert f"{settled}: cannot be written (Is a directory)" in capsys.readouterr().err


def test_a_swapped_brand_must_be_wrong(tmp_path):
    """A swapped or invented brand makes the name wrong (design, section 1): held in all three files."""
    codes = CODES[:3]
    for brand in ("other_brand", "invented"):
        good, bad = {codes[0]: {"brand": brand, "wrong": "x"}}, {codes[0]: {"brand": brand}}
        assert tally(codes, *three(tmp_path, codes, good, good)).wrong["settled"] == 1
        for owner, agent, settled in ((bad, good, good), (good, bad, good), (good, {}, bad)):
            files = three(tmp_path, codes, owner, agent, settled)
            with pytest.raises(BadMarks, match=f"row 1, brand: {brand} makes the name wrong, and wrong is not marked"):
                tally(codes, *files)
            if settled is good:
                with pytest.raises(BadMarks, match=f"row 1, brand: {brand} makes the name wrong"):
                    differences(codes, *files[:2])


def test_differences_list_each_row_the_readers_marked_apart(tmp_path):
    codes = CODES[:9]
    owner = {codes[7]: {"wrong": "x"}, codes[6]: {"missing": "x"}, codes[5]: {"guess": "x"}, codes[4]: {"style": "x"},
             codes[3]: {"adds_kind": "x"}, codes[2]: {"brand": "left_out"}, codes[1]: {"note": "a note alone"},
             codes[0]: {"wrong": "X", "note": "one"}}
    agent = {codes[0]: {"wrong": "x", "note": "two"}}
    first, second, _ = three(tmp_path, codes, owner, agent)
    assert differences(codes, first, second) == codes[2:8]                    # in the draw's order, the notes apart
    assert differences(codes, second, first) == codes[2:8]
    assert differences(codes, first, first) == []


def test_the_tally_passes_at_4_wrong_and_fails_at_5(tmp_path):
    def wrong(count):
        return {barcode: {"wrong": "x"} for barcode in CODES[:count]}

    assert PASS_WRONG == 4 and len(CODES) == 200
    four, five = (tally(CODES, *three(tmp_path, CODES, wrong(n), wrong(n))) for n in (4, 5))
    assert (four.wrong["settled"], four.passed) == (4, True) and (five.wrong["settled"], five.passed) == (5, False)
    # the settled count gates, never a reader's own: 9 of either reader's settled to 4, and 0 of the owner's to 5
    settled = {**wrong(4), **{barcode: {} for barcode in CODES[4:9]}}
    assert tally(CODES, *three(tmp_path, CODES, wrong(9), {}, settled)).passed
    assert tally(CODES, *three(tmp_path, CODES, {}, wrong(9), settled)).passed
    assert not tally(CODES, *three(tmp_path, CODES, {}, wrong(5), wrong(5))).passed
    # missing details and guesses have no limit of their own
    many = {barcode: {"missing": "x", "guess": "x", "style": "x"} for barcode in CODES}
    assert tally(CODES, *three(tmp_path, CODES, many, many)).passed


def test_the_tally_counts_each_reader_s_marks_and_the_settled_ones(tmp_path):
    codes = CODES[:5]
    owner = {codes[0]: {"wrong": "x", "brand": "invented"}, codes[1]: {"missing": "x", "guess": "x", "style": "x"},
             codes[2]: {"adds_kind": "x", "brand": "none"}}
    agent = {codes[0]: {"wrong": "x"}, codes[1]: {"missing": "x", "guess": "x", "style": "x"},
             codes[2]: {"adds_kind": "x", "brand": "none"}, codes[3]: {"style": "x", "brand": "common_word"}}
    settled = {codes[0]: {"wrong": "x", "brand": "other_brand"}, codes[3]: {"brand": "left_out"}}
    no_brands = dict.fromkeys(BRAND_MARKS, 0)
    assert tally(codes, *three(tmp_path, codes, owner, agent, settled)) == Tally(
        wrong={"owner": 1, "agent": 1, "settled": 1}, missing={"owner": 1, "agent": 1, "settled": 1},
        guess={"owner": 1, "agent": 1, "settled": 1}, style={"owner": 1, "agent": 2, "settled": 1},
        brands={"owner": {**no_brands, "invented": 1, "none": 1, "right": 3},
                "agent": {**no_brands, "common_word": 1, "none": 1, "right": 3},
                "settled": {**no_brands, "other_brand": 1, "none": 1, "left_out": 1, "right": 2}},
        adds_kind={"owner": 1, "agent": 1, "settled": 1}, passed=True)


def test_the_settled_file_holds_exactly_the_rows_marked_apart(tmp_path):
    codes = CODES[:4]
    owner = {codes[0]: {"wrong": "x", "style": "x"}, codes[1]: {"brand": "none"}}
    settled = {codes[0]: {"style": "x"}, codes[1]: {}}
    assert tally(codes, *three(tmp_path, codes, owner, {codes[0]: {"style": "x"}}, settled)).passed
    for changed, message in (
            ({codes[0]: {"style": "x"}}, f"no row 2 .{codes[1]}."),
            ({**settled, codes[2]: {}}, f"row 3 .{codes[2]}. is marked alike by both readers"),
            ({**settled, codes[0]: {}}, "row 1, style: both readers marked it, and the settled row changes it"),
            ({**settled, codes[1]: {"guess": "x"}}, "row 2, guess: neither reader marked it, and the settled row"),
            ({**settled, codes[0]: {"style": "x", "brand": "none"}}, "row 1, brand: both readers gave right, and the")):
        with pytest.raises(BadMarks, match=message):
            tally(codes, *three(tmp_path, codes, owner, {codes[0]: {"style": "x"}}, changed))


# the marks' record

def body_of(tmp_path, codes, *marks, **changes) -> bytes:
    facts = dict(run_id="233000Z-batch-a001", run_day=date(2026, 12, 2), readings_sha256="a" * 64,
                 brands_run="233100Z-batch-b002", second_reader=READER, made=LATER)
    return marks_body(codes, *three(tmp_path, codes, *marks), **{**facts, **changes})


def test_the_marks_body_holds_the_three_files_and_the_tally(tmp_path):
    codes = CODES[:2]
    owner, agent = {codes[0]: {"wrong": "x", "note": "לא, זה חלב"}, codes[1]: {"note": "fine"}}, {}
    settled = {codes[0]: {"note": "settled: right"}}
    body = body_of(tmp_path, codes, owner, agent, settled)
    record = json.loads(body)
    none = {**dict.fromkeys(TICKS, False), "brand": "right", "note": ""}
    found = tally(codes, *three(tmp_path, codes, owner, agent, settled))
    assert record == {
        "v": 1, "run": "233000Z-batch-a001", "run_day": "2026-12-02", "readings_sha256": "a" * 64,
        "brands_run": "233100Z-batch-b002", "seed": "q50-read", "size": 2, "second_reader": READER,
        "rows": [{"n": 1, "barcode": codes[0], "owner": {**none, "wrong": True, "note": "לא, זה חלב"}, "agent": none,
                  "settled": {**none, "note": "settled: right"}},
                 {"n": 2, "barcode": codes[1], "owner": {**none, "note": "fine"}, "agent": none, "settled": none}],
        "tally": {"wrong": found.wrong, "missing": found.missing, "guess": found.guess, "style": found.style,
                  "brands": found.brands, "adds_kind": found.adds_kind, "passed": True},
        "made": "2026-12-03T08:00:00+00:00"}
    assert body == (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()
    with pytest.raises(ValueError, match="time zone"):
        body_of(tmp_path, codes, made=datetime(2026, 12, 3, 8, 0))
    five = {barcode: {"wrong": "x"} for barcode in CODES[:5]}
    assert json.loads(body_of(tmp_path, CODES, five, five))["tally"]["passed"] is False     # a failed read has one too


def test_marks_are_put_once_under_the_lock(tmp_path):
    store, day, run_id = MemoryStore(), date(2026, 12, 2), "233000Z-batch-a001"
    first, other = body_of(tmp_path, CODES[:2]), body_of(tmp_path, CODES[:2], second_reader="another")
    key = put_marks(store, day, run_id, first, LATER)
    assert key == "names/reads/2026-12-02/233000Z-batch-a001.json" and store.objects[key].body == first
    assert lock_of(store, key) == ("GOVERNANCE", LATER + timedelta(days=RETENTION_DAYS))
    for body in (first, other):
        with pytest.raises(AlreadyRead, match=f"the archive holds {key} already"):
            put_marks(store, day, run_id, body, LATER)
    assert list(store.objects) == [key] and store.objects[key].body == first
    assert put_marks(store, day, "233200Z-batch-c003", other, LATER) != key                 # another run's read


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


def test_a_row_not_read_stays_empty_and_is_refused_by_the_tally(tmp_path):
    result = marked(plain_page(THREE), *STEPS[:2], *STEPS[5:], ["copy"])          # code(1) not read
    assert result["progress"] == "2 of 3 read"
    path = tmp_path / "marks-owner.csv"
    path.write_text(result["box"], encoding="utf-8")
    assert f"2,{code(1)},,,,,,,\n" in result["box"]
    settled = write_marks(tmp_path / "settled.csv", THREE, only=[])
    with pytest.raises(BadMarks, match=f"row 2 .{code(1)}. has no brand mark: it is not read yet"):
        tally(THREE, path, path, settled)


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


def folder_of(data, run_id=SHOWN_RUN) -> Path:
    return data / "names" / "read" / run_id


def drawn(data, run_id=SHOWN_RUN) -> list[str]:
    """The run's draw made by its command; its products in order."""
    assert names(data, "read", "draw", run_dir(data, run_id), run_dir(data, BRANDS_RUN)) == 0
    return json.loads((folder_of(data, run_id) / "draw.json").read_text())["codes"]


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


def test_the_commands_read_a_shown_run_a_brands_run_and_the_run_s_own_snapshot(data, capsys):
    shown, brands = run_dir(data), run_dir(data, BRANDS_RUN)
    for argv in (("read", "draw"), ("review", "page"), ("review", "template")):
        assert names(data, *argv, brands, shown) == 1
        assert "a run of role brands, not shown" in capsys.readouterr().err
        assert names(data, *argv, shown, shown) == 1
        assert "a run of role shown, not brands" in capsys.readouterr().err
    drawn(data)
    for argv in (("page",), ("data",), ("differences",), ("tally",), ("put", "--second-reader", READER)):
        assert names(data, "read", argv[0], brands, *argv[1:]) == 1
        assert "a run of role brands, not shown" in capsys.readouterr().err
    kept = files(data)
    (shown / "snapshot.jsonl.gz").write_bytes((data / "names" / "snapshot.jsonl.gz").read_bytes())   # grown since
    changed = files(data)
    for argv in (("read", "draw", shown, brands), ("read", "page", shown), ("read", "data", shown),
                 ("review", "page", shown, brands), ("review", "template", shown, brands)):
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
    others = (("page",), ("data",), ("differences",), ("tally",), ("put", "--second-reader", READER))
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


def test_the_differences_command(data, capsys):
    codes, folder = drawn(data), folder_of(data)
    write_marks(folder / "marks-owner.csv", codes, {codes[4]: {"wrong": "x", "brand": "other_brand", "note": "לא"}})
    write_marks(folder / "marks-agent.csv", codes, {codes[4]: {"style": "x"}, codes[9]: {"brand": "none"}})
    capsys.readouterr()
    assert names(data, "read", "differences", run_dir(data)) == 0
    settled = folder / "marks-settled.csv"
    assert capsys.readouterr().out.splitlines()[:7] == [
        "2 of 200 rows marked apart",
        f"row 5, {codes[4]}", "  owner: brand other_brand; wrong; note 'לא'", "  agent: brand right; style",
        f"row 10, {codes[9]}", "  owner: brand right", "  agent: brand none"]
    assert settled.read_bytes() == "\ufeff".encode() + marks_template(codes, [codes[4], codes[9]]).encode()
    settled.write_bytes(b"settled\n")
    assert names(data, "read", "differences", run_dir(data)) == 0
    assert f"{settled}: there already, left as it is" in capsys.readouterr().out
    assert settled.read_bytes() == b"settled\n"


def mark(data, wrong: int) -> list[str]:
    """Both readers' and the settled marks files of the shown run's draw: `wrong` rows both marked wrong, and one row
    settled."""
    codes, folder = drawn(data), folder_of(data)
    both = {barcode: {"wrong": "x"} for barcode in codes[:wrong]}
    write_marks(folder / "marks-owner.csv", codes, {**both, codes[-1]: {"style": "x", "note": "as typed"}})
    write_marks(folder / "marks-agent.csv", codes, both)
    write_marks(folder / "marks-settled.csv", codes, only=[codes[-1]])
    return codes


def test_the_tally_command(data, capsys):
    mark(data, 4)
    capsys.readouterr()
    before = files(data)
    assert names(data, "read", "tally", run_dir(data)) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == ("owner: 4 wrong, 0 missing, 0 guess, 1 style, 0 adds_kind; brand: 200 right, 0 common_word, 0 "
                      "other_brand, 0 left_out, 0 invented, 0 none")
    assert out[1].startswith("agent: 4 wrong, 0 missing, 0 guess, 0 style")
    assert out[2].startswith("settled: 4 wrong, 0 missing, 0 guess, 0 style")
    assert out[3:] == ["passed: 4 of 200 settled wrong, 4 at most", STAYS]       # before a put, while it can be changed
    mark(data, 5)
    capsys.readouterr()
    assert names(data, "read", "tally", run_dir(data)) == 0
    assert capsys.readouterr().out.splitlines()[3] == "not passed: 5 of 200 settled wrong, 4 at most"
    assert set(files(data)) == set(before)                                   # printed alone


def test_the_put_command(data, capsys):
    codes, store, asked = mark(data, 5), MemoryStore(), []

    def archive(environ, local_env):
        asked.append((environ, local_env, capsys.readouterr().out))
        return store

    put = ("read", "put", run_dir(data), "--second-reader", READER)
    assert names(data, *put, archive=archive) == 0                           # a failed read is put like a passed one
    key = f"names/reads/2026-12-02/{SHOWN_RUN}.json"
    assert list(store.objects) == [key] and f"put {key}, locked" in capsys.readouterr().out
    folder = folder_of(data)
    facts = dict(run_id=SHOWN_RUN, run_day=date(2026, 12, 2), brands_run=BRANDS_RUN, second_reader=READER, made=LATER,
                 readings_sha256=hashlib.sha256((run_dir(data) / "readings.jsonl").read_bytes()).hexdigest())
    marks = [folder / f"marks-{name}.csv" for name in ("owner", "agent", "settled")]
    assert store.objects[key].body == marks_body(codes, *marks, **facts)
    ((environ, local_env, said),) = asked
    assert environ == {} and local_env == data.parent / "scripts" / "local.env"
    # before the archive is asked: the tally, and that the notes go in as typed and stay
    assert "not passed: 5 of 200 settled wrong" in said and STAYS in said
    assert names(data, *put, archive=archive) == 1
    assert "already: a run's read is put once; nothing was put" in capsys.readouterr().err
    assert len(store.objects) == 1


def test_put_reads_the_marks_before_the_archive_is_asked(data, capsys):
    codes = mark(data, 0)
    write_marks(folder_of(data) / "marks-agent.csv", codes, {codes[7]: {"brand": ""}})
    capsys.readouterr()
    assert names(data, "read", "put", run_dir(data), "--second-reader", READER) == 1      # `nowhere` would raise
    assert f"row 8 ({codes[7]}) has no brand mark" in capsys.readouterr().err
    for given in ((), ("--second-reader", ""), ("--second-reader", "  ")):             # named, or nothing is put
        with pytest.raises(SystemExit) as stopped:
            names(data, "read", "put", run_dir(data), *given)
        assert stopped.value.code == 2 and "--second-reader" in capsys.readouterr().err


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
    for name in ("owner", "agent"):
        write_marks(folder_of(data) / f"marks-{name}.csv", codes)
    (folder_of(data) / "marks-owner.csv").unlink()
    shown, brands = run_dir(data), run_dir(data, BRANDS_RUN)
    assert names(data, "read", "page", shown) == 0
    write_marks(folder_of(data) / "marks-owner.csv", codes)
    for argv in (("read", "data", shown), ("read", "differences", shown), ("review", "page", shown, brands),
                 ("review", "template", shown, brands)):
        assert names(data, *argv) == 0
    assert renamed == ["draw.json", "read.html", "marks-owner.csv", "read-data.json", "marks-settled.csv",
                       "review.html", "review.csv"]
