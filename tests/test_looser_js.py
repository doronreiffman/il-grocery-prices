"""search.js's twin of `shopper.looser` (docs/looser-search.md; the looser-search plan's Tasks 2 to 4) under Node,
through `tests/search_harness.js`: its table is Python's, it gives every case and every search of tests/test_looser.py
the same answer, and the search box shows it. Node is a CI tool for this file, as for tests/test_search_js.py."""
import json
import re

from basket.check import PRONOUNS, flatten
from shopper.looser import WORDS, search
from shopper.search import SCRIPT, pieces
from shopper.words import NEVER
from shopper.wordindex import MANIFEST, Extra, files, node_key
from test_looser import (ALL_IN, BAG_SEARCHES, BAGS, BREAD, BUTTER, DRINKS, FIT_CASES, FREE_BRAND, FULL, FULL_SEARCH,
                         NEAR_CASES, NEAR_FAILS, ONE_LETTER, PANTRY, PART_CASES, PISTACHIO, SNACKS, THING_CASES,
                         _product, _shelf, _words, asked, parsed)
from test_search_js import (CAPPED, FAILED, FLAGGED, NOTHING_LINE, _late, _listed_codes, _parsed, _row, _rows, _run,
                            _search, _served)
from test_wordindex import _item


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
    assert _differ(PART_CASES, found, [parsed(search) for search, _, _ in PART_CASES]) == []


def test_what_a_product_must_be_without():
    """The same things in the same order."""
    found = _run("parts", [_words(search) for search, _ in THING_CASES])
    assert _differ(THING_CASES, found, [parsed(search) for search, _ in THING_CASES]) == []


def test_who_may_say_without():
    found = _run("fits", [[product, thing] for product, thing, _ in FIT_CASES])
    assert _differ(FIT_CASES, found, [fits for _, _, fits in FIT_CASES]) == []


def test_a_search_about_a_diet_gets_no_near_match():
    found = _run("near", [_words(search) for search, _ in NEAR_CASES])
    assert _differ(NEAR_CASES, found, [near for _, near in NEAR_CASES]) == []


def _python(built, typed, today, today_read=True, todays=None):
    """`search`'s answer as the script's JSON has it."""
    answer = search(built.get, typed, today, today_read, todays)
    return {"shown": answer.shown, "flagged": answer.flagged, "near": answer.near,
            "matched": {code: list(words) for code, words in answer.matched.items()}, "read": answer.read,
            "respelt": answer.respelt}


def test_the_script_answers_as_python():
    """Every search of tests/test_looser.py: the same entries in the same order, whichever of a product's two is shown,
    `flagged`, `near`, `matched` and the keys read."""
    everything = asked()
    found = _run("looser", [{"files": _parsed(files), "queries": calls} for files, calls in everything])
    assert len(found) == len(everything)
    for (files, calls), answers in zip(everything, found):
        assert _differ(calls, answers, [_python(files, *call) for call in calls]) == []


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


def test_a_food_named_second_is_not_shown():
    for shelf, typed in ((DRINKS, "ללא סוכר או שקדים"), (DRINKS, "ללא סוכר או"), (DRINKS, "ללא סוכר ושקדים")):
        assert _page(shelf, typed)["html"] == NOTHING_LINE, typed
    assert _listed_codes(_page(DRINKS, "ללא סוכר או סויה")["html"]) == [DRINKS.codes["neither"]]
    assert _listed_codes(_page(PISTACHIO, "ללא פיסטוק")["html"]) == [PISTACHIO.codes["without"]]


def test_the_other_ways_of_saying_without():
    """"Free" after a Hebrew food, "אין" and butter after "and", as the search box answers them; and the brands."""
    for shelf, typed, names in ((FREE_BRAND, "בוטנים free", ["without"]), (ALL_IN, "אין בוטנים", ["without"]),
                                (BUTTER, "ללא סוכר ו חמאה", ["neither"])):
        html = _page(shelf, typed)["html"]
        assert _listed_codes(html) == [shelf.codes[name] for name in names], typed
        assert _lines(html) == [CAUTION], typed
    for typed in ("חלב free", "גבינה free", "egg free r", "gluten free with", "חלב fre"):
        assert _page(FREE_BRAND, typed)["html"] == NOTHING_LINE, typed
    html = _page(ALL_IN, "אול אין בוטנים")["html"]
    assert _listed_codes(html) == [ALL_IN.codes["peanut"]] and _lines(html) == []


