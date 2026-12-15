"""A model's reading and the checks it must pass, the count beside a weight, the page rules for the model's span and
the names file (`shopper.readings`; the product-names plan's Task 11). Names, makers and barcodes are synthetic."""
import json
import re
from dataclasses import replace
from datetime import date
from decimal import Decimal
from types import MappingProxyType

import pytest

from shopper.history import Covered
from shopper.readings import (COUNT_FORM, JOINING, MAX_FAILING, MODEL_SPAN, SCHEMA_VERSION, UNITS, BadNamesFile,
                              HebrewNames, NamesFile, Reading, ReadingInput, from_answer, he_problems, hebrew_names,
                              input_problems, names_file, page_problems, read_names_file, searched_names, shown_name,
                              text_problems)
from shopper.search import normalize

DAY = date(2026, 11, 23)
BARCODE = "7290000000017"
NO_SKIPS = {"not in the registry": 0, "fails a check": 0}
# what each rule says, as the batch counts it
OBJECT = "answer: not an object of en, he, brand and size"
SIZE_SHAPE = "size: not an object of amount and unit, both strings"
NOT_PLAIN = "size: amount not a plain decimal"
EN_LENGTH = "en: not 3 to 60 characters"
EN_SET = "en: a character outside its set"
JOINS = "en: ends on a joining word"
WEB = "en: a web address"
WEIGHT = "en: a weight or a volume after a number"
HE_MANY = "he: more than three names"
HE_LENGTH = "he: a name not 2 to 30 characters"
HE_SET = "he: a character outside its set"
ALIKE = "he: two names alike once normalised"
BRAND_LENGTH = "brand: over 30 characters"
BRAND_SET = "brand: a character outside its set"
ZERO = "size: not above zero"
BOUNDS = "size: past its bounds"
UNIT = "size: a unit not in UNITS"
CONTROL = "a control character"
MARKUP = "markup: < or >"
NUMBER = "en: a number not in the input"
BRAND = "brand: not in the input"
PUBLISHED = "he: a name equal to a published one, once normalised"
# every character each set allows: en's, and he's (which is brand's); the second 30 characters long
EVERY_EN_CHARACTER = "Ben & Jerry's cookie/dough, mint+ 5% (no. 2)"
EVERY_HE_CHARACTER = 'אות קוטג\' 5% "תנובה"&Tnuva+1.5'


def _answer(**fields):
    """A good answer, with `fields` in place of its own."""
    return {"en": "Cottage cheese", "he": ["קוטג"], "brand": "", "size": {"amount": "250", "unit": "g"}} | fields


def _reading(**fields):
    """The good answer's reading, with `fields` in place of its own."""
    return replace(Reading(BARCODE, "Cottage cheese", ("קוטג",), "", (Decimal("250"), "g")), **fields)


def _covered(code=BARCODE, names=None, size=None):
    """A covered product; its title the longest name, a tie to the first in code-point order, as the registry has it."""
    names = names or {"ramilevy": "גבינת קוטג 5% 250 גרם"}
    return Covered(code=code, title=min(names.values(), key=lambda name: (-len(name), name)), names=names, size=size,
                   first_covered=DAY, last_wide={})


def test_the_constants_are_the_plans():
    assert SCHEMA_VERSION == 1
    assert UNITS == ("g", "kg", "ml", "l", "units")
    assert MODEL_SPAN == '<span class="by-ai" lang="en">{}</span>'
    assert COUNT_FORM == "{en}, {count} pack"
    assert JOINING == ("a", "an", "and", "&", "for", "in", "of", "on", "or", "the", "to", "with")
    assert MAX_FAILING == 0.01


