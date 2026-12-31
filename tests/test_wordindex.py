"""The word index and its Python lookup (`shopper.wordindex`; the product-names plan's Task 1): tokens, size words, the
word entry, the node files and their manifest, `pick`, the eight-step ranking with an English search's own step (q100),
and `lookup`, checked against a brute-force answer over a seeded synthetic registry (`tests/words_registry.py`). Names
and barcodes are synthetic."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from itertools import combinations

import pytest

from shopper.history import Covered
from shopper.search import PIECE_MAX, normalize, pieces, today_lookup
from shopper.wordindex import (EMPTY_MANIFEST, EMPTY_SPELLINGS, FOLDER, MANIFEST, MANIFEST_MAX, PHRASE, SHOWN,
                               SPELL_FOLDER, SPELL_FROM, TOP, VERSION, Extra, Found, Node, _listed, as_word_entry,
                               entry, files, in_english, lookup, main_phrase, node_key, order_key, pick, size_words,
                               spell_key, step, tokens)
from words_registry import brute, extras, matches, registry

DAY = date(2026, 10, 1)
HEBREW = re.compile("[\u05d0-\u05ea]")
LATIN = re.compile("[a-zA-Z]")


def _item(code, names, size=None):
    """A covered product; its title the longest name, a tie to the first in code-point order, as the registry has it."""
    title = min(names.values(), key=lambda name: (-len(name), name))
    return Covered(code=code, title=title, names=names, size=size, first_covered=DAY, last_wide={})


def _catalogue(*items):
    return {item.code: item for item in items}


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _digest(value):
    """The first 16 hex digits of the SHA-256 of a value's JSON."""
    return hashlib.sha256(_encode(value)).hexdigest()[:16]


def _today_entries(covered):
    """Every product's entry in today's layout, by barcode, read from today's own pieces."""
    built = pieces(covered)
    return {item[0]: item for key, body in built.items() if key != "search/pieces.json" for item in json.loads(body)}


def _ranked(query, today):
    """`today` ranked, every entry read as all-published names."""
    return sorted((as_word_entry(item) for item in today), key=lambda item: order_key(query, item))


def _codes(found):
    return [item[0] for item in found.shown]


def _milk_and_chocolate(n):
    """`n` products, half "חלב שוקולד <n>" and half "שוקולד חלב <n>": "חלב" and "שוקולד" are whole tokens, "שוק" and
    "שוקו" only starts."""
    return _catalogue(*(_item(f"72900000{number:05d}",
                              {"ramilevy": f"חלב שוקולד {number}" if number % 2 else f"שוקולד חלב {number}"})
                        for number in range(n)))


# tokens and size words

IES_CASES = [                                      # a word in "ies" is a token in its "y" form too, after the others
    ("frozen strawberries", ["frozen", "strawberries", "strawberry"]),
    ("pies", ["pies"]), ("3ies", ["3ies"]), ("עוגיות", ["עוגיות"]),
    ("blueberries-cherries", ["blueberries-cherries", "blueberries", "cherries", "blueberry", "cherry"]),
    ("berry and berries", ["berry", "and", "berries"]),
    ("ab3ies", ["ab3ies"]), ("\u05ea\u05d5\u05eaies", ["\u05ea\u05d5\u05eaies"]),      # letters a to z alone before it
]


def test_a_word_in_ies_is_a_token_in_its_y_form_too():
    for name, expected in IES_CASES:
        assert tokens(name) == expected, name


def test_tokens():
    assert tokens("דאו.דריי") == ["דאו.דריי", "דאו", "דריי"]
    assert tokens("3% שומן") == ["3%", "3", "שומן"]
    assert tokens("חלב") == ["חלב"]
    assert tokens("a-b c") == ["a-b", "a", "b", "c"]
    assert tokens("פִיתה") == ["פִיתה", "פ", "יתה"]               # a Hebrew point (Mn) splits the word
    assert tokens("\U0001d400lpha.b") == ["\U0001d400lpha.b", "\U0001d400lpha", "b"]   # one code point outside the basic plane
    assert tokens("a.b a b.a") == ["a.b", "a", "b", "b.a"]                     # each once, in order of first sight
    assert tokens("%") == ["%"]                                                # a word with no letter or digit is a token
    assert tokens("") == []


@pytest.mark.parametrize("size, expected", [
    ((Decimal("80"), "gml"), ["80g", "80ml"]),
    ((Decimal("999"), "gml"), ["999g", "999ml"]),
    ((Decimal("1500"), "gml"), ["1500g", "1500ml", "1.5kg", "1.5l"]),
    ((Decimal("1000"), "gml"), ["1000g", "1000ml", "1kg", "1l"]),
    ((Decimal("6"), "unit"), []),
    (None, []),
])
def test_size_words(size, expected):
    assert size_words(size) == expected


# the word entry

def test_entry():
    names = {"carrefour-city": "קוטג' 5% 250 גר", "ramilevy": "קוטג תנובה 5%"}
    item = _item("7290000000017", names, (Decimal("250"), "gml"))
    extra = Extra("Tnuva cottage cheese 5%", ("Tnuva cottage cheese 5%", "גבינת קוטג"))
    assert entry(item, extra) == ["7290000000017", "קוטג' 5% 250 גר", "Tnuva cottage cheese 5%", 4, "קוטג 5% 250 גר",
                                  "קוטג תנובה 5%", "250g", "250ml", "tnuva cottage cheese 5%", "גבינת קוטג"]
    assert entry(item, None) == ["7290000000017", "קוטג' 5% 250 גר", "", 4, "קוטג 5% 250 גר", "קוטג תנובה 5%",
                                 "250g", "250ml"]


def test_entry_files_each_name_once():
    item = _item("7290000000024", {"ramilevy": "250g", "osherad": "חלב", "yochananof": "חלב"}, (Decimal("250"), "gml"))
    held = Extra("", ("Milk", "חלב", "MILK", "'", "חלב טרי"))     # held: the English is searched, not shown
    assert entry(item, held) == ["7290000000024", "250g", "", 3, "250g", "חלב", "250ml", "milk", "חלב טרי"]


def test_as_word_entry():
    assert as_word_entry(["7290000000017", "קוטג' 5%", "קוטג 5%", "קוטג תנובה"]) == [
        "7290000000017", "קוטג' 5%", "", 2, "קוטג 5%", "קוטג תנובה"]


