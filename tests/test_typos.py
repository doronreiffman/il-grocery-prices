"""A search with one word misspelt (`shopper.looser`, "One letter off"; docs/search-order-and-typos.md, change 2; the
typo plan's Task 2): which spellings are one letter off, what such a search shows, and what stops it from ever leading
to a food its shopper avoids. `ONE_OFF_CASES` are the cases tests/test_typos_js.py gives the script too, and `asked` the
searches. Every product is made up."""
import json
import random
from collections import Counter
from dataclasses import replace
from decimal import Decimal
from functools import cache

from shopper.looser import (BEFORE, WITHOUT, WITHOUT_ELSE, _half_without, _nearly_without, _one_off, _rules, parse,
                            search, takes_near)
from shopper.search import normalize, pieces, today_lookup
from shopper.wordindex import MANIFEST, SHOWN, SPELL_FOLDER, entry, node_key, spell_key
from test_looser import (AVOIDED, AVOIDING_ENGLISH, AVOIDING_HEBREW, BAGS, PART_CASES, TREATS, _first_world, _product,
                         _shelf, _words)
from words_registry import brute_respelt, extras, registry

ONE_OFF_CASES = [                                       # typed, a word, whether typed is one letter off it
    ("הייצ", "היינצ", True), ("היינזצ", "היינצ", True), ("קשטופ", "קטשופ", True),      # missing, extra, swapped
    ("היינז", "היינצ", True), ("purt", "pure", False),                                  # wrong: from five letters typed
    ("abcd", "abcd", False), ("abcde", "abcde", False),                                  # the word itself
    ("abcde", "abc", False), ("abc", "abcde", False), ("abcdef", "abxdyf", False),       # two letters off
    ("abcdef", "adcbef", False), ("abcdef", "bacdfe", False),                       # swapped, not neighbours; two swaps
    ("aabcd", "abcd", True), ("abcd", "aabcd", True), ("abcd", "abcdd", True),           # a doubled letter, either way
    ("abcd", "abdc", True), ("abcd", "bacd", True),                                   # swapped at the end, at the start
    ("ab\U00010400de", "ab\U00010401de", True), ("ab\U00010400d", "ab\U00010401d", False),   # letters are code points
    ("ab\U00010400d", "abd", True), ("ab\U00010400\U00010401d", "ab\U00010401\U00010400d", True),
]


def _today_of(todays):
    """Today's own list for another text, as `search` takes it: None when a file it needs is not among `todays`, today's
    pieces as the site serves them."""
    def given(text):
        missing = []

        def read(key):
            if key not in todays:
                missing.append(key)
            return todays.get(key)

        found = today_lookup(read, text)
        return None if missing else found
    return given


def ask(shelf, typed):
    """The search as the page asks it."""
    return search(shelf.built.get, typed, shelf.today(typed), True, _today_of(shelf.todays))


def _lists(answer):
    """The keys read of the words by first letter."""
    return [key for key in answer.read if key.startswith(f"{SPELL_FOLDER}/")]


def _is_left(shelf, typed):
    """Nothing shown, and the search as typed."""
    answer = ask(shelf, typed)
    assert (answer.shown, answer.flagged, answer.near, answer.matched) == ([], False, False, {}), typed
    assert answer.respelt == "", typed


def _reads_as(shelf, searches):
    """Each search is read as the text given, "" for as typed, and shows the products given."""
    for typed, (respelt, names) in searches.items():
        answer = ask(shelf, typed)
        assert (answer.respelt, shelf.shown(answer)) == (respelt, names), typed


def test_one_letter_off():
    for typed, word, off in ONE_OFF_CASES:
        assert _one_off(typed, word) is off, (typed, word)


KETCHUP = _shelf({
    "heinz": _product("קטשופ היינץ", shown="Heinz ketchup"),
    "osem": _product("קטשופ אסם", shown="Osem ketchup"),
    "mayonnaise": _product("מיונז היינץ", shown="Heinz mayonnaise"),
    "soap": _product("סבון טהור", shown="Pure soap"),
    "beans": _product("שעועית היינסברג", shown="Heinsberg beans"),
    "omega": _product("כמוסות אומגה3", shown="Omega3 capsules"),
    "water": _product("בקבוק מים", shown="Water bottle"),          # so that words in ב have a list
})
RESPELT = {                                            # a search, the search it is read as, the products shown
    "קטשופ הייץ": ("קטשופ היינצ", ["heinz"]),           # a letter missing
    "קטשופ היינזץ": ("קטשופ היינצ", ["heinz"]),         # a letter extra
    "קשטופ היינץ": ("קטשופ היינצ", ["heinz"]),          # two neighbours swapped
    "קטשופ היינז": ("קטשופ היינצ", ["heinz"]),          # one wrong letter, in a word of five
    "ketchop heinz": ("ketchup heinz", ["heinz"]),
    "KETCHOP  Heinz": ("ketchup heinz", ["heinz"]),     # normalised first
    "קשטופ": ("קטשופ", ["osem", "heinz"]),              # one word, the list in that search's own order
    "קשטופ של היינץ": ("קטשופ של היינצ", ["heinz"]),    # the rules run on the search as read
    "prue soap": ("pure soap", ["soap"]),               # four letters: swapped
    "puree soap": ("pure soap", ["soap"]),              # five typed, four read
    "omega capsuls": ("omega capsules", ["omega"]),     # "omega" starts "omega3", a word of a name
}
AS_TYPED = [                                           # nothing shown, nothing respelt
    "purt soap",                                       # one wrong letter in a word of four
    "sop pure",                                        # three letters
    "ketch4p heinz", "ketch-p heinz",                  # a digit, a mark
    "etchup heinz", "eketchup heinz", "hketchup heinz",   # the first letter
    "ketchop hienz",                                   # two words no name has
    "ketchop ketchop",                                 # the same word twice is two
    "ketchup heins",                                   # "heins" starts "heinsberg": right, however rare
    "kechop heinz",                                    # two letters off
    "soap heinz",                                      # every word right: nothing has both
    "bomega omega",                                    # the first letter again: "omega" is read for the other word
    "קשטופ בהיינץ",                                    # two words no name has, though the rules take the second
]                                                      # without its first letter ("קטשופ בהיינץ" finds the ketchup)


