"""search.js's twin of a search with one word misspelt (`shopper.looser`, "One letter off"; the typo plan's Tasks 2 and
3) under Node, through `tests/search_harness.js`: every case and every search of tests/test_typos.py gets Python's
answer, and the search box shows it under a line of its own. Node is a CI tool for this file, as for
tests/test_search_js.py."""
from dataclasses import replace

from basket.check import PRONOUNS, flatten
from shopper.looser import _half_without, _nearly_without
from shopper.words import NEVER
from shopper.wordindex import SPELL_FOLDER, node_key, spell_key
from test_looser import BAGS, _product, _shelf
from test_looser_js import NEAR_LINE, _asked_for, _differ, _lines, _page, _python
from test_search_js import (FLAGGED, FLAGGED_50, NOTHING_LINE, _from_store, _late, _listed_codes, _parsed, _root_page,
                            _row, _rows, _run, _served, _site, _store_page)
from test_typos import (BEGINNINGS, CAPSULES, CAPSULES_SEARCH, EMPTIED, EMPTIED_SEARCHES, GUARDED, INSIDE_A_WORD,
                        INSIDE_SEARCH, KETCHUP, ONE_OFF_CASES, SLIPS, SPLIT, SPLIT_SEARCH, SPLIT_TODAYS, _lists,
                        _today_of, ask, asked)


def _script(everything):
    """The script's answers to `asked`'s searches."""
    return _run("looser", [{"files": _parsed(files), "queries": calls, "todays": _parsed(todays) if todays else False}
                           for files, calls, todays in everything])


def test_one_letter_off_as_python():
    found = _run("oneOff", [[typed, word] for typed, word, _ in ONE_OFF_CASES])
    assert _differ(ONE_OFF_CASES, found, [off for _, _, off in ONE_OFF_CASES]) == []


def test_a_without_half_typed_or_gone_wrong_as_python():
    """Each of the two rules by itself, on every beginning and every slip of the words that say "without", a food run on
    to them, and words that are neither."""
    run_on = [half + food for half in BEGINNINGS for food in ("לימונ", "corn")]
    words = [*BEGINNINGS, *SLIPS, *run_on, "מינוז", "ketchop"]
    for op, rule in (("halfWithout", _half_without), ("nearlyWithout", _nearly_without)):
        expected = [rule(word) for word in words]
        assert set(expected) == {True, False}
        assert _differ(words, _run(op, words), expected) == [], op


def test_the_script_answers_as_python():
    """The same entries in the same order, `flagged`, `near`, `matched`, `respelt` and the keys read."""
    everything = asked()
    found = _script(everything)
    assert len(found) == len(everything)
    for (files, calls, todays), answers in zip(everything, found):
        assert _differ(calls, answers, [_python(files, *call, todays=_today_of(todays)) for call in calls]) == []


SETS = _shelf({"set": _product("Constructer set")})
SETS_SEARCH = "constructor set"


def test_a_word_every_object_knows_is_looked_for_in_the_list():
    """"constructor" is no word of a name here, though every object of the script has one of its own."""
    assert ask(SETS, SETS_SEARCH).respelt == "constructer set"
    everything = [(SETS.built, [[SETS_SEARCH, SETS.today(SETS_SEARCH)]], SETS.todays)]
    [[answer]] = _script(everything)
    assert answer == _python(SETS.built, SETS_SEARCH, SETS.today(SETS_SEARCH), todays=_today_of(SETS.todays))


# the search box

TYPO_LINE = "<p>Nothing found. Closest matches:</p>"


def test_the_typo_line_stands_above_the_list():
    """On the front page and on a store page, a folder down: there every file is asked for from the site's root."""
    served = _served(KETCHUP.todays, KETCHUP.built)
    for typed in ("קטשופ הייץ", "קשטופ היינץ"):
        front = _site(_root_page(search=True), inputs=[{"value": typed}], responses=served)["html"]
        assert front.startswith(TYPO_LINE + "<ul>") and _lines(front) == [TYPO_LINE], typed
        assert _listed_codes(front) == [KETCHUP.codes["heinz"]], typed
        store = _site(_store_page("osherad"), inputs=[{"value": typed}], responses=_from_store(served))["html"]
        assert store == front.replace('href="p/', 'href="../p/'), typed


def test_the_english_name_goes_by_the_search_as_read():
    """Or, for a product the looser step brought, by the words it matched on: "של", "of", is none of them."""
    code, title, english, *_ = KETCHUP.entries["heinz"]
    assert english == "Heinz ketchup"
    assert ask(KETCHUP, "ketchop של heinz").matched == {code: ("ketchup", "heinz")}
    for typed in ("ketchop heinz", "ketchop של heinz"):
        assert _rows(_page(KETCHUP, typed)["html"]) == {code: _row(code, title, english)}, typed