# node keys

def test_node_key():
    assert FOLDER == "search/w" and MANIFEST == "search/w/manifest.json"
    assert node_key("ab") == "search/w/0061-0062.json"
    assert node_key("ab", 0) == "search/w/0061-0062.0.json"
    assert node_key("חלב", 12) == "search/w/05d7-05dc-05d1.12.json"
    assert node_key("\U0001d400l") == "search/w/1d400-006c.json"


def test_spell_key():
    """A letter's list is filed under its code point in four hex digits or more, in a folder of its own: no node's file
    has a "/" after search/w/."""
    assert SPELL_FOLDER == "search/w/spell" and SPELL_FROM == 4 and json.loads(EMPTY_SPELLINGS) == {}
    assert spell_key("k") == "search/w/spell/006b.json"
    assert spell_key("ק") == "search/w/spell/05e7.json"
    assert spell_key("\U0001d400") == "search/w/spell/1d400.json"


def test_the_manifest_constants():
    assert MANIFEST_MAX == PIECE_MAX
    assert json.loads(EMPTY_MANIFEST) == {"v": VERSION, "nodes": {}} and _encode(json.loads(EMPTY_MANIFEST)) == EMPTY_MANIFEST
    assert list(files({})) == [(MANIFEST, EMPTY_MANIFEST)]                    # no product, no node


# the words by first letter (q69)

LISTED_CASES = [("קטשופ", "קטשופ"), ("omega3", "omega"), ("abcd5efgh", "abcd"), ("coca-cola", "coca"), ("b12", None),
                ("abc", None), ("500גרמ", None), ("3d", None), ("דאו.דריי", None)]      # a token, the word it is listed as


@pytest.mark.parametrize("token, word", LISTED_CASES)
def test_what_a_token_is_listed_as(token, word):
    """A token's letters up to the first character that is none, when they are four or more; else nothing."""
    assert _listed(token) == word


def test_the_words_by_first_letter():
    """Each word of four letters or more of a product's names, a chain's or the model's, under its first letter with
    the count of products that hold it: a product counted once, however many of its names hold the word. The lists come
    in the letters' order, their words in order, after every node file and before the manifest."""
    covered = _catalogue(
        _item("7290000000001", {"ramilevy": "קטשופ היינץ 570 גרם", "osherad": "קטשופ היינץ"}),
        _item("7290000000002", {"ramilevy": "קטשופ אסם"}),
        _item("7290000000003", {"ramilevy": "Omega3 capsules b12"}),
        _item("7290000000004", {"ramilevy": "Strawberries"}))
    built = list(files(covered, {"7290000000001": Extra("Heinz ketchup", ("Heinz ketchup", "קטשופ"))}))
    expected = {"search/w/spell/0063.json": {"capsules": 1}, "search/w/spell/0068.json": {"heinz": 1},
                "search/w/spell/006b.json": {"ketchup": 1}, "search/w/spell/006f.json": {"omega": 1},
                "search/w/spell/0073.json": {"strawberries": 1, "strawberry": 1},
                "search/w/spell/05d4.json": {"היינצ": 1}, "search/w/spell/05e7.json": {"קטשופ": 2}}
    first = len(built) - 1 - len(expected)
    lists = built[first:-1]
    assert [key for key, _ in lists] == list(expected) and built[-1][0] == MANIFEST
    assert not [key for key, _ in built[:first] if key.startswith(SPELL_FOLDER)] and first > 0
    assert {key: json.loads(body) for key, body in lists} == expected
    assert [body for _, body in lists] == [_encode(words) for words in expected.values()]      # the words in order too
    assert lists[0][1] == b'{"capsules":1}'
    assert list(files({})) == [(MANIFEST, EMPTY_MANIFEST)]                    # no product, no list


# the files

@pytest.fixture(scope="module")
def world():
    """The 400-product registry with its model names, its word entries, today's entries and the index at both limits."""
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    entries = sorted((entry(item, extra.get(code)) for code, item in covered.items()), key=lambda item: (item[4], item[0]))
    built = {limit: list(files(covered, extra, limit)) for limit in (600, 2000)}
    return covered, extra, entries, built


@pytest.mark.parametrize("limit", [600, 2000])
def test_files_are_pure_and_within_the_limit(world, limit):
    covered, extra, entries, built = world
    assert built[limit] == list(files(dict(reversed(covered.items())), dict(reversed(extra.items())), limit))
    *made, (last, body) = built[limit]
    assert last == MANIFEST
    nodes = [(key, data) for key, data in made if not key.startswith(f"{SPELL_FOLDER}/")]
    lists = made[len(nodes):]                              # the words by first letter, after every node file
    assert lists and all(key.startswith(f"{SPELL_FOLDER}/") for key, _ in lists)
    for _, data in lists:
        assert list(json.loads(data)) == sorted(json.loads(data)) and _encode(json.loads(data)) == data
    manifest = json.loads(body)
    assert list(manifest) == ["v", "nodes"] and manifest["v"] == VERSION
    keys = [key for key, _ in nodes]
    assert len(keys) == len(set(keys))
    implied = {node_key(prefix) if parts == 0 else node_key(prefix, part)
               for prefix, (_, parts, _) in manifest["nodes"].items() for part in range(max(parts, 1))}
    assert set(keys) == implied
    for _, data in nodes:
        assert len(data) <= limit and _encode(json.loads(data)) == data
    # Every two-character start of a token is a node, and a big node has a child for each next character.
    starts, wholes = defaultdict(set), defaultdict(set)
    for item in entries:
        for token in {token for name in item[4:] for token in tokens(name)}:
            wholes[token].add(item[0])
            for end in range(2, len(token) + 1):
                starts[token[:end]].add(item[0])
    expected = {prefix for prefix in starts if len(prefix) == 2}
    for prefix, (_, parts, _) in manifest["nodes"].items():
        if parts:
            expected |= {start for start in starts if len(start) == len(prefix) + 1 and start.startswith(prefix)}
    assert set(manifest["nodes"]) == expected
    # Each node's count and whole, and what its files hold.
    held = dict(nodes)
    kinds = Counter()
    for prefix, (count, parts, whole) in manifest["nodes"].items():
        members = [item for item in entries if item[0] in starts[prefix]]
        assert count == len(members) and whole == int(bool(wholes[prefix]))
        if parts == 0:
            assert json.loads(held[node_key(prefix)]) == members
            kinds["leaf"] += 1
            continue
        assert len(_encode(members)) > limit
        ranked = sorted(members, key=lambda item: order_key(prefix, item))
        stored = [item for part in range(parts) for item in json.loads(held[node_key(prefix, part)])]
        assert stored == (ranked if whole else ranked[:TOP])
        kinds["whole" if whole else "start over 50" if count > TOP else "start"] += 1
    assert set(kinds) == {"leaf", "whole", "start", "start over 50"}


