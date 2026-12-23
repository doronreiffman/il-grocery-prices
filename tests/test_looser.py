"""A looser search's parts, and who may say a product is without a thing (`shopper.looser`; docs/looser-search.md, rules
2 to 6 and 8; the looser-search plan's Task 2). `PART_CASES`, `FIT_CASES` and `NEAR_CASES` are the cases
tests/test_looser_js.py gives the script too. Every search and name is made up, and normalised before it is used."""
import json
from dataclasses import asdict
from datetime import date

import pytest

from shopper.columns import COLUMNS
from shopper.history import Covered
from shopper.looser import WORDS, fits_without, parse, takes_near
from shopper.search import normalize
from shopper.wordindex import Extra, entry

BEFORE_HEBREW = ("בלי", "ללא", "נטול", "נטולת", "נטולי", "ובלי", "וללא", "ונטול", "ונטולת", "ונטולי")
BEFORE_ENGLISH = ("no", "without")
ADDED = ("תוספת", "תוספ", "תוס", "תו", "ת", "added")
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
DIET = ("טבעוני", "טיבעוני", "צמחוני", "צמחי", "כשר", "פסח", "חלאל", "פרווה", "פרוה", "פארווה", "צליאק", "אלרגיים",
        "רגישים", "סוכרתיים", "גלוטן", "vegan", "vegetarian", "veggie", "plant", "kosher", "passover", "halal", "parve",
        "pareve", "gluten", "celiac", "coeliac", "allergy", "sensitive", "intolerant", "diabetic")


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
    ("eggs free ra", [_word("eggs"), _word("free"), _word("ra")], True),
    ("חטיף free בוטנים", [_word("חטיף"), _word("free"), _word("בוטנים", "וטנים")], True),
    ("-free", [_word("-free")], True),
    ("500 ml free", [_size("500 ml", "500ml"), _word("free")], True),              # a size is no thing
    ("milk 500 ml free", [_word("milk"), _size("500 ml", "500ml"), _word("free")], True),
    ("gluten של free", [_word("gluten"), _word("free")], True),                    # not just after it
    ("gluten free free", [_without("gluten"), _word("free")], True),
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
    assert parsed(search) == {"parts": parts, "adds": adds}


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
    (["קטשופ zero ומלח"], "", (), "מלח", False),                         # a Hebrew short form only
    (['עוגיות ללת"ס250'], "", (), "סוכר", True),
    (["לחמניות ל.ג 3*120גר"], "", (), "גלוטן", True),
    (["לחמניות ל.ב 3*120גר"], "", (), "גלוטן", False),
    (["קינואה100ל.ג"], "", (), "גלוטן", True),                           # right after digits too: no litre of ג
    (["קולה זירו ומלח"], "", (), "מלח", False),                          # only a short form of "ללא" rules out two
    (["קולה זירו"], "", (), "סוכר", True),
    (["קולה זירו"], "", (), "גלוטן", False),                             # another thing's short form
    *[([f"מוצר {short}"], "", (), hebrew, True) for hebrew, _, shorts in THINGS for short in shorts],
    # "free"
    (["Milk chocolate sugar free"], "", (), "sugar", True),
    (["Milk chocolate sugar free"], "", (), "milk", False),
    (["Free sugar"], "", (), "sugar", False),
    (["ביצים"], "Large eggs free range 12", (), "egg", False),
    (["משקה חלב"], "Milk drink, milk free from lactose", (), "milk", False),
    *[(["מוצר"], f"Sugar free {word} product", (), "sugar", False) for word in FREE_OTHERWISE],
    # a word that starts as the thing does and is another
    (["משקה חלבון ללא סוכרלוז"], "", (), "סוכר", False),
    (["עוגה ללא חלבון"], "", (), "חלב", False),
    (["אבקה ללא חלבון"], "", (), "חלבון", True),
    (["פסטה"], "Pasta without eggplant", (), "egg", False),
    (["פסטה"], "Egg free pasta", (), "eggplant", False),                 # it has no row
    (["פסטה"], "Eggplant free pasta", (), "egg", False),
    (["ממרח ללא סוכר וחלבון 40"], "", (), "חלב", False),
    (["ממרח ללא סוכר וחלבון 40"], "", (), "חלבון", True),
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
    (["עוגה ללא סוכר וחלבו"], "", (), "חלב", False),
    (["משקה דל סוכרל"], "Sugar free drink", (), "סוכר", False),          # in doubt, low in the thing
    (["עוגה ללא חלב"], "", (), "חלב", True),                             # the start itself is the thing
    (["משקה ללא סוכר"], "", (), "סוכר", True),
    (["עוגה ללא סוכר וחלב"], "", (), "חלב", True),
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
    (["חלב מועשר ללא"], "", ("חלב ללא לקטוז",), "לקטוז", False),
    # a chain's name cut at "without", and what a name of the model's says
    (["טורטיה תירס ללא"], "Corn tortillas", ("טורטיה ללא גלוטן",), "גלוטן", True),
    (["טורטיה תירס ללא ג"], "Corn tortillas", ("טורטיה ללא גלוטן",), "גלוטן", True),
    (["ממרח ללא תוספת"], "Spread", ("ממרח ללא סוכר",), "סוכר", True),
    (["ממרח ללא תוספת ס"], "Spread", ("ממרח ללא סוכר",), "סוכר", True),
    (["טורטיה תירס ללא"], "Corn tortillas", ("טורטיה",), "גלוטן", False),
    (["פירורי לחם 250"], "Brilly breadcrumbs", ("פירורי לחם ללא גלוטן",), "גלוטן", False),   # not cut
    (["עוגיות ללא ג"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False),  # cut at another thing
    (["עוגיות ללא ס 250"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False),
    (["עוגיות שוקולד", "עוגיות ללא"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", True),
    *[([f"עוגיות {cut}"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", True) for cut in (*BEFORE_HEBREW, "ללת", "לת")],
    *[([f"עוגיות ללא {added}"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", True) for added in ADDED],
    *[([f"עוגיות {word}"], "Cookies", ("עוגיות ללא סוכר",), "סוכר", False) for word in (*BEFORE_ENGLISH, "non", "ל")],
    # low in the thing is not without it, whatever the model wrote
    (["חלב דל לקטוז 2%"], "Milk 2% lactose free", (), "לקטוז", False),
    (["חלב דל לקטוז 2%"], "Milk 2% lactose free", (), "lactose", False),
    (["חלב דל שומן"], "Lactose free low fat milk", (), "לקטוז", True),   # low in another thing
    (["חלב דל ומועשר לקטוז"], "Lactose free milk", (), "לקטוז", True),   # not right before it
    (["חלב", "חלב דל לקטוז"], "Lactose free milk", (), "לקטוז", False),  # any of the chains' names
    (["חלב דל לקטוז ללא"], "Milk", ("חלב ללא לקטוז",), "לקטוז", False),
    (["חלב דל לקטוז", "חלב ללא לקטוז 2%"], "Milk", (), "לקטוז", True),   # a chain's own "without" comes first
    (["חלב דל לקטוז", "חלב ללא לקט"], "", (), "לקטוז", True),            # and so do three letters left of the thing
    (["גבינה דלת חלבון"], "Milk free cheese", (), "חלב", True),          # low in a word that only starts as it does
    (["חלב"], "Lactose free milk", ("חלב דל לקטוז",), "לקטוז", True),    # the model's "low" counts for nothing
    *[([f"מוצר {low} סוכר"], "Sugar free product", (), "סוכר", False) for low in LOW],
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

# (a search, whether it may have near matches)
NEAR_CASES = [
    ("שקיות זיפ לוק", True), ("מים מינרליים בבקבוק גדול", True), ("chocolate chip cookies", True),
    *[(f"עוגיות שוקולד {word}", False) for word in (*BEFORE_HEBREW, *BEFORE_ENGLISH, "non", *LOW, *DIET)],
    *[(f"עוגיות {word} שוקולד", False) for word in ('לל"ג', 'ללת"ס')],                       # a start of "without"
    *[(f"עוגיות שוקולד {letter}כשר", False) for letter in "והלבשמכ"],                         # one attached letter
    ("עוגיות שוקולד תכשר", True), ("עוגיות שוקולד שהכשר", True),                             # another letter; two
    ("חטיף לאלרגיים", False), ("גלידה לטבעונים", False), ("מטרנה רגישים לחלב", False), ("עוגיות לפסח", False),
    ("לחם ובלי סוכר", False), ("יוגורט הדל שומן", False), ('לחם בלל"ג', False),
    ("glutenfree cookies", False), ("freefrom cookies", False), ("dairy-free drink", False),   # "free" anywhere
    ("peanut-less bar", False), ("peanutless bar", False), ("lesson book", True),              # "less" at the end
    ("low-sugar cookies", False), ("cookies (low) sugar", False), ("non-dairy drink", False),  # a run in a word
    ("עוגיות (ללא) סוכר", False), ("עוגיות-לפסח", False), ("bio-vegan bar", False),
]


@pytest.mark.parametrize("search, near", NEAR_CASES, ids=[search for search, _ in NEAR_CASES])
def test_a_search_about_a_diet_gets_no_near_match(search, near):
    assert takes_near(_words(search)) is near


# the table

def _strings(value):
    if isinstance(value, str):
        return [value]
    return [text for held in (value.values() if isinstance(value, dict) else value) for text in _strings(held)]


def test_the_table_is_normalised_json():
    assert [text for text in _strings(WORDS) if text != normalize(text)] == []
    assert json.loads(json.dumps(WORDS)) == WORDS