# "omega" and "cap" each start more than 50 products, of which the index keeps 50; five hold both
OILS = _shelf({
    **{f"oil {number}": _product(f"Omega3 oil {number}") for number in range(10, 70)},
    **{f"mint {number}": _product(f"Capsules mint {number}") for number in range(10, 70)},
    **{f"both {number}": _product(f"Omega3 capsules {number}") for number in range(5)},
}, 2000)


def test_a_flagged_list_of_a_close_spelling_says_so():
    """As any flagged list does: 50 end with their own line, fewer with the one on more matches."""
    for shelf, count, line in ((CAPSULES, 50, FLAGGED_50), (OILS, 5, FLAGGED)):
        answer, html = ask(shelf, CAPSULES_SEARCH), _page(shelf, CAPSULES_SEARCH)["html"]
        assert (answer.respelt, answer.flagged, len(answer.shown)) == ("omega cap", True, count)
        assert _listed_codes(html) == [item[0] for item in answer.shown]
        assert html.endswith("</ul>" + line) and _lines(html) == [TYPO_LINE, line], count


def test_a_search_that_shows_a_list_asks_for_no_list_of_words():
    page = _page(KETCHUP, "קטשופ היינץ")
    assert _listed_codes(page["html"]) == [KETCHUP.codes["heinz"]] and _lines(page["html"]) == []
    assert [url for url in _asked_for(page) if url.startswith(f"{SPELL_FOLDER}/")] == []


def test_a_list_that_fails_says_nothing_found():
    """Never the line about the network, whichever file of the step fails: a letter's words, or all of them, as before
    the first morning that writes them; a word file of the search as read; or today's piece for it."""
    typed, piece = "קטשופ הייץ", "search/0070-0061.json"
    turned = "היינץ קשטופ"                      # not in today's list, which has a name's words in their order
    lists = _lists(ask(KETCHUP, typed))
    assert lists == [spell_key("ק"), spell_key("ה")]
    assert _listed_codes(_page(KETCHUP, turned)["html"]) == [KETCHUP.codes["heinz"]]
    split = replace(SPLIT, todays=SPLIT_TODAYS)
    for how in ("failing", "rejecting"):
        for shelf, search, key in (*((KETCHUP, typed, key) for key in lists), (KETCHUP, turned, node_key("קט")),
                                   (split, SPLIT_SEARCH, piece)):
            page = _page(shelf, search, **{how: [key]})
            assert page["html"] == NOTHING_LINE and key in _asked_for(page), (how, key)

    def with_no_lists(shelf, search):
        return _page(shelf, search, failing=[key for key in shelf.built if key.startswith(f"{SPELL_FOLDER}/")])["html"]

    assert with_no_lists(KETCHUP, typed) == NOTHING_LINE
    html = with_no_lists(BAGS, "שקיות זיפ תלמה")
    assert _listed_codes(html) == [BAGS.codes[name] for name in ("zip bags", "c zip bags", "large zip bags")]
    assert _lines(html) == [NEAR_LINE]


def test_an_emptied_list_says_nothing_found():
    """The words of ק, over their limit, are written as `{}`: no error, and no line about the network."""
    for typed in EMPTIED_SEARCHES:
        page = _page(EMPTIED, typed)
        assert page["html"] == NOTHING_LINE and spell_key("ק") in _asked_for(page), typed


def test_a_name_to_avoid_says_nothing_found():
    for typed in ("חטיף בטנים", "peanut cruch snack"):
        assert _page(GUARDED, typed)["html"] == NOTHING_LINE, typed


def test_today_s_list_of_the_search_as_read_is_the_page_s():
    """Only today's own search looks inside a word."""
    html = _page(INSIDE_A_WORD, INSIDE_SEARCH)["html"]
    assert _listed_codes(html) == [INSIDE_A_WORD.codes["box"]] and _lines(html) == [TYPO_LINE]


def test_a_slow_close_spelling_never_replaces_a_newer_answer():
    """A letter's words answer late, after the next search is on the page."""
    typed, slow = "קטשופ הייץ", _late(_served(KETCHUP.todays, KETCHUP.built), spell_key("ה"), 100)
    late = _run("page", {"inputs": [{"value": typed}], "responses": slow})
    assert _lines(late["html"]) == [TYPO_LINE]
    page = _run("page", {"inputs": [{"value": typed, "wait": "asked"}, {"value": "קטשופ אסם"}], "responses": slow})
    assert spell_key("ה") in _asked_for(page)
    assert _listed_codes(page["html"]) == [KETCHUP.codes["osem"]] and _lines(page["html"]) == []


def test_the_typo_line_passes_the_page_words():
    """As the page has it: no NEVER phrase and no "we", "our" or "us", flattened as the site check flattens
    (basket.check)."""
    [line] = _lines(_page(KETCHUP, "קטשופ הייץ")["html"])
    assert line == TYPO_LINE
    assert [phrase for phrase in NEVER if flatten(phrase) in flatten(line)] == []
    assert not PRONOUNS.search(flatten(line))
