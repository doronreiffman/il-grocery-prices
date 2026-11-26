"""The scorer (docs/product-names.md section 8; docs/product-names-plan.md Task 8 and its calls 21, 23 and 31): row A
run from a checkout's own code, on both sides of its subprocess; the scoring refused when the new search's first step
differs from row A; rows B and C by the Python twin, today's list then the word index's matches; a hit among the first
10, and the first 1 and 3 for English; intervals that resample products, never searches; each style's total weighted
by the bands' share of the registry; every miss with its cause; a scoring put once under its own key; and the command.

Row A's checkout here is a temporary copy of the current `src/`, since the repository's tests cannot count on commit
7ff9faf being there. Every product is synthetic: barcodes 2 and twelve digits, or the word index's seeded registry."""
import hashlib
import json
import random
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from collector.run import new_run_id
from collector.store import MemoryStore, Stored
from names import score as names_score
from names import searches as names_searches
from names.__main__ import Stop, _git_head, main
from names.score import (ENGLISH_FIRSTS, FIRST, RESAMPLES, ROW_A_COMMIT, SCORE_SEED, SCORINGS, AlreadyScored,
                         FirstStepDiffers, Miss, RowAFailed, first_step_differs, misses, put_scoring, row_a, row_b,
                         row_c, score, scoring_key, table, weights)
from names.searches import STYLES, Frozen, Search, band, freeze_body
from shopper.columns import COLUMNS
from shopper.history import Covered, covered_path, read_covered
from shopper.search import normalize, pieces, today_lookup
from shopper.wordindex import Extra, entry
from test_names_cli import write_registry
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
    # the same products give the same interval in any order
    again = table(lists, searches[::-1], halves, "held_out", {"1": 0.0, "2-4": 0.0, "5-9": 1.0})["source1/first10"]
    assert again == cell


def test_the_seed_gives_a_scoring_the_same_intervals_every_time(monkeypatch):
    """Products of one to five searches each, so the shares are fine-grained and every seed tried gives another
    interval: the scoring's own seed gives the same one each time it is made."""
    searches, lists = [], {}
    for n in range(40):
        for k in range(n % 5 + 1):
            searches.append(_search(_code(10 + n), f"spread {n} {k}", "other_chain", k, "5-9"))
            lists[f"spread {n} {k}"] = [_code(10 + n)] if (n + k) % 3 else []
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


def _scorings(data) -> list[Path]:
    folder = data / "names" / "scorings"
    return sorted(path for path in folder.rglob("*") if path.is_file()) if folder.exists() else []


def test_score_writes_the_scoring_and_put_puts_it_once(tmp_path, monkeypatch, capsys, checkout):
    data, _, covered = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    assert main(command, head=_heads(checkout), now=lambda: NOW) == 0
    [path] = _scorings(data)
    assert re.fullmatch(r"names/scorings/2026-11-27/223005Z-score-[0-9a-f]{4}\.json",
                        path.relative_to(data).as_posix())
    record = json.loads(path.read_bytes())
    frozen_sha = names_searches.FROZEN_SHA256
    assert {key: record[key] for key in ("v", "id", "made", "half", "freeze_sha256", "registry_day", "row_a_commit",
                                         "scored_at", "resamples", "seed")} == {
        "v": 1, "id": path.stem, "made": "2026-11-26T22:30:05+00:00", "half": "tuning", "freeze_sha256": frozen_sha,
        "registry_day": "2026-11-23", "row_a_commit": ROW_A_HEAD, "scored_at": SCORER_HEAD, "resamples": 2000,
        "seed": "q50-score"}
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
    assert main(put, environ=environ, archive=archive, now=lambda: NOW + timedelta(hours=1)) == 0
    key = path.relative_to(data).as_posix()
    assert list(store.objects) == [key] and store.objects[key].body == path.read_bytes()
    assert asked == [tmp_path / "scripts" / "local.env"] and key in capsys.readouterr().out
    assert main(put, environ=environ, archive=archive, now=lambda: NOW + timedelta(hours=2)) == 1
    assert "already" in capsys.readouterr().err and list(store.objects) == [key]


def test_score_refuses_a_registry_changed_since_the_freeze(tmp_path, monkeypatch, capsys, checkout):
    data, path, covered = _scoring_data(tmp_path, monkeypatch)
    path.unlink()
    write_registry(path, dict(list(_causes_catalogue().items())[:-1]))
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    assert main(command, head=_heads(checkout), now=lambda: NOW) == 1
    assert "not the freeze's" in capsys.readouterr().err and _scorings(data) == []


def test_score_refuses_a_checkout_at_another_commit(tmp_path, monkeypatch, capsys, checkout):
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    command = ["--data", str(data), "score", "--rows", "A,B", "--half", "tuning", "--checkout", str(checkout)]
    assert main(command, head=_heads(checkout, "5078a2f" + "0" * 33), now=lambda: NOW) == 1
    assert f"not {ROW_A_COMMIT}" in capsys.readouterr().err and _scorings(data) == []


def test_score_takes_rows_a_and_b_and_needs_a_half_and_a_checkout(tmp_path, monkeypatch, capsys, checkout):
    data, _, _ = _scoring_data(tmp_path, monkeypatch)
    for rows in ("A,C", "C", "A,B,"):                   # row C comes with its readings (Task 14)
        with pytest.raises(SystemExit) as stopped:
            main(["--data", str(data), "score", "--rows", rows, "--half", "tuning", "--checkout", str(checkout)])
        assert stopped.value.code == 2
    assert "rows are A and B" in capsys.readouterr().err
    assert main(["--data", str(data), "score", "--rows", "A,B", "--checkout", str(checkout)]) == 1
    assert "--half and --checkout" in capsys.readouterr().err and _scorings(data) == []


def test_the_commit_is_git_s(tmp_path):
    done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    assert _git_head(ROOT) == done.stdout.strip() and re.fullmatch("[0-9a-f]{40}", _git_head(ROOT))
    with pytest.raises(Stop, match="not a git checkout"):
        _git_head(tmp_path)
