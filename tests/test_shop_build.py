"""The shopper site's build (`shopper.build`; the plan's Task 19): one day's whole site, by hand on the Mac (the read-only
freezer, question D) and in Lambda's site run (the archive's freezer), and the command.

The tree is the basket's golden day (tests/test_build.py: each chain's price files and store list, no promotion file),
extracted, then given a history at Osher Ad by hand (tests/test_history.py's items tables): 40 days of three products,
a fourth, B, listed across the column before today and not today, and a fifth, C, never listed across it; today Osher
Ad's table is written by hand too, milk on a promotion for club members at ₪3.00. A registry of 100 days back holds a
product, A, the read no longer reaches. The archive is a MemoryArchive with its S3 clock. The one pass's counts are
tested apart, over pairs built by hand as tests/test_product.py builds them. Names, barcodes and prices are
synthetic."""
import gzip
import hashlib
import inspect
import json
import logging
import os
import re
import shutil
import subprocess
import sys
from dataclasses import fields, replace
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from html import unescape
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pytest

import collector.run
from basket.archive import MemoryArchive
from basket.build import RevisionNeeded
from basket.chains import SLUGS
from basket.extract import sql_text, table_path
from basket.rules import MissingTable
from basket.site import ASSET_FOLDER
from shopper import build as shop_build
from shopper.assets import FOLDER, asset_files
from shopper.build import MARKER, NotFrozenYet, NotSynced, WordFigures, build_site, main
from shopper.check import check_site
from shopper.extract import extract_chain_day
from shopper.forecast import Forecast, forecasts_csv
from shopper.freeze import (ArchiveFreezer, Frozen, ReadOnlyFreezer, archive_key, ledger, scores_archive_key,
                            scores_site_key, site_key)
from shopper.columns import COLUMNS
from shopper.history import History, covered, covered_path, load
from shopper.items import items_path
from shopper.pages import store_path
from shopper.product import page_path
from shopper.readings import Reading, names_file
from shopper.release import ArchiveNames, FolderNames
from shopper.score import DaySummary, read_summary, summary_json, summary_path
from shopper.search import PIECE_MAX, SCRIPT
from shopper.siteday import site_day_path
from shopper.wordindex import EMPTY_MANIFEST, EMPTY_SPELLINGS, SPELL_FOLDER, Extra
from shopper.wordindex import FOLDER as WORD_FOLDER
from shopper.wordindex import MANIFEST as WORD_MANIFEST
from shopper.wordindex import files as real_word_files
from shopper import words
from test_build import BASKET, DAY, EGGS, MILK, PASTA, built, golden_tree, ticking
import test_product as product
from test_history import _row, _table
from test_memory import Counting
from test_release import _key, _put

# Synthetic GS1 codes: A beyond the read, B not listed across its column today, C never listed across it
A, B, C = "2000000000046", "2000000000053", "2000000000060"
OSHER = "osherad"
NOW = datetime(2026, 1, 1, 10, 33, tzinfo=timezone.utc)          # 12:33 in Israel
LATER = datetime(2026, 1, 1, 13, 0, tzinfo=timezone.utc)
STAMP = datetime(2026, 1, 1, 10, 33, 7, tzinfo=timezone.utc)     # S3's time of every put
AFTER = datetime(2026, 1, 1, 22, 30, tzinfo=timezone.utc)         # 00:30 on 2 January in Israel: past DAY's cutoff
AFTER_LATER = AFTER + timedelta(hours=1)
T = DAY - timedelta(days=14)                                       # the day the build of DAY scores
FAR = DAY - timedelta(days=120)                                    # a frozen day past the read's reach
DEAL = {"promotion_id": "7", "description": "PLACEHOLDER", "start": "2025-12-28", "end": "2026-01-10", "kind": "3",
        "buy": "1", "price": "3.00", "price_exact": "3", "per": "unit", "low": None, "high": None, "valid": True,
        "why": None, "restrictions": ["club"], "programmes": [], "min_spend": None, "stores": 4, "wide": True}
# Osher Ad's headline over its 40 days of records, each with its promotions read (q78)
OSHER_HEADLINE = "At Osher Ad today: <b>1 of 1</b> products on sale is actually a deal. Based on 40 days of prices."
_TEMPLATES: dict[bool, Path] = {}
_ROOT: list[Path] = []


@pytest.fixture(scope="module", autouse=True)
def _templates(tmp_path_factory):
    """Each kind of tree is built once a module, in a folder of its own, and copied for each test."""
    _ROOT[:] = [tmp_path_factory.mktemp("templates")]
    _TEMPLATES.clear()


def _history(data: Path, days: int) -> None:
    """Osher Ad's items tables of `days` days before DAY and of DAY itself (replacing the extracted one)."""
    tables = data / "tables"
    for n in range(1, days + 1):
        _table(tables, OSHER, DAY - timedelta(days=n),
               rows=[_row(OSHER, MILK, "6.15"), _row(OSHER, PASTA, "4.90"), _row(OSHER, EGGS, "11.60"),
                     _row(OSHER, B, "9.90"), _row(OSHER, C, "2.50", wide=False)])
    _table(tables, OSHER, DAY, rows=[_row(OSHER, MILK, "6.15", on_promotion=True, promotions=[DEAL]),
                                     _row(OSHER, PASTA, "4.90"), _row(OSHER, EGGS, "11.60"),
                                     _row(OSHER, B, "9.90", wide=False), _row(OSHER, C, "2.50", wide=False)])


def _registry(data: Path, root: Path) -> None:
    """A registry of DAY - 100 holding A, covered 200 days back and not listed since."""
    old = DAY - timedelta(days=200)
    _table(root / "old", OSHER, old, rows=[_row(OSHER, A, "5.00")])
    covered(load(root / "old", old, [OSHER]), None, covered_path(data / "tables", DAY - timedelta(days=100)))


def tree(root: Path, history: bool = True) -> Path:
    """The tree (the module's docstring) under `root`, copied from one built per kind; the data folder."""
    if history not in _TEMPLATES:
        template = _ROOT[0] / ("history" if history else "golden")
        data = golden_tree(template)
        for slug in SLUGS:
            extract_chain_day(data / "raw", slug, DAY, data / "tables")
        if history:
            _history(data, 40)
            _registry(data, template)
        _TEMPLATES[history] = data
    data = root / "data"
    shutil.copytree(_TEMPLATES[history], data)
    return data


def _build(data: Path, site: Path, freezer=None, now: datetime | None = None, **more):
    """A build of DAY: the site run's (the freezer given) at 12:33 Israel time; the Mac's, by default, past DAY's
    cutoff, when its forecasts can no longer be frozen (finding 1's ruling). Its memory is read by a Counting reader
    unless the caller gives one, so no test reads the machine (q85)."""
    if now is None:
        now = AFTER if freezer is None else NOW
    more.setdefault("memory", Counting())
    return build_site(DAY, data, site, now, "11:48", ReadOnlyFreezer(data) if freezer is None else freezer,
                      basket_path=BASKET, min_items=1, **more)


def _archive() -> MemoryArchive:
    return MemoryArchive(s3_clock=lambda: STAMP)


def _put_frozen(archive: MemoryArchive, day: date, at: datetime, body: bytes | None = None) -> None:
    """A day's forecasts file already in the archive, put at `at` by S3's clock."""
    archive.s3_clock = lambda: at
    archive.put_frozen(day, _frozen_file() if body is None else body, at)
    archive.s3_clock = lambda: STAMP


def _frozen_file(rows=((OSHER, PASTA), (OSHER, MILK))) -> bytes:
    return forecasts_csv([Forecast(column=column, code=code, p=Fraction(1, 4), a=Fraction(1, 5), b=Fraction(1, 3),
                                   b_says=False, days_since=None, n=27, a_from="pair") for column, code in rows],
                         "f00df00df00d")


