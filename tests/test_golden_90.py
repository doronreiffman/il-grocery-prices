"""The golden 90 days end to end (docs/shopper-site.md, "Testing"; the plan's Task 25): the history of
tests/shopper_golden.py, 1 January to 30 April 2026 at the five chains with Shufersal and Carrefour each a chain of two
formats (Shufersal of three from 2 April, when Universe's stores open), built a day at a time through the real code,
once a module (the plan's "Deviations" give the time). The expected values are worked by hand in
tests/shopper_golden.py's docstring, which names each one.

The run is the site run's: `build_site` for every day from the first forecast day (30 January) to 30 April at 12:33
Israel time, freezing and scoring through the archive's freezer over a MemoryArchive whose S3 clock gives the run's
time and 7 seconds, every build given the same code fingerprint and run ids ending 0000 (`fixed_provenance`). The
module's run is made with the process's zone set to Asia/Jerusalem; the determinism test, the last one here, runs the
same days again in a process of its own under TZ=UTC.

The outputs are pinned (tests/golden/golden-90.sha256, `shopper_golden.manifest`): each built day's written files, and
every file the run leaves on the site and in the scoring summaries, so a change that moves any byte of them fails here
(the plan's Task 25a proves its speed-ups by it). A change meant to move them pins them anew:
`GOLDEN_90_REPIN=1 $PY -m pytest tests/test_golden_90.py -k pinned`, the reason in its commit.
"""
import csv
import gzip
import hashlib
import io
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from html import unescape
from pathlib import Path

import pytest

from basket.archive import MemoryArchive
from basket.chains import SLUGS
from shopper.columns import COLUMNS
from shopper.forecast import forecasts
from shopper.freeze import cutoff
from shopper.history import load
from shopper.record import gate
from shopper.score import read_summary
from shopper_golden import (DAYS, F3_DAY, FINGERPRINT, G1, G2, G3, G4, G5, G6, KEEP, U1, U2, U3, U4, U5, U6, U7, U8, U9,
                            U10, U11, U12, U13, UNIVERSE_CODES, build_day, day_of, exact_digests, fixed_provenance,
                            manifest, run)

TESTS = Path(__file__).parent
ROOT = TESTS.parent
PIN = TESTS / "golden" / "golden-90.sha256"
OTHER_RUN_SECONDS = 1800      # the second run's limit: it takes as long as the module's own, about 4 minutes


@contextmanager
def zone(name: str):
    """The process's local time zone set to `name` while inside (`time.tzset`), then back."""
    old = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if old is None:
            del os.environ["TZ"]
        else:
            os.environ["TZ"] = old
        time.tzset()


@pytest.fixture(scope="module")
def golden(tmp_path_factory):
    """The module's run, made with the process's zone set to Asia/Jerusalem."""
    with zone("Asia/Jerusalem"):
        return run(tmp_path_factory.mktemp("golden-90") / "run")


def _text(markup: str) -> str:
    """Markup as its words: tags dropped, entities read, spaces collapsed."""
    return " ".join(unescape(re.sub(r"<[^>]+>", "", markup)).split())


def _section(page: str, column: str) -> str:
    """A column's section of a page, its SVGs left out: on a product page the chart's four drawings, its key and its
    table kept."""
    found = re.search(rf'<section data-column="{column}"[^>]*>.*?</section>', page, re.S)
    assert found, column
    return re.sub(r"<svg.*?</svg>", "", found.group(0), flags=re.S)


def _front_rows(page: str) -> list[tuple[str, str]]:
    """A store page's rows: each one's barcode and its cells' words."""
    row = r'<tr data-column="[^"]+"[^>]*><th scope="row" role="rowheader"><a href="\.\./p/([^"]+)\.html">(.*?)</tr>'
    return [(code, _text(cells)) for code, cells in re.findall(row, page)]


def _fronts(golden, n: int) -> dict[str, list[str]]:
    """Day n's store pages' rows by store type, each a barcode, the store types with none left out."""
    found = {column.key: [code for code, _ in _front_rows(golden.page(n, f"store/{column.key}.html"))]
             for column in COLUMNS}
    return {key: rows for key, rows in found.items() if rows}


def _lede(page: str) -> str:
    return _text(re.search(r'<p class="lede">(.*?)</p>', page).group(1))


def _csv(body: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(gzip.decompress(body).decode())))


def _rows(golden, kind: str, n: int) -> dict[tuple[str, str], dict]:
    """Day n's forecasts or scores file as published, its rows by (column, barcode)."""
    rows = _csv((golden.site / kind / f"{day_of(n).isoformat()}.csv.gz").read_bytes())
    return {(row["column"], row["barcode"]): row for row in rows}


def _summaries(golden) -> list:
    return [read_summary(path.read_bytes())
            for path in sorted((golden.data / "tables" / "scored").glob("date=*/summary.json"))]


# ---- the pages: the store types' front pages, the product pages' verdicts, the holes ----

G3_STORY = ("At Shufersal Sheli: DEAL · ₪3.00 off", "Usually ₪10.90, sales included (74 days tracked).",
            "Lowest in the 74 days before this sale.", "On sale on 0 of the 74 days before today.")