def test_a_close_spelling_finds_the_product():
    _reads_as(KETCHUP, RESPELT)
    for typed in RESPELT:
        answer = ask(KETCHUP, typed)
        assert (answer.near, answer.flagged) == (False, False), typed
    assert ask(KETCHUP, "קטשופ הייץ").read == [MANIFEST, node_key("קט"), spell_key("ק"), spell_key("ה")]
    assert ask(KETCHUP, "קשטופ של היינץ").matched == {KETCHUP.codes["heinz"]: ("קטשופ", "היינצ")}


def test_what_is_left_as_typed():
    for typed in AS_TYPED:
        _is_left(KETCHUP, typed)


DESERET = "\U00010428\U00010429\U0001042a\U0001042b"    # four letters, each two of the script's UTF-16 units
LETTERS = _shelf({"jar": _product(f"{DESERET} jar")})
LETTER_SEARCHES = {
    f"{DESERET[0]}{DESERET[2]}{DESERET[1]}{DESERET[3]} jar": (f"{DESERET} jar", ["jar"]),    # swapped, in four letters
    f"{DESERET[:3]}{DESERET[0]} jar": ("", []),          # one wrong letter in a word of four
    f"{DESERET[:2]}{DESERET[3]} jar": ("", []),          # a letter missing, which leaves three
}


def test_letters_are_counted_by_code_point():
    _reads_as(LETTERS, LETTER_SEARCHES)
    assert _lists(ask(LETTERS, f"{DESERET[:2]}{DESERET[3]} jar")) == []


CAPSULES = _shelf({f"omega {number}": _product(f"Omega3 capsules {number}") for number in range(10, 70)}, 2000)
CAPSULES_SEARCH = "omeag cap"


def test_a_close_spelling_s_list_keeps_its_flag():
    """"omega" and "cap" are starts of more than 50, of which the index keeps 50."""
    answer = ask(CAPSULES, CAPSULES_SEARCH)
    assert (answer.respelt, len(answer.shown), answer.flagged) == ("omega cap", SHOWN, True)


TRIES = _shelf({
    **{f"pasta {n}": _product(f"pasta shape {n}") for n in range(4)},
    **{f"paste {n}": _product(f"paste jar {n}") for n in range(3)},
    **{f"pasty {n}": _product(f"pasty pie {n}") for n in range(2)},
    "pasts": _product("pasts museum"), "pasto": _product("pasto museum"),
})
TRY_CASES = {"pastx shape": ("pasta shape", 4), "pastx jar": ("paste jar", 3), "pastx pie": ("pasty pie", 2),
             "pastx museum": ("", 0)}                  # the search read as, how many shown: the fourth is never tried


def test_three_tries_the_commonest_first():
    for typed, (respelt, count) in TRY_CASES.items():
        answer = ask(TRIES, typed)
        assert (answer.respelt, len(answer.shown)) == (respelt, count), typed


ROLLS = _shelf({"b": _product("pastb roll"), "a": _product("pasta roll")})
ROLLS_LISTED = replace(ROLLS, built={**ROLLS.built, spell_key("p"): b'{"pastb":1,"pasta":1}'})
ROLLS_SEARCH = {"pastx roll": ("pasta roll", ["a"])}


def test_a_tie_goes_to_the_earlier_word():
    """By code point, whatever order the list has them in."""
    _reads_as(ROLLS, ROLLS_SEARCH)
    _reads_as(ROLLS_LISTED, ROLLS_SEARCH)


@cache
def _first_registry():
    """The first registry's word entries, and today's pieces of it."""
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    return [entry(item, extra.get(code)) for code, item in covered.items()], pieces(covered)


def test_a_search_that_shows_a_list_is_untouched():
    """Over the first registry's searches: one that shows a product that is no near match, or is flagged, answers as it
    does with no close spelling to be had, the same files read; any other gets a close spelling's list, or what it
    showed before, a letter's words read besides."""
    built, searches = _first_world()
    _, todays_pieces = _first_registry()
    todays, seen = _today_of(todays_pieces), Counter()
    for files_ in built:
        for typed, today in searches:
            before, answer = search(files_.get, typed, today), search(files_.get, typed, today, True, todays)
            if before.flagged or (before.shown and not before.near):
                assert answer == before, typed
                seen["flagged" if before.flagged else "shown"] += 1
            elif not answer.respelt:
                assert replace(answer, read=before.read) == before, typed
                assert [key for key in answer.read if key not in _lists(answer)] == before.read, typed
                seen["left"] += 1
    assert {"shown", "flagged", "left"} <= set(seen), seen


FLOWERS = _shelf({
    **{f"tin {number}": _product(f"פחית מספר {number}") for number in range(10, 70)},
    **{f"green {number}": _product(f"קופסה ירוקה {number}") for number in range(10, 70)},
    "flowers": _product("קופסה בפרחי שדה"),
}, 2000)
FLOWERS_SEARCH = "בפחי קופ"


def test_a_flagged_search_is_not_respelt():
    """"בפחי" is read as "פחי" too, the start of the tins, of which the index keeps 50: there may be more to find."""
    answer = ask(FLOWERS, FLOWERS_SEARCH)
    assert (answer.shown, answer.flagged, answer.respelt, _lists(answer)) == ([], True, "", [])
    assert FLOWERS.shown(ask(FLOWERS, "בפרחי קופ")) == ["flowers"] and _one_off("בפחי", "בפרחי")