def _sha(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def _site_day(site: Path) -> dict:
    return json.loads(site_day_path(site, DAY).read_text(encoding="utf-8"))


def _text(path: Path) -> str:
    return " ".join(unescape(path.read_text(encoding="utf-8")).split())


def _other_numbers(published: dict) -> dict:
    """The published site-day file with other numbers: Osher Ad's store page counting nine deals."""
    osher = published["columns"][OSHER]
    return published | {"columns": published["columns"] | {OSHER: osher | {"front": osher["front"] | {"deals": 9}}}}


def _snapshot(*folders: Path) -> dict[str, tuple[bytes, int]]:
    return {str(path): (path.read_bytes(), path.stat().st_mtime_ns) for folder in folders
            for path in sorted(folder.rglob("*")) if path.is_file()}


def _published_ledger(site: Path, *frozen: Frozen) -> bytes:
    body = None
    for each in frozen:
        body = ledger(body, each)
    path = site / "forecasts" / "ledger.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return body


def _synced(data: Path, day: date, body: bytes, at: datetime) -> Frozen:
    """A forecasts file as scripts/sync.sh brings it: the archive's bytes, S3's time kept."""
    path = data / archive_key(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    os.utime(path, (at.timestamp(), at.timestamp()))
    return Frozen(day=day, body=body, sha256=_sha(body), frozen_at=at, on_time=True, status="same")


# ---- the pages ----

def test_the_build_writes_every_covered_products_page_and_the_marker(tmp_path):
    """Call 10: once covered, always a page, rebuilt every day: the products listed across a column today, B (covered,
    listed today but not across) and A (covered 200 days back, beyond the read) alike, and never C, listed and never
    across; then the fixed pages, the browse pages, the search pieces, `search.js` and the marker."""
    data, site = tree(tmp_path), tmp_path / "site"
    outcome = _build(data, site)
    codes = sorted([MILK, PASTA, EGGS, A, B])
    assert sorted(path.stem for path in (site / "p").glob("*.html")) == codes          # never C's
    assert (site / MARKER).is_file() and MARKER == ".shopper-site" and (site / MARKER).read_text() == ""
    for name in ("index.html", "method.html", "record.html", "basket.html"):
        assert (site / name).read_text(encoding="utf-8").startswith("<!doctype html>")
    assert (site / "search.js").read_bytes() == SCRIPT.read_bytes()
    assert (site / "search" / "pieces.json").is_file() and list((site / "browse").glob("*.html"))
    written = sorted(str(path.relative_to(site)) for path in site.rglob("*") if path.is_file())
    assert sorted(outcome.pages + outcome.data + [MARKER]) == written
    assert set(outcome.pages) >= {page_path(code) for code in codes} | {"index.html", "search.js", "basket.html"}
    assert "<h1>" in (site / page_path(A)).read_text(encoding="utf-8")


def test_the_build_writes_the_shared_files(tmp_path):
    """The site's look (q36): the build writes the site's shared files, `assets/`, byte for byte as `asset_files` makes
    them and nothing else there (the three fonts, the two licences, the stylesheet, since q45 the card's picture and
    since q35 the barcode scanner's six files), and lists them among the pages written; the upload's folder is the same
    one."""
    data, site = tree(tmp_path), tmp_path / "site"
    outcome = _build(data, site)
    files = asset_files()
    held = {path.relative_to(site).as_posix(): path.read_bytes() for path in (site / FOLDER).rglob("*")
            if path.is_file()}
    assert held == files and len(files) == 13
    assert set(files) <= set(outcome.pages)
    assert FOLDER == ASSET_FOLDER == "assets"


def test_the_build_writes_the_root_and_nine_store_pages(tmp_path):
    """Store first (q33): `index.html` is the picker, and each of the nine store types has its front page,
    `store/<key>.html`, among the pages written, each holding its own column's rows alone (milk's at Osher Ad) and each
    with its own lead line: Osher Ad's headline over its 40 days of records; the store types with no file today too
    few files; those whose promotions were not read (the golden day has no promotion file) that sale prices could not
    be read."""
    data, site = tree(tmp_path), tmp_path / "site"
    outcome = _build(data, site)
    keys = [column.key for column in COLUMNS]
    assert sorted(path.relative_to(site).as_posix() for path in (site / "store").glob("*.html")) == sorted(
        store_path(key) for key in keys)
    assert set(outcome.pages) >= {"index.html", *(store_path(key) for key in keys)}
    root = (site / "index.html").read_text(encoding="utf-8")
    assert '<section id="pick" data-page="root">' in root and "<table" not in root
    assert re.findall(r'<li><a href="(store/[^"]+)">', root) == [store_path(key) for key in (
        "shufersal-deal", "shufersal-express", "shufersal-sheli", "shufersal-universe", "carrefour-city",
        "carrefour-market", "ramilevy", "osherad", "yochananof")]
    columns = _site_day(site)["columns"]
    leads = set()
    for key in keys:
        page = (site / store_path(key)).read_text(encoding="utf-8")
        assert f'<main data-store="{key}">' in page
        assert re.findall(r'<tr data-column="([^"]+)"', page) == ([OSHER] if key == OSHER else []), key
        block = columns[key]
        lead = (OSHER_HEADLINE if key == OSHER
                else "too few files today: 0 of 0 stores" if not block["record"] else words.NOT_READ_TODAY)
        assert f'<p class="lede">{lead}</p>' in page, key
        leads.add(lead)
    assert len(leads) == 3


def test_the_root_counts_each_store_types_promotions(tmp_path):
    """The build hands the root each store type's front and day, so each label carries its store page headline's M
    (q40, the owner's word of 2026-11-22): Osher Ad's one product checked, "1 of 1"; every other store type, its
    prices from too few files or its promotions not read (the golden day has no promotion file), its name alone. Osher
    Ad's count of promotions by id is 1 too, so tests/test_shop_pages.py tells the two counts apart."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)
    root = (site / "index.html").read_text(encoding="utf-8")
    labels = dict(re.findall(r'<li><a href="store/([^"]+)\.html">(.*?)</a></li>', root))
    columns = _site_day(site)["columns"]
    assert labels[OSHER] == "Osher Ad <small><b>1</b> on sale today</small>"
    assert OSHER_HEADLINE in _text(site / store_path(OSHER))
    assert "Today Osher Ad lists 1 promotion carried by" in _text(site / store_path(OSHER))
    assert {key: columns[key]["front"]["checked"] for key in labels} == {
        column.key: 1 if column.key == OSHER else 0 for column in COLUMNS}
    assert {key: columns[key]["front"]["promotions"] for key in labels} == {
        column.key: 1 if column.key == OSHER else None for column in COLUMNS}
    assert {key: label for key, label in labels.items() if key != OSHER} == {
        column.key: column.name for column in COLUMNS if column.key != OSHER}


def test_every_product_link_resolves_to_a_page_the_build_wrote(tmp_path):
    """Every product the store pages, the basket page and the browse pages link, and every barcode the search pieces
    send to `p/<barcode>.html`, is a page the build wrote (Task 18's carry: the codes in the page paths' form)."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)
    linked = set()
    for name in ("index.html", "basket.html", "record.html", "method.html"):
        linked |= set(re.findall(r'href="(p/[^"]+)"', (site / name).read_text(encoding="utf-8")))
    for page in [*(site / "browse").glob("*.html"), *(site / "store").glob("*.html")]:
        linked |= {path.removeprefix("../") for path in re.findall(r'href="(\.\./p/[^"]+)"', page.read_text())}
    for piece in (site / "search").glob("*.json"):
        if piece.name != "pieces.json":
            linked |= {page_path(entry[0]) for entry in json.loads(piece.read_text(encoding="utf-8"))}
    assert page_path(MILK) in linked and page_path(A) in linked                    # the front row's and the browse's
    store = (site / store_path(OSHER)).read_text(encoding="utf-8")
    browse = re.findall(r'href="\.\./(browse/[^"]+)"', store)
    assert browse and all((site / path).is_file() for path in browse)            # the path to every product
    assert re.search(rf'href="\.\./{page_path(MILK)}"', store)
    assert re.search(rf'href="{page_path(MILK)}"', (site / "basket.html").read_text(encoding="utf-8"))
    assert not [path for path in linked if not (site / path).is_file()]


def test_the_store_page_has_the_days_deal_and_headline(tmp_path):
    """Milk's ₪3.00 at Osher Ad against its usual ₪6.15 over its 40 days: a deal, the one row, under a headline counting
    it of the one product checked; the fold-out's promotions line, Osher Ad's own (one promotion listed across it
    today, on one product); and the site-day file's front block with the same numbers."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)
    front = _text(site / store_path(OSHER))
    assert OSHER_HEADLINE in front
    assert '">DEAL · ₪3.15 off</span>' in front and "Club members only" in front          # the row's badge
    assert "At Osher Ad: DEAL · ₪3.15 off" in front                                      # the story's
    assert ("Today Osher Ad lists 1 promotion carried by at least half its stores, on 1 product. 1 of those "
            "products is counted above: the one this page could check.") in front
    found = _site_day(site)
    block = found["columns"][OSHER]["front"]
    assert (block["ready"], block["deals"], block["checked"], block["days"], block["promotions"],
            block["products"]) == (True, 1, 1, 40, 1, 1)
    assert [(row["barcode"], row["today"], row["usual"], row["saving"], row["days"]) for row in block["rows"]] == [
        (MILK, "3.00", "6.15", "3.15", 40)]
    assert "counts" not in found and "front_rows" not in found
    assert "Osher Ad's files mark no deal" not in front                 # its promotion is for club members


def test_a_store_page_says_none_yet_before_its_store_type_has_20_days_of_records(tmp_path):
    """Osher Ad with 19 days of records before today, its promotions read today: no product can be listed yet, and its
    store page says so (`shopper.pages.column_ready`, from the history's column-days), never a headline of none; milk's
    deal, under the bar, is neither listed nor checked, though its promotion is on the promotions line."""
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    _history(data, 19)
    _build(data, site)
    block = _site_day(site)["columns"][OSHER]["front"]
    assert (block["ready"], block["deals"], block["checked"], block["days"], block["promotions"],
            block["products"]) == (False, 0, 0, 19, 1, 1)
    front = _text(site / store_path(OSHER))
    assert "None yet: a product needs 20 days of price history first." in front
    assert "products on sale are actually deals" not in front and "no products on sale to check" not in front
    assert "counted above" not in front                     # the headline states no M


def test_the_headline_says_none_of_the_promotions_once_a_store_type_has_20_days(tmp_path):
    """Osher Ad's 40 days of records, milk's promotion at ₪5.90, ₪0.25 below its usual ₪6.15 (below its listed price,
    so judged: S9, q79): no deal, no row, and the headline says none of the one promotion checked is a deal, not "None
    yet"."""
    data, site = tree(tmp_path), tmp_path / "site"
    small = {**DEAL, "price": "5.90", "price_exact": "59/10"}
    _table(data / "tables", OSHER, DAY, rows=[_row(OSHER, MILK, "6.15", on_promotion=True, promotions=[small]),
                                              _row(OSHER, PASTA, "4.90"), _row(OSHER, EGGS, "11.60"),
                                              _row(OSHER, B, "9.90", wide=False), _row(OSHER, C, "2.50", wide=False)])
    _build(data, site)
    block = _site_day(site)["columns"][OSHER]["front"]
    assert (block["deals"], block["checked"], block["promotions"], block["products"], block["rows"]) == (0, 1, 1, 1, [])
    front = _text(site / store_path(OSHER))
    assert ("At Osher Ad today: <b>0 of 1</b> products on sale are actually deals. Based on 40 days of prices."
            in front) and "None yet" not in front


def test_the_record_page_counts_the_day_just_frozen(tmp_path):
    """Task 18's review carry: the day is frozen and in the ledger before the record page is drawn, so the page never
    lists its own day as one with no forecasts file."""
    data, site = tree(tmp_path), tmp_path / "site"
    archive = _archive()
    _put_frozen(archive, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    after = DAY + timedelta(days=3)          # an earlier day's rebuild meets a ledger that runs past it
    later = Frozen(day=after, body=_frozen_file(), sha256=_sha(_frozen_file()), frozen_at=NOW + timedelta(days=3),
                   on_time=True, status="same")
    _published_ledger(site, ArchiveFreezer(archive, NOW).frozen(T), later)
    _build(data, site, ArchiveFreezer(archive, NOW))
    record = _text(site / "record.html")
    assert site_key(after) not in (site / "record.html").read_text(encoding="utf-8")
    assert "Forecasts frozen on 2 days, from 18 December 2025 to 1 January 2026: 2 on time, 0 late." in record
    assert "with no forecasts file: 19 to 31 December 2025." in record
    for path in ("forecasts/ledger.csv", site_key(T), site_key(DAY), scores_site_key(T)):
        assert f'href="{path}"' in (site / "record.html").read_text(encoding="utf-8")


# ---- the site run's freezer: freezing, scoring, the ledger ----

def test_the_site_run_freezes_scores_and_grows_the_ledger(tmp_path):
    data, site = tree(tmp_path), tmp_path / "site"
    archive = _archive()
    _put_frozen(archive, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    earlier = _published_ledger(site, ArchiveFreezer(archive, NOW).frozen(T))
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    # today's forecasts: Osher Ad's pasta and eggs (milk is on promotion today), frozen once, the same bytes on the site
    frozen = archive.objects[archive_key(DAY)].body
    assert (outcome.frozen.status, outcome.frozen.body, outcome.frozen.frozen_at) == ("frozen", frozen, STAMP)
    assert [line.split(",")[:2] for line in gzip.decompress(frozen).decode().splitlines()[1:]] == [
        [OSHER, PASTA], [OSHER, EGGS]]
    assert (site / site_key(DAY)).read_bytes() == frozen
    line = f"2026-01-01,{_sha(frozen)},2026-01-01T10:33:07Z\n".encode()
    assert (site / "forecasts" / "ledger.csv").read_bytes() == earlier + line
    # day T scored: the archive's bytes on the site, the summary from them, milk's outcome 1 (on promotion today)
    assert (outcome.due, outcome.scored, outcome.out_of_reach, outcome.scores_differ) == ([T], [T], [], [])
    stored = archive.objects[scores_archive_key(T)].body
    assert (site / scores_site_key(T)).read_bytes() == stored
    summary = read_summary(summary_path(data / "tables", T).read_bytes())
    assert (summary.day, summary.by_column[OSHER].scored, summary.by_column[OSHER].outcome_1) == (T, 2, 1)
    found = _site_day(site)
    assert found["forecasts"] == {"status": "frozen", "sha256": _sha(frozen), "frozen_at": "2026-01-01T10:33:07Z",
                                  "on_time": True, "rows": 2}
    assert found["scored_days"] == [T.isoformat()]
    assert found["scorecard"]["columns"][OSHER]["versions"][0]["all"]["scored"] == 2
    assert sorted(outcome.data) == sorted(["site-days/2026-01-01.json", "days/2026-01-01.json", site_key(DAY),
                                           "forecasts/ledger.csv", scores_site_key(T)])


def test_an_unchanged_rerun_changes_no_record(tmp_path):
    """A same-day rerun meets the frozen file ("same") and the scored day's summary: the site-day file, the ledger and
    the archive stay as they are, and no data file is new."""
    data, site = tree(tmp_path), tmp_path / "site"
    archive = _archive()
    _put_frozen(archive, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    _published_ledger(site, ArchiveFreezer(archive, NOW).frozen(T))
    _build(data, site, ArchiveFreezer(archive, NOW))
    before = (_snapshot(site / "site-days", site / "forecasts", site / "days"), dict(archive.objects))
    again = _build(data, site, ArchiveFreezer(archive, LATER), now=LATER)
    assert again.unchanged and again.basket.unchanged and again.frozen.status == "same"
    assert (again.due, again.scored, again.data) == ([], [], [])
    assert (_snapshot(site / "site-days", site / "forecasts", site / "days"), dict(archive.objects)) == before


def test_a_stored_scores_file_that_differs_is_the_record(tmp_path):
    """Task 19's carry: on ScoresDiffer the archive's scores file is the record: its bytes go on the site, the summary is
    made from them, the build goes on, and the outcome names both SHA-256s for the alert after the upload."""
    first = _archive()
    _put_frozen(first, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    _build(tree(tmp_path / "a"), tmp_path / "a" / "site", ArchiveFreezer(first, NOW))
    made = first.objects[scores_archive_key(T)].body
    lines = gzip.decompress(made).decode().splitlines()
    header = lines[0].split(",")
    flipped = []
    for line in lines[1:]:
        cells = line.split(",")
        if cells[header.index("outcome")] == "1":
            cells[header.index("outcome")] = "0"
            for name in ("first_day", "promotion_id", "evidence"):
                cells[header.index(name)] = ""
        flipped.append(",".join(cells))
    other = gzip.compress(("\n".join([lines[0], *flipped]) + "\n").encode(), mtime=0)
    archive = _archive()
    _put_frozen(archive, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    archive.put_scores(T, other, datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc))
    data, site = tree(tmp_path / "b"), tmp_path / "b" / "site"
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert outcome.scored == [T] and (site / scores_site_key(T)).read_bytes() == other
    assert archive.objects[scores_archive_key(T)].body == other
    (message,) = outcome.scores_differ
    assert _sha(other) in message and _sha(made) in message and T.isoformat() in message
    summary = read_summary(summary_path(data / "tables", T).read_bytes())
    assert summary.by_column[OSHER].outcome_1 == 0                    # from the stored file, not this run's rows
    assert archive_key(DAY) in archive.objects                         # and the build went on


def test_a_frozen_day_past_the_reads_reach_is_listed_never_scored(tmp_path):
    data, site = tree(tmp_path), tmp_path / "site"
    archive = _archive()
    _put_frozen(archive, FAR, datetime(2025, 9, 3, 10, 0, tzinfo=timezone.utc))
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert (outcome.due, outcome.scored, outcome.out_of_reach) == ([], [], [FAR])
    assert scores_archive_key(FAR) not in archive.objects
    assert _site_day(site)["out_of_reach"] == [FAR.isoformat()]


def test_a_day_with_no_forecast_freezes_nothing(tmp_path):
    """Forecasts begin on a column's 30th day of records (F6): a build with no forecast row freezes no file, and the
    ledger gains no line, so the record never starts on a day with nothing frozen."""
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    archive = _archive()
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert outcome.frozen is None and archive.objects == {}
    assert not (site / "forecasts").exists()
    assert _site_day(site)["forecasts"]["status"] == "none"
    assert "No forecasts have been frozen yet" in _text(site / "record.html")


def test_a_stored_file_for_a_day_now_without_forecasts_still_stops(tmp_path):
    """Question E: a rerun whose forecasts differ from the stored file stops, though this run made none."""
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    archive = _archive()
    _put_frozen(archive, DAY, NOW)
    with pytest.raises(shop_build.ForecastsDiffer):
        _build(data, site, ArchiveFreezer(archive, NOW))
    assert not (site / "index.html").exists() and not list(site.rglob("*.html"))


# ---- the Mac: the read-only freezer ----

def test_the_hand_build_freezes_nothing(tmp_path):
    """Question D: the Mac scores and freezes nothing: day T is due, and its synced file is not scored; today's file is
    not frozen; `data/forecasts`, `data/scores` and the summaries are untouched, and the published ledger gains no
    line (only the site run in Lambda adds one: a synced file's time never becomes a ledger's)."""
    data, site = tree(tmp_path), tmp_path / "site"
    frozen_t = _synced(data, T, _frozen_file(), datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    published = _published_ledger(site, frozen_t)
    before = _snapshot(data / "forecasts", data / "scores", data / "tables" / "scored")
    outcome = _build(data, site)
    assert (outcome.due, outcome.scored, outcome.frozen) == ([T], [], None)
    assert _snapshot(data / "forecasts", data / "scores", data / "tables" / "scored") == before
    assert not (data / "scores").exists() and not (data / "tables" / "scored").exists()
    assert (site / "forecasts" / "ledger.csv").read_bytes() == published
    assert not (site / "scores").exists() and not (site / site_key(DAY)).exists()
    assert _site_day(site)["forecasts"]["status"] == "none" and _site_day(site)["scored_days"] == []


def test_the_hand_build_publishes_the_archives_file_as_synced(tmp_path):
    """A day the site run froze: the Mac's build takes the synced file and the published ledger's line, as they are."""
    data, site = tree(tmp_path), tmp_path / "site"
    body = _frozen_file(((OSHER, EGGS),))
    frozen = _synced(data, DAY, body, STAMP)
    published = _published_ledger(site, frozen)
    outcome = _build(data, site)
    assert outcome.frozen.status == "same" and outcome.frozen.body == body
    assert not (site / site_key(DAY)).exists()                  # on the site already, with its ledger line
    assert (site / "forecasts" / "ledger.csv").read_bytes() == published
    assert _site_day(site)["forecasts"]["sha256"] == _sha(body)
    assert "forecasts/ledger.csv" not in outcome.data and site_key(DAY) not in outcome.data


@pytest.mark.parametrize("case", ["named, not synced", "synced, not named", "another time"])
def test_the_hand_build_tells_not_synced_from_never_frozen(tmp_path, case):
    """Task 12's ruling: a day the published ledger names whose file the sync did not bring is "not synced", not
    "never frozen"; a synced file the ledger lacks, or one whose time is not the ledger's, is not the site run's
    record: the build stops and writes no page."""
    data, site = tree(tmp_path), tmp_path / "site"
    body = _frozen_file()
    frozen = Frozen(day=DAY, body=body, sha256=_sha(body), frozen_at=STAMP, on_time=True, status="same")
    if case == "named, not synced":
        _published_ledger(site, frozen)
    elif case == "synced, not named":
        _synced(data, DAY, body, STAMP)
    else:
        _synced(data, DAY, body, STAMP + timedelta(seconds=1))
        _published_ledger(site, frozen)
    with pytest.raises(NotSynced) as raised:
        _build(data, site)
    assert "2026-01-01" in str(raised.value)
    assert not list(site.rglob("*.html")) and not site_day_path(site, DAY).exists()


# ---- what the build reads, and the extraction ----

def test_the_build_names_its_inputs(tmp_path):
    """The site-day file names every items table the build read (the day's five and Osher Ad's 40 before it) by its key,
    and the registry it carried forward."""
    data, site = tree(tmp_path), tmp_path / "site"
    older = covered_path(data / "tables", DAY - timedelta(days=150))
    older.parent.mkdir(parents=True)
    shutil.copy(covered_path(data / "tables", DAY - timedelta(days=100)), older)     # the latest before the day is read
    _build(data, site)
    inputs = _site_day(site)["inputs"]
    tables = [f"tables/items/chain={slug}/date={DAY.isoformat()}/items.parquet" for slug in SLUGS]
    tables += [f"tables/items/chain=osherad/date={(DAY - timedelta(days=n)).isoformat()}/items.parquet"
               for n in range(1, 41)]
    assert inputs == {"items_tables": sorted(tables), "registry": "tables/covered/date=2025-09-23/covered.parquet"}
    assert covered_path(data / "tables", DAY).is_file()               # the day's registry, carried forward
    chains = _site_day(site)["chains"]
    assert chains[OSHER] == {"promotions_error": None,
                             "items_table": "tables/items/chain=osherad/date=2026-01-01/items.parquet"}


def test_the_day_is_extracted_when_missing_and_kept_otherwise(tmp_path):
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    kept = {slug: items_path(data / "tables", slug, DAY).stat().st_mtime_ns for slug in SLUGS}
    first = _build(data, site)
    assert first.extraction_seconds == {slug: None for slug in SLUGS}
    assert {slug: items_path(data / "tables", slug, DAY).stat().st_mtime_ns for slug in SLUGS} == kept
    items_path(data / "tables", "ramilevy", DAY).unlink()
    again = _build(data, site, now=LATER)
    assert [slug for slug, took in again.extraction_seconds.items() if took is not None] == ["ramilevy"]
    assert items_path(data / "tables", "ramilevy", DAY).is_file()
    table_path(data / "tables", "yochananof", DAY).unlink()
    third = _build(data, site, now=LATER)
    assert [slug for slug, took in third.extraction_seconds.items() if took is not None] == ["yochananof"]
    rebuilt = _build(data, site, now=LATER, rebuild=True)
    assert all(isinstance(took, float) for took in rebuilt.extraction_seconds.values())
    assert rebuilt.basket.extraction_seconds == {slug: None for slug in SLUGS}   # extracted once (N9)


def test_the_site_run_never_extracts(tmp_path):
    """`extract=False` (the Lambda, having fetched the tables): a missing table of the day stops the build, never an
    extraction of a raw folder that may be absent."""
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    items_path(data / "tables", "carrefour", DAY).unlink()
    with pytest.raises(MissingTable, match="carrefour"):
        _build(data, site, extract=False)
    assert not items_path(data / "tables", "carrefour", DAY).exists()
    data, site = tree(tmp_path / "prices", history=False), tmp_path / "prices" / "site"
    table_path(data / "tables", "shufersal", DAY).unlink()
    with pytest.raises(MissingTable, match="shufersal"):
        _build(data, site, extract=False)
    assert not table_path(data / "tables", "shufersal", DAY).exists()


def test_a_chains_promotions_error_is_the_chains(tmp_path):
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    error = "carrefour: PromoFull7290055700007-001-002-20260101-0800.gz: RewardType 7 not seen in the chain's files"
    _table(data / "tables", "carrefour", DAY, rows=[_row("carrefour-market", MILK, "7.35")], error=error)
    outcome = _build(data, site)
    assert outcome.promotions_errors == {"carrefour": error}               # the whole message, for the alert
    assert _site_day(site)["chains"]["carrefour"]["promotions_error"] == {
        "kind": "format changed", "file": "PromoFull7290055700007-001-002-20260101-0800.gz", "field": "RewardType"}
    assert "Promotions from Carrefour's files could not be read today." in _text(site / page_path(MILK))


# ---- the basket, B12 and the pages as published ----

def test_the_basket_day_and_basket_html(tmp_path):
    """The basket priced as ever (its day file, its record), its page `basket.html` in the site's frame; the basket's
    own index page and marker are not written."""
    data, site = tree(tmp_path), tmp_path / "site"
    outcome = _build(data, site)
    assert json.loads((site / "days" / "2026-01-01.json").read_text(encoding="utf-8")) == outcome.basket.public
    assert outcome.basket.record_path.is_file() and not (site / ".basket-site").exists()
    basket = _text(site / "basket.html")
    assert "Lowest listed total today: Osher Ad, ₪22.65." in basket
    assert "The product pages show Shufersal's and Carrefour's store formats apart" in basket


def test_a_refused_build_writes_no_page(tmp_path):
    """B12: a day published with other numbers stops the build with RevisionNeeded, and the site folder keeps every
    page as it was (the product pages are drawn in the one pass beside the forecasts, kept apart until the day is
    published)."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)
    published = json.loads(site_day_path(site, DAY).read_text(encoding="utf-8"))
    site_day_path(site, DAY).write_text(json.dumps(_other_numbers(published)), encoding="utf-8")
    for page in site.rglob("*.html"):
        page.write_text("OLD", encoding="utf-8")
    pages = _snapshot(site)
    with pytest.raises(RevisionNeeded, match="columns differ"):
        _build(data, site, now=AFTER_LATER)
    assert _snapshot(site) == pages
    revised = _build(data, site, now=AFTER_LATER, revise="a counting fix")
    assert _site_day(site)["revised"]["reason"] == "a counting fix" and not revised.unchanged
    assert (site / page_path(MILK)).read_text(encoding="utf-8") != "OLD"


def test_the_pages_show_the_day_as_published(tmp_path, monkeypatch):
    """An unchanged rerun given another collected-by time, at other code, keeps the site-day file as published, and
    every page shows the published time, the product pages included, and the method page the published fingerprint."""
    data, site = tree(tmp_path), tmp_path / "site"
    build_site(DAY, data, site, AFTER, "11:48", ReadOnlyFreezer(data), basket_path=BASKET, min_items=1,
               memory=Counting())
    first = _site_day(site)["code_sha"]
    monkeypatch.setattr(shop_build, "code_fingerprint", lambda: "0123456789ab")
    again = build_site(DAY, data, site, AFTER_LATER, "15:00", ReadOnlyFreezer(data), basket_path=BASKET, min_items=1,
                       memory=Counting())
    assert again.unchanged and _site_day(site)["collected_by"] == "11:48"
    method = (site / "method.html").read_text(encoding="utf-8")
    assert first in method and "0123456789ab" not in method
    for path in (site / "index.html", site / store_path(OSHER), site / "record.html", site / page_path(MILK),
                 site / page_path(A), next((site / "browse").glob("*.html"))):
        page = _text(path)
        assert "collected by 11:48 Israel time" in page and "15:00" not in page


# ---- the command ----

def test_the_command_prints_what_it_did(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(shop_build, "read", Counting())   # the command's reader (q85): no test reads the machine
    data, site = tree(tmp_path), tmp_path / "site"
    args = ["--day", "2026-01-01", "--data", str(data), "--site", str(site), "--basket", str(BASKET), "--min-items", "1",
            "--collected-by", "11:48"]
    clock = ticking(AFTER)
    assert main(args, clock=clock) == 0
    out = capsys.readouterr().out
    assert "osherad: tables kept" in out
    assert "covered: 5 products" in out and "pages: 5 product pages" in out
    assert "forecasts: none frozen for 2026-01-01" in out
    assert f"published: {site_day_path(site, DAY)}" in out and f"published: {site / 'days' / '2026-01-01.json'}" in out
    assert "store pages: 1 deal of 1 checked" in out
    assert _site_day(site)["collected_by"] == "11:48"
    assert main(args, clock=clock) == 0
    assert f"unchanged: {site_day_path(site, DAY)}" in capsys.readouterr().out
    items_path(data / "tables", "ramilevy", DAY).unlink()
    assert main(args, clock=clock) == 0
    out = capsys.readouterr().out
    assert re.search(r"^ramilevy: extracted in \d+\.\d s$", out, re.MULTILINE)
    published = json.loads(site_day_path(site, DAY).read_text(encoding="utf-8"))
    site_day_path(site, DAY).write_text(json.dumps(_other_numbers(published)), encoding="utf-8")
    assert main(args, clock=clock) == 1
    assert "columns differ" in capsys.readouterr().err
    assert main(args + ["--revise", "a counting fix"], clock=clock) == 0
    assert f"revised: {site_day_path(site, DAY)}" in capsys.readouterr().out
    (data / archive_key(DAY)).parent.mkdir(parents=True)
    (data / archive_key(DAY)).write_bytes(_frozen_file())
    assert main(args, clock=clock) == 1
    assert "2026-01-01" in capsys.readouterr().err
    assert built(data) == [f"2026-01-01T22:30:0{second}+00:00" for second in range(5)]  # the sixth writes none


def test_the_command_builds_at_the_wall_clock_in_utc_unless_given_another():
    clock = inspect.signature(main).parameters["clock"].default
    assert clock.func == datetime.now and clock.args == (timezone.utc,) and clock.keywords == {}


# ---- the one pass's fronts ----

def test_the_promotions_line_counts_each_store_types_promotions_today(tmp_path):
    """Each store type's promotions line: the promotions listed across it today, once an id (at Deal, one on two
    products), and the products they are on; a link with no kind, one at some stores, one not running today, one on a
    hole and one at a store type whose promotions were not read count nothing. And the chains whose files mark a
    restricted promotion today."""
    deal, sheli, express, universe = "shufersal-deal", "shufersal-sheli", "shufersal-express", "shufersal-universe"
    days = product._days(holes={(express, product.DAY)}, promo_holes={(universe, product.DAY)})
    pages = shop_build._Pages({}, History(product.DAY, days, {}), "12:03", {}, {}, {}, tmp_path)
    tomorrow = product.DAY + timedelta(days=1)

    def pair(code, column, *structs):
        return replace(product._pair(column, product._listed("10.00"), promotions=list(structs)), code=code)

    one = product._struct("7.90", promotion_id="1")
    for each in (pair("1", deal, one, product._struct(None, kind=None, valid=False, promotion_id="2"),
                      product._struct("8.00", wide=False, promotion_id="3")),
                 pair("1", sheli, one),
                 pair("2", express, product._struct("7.90", promotion_id="4")),
                 pair("3", "ramilevy", one, product._struct("7.90", start=tomorrow, promotion_id="5")),
                 pair("4", universe, product._struct("7.90", promotion_id="6", restrictions=["club"])),
                 pair("5", deal, product._struct("8.00", wide=False, promotion_id="7")),
                 pair("6", "carrefour-city", product._struct("7.90", wide=False, start=tomorrow, promotion_id="8",
                                                            restrictions=["club"])),
                 pair("7", deal, one)):
        pages(each)
    pages.finish()
    fronts = pages.fronts()
    assert list(fronts) == [column.key for column in COLUMNS]
    said = {key: (front.promotions, front.products) for key, front in fronts.items() if front.promotions}
    assert said == {deal: (1, 2), sheli: (1, 1), "ramilevy": (1, 1)}
    assert all((front.rows, front.checked) == ((), 0) for front in fronts.values())       # nothing covered
    # Carrefour's files mark a restricted promotion (not running, not across: still marked); Universe's restriction is
    # from too few promotion files and marks nothing; every chain's promotions are read at some column today
    assert pages.marking == {"carrefour"}
    assert pages.marking_none() == ["shufersal", "ramilevy", "osherad", "yochananof"]
    unread = product._days(promo_holes={(column.key, product.DAY) for column in COLUMNS if column.slug == "osherad"})
    assert shop_build._Pages({}, History(product.DAY, unread, {}), "12:03", {}, {}, {},
                             tmp_path / "x").marking_none() == [
        "shufersal", "ramilevy", "carrefour", "yochananof"]           # never said of a chain not read today


def test_the_build_counts_each_store_types_deals_and_checked(tmp_path):
    """The one pass hands each store type's front page its own deals, by saving (`front_list`), and its checked: a
    covered product's deal passing the bar at Deal and at Sheli is a row on each, each its own store type's (Deal and
    Sheli are one chain), and counted in each one's N (`counted_deal`, q99); a no deal is checked, never counted in N
    or listed; a deal under the bar (19 days with records in the 30) is neither; a product with no page (not covered)
    neither; and every store type is ready over 91 days of records. A deal at few stores (q99), at Deal a product 5 of
    its 20 stores list today (6), is in N and checked, and off the list, so N is not the rows' count; its page says the
    deal, its reason and how many stores sell it. S9 (q79, the owner's ruling after the build): a sale at the listed
    price (7) is a NO DEAL like any other, checked, never in N or listed, and its page says so with its reason."""
    deal, sheli = "shufersal-deal", "shufersal-sheli"
    codes = ("1", "2", "3", "4", "6", "7")
    covered_now = {code: product._covered({deal: "שם", sheli: "שם"}, code=code) for code in codes}
    pages = shop_build._Pages(covered_now, History(product.DAY, product._days(), {}), "12:03", {}, {}, {}, tmp_path)

    def pair(code, column, price, listed=None):
        listed = product._listed("10.00") if listed is None else listed
        return replace(product._pair(column, listed, promotions=[product._struct(price, promotion_id=code)]),
                       code=code)

    for each in (pair("1", deal, "7.00"), pair("1", sheli, "8.50"), pair("2", sheli, "9.50"),
                 pair("3", sheli, "5.00", product._listed("10.00", 0, 19)), pair("4", sheli, "7.00"),
                 pair("5", deal, "5.00"), product._narrow(pair("6", deal, "6.00")), pair("7", deal, "10.00")):
        pages(each)
    pages.finish()
    fronts = pages.fronts()
    assert [(row.column, row.code, str(row.verdict.saving)) for row in fronts[deal].rows] == [(deal, "1", "3.00")]
    assert [(row.column, row.code, str(row.verdict.saving)) for row in fronts[sheli].rows] == [
        (sheli, "4", "3.00"), (sheli, "1", "1.50")]
    assert (fronts[deal].deals, fronts[sheli].deals) == (2, 2)                       # 1 and 6; and 1 and 4
    assert (fronts[deal].checked, fronts[sheli].checked) == (3, 3)                   # 1, 6 and 7; and 1, 2 and 4
    for code, shade, said, after in (
            ("6", "deal-2", "DEAL · ₪4.00 off", '<p class="reason">Usually ₪10.00, sales included (90 days tracked).</p>'
                                                "<p>Only 5 of 20 Shufersal Deal stores sell it.</p></div>"),
            ("7", "no-deal", "NO DEAL", f'<p class="reason">{words.NO_LOWER}</p></div>')):
        assert (f'<div class="tag {shade}"><div class="say"><p class="verdict">At Shufersal Deal: <b>{said}</b></p>'
                f"{after}") in _text(tmp_path / page_path(code)), code
    assert all(front.column == key and front.ready for key, front in fronts.items())
    assert all((front.rows, front.deals, front.checked) == ((), 0, 0)
               for key, front in fronts.items() if key not in (deal, sheli))


def test_the_headline_rests_on_the_store_types_days_not_a_products(tmp_path):
    """q78 (docs/honest-verdicts.md, section 3): each front's days, its headline's basis, are its store type's days
    tracked, read from the column-days alone: at Deal, 87, its 90 days less a hole and two promotion holes, though the
    one product on its list is listed on 30 days and tracked on 29; Sheli and Rami Levy, read on every day and with no
    product, 90 each."""
    deal, sheli = "shufersal-deal", "shufersal-sheli"
    days = product._days(holes={(deal, product.back(40))},
                         promo_holes={(deal, product.back(5)), (deal, product.back(50))})
    pages = shop_build._Pages({"1": product._covered({deal: "שם"}, code="1")}, History(product.DAY, days, {}), "12:03",
                              {}, {}, {}, tmp_path)
    pages(replace(product._pair(deal, product._listed("10.00", 0, 30), promotions=[product._struct("7.00")]),
                  code="1"))
    pages.finish()
    fronts = pages.fronts()
    [row] = fronts[deal].rows
    assert (row.verdict.call, len(row.verdict.days), fronts[deal].days) == ("deal", 29, 87)
    assert (fronts[sheli].days, fronts["ramilevy"].days, fronts[sheli].rows) == (90, 90, ())
    assert words.store_lead(fronts[deal], days[(deal, product.DAY)]).endswith(
        "1 of 1 products on sale is actually a deal. Based on 87 days of prices.")


def test_the_one_pass_works_each_sections_verdict_once_and_the_page_says_it(tmp_path, monkeypatch):
    """Store first (q33, the plan's Task 3): the one pass works the verdict of each covered product at each column its
    page has a section for, once (`shopper.verdict.verdict`; no pair, None, for a column the read holds none of), and
    hands it to the page: milk's ₪3.00 at Osher Ad against its usual ₪6.15 over its 40 days; A, beyond the read, not
    sold at Osher Ad today, last seen 200 days back."""
    real, calls = shop_build.verdict, []

    def counted(pair, column, column_days, day, weighed=False):
        calls.append((column, None if pair is None else pair.code, pair))
        return real(pair, column, column_days, day, weighed=weighed)
    monkeypatch.setattr(shop_build, "verdict", counted)
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)
    sections = {path.stem: re.findall(r'<section data-column="([^"]+)"', path.read_text(encoding="utf-8"))
                for path in (site / "p").glob("*.html")}
    assert len(calls) == sum(len(keys) for keys in sections.values()) > len(sections)
    paired = [(column, code) for column, code, pair in calls if pair is not None]
    assert len(paired) == len(set(paired))                                   # each pair once
    assert all(column in sections[code] for column, code in paired)
    assert any(pair is None for _, _, pair in calls)                       # A's, beyond the read
    milk = _text(site / page_path(MILK))
    assert '<p class="verdict">At Osher Ad: <b>DEAL · ₪3.15 off</b></p>' in milk                # the label (q36)
    assert "Usually ₪6.15, sales included (40 days tracked)." in milk
    beyond = _text(site / page_path(A))
    assert f"Not sold at Osher Ad today, last seen {words.on_day(DAY - timedelta(days=200))}" in beyond


# ---- a kilogram's price says so (q81: docs/weighed-prices.md) ----

def _files(site: Path) -> dict[str, bytes]:
    """Every file under the site folder, by key."""
    return {path.relative_to(site).as_posix(): path.read_bytes() for path in sorted(site.rglob("*")) if path.is_file()}


def _before_the_flag(data: Path) -> None:
    """DAY's tables as a run before the flag wrote them: each chain's prices and items table without the column
    `weighed`, and each items report without its count."""
    tables = data / "tables"
    for slug in SLUGS:
        for path in (table_path(tables, slug, DAY), items_path(tables, slug, DAY)):
            old = path.with_name("old.parquet")
            with duckdb.connect() as con:
                con.execute(f"COPY (SELECT * EXCLUDE (weighed) FROM read_parquet({sql_text(str(path))}, "
                            f"hive_partitioning = false)) TO {sql_text(str(old))} (FORMAT parquet)")
            old.replace(path)
        report = items_path(tables, slug, DAY).with_name("report.json")
        found = json.loads(report.read_text())
        for column in found["columns"].values():
            del column["weighed"]
        report.write_text(json.dumps(found))


def _but_its_run(outcome, data: Path):
    """The outcome with its run set aside: its seconds, and the basket record's path read from its data folder."""
    return replace(outcome, seconds={},
                   basket=replace(outcome.basket, record_path=outcome.basket.record_path.relative_to(data)))


def test_a_weighed_product_says_a_kilogram_at_its_own_store_type_alone(tmp_path):
    """Per store type (decision 3): the one pass gives each section's verdict its own store type's mark of today. DAY's
    Shufersal items table by hand: X, on no promotion, weighed at Sheli and not at Deal, one chain's two store types;
    Sheli's part and badge say its price is a kilogram's, Deal's say no kilogram."""
    sheli, deal, x = "shufersal-sheli", "shufersal-deal", "2000000000077"   # x: a synthetic GS1 code
    data, site = tree(tmp_path), tmp_path / "site"
    _table(data / "tables", "shufersal", DAY, rows=[_row(sheli, x, "7.00", weighed=True), _row(deal, x, "7.00")])
    _build(data, site)
    page = (site / page_path(x)).read_text(encoding="utf-8")
    parts = product._sections(page)
    assert sorted(parts) == [deal, sheli]
    assert "Price today: ₪7.00 a kilogram" in product._read(parts[sheli]) and "kilogram" not in parts[deal]
    assert (product._prices(product._badge_of(page, sheli)), product._prices(product._badge_of(page, deal))) == (
        ["₪7.00 a kilogram"], ["₪7.00"])


def test_a_day_whose_items_tables_came_before_the_flag_builds_its_pages_as_before(tmp_path, monkeypatch):
    """Review Focus 1, a deploy between the 12:03 extractions and the 12:33 site run: the same day built twice, from
    DAY's tables with every mark false, then from DAY's prices and items tables written without the column and its
    items reports without their count. The build finishes, every file it writes is as before, byte for byte, and the
    outcomes are alike but for the run (its seconds, and the basket record's path read from its own data folder) and
    the counts of weighed products (W6): none for each store type, and no store type stopped marking, where the
    reports came before the count; 0 for each where they did not. The second build reads DAY's tables as they were
    written, with no extraction of its own. The run id's random part is fixed (as tests/test_build.py fixes it), so
    the two runs share an id."""
    monkeypatch.setattr(collector.run.secrets, "token_hex", lambda nbytes: "abcd")
    first, second = tmp_path / "first", tmp_path / "second"
    flagged, unflagged = tree(first), tree(second)
    with duckdb.connect() as con:
        marks = {mark for slug in SLUGS for (mark,) in con.execute(
            f"SELECT DISTINCT weighed FROM read_parquet({sql_text(str(items_path(flagged / 'tables', slug, DAY)))}, "
            "hive_partitioning = false)").fetchall()}
    assert marks == {False}
    _before_the_flag(unflagged)
    before, after = _build(flagged, first / "site"), _build(unflagged, second / "site")
    assert _files(first / "site") == _files(second / "site")
    assert (replace(_but_its_run(before, flagged), weighed={}, stopped={})
            == replace(_but_its_run(after, unflagged), weighed={}, stopped={}))
    assert before.weighed == {column.key: 0 for column in COLUMNS}
    assert after.weighed == {column.key: None for column in COLUMNS}
    assert before.stopped == after.stopped == {}
    with duckdb.connect() as con:
        for slug in SLUGS:
            names = [name for name, *_ in con.execute(
                f"DESCRIBE SELECT * FROM read_parquet({sql_text(str(items_path(unflagged / 'tables', slug, DAY)))}, "
                "hive_partitioning = false)").fetchall()]
            assert "weighed" not in names and "code" in names, slug


def test_the_outcome_gives_each_store_types_count_today(tmp_path):
    """W6: the outcome gives each store type's count of weighed products today, its items report's, in the site's
    order. DAY's Shufersal items table by hand, two weighed at Sheli and one at Deal, and the day before's with other
    counts; the other chains' tables of DAY, extracted or Osher Ad's by hand, mark none."""
    sheli, deal = "shufersal-sheli", "shufersal-deal"
    x, y = "2000000000077", "2000000000084"   # synthetic GS1 codes
    data, site = tree(tmp_path), tmp_path / "site"
    _table(data / "tables", "shufersal", DAY, rows=[_row(sheli, x, "7.00", weighed=True),
                                                    _row(sheli, y, "3.00", weighed=True),
                                                    _row(deal, x, "7.00", weighed=True), _row(deal, y, "3.00")])
    _table(data / "tables", "shufersal", DAY - timedelta(days=1), rows=[_row(sheli, x, "7.00", weighed=True),
                                                                        _row(deal, x, "7.00")])
    outcome = _build(data, site)
    assert outcome.weighed == {column.key: {sheli: 2, deal: 1}.get(column.key, 0) for column in COLUMNS}
    assert list(outcome.weighed) == [column.key for column in COLUMNS]


def test_a_store_type_that_stops_marking_is_in_the_outcome(tmp_path):
    """W6: Osher Ad marks milk weighed the day before DAY and nothing on DAY; the outcome names it, with DAY's count,
    the day before's and that day. The other store types, with no earlier day of records or none marked, are not named."""
    data, site = tree(tmp_path), tmp_path / "site"
    _table(data / "tables", OSHER, DAY - timedelta(days=1),
           rows=[_row(OSHER, MILK, "6.15", weighed=True), _row(OSHER, PASTA, "4.90"), _row(OSHER, EGGS, "11.60"),
                 _row(OSHER, B, "9.90"), _row(OSHER, C, "2.50", wide=False)])
    outcome = _build(data, site)
    assert outcome.stopped == {OSHER: (0, 1, DAY - timedelta(days=1))}


def test_rami_levys_gifts_passing_their_limit_are_in_the_outcome_alone(tmp_path, monkeypatch):
    """q92: Rami Levy's items reports count 14 store copies dropped for a RewardType 6 link on DAY and 1 the day before;
    the outcome gives both counts and the day before, and no file the build writes differs for them: the same day built
    with 1 on DAY too names no chain and writes the same bytes (the run id's random part fixed, as above)."""
    monkeypatch.setattr(collector.run.secrets, "token_hex", lambda nbytes: "abcd")
    rami, before, sites = "ramilevy", DAY - timedelta(days=1), {}
    for count in (14, 1):
        data, site = tree(tmp_path / str(count)), tmp_path / str(count) / "site"
        _table(data / "tables", rami, before, rows=[_row(rami, MILK, "6.10")], promotions={"gifts": 1})
        _table(data / "tables", rami, DAY, rows=[_row(rami, MILK, "6.10")], promotions={"gifts": count})
        outcome = _build(data, site)
        assert outcome.gifts_passed == ({rami: (14, (1, before))} if count == 14 else {})
        sites[count] = _files(site)
    assert sites[14] == sites[1]


def test_the_command_says_what_the_hand_build_left_to_the_site_run(tmp_path, capsys, monkeypatch, caplog):
    """The day's file as synced, the days due that only the site run scores, those out of reach, a chain's promotions
    not read: each said in a line, with no product name. The command reads memory through the module's `read`, found
    as it runs, so a test gives a Counting reader in its place and no test reads the machine (q85)."""
    monkeypatch.setattr(shop_build, "read", Counting())
    data, site = tree(tmp_path), tmp_path / "site"
    error = "carrefour: PromoFull7290055700007-001-002-20260101-0800.gz: RewardType 7 not seen in the chain's files"
    _table(data / "tables", "carrefour", DAY, rows=[_row("carrefour-market", MILK, "7.35")], error=error)
    body = _frozen_file(((OSHER, EGGS),))
    frozen = [_synced(data, T, _frozen_file(), datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc)),
              _synced(data, FAR, _frozen_file(), datetime(2025, 9, 3, 10, 0, tzinfo=timezone.utc)),
              _synced(data, DAY, body, STAMP)]
    _published_ledger(site, *frozen)
    with caplog.at_level(logging.INFO, logger="shopper"):
        assert main(["--day", "2026-01-01", "--data", str(data), "--site", str(site), "--basket", str(BASKET),
                     "--min-items", "1", "--collected-by", "11:48"], clock=ticking(AFTER)) == 0
    assert "memory history: peak 1, now 10, used 100, cache None MiB" in caplog.messages
    out = capsys.readouterr().out
    assert (f"forecasts: same, 1 row, SHA-256 {_sha(body)}, S3 time 2026-01-01T10:33:07Z") in out
    assert "due, scored only by the site run in Lambda: 2025-12-18" in out
    assert "out of reach, never scored: 2025-09-03" in out
    assert f"promotions not read: {error}" in out
    assert "data files new to the site: site-days/2026-01-01.json, days/2026-01-01.json" in out
    assert "חלב" not in out and "ספגטי" not in out



def test_the_scorecard_reads_only_the_days_the_build_can_know_of(tmp_path):
    """F3: a summary of a day whose window closes after the build's day (a later build's) is no part of this day's
    record, so an earlier day's rebuild keeps its scorecard and its scored days."""
    data, site = tree(tmp_path), tmp_path / "site"
    for seen in (T, DAY - timedelta(days=13)):
        path = summary_path(data / "tables", seen)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(summary_json(DaySummary(day=seen, frozen_at=datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc),
                                                 on_time=True, model_version="1", target_version="1", by_column={})))
    _build(data, site)
    assert _site_day(site)["scored_days"] == [T.isoformat()]


def test_the_site_publishes_the_scores_file_the_archive_holds(tmp_path):
    """Task 13's carry: the site's scores file is what `put_scores` returns: a stored file of the same rows in other
    gzip bytes is published as stored."""
    first = _archive()
    _put_frozen(first, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    _build(tree(tmp_path / "a"), tmp_path / "a" / "site", ArchiveFreezer(first, NOW))
    made = first.objects[scores_archive_key(T)].body
    stored = gzip.compress(gzip.decompress(made), compresslevel=1, mtime=0)
    assert stored != made                                                # the premise
    archive = _archive()
    _put_frozen(archive, T, datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc))
    archive.put_scores(T, stored, datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc))
    data, site = tree(tmp_path / "b"), tmp_path / "b" / "site"
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert (site / scores_site_key(T)).read_bytes() == stored and outcome.scores_differ == []



# ---- finding 1: a day the Mac publishes without forecasts stays so ----

def test_the_hand_build_stops_before_the_cutoff_on_a_day_the_site_run_can_freeze(tmp_path):
    """Finding 1's ruling (a): a day with forecasts, no synced file and no ledger line, before its cutoff, is one the
    site run can still freeze; a hand build that published it without would leave the site run's freeze unpublishable,
    so it stops, writing no page, and says what to do."""
    data, site = tree(tmp_path), tmp_path / "site"
    with pytest.raises(NotFrozenYet) as raised:
        _build(data, site, now=NOW)
    message = str(raised.value)
    assert "2026-01-01" in message and "site run" in message and "midnight" in message
    assert not list(site.rglob("*.html")) and not site_day_path(site, DAY).exists()
    assert _build(data, site, now=datetime(2026, 1, 1, 22, 0, tzinfo=timezone.utc)).frozen is None   # at the cutoff


def test_a_day_with_no_forecast_builds_by_hand_before_the_cutoff(tmp_path):
    data, site = tree(tmp_path, history=False), tmp_path / "site"
    assert _build(data, site, now=NOW).frozen is None


def test_the_site_run_never_freezes_a_day_published_without_forecasts(tmp_path):
    """Finding 1's ruling (b): the site-day file of the day already says forecasts "none": the site run freezes
    nothing, though before the cutoff by its clock, and the day goes up unchanged."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site)                                                  # the Mac, past the cutoff: "none"
    assert _site_day(site)["forecasts"]["status"] == "none"
    archive = _archive()
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert outcome.frozen is None and archive_key(DAY) not in archive.objects and outcome.unchanged
    assert not (site / "forecasts").exists()


def test_a_hand_build_past_the_cutoff_then_the_site_run_freezes_nothing_and_refuses_nothing(tmp_path):
    """The whole sequence: the Mac builds the day after its midnight, then the site run builds it: no freeze, no
    refusal, the site-day file as the Mac published it."""
    data, site = tree(tmp_path), tmp_path / "site"
    _build(data, site, now=AFTER)
    published = site_day_path(site, DAY).read_bytes()
    archive = _archive()
    outcome = _build(data, site, ArchiveFreezer(archive, AFTER_LATER), now=AFTER_LATER)
    assert (outcome.frozen, outcome.unchanged, archive.objects) == (None, True, {})
    assert site_day_path(site, DAY).read_bytes() == published
    # a day published without forecasts is no day the site run can still freeze: the Mac never stops on it
    assert _build(data, site, now=NOW).unchanged


# ---- a day out of reach alerts once ----

def test_a_day_first_out_of_reach_is_told_apart_from_those_already_out(tmp_path):
    """The ruling on the reviewer's (b): the site-day file lists every frozen day out of the read's reach, and the
    outcome names apart those the previous published site-day file did not list, the only ones the site run's /fail
    is for."""
    data, site = tree(tmp_path), tmp_path / "site"
    archive = _archive()
    later = DAY - timedelta(days=100)
    _put_frozen(archive, FAR, datetime(2025, 9, 3, 10, 0, tzinfo=timezone.utc))
    _put_frozen(archive, later, datetime(2025, 9, 23, 10, 0, tzinfo=timezone.utc))
    for seen, listed in ((DAY - timedelta(days=3), []), (DAY - timedelta(days=2), [FAR.isoformat()])):
        path = site_day_path(site, seen)                                # the latest before the day is the previous
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"day": seen.isoformat(), "out_of_reach": listed}), encoding="utf-8")
    for stray in ("20251231.json", "notes.json"):                       # no site-day file's name: passed over
        (site / "site-days" / stray).write_text(json.dumps({"out_of_reach": []}), encoding="utf-8")
    outcome = _build(data, site, ArchiveFreezer(archive, NOW))
    assert (outcome.out_of_reach, outcome.newly_out_of_reach) == ([FAR, later], [later])
    assert _site_day(site)["out_of_reach"] == [FAR.isoformat(), later.isoformat()]
    again = _build(data, site, ArchiveFreezer(archive, LATER), now=LATER)   # the day's own file is no previous one
    assert again.unchanged and again.newly_out_of_reach == [later]
    alone = tmp_path / "alone"
    first = _build(tree(alone), alone / "site", ArchiveFreezer(archive, NOW))
    assert first.newly_out_of_reach == [FAR, later]                     # no earlier file: every one is new


# ---- the word index (q50, the product-names plan's Task 3) ----

def _word_files(site: Path) -> dict[str, bytes]:
    """Every file under the site's search/w/, by key."""
    return {path.relative_to(site).as_posix(): path.read_bytes() for path in sorted((site / WORD_FOLDER).rglob("*"))
            if path.is_file()}


def _lists(held: dict[str, bytes]) -> dict[str, bytes]:
    """The lists of words by first letter (q69) among the word files `held`."""
    return {key: body for key, body in held.items() if key.startswith(f"{SPELL_FOLDER}/")}


def _figures(held: dict[str, bytes], published=True) -> WordFigures:
    """The figures of the word files `held`: its node files', its manifest's bytes and nodes, and, apart from the node
    files, its lists of words by first letter (q69)."""
    lists = _lists(held)
    nodes = {key: body for key, body in held.items() if key != WORD_MANIFEST and key not in lists}
    return WordFigures(files=len(nodes), bytes=sum(map(len, nodes.values())),
                       largest=max(map(len, nodes.values())), manifest=len(held[WORD_MANIFEST]),
                       nodes=len(json.loads(held[WORD_MANIFEST])["nodes"]), published=published, lists=len(lists),
                       lists_largest=max(map(len, lists.values())))


def test_the_build_writes_the_word_index_beside_the_pieces(tmp_path, monkeypatch):
    """The word index of the covered products' published names (no extras), as `wordindex.files` makes it, under
    search/w/ beside today's pieces, each file written as it is made: the manifest and every file among the pages
    written, and the outcome's figures the files' own."""
    data, site = tree(tmp_path), tmp_path / "site"
    calls = []

    def recorded(covered_now, extras=None):
        calls.append((covered_now, extras))
        for key, body in real_word_files(covered_now, extras):
            yield key, body
            assert (site / key).read_bytes() == body, key           # written before the next file is made

    monkeypatch.setattr(shop_build, "word_files", recorded)
    outcome = _build(data, site)
    [(covered_now, extras)] = calls
    assert extras == {} and sorted(covered_now) == sorted([MILK, PASTA, EGGS, A, B])
    held = _word_files(site)
    assert held == dict(real_word_files(covered_now))
    assert WORD_MANIFEST in held and len(held) > 1
    assert set(held) <= set(outcome.pages)
    assert (site / "search" / "pieces.json").is_file()                 # beside today's pieces
    assert outcome.words == _figures(held)
    assert outcome.words.largest <= PIECE_MAX and outcome.words.files >= outcome.words.nodes


def test_the_build_takes_no_probe():
    """The measuring probe (stand-in names of a size, `words_probe`) is retired with the word index's switch (the
    product-names plan's Task 9): the build files the published names alone, and its figures name no probe."""
    assert "words_probe" not in inspect.signature(build_site).parameters
    assert [field.name for field in fields(WordFigures)] == ["files", "bytes", "largest", "manifest", "nodes",
                                                             "published", "lists", "lists_largest"]


def test_the_command_prints_the_word_index_on_a_line_of_its_own(tmp_path, capsys, monkeypatch):
    """The hand build's `pages` line counts the product pages and the others, the word index's files not among them;
    the word index has a line of its own: its node files, their bytes, the largest's, the manifest's bytes and nodes,
    the lists of words and the largest's bytes (q69), and its step's seconds (the Phase 1 review's F2; the figures the
    plan's Task 4 Step 4 reads)."""
    data, site = tree(tmp_path), tmp_path / "site"
    outcomes = []

    def kept(*args, **kwargs):
        outcomes.append(build_site(*args, **kwargs))
        return outcomes[-1]

    monkeypatch.setattr(shop_build, "build_site", kept)
    monkeypatch.setattr(shop_build, "read", Counting())   # the command's reader (q85)
    assert main(["--day", "2026-01-01", "--data", str(data), "--site", str(site), "--basket", str(BASKET),
                 "--min-items", "1", "--collected-by", "11:48"], clock=ticking(AFTER)) == 0
    [outcome] = outcomes
    out = capsys.readouterr().out
    words, figures = [key for key in outcome.pages if key.startswith("search/w/")], outcome.words
    assert len(words) == figures.files + figures.lists + 1                  # the node files, the lists, the manifest
    assert figures.files > 0 and figures.lists > 0
    assert f"\npages: 5 product pages and {len(outcome.pages) - 5 - len(words):,} others\n" in out
    assert (f"\nword index: {figures.files:,} files, {figures.bytes:,} bytes, the largest {figures.largest:,}; the "
            f"manifest {figures.manifest:,} bytes, {figures.nodes:,} nodes; {figures.lists:,} lists of words, the "
            f"largest {figures.lists_largest:,}; {outcome.seconds['words']:.1f} s\n") in out


def test_the_words_step_is_timed_and_logged(tmp_path, caplog):
    """The word index is the build's step `words`, after the one pass, and the history and the covered registry its
    first, `history` (q85): each step's seconds in the outcome and its line in the log as it ends (`STEP_LINE`)."""
    data, site = tree(tmp_path), tmp_path / "site"
    with caplog.at_level(logging.INFO, logger="shopper"):
        outcome = _build(data, site)
    assert list(outcome.seconds) == ["history", "names", "scoring", "pass", "words"]
    assert all(isinstance(took, float) and took >= 0 for took in outcome.seconds.values())
    lines = [re.fullmatch(r"step (\w+): (\d+\.\d) s", record.getMessage()) for record in caplog.records]
    assert [found[1] for found in lines if found] == ["history", "names", "scoring", "pass", "words"]
    assert [float(found[2]) for found in lines if found and found[1] == "words"] == [
        float(f"{outcome.seconds['words']:.1f}")]


@pytest.mark.parametrize("extract", [True, False])
def test_the_history_step_times_the_load_and_the_registry(tmp_path, monkeypatch, extract):
    """The step `history` times the history load (`load`), the previous registry's day and the covered registry
    (`covered`: the first read of the 91 days' items tables, and the registry's write), and nothing on either side: not
    the extraction (the Mac's) or the check of the fetched tables (Lambda's) before it, so the Mac's figure and
    Lambda's mean the same, nor the read of the day's items reports after it (q85: the plan's decision and the final
    review's ruling). The build's clock is a stand-in that only the step before the load (100 s), the load (1 s), the
    covered registry (10 s) and each items path found after it (1,000 s) move, each the real one wrapped."""
    clock, calls = [0.0], []

    def moving(name, seconds, real):
        def moved(*args, **kwargs):
            clock[0] += seconds
            calls.append(name)
            return real(*args, **kwargs)
        return moved

    monkeypatch.setattr(shop_build, "time", SimpleNamespace(perf_counter=lambda: clock[0]))
    for name, seconds in (("_extract", 100.0), ("_fetched", 100.0), ("load", 1.0), ("covered", 10.0),
                          ("items_path", 1000.0)):
        monkeypatch.setattr(shop_build, name, moving(name, seconds, getattr(shop_build, name)))
    data, site = tree(tmp_path), tmp_path / "site"
    outcome = _build(data, site, extract=extract)
    # each wrapped step ran once, and the reports' read (an items path a chain) came right after the covered registry
    before = "_extract" if extract else "_fetched"
    assert [calls.count(name) for name in (before, "load", "covered")] == [1, 1, 1]
    assert calls[calls.index("covered") + 1:] == ["items_path"] * len(SLUGS)
    assert outcome.seconds["history"] == 11.0


def test_each_build_step_reads_memory_as_it_ends(tmp_path, caplog):
    """q85 (docs/site-run-memory.md, sections 2 and 3): as each of the build's four steps ends, its memory is read
    (`shopper.memory.take`), kept in the outcome under the step's name, in the steps' order, and logged right after
    the step's own line, so a run stopped later still leaves the readings of the steps it finished."""
    data, site = tree(tmp_path), tmp_path / "site"
    with caplog.at_level(logging.INFO, logger="shopper"):
        outcome = _build(data, site, memory=Counting())
    assert outcome.memory == {"history": {"peak": 1, "now": 10, "used": 100, "cache": None},
                              "names": {"peak": 2, "now": 20, "used": 200, "cache": None},
                              "scoring": {"peak": 3, "now": 30, "used": 300, "cache": None},
                              "pass": {"peak": 4, "now": 40, "used": 400, "cache": None},
                              "words": {"peak": 5, "now": 50, "used": 500, "cache": None}}
    assert list(outcome.memory) == ["history", "names", "scoring", "pass", "words"]
    lines = [re.match(r"(step|memory) (\w+): ", record.getMessage()) for record in caplog.records]
    assert [(found[1], found[2]) for found in lines if found] == [
        ("step", "history"), ("memory", "history"), ("step", "names"), ("memory", "names"),
        ("step", "scoring"), ("memory", "scoring"), ("step", "pass"), ("memory", "pass"),
        ("step", "words"), ("memory", "words")]


def test_a_manifest_over_its_cap_publishes_the_empty_manifest(tmp_path, monkeypatch):
    """Call 28: a manifest over MANIFEST_MAX is not written; the empty manifest goes in its place, so the script reads
    today's list only, and the figures say so, the manifest's bytes the real one's. The node files are written all the
    same, named by no manifest, and the site check passes."""
    data, site = tree(tmp_path / "whole"), tmp_path / "whole" / "site"
    whole = _build(data, site)
    real = _word_files(site)[WORD_MANIFEST]
    monkeypatch.setattr(shop_build, "MANIFEST_MAX", len(real) - 1)
    data, site = tree(tmp_path / "over"), tmp_path / "over" / "site"
    over = _build(data, site)
    held = _word_files(site)
    assert held[WORD_MANIFEST] == EMPTY_MANIFEST
    assert {key: body for key, body in held.items() if key != WORD_MANIFEST} == {
        key: body for key, body in _word_files(tmp_path / "whole" / "site").items() if key != WORD_MANIFEST}
    assert over.words == replace(whole.words, published=False) and over.words.manifest == len(real)
    assert not [problem for problem in check_site(site) if WORD_FOLDER in problem]
    monkeypatch.setattr(shop_build, "MANIFEST_MAX", len(real))                # at its cap: published
    data, site = tree(tmp_path / "at"), tmp_path / "at" / "site"
    assert _build(data, site).words.published and _word_files(site)[WORD_MANIFEST] == real


def test_a_list_over_its_limit_publishes_an_empty_list(tmp_path, monkeypatch):
    """q69: a list of words over PIECE_MAX is not written; the empty list goes in its place, so no close spelling is
    offered for that letter, and the figures give the list's bytes as made. Every other file is as it was, and the site
    check passes. A list at the limit is written."""
    data, site = tree(tmp_path / "whole"), tmp_path / "whole" / "site"
    whole, real = _build(data, site), _word_files(site)
    largest = whole.words.lists_largest
    over = {key for key, body in _lists(real).items() if len(body) == largest}
    assert len(over) == 2 < whole.words.lists                       # this tree's two largest lists are of one size
    monkeypatch.setattr(shop_build, "PIECE_MAX", largest - 1)
    data, site = tree(tmp_path / "over"), tmp_path / "over" / "site"
    outcome = _build(data, site)
    assert _word_files(site) == real | dict.fromkeys(over, EMPTY_SPELLINGS) and EMPTY_SPELLINGS == b"{}"
    assert outcome.words == whole.words
    assert not [problem for problem in check_site(site) if WORD_FOLDER in problem]
    monkeypatch.setattr(shop_build, "PIECE_MAX", largest)                     # at its limit: written
    data, site = tree(tmp_path / "at"), tmp_path / "at" / "site"
    assert _build(data, site).words == whole.words and _word_files(site) == real


# ---- the model's names (q50, the product-names plan's Task 17) ----

# Synthetic readings of two of the tree's covered products, in a names file of a registry before DAY.
MILK_READING = Reading(MILK, "Milk 3%", ("חלב",), "", None)
PASTA_READING = Reading(PASTA, "Spaghetti", ("פסטה",), "", None)
NAMES_FILE = names_file([MILK_READING, PASTA_READING], DAY - timedelta(days=3))
EARLIER, NEWER = "2025-12-30.1", "2025-12-31.1"        # two releases dated before DAY


def test_the_word_entries_carry_the_model_names(tmp_path, monkeypatch):
    """The build files the model's names of the release it uses in the word index (`shopper.release.extras`): each
    product's English name and Hebrew names searched, the English shown unless held; the site-day file names the
    release used and holds its names block; the outcome names the release tried and used, with no cause; no alert."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _put(store, NEWER, NAMES_FILE, held=(PASTA,))
    calls = []

    def recorded(covered_now, extras=None):
        calls.append((covered_now, extras))
        yield from real_word_files(covered_now, extras)

    monkeypatch.setattr(shop_build, "word_files", recorded)
    outcome = _build(data, site, names=ArchiveNames(store))
    [(covered_now, extras)] = calls
    assert extras == {MILK: Extra("Milk 3%", ("Milk 3%", "חלב")), PASTA: Extra("", ("Spaghetti", "פסטה"))}
    held = _word_files(site)
    assert held == dict(real_word_files(covered_now, extras)) != dict(real_word_files(covered_now))
    found = _site_day(site)
    assert found["inputs"]["names_used"] == _key(NEWER) and "names_tried" not in found["inputs"]
    assert found["names"] == {"with": 2, "without": 3, "held": 1, "shown": 1,
                              "skipped": {"not in the registry": 0, "fails a check": 0}}
    assert (outcome.names_tried, outcome.names_used, outcome.names_cause) == (_key(NEWER), _key(NEWER), None)
    assert outcome.names_alerts == []


def test_a_build_with_no_release_writes_no_names(tmp_path):
    """No names source, or one with no release file: the site-day file and the word index are as before Task 17."""
    for name, source in (("none", None), ("empty", ArchiveNames(_archive()))):
        data, site = tree(tmp_path / name), tmp_path / name / "site"
        outcome = _build(data, site, names=source)
        found = _site_day(site)
        assert "names" not in found and set(found["inputs"]) == {"items_tables", "registry"}
        assert (outcome.names_tried, outcome.names_used, outcome.names_cause) == (None, None, None)
        assert outcome.names_alerts == []


@pytest.mark.parametrize("case", ["fell back", "none used"])
def test_the_release_tried_and_the_cause_go_to_the_outcome_alone(tmp_path, case):
    """R15: the release tried first and the cause are this run's, in the outcome for the site run's summary and its
    alerts, never in the site-day file: a morning that fell back to an earlier release (the newer one's names file
    missing) writes the earlier one's key and block; a morning with no release used writes no block and no key."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _fell_back(store) if case == "fell back" else _none_used(store)
    outcome = _build(data, site, names=ArchiveNames(store))
    cause = f"release {NEWER} not used: the names file is missing"
    used = _key(EARLIER) if case == "fell back" else None
    assert (outcome.names_tried, outcome.names_used, outcome.names_cause) == (_key(NEWER), used, cause)
    assert outcome.names_alerts == [f"names: {cause}"]
    found = _site_day(site)
    assert found["inputs"].get("names_used") == used and "names_tried" not in found["inputs"]
    assert ("names" in found) == (case == "fell back") and "cause" not in found.get("names", {})
    assert cause not in json.dumps(found, ensure_ascii=False)


def test_the_names_alerts_reach_the_outcome(tmp_path):
    """The block's alerts, against the latest published site-day file before the day, join the release's in the
    outcome's `names_alerts`, for the site run's alert: here the products with an English name fell from 5 to 2."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _put(store, NEWER, NAMES_FILE)
    earlier = site_day_path(site, DAY - timedelta(days=1))
    earlier.parent.mkdir(parents=True)
    earlier.write_text(json.dumps({"out_of_reach": [], "names": {"with": 5, "without": 0}}), encoding="utf-8")
    outcome = _build(data, site, names=ArchiveNames(store))
    assert outcome.names_alerts == ["names: products with an English name fell from 5 to 2"]


def _fell_back(store):
    _put(store, EARLIER, NAMES_FILE)
    _put(store, NEWER, NAMES_FILE, put_names=False)


def _none_used(store):
    _put(store, NEWER, NAMES_FILE, put_names=False)


class _Listed:
    """A NameSource over `source` that records the prefix of each listing."""

    def __init__(self, source):
        self.source, self.listed = source, []

    def keys(self, prefix):
        self.listed.append(prefix)
        return self.source.keys(prefix)

    def get(self, key):
        return self.source.get(key)


@pytest.mark.parametrize("case", ["clean", "fell back", "a cause, none used"])
def test_a_same_day_rerun_uses_the_release_its_day_names(tmp_path, case):
    """R8 as R15 changed it: a rerun of a published day uses the release its site-day file names, alone, or none when
    it names none, with no listing either way; nothing is copied from the published file: its counts are worked out
    again, so with the same release and registry the day compares equal, and the release tried and the cause are the
    rerun's own, with no alert: a clean day (a newer release since is not used), a day that fell back to an earlier
    release (the newer one still failing), and a day with a cause and none used (one passing since is not used)."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    {"clean": lambda: _put(store, EARLIER, NAMES_FILE), "fell back": lambda: _fell_back(store),
     "a cause, none used": lambda: _none_used(store)}[case]()
    first = _build(data, site, names=ArchiveNames(store))
    published = _site_day(site)
    used = {"clean": EARLIER, "fell back": EARLIER, "a cause, none used": None}[case]
    assert published["inputs"].get("names_used") == (used and _key(used))
    assert ("names" in published) == (used is not None)
    assert bool(first.names_alerts) == (case != "clean")
    if case == "clean":
        _put(store, NEWER, NAMES_FILE)
    elif case == "a cause, none used":
        _put(store, EARLIER, NAMES_FILE)
    listed = _Listed(ArchiveNames(store))
    again = _build(data, site, names=listed, now=AFTER_LATER)
    assert again.unchanged and _site_day(site) == published
    assert listed.listed == []
    assert (again.names_tried, again.names_used, again.names_cause) == (used and _key(used), used and _key(used), None)
    assert again.names_alerts == []


def test_a_published_days_release_that_now_fails_stops_the_rerun(tmp_path):
    """The release a published day names, failing now, is not replaced by an earlier one: no release is used, so the
    day loses its release used and its names block, and B12 stops the rerun (R8, R15); revised, the day has neither,
    and the cause and its alert are the rerun's own."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _put(store, EARLIER, NAMES_FILE)
    _put(store, NEWER, NAMES_FILE)
    _build(data, site, names=ArchiveNames(store))
    assert _site_day(site)["inputs"]["names_used"] == _key(NEWER)
    store.objects.pop(f"names/runs/{NEWER[:10]}/000000Z-live-1000/names.jsonl")
    with pytest.raises(RevisionNeeded, match="inputs, names differ"):
        _build(data, site, names=ArchiveNames(store), now=AFTER_LATER)
    revised = _build(data, site, names=ArchiveNames(store), now=AFTER_LATER, revise="the names file is gone")
    found = _site_day(site)
    assert revised.revised and "names" not in found and set(found["inputs"]) == {"items_tables", "registry"}
    cause = f"release {NEWER} not used: the names file is missing"
    assert (revised.names_tried, revised.names_used, revised.names_cause) == (_key(NEWER), None, cause)
    assert revised.names_alerts == [f"names: {cause}"]


def test_each_names_alert_is_logged_as_the_names_step_ends(tmp_path, caplog):
    """Each names alert goes into the run's log as the names step ends, a warning of its own, word for word and in
    `names_alerts`' order (the release's, then the block's), before the step's line: so the log says why a release
    was not used on any run that reaches the step, one that stops later included (the handoff review of 2026-12-16).
    Here a morning that fell back to the earlier release, the newer one's names file missing, and whose products with
    an English name fell from 5 to 2."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _fell_back(store)
    earlier = site_day_path(site, DAY - timedelta(days=1))
    earlier.parent.mkdir(parents=True)
    earlier.write_text(json.dumps({"out_of_reach": [], "names": {"with": 5, "without": 0}}), encoding="utf-8")
    with caplog.at_level(logging.INFO, logger="shopper"):
        outcome = _build(data, site, names=ArchiveNames(store))
    assert outcome.names_alerts == [f"names: release {NEWER} not used: the names file is missing",
                                    "names: products with an English name fell from 5 to 2"]
    ours = [record for record in caplog.records if record.name == "shopper.build"]
    warned = [at for at, record in enumerate(ours) if record.levelno == logging.WARNING]
    assert [ours[at].getMessage() for at in warned] == outcome.names_alerts
    step = next(at for at, record in enumerate(ours) if record.getMessage().startswith("step names: "))
    assert warned == list(range(step - len(warned), step))


def test_a_stopped_rerun_logs_why_its_release_failed(tmp_path, caplog):
    """A rerun of a published day whose release now fails stops (B12's RevisionNeeded, naming `inputs` and `names`
    among what differs, never why), and the release's cause is in the run's log before the stop, a warning word for
    word as its alert (the handoff review of 2026-12-16): the outcome that carries the alerts is never returned. Here
    the release's names file holds other bytes."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _put(store, NEWER, NAMES_FILE)
    _build(data, site, names=ArchiveNames(store))
    assert _site_day(site)["inputs"]["names_used"] == _key(NEWER)
    store._put_plain(f"names/runs/{NEWER[:10]}/000000Z-live-1000/names.jsonl", NAMES_FILE + b"\n",
                     "application/x-ndjson")
    with caplog.at_level(logging.WARNING, logger="shopper"), \
            pytest.raises(RevisionNeeded, match="inputs, names differ"):
        _build(data, site, names=ArchiveNames(store), now=AFTER_LATER)
    # the warnings of both builds (the first, clean, gives none): basket.handler, once imported, sets `shopper` to INFO
    warned = [(record.name, record.levelno, record.getMessage()) for record in caplog.records
              if record.levelno >= logging.WARNING]
    assert warned == [("shopper.build", logging.WARNING,
                       f"names: release {NEWER} not used: the names file's SHA-256 differs")]


# The English name on the pages (q50, the product-names plan's Task 18 and its rulings T18-R2 and T18-R4)

ENGLISH_LINE = f'<li class="english"><span class="by-ai" lang="en">Milk 3%</span> {words.ENGLISH_LABEL}</li>'


def _names_on_pages(site: Path) -> dict[str, bool]:
    """Whether each covered product's page shows an English line, by barcode."""
    return {code: 'class="english"' in (site / page_path(code)).read_text(encoding="utf-8")
            for code in (MILK, PASTA, EGGS, A, B)}


def _method_names(site: Path) -> str | None:
    found = re.search(r'<section id="names">(.*?)</section>', (site / "method.html").read_text(encoding="utf-8"))
    return found and found.group(1)


SHOWN_SECTION = ("<h2>English names written by AI</h2><p>1 of the 5 products here shows an English name written by AI; "
                 "1 more has one that is not shown, because it did not pass a check; 3 have none yet.</p>"
                 f"<p>{words.NAMES_READ}</p><p>{words.NAMES_FIRST_READ}</p><p>{words.NAMES_COST}</p>")


def test_the_product_pages_show_the_release_s_english_names(tmp_path):
    """T18-R2: the build gives each product page its English name as shown (`shopper.release.english`): a shown
    release's, on the product with a reading that is not held, the line the site check passes; none on a held product,
    a product with no reading, or any product of a search-only release, a release with names off or no release."""
    cases = {"shown": dict(held=(PASTA,)), "search-only": dict(shown=False), "names off": dict(names_on=False),
             "no release": None}
    for case, fields_ in cases.items():
        data, site = tree(tmp_path / case), tmp_path / case / "site"
        store = _archive()
        if fields_ is not None:
            _put(store, NEWER, NAMES_FILE, **fields_)
        _build(data, site, names=ArchiveNames(store))
        assert _names_on_pages(site) == {code: case == "shown" and code == MILK for code in (MILK, PASTA, EGGS, A, B)}
        if case == "shown":
            assert ENGLISH_LINE in (site / page_path(MILK)).read_text(encoding="utf-8")
            assert check_site(site) == []


def test_the_pages_with_a_search_box_say_ai_translated_the_names_only_when_names_show(tmp_path):
    """The owner's read of 2026-12-22: the root (q107) and each store type's front page carry the line under the search
    box, once, on a day whose release has names on and is shown; with a search-only release, one with names off or no
    release every one of them is the one without it, byte for byte."""
    line = f"<small>{words.ENGLISH_NOTE}</small>"
    drawn = {}
    for case, fields_ in {"no release": None, "search-only": dict(shown=False), "names off": dict(names_on=False),
                          "shown": dict(held=(PASTA,))}.items():
        data, site = tree(tmp_path / case), tmp_path / case / "site"
        store = _archive()
        if fields_ is not None:
            _put(store, NEWER, NAMES_FILE, **fields_)
        _build(data, site, names=ArchiveNames(store))
        drawn[case] = {path: (site / path).read_text(encoding="utf-8")
                       for path in ("index.html", *(store_path(column.key) for column in COLUMNS))}
    for key, plain in drawn["no release"].items():
        assert words.ENGLISH_NOTE not in plain, key
        assert drawn["search-only"][key] == drawn["names off"][key] == plain, key
        assert drawn["shown"][key].count(line) == 1 and drawn["shown"][key].replace(line, "") == plain, key


def test_the_pages_drawn_again_keep_the_english_name(tmp_path):
    """T18-R2: an unchanged rerun given another collected-by time draws the product pages again at the published time
    (test_the_pages_show_the_day_as_published), each still with its English name."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _put(store, NEWER, NAMES_FILE, held=(PASTA,))
    _build(data, site, names=ArchiveNames(store))
    again = build_site(DAY, data, site, AFTER_LATER, "15:00", ReadOnlyFreezer(data), basket_path=BASKET, min_items=1,
                       memory=Counting(), names=ArchiveNames(store))
    assert again.unchanged and _site_day(site)["collected_by"] == "11:48"
    milk = (site / page_path(MILK)).read_text(encoding="utf-8")
    assert ENGLISH_LINE in milk and "collected by 11:48 Israel time" in _text(site / page_path(MILK))
    assert _names_on_pages(site) == {code: code == MILK for code in (MILK, PASTA, EGGS, A, B)}


def test_the_method_page_counts_the_names_the_pages_show(tmp_path):
    """T18-R4 and T18-R10: the method page's names section counts the names of the site-day file the pages show, from
    its names block: the 5 covered products, 1 shown, 1 held (PASTA), 3 with none; and only when the release used has
    names on and is shown: a search-only release, a release with names off and no release show no section. A rerun
    of the published day shows the same counts."""
    for case, fields_ in {"shown": dict(held=(PASTA,)), "search-only": dict(shown=False),
                          "names off": dict(names_on=False), "no release": None}.items():
        data, site = tree(tmp_path / case), tmp_path / case / "site"
        store = _archive()
        if fields_ is not None:
            _put(store, NEWER, NAMES_FILE, **fields_)
        _build(data, site, names=ArchiveNames(store))
        assert _method_names(site) == (SHOWN_SECTION if case == "shown" else None), case
        if case == "shown":
            assert _site_day(site)["names"] | {"skipped": None} == {
                "with": 2, "without": 3, "held": 1, "shown": 1, "skipped": None}
            assert _build(data, site, names=ArchiveNames(store), now=AFTER_LATER).unchanged
            assert _method_names(site) == SHOWN_SECTION


# The Mac's command in a process of its own, as `python -m shopper.build` runs it: `main` with no logging set up, so a
# warning's message reaches stderr through Python's last-resort handler (under pytest the logging plugin's handlers
# stand in its place). Its clock and its memory reader are given, as test data never reads the clock or the machine.
COMMAND = ("import sys; from datetime import datetime; from shopper import build; from shopper.memory import Reading; "
           "build.read = lambda: Reading(None, None, None, None); "
           "sys.exit(build.main(sys.argv[2:], clock=lambda: datetime.fromisoformat(sys.argv[1])))")
ROOT = Path(__file__).parent.parent


def _command(args: list[str], now: datetime) -> subprocess.CompletedProcess:
    """COMMAND at `now` on this checkout's code, in the environment of the golden's run of its own."""
    env = os.environ | {"PYTHONPATH": str(ROOT / "src")}
    return subprocess.run([sys.executable, "-c", COMMAND, now.isoformat(), *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=300)


def _names_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("names: ")]


def test_the_command_shows_the_names_alerts_on_stderr(tmp_path):
    """A hand build's names alerts reach the screen with no logging set up: each is a warning of the build's log as
    the names step ends, printed on stderr once, on a build that finishes and on one that stops alike (the handoff
    review of 2026-12-16; its site-day file holds no cause, R15). A morning that fell back to the earlier release, the
    newer one's names file missing: the alert on stderr, none on stdout. A rerun of the day uses the release it names,
    with no cause, and shows no names line. With that release's names file then gone from the mirror, a rerun stops
    (RevisionNeeded, exit 1), the alert saying why before the stop's message."""
    data, site = tree(tmp_path), tmp_path / "site"
    store = _archive()
    _fell_back(store)
    source = ArchiveNames(store)
    for key in source.keys("names/"):                      # the sync's mirror: names/<rest> is data/names/<rest>
        path = data / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.get(key))
    args = ["--day", "2026-01-01", "--data", str(data), "--site", str(site), "--basket", str(BASKET), "--min-items", "1",
            "--collected-by", "11:48"]
    first = _command(args, AFTER)
    assert first.returncode == 0, first.stderr[-3000:]
    assert _names_lines(first.stderr) == [f"names: release {NEWER} not used: the names file is missing"]
    assert _names_lines(first.stdout) == []
    assert _site_day(site)["inputs"]["names_used"] == _key(EARLIER)
    again = _command(args, AFTER_LATER)
    assert again.returncode == 0, again.stderr[-3000:]
    assert f"site day: unchanged: {site_day_path(site, DAY)}" in again.stdout.splitlines()
    assert _names_lines(again.stdout) == _names_lines(again.stderr) == []
    (data / f"names/runs/{EARLIER[:10]}/000000Z-live-1000/names.jsonl").unlink()
    stopped = _command(args, AFTER_LATER)
    assert stopped.returncode == 1, stopped.stderr[-3000:]
    alert = f"names: release {EARLIER} not used: the names file is missing"
    lines = stopped.stderr.splitlines()
    assert _names_lines(stopped.stderr) == [alert] and _names_lines(stopped.stdout) == []
    stop = next(at for at, line in enumerate(lines) if "is published with other numbers" in line)
    assert "inputs, names differ" in lines[stop] and lines.index(alert) < stop


@pytest.mark.parametrize("given, mirror, expected", [
    (None, "data/names", "data/names"), (None, None, None), ("other", "other", "other"), ("other", None, None)])
def test_the_command_reads_the_syncs_mirror_of_names(tmp_path, monkeypatch, given, mirror, expected):
    """The Mac's --names, by default <--data>/names: FolderNames over it when its releases/ is a folder, else None."""
    seen = []

    def stopped(*args, **kwargs):
        seen.append(kwargs["names"])
        raise MissingTable("stopped")

    monkeypatch.setattr(shop_build, "build_site", stopped)
    if mirror is not None:
        (tmp_path / mirror / "releases").mkdir(parents=True)
    args = ["--day", "2026-01-01", "--collected-by", "11:48", "--data", str(tmp_path / "data")]
    assert main(args + ([] if given is None else ["--names", str(tmp_path / given)]), clock=ticking(AFTER)) == 1
    [names] = seen
    if expected is None:
        assert names is None
    else:
        assert type(names) is FolderNames and names.folder == tmp_path / expected