@pytest.mark.parametrize("answer, expected", [
    (_answer(), _reading()),
    (MappingProxyType(_answer()), _reading()),
    (_answer(he=[], brand="תנובה"), _reading(he=(), brand="תנובה")),
    (_answer(size={"amount": "", "unit": "none"}), _reading(size=None)),
    (_answer(size={"amount": "1.50", "unit": "l"}), _reading(size=(Decimal("1.50"), "l"))),
    # the shape is from_answer's; a size's bounds and its unit are text_problems'
    (_answer(size={"amount": "0", "unit": "g"}), _reading(size=(Decimal("0"), "g"))),
    (_answer(size={"amount": "5", "unit": "none"}), _reading(size=(Decimal("5"), "none"))),
    (["en", "he", "brand", "size"], OBJECT),
    ("en he brand size", OBJECT),
    (None, OBJECT),
    ({key: value for key, value in _answer().items() if key != "brand"}, OBJECT),
    (_answer(barcode=BARCODE), OBJECT),
    (_answer(en=5), "en: not a string"),
    (_answer(en=None), "en: not a string"),
    (_answer(he="קוטג"), "he: not a list of strings"),
    (_answer(he=["קוטג", 3]), "he: not a list of strings"),
    (_answer(he=[None]), "he: not a list of strings"),
    (_answer(brand=None), "brand: not a string"),
    (_answer(brand=["תנובה"]), "brand: not a string"),
    (_answer(size=None), SIZE_SHAPE),
    (_answer(size="250 g"), SIZE_SHAPE),
    (_answer(size={"amount": "250"}), SIZE_SHAPE),
    (_answer(size={"amount": "250", "unit": "g", "per": "pack"}), SIZE_SHAPE),
    (_answer(size={"amount": 250, "unit": "g"}), SIZE_SHAPE),
    (_answer(size={"amount": "250", "unit": None}), SIZE_SHAPE),
    *[(_answer(size={"amount": amount, "unit": "g"}), NOT_PLAIN)
      for amount in ("", "1e3", "1E3", " 5", "5 ", "-5", "+5", "5.", ".5", "NaN", "Infinity", "1,5", "1_000", "\u0665")],
])
def test_from_answer(answer, expected):
    assert from_answer(BARCODE, answer) == expected


