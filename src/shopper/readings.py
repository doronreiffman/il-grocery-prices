"""A model's reading of a product: the checks it must pass before any of its names is used, the count shown beside a
weight, the page rules for the model's span and the names file (docs/product-names.md, sections 1 and 3; the
product-names plan's Task 11 and its calls 14 to 18). It runs in the site's build on Lambda as well as in the batch on
the Mac, so it imports nothing from the model's SDK (tests/test_dependencies.py).

A reading. `from_answer` reads a model's answer, or a names file's line less its barcode, into a `Reading`, or returns
the shape rule it breaks: an object of exactly en, he, brand and size; en and brand strings; he a list of strings; size
an object of exactly amount and unit, both strings, either {"amount": "", "unit": "none"} for no size or an amount
written as a plain decimal (digits, then a point and digits or nothing: no sign, exponent or space).

The rules on a reading alone (`text_problems`, call 14). Each problem is the rule's own words, so drops can be counted
by rule:

- en: 3 to 60 characters, each A to Z, a to z, 0 to 9, a space or one of % . , ' & / - + ( ); its last word, in any
  case, not a joining word (JOINING, call 16); no web address (call 15), in any case: "www.", or a word followed by
  .com, .net, .org, .il, .io, .co, .info or .biz where a word ends ("Mr.Coffee" holds none); no number followed by
  a weight or volume unit (call 17), with or without a space, in any case, at a word's end ("Milk 500 g" fails, "Omega
  3 gel caps" passes); and nothing `page_problems` finds in it escaped, as a page carries it.
- he: at most three names, each 2 to 30 characters, each a Hebrew letter (alef to tav, U+05D0 to U+05EA, final forms
  among them), A to Z, a to z, 0 to 9, a space or one of % . ' " + & ("&" since the owner's decision of 15 December
  2026, after the tuning passes: a brand the input writes with it is copied as written); no two alike once
  normalised (`shopper.search.normalize`, which keeps "&").
- brand: at most 30 characters of he's set; empty for none.
- size: none, or an amount above zero within `basket.units.bounded`, in one of UNITS.
- No control character (Unicode's category Cc), no "<" and no ">" in any of them, the size's unit included.

The rules against the product's input (`input_problems`): every number in en (digits, then a point or a comma and
digits; a comma read as a point) is, as a number, one of the numbers in the published names and manufacturer strings
("25" does not stand in "250"); a brand that normalises to anything is found, normalised, inside a normalised name or
manufacturer string. `he_problems`: no Hebrew name equal, once normalised, to a published name.

The Hebrew names one by one (`hebrew_names`; the owner, 15 December 2026, after the first tuning pass): a name that
breaks a rule of its own is left out, named by the first it breaks of its length, its set, a published name it equals
once normalised and a name kept before it that it is alike to once normalised (so the first of two alike is kept); of
the names left, the first three are kept and the rest left out as more than three. The names kept pass every Hebrew
rule. The batch writes a reading with the names kept, and `searched_names`, the names the word index files for a
reading, are en and then the names kept: the scorer's row C calls it, and the build's reader will (the plan's Task
17); the batch keeps the names with `hebrew_names`, the same rules.

The page rules (`page_problems`) read a text as the site check reads a page (`basket.check.flatten`: entities
unescaped, whitespace collapsed, curly single quotes straightened, lower case): no "<" or ">"; no NEVER phrase
(`shopper.words.NEVER`) as whole words, a word boundary at both ends ("Breaded scampi" passes, "a scam" does not); no
"we", "our" or "us" (`basket.check.PRONOUNS`: "US Kitchen" fails, "Bonus" passes). The same call serves when the names
file is made, when the build reads it and in the site check, on the same text: `text_problems` passes it en escaped
(`html.escape`), as a page carries it in the model's span (MODEL_SPAN), and the site check passes that span as
written. `flatten` unescapes either back to the name itself, since an escape and its unescaping give the name back.
Read raw, a name would be unescaped once more than on the page: an entity name with no semicolon, which en's set
allows, would turn into a letter ("scam&aacute" into "scam" and an accented a) and hide a phrase that the site check
then finds.

The count (`shown_name`, call 18). When the registry's size is a weight or a volume ("gml") and the reading's size is
in "units", its amount is added to the English name as COUNT_FORM ("Whole wheat tortillas, 6 pack") when it is a
whole number from 2 to 999, stands as a number in one of the product's published names, is not a number in en
already, and the longer name passes `text_problems`. The case names which: "none" (no count beside a weight), "added",
or the first condition failed.

The names file: line 1 exactly `{"schema": 1, "registry": "<day>", "lines": N}`, the registry's day written
YYYY-MM-DD; then N lines in barcode order, none twice, each `{"barcode", "en", "he", "brand", "size"}`, the size as an
answer writes it; JSON with every letter as itself, in UTF-8, each line ending in a new line. `read_names_file`
raises BadNamesFile for bytes that are not UTF-8, a first line not of that form, a count other than the lines', a line
that is not an object with a string barcode, barcodes out of order or twice, or more than MAX_FAILING (1%) of the lines
failing `from_answer` or `text_problems`. Within that bound a failing line is skipped and counted, and so is a line
whose barcode the registry does not hold; a line that fails is counted as failing, whether the registry holds it or not.
"""
import html
import json
import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from basket.check import PRONOUNS, flatten
from basket.units import bounded
from shopper.history import Covered
from shopper.search import normalize
from shopper.words import NEVER

