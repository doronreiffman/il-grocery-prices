"""The read of 200 and the review list (docs/product-names.md sections 1 and 6, decisions 6 and 7;
docs/product-names-plan.md Task 20 and its calls 26 and 31): the draw, the two local pages, the marks files, the settled
tally and the marks' record. Nothing here reaches the public site: the commands (`names read`, `names review`) write
under --data's names/read/, never under site/, which the upload walks.

The draw (`draw_read`). 200 products (READ_SIZE) of the shown run's readings in READ_SEED's order
(`names.searches.ordered`), less those the command excludes (the trial's, both halves of the frozen test's, by the
owner's word of 21 December 2026, and every other run's draw, so a second read is a fresh 200) and those held; ShortDraw
when fewer are left. `draw_body` is its file, the same bytes for the same draw.

A row, on both pages and in the second reader's data (`read_data`), is the product as its page will show it: the
product page's own names block (`shopper.product._names`: each published name with who lists it, then the English name,
labelled, as `shopper.readings.shown_name` gives it), and beside it any other name the model was given that the
registry's day lacks (compared once normalised), the manufacturer strings it was given (`names.inputs.given`), the size
the chains state, as the product page writes it, and the brand and size the model read; "none" for an empty one. Every
chain's and model's value is escaped, in an element of its own with a direction. The review page shows both runs' brands
side by side, its rows by brand pair, the largest group first (`by_pair`), and its n is the row's number in the CSV, the
header being row 1, as `names release` counts rows.

The marking is on the pages, by offline/names/marks.js, set inline as each page is made: it gives the CSV's whole text.
What each mark means stands once, in MARK_WORDS and BRAND_WORDS, at the head of the read's page and in the second
reader's data.

The marks files are CSVs of MARKS' columns, a row a product: "x" in either case for a mark, one of BRAND_MARKS for the
brand, never empty (an empty one is a row not read yet), and a note. A template holds n, the barcode and empty cells,
never a chain's or a model's text. One reader reads all three (`read_marks`): UTF-8, a byte-order mark or none, its
wholly empty rows passed over; a row is found by its n and its barcode then compared with the draw's. BadMarks, naming
the file, the row and the column, for anything else, a file that cannot be read among them, and for a brand of another
product or an invented one without `wrong`, since either makes the name wrong (design, section 1).

The tally (`tally`). Each reader's file holds every row of the draw; the settled file exactly the rows the two marked
apart in any column but the note (`differences`), and it changes no column the two marked alike. The settled count is
the marks both gave on the other rows and the settled marks on these. The read passes at PASS_WRONG settled wrong or
fewer; each reader's own counts, and every other mark, are counted and gate nothing.

The marks' record (`marks_body`) holds the three files' marks and the tally, and no name and no manufacturer string but
what a reader's note holds: the run's files in the archive hold them. A note goes in as typed (STAYS says so on the
page, in the second reader's data and with every tally). `put_marks` puts it once, at names/reads/<the run's Israel
day>/<run id>.json, under the lock; AlreadyRead, nothing put, when that key is there, of the same body or another.
"""
import csv
import io
import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path

from basket.units import Size
from basket.words import size_text
from names.inputs import Snapshot, given
from names.release import HEADER
from names.searches import ShortDraw, ordered
from shopper.columns import COLUMNS
from shopper.history import Covered
from shopper.product import _names, _span
from shopper.readings import Reading, shown_name
from shopper.search import normalize
from shopper.shell import text

