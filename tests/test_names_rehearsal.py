"""The release rehearsal (docs/product-names.md, section 11; the product-names plan's Task 19 and its rulings T19-R1 to
T19-R7): eight mornings of the model's names, end to end, against a test store.

Each morning is the site run, `basket.handler`'s basket mode, at a fixed aware time, over one MemoryArchive and one
MemorySite kept from morning to morning. The first is tests/test_basket_handler.py's golden morning (`morning`: the
five chains' files and tables of 1 January 2026, three products covered); each later one is the same files stored
again under its own day, named for that day, then extracted by the extract mode (`_golden_again`). Each release is put
the evening before the morning that reads it, its id the Israel date of the upload and 1: its run's names file once,
then the release file, last, each through `put_record` (write-once, under the lock), as the Mac's release commands put
them (offline/names/release.py's `put_run`, then `put_release`). The release file goes through `put_record` alone,
without `put_release`'s checks, which would refuse every release here: each names files never put (below), and release
6's names file holds other bytes in the archive. A release's other files are named, never put (tests/test_release.py's
`_release`): the build reads only a release's names file and scorecard.

The mornings, 1 to 7 January 2026, and a rerun of the seventh:
  1. A stopped upload: a run's names file put, no release file. Published names only, no alert, no names block.
  2. Release 1, search-only, over that run's names file: each product with a reading is found by its English and its
     Hebrew model names; no page and no result line shows an English name.
  3. Release 2, shown, over the same names file: the English name on the product page and in matched results; the
     method page's section.
  4. Release 3 holds PASTA: its English name leaves its page and its result line; it is still found by its model names.
  5. Release 4, names off: the word index of published names only; `with` 0; one alert, "fell".
  6. Release 5, shown, over release 2's names file: the names are back; no alert.
  7. Release 6 names a names file the archive holds other bytes for: release 5 is used; one alert names release 6 and
     its cause.
  8. Release 7 is put on the seventh, after its morning, and the seventh is run again: the day's site-day file names
     release 5, and release 5 is used again.

What a morning shows is read where a shopper and the owner read it: the product pages and the method page the site
holds; the search results from the site's own script under Node (tests/test_search_js.py's harness), over the site's
search files; the site-day file; and the run's summary, alerts, pings and log. The names alerts are the lines that
begin "names: " (T19-R3); the golden day raises no other, so each morning's alerts are asserted whole. Names, barcodes
and prices are synthetic; nothing reads the clock.
"""
import json
import logging
import re
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from basket.chains import SLUGS
from basket.handler import Deps, run
from basket.site import MemorySite
from collector.store import check_key
from shopper import words
from shopper.product import page_path
from shopper.readings import MODEL_SPAN, Reading, names_file
from shopper.release import RELEASES, FileRef, release_body
from shopper.wordindex import MANIFEST as WORD_MANIFEST
from shopper.wordindex import node_key
from test_basket_handler import BASKET_EVENT, CFG, NO_NAMES, URL, Recorder, deps_of, pinged
from test_basket_handler import data, golden_basket, golden_columns, morning, tmp_root   # `morning` and its fixtures
from test_build import DAY, EGGS, ITEMS, MILK, PASTA
from test_memory import Counting
from test_release import _key, _release, _sha
from test_search_js import FAILED, _row, _rows, _search, _served

ISRAEL = ZoneInfo("Asia/Jerusalem")
DAYS = [DAY + timedelta(days=n) for n in range(7)]      # the seven mornings, 1 to 7 January 2026
COVERED = (MILK, PASTA, EGGS)                           # the golden day's covered products
TITLES = {code: ITEMS[code][0] for code in COVERED}     # each one's name as the chains publish it