def test_a_whole_token_keeps_every_product_and_a_start_its_first_50():
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    nodes = json.loads(built[MANIFEST])["nodes"]
    entries = [entry(item, None) for item in covered.values()]

    def stored(prefix):
        return [item for part in range(nodes[prefix][1]) for item in json.loads(built[node_key(prefix, part)])]

    assert nodes["חלב"][0] == 120 and nodes["חלב"][1] > 1 and nodes["חלב"][2] == 1
    assert stored("חלב") == sorted(entries, key=lambda item: order_key("חלב", item))
    ranked = sorted(entries, key=lambda item: order_key("שוק", item))
    assert nodes["שוק"][0] == 120 and nodes["שוק"][2] == 0
    assert stored("שוק") == ranked[:TOP]
    assert ranked[:TOP] != sorted(entries, key=lambda item: (item[4], item[0]))[:TOP]    # ranked, not in name order

    # One word on a whole token: its parts in order until 50 are found.
    one = lookup(built.get, "חלב", [])
    needed, total = 0, 0
    while total < SHOWN:
        total += len(json.loads(built[node_key("חלב", needed)]))
        needed += 1
    assert needed < nodes["חלב"][1]
    assert one == Found(stored("חלב")[:SHOWN], False, [MANIFEST, *(node_key("חלב", part) for part in range(needed))])
    # One word on a part-typed start: its first 50 are the 50 shown, not flagged.
    assert lookup(built.get, "שוק", []) == Found(ranked[:SHOWN], False,
                                                 [MANIFEST, *(node_key("שוק", part) for part in range(nodes["שוק"][1]))])
    # Several words, one a whole token: the whole token's every part, re-ranked by the search, not flagged.
    both = lookup(built.get, "חלב שוק", [])
    assert not both.flagged and _codes(both) == brute(entries, "חלב שוק", [])
    assert both.read == [MANIFEST, *(node_key("חלב", part) for part in range(nodes["חלב"][1]))]
    # Several words, each a part-typed start of more than 50 products: the first 50 re-ranked, flagged.
    starts = lookup(built.get, "שוקו שוק", [])
    assert starts.flagged and all(matches(item, "שוקו שוק") for item in starts.shown)
    assert starts.shown == sorted(stored("שוק"), key=lambda item: order_key("שוקו שוק", item))


# pick

NODES = {
    "ab": [10, 2, 0],       # a big start
    "abc": [3, 0, 0],       # a leaf under it
    "abd": [8, 3, 1],       # a big whole token under it
    "abde": [2, 0, 1],
    "cd": [5, 0, 1],        # a leaf
    "ef": [90, 4, 1],       # a big whole token
    "gh": [70, 3, 0],       # a big start with fewer products
    "pq": [3, 0, 0],
    "pr": [3, 0, 0],
    "xy": [100, 0, 0],      # a leaf with many products
    "xz": [3, 0, 0],
}


@pytest.mark.parametrize("words, expected", [
    (["abc"], Node("leaf", "abc", 3, 0)),
    (["abcz"], Node("leaf", "abc", 3, 0)),          # a leaf ends the walk
    (["ab"], Node("start", "ab", 10, 2)),           # a big node ends it where the word ends
    (["abd"], Node("whole", "abd", 8, 3)),
    (["abde"], Node("leaf", "abde", 2, 0)),
    (["ax"], None),                                 # a start missing from the manifest: no token starts with the word
    (["abx"], None),
    (["cd", "ax"], None),
    (["cd", "abc"], Node("leaf", "abc", 3, 0)),     # the leaf with the fewest products
    (["abc", "cd"], Node("leaf", "abc", 3, 0)),
    (["xy", "abd"], Node("leaf", "xy", 100, 0)),    # a leaf before a whole token
    (["ef", "gh"], Node("whole", "ef", 90, 4)),     # a whole token before a part-typed start
    (["ef", "abd"], Node("whole", "abd", 8, 3)),
    (["gh", "ab"], Node("start", "ab", 10, 2)),
    (["abc", "xz"], Node("leaf", "xz", 3, 0)),      # a tie: the shorter prefix
    (["pr", "pq"], Node("leaf", "pq", 3, 0)),       # then code-point order
    (["a", "abc"], Node("leaf", "abc", 3, 0)),      # a one-character word walks nothing
    (["a", "b"], None),
])
def test_pick(words, expected):
    assert pick({"v": VERSION, "nodes": NODES}, words) == expected


# the steps

def _word(code, names, published):
    return [code, names[0], "", published, *names]


# The crafted entries and their steps for STEP_QUERY; the script's twin is held to the same (tests/test_search_js.py).
STEP_QUERY = "Milk 3"
STEP_CASES = [
    (_word("7290000000101", ["milk 3"], 1), (1, 0, 0)),
    (_word("7290000000102", ["fresh cream", "milk 3"], 1), (1, 0, 1)),
    (_word("7290000000201", ["milk 3% fat"], 1), (3, 0, 0)),
    (_word("7290000000301", ["fresh milk", "milk 3 pack"], 2), (2, 0, 0)),
    (_word("7290000000302", ["fresh milk", "milk 3 pack"], 1), (2, 0, 1)),
    (_word("7290000000401", ["fresh milk 3%"], 1), (5, 0, 0)),
    (_word("7290000000402", ["cream", "fresh milk 3%"], 1), (5, 0, 1)),
    (_word("7290000000501", ["fresh milky 30"], 1), (6, 0, 0)),
    (_word("7290000000502", ["cream", "fresh milky 30"], 1), (6, 0, 1)),
    (_word("7290000000601", ["fresh milk", "pack of 3"], 2), (7, 0, 0)),     # whole tokens, but in two names
    (_word("7290000000602", ["fresh milk", "pack of 3"], 1), (7, 0, 1)),     # one word in the model's name only
    (_word("7290000000701", ["semimilk 3"], 1), (8, 0, 0)),
    (_word("7290000000702", ["cream", "semimilk 3"], 1), (8, 0, 1)),
    (_word("7290000000703", ["cream"], 1), (8, 0, 1)),
]
STEP_TIES = [_word("7290000000404", ["b fresh milk 3%"], 1), _word("7290000000403", ["a fresh milk 3%"], 1),
             _word("7290000000405", ["a fresh milk 3%"], 1)]