@pytest.mark.parametrize("reading, expected", [
    (_reading(), []),
    # the plan's cases
    (_reading(en="<b>x</b>"), [EN_SET, f"en: {MARKUP}", MARKUP]),
    (_reading(en="see www.x.com"), [WEB]),
    (_reading(en="Milk 500 g"), [WEIGHT]),
    (_reading(en="Milk 500ml"), [WEIGHT]),
    (_reading(en="Candy gift set in shape of"), [JOINS]),
    (_reading(en="Tnuva cottage cheese 5%"), []),
    (_reading(en="Omega 3 gel caps"), []),
    (_reading(en="3 in 1 laundry gel"), []),
    (_reading(en="Milk\tbread"), [EN_SET, CONTROL]),
    # en: 3 to 60 characters of its set
    (_reading(en="ab"), [EN_LENGTH]),
    (_reading(en="abc"), []),
    (_reading(en="a" * 60), []),
    (_reading(en="a" * 61), [EN_LENGTH]),
    (_reading(en=EVERY_EN_CHARACTER), []),
    (_reading(en="Café latte"), [EN_SET]),
    (_reading(en="Milk; bread"), [EN_SET]),
    # en: whole English, its last word no joining word, in any case
    *[(_reading(en=f"Gift set {word}"), [JOINS])
      for word in ("a", "an", "and", "&", "for", "in", "of", "on", "or", "the", "to", "with")],
    (_reading(en="Gift set AND"), [JOINS]),
    (_reading(en="Tea for two"), []),
    # en: no web address, in any case; an ending inside a word is none
    (_reading(en="see www.shop"), [WEB]),
    *[(_reading(en=f"Order at shop.{ending}"), [WEB]) for ending in ("com", "net", "org", "il", "io", "co", "info", "biz")],
    (_reading(en="Order at shop.co.il"), [WEB]),
    (_reading(en="Order at SHOP.COM"), [WEB]),
    (_reading(en="Mr.Coffee filters"), []),
    # en: no number followed by a weight or a volume unit, with or without a space, in any case, ending a word
    *[(_reading(en=f"Rice 5{space}{unit}"), [WEIGHT])
      for unit in ("mg", "g", "gr", "gram", "grams", "kg", "kilo", "kilos", "kilogram", "kilograms", "ml", "cl", "l",
                   "lt", "liter", "liters", "litre", "litres", "oz")
      for space in ("", " ")],
    (_reading(en="Milk 500 ML"), [WEIGHT]),
    (_reading(en="2 large eggs"), []),
    # en: the page rules
    (_reading(en="Scam free snacks"), ["en: a never phrase: 'scam'"]),
    (_reading(en="Snacks for us"), ["en: the word 'us'"]),
    # en read as a page carries it, escaped: an entity name with no semicolon stays text and hides no phrase
    (_reading(en="Big scam&aacute"), ["en: a never phrase: 'scam'"]),
    (_reading(en="Fake&eacute bags"), ["en: a never phrase: 'fake'"]),
    (_reading(en="Snacks for us&eacute"), ["en: the word 'us'"]),
    (_reading(en="M&M's peanut candy"), []),
    # he: at most three names, each 2 to 30 characters of its set, no two alike once normalised
    (_reading(he=()), []),
    (_reading(he=("קוטג", "גבינה", "קוטג'י")), []),
    (_reading(he=("קוטג", "גבינה", "גבינת קוטג", "קוטג 5%")), [HE_MANY]),
    (_reading(he=("ק",)), [HE_LENGTH]),
    (_reading(he=("קו",)), []),
    (_reading(he=("ק" * 30,)), []),
    (_reading(he=("ק" * 31,)), [HE_LENGTH]),
    (_reading(he=(EVERY_HE_CHARACTER,)), []),
    (_reading(he=("הד&שולדרס",)), []),                  # "&": the owner, 15 December 2026
    (_reading(he=("קוטג!",)), [HE_SET]),
    (_reading(he=("קוטג\u05f3",)), [HE_SET]),            # the geresh, U+05F3: outside the set
    (_reading(he=("קוטג'", "קוטג")), [ALIKE]),           # the quote mark dropped
    (_reading(he=("שמן", "שמנ")), [ALIKE]),              # a final letter
    (_reading(he=("חלב", "חלב")), [ALIKE]),
    # brand: empty, or up to 30 characters of he's set
    (_reading(brand="תנובה"), []),
    (_reading(brand="ת" * 30), []),
    (_reading(brand="ת" * 31), [BRAND_LENGTH]),
    (_reading(brand=EVERY_HE_CHARACTER), []),
    (_reading(brand="הד&שולדרס"), []),
    (_reading(brand="H&S"), []),
    (_reading(brand="Tnuva!"), [BRAND_SET]),
    # size: none, or above zero, within basket.units.bounded, in one of UNITS
    (_reading(size=None), []),
    *[(_reading(size=(Decimal("6"), unit)), []) for unit in ("g", "kg", "ml", "l", "units")],
    (_reading(size=(Decimal("0"), "g")), [ZERO]),
    (_reading(size=(Decimal("0.000000000001"), "g")), []),
    (_reading(size=(Decimal("0.0000000000001"), "g")), [BOUNDS]),
    (_reading(size=(Decimal("999999999999"), "g")), []),
    (_reading(size=(Decimal("1000000000000"), "g")), [BOUNDS]),
    (_reading(size=(Decimal("6"), "none")), [UNIT]),
    (_reading(size=(Decimal("6"), "packs")), [UNIT]),
    # nowhere a control character, a < or a >
    (_reading(he=("קוטג\u0007",)), [HE_SET, CONTROL]),
    (_reading(brand="תנובה\u0085"), [BRAND_SET, CONTROL]),
    (_reading(size=(Decimal("6"), "g\n")), [UNIT, CONTROL]),
    (_reading(he=("<b>",)), [HE_SET, MARKUP]),
    (_reading(brand=">"), [BRAND_SET, MARKUP]),
    (_reading(size=(Decimal("6"), "<g")), [UNIT, MARKUP]),
])
def test_text_problems(reading, expected):
    assert text_problems(reading) == expected


