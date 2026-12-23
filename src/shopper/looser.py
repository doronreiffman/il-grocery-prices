"""A looser search: what a search that finds nothing, or says "without", is cut into, and which products may be said to
be without a thing (docs/looser-search.md, "The design"; the looser-search plan's Task 2). The Python twin of
`static/search.js`'s `partsOf`, `fitsWithout` and `takesNear`, which tests/test_looser_js.py holds to it.

The table. `WORDS` is every word the rules know, normalised (`shopper.search.normalize`: final letters plain, no quotes)
and split into Hebrew ("he") and English ("en") where a rule asks which. The script holds the same JSON between two
`/*LOOSER*/` markers, in ASCII, and a test reads it back.

Parts (`parse`). A search's words are read from the first on, and the first rule that fits takes one or more of them:
  1. a "before" word with a word after it: a part about the thing named, the word after it, or the one after that when
     an "added" word stands between ("ללא תוספת סוכר" is about the sugar);
  2. "free" just after a word of rule 5 in the letters a to z, digits and hyphens, and not before a start of "range":
     that word's part becomes one about the thing it names. A word ending in "-free" is one about what stands before;
  3. a size: an amount (at most five digits and three decimals) and a unit, in two words or one; a fraction and a unit
     of kilos or litres; or a unit that stands alone, for one. "וחצי" after kilos or litres adds a half, but not after a
     fraction. It has two forms: the words as typed, and the size word the index files ("1.5kg"; below one, "500g");
  4. a small word: no part;
  5. any other word: itself and, from four characters, itself without a first letter that attaches (ב, ו, ל or מ).
A product holds a part when it holds every word of one of its forms. `adds` is False when the search names a second
thing with no "without" of its own, which cannot be told from a flavour: a word of `also` ("או", "and"), or one that
starts with ו, is no "before" word and is not "וחצי". After a "before" word only the words after its thing count; for
"free", every word does. A word that is itself the thing a "without" names never counts.

Who may say "without" (`fits_without`). A thing is known by the starts of its row in the table, in both languages: the
row with a start the thing starts with or, from four characters, that starts with the thing. A thing with no row is
known by itself. A name is cut into runs of letters and runs of digits, by the index's own test
(`shopper.wordindex`, "Tokens"). It says it is without the thing (`_says`) in one of these ways:
  - a short form of the row ("ללג", "ל.ג");
  - a "said" word, or a lone "ל" that is no litre, before the thing, with an "added" word between them or not;
  - the same before another thing that "ו" or "and" joins this one to ("ללא סוכר ומלח"), or a Hebrew short form of any
    row before "ו" and the thing;
  - "free" after the thing.
A name is cut at "without" (`_left`) when it ends there, or in an "added" word or the first letters of the thing, or
both, after it: chains cut long names short. A product fits when, in this order:
  - a published name says it, or is cut with three letters or more of the thing left;
  - its English name is shown, no published name calls it low in the thing, and that English name says it, or a
    published name is cut and any name of the model's says it.
So a name held back from the pages, whose entry shows no English, finds a product and vouches for nothing.

No near match (`takes_near`). A search about a diet gets none: a wrong one could harm someone. It is one with a word
that holds "free" or ends in "less", or a run of letters that is a "before" or a "low" word or "non", or starts with a
start of `diet` ("לל" opens the short forms), as it stands or without one letter that attaches.
"""
import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import groupby

from basket.units import plain
from shopper.search import normalize
from shopper.wordindex import _letter_or_digit