READ_SIZE, READ_SEED, PASS_WRONG = 200, "q50-read", 4
MARKS = ("n", "barcode", "wrong", "missing", "guess", "style", "brand", "adds_kind", "note")
READS = "names/reads/"
FOLDER = Path("names") / "read"            # under --data, a folder a shown run: the draw, the pages and the CSVs
DRAW = "draw.json"
OWNER_CSV, AGENT_CSV, SETTLED_CSV = "marks-owner.csv", "marks-agent.csv", "marks-settled.csv"
SCRIPT = Path(__file__).with_name("marks.js")
# What each mark means, for both readers.
MARK_WORDS = {
    "wrong": "the name says something the product is not (another product, or another product's brand)",
    "missing": "it leaves out something the names state that matters",
    "guess": "it adds a detail the names do not state",
    "style": "right, but unnatural English",
    "adds_kind": "it adds what kind of product it is, from general knowledge, where the names do not say (this is not "
                 "a guess)",
}
BRAND_WORDS = {
    "right": "the brand is right",
    "common_word": "an ordinary word is taken for a brand",
    "other_brand": "a different brand is given: also mark wrong",
    "left_out": "the names state a brand and none is given",
    "invented": "a brand is given and no such brand is stated: also mark wrong",
    "none": "no brand is stated and none is given",
}
BRAND_MARKS = tuple(BRAND_WORDS)
WRONG_BRANDS = ("other_brand", "invented")
COMPARED = MARKS[2:-1]                                              # what the readers can differ on: not the note
TICKS = tuple(column for column in COMPARED if column != "brand")
OWNER, AGENT, SETTLED = "owner", "agent", "settled"
STAYS = "A note goes into the archive as typed and stays there ten years."
HOW = ("Several marks on one name are fine. The brand mark judges the brand as the English name and the brand beside "
       f"it give it, and every product needs one: a row without a brand mark counts as not read yet. {STAYS}")
HOW_CSV = ("Answer with a CSV and nothing else: the columns as its first row, then a row a product, in order. A mark "
           "is x, and empty when it does not apply; brand is one of the brand marks; note is free text, in double "
           "quotes when it holds a comma, a quote or a line break. ")
NONE = "none"


class BadMarks(Exception):
    """A marks file the read refuses; the message names the file and the rule."""


class AlreadyRead(Exception):
    """The archive holds this run's marks already; nothing was put."""


@dataclass(frozen=True)
class Tally:
    """The marks counted, each count by reader ("owner", "agent") and "settled"; `brands` by brand mark within; and
    whether the read passed."""
    wrong: dict[str, int]
    missing: dict[str, int]
    guess: dict[str, int]
    style: dict[str, int]
    brands: dict[str, dict[str, int]]
    adds_kind: dict[str, int]
    passed: bool


@dataclass(frozen=True)
class _Row:
    """What a row shows (the module's docstring)."""
    item: Covered
    english: str
    also: tuple[str, ...]
    makers: tuple[str, ...]
    chains_size: str
    brand: str
    size: str


def _json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()


# the draw

def draw_read(readings: Iterable[str], exclude: set[str], held: set[str]) -> list[str]:
    """The read's products, in order, of the barcodes `readings` holds (the module's docstring); ShortDraw when fewer
    than READ_SIZE are left."""
    left = ordered([code for code in readings if code not in exclude and code not in held], READ_SEED)
    if len(left) < READ_SIZE:
        raise ShortDraw(f"the read: {len(left)} products to draw from, not {READ_SIZE}")
    return left[:READ_SIZE]


def draw_body(codes: Sequence[str], *, run_id: str, brands_run: str, registry_day: date,
              readings_sha256: str) -> bytes:
    """The draw's file: the two runs, the registry's day, the shown run's readings' SHA-256, the seed and the products
    in order. No time, so the same draw is the same bytes."""
    return _json({"v": 1, "run": run_id, "brands_run": brands_run, "registry_day": registry_day.isoformat(),
                  "readings_sha256": readings_sha256, "seed": READ_SEED, "codes": list(codes)})


# the rows

def _row(item: Covered, snapshot: Snapshot, reading: Reading) -> _Row:
    found = given(snapshot, item.code)
    published = {normalize(name) for name in item.names.values()}
    return _Row(item=item, english=shown_name(reading, item)[0],
                also=tuple(name for name in found.names if normalize(name) not in published), makers=found.makers,
                chains_size=NONE if item.size is None else size_text(Size(*item.size)), brand=reading.brand or NONE,
                size=NONE if reading.size is None else f"{reading.size[0]:f} {reading.size[1]}")


def _bdi(value: str) -> str:
    """A maker, a brand or a size, escaped, in an element of its own whose direction is its own text's."""
    return value if value == NONE else f"<bdi>{text(value)}</bdi>"


