"""A looser search's parts, who may say a product is without a thing, and the search itself (`shopper.looser`;
docs/looser-search.md, "The design"; the looser-search plan's Tasks 2 to 4). `PART_CASES`, `FIT_CASES` and
`NEAR_CASES` are the cases tests/test_looser_js.py gives the script too, and `asked` the searches. Every search and name
is made up, and normalised before it is used."""
import json
from collections import Counter
from dataclasses import asdict, dataclass, replace
from datetime import date
from decimal import Decimal
from functools import cache

import pytest

from shopper.columns import COLUMNS
from shopper.history import Covered
from shopper.looser import WORDS, Answer, fits_without, parse, search, takes_near
from shopper.search import PIECE_MAX, PIECES, normalize, pieces, today_lookup
from shopper.wordindex import MANIFEST, SHOWN, TOP, Extra, as_word_entry, entry, files, lookup, node_key, tokens
from test_wordindex import (HEBREW, _digest, _encode, _item, _milk_and_chocolate, _searches, _today_entries,
                            wrong_shapes)
from words_registry import (brute_looser, brute_near, extras, loose_registry, loose_searches, near_searches,
                            registry)

BEFORE_HEBREW = ("בלי", "ללא", "בלא", "נטול", "נטולת", "נטולי", "נטולות", "נטולה", "נטולים", "ובלי", "וללא", "ובלא",
                 "ונטול", "ונטולת", "ונטולי", "ונטולות", "ונטולה", "ונטולים")
BEFORE_ENGLISH = ("no", "without")
ADDED = ("תוספת", "תוספ", "תוס", "תו", "ת", "added")
THERE_IS_NO = ("אין", "ואין")                            # "without" in a search, never in a name,
INSIDE = ("בו", "בה", "בהם")                             # with these after it or not
LOW = ("דל", "דלת", "מופחת", "מופחתת", "מופחתי", "low", "reduced")
UNITS = {"kg": ("קילו", "קילוגרם", 'ק"ג', "kilo", "kilos", "kg"),
         "l": ("ליטר", "ליטרים", "ל", "liter", "liters", "litre", "litres", "l"),
         "g": ("גרם", "גר", "ג", "gram", "grams", "g"), "ml": ("מיליליטר", 'מ"ל', "ml")}
MARKS = ",/+&;"                                          # a word that holds one names more than one thing
FREE_OTHERWISE = ("range", "from", "of")                 # after "free", which then says nothing of the word before it
# A word that starts as a thing does and is another thing, with that thing.
OTHERS = [("סוכרלוז", "סוכר"), ("סוכרזית", "סוכר"), ("סוכריה", "סוכר"), ("סוכריות", "סוכר"), ("סוכרייה", "סוכר"),
          ("סוכרית", "סוכר"), ("חלבון", "חלב"), ("חלבה", "חלב"), ("eggplant", "egg"), ("nutmeg", "nut")]
# Each thing in Hebrew, in English, and its short forms.
THINGS = [("גלוטן", ("gluten",), ('לל"ג', 'ל"ג')),
          ("סוכר", ("sugar",), ('לל"ס', 'ללת"ס', "ללתסכ", 'ל"ס', "לתס", "זירו", "zero", "unsweetened")),
          ("מלח", ("salt",), ('ללת"מ', 'לל"מ', "unsalted")),
          ("לקטוז", ("lactose",), ()), ("חלב", ("milk", "dairy"), ()), ("בוטנים", ("peanuts",), ()),
          ("אגוזים", ("nuts",), ()), ("ביצים", ("eggs",), ()), ("סויה", ("soy",), ()), ("שומן", ("fat",), ()),
          ("קפאין", ("caffeine",), ("decaf",)), ("אלכוהול", ("alcohol",), ())]
CARRIED = ("סוכר", "sugar", "מלח", "salt")               # the things a name's "without" is carried on to by "and"
# The other foods people avoid by name, which with the things get no near match and do nothing else.
FOODS = ("שומשום", "שקדים", "לוז", "קשיו", "פיסטוקים", "פקאן", "מקדמיה", "קוקוס", "חיטה", "חיטים", "כוסמין", "שיפון",
         "שעורה", "שיבולת", "דגים", "חרדל", "טחינה", "סלרי", "תורמוס", "שרימפס", "סרטנים", "חסילונים", "צדפות",
         "סולפיטים", "גופרית", "sesame", "almonds", "hazelnuts", "cashews", "walnuts", "pistachios", "pecans",
         "macadamia", "coconut", "wheat", "spelt", "rye", "barley", "oats", "fish", "mustard", "tahini", "celery",
         "lupin", "shrimps", "prawns", "crab", "lobster", "shellfish", "sulphites", "sulfites")
FISH = "דג"                                              # avoided as a whole word alone: "דגנים" is cereals
# Those foods as some labels spell them; the second row as whole words, since "פסטו" is pesto, "אגזמה" eczema,
# "בצימוקים" with raisins, "קוסם" a magician, "קופא" freezes and "הדגיש" stressed.
MISSPELLED = ("בטנים", "שמשום", "שומשם", "לקטז", "שבולת", "גולטן", "פאקן", "כסמין", "קוקס", "חיטת", "shugar", "tahina",
              "דגי", "פסטוק", "פסטוקי", "פסטוקים", "אגז", "אגזי", "אגזים", "בצים", "קוסמין", "קופאין")
AVOIDED = (*(word for hebrew, names, _ in THINGS for word in (hebrew, *names)), *FOODS, *MISSPELLED)
# Foods ruled out only in a list and before "free": their ordinary searches keep their near matches.
DAIRY = ("חמאה", "חמאת", "גבינה", "גבינת", "גבינות", "שמנת", "שמנית", "יוגורט", "יוגורטים", "יוגרט", "butter", "cheese",
         "cream", "yogurt", "yoghurt")
DIET = ("טבעוני", "טיבעוני", "צמחוני", "צמחי", "כשר", "פסח", "חלאל", "פרווה", "פרוה", "פארווה", "צליאק", "אלרגיים",
        "רגישים", "סוכרתיים", "גלוטן", "vegan", "vegetarian", "veggie", "plant", "kosher", "passover", "halal", "parve",
        "pareve", "gluten", "celiac", "coeliac", "allergy", "sensitive", "intolerant", "diabetic", 'כשל"פ', "pesach",
        "ויגני", "ויגאני", "keto", "קטוגני", "dietetic", "דיאטטי", "nondairy", "lowfat", "מופחתות", "דייאט", "דייט",
        "צימחוני", "צימחית")
# Words read whole: these with a letter attached too,
DIET_WORDS = ("not", "חסר", "חסרי", "חסרת", "gf", "דלי", "דלות", "קטו", "נקי", "נקייה", "נקיות", "נקיים", "פחות",
              "מהדרין", 'בד"ץ', "קיטו")
DIET_TYPED = ("לא", "ולא", "שלא", "אין", "ואין", "שאין", "אינו", "אינה", "אינם", "אינן", "שאינו", "שאינה", "שאינם",
              "שאינן", 'בל"ג', 'בל"ס', "אפס", "safe", "veg")                   # these as typed alone
ZEROS = ("0", "0%", "0.0", "0.0%")


# a search's parts

def _words(search):
    return normalize(search).split(" ")


def _word(*forms):
    """A part of one word, in any of its forms."""
    return {"forms": [[normalize(form)] for form in forms], "without": False, "size": False}


def _without(thing):
    return {"forms": [[normalize(thing)]], "without": True, "size": False}


def _size(typed, filed):
    """A size: the words as typed, or the size word the index files."""
    return {"forms": [_words(typed), [filed]], "without": False, "size": True}


# (a search, its parts, whether the looser step may add products to it)
PART_CASES = [
    # the small words, the attached letters
    ("מיונז של יוחננוף", [_word("מיונז", "יונז"), _word("יוחננוף")], True),
    ("עוגה עם לימון", [_word("עוגה"), _word("לימון", "ימון")], True),
    ("של עם", [], True),
    ("ספרייט זירו בפחית", [_word("ספרייט"), _word("זירו"), _word("בפחית", "פחית")], True),
    ("ורוד לימון מלפפון בננה", [_word("ורוד", "רוד"), _word("לימון", "ימון"), _word("מלפפון", "לפפון"),
                                _word("בננה", "ננה")], True),
    ("השקית שבבי כפית", [_word("השקית"), _word("שבבי"), _word("כפית")], True),     # no other letter comes off
    ("עוף בר", [_word("עוף"), _word("בר")], True),
    ("בשר", [_word("בשר")], True),                                                # three characters keep the letter
    ("ב🍫א", [_word("ב🍫א")], True),                                              # three code points, four UTF-16 units
    # sizes
    ("חומוס אסלי קילו", [_word("חומוס"), _word("אסלי"), _size("קילו", "1kg")], True),
    ("2 liter milk", [_size("2 liter", "2l"), _word("milk")], True),
    ("1.5 ליטר", [_size("1.5 ליטר", "1.5l")], True),
    ("1.50 ליטר", [_size("1.50 ליטר", "1.5l")], True),
    ("500 גרם", [_size("500 גרם", "500g")], True),
    ("750מל", [_size("750מל", "750ml")], True),
    ("2kg", [_size("2kg", "2kg")], True),
    ("10 קילו", [_size("10 קילו", "10kg")], True),                                 # never 1E+1
    ("1000 גרם", [_size("1000 גרם", "1000g")], True),                              # grams stay grams
    ("0.5 גרם", [_size("0.5 גרם", "0.5g")], True),
    ("0.75 ליטר", [_size("0.75 ליטר", "750ml")], True),                            # under one, the smaller unit
    ("0.001 קילו", [_size("0.001 קילו", "1g")], True),
    ("חצי קילו", [_size("חצי קילו", "500g")], True),
    ("רבע קילו", [_size("רבע קילו", "250g")], True),
    ("half kilo", [_size("half kilo", "500g")], True),
    ("quarter liter", [_size("quarter liter", "250ml")], True),
    ("חצי ליטר", [_size("חצי ליטר", "500ml")], True),
    ("חצי גרם", [_word("חצי"), _word("גרם")], True),                             # a fraction of a kilo or a litre
    ("חצי לחם", [_word("חצי"), _word("לחם")], True),
    ("קילו וחצי", [_size("קילו וחצי", "1.5kg")], True),
    ("2 קילו וחצי", [_size("2 קילו וחצי", "2.5kg")], True),
    ("2ליטר וחצי", [_size("2ליטר וחצי", "2.5l")], True),
    ("חצי קילו וחצי", [_size("חצי קילו", "500g"), _word("וחצי", "חצי")], True),    # not after a fraction
    ("500 גרם וחצי", [_size("500 גרם", "500g"), _word("וחצי", "חצי")], True),      # nor to grams
    ("12345.678 קילו", [_size("12345.678 קילו", "12345.678kg")], True),
    ("1234567 קילו", [_word("1234567"), _size("קילו", "1kg")], True),
    ("123456 קילו", [_word("123456"), _size("קילו", "1kg")], True),                # five digits at most
    ("1.2345 ליטר", [_word("1.2345"), _size("ליטר", "1l")], True),                 # three decimals at most
    ("5 בננה", [_word("5"), _word("בננה", "ננה")], True),
    ("חלב 3", [_word("חלב"), _word("3")], True),
    *[(f"3 {word}", [_size(f"3 {word}", f"3{unit}")], True) for unit, words in UNITS.items() for word in words],
    *[(word, [_size(word, f"1{unit}")], True) for word, unit in (
        ("קילו", "kg"), ("קילוגרם", "kg"), ("kilo", "kg"), ("ליטר", "l"), ("liter", "l"), ("litre", "l"))],
    *[(word, [_word(word)], True) for word in (                                    # these need an amount
        "ל", "ג", "גרם", 'ק"ג', "kg", "kilos", "l", "liters", "g", "grams", "ml")],
    ("מיליליטר", [_word("מיליליטר", "יליליטר")], True),
    # "without" and its thing
    *[(f"עוגיות {before} סוכר", [_word("עוגיות"), _without("סוכר")], True)
      for before in BEFORE_HEBREW + BEFORE_ENGLISH],
    *[(f"ללא {added} סוכר", [_without("סוכר")], True) for added in ADDED],
    ("no added sugar", [_without("sugar")], True),
    ("ללא תוספת", [_without("תוספת")], True),
    ("ללא תוספת סוכר חלב", [_without("סוכר"), _word("חלב")], True),
    ("חלב בלי", [_word("חלב"), _word("בלי")], True),                               # nothing follows it
    ("bread without gluten", [_word("bread"), _without("gluten")], True),
    ("ללא בננה", [_without("בננה")], True),                                        # the thing keeps its first letter
    # "free" and its thing
    ("gluten free bread", [_without("gluten"), _word("bread")], True),
    ("gluten-free bread", [_without("gluten"), _word("bread")], True),
    ("bread gluten free", [_word("bread"), _without("gluten")], True),
    ("b12 free bar", [_without("b12"), _word("bar")], True),
    ("coca-cola free bar", [_without("coca-cola"), _word("bar")], True),
    ("eggs free ranges", [_without("eggs"), _word("ranges")], True),               # no start of "range"
    ("free range eggs", [_word("free"), _word("range"), _word("eggs")], True),
    ("eggs free range", [_word("eggs"), _word("free"), _word("range")], True),
    ("eggs free ra", [_without("eggs"), _word("ra")], True),                       # not before the word is whole
    ("gluten free ra bar", [_without("gluten"), _word("ra"), _word("bar")], True),
    ("חטיף free בוטנים", [_word("חטיף"), _word("free"), _word("בוטנים", "וטנים")], True),
    ("-free", [_word("-free")], True),
    ("500 ml free", [_size("500 ml", "500ml"), _word("free")], True),              # a size is no thing
    ("milk 500 ml free", [_word("milk"), _size("500 ml", "500ml"), _word("free")], True),
    ("gluten של free", [_word("gluten"), _word("free")], True),                    # not just after it
    ("gluten free free", [_without("gluten"), _word("free")], True),
    # after a Hebrew word, when it names a food to avoid
    *[(f"חטיף {word} FREE", [_word("חטיף"), _without(word)], True)
      for word in (*AVOIDED, FISH, *DAIRY) if not word.isascii()],
    ("חטיף לבוטנים free תמר", [_word("חטיף"), _without("לבוטנים"), _word("תמר")], True),
    *[(f"חטיף {word} free", [_word("חטיף"), _word(word), _word("free")], True)     # any other word leaves it a brand
      for word in ("שוקולד", "תמרים", "סוכריות", "חלבון", "פסטו", "אגזמה", "שמן")],
    ("eggs, free", [_without("eggs,")], False), ("eggs, free r", [_without("eggs,"), _word("r")], False),
    ("eggs, free range", [_word("eggs,"), _word("free"), _word("range")], True),
    ("ביצים free range", [_word("ביצים", "יצים"), _word("free"), _word("range")], True),
    ("ביצים free rang", [_without("ביצים"), _word("rang")], True),
    ("ביצים free of", [_without("ביצים"), _word("of")], True),
    ("גלוטן ו חמאה free", [_word("גלוטן"), _word("ו"), _without("חמאה")], False),
    ("גלוטן חמאה free", [_word("גלוטן"), _without("חמאה")], True),
    ("גלוטן free חמאה free", [_without("גלוטן"), _without("חמאה")], True),
    ("חמאה, free", [_without("חמאה,")], False),
    # "fre", the last word, after a food to avoid
    *[(f"snack {word} fre", [_word("snack"), _without(word)], True) for word in (*AVOIDED, FISH, *DAIRY)],
    ("eggs, fre", [_without("eggs,")], False), ("sugar free milk fre", [_without("sugar"), _without("milk")], True),
    *[(f"{word} {half}", [_word(word), _word(half)], True)
      for word, half in (("chicken", "fre"), ("שוקולד", "fre"), ("eggplant", "fre"), ("peanut", "fr"), ("peanut", "f"),
                         ("peanut", "fres"))],
    ("peanut fre bar", [_word("peanut"), _word("fre"), _word("bar")], True),       # a word follows: it is whole
    ("fre", [_word("fre")], True), ("peanut של fre", [_word("peanut"), _word("fre")], True),
    ("500 ml fre", [_size("500 ml", "500ml"), _word("fre")], True),
    # "there is no", in a search
    *[(f"חטיף {no} {inside}בוטנים", [_word("חטיף"), _without("בוטנים")], True)
      for no in THERE_IS_NO for inside in ("", *(f"{word} " for word in INSIDE))],
    ("אין תוספת סוכר", [_without("סוכר")], True), ("אין בו תוספת סוכר", [_without("סוכר")], True),
    ("אין בו", [_without("בו")], True), ("אין בו תוספת", [_without("תוספת")], True),
    ("ללא בו סוכר", [_without("בו"), _word("סוכר")], True),                       # after "there is no" alone
    ("אין", [_word("אין")], True), ("חטיף אין", [_word("חטיף"), _word("אין")], True),       # nothing follows it
    ("חטיף שאין בוטנים", [_word("חטיף"), _word("שאין"), _word("בוטנים", "וטנים")], True),
    ("אול אין חלב", [_word("אול"), _word("אין"), _word("חלב")], True),             # the brands
    ("קליק אין חלב", [_word("קליק"), _word("אין"), _word("חלב")], True),
    ("בילד אין חלב", [_word("בילד", "ילד"), _word("אין"), _word("חלב")], True),
    ("אול אין אין בוטנים", [_word("אול"), _word("אין"), _without("בוטנים")], True),
    ("אין אול בוטנים", [_without("אול"), _word("בוטנים", "וטנים")], True),
    ("ללא סוכר ואין בוטנים", [_without("סוכר"), _without("בוטנים")], True),        # "and" there names no second thing
    ("אין סוכר ובוטנים", [_without("סוכר"), _word("ובוטנים", "בוטנים")], False),
    # a second thing with no "without" of its own
    ("ללא גלוטן ובוטנים", [_without("גלוטן"), _word("ובוטנים", "בוטנים")], False),
    ("ללא גלוטן או סויה", [_without("גלוטן"), _word("או"), _word("סויה")], False),
    ("no gluten or soy", [_without("gluten"), _word("or"), _word("soy")], False),
    ("no gluten and soy", [_without("gluten"), _word("and"), _word("soy")], False),
    ("no gluten nor soy", [_without("gluten"), _word("nor"), _word("soy")], False),
    ("no gluten & soy", [_without("gluten"), _word("&"), _word("soy")], False),
    ("ללא סוכר חלב ואגוזים", [_without("סוכר"), _word("חלב"), _word("ואגוזים", "אגוזים")], False),
    ("ללא גלוטן וללא בוטנים", [_without("גלוטן"), _without("בוטנים")], True),
    ("ללא גלוטן ללא וניל", [_without("גלוטן"), _without("וניל")], True),           # its own "without"
    ("עוגה ללא וניל", [_word("עוגה"), _without("וניל")], True),                    # the thing itself is no second one
    ("ללא סוכר קילו וחצי", [_without("סוכר"), _size("קילו וחצי", "1.5kg")], True),
    ("שקדים ואגוזים ללא סוכר", [_word("שקדים"), _word("ואגוזים", "אגוזים"), _without("סוכר")], True),   # none later
    ("ללא סוכר ואגוזים ללא מלח", [_without("סוכר"), _word("ואגוזים", "אגוזים"), _without("מלח")], False),
    ("peanut and gluten free", [_word("peanut"), _word("and"), _without("gluten")], False),   # before "free" too
    ("gluten free bread and butter", [_without("gluten"), _word("bread"), _word("and"), _word("butter")], False),
    ("peanut-free and gluten-free bar", [_without("peanut"), _word("and"), _without("gluten"), _word("bar")], False),
    ("milk and gluten-free", [_word("milk"), _word("and"), _without("gluten")], False),
    # a word that names more than one thing
    ("ללא גלוטן, בוטנים", [_without("גלוטן,"), _word("בוטנים", "וטנים")], False),
    ("ללא גלוטן/בוטנים", [_without("גלוטן/בוטנים")], False),
    *[(f"no gluten nuts{mark}soy", [_without("gluten"), _word(f"nuts{mark}soy")], False) for mark in MARKS],
    ("bread, gluten free", [_word("bread,"), _without("gluten")], False),
    ("peanut/soy-free bar", [_without("peanut/soy"), _word("bar")], False),
    ("ללא גלוטן ללא חלב/סויה", [_without("גלוטן"), _without("חלב/סויה")], False),
    ("לחם, עוגה ללא גלוטן", [_word("לחם,", "חם,"), _word("עוגה"), _without("גלוטן")], True),    # none later
    ("bread/butter", [_word("bread/butter")], True),
    ("bread and butter", [_word("bread"), _word("and"), _word("butter")], True),   # nothing ruled out
]


