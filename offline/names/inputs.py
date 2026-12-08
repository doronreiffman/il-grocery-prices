"""The model's inputs (docs/product-names.md section 2, "Given to the model", "The input snapshot" and "The manufacturer
strings"; docs/product-names-plan.md Task 12 and its call 19): what a product's reading is given, kept in a snapshot
that only grows.

The manufacturer strings. `makers_of_day` reads a day's full price files as synced, each chain's latest file of each
store (`basket.extract.day_files`, as the price tables take them; the stores the basket leaves out are read too, since
a maker's name is no price claim), through `basket.pricefile`'s `bodies`, `parse_events` and `field_text`, so a file
is refused as the price reader refuses one, and the price reader does not change. A row's manufacturer string is the
first of MAKER_TAGS it carries: `ManufactureName`, or `ManufacturerName` in Rami Levy store 039's layout
(docs/portals.md:36). A row joins its product by its barcode with leading zeros stripped (`basket.barcode.normalize`),
the registry's key, and only the products asked for are kept, by chain. A row with no manufacturer string (the tag
missing or empty) gives none. A placeholder is dropped and counted: call 19's list, PLACEHOLDERS, and any string with
no letter or digit, compared after trimming, collapsing spaces and ignoring case (`is_placeholder`). A file that does
not read (BadPriceFile) is counted and passed over whole, even its rows before the fault: a chain's bad file changes
nothing, since nothing leaves the snapshot by itself. The counts: the files read, their rows, the placeholders dropped
(of the products asked for) and the files unreadable.

The snapshot. Per product, by its barcode as the registry keys it, every name and manufacturer string a reading has
been given, each a `Seen`: its kind (NAME or MAKER), its text as published, and the day and the chain it was first seen
at, a store type's name its chain's. `grow` adds what the day's registry and manufacturer strings hold that the
product's values lack, compared by kind and text after normalising as search compares (`shopper.search.normalize`); of
new texts that normalise alike, the first in code-point order is kept, at the first chain in name order. A text that
normalises to nothing is never added. Nothing leaves by itself: a product or a chain the day lacks keeps every value.

Removing a text. A corrected or hostile value leaves by the owner's command (`remove`), recorded in the snapshot beside
the values as a `Removal`: the product's barcode, the text as given, the Israel day and the reason. A removal takes one
text from one product: its values of that text, of either kind, compared after normalising; the product's other values
and other products' same text stay. The values themselves stay, so the snapshot still only grows; `given` leaves them
out, and `grow` never adds the text back, in either kind, from any chain. Refused (CannotRemove): a product the snapshot
lacks, a text the product has no value of, a text already removed, a blank reason. `Snapshot.removed` holds every
removal with its reason, in Removal's order, for the run's record.

The file. `write_snapshot` writes one JSON line a value, `{"barcode", "kind", "text", "day", "chain"}`, and one a
removal, `{"barcode", "kind": "removed", "text", "day", "reason"}`, sorted by barcode, kind, text, day and then chain or
reason, gzipped with mtime 0, so one snapshot is always the same bytes. `read_snapshot` reads it back, the lines split
at line feeds only: JSON leaves the line separators U+2028 and U+0085 inside a text as they are, and `str.splitlines`
would split there. A line of another kind is refused (BadSnapshot). The commands write it with `write_whole`: into a
file beside it, then renamed over it, so a process stopped mid-write (a Ctrl-C, an error, a kill) leaves the last
snapshot whole, its removals with it, where a file written in place would be cut. The batch writes its run's files the
same way.

What the model is given. `given` is a product's distinct names and its distinct manufacturer strings, placeholders and
removed texts left out, each sorted by normalised text, then text, the first kept of texts that normalise alike: the
same values always give the same input, so the input's fingerprint is stable.
"""
import gzip
import json
import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from basket.barcode import normalize as barcode_key
from basket.chains import SLUGS
from basket.extract import day_files
from basket.pricefile import BadPriceFile, bodies, field_text, parse_events
from shopper.columns import BY_KEY
from shopper.history import Covered
from shopper.readings import ReadingInput
from shopper.search import normalize

MAKER_TAGS = ("ManufactureName", "ManufacturerName")   # the second, Rami Levy store 039's layout (docs/portals.md:36)
# Call 19, the trial's list, casefolded; any string with no letter or digit is a placeholder too (`is_placeholder`).
PLACEHOLDERS: frozenset[str] = frozenset(text.casefold() for text in (
    "לא ידוע", "לא ידוע.", "Unknown", "כללי", "משתנה", "אחר", "ללא", "0", "-", "---", ",", "."))
