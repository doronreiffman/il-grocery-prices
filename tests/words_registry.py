"""A seeded synthetic registry for the word index's tests (`tests/test_wordindex.py`) and the brute-force answer the
index is checked against. Everything is made here from a seeded `random.Random`: barcodes, names, sizes and the model's
names; nothing reads the clock.

`registry(n, seed)` gives `n` covered products whose names are drawn from a small vocabulary by Zipf weights (the first
word of a list the most common), Hebrew mostly and Latin now and then, with punctuation inside a word ("דאו.דריי",
"3%", "coca-cola", "1.5L"), quotes the normalising drops ("קוטג'", 'בד"צ'), final letters, a Hebrew point (category Mn)
and a letter outside the basic plane (U+1D400), and some with a size. `extras(covered, seed)` gives about half of them
model names. `brute(entries, query, today)` is what the word index must add to today's list, worked from every entry
with no index at all; `brute_looser`, `brute_near` and `brute_respelt` are the same for the looser search, its near
matches and its close spellings."""
import random
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import date
from decimal import Decimal
from functools import cache
from itertools import takewhile

from shopper.history import Covered
from shopper.looser import BEFORE, NEAR, NEAR_PARTS, UNIT, WITHOUT, WORDS, Part, fits_without, parse, takes_near
from shopper.search import normalize
from shopper.wordindex import SHOWN, Extra, order_key, tokens

COLUMNS = ("shufersal-deal", "ramilevy", "osherad", "carrefour-city", "yochananof")
HEBREW = ("חלב", "שוקולד", "גבינה", "תנובה", "לבן", "מריר", "יוטבתה", "טרי", "קוטג'", "שמנת", "חלבון", "שוקולדים",
          "דאו.דריי", "3%", "5%", "9%", "לחם", "מלא", "פרוס", "במבה", "ביסלי", "גריל", "אסם", "עלית", "קפה", "נמס",
          "פסטה", "ספגטי", "רוטב", "עגבניות", "שמן", "זית", "כתית", "מים", "מינרלים", "סודה", "תפוזים", "אורז",
          "בסמטי", "סוכר", "קמח", "לבנה", "משקה", "סויה", 'בד"צ', "חטיף", "פִיתה", "ש.ב.", "גבינות", "צהובה")
LATIN = ("Milk", "chocolate", "DARK", "coca-cola", "Zero", "cheese", "cottage", "diet", "max", "\U0001d400lpha",
         "choco", "light", "1.5L", "Tnuva", "elite")
ENGLISH = ("milk", "chocolate", "cheese", "bread", "coffee", "pasta", "oil", "water", "snack", "rice", "sugar", "flour",
           "yogurt", "cream", "juice", "orange", "dark", "white", "olive", "\U0001d400lpha")
SIZES = (None, None, None, (Decimal("80"), "gml"), (Decimal("250"), "gml"), (Decimal("500"), "gml"),
         (Decimal("1000"), "gml"), (Decimal("1500"), "gml"), (Decimal("6"), "unit"))
FIRST = date(2026, 10, 1)


def _zipf(words: tuple[str, ...]) -> list[float]:
    return [1 / rank for rank in range(1, len(words) + 1)]


def _words(rng: random.Random, count: int) -> list[str]:
    hebrew, latin = rng.choices(HEBREW, _zipf(HEBREW), k=count), rng.choices(LATIN, _zipf(LATIN), k=count)
    return [latin[n] if rng.random() < 0.15 else hebrew[n] for n in range(count)]


def registry(n: int, seed: str) -> dict[str, Covered]:
    """`n` covered products, each named in one to three columns; a column's name is the product's words, shuffled, now
    and then with one more; the title is the longest name, a tie to the first in code-point order, as the registry has
    it."""
    rng = random.Random(seed)
    covered = {}
    for number in range(n):
        code = f"7290{number:09d}"
        base = _words(rng, rng.randint(1, 3))
        names = {}
        for column in sorted(rng.sample(COLUMNS, rng.randint(1, 3))):
            words = rng.sample(base, len(base))
            if rng.random() < 0.3:
                words.append(_words(rng, 1)[0])
            names[column] = " ".join(words)
        title = min(names.values(), key=lambda name: (-len(name), name))
        covered[code] = Covered(code=code, title=title, names=names, size=rng.choice(SIZES), first_covered=FIRST,
                                last_wide={column: FIRST for column in names})
    return covered