def parsed(search):
    """`parse`'s answer as the script's JSON has it."""
    return json.loads(json.dumps(asdict(parse(_words(search)))))


@pytest.mark.parametrize("search, parts, adds", PART_CASES, ids=[search for search, _, _ in PART_CASES])
def test_a_searchs_parts(search, parts, adds):
    found = parsed(search)
    assert (found["parts"], found["adds"]) == (parts, adds)


# what a search says a product must be without

STARTS = (*(start for row in WORDS["things"] for start in row["starts"]), *WORDS["diet_things"],
          *WORDS["second_things"], *WORDS["things_whole"], *WORDS["spelled_whole"])


def _on_the_way(typed):
    """Every food of the table that a word still being typed may become."""
    return {start for start in STARTS if start.startswith(typed)}


# (a search, the things a product must be without). None: every food of the table is among them.
THING_CASES = [
    # what a "without" names, and nothing for a search that names none
    ("ללא סוכר", {"סוכר"}), ("שוקולד מריר", set()), ("סויה או שקדים", set()), ("milk and nuts", set()),
    ("ללא סוכר שקדים", {"סוכר"}),                                      # a flavour: nothing joins it to the sugar
    ("ללא סוכר וללא סויה", {"סוכר", "סויה"}), ("no sugar no soy", {"sugar", "soy"}),
    ("no sugar nor honey", {"sugar", "honey"}),                        # as "or" does, for a food off the list too
    ("without sugar and without soy almond drink", {"sugar", "soy"}),  # each has its own "without": almond is a flavour
    ("sugar free and gluten free almond cookies", {"sugar", "gluten"}),
    ("sugar-free or gluten-free almond bar", {"sugar", "gluten"}),
    ("almond drink no sugar gluten free", {"sugar", "gluten"}),
    ("ללא סוכר או ללא סויה שקדים", {"סוכר", "סויה"}),
    # after "or", whatever the word is
    *[(f"ללא סוכר {joint} סויה", {"סוכר", "סויה"}) for joint in ("או", "or", "nor", "ו/או", "and/or", "או,")],
    ("no sugar or soy", {"sugar", "soy"}), ("ללא sugar או soy", {"sugar", "soy"}),
    ("no סוכר or סויה", {"סוכר", "סויה"}),
    ("משקה ללא סוכר או סויה קר", {"סוכר", "סויה"}), ("ללא סוכר או וניל", {"סוכר", "וניל"}),
    ("ללא סוכר או דבש נוזלי", {"סוכר", "דבש"}), ("ללא סוכר או לשקדים", {"סוכר", "לשקדים", "שקדים"}),
    ("ללא סוכר או תוספת מלח", {"סוכר", "מלח"}), ("no salt or added sugar", {"salt", "sugar"}),
    ("ללא סוכר או חלבון", {"סוכר", "חלבון"}),                          # protein is itself, and no milk
    # and the word before it, which a "free" after it may be about too
    ("honey or gluten free", {"honey", "gluten"}), ("gluten free or soy", {"gluten", "soy"}),
    ("ללא סוכר דבש או סויה", {"סוכר", "דבש", "סויה"}),
    ("or soy sugar free bar", {"soy", "sugar"}), ("or sugar free almond bar", {"sugar"}),    # none stands before it
    # after "and", a comma or another mark, only what the table knows
    ("ללא סוכר ושקדים", {"סוכר", "שקדים"}), ("ללא סוכר ומלח", {"סוכר", "מלח"}),
    ("no sugar and salt", {"sugar", "salt"}),
    ("נטול לקטוז וניל", {"לקטוז"}), ("no sugar and vanilla", {"sugar"}), ("ללא סוכר וחלבון", {"סוכר"}),
    ("ללא גלוטן ולחיטה", {"גלוטן", "חיטה"}),                           # two letters attached
    *[(f"no sugar{mark} soy", {"sugar", "soy"}) for mark in MARKS],
    *[(f"no sugar{mark}soy", {"sugar", "soy"}) for mark in MARKS], ("ללא חלב/סויה", {"חלב", "סויה"}),
    ("gluten/soy-free", {"gluten", "soy"}),                            # one word is a whole search
    ("no gluten nuts/soy", {"gluten", "nuts", "soy"}), ("ללא סוכר, וניל", {"סוכר"}),
    ("peanut/soy-free bar", {"peanut", "soy"}), ("almonds, sugar free", {"almonds", "sugar"}),
    ("peanut and gluten free", {"peanut", "gluten"}), ("ללא סוכר וקמח-שקדים", {"סוכר", "שקדים"}),
    ("no peanut-soy", {"peanut-soy", "peanut", "soy"}), ("ללא הסוכר", {"הסוכר", "סוכר"}),      # in the thing's word
    ("בוטנים ושקדים-free", {"בוטנים", "ושקדים", "שקדים"}), ("ללא & וניל", {"&"}),
    # a list of more than two, joined between any two of its words
    ("without sugar, milk or soy", {"sugar", "milk", "soy"}), ("ללא סוכר, חלב או סויה", {"סוכר", "חלב", "סויה"}),
    ("ללא סוכר חלב או סויה", {"סוכר", "חלב", "סויה"}), ("ללא סוכר או חלב סויה", {"סוכר", "חלב", "סויה"}),
    ("no sugar, milk, soy bar", {"sugar", "milk", "soy"}), ("ללא גלוטן שקדים ודבש", {"גלוטן", "שקדים"}),
    ("ללא סוכר ואגוזים ללא מלח", {"סוכר", "אגוזים", "מלח"}),
    ("ללא סוכר בטעם שקדים ודבש", {"סוכר", "שקדים"}),
    # what stands before the first "without" is what the shopper wants
    ("שקדים ואגוזים ללא סוכר", {"סוכר"}), ("סויה או שקדים ללא סוכר", {"סוכר"}), ("חלב, סויה ללא סוכר", {"סוכר"}),
    ("ללא סוכר קילו וחצי שקדים", {"סוכר"}),                            # "and a half" joins nothing
    # fish as a whole word, with one letter that attaches or two
    ("ללא סוכר ודג קפוא", {"סוכר", FISH}), ("ללא סוכר או לדג", {"סוכר", "לדג", FISH}),
    ("ללא גלוטן ומדג", {"גלוטן", FISH}),
    ("ללא סוכר ודגנים", {"סוכר"}),
    # the last word may be half typed: it counts as every food it may become
    ("ללא סוכר או ס", {"סוכר", "ס", *_on_the_way("ס")}), ("no sugar or s", {"sugar", "s", *_on_the_way("s")}),
    ("no sugar and p", {"sugar", *_on_the_way("p")}), ("ללא סוכר ושק", {"סוכר", *_on_the_way("שק")}),
    ("ללא סוכר ושוק", {"סוכר"}), ("no sugar and v", {"sugar"}),
    ("ללא סוכר וללא ס", {"סוכר", "ס", *_on_the_way("ס")}), ("no gluten no coco", {"gluten", "coco", "coconut"}),
    ("ללא גלוטן/ב", {"גלוטן", "ב", *_on_the_way("ב")}), ("ללא סוכר ו-ש", {"סוכר", *_on_the_way("ש")}),
    ("ללא סוכר ודג", {"סוכר", FISH, *_on_the_way(FISH)}),
    ("no salt and pea soup", {"salt"}),                                # it is whole when another word follows,
    ("no sugar no gluten bar", {"sugar", "gluten"}), ("no sugar or soy bar", {"sugar", "soy"}),     # and no barley
    ("ללא סו", {"סו"}),                                                # the first thing alone is read as before
    # a joining word, or "added", with nothing after it yet: any food may come
    *[(f"ללא סוכר{joint}", None) for joint in (" או", " ו", ",", " ו/או", " /", " או תוס", " או תוספת")],
    *[(f"no sugar{joint}", None) for joint in (" or", " nor", " and", ",", " or added", " or ad", " no added")],
    ("gluten free or", None), ("ללא &", None),
    ("ללא סוכר וללא", None), ("no sugar no", None), ("gluten free without", None),        # a second "without" too,
    ("ללא סוכר ,ללא", None), ("ללא סוכר ,אין", None),                                     # after a mark as well,
    ("no sugar or/without soy bar", {"sugar", "soy"}), ("ללא סוכר או/אין סויה רכה", {"סוכר", "סויה"}),    # and no thing
    # so is a joining word half typed, but only right after what a "without" names
    *[(f"no sugar {half}", None) for half in ("a", "an", "o", "n")], ("ללא סוכר א", None), ("sugar free o", None),
    ("ללא סוכר אור", {"סוכר"}), ("no sugar vitamin a", {"sugar"}), ("oat a no sugar", {"sugar"}),
    ("קולה ללא סוכר 1.5 ל", {"סוכר"}),
    # so is a second "without" half typed, wherever it stands
    *[(f"ללא סוכר רך {half}", None) for half in dict.fromkeys(
        word[:end] for word in (*BEFORE_HEBREW, *BEFORE_ENGLISH, *THERE_IS_NO) for end in range(1, len(word) + 1))],
    ("sugar free with", None), ("sugar free chocolate witho", None), ("no sugar with", None), ("ללא סוכר בל", None),
    ("ללא סוכר נט", None), ("ללא סוכר שוקולד לל", None), ("sugar-free chocolate w", None), ("אין סוכר רך אי", None),
    ("no sugar, witho", None), ("ללא סוכר ,בל", None), ("no sugar bar/witho", None), ("no sugar and witho", None),
    ("ללא סוכר ו בל", None), ("ללא סוכר או בל", None),
    ("chocolate with", set()), ("sugar free with jam", {"sugar"}), ("sugar free with j", {"sugar"}),
    ("sugar free with n", None),                                       # "with no" may come
    ("ללא סוכר בלו", {"סוכר"}), ("no sugar wine", {"sugar"}), ("sugar free nothing", {"sugar"}),
    ("sugar free with cocoa", {"sugar"}), ("ללא סוכר בל קקאו", {"סוכר"}),       # a word follows: it is whole
    ("no sugar 2 l", {"sugar"}), ("ללא סוכר חצי ל", {"סוכר"}),         # a litre
    ("חלב בלי", set()),
    # "free" after a Hebrew food
    ("בוטנים free", {"בוטנים"}), ("חטיף ושקדים free", {"ושקדים", "שקדים"}), ("שוקולד free", set()),
    ("חמאה free", {"חמאה"}), ("eggs, free", {"eggs"}), ("eggs, free r", {"eggs"}),
    ("egg free r", {"egg"}), ("egg free range", set()), ("egg fre", {"egg"}),
    ("butter and gluten fre", {"butter", "gluten"}),
    ("גלוטן ושקדים free", {"גלוטן", "ושקדים", "שקדים"}),
    ("גלוטן ו חמאה free", {"גלוטן", "חמאה"}), ("גלוטן וחמאה free", {"גלוטן", "וחמאה", "חמאה"}),
    # "there is no"
    ("אין בוטנים", {"בוטנים"}), ("אין בו בוטנים", {"בוטנים"}), ("אול אין בוטנים", set()),
    ("ללא סוכר ואין בו סויה", {"סוכר", "סויה"}), ("ללא סוכר אול אין", {"סוכר"}),
    ("אין סוכר או סויה", {"סוכר", "סויה"}), ("אין סוכר ושקדים", {"סוכר", "שקדים"}),
    *[(f"ללא סוכר {no}", None) for no in THERE_IS_NO],                 # nothing after it yet: any food may come,
    *[(f"ללא סוכר אין {inside}", None) for inside in ("ב", *INSIDE)],  # nor after "in it", half typed or whole
    ("אין סוכר אין ב", None), ("אין ב", {"ב"}), ("אין בו", {"בו"}),    # the first thing alone is read as before
    ("ללא סוכר אין בו ש", {"סוכר", "ש", *_on_the_way("ש")}),
    ("ללא סוכר וללא בו", {"סוכר", "בו", *_on_the_way("בו")}),
    ("ללא סוכר אול אין ק", {"סוכר"}), ("ללא סוכר אול אין ובה", {"סוכר"}),
    # butter, cheese, cream and yogurt, in a list
    *[(f"ללא מלח {joined}{word} רך", {"מלח", word}) for word in DAIRY for joined in ("ו", "ו ")],
    *[(f"ללא מלח {word} רך", {"מלח"}) for word in DAIRY],              # a flavour, as any food nothing joins
    ("ללא סוכר, חמאה או סויה", {"סוכר", "חמאה", "סויה"}), ("ללא סוכר גבינה ודבש", {"סוכר", "גבינה"}),
    ("חמאה ושמנת ללא סוכר", {"סוכר"}), ("cream and sugar free", {"cream", "sugar"}),
    # but a comma or a semicolon alone between one and the "free" after it leaves it what the shopper wants
    *[(f"{word} cookies{mark} gluten free", {"gluten", *(() if mark in ",;" else (word,))})
      for word in ("butter", "חמאה", "גבינה") for mark in MARKS],
    *[(f"butter {mark} gluten free", {"butter", "gluten"}) for mark in "/+&"],
    # unless a "free" of its own follows it, whatever is glued to it
    *[(f"{word} free, {thing} free", {word, thing}) for word in DAIRY for thing in ("gluten", "גלוטן")],
    *[(f"{word}-free, {thing}-free", {word, thing}) for word in DAIRY for thing in ("gluten", "גלוטן")],
    ("butter ,free, gluten free", {"butter", "gluten"}), ("butter free; gluten free", {"butter", "gluten"}),
    ("cream cookies, butter free, gluten free", {"butter", "gluten"}),
    ("butter, gluten free", {"gluten"}), ("butter cookies, gluten-free", {"gluten"}),
    ("Carmit mini butter cookies, gluten free", {"gluten"}),
    ("Crunchy nougat cream filled cereal, gluten free", {"gluten"}),
    ("עוגיות חמאה, גלוטן free", {"גלוטן"}), ("butter/cream cookies, gluten free", {"butter", "gluten"}),
    ("butter cookies, gluten free and sugar free", {"gluten", "sugar"}),
    ("cookies and cream, gluten free", {"gluten"}),
    ("cheese snack, no sugar and gluten free", {"sugar", "gluten"}),
    ("butter cookies gluten free and nuts bar", {"gluten", "nuts"}),
    *[(f"butter, milk {joint} gluten free", {"butter", "milk", "gluten"}) for joint in ("and", "or", "nor", "ו", "או")],
    ("butter, honey and gluten free", {"butter", "gluten"}), ("butter and honey, gluten free", {"butter", "gluten"}),
    ("חמאה, חלב וגלוטן free", {"חמאה", "חלב", "וגלוטן", "גלוטן"}), ("butter, and gluten free", {"butter", "gluten"}),
    ("almond cookies, gluten free", {"almond", "gluten"}),             # a food to avoid counts, whatever joins it
    ("butter almond cookies, gluten free", {"almond", "gluten"}),
    ("gluten free , butter bar", {"gluten", "butter"}),                # and all four after the first "without"
    ("sugar free butter cookies, gluten free", {"sugar", "butter", "gluten"}),
    ("no sugar, butter cookies, gluten free", {"sugar", "butter", "gluten"}), ("ללא סוכר, חמאה רכה", {"סוכר", "חמאה"}),
    ("no sugar and sour cream chips", {"sugar", "cream"}), ("no sugar and ice cream bar", {"sugar", "cream"}),
    ("no sugar and cream cheese dip", {"sugar", "cream", "cheese"}),
    ("no sugar and peanut butter bar", {"sugar", "peanut", "butter"}),
    *[(f"no sugar and {word} bar", {"sugar", word}) for word in ("creamy", "buttermilk", "butternut", "cheesecake")],
    ("ללא סוכר ושמן זית", {"סוכר"}), ("ללא סוכר ושמניות טריות", {"סוכר"}),     # oil, and rolls: no cream
    ("ללא סוכר ושמן", {"סוכר", "שמנת", "שמנית"}), ("no sugar and cre", {"sugar", "cream"}),    # or cream, half typed
    ("ללא סוכר וללא חמ", {"סוכר", "חמ", "חמאה", "חמאת"}),
    # a food as some labels spell it
    *[(f"ללא מלח ו{word} רך", {"מלח", word}) for word in MISSPELLED],
    ("ללא מלח ופסטו טרי", {"מלח"}), ("ללא מלח ופסטו", {"מלח", "פסטוק", "פסטוקי", "פסטוקים"}),   # pesto, or half typed
    ("ללא מלח בצימוקים ודבש", {"מלח"}), ("ללא מלח וקופסה", {"מלח"}),
]


