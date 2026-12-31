"""The scorer (docs/product-names.md section 8; docs/product-names-plan.md Task 8 and its calls 21, 23 and 31): the test
searches' products, looked for in the list each row shows, over the whole registry.

The rows. A, today's search, runs a checkout's own code (`row_a`): the registry goes to the checkout's Python as JSON
(each product's code, title, names and size), its `shopper.search.pieces` builds the pieces, and `row_a.js` answers
every text through the checkout's `search.js`: `normalize`, `pieceFor`, `matches`. The checkout is commit ROW_A_COMMIT
(`git worktree add --detach <scratch>/row-a 7ff9faf`, made from the main checkout and read only: its Python runs with
-B, writing no bytecode into it), at ROW_A_SHA in full with nothing uncommitted, as the command checks; since the
repository's tests cannot count on that commit being there, `shopper.search.today_lookup` is held to the current script
by its own test, and a scoring is refused (FirstStepDiffers) when the twin's lists differ from row A's on any text
(`first_step_differs`): the new search's first step is today's. The stop names the first such text on the tuning half,
and only their count on the held-out half: looking spends that half (docs/product-names.md, section 8), and a scoring
that stops records nothing. So no stop there names a search, by its text, its id or its product's barcode: row A's code
failing is said without its stderr, and any other error by its type and its place in the code (HeldOutFailed); the
command's own refusals keep the same rule. B and C are the search the site has
(`shopper.looser.search`): today's list, then the word index, then the looser step, a close spelling's list and near
matches included. B is that search over the published names alone, the baseline with no model; C is B with the model's
names filed (`Extra`). Any other row is of C's kind, on names of its own: the held-out half, scored once, has five
more, which the command names and gives their names (`names.__main__`): C2 and C3, the same model's later readings of
the held-out products, and each of three models on a sample of products. Row A's lists are in today's order, every
other row's in the site's search's. The script searches a text only from two characters, counted after normalising, so
a shorter one shows nothing in every row. The test searches hold no barcode (8 to 14 digits), which the script answers
with the product's page instead of a list.

Row C's names (the plan's Task 14). They come from a run's readings file (`names.batch.READINGS`), whose lines hold each
answer as the model wrote it but its Hebrew names, those the batch kept, read as the build reads a names file's lines
(the plan's Task 17): `run_readings` reads each line's answer with `from_answer`, then `text_problems`, and leaves out,
counted, a line that fails either (a run writes only answers that passed every check, so on a run as written none
fails); `run_extras` gives each product the registry holds an `Extra`. Given a release file, it is the build's own
answer under it (`shopper.release.extras`): the names `shopper.readings.searched_names` files (en, then the Hebrew names
`shopper.readings.hebrew_names` keeps against the product's published names), and the English name where the site shows
it. Given none, as while tuning, the same names, and no English shown. The ranking never reads the shown name, but in a
"without" search a model's name may say a product is without the thing only when its English is shown
(`shopper.looser.fits_without`): so the command takes only a release made of the run, its names on and shown, whose
names file holds no product the run did not read. The later readings' names are read and filed in the same way, under
the same release; the sample's under none, since a release speaks of one model's names alone.

The cells. A hit is the product searched for among the first FIRST (10) shown; beside it, anywhere in the 50 shown, and
for English the first 1 and the first 3 (ENGLISH_FIRSTS). Columns: source 1 (`source1`); source 2 by style and band
(`everyday 1`, `english 5-9`, ...) and each style's total (`everyday`), its share the bands' shares weighted by each
band's share of the registry (`weights`), given only when every band has searches. A cell's key is `<column>/<measure>`
(`first10`, `in50`, `first1`, `first3`). A cell holds its hits, searches and products, its share (hits over searches;
for a total, the weighted share) and an interval (call 21): RESAMPLES draws of the cell's products with replacement,
within each band for a total, each product's searches moving together, from a `random.Random(SCORE_SEED)` of the
cell's own, the products in barcode order; the 2.5th and 97.5th percentiles by nearest rank.

The misses. Every search whose product is not among the first 10, with its cause: "shown at <place>"; else not among
the 50. In row A, because today's list was full (50 products, none of them it), or because today's search does not find
it. In every other row (`_cause`), worked with that row's own names, the first of these that is so:
  - dropped: the search says "without" (`shopper.looser.parse`), and the product does not fit it: by its word entry it
    is not without each thing the search rules out (`Parsed.things`), or it was in today's list and went. This comes
    first, whatever else stands in its way, since such a search is not to show it;
  - nothing added: a "without" search that names a second thing (`Parsed.adds`) shows what fits of the word index's own
    answer and no more. The product fits and holds every part, but lacks a word as typed, so that answer never had it,
    however full the list. The same is said last, of one that holds each word too, when the list has room;
  - today's list was full: 50 products, none of them it and every one kept, so there was no room for another;
  - a word starts no token of it. When the word index's own answer stands, a word as typed: that is when it shows
    something and the search has no "without", when the search is sizes alone, and when a "without" list has room: had
    others been added to it, a product that fits and holds every part would be there. When the looser step ran, a part
    of the search in every form it may take, so a small word, an attached letter or a size word is then no cause; a
    list of near matches comes here, and so does a close spelling's, asked by the search as typed: no name holds the
    misspelt word;
  - 50 better matches fill the list: it holds 50, and the product ranks below every one the search added to today's
    products, which are kept whatever their rank. The order is `shopper.wordindex.order_key`'s, by the words typed or,
    when the looser step ran, by those each product holds of the parts, the search as typed telling whether it is an
    English one. A full "without" list needs no comparing: what fits of the word index's own answer comes first,
    whatever its rank, and with 50 there is no room for another;
  - no word file read holds it: a search of one-character words reads none; a part-typed start keeps only its first 50
    by that start alone, so a search of several words can rank a product it never read above the ones it shows. (Of a
    "without" search over such a start, the word index may have read it, and cut it before what does not fit went.)

A scoring is put once (call 31): its id is `collector.run.new_run_id(made, "score")`, its key SCORINGS, the Israel day
it was made and the id (`scoring_key`), and `put_scoring` lists that key and refuses, putting nothing, when anything is
there; a new scoring has a new id, a new object the scorecard counts.
"""
import json
import random
import subprocess
import sys
import traceback
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from zoneinfo import ZoneInfo