GIVEN = ReadingInput(names=("גבינת קוטג 5% 250 גרם", "קוטג' תנובה 5%"), makers=("מחלבות תנובה 7",))


@pytest.mark.parametrize("en, brand, given, expected", [
    ("Tnuva cottage cheese 5%", "תנובה", GIVEN, []),
    ("Tnuva cottage cheese 9%", "", GIVEN, [NUMBER]),
    ("Cottage cheese 25", "", GIVEN, [NUMBER]),                       # 25 stands inside 250, not as a number
    ("Cottage cheese 250", "", GIVEN, []),
    ("Cottage cheese, plant 7", "", GIVEN, []),                       # a manufacturer string's number counts
    ("Oil 1,5", "", ReadingInput(("שמן 1.5",), ()), []),               # a comma read as a point
    ("Oil 1.5", "", ReadingInput(("שמן 1,5",), ()), []),
    ("Oil 1.50", "", ReadingInput(("שמן 1.5",), ()), []),              # the same number
    ("Oil 15", "", ReadingInput(("שמן 1,5",), ()), [NUMBER]),
    ("Kinder bar", "Kinder", ReadingInput(("קינד שוקולד",), ()), [BRAND]),
    ("Tnuva cheese", "תנובה", ReadingInput(("גבינה",), ('תנובה בע"מ',)), []),    # a manufacturer string's brand counts
    ("Cottage cheese", "קוטג'", ReadingInput(("קוטג 5%",), ()), []),  # found once normalised
    ("Tnuva milk", "TNUVA", ReadingInput(("Tnuva milk 3%",), ()), []),
    ("Milk", "", ReadingInput((), ()), []),
    ("Milk 3", "תנובה", ReadingInput((), ()), [NUMBER, BRAND]),
])
def test_input_problems(en, brand, given, expected):
    assert input_problems(_reading(en=en, brand=brand), given) == expected


@pytest.mark.parametrize("he, expected", [
    ((), []),
    (("קוטג",), []),
    (("גבינה לבנה", "קוטג רזה"), []),
    (("גבינת קוטג",), [PUBLISHED]),
    (("קוטג 5%",), [PUBLISHED]),                  # the quote mark dropped
    (("שמנ זית",), [PUBLISHED]),                  # a final letter
    (("גבינה", "גבינת  קוטג"), [PUBLISHED]),       # spaces collapsed
])
def test_he_problems(he, expected):
    assert he_problems(_reading(he=he), iter(("קוטג' 5%", "גבינת קוטג", "שמן זית"))) == expected


PUBLISHED_NAMES = ("קוטג' 5%", "גבינת קוטג", "שמן זית")
LONG_AND_SPACED = "גבינה" + " " * 26 + "לבנה"       # 35 characters; "גבינה לבנה" once normalised


