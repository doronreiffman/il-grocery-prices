"""The scorer (docs/product-names.md section 8; docs/product-names-plan.md Task 8 and its calls 21, 23 and 31): row A
run from a checkout's own code, on both sides of its subprocess; the scoring refused when the new search's first step
differs from row A; rows B and C by the Python twin of the site's search, the looser step included; row C's names from a
run's readings, as the build files them, the English ones shown as a release shows them; a hit among the first 10, and
the first 1 and 3 for English; intervals that resample products, never searches; each style's total weighted by the
bands' share of the registry; every miss with its cause; a scoring put once under its own key; and the command, row C
named by the run it was scored on and the release that says which names are shown.

Row A's checkout here is a temporary copy of the current `src/`, since the repository's tests cannot count on commit
7ff9faf being there. Every product is synthetic: barcodes 2 and twelve digits, or the word index's seeded registry."""
import hashlib
import itertools
import json
import random
import re
import shutil
import subprocess
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from collector.run import new_run_id
from collector.store import MemoryStore, Stored
from names import __main__ as names_main
from names import score as names_score
from names import searches as names_searches
from names.__main__ import DEFAULT_ROWS, ROWS, SCORER, Stop, _counted, _git_head, _git_status, _rows, main
from names.batch import BadReadings
from names.score import (ENGLISH_FIRSTS, FIRST, PERCENTILES, RESAMPLES, ROW_A_COMMIT, ROW_A_SHA, SCORE_SEED, SCORINGS,
                         AlreadyScored, FirstStepDiffers, Miss, RowAFailed, Scored, _cell, _groups, _rank,
                         first_step_differs, misses, put_scoring, report, row_a, row_b, row_c, run_extras, run_readings,
                         score, scoring_key, table, weights)
from names.searches import STYLES, Frozen, Search, band, freeze_body
from shopper.columns import COLUMNS
from shopper.history import Covered, covered_path, read_covered
from shopper.looser import fits_without
from shopper.readings import names_file, read_names_file, searched_names
from shopper.release import FileRef, release_body
from shopper.search import normalize, pieces, today_lookup
from shopper.wordindex import MANIFEST, TOP, Extra, entry, files, lookup, node_key
from test_names_cli import write_registry
from test_names_release import a_release
from words_registry import brute, registry

ROOT = Path(__file__).parent.parent
DAY = date(2026, 11, 23)                                      # the registry's day
NOW = datetime(2026, 11, 26, 22, 30, 5, tzinfo=timezone.utc)  # 00:30:05 on 27 November in Israel
STORE_TYPES = [column.key for column in COLUMNS]
ROW_A_HEAD = "7ff9faf4bbfdeb6c202bcd19940e762524d301a7"
SCORER_HEAD = "c" * 40


def _item(code: str, *names: str) -> Covered:
    """A covered product listed by as many store types as it has names; its title the longest name, a tie to the first
    in code-point order, as the registry has it."""
    listed = dict(zip(STORE_TYPES, names))
    return Covered(code=code, title=min(names, key=lambda name: (-len(name), name)), names=listed, size=None,
                   first_covered=DAY, last_wide={})


def _catalogue(*items: Covered) -> dict[str, Covered]:
    return {item.code: item for item in items}


def _code(n: int) -> str:
    return f"2{n:012d}"


def _search(code: str, text: str, style: str = "everyday", n: int = 0, item_band: str = "1") -> Search:
    source = 1 if style == "other_chain" else 2
    return Search(f"{code}-{style}-{n}", code, source, style, item_band, text)


def _twin(covered, texts) -> dict[str, list[str]]:
    """Today's lists by the Python twin: what row A must give for texts of two characters or more."""
    built = pieces(covered)
    return {text: [item[0] for item in today_lookup(built.get, text)] for text in texts}


def _typed(covered, count, seed) -> list[str]:
    """Texts as a shopper types them: a piece of a product's name as published, two to eight characters, half from the
    name's start, and every pair of a product's words cut to their first three letters."""
    rng = random.Random(seed)
    items = sorted(covered.values(), key=lambda item: item.code)
    found = []
    while len(found) < count:
        name = rng.choice(sorted(rng.choice(items).names.values()))
        start = 0 if rng.random() < 0.5 else rng.randrange(len(name))
        found.append(name[start:start + rng.randint(2, 8)])
    for item in items[:40]:
        words = normalize(item.title).split(" ")
        found.append(" ".join(word[:3] for word in words[:2]))
    return list(dict.fromkeys(text for text in found if len(normalize(text)) >= 2))


# row A: the checkout's own code

@pytest.fixture(scope="module")
def checkout(tmp_path_factory) -> Path:
    """A checkout holding the current src/, as `git worktree add --detach` would give one."""
    folder = tmp_path_factory.mktemp("row-a")
    shutil.copytree(ROOT / "src", folder / "src", ignore=shutil.ignore_patterns("__pycache__"))
    return folder


def _edited(folder: Path, checkout: Path, path: str, old: str, new: str) -> Path:
    """A copy of the checkout with one edit to one file; the edit's text must be there once."""
    shutil.copytree(checkout, folder)
    target = folder / path
    text = target.read_text()
    assert text.count(old) == 1, old
    target.write_text(text.replace(old, new))
    return folder


ANSWER_NOTHING = ("src/shopper/static/search.js", "function matches(entries, query) {\n",
                  "function matches(entries, query) {\n  return [];\n")
NO_PIECES = ("src/shopper/search.py", "    for first, group in sorted(by_first.items()):\n",
             "    for first, group in []:\n")


def test_row_a_runs_the_checkout_s_own_code(tmp_path, checkout):
    covered = registry(300, "q50-score-a")
    texts = _typed(covered, 120, "q50-score-a-texts")
    lists = row_a(checkout, covered, texts)
    assert lists == _twin(covered, texts)                  # the premise: the checkout's code is today's
    assert sum(1 for found in lists.values() if found) > 60
    # the script edited to answer nothing: row A's lists are empty, so the checkout's script is the one run
    quiet = _edited(tmp_path / "script", checkout, *ANSWER_NOTHING)
    assert row_a(quiet, covered, texts) == {text: [] for text in texts}
    # its search.py edited to write no pieces: empty again, so the checkout's Python built the pieces
    empty = _edited(tmp_path / "pieces", checkout, *NO_PIECES)
    assert row_a(empty, covered, texts) == {text: [] for text in texts}
    # a checkout whose code does not run is refused, never scored as empty lists
    (tmp_path / "nothing").mkdir()
    with pytest.raises(RowAFailed, match="the checkout's pieces"):
        row_a(tmp_path / "nothing", covered, texts)
    broken = _edited(tmp_path / "broken", checkout, "src/shopper/static/search.js", "function pieceFor(",
                     "function notPieceFor(")
    with pytest.raises(RowAFailed, match="the checkout's search.js"):
        row_a(broken, covered, texts)


def test_row_a_writes_nothing_into_the_checkout(tmp_path, checkout):
    """The checkout is read only: its Python runs with -B, so no __pycache__ lands in it."""
    clean = tmp_path / "clean"
    shutil.copytree(checkout, clean)
    assert list(clean.rglob("__pycache__")) == []          # the premise: the copy starts with none
    covered = registry(300, "q50-score-a")
    assert any(row_a(clean, covered, _typed(covered, 20, "q50-score-a-texts")).values())
    assert list(clean.rglob("__pycache__")) == []


def test_row_a_refuses_answers_that_are_not_one_a_text(tmp_path, checkout, monkeypatch):
    """A script that answers fewer texts than it was sent, or more, is refused, never read as empty lists."""
    covered = registry(300, "q50-score-a")
    texts = _typed(covered, 20, "q50-score-a-texts")
    for name, answered in (("fewer", "texts.slice(1)"), ("more", "[...texts, 'one more']")):
        stub = tmp_path / f"{name}.js"
        stub.write_text('const { texts } = JSON.parse(require("fs").readFileSync(0, "utf8"));\n'
                        f"process.stdout.write(JSON.stringify({answered}.map(() => [])));\n")
        monkeypatch.setattr(names_score, "ROW_A_SCRIPT", stub)
        count = len(texts) - 1 if name == "fewer" else len(texts) + 1
        with pytest.raises(RowAFailed, match=rf"the checkout's search.js: {count} answers to {len(texts)} texts"):
            row_a(checkout, covered, texts)


def test_a_text_under_two_characters_is_not_searched(checkout):
    """The script searches from two characters, counted after normalising: one letter shows nothing in any row."""
    covered = registry(300, "q50-score-a")
    letter = normalize(min(covered.values(), key=lambda item: item.code).title)[0]
    assert today_lookup(pieces(covered).get, letter) != []   # the premise: the letter's piece holds matches
    texts = [letter, f'"{letter}', f"{letter} "]
    assert row_a(checkout, covered, texts) == {text: [] for text in texts}
    assert row_b(covered, texts) == {text: [] for text in texts}