@pytest.mark.parametrize("search, things", THING_CASES, ids=[search for search, _ in THING_CASES])
def test_what_a_product_must_be_without(search, things):
    found = parse(_words(search)).things
    assert len(found) == len(set(found)), "each once"
    assert set(STARTS) <= set(found) if things is None else set(found) == {normalize(thing) for thing in things}


# who may say "without"

def _made(published, shown="", model=()):
    """A product's word entry as `shopper.wordindex.entry` files it: its published names, the English name the site
    shows ("" for none) and the model's other names, which are searched and not shown."""
    names = dict(zip((column.key for column in COLUMNS), published))
    item = Covered(code="7290000000017", title=max(published, key=len), names=names, size=None,
                   first_covered=date(2026, 10, 1), last_wide={})
    return entry(item, Extra(shown, (shown, *model)))


# (a product, the thing, whether a name of it says it is without the thing)
FIT_CASES = [(_made(published, shown, model), normalize(thing), fits) for published, shown, model, thing, fits in [
    # a chain's name says it (a name that ends in the thing is cut there too, so most here go on after it)
    (["עוגיות ללא סוכר"], "", (), "סוכר", True),
    (["עוגיות ללא סוכר"], "", (), "sugar", True),
    (["עוגיות ללא סוכר"], "", (), "מלח", False),
    (["ממרח ללא תוספת סוכר"], "", (), "סוכר", True),
    (["ממרח ללא תוספת סוכר"], "", (), "תוספת", True),
    (["מרק ללא ביצה"], "", (), "ביצים", True),                           # the thing's row, not the thing alone
    (["ברנפלקס לת סוכר"], "", (), "סוכר", True),
    (["ברנפלקס לת סוכר 500"], "", (), "סוכר", True),
    (["חזה עוף ללא עור"], "", (), "עור", True),                          # a thing with no row
    (["חזה עוף ללא עצם"], "", (), "עור", False),
    (["חטיף ללא תמרים סוכר"], "", (), "סוכר", False),                    # only "added" stands between
    (["חטיף ללא_סוכר"], "", (), "סוכר", True),                           # cut as the index cuts
    (["חטיף קוקוס עם בוטנים ללא גלוטן"], "", (), "בוטנים", False),
    (["עוגיות ללא", "סוכר חום"], "", (), "סוכר", False),                 # two names never say it between them
    (["חטיף ללא גלוטן", "חטיף בוטנים"], "", (), "gluten", True),         # one of a product's names is enough
    (["חטיף קוקוס ארוך מאוד", "חטיף ללא גלוטן 40"], "", (), "gluten", True),
    *[([f"מוצר {said} סוכר 40"], "", (), "סוכר", True)
      for said in (*BEFORE_HEBREW, *BEFORE_ENGLISH, "non", "ללת", "לת")],
    *[([f"מוצר ללא {added} סוכר 40"], "", (), "סוכר", True) for added in ADDED],
    # a lone lamed, and a litre
    (["חטיף ל סוכר"], "", (), "סוכר", True),
    (["ל סוכר 250"], "", (), "סוכר", True),
    (["משקה 1ל סויה"], "", (), "סויה", False),
    (["משקה 1 ל סויה"], "", (), "סויה", False),
    (["משקה ½ל סויה"], "", (), "סויה", False),                           # a digit by the index's own test
    (["חצי ל' חלב 3%"], "", (), "חלב", False),                           # half a litre
    *[([f"משקה {part} ל סויה"], "", (), "סויה", False) for part in ("חצי", "רבע", "half", "quarter", "ליטר וחצי")],
    # the second thing one "without" rules out
    *[([f"מוצר ללא שמרים ו{hebrew} 40"], "", (), hebrew, hebrew in CARRIED) for hebrew, _, _ in THINGS],
    *[([f"Product no yeast and {english} 40"], "", (), english, english in CARRIED)
      for _, names, _ in THINGS for english in names],
    (["גרנולה ללא סוכר ואגוזים"], "", (), "אגוזים", False),
    (["Biscuits no added sugar and milk chocolate"], "", (), "milk", False),
    (["חלב נטול לקטוז וויטמינים"], "", (), "ויטמינים", False),           # a thing with no row
    (["Ketchup no added sugar and salt"], "", (), "salt", True),
    (["ממרח ללא תוספת סוכר ומלח"], "", (), "מלח", True),
    (["ממרח ללא סוכר ומלח"], "", (), "מלח", True),
    (["ממרח ללא סוכר מלח"], "", (), "מלח", False),
    (["זיתים ללא סוכר במלח"], "", (), "מלח", False),                     # in salt, not without it
    (["ממרח סוכר ומלח"], "", (), "מלח", False),
    (["ממרח ללא סוכר דבש ומלח"], "", (), "מלח", False),
    (["Spread no sugar and salt"], "", (), "salt", True),
    (["Spread no added sugar and salt"], "", (), "salt", True),
    (["Spread no sugar and honey salt"], "", (), "salt", False),
    (["Spread no sugar with salt"], "", (), "salt", False),
    # the short forms
    (['קטשופ ללת"ס ומלח'], "", (), "מלח", True),
    (['קטשופ ללת"ס מלח'], "", (), "מלח", False),
    (['קטשופ ללת"ס וחלב'], "", (), "חלב", False),
    (["קטשופ zero ומלח"], "", (), "מלח", False),                         # a Hebrew short form only
    (['עוגיות ללת"ס250'], "", (), "סוכר", True),
    (["לחמניות ל.ג 3*120גר"], "", (), "גלוטן", True),
    (["לחמניות ל.ב 3*120גר"], "", (), "גלוטן", False),
    (["קינואה100ל.ג"], "", (), "גלוטן", True),                           # right after digits too: no litre of ג
    (["קולה זירו ומלח"], "", (), "מלח", False),                          # only a short form of "ללא" rules out two
    (["קולה זירו"], "", (), "סוכר", True),
    (["קולה זירו"], "", (), "גלוטן", False),                             # another thing's short form
    *[([f"מוצר {short} 40"], "", (), hebrew, True) for hebrew, _, shorts in THINGS for short in shorts],
    # one of two letters is no last run: the name may be cut inside a word ("לגבר")
    (["שמפו קול לג"], "", (), "גלוטן", False),
    (['קמח ל"ג 500'], "", (), "גלוטן", True),
    *[([f"מוצר {short}"], "", (), hebrew, short not in ('ל"ג', 'ל"ס'))
      for hebrew, _, shorts in THINGS for short in shorts],
    (["לחמניות ל.ג"], "", (), "גלוטן", True),                            # with its point, it is itself
    (["פסטה ל. גלוטן 500"], "", (), "גלוטן", True),
    # a lamed after "מ" is a millilitre
    (["משקה 250 מ.ל סויה"], "", (), "סויה", False),
    (["משקה מ.ל סויה"], "", (), "סויה", False),
    (["משקה 250 מ.ל ג 6"], "", (), "גלוטן", False),                      # nor the first letter of a short form
    # "free"
    (["Milk chocolate sugar free"], "", (), "sugar", True),
    (["Milk chocolate sugar free"], "", (), "milk", False),
    (["Free sugar"], "", (), "sugar", False),
    (["ביצים"], "Large eggs free range 12", (), "egg", False),
    (["משקה חלב"], "Milk drink, milk free from lactose", (), "milk", False),
    *[(["מוצר"], f"Sugar free {word} product", (), "sugar", False) for word in FREE_OTHERWISE],
    # only after an English word: in a Hebrew name it is a brand
    (["חטיף שקד+פיסטוק FREE"], "", (), "פיסטוק", False),
    (["חטיף סוכר FREE 40"], "", (), "סוכר", False),
    (["חטיף סוכר FREE 40"], "Sugar free bar", (), "סוכר", True),
    (["חטיף b12 free 40"], "", (), "12", False),                         # nor after a number
    # fish as a whole word is no start of cereals, nor what a cut name may go on to
    (["מזון לכלבים ללא דגנים 2"], "", (), FISH, False),
    (["מרק ללא דג 40"], "", (), FISH, True),
    (["קמח ללא דג"], "", (), FISH, False),
    # "אין" says nothing in a name: it is the brands' "In"
    (["אול אין בוטנים קרמל 60גר"], "All In peanut caramel protein bar", (), "בוטנים", False),
    (["חטיף קליק אין חלב 38"], "", (), "חלב", False), (["חטיף ואין בו חלב 38"], "", (), "חלב", False),
    # a label's own spelling: lactose's says it, and none is what a cut name may be cut from
    (["חלב נטול לקטז 2%"], "", (), "lactose", True), (["חלב ללא לקט"], "", (), "לקטוז", True),
    (["חלב דל לקטז 2%"], "Lactose free milk", (), "לקטוז", False),
    (["פיתות ללא גולטן 4"], "", (), "גולטן", True), (["חטיף ללא פסטוק 40"], "", (), "פסטוק", True),
    (["קפסולות נטול קופאין"], "", (), "קופאין", True), (["רוטב ללא פסטו 40"], "", (), "פסטוק", False),
    *[([f"מוצר ללא {cut}"], "", (), thing, False) for cut, thing in (
        ("בטן", "בוטנים"), ("גול", "גלוטן"), ("קופ", "קפאין"), ("בצי", "ביצים"), ("אגז", "אגוזים"))],
    # a word that starts as the thing does and is another
    (["משקה חלבון ללא סוכרלוז"], "", (), "סוכר", False),
    (["עוגה ללא חלבון"], "", (), "חלב", False),
    (["אבקה ללא חלבון"], "", (), "חלבון", True),
    (["פסטה"], "Pasta without eggplant", (), "egg", False),
    (["פסטה"], "Egg free pasta", (), "eggplant", False),                 # it has no row
    (["פסטה"], "Eggplant free pasta", (), "egg", False),
    (["ממרח ללא מלח וסוכריות 40"], "", (), "סוכר", False),
    (["ממרח ללא סוכר וחלבון 40"], "", (), "חלבון", False),               # no row, so "and" carries nothing to it
    (["מוצר ללא סוכריות"], "", (), "סוכר", False),
    (["עוגיות ללא תוספת סוכרים"], "", (), "סוכר", True),                  # the plural is the thing
    (["עוגיות ללא סוכר"], "", (), "סוכרים", True),
    (["עוגיות ללא סוכר 40"], "", (), "סוכרים", True),
    *[([f"מוצר ללא {other} 40"], "", (), thing, False) for other, thing in OTHERS],
    *[([f"מוצר ללא {other} 40"], "", (), other, True) for other, _ in OTHERS],
    # a name that ends in more than the thing's start may be cut inside such a word
    (["עוגה ללא חלבו"], "", (), "חלב", False),
    (["משקה ללא סוכרל"], "", (), "סוכר", False),
    (["פסטה"], "Pasta without eggp", (), "egg", False),
    (["עוגה ללא מלח וסוכרל"], "", (), "סוכר", False),
    (["משקה דל סוכרל"], "Sugar free drink", (), "סוכר", False),          # in doubt, low in the thing
    (["עוגה ללא חלב"], "", (), "חלב", True),                             # the start itself is the thing
    (["משקה ללא סוכר"], "", (), "סוכר", True),
    (["עוגה ללא מלח וסוכר"], "", (), "סוכר", True),
    (["עוגה ללא חלבו 250"], "", (), "חלב", True),                        # not the last: not cut there
    (["עוגה ללא חלבו"], "", (), "חלבון", False),                         # a thing with no row, cut
    # each thing in both languages
    *[([f"מוצר ללא {hebrew} 40"], "", (), english, True) for hebrew, names, _ in THINGS for english in names],
    *[(["מוצר"], f"No {english} product", (), hebrew, True) for hebrew, names, _ in THINGS for english in names],
    # a thing half typed
    (["לחם ללא גלוטן"], "", (), "glut", True),                           # four characters find the row
    (["לחם ללא גלוטן"], "", (), "glu", False),
    (["Soup no glutamate"], "", (), "glut", True),                       # the thing itself, beside its row's starts
    # a chain's name cut at "without", with letters of the thing left
    (["לחם ללא גלו"], "", (), "גלוטן", True),
    (["לחם ללא גל"], "", (), "גלוטן", False),                            # two letters
    (["ממרח ללא תוספת סוכ"], "", (), "סוכר", True),
    (["מקלות שומשום ללא שומ"], "", (), "שומשום", False),                 # not alone for a thing with no row
    (["מקלות שומשום ללא שומ"], "Sesame sticks", ("מקלות ללא שומשום",), "שומשום", True),
    (["עוגיות ללא גלוטן ללא סוכ"], "", (), "סוכר", True),                # the last "without" is the cut one
    (["לחם גלו"], "", (), "גלוטן", False),
    (["לחם ללא גלו 250"], "", (), "גלוטן", False),                       # the name goes on
    (["לחם ללא סוכ"], "", (), "גלוטן", False),                           # letters of another thing
    (["זיתים ללא ג"], "", (), "גלוטן", False),
    # the English name the site shows
    (["לחמניות"], "Gluten free buns", (), "גלוטן", True),
    (["לחמניות"], "Buns", ("Gluten free buns",), "גלוטן", False),        # only a shown name says it alone
    (["חטיף שוקולד"], "Sugar free milk chocolate", (), "milk", False),
    (["חטיף שוקולד"], "Sugar free milk chocolate", (), "sugar", True),
    (["בירה"], "Non-alcoholic beer", (), "אלכוהול", True),
    (["קפה"], "Decaf coffee", (), "קפאין", True),
    # a name held back vouches for nothing
    (["חלב מועשר"], "", ("חלב ללא לקטוז",), "לקטוז", False),
    (["חלב מועשר ללא לק"], "", ("חלב ללא לקטוז",), "לקטוז", False),
    # a chain's name cut at "without" with a letter of the thing left, and what a name of the model's says
    (["טורטיה תירס ללא ג"], "Corn tortillas", ("טורטיה ללא גלוטן",), "גלוטן", True),
    (["עוגיות מזרחיות ללא ג"], "Oriental cookies", ("עוגיות מזרחיות ללא גלוטן",), "גלוטן", True),
    (["ממרח ללא תוספת ס"], "Spread", ("ממרח ללא סוכר",), "סוכר", True),
    (["טורטיה תירס ללא ג"], "Corn tortillas", ("טורטיה",), "גלוטן", False),
    # with none left, a hidden name of the model's is a guess: only the shown English says it
    (["טורטיה תירס ללא"], "Corn tortillas", ("טורטיה ללא גלוטן",), "גלוטן", False),
    *[(["עוגיות שוקוציפס ללא"], "Chocolate chip cookies", ("עוגיות ללא גלוטן", "עוגיות ללא סוכר"), thing, False)
      for thing in ("גלוטן", "סוכר")],
    (["קיקומן רוטב סויה ללא"], "Kikkoman soy sauce", ("רוטב סויה ללא גלוטן",), "גלוטן", False),
    (["רסק תפוחי עץ ללא תוס"], "Apple puree", ("רסק תפוחי עץ ללא תוספת סוכר",), "סוכר", False),
    (["לחמניות ללא"], "Gluten free buns", (), "גלוטן", True),
    (["פירורי לחם 250"], "Brilly breadcrumbs", ("פירורי לחם ללא גלוטן",), "גלוטן", False),   # not cut
    (["עוגיות ללא ג"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False),  # cut at another thing
    (["עוגיות ללא ס 250"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False),
    (["עוגיות שוקולד", "עוגיות ללא ס"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", True),
    (["עוגיות ללא ס", "עוגיות שוקולד"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", True),
    *[([f"עוגיות {cut}{left}"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", left != "")
      for cut in (*BEFORE_HEBREW, "ללת", "לת", *(f"ללא {added}" for added in ADDED)) for left in ("", " ס")],
    *[([f"עוגיות {word} סו"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False)
      for word in (*BEFORE_ENGLISH, "non", "ל")],
    # low in the thing is not without it, whatever the model wrote
    (["חלב דל לקטוז 2%"], "Milk 2% lactose free", (), "לקטוז", False),
    (["חלב דל לקטוז 2%"], "Milk 2% lactose free", (), "lactose", False),
    (["חלב דל שומן"], "Lactose free low fat milk", (), "לקטוז", True),   # low in another thing
    (["חלב דל ומועשר לקטוז"], "Lactose free milk", (), "לקטוז", True),   # not right before it
    (["חלב", "חלב דל לקטוז"], "Lactose free milk", (), "לקטוז", False),  # any of the chains' names
    (["חלב דל לקטוז ללא לק"], "Milk", ("חלב ללא לקטוז",), "לקטוז", False),
    (["חלב דל לקטוז", "חלב ללא לקטוז 2%"], "Milk", (), "לקטוז", True),   # a chain's own "without" comes first
    (["חלב דל לקטוז", "חלב ללא לקט"], "", (), "לקטוז", True),            # and so do three letters left of the thing
    (["גבינה דלת חלבון"], "Milk free cheese", (), "חלב", True),          # low in a word that only starts as it does
    (["חלב"], "Lactose free milk", ("חלב דל לקטוז",), "לקטוז", True),    # the model's "low" counts for nothing
    *[([f"מוצר {low} סוכר"], "Sugar free product", (), "סוכר", False) for low in LOW],
    *[([f"מוצר {word} סוכר"], "Sugar free product", (), "סוכר", True) for word in ("דלי", "דלות")],   # `takes_near`'s
]]


@pytest.mark.parametrize("product, thing, fits", FIT_CASES,
                         ids=[f"{thing} | {' | '.join(item[4:])}" for item, thing, _ in FIT_CASES])
def test_who_may_say_without(product, thing, fits):
    assert fits_without(product, thing) is fits


def test_a_product_with_no_word_entry_is_judged_by_its_published_names():
    """Today's entry in the word layout (`shopper.wordindex.as_word_entry`): every name published, no English."""
    assert fits_without(["7290000000017", "לחם ללא גלוטן", "", 1, "לחמ ללא גלוטנ"], "gluten")
    assert not fits_without(["7290000000017", "לחם", "", 1, "לחמ"], "gluten")


# the searches that get no near match

# (a search, whether it may have near matches). A thing to avoid is named by its own cases alone, since it stops near
# matches whatever else is typed.
NEAR_CASES = [
    ("שקיות זיפ לוק", True), ("מים מינרליים בבקבוק גדול", True), ("chocolate chip cookies", True),
    ("נוזל רצפות כחול גדול", True), ("flax chia wraps", True),
    *[(f"עוגיות שוקולד {word}", False) for word in (*BEFORE_HEBREW, *BEFORE_ENGLISH, "non", *LOW, *DIET)],
    *[(f"עוגיות {word} שוקולד", False) for word in ('לל"ג', 'ללת"ס')],                       # a start of "without"
    *[(f"עוגיות שוקולד {letter}כשר", False) for letter in "והלבשמכ"],                         # one attached letter
    ("עוגיות שוקולד תכשר", True), ("עוגיות שוקולד שהכשר", True),                             # another letter; two
    # a thing to avoid, whatever the search says of it
    *[(f"מוצר {word} גדול", False) for word in (*AVOIDED, FISH)],
    *[(f"חטיף {letter}בוטנים קראנצי", False) for letter in "והלבשמכ"], ("חטיף תבוטנים קראנצי", True),
    ("choco-peanut energy bar", False), ("doughnut energy bar", True),                       # a run in a word
    *[(f"מוצר {other} גדול", True) for other, _ in OTHERS], ("משקה בחלבון גדול", True),
    ("חטיף נקי מבוטנים", False), ("עוגיות נגד אגוזים", False), ("peanut safe chocolate bar", False),
    ("avoid milk chocolate", False), ("אבקת סוכר סוגת", False), ("עוגה בסוכר חום", False),
    ("שוקולד נגד לוז", False), ("שוקולד מלבד שקדים", False), ("chocolate withot almonds", False),
    ("חטיף שמבוטנים אפוי", False), ("חטיף ושמבוטנים אפוי", True),                            # two letters, not three
    *[(f"מרק {letter}{FISH} סמיך", False) for letter in "והלבשמכ"],
    (f"מרק שמ{FISH} סמיך", False), (f"מרק ושמ{FISH} סמיך", True),                            # nor as a start:
    *[(f"מוצר {word} גדול", True) for word in ("דגנים", "דגני", "דגש", "דגם", "אדג")],
    # nor are the words some spellings of a food only start as, or are the start of
    *[(f"מוצר {word} גדול", True)
      for word in ("פסטו", "לאגזמה", "אגזוז", "בצימוקים", "קוסם", "קופא", "מדגיש", "דגיגונים", "קיטור")],
    *[(f"מוצר {word} גדול", True) for word in DAIRY], ("מוצר בחמאה גדול", True),            # ruled out in a list alone
    ("עוגיות נגד שקדי", False), ("chocolate avoid hazel", False), ("chocolate avoid haz", True),      # half typed
    ("חטיף שמפיסט אפוי", False), ("דגני בוקר שוקו ילדים", True), ("שישיית מים 1.5 ליטר", True),
    # a diet
    ("חטיף לאלרגיים", False), ("גלידה לטבעונים", False), ("מטרנה רגישים שלב 1", False), ("עוגיות לפסח", False),
    ("לחם ובלי שמרים", False), ("יוגורט הדל פרי", False), ('לחם בלל"ג', False),
    ("additivefree cookies", False), ("freefrom cookies", False), ("yeast-free drink", False),   # "free" anywhere
    ("מטרנה היפואלרגנית שלב 1", False), ("hypoallergenic baby wipes", False),                 # and these
    ("seed-less bar", False), ("seedless bar", False), ("lesson book", True),                  # "less" at the end
    ("low-carb cookies", False), ("cookies (low) carb", False), ("non-wheat drink", False),    # a run in a word
    ("עוגיות (ללא) שמרים", False), ("עוגיות-לפסח", False), ("bio-vegan bar", False),
    *[(f"עוגיות {short} שוקולד", False) for _, _, shorts in THINGS for short in shorts],   # any row's short form,
    ('לחם ל"ג פרוס', False), ("לחם ל.ג פרוס", False), ("לחם ל.ל.ג פרוס", False),           # dotted too
    ('שוקולד מריר ל"ס', False),
    ("קולה zeros גדול", True), ("שקיות ל.ב גדולות", True),
    ("zero-cal cola can", False), ("ברנפלקס לת שמרים", False), ("ברנפלקס ל.ת שמרים", False),  # in a word; "לת" too
    ("קולה פחית וזירו", True), ("שקית שלת כחולה", True),                                    # as typed alone
    *[(f"עוגיות {word} שוקולד", False) for word in (*DIET_TYPED, *DIET_WORDS)],
    ("לחם מלא פרוס דק", True), ("שמן הלא נכון", True), ("עוגיות מאין שוקולד", True),         # as typed alone
    ("שוקולד וחסר שמרים", False), ("עוגיות הנקיות שוקולד", False),                           # a letter attached
    ("cookies w/o yeast", False), ("cookies w/cream box", True),
    *[(f"heineken {zero} beer", False) for zero in ZEROS],                                   # none of it at all,
    *[(f"heineken {some} beer", True) for some in ("500", "1.05", "1.0", "0.5", "10%", "100%")],     # and some
    ("מגב דליים כחול", True), ("blue paper notebook", True), ("קרטון קטון כחול", True),
    ("gf bread loaf", False), ("nondairy whipped cream", False),
    ("lowfat cheese slices", False), ('עוגיות שוקולד כשל"פ', False), ("cookies for pesach", False),
    ("keto bread loaf", False), ("חטיף דיאט שוקולד", False),
    ("chocolate bar vega", False), ("חטיף שוקולד טבעו", False), ("חטיף שוקולד לטבעו", False),  # on the way to one,
    ("chocolate bar kos", True), ("קרם פנים טבע", True), ("קרם פנים לטבע", True),               # from four characters
    ("baby wipes alle", False), ("chocolate bar glut", False), ("עוגיות שוקולד גלוט", False),
]


@pytest.mark.parametrize("search, near", NEAR_CASES, ids=[search for search, _ in NEAR_CASES])
def test_a_search_about_a_diet_gets_no_near_match(search, near):
    assert takes_near(_words(search)) is near


# the table

def _strings(value):
    if isinstance(value, str):
        return [value]
    if value is True:                                    # a thing's mark
        return []
    return [text for held in (value.values() if isinstance(value, dict) else value) for text in _strings(held)]


def test_the_table_is_normalised_json():
    assert [text for text in _strings(WORDS) if text != normalize(text)] == []
    assert json.loads(json.dumps(WORDS)) == WORDS


# the search

def _product(*published, shown="", model=(), size=None):
    """A product: its chains' names, the English name the site shows ("" for none), the model's other names, and its
    size."""
    return dict(zip((column.key for column in COLUMNS), published)), Extra(shown, (shown, *model)), size


@dataclass(frozen=True)
class Shelf:
    """Products as the site serves them."""
    codes: dict[str, str]        # a product's short name here -> its barcode
    entries: dict[str, list]     # the short name -> its word entry
    built: dict[str, bytes]      # the word index's files
    todays: dict[str, bytes]     # today's search pieces

    def today(self, typed):
        return today_lookup(self.todays.get, typed)

    def ask(self, typed):
        return search(self.built.get, typed, self.today(typed))

    def shown(self, answer):
        """The answer's products by their short names."""
        names = {code: name for name, code in self.codes.items()}
        return [names[item[0]] for item in answer.shown]


def _shelf(products, limit=PIECE_MAX):
    codes = {name: f"7292{number:09d}" for number, name in enumerate(products)}
    covered = {codes[name]: _item(codes[name], names, size) for name, (names, _, size) in products.items()}
    extra = {codes[name]: model for name, (_, model, _) in products.items()}
    return Shelf(codes, {name: entry(covered[code], extra[code]) for name, code in codes.items()},
                 dict(files(covered, extra, limit)), pieces(covered))


def _todays(built, typed, today):
    """The answer that is today's search and the word index's own, untouched."""
    found = lookup(built.get, typed, today)
    return Answer(found.shown, found.flagged, False, {}, found.read)


PANTRY = _shelf({
    "mayonnaise": _product("מיונז יוחננוף"),
    "sprite": _product("ספרייט פחית"),
    "sugar": _product("סוכר לבן", size=(Decimal("2000"), "gml")),
    "elite dark": _product("שוקולד עלית מריר"),
    "elite": _product("עלית שוקולד"),
    "banana juice": _product("מיץ בננה"),
    "nana juice": _product("מיץ ננה"),
    "mixed juice": _product("מיץ בננה ננה"),
})
# A search today's list has nothing for, what it finds, and the words it was found by.
PANTRY_SEARCHES = {
    "מיונז של יוחננוף": {"mayonnaise": "מיונז יוחננוף"},
    "ספרייט עם פחית": {"sprite": "ספרייט פחית"},
    "ספרייט בפחית": {"sprite": "ספרייט פחית"},
    "סוכר 2 קילו": {"sugar": "סוכר 2kg"},
    "2 kilo סוכר": {"sugar": "2kg סוכר"},
    "שוקולד של עלית": {"elite dark": "שוקולד עלית", "elite": "שוקולד עלית"},     # ranked by these words
    "מיץ של בננה": {"banana juice": "מיץ בננה", "nana juice": "מיץ ננה",        # each by the first form it holds
                    "mixed juice": "מיץ בננה"},
    "מיץ של נ": {"nana juice": "מיץ נ", "mixed juice": "מיץ נ"},                 # one character only filters
    "שוקולד של יוחננוף": {},                                                     # each word held, never together
    "מיונז של תלמה": {},                                                         # a word no product has
}
PANTRY_TODAYS = ("2 קילו", "קילו", "חצי ליטר", "2 קילו ליטר", "של", "של עם", "נ", "", "מ נ")


def test_a_small_word_an_attached_letter_and_a_size_word_find_the_product():
    for typed, found in PANTRY_SEARCHES.items():
        assert _todays(PANTRY.built, typed, PANTRY.today(typed)).shown == [], typed
        answer = PANTRY.ask(typed)
        assert PANTRY.shown(answer) == list(found), typed
        assert answer.shown == [PANTRY.entries[name] for name in found], typed
        assert answer.matched == {PANTRY.codes[name]: tuple(_words(by)) for name, by in found.items()}, typed
        assert (answer.flagged, answer.near) == (False, False), typed


def test_a_size_alone_is_todays():
    """And a search of small words alone, or of nothing the index files."""
    for typed in PANTRY_TODAYS:
        assert PANTRY.ask(typed) == _todays(PANTRY.built, typed, PANTRY.today(typed)), typed
    assert PANTRY.ask("2 קילו").shown == [] and PANTRY.ask("2kg").shown == [PANTRY.entries["sugar"]]


# Which files are read. Every file is an empty list, so only what is read is seen.

NODES = {"le": [5, 0, 0], "la": [3, 0, 0], "lb": [3, 0, 0], "lz": [35, 0, 0],    # leaves
         "wa": [40, 2, 1], "wb": [60, 3, 1],                                     # whole words, in parts
         "sa": [20, 2, 0], "sb": [70, 2, 0],                                     # starts, in parts
         "בט": [2, 0, 0], "טע": [2, 0, 0],                                       # with an attached letter, without it
         "במ": [1, 0, 0], "מי": [30, 2, 0], "מיצ": [30, 2, 1], "לד": [1, 0, 0],
         "12": [6, 2, 1], "קי": [2, 0, 0], "לי": [9, 0, 1], "2k": [4, 0, 0], "1.": [4, 0, 0], "2g": [1, 0, 1],
         "kg": [20, 2, 0]}
EMPTY_FILES = {MANIFEST: _encode({"v": 1, "nodes": NODES}),
               **{node_key(prefix, part): b"[]" for prefix, (_, parts, _) in NODES.items()
                  for part in (range(parts) if parts else [None])}}
# A search and the word files read after the manifest. No product has "של", so the word index's own lookup reads none.
READ_CASES = {f"{typed} של": read for typed, read in {
    "wa le sa": ["le"],                          # a leaf first,
    "sa wb": ["wb.0", "wb.1", "wb.2"],           # then a whole word,
    "le la": ["la"],                             # then the fewest products,
    "lb la": ["lb"],                             # then the first in the search
    "sb sa": ["sa.0", "sa.1"],
    "12 קילו le": ["קי"],                        # a form's best word
    "בטעם le": ["בט", "טע"],                     # both forms' files,
    "בטעם la": ["la"],                           # their counts together,
    "במיץ lz": ["lz"],                           # and the worse of their kinds
    "במיץ wa": ["במ", "מיצ.0", "מיצ.1"],
    "ולדה": ["לד"],                              # a form with a word no product has is out
    "la zz": [],                                 # a part no product holds: nothing more to read
    "ללא zz la": [],
    "x la": ["la"],                              # one character picks no file,
    "2 ג la": ["la"],                            # nor does a form of such words alone
    "2 ג x": [],
    "le 2kg": ["2k"],                            # a form given twice is read and counted once,
    "1.50 ליטר le": ["1."],                      # and so is a file two forms share
    "ללא la wa": ["la"],                         # a thing's own files too
}.items()}


def _file_key(name):
    prefix, dot, part = name.rpartition(".")
    return node_key(prefix, int(part)) if dot and part else node_key(name)


def test_the_files_of_the_cheapest_part_are_read():
    for typed, read in READ_CASES.items():
        answer = search(EMPTY_FILES.get, typed, [])
        assert answer == Answer([], False, False, {}, [MANIFEST, *map(_file_key, read)]), typed


@cache
def _first_world():
    """The first registry's index at both limits, and one in seven of its searches with today's list."""
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    entries = [entry(item, extra.get(code)) for code, item in covered.items()]
    todays = pieces(covered)
    return [dict(files(covered, extra, limit)) for limit in (600, 2000)], [
        [typed, today_lookup(todays.get, typed)] for typed in _searches(covered, extra, entries)[::7]]


def test_a_search_that_shows_something_is_todays():
    """Over the first registry's searches, none of them a "without" one."""
    built, searches = _first_world()
    shown = 0
    for files_ in built:
        for typed, today in searches:
            todays = _todays(files_, typed, today)
            if todays.shown:
                assert search(files_.get, typed, today) == todays, typed
                shown += 1
    assert shown > len(searches)


# "without"

SNACKS = _shelf({
    "coconut bar": _product("חטיף קוקוס עם בוטנים", "חטיף קוקוס ל.גלוטן", shown="Gluten-free coconut peanut snack bar"),
    "rice": _product("אורז בסמטי", shown="Basmati rice"),
})
SNACK_SEARCHES = {
    **dict.fromkeys(("ללא בוטנים", "חטיף בלי בוטנים", "peanut free", "ללא גלוטן ובוטנים", "ללא גלוטן וללא בוטנים",
                     "no gluten or peanuts"), []),
    "ללא גלוטן": ["coconut bar"],
    "gluten free": ["coconut bar"],
}
# A second food, by "or", "and" or a comma. Each search finds, by the starts of words, a product with it.
DRINKS = _shelf({
    "soy": _product("משקה סויה אורגני ללא סוכר", "משקה סויה, ללת\"ס", shown="Organic soy drink, no added sugar"),
    "almond": _product("משקה שקדים אורגני ללא סוכר ושמן", shown="Organic almond drink no sugar"),
    "chocolate almond": _product("שוקולד ללא סוכר ושקדים"),
    "ketchup": _product("קטשופ ללא סוכר ומלח"),
    "vanilla": _product("משקה ללא סוכר וניל"),
    "neither": _product("משקה אורז אורגני ללא סוכר וללא סויה", shown="Organic rice drink no sugar, no soy"),
    "plain": _product("אורז אורגני"),
    "and": _product("ביסקוויט", shown="Sugar free and gluten free almond biscuits"),
})
DRINK_SEARCHES = {
    "ללא סוכר או סויה": ["neither"], "משקה ללא סוכר או סויה": ["neither"], "no sugar or soy": ["neither"],
    "ללא סוכר או שקדים": [], "no sugar or almond": [], "ללא סוכר ושקדים": [], "ללא סוכר ומלח": ["ketchup"],
    "ללא סוכר וניל": ["vanilla"], "ללא סוכר או אורז": [], "ללא סוכר או ס": [], "ללא סוכר או": [], "no sugar or": [],
    "ללא סוכר וללא": [], "ללא סוכר וללא ס": [], "ללא סוכר וללא סויה": ["neither"], "ללא סוכר א": [],
    "sugar free and gluten free almond": ["and"],
}
DRINK_TODAYS = ("אורז או", "או", "or", "organic", "משקה או", "drink or", "אורגני")      # no "without": starts, as ever
PISTACHIO = _shelf({
    "bar": _product("4חט.בוטן+שקד+פיסטוק FREE", "FREE חטיף בוטנים", shown="FREE peanut and almond snack bars"),
    "without": _product("חטיף ללא פיסטוק אפוי"),
})
PISTACHIO_SEARCHES = {**dict.fromkeys(("ללא פיסטוק", "חטיף ללא פיסטוק", "בלי פיסטוק"), ["without"]),
                      "peanut free": [], "ללא בוטנים": []}
# "Free" and "אין" in brands' names, and what the searches that say "without" by them find.
ALL_IN = _shelf({
    "peanut": _product("אול אין בוטנים קרמל 60גר", shown="All In peanut caramel protein bar"),
    "vanilla": _product("אול אין ונילה קראנץ 60גר", shown="All In protein bars"),
    "klik": _product("חטיף קליק אין קרם בוטנים 38"),
    "without": _product("חטיף תמרים ללא בוטנים 40", shown="Date snack, peanut free"),
})
ALL_IN_WITHOUT = ("אין בוטנים", "אין בו בוטנים", "אין בהם בוטנים", "ואין בוטנים", "חטיף אין בו בוטנים")
ALL_IN_SEARCHES = {**dict.fromkeys(ALL_IN_WITHOUT, ["without"]), "אול אין": ["peanut", "vanilla"],
                   "אול אין בוטנים": ["peanut"], "all in": ["peanut", "vanilla"], "all in peanut": ["peanut"],
                   "קליק אין בוטנים": ["klik"], "אול אין אין בוטנים": [],
                   "אין ב": []}                                # no word file to read: today's, which do not fit, go
FREE_BRAND = _shelf({
    "peanut": _product("חט.בוטן+שקד+מלח FREE", "חטיפי FREE תמר+בוטנים", shown="Free date and peanut snack bars"),
    "chocolate": _product("קורני FREE שוקולד חלב", shown="Corny Free milk chocolate cereal bars"),
    "eggs": _product("ביצים חופש", shown="Free range eggs"),
    "cheese": _product("בורקס גבינה ללא גלוטן וטעים", shown="Gluten free cheese bourekas"),
    "without": _product("חטיף תמרים ללא בוטנים 40", shown="Date snack, peanut free"),
    "raisins": _product("עוגיות צימוקים ללא גלוטן", shown="Gluten free raisin cookies with cocoa"),
})
FREE_BRAND_SEARCHES = {"בוטנים free": ["without"], "בוטנים fre": ["without"], "peanut fre": ["without"],
                       "גבינה fre": [], "עוגיות צימוקים חמאה fre": [], "חטיף בוטנים FREE": ["without"],
                        "חלב free": [], "שקד free": [],
                       "ביצים free": [], "eggs, free": [], "ביצים free range": ["eggs"], "שוקולד free": ["chocolate"],
                       "egg free r": [], "egg free rang": [], "egg free range": ["eggs"],
                       "gluten free ra": ["raisins"], "gluten free with": [], "gluten free cookies witho": [],
                       "gluten free with c": ["raisins"], "ללא גלוטן ב": [], "ללא גלוטן בור": ["cheese"],
                       "גלוטן וגבינה free": [], "גלוטן ו גבינה free": [], "גלוטן free גבינה free": [],
                       "גבינה free": []}
BUTTER = _shelf({
    "candy": _product('סוכריות חמאה לל"ס 80 ורטר', "סוכריות ללא סוכר", shown="Sugar-free butter candies"),
    "yogurt": _product("יוגורט וניל ללא סוכר", shown="Sugar free yogurt and vanilla"),
    "neither": _product("עוגיות ללא סוכר וללא חמאה 200", shown="Cookies, no sugar and no butter"),
})
BUTTER_SEARCHES = {"ללא סוכר ו חמאה": ["neither"], "ללא סוכר חמאה": ["neither", "candy"], "ללא סוכר ו יוגורט": [],
                   "sugar free and yogurt": [], "ללא סוכר ו": [], "יוגורט ללא סוכר": ["yogurt"],
                   "no sugar and butter": ["neither"], "ללא סוכר ו חמ": []}
ONE_LETTER = _shelf({
    "milk": _product("חטיף חלב ללא סוכר 2 ג"),
    "without": _product("חטיף ללא חלב 2 ג"),
    "brand": _product("לחם E-FREEכוסמין 4"),                # "free" is no word of its own here, so nothing vouches
})
ONE_LETTER_SEARCHES = ("ללא ח", "ללא ח 2 ג")                # words of one letter pick no file
CHOCOLATE = _shelf({
    "soy": _product("שוקולד חלב סויה ללא חלב"),            # first by the words "שוקולד חלב", second by the search
    "berry": _product("שוקולד ללא חלב תות"),
    "milk": _product("שוקולד ללא סוכר חלב"),
    "protein": _product("שוקולד ללא חלבון"),
})
CHOCOLATE_SEARCHES = {"שוקולד ללא חלב": ["berry", "soy"], "שוקולד ללא סוכר": ["milk"], "שוקולד ללא סוכר וללא חלב": []}
JAMS = _shelf({
    "strawberry": _product("ריבת תות", shown="No added sugar strawberry jam"),
    "fig": _product("ריבת תאנים", shown="Sugar free fig jam, no added colour"),
    "plum": _product("ריבת שזיפים ללא תוספת סוכר", shown="No added sugar plum jam"),
    "date": _product("ריבת תמרים", shown="Date jam with sugar, no added salt"),
})
JAM_SEARCHES = {"no added sugar": ["plum", "strawberry", "fig"], "ריבת שזיפים ללא תוספת סוכר": ["plum"],
                "ללא תוספת סוכר": ["plum"]}
BREAD = _shelf({
    "fresh": _product("לחם בלי גלוטן טרי"),
    "plain": _product("לחם אחיד ללא גלוטן"),               # these two come before today's one by name
    "dark": _product("אלף לחם כהה ל.גלוטן"),
    "rich": _product("לחם עם גלוטן"),
    "flour": _product("קמח ללא גלוטן"),
})
BREAD_SEARCHES = {"לחם בלי גלוטן": ["fresh", "dark", "plain"], "לחם בלי גלוטן וסויה": [], "לחם בלי גלוטן או טרי": []}
MILK = _shelf({
    "low": _product("חלב דל לקטוז", shown="Lactose free milk"),
    "free": _product("חלב נטול לקטוז", shown="Lactose free milk 2%"),
    "vanilla drink": _product("משקה ללא לקטוז וניל"),
    "drink with vanilla": _product("משקה וניל נטול לקטוז"),
    "low vanilla drink": _product("משקה ללא סוכר וניל דל לקטוז"),
})
MILK_SEARCHES = {"חלב ללא לקטוז": ["free"], "lactose free milk": ["free"], "חלב דל לקטוז": ["low"],
                 "משקה ללא לקטוז": ["vanilla drink", "drink with vanilla"],
                 "משקה ללא לקטוז וניל": ["vanilla drink"]}             # maybe a second thing: judged, nothing added
HELD = _shelf({                                             # names held back from the pages: no English shown
    "milk": _product("חלב מועשר", model=("Lactose free milk", "חלב ללא לקטוז")),
    "cookies": _product("עוגיות ללא סוכר", model=("Sugar cookies",)),
})
HELD_SEARCHES = {"lactose free milk": [], "חלב ללא לקטוז": [], "cookies without sugar": ["cookies"]}
CANDIES = _shelf({                                          # each found by "candy", the "y" form of its word
    "sugar free": _product("ממתקי מנטה", shown="Sugar free mint candies"),
    "with sugar": _product("ממתקי תות", shown="Strawberry candies with sugar"),
    "free of both": _product("ממתקי גומי", shown="Sugar free, soy free gummy candies"),
})
CANDY_SEARCHES = {"candy without sugar": ["free of both", "sugar free"],       # by name, as today
                  "candy without sugar without soy": ["free of both"], "candy without sugar without dairy": [],
                  "candy without sugar or soy": []}                            # after "or" nothing is added
CHERRIES = _shelf({"cherries": _product("דובדבנים", shown="Frozen cherries")})
CHERRY_SEARCH = "frozen cherry bowl"
INSIDE = _shelf({                                           # today's search finds "חלב" inside a word, the index none
    "sugar free": _product("חחלב ללא סוכר"),
    "sugar": _product("חחלב ללא סוכרזית", shown="Sugar free drink"),
})
INSIDE_SEARCHES = {"חלב ללא סוכר": ["sugar free"]}          # the other is judged by today's entry, with no English


def _is_shown(shelf, searches):
    for typed, names in searches.items():
        answer = shelf.ask(typed)
        assert shelf.shown(answer) == names, typed
        assert (answer.flagged, answer.near) == (False, False), typed


def _found_today(shelf, typed):
    return shelf.shown(_todays(shelf.built, typed, shelf.today(typed)))


def test_without_peanuts_never_shows_peanuts():
    assert _found_today(SNACKS, "peanut free") == ["coconut bar"] and _found_today(SNACKS, "ללא בוטנים") == []
    _is_shown(SNACKS, SNACK_SEARCHES)


def test_free_in_a_hebrew_name_is_a_brand():
    _is_shown(PISTACHIO, PISTACHIO_SEARCHES)


def test_there_is_no_says_without_and_a_brand_keeps_its_name():
    """The premise: "All In" is "אול אין" on its labels, so a plain search for "אין בוטנים" finds its peanut bar."""
    assert _found_today(ALL_IN, "אין בוטנים") == ["peanut", "klik"] == _found_today(ALL_IN, "אין ב")
    _is_shown(ALL_IN, ALL_IN_SEARCHES)


def test_free_after_a_hebrew_food_says_without():
    """The premise: a plain search for each finds the brand's bar, or the eggs."""
    for typed, name in (("בוטנים free", "peanut"), ("חלב free", "chocolate"), ("ביצים free", "eggs"),
                        ("גלוטן ו גבינה free", "cheese"), ("שקד free", "peanut"), ("גבינה free", "cheese"),
                        ("בוטנים fre", "peanut"), ("גבינה fre", "cheese"), ("egg free r", "eggs"),
                        ("gluten free with", "raisins"), ("ללא גלוטן ב", "cheese")):
        assert name in _found_today(FREE_BRAND, typed), typed
    _is_shown(FREE_BRAND, FREE_BRAND_SEARCHES)


def test_a_without_search_of_one_letter_judges_todays_list():
    """No word of two letters to look up, or only a size no product has: no word file is read, and today's products are
    judged by the names today shows."""
    for typed in ONE_LETTER_SEARCHES:
        today = ONE_LETTER.today(typed)
        assert _found_today(ONE_LETTER, typed) == ["milk", "without"], typed
        answer = ONE_LETTER.ask(typed)
        assert ONE_LETTER.shown(answer) == ["without"] and not answer.flagged, typed
        assert set(answer.read) <= {*lookup(ONE_LETTER.built.get, typed, today).read, MANIFEST}, typed
    assert ONE_LETTER.shown(ONE_LETTER.ask("ח")) == ["milk", "without"]       # with no "without", today's stands,
    assert ONE_LETTER.shown(ONE_LETTER.ask("e-free")) == ["brand"]            # and so it does for a brand of one letter


def test_butter_and_the_like_are_ruled_out_in_a_list():
    for typed, name in (("ללא סוכר ו חמאה", "candy"), ("ללא סוכר ו יוגורט", "yogurt"),
                        ("sugar free and yogurt", "yogurt")):
        assert name in _found_today(BUTTER, typed), typed
    _is_shown(BUTTER, BUTTER_SEARCHES)


def test_a_second_food_is_ruled_out_too():
    """The premise: each of these finds the drink with the food before it is judged."""
    for typed, name in (("ללא סוכר או סויה", "soy"), ("no sugar or soy", "soy"), ("ללא סוכר או שקדים", "almond"),
                        ("no sugar or almond", "almond"), ("ללא סוכר ושקדים", "chocolate almond"),
                        ("ללא סוכר או ס", "soy"), ("ללא סוכר או", "soy"), ("no sugar or", "almond"),
                        ("ללא סוכר א", "soy")):
        assert name in _found_today(DRINKS, typed), typed
    _is_shown(DRINKS, DRINK_SEARCHES)


def test_or_is_the_start_of_a_word_in_an_ordinary_search():
    for typed in DRINK_TODAYS:
        assert DRINKS.ask(typed) == _todays(DRINKS.built, typed, DRINKS.today(typed)), typed
        assert DRINKS.ask(typed).shown, typed


def test_without_milk_drops_the_milk_chocolate_and_keeps_order():
    assert _found_today(CHOCOLATE, "שוקולד ללא חלב") == ["berry", "protein", "soy", "milk"]
    _is_shown(CHOCOLATE, CHOCOLATE_SEARCHES)


def test_no_added_sugar_drops_nothing_true():
    assert _found_today(JAMS, "no added sugar") == ["plum", "strawberry", "fig", "date"]
    _is_shown(JAMS, JAM_SEARCHES)


def test_bread_without_gluten_gains_the_others_after_todays():
    _is_shown(BREAD, BREAD_SEARCHES)
    assert _found_today(BREAD, "לחם בלי גלוטן") == ["fresh"]
    by = tuple(_words("לחם גלוטן"))
    assert BREAD.ask("לחם בלי גלוטן").matched == {BREAD.codes[name]: by for name in ("plain", "dark")}   # not today's


def test_a_second_thing_adds_nothing_to_todays_list():
    assert _found_today(MILK, "משקה ללא לקטוז וניל") == ["vanilla drink", "low vanilla drink"]
    assert MILK.shown(MILK.ask("משקה ללא לקטוז וניל")) == ["vanilla drink"]              # judged, all the same


def test_a_search_that_could_show_nothing_reads_nothing_more():
    """Nothing in today's list to judge, and a second thing, so nothing to add."""
    for shelf, typed in ((SNACKS, "ללא גלוטן ובוטנים"), (SNACKS, "no gluten or peanuts"),
                         (BREAD, "לחם בלי גלוטן וסויה")):
        assert shelf.ask(typed) == Answer([], False, False, {}, [MANIFEST]), typed
        assert lookup(shelf.built.get, typed, shelf.today(typed)).read == [MANIFEST], typed


def test_low_lactose_is_not_without():
    assert _found_today(MILK, "lactose free milk") == ["low", "free"]
    _is_shown(MILK, MILK_SEARCHES)


def test_a_held_name_finds_and_never_vouches():
    assert _found_today(HELD, "lactose free milk") == ["milk"]
    _is_shown(HELD, HELD_SEARCHES)


def test_a_product_found_by_the_y_form_is_judged_by_its_label():
    _is_shown(CANDIES, CANDY_SEARCHES)


def test_a_part_no_product_holds_still_has_todays_judged():
    assert _found_today(INSIDE, "חלב ללא סוכר") == ["sugar free", "sugar"]
    _is_shown(INSIDE, INSIDE_SEARCHES)
    assert INSIDE.ask("חלב ללא סוכר").read == [MANIFEST]


FULL = _shelf({
    **{f"cola {number}": _product(f"Cola sugar free {number}", shown=f"Sugar free cola {number}")
       for number in range(10, 59)},
    "dye": _product("Cola sugar free from dye", shown="Cola with sugar, free from dye"),
    "big": _product("Big cola sugar free", shown="Big sugar free cola"),
    "new": _product("New cola sugar free", shown="New sugar free cola"),
})
FULL_SEARCH = "cola sugar free"


def test_a_full_today_is_judged_too():
    """50 in today's list, for which the word index is not read: the one that does not fit goes, one other takes its
    place, and the rest show their word entries, English and all."""
    today = FULL.today(FULL_SEARCH)
    assert len(today) == SHOWN and lookup(FULL.built.get, FULL_SEARCH, today).read == []
    answer = FULL.ask(FULL_SEARCH)
    assert FULL.shown(answer) == [*(f"cola {number}" for number in range(10, 59)), "big"]
    assert answer.shown == [FULL.entries[name] for name in FULL.shown(answer)]
    assert list(answer.matched) == [FULL.codes["big"]]


@cache
def _cookies(count):
    """`count` products whose words "עוגיות" and "סוכר" are whole, and "עוגי" and "סוכ" starts of common words only: the
    index keeps the first 50 of a start. One has sweetener in place of the sugar."""
    cookies = {f"cookies {number}": _product(f"עוגיות בלי סוכר {number}") for number in range(10, 9 + count)}
    return _shelf({"sweetener": _product("עוגיות בלי סוכרזית"), **cookies}, 2000)


@cache
def _boxes(attached, bare):
    """Products in a box, "בקופסה" in some names and "קופסה" in others: the search "בקופ" is read from the starts of
    both, and the index keeps the first 50 of each. One has sweetener in place of the sugar."""
    boxes = {f"in {number}": _product(f"אורז בקופסה ללא סוכר {number}") for number in range(10, 9 + attached)}
    boxes |= {f"box {number}": _product(f"אורז קופסה ללא סוכר {number}") for number in range(10, 10 + bare)}
    return _shelf({"sweetener": _product("אורז בקופסה ללא סוכרזית"), **boxes}, 2000)


BOX_SEARCHES = ("בקופ ללא סוכ", "בקופ של סוכ")
BOXES_TODAY = ("sweetener", "in 12")                       # the first is not without sugar, the second is
COOKIE_SEARCHES = ("עוגי ללא סוכר", "עוגי ללא סוכ", "עוגי של סוכ", "של סוכ", "עוגיות של סוכ")
COOKIES_TODAY = ("sweetener", "cookies 12")


def _some_today(shelf, names=COOKIES_TODAY):
    """Today's list as a search may have it: one product that does not fit, and one that does."""
    by_code = {item[0]: item for key, body in shelf.todays.items() if key != PIECES for item in json.loads(body)}
    return [by_code[shelf.codes[name]] for name in names]


def _judged(shelf, typed, today, goes):
    """A "without" search's answer when nothing can be added: the lookup's products as it shows them, but for those
    whose short names start with `goes`, not flagged; and the manifest read, no word file after the lookup's."""
    found = lookup(shelf.built.get, typed, today)
    stay = [item for item, name in zip(found.shown, shelf.shown(found)) if not name.startswith(goes)]
    return Answer(stay, False, False, {}, list(dict.fromkeys([*found.read, MANIFEST])))


def test_a_without_search_over_a_start_of_more_than_50_judges_todays_list():
    """The index keeps a start's first 50, so nothing is added; today's products are judged all the same, by the names
    the lookup shows, and the list is not flagged."""
    typed, over, just = "עוגי ללא סוכ", _cookies(51), _cookies(50)
    some = _some_today(over)
    answer = search(over.built.get, typed, some)
    assert answer == _judged(over, typed, some, "sweetener") and over.shown(answer) == ["cookies 12"]
    assert lookup(TINS.built.get, TINS_WITHOUT, []).flagged
    answer = search(TINS.built.get, TINS_WITHOUT, [])
    assert answer == _judged(TINS, TINS_WITHOUT, [], "noodles") and len(answer.shown) == 5
    answer = search(just.built.get, typed, _some_today(just))                # all 50 are stored: judged, and more found
    assert just.shown(answer) == ["cookies 12", *(f"cookies {number}" for number in range(10, 59) if number != 12)]


def test_a_start_of_more_than_50_flags_a_looser_list():
    """As the word index flags its own: the list is full, or may miss some."""
    over, just = _cookies(51), _cookies(50)
    for shelf, typed, flagged in ((over, "עוגי של סוכ", True), (just, "עוגי של סוכ", False),
                                  (over, "של סוכ", False), (over, "עוגיות של סוכ", False)):
        answer = shelf.ask(typed)
        assert (len(answer.shown), answer.flagged) == (50, flagged), typed
        assert list(answer.matched) == [item[0] for item in answer.shown], typed


def test_each_start_is_held_to_50_on_its_own():
    """A part read from two starts: 26 and 26 are both stored whole, so others are added, and the list is not flagged;
    51 beside 5 are not. The index's own counts are the premise."""
    typed, plain = BOX_SEARCHES
    for attached, bare, cut in ((26, 26, False), (5, 51, True), (51, 5, True)):
        shelf = _boxes(attached, bare)
        nodes = json.loads(shelf.built[MANIFEST])["nodes"]
        assert all(nodes[start][0] == count and nodes[start][1] > 1 and nodes[start][2] == 0      # a start, in parts
                   for start, count in (("בקופ", attached), ("קופ", bare)) if count > 5)          # 5 are one file
        today = _some_today(shelf, BOXES_TODAY)
        answer = search(shelf.built.get, typed, today)
        assert "in 12" in shelf.shown(answer) and "sweetener" not in shelf.shown(answer), (attached, bare)
        assert (answer == _judged(shelf, typed, today, "sweetener")) == cut, (attached, bare)
        answer = shelf.ask(plain)
        assert (len(answer.shown), answer.flagged) == (50, cut), (attached, bare)


@cache
def _failures():
    """An index; a list of today's for it, of two products that have both milk and chocolate; and each way a file of it
    fails: (what, the index with it, a search, a "without" search, the keys each reads up to it). The word index's odd
    shapes (`test_wordindex.wrong_shapes`), another version, and a file that is not there: the manifest, a leaf, and a
    later part of a big node."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    by_code = _today_entries(covered)
    leaf, parts = node_key("17"), [node_key("חלב", 0), node_key("חלב", 1)]
    odd = [*wrong_shapes(built), ("version 2", "חלב", MANIFEST, {**json.loads(built[MANIFEST]), "v": 2})]
    cases = [(what, {**built, key: _encode(value)}, f"{typed} של", f"ללא {typed}", list(dict.fromkeys([MANIFEST, key])))
             for what, typed, key, value in odd]
    for typed, without, read in (("חלב של", "ללא חלב", [MANIFEST]), ("חלב 17 של", "חלב בלי 17", [MANIFEST, leaf]),
                                 ("חלב של שוקולד", "חלב ללא שוקולד", [MANIFEST, *parts])):
        broken = {key: body for key, body in built.items() if key != read[-1]}
        cases.append((f"{read[-1]} missing", broken, typed, without, read))
    return built, [by_code["7290000000000"], by_code["7290000000001"]], cases


def _every_failure():
    """The index, today's two products, and every failure of `_failures`, with a file that is no JSON besides."""
    built, some, cases = _failures()
    *_, (_, _, *last) = cases
    return built, some, [*cases, *((what, {**built, last[-1][-1]: what}, *last) for what in (b"[1", b"\xff"))]


def test_a_failed_file_leaves_todays_list():
    """A search that is not a "without" one: what the whole index finds is not shown, and the lookup's answer stands,
    flagged as it was."""
    built, _, cases = _every_failure()
    for what, broken, typed, _, read in cases:
        assert search(built.get, typed, []).shown, what
        assert search(broken.get, typed, []) == Answer([], False, False, {}, read), what
    broken = {key: body for key, body in TINS.built.items() if key != node_key("ric", 0)}
    todays = _todays(broken, TINS_FLAGGED, [])
    assert todays.shown == [] and todays.flagged
    answer = search(broken.get, TINS_FLAGGED, [])
    assert answer == replace(todays, read=[*todays.read, node_key("ric", 0)])


# A "without" search and a file of it that fails. What a failure leaves is judged by the names the lookup showed.
BARS = _shelf({
    **{f"free {number}": _product(f"Sugar free peanut bar {number}") for number in range(4)},
    **{f"none {number}": _product(f"No sugar peanut bar {number}") for number in range(4)},
    **{f"with {number}": _product(f"Peanut bar with sugar {number}") for number in range(4)},
}, 700)                                                     # "sugar" and "peanut" are in two parts each
BARS_FREE = [f"free {number}" for number in range(4)]
TINS = _shelf({                                             # starts of more than 50, but "קופ" and "קו"
    **{f"zero {number}": _product(f"Noodles sugar zero בקופסה {number}") for number in range(5)},
    **{f"noodles {number}": _product(f"Noodles sugar בקופסה {number}") for number in range(10, 65)},
    **{f"tuna {number}": _product(f"Tuna קופסה {number}") for number in range(20)},
    **{f"rice {number}": _product(f"Rice לבן {number}") for number in range(70)},
}, 2000)
TINS_FLAGGED, TINS_WITHOUT = "בקופ ric", "no suga בקופ"       # the lookup flags both; it finds none of the first
# (the products, the search, the file that fails, the lookup's list, what stays of it)
WITHOUT_FAILS = [
    (SNACKS, "peanut free", node_key("pe"), ["coconut bar"], []),
    (SNACKS, "ללא בוטנים", node_key("בו"), [], []),
    (DRINKS, "שוקולד ללא סוכר ושקדים", MANIFEST, ["chocolate almond"], []),
    (SNACKS, "gluten free", node_key("gl"), ["coconut bar"], ["coconut bar"]),
    *((SNACKS, typed, MANIFEST, [], []) for typed in ("peanut free", "ללא בוטנים", "gluten free")),
    (CHOCOLATE, "שוקולד ללא חלב", MANIFEST, ["berry", "protein"], ["berry"]),
    (CHOCOLATE, "שוקולד ללא חלב", node_key("שו"), ["berry", "protein", "soy", "milk"], ["berry", "soy"]),
    (JAMS, "no added sugar", node_key("su"), ["plum", "strawberry", "fig", "date"], ["plum", "strawberry", "fig"]),
    (BARS, "sugar free", node_key("sugar", 1), BARS_FREE, BARS_FREE),
    (BARS, "peanut free", node_key("peanut", 1), BARS_FREE, []),
    (FULL, FULL_SEARCH, MANIFEST, [*(f"cola {number}" for number in range(10, 59)), "dye"],
     [f"cola {number}" for number in range(10, 59)]),
]


def _broken(shelf, key):
    """The index with a file gone, and of another shape; for the manifest, of another version too, and with every node
    damaged."""
    odd = [[[1]]]
    if key == MANIFEST:
        whole = json.loads(shelf.built[key])
        odd = [[], {**whole, "v": 2}, {**whole, "nodes": {start: [1, 2, 0] for start in whole["nodes"]}}]
    return [{name: body for name, body in shelf.built.items() if name != key},
            *({**shelf.built, key: _encode(value)} for value in odd)]


def _damaged(shelf, start):
    """The shelf with one node of its index damaged."""
    whole = json.loads(shelf.built[MANIFEST])
    assert start in whole["nodes"]
    broken = {**whole, "nodes": {**whole["nodes"], start: [1, 2, 0]}}
    return replace(shelf, built={**shelf.built, MANIFEST: _encode(broken)})


BOXES_DAMAGED = "בקופ של ללא סוכ"          # "קו" is on the way to the second form of its first word alone


def test_a_failed_file_still_judges_a_without_search():
    """What the lookup showed stays, in its order, where its names say it is without the thing; the rest goes, nothing
    is added, and the list is not flagged."""
    for shelf, typed, key, listed, stay in WITHOUT_FAILS:
        for broken in [*_broken(shelf, key), {**shelf.built, key: b"[1"}]:
            found = lookup(broken.get, typed, shelf.today(typed))
            answer = search(broken.get, typed, shelf.today(typed))
            assert shelf.shown(found) == listed and shelf.shown(answer) == stay, (typed, key)
            entries = [item for item in found.shown if item in answer.shown]
            assert answer == Answer(entries, False, False, {}, answer.read), (typed, key)
            assert answer.read[:len(found.read)] == found.read and answer.read[-1] == key, (typed, key)
    assert BARS.shown(BARS.ask("sugar free")) == [*BARS_FREE, *(f"none {number}" for number in range(4))]   # added
    built, some, cases = _every_failure()
    for what, broken, _, without, read in cases:
        assert len(lookup(broken.get, without, some).shown) == 2, what
        assert search(broken.get, without, some) == Answer([], False, False, {}, read), what
    shelf = _damaged(_boxes(26, 26), "קו")                                      # what the first form finds is not added
    some = _some_today(shelf, BOXES_TODAY)
    answer = search(shelf.built.get, BOXES_DAMAGED, some)
    assert answer == _judged(shelf, BOXES_DAMAGED, some, "sweetener") and shelf.shown(answer) == ["in 12"]


TWO_BUILDS = {MANIFEST: _encode({"v": 1, "nodes": {"wa": [2, 2, 1]}}),                      # one product, in both parts
              node_key("wa", 0): _encode([["7290000000017", "Wa one", "", 1, "wa one"]]),
              node_key("wa", 1): _encode([["7290000000017", "Wa two", "", 1, "wa two"]])}
TWO_BUILDS_SEARCHES = {"wa של": ["Wa one"], "wa o של": ["Wa one"], "wa t של": []}


def test_a_product_in_the_files_of_two_builds_is_read_once():
    for typed, titles in TWO_BUILDS_SEARCHES.items():
        assert [item[1] for item in search(TWO_BUILDS.get, typed, []).shown] == titles, typed


# the search against an answer worked with no index

@cache
def _loose_world():
    covered, extra = loose_registry(240, "q88-a")
    entries = [entry(item, extra.get(code)) for code, item in covered.items()]
    todays = pieces(covered)
    return entries, [dict(files(covered, extra, limit)) for limit in (600, 2000)], [
        [typed, today_lookup(todays.get, typed)] for typed in loose_searches(entries, "q88-a")]


def test_the_rules_are_brute_force():
    """Equal to the brute-force answer but where a start's first 50 are all there is: then the list is flagged and all
    it shows match, or, for a "without" search, it is what fits of today's. A search that could show nothing reads
    nothing more."""
    entries, built, searches = _loose_world()
    starts = {token[:end] for item in entries for name in item[4:] for token in tokens(name)
              for end in range(1, len(token) + 1)}
    seen = Counter()
    for files_ in built:
        nodes = json.loads(files_[MANIFEST])["nodes"]
        halves = {prefix: count for prefix, (count, parts, whole) in nodes.items() if parts and not whole}
        kinds = {node_key(prefix, part): "whole" if whole else "start" if parts else "leaf"
                 for prefix, (_, parts, whole) in nodes.items() for part in (range(parts) if parts else [None])}
        for typed, today in searches:
            asked_ = []

            def read(key):
                asked_.append(key)
                return files_.get(key)

            answer = search(read, typed, today)
            todays = lookup(files_.get, typed, today)
            opened = {kinds[key] for key in asked_[len(todays.read):] if key != MANIFEST}      # by the looser step
            codes = [item[0] for item in answer.shown]
            parsed = parse(_words(typed))
            without = any(part.without for part in parsed.parts)
            nowhere = any(all(any(word not in starts for word in form) for form in part.forms) for part in parsed.parts)
            seen.update(opened)
            futile = not todays.shown and not parsed.adds       # nothing to judge, and nothing to add
            stopped = without and not futile and not opened and not nowhere
            if (answer.flagged or stopped) and not futile:      # every part has a start to read, and one is over 50
                starting = [[halves[word] for form in part.forms for word in form if word in halves]
                            for part in parsed.parts]
                assert all(starting) and max(map(max, starting)) > TOP, typed
            if futile:
                assert answer == Answer([], todays.flagged, False, {}, todays.read), typed
                assert brute_looser(entries, typed, today) == ([], {}), typed
                seen["futile"] += 1
            elif answer.flagged:
                assert brute_looser(answer.shown, typed, [])[0] == codes, typed
                seen["flagged"] += 1
            elif stopped:
                fit = [item for item in todays.shown if all(fits_without(item, thing) for thing in parsed.things)]
                assert answer == Answer(fit, False, False, {}, answer.read), typed
                seen["stopped"] += 1
                seen["unfit"] += len(fit) < len(todays.shown)
            else:
                assert (codes, answer.matched) == brute_looser(entries, typed, today), typed
                before = {item[0] for item in todays.shown}
                seen["added"] += bool(answer.matched)
                seen["dropped"] += bool(before - set(codes))
                seen["empty"] += not codes
    assert {"leaf", "whole", "start", "flagged", "stopped", "unfit", "futile", "added", "dropped",
            "empty"} <= set(+seen), seen


# near matches

BAGS = _shelf({
    "zip bags": _product("שקיות זיפ"),
    "large zip bags": _product("שקיות זיפ גדולות"),
    "c zip bags": _product("שקיות זיפ ג"),
    "roll bags": _product("שקיות גליל"),
    "two roll bags": _product("שקיות בגליל גליל"),
    "lavender floor cleaner": _product("נוזל רצפות לבנדר"),
    "blue dish soap": _product("נוזל כלים כחול"),
    "blue floor mop": _product("מגב רצפות כחול"),
    "ice bar": _product("Chocolate ice bar"),
    "ice beer": _product("Tuborg ice beer"),
    "sliced bread": _product("לחם אחיד פרוס"),
})
# A search nothing holds all of, the near matches, and the words of the parts each holds.
BAG_SEARCHES = {
    # a word nobody has
    "שקיות זיפ לוק": {"zip bags": "שקיות זיפ", "c zip bags": "שקיות זיפ", "large zip bags": "שקיות זיפ"},
    "שקיות עם זיפ לוק": {"zip bags": "שקיות זיפ", "c zip bags": "שקיות זיפ", "large zip bags": "שקיות זיפ"},
    "לחם תלמה פרוס": {"sliced bread": "לחם פרוס"},
    # and one every object of the script knows, which is no damaged node
    "שקיות זיפ constructor": {"zip bags": "שקיות זיפ", "c zip bags": "שקיות זיפ", "large zip bags": "שקיות זיפ"},
    # each word held, never together: by the place of the part they lack
    "נוזל רצפות כחול": {"blue floor mop": "רצפות כחול", "blue dish soap": "נוזל כחול",
                        "lavender floor cleaner": "נוזל רצפות"},
    "שקיות לוק בגליל": {"roll bags": "שקיות גליל", "two roll bags": "שקיות בגליל"},   # each by the first form it holds
    "שקיות זיפ ג לוק": {"c zip bags": "שקיות זיפ ג"},                                # one character, held whole
}
BAGS_NONE = ("chocolate ice tub לוק", "זיפ לוק", "שקיות עם לוק", "שקיות 2 קילו", "זיפ ב ג", "שקיות לוק תלמה")
BAGS_DIET = ("שקיות זיפ כשר", "שקיות זיפ לאלרגיים", "שקיות זיפ glutenfree", "שקיות זיפ low", "שקיות ללא זיפ לוק",
             "zip-free שקיות לוק", 'לחם ל"ג פרוס', "לחם ל.ג פרוס", 'לחם בל"ג פרוס')


def test_all_but_one_word_is_a_near_match():
    """A word nobody has, and three words each held but never together. The words matched on are those of the parts
    held, in the search's order."""
    for typed, found in BAG_SEARCHES.items():
        answer = BAGS.ask(typed)
        assert BAGS.shown(answer) == list(found), typed
        assert answer.shown == [BAGS.entries[name] for name in found], typed
        assert answer.matched == {BAGS.codes[name]: tuple(_words(by)) for name, by in found.items()}, typed
        assert (answer.flagged, answer.near) == (False, True), typed


def _has_none(shelf, typed):
    answer = shelf.ask(typed)
    assert (answer.shown, answer.flagged, answer.near, answer.matched) == ([], False, False, {}), typed


def test_a_near_word_is_a_whole_word():
    """"tub" is the start of "Tuborg", so the beer lacks two words of the search, and the bar one."""
    assert BAGS.shown(BAGS.ask("ice tub")) == ["ice beer"]                  # the rules take a start
    assert BAGS.shown(BAGS.ask("chocolate ice tub")) == ["ice bar"]


def test_two_words_get_none():
    """Nor two parts of three words, a search with one part that can be looked up, or one that every product lacks two
    parts of."""
    for typed in BAGS_NONE:
        _has_none(BAGS, typed)


def test_a_near_word_may_be_the_y_form():
    answer = CHERRIES.ask(CHERRY_SEARCH)
    assert (CHERRIES.shown(answer), answer.near) == (["cherries"], True)
    assert answer.matched == {CHERRIES.codes["cherries"]: ("frozen", "cherry")}


def test_a_search_for_a_diet_gets_none():
    """And reads nothing for it; a "without" search is one."""
    for typed in BAGS_DIET:
        _has_none(BAGS, typed)
        assert BAGS.ask(typed).read == [MANIFEST], typed


# A snack for each name of a thing to avoid, and ways to say "without" it, few of which any table knows. Each search
# but for its "without" is all the snack has: a near match, were there any.
TREATS = _shelf({word: _product(f"{word} snack bar" if word.isascii() else f"חטיף {word} קראנץ") for word in AVOIDED})
AVOIDING_HEBREW = ("חטיף נגד {}", "חטיף נקי מ{}", "חטיף שאין {}", "חטיף הימנעות מ{}", "חטיף אסור {}", "חטיף חופשי מ{}",
                   "חטיף אלטרנטיבה ל{}")
AVOIDING_ENGLISH = ("{} safe snack", "avoid {} snack", "snack minus {}", "never {} snack", "snack {} avoidance")
TREAT_SEARCHES = {how.format(word): word for word in AVOIDED
                  for how in (AVOIDING_ENGLISH if word.isascii() else AVOIDING_HEBREW)}


def test_no_way_of_saying_without_gets_a_near_match(monkeypatch):
    """Every name, each way its language has: a near list would show the very thing, as it does with the rule taken
    away."""
    for typed in TREAT_SEARCHES:
        _has_none(TREATS, typed)
    monkeypatch.setattr("shopper.looser.takes_near", lambda words: True)
    for typed, word in TREAT_SEARCHES.items():
        answer = TREATS.ask(typed)
        assert answer.near and word in TREATS.shown(answer), typed


WATER_SIZE = (Decimal("1500"), "gml")
WATER = _shelf({
    "lemon": _product("מים מוגזים שישייה לימון"),
    "strawberry": _product("מים מוגזים שישייה תות"),
    "pack": _product("אריזת שישייה מים מוגזים"),          # first by name, last by the words it holds
    "bottle": _product("מים מוגזים בקבוק", size=WATER_SIZE),
    "still a": _product("מים שישייה א", size=WATER_SIZE),
    "still b": _product("מים שישייה ב", size=WATER_SIZE),
    "soda c": _product("סודה מוגזים שישייה ג", size=WATER_SIZE),
    "soda d": _product("סודה מוגזים שישייה ד", size=WATER_SIZE),
})
WATER_SEARCHES = {"מים מוגזים שישייה 1.5 ליטר": ["lemon", "strawberry", "pack", "bottle", "soda c", "soda d", "still a",
                                                 "still b"]}


def test_the_group_lacking_the_size_comes_first_then_the_smallest():
    """Three lack the size, one the pack, two the water and two the bubbles: a tie goes to the part first in the search.
    Inside a group, the order is that of a search for the words held."""
    for typed, names in WATER_SEARCHES.items():
        assert WATER.shown(WATER.ask(typed)) == names


CANDLES = _shelf({f"candle {number}": _product(f"נר ריחני {number}") for number in range(10, 22)})
CANDLE_SEARCH = "נר ריחני תלמה"


def test_at_most_ten():
    answer = CANDLES.ask(CANDLE_SEARCH)
    assert CANDLES.shown(answer) == [f"candle {number}" for number in range(10, 20)]
    assert list(answer.matched) == [item[0] for item in answer.shown]


# The word files read once the rules find nothing, those of the rules first. Every file is an empty list.
NEAR_READS = {f"{typed} של": read for typed, read in {
    "wa lz lb": ["lb", "lz"],                    # the best two,
    "wa wb lz": ["lz", "wa.0", "wa.1"],
    "le la lb": ["la", "lb"],                    # a tie: the first in the search
    "לדה la lb": ["לד", "la"],
    "wa zz lz": ["lz"],                          # one word nobody has: the best one
    "wa sa lb": ["lb"],                          # "sa" is the start of words alone, so nobody has it
    "zz zy lb": [],                              # two nobody has
    "zz x y": [],                                # none left to look up
    "zz lb 12 kg": [],                           # a size with a word nobody has whole
    "zz 2kg x": ["2k"],                          # the size word is looked up,
    "zz במיץ x": ["במ", "מיצ.0", "מיצ.1"],        # and every form
    "la lb low": [],                             # about a diet
}.items()}


def test_the_files_of_the_best_two_parts_are_read():
    for typed, read in NEAR_READS.items():
        answer = search(EMPTY_FILES.get, typed, [])
        assert answer == Answer([], False, False, {}, [MANIFEST, *map(_file_key, read)]), typed


NOODLES = _shelf({
    **{f"plain {number}": _product(f"Noodles plain {number}") for number in range(60)},
    **{f"candy {number}": _product(f"Candy sugar {number}") for number in range(60)},
}, 2000)
NOODLES_SEARCH = "noo pla sug"


def test_a_flagged_search_with_nothing_to_show_stays_flagged():
    """Starts of more than 50 alone: there may be a product with all the words, so nothing is said of all but one."""
    assert NOODLES.ask(NOODLES_SEARCH) == _todays(NOODLES.built, NOODLES_SEARCH, [])
    assert NOODLES.ask(NOODLES_SEARCH).flagged


def test_no_near_match_when_todays_files_failed():
    """Today's list is not known then, so nothing is said of it. What the rules find is shown all the same."""
    for typed in BAG_SEARCHES:
        answer = search(BAGS.built.get, typed, [], today_read=False)
        assert (answer.shown, answer.near, answer.matched) == ([], False, {}), typed
        assert set(answer.read) <= set(BAGS.ask(typed).read), typed
    typed = "מיונז של יוחננוף"
    assert search(PANTRY.built.get, typed, [], today_read=False) == PANTRY.ask(typed)


NEAR_FAILS = "נוזל רצפות כחול"


@cache
def _near_failures():
    """The index with the second of the two parts' files gone, and of another shape. The first one's file alone holds
    near matches."""
    last = BAGS.ask(NEAR_FAILS).read[-1]
    return [{key: body for key, body in BAGS.built.items() if key != last}, {**BAGS.built, last: _encode([[1]])}]


def test_a_near_file_that_fails_leaves_nothing():
    read = BAGS.ask(NEAR_FAILS).read
    assert read[-2:] == [node_key("נו"), node_key("רצ")]
    for broken in _near_failures():
        assert search(broken.get, NEAR_FAILS, []) == Answer([], False, False, {}, read)
    # a damaged node is no word nobody has
    assert _damaged(BAGS, "כח").ask(NEAR_FAILS) == Answer([], False, False, {}, [MANIFEST])


@cache
def _near_world():
    entries, built, _ = _loose_world()
    todays = pieces(loose_registry(240, "q88-a")[0])
    return entries, built, [[typed, today_lookup(todays.get, typed)] for typed in near_searches(entries, "q88-b")]


def test_near_matches_are_brute_force():
    """Where the rules find nothing and a start's first 50 hide nothing; anywhere else there is none."""
    entries, built, searches = _near_world()
    seen = Counter()
    for typed, today in searches:
        rules, near = brute_looser(entries, typed, today), brute_near(entries, typed)
        for files_ in built:
            answer = search(files_.get, typed, today)
            codes = [item[0] for item in answer.shown]
            if answer.flagged or rules[0]:
                assert not answer.near, typed
                seen["rules"] += 1
                continue
            assert (codes, answer.matched, answer.near) == (*near, bool(codes)), typed
            seen["near" if codes else "none"] += 1
            seen["full"] += len(codes) == 10
            seen["groups"] += len(set(answer.matched.values())) > 1
    assert {"rules", "near", "none", "full", "groups"} <= set(+seen), seen


# In English the thing itself first, by the search as typed (q100)

def _ice_creams(n):
    """`n` scoops and `n` vanilla ice creams, each named in English by the model alone."""
    return _shelf({**{f"scoop {k}": _product(f"כף הגשה {k}", shown=f"Ice cream scoop {k}") for k in range(n)},
                   **{f"vanilla {k}": _product(f"גלידת וניל {k}", shown=f"Vanilla ice cream {k}") for k in range(n)}})


ICE_CREAMS, FEW_ICE_CREAMS = _ice_creams(6), _ice_creams(5)
TUB_SEARCHES = {"ice cream tub": [*(f"vanilla {k}" for k in range(6)), *(f"scoop {k}" for k in range(4))],
                "ice cream מגבת": [*(f"scoop {k}" for k in range(6)), *(f"vanilla {k}" for k in range(4))]}
SWEETS = _shelf({
    "sweets": _product("Sugar free sweets"),
    "cola": _product("Cola zero sugar"),
    "time": _product("Snack time"),
    "salty": _product("Salty snack"),
})
SWEET_SEARCHES = {"without sugar": ["cola", "sweets"], "snack": ["salty", "time"], "snack של": ["time", "salty"]}


def test_near_matches_put_the_thing_itself_first(monkeypatch):
    """Not for a search that mixes the languages; and in a list that ten products or fewer could fill, only the order
    moves."""
    for typed, names in TUB_SEARCHES.items():
        answer = ICE_CREAMS.ask(typed)
        assert (ICE_CREAMS.shown(answer), answer.near) == (names, True), typed
    now = FEW_ICE_CREAMS.shown(FEW_ICE_CREAMS.ask("ice cream tub"))
    monkeypatch.setattr("shopper.looser.in_english", lambda query: False)
    before = FEW_ICE_CREAMS.shown(FEW_ICE_CREAMS.ask("ice cream tub"))
    assert len(now) == 10 and set(now) == set(before) and now != before


def test_the_rules_take_the_order_of_the_search_as_typed():
    """"snack של" is ranked by "snack", an English word, and is no English search."""
    _is_shown(SWEETS, SWEET_SEARCHES)


def test_a_hebrew_or_mixed_search_keeps_its_order():
    """The English order (q100) moves no search that holds a Hebrew letter, a looser match's or a near one's: their
    lists, pinned on the code before it."""
    for (_, built, searches), pinned in ((_loose_world(), "8dc4e08c6c774048"), (_near_world(), "b64372918a986698")):
        kept = [[typed, today] for typed, today in searches if HEBREW.search(typed)]
        lists = [[typed, [item[0] for item in search(read.get, typed, today).shown]]
                 for read in built for typed, today in kept]
        assert _digest(lists) == pinned


def asked():
    """Every search above with the files it is asked of, for the script's twin: [(files, [[search, today's list, whether
    today's files were read (true when left out)], ...]), ...]."""
    cookies = (_cookies(50), _cookies(51))
    shelves = ((PANTRY, (*PANTRY_SEARCHES, *PANTRY_TODAYS)), (SNACKS, SNACK_SEARCHES), (CHOCOLATE, CHOCOLATE_SEARCHES),
               (DRINKS, (*DRINK_SEARCHES, *DRINK_TODAYS)), (PISTACHIO, PISTACHIO_SEARCHES),
               (ALL_IN, ALL_IN_SEARCHES), (FREE_BRAND, FREE_BRAND_SEARCHES), (BUTTER, BUTTER_SEARCHES),
               (ONE_LETTER, (*ONE_LETTER_SEARCHES, "ח", "e-free")),
               (JAMS, JAM_SEARCHES), (BREAD, BREAD_SEARCHES), (MILK, MILK_SEARCHES), (HELD, HELD_SEARCHES),
               (CANDIES, CANDY_SEARCHES), (CHERRIES, (CHERRY_SEARCH,)), (INSIDE, INSIDE_SEARCHES),
               (FULL, (FULL_SEARCH,)), (BAGS, (*BAG_SEARCHES, *BAGS_NONE, *BAGS_DIET)),
               (BAGS, ("ice tub", "chocolate ice tub")), (WATER, WATER_SEARCHES), (CANDLES, (CANDLE_SEARCH,)),
               (NOODLES, (NOODLES_SEARCH,)), (TINS, (TINS_WITHOUT, TINS_FLAGGED)), (TREATS, TREAT_SEARCHES),
               (ICE_CREAMS, TUB_SEARCHES), (FEW_ICE_CREAMS, TUB_SEARCHES), (SWEETS, SWEET_SEARCHES),
               *((shelf, COOKIE_SEARCHES) for shelf in cookies))
    found = [(shelf.built, [[typed, shelf.today(typed)] for typed in searches]) for shelf, searches in shelves]
    found += [(shelf.built, [[typed, _some_today(shelf)] for typed in COOKIE_SEARCHES]) for shelf in cookies]
    found += [(shelf.built, [[typed, today] for typed in BOX_SEARCHES
                             for today in ([], _some_today(shelf, BOXES_TODAY))])
              for shelf in (_boxes(26, 26), _boxes(5, 51), _boxes(51, 5))]
    found.append((EMPTY_FILES, [[typed, []] for typed in (*READ_CASES, *NEAR_READS)]))
    found += [(shelf.built, [[typed, [], False] for typed in searches])
              for shelf, searches in ((BAGS, BAG_SEARCHES), (PANTRY, PANTRY_SEARCHES))]
    found += [(broken, [[NEAR_FAILS, []]]) for broken in _near_failures()]
    found += [(broken, [[typed, shelf.today(typed)]]) for shelf, typed, key, *_ in WITHOUT_FAILS
              for broken in (shelf.built, *_broken(shelf, key))]
    boxes = _damaged(_boxes(26, 26), "קו")
    found += [(boxes.built, [[BOXES_DAMAGED, _some_today(boxes, BOXES_TODAY)]]),
              (_damaged(BAGS, "כח").built, [[NEAR_FAILS, []]]),
              ({key: body for key, body in TINS.built.items() if key != node_key("ric", 0)}, [[TINS_FLAGGED, []]])]
    found.append((TWO_BUILDS, [[typed, []] for typed in TWO_BUILDS_SEARCHES]))
    _, some, failures = _failures()
    found += [(broken, [[typed, []], [without, some]]) for _, broken, typed, without, _ in failures]
    for built, searches in (_first_world(), _loose_world()[1:], _near_world()[1:]):
        found += [(files_, searches) for files_ in built]
    return found