def test_a_kept_product_shows_the_english_its_word_entry_holds():
    """50 in today's list, for which the word index is not read: only the looser step's files hold the English."""
    html = _page(FULL, FULL_SEARCH)["html"]
    shown = [FULL.entries[name] for name in FULL.shown(FULL.ask(FULL_SEARCH))]
    assert _rows(html) == {code: _row(code, title, english) for code, title, english, *_ in shown}


def test_a_looser_file_that_fails_says_what_today_says():
    """A file only the looser step reads: an empty list says "Nothing found", not the line about the network. A manifest
    that fails the word index's own lookup still says so."""
    [mayonnaise] = [key for key in PANTRY.ask("מיונז של יוחננוף").read if key != MANIFEST]
    for how in ("failing", "rejecting"):
        assert _page(PANTRY, "מיונז של יוחננוף", **{how: [mayonnaise]})["html"] == NOTHING_LINE, how
        assert FAILED in _page(PANTRY, "מיונז של יוחננוף", **{how: [MANIFEST]})["html"], how


# the page's lines (the looser-search plan's Task 4)

NEAR_LINE = "<p>Nothing has all of those words. These have all but one.</p>"
CAUTION = "<p>Going by product names, some written by AI. Check the label.</p>"


def _lines(html):
    return re.findall("<p>.*?</p>", html)


def test_the_near_line_stands_above_the_list():
    for typed, found in BAG_SEARCHES.items():
        html = _page(BAGS, typed)["html"]
        assert html.startswith(NEAR_LINE + "<ul>") and _lines(html) == [NEAR_LINE], typed
        assert _listed_codes(html) == [BAGS.codes[name] for name in found], typed


def test_a_search_for_a_diet_says_nothing_found():
    """The bread that "לחם תלמה פרוס" gets, above, holds all but one word of each of these."""
    for typed in ('לחם ל"ג פרוס', "לחם ל.ג פרוס"):
        assert _page(BAGS, typed)["html"] == NOTHING_LINE, typed


def test_a_rules_match_has_no_line():
    for shelf, typed in ((PANTRY, "מיונז של יוחננוף"), (BAGS, "שקיות של זיפ"), (BAGS, "ice tub")):
        html = _page(shelf, typed)["html"]
        assert _listed_codes(html) and _lines(html) == [], typed


NOODLES_AND_SUGAR = _shelf({
    **{f"plain {number}": _product(f"Noodles plain {number}") for number in range(60)},
    **{f"candy {number}": _product(f"Candy sugar {number}") for number in range(60)},
    **{f"both {number}": _product(f"Noodles and sugar {number}") for number in range(5)},   # among the first 50
}, 2000)
NOODLES_WITH_SUGAR = _shelf({f"both {number}": _product(f"Noodles sugar {number}") for number in range(60)}, 2000)


FREEZERS = _shelf({
    **{f"plain {number}": _product(f"Freezer plain {number}") for number in range(60)},
    **{f"sugar {number}": _product(f"Freezer and sugar {number}") for number in range(5)},          # among the first 50
}, 2000)


def test_a_without_list_ends_with_the_caution():
    """Whichever step the list came from: today's products that fit, others too, or, when no part of the search has a
    file to read, today's that fit by the names today shows. After any other line; never under an empty list, or a
    search that names nothing to be without."""
    for shelf, typed, lines in ((SNACKS, "ללא גלוטן", []), (BREAD, "לחם בלי גלוטן", []), (FULL, FULL_SEARCH, [CAPPED]),
                                (ONE_LETTER, "ללא ח", []), (FREEZERS, "s free", [FLAGGED])):     # a brand of one letter
        html = _page(shelf, typed)["html"]
        assert html.endswith("</ul>" + "".join([*lines, CAUTION])) and _lines(html) == [*lines, CAUTION], typed
    for shelf, typed in ((SNACKS, "ללא בוטנים"), (SNACKS, "ללא גלוטן ובוטנים"), (NOODLES_AND_SUGAR, "no sug"),
                         (NOODLES_WITH_SUGAR, "no sug"),                    # judged, though of more than 50,
                         (NOODLES_AND_SUGAR, "no s"), (NOODLES_WITH_SUGAR, "no s")):           # or of one letter
        assert _page(shelf, typed)["html"] == NOTHING_LINE, typed
    for shelf, typed in ((SNACKS, "חטיף קוקוס"), (SNACKS, "gluten"), (BREAD, "לחם")):
        html = _page(shelf, typed)["html"]
        assert _listed_codes(html) and _lines(html) == [], typed