def test_steps():
    query, cases, ties = STEP_QUERY, STEP_CASES, STEP_TIES
    for item, expected in cases:
        assert step(query, item) == expected, item
    assert order_key(query, ties[0]) == (5, 0, 0, "b fresh milk 3%", "7290000000404")
    [pack] = [item for item, _ in cases if item[0] == "7290000000301"]
    assert order_key(query, pack, typed="MILK 3") == (2, 0, 0, "fresh milk", "7290000000301")   # typed is normalised
    everything = [item for item, _ in cases] + ties
    expected = ["7290000000101", "7290000000102", "7290000000301", "7290000000302", "7290000000201",
                "7290000000403", "7290000000405", "7290000000404", "7290000000401", "7290000000402",
                "7290000000501", "7290000000502", "7290000000601", "7290000000602",
                "7290000000701", "7290000000702", "7290000000703"]
    assert [item[0] for item in sorted(reversed(everything), key=lambda item: order_key(query, item))] == expected


# an English search: the thing itself first (q100). The script is held to these cases too (tests/test_search_js.py).

JOINING = ("in", "with", "for", "of", "from", "on", "by", "without", "no")
PACKS = ("g", "gr", "kg", "ml", "l", "liter", "liters", "litre", "litres", "cm", "mm", "m", "meter", "meters", "metre",
         "metres", "pack", "packs", "multipack", "units", "unit", "pieces", "pcs", "x", "no.")
ES = ("s", "x", "z", "ch", "sh", "o")              # a word that ends so takes "es" for its plural
PHRASE_CASES = [                                   # a name, its main phrase
    ("mascarpone ice cream with cookies and milk chocolate", "mascarpone ice cream"),
    ("cheese and spinach bourekas", "cheese and spinach bourekas"), ("mac & cheese 500 g", "mac & cheese"),
    ("turkish coffee, pack of 3", "turkish coffee"), ("milk 3%, fresh", "milk"),
    ("cookies,cream bar", "cookies,cream bar"),
    ("salami (sliced) 200g", "salami"), ("cola(can)", "cola(can)"), ("roshen butter 82.5%", "roshen butter"),
    ("beer 6x330ml", "beer"), ("cola 6 pack 1.5 l", "cola"), ("pack organizer", "pack organizer"),
    ("socks xl", "socks"), ("gum 3d-mix", "gum 3d-mix"), ("tnuva milk 1% carton", "tnuva milk 1% carton"),
    ("milk \u0663", "milk \u0663"), ("no frost freezer", "no frost freezer"), ("1.5kg", ""), ("6 pack", ""),
    ("of tov chicken hot dogs", "of tov chicken hot dogs"), ("milk , fresh", "milk"), ("tea with, lemon", "tea with"),
    ("osem spaghetti no. 8", "osem spaghetti"), ("no. 5 perfume", "no. 5 perfume"),
    ("coconut cream 17-19%", "coconut cream"), ("bolt 1/2", "bolt"), ("wipes 5*100", "wipes"), ("cola 1,5", "cola"),
    *[(f"iced tea {word} lemon", "iced tea") for word in JOINING],
    *[(f"iced tea 2 {word}", "iced tea") for word in PACKS],
]
ENGLISH_CASES = [                                  # a search, a product's names, how many are published, its step
    ("peanut butter", ["peanut butter"], 1, (1, 0, 0)), ("peanut butter", ["peanut butter 340g"], 1, (2, 0, 0)),
    ("peanut butter", ["crunchy peanut butter"], 1, (2, 1, 0)), ("peanut butter", ["peanut butter bars"], 1, (3, 0, 0)),
    ("ice cream", ["גלידה", "vanilla ice cream"], 1, (2, 1, 1)),
    ("ice cream", ["vanilla ice cream", "mango ice cream"], 1, (2, 1, 0)),
    ("ice cream", ["rich vanilla ice cream", "mango ice cream"], 1, (2, 1, 1)),
    ("ice tub", ["ice cream tub"], 1, (5, 0, 0)), ("ice crea", ["vanilla ice cream"], 1, (6, 0, 0)),
    ("cream", ["vanilla ice-cream"], 1, (5, 0, 0)), ("milk 3%", ["fresh milk 3%"], 1, (2, 1, 0)),
    ("pack", ["beer 6 pack"], 1, (5, 0, 0)), ("with", ["tea with milk"], 1, (5, 0, 0)),
    ("7", ["fresh 7"], 1, (5, 0, 0)),
    ("coca cola", ["קוקה coca cola"], 1, (2, 1, 0)), ("חלב", ["משקה חלב"], 1, (5, 0, 0)),
    ("חלב milk", ["משקה חלב milk"], 1, (5, 0, 0)),
    ("50+", ["sunscreen spf 50+"], 1, (5, 0, 0)), ("hot dogs", ["of tov chicken hot dogs"], 1, (2, 3, 0)),
    ("milk 3%", ["fresh milk 1l 3%"], 1, (2, 1, 0)), ("milk 1", ["ramat hagolan fresh milk 1%"], 1, (5, 0, 0)),
    ("milk 3%", ["חלב 3%", "fresh milk"], 1, (7, 0, 1)), ("gloves m", ["medium nitrile gloves 80 pack"], 1, (6, 0, 0)),
    ("eggs m", ["medium eggs m, 12 pack"], 1, (2, 1, 0)), ("beer 6 pack", ["goldstar beer 6 pack"], 1, (2, 1, 0)),
    ("6 pack", ["beer 6 pack"], 1, (5, 0, 0)), ("7 up", ["diet 7 up"], 1, (2, 1, 0)),
    ("lemon", ["lemons"], 1, (2, 0, 0)), ("lemon", ["organic lemons"], 1, (2, 1, 0)),
    ("cherry tomato", ["cherry tomatoes"], 1, (2, 0, 0)), ("egg 12", ["large eggs 12 pack"], 1, (2, 1, 0)),
    ("lemon", ["pink lemonade"], 1, (6, 0, 0)), ("egg noodle", ["fresh eggs noodles"], 1, (6, 0, 0)),
    ("spaghetti no. 8", ["osem spaghetti no. 8"], 1, (2, 1, 0)),
    ("spaghetti no. 8", ["osem spaghetti no. 5"], 1, (8, 0, 1)),
    ("strawberry", ["strawberries"], 1, (2, 0, 0)), ("cherry", ["frozen pitted cherries"], 1, (2, 2, 0)),
    ("frozen cherry", ["frozen cherries"], 1, (2, 0, 0)), ("frozen cherry", ["frozen sour cherries"], 1, (5, 0, 0)),
    ("strawberry jam", ["strawberries jam"], 1, (5, 0, 0)),
    ("cook", ["butter cookies"], 1, (6, 0, 0)),    # "ies" is the plural of a word in "y" alone,
    ("ty", ["typhoon ties"], 1, (3, 0, 0)),        # and of none so short
    ("tub", ["glue tubes"], 1, (6, 0, 0)), ("noodl", ["rice noodles"], 1, (6, 0, 0)),
    ("glass", ["wine glasses"], 1, (2, 1, 0)), ("box", ["lunch boxes"], 1, (2, 1, 0)),
    ("waltz", ["two waltzes"], 1, (2, 1, 0)), ("peach", ["dried peaches"], 1, (2, 1, 0)),
    ("dish", ["glass dishes"], 1, (2, 1, 0)),
    ("lemons", ["lemons and lemon"], 1, (3, 0, 0)),      # a plural typed takes no singular
]


