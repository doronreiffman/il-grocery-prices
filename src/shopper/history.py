"""History and coverage: the items tables of the day and the 90 days before it, read per column; the covered registry,
carried from day to day; and the 30- and 90-day windows (docs/shopper-site.md P1, P6, Call 10 and "Build and
hosting", with its "Changed after the survey", S1 and "The column"; the plan's Task 8 and question G, the second
pre-flight's S1 and S4).

What is read. The site run for day d reads each chain's items table (`shopper.items`) of d and of the READ_DAYS (90)
days before it, d - 90 to d: P6's 90-day window ends the day before d, and d itself is the page's day. A table of a
later day is never read, whatever the folder holds. A table is its `items.parquet` with its `report.json`; one without
the other is none. The day's own is required (MissingTable, naming the chain and the path, as a missing prices table
stops the basket run); a missing earlier one means no items table that day: the chain's extraction did not run, or
stopped before its items table (no store list, say, after its prices table went up, or any other failure).
The columns are read by name, so a table written before a column was added reads beside one written after, in any
order; `weighed` (q81 W5) is not in the view: `History.weighed_today` reads it from the tables of the history's own
day alone, none from a table written before the flag.

Column-days. Every column of each chain read (`shopper.columns.columns_of`) has a `ColumnDay` for each of the 91
days, from its chain's report of that day: whether the table was there (`present`), whether the column is a hole that
day (B8 per column, as Task 6 wrote it: fewer than half its included stores with a price file, or none included),
whether it is a promotion hole, the chain's promotions error, and the column's counts. A column-day has a record when
its table was there and the column is no hole; a hole is the column's own, so Express can be a hole on a morning its
chain's other columns have records. A chain's table missing for a past day is a hole for each of its columns that day,
and a promotion hole too: nothing is known of its promotions, which is not the same as none. `ColumnDay` is named
apart from `basket.rules.ChainDay` (the first pre-flight's N13).
A column-day also carries its report's count of the products weighed there that day (q81 W6, `weighed`): None from a
report written before the count, or for a day with no table. `stopped_marking` gives the columns whose count fell to
none today, or to under half (q83), from the latest earlier day of the read with a record and a count: the site run's
alert.

Gifts (q92). `History.gifts` holds, by chain and day, the store copies of promotions the day's report counts as dropped
for a `RewardType` 6 link (`gifts`, in its promotions block). It is a chain's count, so no column carries it. A day
whose promotions were not read, or whose report has no such count, is not in it, never 0. `gifts_passed` gives the
chains of GIFTS_LIMIT whose count passed its limit today: the site run's other alert.

Pairs and points. A pair is a (column, product) with a point for each day read on which the column's table has a row
for the product (a row per column and GS1 barcode listed above ₪0.01, Task 6): the listed price, the stores' range,
how many stores list it, whether it is wide, on promotion (None when the chain's promotions were not read), the next
start, the promotions on it, and the day price: S1 of docs/store-first.md, the lower of the listed price and the lowest
promotion that counts that day (S3's filter), as shown, or None on a sale day of unknown price. The day price is worked
out by DuckDB in the stream's own query, from the row's own promotions, before anything reaches Python
(docs/past-day-prices.md, section 1). The promotions are carried from the day the query is given: the history's own,
so today's alone, or every day's with `pairs(every_day=True)`, as scoring asks; a point of a day not carried has None,
never () (section 2). A hole day's rows are points too, for the page to show as from too few files; the windows and
the registry skip them.
`History.pairs` streams the pairs from DuckDB, by code, then column, the points by day.

The covered registry (P1 under S1, Call 10, question G). A product is covered once it is wide at some column on some
day with a record at that column; a wide row on a hole day covers nothing (S1: a hole makes no listed-price claim).
Once covered, it stays in the registry for good: each day's registry is the latest earlier one carried forward and
joined with the days read, so a product last listed long before the read keeps its page. Per product and column the
registry keeps the column's name for it and B7's size, both as of its latest day listed there (a row on any day, a
hole day's included: a name is no price claim), that day, and its last wide day with a record there; per product its
first covered day, the earliest wide day with a record at any column. Of the registry's and the read's, a column's
name and size are from the later listing, the read's on the same day; its last wide day is the later. A product's
title is the longest of its columns' names, a tie to the first in code-point order (Call 4); its size is the one most
of its columns state, a tie to the smaller amount (B7's rule, `basket.rules.most_common_size`, over columns), or None
when none states one. The registry is written to `tables/covered/date=<d>/covered.parquet` (`covered_path`; the
archive's key `basket.archive.kind_key("covered", None, d, "covered.parquet")`, the second pre-flight's S4), one row
per (product, column) by code, then column; `basket.archive.fetch_covered` takes the latest one before the day, and
`read_covered` reads one back as `covered` returned it.

The windows (P6, per column). A window of `length` days (30 or 90) is the `length` calendar days ending the day
before the page's day, counting only the days on which the pair's column has a record and the pair a listed price;
holes and days not listed are skipped, never filled. It is short when it counts fewer than 20 of 30 or 60 of 90 days
(ENOUGH); `since` is its first counted day and `listed` the counted days' listed prices, in day order. `counted` gives
the counted days' points themselves, for `shopper.measures`.
"""
import json
import tempfile
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import duckdb

