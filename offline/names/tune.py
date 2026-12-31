"""The tuning report (docs/product-names.md sections 1 and 8; docs/product-names-plan.md Task 14): what a tuning run
read, to guide the next change to the prompt. A tuning pass reads the frozen test's tuning products (`names batch
--model opus --products tuning`), and `names tune report <run>` prints, for that run:

- its answers by outcome (`names.batch.OUTCOMES`: refused and cut off among them) and the answers the batch dropped,
  with the rules they broke, counted by rule (one answer can break several), from the run's record;
- the Hebrew names the batch left out, counted by rule, and the answers that lost one or more, those kept apart from
  those then dropped whole for another rule, from the run's record; a record from before the batch left out a name
  (the first two tuning passes of 15 December 2026) holds no such count, and the line says so;
- its readings (`names.score.run_readings`), and the lines of its readings file that fail a check now, left out (none
  on a run as written);
- the brands given and left out (an empty brand);
- the size table (`size_row`, `size_table`): each reading's size against the registry's (`shopper.history.Covered.size`),
  like with like (`as_registry`): kilos and litres times 1,000, grams and millilitres against the registry's one kind
  of the two ("gml"), a count of units against its "unit", and one unit read as no size, as the registry reads it
  (`basket.units`); a count against a weight or a volume, either way, is a row of its own, never a real difference;
- every result of a tuning search found only through a model's Hebrew name, its own or another product's
  (`hebrew_only`): shown by row C over the run's names (`names.score.run_extras`), and not by row C with the Hebrew
  names taken out. One that a close spelling finds without them (`shopper.looser`, "One letter off") is not listed, as
  the page shows it all the same: "טורטייה", the model's name of a product published as "טורטיה". The product searched
  for is marked; any other is a name for the next prompt change to fix (nothing holds back a single name). Only a
  product with Hebrew names of its own is listed, since any other differs between the two lists through other products'
  names alone. Those can change which word file a search reads, and which words are listed by first letter and how many
  products hold each, and so which close spelling of a misspelt word is tried first. A product with Hebrew names of its
  own may be listed for either of these too, its own names not at fault.

It reads the tuning half alone: the freeze's tuning searches (`tuning_searches`, from `read_freeze`), and a run
(`refuse_run`, NotATuningRun) whose record's products are the tuning products, that ended with every product sent, and
whose every reading is of a tuning product. Tuning runs stay on the Mac and go to no archive; the report writes nothing.
"""
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from names.score import row_c, run_extras
from names.searches import TUNING, Frozen, Search
from shopper.history import Covered
from shopper.readings import Reading
from shopper.wordindex import Extra

TUNING_PRODUCTS = "tuning"     # `names batch --products tuning` (names.batch.KINDS), as the run's record keeps it
SENT = "sent"                  # how a run ends with every product sent (names.batch)
ONE = Decimal(1)
# A reading's unit in the registry's kinds: the kind, and the factor to grams or millilitres.
KINDS = {"g": ("gml", ONE), "ml": ("gml", ONE), "kg": ("gml", Decimal(1000)), "l": ("gml", Decimal(1000)),
         "units": ("unit", ONE)}
# The size table's rows, in the order printed.
AGREE, NONE_READ, NONE_REGISTERED = "agree", "no size where the registry has one", "a size where the registry has none"
NEITHER, COUNT_WEIGHT, DIFFER = "neither has a size", "a count against a weight", "a real difference"
SIZE_ROWS = (AGREE, NONE_READ, NONE_REGISTERED, NEITHER, COUNT_WEIGHT, DIFFER)


class NotATuningRun(Exception):
    """A run the report refuses (the module's docstring); nothing is reported."""


@dataclass(frozen=True)
class HebrewOnly:
    """A result of a tuning search found only through a model's Hebrew name, its own or another product's: the search,
    the product shown, its place in row C's list, and the model's Hebrew names of that product."""
    search: Search
    code: str
    place: int
    names: tuple[str, ...]


def as_registry(size: tuple[Decimal, str] | None) -> tuple[Decimal, str] | None:
    """A reading's size in the registry's terms: the amount in grams or millilitres and "gml", or a count and "unit";
    None for none, and for one unit, which the registry reads as no size."""
    if size is None:
        return None
    kind, factor = KINDS[size[1]]
    if kind == "unit" and size[0] == ONE:
        return None
    return size[0] * factor, kind


def size_row(read: tuple[Decimal, str] | None, registered: tuple[Decimal, str] | None) -> str:
    """The size table's row for a reading's size, as the reading gives it, against the registry's."""
    read = as_registry(read)
    if read is None:
        return NEITHER if registered is None else NONE_READ
    if registered is None:
        return NONE_REGISTERED
    if read[1] != registered[1]:
        return COUNT_WEIGHT
    return AGREE if read[0] == registered[0] else DIFFER


