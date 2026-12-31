"""The word index: every start of every word of every product name, filed in small JSON files beside today's search
pieces, and the Python twin of its lookup and ranking, which the tests of `static/search.js` hold the script to
(docs/product-names.md, section 5; the product-names plan's Task 1 and its calls 2 to 9).

Names. Every name is compared after `shopper.search.normalize`. A product's names are its published names (the
normalised title first, then its other columns' names, distinct and sorted), then its size words not already a name,
then the model's names (`Extra.names`: the English name first, then the everyday Hebrew names), each once and none equal
to an earlier name. Size words count as published. They are filed only for a size in grams or millilitres (the registry
does not tell the two apart): "80g" and "80ml", and from 1,000 also "1.5kg" and "1.5l"; a count files none.

The word entry is `[barcode, title as published, English as shown or "", p, name_0, ..., name_n]`: the names from
name_0, the first `p` of them published. A held or search-only reading has its English searched but shows "". Today's
entry (`shopper.search`) is read in the same layout by `as_word_entry`, every name published and no English.

Tokens. Each space-separated word of a name is a token, and so is each longest run inside it of letters and digits
(Unicode categories L and N, tested a character at a time, never with `\\w`): "דאו.דריי" gives itself, "דאו" and
"דריי"; "3%" gives "3%" and "3". And a token that ends in "ies", all letters a to z with two or more before it, is a
token in its "y" form too: "strawberry" does not start "strawberries", so without it a search would find none of them.
The name itself, and what is shown, stay as they are. A product matches a search when every word of the search, of one
character or more, starts some token of some name.

Nodes and files. Every start of two or more characters of any product's token is a node, holding the products with a
token that starts with it. A node whose products' entries, in name order (normalised title, then barcode), make one
JSON list of at most `limit` bytes is a leaf, one file. A bigger node is cut into parts of at most `limit` bytes,
numbered from 0, in the order a search of its prefix ranks them: all its products when the prefix is itself a whole
token of some product, else only the first `TOP`. A big node has a child node for each next character of its products'
longer tokens; a leaf has none, since it already holds every product below it. A node's file is
`search/w/<hex>-<hex>...json`, each character's code point in at least four lower-case hex digits, and a part's
`search/w/<hex>-...<hex>.<n>.json`. The manifest, `search/w/manifest.json`, is `{"v": 1, "nodes": {prefix: [count,
parts, whole]}}`: the node's product count, its number of parts (0 for a leaf) and 1 when the prefix is a whole token.
`files` yields each node file as it is made, then the words by first letter, and the manifest last, so a build never
holds the whole index; the manifest has its own cap, `MANIFEST_MAX`, which the build applies (Task 3). The node files
carry no version of their own: only the manifest has `v`. The keys are fixed, so a change to the entry's layout needs
new keys, not only a new `v`: an upload that stopped part-way would leave the morning before's manifest beside node
files of the new layout, and a browser's cache can pair them either way.

The words by first letter (q69: docs/typo-search-plan.md), for a search with one letter wrong. Each token of each name
of a product is listed as its letters up to the first character that is none (a letter: Unicode category L), when they
are `SPELL_FROM` or more, counted by code point: "omega3" as "omega", "coca-cola" as "coca", "b12" not at all. So a
typed word of `SPELL_FROM` letters or more, and of letters alone, starts a token exactly when it starts a listed word.
Beside each word stands the count of products that hold it, a product counted once. One file for each first letter that
has a word, `search/w/spell/<hex>.json`, the letter's code point in at least four hex digits, its words in code-point
order: no node's file has a "/" after `search/w/`, so none has that key. The manifest does not name these files. `files`
holds them to no limit: the build writes `EMPTY_SPELLINGS` in place of one over `PIECE_MAX`, and no close spelling is
then offered for its letter.

Picking a file. Each search word of two or more characters walks its starts from two characters: a start missing from
the manifest means no product has a token starting with the word, so none matches; a leaf ends the walk; a big node
ends it where the word ends. Of the nodes the words end on, the lookup reads the leaf with the fewest products, else
the whole-token node with the fewest, else the part-typed start with the fewest; a tie goes to the shorter prefix, then
the first in code-point order. A one-character word only filters.

The ranking. For a search `q` (normalised) and its words, the first step that fits a product wins:
  1. a name equals q;
  2. for an English search alone, a name says it is the thing asked for ("An English search", below);
  3. the title (name_0) starts with q;
  4. another name starts with q;
  5. one name holds every word as a whole token;
  6. one name has every word starting one of its tokens;
  7. every word starts a token of some name;
  8. none of these (today's search found it inside a name).
Within step 2, the fewer words stand before those asked for, the earlier. Within a step, a product whose step a
published name satisfies comes before one only a model's name satisfies (for step 7: every word by a published name;
for step 8: a published name holding q). Ties go to the normalised title, then the barcode.

An English search (docs/search-order-and-typos.md, change 1) has a letter a to z and no Hebrew one. In English the
thing itself usually ends the name: "vanilla ice cream" is ice cream, "ice cream scoop" is not. It is always the search
as typed that is asked, also when a looser match is ranked by other words (`shopper.looser`).
  - A name's main phrase (`main_phrase`) is its words up to the first joining word of `PHRASE` that has a word before
    it, or the first word that opens with "(", neither kept, or through the first word that ends in a comma, kept
    without it. Then the pack words of `PHRASE` and the amounts at its end go, one after another. An amount is a whole
    word of digits 0 to 9 and the marks .,/%x*- with or without letters after them: "82.5%", "6x330ml".
  - What the search asks for (`_asked`): the pack words and amounts at its end are set aside in the same way, and with
    no word left no name fits.
  - A name fits when its main phrase ends with the words left, each whole, the last of them perhaps in the plural: an
    "s" after it ("lemon" fits "organic lemons", never "lemonade"), an "es" after one of `PHRASE`'s endings ("dish" fits
    "glass dishes", "tub" no "tubes"), or a word in "ies" whose "y" form it is ("Tokens": "cherry" fits "frozen
    cherries", "ty" no "ties"). And each word set aside is a word of that same name, a comma after it or not. So "milk
    3%" asks for a milk whose name says 3%. A product goes by its name with the fewest words before them, a tie to a
    published one.

The lookup. `today` is the list today's search shows (at most 50). When it holds 50, or no word has two characters,
no word file is read and the list is `today` ranked. Otherwise the manifest is read; a manifest missing, unreadable or
of another version, or a search no node fits, also gives `today` ranked. From a leaf, every match not in `today` is
added. From a big node, a one-word search reads the parts in order until it has enough matches to fill the 50; a
search of several words reads every part and ranks the matches by the search, and when the node is a part-typed start
that stores only its first 50 of more, the list is flagged: its products all match, but others may too. A part
missing or unreadable gives `today` ranked, not flagged. The list shown is `today` and the matches, each product once,
ranked, at most 50, every one of today's products kept. A product is ranked and shown by its word entry when a word
file read holds it, else by its today's entry (so its English is "").

Shapes (the Phase 1 review). The word index's JSON is read as the script's `JSON.parse` reads it, with one kind of
number, so a whole number written with a point (2.0) is a whole number, and with no NaN, Infinity or -Infinity, which
Python's json reads and `JSON.parse` refuses: a file holding one cannot be read. A manifest is read only when it is an
object whose "v" is the whole number 1 (`true` is not, though `True == 1` in Python) and whose "nodes" is an object; a
node only when its value is three whole numbers, its parts not below zero and no more than its products (a damaged
count of parts would have a reader ask for that many files); a word file only when it is a list of word entries, each a
list of strings but for a whole number `p` in its fourth place, with one name or more. Anything else reads as a file
that cannot be had: `today` ranked, never an error, in Python and in the script alike. A letter's words are a JSON
object of words, each with a whole number of one or more (`true` is none); the site check (`shopper.check`) refuses
anything else, and a whole number written with a point besides, which the readers take here too.
"""
import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from itertools import groupby