def extras(covered: dict[str, Covered], seed: str) -> dict[str, Extra]:
    """Model names for about half the products: an English name of one to three words, shown or (one time in five,
    as for a held reading) not, then none to two everyday Hebrew names."""
    rng = random.Random(seed)
    found = {}
    for code in sorted(covered):
        if rng.random() < 0.5:
            continue
        english = " ".join(rng.choices(ENGLISH, _zipf(ENGLISH), k=rng.randint(1, 3))).capitalize()
        hebrew = tuple(" ".join(_words(rng, rng.randint(1, 2))) for _ in range(rng.randint(0, 2)))
        found[code] = Extra(shown=english if rng.random() < 0.8 else "", names=(english, *hebrew))
    return found


@cache
def _starts(names: tuple[str, ...]) -> frozenset[str]:
    """Every start, one character or more, of every token of the names."""
    return frozenset(token[:end] for name in names for token in tokens(name) for end in range(1, len(token) + 1))


def _matches(entry: list, words: list[str]) -> bool:
    starts = _starts(tuple(entry[4:]))
    return all(word in starts for word in words)


def matches(entry: list, query: str) -> bool:
    """The word index's match, worked without the index: every word of the normalised query starts some token of some
    name of the entry."""
    return _matches(entry, normalize(query).split(" "))


def brute(entries: list[list], query: str, today: list[list]) -> list[str]:
    """The barcodes the word index must add to `today`, in order: none when today's list is full or no word has two
    characters (the index is not read); else every entry that matches and is not in `today`, ranked by `order_key`,
    the first `SHOWN - len(today)`."""
    words = normalize(query).split(" ")
    if len(today) >= SHOWN or not any(len(word) >= 2 for word in words):
        return []
    known = {entry[0] for entry in today}
    found = [entry for entry in entries if entry[0] not in known and _matches(entry, words)]
    return [entry[0] for entry in sorted(found, key=lambda entry: order_key(query, entry))][:SHOWN - len(today)]


# A second registry, for the looser search (tests/test_looser.py; docs/looser-search.md): names that say what a product
# is without, in a chain's words, in a short form, in English or cut short, or that hold the thing after all. Its words
# are picked so that today's search, which looks inside a word too, finds no product here that the index does not.

GOODS = (("עוגיות", "cookies"), ("לחם", "bread"), ("חטיף", "snack"), ("שוקולד", "chocolate"), ("קולה", "cola"),
         ("מיונז", "mayonnaise"), ("גרנולה", "granola"), ("יוגורט", "yogurt"))
TASTES = ("וניל", "קוקוס", "לימון", "מלא", "בטעם תות", "פחית", "1.5 ליטר", "חצי קילו")
CLAIMS = ("ללא סוכר", "עם סוכר", "ללא גלוטן", "חלב", 'לל"ג', "בלי חלב", "ל.גלוטן", 'ללת"ס', "ללא", "ללא תוספת סוכר",
          "עם בוטנים", "דל לקטוז", "ללא לקטוז", "ללא סוכרזית", "ללא ג", "נטול סוכר ומלח", "גלוטן", "זירו")
ENGLISH_CLAIMS = ("sugar free", "with sugar", "gluten-free", "milk", "no added sugar", "with peanuts", "low lactose",
                  "without milk", "free range", "zero")
THINGS = ("סוכר", "גלוטן", "חלב", "בוטנים", "לקטוז", "מלח", "sugar", "gluten", "milk", "peanut")
TYPED_SIZES = ("2 קילו", "חצי קילו", "1.5 ליטר", "ליטר וחצי", "80 גרם", "2kg", "500 ml")


def loose_registry(n: int, seed: str) -> tuple[dict[str, Covered], dict[str, Extra]]:
    """`n` covered products, each named in one or two columns, and the model's names of about half: an English name,
    shown or (one time in five, as for a held reading) not, and now and then a Hebrew one."""
    rng = random.Random(seed)
    covered, model = {}, {}
    for number in range(n):
        code = f"7291{number:09d}"
        [(hebrew, english)] = rng.choices(GOODS, _zipf(GOODS))

        def named() -> str:
            more = rng.choices(TASTES, k=rng.randint(0, 1)) + rng.choices(CLAIMS, _zipf(CLAIMS), k=rng.randint(0, 1))
            return " ".join([hebrew, *rng.sample(more, len(more))])

        names = {column: named() for column in sorted(rng.sample(COLUMNS, rng.randint(1, 2)))}
        title = min(names.values(), key=lambda name: (-len(name), name))
        covered[code] = Covered(code=code, title=title, names=names, size=rng.choice(SIZES), first_covered=FIRST,
                                last_wide={column: FIRST for column in names})
        if rng.random() < 0.5:
            claims = rng.choices(ENGLISH_CLAIMS, _zipf(ENGLISH_CLAIMS), k=rng.randint(0, 2))
            name = " ".join([english, *claims]).capitalize()
            model[code] = Extra(shown=name if rng.random() < 0.8 else "",
                                names=(name, *(named() for _ in range(rng.randint(0, 1)))))
    return covered, model