def test_a_without_list_is_judged_though_a_file_fails():
    """What stays has the caution under it, and an empty list says "Nothing found", with none; but the line about the
    network where today's own files failed too."""
    peanut, gluten = node_key("pe"), node_key("gl")
    for how in ("failing", "rejecting"):
        page = _page(SNACKS, "peanut free", **{how: [peanut]})
        assert page["html"] == NOTHING_LINE and peanut in _asked_for(page), how
        page = _page(SNACKS, "gluten free", **{how: [gluten]})
        assert _listed_codes(page["html"]) == [SNACKS.codes["coconut bar"]] and gluten in _asked_for(page), how
        assert page["html"].endswith("</ul>" + CAUTION) and _lines(page["html"]) == [CAUTION], how
        html = _page(FULL, FULL_SEARCH, **{how: [MANIFEST]})["html"]           # with 50 today, the looser step's alone
        assert _listed_codes(html) == [FULL.codes[f"cola {number}"] for number in range(10, 59)], how
        assert _lines(html) == [CAUTION], how
        assert FAILED in _page(SNACKS, "peanut free", **{how: ["search/pieces.json", peanut]})["html"], how


CRACKERS = _shelf({
    "crackers": _product("קרקר פשתן ציה", shown="Flax and chia crackers"),
    "cookies": _product("עוגיות ללא סוכר", shown="Sugar free cookies"),
})


def test_an_english_near_match_keeps_its_english_name():
    """Its English name shows when it holds every word the product matched on, not every word typed; so too for a
    product the rules found. A product of today's list goes by the words typed."""
    for name, typed, english in (("crackers", "flax chia wraps", "Flax and chia crackers"),
                                 ("crackers", "פשתן ציה wraps", None), ("crackers", "flax wraps ציה", None),
                                 ("cookies", "cookies without sugar", "Sugar free cookies"),
                                 ("cookies", "sugar free cookies", "Sugar free cookies"),
                                 ("cookies", "cookies ללא סוכר", None)):
        code, title, *_ = CRACKERS.entries[name]
        assert _rows(_page(CRACKERS, typed)["html"]) == {code: _row(code, title, english)}, typed


def test_a_barcode_named_as_every_object_s_own_is_listed():
    """The words a product matched on are looked up by its barcode, which no name an object of the script has of its own
    stands for: a list of the word index's, with no such words, and one the looser step brought, with them."""
    covered = {code: _item(code, {"ramilevy": title})
               for code, title in (("constructor", "שוקולד"), ("__proto__", "ופל"))}
    extra = {code: Extra("Chocolate wafer", ("Chocolate wafer",)) for code in covered}
    served = _served(pieces(covered), dict(files(covered, extra)))
    for typed in ("chocolate", "chocolate של wafer"):
        assert _rows(_search([typed], served)["html"]) == {
            code: _row(code, item.title, "Chocolate wafer") for code, item in covered.items()}, typed


def test_a_near_match_needs_every_file():
    """A file only the near step reads fails: "Nothing found", as today. Today's own list or piece fails: the line about
    the network, and nothing said of a list that was never read."""
    last = BAGS.ask(NEAR_FAILS).read[-1]
    for how in ("failing", "rejecting"):
        assert _page(BAGS, NEAR_FAILS, **{how: [last]})["html"] == NOTHING_LINE, how
        for todays in ("search/pieces.json", "search/05e0.json"):
            assert FAILED in _page(BAGS, NEAR_FAILS, **{how: [todays]})["html"], (how, todays)


def test_a_slow_looser_answer_never_replaces_a_newer_one():
    """A word file only the near step reads answers late, after the next search is on the page."""
    slow = _late(_served(BAGS.todays, BAGS.built), BAGS.ask(NEAR_FAILS).read[-1], 100)
    late = _run("page", {"inputs": [{"value": NEAR_FAILS}], "responses": slow})
    assert _lines(late["html"]) == [NEAR_LINE]
    page = _run("page", {"inputs": [{"value": NEAR_FAILS, "wait": "asked"}, {"value": "שקיות גליל"}],
                         "responses": slow})
    assert BAGS.ask(NEAR_FAILS).read[-1] in _asked_for(page)
    assert _listed_codes(page["html"]) == [BAGS.codes[name] for name in ("roll bags", "two roll bags")]
    assert _lines(page["html"]) == []


def test_the_near_line_passes_the_page_words():
    """Both lines, as the page has them: no NEVER phrase and no "we", "our" or "us", flattened as the site check
    flattens (basket.check)."""
    lines = [line for shelf, typed in ((BAGS, NEAR_FAILS), (BREAD, "לחם בלי גלוטן"))
             for line in _lines(_page(shelf, typed)["html"])]
    assert lines == [NEAR_LINE, CAUTION]
    for line in lines:
        assert [phrase for phrase in NEVER if flatten(phrase) in flatten(line)] == [], line
        assert not PRONOUNS.search(flatten(line)), line