from basket.units import plain
from shopper.history import Covered
from shopper.search import PIECE_MAX, normalize

FOLDER = "search/w"
MANIFEST = "search/w/manifest.json"
SPELL_FOLDER = "search/w/spell"                # the words by first letter
SPELL_FROM = 4                                 # the letters a word needs to be listed
EMPTY_SPELLINGS = b"{}"                        # written in place of a letter's words over PIECE_MAX
VERSION = 1          # the manifest's "v"
SHOWN = 50           # the list's length, search.js's MAX_SHOWN
TOP = 50             # what a part-typed start keeps
MANIFEST_MAX = PIECE_MAX                       # the manifest's own cap (call 9); node files are held to `limit`
EMPTY_MANIFEST = b'{"v":1,"nodes":{}}'         # written in place of a manifest over its cap (Task 3, call 28)
KINDS = ("leaf", "whole", "start")             # pick's preference, first to last
THOUSAND = Decimal(1000)
# What ends an English name's main phrase, and the endings of a word whose plural is in "es"; search.js holds the same
# JSON between two markers, and a test reads it back.
PHRASE: dict[str, list[str]] = {
    "joining": ["in", "with", "for", "of", "from", "on", "by", "without", "no"],
    "pack": ["g", "gr", "kg", "ml", "l", "liter", "liters", "litre", "litres", "cm", "mm", "m", "meter", "meters",
             "metre", "metres", "pack", "packs", "multipack", "units", "unit", "pieces", "pcs", "x", "no."],
    "es": ["s", "x", "z", "ch", "sh", "o"],
}
JOINING, PACK, ES = frozenset(PHRASE["joining"]), frozenset(PHRASE["pack"]), tuple(PHRASE["es"])
AMOUNT = re.compile(r"[0-9.,/%x*-]+[a-z]*")
IES = re.compile("[a-z]{2,}ies")               # a word that has a "y" form
LATIN, HEBREW = re.compile("[a-z]"), re.compile("[\u05d0-\u05ea]")