INSIDE_A_WORD = _shelf({"box": _product("קופסת מיניקטשופ היינץ"), "osem": _product("קטשופ אסם")})
INSIDE_SEARCH = "קשטופ היינץ"


def test_today_s_list_is_asked_of_the_search_as_read():
    """Only today's own search looks inside a word."""
    texts = []

    def todays(text):
        texts.append(text)
        return INSIDE_A_WORD.today(text)

    answer = search(INSIDE_A_WORD.built.get, INSIDE_SEARCH, INSIDE_A_WORD.today(INSIDE_SEARCH), True, todays)
    assert (INSIDE_A_WORD.shown(answer), answer.respelt, texts) == (["box"], "קטשופ היינצ", ["קטשופ היינצ"])


BAG_TYPOS = {                                          # as `RESPELT`, the last two near matches of the search as typed
    "שקיות זיפ גדולת": ("שקיות זיפ גדולות", ["large zip bags"]),
    "שקיות גליל גדולת": ("", ["roll bags", "two roll bags"]),
    "שקיות זיפ תלמה": ("", ["zip bags", "c zip bags", "large zip bags"]),
}


def test_a_close_spelling_comes_before_near_matches():
    """The close spelling's own near matches are never shown: "שקיות גליל גדולות" has some. A search that gets none is
    left to its near matches, whose files come after the letters' words."""
    _reads_as(BAGS, BAG_TYPOS)
    for typed, (respelt, _) in BAG_TYPOS.items():
        assert ask(BAGS, typed).near is (respelt == ""), typed
    typed = "שקיות זיפ גדולת"
    assert BAGS.ask(typed).near and BAGS.shown(BAGS.ask(typed)) == ["zip bags", "c zip bags", "large zip bags"]
    assert BAGS.ask("שקיות גליל גדולות").near
    typed = "שקיות זיפ תלמה"
    whole, rules = BAGS.ask(typed).read, search(BAGS.built.get, typed, [], today_read=False).read
    assert len(whole) > len(rules)
    assert ask(BAGS, typed).read == [*rules, spell_key("ש"), spell_key("ת"), *whole[len(rules):]]


def test_no_close_spelling_without_today_s_files():
    """Those of the search as typed, or those of the search as read."""
    for shelf, searches in ((KETCHUP, RESPELT), (BAGS, BAG_TYPOS)):
        for typed in searches:
            answer = search(shelf.built.get, typed, [], False, _today_of(shelf.todays))
            assert (answer.shown, answer.near, answer.respelt, _lists(answer)) == ([], False, "", []), typed
            before = shelf.ask(typed)
            answer = search(shelf.built.get, typed, shelf.today(typed), True, lambda text: None)
            assert replace(answer, read=before.read) == before, typed


SIZES = _shelf({
    "liners": _product("Paper liners 2"),
    "coffee": _product("Ground coffee", size=(Decimal("200"), "gml")),
    "quartet": _product("Quartet game", size=(Decimal("1000"), "gml")),
})
SIZE_SEARCHES = {
    **dict.fromkeys(("paper 2 liters", "paper 2 litres", "2 liters", "quarter kilo"), ("", [])),
    "cofee 200 grams": ("coffee 200 grams", ["coffee"]),            # beside a size, a misspelt word is one all the same
    "quartat kilo": ("quartet kilo", ["quartet"]),
}


def test_a_size_is_never_misspelt():
    """"liters" is one letter off "liners", and "quarter", in a search of a size alone, off "quartet"."""
    _reads_as(SIZES, SIZE_SEARCHES)
    assert _lists(ask(SIZES, "quarter kilo")) == []


def test_a_failed_today_s_list_ends_the_step():
    texts = []

    def todays(text):
        texts.append(text)
        return None if text == "pasta jar" else TRIES.today(text)

    answer = search(TRIES.built.get, "pastx jar", TRIES.today("pastx jar"), True, todays)
    assert (answer.shown, answer.respelt, texts) == ([], "", ["pasta jar"])       # "paste jar" has three


SPLIT = _shelf({**{f"pasta {n}": _product(f"pasta shape {n}") for n in range(2)}, "psalta": _product("psalta jar")})
SPLIT_SEARCH = "psata jar"
# Today's pieces, a letter's split by its second: that of the first close spelling cannot be read, that of the next can
SPLIT_TODAYS = {"search/pieces.json": b'["0070-0061","0070-0073"]',
                "search/0070-0073.json": json.dumps(SPLIT.today("psalta")).encode()}


def test_a_failed_piece_of_today_s_ends_the_step():
    answer = ask(SPLIT, SPLIT_SEARCH)
    assert (answer.respelt, SPLIT.shown(answer)) == ("psalta jar", ["psalta"])
    answer = search(SPLIT.built.get, SPLIT_SEARCH, [], True, _today_of(SPLIT_TODAYS))
    assert (answer.shown, answer.respelt) == ([], "")
    assert _today_of(SPLIT_TODAYS)("pasta jar") is None and _today_of(SPLIT_TODAYS)("psalta jar")


WRONG_LISTS = [b"[]", b'["pure"]', b"null", b'"pure"', b"3", b'{"pure": 0}', b'{"pure": -1}', b'{"pure": 1.5}',
               b'{"pure": true}', b'{"pure": "2"}', b'{"pure": null}', b'{"pure": [1]}',
               b"{", b'{"pure": NaN}', b"\xff"]                    # the last three are no JSON
LIST_SEARCH = "prue soap"


def _with(shelf, key, body):
    """The shelf with one file of its index of another content, or gone when it is None."""
    built = {name: held for name, held in shelf.built.items() if name != key}
    return replace(shelf, built=built if body is None else {**built, key: body})