SCHEMA_VERSION = 1
UNITS = ("g", "kg", "ml", "l", "units")
# The model's English name on a page: escaped, in a span of its own, which the site check reads for `page_problems`
# and then cuts out, as it cuts a chain's (docs/product-names.md, section 3).
MODEL_SPAN = '<span class="by-ai" lang="en">{}</span>'
COUNT_FORM = "{en}, {count} pack"
JOINING = ("a", "an", "and", "&", "for", "in", "of", "on", "or", "the", "to", "with")
MAX_FAILING = 0.01

FIELDS = {"en", "he", "brand", "size"}
SIZE_FIELDS = {"amount", "unit"}
NO_SIZE = {"amount": "", "unit": "none"}
PLAIN_DECIMAL = re.compile(r"[0-9]+(?:\.[0-9]+)?")
EN_SHORTEST, EN_LONGEST = 3, 60
EN_SET = re.compile(r"[A-Za-z0-9 %.,'&/()+-]*")
HE_MOST = 3
HE_SHORTEST, HE_LONGEST = 2, 30
HE_SET = re.compile(r"""[\u05d0-\u05eaA-Za-z0-9 %.'"+&]*""")
# The rules a Hebrew name breaks on its own, as text_problems and he_problems word them (`hebrew_names`).
HE_MANY = "he: more than three names"
HE_LENGTH = "he: a name not 2 to 30 characters"
HE_OUTSIDE = "he: a character outside its set"
HE_ALIKE = "he: two names alike once normalised"
HE_PUBLISHED = "he: a name equal to a published one, once normalised"
BRAND_LONGEST = 30
WEB_ADDRESS = re.compile(r"www\.|\w\.(?:com|net|org|il|io|co|info|biz)\b", re.I)
WEIGHT_OR_VOLUME = re.compile(r"\d ?(?:mg|g|gr|grams?|kg|kilos?|kilograms?|ml|cl|l|lt|liters?|litres?|oz)\b", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
NEVER_WHOLE = tuple((phrase, re.compile(rf"\b{re.escape(flatten(phrase))}\b")) for phrase in NEVER)
FEWEST, MOST = 2, 999
HEAD = re.compile(r'\{"schema": (?P<schema>0|[1-9][0-9]*), "registry": "(?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})", '
                  r'"lines": (?P<count>0|[1-9][0-9]*)\}')


@dataclass(frozen=True)
class ReadingInput:
    """What the model is given about a product: its distinct published names and its manufacturer strings,
    placeholders dropped."""
    names: tuple[str, ...]
    makers: tuple[str, ...]


@dataclass(frozen=True)
class Reading:
    """A model's reading of the product with `barcode`: its English name, up to three everyday Hebrew names, the
    pack's brand or "", and the size its names state, (amount, a unit of UNITS), or None."""
    barcode: str
    en: str
    he: tuple[str, ...]
    brand: str
    size: tuple[Decimal, str] | None


@dataclass(frozen=True)
class HebrewNames:
    """A reading's Hebrew names judged one by one (`hebrew_names`): those kept, and each left out with the rule that
    left it out; both in the reading's order."""
    kept: tuple[str, ...]
    left_out: tuple[tuple[str, str], ...]


class BadNamesFile(Exception):
    """A names file that breaks its contract (the module's docstring): none of it is read."""


@dataclass(frozen=True)
class NamesFile:
    """A names file read: the registry's day it was made from, its readings by barcode, and its lines skipped, by
    reason ("not in the registry", "fails a check")."""
    day: date
    readings: dict[str, Reading]
    skipped: dict[str, int]


def from_answer(barcode: str, answer: Mapping) -> Reading | str:
    """The reading `answer` gives the product with `barcode`, or the shape rule it breaks (the module's docstring)."""
    if not isinstance(answer, Mapping) or set(answer) != FIELDS:
        return "answer: not an object of en, he, brand and size"
    en, he, brand, size = answer["en"], answer["he"], answer["brand"], answer["size"]
    if not isinstance(en, str):
        return "en: not a string"
    if not isinstance(he, list) or not all(isinstance(name, str) for name in he):
        return "he: not a list of strings"
    if not isinstance(brand, str):
        return "brand: not a string"
    if (not isinstance(size, Mapping) or set(size) != SIZE_FIELDS
            or not all(isinstance(size[field], str) for field in SIZE_FIELDS)):
        return "size: not an object of amount and unit, both strings"
    if dict(size) == NO_SIZE:
        stated = None
    elif not PLAIN_DECIMAL.fullmatch(size["amount"]):
        return "size: amount not a plain decimal"
    else:
        stated = (Decimal(size["amount"]), size["unit"])
    return Reading(barcode, en, tuple(he), brand, stated)


def _texts(reading: Reading) -> list[str]:
    """Every text of the model's in `reading`: en, each Hebrew name, the brand and the size's unit."""
    unit = [reading.size[1]] if reading.size else []
    return [reading.en, *reading.he, reading.brand, *unit]


def text_problems(reading: Reading) -> list[str]:
    """The rules `reading` breaks that need no input (the module's docstring), each once, in the docstring's order."""
    en, he = reading.en, reading.he
    problems = []
    if not EN_SHORTEST <= len(en) <= EN_LONGEST:
        problems.append("en: not 3 to 60 characters")
    if not EN_SET.fullmatch(en):
        problems.append("en: a character outside its set")
    words = en.split()
    if words and words[-1].lower() in JOINING:
        problems.append("en: ends on a joining word")
    if WEB_ADDRESS.search(en):
        problems.append("en: a web address")
    if WEIGHT_OR_VOLUME.search(en):
        problems.append("en: a weight or a volume after a number")
    problems += [f"en: {problem}" for problem in page_problems(html.escape(en))]
    if len(he) > HE_MOST:
        problems.append(HE_MANY)
    if not all(HE_SHORTEST <= len(name) <= HE_LONGEST for name in he):
        problems.append(HE_LENGTH)
    if not all(HE_SET.fullmatch(name) for name in he):
        problems.append(HE_OUTSIDE)
    if len({normalize(name) for name in he}) < len(he):
        problems.append(HE_ALIKE)
    if len(reading.brand) > BRAND_LONGEST:
        problems.append("brand: over 30 characters")
    if not HE_SET.fullmatch(reading.brand):
        problems.append("brand: a character outside its set")
    if reading.size is not None:
        amount, unit = reading.size
        if amount <= 0:
            problems.append("size: not above zero")
        if not bounded(amount):
            problems.append("size: past its bounds")
        if unit not in UNITS:
            problems.append("size: a unit not in UNITS")
    texts = _texts(reading)
    if any(unicodedata.category(char) == "Cc" for text in texts for char in text):
        problems.append("a control character")
    if any(mark in text for text in texts for mark in "<>"):
        problems.append("markup: < or >")
    return problems


def _numbers(text: str) -> set[Decimal]:
    """The numbers in `text`, a comma read as a point."""
    return {Decimal(found.replace(",", ".")) for found in NUMBER.findall(text)}


def input_problems(reading: Reading, given: ReadingInput) -> list[str]:
    """The rules `reading` breaks against the input the model was given (the module's docstring)."""
    texts = (*given.names, *given.makers)
    problems = []
    if not _numbers(reading.en) <= set().union(*map(_numbers, texts)):
        problems.append("en: a number not in the input")
    brand = normalize(reading.brand)
    if brand and not any(brand in normalize(text) for text in texts):
        problems.append("brand: not in the input")
    return problems


def he_problems(reading: Reading, published: Iterable[str]) -> list[str]:
    """The rule `reading`'s Hebrew names break when one equals, once normalised, a name in `published`."""
    seen = {normalize(name) for name in published}
    if any(normalize(name) in seen for name in reading.he):
        return [HE_PUBLISHED]
    return []


def hebrew_names(reading: Reading, published: Iterable[str]) -> HebrewNames:
    """`reading`'s Hebrew names judged one by one against the product's `published` names (the module's docstring):
    each left out by the first rule it breaks of its length, its set, a published name and a name kept before it, then
    the names left past the first HE_MOST."""
    taken = {normalize(name) for name in published}
    left, met, rules = [], set(), {}
    for place, name in enumerate(reading.he):
        normal = normalize(name)
        if not HE_SHORTEST <= len(name) <= HE_LONGEST:
            rules[place] = HE_LENGTH
        elif not HE_SET.fullmatch(name):
            rules[place] = HE_OUTSIDE
        elif normal in taken:
            rules[place] = HE_PUBLISHED
        elif normal in met:
            rules[place] = HE_ALIKE
        else:
            met.add(normal)
            left.append(place)
    for place in left[HE_MOST:]:
        rules[place] = HE_MANY
    return HebrewNames(tuple(reading.he[place] for place in left[:HE_MOST]),
                       tuple((reading.he[place], rules[place]) for place in sorted(rules)))


def searched_names(reading: Reading, published: Iterable[str]) -> tuple[str, ...]:
    """The names the word index files for `reading` (`shopper.wordindex.Extra.names`): en, then the Hebrew names
    `hebrew_names` keeps against the product's `published` names, in the reading's order (the module's docstring)."""
    return (reading.en, *hebrew_names(reading, published).kept)


def page_problems(text: str) -> list[str]:
    """What the page rules find in `text`, read as the site check reads a page (the module's docstring)."""
    flat = flatten(text)
    problems = ["markup: < or >"] if any(mark in flat for mark in "<>") else []
    problems += [f"a never phrase: {phrase!r}" for phrase, whole in NEVER_WHOLE if whole.search(flat)]
    words = sorted({found.group(0) for found in PRONOUNS.finditer(flat)})
    return problems + [f"the word {word!r}" for word in words]


def shown_name(reading: Reading, item: Covered) -> tuple[str, str]:
    """The English name as a page shows it for `item`, and the count's case (the module's docstring)."""
    en = reading.en
    if item.size is None or item.size[1] != "gml" or reading.size is None or reading.size[1] != "units":
        return en, "none"
    count = reading.size[0]
    if count != int(count) or not FEWEST <= count <= MOST:
        return en, "not a whole number from 2 to 999"
    if count not in set().union(*map(_numbers, item.names.values())):
        return en, "not in a published name"
    if count in _numbers(en):
        return en, "already in the name"
    longer = COUNT_FORM.format(en=en, count=int(count))
    if text_problems(replace(reading, en=longer)):
        return en, "fails a check"
    return longer, "added"


def _line(reading: Reading) -> dict:
    size = NO_SIZE if reading.size is None else {"amount": format(reading.size[0], "f"), "unit": reading.size[1]}
    return {"barcode": reading.barcode, "en": reading.en, "he": list(reading.he), "brand": reading.brand, "size": size}


def names_file(readings: Iterable[Reading], registry_day: date) -> bytes:
    """The names file of `readings`, made from the registry of `registry_day` (the module's docstring). Raises
    ValueError for a barcode given twice."""
    ordered = sorted(readings, key=lambda reading: reading.barcode)
    twice = sorted({first.barcode for first, second in zip(ordered, ordered[1:]) if first.barcode == second.barcode})
    if twice:
        raise ValueError(f"a barcode given twice: {twice}")
    head = {"schema": SCHEMA_VERSION, "registry": registry_day.isoformat(), "lines": len(ordered)}
    return "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in [head, *map(_line, ordered)]).encode("utf-8")


def _head(line: str) -> tuple[date, int]:
    """The registry's day and the count line 1 gives."""
    found = HEAD.fullmatch(line)
    if found is None or int(found["schema"]) != SCHEMA_VERSION:
        raise BadNamesFile(f'line 1 is not {{"schema": {SCHEMA_VERSION}, "registry": "<day>", "lines": <count>}}')
    try:
        return date.fromisoformat(found["day"]), int(found["count"])
    except ValueError:
        raise BadNamesFile(f"line 1: {found['day']} is not a day") from None


def _object(line: str):
    """The JSON value `line` holds, or None when it holds none."""
    try:
        return json.loads(line)
    except ValueError:
        return None


def read_names_file(body: bytes, registry: Mapping[str, Covered]) -> NamesFile:
    """The names file `body`, its readings of the products `registry` holds (the module's docstring)."""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise BadNamesFile("not UTF-8") from None
    lines = text.removesuffix("\n").split("\n")
    day, count = _head(lines[0])
    rest = lines[1:]
    if len(rest) != count:
        raise BadNamesFile(f"line 1 counts {count} lines; {len(rest)} follow")
    readings, failing, unknown, previous = {}, 0, 0, None
    for number, line in enumerate(rest, start=2):
        answer = _object(line)
        if not isinstance(answer, dict) or not isinstance(answer.get("barcode"), str):
            raise BadNamesFile(f"line {number}: not an object with a barcode")
        barcode = answer.pop("barcode")
        if previous is not None and barcode <= previous:
            raise BadNamesFile(f"line {number}: barcode {barcode} out of order or twice")
        previous = barcode
        reading = from_answer(barcode, answer)
        if isinstance(reading, str) or text_problems(reading):
            failing += 1
        elif barcode not in registry:
            unknown += 1
        else:
            readings[barcode] = reading
    if rest and failing / len(rest) > MAX_FAILING:
        raise BadNamesFile(f"{failing} of {len(rest)} lines fail a check, more than {MAX_FAILING:.0%}")
    return NamesFile(day, readings, {"not in the registry": unknown, "fails a check": failing})