def _facts(row: _Row, brands: Sequence[tuple[str, str]]) -> str:
    """The product as its page shows it, and what stands beside it; `brands` as (label, brand)."""
    facts = [("Another name also given to the model", ", ".join(map(_span, row.also)))] if row.also else []
    facts += [("Manufacturer, as the chains give it", ", ".join(map(_bdi, row.makers)) or NONE),
              ("Size the chains state, which the page shows apart from the name", _bdi(row.chains_size)),
              *((label, _bdi(brand)) for label, brand in brands),
              ("Size, as the model read it", _bdi(row.size))]
    listed = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in facts)
    return f'{_names(row.item, row.english)}\n<dl class="facts">{listed}</dl>'


def _article(n: int, code: str, body: str, controls: str) -> str:
    return (f'<article data-n="{n}" data-barcode="{escape(code)}">\n<h3>{n}. {text(code)}</h3>\n{body}\n'
            f'<p class="marks">{controls}</p>\n</article>')


# the pages

STYLE = """:root{color-scheme:light dark}
body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:0 auto;padding:1rem}
header{position:sticky;top:0;background:Canvas;border-bottom:1px solid GrayText;padding:.5rem 0}
header p,.marks{margin:.25rem 0}
article{border-top:1px solid GrayText;padding:.75rem 0}
h3{font-size:1rem;margin:0}
.names{list-style:none;margin:.25rem 0;padding:0}
.by-ai{font-weight:700;font-size:1.25rem}
dl{margin:.25rem 0}dt{color:GrayText;font-size:.85rem}dd{margin:0 0 .25rem}
.facts{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem}
.marks label{margin-right:1rem}
textarea{vertical-align:top;font:inherit;width:20rem}
#csv{width:100%;font:13px/1.4 ui-monospace,monospace}"""


def _menu(attributes: str, choices: Sequence[str], empty: str) -> str:
    options = "".join(f'<option value="{choice}">{choice}</option>' for choice in choices)
    return f'<select {attributes}><option value="">{empty}</option>{options}</select>'


def _page(title: str, intro: str, main: str, *, key: str, columns: Sequence[str], done: str, word: str,
          file: str) -> str:
    """A local page: one file, its style and its script inline (the module's docstring); `file` the CSV its button's
    text goes in, `done` and `word` the column that tells a row is done and what the page calls that."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{title}</title>
<style>
{STYLE}
</style>
</head>
<body>
<h1>{title}</h1>
{intro}
<form autocomplete="off">
<header>
<p><strong id="progress"></strong> <button type="button" id="copy">Copy the CSV</button> <span id="told"></span></p>
<p id="kept"></p>
</header>
<main data-key="{escape(key)}" data-columns="{",".join(columns)}" data-done="{done}" data-word="{word}">
{main}
</main>
<h2>The CSV</h2>
<p>The button puts the whole CSV here and copies it. Paste it over everything in {text(file)}, beside this page, in a
text editor, and save. A spreadsheet may turn the barcodes into numbers.</p>
<textarea id="csv" rows="8" readonly></textarea>
</form>
<script>
{SCRIPT.read_text(encoding="utf-8")}</script>
</body>
</html>
"""


def _definitions(words: Mapping[str, str]) -> str:
    return "<dl>" + "".join(f"<dt>{mark}</dt><dd>{meaning}</dd>" for mark, meaning in words.items()) + "</dl>"


def read_page(codes: Sequence[str], covered: Mapping[str, Covered], snapshot: Snapshot,
              readings: Mapping[str, Reading], *, run_id: str) -> str:
    """The read's page: each product as its page will show it, with its marks (the module's docstring); `run_id` the
    shown run, which the marks kept in the browser are filed under."""
    controls = (f"<label>Brand {_menu('name="brand"', BRAND_MARKS, 'not read yet')}</label> "
                + " ".join(f'<label><input type="checkbox" name="{mark}"> {mark}</label>' for mark in TICKS)
                + ' <label>Note <textarea name="note" rows="1" placeholder="stays ten years, as typed"></textarea>'
                  '</label>')
    rows = []
    for n, code in enumerate(codes, start=1):
        row = _row(covered[code], snapshot, readings[code])
        rows.append(_article(n, code, _facts(row, [("Brand, as the model read it", row.brand)]), controls))
    intro = f"<p>{text(HOW)}</p>\n<h2>The marks</h2>\n{_definitions(MARK_WORDS)}\n<h2>The brand marks</h2>\n" \
            f"{_definitions(BRAND_WORDS)}"
    return _page(f"The read of {len(codes)} English names", intro, "\n".join(rows), key=f"names read {run_id}",
                 columns=MARKS, done="brand", word="read", file=OWNER_CSV)


