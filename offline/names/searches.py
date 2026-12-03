"""The test searches (docs/product-names.md section 7; docs/product-names-plan.md Task 6 and its calls 20 and 31): a set
of searches, drawn and frozen before any tuning, that the product names are scored on and nobody can tune on.

The draw. Both sources are drawn from one registry day (`shopper.history.read_covered`), each product placed by the
SHA-256 of DRAW_SEED, a colon and its barcode (`ordered`), the trial's products left out: the owner's list of them
(`read_exclude`) holds exactly the trial's 50 barcodes, each in the registry. Source 1, other chains' wording: the first
500 products with two or more names, counted once normalised (`shopper.search.normalize`, as search compares them);
each name that is not the title (the longest, `Covered.title`) once normalised, nor an earlier name, is one search, as
published (a name equal to the title once normalised is the title's search, which the design leaves out). Source 2,
shopper-style: among the rest, the first 100 of each band, by how many of the nine store types list the product (1; 2
to 4; 5 to 9).

Source 2's searches are written in Cursor (the owner's session, a model that is not Claude): `grok_files` makes six
files of 50 products, each one's barcode and distinct names, in the draw's order, and the owner pastes GROK_PROMPT, then
one file. That order does not mix the bands: a rarer band's first 100 sit deeper in it, so they fill the last files
(the real draw put 97 of band 5-9's 100 products in files 5 and 6, and 3 in files 1 to 4). `load` takes an answer file
only as the prompt asks for it, or refuses it (BadAnswerFile), naming the file and the rule.

The halves (call 20): by product, never by search. Within each source the products are taken band by band, each band in
HALF_SEED's order, and dealt alternately, tuning first, so each source splits exactly (250 and 250; 150 and 150) and
each band within one.

The freeze. Samples, searches and halves are one file (`freeze_body`), with the seeds, the SHA-256 of the trial's list
(never the list), of the prompt, and the session's facts (`meta`: the model as shown, Cursor's version, the day, the
answer files' and the registry's SHA-256). It is put once (call 31): `put_freeze` lists FREEZE_PREFIX and refuses,
putting nothing, when anything is there, since its key carries the body's own hash and so cannot refuse a second
freeze by itself. Its SHA-256 is then committed as FROZEN_SHA256, and `read_freeze` reads no other body.
"""
import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

from shopper.history import Covered
from shopper.search import normalize

BANDS = (("1", 1, 1), ("2-4", 2, 4), ("5-9", 5, 9))   # store types listing the product
SOURCE1, SOURCE2_BAND = 500, 100
STYLES = ("other_chain", "everyday", "brand_variant", "english")
DRAW_SEED, HALF_SEED = "q50-searches", "q50-halves"
EXCLUDED = 50                                         # the trial's products, every one read: the list's count
RATE_SEED, RATE = "q50-rate", 30                      # the tuning searches the owner may mark: yes or no
FREEZE_PREFIX = "names/tests/"
# The freeze put 2026-11-26 at names/tests/b3faa63abdb6b8ae.json, locked: Cursor's answers from Grok 4.7, Extra High.
FROZEN_SHA256: str | None = "b3faa63abdb6b8ae2f31dbe240b44e7fbcf79065c34476504dd5e1cd4b52d3a9"
TUNING, HELD_OUT = "tuning", "held_out"
FILE_PRODUCTS = 50                                    # products in each file for Cursor
ANSWER_KEYS = ("barcode", "everyday", "brand_variant", "english")
SEARCH_LENGTH = (2, 60)                               # characters, after trimming
_LATIN = re.compile("[A-Za-z]")
_HEBREW = re.compile(f"[{chr(0x05D0)}-{chr(0x05EA)}]")   # alef to tav
_BARCODE = re.compile("[0-9]+")