NAME, MAKER, REMOVED = "name", "maker", "removed"
KINDS = (NAME, MAKER)
SEEN_KEYS = ("barcode", "kind", "text", "day", "chain")         # a value's line
REMOVAL_KEYS = ("barcode", "kind", "text", "day", "reason")     # a removal's line


class BadSnapshot(Exception):
    """A snapshot file holds a line that is no value and no removal."""


class CannotRemove(Exception):
    """The owner's removal refused; the snapshot is as it was."""


@dataclass(frozen=True, order=True)
class Seen:
    """A value a product's reading is given: its kind (NAME or MAKER), its text as published, the day and the chain it
    was first seen at."""
    kind: str
    text: str
    day: date
    chain: str


@dataclass(frozen=True, order=True)
class Removal:
    """The owner's removal of a product's text: the barcode as the registry keys it, the text as given, the Israel day
    and the reason."""
    barcode: str
    text: str
    day: date
    reason: str


@dataclass(frozen=True)
class Snapshot:
    """Every product's values by barcode, each product's in Seen's order; and every removal, in Removal's order."""
    seen: Mapping[str, tuple[Seen, ...]]
    removed: tuple[Removal, ...] = ()


EMPTY = Snapshot({})


def is_placeholder(text: str) -> bool:
    """True for a manufacturer string that names no maker (the module's docstring)."""
    folded = " ".join(text.split()).casefold()
    return folded in PLACEHOLDERS or not any(char.isalnum() for char in folded)


def _rows(name: str, data: bytes) -> list[tuple[str | None, str]]:
    """Each item's barcode key and manufacturer string, in file order; BadPriceFile for a file that does not read
    whole."""
    rows = []
    for body in bodies(name, data):
        for _, element in parse_events(name, body, ("end",)):
            if element.tag == "Item":
                rows.append((barcode_key(field_text(element, "ItemCode")), field_text(element, *MAKER_TAGS)))
                element.clear()
    return rows


def makers_of_day(raw_dir: Path, day: date, wanted: set[str]) -> tuple[dict[str, dict[str, set[str]]], dict[str, int]]:
    """The manufacturer strings of the `wanted` products in the day's price files under `raw_dir`, by barcode, then
    chain; and the counts (the module's docstring)."""
    found: dict[str, dict[str, set[str]]] = {}
    counts = {"files": 0, "rows": 0, "placeholders": 0, "unreadable": 0}
    for slug in SLUGS:
        for file in day_files(raw_dir, slug, day)[0]:
            try:
                rows = _rows(file.name, file.path.read_bytes())
            except BadPriceFile:
                counts["unreadable"] += 1
                continue
            counts["files"] += 1
            counts["rows"] += len(rows)
            for code, maker in rows:
                if code not in wanted or not maker:
                    continue
                if is_placeholder(maker):
                    counts["placeholders"] += 1
                else:
                    found.setdefault(code, {}).setdefault(slug, set()).add(maker)
    return found, counts


def _key(value: Seen) -> tuple[str, str]:
    """A value as grow compares it: its kind and its normalised text."""
    return value.kind, normalize(value.text)


def _blocked(snapshot: Snapshot) -> set[tuple[str, str]]:
    """The removed texts, as (barcode, normalised text)."""
    return {(removal.barcode, normalize(removal.text)) for removal in snapshot.removed}


def _day_values(covered: Mapping[str, Covered], makers: Mapping[str, Mapping[str, Iterable[str]]],
                day: date) -> dict[str, list[Seen]]:
    """The day's values by barcode: each store type's name, its chain's, and each manufacturer string."""
    found: dict[str, list[Seen]] = {}
    for code, item in covered.items():
        found.setdefault(code, []).extend(Seen(NAME, name, day, BY_KEY[column].slug)
                                          for column, name in item.names.items())
    for code, chains in makers.items():
        found.setdefault(code, []).extend(Seen(MAKER, text, day, chain) for chain, texts in chains.items()
                                          for text in texts)
    return found


def grow(snapshot: Snapshot, covered: Mapping[str, Covered], makers: Mapping[str, Mapping[str, Iterable[str]]],
         day: date) -> tuple[Snapshot, set[str]]:
    """`snapshot` with what the day's registry (`covered`) and manufacturer strings (`makers`, as `makers_of_day`
    gives them) hold that it lacks (the module's docstring); and the barcodes that grew."""
    seen = dict(snapshot.seen)
    blocked = _blocked(snapshot)
    grew = set()
    for code, values in _day_values(covered, makers, day).items():
        kept = list(seen.get(code, ()))
        have = {_key(value) for value in kept}
        for value in sorted(values):
            key = _key(value)
            if not key[1] or key in have or (code, key[1]) in blocked:
                continue
            kept.append(value)
            have.add(key)
            grew.add(code)
        if code in grew:
            seen[code] = tuple(sorted(kept))
    return Snapshot(seen, snapshot.removed), grew