def read_data(codes: Sequence[str], covered: Mapping[str, Covered], snapshot: Snapshot,
              readings: Mapping[str, Reading]) -> dict:
    """The page's content for the second reader, with what each mark means and the CSV to answer with; nothing of any
    marks file."""
    products = []
    for n, code in enumerate(codes, start=1):
        row = _row(covered[code], snapshot, readings[code])
        products.append({"n": n, "barcode": code, "english": row.english,
                         "names": {column.name: row.item.names[column.key] for column in COLUMNS
                                   if column.key in row.item.names},
                         "also_given": list(row.also), "manufacturers": list(row.makers),
                         "chains_size": row.chains_size, "brand": row.brand, "size": row.size})
    return {"how": HOW_CSV + HOW, "marks": MARK_WORDS, "brand": BRAND_WORDS, "columns": list(MARKS),
            "products": products}


def by_pair(held: Iterable[str], opus: Mapping[str, Reading], sonnet: Mapping[str, Reading]) -> list[list[str]]:
    """The held barcodes grouped by their two brands, normalised as `names.release.held` compares them: the largest
    group first, a tie by the groups' first barcodes, and by barcode within a group."""
    groups: dict[tuple[str, str], list[str]] = {}
    for code in sorted(held):
        groups.setdefault((normalize(opus[code].brand), normalize(sonnet[code].brand)), []).append(code)
    return sorted(groups.values(), key=len, reverse=True)       # a tie keeps its order, the first barcodes'


def review_csv(release_id: str | None) -> str:
    """The review CSV's name: the whole list's, or the one of what a release still holds."""
    return "review.csv" if release_id is None else f"review-{release_id}.csv"


def review_page(held: Iterable[str], covered: Mapping[str, Covered], snapshot: Snapshot, opus: Mapping[str, Reading],
                sonnet: Mapping[str, Reading], *, run_id: str, release_id: str | None = None) -> str:
    """The review page: each held product as its page would show it, both brands beside it, by brand pair (the module's
    docstring); `run_id` the shown run and `release_id` the release that narrowed the list, or None."""
    choices = ("show", "hold")
    controls = f"<label>Decision {_menu('name="decision"', choices, 'not decided yet')}</label>"
    sections, n = [], 1                                         # the CSV's row 1 is its header
    for group in by_pair(held, opus, sonnet):
        rows = []
        for code in group:
            n += 1
            row = _row(covered[code], snapshot, opus[code])
            brands = [("Brand, as Opus read it", row.brand), ("Brand, as Sonnet read it", sonnet[code].brand)]
            rows.append(_article(n, code, _facts(row, brands), controls))
        first = group[0]
        sections.append(
            f"<section>\n<h2>Opus: {_bdi(opus[first].brand)}, Sonnet: {_bdi(sonnet[first].brand)} ({len(group)} "
            f"product{'' if len(group) == 1 else 's'})</h2>\n<p><label>Every row of this pair still empty: "
            f"{_menu('data-pair', choices, 'choose')}</label></p>\n" + "\n".join(rows) + "\n</section>")
    intro = ("<p>Each product here has two brands, one from each model, so its English name is held back. Show: the "
             "English name is right and may be shown. Hold: looked at, and kept back. Empty: not decided yet.</p>\n"
             "<p>Each product's number is its row in the CSV, whose header is row 1.</p>")
    return _page("The review list", intro, "\n".join(sections),
                 key=f"names review {run_id}" + ("" if release_id is None else f" {release_id}"), columns=HEADER,
                 done="decision", word="decided", file=review_csv(release_id))


def review_template(held: Iterable[str]) -> str:
    """The review's CSV, of names.release's HEADER: a row a barcode, in the order given, its decision empty ("show" or
    "hold" to come)."""
    return "".join(f"{line}\n" for line in [",".join(HEADER), *(f"{code}," for code in held)])


# the marks files