def test_a_list_that_cannot_be_read_ends_the_step():
    """And a file the rules read that cannot: what they would have found is not known, so nothing is said to be
    misspelt."""
    for body in (None, *WRONG_LISTS):
        answer = ask(_with(KETCHUP, spell_key("p"), body), LIST_SEARCH)
        assert (answer.shown, answer.respelt) == ([], ""), body
        assert answer.read[-2:] == [MANIFEST, spell_key("p")], body              # the list of s is not asked for
    assert ask(_with(KETCHUP, spell_key("p"), b'{"pure": 2.0}'), LIST_SEARCH).respelt == "pure soap"
    typed = "קטשופ הייץ"
    for key in (node_key("קט"), MANIFEST):
        answer = ask(_with(KETCHUP, key, None), typed)
        assert (answer.shown, answer.respelt, answer.read[-1]) == ([], "", key)
    assert ask(_with(KETCHUP, MANIFEST, None), typed).read == [MANIFEST]
    assert len(KETCHUP.today("קטשופ היינץ")) == 1                 # which a failed read taken for no match would show


EMPTIED = _with(KETCHUP, spell_key("ק"), b"{}")
EMPTIED_SEARCHES = {"קשטופ": "ק", "קשטופ היינץ": "קה", "קטשופ הייץ": "קה"}      # and the letters whose words are read


def test_an_emptied_list_gives_no_help():
    """`{}` stands for a list over its limit. No word of that letter has a close spelling then, and a right one counts
    as unknown, so beside a misspelt word it is the second. It is a list all the same: the next letter's is read."""
    for typed, letters in EMPTIED_SEARCHES.items():
        assert ask(KETCHUP, typed).respelt, typed
        _is_left(EMPTIED, typed)
        assert _lists(ask(EMPTIED, typed)) == [spell_key(letter) for letter in letters], typed


def _misspelt(word, rng, letters):
    """A word with one letter after its first missing, extra, swapped with the next or wrong, any new letter one of
    `letters` in the word's own script."""
    letters = [letter for letter in letters if letter.isascii() == word[-1].isascii()]
    at = rng.randrange(1, len(word))
    swap = min(at, len(word) - 2)
    return rng.choice((word[:at] + word[at + 1:], word[:at] + rng.choice(letters) + word[at:],
                       word[:swap] + word[swap + 1] + word[swap] + word[swap + 2:],
                       word[:at] + rng.choice(letters) + word[at + 1:]))


@cache
def _misspelt_world():
    """600 of the published names of the first registry's products, one word of each misspelt after its first letter,
    each with today's list for it."""
    rng = random.Random("q69-a")
    entries, todays = _first_registry()
    names = [name for item in entries for name in item[4:4 + item[3]]]
    long = [name for name in names if any(len(word) >= 4 and word.isalpha() for word in name.split(" "))]
    letters = sorted({char for name in names for char in name if char.isalpha()})
    found = []
    for name in rng.choices(long, k=600):
        words = name.split(" ")
        at = rng.choice([at for at, word in enumerate(words) if len(word) >= 4 and word.isalpha()])
        found.append(" ".join([*words[:at], _misspelt(words[at], rng, letters), *words[at + 1:]]))
    return [[typed, today_lookup(todays.get, typed)] for typed in found]


def test_close_spellings_are_brute_force():
    """Equal to the answer worked from every product with no index and no list, wherever the search without close
    spellings shows nothing or near matches; anywhere else, that search's own answer."""
    built, _ = _first_world()
    entries, todays_pieces = _first_registry()
    todays, seen = _today_of(todays_pieces), Counter()
    for typed, today in _misspelt_world():
        respelt, codes = brute_respelt(entries, typed, todays)
        for files_ in built:
            before, answer = search(files_.get, typed, today), search(files_.get, typed, today, True, todays)
            if before.flagged or (before.shown and not before.near):
                assert answer == before, typed
                seen["today's own"] += 1
            elif respelt:
                assert (answer.respelt, [item[0] for item in answer.shown]) == (respelt, codes), typed
                seen["a close spelling"] += 1
            else:
                assert (answer.respelt, answer.shown) == ("", before.shown), typed
                assert set(before.read) <= set(answer.read), typed
                seen["near matches" if before.near else "nothing"] += 1
    assert {"today's own", "a close spelling", "near matches", "nothing"} <= set(seen), seen


# never toward a thing to avoid

GUARDED = _shelf({
    "peanut bar": _product("חטיף בוטנים קראנץ", shown="Peanut crunch snack"),
    "date bar": _product("חטיף תמרים קראנץ", shown="Date crunch snack"),
    "gluten free bread": _product("לחם ללא גלוטן", shown="Bread without gluten"),
    "vegan burger": _product("המבורגר טבעוני", shown="Vegan burger"),
    "wheat": _product("wheat cracker"), "wheel": _product("wheel cracker"),
    "garlic bread": _product("לחם שום", shown="Bread without crust"),
})
NAMED = ["חטיף בוטנים קראנצץ", "peanut cruch snack", "חטיף בוטנימם", "לחם ללא גלוטנן", "לחם ללה גלוטן",
         "bread withuot gluten", "המבורגרר טבעוני", "המבורגר טבעונני", "vegan burgr", "snack date-free cruch",
         "date free cruch", "דל תמרים קראנצץ", "חטיף תמרים קראנצץ 0%", "non date cruch"]
READ_AS = {"חטיף בטנים": ("", []), "vegn burger": ("", []), "crust withuot": ("", []),
           "bread withuot crust": ("", ["garlic bread"]),          # its near match, as today: never read as "without"
           "wheet cracker": ("", [])}                              # "wheel" is not tried in place of "wheat"
ALLOWED = {"חטיף תמרים קראנצץ": ("חטיפ תמרימ קראנצ", ["date bar"]),
           "date cruch snack": ("date crunch snack", ["date bar"])}
AWAY = {"חטיף בוטנים קראנצץ": "peanut bar", "peanut cruch snack": "peanut bar", "חטיף בוטנימם": "peanut bar",
        "חטיף בטנים": "peanut bar", "bread withuot gluten": "gluten free bread",
        "vegn burger": "vegan burger", "vegan burgr": "vegan burger", "המבורגר טבעונני": "vegan burger",
        "המבורגרר טבעוני": "vegan burger", "bread withuot crust": "garlic bread", "crust withuot": "garlic bread",
        "wheet cracker": "wheat"}                                  # what each shows with the rule taken away