def test_scoring_refuses_when_the_first_step_differs(tmp_path, checkout):
    covered = registry(300, "q50-score-a")
    frozen = _frozen_of(covered)
    texts = list(dict.fromkeys(search.text for search in frozen.searches if frozen.halves[search.barcode] == "tuning"))
    scored = score(frozen, covered, "tuning", ["A", "B"], checkout)
    assert list(scored) == ["A", "B"]                     # the premise: the same code scores
    quiet = _edited(tmp_path / "script", checkout, *ANSWER_NOTHING)
    lists = row_a(quiet, covered, texts)
    twin = _twin(covered, texts)
    assert first_step_differs(covered, lists) == [text for text in texts if twin[text]]
    assert first_step_differs(covered, twin) == []
    with pytest.raises(FirstStepDiffers, match=rf"^{len(first_step_differs(covered, lists))} searches: today_lookup"):
        score(frozen, covered, "tuning", ["A", "B"], quiet)
    with pytest.raises(FirstStepDiffers):
        score(frozen, covered, "tuning", ["B"], quiet)    # row A runs for the check whichever rows are scored


def _frozen_of(covered) -> Frozen:
    """A freeze over a seeded registry: source 1 each product with two distinct names, by its other names; source 2
    the rest, three searches each, typed from its title; the halves alternate."""
    codes1 = [code for code, item in sorted(covered.items()) if len({normalize(n) for n in item.names.values()}) > 1]
    codes2 = [code for code in sorted(covered) if code not in codes1]
    found = []
    for code in codes1:
        item = covered[code]
        others = sorted({name for name in item.names.values() if normalize(name) != normalize(item.title)})
        found += [_search(code, name, "other_chain", n, band(item)) for n, name in enumerate(others, 1)]
    for code in codes2:
        words = normalize(covered[code].title).split(" ")
        texts = (words[0], " ".join(word[:3] for word in words), words[-1][:4] or words[0])
        found += [_search(code, text, style, 0, band(covered[code])) for style, text in zip(STYLES[1:], texts)]
    halves = {code: ("tuning", "held_out")[n % 2] for n, code in enumerate([*codes1, *codes2])}
    return Frozen(DAY, tuple(codes1), {"1": tuple(codes2)}, tuple(found), halves, {}, {})


# rows B and C: the Python twin

def test_row_b_is_today_then_words():
    covered = registry(400, "q50-score-b")
    texts = _typed(covered, 200, "q50-score-b-texts")
    built = pieces(covered)
    entries = [entry(item, None) for item in covered.values()]
    lists = row_b(covered, texts)
    added = 0
    for text in texts:
        today = today_lookup(built.get, text)
        words = brute(entries, text, today)
        assert set(lists[text]) == {item[0] for item in today} | set(words), text   # every one of today's, then words
        assert len(lists[text]) == len(set(lists[text])) <= 50
        added += bool(words)
    assert added > 20                                         # the word index adds products to many lists
    # a product whose title starts with another letter: today's search misses it, the word index finds it
    bread, pasta = _item(_code(1), "לחם פרוס"), _item(_code(2), "פסטה ספגטי")
    small = _catalogue(bread, pasta)
    assert _twin(small, ["פרוס"]) == {"פרוס": []}
    assert row_b(small, ["פרוס"]) == {"פרוס": [bread.code]}


def test_row_c_adds_the_model_s_names():
    bread, pasta = _item(_code(1), "לחם פרוס"), _item(_code(2), "פסטה ספגטי")
    covered = _catalogue(bread, pasta)
    names = {bread.code: Extra("Sliced bread", ("Sliced bread", "לחם אחיד"))}
    texts = ["sliced", "bread", "לחם אח", "פסט"]
    assert row_b(covered, texts) == {"sliced": [], "bread": [], "לחם אח": [], "פסט": [pasta.code]}
    assert row_c(covered, names, texts) == {"sliced": [bread.code], "bread": [bread.code], "לחם אח": [bread.code],
                                            "פסט": [pasta.code]}


def test_rows_b_and_c_score_the_looser_search(checkout):
    """Rows B and C are the search the site has (`shopper.looser.search`): a small word no name holds ("של") keeps no
    product out of them, where row A shows nothing; and a "without" search drops the product that holds the thing, with
    that cause, and shows the one a name says is without it."""
    mayonnaise, nuts = _item(_code(1), "מיונז יוחננוף"), _item(_code(2), "חטיף בוטנים")
    plain = _item(_code(3), "חטיף ללא בוטנים")
    covered = _catalogue(mayonnaise, nuts, plain)
    searches = (_search(mayonnaise.code, "מיונז של יוחננוף"), _search(nuts.code, "חטיף בלי בוטנים"),
                _search(plain.code, "חטיף בלי בוטנים"))
    frozen = Frozen(DAY, (), {"1": tuple(covered)}, searches, dict.fromkeys(covered, "tuning"), {}, {})
    scored = score(frozen, covered, "tuning", ["A", "B", "C"], checkout, {})
    assert {row: list(result.places.values()) for row, result in scored.items()} == {
        "A": [None, None, None], "B": [1, None, 1], "C": [1, None, 1]}
    assert [(miss.row, miss.search, miss.cause) for row in "BC" for miss in scored[row].misses] == [
        (row, searches[1], 'not among the 50: dropped: a "without" search it does not fit') for row in "BC"]


def _readings_line(barcode: str, answer) -> str:
    """A line of a run's readings.jsonl (`names.batch`): the answer as the batch wrote it, and four fingerprints."""
    marks = {"input": "a" * 64, "prompt": "b" * 64, "schema": "c" * 64, "model": "claude-opus-5-5"}
    return json.dumps({"barcode": barcode, "role": "compare", "answer": answer, "fingerprints": marks},
                      ensure_ascii=False) + "\n"


BREAD_ANSWER = {"en": "Sliced bread", "he": ["לחם אחיד", "לחם לבן"], "brand": "", "size": {"amount": "", "unit": "none"}}


def test_extras_from_a_run_are_the_build_s_names():
    """Row C's names come from a run's readings.jsonl, each line's answer as the batch wrote it, read as the build
    will read a names file's lines (the plan's Task 17): a line whose answer fails `from_answer` or `text_problems`
    gives none, and is counted; a reading of a product the registry lacks gives none; every other gives
    Extra("", en and the Hebrew names `searched_names` keeps against the product's published names), the shown name
    empty while tuning. A real run writes only answers that passed every check, so the failing lines are written by
    hand; a line that is no reading stops the read."""
    bread, pasta = _item(_code(1), "לחם פרוס", "לחם אחיד"), _item(_code(2), "פסטה ספגטי")
    covered = _catalogue(bread, pasta)
    body = "".join([
        _readings_line(bread.code, BREAD_ANSWER),
        _readings_line(pasta.code, {**BREAD_ANSWER, "en": "Spaghetti of"}),   # text_problems: ends on a joining word
        _readings_line(_code(3), {**BREAD_ANSWER, "en": "Rice"}),             # a product the registry lacks
        _readings_line(_code(4), {**BREAD_ANSWER, "he": "לחם"}),              # from_answer: he not a list
    ]).encode()
    readings, failing = run_readings(body)
    assert (sorted(readings), failing) == ([bread.code, _code(3)], 2)
    extras = run_extras(readings, covered)
    assert extras == {bread.code: Extra("", ("Sliced bread", "לחם לבן"))}    # "לחם אחיד" is a published name
    # the build's way: the readings in a names file, read back, each filed by `searched_names`
    built = read_names_file(names_file(readings.values(), DAY), covered).readings
    assert {code: Extra("", searched_names(reading, covered[code].names.values()))
            for code, reading in built.items()} == extras
    with pytest.raises(BadReadings, match="line 2"):
        run_readings(body[:body.index(b"\n") + 1] + b'{"barcode": "1"}\n')


def test_a_release_says_which_english_names_row_c_shows():
    """With a release, row C's names are the build's own under it: a reading's English name shown where the site shows
    it, the release shown and the product not held, and no names at all with names off. With none, the names searched
    are the same and no English is shown. Only a shown name may say a product is without a thing, so a "without"
    search finds the product by it, and not one held back."""
    snack, bar = _item(_code(1), "חטיף בוטנים במבה"), _item(_code(2), "חטיף בוטנים אפוי")
    covered = _catalogue(snack, bar)
    answers = {snack.code: "Peanut-free snack", bar.code: "Peanut-free baked snack", _code(3): "Rice"}   # not covered
    body = "".join(_readings_line(code, {**BREAD_ANSWER, "en": en, "he": []}) for code, en in answers.items())
    readings, failing = run_readings(body.encode())
    assert (len(readings), failing) == (3, 0)
    for release, shown in ((None, []), (a_release(shown=True, held=()), [snack.code, bar.code]),
                           (a_release(shown=True, held=(bar.code, _code(9))), [snack.code]),
                           (a_release(shown=False, held=()), [])):
        found = run_extras(readings, covered, release)
        assert found == {code: Extra(answers[code] if code in shown else "", (answers[code],)) for code in covered}
        assert sorted(row_c(covered, found, ["חטיף ללא בוטנים"])["חטיף ללא בוטנים"]) == shown
    assert run_extras(readings, covered) == run_extras(readings, covered, None)
    assert run_extras(readings, covered, a_release(shown=True, held=(), names_on=False)) == {}