from basket import duck
from basket.extract import copy_sql, sql_text, write_csv
from basket.rules import MissingTable, most_common_size
from basket.units import Size, plain
from shopper.columns import COLUMNS, columns_of
from shopper.items import items_path

READ_DAYS = 90                  # the days read before the page's day: P6's 90-day window
ENOUGH = {30: 20, 90: 60}       # a window of fewer days of records than these is short (P6)
# Store copies of promotions dropped in a day for a RewardType 6 link, over which the site run alerts (q92). Rami Levy
# alone: there 6 is new since 24 December 2026, when one store wrote one real deal's priced side under it, so a rising
# count may be a deal leaving the pages. At Osher Ad 6 is checkout bags, in 21 of 24 stores since 24 November, so
# a high count there is no news; Shufersal's marks real gifts, none at the stores counted so far.
GIFTS_LIMIT = {"ramilevy": 5}
BATCH = 10_000                  # rows fetched from DuckDB at a time
REGISTRY = (("code", "VARCHAR"), ("column", "VARCHAR"), ("name", "VARCHAR"), ("size_amount", "VARCHAR"),
            ("size_kind", "VARCHAR"), ("last_listed", "DATE"), ("last_wide", "DATE"), ("first_covered", "DATE"))
REGISTRY_NULLABLE = ("size_amount", "size_kind", "last_wide")
_REGISTRY_NAMES = ", ".join(f'"{name}"' for name, _ in REGISTRY)
# The prices come as their text, each text made a Decimal once (`_Decimals`): DuckDB's own Decimals take about five
# times as long to make, and a pass reads three a row, 36 million at full scale (the plan's Task 25a).
# The last column is the row's day price (S1), worked out here from the row's own promotions. The rule is the one the
# Python stated before. That rule is kept as it stood in tests/shopper_random.py, as `day_price_before`, and
# docs/past-day-prices.md, section 1, checks each clause against it. Clause by clause:
# - the listed price to two places: DuckDB rounds a DECIMAL a half away from zero, which for any price above ₪0 is
#   `basket.record.money`'s half up, as the Python took it;
# - the deals: the promotions that count on the row's own day by S3's filter (wide, valid, with a kind, started on or
#   before the day and not ended before it), each at its two-place price, which `shopper.deals.to_agora` wrote when the
#   table was made; the Python rounded the exact price with the same function;
# - with a deal, the lower of the listed price and the lowest deal, as the Python's lower of the two;
# - with none, a day on promotion has no price: a sale day of unknown price;
# - otherwise the listed price; an unread day's on_promotion is NULL and falls to the listed price, as None did;
# - a deal with no two-place price (₪10,000,000,000 or more, which the table cannot hold) still counts among the deals,
#   and the lower of the two passes over it: it can count only against a listed price of over ₪5,000,000,000, and is
#   then never the lower, as in the Python.
# The day price comes as its text, as the other prices do, so it keeps its two places. The two-place price, which
# `shopper.items` writes and `shopper.deals` calls for the eye, is read here by S1: a change to how `shopper.items`
# writes it would move verdicts.
# A row's promotions are sent only from the day its caller gives (the named parameter `promotions_from`;
# docs/past-day-prices.md, section 2), NULL before it, read as None: not carried, never "none". From that day on, a row
# whose promotions were not read sends an empty list, read as (), as before. The day price is worked out from the
# row's own promotions whatever is sent.
_POINTS = """
    WITH priced AS (
        SELECT *, round(listed, 2) AS shown,
               [p.price FOR p IN promotions
                IF p.wide AND p.valid AND p.kind IS NOT NULL AND p."start" <= day AND day <= p."end"] AS deals
        FROM items)
    SELECT code, "column", day, CAST(listed AS VARCHAR), CAST(low AS VARCHAR), CAST(high AS VARCHAR), listing, wide,
           on_promotion, next_start, CASE WHEN day >= $promotions_from THEN coalesce(promotions, []) END,
           CAST(CASE WHEN len(deals) > 0 THEN least(shown, list_min(deals))
                     WHEN on_promotion THEN NULL
                     ELSE shown END AS VARCHAR)
    FROM priced ORDER BY code, "column", day
"""
# Per (product, column) read: its latest day listed with that day's name and size, and its first and last wide days
# with a record at the column.
_LISTINGS = """
    WITH marked AS (
        SELECT i.*, r.day IS NOT NULL AS record
        FROM items i LEFT JOIN record_days r ON r.col = i."column" AND r.day = i.day),
    latest AS (
        SELECT code, "column", max(day) AS last_listed,
               min(day) FILTER (WHERE wide AND record) AS first_wide,
               max(day) FILTER (WHERE wide AND record) AS last_wide
        FROM marked GROUP BY code, "column")
    SELECT l.code, l."column", i.name, i.size_amount, i.size_kind, l.last_listed, l.first_wide, l.last_wide
    FROM latest l JOIN items i ON i.code = l.code AND i."column" = l."column" AND i.day = l.last_listed
    ORDER BY l.code, l."column"
"""


