"""search.js's twin of `shopper.looser` (docs/looser-search.md; the looser-search plan's Tasks 2 and 3) under Node,
through `tests/search_harness.js`: its table is Python's, it gives every case and every search of tests/test_looser.py
the same answer, and the search box shows it. Node is a CI tool for this file, as for tests/test_search_js.py."""
import json

from shopper.looser import WORDS, search
from shopper.search import SCRIPT
from shopper.wordindex import MANIFEST
from test_looser import BREAD, FIT_CASES, FULL, FULL_SEARCH, NEAR_CASES, PANTRY, PART_CASES, SNACKS, _words, asked
from test_search_js import FAILED, NOTHING_LINE, _listed_codes, _parsed, _row, _rows, _run, _search, _served


def _differ(cases, found, expected):
    """The cases the script answers otherwise, with its answer."""
    assert len(found) == len(expected) == len(cases)
    return [(case, got) for case, got, wanted in zip(cases, found, expected) if got != wanted]


def test_the_scripts_table_is_the_pythons():
    parts = SCRIPT.read_text(encoding="utf-8").split("/*LOOSER*/")
    assert len(parts) == 3, "search.js holds its table between two /*LOOSER*/ markers"
    assert json.loads(parts[1]) == WORDS


def test_a_searchs_parts():
    found = _run("parts", [_words(search) for search, _, _ in PART_CASES])
    assert _differ(PART_CASES, found, [{"parts": parts, "adds": adds} for _, parts, adds in PART_CASES]) == []


def test_who_may_say_without():
    found = _run("fits", [[product, thing] for product, thing, _ in FIT_CASES])
    assert _differ(FIT_CASES, found, [fits for _, _, fits in FIT_CASES]) == []


def test_a_search_about_a_diet_gets_no_near_match():
    found = _run("near", [_words(search) for search, _ in NEAR_CASES])
    assert _differ(NEAR_CASES, found, [near for _, near in NEAR_CASES]) == []


def _python(built, typed, today):
    """`search`'s answer as the script's JSON has it."""
    answer = search(built.get, typed, today)
    return {"shown": answer.shown, "flagged": answer.flagged, "near": answer.near,
            "matched": {code: list(words) for code, words in answer.matched.items()}, "read": answer.read}


def test_the_script_answers_as_python():
    """Every search of tests/test_looser.py: the same entries in the same order, whichever of a product's two is shown,
    `flagged`, `near`, `matched` and the keys read."""
    everything = asked()
    found = _run("looser", [{"files": _parsed(files), "queries": calls} for files, calls in everything])
    assert len(found) == len(everything)
    for (files, calls), answers in zip(everything, found):
        assert _differ(calls, answers, [_python(files, typed, today) for typed, today in calls]) == []


# the search box

def _page(shelf, typed, **broken):
    return _search([typed], _served(shelf.todays, shelf.built, **broken))


def _asked_for(page):
    return [request["url"] for request in page["requests"]]


def test_the_search_box_shows_a_looser_answer():
    page = _page(PANTRY, "מיונז של יוחננוף")
    assert _listed_codes(page["html"]) == [PANTRY.codes["mayonnaise"]]
    assert _asked_for(page).count(MANIFEST) == 1                               # kept from the word index's own read
    page = _page(BREAD, "לחם בלי גלוטן")
    assert _listed_codes(page["html"]) == [BREAD.codes[name] for name in ("fresh", "dark", "plain")]


def test_a_search_with_a_list_and_no_without_reads_nothing_more():
    typed = "חטיף קוקוס"
    [found] = _run("words", {"files": _parsed(SNACKS.built), "queries": [[typed, SNACKS.today(typed)]]})
    page = _page(SNACKS, typed)
    assert _listed_codes(page["html"]) == found["shown"] == [SNACKS.codes["coconut bar"]]
    assert [url for url in _asked_for(page) if url.startswith("search/w/")] == found["read"]


def test_a_search_that_could_show_nothing_asks_for_no_word_file():
    typed = "ללא גלוטן ובוטנים"
    page = _page(SNACKS, typed)
    assert page["html"] == NOTHING_LINE
    assert [url for url in _asked_for(page) if url.startswith("search/w/")] == [MANIFEST]


def test_a_without_search_that_empties_the_list_says_nothing_found():
    """What the word index finds goes, and the line is the one for an empty list, not the one about the network."""
    for typed in ("peanut free", "ללא בוטנים"):
        assert _page(SNACKS, typed)["html"] == NOTHING_LINE, typed


def test_a_kept_product_shows_the_english_its_word_entry_holds():
    """50 in today's list, for which the word index is not read: only the looser step's files hold the English."""
    html = _page(FULL, FULL_SEARCH)["html"]
    shown = [FULL.entries[name] for name in FULL.shown(FULL.ask(FULL_SEARCH))]
    assert _rows(html) == {code: _row(code, title, english) for code, title, english, *_ in shown}


def test_a_looser_file_that_fails_says_what_today_says():
    """A file only the looser step reads: an empty list says "Nothing found", not the line about the network, and a list
    stays, whatever it holds. A manifest that fails the word index's own lookup still says so."""
    [mayonnaise] = [key for key in PANTRY.ask("מיונז של יוחננוף").read if key != MANIFEST]
    for how in ("failing", "rejecting"):
        assert _page(PANTRY, "מיונז של יוחננוף", **{how: [mayonnaise]})["html"] == NOTHING_LINE, how
        assert FAILED in _page(PANTRY, "מיונז של יוחננוף", **{how: [MANIFEST]})["html"], how
        page = _page(FULL, FULL_SEARCH, **{how: [MANIFEST]})                   # with 50 today, the looser step's alone
        assert _listed_codes(page["html"]) == [item[0] for item in FULL.today(FULL_SEARCH)], how
