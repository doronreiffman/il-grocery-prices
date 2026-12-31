"""search.js's twin of a search with one word misspelt (`shopper.looser`, "One letter off"; the typo plan's Task 2)
under Node, through `tests/search_harness.js`: every case and every search of tests/test_typos.py gets Python's answer.
Node is a CI tool for this file, as for tests/test_search_js.py."""
from test_looser import _product, _shelf
from test_looser_js import _differ, _python
from test_search_js import _parsed, _run
from test_typos import ONE_OFF_CASES, _today_of, ask, asked


def _script(everything):
    """The script's answers to `asked`'s searches."""
    return _run("looser", [{"files": _parsed(files), "queries": calls, "todays": _parsed(todays) if todays else False}
                           for files, calls, todays in everything])


def test_one_letter_off_as_python():
    found = _run("oneOff", [[typed, word] for typed, word, _ in ONE_OFF_CASES])
    assert _differ(ONE_OFF_CASES, found, [off for _, _, off in ONE_OFF_CASES]) == []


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