@pytest.mark.parametrize("he, kept, left_out", [
    ((), (), ()),
    (("קוטג",), ("קוטג",), ()),
    (("גבינה לבנה", "קוטג רזה", "קוטג'י"), ("גבינה לבנה", "קוטג רזה", "קוטג'י"), ()),
    # a name not 2 to 30 characters
    (("ק", "גבינה"), ("גבינה",), (("ק", HE_LENGTH),)),
    (("קו", "ק" * 30), ("קו", "ק" * 30), ()),
    (("ק" * 31,), (), (("ק" * 31, HE_LENGTH),)),
    # a character outside its set, a control character, a < and a > among them
    (("גבינה", "קוטג!"), ("גבינה",), (("קוטג!", HE_SET),)),
    ((EVERY_HE_CHARACTER,), (EVERY_HE_CHARACTER,), ()),
    (("קוטג\u0007", "<b>"), (), (("קוטג\u0007", HE_SET), ("<b>", HE_SET))),
    (("!",), (), (("!", HE_LENGTH),)),                          # two rules: the first, its length, names it
    # a name equal to a published one, once normalised
    (("גבינה לבנה", "קוטג 5%", "קוטג רזה"), ("גבינה לבנה", "קוטג רזה"), (("קוטג 5%", PUBLISHED),)),
    (("שמנ זית",), (), (("שמנ זית", PUBLISHED),)),               # a final letter
    (("גבינת  קוטג",), (), (("גבינת  קוטג", PUBLISHED),)),       # spaces collapsed
    # two names alike once normalised: the first kept
    (("קוטג'", "קוטג"), ("קוטג'",), (("קוטג", ALIKE),)),
    (("חלב", "גבינה", "חלב"), ("חלב", "גבינה"), (("חלב", ALIKE),)),
    # alike only to a name kept: one left out by another rule keeps none from the names after it
    (("קוטג׳", "קוטג"), ("קוטג",), (("קוטג׳", HE_SET),)),
    ((LONG_AND_SPACED, "גבינה לבנה"), ("גבינה לבנה",), ((LONG_AND_SPACED, HE_LENGTH),)),
    # more than three names: the first three of those left kept
    (("קוטג", "גבינה", "חלב", "לבנה"), ("קוטג", "גבינה", "חלב"), (("לבנה", HE_MANY),)),
    (("ק", "קוטג", "גבינה", "קוטג'", "חלב", "לבנה"), ("קוטג", "גבינה", "חלב"),
     (("ק", HE_LENGTH), ("קוטג'", ALIKE), ("לבנה", HE_MANY))),
    (("קוטג", "גבינה", "חלב", "לבנה", "לבנה"), ("קוטג", "גבינה", "חלב"), (("לבנה", HE_MANY), ("לבנה", ALIKE))),
])
def test_hebrew_names_leave_out_each_name_that_breaks_a_rule(he, kept, left_out):
    """A reading's Hebrew names judged one by one against the product's published names (the owner, 15 December
    2026, after the first tuning pass): each name that breaks a rule of its own is left out and named with that rule,
    as text_problems and he_problems word it, in the reading's order; a name of two rules is named by the first of
    length, set, published, alike. Two names alike keep the first of those left, and more than three keep the first
    three of those left. The names kept pass every Hebrew rule, so a reading with them fails none, and a reading whose
    Hebrew names pass every rule loses none. The published names may come as any iterable, read once."""
    reading = _reading(he=he)
    assert hebrew_names(reading, iter(PUBLISHED_NAMES)) == HebrewNames(kept, left_out)
    whole = [problem for problem in text_problems(reading) if problem.startswith("he: ")]
    whole += he_problems(reading, PUBLISHED_NAMES)
    assert {rule for _, rule in left_out} <= set(whole) and bool(left_out) == bool(whole)
    left = replace(reading, he=kept)
    assert text_problems(left) == [] and he_problems(left, PUBLISHED_NAMES) == []


def test_searched_names_are_en_and_the_hebrew_names_kept():
    """The names the word index files for a reading (the build's, the plan's Task 17, and row C's, Task 14): en, then
    the Hebrew names `hebrew_names` keeps against the product's published names, in the reading's order, the same
    call as the batch's. A name that breaks a rule leaves out that name alone, never the reading's others; the
    published names may come as any iterable, read once."""
    reading = _reading(he=("גבינה לבנה", "קוטג 5%", "קוטג רזה"))
    assert he_problems(reading, PUBLISHED_NAMES) == [PUBLISHED]   # the premise: judged whole, the reading fails
    assert searched_names(reading, iter(PUBLISHED_NAMES)) == ("Cottage cheese", "גבינה לבנה", "קוטג רזה")
    assert searched_names(_reading(he=("שמנ זית", "גבינה")), iter(PUBLISHED_NAMES)) == ("Cottage cheese", "גבינה")
    assert searched_names(_reading(he=()), PUBLISHED_NAMES) == ("Cottage cheese",)
    # every rule of a name's own, not only the published one
    assert searched_names(_reading(he=("קוטג!", "חלב", "חלב", "ק")), iter(PUBLISHED_NAMES)) == ("Cottage cheese", "חלב")