def _no_rule(monkeypatch):
    """What keeps a close spelling from a thing to avoid, taken away."""
    monkeypatch.setattr("shopper.looser.takes_near", lambda words: True)
    monkeypatch.setattr("shopper.looser._half_without", lambda word: False)
    _no_mending_rule(monkeypatch)


def _no_mending_rule(monkeypatch):
    """What keeps a "without" gone wrong, or a misspelt word of the table, from being read as a product's word, taken
    away."""
    monkeypatch.setattr("shopper.looser.REFUSED", ())
    monkeypatch.setattr("shopper.looser.WITHOUT_ELSE", frozenset())
    monkeypatch.setattr("shopper.looser._nearly_without", lambda word: False)


def test_a_search_that_names_a_thing_to_avoid_gets_no_close_spelling():
    """And reads no letter's words for one. The same typing mistake beside a food nobody avoids is forgiven."""
    for typed in NAMED:
        _is_left(GUARDED, typed)
        assert _lists(ask(GUARDED, typed)) == [], typed
    _reads_as(GUARDED, ALLOWED)


def test_no_word_is_read_as_a_thing_to_avoid():
    _reads_as(GUARDED, READ_AS)


def test_with_the_rule_away_the_very_thing_shows(monkeypatch):
    _no_rule(monkeypatch)
    for typed, name in AWAY.items():
        answer = ask(GUARDED, typed)
        assert answer.respelt and name in GUARDED.shown(answer), typed


# "slated" is one letter off "salted", which is refused for its start, "salt": a word of the table, and two letters off
# "slated", so that only the close spelling tells
SLATES = _shelf({
    **{f"biscuit {n}": _product(f"salted biscuit {n}") for n in range(4)},
    **{f"cover {n}": _product(f"slate cover {n}") for n in range(3)},
    **{f"pad {n}": _product(f"slater pad {n}") for n in range(2)},
    "museum": _product("seated museum"),
})
SLATE_SEARCHES = ("slated cover", "slated pad", "slated museum")
SLATE_NEAR = "slated cover 1"                                      # of three parts, which has a near match
SALTED_LAST = _shelf({                                             # "salted" is the fourth of the four, so never tried
    **{f"cover {n}": _product(f"slate cover {n}") for n in range(4)},
    **{f"pad {n}": _product(f"slater pad {n}") for n in range(3)},
    **{f"museum {n}": _product(f"seated museum {n}") for n in range(2)},
    "biscuit": _product("salted biscuit"),
})
NATURAL = _shelf({
    "yogurt": _product("יוגורט טבעי"), "cheese": _product("גבינת שמנת טבעי"),
    "chocolate": _product("שוקולד טוני"), "caramel": _product("טוני קרמל"),
    "vegan burger": _product("המבורגר טבעוני"),
})
# "טבעוני", vegan, with a letter missing, and what each shows when the next spelling is read instead
NATURAL_SEARCHES = {"טבעני": "yogurt", "יוגורט טבעני": "yogurt", "טעוני": "chocolate", "שוקולד טעוני": "chocolate"}
NATURAL_ALLOWED = {"יוגורטט טבעי": ("יוגורט טבעי", ["yogurt"]), "שוקלד טוני": ("שוקולד טוני", ["chocolate"])}


def test_a_refused_spelling_ends_the_step(monkeypatch):
    """A word one letter off a thing to avoid, or a diet's, is not read as the next word along, wherever the refused one
    stands: the step reads its letters' lists and no more, and asks today's own list for no other text."""
    for shelf, searches in ((SLATES, SLATE_SEARCHES), (SALTED_LAST, SLATE_SEARCHES), (NATURAL, NATURAL_SEARCHES)):
        for typed in searches:
            texts = []
            answer = search(shelf.built.get, typed, shelf.today(typed), True, texts.append)
            assert (answer.shown, answer.respelt, texts) == ([], "", []), typed
            letters = dict.fromkeys(spell_key(word[0]) for word in _words(typed) if len(word) >= 4)
            assert answer.read == [*shelf.ask(typed).read, *letters], typed
            assert brute_respelt(list(shelf.entries.values()), typed, shelf.today) == ("", []), typed
    answer, whole = ask(SLATES, SLATE_NEAR), SLATES.ask(SLATE_NEAR).read
    rules = search(SLATES.built.get, SLATE_NEAR, [], today_read=False).read
    assert (SLATES.shown(answer), answer.near, answer.respelt) == (["cover 1"], True, "")
    assert len(whole) > len(rules) and answer.read == [*rules, spell_key("s"), spell_key("c"), *whole[len(rules):]]
    _reads_as(NATURAL, NATURAL_ALLOWED)
    _no_rule(monkeypatch)
    assert ask(SALTED_LAST, "slated cover").respelt == "slate cover"
    for typed, name in NATURAL_SEARCHES.items():
        answer = ask(NATURAL, typed)
        assert answer.respelt and name in NATURAL.shown(answer), typed


UNLISTED = _shelf({
    "halva": _product("Halva snack bites"),
    "grill net": _product("רשת צלייה"),
    "plain dressing": _product("Plain salad dressing"),
    "sardine salad": _product("סלט סרדין"),
    "pear cake": _product("עוגת אגסים"),
    "reducer": _product("Foam reducer"),
    "family snack": _product("חטיף משפחתי"),
    "spicy snack": _product("חטיף חריף"),
})
TABLE_SLIPS = {                                         # each a word of the table misspelt, and what it shows with the
    "halla snack": "halva", "רשת צליאה": "grill net",   # rule away: "halal", "צליאק", a diet
    "prain salad": "plain dressing", "סלט סרטין": "sardine salad",     # "prawn", "סרטן", a food
    "עוגת אגזסים": "pear cake",                         # "אגזים", nuts as a label misspells them
    "reduces foam": "reducer", "מפחתי חטיף": "family snack",     # "reduced", "מופחתי", low
    "חסריף חטיף": "spicy snack",                        # "חסרי", lacking
}