WORDS: dict = {
    "small": ["של", "עמ"],
    "attached": ["ב", "ו", "ל", "מ"],                    # the letters rule 5 takes off
    "before": {"he": ["בלי", "ללא", "נטול", "נטולת", "נטולי", "ובלי", "וללא", "ונטול", "ונטולת", "ונטולי"],
               "en": ["no", "without"]},
    "said": {"he": ["ללת", "לת"], "en": ["non"]},        # beside the "before" words, in a product's name only
    "added": ["תוספת", "תוספ", "תוס", "תו", "ת", "added"],
    "also": ["או", "and", "or", "nor", "&"],
    "low": ["דל", "דלת", "מופחת", "מופחתת", "מופחתי", "low", "reduced"],
    "units": {"kg": ["קילו", "קילוגרמ", "קג", "kilo", "kilos", "kg"],
              "l": ["ליטר", "ליטרימ", "ל", "liter", "liters", "litre", "litres", "l"],
              "g": ["גרמ", "גר", "ג", "gram", "grams", "g"],
              "ml": ["מיליליטר", "מל", "ml"]},
    "alone": ["קילו", "קילוגרמ", "ליטר", "kilo", "liter", "litre"],
    "fractions": {"0.5": ["חצי", "half"], "0.25": ["רבע", "quarter"]},
    "half_more": "וחצי",
    "vav": "ו",                                          # "and", attached
    "lamed": "ל",                                        # alone in a name, "ללא" cut short, or a litre
    "things": [{"starts": ["גלוטנ", "gluten"], "short": {"he": ["ללג", "לג"], "en": []}},
               {"starts": ["סוכר", "sugar"], "short": {"he": ["ללס", "ללתס", "ללתסכ", "לס", "לתס", "זירו"],
                                                       "en": ["zero", "unsweetened"]}},
               {"starts": ["מלח", "salt"], "short": {"he": ["ללתמ", "ללמ"], "en": ["unsalted"]}},
               {"starts": ["לקטוז", "lactose"], "short": {"he": [], "en": []}},
               {"starts": ["חלב", "milk", "dairy"], "short": {"he": [], "en": []}},
               {"starts": ["בוטנ", "peanut"], "short": {"he": [], "en": []}},
               {"starts": ["אגוז", "nut"], "short": {"he": [], "en": []}},
               {"starts": ["ביצ", "egg"], "short": {"he": [], "en": []}},
               {"starts": ["סויה", "soy"], "short": {"he": [], "en": []}},
               {"starts": ["שומנ", "fat"], "short": {"he": [], "en": []}},
               {"starts": ["קפאינ", "caffeine"], "short": {"he": [], "en": ["decaf"]}},
               {"starts": ["אלכוהול", "alcohol"], "short": {"he": [], "en": []}}],
    "diet": ["לל", "טבעונ", "טיבעונ", "צמחונ", "צמחי", "כשר", "פסח", "חלאל", "פרוו", "פרוה", "פארוו", "צליאק", "אלרג",
             "רגיש", "סוכרת", "גלוטנ", "vegan", "vegetarian", "veggie", "plant", "kosher", "passover", "halal", "parve",
             "pareve", "gluten", "celiac", "coeliac", "allerg", "sensitiv", "intoleran", "diabet"],
    "diet_attached": ["ו", "ה", "ל", "ב", "ש", "מ", "כ"],     # the letters `takes_near` takes off
}
BEFORE = frozenset(WORDS["before"]["he"] + WORDS["before"]["en"])
CUT = frozenset(WORDS["before"]["he"] + WORDS["said"]["he"])        # what a name cut at "without" ends in
SAID = CUT | BEFORE | frozenset(WORDS["said"]["en"])
UNIT = {word: unit for unit, words in WORDS["units"].items() for word in words}
FRACTION = {word: Decimal(amount) for amount, words in WORDS["fractions"].items() for word in words}
SMALLER = {"kg": "g", "l": "ml"}                                    # what less than one kilo or litre is written in
SHORT_HEBREW = frozenset(word for row in WORDS["things"] for word in row["short"]["he"])
NOT_NEAR = BEFORE | frozenset(WORDS["low"]) | frozenset(WORDS["said"]["en"])
DIET = tuple(WORDS["diet"])
ATTACHED_FROM = 4                    # the characters a word needs for its first letter to come off
START_FROM = 4                       # the characters a half-typed thing needs to find its row
LEFT_ENOUGH = 3                      # the letters of the thing a cut name needs to say it alone
AMOUNT = re.compile(r"([0-9]{1,5}(?:\.[0-9]{1,3})?)(.*)")           # and what is joined to it
LATIN = re.compile(r"[a-z0-9-]+")
FREE = "-free"