def test_an_ampersand_stays_itself_in_every_rule_that_reads_he_or_the_brand():
    """"&" is in he's set, and so in the brand's (the owner, 15 December 2026, after the tuning passes: a brand the
    input writes with "&" is copied as written). Normalising keeps it, as it keeps "." and "%": a Hebrew name equals a
    published one, or is alike to another, only with its "&" in the same place; a brand is found only in a name that
    writes it with its "&"; the names the word index files and a names file hold it as itself."""
    assert normalize("הד&שולדרס") == "הד&שולדרס"
    published = ("שמפו הד&שולדרס 400 מל", "שמפו ה&ש")
    reading = _reading(en="Head & Shoulders shampoo", he=("הד&שולדרס", "הד שולדרס", "שמפו ה&ש"), brand="הד&שולדרס",
                       size=(Decimal("400"), "ml"))
    assert text_problems(reading) == []                                  # "הד שולדרס" is not alike to "הד&שולדרס"
    sifted = hebrew_names(reading, published)
    assert sifted == HebrewNames(("הד&שולדרס", "הד שולדרס"), (("שמפו ה&ש", PUBLISHED),))
    assert he_problems(replace(reading, he=("שמפו ה & ש",)), published) == []      # spaces around it: another name
    assert input_problems(reading, ReadingInput(published, ())) == []
    assert input_problems(reading, ReadingInput(("שמפו הד שולדרס 400 מל",), ())) == [BRAND]   # copied letter for letter
    kept = replace(reading, he=sifted.kept)
    assert searched_names(kept, published) == ("Head & Shoulders shampoo", "הד&שולדרס", "הד שולדרס")
    body = names_file([kept], DAY)
    assert '"brand": "הד&שולדרס"'.encode() in body
    assert read_names_file(body, {BARCODE: _covered()}).readings == {BARCODE: kept}


@pytest.mark.parametrize("text, expected", [
    ("Breaded scampi", []),
    ("a scam", ["a never phrase: 'scam'"]),
    ("US Kitchen", ["the word 'us'"]),
    ("Bonus", []),
    ("Overinflated party balloons", []),
    ("Inflated party balloons", ["a never phrase: 'inflated'"]),
    ("A   SCAM", ["a never phrase: 'scam'"]),
    ("Fake sale bags", ["a never phrase: 'fake'", "a never phrase: 'fake sale'"]),
    ("You\u2019ll pay less", ["a never phrase: \"you'll pay\""]),
    ("<b>x</b>", [MARKUP]),
    ("x > y", [MARKUP]),
    ("&lt;b&gt;", [MARKUP]),                      # entities read as the site check reads them
    ("Tom &amp; Jerry", []),
    ("We, our and us", ["the word 'our'", "the word 'us'", "the word 'we'"]),
])
def test_page_problems_match_whole_words(text, expected):
    assert page_problems(text) == expected


TORTILLAS = _covered(names={"ramilevy": "טורטיות מחיטה מלאה 6 יח' 360 גרם", "osherad": "טורטיה מלאה 360 גרם"},
                     size=(Decimal("360"), "gml"))


def _counted(count):
    """A product sold by weight whose published name states `count` items."""
    return _covered(names={"ramilevy": f"קיסמים {count} יח' 50 גרם"}, size=(Decimal("50"), "gml"))


def _count(en="Whole wheat tortillas", amount="6", unit="units"):
    return _reading(en=en, size=(Decimal(amount), unit))