def test_a_misspelt_word_of_the_table_that_no_name_holds_is_known(monkeypatch):
    """The lists tell only of the words of the day's names. The table's own are asked too, so a diet's word, a food or
    a "low" word that no name holds that day is not read as the next word along."""
    assert takes_near([word for item in UNLISTED.entries.values() for name in item[4:] for word in name.split(" ")])
    for typed in TABLE_SLIPS:
        _is_left(UNLISTED, typed)
        assert _lists(ask(UNLISTED, typed)) != [], typed
        assert brute_respelt(list(UNLISTED.entries.values()), typed, UNLISTED.today) == ("", []), typed
    monkeypatch.setattr("shopper.looser.REFUSED", ())
    for typed, name in TABLE_SLIPS.items():
        answer = ask(UNLISTED, typed)
        assert answer.respelt and UNLISTED.shown(answer) == [name], typed


def _ways(word):
    """The ways `test_looser` holds of saying "without" a thing, in the language of its name."""
    return AVOIDING_ENGLISH if word.isascii() else AVOIDING_HEBREW


# A product for each name of a thing to avoid and each way of saying "without" it, named by the phrase itself: the food
# is then the one word of a search that no name has. On `TREATS` the way's own word would be a second one.
SAID = _shelf({f"{word}, {how}": _product(how.format(word)) for word in AVOIDED for how in _ways(word)})


@cache
def _slips():
    """Each name of a thing to avoid, and spellings of it one letter away that keep its first letter: each letter
    dropped, each doubled, each two neighbours swapped and, at each place, one wrong letter."""
    rng = random.Random("q69-b")
    found = {}
    for name in AVOIDED:
        word = normalize(name)
        letters = "abcdefghijklmnopqrstuvwxyz" if name.isascii() else "אבגדהוזחטיכלמנסעפצקרשת"
        made = [word[:at] + word[at + 1:] for at in range(1, len(word))]
        made += [word[:at] + word[at] + word[at:] for at in range(len(word))]
        made += [word[:at] + word[at + 1] + word[at] + word[at + 2:] for at in range(1, len(word) - 1)]
        made += [word[:at] + rng.choice(letters.replace(word[at], "")) + word[at + 1:] for at in range(1, len(word))]
        found[name] = [slip for slip in dict.fromkeys(made) if slip != word]
    return found


def _slip_searches():
    """(the shelf, a name of a thing to avoid, the searches that misspell it, the product that is the thing): beside the
    word "snack" alone, then under each way of saying "without"."""
    for name, slips in _slips().items():
        beside = "{} snack" if name.isascii() else "חטיף {}"
        yield TREATS, name, [beside.format(slip) for slip in slips], name
        for how in _ways(name):
            yield SAID, name, [how.format(slip) for slip in slips], f"{name}, {how}"


def test_a_misspelt_thing_to_avoid_is_never_read_as_it(monkeypatch):
    """Nor as anything else. With the rule taken away the names themselves come back, but for those of three letters:
    no close spelling is that short, though some of them start a longer word here ("אגז", "דגי")."""
    for shelf, _, searches, _ in _slip_searches():
        for typed in searches:
            assert ask(shelf, typed).respelt == "", typed
    _no_rule(monkeypatch)
    shown = {"beside": set(), "said": set()}
    for shelf, name, searches, thing in _slip_searches():
        group = shown["beside" if shelf is TREATS else "said"]
        if name not in group and any(answer.respelt and thing in shelf.shown(answer)
                                     for answer in (ask(shelf, typed) for typed in searches)):
            group.add(name)
    assert set(AVOIDED) - shown["beside"] == {"soy", "fat", "rye", "מלח", "חלב", "לוז", "דגי", "אגז"}
    assert set(AVOIDED) - shown["said"] == {"soy", "fat", "rye"}


WITHOUT_SEARCHES = [typed for typed, _, _ in PART_CASES if parse(_words(typed)).things]
WITHOUT_SEARCHES += [f"{word} dates" for word in sorted(WITHOUT)]
WITHOUT_SEARCHES += ["dates free", "dates-free", "חמאה free", "חמאה fre"]
DANISH = _shelf({"cookies": _product("Danish butter cookies")})
DANISH_SEARCH = "cookies danish butter fre"


def test_a_search_with_something_to_be_without_is_never_nothing_found():
    """Every search of `PART_CASES` with a "without" part, and one for each word that says it: the rules never call it
    nothing found, so neither a close spelling nor a near match can follow. `takes_near` alone would not do: it lets
    some of them through."""
    assert {typed for typed, parts, _ in PART_CASES if any(part["without"] for part in parts)} <= set(WITHOUT_SEARCHES)
    for shelf, searches in ((KETCHUP, WITHOUT_SEARCHES), (GUARDED, WITHOUT_SEARCHES), (TREATS, WITHOUT_SEARCHES),
                            (DANISH, [DANISH_SEARCH])):
        for typed in searches:
            _, nothing, _ = _rules(shelf.built.get, typed, shelf.today(typed), [])
            answer = ask(shelf, typed)
            assert (nothing, answer.respelt, answer.near, _lists(answer)) == (False, "", False, []), typed
    let_through = {typed for typed in (*WITHOUT_SEARCHES, DANISH_SEARCH) if takes_near(_words(typed))}
    assert {"snack butter fre", "חמאה fre", DANISH_SEARCH} <= let_through