# The model's readings of MILK and PASTA (EGGS has none), in a names file of a registry before the mornings. No
# published name holds a word of either English name, nor "טרי" or "פסטה": each product is found by these words only
# through its model's names (SEARCHES: its English word, then its Hebrew one).
REGISTRY_DAY = DAY - timedelta(days=2)
MILK_READ = Reading(MILK, "Milk 3%", ("חלב טרי",), "", None)
PASTA_READ = Reading(PASTA, "Spaghetti", ("פסטה",), "", None)
SHOWN = {MILK: "Milk 3%", PASTA: "Spaghetti"}           # each one's English name as its page shows it
SEARCHES = {MILK: ("milk", "טרי"), PASTA: ("spaghetti", "פסטה")}
NAMES = names_file([MILK_READ, PASTA_READ], REGISTRY_DAY)
RUN = "names/runs/2025-12-31/180000Z-batch-0a01/"       # the run whose upload stops before its release file
NAMES_KEY = f"{RUN}names.jsonl"
# Release 6's run: its release names the names file it was made over, SIXTH; the archive holds other bytes under that
# key, a names file that keeps its contract, so only the SHA-256 tells them apart.
SIXTH_KEY = "names/runs/2026-01-05/180000Z-batch-0a06/names.jsonl"
SIXTH = names_file([replace(MILK_READ, en="Whole milk 3%"), PASTA_READ], REGISTRY_DAY)
NOT_SIXTH = names_file([replace(MILK_READ, en="Fresh milk 3%"), PASTA_READ], REGISTRY_DAY)
NDJSON = "application/x-ndjson"

# The site-day file's names block for each kind of release used here, and the method page's counts for each shown one
# (the owner's of 2026-12-17 and 2026-12-22, T19-R2).
SKIPPED = {"not in the registry": 0, "fails a check": 0}
SHOWN_BLOCK = {"with": 2, "without": 1, "held": 0, "shown": 2, "skipped": SKIPPED}
SEARCH_ONLY_BLOCK = SHOWN_BLOCK | {"shown": 0}
HELD_BLOCK = SHOWN_BLOCK | {"held": 1, "shown": 1}
OFF_BLOCK = {"with": 0, "without": None, "held": 0, "shown": 0, "skipped": None}
SHOWN_SENTENCE = "2 of the 3 products here show an English name written by AI; 1 has none yet."
HELD_SENTENCE = ("1 of the 3 products here shows an English name written by AI; 1 more has one that is not shown, "
                 "because it did not pass a check; 1 has none yet.")

ENGLISH_LINE = re.compile('<li class="english">' + re.escape(MODEL_SPAN).replace(re.escape("{}"), "([^<]*)")
                          + re.escape(f" {words.ENGLISH_LABEL}</li>"))
NAMES_SECTION = re.compile(r'<section id="names">(.*?)</section>')


def _at(day: date, hour: int, minute: int = 0) -> datetime:
    """`hour`:`minute` UTC on `day`: two hours behind Israel's clock in January."""
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


def _evening_before(day: date) -> datetime:
    """20:00 in Israel the day before `day`: when the release `day`'s morning reads is put."""
    return _at(day - timedelta(days=1), 18)


def _golden_again(archive, day: date, tmp_root) -> None:
    """The golden morning again on `day`, as the collector and the extractions leave it: each raw file and manifest of
    DAY stored again under `day`'s keys, the date in each name, and in each manifest, `day`'s; the check's record of
    `day`; then the five chains' extractions at 11:00 in Israel (tests/test_basket_handler.py's `extracted`)."""
    at = _at(day, 9)
    dates = [(DAY.isoformat(), day.isoformat()), (f"{DAY:%Y%m%d}", f"{day:%Y%m%d}")]   # in keys, and in file names

    def redated(text: str) -> str:
        for old, new in dates:
            text = text.replace(old, new)
        return text

    for key in [key for key in archive.objects if key.startswith(("raw/", "manifests/")) and f"date={DAY}/" in key]:
        body = archive.objects[key].body
        if key.startswith("raw/"):
            archive.put_raw(redated(key), body, at)
        else:
            archive.put_record(redated(key), redated(body.decode()).encode(), at)
    check = json.dumps({"day": day.isoformat(), "alerts": []}).encode()
    archive.put_record(check_key(day, "090000Z-check-0001"), check, at)
    for slug in SLUGS:
        run(CFG, {"mode": "extract", "chain": slug}, deps_of(archive), at, tmp_root)