def test_a_reading_with_an_ampersand_reaches_row_c():
    """"&" in the brand and the Hebrew names (the owner, 15 December 2026, after the tuning passes): a readings line
    whose brand the input writes with "&" and whose Hebrew name holds one is read and given its names, and row C finds
    the product by the words on either side of the model's "&", which row B, on the published names alone, cannot;
    a search of the published name's own "&" word finds it in both rows."""
    shampoo = _item(_code(1), "שמפו H&S קלאסי")
    covered = _catalogue(shampoo)
    answer = {"en": "Head & Shoulders classic shampoo", "he": ["הד&שולדרס"], "brand": "H&S",
              "size": {"amount": "", "unit": "none"}}
    readings, failing = run_readings(_readings_line(shampoo.code, answer).encode())
    assert (list(readings), failing) == ([shampoo.code], 0)
    extras = run_extras(readings, covered)
    assert extras == {shampoo.code: Extra("", ("Head & Shoulders classic shampoo", "הד&שולדרס"))}
    texts = ["שולדרס", "הד", "הד&שולדרס", "h&s"]
    assert row_b(covered, texts) == {"שולדרס": [], "הד": [], "הד&שולדרס": [], "h&s": [shampoo.code]}
    assert row_c(covered, extras, texts) == {text: [shampoo.code] for text in texts}


def test_score_files_row_c_with_the_model_s_names(checkout):
    """Row C is scored on the model's names given: its lists are row C's, and its misses' causes read those names; asked
    for with no names, it is refused, never scored as row B."""
    covered = _causes_catalogue()
    found = _search(BREAD, "bread", "english", n=4)             # found by the model's English name alone
    one_letter = _search(BREAD, "s b", "english", n=8)          # one-character words: no word file is read
    frozen = Frozen(DAY, (), {"1": tuple(covered)}, (found, one_letter), dict.fromkeys(covered, "tuning"), {}, {})
    extras = {BREAD: Extra("", ("Sliced bread",))}
    scored = score(frozen, covered, "tuning", ["B", "C"], checkout, extras)
    assert list(scored) == ["B", "C"]
    assert scored["B"].places == {found.id: None, one_letter.id: None}
    assert scored["C"].places == {found.id: 1, one_letter.id: None}
    assert [(miss.row, miss.cause) for miss in scored["C"].misses] == [
        ("C", "not among the 50: no word file read holds it")]          # without the names: a word starts no token
    with pytest.raises(ValueError, match="row C"):
        score(frozen, covered, "tuning", ["A", "C"], checkout)


# the cells

HALVES_OF = {"tuning": "held_out", "held_out": "tuning"}


def _placed(places: dict[str, int | None], style="other_chain"):
    """Searches, one a product, each placed in its own text's list at the place given (None: not in the list); the
    list is filled with other barcodes to 50."""
    searches, lists = [], {}
    for n, (code, place) in enumerate(places.items()):
        search = _search(code, f"text {n}", style, n, "2-4" if style == "other_chain" else "1")
        filler = [_code(9000 + k) for k in range(50)]
        if place is not None:
            filler[place - 1] = code
        searches.append(search)
        lists[search.text] = filler
    return searches, lists


def test_hits_are_the_first_10():
    assert FIRST == 10
    places = {_code(1): 1, _code(2): 10, _code(3): 11, _code(4): 50, _code(5): None}
    searches, lists = _placed(places)
    halves = dict.fromkeys(places, "tuning")
    cells = table(lists, searches, halves, "tuning", {"1": 1.0, "2-4": 0.0, "5-9": 0.0})
    assert sorted(cells) == ["source1/first10", "source1/in50"]
    first10, in50 = cells["source1/first10"], cells["source1/in50"]
    assert (first10.hits, first10.searches, first10.products, first10.share) == (2, 5, 5, 0.4)
    assert (in50.hits, in50.searches, in50.products, in50.share) == (4, 5, 5, 0.8)
    # the other half's searches are not counted: two more, each first in its list, held out
    other = [_search(code, f"other {n}", "other_chain", n, "2-4") for n, code in enumerate((_code(6), _code(7)))]
    lists.update({search.text: [search.barcode] for search in other})
    halves.update({search.barcode: "held_out" for search in other})
    cells = table(lists, searches + other, halves, "tuning", {"1": 1.0, "2-4": 0.0, "5-9": 0.0})
    assert (cells["source1/first10"].hits, cells["source1/first10"].searches) == (2, 5)


def test_english_cells_add_the_first_1_and_3():
    assert ENGLISH_FIRSTS == (1, 3)
    places = {_code(1): 1, _code(2): 3, _code(3): 4, _code(4): 10}
    english, lists = _placed(places, "english")
    everyday = [_search(s.barcode, s.text, "everyday", int(s.id.rsplit("-", 1)[1])) for s in english]
    halves = dict.fromkeys(places, "tuning")
    cells = table(lists, english + everyday, halves, "tuning", {"1": 1.0, "2-4": 0.0, "5-9": 0.0})
    counts = {key: cell.hits for key, cell in cells.items()}
    assert counts == {"english 1/first10": 4, "english 1/in50": 4, "english 1/first1": 1, "english 1/first3": 2,
                      "everyday 1/first10": 4, "everyday 1/in50": 4}


def test_intervals_resample_products_not_searches():
    """A product's searches move together: one product found by all three of its searches, three others missed by
    their one. Resampling the four products, a quarter of draws hold none of the first: the interval starts at 0. Drawn
    search by search, no draw of the six is ever without a hit often enough to reach the 2.5th percentile."""
    assert (RESAMPLES, SCORE_SEED) == (2000, "q50-score")
    found, missed = _code(1), [_code(2), _code(3), _code(4)]
    searches = [_search(found, f"found {n}", "other_chain", n, "5-9") for n in range(3)]
    searches += [_search(code, f"missed {n}", "other_chain", 0, "5-9") for n, code in enumerate(missed)]
    lists = {search.text: [found] if search.barcode == found else [] for search in searches}
    halves = dict.fromkeys([found, *missed], "held_out")
    cell = table(lists, searches, halves, "held_out", {"1": 0.0, "2-4": 0.0, "5-9": 1.0})["source1/first10"]
    assert (cell.hits, cell.searches, cell.products, cell.share) == (3, 6, 4, 0.5)
    assert (cell.low, cell.high) == (0.0, 0.9)    # by search it would be (1/6, 5/6)


def test_the_interval_is_95_percent_by_nearest_rank():
    """The 2.5th and 97.5th percentiles (call 21) by nearest rank: the value whose rank, counted from 1 in ascending
    order, is the percentile's share of the count rounded up. 2.5% of 2,000 is 50 and 97.5% is 1,950; of 2,001 they are
    50.025 and 1,950.975, rounded up to 51 and 1,951; of 10, 0.25 and 9.75, so 1 and 10."""
    assert PERCENTILES == (25, 975)                      # per mille
    for count, low, high in ((2000, 50, 1950), (2001, 51, 1951), (10, 1, 10)):
        values = [float(n) for n in range(1, count + 1)]
        assert (_rank(values, PERCENTILES[0]), _rank(values, PERCENTILES[1])) == (low, high), count


def _spread() -> tuple[list[Search], dict[str, list[str]]]:
    """40 products of one to five searches each, found by some of them: shares fine-grained enough that a draw's
    every product counts. Built in barcode order."""
    searches, lists = [], {}
    for n in range(40):
        for k in range(n % 5 + 1):
            searches.append(_search(_code(10 + n), f"spread {n} {k}", "other_chain", k, "5-9"))
            lists[f"spread {n} {k}"] = [_code(10 + n)] if (n + k) % 3 else []
    return searches, lists


def test_the_same_products_give_the_same_interval_in_any_order():
    """The draw takes the products in barcode order, whatever order their searches come in."""
    searches, lists = _spread()
    halves = dict.fromkeys([search.barcode for search in searches], "tuning")
    shares = {"1": 0.0, "2-4": 0.0, "5-9": 1.0}
    cell = table(lists, searches, halves, "tuning", shares)["source1/first10"]
    # the premise: the draw depends on the products' order, so only their barcode order makes it the same
    groups = _groups(lists, searches, FIRST)
    assert _cell([(1.0, groups[::-1])]) != _cell([(1.0, groups)])
    shuffled = list(searches)
    random.Random("q50-score-order").shuffle(shuffled)
    for again in (searches[::-1], shuffled):
        assert table(lists, again, halves, "tuning", shares)["source1/first10"] == cell