GROK_PROMPT = (
    "You are writing test searches for a grocery price site in Israel. The JSON below lists 50 products: each one's "
    "barcode and the names Israeli supermarket chains publish for it, mostly Hebrew and often abbreviated. For each "
    "product, write three searches a shopper might type into the site's search box on a phone to find it: "
    '"everyday", a short search in everyday Hebrew, the words people say rather than the shop\'s abbreviation; '
    '"brand_variant", a Hebrew search with the brand or the variant (flavour, fat, type); "english", a search in '
    "English, as an English speaker in Israel would type it. Write them the way people type: short, everyday words. "
    "Never copy a listed name, whole or as it is written. Do not look anything up. Answer with one JSON array and "
    "nothing else: no text before or after it, no code fence. One object per product, in the order given: "
    '{"barcode": "...", "everyday": "...", "brand_variant": "...", "english": "..."}. Exactly 50 objects.'
)


class ShortDraw(Exception):
    """The registry has too few products for a source or a band."""


class BadExclude(Exception):
    """The trial's list is not one barcode a line."""


class BadAnswerFile(Exception):
    """An answer file breaks a rule; the message names the file and the rule."""


class AlreadyFrozen(Exception):
    """The archive holds a freeze already; nothing was put."""


class NotTheFreeze(Exception):
    """A freeze whose SHA-256 is not FROZEN_SHA256's."""


@dataclass(frozen=True)
class Search:
    id: str            # "<barcode>-<style>[-<n>]"
    barcode: str
    source: int        # 1 or 2
    style: str
    band: str
    text: str


@dataclass(frozen=True)
class Frozen:
    """The frozen test: its registry day, the samples, the searches, each product's half, each sampled product's title
    and names on that day, and the session's facts."""
    registry_day: date
    source1: tuple[str, ...]
    source2: dict[str, tuple[str, ...]]
    searches: tuple[Search, ...]
    halves: dict[str, str]
    products: dict[str, dict]
    meta: dict


def band(item: Covered) -> str:
    """The product's band, by how many store types list it."""
    listed = len(item.names)
    for name, low, high in BANDS:
        if low <= listed <= high:
            return name
    raise ValueError(f"{item.code}: listed by {listed} store types, in no band")


def ordered(codes: Iterable[str], seed: str) -> list[str]:
    """The codes by the SHA-256 of the seed, a colon and the code."""
    return sorted(codes, key=lambda code: (hashlib.sha256(f"{seed}:{code}".encode()).hexdigest(), code))


def _names(item: Covered) -> list[str]:
    """The product's distinct published names, in code-point order."""
    return sorted(set(item.names.values()))


def _others(item: Covered) -> list[str]:
    """The product's names other than its title, counted once normalised (`shopper.search.normalize`): each published
    name, as published, whose normalised form is neither the title's nor an earlier one's, in code-point order."""
    seen = {normalize(item.title)}
    found = []
    for name in _names(item):
        key = normalize(name)
        if key not in seen:
            seen.add(key)
            found.append(name)
    return found


def read_exclude(body: bytes, covered: Mapping[str, Covered]) -> set[str]:
    """The trial's barcodes, from the owner's file: one a line, blank lines skipped; exactly the trial's 50, each in
    the registry, so each is left out of the draw."""
    lines = [line.strip() for line in body.decode("utf-8", errors="replace").splitlines()]
    codes = {line for line in lines if line}
    wrong = sorted(line for line in codes if not _BARCODE.fullmatch(line))
    if wrong:
        raise BadExclude(f"the trial's list: {wrong[0]!r} is not a barcode; one barcode a line")
    if len(codes) != EXCLUDED:
        raise BadExclude(f"the trial's list holds {len(codes)} barcodes, not the trial's {EXCLUDED}")
    missing = sorted(code for code in codes if code not in covered)
    if missing:
        raise BadExclude(f"the trial's list: {len(missing)} of its barcodes not in the registry: {', '.join(missing)} "
                         "(a spreadsheet drops a barcode's leading zeros)")
    return codes