def test_the_golden_pages_windows_and_gaps(golden):
    # G3 on 16 March (day 75), its 7.90 promotion's first day: the one deal on any store page, on Sheli's, ₪3.00 off
    # its usual ₪10.90, sales included, over its 74 days tracked, and its story; Deal lists G3 at 9.90 with no
    # promotion and has no row
    assert _fronts(golden, 75) == {"shufersal-sheli": [G3]}
    index = golden.page(75, "store/shufersal-sheli.html")
    (_, row), = _front_rows(index)
    assert "DEAL · ₪3.00 off" in row and "₪7.90" in row and "₪10.90" in row and "At " not in row
    assert _lede(index) == (
        "At Shufersal Sheli today: 1 of 1 products on sale is actually a deal. Based on 74 days of prices.")
    assert ('<p class="lede">At Shufersal Sheli today: <b>1 of 1</b> products on sale is actually a deal. Based on '
            '74 days of prices.</p>') in index                   # q78: Sheli's days 1 to 74, each read
    story = re.search(r"<h3>One of today's deals</h3>(.*?)<p>Today ", index).group(1)
    assert [_text(said) for said in re.findall(r"<p[^>]*>(.*?)</p>", story)][1:] == list(G3_STORY)
    assert f'href="../p/{G3}.html"' in story
    assert ("Today Shufersal Sheli lists 1 promotion carried by at least half its stores, on 1 product. 1 of those "
            "products is counted above: the one this page could check.") in _text(index)
    page = golden.page(75, f"p/{G3}.html")
    sheli, deal = _text(_section(page, "shufersal-sheli")), _text(_section(page, "shufersal-deal"))
    for said in ("At Shufersal Sheli: DEAL · ₪3.00 off", "Usually ₪10.90, sales included (74 days tracked).",
                 "Lowest in the 74 days before this sale.", "On sale on 0 of the 74 days before today."):
        assert said in sheli, said
    assert "No sale today" in deal and "Listed price ₪9.90, before promotions" in deal and "Deal price" not in deal
    # the site look's label (Task 8): the deal on its green label in the shade of ₪3.00, today's price as on a shelf
    # edge and the product's barcode, the chart, then the two facts; no sale at Deal on a plain label with its price
    marked = _section(page, "shufersal-sheli")
    assert ('<div class="tag deal-2"><div class="say"><p class="verdict">At Shufersal Sheli: <b>DEAL · ₪3.00 off</b>'
            '</p><p class="reason">Usually ₪10.90, sales included (74 days tracked).</p></div><div class="pay">'
            '<p class="price">Price today: <b><i>₪</i>7<sup>.90</sup></b></p><div class="code" aria-hidden="true">'
            f'<small>{G3}</small></div></div></div><div class="history">') in marked
    assert ('<p class="fact">Lowest in the 74 days before this sale.</p><p class="fact">On sale on 0 of the 74 days '
            'before today.</p><details>') in marked
    assert ('<div class="tag none"><div class="say"><p class="verdict">No sale today</p></div><div class="pay">'
            '<p class="price">Price today: <b><i>₪</i>9<sup>.90</sup></b></p>') in _section(page, "shufersal-deal")
    assert page.count('<path id="ean" ') == 1 and page.count('<use href="#ean"/>') == page.count('<div class="tag ')
    # G1 on the last day (30 April) at Osher Ad, a whole chain with a record every day: no sale today, last this low the
    # day before, and its sale days counted, the last sale's end and price said
    osher = _text(_section(golden.page(DAYS, f"p/{G1}.html"), "osherad"))
    for said in ("No sale today", "Last this low: 29 April, at ₪5.00.",
                 "On sale on 31 of the 90 days before today. The last sale ended 26 April, at ₪3.90."):
        assert said in osher, said
    assert ('<p class="fact">Last this low: 29 April, at ₪5.00.</p><p class="fact">On sale on 31 of the 90 days '
            'before today. The last sale ended 26 April, at ₪3.90.</p>') in _section(golden.page(DAYS, f"p/{G1}.html"),
                                                                                  "osherad")
    # G4 at Rami Levy alone, weighed: "2 for ₪100" stored as 1.5 for ₪75.00, ₪50.00 a kilogram; its chain's holes of 9
    # and 10 February skipped in every window
    assert _fronts(golden, 85) == {"ramilevy": [G4], "shufersal-sheli": [G3]}
    rami = dict(_front_rows(golden.page(85, "store/ramilevy.html")))[G4]
    for said in ("DEAL · ₪19.90 off a kilogram", "When you buy 1.5 kilograms", "₪50.00 a kilogram", "₪69.90 a kilogram"):
        assert said in rami, said
    section = _text(_section(golden.page(85, f"p/{G4}.html"), "ramilevy"))
    assert "At Rami Levy: DEAL · ₪19.90 off a kilogram" in section
    assert "Usually ₪69.90 a kilogram, sales included (82 days tracked)." in section
    marked = _section(golden.page(85, f"p/{G4}.html"), "ramilevy")
    assert '<p class="verdict">At Rami Levy: <b>DEAL · ₪19.90 off a kilogram</b></p>' in marked
    assert '<p class="price">Price today: <b><i>₪</i>50<sup>.00</sup></b><small> a kilogram</small></p>' in marked
    assert "Price today: ₪50.00 a kilogram" in section
    # G5 on 9 April (day 99): on promotion at Deal alone, carried by store 21 alone that day, half Deal's two counted
    # stores, so listed across Deal; at ₪4.50 it equals Deal's 90-day low, so the old rule listed none, but its usual
    # price is ₪6.00, so it is a deal and on Deal's store page
    page = golden.page(99, f"p/{G5}.html")
    deal, sheli = _text(_section(page, "shufersal-deal")), _text(_section(page, "shufersal-sheli"))
    assert "Deal price ₪4.50 per unit" in deal and "at some stores" not in deal
    assert "At Shufersal Deal: DEAL · ₪1.50 off" in deal
    assert "Last this low before this sale: 13 February, at ₪4.50." in deal       # its sale starts today: q78
    assert "Deal price" not in sheli and "No sale today" in sheli
    assert _fronts(golden, 99) == {"shufersal-deal": [G5], "shufersal-sheli": [G3]}
    (_, row), = _front_rows(golden.page(99, "store/shufersal-deal.html"))
    assert all(said in row for said in ("DEAL · ₪1.50 off", "₪4.50", "₪6.00")) and "At " not in row, row
    # Deal's holes of 19 and 20 February (days 50 and 51): Deal's files missing, Sheli's and Yesh Chesed's there. On 19
    # February every store type with a record lists its G1 deal, ₪1.10 off; Deal says it has too few files and lists
    # none; G1's Deal section has too few files and no price
    listing = ("carrefour-city", "carrefour-market", "osherad", "ramilevy", "shufersal-sheli", "yochananof")
    assert _fronts(golden, 50) == {key: [G1] for key in listing}
    for key in listing:
        (_, row), = _front_rows(golden.page(50, f"store/{key}.html"))
        assert "DEAL · ₪1.10 off" in row, key
    deal_store = golden.page(50, "store/shufersal-deal.html")
    assert _lede(deal_store) == "too few files today: 0 of 2 stores" and "No deals to show." in deal_store
    page = golden.page(50, f"p/{G1}.html")
    assert "too few files today: 0 of 2 stores" in _text(_section(page, "shufersal-deal"))
    assert ('<h2>Shufersal Deal</h2><p class="few">too few files today: 0 of 2 stores</p>'
            '<div class="history">') in _section(page, "shufersal-deal")
    assert "Listed price" not in _text(_section(page, "shufersal-deal"))
    assert "Listed price ₪5.00, before promotions" in _text(_section(page, "shufersal-sheli"))
    for n in (50, 51):
        columns = json.loads((golden.site / "site-days" / f"{day_of(n).isoformat()}.json").read_text())["columns"]
        assert {key: (columns[key]["record"], columns[key]["hole"], columns[key]["with_file"])
                for key in ("shufersal-deal", "shufersal-sheli")} == {
            "shufersal-deal": (False, True, 0), "shufersal-sheli": (True, False, 2)}
    days = re.search(r'<table class="days">.*?</table>', (golden.site / "record.html").read_text(), re.S).group(0)
    shown = {name: cells for name, cells in
             ((_text(head), [_text(cell) for cell in re.findall(r"<td>(.*?)</td>", cells)])
              for head, cells in re.findall(r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', days))}
    assert shown["Shufersal Deal"] == ["89", "19 to 20 February 2026", "none", "none"]
    assert shown["Rami Levy"] == ["89", "9 to 10 February 2026", "none", "none"]
    assert shown["Shufersal Sheli"] == ["91", "none", "none", "none"]
    assert shown["Shufersal Express"] == ["0", "30 January to 30 April 2026", "none", "none"]   # no store: a hole
    # Shufersal Universe on the last day, 27 days tracked from 2 April: each verdict's or no-verdict's words
    universe = {U1: "It's been ₪9.90 or less on 27 of the 27 days tracked.",
                U2: ("On sale on 10 of the 27 days before today. The last sale before this one ended 11 April, at "
                     "₪6.90."),
                U5: "New today: no price history yet.", U6: "Only ₪0.99 below its usual ₪5.00 (27 days tracked).",
                U7: "DEAL · ₪1.00 off", U8: "2 for ₪9.00", U9: "On sale at some stores only",
                U10: "On sale, but the sale price could not be read",
                U13: "DEAL · ₪2.00 off",
                U11: "DEAL · ₪1.00 off",
                U12: "The sale price is no lower than the regular price."}
    for code, said in universe.items():
        assert said in _text(_section(golden.page(DAYS, f"p/{code}.html"), "shufersal-universe")), (code, said)
    # "Last this low" before this sale (q78), worked in tests/shopper_golden.py: G3 at Sheli on 30 April, on sale on the
    # 45 days before it, none of the 45 before them at or below ₪7.90; G1 at Osher Ad on 19 February and U2 on 30
    # April, last this low the last sale's own end, as "How often" says it; U3's sale runs across 20 April, Universe's
    # promotion hole, which neither ends it nor extends it; U1, on sale on every day tracked, says none
    lows = {(DAYS, G3, "shufersal-sheli"): ("Lowest in the 45 days before this sale.",
                                            "On sale on 45 of the 90 days before today."),
            (50, G1, "osherad"): ("Last this low before this sale: 1 February, at ₪3.90.",
                                  "The last sale before this one ended 1 February, at ₪3.90."),
            (DAYS, U2, "shufersal-universe"): ("Last this low before this sale: 11 April, at ₪6.90.",
                                               "The last sale before this one ended 11 April, at ₪6.90."),
            (DAYS, U3, "shufersal-universe"): ("Lowest in the 13 days before this sale.",
                                               "On sale on 13 of the 26 days before today.")}
    for (n, code, column), said in lows.items():
        part = _text(_section(golden.page(n, f"p/{code}.html"), column))
        assert all(line in part for line in said), (n, code, said)
    always = _text(_section(golden.page(DAYS, f"p/{U1}.html"), "shufersal-universe"))
    assert "Last this low" not in always and "Lowest in" not in always and "On sale on 27 of the 27 days" in always
    # an unread sale price: its line on a plain label, whose price part holds the barcode alone, no price today
    unread = _section(golden.page(DAYS, f"p/{U10}.html"), "shufersal-universe")
    assert ('<div class="tag none"><div class="say"><p class="verdict">On sale, but the sale price could not be read</p>'
            '</div><div class="pay"><div class="code" aria-hidden="true">'
            f'<small>{U10}</small></div></div></div>') in unread
    assert "Price today" not in unread
    # U13, "the second at 50% off" (q101), is judged as the whole deal, one at ₪8.00 and one at ₪4.00: "2 for ₪12.00" on
    # its label and in its badge (q71), ₪6.00 each there and in its fold-out, and never the ₪4.00 the second one costs;
    # its past days on the deal are at ₪6.00 too
    page = golden.page(DAYS, f"p/{U13}.html")
    whole, drawn = _section(page, "shufersal-universe"), _drawn(page, "shufersal-universe")
    assert ('<div class="tag deal-1"><div class="say"><p class="verdict">At Shufersal Universe: <b>DEAL · ₪2.00 off</b>'
            '</p><p class="reason">Usually ₪8.00, sales included (27 days tracked).</p>') in whole
    for said in ("2 for ₪12.00", "Price today: ₪6.00", "Lowest in the 24 days before this sale.",
                 "On sale on 3 of the 27 days before today.", "Deal price ₪6.00 per unit, buy 2"):
        assert said in _text(whole), said
    badge = re.search(r'<a data-column="shufersal-universe"[^>]*>(.*?)</a>', page).group(1)
    assert all(said in _text(badge) for said in ("₪6.00", "2 for ₪12.00", "DEAL · ₪2.00 off"))
    assert "The last sale" not in _text(whole) and "price not read" not in whole and "4.00" not in drawn
    # U11, sold at one store of three, is judged by its price (q99): a deal on the green label with its reason, and the
    # line under it saying how few stores sell it, as its fold-out counts them, which says too when it was last listed
    # across Universe; its badge names no store. U12 (S9, q79, the owner's ruling after the build): a sale at the listed
    # price is NO DEAL on the yellow label with its reason, its price today and the rest of its part kept
    sells = "<p>Only 1 of 3 Shufersal Universe stores sells it.</p>"
    for code, shade, verdict_, reason, few, price, said in (
            (U11, "deal-1", "DEAL · ₪1.00 off", "Usually ₪5.00, sales included (27 days tracked).", sells, "4.00",
             ("Lowest in the 27 days before this sale.", "1 of 3 list it",
              "last seen listed across Shufersal Universe on 29 April 2026")),
            (U12, "no-deal", "NO DEAL", "The sale price is no lower than the regular price.", "", "6.50",
             ("Last this low before this sale: 29 April, at ₪6.50.", "3 of 3 list it"))):
        page = golden.page(DAYS, f"p/{code}.html")
        section = _section(page, "shufersal-universe")
        assert (f'<div class="tag {shade}"><div class="say"><p class="verdict">At Shufersal Universe: <b>{verdict_}</b>'
                f'</p><p class="reason">{reason}</p>{few}</div>') in section, code
        for line in (f"Price today: ₪{price}", "On sale on 0 of the 27 days before today.", *said):
            assert line in _text(section), (code, line)
        assert page.count("stores sells it") == bool(few), code
    # Universe's store page on the last day: its deals passing the bar by saving, then barcode (U4 under the bar, U11
    # sold at one store of three), and the headline counting them and U11 (q99)
    store = golden.page(DAYS, "store/shufersal-universe.html")
    assert [code for code, _ in _front_rows(store)] == [U2, U3, U13, U8, U7]
    rows = dict(_front_rows(store))                                              # each sale for two by its total (q71)
    assert "2 for ₪12.00" in rows[U13] and "2 for ₪9.00" in rows[U8] and "When you buy" not in store
    assert _lede(store) == (
        "At Shufersal Universe today: 6 of 9 products on sale are actually deals. Based on 27 days of prices.")
    assert "today: <b>6 of 9</b> products on sale" in store       # q78: days 92 to 119 but 110, its promotion hole
    # the promotions line counts every promotion listed across Universe today, U11's, U12's and U13's with the rest
    assert ("Today Shufersal Universe lists 12 promotions carried by at least half its stores, on 12 products. 9 of "
            "those products are counted above: the ones this page could check.") in (
        _text(store))
    assert re.findall(r'<span class="badge ([^"]+)">([^<]+)</span>', store) == [
        ("deal-1", "DEAL · ₪2.00 off"), ("deal-1", "DEAL · ₪2.00 off"), ("deal-1", "DEAL · ₪2.00 off"),
        ("deal-1", "DEAL · ₪1.50 off"), ("deal-1", "DEAL · ₪1.00 off")]


def _drawn(page: str, column: str) -> str:
    """A column's section of a page whole, its chart's drawings kept (its end, its text alternative)."""
    found = re.search(rf'<section data-column="{column}"[^>]*>.*?</section>', page, re.S)
    assert found, column
    return found.group(0)


def test_the_golden_weighed_marks(golden):
    """q81 (docs/weighed-prices.md, section 4), worked in tests/shopper_golden.py ("30 April (day 120)" and "The
    verdicts"): G4, marked weighed at both Rami Levy stores, says a kilogram after each price of today on 30 April, a
    day with no sale; its earlier prices stay bare (decision 7). U6, marked at 1 of Universe's 3 stores, and G5, at 1
    of Deal's 2 (exactly half), are not sold by weight; nor are U2 and U7, 1 kg packs marked 0."""
    page = golden.page(DAYS, f"p/{G4}.html")
    rami, drawn = _section(page, "ramilevy"), _drawn(page, "ramilevy")
    assert '<p class="price">Price today: <b><i>₪</i>69<sup>.90</sup></b><small> a kilogram</small></p>' in rami
    assert "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files" in _text(rami)
    badge = re.search(r'<a data-column="ramilevy"[^>]*>(.*?)</a>', page).group(1)
    assert "Rami Levy · ₪69.90 a kilogram · no sale today" == _text(badge)
    assert re.search(r'>₪69\.90</text><text x="12" y="\d+">a kilogram</text><text class="end"', drawn)
    assert "<td>₪69.90<small>a kilogram</small></td>" in rami
    assert 'aria-label="Price chart: lowest ₪50.00, highest ₪69.90, today ₪69.90 a kilogram."' in drawn
    assert "Last this low: 29 April, at ₪69.90." in _text(rami)                                   # decision 7
    assert "On sale on 14 of the 88 days before today. The last sale ended 8 April, at ₪50.00." in _text(rami)
    for code, column in ((U6, "shufersal-universe"), (U2, "shufersal-universe"), (U7, "shufersal-universe"),
                         (G5, "shufersal-deal")):
        assert "kilogram" not in _drawn(golden.page(DAYS, f"p/{code}.html"), column), code  # 1 of 3; 1 kg packs; 1 of 2


def test_the_golden_root_is_the_picker(golden):
    """Store first (q33): on every day kept and on the last, `index.html` is the picker, its nine links each to a store
    type's front page the day's build wrote, and lists no deal; every page carries the one script. Each label carries
    the M of its store page's headline, the site-day file's `checked` (q40, the owner's word of 2026-11-22), and the
    name alone where the headline states none; on the last day Shufersal Universe's nine (U1, U2, U3, U6, U7, U8, U11,
    U12 and U13: a promotion counting that day and a listed price on 27 or 28 of the 30 days before, U11's a deal at one
    store of three, off the list (q99), U12's at its listed price a NO DEAL by S9, q79, and U13's a deal on a further
    item, read as the whole deal (q101), all in M; U4 listed on 5 of them and U5 on none, U9's promotion at one store of
    three, not wide, and U10's ₪6.50, twice its ₪3.00 or more), Sheli's one (G3's), and Shufersal Express, a hole every
    day, its name alone; the label's words "on sale today", one and many alike (q79)."""
    for n in (*KEEP, DAYS):
        root = golden.page(n, "index.html")
        assert '<section id="pick" data-page="root">' in root and "<tr" not in root and "<table" not in root
        links = re.findall(r'<li><a href="(store/[^"]+)">', root)
        assert sorted(links) == sorted(f"store/{column.key}.html" for column in COLUMNS)
        for link in links:
            page = golden.page(n, link)
            assert page.count("<script") == 1 and '<script src="../search.js" defer></script>' in page
        assert root.count("<script") == 1 and '<script src="search.js" defer></script>' in root
        columns = json.loads((golden.site / "site-days" / f"{day_of(n).isoformat()}.json").read_text())["columns"]
        labels = dict(re.findall(r'<li><a href="store/([^"]+)\.html">(.*?)</a></li>', root))
        for column in COLUMNS:
            checked = columns[column.key]["front"]["checked"]
            store = _text(golden.page(n, f"store/{column.key}.html"))
            said = re.search(r" of ([\d,]+) products on sale (?:is|are) actually", store)
            figure = re.search(r"<b>([\d,]+)</b>", labels[column.key])
            assert (figure and figure.group(1)) == (said and said.group(1)), (n, column.key)
            assert figure is None or figure.group(1) == f"{checked:,}", (n, column.key)
    root = golden.page(DAYS, "index.html")
    labels = dict(re.findall(r'<li><a href="store/([^"]+)\.html">(.*?)</a></li>', root))
    assert labels["shufersal-universe"] == "Shufersal Universe <small><b>9</b> on sale today</small>"
    assert labels["shufersal-sheli"] == "Shufersal Sheli <small><b>1</b> on sale today</small>"
    assert labels["shufersal-express"] == "Shufersal Express"


# ---- the verdicts (S0 to S8) and the front list, by hand ----

def _found(found) -> tuple:
    """A verdict's figures as the docstring works them: the call, the usual price, the saving, the shade, the priced and
    the tracked days, last this low and the last sale (each its day and price), and the days on sale."""
    low, sale = found.last_low, found.last_sale
    return (found.call, found.usual, found.saving, found.shade, len(found.priced), len(found.days),
            None if low is None else (low.day, low.price), sum(day.on_sale for day in found.days),
            None if sale is None else (sale.day, sale.price))


def test_the_golden_verdicts(golden):
    """The verdicts worked by hand in tests/shopper_golden.py's docstring ("The verdicts"), each from its day's history
    as the build loads it."""
    # imported here, so that the module's other tests ran while shopper.verdict did not yet exist (the plan's Task 1)
    from shopper.verdict import DealRow, checked, counted_deal, front_list, on_list, passes_bar, verdict
    D, n = Decimal, day_of
    histories = {}

    def judged(day: int, column: str, code: str):
        if day not in histories:
            history = load(golden.data / "tables", n(day), SLUGS)
            histories[day] = history, {(pair.column, pair.code): pair for pair in history.pairs()}
        history, pairs = histories[day]
        pair = pairs.get((column, code))
        return verdict(pair, column, history.column_days, n(day)), pair, history.column_days

    expected = {
        (75, "shufersal-sheli", G3): ("deal", D("10.90"), D("3.00"), "deal-2", 74, 74, None, 0, None),
        (120, "shufersal-sheli", G3): ("deal", D("10.90"), D("3.00"), "deal-2", 90, 90, None, 45, None),
        (85, "ramilevy", G4): ("deal", D("69.90"), D("19.90"), "deal-3", 82, 82, None, 0, None),
        (99, "shufersal-deal", G5): ("deal", D("6.00"), D("1.50"), "deal-1", 88, 88, (n(44), D("4.50")), 0, None),
        (99, "shufersal-sheli", G5): ("no_sale", None, None, None, 90, 90, (n(98), D("6.50")), 0, None),
        (120, "osherad", G1): ("no_sale", None, None, None, 90, 90, (n(119), D("5.00")), 31, (n(116), D("3.90"))),
        (50, "osherad", G1): ("deal", D("5.00"), D("1.10"), "deal-1", 49, 49, (n(32), D("3.90")), 17,
                              (n(32), D("3.90"))),
        (50, "shufersal-deal", G1): ("too_few", None, None, None, 49, 49, None, 17, None),
    }
    universe = {
        U1: ("no_deal", D("9.90"), D("0.00"), None, 27, 27, None, 27, None),
        U2: ("deal", D("8.90"), D("2.00"), "deal-1", 27, 27, (n(101), D("6.90")), 10, (n(101), D("6.90"))),
        U3: ("deal", D("9.90"), D("2.00"), "deal-1", 26, 26, None, 13, None),
        U4: ("deal", D("4.50"), D("1.30"), "deal-1", 5, 5, None, 0, None),
        U5: ("new", None, None, None, 0, 0, None, 0, None),
        U6: ("no_deal", D("5.00"), D("0.99"), None, 27, 27, None, 0, None),
        U7: ("deal", D("5.00"), D("1.00"), "deal-1", 27, 27, None, 0, None),
        U8: ("deal", D("6.00"), D("1.50"), "deal-1", 27, 27, None, 0, None),
        U9: ("some_stores", None, None, None, 27, 27, (n(119), D("7.00")), 0, None),
        U10: ("price_unread", None, None, None, 27, 27, None, 0, None),          # no price today: no last this low
        U11: ("deal", D("5.00"), D("1.00"), "deal-1", 27, 27, None, 0, None),     # q99: 1 of 3 stores list it today
        U12: ("same_price", None, None, None, 27, 27, (n(119), D("6.50")), 0, None),   # S9: at its listed price
        U13: ("deal", D("8.00"), D("2.00"), "deal-1", 27, 27, None, 3, None),     # q101: 2 for 12.00, since day 117
    }
    expected |= {(DAYS, "shufersal-universe", code): figures for code, figures in universe.items()}
    found = {key: judged(*key)[0] for key in expected}
    assert {key: _found(verdict_) for key, verdict_ in found.items()} == expected
    # today's prices, as shown: S3's when a promotion counts, else the listed price; none on a hole or a sale unread
    assert {key: str(found[key].today_price) for key in [(120, "osherad", G1), (99, "shufersal-sheli", G5),
                                                         (85, "ramilevy", G4)]} == {
        (120, "osherad", G1): "5.00", (99, "shufersal-sheli", G5): "6.50", (85, "ramilevy", G4): "50.00"}
    assert found[(50, "shufersal-deal", G1)].today_price is None
    assert str(found[(DAYS, "shufersal-universe", U1)].saving) == "0.00"
    assert found[(DAYS, "shufersal-universe", U8)].struct["buy"] == Decimal("2")
    assert found[(DAYS, "shufersal-universe", U5)].today_price == Decimal("5.00")
    assert found[(DAYS, "shufersal-universe", U10)].on_sale_today is True       # on sale, its price unread
    assert found[(DAYS, "shufersal-universe", U10)].today_price is None         # and so no price today
    whole = found[(DAYS, "shufersal-universe", U13)]                             # q101: 8.00 + 4.00 for 2
    assert (whole.on_sale_today, whole.today_price, whole.struct["buy"]) == (True, D("6.00"), D("2"))
    assert [day.day for day in whole.days if day.price == D("6.00")] == [n(117), n(118), n(119)]
    assert found[(DAYS, "shufersal-universe", U9)].on_sale_today is False       # at some stores only
    assert [str(found[(DAYS, "shufersal-universe", code)].today_price) for code in (U11, U12)] == ["4.00", "6.50"]
    # S6 before this sale (q78): the tracked days S6 looks at, as the docstring works them, every tracked day with no
    # sale today or a sale starting today; where this sale runs into today, last this low is the last sale's end
    before = {(75, "shufersal-sheli", G3): 74, (120, "shufersal-sheli", G3): 45, (85, "ramilevy", G4): 82,
              (99, "shufersal-deal", G5): 88, (99, "shufersal-sheli", G5): 90, (120, "osherad", G1): 90,
              (50, "osherad", G1): 46}
    before |= {(DAYS, "shufersal-universe", code): days
               for code, days in {U1: 0, U2: 24, U3: 13, U4: 5, U6: 27, U7: 27, U8: 27, U11: 27, U12: 27,
                                  U13: 24}.items()}
    assert {key: len(found[key].days_before_sale) for key in before} == before
    for key in ((50, "osherad", G1), (DAYS, "shufersal-universe", U2)):
        assert found[key].last_low == found[key].last_sale, key
    # the front list at Universe on day 120: the deals passing the bar, by saving, then barcode; U4 fails the bar, and
    # U11, which one store of three lists, is counted and not listed (q99)
    rows, counted, held = [], [], []
    for code in UNIVERSE_CODES:
        verdict_, pair, column_days = judged(DAYS, "shufersal-universe", code)
        if on_list(verdict_, pair, column_days, n(DAYS)):
            rows.append(DealRow("shufersal-universe", code, code, verdict_))
        if counted_deal(verdict_, pair, column_days, n(DAYS)):
            counted.append(code)
        if checked(verdict_, pair, column_days, n(DAYS)):
            held.append(code)
    assert not passes_bar(judged(DAYS, "shufersal-universe", U4)[1], judged(DAYS, "shufersal-universe", U4)[2], n(DAYS))
    assert [row.code for row in front_list(rows)] == [U2, U3, U13, U8, U7]
    assert counted == [U2, U3, U7, U8, U11, U13]                               # N = 6
    assert held == [U1, U2, U3, U6, U7, U8, U11, U12, U13]                     # M = 9
    # U11 and U12 pass the bar: U12 a NO DEAL by S9, in M and never in N (q79, the owner's ruling after the build)
    # and so does U13, a deal on a further item, in both: read as the whole deal (q101)
    assert all(passes_bar(*judged(DAYS, "shufersal-universe", code)[1:], n(DAYS)) for code in (U11, U12, U13))
    assert {code: found[(DAYS, "shufersal-universe", code)].sold_at for code in universe} == {
        code: (1, 3) if code == U11 else None for code in universe}


# ---- the forecasts, the baselines and the scores, by hand ----

def _forecast(p, a, b, says, since, n, origin):
    return {"p_model": p, "p_a": a, "p_b": b, "b_says": says, "days_since": since, "n": n, "a_from": origin}


FIELDS = ("p_model", "p_a", "p_b", "b_says", "days_since", "n", "a_from")
ALONE = ("carrefour-city", "carrefour-market", "osherad", "yochananof")   # G1, G2 and G6 each, no hole


def test_the_golden_forecasts_baselines_and_scores(golden):
    # forecasts start on a column's 30th day of records: none on 29 January, 19 rows on 30 January
    tables = golden.data / "tables"
    assert forecasts(load(tables, day_of(29), SLUGS), day_of(29)) == []
    first = _rows(golden, "forecasts", 30)
    assert len(first) == 19 and (("osherad", G1) not in first)     # G1 on its promotion that day: no forecast
    assert {key[0] for key in first} == {*ALONE, "ramilevy", "shufersal-sheli", "shufersal-deal"}
    for column in ALONE:     # A and B from the column: G2 has 16 closed days, under 20
        assert {field: first[(column, G2)][field] for field in FIELDS} == _forecast(
            "0.148816", "0.219512", "0.219512", "0", "", "16", "column")
    # 1 March (day 60), every column's rows
    rows = _rows(golden, "forecasts", 60)
    expected = {}
    for column in ALONE:
        expected[(column, G1)] = _forecast("1.000000", "1.000000", "1.000000", "1", "7", "32", "pair")
        for code in (G2, G6):
            expected[(column, code)] = _forecast("0.016447", "0.000000", "0.163636", "0", "", "46", "pair")
    expected[("ramilevy", G1)] = _forecast("1.000000", "1.000000", "1.000000", "1", "7", "30", "pair")
    for code in (G2, G4, G6):
        expected[("ramilevy", code)] = _forecast("0.011924", "0.000000", "0.120000", "0", "", "44", "pair")
    for column in ("shufersal-sheli", "shufersal-deal"):
        expected[(column, G1)] = _forecast("1.000000", "1.000000", "1.000000", "1", "7", "32", "pair")
        for code in (G2, G3, G5, G6):
            expected[(column, code)] = _forecast("0.008399", "0.000000", "0.089109", "0", "", "46", "pair")
    assert {key: {field: row[field] for field in FIELDS} for key, row in rows.items()} == expected
    assert {(row["model_version"], row["target_version"], row["n0"], row["code_sha"]) for row in rows.values()} == {
        ("1", "1", "30", FINGERPRINT)}     # Call 19: the golden forecasts pinned to the version name
    scores = _rows(golden, "scores", 60)
    for key, row in scores.items():
        if key[1] == G1:
            assert (row["outcome"], row["holes"], row["first_day"], row["promotion_id"], row["evidence"]) == (
                "1", "0", "2026-03-09", "13", "day and PromotionID")
        else:
            assert (row["outcome"], row["holes"], row["first_day"], row["unscored"]) == ("0", "0", "", "")
    summary = json.loads((tables / "scored" / "date=2026-03-01" / "summary.json").read_text())["by_column"]
    assert summary["carrefour-city"] == {
        "forecasts": 3, "scored": 3, "unscored": 0, "outcome_1": 1, "sq_model": "0.000541007618",
        "sq_a": "0", "sq_b": "0.053553480992",
        "bins": [[2, "0.032894", 0], *([[0, "0", 0]] * 8), [1, "1.000000", 1]]}
    # 15 March (day 74): G3 at Sheli, its last day before the promotion of 16 March, outcome 1 on that day
    row = _rows(golden, "scores", 74)[("shufersal-sheli", G3)]
    assert {field: row[field] for field in FIELDS} == _forecast("0.005464", "0.000000", "0.069767", "0", "", "60",
                                                                "pair")
    assert (row["outcome"], row["first_day"], row["promotion_id"]) == ("1", "2026-03-16", "30")
    assert _rows(golden, "scores", 74)[("shufersal-deal", G3)]["outcome"] == "0"      # Deal's G3: no promotion
    # 16 March (day 75) at Sheli: G3 on promotion, no forecast; the others learn from G3's closed day 61, outcome 1
    rows = {key: row for key, row in _rows(golden, "forecasts", 75).items() if key[0] == "shufersal-sheli"}
    assert {key[1]: {field: row[field] for field in FIELDS} for key, row in rows.items()} == {
        G1: _forecast("1.000000", "1.000000", "1.000000", "1", "1", "40", "pair"),
        **{code: _forecast("0.006647", "0.000000", "0.072519", "0", "", "61", "pair") for code in (G2, G5, G6)}}
    # 31 March (day 90): G5 at Deal, outcome 1 on 9 April, when store 21 alone carries it; at Sheli, outcome 0
    scores = _rows(golden, "scores", 90)
    row = scores[("shufersal-deal", G5)]
    assert {field: row[field] for field in FIELDS} == _forecast("0.003846", "0.000000", "0.057325", "0", "", "74",
                                                                "pair")
    assert (row["outcome"], row["first_day"], row["promotion_id"]) == ("1", "2026-04-09", "50")
    assert scores[("shufersal-sheli", G5)]["outcome"] == "0"
    # a price hole is an outcome hole (B1): Deal's 19 and 20 February in the window of 9 February, Rami Levy's 9 and
    # 10 February in that of 30 January; and no forecast on a hole (Rami Levy on 9 February, Deal on 19 February)
    assert {row["holes"] for key, row in _rows(golden, "scores", 40).items() if key[0] == "shufersal-deal"} == {"2"}
    assert {row["holes"] for key, row in _rows(golden, "scores", 40).items() if key[0] == "shufersal-sheli"} == {"0"}
    assert {row["holes"] for key, row in _rows(golden, "scores", 30).items() if key[0] == "ramilevy"} == {"2"}
    assert not any(key[0] == "ramilevy" for key in _rows(golden, "forecasts", 40))
    assert not any(key[0] == "shufersal-deal" for key in _rows(golden, "forecasts", 50))
    # the scored days: 30 January to 16 April, each day's file scored on its fourteenth day after
    assert [day for day, outcome in golden.outcomes.items() if outcome.scored] == [
        day_of(n) for n in range(44, DAYS + 1)]
    assert [outcome.scored for outcome in golden.outcomes.values() if outcome.scored][0] == [day_of(30)]


# ---- the record page: its intervals and calibration recomputed from the published files ----

def _decimal(value: Fraction, places: int) -> Decimal:
    """Half away from zero, as the record's numbers are given."""
    scaled = math.floor(abs(value) * 10 ** places + Fraction(1, 2))
    return Decimal(-scaled if value < 0 else scaled).scaleb(-places)


def _four(value: Decimal | None, places: int = 4) -> str:
    """As the page shows a record's number: its 12-place figure to `places`, half up; "none" for none."""
    if value is None:
        return "none"
    return str(value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def _quantile(ordered: list[float], q: Fraction) -> float:
    position = q * (len(ordered) - 1)
    below = math.floor(position)
    return ordered[below] + (ordered[below + 1] - ordered[below]) * float(position - below)


def _resampled(days: list[tuple[Fraction, Fraction, Fraction]], seed: int, block: int, draws: int, level: int) -> dict:
    """The moving-block bootstrap as the record page says it is drawn: each draw as many blocks of `block` days as
    cover the days, each block's start floor(random() x the starts), joined and cut to the days."""
    n, rng = len(days), random.Random(seed)
    starts, blocks = n - block + 1, -(-n // block)
    values = [(float(m), float(a), float(b), float(m - a), float(m - b)) for m, a, b in days]
    found = {"model_minus_a": [], "model_minus_b": [], "skill_a": [], "skill_b": []}
    undefined = set()
    for _ in range(draws):
        picked = [math.floor(rng.random() * starts) for _ in range(blocks)]
        series = [values[start + i] for start in picked for i in range(block)][:n]
        m, a, b, minus_a, minus_b = (sum(day[i] for day in series) for i in range(5))
        found["model_minus_a"].append(minus_a / n)
        found["model_minus_b"].append(minus_b / n)
        for name, baseline in (("skill_a", a), ("skill_b", b)):
            if baseline == 0:
                undefined.add(name)
            else:
                found[name].append(1 - m / baseline)
    low, high = Fraction(100 - level, 200), Fraction(100 + level, 200)
    return {name: None if name in undefined else (_quantile(sorted(draws_), low), _quantile(sorted(draws_), high))
            for name, draws_ in found.items()}


def _cell(value: str, spans: dict | None | str, name: str, level: int) -> tuple[str, str]:
    if spans == "too few":
        return value, "too few days"
    span = spans[name]
    return value, "no interval" if span is None else f"{level}%: {span[0]:.4f} to {span[1]:.4f}"


def _period_rows(days: list, seed: int, block: int, draws: int, level: int, least: int) -> list[tuple[str, str]]:
    """A scores row's seven cells (each its figure and its note) over the days' (model, A, B) Brier scores."""
    count = len(days)
    model, a, b = (_decimal(sum(day[i] for day in days) / count, 12) for i in range(3))
    exact = [sum(day[i] for day in days) / count for i in range(3)]
    skills = [None if baseline == 0 else _decimal(1 - exact[0] / baseline, 12) for baseline in exact[1:]]
    spans = "too few" if count < least else _resampled(days, seed, block, draws, level)
    return [(_four(model), ""), (_four(a), ""), (_four(b), ""),
            _cell(_four(model - a), spans, "model_minus_a", level), _cell(_four(model - b), spans, "model_minus_b", level),
            _cell(_four(skills[0]), spans, "skill_a", level), _cell(_four(skills[1]), spans, "skill_b", level)]


def _counts(rows_by_day: dict, days: list[date]) -> list[tuple[str, str]]:
    """A counts row's cells over the days: on time and late, with a scored row, the forecasts, the scored, the
    unscored, and the outcome-1 share as a whole percent, half up."""
    rows = [row for day in days for row in rows_by_day[day]]
    scored = [row for row in rows if row[3] is not None]
    share = _decimal(Fraction(sum(row[3] for row in scored), len(scored)), 12) * 100
    cells = (len(days), 0, sum(1 for day in days if any(row[3] is not None for row in rows_by_day[day])),
             f"{len(rows):,}", f"{len(scored):,}", f"{len(rows) - len(scored):,}",
             f"{share.quantize(Decimal(1), rounding=ROUND_HALF_UP)}%")
    return [(str(cell), "") for cell in cells]


def _page_rows(section: str, table: str) -> dict[str, list[tuple[str, str]]]:
    """A section's scores or counts table, by period: each cell's figure and its note."""
    found = re.search(rf'<table class="{table}">.*?</table>', section, re.S).group(0)
    rows = {}
    for period, cells in re.findall(r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', found):
        parsed = [re.fullmatch(r"([^<]*)(?:<small>(.*)</small>)?", cell).groups()
                  for cell in re.findall(r"<td>(.*?)</td>", cells)]
        rows[period] = [(value, note or "") for value, note in parsed]
    return rows


def test_the_golden_intervals_and_calibration(golden):
    record = (golden.site / "record.html").read_text(encoding="utf-8")
    seed, block, draws, level, least = _printed(record)
    ledger = {}
    for line in (golden.site / "forecasts" / "ledger.csv").read_text().splitlines()[1:]:
        day, _, at = line.split(",")
        ledger[date.fromisoformat(day)] = datetime.fromisoformat(at)
    files = sorted((golden.site / "scores").glob("*.csv.gz"))
    assert len(files) == 77
    # each column's rows by day, each its p, A, B and outcome (None when unscored)
    by_column: dict[str, dict[date, list[tuple[Fraction, Fraction, Fraction, int | None]]]] = {}
    for path in files:
        day = date.fromisoformat(path.name.removesuffix(".csv.gz"))
        assert ledger[day] < cutoff(day)          # every day frozen on time, so every one counts
        for row in _csv(path.read_bytes()):
            by_column.setdefault(row["column"], {}).setdefault(day, []).append(
                (Fraction(row["p_model"]), Fraction(row["p_a"]), Fraction(row["p_b"]),
                 None if row["outcome"] == "" else int(row["outcome"])))
    assert set(by_column) == {*ALONE, "ramilevy", "shufersal-sheli", "shufersal-deal"}
    for column in COLUMNS:
        section = _section(record, column.key)
        if column.key not in by_column:
            assert "No forecast of this column has been scored yet." in section
            continue
        held = {day: [row for row in rows if row[3] is not None] for day, rows in by_column[column.key].items()}
        daily = {day: tuple(sum((row[i] - row[3]) ** 2 for row in rows) / len(rows) for i in range(3))
                 for day, rows in sorted(held.items()) if rows}
        months = {date.fromisoformat(month + "-01").strftime("%B %Y"): month
                  for month in sorted({day.strftime("%Y-%m") for day in held})}
        in_period = {"All": sorted(held), **{name: [day for day in sorted(held) if day.strftime("%Y-%m") == month]
                                             for name, month in months.items()}}
        assert _page_rows(section, "scores") == {
            period: _period_rows([daily[day] for day in days if day in daily], seed, block, draws, level, least)
            for period, days in in_period.items()}
        assert _page_rows(section, "counts") == {period: _counts(by_column[column.key], days)
                                                 for period, days in in_period.items()}
        rows = [row for day in sorted(held) for row in held[day]]
        bins = [[row for row in rows if min(int(row[0] * 10), 9) == index] for index in range(10)]
        shown = [(f"{len(found):,}", _four(_decimal(sum(row[0] for row in found) / len(found), 12), 3),
                  _four(_decimal(Fraction(sum(row[3] for row in found), len(found)), 12), 3)) if found
                 else ("0", "none", "none") for found in bins]
        table = re.search(r'<table class="calibration">.*?</table>', section, re.S).group(0)
        assert [tuple(_text(cell) for cell in re.findall(r"<td>(.*?)</td>", cells))
                for cells in re.findall(r"</th>(<td>.*?)</tr>", table)] == shown
        error = sum(abs(sum(row[0] for row in found) / len(found) - Fraction(sum(row[3] for row in found), len(found)))
                    * len(found) for found in bins if found) / len(rows)
        assert f"<p>Calibration error: {_four(_decimal(error, 12))}.</p>" in section


def _printed(record: str) -> tuple[int, int, int, int, int]:
    """The bootstrap's numbers as the record page prints them: the seed, the block, the draws, the level, the least
    days."""
    block, draws, seed, level, least = re.search(
        r"blocks of (\d+) scored days, ([\d,]+) draws, seed (\d+), (\d+)% intervals; none under (\d+) scored days",
        record).groups()
    return int(seed), int(block), int(draws.replace(",", "")), int(level), int(least)


# ---- the gate's conditions, each failing alone ----

def _held(summary, column: str, **fields):
    return replace(summary, by_column={**summary.by_column, column: replace(summary.by_column[column], **fields)})


def test_the_gates_conditions_each_fail_alone(golden):
    summaries = _summaries(golden)
    assert len(summaries) == 77
    # the golden's own gates on 30 April: closed at every column, its days short of 90
    card = json.loads((golden.site / "site-days" / "2026-04-30.json").read_text())["scorecard"]
    scored = {column.key: 77 for column in COLUMNS} | {"shufersal-deal": 75, "ramilevy": 75,
                                                       "shufersal-express": 0, "shufersal-universe": 0}
    for key, found in card["columns"].items():
        assert found["gate"]["open"] is False and found["gate"]["conditions"]["days"] is False
        assert found["gate"]["reasons"][0] == (f"{scored[key]} scored days of the version in force (model 1, target "
                                               "1) frozen on time; 90 needed")
    # Osher Ad's summaries edited so every condition holds: 91 days (the last 14 again, dated 17 to 30 April), A and B
    # each 0.1 a row above the model, and the bins calibrated (the outcomes 0 at 0, the outcomes 1 at 1)
    key = "osherad"
    extra = [replace(summary, day=summary.day + timedelta(days=14)) for summary in summaries[-14:]]

    def passing(summary):
        held = summary.by_column[key]
        rise = held.scored * Decimal("0.1")
        bins = ((held.scored - held.outcome_1, Decimal(0), 0), *((0, Decimal(0), 0),) * 8,
                (held.outcome_1, Decimal(held.outcome_1), held.outcome_1))
        return _held(summary, key, sq_a=held.sq_model + rise, sq_b=held.sq_model + rise, bins=bins)

    base = [passing(summary) for summary in summaries + extra]
    assert len(base) == 91
    found = gate(base, key)
    assert found.conditions == {"days": True, "brier": True, "calibration": True} and found.open is False
    assert found.reasons == ["every condition holds; the gate opens only on the owner's go, in a later version of this "
                             "site"]
    # each condition failing alone
    alone = {
        "days": base[:89],
        "brier": [_held(summary, key, sq_a=summary.by_column[key].sq_model) for summary in base],
        "calibration": [_held(summary, key, bins=((0, Decimal(0), 0),) * 5 + (
            (summary.by_column[key].scored - summary.by_column[key].outcome_1,
             Decimal("0.5") * (summary.by_column[key].scored - summary.by_column[key].outcome_1), 0),)
            + ((0, Decimal(0), 0),) * 3 + (summary.by_column[key].bins[9],)) for summary in base],
    }
    for failing, edited in alone.items():
        found = gate(edited, key)
        assert found.conditions == {name: name != failing for name in ("days", "brier", "calibration")}, failing
        assert found.open is False


def test_every_golden_product_page_is_under_45_000_bytes(golden):
    """The site look's design test 10 (store-first.md's line): every product page of the golden build, the last day's
    and the kept days', is under 45,000 bytes."""
    sizes = {f"{day_of(DAYS)}/p/{path.name}": path.stat().st_size for path in (golden.site / "p").glob("*.html")}
    for day, kept in golden.kept.items():
        sizes.update({f"{day}/{path}": len(body) for path, body in kept.items() if path.startswith("p/")})
    assert len(sizes) > 16
    largest = max(sizes, key=lambda name: (sizes[name], name))
    assert sizes[largest] < 45_000, (largest, sizes[largest])


# ---- the pinned bytes ----

def test_the_golden_bytes_are_pinned(golden):
    found = manifest(golden)
    if os.environ.get("GOLDEN_90_REPIN") == "1":
        PIN.write_text(found)
        pytest.skip(f"pinned anew: {PIN}")
    pinned = PIN.read_text()
    moved = sorted(set(found.splitlines()) ^ set(pinned.splitlines()), key=lambda line: line[66:])
    assert found == pinned, f"{len(moved)} lines differ from the pinned ones, the first: {moved[:12]}"
    for key, stored in golden.archive.objects.items():     # the site publishes the archive's bytes
        kind, day = key.split("/")[0], key.split("=")[1].split("/")[0]
        assert (golden.site / kind / f"{day}.csv.gz").read_bytes() == stored.body


# ---- F3: day d with and without the later days ----

def test_day_d_is_the_same_with_and_without_later_days(golden, tmp_path):
    """Day 88 (29 March) built again from the state just before its build, with every later day's raw files and
    tables there too (the prices, promotions, items and covered tables of 30 March to 30 April): the same files and
    the same frozen and scored bytes as the day's build had without them."""
    day = day_of(F3_DAY)
    for folder in ("data", "site"):
        shutil.copytree(golden.before / folder, tmp_path / folder)
    data = tmp_path / "data"
    later = 0
    for kind in ("raw", "tables/prices", "tables/promotions", "tables/items", "tables/covered"):
        for found in sorted((golden.data / kind).glob("**/date=*")):
            if date.fromisoformat(found.name.removeprefix("date=")) > day:
                shutil.copytree(found, data / found.relative_to(golden.data))
                later += 1
    assert later == 32 * 5 + 32 * 5 * 3 + 32      # 32 later days: raw and three tables a chain, and a registry each
    archive = MemoryArchive()
    archive.objects, archive.times = (dict(held) for held in golden.archive_before)
    with fixed_provenance():
        outcome = build_day(day, data, tmp_path / "site", archive, golden.root / "basket.json")
    assert {path: hashlib.sha256((tmp_path / "site" / path).read_bytes()).hexdigest()
            for path in [*outcome.data, *outcome.pages]} == {path: digests[0]
                                                            for path, digests in golden.written[day].items()}
    new = {key: stored.body for key, stored in archive.objects.items() if key not in golden.archive_before[0]}
    assert set(new) == {f"forecasts/date={day.isoformat()}/forecasts.csv.gz",
                        f"scores/date={(day - timedelta(days=14)).isoformat()}/scores.csv.gz"}
    assert all(golden.archive.objects[key].body == body for key, body in new.items())


# ---- the basket keeps each chain's median ----

def test_the_basket_keeps_the_chains_median(golden):
    """G6 is priced apart at Shufersal's formats and at Carrefour's: the basket's chain price is the median over every
    included store with a file, the store in no column's own price here, never a column's."""
    def item(n: int, slug: str) -> dict:
        public = json.loads((golden.site / "days" / f"{day_of(n).isoformat()}.json").read_text())
        return public["chains"][slug]
    shufersal = item(60, "shufersal")
    assert shufersal["items"][G6] == {"double_coded": 0, "high": "8.20", "listing": 5, "low": "7.00", "median": "7.60"}
    assert item(60, "carrefour")["items"][G6]["median"] == "8.30"
    # Deal's holes: the chain's day has 3 of its 5 stores' files, no hole, and the median of the three
    held = item(50, "shufersal")
    assert (held["in_ranking"], held["included"], held["with_file"]) == (True, 5, 3)
    assert held["items"][G6] == {"double_coded": 0, "high": "8.20", "listing": 3, "low": "7.60", "median": "8.00"}
    assert item(40, "ramilevy")["in_ranking"] is False       # Rami Levy's day of no files is the basket's hole
    # the product page shows the formats apart: Sheli's median of its two stores, Deal's of its two
    page = (golden.site / "p" / f"{G6}.html").read_text(encoding="utf-8")
    assert "Listed price ₪8.10, before promotions" in _text(_section(page, "shufersal-sheli"))
    assert "Listed price ₪7.10, before promotions" in _text(_section(page, "shufersal-deal"))
    basket = _text((golden.site / "basket.html").read_text(encoding="utf-8"))
    assert golden.outcomes[day_of(DAYS)].basket.headline_lines[0] == "Lowest listed total today: Osher Ad, ₪14.70."
    assert "Highest: Carrefour, ₪15.80, 7% more." in basket


# ---- determinism: the same days, the same bytes ----

def test_the_same_days_give_the_same_bytes(golden, tmp_path):
    """A second run of the same days (`shopper_golden.main`, in a process of its own under TZ=UTC; the module's run was
    made under Asia/Jerusalem) writes every file of every day, every frozen and scored file and every summary with the
    same bytes. Its provenance is the module's (`fixed_provenance`); no page carries a run id. It runs here, last, so a
    test that fails before it stops the module without it (the mutation check's -x)."""
    env = os.environ | {"TZ": "UTC", "PYTHONPATH": os.pathsep.join((str(ROOT / "src"), str(TESTS)))}
    done = subprocess.run([sys.executable, str(TESTS / "shopper_golden.py"), str(tmp_path)], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=OTHER_RUN_SECONDS)
    assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
    theirs = json.loads((tmp_path / "digests.json").read_text())
    ours = exact_digests(golden)
    assert ours["days"] == theirs["days"]
    assert ours["final"] == theirs["final"]
    assert len(ours["days"]) == 91 and len(ours["final"]) > 500
    for path in golden.site.rglob("*.html"):
        assert "Z-site-" not in path.read_text(encoding="utf-8") and "Z-basket-" not in path.read_text(encoding="utf-8")