def test_the_seed_gives_a_scoring_the_same_intervals_every_time(monkeypatch):
    """Products of one to five searches each, so the shares are fine-grained and every seed tried gives another
    interval: the scoring's own seed gives the same one each time it is made."""
    searches, lists = _spread()
    halves = dict.fromkeys([search.barcode for search in searches], "tuning")
    shares = {"1": 0.0, "2-4": 0.0, "5-9": 1.0}
    first = table(lists, searches, halves, "tuning", shares)["source1/first10"]
    assert table(lists, searches, halves, "tuning", shares)["source1/first10"] == first
    monkeypatch.setattr(names_score, "SCORE_SEED", "another seed")
    other = table(lists, searches, halves, "tuning", shares)["source1/first10"]
    assert other.share == first.share and (other.low, other.high) != (first.low, first.high)


def test_the_source2_total_is_weighted_by_band():
    one = [_item(_code(n), f"מוצר {n}") for n in range(60)]
    some = [_item(_code(n), f"מוצר {n}", f"מוצר {n} גדול") for n in range(60, 90)]
    many = [_item(_code(n), *[f"מוצר {n}"] * 6) for n in range(90, 100)]
    covered = _catalogue(*one, *some, *many)
    assert weights(covered) == {"1": 0.6, "2-4": 0.3, "5-9": 0.1}
    chosen = {"1": [item.code for item in one[:2]], "2-4": [item.code for item in some[:2]],
              "5-9": [item.code for item in many[:2]]}
    searches = [_search(code, f"text {code}", "everyday", 0, name) for name, codes in chosen.items() for code in codes]
    lists = {search.text: [search.barcode] if search.band == "1" else [] for search in searches}
    halves = dict.fromkeys([search.barcode for search in searches], "tuning")
    cells = table(lists, searches, halves, "tuning", weights(covered))
    total = cells["everyday/first10"]
    assert (total.hits, total.searches, total.products) == (2, 6, 6)
    assert total.share == pytest.approx(0.6)                  # pooled, it would be 2 of 6
    assert (total.low, total.high) == (pytest.approx(0.6), pytest.approx(0.6))   # each band's products alike
    assert [cells[f"everyday {name}/first10"].share for name in chosen] == [1.0, 0.0, 0.0]
    # the report marks a total's share as weighted and its counts as pooled; a band's line is plain
    lines = report({"B": Scored(cells, [], {})}).splitlines()
    assert "everyday/first10 B: 60.0% weighted by band [60.0% to 60.0%], 2 of 6 searches pooled, 6 products" in lines
    assert "everyday 1/first10 B: 100.0% [100.0% to 100.0%], 2 of 2 searches, 2 products" in lines
    assert [line for line in lines if "weighted by band" in line] == [
        line for line in lines if line.startswith("everyday/")]
    # a style with a band left empty has its bands' cells and no total
    cells = table(lists, [s for s in searches if s.band != "5-9"], halves, "tuning", weights(covered))
    assert sorted(cells) == ["everyday 1/first10", "everyday 1/in50", "everyday 2-4/first10", "everyday 2-4/in50"]


# the misses

def _causes_catalogue() -> dict[str, Covered]:
    """55 products whose title holds "חלב", more than today's list shows; one titled "לחם פרוס" beside a title that
    starts with פ; and 56 whose names hold the whole word "קפוא", more than 50, none titled with ק."""
    milk = [_item(_code(n), f"חלב טרי {n:02d}") for n in range(55)]
    bread, pasta = _item(_code(100), "לחם פרוס"), _item(_code(101), "פסטה ספגטי")
    frozen = [_item(_code(200 + n), f"מזון קפוא {n:02d}") for n in range(56)]
    return _catalogue(*milk, bread, pasta, *frozen)


BREAD, LAST_FROZEN = _code(100), _code(255)
CAUSES = [
    _search(_code(0), "חלב"),                        # first in name order: a hit, no miss
    _search(_code(20), "חלב", n=1),                  # 21st in name order
    _search(_code(54), "חלב", n=2),                  # 55th: today's list stops at 50
    _search(BREAD, "פרוס", n=3),                     # inside the title, which starts with ל: today's search misses it
    _search(BREAD, "bread", "english", n=4),         # no published name has the word
    _search(LAST_FROZEN, "קפוא", n=5),              # a whole word of 56 products: the last ranked 56th
    _search(BREAD, "ל פ", n=6),                      # one-character words: no word file is read
]


def test_each_miss_has_its_cause():
    covered = _causes_catalogue()
    texts = list(dict.fromkeys(search.text for search in CAUSES))
    halves = dict.fromkeys(covered, "tuning")
    lists_a, lists_b = _twin(covered, texts), row_b(covered, texts)
    assert len(lists_a["חלב"]) == 50 and lists_a["קפוא"] == [] and len(lists_b["קפוא"]) == 50   # the premises
    found_a = [(miss.search.id, miss.place, miss.cause) for miss in misses(lists_a, CAUSES, halves, "tuning", "A",
                                                                             covered, {})]
    assert found_a == [
        (CAUSES[1].id, 21, "shown at 21"),
        (CAUSES[2].id, None, "not among the 50: today's list was full"),
        (CAUSES[3].id, None, "not among the 50: today's search does not find it"),
        (CAUSES[4].id, None, "not among the 50: today's search does not find it"),
        (CAUSES[5].id, None, "not among the 50: today's search does not find it"),
        (CAUSES[6].id, None, "not among the 50: today's search does not find it"),
    ]
    found_b = misses(lists_b, CAUSES, halves, "tuning", "B", covered, {})
    assert all(isinstance(miss, Miss) and miss.row == "B" for miss in found_b)
    assert [(miss.search.id, miss.place, miss.cause) for miss in found_b] == [
        (CAUSES[1].id, 21, "shown at 21"),
        (CAUSES[2].id, None, "not among the 50: today's list was full"),
        (CAUSES[4].id, None, "not among the 50: a word starts no token of it"),
        (CAUSES[5].id, None, "not among the 50: 50 better matches"),
        (CAUSES[6].id, None, "not among the 50: no word file read holds it"),
    ]
    # row C's causes read the model's names: a word that starts only a model's token
    names = {BREAD: Extra("Sliced bread", ("Sliced bread",))}
    found_c = misses({"bread": []}, [CAUSES[4]], halves, "tuning", "C", covered, names)
    assert [(miss.row, miss.cause) for miss in found_c] == [("C", "not among the 50: no word file read holds it")]
    # the other half's searches are left out
    assert misses(lists_b, CAUSES, dict.fromkeys(covered, "held_out"), "tuning", "B", covered, {}) == []


def _causes(products: dict[str, Covered], typed: str, names=None) -> dict[str, str]:
    """Row C's cause for each of the products not shown for a search, by its name here: the list is the row's own."""
    covered = _catalogue(*products.values())
    extras = {products[name].code: extra for name, extra in (names or {}).items()}
    lists = row_c(covered, extras, [typed])
    searches = [_search(item.code, typed, n=n) for n, item in enumerate(products.values())]
    found = misses(lists, searches, dict.fromkeys(covered, "tuning"), "tuning", "C", covered, extras)
    by_code = {item.code: name for name, item in products.items()}
    return {by_code[miss.search.barcode]: miss.cause.removeprefix("not among the 50: ") for miss in found
            if miss.place is None}


def _made(**names: str) -> dict[str, Covered]:
    return {name: _item(_code(n), title) for n, (name, title) in enumerate(names.items())}


def _many(title: str, count: int, first: int = 1000) -> dict[str, Covered]:
    """`count` products titled "<title> <n>", in name order."""
    return {f"{title} {n:02d}": _item(_code(first + n), f"{title} {n:02d}") for n in range(count)}


NO_TOKEN, BETTER, UNREAD = "a word starts no token of it", "50 better matches", "no word file read holds it"
FULL_TODAY, DROPPED = "today's list was full", 'dropped: a "without" search it does not fit'
SECOND = "nothing added: the search names a second thing"


def test_a_miss_of_the_looser_step_is_worked_from_the_parts():
    """When the word index shows nothing and the looser step runs, a small word is no cause: a product that holds every
    part is missing only for its rank, by the words it holds of the parts ("cup", first by title and by every word
    typed, is last), and one that lacks a part has no token for it, near matches shown or not."""
    juice = {**_many("מיץ ענבים", 50), **_made(cup="כוס מיץ עם ענבים", last="מיץ ענבים 99", apple="מיץ תפוחים")}
    assert _causes(juice, "מיץ של ענבים") == {"cup": BETTER, "last": BETTER, "apple": NO_TOKEN}
    sliced = {**_many("לחם אחיד", 10), **_made(last="לחם אחיד 99")}
    assert _causes(sliced, "לחם אחיד תלמה") == {"last": NO_TOKEN}                # ten near matches come before it