def draw(covered: Mapping[str, Covered], exclude: set[str]) -> tuple[list[str], dict[str, list[str]]]:
    """Source 1's products, and source 2's by band (the module's docstring); ShortDraw when the registry has too few."""
    order = [code for code in ordered(covered, DRAW_SEED) if code not in exclude]
    source1_codes = [code for code in order if _others(covered[code])][:SOURCE1]
    taken = set(source1_codes)
    rest = [code for code in order if code not in taken]
    source2 = {name: [code for code in rest if band(covered[code]) == name][:SOURCE2_BAND] for name, _, _ in BANDS}
    if len(source1_codes) < SOURCE1:
        raise ShortDraw(f"source 1: {len(source1_codes)} products with two names or more, not {SOURCE1}")
    for name, codes in source2.items():
        if len(codes) < SOURCE2_BAND:
            raise ShortDraw(f"source 2, band {name}: {len(codes)} products, not {SOURCE2_BAND}")
    return source1_codes, source2


def source1(covered: Mapping[str, Covered], codes: Iterable[str]) -> list[Search]:
    """Each product's names other than its title, counted once normalised (`_others`), as published."""
    found = []
    for code in codes:
        item = covered[code]
        found.extend(Search(f"{code}-other_chain-{n}", code, 1, "other_chain", band(item), name)
                     for n, name in enumerate(_others(item), 1))
    return found


def halves(covered: Mapping[str, Covered], source1_codes: Iterable[str],
           source2: Mapping[str, Iterable[str]]) -> dict[str, str]:
    """Each sampled product's half, "tuning" or "held_out" (the module's docstring)."""
    split = {}
    for codes in (list(source1_codes), [code for found in source2.values() for code in found]):
        dealt = [code for name, _, _ in BANDS
                 for code in ordered([code for code in codes if band(covered[code]) == name], HALF_SEED)]
        for index, code in enumerate(dealt):
            split[code] = (TUNING, HELD_OUT)[index % 2]
    return split


def _file_codes(source2: Mapping[str, Iterable[str]]) -> list[list[str]]:
    """Source 2's products in the draw's order, cut into the files for Cursor, 50 a file."""
    codes = ordered([code for found in source2.values() for code in found], DRAW_SEED)
    return [codes[start:start + FILE_PRODUCTS] for start in range(0, len(codes), FILE_PRODUCTS)]


def _json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1).encode() + b"\n"


def grok_files(covered: Mapping[str, Covered], source2: Mapping[str, Iterable[str]]) -> list[bytes]:
    """The six files for Cursor: each a JSON array of 50 products, a barcode and the distinct names each."""
    return [_json([{"barcode": code, "names": _names(covered[code])} for code in codes])
            for codes in _file_codes(source2)]


def _refuse(path: Path, rule: str):
    raise BadAnswerFile(f"{path}: {rule}")


def _answers(path: Path, codes: list[str], covered: Mapping[str, Covered]) -> list[Search]:
    """One answer file's searches, or BadAnswerFile."""
    try:
        text = path.read_bytes().decode("utf-8")
        body = text.removesuffix("\n")
        answers = json.loads(body) if body[:1] == "[" and body[-1:] == "]" else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        answers = None
    if not isinstance(answers, list):
        _refuse(path, "not one JSON array in UTF-8 with nothing around it but a final line break")
    for answer in answers:
        if not isinstance(answer, dict) or set(answer) != set(ANSWER_KEYS) or \
                not all(isinstance(answer[key], str) for key in ANSWER_KEYS):
            _refuse(path, "an item without exactly the keys barcode, everyday, brand_variant and english, each a text")
    if [answer["barcode"] for answer in answers] != codes:
        _refuse(path, f"not exactly its {len(codes)} sampled products, in order")
    low, high = SEARCH_LENGTH
    found = []
    for answer in answers:
        code = answer["barcode"]
        listed = {normalize(name) for name in covered[code].names.values()}
        for style in STYLES[1:]:
            text = answer[style].strip()
            if not low <= len(text) <= high:
                _refuse(path, f"{code} {style}: not {low} to {high} characters after trimming")
            if style == "english" and not _LATIN.search(text):
                _refuse(path, f"{code} {style}: no Latin letter")
            if style != "english" and not _HEBREW.search(text):
                _refuse(path, f"{code} {style}: no Hebrew letter")
            if normalize(text) in listed:
                _refuse(path, f"{code} {style}: a listed name of its product, after normalising")
            found.append(Search(f"{code}-{style}", code, 2, style, band(covered[code]), text))
    return found