def remove(snapshot: Snapshot, barcode: str, text: str, reason: str, day: date) -> Snapshot:
    """`snapshot` with the owner's removal of `text` from the product `barcode` on the Israel `day`, for `reason`; or
    CannotRemove (the module's docstring)."""
    code = barcode_key(barcode)
    if code not in snapshot.seen:
        raise CannotRemove(f"{barcode}: not in the snapshot; nothing was removed")
    key = normalize(text)
    if not any(normalize(value.text) == key for value in snapshot.seen[code]):
        listed = "; ".join(f"{value.kind} {value.text!r}" for value in snapshot.seen[code])
        raise CannotRemove(f"{code}: no value {text!r} in the snapshot (its values: {listed}); nothing was removed")
    for removal in snapshot.removed:
        if (removal.barcode, normalize(removal.text)) == (code, key):
            raise CannotRemove(f"{code}: {text!r} already removed on {removal.day.isoformat()} ({removal.reason}); "
                               "nothing was removed")
    if not reason.strip():
        raise CannotRemove("a removal needs a reason, which the run's record lists beside it; nothing was removed")
    return Snapshot(snapshot.seen, tuple(sorted((*snapshot.removed, Removal(code, text, day, reason)))))


def _line(row: tuple[str, ...]) -> str:
    keys = REMOVAL_KEYS if row[1] == REMOVED else SEEN_KEYS
    return json.dumps(dict(zip(keys, row)), ensure_ascii=False, separators=(",", ":")) + "\n"


def write_snapshot(snapshot: Snapshot) -> bytes:
    """The snapshot's file: its JSON lines sorted, gzipped with mtime 0 (the module's docstring)."""
    rows = sorted([(code, value.kind, value.text, value.day.isoformat(), value.chain)
                   for code, values in snapshot.seen.items() for value in values]
                  + [(removal.barcode, REMOVED, removal.text, removal.day.isoformat(), removal.reason)
                     for removal in snapshot.removed])
    return gzip.compress("".join(map(_line, rows)).encode("utf-8"), mtime=0)


def write_whole(path: Path, data: bytes) -> None:
    """`data` written to `path` whole or not at all for a process that stops (a Ctrl-C, an error, a kill; the
    module's docstring): into a file beside it, in the same folder so the rename cannot cross disks, then renamed over
    it (`os.replace`, which replaces a file in one step). Not for a power loss or a system crash, which would need the
    data and the folder synced to disk first."""
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def read_snapshot(body: bytes) -> Snapshot:
    """A snapshot's file as `write_snapshot` wrote it; BadSnapshot for a line of another kind."""
    seen: dict[str, list[Seen]] = {}
    removed = []
    for line in gzip.decompress(body).decode("utf-8").split("\n"):
        if not line:
            continue
        entry = json.loads(line)
        kind, day = entry["kind"], date.fromisoformat(entry["day"])
        if kind == REMOVED:
            removed.append(Removal(entry["barcode"], entry["text"], day, entry["reason"]))
        elif kind in KINDS:
            seen.setdefault(entry["barcode"], []).append(Seen(kind, entry["text"], day, entry["chain"]))
        else:
            raise BadSnapshot(f"a line of kind {kind!r}, neither {NAME}, {MAKER} nor {REMOVED}: {line}")
    return Snapshot({code: tuple(values) for code, values in seen.items()}, tuple(removed))


def _distinct(texts: Iterable[str]) -> tuple[str, ...]:
    """`texts` sorted by normalised text, then text; of texts that normalise alike, the first."""
    first: dict[str, str] = {}
    for text in sorted(texts, key=lambda text: (normalize(text), text)):
        first.setdefault(normalize(text), text)
    return tuple(first.values())


def given(snapshot: Snapshot, barcode: str) -> ReadingInput:
    """What the model is given about the product `barcode`, as the registry keys it (the module's docstring)."""
    blocked = _blocked(snapshot)
    values = [value for value in snapshot.seen[barcode] if (barcode, normalize(value.text)) not in blocked]
    return ReadingInput(names=_distinct(value.text for value in values if value.kind == NAME),
                        makers=_distinct(value.text for value in values
                                         if value.kind == MAKER and not is_placeholder(value.text)))