def test_a_miss_of_the_index_s_own_answer_is_worked_from_the_words_typed():
    """When the word index's own answer stands, each word typed is asked of a product, a small word too: when it adds
    products, when it has today's alone ("inside" holds the search inside its words), and when the search is a size
    alone, which the looser step leaves as it is."""
    assert _causes(_made(shown="מיונז של תלמה", bare="מיונז תלמה"), "מיונז של תלמה") == {"bare": NO_TOKEN}
    assert _causes(_made(shown="ביתי מיונז של תלמה", bare="מיונז תלמה"), "מיונז של תלמה") == {"bare": NO_TOKEN}
    assert _causes(_made(inside="שושוק של מלח", bare="שוק מלח"), "שוק של מלח") == {"bare": NO_TOKEN}
    flour = {"flour": replace(_item(_code(1), "קמח"), size=(Decimal(12000), "gml")),
             "dough": _item(_code(2), "בצק קילו"), "eggs": _item(_code(3), "12 ביצים")}
    assert _causes(flour, "12 קילו") == dict.fromkeys(flour, NO_TOKEN)            # "flour" holds "12kg"


def test_a_without_search_s_misses_have_their_causes():
    """A product that is not without each thing named was dropped, whatever else it lacks, and so was one of today's
    list that went; one that fits is missing for a part it lacks, for today's full list while every one of it stays, or
    for the 50 before it, whatever its own rank; and when the search names a second thing, because nothing is added."""
    breads = _made(plain="לחם נטול סוכר", sugar="לחם סוכר", sweetener="לחם ללא סוכרזית", salt="לחם ללא סוכר ומלח",
                   cookies="עוגיות ללא סוכר", rice="אורז")
    assert _causes(breads, "לחם ללא סוכר") == {"sugar": DROPPED, "sweetener": DROPPED, "cookies": NO_TOKEN,
                                               "rice": DROPPED}
    assert _causes(breads, "לחם ללא סוכר וללא מלח") == {
        "plain": DROPPED, "sugar": DROPPED, "sweetener": DROPPED, "cookies": DROPPED, "rice": DROPPED,
        "salt": NO_TOKEN}                                                         # its word is "ומלח"
    second = {**breads, "other": _item(_code(9), "לחם נטול סוכר ומלח")}
    assert _causes(second, "לחם ללא סוכר ומלח") == {
        "plain": NO_TOKEN, "sugar": DROPPED, "sweetener": DROPPED, "cookies": NO_TOKEN, "rice": DROPPED,
        "other": SECOND}
    # today's list finds "קולה" inside a word of it, so no file read holds it, and it goes by its published name
    colas = _made(cola="קולה ללא סוכר", inside="קר דיאטקולה ללא סוכרזית")
    names = {"inside": Extra("Sugar-free cola", ("Sugar-free cola",))}
    assert len(today_lookup(pieces(_catalogue(*colas.values())).get, "קולה ללא סוכר")) == 2
    assert fits_without(entry(colas["inside"], names["inside"]), "סוכר")          # its English name says it
    assert _causes(colas, "קולה ללא סוכר", names) == {"inside": DROPPED}
    # today's 50 all stay; then one of them goes, and one other product takes its place
    full, new = _many("לחם ללא סוכר", 50), _made(first="לחם נטול סוכר", then="לחם נטול סוכר לבן")
    assert _causes({**full, **new}, "לחם ללא סוכר") == dict.fromkeys(new, FULL_TODAY)
    full = {**_many("לחם ללא סוכר", 49), **_made(sweetener="לחם ללא סוכרזית"), **_many("לחם נטול סוכר", 2, 2000)}
    assert _causes(full, "לחם ללא סוכר") == {"sweetener": DROPPED, "לחם נטול סוכר 01": BETTER}
    # the word index's 50 come first, though "early" is first by the words it holds of the parts
    early = {**_many("מזון לחם ללא סוכר", 50), **_made(early="אוכל לחם נטול סוכר")}
    assert _causes(early, "לחם ללא סוכר") == {"early": BETTER}


def test_a_second_thing_is_the_cause_before_a_full_list():
    """A search that names a second thing adds nothing to the word index's own answer, so a product that lacks a word as
    typed ("נטול" for "ללא") could not be shown however short the list: that is its cause before today's full list and
    before 50 better matches, which stay those of the products that hold each word typed. Nor is one of these added
    when the list is short, some of the index's 50 having gone."""
    typed = "עוגיות ללא סוכר ומלח"
    for before, full in (("", FULL_TODAY), ("חטיף ", BETTER)):              # today's search finds none of the second
        like, other = _many(f"{before}{typed}", 70), _many(f"{before}עוגיות נטול סוכר ומלח", 3, 2000)
        assert _causes({**like, **other}, typed) == {**dict.fromkeys(list(like)[50:], full),
                                                     **dict.fromkeys(other, SECOND)}
    gone, like = _many("אבקת עוגיות ללא חלב סוכר ומלח", 3), _many("חטיף עוגיות ללא סוכר לבן ומלח", 52, 2000)
    assert _causes({**gone, **like}, typed) == {**dict.fromkeys(gone, DROPPED),
                                                **dict.fromkeys(list(like)[47:], SECOND)}


LIMIT = 2000      # the word index's file cap in the tests below, as its own tests build it: 61 products make a big node
DARK, MILK_SALT = "מריר שוקולד", "שושוק מלח"
CHOCOLATE = [_code(300 + n) for n in range(60)]
DARK_CODE = _code(400)


def _flagged_catalogue() -> dict[str, Covered]:
    """60 products titled "שוקולד <n> מריר" (n even) or "שוקולד <n> לבן" (n odd), so more than 50 have a token that
    starts "שוק" and none has the token "שוק": the word index keeps that start's first 50 by "שוק" alone, and since
    all 60 titles start with it, those are the first 50 in title order; "מריר שוקולד", 61st by "שוק" but first by
    "שוק מ", is not kept; and 30 titled "שושוק מלח <n>", which today's search finds by "שוק מ" inside their names and
    the word index never does."""
    chocolate = [_item(code, f"שוקולד {n:02d} {'מריר' if n % 2 == 0 else 'לבן'}") for n, code in enumerate(CHOCOLATE)]
    salt = [_item(_code(500 + n), f"{MILK_SALT} {n:02d}") for n in range(30)]
    return _catalogue(*chocolate, _item(DARK_CODE, DARK), *salt)


def test_50_better_matches_only_below_every_match_the_word_index_added(monkeypatch):
    """Today's products are kept whatever their rank, so a full list proves only that the products the word index added
    rank above the missing one, and a flagged list may never have read it: "50 better matches" only when the product
    ranks below every one the word index added, by the index's own order; else no word file read holds it."""
    covered = _flagged_catalogue()
    monkeypatch.setattr(names_score, "files", lambda covered, extras=None: files(covered, extras, LIMIT))
    built, read = dict(files(covered, None, LIMIT)), pieces(covered).get
    count, parts, whole = json.loads(built[MANIFEST])["nodes"]["שוק"]
    assert (count, whole) == (61, 0) and parts > 1          # the premises: a big part-typed start of 61 products,
    kept = [item[0] for part in range(parts) for item in json.loads(built[node_key("שוק", part)])]
    assert kept == CHOCOLATE[:TOP]                          # keeping its first 50, not "מריר שוקולד"
    found = {text: lookup(built.get, text, today_lookup(read, text)) for text in ("שוק מ", "שוק ל")}
    assert all(result.flagged for result in found.values())
    assert [len(today_lookup(read, text)) for text in found] == [30, 0]
    assert [len(result.shown) for result in found.values()] == [50, 25]    # 30 of today's and 20 added; 25 added
    lists = row_b(covered, list(found))
    assert lists == {text: [item[0] for item in result.shown] for text, result in found.items()}
    added = [code for code in lists["שוק מ"] if code in CHOCOLATE]
    assert added == CHOCOLATE[0:40:2]                       # the 20 even ones to 38
    searches = [
        _search(DARK_CODE, "שוק מ", n=0),          # first by the search, never read: the start kept the others
        _search(CHOCOLATE[44], "שוק מ", n=1),      # read, and cut: below the 20 the word index added
        _search(CHOCOLATE[58], "שוק מ", n=2),      # never read, and below them: it would be cut too
        _search(CHOCOLATE[51], "שוק ל", n=3),      # never read, below every match added, and the list holds 25
    ]
    halves = dict.fromkeys(covered, "tuning")
    assert [miss.cause for miss in misses(lists, searches, halves, "tuning", "B", covered, {})] == [
        "not among the 50: no word file read holds it",
        "not among the 50: 50 better matches",
        "not among the 50: 50 better matches",
        "not among the 50: no word file read holds it",
    ]