@pytest.mark.parametrize("reading, item, expected", [
    (_count(), TORTILLAS, ("Whole wheat tortillas, 6 pack", "added")),
    (_count(amount="6.0"), TORTILLAS, ("Whole wheat tortillas, 6 pack", "added")),
    # not a count beside a weight or a volume
    (_count(), replace(TORTILLAS, size=None), ("Whole wheat tortillas", "none")),
    (_count(), replace(TORTILLAS, size=(Decimal("6"), "unit")), ("Whole wheat tortillas", "none")),
    (_count(amount="360", unit="g"), TORTILLAS, ("Whole wheat tortillas", "none")),
    (replace(_count(), size=None), TORTILLAS, ("Whole wheat tortillas", "none")),
    # a whole number from 2 to 999
    (_count(en="Toothpicks", amount="1"), _counted("1"), ("Toothpicks", "not a whole number from 2 to 999")),
    (_count(en="Toothpicks", amount="2"), _counted("2"), ("Toothpicks, 2 pack", "added")),
    (_count(en="Toothpicks", amount="999"), _counted("999"), ("Toothpicks, 999 pack", "added")),
    (_count(en="Toothpicks", amount="1000"), _counted("1000"), ("Toothpicks", "not a whole number from 2 to 999")),
    (_count(en="Toothpicks", amount="2.5"), _counted("2.5"), ("Toothpicks", "not a whole number from 2 to 999")),
    # standing as a number in a published name
    (_count(amount="8"), TORTILLAS, ("Whole wheat tortillas", "not in a published name")),
    (_count(amount="36"), TORTILLAS, ("Whole wheat tortillas", "not in a published name")),    # inside 360
    # not already in the name
    (_count(en="6 whole wheat tortillas"), TORTILLAS, ("6 whole wheat tortillas", "already in the name")),
    # the longer name passing every check: 60 characters, then 61
    (_count(en="W" * 52), TORTILLAS, ("W" * 52 + ", 6 pack", "added")),
    (_count(en="W" * 53), TORTILLAS, ("W" * 53, "fails a check")),
])
def test_shown_name(reading, item, expected):
    assert shown_name(reading, item) == expected


def test_names_file_round_trip():
    readings = [
        _reading(barcode="7290000000024", en="Olive oil", he=("שמן זית", "שמן"), brand="יד מרדכי",
                 size=(Decimal("1.50"), "l")),
        _reading(barcode="7290000000017", he=(), size=None),
        _reading(barcode="0000000000031", en="Toothpicks", he=("קיסמים",), size=(Decimal("200"), "units")),
    ]
    body = names_file((reading for reading in readings), DAY)
    assert body.decode("utf-8").split("\n") == [
        '{"schema": 1, "registry": "2026-11-23", "lines": 3}',
        '{"barcode": "0000000000031", "en": "Toothpicks", "he": ["קיסמים"], "brand": "", '
        '"size": {"amount": "200", "unit": "units"}}',
        '{"barcode": "7290000000017", "en": "Cottage cheese", "he": [], "brand": "", '
        '"size": {"amount": "", "unit": "none"}}',
        '{"barcode": "7290000000024", "en": "Olive oil", "he": ["שמן זית", "שמן"], "brand": "יד מרדכי", '
        '"size": {"amount": "1.50", "unit": "l"}}',
        "",
    ]
    registry = {reading.barcode: _covered(reading.barcode) for reading in readings}
    assert read_names_file(body, registry) == NamesFile(DAY, {reading.barcode: reading for reading in readings},
                                                        NO_SKIPS)


def test_names_file_of_no_readings():
    body = names_file([], DAY)
    assert body == b'{"schema": 1, "registry": "2026-11-23", "lines": 0}\n'
    assert read_names_file(body, {}) == NamesFile(DAY, {}, NO_SKIPS)


def test_names_file_refuses_a_barcode_twice():
    with pytest.raises(ValueError, match="twice: \\['7290000000017'\\]"):
        names_file([_reading(), _reading(en="Cottage")], DAY)


def _line(barcode, **fields):
    """A names file's line: `barcode`, then the good answer with `fields` in place of its own."""
    return {"barcode": barcode} | _answer(**fields)


def _body(*lines, head=None):
    """A names file of `lines` (a line's object, or its text as given) under `head`, or under the true first line."""
    first = json.dumps({"schema": 1, "registry": "2026-11-23", "lines": len(lines)}) if head is None else head
    texts = [line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines]
    return "".join(f"{text}\n" for text in [first, *texts]).encode("utf-8")