def _put_release(archive, at: datetime, names_key: str, names: bytes, **fields) -> str:
    """A release put at `at` over the names file at `names_key`, made over `names` (its SHA-256): its release file put
    once, through `put_record`, as `put_release` puts it; `fields` as the release file's (tests/test_release.py's
    `_release`). Its key."""
    rid = f"{at.astimezone(ISRAEL).date().isoformat()}.1"
    made = _release(rid, made_at=at.isoformat(), **fields)
    release = replace(made, files=made.files | {"names": FileRef(names_key, _sha(names))})
    archive.put_record(_key(rid), release_body(release), at)
    return _key(rid)


def _site_run(archive, site: MemorySite, at: datetime, tmp_root, caplog, event=BASKET_EVENT):
    """The site run at `at`: its summary, its deps (the pings) and the warnings the build logged, each of the
    archive's reads in `archive.reads`."""
    archive.reads.clear()
    caplog.clear()
    deps = Deps(archive=archive, site=site, ping=Recorder(), memory=Counting())
    summary = run(CFG, event, deps, at, tmp_root)
    warned = [record.getMessage() for record in caplog.records
              if record.name == "shopper.build" and record.levelno == logging.WARNING]
    return summary, deps, warned


def _names(used: str, block: dict, tried: str | None = None, cause: str | None = None) -> dict:
    """The summary's `names` of a morning that used the release at `used`, its block `block`."""
    return {"tried": tried or used, "used": used, "with": block["with"], "without": block["without"],
            "held": block["held"], "cause": cause}


def _site_day(site: MemorySite, day: date) -> dict:
    return json.loads(site.objects[f"site-days/{day.isoformat()}.json"][0])


def _word_index(site: MemorySite) -> dict[str, bytes]:
    """The word index a search reads: the manifest and each node file it names, by key. The files of an earlier morning
    that today's manifest no longer names stay in the site bucket, as nothing deletes."""
    keys = [WORD_MANIFEST]
    for prefix, (_, parts, _) in json.loads(site.objects[WORD_MANIFEST][0])["nodes"].items():
        keys += [node_key(prefix, part) for part in range(parts)] or [node_key(prefix)]
    return {key: site.objects[key][0] for key in keys}


def _english(site: MemorySite, code: str) -> str | None:
    """The English name the product's page shows, None for none; never more than one line of it."""
    page = site.objects[page_path(code)][0].decode()
    lines = ENGLISH_LINE.findall(page)
    assert page.count('class="english"') == len(lines) <= 1, code
    return lines[0] if lines else None


def _results(site: MemorySite, typed: str) -> dict[str, str]:
    """The search results' rows for `typed`, by barcode, as the site's script shows them over the site's search
    files; every file it asks for read, so no row means nothing found."""
    files = {key: body for key, (body, _, _) in site.objects.items() if key.startswith("search/")}
    html = _search([typed], _served(files))["html"]
    assert FAILED not in html, typed
    return _rows(html)


def _what_shows(site: MemorySite) -> dict:
    """What the site shows of the model's names: each product page's English name, the method page's names section
    (None for none) and, for each of SEARCHES' words, the results' rows."""
    found = NAMES_SECTION.search(site.objects["method.html"][0].decode())
    return {"pages": {code: _english(site, code) for code in COVERED}, "method": found and found.group(1),
            "results": {typed: _results(site, typed) for both in SEARCHES.values() for typed in both}}


def _expected(found: bool, shown: dict[str, str], sentence: str | None) -> dict:
    """What a morning shows (`_what_shows`) when the model's names are `found` by SEARCHES' words and the English
    names `shown` show: on their pages, and in a result for a search of the English word (a matched English name), never
    for the Hebrew one; the method page's section: `sentence`, then the three that are the same every day."""
    results = {}
    for code, (english, hebrew) in SEARCHES.items():
        results[english] = {code: _row(code, TITLES[code], shown.get(code))} if found else {}
        results[hebrew] = {code: _row(code, TITLES[code])} if found else {}
    return {"pages": {code: shown.get(code) for code in COVERED},
            "method": sentence and (f"<h2>{words.NAMES_TITLE}</h2><p>{sentence}</p><p>{words.NAMES_READ}</p>"
                                    f"<p>{words.NAMES_FIRST_READ}</p><p>{words.NAMES_COST}</p>"), "results": results}