@dataclass(frozen=True)
class Extra:
    """A product's model names, as the build passes them (Tasks 3 and 17)."""
    shown: str                   # the English name as shown; "" for none (held, search-only, names off)
    names: tuple[str, ...]       # the names searched, as written: the English name first, then the everyday Hebrew names


@dataclass(frozen=True)
class Node:
    kind: str                    # "leaf", "whole" (a big node that is a whole token) or "start" (a part-typed start)
    prefix: str
    count: int
    parts: int                   # 0 for a leaf


@dataclass(frozen=True)
class Found:
    shown: list[list]            # the entries shown, at most SHOWN, in order, each product once, each in the word layout
    flagged: bool                # a part-typed start's first 50 only, with more matching
    read: list[str]              # the word index's keys read, in order, the manifest first


@dataclass(frozen=True)
class _Asked:
    """What an English search asks of a name (the module's docstring, "An English search")."""
    left: list[str]              # the words its main phrase must end with, one or more
    ends: list[str]              # the same as one text, and with the last word in each plural it may have
    start: str                   # what each of those starts with, so a name without it cannot fit
    aside: list[str]             # the pack words and amounts it must hold too


def size_words(size: tuple[Decimal, str] | None) -> list[str]:
    """The words a size files (the module's docstring, "Names")."""
    if size is None or size[1] != "gml":
        return []
    amount = size[0]
    words = [f"{plain(amount)}g", f"{plain(amount)}ml"]
    if amount >= THOUSAND:
        words += [f"{plain(amount / THOUSAND)}kg", f"{plain(amount / THOUSAND)}l"]
    return words