def load(paths: Sequence[Path], covered: Mapping[str, Covered], source2: Mapping[str, Iterable[str]]) -> list[Search]:
    """Source 2's searches from Cursor's answer files, one for each file `grok_files` made, in order; BadAnswerFile,
    naming the file and the rule, for the first that breaks one."""
    expected = _file_codes(source2)
    if len(paths) != len(expected):
        raise ValueError(f"{len(paths)} answer files; give the six, in the order of grok-1.json to grok-6.json")
    return [search for path, codes in zip(paths, expected) for search in _answers(path, codes, covered)]


def freeze_body(registry_day: date, covered: Mapping[str, Covered], exclude: str, s1: Sequence[str],
                s2: Mapping[str, Sequence[str]], searches: Sequence[Search], halves: Mapping[str, str],
                meta: Mapping) -> bytes:
    """The freeze (the module's docstring): `exclude` is the trial's list's SHA-256; each search carries its product's
    half. The same arguments give the same bytes."""
    sampled = [*s1, *(code for codes in s2.values() for code in codes)]
    return _json({
        "v": 1,
        "registry_day": registry_day.isoformat(),
        "seeds": {"draw": DRAW_SEED, "halves": HALF_SEED},
        "exclude_sha256": exclude,
        "prompt_sha256": hashlib.sha256(GROK_PROMPT.encode()).hexdigest(),
        "meta": dict(meta),
        "source1": list(s1),
        "source2": {name: list(codes) for name, codes in s2.items()},
        "products": {code: {"title": covered[code].title, "names": _names(covered[code])} for code in sampled},
        "searches": [{**asdict(search), "half": halves[search.barcode]} for search in searches],
    })


def put_freeze(store, body: bytes, now: datetime) -> str:
    """Put the freeze once, write-once under the lock, at FREEZE_PREFIX, the first 16 hex of its SHA-256 and ".json";
    its key. AlreadyFrozen, nothing put, when anything is under FREEZE_PREFIX already."""
    there = sorted(store._keys(FREEZE_PREFIX))
    if there:
        raise AlreadyFrozen(f"the archive holds {', '.join(there)} already: the test is frozen once; nothing was put")
    key = f"{FREEZE_PREFIX}{hashlib.sha256(body).hexdigest()[:16]}.json"
    store.put_record(key, body, now)
    return key


def read_freeze(body: bytes) -> Frozen:
    """The frozen test; NotTheFreeze for a body whose SHA-256 is not FROZEN_SHA256."""
    digest = hashlib.sha256(body).hexdigest()
    if digest != FROZEN_SHA256:
        raise NotTheFreeze(f"a freeze whose SHA-256 is {digest}; FROZEN_SHA256 is "
                           f"{'not set' if FROZEN_SHA256 is None else FROZEN_SHA256}")
    data = json.loads(body)
    fields = ("id", "barcode", "source", "style", "band", "text")
    return Frozen(registry_day=date.fromisoformat(data["registry_day"]), source1=tuple(data["source1"]),
                  source2={name: tuple(codes) for name, codes in data["source2"].items()},
                  searches=tuple(Search(**{field: entry[field] for field in fields}) for entry in data["searches"]),
                  halves={entry["barcode"]: entry["half"] for entry in data["searches"]}, products=data["products"],
                  meta=data["meta"])