def test_the_release_rehearsal(morning, tmp_root, caplog):
    """The eight mornings of the module's docstring, in order, each step's expectations asserted as it ends. Step 6
    raises no limit alert as well as no fall: names off at step 5 left the day before's `without` null, which starts the
    limit alert again (T19-R5), and the day has 1 product without a name, under UNREAD_LIMIT's 1,000."""
    archive, site = morning, MemorySite()
    alerted = "SiteAlert: the site went up, and:\n"

    # 1. A stopped upload: the run's names file is put the evening before, and its release file never is. The run
    # lists the releases, finds none and reads nothing the release file would name: published names only.
    archive.put_record(NAMES_KEY, NAMES, _evening_before(DAYS[0]), NDJSON)
    summary, deps, warned = _site_run(archive, site, _at(DAYS[0], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (NO_NAMES, [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    assert ("list", RELEASES) in archive.reads and ("get", NAMES_KEY) not in archive.reads
    published = _site_day(site, DAYS[0])
    assert "names" not in published and set(published["inputs"]) == {"items_tables", "registry"}
    assert _what_shows(site) == _expected(False, {}, None)
    published_names_only = _word_index(site)

    # 2. Release 1, search-only, over the run's names file: found by the model's names, shown nowhere.
    _golden_again(archive, DAYS[1], tmp_root)
    first = _put_release(archive, _evening_before(DAYS[1]), NAMES_KEY, NAMES, shown=False)
    assert first == f"{RELEASES}2026-01-01.1.json"
    summary, deps, warned = _site_run(archive, site, _at(DAYS[1], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (_names(first, SEARCH_ONLY_BLOCK), [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    published = _site_day(site, DAYS[1])
    assert (published["inputs"]["names_used"], published["names"]) == (first, SEARCH_ONLY_BLOCK)
    assert "names_tried" not in published["inputs"]
    assert _what_shows(site) == _expected(True, {}, None)

    # 3. Release 2, shown, over the same names file: each English name on its page and in a matched result, and the
    # method page's count of them.
    _golden_again(archive, DAYS[2], tmp_root)
    second = _put_release(archive, _evening_before(DAYS[2]), NAMES_KEY, NAMES)
    summary, deps, warned = _site_run(archive, site, _at(DAYS[2], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (_names(second, SHOWN_BLOCK), [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    published = _site_day(site, DAYS[2])
    assert (published["inputs"]["names_used"], published["names"]) == (second, SHOWN_BLOCK)
    assert _what_shows(site) == _expected(True, SHOWN, SHOWN_SENTENCE)
    shown_index = _word_index(site)

    # 4. Release 3 holds PASTA: its English name leaves its page and its result line, one product moves from shown to
    # held in the method page's sentence, and PASTA is still found by both its model names.
    _golden_again(archive, DAYS[3], tmp_root)
    third = _put_release(archive, _evening_before(DAYS[3]), NAMES_KEY, NAMES, held=(PASTA,))
    summary, deps, warned = _site_run(archive, site, _at(DAYS[3], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (_names(third, HELD_BLOCK), [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    published = _site_day(site, DAYS[3])
    assert (published["inputs"]["names_used"], published["names"]) == (third, HELD_BLOCK)
    assert _what_shows(site) == _expected(True, {MILK: SHOWN[MILK]}, HELD_SENTENCE)

    # 5. Release 4, names off: the word index of published names only, byte for byte the first morning's; `with` 0,
    # and one alert, the fall from yesterday's 2, on the /fail ping and in the log.
    _golden_again(archive, DAYS[4], tmp_root)
    fourth = _put_release(archive, _evening_before(DAYS[4]), NAMES_KEY, NAMES, names_on=False)
    fell = "names: products with an English name fell from 2 to 0"
    summary, deps, warned = _site_run(archive, site, _at(DAYS[4], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (_names(fourth, OFF_BLOCK), [fell], [fell])
    assert pinged(deps) == [f"{URL}/start", f"{URL}/fail"] and deps.ping.calls[1][1].startswith(f"{alerted}{fell}\n\n")
    published = _site_day(site, DAYS[4])
    assert (published["inputs"]["names_used"], published["names"]) == (fourth, OFF_BLOCK)
    assert _word_index(site) == published_names_only
    assert _what_shows(site) == _expected(False, {}, None)

    # 6. Release 5, shown, over release 2's names file: the names are back, as on the third morning, word index and
    # all, and no alert (the docstring says why no limit alert).
    _golden_again(archive, DAYS[5], tmp_root)
    fifth = _put_release(archive, _evening_before(DAYS[5]), NAMES_KEY, NAMES)
    summary, deps, warned = _site_run(archive, site, _at(DAYS[5], 9, 30), tmp_root, caplog)
    assert (summary["names"], summary["alerts"], warned) == (_names(fifth, SHOWN_BLOCK), [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    published = _site_day(site, DAYS[5])
    assert (published["inputs"]["names_used"], published["names"]) == (fifth, SHOWN_BLOCK)
    assert _word_index(site) == shown_index
    assert _what_shows(site) == _expected(True, SHOWN, SHOWN_SENTENCE)

    # 7. Release 6 names a names file whose bytes in the archive are not those it was made over: it is tried first and
    # not used, release 5 is, and one alert names release 6 and its cause, in the summary and the log; the site-day
    # file names release 5 and holds no cause (R15).
    _golden_again(archive, DAYS[6], tmp_root)
    archive.put_record(SIXTH_KEY, NOT_SIXTH, _evening_before(DAYS[6]), NDJSON)
    sixth = _put_release(archive, _evening_before(DAYS[6]), SIXTH_KEY, SIXTH)
    cause = "release 2026-01-06.1 not used: the names file's SHA-256 differs"
    summary, deps, warned = _site_run(archive, site, _at(DAYS[6], 9, 30), tmp_root, caplog)
    assert summary["names"] == _names(fifth, SHOWN_BLOCK, tried=sixth, cause=cause)
    assert (summary["alerts"], warned) == ([f"names: {cause}"], [f"names: {cause}"])
    assert pinged(deps) == [f"{URL}/start", f"{URL}/fail"]
    assert deps.ping.calls[1][1].startswith(f"{alerted}names: {cause}\n\n")
    published = _site_day(site, DAYS[6])
    assert (published["inputs"]["names_used"], published["names"]) == (fifth, SHOWN_BLOCK)
    assert "names_tried" not in published["inputs"] and "SHA-256" not in json.dumps(published)
    assert _word_index(site) == shown_index
    assert _what_shows(site) == _expected(True, SHOWN, SHOWN_SENTENCE)

    # 8. Release 7 is put on the seventh, after its morning, and the seventh is run again by hand. Release 7, dated the
    # seventh, is no candidate for it either way (T19-R4); what tells the pin from a fresh pick is that a fresh pick
    # would list the releases, try release 6 and alert. The rerun reads release 5 alone, the release its published
    # site-day file names, with no listing, no cause and no alert, and its site-day file compares unchanged (B12).
    seventh = _put_release(archive, _at(DAYS[6], 12), NAMES_KEY, NAMES, shown=False)
    assert seventh == f"{RELEASES}2026-01-07.1.json"
    before = site.objects["site-days/2026-01-07.json"][0]
    summary, deps, warned = _site_run(archive, site, _at(DAYS[6], 13), tmp_root, caplog,
                                      event=BASKET_EVENT | {"day": DAYS[6].isoformat()})
    assert (summary["day"], summary["site_day_unchanged"]) == ("2026-01-07", True)
    assert site.objects["site-days/2026-01-07.json"][0] == before
    assert (summary["names"], summary["alerts"], warned) == (_names(fifth, SHOWN_BLOCK), [], [])
    assert pinged(deps) == [f"{URL}/start", URL]
    assert [read for read in archive.reads if read[1].startswith("names/")] == [("get", fifth), ("get", NAMES_KEY)]
    assert _what_shows(site) == _expected(True, SHOWN, SHOWN_SENTENCE)