def loose_searches(entries: list[list], seed: str) -> list[str]:
    """Searches made of the products' own words: two a product, and two more with each word cut to three letters."""
    rng = random.Random(seed)
    found = set()
    for entry in entries:
        # "cookies" is a token as "cooky" too, which stands in no name: were it drawn, the seed would give other searches
        # than those tests/test_looser.py pins
        words = sorted({token for name in entry[4:] for token in tokens(name) if len(token) > 1 and token in name})
        first, second, size = rng.choice(words), rng.choice(words), rng.choice(TYPED_SIZES)
        thing, other = rng.sample(THINGS, 2)
        made = (f"{first} של {second}", f"{first} ב{second}", f"{first} {size}", f"ללא {thing}", f"{first} בלי {thing}",
                f"no {thing} {first}", f"{first} {thing} free", f"{thing}-free {first}",
                f"{first} ללא {thing} ו{other}", f"{first} ללא {thing} וללא {other}")
        found.update(rng.sample(made, 2))
        found.update(" ".join(word[:3] for word in search.split(" ")) for search in rng.sample(made, 2))
    return sorted(found)


def _held(entry: list, part: Part) -> tuple[str, ...] | None:
    """The first form of a part the product holds."""
    starts = _starts(tuple(entry[4:]))
    return next((form for form in part.forms if all(word in starts for word in form)), None)


def brute_looser(entries: list[list], query: str, today: list[list]) -> tuple[list[str], dict[str, tuple[str, ...]]]:
    """What the looser search shows, worked from every entry with no index: the barcodes in order, and the words each
    product it brought matched on. The word index's own answer stands when it shows something and the search has no
    "without", or when the search is sizes alone. Every product is judged by its word entry. `today` is under 50."""
    parsed = parse(normalize(query).split(" "))
    by_code = {entry[0]: entry for entry in entries}
    listed = [entry[0] for entry in today] + brute(entries, query, today)
    first = sorted(listed, key=lambda code: order_key(query, by_code[code]))
    things = parsed.things
    if (first and not things) or all(part.size for part in parsed.parts):
        return first, {}

    def fits(code: str) -> bool:
        return all(fits_without(by_code[code], thing) for thing in things)

    matched = {}
    for code, entry in by_code.items():
        forms = [_held(entry, part) for part in parsed.parts]
        if None not in forms and fits(code):
            matched[code] = tuple(word for form in forms for word in form)
    kept = [code for code in first if fits(code)]
    others = sorted(matched.keys() - set(first),
                    key=lambda code: order_key(" ".join(matched[code]), by_code[code], query))
    shown = (kept + others if parsed.adds else kept)[:SHOWN]
    return shown, {code: matched[code] for code in shown if code not in kept}


def near_searches(entries: list[list], seed: str) -> list[str]:
    """Searches of three parts or more, two words of a product in each, which few products hold whole."""
    rng = random.Random(seed)
    found = set()
    for entry, another in zip(entries, rng.sample(entries, len(entries))):
        words, others = ([word for name in item[4:] for word in name.split(" ")] for item in (entry, another))
        first, second, other, size = rng.choice(words), rng.choice(words), rng.choice(others), rng.choice(TYPED_SIZES)
        made = (f"{first} {second} {other}", f"{first} {second} {other[:3]}", f"{first} {second} תלמה",
                f"{first} עם {second} {size}", f"{first} {second} {other} {size}", f"{size} {other} ב{first}",
                f"{first} {second} {other[:1]}")
        found.update(rng.sample(made, 2))
    return sorted(found)