from names.batch import read_readings
from names.searches import BANDS, HELD_OUT, STYLES, Frozen, Search, band
from shopper.history import Covered
from shopper.looser import Part, fits_without, parse
from shopper.looser import search as site_search
from shopper.readings import Reading, from_answer, searched_names, text_problems
from shopper.release import Names, Release, ReleaseFile
from shopper.release import extras as built_extras
from shopper.search import MAX_SHOWN, normalize, pieces, today_lookup
from shopper.wordindex import Extra, entry, files, order_key, tokens

ROW_A_COMMIT = "7ff9faf"
ROW_A_SHA = "7ff9faf4bbfdeb6c202bcd19940e762524d301a7"
RESAMPLES, SCORE_SEED = 2000, "q50-score"
SCORINGS = "names/scorings/"
FIRST = 10                       # a hit: the product among the first 10 shown
ENGLISH_FIRSTS = (1, 3)          # for English, beside the first 10
NO_NAMES = ("A", "B")            # the rows with no model's names: every other files its own
PERCENTILES = (25, 975)          # per mille: the interval's ends, by nearest rank
NOTHING_ADDED = "nothing added: the search names a second thing"        # a cause (`_cause`)
ROW_A_SCRIPT = Path(__file__).with_name("row_a.js")
ISRAEL = ZoneInfo("Asia/Jerusalem")
# Run by the checkout's own Python under -I (no PYTHONPATH): the checkout's src/ first on the path, then its Covered,
# with stand-ins for the two fields `pieces` does not read, and its pieces, each file's JSON by key.
_PIECES = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from datetime import date\n"
    "from decimal import Decimal\n"
    "from shopper.history import Covered\n"
    "from shopper.search import pieces\n"
    "rows = json.loads(sys.stdin.buffer.read())\n"
    "covered = {code: Covered(code=code, title=title, names=names, size=None if size is None else\n"
    "                         (Decimal(size[0]), size[1]), first_covered=date(2026, 11, 1), last_wide={})\n"
    "           for code, title, names, size in rows}\n"
    "sys.stdout.write(json.dumps({key: json.loads(body) for key, body in pieces(covered).items()}))\n"
)


class RowAFailed(Exception):
    """The checkout's code did not run to an answer."""


class FirstStepDiffers(Exception):
    """`today_lookup` differs from row A on some text: the scoring is refused."""


class HeldOutFailed(Exception):
    """An error while the held-out half was scored, its type and its place alone: its words may name a search."""


class AlreadyScored(Exception):
    """The archive holds the scoring's key already; nothing was put."""


