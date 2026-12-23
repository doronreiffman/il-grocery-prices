"""search.js's twin of `shopper.looser` (docs/looser-search.md; the looser-search plan's Task 2) under Node, through
`tests/search_harness.js`: its table is Python's, and it gives every case of tests/test_looser.py the same answer. Node
is a CI tool for this file, as for tests/test_search_js.py."""
import json

from shopper.looser import WORDS
from shopper.search import SCRIPT
from test_looser import FIT_CASES, NEAR_CASES, PART_CASES, _words
from test_search_js import _run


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