@dataclass(frozen=True)
class Point:
    """A pair's row of one day: the column's listed price (P2), its stores' range, how many list it, wide (B6), on
    promotion (None when the chain's promotions were not read), the next start, the promotions on it (Task 6's
    structs: a tuple when carried, () when there are none or they were not read that day; None when the stream did not
    carry them, so that code reading a past day's promotions in the pass fails at once and never reads "none") and its
    day price (S1, the module's docstring), required: a point made without one is an error, never a sale day of
    unknown price."""
    day: date
    listed: Decimal | None
    low: Decimal | None
    high: Decimal | None
    listing: int
    wide: bool
    on_promotion: bool | None
    next_start: date | None
    promotions: tuple[dict, ...] | None  # None when the stream did not carry them (`History.pairs`)
    day_price: Decimal | None            # S1, worked out by the query; None on a sale day of unknown price


@dataclass(frozen=True)
class ColumnDay:
    """A column's day, from its chain's items report; `present` False when the chain's table of the day is missing."""
    column: str
    slug: str
    day: date
    present: bool
    hole: bool
    promo_hole: bool
    promotions_error: str | None
    included: int
    with_file: int
    counted: int
    promo_files: int
    weighed: int | None = None   # the report's count (W6); None for a report written before it, or no table

    @property
    def record(self) -> bool:
        """The column has a record that day: its chain's table was there and the column is no hole."""
        return self.present and not self.hole


@dataclass(frozen=True)
class Pair:
    """A (column, product), with a point for each day read on which the column lists it."""
    column: str
    code: str
    points: dict[date, Point]


@dataclass(frozen=True)
class Covered:
    """A covered product: its title, each column's name for it, its size, its first covered day and each column's
    last wide day with a record."""
    code: str
    title: str
    names: dict[str, str]
    size: tuple[Decimal, str] | None
    first_covered: date
    last_wide: dict[str, date]


@dataclass(frozen=True)
class Window:
    """P6's window: the days counted, the first of them, their listed prices in day order, and whether it is short."""
    days: int
    since: date | None
    listed: tuple[Decimal, ...]
    short: bool


@dataclass(frozen=True)
class _Listing:
    """A (product, column)'s registry entry: the name and size of its latest day listed, that day, its last wide
    day with a record, and (from the read only) its first."""
    name: str
    size: Size | None
    last_listed: date
    last_wide: date | None
    first_wide: date | None = None


class _Decimals(dict):
    """A price's text to its Decimal, each text made once and the same object given after (None for None)."""

    def __missing__(self, text: str | None) -> Decimal | None:
        found = self[text] = None if text is None else Decimal(text)
        return found