@dataclass(frozen=True)
class Part:
    """What a product must hold (the module's docstring, "Parts")."""
    forms: tuple[tuple[str, ...], ...]   # a product holds the part in any one form, by holding all the form's words
    without: bool = False                # forms is then the one word of the thing
    size: bool = False


@dataclass(frozen=True)
class Parsed:
    parts: tuple[Part, ...]
    adds: bool                           # False: a second thing with no "without" of its own, so nothing is added


def parse(words: Sequence[str]) -> Parsed:
    """The parts of a normalised search's words, and whether the looser step may add products (the module's docstring,
    "Parts")."""
    parts = []
    things = set()                       # the places of the words a "without" names
    since = len(words)                   # the place a second thing counts from
    ordinary_at = None                   # the place of the word the last part was made of, by rule 5
    at = 0
    while at < len(words):
        word = words[at]
        size = _size(words, at)
        if word in BEFORE and at + 1 < len(words):
            thing = at + 2 if words[at + 1] in WORDS["added"] and at + 2 < len(words) else at + 1
            parts.append(Part(((words[thing],),), without=True))
            things.add(thing)
            since = min(since, thing + 1)
            at = thing + 1
        elif word == "free" and ordinary_at == at - 1 and LATIN.fullmatch(words[at - 1]) and not (
                at + 1 < len(words) and "range".startswith(words[at + 1])):
            parts[-1] = Part(((words[at - 1],),), without=True)
            things.add(at - 1)
            since = 0
            at += 1
        elif word.endswith(FREE) and word != FREE:
            parts.append(Part(((word.removesuffix(FREE),),), without=True))
            things.add(at)
            since = 0
            at += 1
        elif size:
            used, filed = size
            parts.append(Part((tuple(words[at:at + used]), (filed,)), size=True))
            at += used
        else:
            if word not in WORDS["small"]:
                parts.append(Part(_forms(word)))
                ordinary_at = at
            at += 1
    second = any(_second(words[place]) for place in range(since, len(words)) if place not in things)
    return Parsed(tuple(parts), not second)


def _forms(word: str) -> tuple[tuple[str, ...], ...]:
    if len(word) >= ATTACHED_FROM and word[0] in WORDS["attached"]:
        return (word,), (word[1:],)
    return ((word,),)


def _second(word: str) -> bool:
    """Whether a word names a second thing: "or" and "and", or a word they are attached to."""
    attached = word.startswith(WORDS["vav"]) and word not in BEFORE and word != WORDS["half_more"]
    return attached or word in WORDS["also"]


def _at(words: Sequence[str], place: int) -> str:
    """The word at a place, or "" past the last."""
    return words[place] if place < len(words) else ""


def _size(words: Sequence[str], at: int) -> tuple[int, str] | None:
    """How many words from the place `at` make a size, and the size word the index files; None when they make none."""
    word, after = words[at], _at(words, at + 1)
    typed = AMOUNT.fullmatch(word)
    if typed:
        amount, unit, used = Decimal(typed[1]), UNIT.get(typed[2] or after), 1 if typed[2] else 2
    elif word in FRACTION and UNIT.get(after) in SMALLER:
        amount, unit, used = FRACTION[word], UNIT[after], 2
    elif word in WORDS["alone"]:
        amount, unit, used = Decimal(1), UNIT[word], 1
    else:
        return None
    if unit is None:
        return None
    if unit in SMALLER:
        if word not in FRACTION and _at(words, at + used) == WORDS["half_more"]:
            amount, used = amount + Decimal("0.5"), used + 1
        if amount < 1:
            amount, unit = amount * 1000, SMALLER[unit]
    return used, plain(amount) + unit