def test_the_main_phrase():
    assert PHRASE == {"joining": list(JOINING), "pack": list(PACKS), "es": list(ES)}
    for name, phrase in PHRASE_CASES:
        assert " ".join(main_phrase(name)) == phrase, name


def test_the_thing_itself_first():
    for query, names, published, expected in ENGLISH_CASES:
        assert step(query, _word("7290000000999", names, published)) == expected, (query, names)


def _step_off(monkeypatch):
    """The order with no search taken for an English one: the English step off."""
    monkeypatch.setattr("shopper.wordindex.in_english", lambda query: False)


@pytest.mark.parametrize("n, same", [(20, True), (25, True), (26, False), (60, False)])
def test_the_order_changes_what_is_shown_only_past_50(monkeypatch, n, same):
    """`n` milk biscuits and `n` fresh milks, each named in English by the model alone: "milk" opens with the fresh
    milks, and shows the products it showed without the step but where more than 50 could fill the list."""
    biscuits = {f"72900010{k:05d}": Extra(f"Milk biscuit {k}", (f"Milk biscuit {k}",)) for k in range(n)}
    fresh = {f"72900020{k:05d}": Extra(f"Fresh milk {k}", (f"Fresh milk {k}",)) for k in range(n)}
    covered = _catalogue(*(_item(code, {"ramilevy": f"ביסקוויט {code[-2:]}"}) for code in biscuits),
                         *(_item(code, {"ramilevy": f"חלב טרי {code[-2:]}"}) for code in fresh))

    def shown():
        built = dict(files(covered, {**biscuits, **fresh}, 2000))
        assert json.loads(built[MANIFEST])["nodes"]["milk"][1] > 1        # a big word, in parts
        return _codes(lookup(built.get, "milk", []))

    now = shown()
    _step_off(monkeypatch)
    before = shown()
    first = min(n, SHOWN)
    assert len(now) == len(before) == min(2 * n, SHOWN)
    assert set(now[:first]) <= set(fresh) and set(before[:first]) <= set(biscuits)
    assert (set(now) == set(before)) == same


def cucumbers():
    """60 products the model calls "Cucumbers salad <k>" and five "Green cucumbers <k>", their files cut at 2,000 bytes.
    No name holds the word "cucumber" itself, so its node is a start, with its first 50 alone stored. The index, and
    the five's barcodes."""
    salads = {f"72900010{k:05d}": Extra("", (f"Cucumbers salad {k}",)) for k in range(60)}
    green = {f"72900020{k:05d}": Extra("", (f"Green cucumbers {k}",)) for k in range(5)}
    covered = _catalogue(*(_item(code, {"ramilevy": f"סלט {code[-2:]}"}) for code in salads),
                         *(_item(code, {"ramilevy": f"מלפפון {code[-2:]}"}) for code in green))
    return dict(files(covered, {**salads, **green}, 2000)), list(green)


def test_a_start_s_stored_50_puts_the_thing_itself_first():
    """As a whole word's files do: a word typed that every name has in the plural alone."""
    built, green = cucumbers()
    count, parts, whole = json.loads(built[MANIFEST])["nodes"]["cucumber"]
    assert (count, whole) == (65, 0) and parts > 1
    codes = _codes(lookup(built.get, "cucumber", []))
    assert len(codes) == SHOWN and codes[:5] == green


def test_only_a_whole_english_word_s_parts_and_full_lists_move(world, monkeypatch):
    """Against the same index and searches with the step off: no node's products or mark, no file but those of a whole
    English word cut in parts, and no product shown but in a list of 50."""
    covered, extra, entries, built = world
    todays = pieces(covered)
    calls = [(query, today_lookup(todays.get, query)) for query in _searches(covered, extra, entries)
             if not HEBREW.search(query)]
    now = dict(built[600])
    shown = [_codes(lookup(now.get, query, today)) for query, today in calls]
    english = {prefix for prefix in json.loads(now[MANIFEST])["nodes"] if in_english(prefix)}
    _step_off(monkeypatch)
    old = dict(files(covered, extra, 600))
    nodes, old_nodes = (json.loads(read[MANIFEST])["nodes"] for read in (now, old))
    assert {prefix: (count, whole) for prefix, (count, _, whole) in nodes.items()} == {
        prefix: (count, whole) for prefix, (count, _, whole) in old_nodes.items()}

    def bodies(read, prefix, parts):
        return [read[node_key(prefix, part)] for part in (range(parts) if parts else [None])]

    moved = {prefix for prefix in nodes
             if bodies(now, prefix, nodes[prefix][1]) != bodies(old, prefix, old_nodes[prefix][1])}
    assert "milk" in moved
    assert all(prefix in english and nodes[prefix][1] and nodes[prefix][2] for prefix in moved), moved
    seen = Counter()
    for (query, today), codes in zip(calls, shown):
        before = _codes(lookup(old.get, query, today))
        if set(codes) != set(before):
            assert len(codes) == len(before) == SHOWN, query
            seen["other products"] += 1
        else:
            seen["the same list" if codes == before else "another order"] += 1
    assert set(seen) == {"the same list", "another order", "other products"}, seen