@dataclass(frozen=True)
class Cell:
    hits: int
    searches: int
    products: int
    share: float                 # hits over searches; for a style's total, the bands' shares weighted
    low: float
    high: float


@dataclass(frozen=True)
class Miss:
    search: Search
    row: str
    place: int | None            # the product's place in the list, None when it is not among the 50
    cause: str


@dataclass(frozen=True)
class Scored:
    """One row's scoring of a half: its cells, its misses, and each search's place (None: not among the 50)."""
    cells: dict[str, Cell]
    misses: list[Miss]
    places: dict[str, int | None]


def _searched(text: str) -> bool:
    """The script searches a text from two characters, counted after normalising (search.js's `answer`)."""
    return len(normalize(text)) >= 2


def _texts(texts: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(texts))


def _run(command: list[str], payload, what: str, held_out: bool):
    done = subprocess.run(command, input=json.dumps(payload).encode(), capture_output=True)
    if done.returncode != 0:
        raise RowAFailed(f"{what}: exit {done.returncode}: " + (
            "its stderr is left out on the held-out half, where no stop names a search; nothing was scored" if held_out
            else done.stderr.decode(errors="replace")[-2000:]))
    return json.loads(done.stdout)


def row_a(checkout: Path, covered: Mapping[str, Covered], texts: Sequence[str],
          held_out: bool = False) -> dict[str, list[str]]:
    """Each text's list, as the checkout's own code shows it (the module's docstring, "The rows"); RowAFailed when that
    code fails, with what it wrote to stderr unless the texts are of the held-out half."""
    rows = [[item.code, item.title, item.names, None if item.size is None else [str(item.size[0]), item.size[1]]]
            for item in covered.values()]
    built = _run([sys.executable, "-I", "-B", "-c", _PIECES, str(checkout / "src")], rows, "the checkout's pieces",
                 held_out)
    wanted = [text for text in _texts(texts) if _searched(text)]
    script = checkout / "src" / "shopper" / "static" / "search.js"
    answers = _run(["node", str(ROW_A_SCRIPT), str(script)], {"files": built, "texts": wanted},
                   "the checkout's search.js", held_out)
    if len(answers) != len(wanted):
        raise RowAFailed(f"the checkout's search.js: {len(answers)} answers to {len(wanted)} texts; nothing was scored")
    found = dict(zip(wanted, answers))
    return {text: found.get(text, []) for text in _texts(texts)}


def _today(read, text: str) -> list[list]:
    return today_lookup(read, text) if _searched(text) else []


def _ranked_lists(covered: Mapping[str, Covered], extras: Mapping[str, Extra] | None,
                  texts: Sequence[str]) -> dict[str, list[str]]:
    todays, words = partial(_today, pieces(covered).get), dict(files(covered, extras)).get
    return {text: [item[0] for item in site_search(words, text, todays(text), todays=todays).shown]
            if _searched(text) else [] for text in _texts(texts)}


def row_b(covered: Mapping[str, Covered], texts: Sequence[str]) -> dict[str, list[str]]:
    """Each text's list as the site's search shows it with no model's names (the module's docstring, "The rows")."""
    return _ranked_lists(covered, None, texts)


def row_c(covered: Mapping[str, Covered], extras: Mapping[str, Extra], texts: Sequence[str]) -> dict[str, list[str]]:
    """Each text's list as the site's search shows it with the model's names filed: row C's, and any row's of its
    kind."""
    return _ranked_lists(covered, extras, texts)


def run_readings(body: bytes) -> tuple[dict[str, Reading], int]:
    """A run's readings file (the module's docstring, "Row C's names"): each reading by barcode, and the count of lines
    whose answer fails `from_answer` or `text_problems`, left out. BadReadings for a line that is no reading."""
    read_readings(body)
    readings, failing = {}, 0
    for line in body.decode("utf-8").split("\n"):
        if not line:
            continue
        found = json.loads(line)
        reading = from_answer(found["barcode"], found["answer"])
        if isinstance(reading, str) or text_problems(reading):
            failing += 1
        else:
            readings[found["barcode"]] = reading
    return readings, failing


def run_extras(readings: Mapping[str, Reading], covered: Mapping[str, Covered],
               release: ReleaseFile | None = None) -> dict[str, Extra]:
    """Row C's names from a run's readings (the module's docstring, "Row C's names"), of the products the registry
    holds: under `release` the build's own; with none, the names it searches and no English shown."""
    kept = {code: reading for code, reading in readings.items() if code in covered}
    if release is None:
        return {code: Extra("", searched_names(reading, covered[code].names.values()))
                for code, reading in kept.items()}
    used = Release(key="", id=release.id, names_on=release.names_on, shown=release.shown, held=frozenset(release.held),
                   readings=kept, skipped={}, scorecard=None)
    return built_extras(Names(None, used, None, ()), covered)