def marks_template(codes: Sequence[str], only: Iterable[str] | None = None) -> str:
    """A marks file with every mark empty: MARKS' header, then a row a product, or a row for each of `only`, with its n
    in the draw."""
    kept = set(codes if only is None else only)
    empty = "," * (len(MARKS) - 2)
    rows = [f"{n},{code}{empty}" for n, code in enumerate(codes, start=1) if code in kept]
    return "".join(f"{line}\n" for line in [",".join(MARKS), *rows])


def _refuse(path: Path, rule: str):
    raise BadMarks(f"{path}: {rule}; nothing was written or put")


def _cells(path: Path) -> list[list[str]]:
    """A marks file's rows after its header, the wholly empty ones passed over."""
    try:
        rows = [row for row in csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig"))) if any(row)]
    except OSError as error:
        _refuse(path, f"cannot be read ({error.strerror})")
    except (UnicodeDecodeError, csv.Error) as error:
        _refuse(path, f"not a CSV in UTF-8 ({error}): save it as plain text in UTF-8")
    if not rows or rows[0] != list(MARKS):
        _refuse(path, f"the first row is not {','.join(MARKS)}")
    return rows[1:]


def _marks(path: Path, cells: Mapping[str, str]) -> dict:
    """A row's marks: each of TICKS true or false, the brand mark and the note."""
    row, marks = f"row {cells['n']}", {}
    for column in TICKS:
        if cells[column] not in ("", "x", "X"):
            _refuse(path, f"{row}, {column}: {cells[column]!r} is neither x nor empty")
        marks[column] = cells[column] != ""
    brand = cells["brand"]
    if not brand:
        _refuse(path, f"{row} ({cells['barcode']}) has no brand mark: it is not read yet")
    if brand not in BRAND_MARKS:
        _refuse(path, f"{row}, brand: {brand!r} is not one of {', '.join(BRAND_MARKS)}")
    if brand in WRONG_BRANDS and not marks["wrong"]:
        _refuse(path, f"{row}, brand: {brand} makes the name wrong, and wrong is not marked")
    return {**marks, "brand": brand, "note": cells["note"]}


def read_marks(codes: Sequence[str], path: Path, only: Iterable[str] | None = None) -> dict[str, dict]:
    """The marks file at `path` over the draw `codes`, by barcode in the draw's order: a row for every product, or for
    exactly those of `only`, the rows the readers marked apart. BadMarks for anything else (the module's docstring)."""
    places = {str(n): code for n, code in enumerate(codes, start=1)}
    wanted = set(codes if only is None else only)
    found = {}
    for row in _cells(path):
        if len(row) != len(MARKS):
            _refuse(path, f"the row starting {','.join(row[:2])} has {len(row)} cells, not {len(MARKS)} (a note with a "
                          "comma goes in double quotes)")
        cells = dict(zip(MARKS, row))
        n, code = cells["n"], cells["barcode"]
        if n not in places:
            _refuse(path, f"{n!r} is no row of the draw")
        if code != places[n]:
            _refuse(path, f"row {n}: barcode {code!r} is not the draw's {places[n]}: a spreadsheet may have turned the "
                          "barcodes into numbers")
        if code in found:
            _refuse(path, f"row {n} is there twice")
        if code not in wanted:
            _refuse(path, f"row {n} ({code}) is marked alike by both readers, so it is not one to settle")
        found[code] = _marks(path, cells)
    for n, code in places.items():
        if code in wanted and code not in found:
            _refuse(path, f"no row {n} ({code})")
    return {code: found[code] for code in codes if code in found}


def _apart(owner: Mapping[str, Mapping], agent: Mapping[str, Mapping]) -> list[str]:
    return [code for code in owner if any(owner[code][column] != agent[code][column] for column in COMPARED)]


def differences(codes: Sequence[str], owner_csv: Path, agent_csv: Path) -> list[str]:
    """The products the two readers marked apart, in the draw's order: any column but the note."""
    return _apart(read_marks(codes, owner_csv), read_marks(codes, agent_csv))


def _settled(codes: Sequence[str], owner_csv: Path, agent_csv: Path, settled_csv: Path) -> dict[str, dict[str, dict]]:
    """Both readers' marks and the settled ones over every product (the module's docstring); a row marked alike settles
    as both marked it, with no note."""
    owner, agent = read_marks(codes, owner_csv), read_marks(codes, agent_csv)
    settled = {code: {**marks, "note": ""} for code, marks in owner.items()}
    for code, marks in read_marks(codes, settled_csv, _apart(owner, agent)).items():
        for column in COMPARED:
            both = owner[code][column]
            if both == agent[code][column] != marks[column]:
                said = (f"both readers gave {both}" if column == "brand" else
                        "both readers marked it" if both else "neither reader marked it")
                _refuse(settled_csv, f"row {codes.index(code) + 1}, {column}: {said}, and the settled row changes it")
        settled[code] = marks
    return {OWNER: owner, AGENT: agent, SETTLED: settled}


def _tally(marks: Mapping[str, Mapping[str, Mapping]]) -> Tally:
    counts = {column: {reader: sum(row[column] for row in rows.values()) for reader, rows in marks.items()}
              for column in TICKS}
    brands = {reader: {**dict.fromkeys(BRAND_MARKS, 0), **Counter(row["brand"] for row in rows.values())}
              for reader, rows in marks.items()}
    return Tally(**counts, brands=brands, passed=counts["wrong"][SETTLED] <= PASS_WRONG)


def tally(codes: Sequence[str], owner_csv: Path, agent_csv: Path, settled_csv: Path) -> Tally:
    """The read's tally over the draw `codes` (the module's docstring); BadMarks for a file it refuses."""
    return _tally(_settled(codes, owner_csv, agent_csv, settled_csv))


def said(marks: Mapping) -> str:
    """A reader's marks of one product on one line."""
    parts = [f"brand {marks['brand']}", *(column for column in TICKS if marks[column])]
    return "; ".join([*parts, *([f"note {marks['note']!r}"] if marks["note"] else [])])


def tally_report(found: Tally, size: int) -> str:
    """The tally as printed: a line a reader and the settled one, then whether the read of `size` passed."""
    lines = []
    for reader in (OWNER, AGENT, SETTLED):
        counted = ", ".join(f"{getattr(found, column)[reader]} {column}" for column in TICKS)
        brands = ", ".join(f"{count} {brand}" for brand, count in found.brands[reader].items())
        lines.append(f"{reader}: {counted}; brand: {brands}")
    return "\n".join([*lines, f"{'passed' if found.passed else 'not passed'}: {found.wrong[SETTLED]} of {size} settled "
                              f"wrong, {PASS_WRONG} at most"])


# the marks' record

def marks_body(codes: Sequence[str], owner_csv: Path, agent_csv: Path, settled_csv: Path, *, run_id: str, run_day: date,
               readings_sha256: str, brands_run: str, second_reader: str, made: datetime) -> bytes:
    """The read's record: the shown run, its day and its readings' SHA-256, the brands run, the seed and the size, the
    second reader's model, each row's marks by reader and settled, the tally and the time (the module's docstring)."""
    if made.tzinfo is None or made.utcoffset() is None:
        raise ValueError("the marks' time must carry a time zone")
    marks = _settled(codes, owner_csv, agent_csv, settled_csv)
    rows = [{"n": n, "barcode": code, **{reader: found[code] for reader, found in marks.items()}}
            for n, code in enumerate(codes, start=1)]
    return _json({"v": 1, "run": run_id, "run_day": run_day.isoformat(), "readings_sha256": readings_sha256,
                  "brands_run": brands_run, "seed": READ_SEED, "size": len(codes), "second_reader": second_reader,
                  "rows": rows, "tally": asdict(_tally(marks)), "made": made.astimezone(timezone.utc).isoformat()})


def put_marks(store, run_day: date, run_id: str, body: bytes, now: datetime) -> str:
    """Put the marks of the read drawn from the run once, write-once under the lock; their key. AlreadyRead, nothing
    put, when the key is there already, of the same body or another."""
    key = f"{READS}{run_day.isoformat()}/{run_id}.json"
    there = sorted(store._keys(key))
    if there:
        raise AlreadyRead(f"the archive holds {', '.join(there)} already: a run's read is put once; nothing was put")
    store.put_record(key, body, now)
    return key