def _kind(char: str) -> str:
    """"letter", "digit" or "": the index's own test, and `str.isalpha`, which is true of the categories L alone."""
    if not _letter_or_digit(char):
        return ""
    return "letter" if char.isalpha() else "digit"


def _runs(name: str) -> list[str]:
    """A normalised name's runs of letters and runs of digits, in order."""
    return ["".join(run) for kind, run in groupby(name, _kind) if kind]


def _row(thing: str) -> tuple[tuple[str, ...], frozenset[str]]:
    """The starts a thing is known by, and its short forms (the module's docstring, "Who may say")."""
    half_typed = len(thing) >= START_FROM
    for row in WORDS["things"]:
        if any(thing.startswith(start) or (half_typed and start.startswith(thing)) for start in row["starts"]):
            return (*row["starts"], thing), frozenset(row["short"]["he"] + row["short"]["en"])
    return (thing,), frozenset()


def _says(name: str, starts: tuple[str, ...], short: frozenset[str]) -> bool:
    """Whether one name says it is without the thing."""
    runs = _runs(name)

    def held(place: int) -> bool:                      # the thing
        return _at(runs, place).startswith(starts)

    def joined(place: int) -> bool:                    # the thing, "and" attached to it
        run = _at(runs, place)
        return run.startswith(WORDS["vav"]) and run[1:].startswith(starts)

    for at, run in enumerate(runs):
        lamed, after = run == WORDS["lamed"], _at(runs, at + 1)
        if run in short or (lamed and run + after in short):
            return True
        if run in SHORT_HEBREW and joined(at + 1):
            return True
        if run == "free" and at and held(at - 1):
            return True
        litre = lamed and at > 0 and not runs[at - 1].isalpha()        # "1ל": a run of digits stands right before
        if run in SAID or (lamed and not litre):
            thing = at + 2 if after in WORDS["added"] else at + 1
            if held(at + 1) or held(thing) or joined(thing + 1) or (_at(runs, thing + 1) == "and" and held(thing + 2)):
                return True
    return False


def _left(name: str, starts: tuple[str, ...]) -> int | None:
    """How many letters of the thing are left in a name cut at "without"; None for a name that is not cut there."""
    runs = _runs(name)
    ends = [place for place, run in enumerate(runs) if run in CUT]
    if not ends:
        return None
    rest = runs[ends[-1] + 1:]
    if rest and rest[0] in WORDS["added"]:
        rest = rest[1:]
    if not rest:
        return 0
    return len(rest[0]) if len(rest) == 1 and any(start.startswith(rest[0]) for start in starts) else None


def _low(name: str, starts: tuple[str, ...]) -> bool:
    """Whether a name calls the product low in the thing, or reduced."""
    runs = _runs(name)
    return any(run in WORDS["low"] and after.startswith(starts) for run, after in zip(runs, runs[1:]))


def fits_without(entry: list, thing: str) -> bool:
    """Whether a name that may vouch for it says a product is without `thing`, a normalised word (the module's
    docstring, "Who may say"). `entry` is a word entry, as `shopper.wordindex` files it."""
    starts, short = _row(thing)
    published, model = entry[4:4 + entry[3]], entry[4 + entry[3]:]
    left = [letters for name in published if (letters := _left(name, starts)) is not None]
    if any(_says(name, starts, short) for name in published) or any(letters >= LEFT_ENOUGH for letters in left):
        return True
    if entry[2] == "" or any(_low(name, starts) for name in published):
        return False
    if _says(normalize(entry[2]), starts, short):
        return True
    return bool(left) and any(_says(name, starts, short) for name in model)


def takes_near(words: Sequence[str]) -> bool:
    """Whether a search may show near matches: not one about a diet (the module's docstring, "No near match")."""
    for word in words:
        if "free" in word or word.endswith("less"):
            return False
        for run in _runs(word):
            for form in (run, run[1:]) if run[0] in WORDS["diet_attached"] else (run,):
                if form in NOT_NEAR or form.startswith(DIET):
                    return False
    return True