def size_table(readings: Mapping[str, Reading], covered: Mapping[str, Covered]) -> dict[str, int]:
    """How many of `readings` fall in each row, every row given, in SIZE_ROWS's order."""
    counts = dict.fromkeys(SIZE_ROWS, 0)
    for code, reading in readings.items():
        counts[size_row(reading.size, covered[code].size)] += 1
    return counts


def refuse_run(folder: Path, record: Mapping, barcodes: Iterable[str], halves: Mapping[str, str]) -> None:
    """NotATuningRun for a run that is not a whole tuning run (the module's docstring); `barcodes` are its readings
    file's, every line's, and `halves` the freeze's."""
    products = record.get("arguments", {}).get("products")
    if products != TUNING_PRODUCTS:
        raise NotATuningRun(f"{folder}: not a tuning run (its products: {products!r}): the report reads the tuning half "
                            "alone; nothing was reported")
    if record.get("ended") != SENT:
        raise NotATuningRun(f"{folder}: the run did not end with every product sent (it ended: "
                            f"{record.get('ended')!r}); nothing was reported")
    for code in barcodes:
        if halves.get(code) != TUNING:
            raise NotATuningRun(f"{folder}: a reading of {code}, a product outside the tuning half; nothing was "
                                "reported")


def tuning_searches(frozen: Frozen) -> list[Search]:
    """The freeze's searches of the tuning half, in the freeze's order."""
    return [search for search in frozen.searches if frozen.halves[search.barcode] == TUNING]


def hebrew_only(searches: Sequence[Search], covered: Mapping[str, Covered],
                extras: Mapping[str, Extra]) -> list[HebrewOnly]:
    """Each result of `searches` shown by row C over `extras` and not by row C with their Hebrew names taken out, in
    the searches' order, then the list's (the module's docstring)."""
    texts = list(dict.fromkeys(search.text for search in searches))
    shown = row_c(covered, extras, texts)
    english = row_c(covered, {code: Extra(extra.shown, extra.names[:1]) for code, extra in extras.items()}, texts)
    hebrew = {code: extra.names[1:] for code, extra in extras.items() if extra.names[1:]}
    found = []
    for search in searches:
        kept = set(english[search.text])
        found += [HebrewOnly(search, code, place, hebrew[code]) for place, code in enumerate(shown[search.text], 1)
                  if code in hebrew and code not in kept]
    return found


def _found(result: HebrewOnly, covered: Mapping[str, Covered]) -> str:
    searched = " (the product searched for)" if result.code == result.search.barcode else ""
    return (f"  {result.search.id} {result.search.text!r}: {result.code} at {result.place}, "
            f"{covered[result.code].title!r}, its Hebrew names {', '.join(map(repr, result.names))}{searched}")


def _left_out(record: Mapping) -> str:
    """The line of the Hebrew names the batch left out (the module's docstring)."""
    if "he_left_out" not in record:
        return ("Hebrew names left out: not counted (the run is older than the count, and dropped whole any answer "
                "with a bad Hebrew name)")
    left = record["he_left_out"]
    named = "; ".join(f"{rule}: {count}" for rule, count in sorted(left.items()))
    return (f"Hebrew names left out: {sum(left.values())}{f' ({named})' if named else ''}; the answers that lost one "
            f"or more: {record['he_left_out_kept']} kept, {record['he_left_out_dropped']} dropped whole for another "
            "rule")


def report(folder: Path, record: Mapping, readings: Mapping[str, Reading], failing: int, frozen: Frozen,
           covered: Mapping[str, Covered]) -> str:
    """The report of a tuning run (the module's docstring), refused already if it is not one (`refuse_run`):
    `readings` and `failing` as `names.score.run_readings` gives them."""
    outcomes = ", ".join(f"{status} {count}" for status, count in record["outcomes"].items() if count) or "none"
    rules = "; ".join(f"{rule}: {count}" for rule, count in sorted(record["dropped"].items()))
    given = sum(1 for reading in readings.values() if reading.brand)
    sizes = "; ".join(f"{row} {count}" for row, count in size_table(readings, covered).items())
    found = hebrew_only(tuning_searches(frozen), covered, run_extras(readings, covered))
    return "\n".join([
        f"{folder}: the tuning run of {record['model']}, role {record['role']}: products {record['products']}, sent "
        f"{record['sent']}",
        f"answers: {outcomes}",
        f"answers dropped: {record['dropped_answers']}{f' ({rules})' if rules else ''}",
        _left_out(record),
        f"readings: {len(readings)}; lines of its readings file failing a check, left out: {failing}",
        f"brands: given {given}, left out {len(readings) - given}",
        f"sizes against the registry's: {sizes}",
        "results of tuning searches found only through a model's Hebrew name, its own or another product's: "
        f"{len(found)}",
        *(_found(result, covered) for result in found),
    ])