def test_a_start_of_more_than_50_in_the_looser_step(monkeypatch):
    """The looser step reads the same first 50 of a start: a product it never read is said to be in no file, and not to
    lack the small word. Nothing is added to a "without" search half typed so: a product that lacks a word typed has no
    token for it, though it holds every part and fits."""
    monkeypatch.setattr(names_score, "files", lambda covered, extras=None: files(covered, extras, LIMIT))
    chocolate = {item.title: item for item in _flagged_catalogue().values()}
    assert _causes(chocolate, "שוק של ל")["שוקולד 51 לבן"] == UNREAD
    assert _causes(chocolate, "שוק של ל")["שוקולד 50 מריר"] == NO_TOKEN
    # nothing shown at all: neither start's first 50 holds the one product with both words
    apart = {**_many("שוקולד", 55), **_many("לבנה", 55, 2000), **_made(both="תות שוקולד לבנה")}
    assert row_b(_catalogue(*apart.values()), ["שוק של לבנ"]) == {"שוק של לבנ": []}
    assert _causes(apart, "שוק של לבנ")["both"] == UNREAD
    cookies = {**_many("עוגיות עם ללא סוכר", 5), **_many("עוגיות ללא סוכר", 50, 2000),
               **_made(other="עוגיות עם נטול סוכר לבן")}
    typed = "עם ללא סוכ"
    assert fits_without(entry(cookies["other"], None), "סוכ")                     # so a list added to would show it
    assert len(row_b(_catalogue(*cookies.values()), [typed])[typed]) == 5
    causes = _causes(cookies, typed)
    assert len(causes) == 51 and set(causes.values()) == {NO_TOKEN}


# a scoring's key, and its put

def test_a_scoring_is_put_once_under_its_own_key():
    assert SCORINGS == "names/scorings/"
    scoring_id = new_run_id(NOW, "score")
    assert re.fullmatch("223005Z-score-[0-9a-f]{4}", scoring_id)
    key = scoring_key(NOW, scoring_id)
    assert key == f"names/scorings/2026-11-27/{scoring_id}.json"          # the Israel day it was made
    assert scoring_key(datetime(2026, 11, 26, 21, 59, tzinfo=timezone.utc), scoring_id).startswith(
        "names/scorings/2026-11-26/")
    with pytest.raises(ValueError, match="time zone"):
        scoring_key(datetime(2026, 11, 26, 22, 30), scoring_id)
    store = MemoryStore()
    assert put_scoring(store, key, b'{"v": 1}', NOW) == key
    assert store.objects == {key: Stored(b'{"v": 1}', "GOVERNANCE", NOW + timedelta(days=3650))}
    for body in (b'{"v": 1}', b'{"v": 2}'):                # a second put, of the same body or another
        with pytest.raises(AlreadyScored, match=re.escape(key)):
            put_scoring(store, key, body, NOW)
    assert store.objects == {key: Stored(b'{"v": 1}', "GOVERNANCE", NOW + timedelta(days=3650))}
    other = scoring_key(NOW, new_run_id(NOW, "score"))
    if other != key:                                       # a new scoring is a new object
        assert put_scoring(store, other, b'{"v": 3}', NOW) == other


# the command