class History:
    """The days read for `day`: every column-day, by (column, day); the items tables read, each with its day; and each
    chain's count of gifts, by (chain, day), on the days with one (the module's docstring), none unless given."""

    def __init__(self, day: date, column_days: dict[tuple[str, date], ColumnDay], tables: Mapping[Path, date],
                 gifts: Mapping[tuple[str, date], int] | None = None):
        self.day = day
        self.column_days = column_days
        self.tables = dict(tables)
        self.gifts = dict(gifts or {})

    def pairs(self, every_day: bool = False) -> Iterator[Pair]:
        """Every pair read, by code, then column, streamed from DuckDB. Each point's promotions are carried on the
        history's day (today's alone), or on every day with `every_day`, and are None on a day not carried."""
        if not self.tables:
            return
        since = date.min if every_day else self.day
        decimals = _Decimals()
        with self._connect() as con:
            result = con.execute(_POINTS, {"promotions_from": since})
            key, points = None, {}
            while batch := result.fetchmany(BATCH):
                for (code, column, day, listed, low, high, listing, wide, on_promotion, next_start, promotions,
                     day_price) in batch:
                    if (code, column) != key:
                        if key is not None:
                            yield Pair(column=key[1], code=key[0], points=points)
                        key, points = (code, column), {}
                    # by position, in Point's order: a frozen dataclass takes keywords about twice as long
                    points[day] = Point(day, decimals[listed], decimals[low], decimals[high], listing, wide,
                                        on_promotion, next_start, None if promotions is None else tuple(promotions),
                                        decimals[day_price])
            if key is not None:
                yield Pair(column=key[1], code=key[0], points=points)

    def record_days(self, column: str) -> int:
        """The column's days with a record, of the days read up to the day."""
        return sum(1 for (key, day), found in self.column_days.items()
                   if key == column and day <= self.day and found.record)

    def weighed_today(self) -> frozenset[tuple[str, str]]:
        """The (column, code) pairs whose row says weighed in the items tables of the history's own day (q81 W5):
        today's prices only, so no earlier day's table counts; a table written before the flag has no column, and
        adds none."""
        today = [str(path) for path, seen in self.tables.items() if seen == self.day]
        if not today:
            return frozenset()
        paths = "[" + ", ".join(sql_text(path) for path in today) + "]"
        with duck.connect() as con:
            found = con.execute(f"""
                SELECT "column", code FROM (
                    SELECT * FROM read_parquet({paths}, hive_partitioning = false, union_by_name = true)
                    UNION ALL BY NAME SELECT NULL::BOOLEAN AS weighed WHERE false)
                WHERE weighed""").fetchall()
        return frozenset(found)

    def _connect(self) -> duckdb.DuckDBPyConnection:
        """A connection with the view `items`: every row of the tables read, with its table's day."""
        con = duck.connect()
        con.execute("CREATE TEMP TABLE item_tables (path VARCHAR, day DATE)")
        con.executemany("INSERT INTO item_tables VALUES (?, ?)", [(str(path), day) for path, day in self.tables.items()])
        paths = "[" + ", ".join(sql_text(path) for path in self.tables) + "]"
        con.execute(f"""
            CREATE VIEW items AS
            SELECT t.day, i."column", i.code, i.name, i.size_amount, i.size_kind, i.listed, i.low, i.high, i.listing,
                   i.wide, i.on_promotion, i.next_start, i.promotions
            FROM read_parquet({paths}, filename = true, hive_partitioning = false) i
            JOIN item_tables t ON t.path = i.filename
        """)
        return con


def covered_path(tables_dir: Path, day: date) -> Path:
    """tables/covered/date=<day>/covered.parquet under `tables_dir`."""
    return tables_dir / "covered" / f"date={day.isoformat()}" / "covered.parquet"


def _present(path: Path) -> bool:
    return path.is_file() and path.with_name("report.json").is_file()


def _column_day(column: str, slug: str, day: date, report: Mapping) -> ColumnDay:
    found = report["columns"][column]
    return ColumnDay(column=column, slug=slug, day=day, present=True, hole=found["hole"],
                     promo_hole=found["promo_hole"], promotions_error=report["promotions_error"],
                     included=found["included"], with_file=found["with_file"], counted=found["counted"],
                     promo_files=found["promo_files"], weighed=found.get("weighed"))


def _missing(column: str, slug: str, day: date) -> ColumnDay:
    """A column-day whose chain's table is missing: a hole, and a promotion hole."""
    return ColumnDay(column=column, slug=slug, day=day, present=False, hole=True, promo_hole=True,
                     promotions_error=None, included=0, with_file=0, counted=0, promo_files=0)