def first_step_differs(covered: Mapping[str, Covered], row_a_lists: Mapping[str, list[str]]) -> list[str]:
    """The texts whose list by `today_lookup` is not row A's."""
    read = pieces(covered).get
    return [text for text, found in row_a_lists.items() if [item[0] for item in _today(read, text)] != found]


def weights(covered: Mapping[str, Covered]) -> dict[str, float]:
    """Each band's share of the registry's products."""
    counts = {name: 0 for name, _, _ in BANDS}
    for item in covered.values():
        counts[band(item)] += 1
    return {name: count / len(covered) for name, count in counts.items()}


def _place(found: list[str], code: str) -> int | None:
    return found.index(code) + 1 if code in found else None


def _measures(style: str) -> list[tuple[str, int]]:
    extra = [(f"first{depth}", depth) for depth in ENGLISH_FIRSTS] if style == "english" else []
    return [(f"first{FIRST}", FIRST), ("in50", MAX_SHOWN), *extra]


def _groups(lists: Mapping[str, list[str]], searches: Sequence[Search], depth: int) -> list[tuple[int, int]]:
    """Each product's (hits, searches) within `depth`, in barcode order: a product's searches stay together."""
    found = {}
    for search in sorted(searches, key=lambda search: search.barcode):
        place = _place(lists[search.text], search.barcode)
        hits, count = found.get(search.barcode, (0, 0))
        found[search.barcode] = (hits + int(place is not None and place <= depth), count + 1)
    return list(found.values())


def _share(strata: Sequence[tuple[float, list[tuple[int, int]]]]) -> float:
    return sum(weight * sum(hits for hits, _ in groups) / sum(count for _, count in groups)
               for weight, groups in strata)