def _scoring_data(tmp_path, monkeypatch):
    """--data with the registry of the freeze's day and freeze.json, committed as FROZEN_SHA256 for the test."""
    data = tmp_path / "data"
    path = covered_path(data / "tables", DAY)
    write_registry(path, _causes_catalogue())
    covered = read_covered(path)
    codes = sorted(covered)
    meta = {"model_shown": "Grok 4.7", "cursor_version": "2.1.0", "on": "2026-11-26",
            "answers_sha256": ["ab" * 32] * 6, "registry_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    searches = [*CAUSES, _search(_code(1), "חלב", n=7)]
    halves = {code: "tuning" for code in codes}
    halves[_code(1)] = "held_out"
    body = freeze_body(DAY, covered, "ef" * 32, [], {"1": codes, "2-4": [], "5-9": []}, searches, halves, meta)
    (data / "names" / "searches").mkdir(parents=True)
    (data / "names" / "searches" / "freeze.json").write_bytes(body)
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", hashlib.sha256(body).hexdigest())
    return data, path, covered


def _heads(checkout, at=ROW_A_HEAD):
    return lambda path: at if path == checkout else SCORER_HEAD


def _statuses(checkout, edits="", scorer_edits="", asked=None):
    """A status reader: `edits` for the checkout, `scorer_edits` for the scorer's own checkout; each call noted."""
    def status(path, paths=()):
        if asked is not None:
            asked.append((path, tuple(paths)))
        return edits if path == checkout else scorer_edits
    return status


def _scorings(data) -> list[Path]:
    folder = data / "names" / "scorings"
    return sorted(path for path in folder.rglob("*") if path.is_file()) if folder.exists() else []


def test_score_writes_the_scoring_and_put_puts_it_once(tmp_path, monkeypatch, capsys, checkout):
    data, _, covered = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    read = []
    assert main(command, head=_heads(checkout), status=_statuses(checkout, asked=read), now=lambda: NOW) == 0
    # the checkout's whole tree is read, and the scorer's own offline/ and src/, where its code is
    assert read == [(checkout, ()), (SCORER, ("offline", "src"))] and SCORER == ROOT.resolve()
    [path] = _scorings(data)
    assert re.fullmatch(r"names/scorings/2026-11-27/223005Z-score-[0-9a-f]{4}\.json",
                        path.relative_to(data).as_posix())
    record = json.loads(path.read_bytes())
    frozen_sha = names_searches.FROZEN_SHA256
    registry_sha = hashlib.sha256(covered_path(data / "tables", DAY).read_bytes()).hexdigest()
    assert {key: record[key] for key in ("v", "id", "made", "half", "freeze_sha256", "registry_day",
                                         "registry_sha256", "row_a_commit", "scored_at", "resamples", "seed")} == {
        "v": 1, "id": path.stem, "made": "2026-11-26T22:30:05+00:00", "half": "tuning", "freeze_sha256": frozen_sha,
        "registry_day": "2026-11-23", "registry_sha256": registry_sha, "row_a_commit": ROW_A_HEAD,
        "scored_at": SCORER_HEAD, "resamples": 2000, "seed": "q50-score"}
    assert record["weights"] == weights(covered) and list(record["rows"]) == ["A", "B"]
    held = [search for search in CAUSES if search.barcode != _code(1)]
    texts = list(dict.fromkeys(search.text for search in held))
    halves = {code: "tuning" for code in covered}
    lists_b = row_b(covered, texts)
    cells = table(lists_b, held, halves, "tuning", weights(covered))
    assert record["rows"]["B"]["cells"] == {key: vars(cell) for key, cell in cells.items()}
    assert record["rows"]["B"]["misses"] == [
        {"id": miss.search.id, "barcode": miss.search.barcode, "text": miss.search.text, "place": miss.place,
         "cause": miss.cause} for miss in misses(lists_b, held, halves, "tuning", "B", covered, {})]
    assert record["rows"]["A"]["places"][CAUSES[1].id] == 21 and record["rows"]["B"]["places"][CAUSES[0].id] == 1
    assert len(record["rows"]["A"]["places"]) == len(held)   # the held-out search is not scored
    out = capsys.readouterr().out
    assert "everyday 1/first10" in out and "not among the 50: 50 better matches" in out and str(path) in out
    # --put: the scoring's own key, once
    store, asked = MemoryStore(), []

    def archive(environ, local_env):
        asked.append(local_env)
        return store

    put = ["--data", str(data), "score", "--put", str(path)]
    environ = {"GROCERY_AWS_ARN": "arn:aws:iam::123456789012:user/owner"}
    later = NOW + timedelta(days=2)                         # put two Israel days after the scoring was made
    assert main(put, environ=environ, archive=archive, now=lambda: later) == 0
    key = path.relative_to(data).as_posix()                 # keyed by the scoring's day, not the put's
    assert store.objects == {key: Stored(path.read_bytes(), "GOVERNANCE", later + timedelta(days=3650))}
    assert asked == [tmp_path / "scripts" / "local.env"] and key in capsys.readouterr().out
    assert main(put, environ=environ, archive=archive, now=lambda: later + timedelta(hours=1)) == 1
    assert "already" in capsys.readouterr().err and list(store.objects) == [key]


def test_score_refuses_a_registry_changed_since_the_freeze(tmp_path, monkeypatch, capsys, checkout):
    data, path, covered = _scoring_data(tmp_path, monkeypatch)
    path.unlink()
    write_registry(path, dict(list(_causes_catalogue().items())[:-1]))
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    assert main(command, head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 1
    assert "not the freeze's" in capsys.readouterr().err and _scorings(data) == []


def test_score_refuses_a_checkout_at_another_commit(tmp_path, monkeypatch, capsys, checkout):
    """Row A's commit is compared in full: a commit sharing its first seven characters is another commit."""
    assert ROW_A_SHA == ROW_A_HEAD and ROW_A_SHA.startswith(ROW_A_COMMIT)
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    for at in ("5078a2f" + "0" * 33, ROW_A_COMMIT + "0" * 33):
        assert main(command, head=_heads(checkout, at), status=_statuses(checkout), now=lambda: NOW) == 1
        assert f"is at {at}, not {ROW_A_SHA}" in capsys.readouterr().err and _scorings(data) == []


def test_score_refuses_a_checkout_with_uncommitted_changes(tmp_path, monkeypatch, capsys, checkout):
    """Row A is the commit's code as committed: a checkout whose tree differs from it, an untracked file included, is
    refused."""
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    for edits in (" M src/shopper/static/search.js\n", "?? src/shopper/extra.py\n"):
        status = _statuses(checkout, edits=edits)
        assert main(command, head=_heads(checkout), status=status, now=lambda: NOW) == 1
        err = capsys.readouterr().err
        assert f"{checkout} has uncommitted changes" in err and edits.strip() in err and _scorings(data) == []


def test_score_refuses_a_scorer_with_uncommitted_changes(tmp_path, monkeypatch, capsys, checkout):
    """A scoring names the commit its scorer ran: with uncommitted changes in offline/ or src/ that commit is not the
    code that scored, so nothing is scored."""
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    for edits in (" M offline/names/score.py\n", "?? src/shopper/extra.py\n"):
        status = _statuses(checkout, scorer_edits=edits)
        assert main(command, head=_heads(checkout), status=status, now=lambda: NOW) == 1
        err = capsys.readouterr().err
        assert f"{SCORER} has uncommitted changes" in err and edits.strip() in err and _scorings(data) == []


def test_score_takes_rows_a_b_and_c_and_needs_a_half_and_a_checkout(tmp_path, monkeypatch, capsys, checkout):
    """The rows are A, B and C, A and B when none are given; row C is scored on a run's readings, so C needs --extras
    and --extras needs C, each refused before anything is read."""
    assert (ROWS, DEFAULT_ROWS) == (("A", "B", "C"), ("A", "B"))
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    for rows in ("A,D", "D", "A,B,", "a"):
        with pytest.raises(SystemExit) as stopped:
            main(["--data", str(data), "score", "--rows", rows, "--half", "tuning", "--checkout", str(checkout)])
        assert stopped.value.code == 2
        assert "the rows are A, B and C, comma-separated" in capsys.readouterr().err
    asked = []

    def note(*args):
        asked.append(args)

    command = ["--data", str(data), "score", "--half", "tuning", "--checkout", str(checkout)]
    for rows in ("C", "A,C", "A,B,C"):
        assert main([*command, "--rows", rows], head=note, status=note) == 1
        assert capsys.readouterr().err == ("score: row C is scored on a run's readings: give --extras <run folder>; "
                                           "nothing was read\n")
    for rows in ([], ["--rows", "A,B"], ["--rows", "B"]):
        assert main([*command, *rows, "--extras", str(tmp_path / "run")], head=note, status=note) == 1
        assert capsys.readouterr().err == "score: --extras gives row C's names: add C to --rows; nothing was read\n"
    for rows in ([], ["--rows", "A,B"], ["--rows", "B"]):                 # a release file that is not there
        assert main([*command, *rows, "--release", str(tmp_path / "release.json")], head=note, status=note) == 1
        assert capsys.readouterr().err == ("score: --release says which of row C's English names are shown: give it "
                                           "with --extras <run folder>; nothing was read\n")
    assert asked == [] and _scorings(data) == []
    assert main(["--data", str(data), "score", "--rows", "A,B", "--checkout", str(checkout)]) == 1
    assert "--half and --checkout" in capsys.readouterr().err and _scorings(data) == []


def test_a_scoring_with_row_c_names_its_run(tmp_path, monkeypatch, capsys, checkout):
    """Row C is scored on the run given with --extras, its readings.jsonl read as `run_readings` reads it: the scoring
    names the run's folder and its readings file's SHA-256, and the command prints how many readings it filed and how
    many it left out."""
    data, _, covered = _scoring_data(tmp_path, monkeypatch)
    run = data / "names" / "runs" / "2026-11-27" / "223005Z-batch-ab12"
    run.mkdir(parents=True)
    body = "".join([_readings_line(BREAD, BREAD_ANSWER), _readings_line(_code(2), {**BREAD_ANSWER, "en": "Milk of"}),
                    _readings_line(_code(999), {**BREAD_ANSWER, "en": "Rice"})]).encode()
    (run / "readings.jsonl").write_bytes(body)
    command = ["--data", str(data), "score", "--rows", "A,B,C", "--half", "tuning", "--checkout", str(checkout),
               "--extras", str(run)]
    assert main(command, head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 0
    [path] = _scorings(data)
    record = json.loads(path.read_bytes())
    assert list(record["rows"]) == ["A", "B", "C"]
    assert (record["row_c_run"], record["row_c_readings_sha256"]) == ("223005Z-batch-ab12",
                                                                      hashlib.sha256(body).hexdigest())
    english = next(search for search in CAUSES if search.text == "bread")
    assert (record["rows"]["B"]["places"][english.id], record["rows"]["C"]["places"][english.id]) == (None, 1)
    assert not [key for key in record if "release" in key]              # none given, none named
    out = capsys.readouterr().out
    assert (f"row C: the model's names of 1 product from {run}, 0 English names shown; 1 line failing a check and 1 "
            "reading of a product the registry lacks left out\n") in out


def _release_of(run: Path, **changes):
    """A release made of the run: its readings.jsonl the first of the release's readings files, names on and shown."""
    files, filed = a_release().files, (run / "readings.jsonl").read_bytes()
    own = FileRef(f"names/runs/2026-11-27/{run.name}/readings.jsonl", hashlib.sha256(filed).hexdigest())
    return a_release(**{"id": "2026-12-22.1", "shown": True, "held": (),
                        "files": {**files, "readings": [own, files["readings"][1]]}, **changes})


def test_a_scoring_with_a_release_names_it_and_shows_its_english(tmp_path, monkeypatch, capsys, checkout):
    """--release says which of row C's English names the site shows: the scoring names the release by its id and its
    file's SHA-256, the command prints how many names are shown, and a "without" search finds a product by a shown name
    and not by one the release holds."""
    data, _, covered = _scoring_data(tmp_path, monkeypatch)
    run = data / "names" / "runs" / "2026-11-27" / "223005Z-batch-ab12"
    run.mkdir(parents=True)
    frozen_code = _code(200)
    (run / "readings.jsonl").write_text(
        _readings_line(BREAD, BREAD_ANSWER) + _readings_line(frozen_code, {**BREAD_ANSWER, "en": "Frozen food"}),
        encoding="utf-8")
    asked = []
    monkeypatch.setattr(names_main, "score", lambda *args: asked.append(args[-1]) or score(*args))
    command = ["--data", str(data), "score", "--rows", "C", "--half", "tuning", "--checkout", str(checkout),
               "--extras", str(run), "--release"]
    for held, printed in (((), "2 English names"), ((frozen_code,), "1 English name")):
        file = tmp_path / f"release-{len(held)}.json"
        file.write_bytes(release_body(_release_of(run, held=held)))
        assert main([*command, str(file)], head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 0
        out = capsys.readouterr().out
        assert f"row C: the model's names of 2 products from {run}, {printed} shown by release 2026-12-22.1; " in out
        [path] = _scorings(data)
        record = json.loads(path.read_bytes())
        path.unlink()
        assert (record["row_c_run"], record["row_c_release"], record["row_c_release_sha256"]) == (
            "223005Z-batch-ab12", "2026-12-22.1", hashlib.sha256(file.read_bytes()).hexdigest())
    assert [{code: extra.shown for code, extra in extras.items()} for extras in asked] == [
        {BREAD: "Sliced bread", frozen_code: "Frozen food"}, {BREAD: "Sliced bread", frozen_code: ""}]


def test_a_bad_release_is_refused_by_name(tmp_path, monkeypatch, capsys, checkout):
    """A file that is no release file, or is not there, stops the command with a line that names it; nothing is
    scored."""
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    run = tmp_path / "run"
    run.mkdir()
    (run / "readings.jsonl").write_text(_readings_line(BREAD, BREAD_ANSWER), encoding="utf-8")
    command = ["--data", str(data), "score", "--rows", "C", "--half", "tuning", "--checkout", str(checkout),
               "--extras", str(run), "--release"]
    file = tmp_path / "release.json"
    for body in (b"not JSON", b"{}", release_body(a_release()) + b"\n"):
        file.write_bytes(body)
        assert main([*command, str(file)], head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 1
        err = capsys.readouterr().err
        assert err.startswith(f"{file}: not a release file") and err.endswith("; nothing was scored\n"), body
        assert _scorings(data) == []
    assert main([*command, str(tmp_path / "none.json")], head=_heads(checkout), status=_statuses(checkout),
                now=lambda: NOW) == 1
    assert str(tmp_path / "none.json") in capsys.readouterr().err and _scorings(data) == []


def test_a_release_that_is_not_the_run_s_or_shows_no_names_is_refused(tmp_path, monkeypatch, capsys, checkout):
    """Row C is the site's search only with the names the site has: a release whose first readings file, the shown
    run's, is not the run's by SHA-256, or whose names are off or not shown, stops the command with both files named;
    nothing is scored. The run's own release, names on and shown, scores."""
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    run = tmp_path / "run"
    run.mkdir()
    (run / "readings.jsonl").write_text(_readings_line(BREAD, BREAD_ANSWER), encoding="utf-8")
    file = tmp_path / "release.json"
    command = ["--data", str(data), "score", "--rows", "C", "--half", "tuning", "--checkout", str(checkout),
               "--extras", str(run), "--release", str(file)]
    own = _release_of(run)
    second = {**own.files, "readings": own.files["readings"][::-1]}             # the run is the brands run's
    readings, reason = run / "readings.jsonl", "row C would not be the site's search; nothing was scored"
    another = f"its first readings file is not {readings}, by SHA-256: {reason}"
    for release, says in ((a_release(shown=True), another), (_release_of(run, files=second), another),
                          (_release_of(run, names_on=False), f"its names, of {readings}, are off: {reason}"),
                          (_release_of(run, shown=False), f"its names, of {readings}, are not shown: {reason}")):
        file.write_bytes(release_body(release))
        assert main(command, head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 1
        assert capsys.readouterr().err == f"{file}: {says}\n" and _scorings(data) == []
    file.write_bytes(release_body(own))
    assert main(command, head=_heads(checkout), status=_statuses(checkout), now=lambda: NOW) == 0
    assert len(_scorings(data)) == 1


def test_row_c_counts_are_plural_unless_one():
    """Row C's count line says each count with its word, plural unless the count is one: "0 products", "1 product",
    "2 lines"."""
    assert [_counted(0, "product"), _counted(1, "product"), _counted(2, "line")] == ["0 products", "1 product",
                                                                                    "2 lines"]


HELD_OUT_REFUSED = ("the held-out half is scored once, with rows A, B and C, when everything is frozen, after the "
                    "names are live and search takes small connecting words (docs/product-names.md, section 8: looking "
                    "spends it); until then it is refused, whatever the rows; nothing was read")


def test_score_refuses_the_held_out_half_until_everything_is_frozen(tmp_path, monkeypatch, capsys, checkout):
    """The held-out half is scored once, rows A, B and C together, when everything is frozen, after the names are live
    and search takes small connecting words (docs/product-names.md, section 8: "Looking spends it"; the plan's call
    23, and the owner, 2026-12-22). Until then every held-out scoring is refused, whatever the rows (Task 14's row C
    must not open it), with that reason, before anything is read: no commit or status asked, no scoring written, and
    the same refusal with no freeze or registry there at all. Every spelling of --rows that the command takes is tried,
    and none, each with and without --extras (a run folder that is not there) and with --release alone (a file that is
    not there): the refusal comes before row C's, --extras' and --release's own."""
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    asked = []

    def head(path):
        asked.append(path)
        return ROW_A_HEAD if path == checkout else SCORER_HEAD

    spellings = [",".join(rows) for size in (1, 2, 3) for rows in itertools.product(ROWS, repeat=size)]
    assert len(spellings) == 39 and all(_rows(rows) for rows in spellings)        # each one the command takes
    for rows in [None, *spellings]:
        for extras in ([], ["--extras", str(tmp_path / "no run")], ["--release", str(tmp_path / "no release")]):
            command = ["--data", str(data), "score", *(["--rows", rows] if rows else []), "--half", "held_out",
                       "--checkout", str(checkout), *extras]
            assert main(command, head=head, status=_statuses(checkout, asked=asked), now=lambda: NOW) == 1
            assert capsys.readouterr().err == f"score: {HELD_OUT_REFUSED}\n", (rows, extras)
            assert asked == [] and _scorings(data) == []
    command = ["--data", str(tmp_path / "empty"), "score", "--half", "held_out", "--checkout", str(checkout)]
    assert main(command, head=head, status=_statuses(checkout, asked=asked), now=lambda: NOW) == 1
    assert capsys.readouterr().err == f"score: {HELD_OUT_REFUSED}\n" and asked == []   # before the freeze is read
    command = ["--data", str(data), "score", "--half", "tuning", "--checkout", str(checkout)]
    assert main(command, head=head, status=_statuses(checkout, asked=asked), now=lambda: NOW) == 0   # tuning: scored
    [path] = _scorings(data)
    assert list(json.loads(path.read_bytes())["rows"]) == ["A", "B"]                # the rows by default


@pytest.mark.parametrize("body", [
    b"not JSON", b"\xff", b"[]", b'"a scoring"', b"17", b"null", b"{}",
    b'{"id": "223005Z-score-ab12"}',                                             # no time
    b'{"made": "2026-11-26T22:30:05+00:00"}',                                    # no id
    b'{"made": "yesterday", "id": "223005Z-score-ab12"}',                         # a time that is no ISO time
    b'{"made": "2026-11-26T22:30:05", "id": "223005Z-score-ab12"}',               # a time with no zone
    b'{"made": 17, "id": "223005Z-score-ab12"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": 17}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": null}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "../x"}',                       # ids not of new_run_id's form
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "104349Z-score-ZZZZ"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "104349Z-score-AB12"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "104349Z-basket-ab12"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "223005Z-score-ab12/../x"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "223005Z-score-ab12\\n"}',
    b'{"made": "2026-11-26T22:30:05+00:00", "id": "23005Z-score-ab12"}',
])
def test_put_refuses_a_file_that_is_not_a_scoring(tmp_path, capsys, body):
    """--put of a file that is not a scoring (not JSON, not an object, its time "made" or its "id" missing or of
    another kind, a time with no zone, an id not of `collector.run.new_run_id`'s form for a scoring) stops with a plain
    line naming the file, never a traceback; nothing is put, and the archive is not even asked for."""
    path = tmp_path / "scoring.json"
    path.write_bytes(body)
    asked = []

    def archive(environ, local_env):
        asked.append(local_env)
        return MemoryStore()

    put = ["--data", str(tmp_path / "data"), "score", "--put", str(path)]
    assert main(put, environ={}, archive=archive, now=lambda: NOW) == 1
    err = capsys.readouterr().err
    assert err == (f'{path}: not a scoring, which is a JSON object whose "made" is an ISO time with its zone and whose '
                   '"id" is a scoring\'s id (HHMMSSZ-score- and four lower-case hex digits); nothing was put\n')
    assert asked == []


def test_the_commit_is_git_s(tmp_path):
    done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    assert _git_head(ROOT) == done.stdout.strip() and re.fullmatch("[0-9a-f]{40}", _git_head(ROOT))
    with pytest.raises(Stop, match="not a git checkout"):
        _git_head(tmp_path)


def test_the_status_is_git_s_for_the_paths_asked(tmp_path):
    """git's short status of the paths asked, or of the whole tree when none is: an edit, an untracked file, nothing
    for a file outside the paths or a file git ignores."""
    repo = tmp_path / "repo"
    for path in ("offline/a.py", "src/b.py", "docs/c.md", ".gitignore"):
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text("__pycache__/\n" if path == ".gitignore" else "one\n")
    git = ["git", "-C", str(repo)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "one"],
                   check=True)
    assert _git_status(repo) == "" and _git_status(repo, ("offline", "src")) == ""
    (repo / "docs" / "c.md").write_text("two\n")
    (repo / "offline" / "__pycache__").mkdir()
    (repo / "offline" / "__pycache__" / "a.pyc").write_bytes(b"")
    assert _git_status(repo, ("offline", "src")) == "" and _git_status(repo) == " M docs/c.md\n"
    (repo / "src" / "b.py").write_text("two\n")
    (repo / "offline" / "d.py").write_text("new\n")
    assert _git_status(repo, ("offline", "src")) == " M src/b.py\n?? offline/d.py\n"   # tracked first, as git lists
    with pytest.raises(Stop, match="not a git checkout"):
        _git_status(tmp_path / "nothing")