def load(tables_dir: Path, day: date, slugs: Sequence[str]) -> History:
    """The history for `day`: each chain's items tables of day - 90 to day under `tables_dir`, every column of each.
    MissingTable when a chain's table of the day itself is missing."""
    column_days: dict[tuple[str, date], ColumnDay] = {}
    tables: dict[Path, date] = {}
    gifts: dict[tuple[str, date], int] = {}
    for slug in slugs:
        for back in range(READ_DAYS + 1):
            read_day = day - timedelta(days=back)
            path = items_path(tables_dir, slug, read_day)
            if not _present(path):
                if read_day == day:
                    raise MissingTable(f"no items table for chain {slug!r} on {day.isoformat()}: {path}")
                for column in columns_of(slug):
                    column_days[(column.key, read_day)] = _missing(column.key, slug, read_day)
                continue
            report = json.loads(path.with_name("report.json").read_text())
            tables[path] = read_day
            dropped = (report.get("promotions") or {}).get("gifts")   # q92; None: not read, or a report without it
            if dropped is not None:
                gifts[(slug, read_day)] = dropped
            for column in columns_of(slug):
                column_days[(column.key, read_day)] = _column_day(column.key, slug, read_day, report)
    return History(day, dict(sorted(column_days.items())), dict(sorted(tables.items(), key=lambda item: item[1])),
                   gifts)