# lookup

def test_every_shown_entry_is_in_the_word_layout():
    a = _item("7290000000031", {"ramilevy": "חלב תנובה"})
    b = _item("7290000000048", {"ramilevy": "משקה חלב"})
    d = _item("7290000000055", {"ramilevy": "חחלב"})          # holds the search inside a word, never at a token's start
    covered = _catalogue(a, b, d)
    extra = {code: Extra(f"English {number}", (f"English {number}",)) for number, code in enumerate(covered)}
    today_entries = _today_entries(covered)
    today = [today_entries[a.code], today_entries[d.code]]
    found = lookup(dict(files(covered, extra)).get, "חלב", today)
    assert _codes(found) == [a.code, b.code, d.code] and not found.flagged
    shown = {item[0]: item for item in found.shown}
    assert shown[d.code] == as_word_entry(today_entries[d.code]) and shown[d.code][2] == ""   # shown from today's entry
    assert shown[a.code] == entry(a, extra[a.code])           # in today, and held by the word file read: its word entry
    assert shown[b.code] == entry(b, extra[b.code])
    for item in found.shown:
        assert type(item[3]) is int and 1 <= item[3] <= len(item) - 4 and all(type(name) is str for name in item[4:])


JAM, FRUIT = "7290000000130", "7290000000147"
BERRY_SEARCHES = {"strawberry": [FRUIT, JAM], "strawberr": [JAM, FRUIT]}      # half typed, no plural: by title


def berries():
    """Two products only the model names in English, the jam first by title: the catalogue and the index."""
    covered = _catalogue(_item(JAM, {"ramilevy": "ריבת תות"}), _item(FRUIT, {"ramilevy": "תותים קפואים"}))
    return covered, dict(files(covered, {JAM: Extra("Strawberry jam", ("Strawberry jam",)),
                                         FRUIT: Extra("Strawberries 500 g", ("Strawberries 500 g",))}))


def test_a_word_in_y_finds_the_plural_in_ies():
    _, built = berries()
    for query, expected in BERRY_SEARCHES.items():
        assert _codes(lookup(built.get, query, [])) == expected, query


def test_another_manifest_version_reads_no_word_file():
    a, b = _item("7290000000031", {"ramilevy": "חלב תנובה"}), _item("7290000000048", {"ramilevy": "משקה חלב"})
    covered = _catalogue(a, b)
    built = dict(files(covered))
    today = [_today_entries(covered)[a.code]]
    assert _codes(lookup(built.get, "חלב", today)) == [a.code, b.code]            # version 1 adds the word match
    other = _encode({**json.loads(built[MANIFEST]), "v": 2})
    assert lookup({**built, MANIFEST: other}.get, "חלב", today) == Found(_ranked("חלב", today), False, [MANIFEST])


def test_a_missing_part_shows_todays_list():
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    nodes = json.loads(built[MANIFEST])["nodes"]
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    assert lookup(built.get, "שוקו שוק", today).flagged
    for query, prefix in (("חלב", "חלב"), ("חלב שוק", "חלב"), ("שוקו שוק", "שוק")):
        assert nodes[prefix][1] > 1
        for broken in (None, b"[1", b"\xff", b'{"a": 1}'):
            found = lookup({**built, node_key(prefix, 1): broken}.get, query, today)
            assert found == Found(_ranked(query, today), False, [MANIFEST, node_key(prefix, 0), node_key(prefix, 1)])
    # A leaf missing: "17" starts one product's tokens only.
    assert nodes["17"] == [1, 0, 1]
    assert _codes(lookup(built.get, "חלב 17", today)) == ["7290000000017", "7290000000001", "7290000000000"]
    found = lookup({**built, node_key("17"): None}.get, "חלב 17", today)
    assert found == Found(_ranked("חלב 17", today), False, [MANIFEST, node_key("17")])
    # The manifest missing, unreadable, not an object, or naming no node.
    for broken in (None, b"{", b"\xff", b"[1]", EMPTY_MANIFEST):
        found = lookup({**built, MANIFEST: broken}.get, "חלב", today)
        assert found == Found(_ranked("חלב", today), False, [MANIFEST])


def wrong_shapes(built):
    """Well-formed JSON of another shape in `_milk_and_chocolate(120)`'s index cut at 2,000 bytes (the Phase 1 review):
    (what, query, key, the JSON put at the key). Each reads as missing, so the search shows today's list ranked, never an
    error, in Python and in the script alike (tests/test_search_js.py). "חלב" walks "חל" first; "חלב 17" reads the
    leaf "17", which holds 7290000000017 alone; "10" is the leaf "10" and, in the script, an index of a list."""
    manifest = json.loads(built[MANIFEST])
    nodes = manifest["nodes"]
    [item] = json.loads(built[node_key("17")])

    def node(value):
        return {**manifest, "nodes": {**nodes, "חל": value}}

    leaf = node_key("17")
    return [
        ("version 1 without nodes", "חלב", MANIFEST, {"v": 1}),
        ("nodes null", "חלב", MANIFEST, {"v": 1, "nodes": None}),
        ("nodes a list", "10", MANIFEST, {"v": 1, "nodes": [nodes["10"]] * 11}),
        ("nodes a string", "חלב", MANIFEST, {"v": 1, "nodes": "חלב"}),
        ("version true", "חלב", MANIFEST, {**manifest, "v": True}),             # True == 1 in Python
        ("a node null", "חלב", MANIFEST, node(None)),
        ("a node of two numbers", "חלב", MANIFEST, node([120, 2])),
        ("a node of four numbers", "חלב", MANIFEST, node([120, 2, 0, 0])),
        ("a node's count null", "חלב", MANIFEST, node([None, 0, 1])),
        ("a node's count true", "חלב", MANIFEST, node([True, 0, 1])),
        ("a node's parts a string", "חלב", MANIFEST, node([120, "2", 0])),
        ("a node a string", "חלב", MANIFEST, node("abc")),
        ("a node of more parts than products", "חלב", MANIFEST, node([1, 2, 0])),
        ("a node of parts below zero", "חלב", MANIFEST, node([1, -1, 0])),
        ("a node of parts past an array's length", "חלב", MANIFEST, node([1, 4294967296, 0])),
        ("a null in a part", "חלב 17", leaf, [item, None]),
        ("an entry of four", "חלב 17", leaf, [item, ["7290000000000", "x", "", 1]]),   # a product today's list holds
        ("an entry's p a string", "חלב 17", leaf, [[*item[:3], "1", *item[4:]]]),
        ("an entry's p true", "חלב 17", leaf, [[*item[:3], True, *item[4:]]]),
        ("an entry's p 1.5", "חלב 17", leaf, [[*item[:3], 1.5, *item[4:]]]),
        ("an entry's name a number", "חלב 17", leaf, [[*item[:4], 17]]),
        ("an entry's barcode a number", "חלב 17", leaf, [[17, *item[1:]]]),
        ("an entry's English null", "חלב 17", leaf, [[*item[:2], None, *item[3:]]]),
    ]