def _letter_or_digit(char: str) -> bool:
    return unicodedata.category(char)[0] in "LN"


def _y_form(word: str) -> str:
    """A word in "ies" in its "y" form, "strawberries" as "strawberry"; any other word as it is."""
    return f"{word[:-3]}y" if IES.fullmatch(word) else word


def tokens(name: str) -> list[str]:
    """A normalised name's tokens, each once, in order of first sight (the module's docstring, "Tokens")."""
    return list(_tokens(name))


@lru_cache(maxsize=1 << 14)   # a lookup ranks the same names again and again; bounded, so a build's memory stays flat
def _tokens(name: str) -> tuple[str, ...]:
    found = {}
    for word in name.split(" "):
        if word:
            found[word] = None
            for kept, run in groupby(word, _letter_or_digit):
                if kept:
                    found["".join(run)] = None
    found |= {_y_form(token): None for token in found}
    return tuple(found)


def entry(item: Covered, extra: Extra | None) -> list:
    """The product's word entry (the module's docstring, "Names")."""
    title = normalize(item.title)
    names = [title, *sorted({name for name in map(normalize, item.names.values()) if name and name != title})]
    names += [word for word in size_words(item.size) if word not in names]
    published = len(names)
    for name in map(normalize, extra.names if extra else ()):
        if name and name not in names:
            names.append(name)
    return [item.code, item.title, extra.shown if extra else "", published, *names]


def as_word_entry(today: list) -> list:
    """Today's entry `[barcode, title, normalised title, other names...]` in the word layout, every name published."""
    return [today[0], today[1], "", len(today) - 2, *today[2:]]


def node_key(prefix: str, part: int | None = None) -> str:
    """The site key of a node's file, or of one of its parts."""
    hexes = "-".join(f"{ord(char):04x}" for char in prefix)
    return f"{FOLDER}/{hexes}.json" if part is None else f"{FOLDER}/{hexes}.{part}.json"


def spell_key(letter: str) -> str:
    """The site key of the words that start with a letter."""
    return f"{SPELL_FOLDER}/{ord(letter):04x}.json"


def _name_tokens(item: list) -> list[tuple[str, ...]]:
    return [_tokens(name) for name in item[4:]]


def _starts(word: str, name_tokens: tuple[str, ...]) -> bool:
    return any(token.startswith(word) for token in name_tokens)


def in_english(query: str) -> bool:
    """Whether a normalised search is an English one (the module's docstring, "An English search")."""
    return LATIN.search(query) is not None and HEBREW.search(query) is None


def _trimmed(words: list[str]) -> list[str]:
    """The words less the pack words and amounts at their end, one after another."""
    end = len(words)
    while end and (words[end - 1] in PACK or AMOUNT.fullmatch(words[end - 1])):
        end -= 1
    return words[:end]


def main_phrase(name: str) -> list[str]:
    """The words of a normalised name that say what the thing is (the module's docstring, "An English search")."""
    kept = []
    for place, word in enumerate(name.split(" ")):
        if (place and word in JOINING) or word.startswith("("):
            break
        if word.endswith(","):
            if word != ",":
                kept.append(word[:-1])
            break
        kept.append(word)
    return _trimmed(kept)


def _asked(words: Sequence[str], english: bool) -> _Asked | None:
    """What the words a product is ranked by ask of a name; None when the search as typed is no English one, or when
    only pack words and amounts are left."""
    left = _trimmed(list(words)) if english else []
    if not left:
        return None
    text = start = " ".join(left)
    ends = [text, f"{text}s"]
    if text.endswith(ES):
        ends.append(f"{text}es")
    if _y_form(f"{left[-1][:-1]}ies") == left[-1]:       # "cherry", the "y" form of "cherries"
        start = text[:-1]
        ends.append(f"{start}ies")
    return _Asked(left, ends, start, list(words[len(left):]))