def brute_near(entries: list[list], query: str) -> tuple[list[str], dict[str, tuple[str, ...]]]:
    """The near matches of a search `brute_looser` finds nothing for, worked from every entry with no index: the
    barcodes in order, and the words of the parts each holds, a word held only as a whole token."""
    words = normalize(query).split(" ")
    parts = parse(words).parts
    looked_up = [part for part in parts if all(any(len(word) > 1 for word in form) for form in part.forms)]
    if len(parts) < NEAR_PARTS or len(looked_up) < 2 or all(part.size for part in parts) or not takes_near(words):
        return [], {}
    groups, matched = [], {}
    for place, lacked in enumerate(parts):
        group = []
        for entry in entries:
            whole = {token for name in entry[4:] for token in tokens(name)}
            held = [[form for form in part.forms if whole.issuperset(form)] for part in parts]
            if [number for number, forms in enumerate(held) if not forms] == [place]:
                matched[entry[0]] = tuple(word for forms in held if forms for word in forms[0])
                group.append(entry)
        group.sort(key=lambda entry: order_key(" ".join(matched[entry[0]]), entry, query))
        groups.append((not lacked.size, len(group), place, [entry[0] for entry in group]))
    shown = [code for *_, codes in sorted(groups) for code in codes][:NEAR]
    return shown, {code: matched[code] for code in shown}


def _made(word: str, letters: Iterable[str], wrong_from: int = 5) -> set[str]:
    """Every spelling one letter away from a typed word: a letter taken out, one of `letters` put in at each place, two
    neighbours swapped and, from `wrong_from` letters, a letter replaced by one of `letters`."""
    made = {word[:at] + word[at + 1:] for at in range(len(word))}
    made |= {word[:at] + letter + word[at:] for at in range(len(word) + 1) for letter in letters}
    made |= {word[:at] + word[at + 1] + word[at] + word[at + 2:] for at in range(len(word) - 1)}
    if len(word) >= wrong_from:
        made |= {word[:at] + letter + word[at + 1:] for at in range(len(word)) for letter in letters}
    return made - {word}


@cache
def _spelt(names: tuple[tuple[str, ...], ...]) -> tuple[Counter, list[str]]:
    """The words a close spelling may be, each with the count of products that hold it, and every letter they are made
    of. `names` is each product's names."""
    count = Counter()
    for held in names:
        words = {"".join(takewhile(str.isalpha, token)) for name in held for token in tokens(name)}
        count.update(word for word in words if len(word) >= 4)
    return count, sorted({letter for word in count for letter in word})


# The words of the table, of four letters or more, that keep a search from near matches: a diet's, a food's, a "low" one
AVOIDING = {word for row in ("diet", "diet_inside", "diet_words", "diet_things", "things_whole", "spelled_whole", "low")
            for word in WORDS[row] if len(word) >= 4}
AVOIDING |= {start for row in WORDS["things"] for start in row["starts"] if len(start) >= 4}


def brute_respelt(entries: list[list], query: str, todays: Callable[[str], list[list]]) -> tuple[str, list[str]]:
    """What a search that shows nothing, or near matches, is read as and the barcodes that search shows, worked from
    every entry with no index and no list of words: ("", []) when no close spelling finds a product, or the search may
    have none. The close spellings are made from the typed word, none is compared with it."""
    words = normalize(query).split(" ")
    parsed = parse(words)
    half = {word for word in words if len(word) >= 2 and any(whole.startswith(word) for whole in (*WITHOUT, "free"))}
    if parsed.things or half - {"with"} or not takes_near(words) or all(part.size for part in parsed.parts):
        return "", []
    if set(words) & set(WORDS["without_else"]):
        return "", []
    count, letters = _spelt(tuple(tuple(entry[4:]) for entry in entries))
    long = [word for word in words if len(word) >= 4 and word.isalpha() and word not in UNIT]
    unknown = [word for word in long if not any(known.startswith(word) for known in count)]
    if len(unknown) != 1 or {word[0] for word in long} - {known[0] for known in count}:    # a letter with no word
        return "", []
    said, starts = {*WITHOUT, "free"}, {unknown[0][:end] for end in range(3, len(unknown[0]))}
    if _made(unknown[0], set("".join(said)), 4) & said or starts & BEFORE:                     # a "without" gone wrong
        return "", []
    if _made(unknown[0], set("".join(AVOIDING))) & AVOIDING:           # a word of the table, held by a name or not
        return "", []
    close = [word for word in _made(unknown[0], letters) if word in count and word[0] == unknown[0][0]]
    if any(not takes_near([word]) for word in close):                  # it may be a thing to avoid, or a diet's word
        return "", []
    for word in sorted(close, key=lambda word: (-count[word], word))[:3]:
        text = " ".join(word if typed == unknown[0] else typed for typed in words)
        shown, _ = brute_looser(entries, text, todays(text))
        if shown:
            return text, shown
    return "", []