def test_a_manifest_or_word_file_of_another_shape_reads_as_missing():
    """Each of `wrong_shapes`: today's list ranked, not flagged, the keys read up to the odd file; never an error."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    for query in ("חלב", "חלב 17", "10"):                    # read whole, each search adds products
        assert len(lookup(built.get, query, today).shown) > len(today), query
    cases = wrong_shapes(built)
    assert len(cases) == 23
    for what, query, key, value in cases:
        found = lookup({**built, key: _encode(value)}.get, query, today)
        read = [MANIFEST] if key == MANIFEST else [MANIFEST, key]
        assert found == Found(_ranked(query, today), False, read), what


@pytest.mark.parametrize("value", [[1, 2, 0], [1, -1, 0], [1, 4294967296, 0]])
def test_a_node_with_more_parts_than_products_reads_as_missing(value):
    """The search that ends on the bad node, where its parts would be read: today's list ranked, not flagged, the
    manifest the one key read. As many parts as products is still a node."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    manifest = json.loads(built[MANIFEST])
    broken = {**built, MANIFEST: _encode({**manifest, "nodes": {**manifest["nodes"], "חל": value}})}
    assert lookup(broken.get, "חל", today) == Found(_ranked("חל", today), False, [MANIFEST])
    assert pick({"nodes": {"חל": [2, 2, 1]}}, ["חל"]) == Node("whole", "חל", 2, 2)


def pointed(built):
    """`built` with the manifest's version and every node's numbers, and the leaf "17"'s p, written with a point (1.0):
    JSON's one kind of number, which the script reads as the whole number."""
    manifest = json.loads(built[MANIFEST])
    nodes = {prefix: [float(number) for number in node] for prefix, node in manifest["nodes"].items()}
    leaf = [[*item[:3], float(item[3]), *item[4:]] for item in json.loads(built[node_key("17")])]
    return {**built, MANIFEST: _encode({"v": 1.0, "nodes": nodes}), node_key("17"): _encode(leaf)}


def test_whole_numbers_written_with_a_point_read_as_the_script_reads_them():
    """`JSON.parse` has one kind of number, so 1.0 is the script's 1: Python reads the word index's JSON alike, a whole
    number written with a point a whole number, and a search reads the same."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today = [_today_entries(covered)["7290000000000"]]
    written = pointed(built)
    assert b'"v":1.0' in written[MANIFEST] and b'"17":[1.0,0.0,1.0]' in written[MANIFEST]
    assert b'"",1.0,"' in written[node_key("17")]
    for query in ("חלב", "חלב 17", "10"):
        assert lookup(written.get, query, today) == lookup(built.get, query, today), query


def test_nan_and_infinity_read_as_a_missing_manifest():
    """NaN, Infinity and -Infinity are not JSON: Python's json reads them, but the script's JSON.parse (the browser's
    `response.json()`) refuses the whole file with a SyntaxError, so Python refuses it too. A manifest holding one, in
    a field of its own or in a node no search walks, reads as missing: today's list ranked, the manifest the one key
    read. (A word file needs no case: every value in it is held to a string or a whole number, so a constant there
    already reads as missing.)"""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    assert built[MANIFEST].endswith(b"}}") and b'"zz"' not in built[MANIFEST]
    for constant in (b"NaN", b"Infinity", b"-Infinity"):
        for manifest in (built[MANIFEST][:-1] + b',"x":' + constant + b"}",                  # a field of its own
                         built[MANIFEST][:-2] + b',"zz":[' + constant + b",0,1]}}"):         # a node off the walk
            json.loads(manifest)                                     # the premise: Python's json reads it
            for query in ("חלב", "חלב 17", "10"):
                found = lookup({**built, MANIFEST: manifest}.get, query, today)
                assert found == Found(_ranked(query, today), False, [MANIFEST]), (constant, query)


def test_parts_from_two_builds_show_each_product_once():
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today = [_today_entries(covered)["7290000000000"]]
    mixed = {**built, node_key("חלב", 1): built[node_key("חלב", 0)]}     # part 1 as an earlier build left it
    for query in ("חלב", "חלב שוק"):
        codes = _codes(lookup(mixed.get, query, today))
        assert len(codes) == SHOWN and len(set(codes)) == SHOWN and codes.count("7290000000000") == 1


def test_one_character_words_and_a_full_today_read_no_file():
    def read(key):
        raise AssertionError(f"read {key}")

    covered = _milk_and_chocolate(120)
    today_entries = sorted(_today_entries(covered).values(), key=lambda item: (item[2], item[0]))
    for query, today in (("2 מ", today_entries[:3]), ("ח ש", []), ("", []), ("  ", today_entries[:1]),
                         ("חלב", today_entries[:SHOWN]), ("חלב שוק", today_entries[:SHOWN])):
        assert lookup(read, query, today) == Found(_ranked(query, today), False, [])


def full_today():
    """25 products a chain calls "Milk biscuit <n>" and 25 "Mountain milk <n>": their word index, and today's list for
    "milk", which holds all 50, the biscuits first by name."""
    covered = _catalogue(*(_item(f"72900010{n:05d}", {"ramilevy": f"Milk biscuit {n}"}) for n in range(25)),
                         *(_item(f"72900020{n:05d}", {"ramilevy": f"Mountain milk {n}"}) for n in range(25)))
    today = today_lookup(pieces(covered).get, "milk")
    assert len(today) == SHOWN and today[0][1] == "Milk biscuit 0"
    return dict(files(covered)), today


def test_todays_own_list_puts_the_thing_itself_first():
    """Today's list is full, so no word file is read, and it is ranked by the same steps (q100)."""
    built, today = full_today()
    found = lookup(built.get, "milk", today)
    assert found.read == [] and sorted(_codes(found)) == sorted(item[0] for item in today)
    assert [item[1].split(" ")[0] for item in found.shown] == ["Mountain"] * 25 + ["Milk"] * 25