def _words_before(name: str, asked: _Asked) -> int | None:
    """How many words of a name's main phrase stand before those asked for, or None when the name does not fit."""
    if asked.start not in name:          # a main phrase is a run of the name's words: most names need no more
        return None
    phrase = main_phrase(name)
    before = len(phrase) - len(asked.left)
    if before < 0 or " ".join(phrase[before:]) not in asked.ends:
        return None
    held = name.split(" ")
    return before if all(word in held or f"{word}," in held for word in asked.aside) else None


def _step(query: str, words: Sequence[str], item: list, toks: list[tuple[str, ...]],
          asked: _Asked | None) -> tuple[int, int, int]:
    """`step` for a normalised query and its words, the entry's names' tokens and what the search asks for given."""
    names, published = item[4:], item[3]
    if query in names:
        return 1, 0, int(names.index(query) >= published)
    if asked:
        places = [(_words_before(name, asked), int(i >= published)) for i, name in enumerate(names)]
        fitting = [place for place in places if place[0] is not None]
        if fitting:
            return 2, *min(fitting)
    per_name = (
        lambda i: i == 0 and names[i].startswith(query),
        lambda i: i > 0 and names[i].startswith(query),
        lambda i: all(word in toks[i] for word in words),
        lambda i: all(_starts(word, toks[i]) for word in words),
    )
    for number, fits in enumerate(per_name, 3):
        first = next((i for i in range(len(names)) if fits(i)), None)
        if first is not None:
            return number, 0, int(first >= published)
    firsts = [next((i for i in range(len(names)) if _starts(word, toks[i])), None) for word in words]
    if None not in firsts:
        return 7, 0, int(max(firsts) >= published)
    return 8, 0, int(not any(query in name for name in names[:published]))


def _order_key(query: str, words: Sequence[str], item: list, toks: list[tuple[str, ...]],
               asked: _Asked | None) -> tuple:
    return (*_step(query, words, item, toks, asked), item[4], item[0])


def step(query: str, entry: list) -> tuple[int, int, int]:
    """(the first step 1 to 8 that fits, in step 2 the words before those asked for and else 0, 0 when a published name
    satisfies it or 1 when only a model's name does)."""
    wanted = normalize(query)
    words = wanted.split(" ")
    return _step(wanted, words, entry, _name_tokens(entry), _asked(words, in_english(wanted)))


def order_key(query: str, entry: list, typed: str | None = None) -> tuple:
    """The entry's place in a search's list: its step, then the normalised title, then the barcode. `typed` is the
    search as typed, when `query` is the words a looser match goes by: whether the search is English is asked of it."""
    wanted = normalize(query)
    words = wanted.split(" ")
    english = in_english(wanted if typed is None else normalize(typed))
    return _order_key(wanted, words, entry, _name_tokens(entry), _asked(words, english))


def _matches(words: list[str], toks: list[tuple[str, ...]]) -> bool:
    return all(any(_starts(word, name) for name in toks) for word in words)