def _rank(ordered: list[float], per_mille: int) -> float:
    """The value at that percentile by nearest rank: the ceiling of its share of the count, from 1."""
    return ordered[(len(ordered) * per_mille + 999) // 1000 - 1]


def _cell(strata: Sequence[tuple[float, list[tuple[int, int]]]]) -> Cell:
    """A cell from its bands (one for a plain cell, weight 1), each its products' (hits, searches)."""
    rng = random.Random(SCORE_SEED)
    draws = sorted(_share([(weight, rng.choices(groups, k=len(groups))) for weight, groups in strata])
                   for _ in range(RESAMPLES))
    return Cell(hits=sum(hits for _, groups in strata for hits, _ in groups),
                searches=sum(count for _, groups in strata for _, count in groups),
                products=sum(len(groups) for _, groups in strata), share=_share(strata),
                low=_rank(draws, PERCENTILES[0]), high=_rank(draws, PERCENTILES[1]))


def table(lists: Mapping[str, list[str]], searches: Sequence[Search], halves: Mapping[str, str], half: str,
          weights: Mapping[str, float]) -> dict[str, Cell]:
    """The half's cells, by key (the module's docstring, "The cells"); a cell with no search is left out."""
    chosen = [search for search in searches if halves[search.barcode] == half]
    cells = {}
    source1 = [search for search in chosen if search.source == 1]
    for measure, depth in _measures("other_chain"):
        if source1:
            cells[f"source1/{measure}"] = _cell([(1.0, _groups(lists, source1, depth))])
    for style in STYLES[1:]:
        by_band = {name: [search for search in chosen if search.source == 2 and search.style == style and
                          search.band == name] for name, _, _ in BANDS}
        for measure, depth in _measures(style):
            for name, found in by_band.items():
                if found:
                    cells[f"{style} {name}/{measure}"] = _cell([(1.0, _groups(lists, found, depth))])
            if all(by_band.values()):
                cells[f"{style}/{measure}"] = _cell([(weights[name], _groups(lists, found, depth))
                                                     for name, found in by_band.items()])
    return cells


def _every_word_starts(words: Sequence[str], names: list[str]) -> bool:
    found = [tokens(name) for name in names]
    return all(any(token.startswith(word) for name in found for token in name) for word in words)


def _word_entry(covered: Mapping[str, Covered], extras: Mapping[str, Extra], code: str) -> list:
    """The product's word entry as a row files it: the published names, then the row's own model names."""
    return entry(covered[code], extras.get(code))


def _held(parts: Sequence[Part], item: list) -> str | None:
    """The words of the first form the product holds of each part, by which the search ranks it; None when it holds
    some part in no form."""
    forms = [next((form for form in part.forms if _every_word_starts(form, item[4:])), None) for part in parts]
    return None if None in forms else " ".join(word for form in forms for word in form)


def _below_every_added(text: str, parts: Sequence[Part], shown: list[str], known: set[str], code: str,
                       word_entry) -> bool:
    """Whether the product ranks, by the words each holds of the search's parts, below every product the search `text`
    added to today's (`known`); False when it added none."""
    def place(found: str) -> tuple:
        item = word_entry(found)
        return order_key(_held(parts, item), item, typed=text)

    added = [place(found) for found in shown if found not in known]
    return bool(added) and place(code) > max(added)


def _cause(text: str, shown: list[str], today: list[list], code: str, word_entry) -> str:
    """Why a row other than A does not show the product among the 50 (the module's docstring, "The misses")."""
    words, item, known = normalize(text).split(" "), word_entry(code), {found[0] for found in today}
    parsed, typed = parse(words), [Part(((word,),)) for word in words]
    things = parsed.things
    if things and (code in known or not all(fits_without(item, thing) for thing in things)):
        return 'dropped: a "without" search it does not fit'
    if not parsed.adds and _held(parsed.parts, item) is not None and _held(typed, item) is None:
        return NOTHING_ADDED
    if len(today) >= MAX_SHOWN and known.issubset(shown):
        return "today's list was full"
    if things:      # with room, the looser step would have added it, were it to add any: so the words typed are asked
        stands = len(shown) < MAX_SHOWN
    else:
        stands = bool(today) or all(part.size for part in parsed.parts) or (
            shown != [] and all(_held(typed, word_entry(found)) is not None for found in shown))
    parts = typed if stands else parsed.parts       # what the list asks of a product
    if _held(parts, item) is None:
        return "a word starts no token of it"
    if len(shown) >= MAX_SHOWN and (things or _below_every_added(text, parts, shown, known, code, word_entry)):
        return "50 better matches"
    if not parsed.adds:
        return NOTHING_ADDED
    return "no word file read holds it"


def misses(lists: Mapping[str, list[str]], searches: Sequence[Search], halves: Mapping[str, str], half: str, row: str,
           covered: Mapping[str, Covered], extras: Mapping[str, Extra]) -> list[Miss]:
    """The half's searches whose product is not among the row's first 10, each with its cause (the module's docstring,
    "The misses"); `extras` are the row's own model names, none for A and B."""
    read = pieces(covered).get
    word_entry = partial(_word_entry, covered, extras)
    found = []
    for search in searches:
        if halves[search.barcode] != half:
            continue
        shown = lists[search.text]
        place = _place(shown, search.barcode)
        if place is not None and place <= FIRST:
            continue
        today = _today(read, search.text)
        if place is not None:
            cause = f"shown at {place}"
        elif row != "A":
            cause = f"not among the 50: {_cause(search.text, shown, today, search.barcode, word_entry)}"
        elif len(today) >= MAX_SHOWN:
            cause = "not among the 50: today's list was full"
        else:
            cause = "not among the 50: today's search does not find it"
        found.append(Miss(search, row, place, cause))
    return found


def score(frozen: Frozen, covered: Mapping[str, Covered], half: str, rows: Sequence[str], checkout: Path,
          extras: Mapping[str, Mapping[str, Extra]] | None = None) -> dict[str, Scored]:
    """The half scored on each of `rows`, in their order: row A from the checkout, run for the first step's check
    whichever rows are asked for; FirstStepDiffers when `today_lookup` differs from it. Every row but A and B files
    the model's names `extras` gives it, by row (`run_extras`); ValueError for such a row with none given. On the
    held-out half no error names a search (the module's docstring, "The rows")."""
    names = extras or {}
    for row in rows:
        if row not in NO_NAMES and row not in names:
            raise ValueError(f"row {row} is scored on the model's names: give its extras")
    try:
        return _score_half(frozen, covered, half, rows, checkout, names)
    except (FirstStepDiffers, RowAFailed):      # each says no more than it may of its half
        raise
    except Exception as error:
        if half != HELD_OUT:
            raise
        at = traceback.extract_tb(error.__traceback__)[-1]
        raise HeldOutFailed(f"the held-out half: {type(error).__name__} at {Path(at.filename).name}:{at.lineno}, its "
                            "words left out, since they may name a search; nothing was scored") from None


def _score_half(frozen: Frozen, covered: Mapping[str, Covered], half: str, rows: Sequence[str], checkout: Path,
                names: Mapping[str, Mapping[str, Extra]]) -> dict[str, Scored]:
    """`score`'s work, each row's names given."""
    chosen = [search for search in frozen.searches if frozen.halves[search.barcode] == half]
    texts = _texts([search.text for search in chosen])
    lists = {"A": row_a(checkout, covered, texts, half == HELD_OUT)}
    differs = first_step_differs(covered, lists["A"])
    if differs:
        first = "" if half == HELD_OUT else f", first {differs[0]!r}"        # looking spends it
        raise FirstStepDiffers(f"{len(differs)} searches: today_lookup differs from row A's checkout{first}; nothing "
                               "was scored")
    if "B" in rows:
        lists["B"] = row_b(covered, texts)
    for row in rows:
        if row not in NO_NAMES:
            lists[row] = row_c(covered, names[row], texts)
    shares = weights(covered)
    return {row: Scored(table(lists[row], chosen, frozen.halves, half, shares),
                        misses(lists[row], chosen, frozen.halves, half, row, covered, names.get(row, {})),
                        {search.id: _place(lists[row][search.text], search.barcode) for search in chosen})
            for row in rows}


def scoring_key(made: datetime, scoring_id: str) -> str:
    """SCORINGS, the Israel day the scoring was made, and its id."""
    if made.tzinfo is None or made.utcoffset() is None:
        raise ValueError("the scoring's time must carry a time zone")
    return f"{SCORINGS}{made.astimezone(ISRAEL).date().isoformat()}/{scoring_id}.json"


def scoring_body(scored: Mapping[str, Scored], half: str, made: datetime, scoring_id: str,
                 provenance: Mapping, shares: Mapping[str, float]) -> bytes:
    """The scoring's record: its id and time, the half, what it was scored against (`provenance`: the freeze's and the
    registry's SHA-256 and day, row A's commit, the scorer's, with row C the run its names came from and the release
    that says which are shown, when one is given, and for the held-out half `runs`, the run of each row with names),
    the bands' weights, and each row's cells, misses and places."""
    rows = {row: {"cells": {key: asdict(cell) for key, cell in result.cells.items()},
                  "misses": [{"id": miss.search.id, "barcode": miss.search.barcode, "text": miss.search.text,
                              "place": miss.place, "cause": miss.cause} for miss in result.misses],
                  "places": result.places}
            for row, result in scored.items()}
    record = {"v": 1, "id": scoring_id, "made": made.astimezone(timezone.utc).isoformat(), "half": half,
              **provenance, "resamples": RESAMPLES, "seed": SCORE_SEED, "weights": dict(shares), "rows": rows}
    return json.dumps(record, ensure_ascii=False, sort_keys=True, indent=1).encode() + b"\n"


def _line(key: str, row: str, cell: Cell) -> str:
    """A cell's line; a style's total (its column the style alone) marks its share weighted and its counts pooled."""
    total = key.split("/")[0] in STYLES
    weighted, pooled = (" weighted by band", " pooled") if total else ("", "")
    return (f"{key} {row}: {cell.share:.1%}{weighted} [{cell.low:.1%} to {cell.high:.1%}], {cell.hits} of "
            f"{cell.searches} searches{pooled}, {cell.products} products")


def report(scored: Mapping[str, Scored]) -> str:
    """The table, a line a cell and row, then every miss with its cause."""
    lines = ["A style's total weights its bands by their share of the registry; [low to high] resamples products."]
    first = next(iter(scored.values()))
    for key in first.cells:
        for row, result in scored.items():
            lines.append(_line(key, row, result.cells[key]))
    for row, result in scored.items():
        lines.append(f"Row {row}: {len(result.misses)} searches without their product in the first {FIRST}")
        lines.extend(f"  {miss.search.id} {miss.search.text!r}: {miss.cause}" for miss in result.misses)
    return "\n".join(lines)


def put_scoring(store, key: str, body: bytes, now: datetime) -> str:
    """Put the scoring once, write-once under the lock, at its own key; AlreadyScored, nothing put, when the key is
    there already, of the same body or another."""
    there = sorted(store._keys(key))
    if there:
        raise AlreadyScored(f"the archive holds {', '.join(there)} already: a scoring is put once; nothing was put")
    store.put_record(key, body, now)
    return key