# "&" in a model's Hebrew name (the owner, 15 December 2026, after the tuning passes)

AMPERSAND_QUERIES = ["שולדרס", "הד", "הד&שולדרס", "הד&ש", "שמפו הד"]
AMPERSAND_LIMITS = (PIECE_MAX, 150)        # at 150 bytes "הד" is a big node with a child for "הד&"


def _ampersand(limit):
    """Three products: one whose chain writes "הד&שולדרס" in its published name, one whose model writes it as an
    everyday Hebrew name, and one with neither: their word index cut at `limit` bytes, and today's pieces."""
    chain = _item("7290000000109", {"ramilevy": "שמפו הד&שולדרס"})
    model = _item("7290000000116", {"ramilevy": "שמפו קלאסי"})
    other = _item("7290000000123", {"ramilevy": "שמפו לילדים"})
    covered = _catalogue(chain, model, other)
    extra = {model.code: Extra("", ("Classic shampoo", "הד&שולדרס"))}
    return dict(files(covered, extra, limit)), pieces(covered)


@pytest.mark.parametrize("limit", AMPERSAND_LIMITS)
def test_a_model_s_hebrew_name_with_an_ampersand_is_found_as_a_chain_s_name_is(limit):
    """Normalising keeps "&", and a name's words on either side of it are tokens of their own, in a model's Hebrew
    name as in a chain's published name: every search of those words, or of the word with its "&", finds both
    products, and the one with neither name is never found. A node's file is named by its characters' hex, so an "&"
    in a prefix puts none in a key."""
    assert tokens(normalize("הד&שולדרס")) == ["הד&שולדרס", "הד", "שולדרס"]
    built, todays = _ampersand(limit)
    for query in AMPERSAND_QUERIES:
        found = lookup(built.get, query, today_lookup(todays.get, query))
        assert sorted(_codes(found)) == ["7290000000109", "7290000000116"], query
    nodes = json.loads(built[MANIFEST])["nodes"]
    assert ("הד&" in nodes) == (limit < PIECE_MAX) and not any("&" in key for key in built)


def _searches(covered, extra, entries):
    """Every name typed in full, every title typed one letter at a time from two, every pair of a product's tokens and
    each pair cut to two letters each, and searches of one-character words."""
    by_code = {item[0]: item for item in entries}
    found = {"2 מ", "3 ח", "ח ש", "a c", "qq", "חלב qq"}
    for code, item in covered.items():
        found.update(item.names.values())
        found.update(extra[code].names if code in extra else ())
        found.update(item.title[:end] for end in range(2, len(item.title) + 1))
        words = sorted({token for name in by_code[code][4:] for token in tokens(name)})
        for first, second in combinations(words, 2):
            found.update((f"{first} {second}", f"{first[:2]} {second[:2]}"))
        found.add(" ".join(word[:1] for word in words[:2]))
    return sorted(found)


def test_lookup_is_brute_force(world):
    covered, extra, entries, built = world
    by_code = {item[0]: item for item in entries}
    todays = pieces(covered)              # today's lookup reads today's own pieces of the same registry
    reads = {limit: dict(files_) for limit, files_ in built.items()}
    manifests = {limit: json.loads(read[MANIFEST]) for limit, read in reads.items()}
    seen = Counter()
    for number, query in enumerate(_searches(covered, extra, entries)):
        today = today_lookup(todays.get, query)
        known = {item[0] for item in today}
        wanted = brute(entries, query, today)
        seen["today full" if len(today) == SHOWN else "searched"] += 1
        for limit, read in reads.items():
            found = lookup(read.get, query, today)
            codes = _codes(found)
            assert known <= set(codes), query
            assert len(codes) <= SHOWN and len(set(codes)) == len(codes), query
            added = [code for code in codes if code not in known]
            if found.flagged:
                assert all(matches(by_code[code], query) for code in added), query
                assert pick(manifests[limit], normalize(query).split(" ")).kind == "start", query
                seen["flagged"] += 1
            else:
                assert added == wanted, query
                seen["added" if added else "none added"] += 1
            if found.read:
                node = pick(manifests[limit], normalize(query).split(" "))
                seen[node.kind if node else "no node"] += 1
            if number % 50 == 0:
                assert found.shown == sorted(found.shown, key=lambda item: order_key(query, item)), query
    assert {"today full", "flagged", "added", "none added", "leaf", "whole", "start", "no node"} <= set(seen), seen


def test_a_hebrew_or_mixed_search_keeps_its_order(world):
    """The English order (q100) moves no search that holds a Hebrew letter, and no file of a word that starts with one:
    their lists and files, pinned on the code before it."""
    covered, extra, entries, built = world
    read, todays = dict(built[600]), pieces(covered)
    searches = [query for query in _searches(covered, extra, entries) if HEBREW.search(query)]
    lists = [[query, _codes(lookup(read.get, query, today_lookup(todays.get, query)))] for query in searches]
    hebrew_files = [[key, body.decode()] for key, body in built[600] if key.startswith("search/w/05")]
    assert (len(searches), sum(bool(LATIN.search(query)) for query in searches), len(hebrew_files)) == (5822, 2645, 790)
    assert (_digest(lists), _digest(hebrew_files)) == ("ca0783f35ac1b1d4", "78897d08808169f5")