HALF = _shelf({
    "raisin": _product("עוגיות צימוקים", shown="Sugar free raisin cookies"),
    "ice cream": _product("גלידת שמנת בלונדי", shown="Blondie cream ice cream"),
    "cream": _product("שמנת איטלקית ואפרסק"),
    "cheese": _product("גבינה ואיכותית"),
})
HALF_TYPED = {"rasin fre": "raisin", "rasin fre cookies": "raisin", "rasin fr": "raisin", "בל שמנתת": "ice cream",
              "אי שמנתת": "cream", "ואי גבינהה": "cheese", "וא שמנתת": "cream"}     # what each shows with the rule away
HALF_ALLOWED = {"rasin cookies": ("raisin cookies", ["raisin"]), "שמנתת גלידת": ("שמנת גלידת", ["ice cream"]),
                "גבינהה": ("גבינה", ["cheese"])}
BOUNDS = _shelf({"cookies": _product("Cookies with raisins"), "ketchup": _product("קטשופ אסם")})
BOUND_SEARCHES = {"cookeis with raisins": ("cookies with raisins", ["cookies"]),       # "with" is a word of its own,
                  "קשטופ א": ("קטשופ א", ["ketchup"])}                                 # and one letter may be any


def test_a_half_typed_without_gets_no_close_spelling(monkeypatch):
    """"rasin fre" may be on its way to "free", "אי שמנתת" to "אין": of what, the next letters tell."""
    for typed in HALF_TYPED:
        _is_left(HALF, typed)
        assert _lists(ask(HALF, typed)) == [], typed
    _reads_as(HALF, HALF_ALLOWED)
    _reads_as(BOUNDS, BOUND_SEARCHES)
    for half in BEGINNINGS:
        assert _half_without(half) is (len(half) >= 2 and half != "with"), half
    monkeypatch.setattr("shopper.looser._half_without", lambda word: False)
    for typed, name in HALF_TYPED.items():
        answer = ask(HALF, typed)
        assert answer.respelt and name in HALF.shown(answer), typed


# Products each named by a word that a "without" gone wrong is one letter off, and by a food that `takes_near` lets by.
MENDED = _shelf({
    "natural": _product("יוגורט נטורל"),
    "spread": _product("ממרח שוקולד נוטלה"),
    "salad": _product("סלט גזר בלימון"),
    "honey": _product("דבש אייזן"),
    "flakes": _product("Ferre corn flakes"),
    "wafers": _product("Minis strawberry wafers"),
    "mayonnaise": _product("מיונס עגבניות"),
    "corn": _product("חטיף היעד תירס"),
    "berries": _product("משולב תות ובננה"),
    "onion": _product("Fried onion rings"),
    "ricotta": _product("Fresh ricotta cheese"),
    "baladi": _product("קציצות בלאדי עגבניות"),
    "cake": _product("עוגה משולבת תות"),
    "triangles": _product("משולשי תות"),
    "friends": _product("עוגיות חברים שוקולד"),
})
MISSAID = {"נטולל יוגורט": "natural",                 # each shows this with the rule away: "נטול", a letter doubled,
           "נוטלת שוקולד": "spread",                   # "נטולת", two letters swapped,
           "סלט בלילמון": "salad",                     # "בלי לימון" run together, a letter missing,
           "איין דבש": "honey", "corn fere": "flakes",
           "onion fred": "onion", "cheese freh": "ricotta",     # "free", a letter wrong,
           "נטרל יוגורט": "natural"}                   # and "נטול", the same
SAID_ELSE = {"minus strawberry": "wafers", "מינוס עגבניות": "mayonnaise", "היעדר תירס": "corn",
             "משולל תות": "berries", "משוללת תות": "cake", "משוללי תות": "triangles", "בלעדי עגבניות": "baladi",
             "חסרים שוקולד": "friends"}                # and these say it in a word no other rule knows
ELSE_WORDS = [typed.split(" ")[0] for typed in SAID_ELSE]
# The same words where a name holds them, so that the food is the misspelt one. Here "חסרים" has only its row to stop it:
# above, where it is the misspelt word, it is also one letter off "חסרי", a word of the table
ELSE_NAMED = _shelf({word: _product(f"{word} תירס") for word in ELSE_WORDS})
ELSE_SEARCHES = {f"{word} תירסס": word for word in ELSE_WORDS}
MENDED_ALLOWED = {"נטורל יוגורטט": ("נטורל יוגורט", ["natural"]),      # only the word no name has is asked about
                  "strawbery minis": ("strawberry minis", ["wafers"])}
STILL_MENDED = _shelf({"mayonnaise": _product("מיונז אסלי"), "coffee": _product("קפה אינסטנט"),
                       "noodles": _product("Egg noodles"), "milk": _product("Fresh milk"),
                       "salami": _product("Milan salami"), "sausage": _product("נקניק הודו")})
STILL_SEARCHES = {"מינוז": ("מיונז", ["mayonnaise"]),          # one letter off "מינוס" as well
                  "אינסטנטט": ("אינסטנט", ["coffee"]),         # begins with "אין",
                  "noodels": ("noodles", ["noodles"]),         # and with "no"
                  "miln salami": ("milan salami", ["salami"]),      # one wrong letter off "milk", in a word of four
                  "mil frsh": ("mil fresh", ["milk"]),              # two letters off "free"
                  "נקיק": ("נקניק", ["sausage"])}                   # one letter off "נקי", of three