def stopped_marking(column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> dict[str, tuple[int, int, date]]:
    """The columns that stopped marking their weighed products, all of them (q81 W6) or more than half (q83), in
    COLUMNS order: a column with a record on `day` and a count under half that of the latest earlier day of the read
    with a record and a count, so none after 1 or more, and never none after none; by column, the count on `day`, the
    earlier one and its day. Exactly half is not under it. A hole, a missing table or a report written before the count
    is passed over. The next morning at the low level is compared with this one, so a fall is given on its first day
    alone, and a slow drift that never halves from one day to the next is never given before it reaches none."""
    stopped: dict[str, tuple[int, int, date]] = {}
    for column in COLUMNS:
        today = column_days.get((column.key, day))
        if today is None or not today.record or today.weighed is None:
            continue
        for back in range(1, READ_DAYS + 1):
            seen = day - timedelta(days=back)
            found = column_days.get((column.key, seen))
            if found is None or not found.record or found.weighed is None:
                continue
            if 2 * today.weighed < found.weighed:
                stopped[column.key] = (today.weighed, found.weighed, seen)
            break
    return stopped


def gifts_passed(gifts: Mapping[tuple[str, date], int], day: date) -> dict[str, tuple[int, tuple[int, date] | None]]:
    """The chains of GIFTS_LIMIT whose count of gifts (`History.gifts`) passed the limit on `day` (q92): over it today,
    and at or under it on the latest earlier day with a count, or no earlier day with one; by chain, today's count, and
    that earlier count with its day (None for none). A day with no count is passed over; today's gives nothing."""
    passed: dict[str, tuple[int, tuple[int, date] | None]] = {}
    for slug, limit in GIFTS_LIMIT.items():
        today = gifts.get((slug, day))
        if today is None or today <= limit:
            continue
        seen = max((found for chain, found in gifts if chain == slug and found < day), default=None)
        before = None if seen is None else (gifts[(slug, seen)], seen)
        if before is None or before[0] <= limit:
            passed[slug] = (today, before)
    return passed


def _size(amount: str | None, kind: str | None) -> Size | None:
    return None if amount is None else Size(Decimal(amount), kind)


def _read_listings(history: History) -> dict[str, dict[str, _Listing]]:
    """Per product read, by code, then column: its listing (the module's docstring)."""
    found: dict[str, dict[str, _Listing]] = {}
    if not history.tables:
        return found
    with history._connect() as con:
        con.execute("CREATE TEMP TABLE record_days (col VARCHAR, day DATE)")
        records = [(column, day) for (column, day), column_day in history.column_days.items() if column_day.record]
        if records:
            con.executemany("INSERT INTO record_days VALUES (?, ?)", records)
        for code, column, name, amount, kind, last_listed, first_wide, last_wide in con.execute(_LISTINGS).fetchall():
            found.setdefault(code, {})[column] = _Listing(name, _size(amount, kind), last_listed, last_wide, first_wide)
    return found


def _read_registry(path: Path) -> tuple[dict[str, dict[str, _Listing]], dict[str, date]]:
    """A registry as written: per product its listings by column, and its first covered day."""
    listings: dict[str, dict[str, _Listing]] = {}
    first: dict[str, date] = {}
    with duck.connect() as con:
        rows = con.execute(f"SELECT {_REGISTRY_NAMES} FROM read_parquet({sql_text(path)}, hive_partitioning = false)"
                           ).fetchall()
    for code, column, name, amount, kind, last_listed, last_wide, first_covered in rows:
        listings.setdefault(code, {})[column] = _Listing(name, _size(amount, kind), last_listed, last_wide)
        first[code] = first_covered
    return listings, first


def _later(before: _Listing | None, now: _Listing) -> _Listing:
    """A column's entry from the registry and from the read: the name and size of the later listing (the read's on
    the same day), the later last wide day."""
    if before is None:
        return now
    latest = now if now.last_listed >= before.last_listed else before
    wide = [day for day in (before.last_wide, now.last_wide) if day is not None]
    return _Listing(latest.name, latest.size, latest.last_listed, max(wide, default=None))


def _write_registry(entries: Mapping[str, Mapping[str, _Listing]], first: Mapping[str, date], out: Path) -> None:
    rows = ((code, column, listing.name, None if listing.size is None else plain(listing.size.amount),
             None if listing.size is None else listing.size.kind, listing.last_listed.isoformat(),
             None if listing.last_wide is None else listing.last_wide.isoformat(), first[code].isoformat())
            for code, columns in entries.items() for column, listing in columns.items())
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp, duck.connect() as con:
        csv_path = Path(temp) / "rows.csv"
        write_csv(rows, csv_path, REGISTRY)
        con.execute(copy_sql(csv_path, out, REGISTRY, REGISTRY_NULLABLE))


def covered(history: History, previous: Path | None, out: Path) -> dict[str, Covered]:
    """The covered registry of the history's day (the module's docstring), from the days read and the registry at
    `previous` (the latest before the day, or None for none); written to `out`, and returned by code."""
    carried: dict[str, dict[str, _Listing]] = {}
    first: dict[str, date] = {}
    if previous is not None:
        carried, first = _read_registry(previous)
    read = _read_listings(history)
    for code, columns in read.items():
        days = [listing.first_wide for listing in columns.values()]
        if any(day is not None for day in days):   # wide at some column, on a day with a record there
            first[code] = min(day for day in (first.get(code), *days) if day is not None)
    entries: dict[str, dict[str, _Listing]] = {}
    for code in sorted(first):
        columns = dict(carried.get(code, {}))
        for column, listing in read.get(code, {}).items():
            columns[column] = _later(columns.get(column), listing)
        entries[code] = dict(sorted(columns.items()))
    _write_registry(entries, first, out)
    return _covered(entries, first)


def read_covered(path: Path) -> dict[str, Covered]:
    """A registry file as written (`covered_path`), by code: what `covered` returned when it wrote the file, built by
    the same helper, so the two cannot drift. The offline names package reads the day's registry this way (q50)."""
    return _covered(*_read_registry(path))


def _covered(entries: Mapping[str, Mapping[str, _Listing]], first: Mapping[str, date]) -> dict[str, Covered]:
    """Each product of the registry's entries, by column, and first covered days: its title, the longest name, its size,
    the one most of its columns state (the module's docstring), and each column's last wide day."""
    found = {}
    for code, columns in entries.items():
        names = {column: listing.name for column, listing in columns.items()}
        size = most_common_size(Counter(listing.size for listing in columns.values() if listing.size is not None))
        found[code] = Covered(
            code=code, title=min(names.values(), key=lambda name: (-len(name), name)), names=names,
            size=None if size is None else (size.amount, size.kind), first_covered=first[code],
            last_wide={column: listing.last_wide for column, listing in columns.items()
                       if listing.last_wide is not None})
    return found


@lru_cache(maxsize=64)
def _days_before(day: date, length: int) -> tuple[date, ...]:
    """The `length` days ending the day before `day`, earliest first: made once a day and length, since a build walks
    the same window for every pair, ten times a product page (the plan's Task 25a)."""
    return tuple(day - timedelta(days=back) for back in range(length, 0, -1))


def counted(pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date, length: int) -> list[Point]:
    """The points P6's window of `length` days (30 or 90) counts, ending the day before `day`, in day order: the days on
    which the pair's column has a record and the pair a listed price. The one place that rule lives: `window` and
    `shopper.measures` read it."""
    column, held, points = pair.column, pair.points, []
    for seen in _days_before(day, length):
        found, point = column_days.get((column, seen)), held.get(seen)
        if found is not None and found.record and point is not None and point.listed is not None:
            points.append(point)
    return points


def window(pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date, length: int) -> Window:
    """P6's window of `length` days (30 or 90) ending the day before `day`, at the pair's column."""
    points = counted(pair, column_days, day, length)
    return Window(days=len(points), since=points[0].day if points else None,
                  listed=tuple(point.listed for point in points), short=len(points) < ENOUGH[length])