def _encode(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _join(encoded: Iterable[bytes]) -> bytes:
    """The JSON list of entries already encoded: the bytes `_encode` gives the list."""
    return b"[" + b",".join(encoded) + b"]"


def _cut(encoded: list[bytes], limit: int) -> Iterator[bytes]:
    """The entries, in order, as JSON lists of at most `limit` bytes each, each as full as the next entry allows."""
    part, size = [], 1
    for item in encoded:
        if part and size + len(item) + 1 > limit:
            yield _join(part)
            part, size = [], 1
        part.append(item)
        size += len(item) + 1
    yield _join(part)


def _listed(token: str) -> str | None:
    """The word a token is listed as: its letters up to the first character that is none, when they are SPELL_FROM or
    more; else None."""
    end = next((place for place, char in enumerate(token) if not char.isalpha()), len(token))
    return token[:end] if end >= SPELL_FROM else None


def _spellings(toks: list[list[tuple[str, ...]]]) -> Iterator[tuple[str, bytes]]:
    """(site key, bytes) of each letter's words, in the letters' order: a JSON object of each listed word of the
    products' tokens with the count of products that hold it, the words in order."""
    counts = defaultdict(int)
    for names in toks:
        for word in {_listed(token) for name in names for token in name} - {None}:
            counts[word] += 1
    for letter, words in groupby(sorted(counts), key=lambda word: word[0]):
        yield spell_key(letter), _encode({word: counts[word] for word in words})


def files(covered: Mapping[str, Covered], extras: Mapping[str, Extra] | None = None,
          limit: int = PIECE_MAX) -> Iterator[tuple[str, bytes]]:
    """(site key, bytes) of each node file as it is made, then each letter's words, then the manifest (the module's
    docstring, "Nodes and files" and "The words by first letter"). The same products give the same bytes in any
    order."""
    extras = extras or {}
    entries = sorted((entry(item, extras.get(item.code)) for item in covered.values()),
                     key=lambda item: (item[4], item[0]))
    encoded = [_encode(item) for item in entries]
    toks = [_name_tokens(item) for item in entries]
    firsts = defaultdict(set)
    for number, names in enumerate(toks):
        for name in names:
            for token in name:
                if len(token) >= 2:
                    firsts[token[:2]].add((token, number))
    nodes = {}
    for prefix in sorted(firsts):
        yield from _node(prefix, firsts[prefix], entries, encoded, toks, limit, nodes)
    yield from _spellings(toks)
    yield MANIFEST, _encode({"v": VERSION, "nodes": dict(sorted(nodes.items()))})


def _node(prefix: str, pairs: set[tuple[str, int]], entries: list[list], encoded: list[bytes], toks: list,
          limit: int, nodes: dict) -> Iterator[tuple[str, bytes]]:
    """The files of the node `prefix` and of its children; `pairs` are its (token, product number)s, a product's number
    its place in name order. Each node's manifest line goes into `nodes`."""
    members = sorted({number for _, number in pairs})
    whole = int(any(token == prefix for token, _ in pairs))
    if 1 + sum(len(encoded[number]) + 1 for number in members) <= limit:
        nodes[prefix] = [len(members), 0, whole]
        yield node_key(prefix), _join(encoded[number] for number in members)
        return
    asked = _asked([prefix], in_english(prefix))
    ranked = sorted(members, key=lambda number: _order_key(prefix, [prefix], entries[number], toks[number], asked))
    kept = ranked if whole else ranked[:TOP]
    parts = 0
    for body in _cut([encoded[number] for number in kept], limit):
        yield node_key(prefix, parts), body
        parts += 1
    nodes[prefix] = [len(members), parts, whole]
    children = defaultdict(set)
    for token, number in pairs:
        if len(token) > len(prefix):
            children[token[:len(prefix) + 1]].add((token, number))
    for child in sorted(children):
        yield from _node(child, children[child], entries, encoded, toks, limit, nodes)


def _is_node(value) -> bool:
    """A manifest's node: [count, parts, whole], three whole numbers (`true` is none, as in the script), the parts not
    below zero and no more than the products."""
    return (isinstance(value, list) and len(value) == 3 and all(type(number) is int for number in value)
            and 0 <= value[1] <= value[0])


def _is_entry(value) -> bool:
    """A word entry's shape: a list of strings but for a whole number `p` in its fourth place, with one name or more."""
    return (isinstance(value, list) and len(value) > 4 and type(value[3]) is int
            and all(isinstance(field, str) for place, field in enumerate(value) if place != 3))


def pick(manifest: Mapping, words: list[str]) -> Node | None:
    """The node whose file the lookup reads, or None when some word starts no product's token or none has two
    characters (the module's docstring, "Picking a file"), or when the manifest's nodes, or a node the walk meets, are
    of another shape ("Shapes")."""
    nodes = manifest.get("nodes")
    if not isinstance(nodes, dict):
        return None
    found = []
    for word in words:
        for end in range(2, len(word) + 1):
            known = nodes.get(word[:end])
            if not _is_node(known):     # missing, or of another shape: read as no token starting with the word
                return None
            count, parts, whole = known
            if parts == 0:
                found.append(Node("leaf", word[:end], count, 0))
                break
            if end == len(word):
                found.append(Node("whole" if whole else "start", word, count, parts))
    if not found:
        return None
    return min(found, key=lambda node: (KINDS.index(node.kind), node.count, len(node.prefix), node.prefix))


def _number(text: str) -> int | float:
    """A JSON number written with a point or an exponent, as `JSON.parse` has it: a whole one is an int (2.0 is 2)."""
    value = float(text)
    return int(value) if value.is_integer() else value


def _no_constant(name: str):
    """NaN, Infinity or -Infinity: not JSON to the script's `JSON.parse`, so not to Python either ("Shapes")."""
    raise ValueError(f"{name} is not JSON")


def _load(read: Callable[[str], bytes | None], key: str, keys: list[str]):
    """The JSON a key holds, its numbers read as the script reads them ("Shapes"), or None when it is missing or
    unreadable; the key is noted as read."""
    keys.append(key)
    body = read(key)
    if body is None:
        return None
    try:
        return json.loads(body, parse_float=_number, parse_constant=_no_constant)
    except ValueError:
        return None


def _ranked(query: str, words: list[str], asked: _Asked | None, items: list[list]) -> list[list]:
    return sorted(items, key=lambda item: _order_key(query, words, item, _name_tokens(item), asked))


def lookup(read: Callable[[str], bytes | None], query: str, today: list[list]) -> Found:
    """The list a search shows: `today` and the word index's best matches (the module's docstring, "The lookup").
    `read` gives a site key's bytes, or None when the file cannot be had."""
    wanted = normalize(query)
    words = wanted.split(" ")
    keys = []
    if len(today) >= SHOWN or not any(len(word) >= 2 for word in words):
        return _today_only(wanted, words, today, keys)
    manifest = _load(read, MANIFEST, keys)
    if not isinstance(manifest, dict) or manifest.get("v") != VERSION or type(manifest["v"]) is not int:   # not true
        return _today_only(wanted, words, today, keys)
    node = pick(manifest, words)
    if node is None:
        return _today_only(wanted, words, today, keys)
    room = SHOWN - len(today)
    known = {item[0] for item in today}
    held, added = {}, []
    word_files = [node_key(node.prefix)] if node.kind == "leaf" else [node_key(node.prefix, n) for n in range(node.parts)]
    for key in word_files:
        part = _load(read, key, keys)
        if not isinstance(part, list):
            return _today_only(wanted, words, today, keys)
        if not all(_is_entry(item) for item in part):   # an entry of another shape: the file reads as missing
            return _today_only(wanted, words, today, keys)
        for item in part:
            if item[0] in held:
                continue
            held[item[0]] = item
            if item[0] not in known and _matches(words, _name_tokens(item)):
                added.append(item)
        if len(words) == 1 and len(added) >= room:
            break
    asked = _asked(words, in_english(wanted))
    added = _ranked(wanted, words, asked, added)[:room]
    shown = [held.get(item[0]) or as_word_entry(item) for item in today]
    flagged = node.kind == "start" and len(words) > 1 and node.count > TOP
    return Found(_ranked(wanted, words, asked, shown + added)[:SHOWN], flagged, keys)


def _today_only(query: str, words: list[str], today: list[list], keys: list[str]) -> Found:
    """`today` ranked, every entry read as all-published names: the word step adds nothing."""
    asked = _asked(words, in_english(query))
    return Found(_ranked(query, words, asked, [as_word_entry(item) for item in today]), False, keys)