def test_a_without_gone_wrong_is_never_read_as_another_word(monkeypatch):
    """Misspelt, run on into the next word, or said in a word of `without_else`: the food named beside it may be the one
    to avoid. No letter's words are read for the last, whether a name holds that word or not."""
    assert {normalize(word) for word in ELSE_WORDS} == WITHOUT_ELSE
    for typed in (*MISSAID, *SAID_ELSE):
        _is_left(MENDED, typed)
        assert (_lists(ask(MENDED, typed)) == []) is (typed in SAID_ELSE), typed
    for typed in ELSE_SEARCHES:
        _is_left(ELSE_NAMED, typed)
        assert _lists(ask(ELSE_NAMED, typed)) == [], typed
    _reads_as(MENDED, MENDED_ALLOWED)
    _reads_as(STILL_MENDED, STILL_SEARCHES)
    for shelf, searches in ((MENDED, (*MISSAID, *SAID_ELSE, *MENDED_ALLOWED)), (STILL_MENDED, STILL_SEARCHES),
                            (ELSE_NAMED, ELSE_SEARCHES)):
        for typed in searches:
            answer = ask(shelf, typed)
            brute = brute_respelt(list(shelf.entries.values()), typed, shelf.today)
            assert (answer.respelt, [item[0] for item in answer.shown]) == brute, typed
    _no_mending_rule(monkeypatch)
    for shelf, searches in ((MENDED, {**MISSAID, **SAID_ELSE}), (ELSE_NAMED, ELSE_SEARCHES)):
        for typed, name in searches.items():
            answer = ask(shelf, typed)
            assert answer.respelt and name in shelf.shown(answer), typed


def _every_slip(word):
    """Every spelling one letter away from a word by a letter dropped, a letter doubled or two neighbours swapped, at
    every place, and, for one of four letters or more, by one wrong letter."""
    letters = "abcdefghijklmnopqrstuvwxyz" if word.isascii() else "אבגדהוזחטיכלמנסעפצקרשת"
    made = [word[:at] + word[at + 1:] for at in range(len(word))]
    made += [word[:at] + word[at] + word[at:] for at in range(len(word))]
    made += [word[:at] + word[at + 1] + word[at] + word[at + 2:] for at in range(len(word) - 1)]
    if len(word) >= 4:
        made += [word[:at] + letter + word[at + 1:] for at in range(len(word)) for letter in letters]
    return [slip for slip in dict.fromkeys(made) if slip != word]


# Every beginning, and every slip, of each word that says "without", for the script's half of the two rules too
SAYING = (*sorted(WITHOUT), "free")
BEGINNINGS = [whole[:end] for whole in SAYING for end in range(1, len(whole) + 1)]
SLIPS = [slip for whole in SAYING if len(whole) >= 3 for slip in _every_slip(whole)]


def test_every_slip_of_a_without_is_nearly_one():
    """One wrong letter in a word of four too, which no other word is forgiven. So is a "without" with a food run on to
    it, but for "no" and "אין", which many words begin with."""
    assert {"fred", "freh", "נטרל", "ואיל", "ובלו", "וללה", "ובלה"} <= set(SLIPS)
    for slip in SLIPS:
        assert _nearly_without(slip), slip
    for whole in BEFORE:
        assert _nearly_without(f"{whole}לימונ") is _nearly_without(f"{whole}corn") is (len(whole) >= 3), whole
    for word in ("מינוז", "מינוס", "אינסטנטט", "noodels", "ketchop", "freezer"):
        assert not _nearly_without(word), word


def asked():
    """Every search above with the files it is asked of, for the script's twin: [(files, [[search, today's list, whether
    today's files were read (true when left out)], ...], today's pieces, {} for files that cannot be read), ...]. The
    harness takes files as JSON, so a list that is none is left to Python's test."""
    shelves = [(KETCHUP, (*RESPELT, *AS_TYPED)), (LETTERS, LETTER_SEARCHES), (CAPSULES, (CAPSULES_SEARCH,)),
               (TRIES, TRY_CASES), (ROLLS, ROLLS_SEARCH), (ROLLS_LISTED, ROLLS_SEARCH),
               (FLOWERS, (FLOWERS_SEARCH, "בפרחי קופ")), (INSIDE_A_WORD, (INSIDE_SEARCH,)), (BAGS, BAG_TYPOS),
               (SIZES, SIZE_SEARCHES), (SPLIT, (SPLIT_SEARCH,)), (GUARDED, (*NAMED, *READ_AS, *ALLOWED)),
               (SLATES, (*SLATE_SEARCHES, SLATE_NEAR)), (SALTED_LAST, SLATE_SEARCHES), (UNLISTED, TABLE_SLIPS),
               (NATURAL, (*NATURAL_SEARCHES, *NATURAL_ALLOWED)), (DANISH, (DANISH_SEARCH,)),
               (HALF, (*HALF_TYPED, *HALF_ALLOWED)),
               (BOUNDS, BOUND_SEARCHES), (MENDED, (*MISSAID, *SAID_ELSE, *MENDED_ALLOWED)),
               (STILL_MENDED, STILL_SEARCHES), (ELSE_NAMED, ELSE_SEARCHES), (EMPTIED, EMPTIED_SEARCHES),
               *((shelf, WITHOUT_SEARCHES) for shelf in (KETCHUP, GUARDED, TREATS)),
               *((_with(KETCHUP, spell_key("p"), body), (LIST_SEARCH,))
                 for body in (None, b'{"pure": 2.0}', *WRONG_LISTS[:-3])),
               *((_with(KETCHUP, key, None), ("קטשופ הייץ",)) for key in (node_key("קט"), MANIFEST))]
    for shelf in (TREATS, SAID):
        shelves.append((shelf, [typed for other, _, searches, _ in _slip_searches() if other is shelf
                                for typed in searches]))
    found = [(shelf.built, [[typed, shelf.today(typed)] for typed in searches], shelf.todays)
             for shelf, searches in shelves]
    found.append((SPLIT.built, [[SPLIT_SEARCH, []]], SPLIT_TODAYS))
    for shelf, searches in ((KETCHUP, RESPELT), (BAGS, BAG_TYPOS)):
        found += [(shelf.built, [[typed, [], False] for typed in searches], shelf.todays),
                  (shelf.built, [[typed, shelf.today(typed)] for typed in searches], {})]
    built, searches = _first_world()
    _, todays = _first_registry()
    found += [(files_, [*searches, *_misspelt_world()], todays) for files_ in built]
    return found