def _head(count):
    return json.dumps({"schema": 1, "registry": "2026-11-23", "lines": count})


A, B = _line("7290000000017"), _line("7290000000024")


@pytest.mark.parametrize("body, reason", [
    (b"", "line 1 is not"),
    (b"\xff\n", "not UTF-8"),
    (_body(head="not json"), "line 1 is not"),
    (_body(head='{"schema": 2, "registry": "2026-11-23", "lines": 0}'), "line 1 is not"),
    (_body(head='{"schema": true, "registry": "2026-11-23", "lines": 0}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-11-23", "lines": 0, "made": "x"}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-11-23"}'), "line 1 is not"),
    (_body(head='{"registry": "2026-11-23", "schema": 1, "lines": 0}'), "line 1 is not"),
    (_body(head=' {"schema": 1, "registry": "2026-11-23", "lines": 0}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-11-23", "lines": "0"}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-11-23", "lines": true}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-11-23", "lines": -1}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "20261123", "lines": 0}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-W48-1", "lines": 0}'), "line 1 is not"),
    (_body(head='{"schema": 1, "registry": "2026-02-30", "lines": 0}'), "line 1: 2026-02-30 is not a day"),
    (_body(A, head=_head(2)), "line 1 counts 2 lines; 1 follow"),
    (_body(A, B, head=_head(1)), "line 1 counts 1 lines; 2 follow"),
    (_body(A, head=_head(0)), "line 1 counts 0 lines; 1 follow"),
    (_body(B, A), "line 3: barcode 7290000000017 out of order or twice"),
    (_body(A, A), "line 3: barcode 7290000000017 out of order or twice"),
    (_body(A, "[1]"), "line 3: not an object with a barcode"),
    (_body("not json"), "line 2: not an object with a barcode"),
    (_body({key: value for key, value in A.items() if key != "barcode"}), "line 2: not an object with a barcode"),
    (_body(A | {"barcode": 7290000000017}), "line 2: not an object with a barcode"),
])
def test_read_names_file_contract(body, reason):
    with pytest.raises(BadNamesFile, match=re.escape(reason)):
        read_names_file(body, {A["barcode"]: _covered(A["barcode"]), B["barcode"]: _covered(B["barcode"])})


def _many(count, failing):
    """A names file of `count` lines in barcode order, its first `failing` failing a check, and a registry of all."""
    lines = [_line(f"{number:013d}", en="x" if number < failing else "Cottage cheese") for number in range(count)]
    return _body(*lines), {line["barcode"]: _covered(line["barcode"]) for line in lines}


def test_read_names_file_one_percent_exactly_passes():
    body, registry = _many(100, 1)
    read = read_names_file(body, registry)
    assert read.skipped == {"not in the registry": 0, "fails a check": 1}
    assert sorted(read.readings) == sorted(registry)[1:]


def test_read_names_file_just_over_one_percent_fails():
    body, registry = _many(99, 1)
    with pytest.raises(BadNamesFile, match=re.escape("1 of 99 lines fail a check, more than 1%")):
        read_names_file(body, registry)


def test_read_names_file_counts_its_skips():
    lines = [_line(f"{number:013d}") for number in range(200)]
    lines[10] = _line(lines[10]["barcode"], en=5)          # fails from_answer
    lines[20] = _line(lines[20]["barcode"], en="x")        # fails text_problems, and the registry has it not
    registry = {line["barcode"]: _covered(line["barcode"]) for line in lines}
    for number in (20, 30, 40, 50):
        del registry[f"{number:013d}"]
    read = read_names_file(_body(*lines), registry)
    assert read.day == DAY
    assert read.skipped == {"not in the registry": 3, "fails a check": 2}
    assert sorted(read.readings) == sorted(set(registry) - {f"{10:013d}"})
    assert read.readings[f"{0:013d}"] == _reading(barcode=f"{0:013d}")
