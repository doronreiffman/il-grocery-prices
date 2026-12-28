"""History and coverage: 90 days of items tables read per column, the covered registry carried day to day, and the
30- and 90-day windows (docs/shopper-site.md P1, P6 and Call 10, with its "Changed after the survey", S1; the plan's
Task 8 and the second pre-flight's S1 and S4).

The items tables here are written with Task 6's own columns and report (`shopper.items.COLUMNS`, `ColumnReport`,
`ItemsReport`) through `basket.extract`'s writer; one test reads a table `shopper.items.write_items` wrote itself."""
import json
import os
import random
from dataclasses import asdict, replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from basket.extract import copy_sql, sql_text, write_csv
from basket.record import money
from basket.rules import MissingTable
from shopper.columns import columns_of
from shopper.history import (BATCH, GIFTS_LIMIT, READ_DAYS, ColumnDay, Covered, History, Pair, Point, Window, counted,
                             covered, covered_path, gifts_passed, load, read_covered, stopped_marking, window)
from shopper.items import COLUMNS as ITEM_COLUMNS, NULLABLE, ColumnReport, ItemsReport, items_path
import shopper_random

DAY = date(2026, 11, 20)
SHUF, RAMI = "shufersal", "ramilevy"
SHELI, DEAL, EXPRESS, UNIVERSE = "shufersal-sheli", "shufersal-deal", "shufersal-express", "shufersal-universe"
SHUF_COLUMNS = (DEAL, EXPRESS, SHELI, UNIVERSE)   # name order, as shopper.columns gives them
A, B, C = "2000000000046", "2000000000053", "2000000000060"   # synthetic GS1 codes
NAME = "מוצר"   # the fixtures' placeholder name
PROMOTION = {"promotion_id": "7", "description": "מבצע", "start": "2026-11-15", "end": "2026-11-30", "kind": "3",
             "buy": "1.000", "price": "7.90", "price_exact": "79/10", "per": None, "low": None, "high": None,
             "valid": True, "why": None, "restrictions": [], "programmes": [], "min_spend": None, "stores": 4,
             "wide": True}


def back(days: int) -> date:
    return DAY - timedelta(days=days)


def _row(column, code, listed="10.00", wide=True, name=NAME, size=None, on_promotion=False, next_start=None,
         promotions=(), listing=4, low=None, high=None, weighed=False):
    """One row of an items table, in Task 6's columns and q81's last, `weighed`; `on_promotion` and `promotions` None
    as Task 6 writes them when the chain's promotions were not read."""
    amount, kind = (None, None) if size is None else size
    return (column, code, name, amount, kind, listed, low or listed, high or listed, listing, wide, on_promotion,
            None if next_start is None else next_start.isoformat(),
            None if promotions is None else json.dumps(list(promotions), ensure_ascii=False), weighed)


def _table(tables: Path, slug: str, day: date, rows=(), holes=(), promo_holes=(), error=None, columns=ITEM_COLUMNS,
           promotions=None):
    """The chain's items table of the day and its report: every column of the chain, 4 included stores each, a hole
    (1 of 4 with a file) for the columns in `holes`, a promotion hole for those in `promo_holes` (every column when
    the chain's promotions were not read, `error`). `columns` is the table's layout: a shorter one writes only the
    first values of each row, as a table written before a column was added; one without `weighed` writes a report
    without its count, as a run before the flag did (q81 W6). `promotions` is the report's block of the promotions'
    counts, None as when they were not read."""
    out = items_path(tables, slug, day)
    out.parent.mkdir(parents=True, exist_ok=True)
    csv_path = out.with_name("rows.csv")
    write_csv([row[:len(columns)] for row in rows], csv_path, columns)
    with duckdb.connect() as con:
        con.execute(copy_sql(csv_path, out, columns, NULLABLE))
    csv_path.unlink()
    reports = {}
    for column in columns_of(slug):
        key = column.key
        with_file = 1 if key in holes else 4
        promo_hole = error is not None or key in promo_holes
        mine = [row for row in rows if row[0] == key]
        reports[key] = ColumnReport(column=key, included=4, with_file=with_file, hole=key in holes, counted=with_file,
                                    promo_files=0 if promo_hole else with_file, promo_hole=promo_hole,
                                    items=len(mine), wide=sum(bool(row[9]) for row in mine), on_promotion=0,
                                    valid_deals=0, under_floor=False, weighed=sum(bool(row[13]) for row in mine))
    report = asdict(ItemsReport(slug=slug, day=day.isoformat(), columns=reports, outside=[], promotions_error=error,
                                texts=0, promotions=promotions))
    if "weighed" not in (name for name, _ in columns):
        for found in report["columns"].values():
            del found["weighed"]
    out.with_name("report.json").write_text(json.dumps(report))


def _registry(path: Path) -> list[dict]:
    with duckdb.connect() as con:
        cursor = con.execute(f"SELECT * FROM read_parquet('{path}', hive_partitioning = false) ORDER BY code, \"column\"")
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


# The days read (P6: the 90-day window ends the day before, so the day and the 90 before it)

def test_the_days_own_items_table_is_required(tmp_path):
    _table(tmp_path, RAMI, back(1), [_row(RAMI, A)])
    with pytest.raises(MissingTable, match=r"ramilevy.*2026-11-20"):
        load(tmp_path, DAY, [RAMI])
    report = items_path(tmp_path, RAMI, DAY).with_name("report.json")
    report.parent.mkdir(parents=True)
    report.write_text("{}")
    with pytest.raises(MissingTable):   # a report without its table is no table
        load(tmp_path, DAY, [RAMI])
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A)])
    report.unlink()
    with pytest.raises(MissingTable):   # nor a table without its report
        load(tmp_path, DAY, [RAMI])
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A)])
    assert load(tmp_path, DAY, [RAMI]).column_days[(RAMI, DAY)].record


def test_a_missing_earlier_table_is_a_hole_in_each_of_the_chains_columns(tmp_path):
    for day in (DAY, back(2)):
        _table(tmp_path, SHUF, day, [_row(DEAL, A)])
        _table(tmp_path, RAMI, day, [_row(RAMI, A)])
    _table(tmp_path, RAMI, back(3), [_row(RAMI, A)])   # no Shufersal items table: its extraction did not run or stopped
    history = load(tmp_path, DAY, [SHUF, RAMI])
    for key in SHUF_COLUMNS:
        found = history.column_days[(key, back(3))]
        assert found == ColumnDay(column=key, slug=SHUF, day=back(3), present=False, hole=True, promo_hole=True,
                                  promotions_error=None, included=0, with_file=0, counted=0, promo_files=0)
        assert not found.record
        assert history.column_days[(key, back(2))].record
    assert history.column_days[(RAMI, back(3))].record


def test_a_hole_day_has_no_record(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(2), [_row(DEAL, A)], holes=(DEAL,))
    found = load(tmp_path, DAY, [SHUF]).column_days[(DEAL, back(2))]
    assert (found.present, found.hole, found.with_file, found.included) == (True, True, 1, 4)
    assert not found.record


def test_a_column_hole_is_that_columns_alone(tmp_path):
    """Express a hole on a day its chain's other columns have records (5 November's morning)."""
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(1), [_row(key, A) for key in SHUF_COLUMNS], holes=(EXPRESS,))
    history = load(tmp_path, DAY, [SHUF])
    assert {key: history.column_days[(key, back(1))].record for key in SHUF_COLUMNS} == {
        DEAL: True, EXPRESS: False, SHELI: True, UNIVERSE: True}


def test_a_column_day_carries_its_report(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)], promo_holes=(SHELI,))
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A)], error="ramilevy: RewardType '99' in PromoFull-1")
    history = load(tmp_path, DAY, [SHUF, RAMI])
    deal, sheli, rami = (history.column_days[(key, DAY)] for key in (DEAL, SHELI, RAMI))
    assert (deal.present, deal.promo_hole, deal.counted, deal.promo_files, deal.promotions_error) == (
        True, False, 4, 4, None)
    assert (sheli.promo_hole, sheli.promo_files, sheli.record) == (True, 0, True)   # a promotion hole has prices
    assert (rami.promo_hole, rami.promotions_error) == (True, "ramilevy: RewardType '99' in PromoFull-1")


def test_later_days_are_not_read(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(4), [_row(DEAL, A, "9.00"), _row(SHELI, B)])
    before = load(tmp_path, DAY, [SHUF])
    _table(tmp_path, SHUF, DAY + timedelta(days=1), [_row(DEAL, A, "5.00"), _row(SHELI, C)], holes=(DEAL,))
    after = load(tmp_path, DAY, [SHUF])
    assert after.column_days == before.column_days
    assert list(after.pairs()) == list(before.pairs())
    assert max(day for _, day in after.column_days) == DAY


def test_ninety_one_days_are_read_and_no_more(tmp_path):
    for days in range(-1, READ_DAYS + 2):   # day + 1 back to day - 91
        _table(tmp_path, RAMI, back(days), [_row(RAMI, A, f"{10 + days}.00")])
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    history = load(tmp_path, DAY, [SHUF, RAMI])
    assert READ_DAYS == 90
    read = [back(days) for days in range(READ_DAYS, -1, -1)]   # day - 90 .. day
    assert sorted({day for _, day in history.column_days}) == read
    assert len(history.column_days) == 91 * 5   # every column of each chain, every day read
    (rami,) = [pair for pair in history.pairs() if pair.column == RAMI]
    assert list(rami.points) == read
    assert rami.points[back(90)].listed == Decimal("100.00")
    assert history.record_days(RAMI) == 91 and history.record_days(DEAL) == 1


def test_the_items_table_task_6_writes_is_read(tmp_path):
    from test_items import DAY as ITEMS_DAY, A as ITEM, SHELI as ITEM_SHELI, _at, _run
    report, rows = _run(tmp_path, _at(("1", "2"), (ITEM, "11.90")))
    history = load(tmp_path / "tables", ITEMS_DAY, [SHUF])
    found = history.column_days[(ITEM_SHELI, ITEMS_DAY)]
    sheli = report.columns[ITEM_SHELI]
    assert (found.included, found.with_file, found.hole, found.counted, found.promo_hole, found.record) == (
        sheli.included, sheli.with_file, sheli.hole, sheli.counted, sheli.promo_hole, True)
    (pair,) = history.pairs()
    row = rows[(ITEM_SHELI, ITEM)]
    assert (pair.column, pair.code) == (ITEM_SHELI, ITEM)
    assert pair.points[ITEMS_DAY] == Point(day=ITEMS_DAY, listed=row["listed"], low=row["low"], high=row["high"],
                                           listing=2, wide=True, on_promotion=None, next_start=None, promotions=(),
                                           day_price=Decimal(money(row["listed"])))


# The pairs

def test_pairs_come_by_code_then_column_with_a_point_for_each_day_listed(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(SHELI, B), _row(DEAL, B, "4.50", wide=False, listing=1, low="4.00",
                                                       high="5.00"),
                                 _row(DEAL, A, on_promotion=True, next_start=DAY + timedelta(days=3),
                                      promotions=[PROMOTION])])
    _table(tmp_path, SHUF, back(2), [_row(DEAL, A, "11.90")], holes=(DEAL,))
    _table(tmp_path, RAMI, DAY, [_row(RAMI, code, on_promotion=None, promotions=None) for code in (A, B)],
           error="ramilevy: x")
    history = load(tmp_path, DAY, [SHUF, RAMI])
    pairs = list(history.pairs())
    assert [(pair.code, pair.column) for pair in pairs] == [(A, RAMI), (A, DEAL), (B, RAMI), (B, DEAL), (B, SHELI)]
    deal_a = pairs[1]
    assert list(deal_a.points) == [back(2), DAY]   # a hole day's row is kept: the window and covered skip it
    assert deal_a.points[back(2)].listed == Decimal("11.90")
    today = deal_a.points[DAY]
    assert (today.on_promotion, today.next_start) == (True, DAY + timedelta(days=3))
    (promotion,) = today.promotions
    assert (promotion["promotion_id"], promotion["price"], promotion["start"], promotion["valid"]) == (
        "7", Decimal("7.90"), date(2026, 11, 15), True)
    assert pairs[3].points[DAY] == Point(day=DAY, listed=Decimal("4.50"), low=Decimal("4.00"), high=Decimal("5.00"),
                                         listing=1, wide=False, on_promotion=False, next_start=None, promotions=(),
                                         day_price=Decimal("4.50"))
    unread = pairs[0].points[DAY]
    assert (unread.on_promotion, unread.promotions) == (None, ())


def test_record_days_count_the_columns_days_with_a_record(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(1), [_row(DEAL, A)], holes=(DEAL,))
    _table(tmp_path, SHUF, back(5), [_row(SHELI, A)], promo_holes=(DEAL,))
    history = load(tmp_path, DAY, [SHUF])
    assert {key: history.record_days(key) for key in SHUF_COLUMNS} == {DEAL: 2, EXPRESS: 3, SHELI: 3, UNIVERSE: 3}


# The day price (S1), worked out by the stream's query (docs/past-day-prices.md, section 1)

def _deal(price: tuple[str | None, str], **changed) -> dict:
    """A copy of PROMOTION at `price`, its two-place price and its exact price changed together (the query reads the
    one, the rule as it stood the other), and changed as said."""
    shown, exact = price
    return {**PROMOTION, "price": shown, "price_exact": exact, **changed}


AT_420, AT_450, AT_550 = ("4.20", "21/5"), ("4.50", "9/2"), ("5.50", "11/2")   # (two-place, exact)
AT_300, AT_410 = ("3.00", "3"), ("4.10", "41/10")
HUGE = (None, "10000000000")   # a deal of ₪10,000,000,000, which DECIMAL(12,2) cannot hold: no two-place price
# Each clause's row: its name, its day, the row's fields (listed 5.00 unless said), and the day price it must have.
# PROMOTION runs from back(5) to DAY + 10, so a copy counts on DAY unless changed.
DAY_PRICE_ROWS = (
    ("listed 4.995, no promotion", DAY, dict(listed="4.995", low="4.99", high="5.00"), "5.00"),
    ("listed 4.994", DAY, dict(listed="4.994", low="4.99", high="5.00"), "4.99"),
    ("two counting, 4.50 and 4.20", DAY,
     dict(on_promotion=True, promotions=[_deal(AT_450), _deal(AT_420, promotion_id="8")]), "4.20"),
    ("one counting at 5.50", DAY, dict(on_promotion=True, promotions=[_deal(AT_550)]), "5.00"),
    ("one at 3.00 not wide, off promotion", DAY, dict(promotions=[_deal(AT_300, wide=False)]), "5.00"),
    ("one at 3.00 not valid, beside one counting at 4.50", DAY,
     dict(on_promotion=True, promotions=[_deal(AT_300, valid=False, why="not below twice the listed price"),
                                         _deal(AT_450, promotion_id="8")]), "4.50"),
    ("one at 3.00 with no kind, off promotion", DAY, dict(promotions=[_deal(AT_300, kind=None)]), "5.00"),
    ("one at 4.20 starting on the row's day", DAY,
     dict(on_promotion=True, promotions=[_deal(AT_420, start=DAY.isoformat())]), "4.20"),
    ("one at 4.20 starting the day after", DAY,
     dict(promotions=[_deal(AT_420, start=(DAY + timedelta(days=1)).isoformat())]), "5.00"),
    ("one at 4.20 ending on the row's day", DAY,
     dict(on_promotion=True, promotions=[_deal(AT_420, end=DAY.isoformat())]), "4.20"),
    ("one at 4.20 that ended the day before", DAY, dict(promotions=[_deal(AT_420, end=back(1).isoformat())]), "5.00"),
    ("a past day: one at 4.20 that ran on the row's day and ended before the build's", back(5),
     dict(on_promotion=True, promotions=[_deal(AT_420, start=back(6).isoformat(), end=back(3).isoformat())]), "4.20"),
    ("on promotion, nothing counting (one not valid)", DAY,
     dict(on_promotion=True, promotions=[_deal(("7.90", "79/10"), valid=False, why="no price in the fields")]), None),
    ("on promotion, one counting at 4.20", DAY, dict(on_promotion=True, promotions=[_deal(AT_420)]), "4.20"),
    ("promotions not read", DAY, dict(on_promotion=None, promotions=None), "5.00"),
    ("on promotion, one counting with no two-place price", DAY, dict(on_promotion=True, promotions=[_deal(HUGE)]),
     "5.00"),
    ("the same beside one counting at 4.10", DAY,
     dict(on_promotion=True, promotions=[_deal(HUGE), _deal(AT_410, promotion_id="8")]), "4.10"),
)


def _text(price: Decimal | None) -> str | None:
    return None if price is None else str(price)


def test_the_day_price_clause_by_clause(tmp_path):
    """S1 as the query states it, a row for each clause that it alone decides (the design's "Tests and planted bugs"):
    the listed price to two places, S3's five tests on the row's own day, the lower of the two, a sale day of unknown
    price, an unread day, and a deal with no two-place price. Compared as text, so that the places count. The day
    prices are the pass's stream's, so the past day's row is priced from its own promotions, which that stream does
    not carry; each is also the rule as it stood (`shopper_random.day_price_before`), on the test's own data, read
    from the stream asked for every day's promotions, which that rule reads."""
    rows = {day: [] for day in (DAY, back(5))}
    for n, (_, day, fields, _) in enumerate(DAY_PRICE_ROWS):
        rows[day].append(_row(RAMI, shopper_random.code(n), **{"listed": "5.00", **fields}))
    for day, found in rows.items():
        _table(tmp_path, RAMI, day, found)
    history = load(tmp_path, DAY, [RAMI])
    points = {pair.code: pair.points for pair in history.pairs()}
    carried = {pair.code: pair.points for pair in history.pairs(every_day=True)}
    read = {name: points[shopper_random.code(n)][day] for n, (name, day, _, _) in enumerate(DAY_PRICE_ROWS)}
    expected = {name: price for name, _, _, price in DAY_PRICE_ROWS}
    assert {name: _text(point.day_price) for name, point in read.items()} == expected
    assert {name: _text(shopper_random.day_price_before(carried[shopper_random.code(n)][day], day))
            for n, (name, day, _, _) in enumerate(DAY_PRICE_ROWS)} == expected


def test_a_point_made_without_a_day_price_is_an_error():
    """The design's section 2: the day price is a required field, so a point made without one is an error, never a
    sale day of unknown price."""
    with pytest.raises(TypeError, match="day_price"):
        Point(day=DAY, listed=Decimal("5.00"), low=Decimal("5.00"), high=Decimal("5.00"), listing=4, wide=True,
              on_promotion=False, next_start=None, promotions=())


def _compare_day_prices(history: History) -> tuple[int, int, int, int, int]:
    """Every point's day price from the stream, asked for every day's promotions (which the rule as it stood reads),
    against that rule (`shopper_random.day_price_before` on the point's own day), compared by `repr` so that the places
    count, the first three that differ named. Its counts: the points, those with a promotion that counts, the sale
    days of unknown price, the days whose promotions were not read, and the listed prices whose third decimal is a 5."""
    points = counting = unknown = unread = fives = differ = 0
    named = []
    for pair in history.pairs(every_day=True):
        for point in pair.points.values():
            before = shopper_random.day_price_before(point, point.day)
            if repr(point.day_price) != repr(before):
                differ += 1
                if len(named) < 3:
                    named.append(f"{pair.column} {pair.code} {point.day}: {point.day_price!r}, before {before!r}")
            points += 1
            counting += any(shopper_random.counts_before(found, point.day) for found in point.promotions)
            unknown += before is None
            unread += point.on_promotion is None
            fives += point.listed * 1000 % 10 == 5
    assert not differ, f"{differ} day prices differ, the first {named}"
    return points, counting, unknown, unread, fives


def test_each_points_day_price_is_the_rule_as_it_stood(tmp_path):
    """The design's "As before": the query's day price is the rule as it stood for every point of two chains' random
    tables of 91 days (missing tables, holes, unread promotions, promotions that run that day or not, wide or not, with
    a kind or none, valid or not), more rows than one fetch."""
    rng = random.Random(59)
    for slug, codes in ((SHUF, 60), (RAMI, 40)):
        shopper_random.write_tables(rng, tmp_path, slug, back(READ_DAYS), DAY,
                                    [shopper_random.code(n) for n in range(codes)])
    points, counting, unknown, unread, _ = _compare_day_prices(load(tmp_path, DAY, [SHUF, RAMI]))
    assert points > BATCH
    assert counting > 0 and unknown > 0 and unread > 0


@pytest.mark.skipif(not os.environ.get("GROCERY_REAL_TABLES"), reason="GROCERY_REAL_TABLES names no tables folder")
def test_every_real_rows_day_price_is_the_rule_as_it_stood():
    """The as-before test on real rows (docs/past-day-prices.md, "The proof that nothing visible changes"): every items
    table with its report under the folder GROCERY_REAL_TABLES names (the Mac's synced `data/tables`), each with the
    day its folder names, read as one history whose day is the latest. The points compared must be every row of those
    tables, counted by DuckDB over the same files, and at least one. An items table without its report is not read;
    each is listed. Run before a merge that touches the rule, and whenever DuckDB's version changes; `-s` shows its
    counts."""
    folder = Path(os.environ["GROCERY_REAL_TABLES"])
    found = sorted(folder.glob("items/chain=*/date=*/items.parquet"))
    tables = {path: date.fromisoformat(path.parent.name.removeprefix("date="))
              for path in found if path.with_name("report.json").is_file()}
    no_report = [path for path in found if path not in tables]
    assert tables, f"no items table with its report under {folder}"
    points, counting, unknown, unread, fives = _compare_day_prices(History(max(tables.values()), {}, tables))
    with duckdb.connect() as con:
        (rows,) = con.execute(f"SELECT count(*) FROM read_parquet([{', '.join(sql_text(path) for path in tables)}], "
                              "hive_partitioning = false)").fetchone()
    print(f"\n{len(tables)} tables, {rows:,} rows, {points:,} points compared: {counting:,} with a promotion that "
          f"counts, {unknown:,} sale days of unknown price, {unread:,} days whose promotions were not read, {fives:,} "
          f"listed prices whose third decimal is a 5")
    print(f"{len(no_report)} items tables without a report.json, not read"
          + "".join(f"\n  {path}" for path in no_report))
    assert points > 0, "no row compared"
    assert points == rows, f"{points:,} points compared, but the tables read hold {rows:,} rows"


# The promotions carried (docs/past-day-prices.md, section 2): the pass's stream carries the history's day's alone

def _carried_tables(tables: Path) -> None:
    """Rami Levy's tables of back(3) and DAY: A on a promotion counting at 7.90 from back(5) to DAY + 3 on both days;
    on DAY, B with its promotions not read and C read with none."""
    promotion = {**PROMOTION, "start": back(5).isoformat(), "end": (DAY + timedelta(days=3)).isoformat()}
    _table(tables, RAMI, back(3), [_row(RAMI, A, on_promotion=True, promotions=[promotion])])
    _table(tables, RAMI, DAY, [_row(RAMI, A, on_promotion=True, promotions=[promotion]),
                               _row(RAMI, B, on_promotion=None, promotions=None), _row(RAMI, C, promotions=[])])


def test_a_past_days_promotions_are_not_carried(tmp_path):
    """The pass's stream carries a point's promotions on the history's day alone: a past point's are None (not
    carried, never read as none), its day price still worked out from the row's own; today's carry theirs, () when
    the day's were not read or there are none."""
    _carried_tables(tmp_path)
    points = {pair.code: pair.points for pair in load(tmp_path, DAY, [RAMI]).pairs()}
    past = points[A][back(3)]
    assert (past.promotions, _text(past.day_price)) == (None, "7.90")
    assert points[A][DAY].promotions is not None
    (struct,) = points[A][DAY].promotions
    assert struct["promotion_id"] == "7"
    assert (points[B][DAY].on_promotion, points[B][DAY].promotions) == (None, ())
    assert (points[C][DAY].on_promotion, points[C][DAY].promotions) == (False, ())


def test_every_days_promotions_on_request(tmp_path):
    """Asked for every day's promotions (as scoring asks), the stream carries a past point's too, and every point's
    day price is the one the pass's stream gives."""
    _carried_tables(tmp_path)
    history = load(tmp_path, DAY, [RAMI])
    carried = {pair.code: pair.points for pair in history.pairs(every_day=True)}
    assert carried[A][back(3)].promotions is not None
    (struct,) = carried[A][back(3)].promotions
    assert struct["promotion_id"] == "7"
    prices = {(pair.code, day): _text(point.day_price) for pair in history.pairs()
              for day, point in pair.points.items()}
    assert {(code, day): _text(point.day_price) for code, found in carried.items()
            for day, point in found.items()} == prices
    assert prices[(A, back(3))] == "7.90"


# The covered registry (P1 under S1, Call 10)

def test_covered_is_wide_in_some_column_once(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, B, wide=False)])
    _table(tmp_path, SHUF, back(5), [_row(DEAL, A), _row(SHELI, A, wide=False), _row(SHELI, B, wide=False)])
    out = covered_path(tmp_path, DAY)
    found = covered(load(tmp_path, DAY, [SHUF]), None, out)
    assert list(found) == [A]   # B is listed, never wide
    assert found[A] == Covered(code=A, title=NAME, names={DEAL: NAME, SHELI: NAME}, size=None,
                               first_covered=back(5), last_wide={DEAL: back(5)})
    assert out.is_file()


def test_a_product_wide_only_on_hole_days_is_not_covered(tmp_path):
    """S1: a hole column-day makes no listed-price claim, so its wide rows cover nothing and set no last wide day."""
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)], holes=(DEAL,))
    _table(tmp_path, SHUF, back(2), [_row(EXPRESS, C), _row(DEAL, A)], holes=(EXPRESS, DEAL))
    _table(tmp_path, SHUF, back(4), [_row(DEAL, A), _row(EXPRESS, C, wide=False)])
    found = covered(load(tmp_path, DAY, [SHUF]), None, covered_path(tmp_path, DAY))
    assert list(found) == [A]
    assert (found[A].first_covered, found[A].last_wide) == (back(4), {DEAL: back(4)})


def test_a_product_stays_covered_after_the_read_window(tmp_path):
    """Call 10: once covered, always in the registry, with its names, size and last wide days, however long ago."""
    old = back(120)
    _table(tmp_path, RAMI, old, [_row(RAMI, A, size=("500", "gml"))])
    first = covered(load(tmp_path, old, [RAMI]), None, covered_path(tmp_path, old))
    _table(tmp_path, RAMI, DAY, [_row(RAMI, B)])
    history = load(tmp_path, DAY, [RAMI])
    assert all(pair.code == B for pair in history.pairs())   # A is beyond the read
    found = covered(history, covered_path(tmp_path, old), covered_path(tmp_path, DAY))
    assert list(found) == [A, B]
    assert found[A] == first[A] == Covered(code=A, title=NAME, names={RAMI: NAME}, size=(Decimal(500), "gml"),
                                           first_covered=old, last_wide={RAMI: old})
    again = covered(history, covered_path(tmp_path, DAY), tmp_path / "again.parquet")
    assert again == found   # read back from the registry as written


def test_the_registry_keeps_each_columns_last_wide_day(tmp_path):
    old = back(150)
    _table(tmp_path, SHUF, old, [_row(EXPRESS, A), _row(DEAL, A)])
    covered(load(tmp_path, old, [SHUF]), None, covered_path(tmp_path, old))
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A, wide=False), _row(SHELI, A, wide=False)])
    _table(tmp_path, SHUF, back(3), [_row(SHELI, A), _row(DEAL, A, wide=False)])
    _table(tmp_path, SHUF, back(10), [_row(DEAL, A), _row(SHELI, A, wide=False)])
    found = covered(load(tmp_path, DAY, [SHUF]), covered_path(tmp_path, old), covered_path(tmp_path, DAY))
    assert found[A].last_wide == {DEAL: back(10), EXPRESS: old, SHELI: back(3)}
    assert found[A].first_covered == old
    assert [(row["column"], row["last_wide"], row["first_covered"]) for row in
            _registry(covered_path(tmp_path, DAY))] == [(DEAL, back(10), old), (EXPRESS, old, old),
                                                        (SHELI, back(3), old)]


def test_first_covered_is_the_first_wide_day_with_a_record(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(6), [_row(SHELI, A)])
    _table(tmp_path, SHUF, back(7), [_row(DEAL, A)])
    _table(tmp_path, SHUF, back(8), [_row(DEAL, A)], holes=(DEAL,))
    _table(tmp_path, SHUF, back(9), [_row(DEAL, A, wide=False)])
    found = covered(load(tmp_path, DAY, [SHUF]), None, covered_path(tmp_path, DAY))
    assert found[A].first_covered == back(7)
    assert found[A].last_wide == {DEAL: DAY, SHELI: back(6)}


def test_each_columns_name_is_its_latest_days_and_the_title_the_longest(tmp_path):
    """A name is no price claim: a hole day's row names the product too. The title is the longest of the names, a tie
    to the first in code-point order (Call 4)."""
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A, name="מוצר ב")])
    _table(tmp_path, SHUF, back(2), [_row(DEAL, A, name="מוצר")], holes=(DEAL,))
    _table(tmp_path, SHUF, back(6), [_row(DEAL, A, name="מוצר ארוך מאוד")])
    _table(tmp_path, SHUF, back(7), [_row(UNIVERSE, A, name="מוצר א")])
    found = covered(load(tmp_path, DAY, [SHUF]), None, covered_path(tmp_path, DAY))
    assert found[A].names == {DEAL: "מוצר", SHELI: "מוצר ב", UNIVERSE: "מוצר א"}
    assert found[A].title == "מוצר א"


def test_a_names_later_listing_wins_over_the_registrys(tmp_path):
    old = back(100)
    _table(tmp_path, RAMI, old, [_row(RAMI, A, name="מוצר ישן מאוד")])
    covered(load(tmp_path, old, [RAMI]), None, covered_path(tmp_path, old))
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A, wide=False, size=("1", "unit"))])
    found = covered(load(tmp_path, DAY, [RAMI]), covered_path(tmp_path, old), covered_path(tmp_path, DAY))
    assert (found[A].names, found[A].title, found[A].size) == ({RAMI: NAME}, NAME, (Decimal(1), "unit"))
    assert found[A].last_wide == {RAMI: old}   # listed since, never wide again


def test_the_size_is_the_one_most_columns_state_on_their_latest_day(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A, size=("1000", "gml")), _row(SHELI, A, size=("500", "gml")),
                                 _row(UNIVERSE, A), _row(DEAL, B, size=("2", "unit")), _row(SHELI, B, size=("1", "unit"))])
    _table(tmp_path, SHUF, back(1), [_row(EXPRESS, A, size=("500", "gml")), _row(DEAL, A, size=("500", "gml"))])
    found = covered(load(tmp_path, DAY, [SHUF]), None, covered_path(tmp_path, DAY))
    assert found[A].size == (Decimal(500), "gml")   # Express (its latest day) and Sheli; Deal today 1000, Universe none
    assert found[B].size == (Decimal(1), "unit")     # a tie to the smaller amount (B7's tie)


def test_the_registry_is_written_at_its_key(tmp_path):
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A, size=("1.5", "gml"))])
    out = covered_path(tmp_path, DAY)
    assert out == tmp_path / "covered" / "date=2026-11-20" / "covered.parquet"
    covered(load(tmp_path, DAY, [RAMI]), None, out)
    assert _registry(out) == [{"code": A, "column": RAMI, "name": NAME, "size_amount": "1.5", "size_kind": "gml",
                               "last_listed": DAY, "last_wide": DAY, "first_covered": DAY}]
    assert [path.name for path in out.parent.iterdir()] == ["covered.parquet"]   # no staging file left


def test_read_covered_is_what_covered_returns(tmp_path):
    """A registry file as the build carries it, read back by `read_covered` (the offline names package's reader, q50):
    the same products, titles, names, sizes and days `covered` returned when it wrote the file, a carried product's
    too."""
    old = back(100)
    _table(tmp_path, SHUF, old, [_row(EXPRESS, A, name="מוצר ישן", size=("500", "gml")), _row(EXPRESS, C, name="ג")])
    first = covered(load(tmp_path, old, [SHUF]), None, covered_path(tmp_path, old))
    _table(tmp_path, SHUF, DAY, [_row(DEAL, A, name="מוצר"), _row(SHELI, A, name="מוצר ארוך מאוד", size=("1000", "gml")),
                                 _row(UNIVERSE, A, name="מוצר א", size=("1000", "gml")), _row(DEAL, B, wide=False),
                                 _row(SHELI, B, name="מוצר ב")])
    found = covered(load(tmp_path, DAY, [SHUF]), covered_path(tmp_path, old), covered_path(tmp_path, DAY))
    assert found[A].title == "מוצר ארוך מאוד" and len(found[A].names) == 4   # the premise: a title among names
    assert set(found) == {A, B, C}                                            # C carried from the registry alone
    assert read_covered(covered_path(tmp_path, DAY)) == found
    assert read_covered(covered_path(tmp_path, old)) == first


def test_an_empty_read_carries_the_registry_alone(tmp_path):
    _table(tmp_path, RAMI, DAY)
    assert covered(load(tmp_path, DAY, [RAMI]), None, covered_path(tmp_path, DAY)) == {}
    assert _registry(covered_path(tmp_path, DAY)) == []


# The windows (P6)

def _pair(column: str, listed: dict[date, str]) -> Pair:
    return Pair(column=column, code=A, points={day: shopper_random.priced(
        Point(day=day, listed=Decimal(price), low=Decimal(price), high=Decimal(price), listing=4, wide=True,
              on_promotion=False, next_start=None, promotions=(), day_price=None)) for day, price in listed.items()})


def _days(column: str, days, holes=(), slug=SHUF) -> dict[tuple[str, date], ColumnDay]:
    return {(column, day): ColumnDay(column=column, slug=slug, day=day, present=True, hole=day in holes,
                                     promo_hole=False, promotions_error=None, included=4,
                                     with_file=1 if day in holes else 4, counted=4, promo_files=4)
            for day in days}


def test_the_window_ends_the_day_before(tmp_path):
    days = [back(31), back(30), back(29), DAY]
    pair = _pair(DEAL, {back(31): "1.00", back(30): "2.00", back(29): "3.00", DAY: "4.00"})
    found = window(pair, _days(DEAL, days), DAY, 30)
    assert found == Window(days=2, since=back(30), listed=(Decimal("2.00"), Decimal("3.00")), short=True)


def test_short_windows():
    for length, enough in ((30, 20), (90, 60)):
        for days, short in ((enough - 1, True), (enough, False)):
            listed = {back(n): "5.00" for n in range(1, days + 1)}
            found = window(_pair(DEAL, listed), _days(DEAL, listed), DAY, length)
            assert (found.days, found.short, found.since) == (days, short, back(days))


def test_a_window_skips_holes_and_days_not_listed():
    listed = {back(n): f"{n}.00" for n in (2, 3, 5, 7, 9)}
    column_days = {**_days(DEAL, [back(n) for n in range(1, 9)], holes=(back(3), back(7))),
                   **_days(SHELI, [back(9)], holes=())}   # day - 9 has no record at Deal: another column's is no record
    found = window(_pair(DEAL, listed), column_days, DAY, 30)
    assert found == Window(days=2, since=back(5), listed=(Decimal("5.00"), Decimal("2.00")), short=True)


def test_a_window_reads_its_own_columns_days(tmp_path):
    listed = {back(n): "5.00" for n in (1, 2)}
    column_days = {**_days(DEAL, listed), **_days(SHELI, listed, holes=tuple(listed))}
    assert window(_pair(DEAL, listed), column_days, DAY, 30).days == 2
    assert window(_pair(SHELI, listed), column_days, DAY, 30) == Window(days=0, since=None, listed=(), short=True)


def test_a_history_is_its_day_and_column_days(tmp_path):
    found = History(DAY, _days(DEAL, [DAY, back(1)], holes=(back(1),)), {})
    assert (found.day, found.record_days(DEAL), list(found.pairs())) == (DAY, 1, [])
    assert covered(found, None, covered_path(tmp_path, DAY)) == {}   # no table read: the registry alone


# The speedups (the plan's Task 25a): the code as it stood before each, kept here, against the code as it is

_POINTS_BEFORE = """
    SELECT code, "column", day, listed, low, high, listing, wide, on_promotion, next_start, promotions
    FROM items ORDER BY code, "column", day
"""


def _pairs_before(history: History):
    """`History.pairs` as it stood before Task 25a: DuckDB's own Decimals, each point made by keyword; and its day price
    by the rule as it stood before the query worked it out (`shopper_random.priced`)."""
    if not history.tables:
        return
    with history._connect() as con:
        result = con.execute(_POINTS_BEFORE)
        key, points = None, {}
        while batch := result.fetchmany(BATCH):
            for code, column, day, listed, low, high, listing, wide, on_promotion, next_start, promotions in batch:
                if (code, column) != key:
                    if key is not None:
                        yield Pair(column=key[1], code=key[0], points=points)
                    key, points = (code, column), {}
                points[day] = shopper_random.priced(
                    Point(day=day, listed=listed, low=low, high=high, listing=listing, wide=wide,
                          on_promotion=on_promotion, next_start=next_start, promotions=tuple(promotions or ()),
                          day_price=None))
        if key is not None:
            yield Pair(column=key[1], code=key[0], points=points)


def test_the_pairs_stream_as_before(tmp_path):
    """Task 25a: the stream reads each price as its text, made a Decimal once, and makes each point by position; the
    pairs are the same as before, compared by `repr` so that each Decimal's places are compared too (5.40 is not
    5.4 there), over two chains' random tables of 91 days (missing tables, holes, unread promotions, prices that
    change, promotions with conditions), more rows than one fetch. The stream is asked for every day's promotions, which
    the stream before carried. Pair by pair, so that a failure names the pairs rather than make pytest diff two strings
    of millions of characters."""
    rng = random.Random(8)
    first = back(READ_DAYS)
    for slug, codes in ((SHUF, 60), (RAMI, 40)):
        shopper_random.write_tables(rng, tmp_path, slug, first, DAY, [shopper_random.code(n) for n in range(codes)])
    history = load(tmp_path, DAY, [SHUF, RAMI])
    found, before = list(history.pairs(every_day=True)), list(_pairs_before(history))
    assert sum(len(pair.points) for pair in found) > BATCH
    assert [(pair.column, pair.code) for pair in found] == [(pair.column, pair.code) for pair in before]
    differ = [f"{new.column} {new.code}" for new, old in zip(found, before) if repr(new) != repr(old)]
    assert not differ, f"{len(differ)} pairs differ, the first {differ[:3]}"


def _counted_before(pair, column_days, day, length):
    """`counted` as it stood before Task 25a's window walk: each day of the window made anew."""
    points = []
    for back in range(length, 0, -1):
        seen = day - timedelta(days=back)
        found, point = column_days.get((pair.column, seen)), pair.points.get(seen)
        if found is not None and found.record and point is not None and point.listed is not None:
            points.append(point)
    return points


def test_a_windows_points_as_before():
    """Task 25a: `counted` takes the window's days from a cache of each day and length; the points are the same as
    before over random pairs (holes of every kind, days with no column-day, days not listed or with no listed price),
    for windows of 1, 30 and 90 days ending on several days."""
    rng = random.Random(6)
    for n in range(200):
        column_days = shopper_random.column_days(rng, DEAL, SHUF, back(READ_DAYS + 5), DAY)
        pair = shopper_random.pair(rng, DEAL, shopper_random.code(n), back(READ_DAYS + 5), DAY)
        for day in (DAY, back(1), back(3) + timedelta(days=n % 7)):
            for length in (1, 30, READ_DAYS):
                assert counted(pair, column_days, day, length) == _counted_before(pair, column_days, day, length)


# The columns read by name (q81 W5): tables of both layouts, in any order

WITHOUT_WEIGHED = ITEM_COLUMNS[:-1]


@pytest.mark.parametrize("new_first", [True, False])
def test_a_new_table_and_an_old_one_read_in_either_order(tmp_path, new_first):
    layouts = {back(2): ITEM_COLUMNS if new_first else WITHOUT_WEIGHED, back(1): WITHOUT_WEIGHED if new_first else ITEM_COLUMNS,
               DAY: WITHOUT_WEIGHED}
    for day, columns in layouts.items():
        _table(tmp_path, RAMI, day, [_row(RAMI, A, weighed=columns is ITEM_COLUMNS)], columns=columns)
    history = load(tmp_path, DAY, [RAMI])
    assert [sorted(pair.points) for pair in history.pairs()] == [[back(2), back(1), DAY]]
    covered(history, None, tmp_path / "covered.parquet")   # the listings' read too
    with history._connect() as con:   # and a read of every column of the view
        assert len(con.execute("SELECT * FROM items").fetchall()) == 3


def test_todays_marks_come_from_todays_tables_alone(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A, weighed=True), _row(SHELI, B)])
    _table(tmp_path, SHUF, back(1), [_row(SHELI, B, weighed=True)])
    _table(tmp_path, SHUF, back(10), [_row(DEAL, C, weighed=True)])
    assert load(tmp_path, DAY, [SHUF]).weighed_today() == frozenset({(SHELI, A)})
    assert History(DAY, {}, {}).weighed_today() == frozenset()   # no table of the day at all


def test_a_table_written_before_the_flag_adds_no_marks_and_no_error(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A, weighed=True)])
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A, weighed=True)], columns=WITHOUT_WEIGHED)
    assert load(tmp_path, DAY, [SHUF, RAMI]).weighed_today() == frozenset({(SHELI, A)})
    assert load(tmp_path, DAY, [RAMI, SHUF]).weighed_today() == frozenset({(SHELI, A)})
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A, weighed=True)], columns=WITHOUT_WEIGHED)
    assert load(tmp_path, DAY, [SHUF, RAMI]).weighed_today() == frozenset()


def test_the_view_names_its_columns_and_never_reads_the_flag(tmp_path):
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A, weighed=True)])
    with load(tmp_path, DAY, [RAMI])._connect() as con:
        names = [column[0] for column in con.execute("SELECT * FROM items").description]
    assert names == ["day", *(name for name, _ in ITEM_COLUMNS[:-1])]


# Each store type's count of weighed products, and the store types that stopped marking (q81 W6, q83)

def test_a_column_days_count_is_its_reports(tmp_path):
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A, weighed=True), _row(SHELI, B, weighed=True), _row(SHELI, C),
                                 _row(DEAL, A)])
    _table(tmp_path, SHUF, back(1), [_row(SHELI, A, weighed=True)], columns=WITHOUT_WEIGHED)
    _table(tmp_path, SHUF, back(2), [_row(SHELI, A)])
    history = load(tmp_path, DAY, [SHUF])
    assert history.column_days[(SHELI, DAY)].weighed == 2
    assert history.column_days[(DEAL, DAY)].weighed == 0
    assert history.column_days[(SHELI, back(1))].weighed is None     # a report written before the count
    assert history.column_days[(SHELI, back(2))].weighed == 0
    assert history.column_days[(SHELI, back(3))].weighed is None     # no table


def _marking(today, before=(), hole_today=False, hole_before=False, earlier=(), column=SHELI):
    """A column's days and their counts: today's, then each day before it in turn, latest first, `before`'s (each a
    hole with `hole_before`) and then `earlier`'s; a count None as a report written before the count gives it."""
    counts = {DAY: today, **{back(n): count for n, count in enumerate((*before, *earlier), 1)}}
    holes = {DAY} if hole_today else set()
    if hole_before:
        holes |= {back(n) for n in range(1, len(before) + 1)}
    return {key: replace(found, weighed=counts[key[1]]) for key, found in _days(column, counts, holes).items()}


def test_stopped_marking():
    assert stopped_marking(_marking(today=0, before=[5]), DAY) == {SHELI: (0, 5, back(1))}
    assert stopped_marking(_marking(today=0, before=[0, 5]), DAY) == {}                   # none the day before too
    assert stopped_marking(_marking(today=0, before=[None, 5]), DAY) == {SHELI: (0, 5, back(2))}   # an old report skipped
    assert stopped_marking(_marking(today=0, before=[0], hole_before=True, earlier=[5]), DAY) == {SHELI: (0, 5, back(2))}
    assert stopped_marking(_marking(today=0, hole_today=True, before=[5]), DAY) == {}      # a hole today
    assert stopped_marking(_marking(today=3, before=[5]), DAY) == {}
    assert stopped_marking(_marking(today=None, before=[5]), DAY) == {}                    # today's report before it
    both = {**_marking(today=0, before=[5]), **_marking(today=0, before=[None, 1], column=DEAL)}
    assert list(stopped_marking(both, DAY).items()) == [(DEAL, (0, 1, back(2))), (SHELI, (0, 5, back(1)))]  # in order


def test_a_count_under_half_the_latest_earlier_one_has_stopped_marking_too():
    """q83: the fall to under half, on the day it comes and against the latest earlier day with a record and a count
    alone: exactly half is none, the second morning at the low level is none, and a drift that never halves in one step
    is none, however far it has gone."""
    assert stopped_marking(_marking(today=4, before=[9]), DAY) == {SHELI: (4, 9, back(1))}      # half of 9 is 4.5
    assert stopped_marking(_marking(today=5, before=[10]), DAY) == {}                           # exactly half
    assert stopped_marking(_marking(today=4, before=[None, 10]), DAY) == {SHELI: (4, 10, back(2))}   # an old report
    assert stopped_marking(_marking(today=4, before=[4, 10]), DAY) == {}                        # the second morning
    assert stopped_marking(_marking(today=1, before=[4, 10]), DAY) == {SHELI: (1, 4, back(1))}  # halved again
    assert stopped_marking(_marking(today=4, before=[6, 10]), DAY) == {}                        # a slow drift


# Each chain's count of store copies dropped for a RewardType 6 link, and the chains whose count passed its limit (q92)

def test_a_chains_gifts_are_its_reports(tmp_path):
    """By chain and day, from the report's promotions block: a day with no count is left out, never 0, and stops
    nothing: promotions not read (None), a block without `gifts`, a report without the block, no table at all."""
    _table(tmp_path, SHUF, DAY, [_row(SHELI, A)], promotions={"gifts": 0, "coupons": 7})
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A)], promotions={"coupons": 7})
    _table(tmp_path, RAMI, back(1), [_row(RAMI, A)], promotions={"gifts": 14, "coupons": 7})
    _table(tmp_path, RAMI, back(2), [_row(RAMI, A)], error="a promotion field changed")
    _table(tmp_path, RAMI, back(3), [_row(RAMI, A)], promotions={"gifts": 1})
    report = items_path(tmp_path, RAMI, back(3)).with_name("report.json")
    held = json.loads(report.read_text())
    del held["promotions"]
    report.write_text(json.dumps(held))
    assert load(tmp_path, DAY, [SHUF, RAMI]).gifts == {(SHUF, DAY): 0, (RAMI, back(1)): 14}


def _gifts(today, *before, slug=RAMI):
    """A chain's counts by day: today's, then each day before it in turn, latest first; None for a day with none."""
    return {(slug, back(n)): count for n, count in enumerate((today, *before)) if count is not None}


def test_gifts_passed():
    assert GIFTS_LIMIT == {RAMI: 5}
    assert gifts_passed(_gifts(14, 1), DAY) == {RAMI: (14, (1, back(1)))}
    assert gifts_passed(_gifts(14, 6), DAY) == {}                              # past it the day before: once, not daily
    assert gifts_passed(_gifts(14, 14, 1), DAY) == {}                           # the latest earlier count, no other
    assert gifts_passed(_gifts(14, 1, 14), DAY) == {RAMI: (14, (1, back(1)))}   # back over it: once more
    assert gifts_passed(_gifts(5, 1), DAY) == {}                                # at the limit is not over it
    assert gifts_passed(_gifts(6, 5), DAY) == {RAMI: (6, (5, back(1)))}         # nor was the day before's
    assert gifts_passed(_gifts(14, None, 1), DAY) == {RAMI: (14, (1, back(2)))}   # a day with no count passed over
    assert gifts_passed(_gifts(14, None, 14), DAY) == {}                        # never taken as 0
    assert gifts_passed(_gifts(14), DAY) == {RAMI: (14, None)}                  # no earlier count
    assert gifts_passed(_gifts(None, 1), DAY) == {}                             # today's missing: no alert, no error
    assert gifts_passed({}, DAY) == {}


def test_only_rami_levys_gifts_are_watched():
    """Osher Ad's 6 is checkout bags, at most of its stores every day, and Shufersal's marks real gifts."""
    others = _gifts(21, 1, slug="osherad") | _gifts(21, 1, slug=SHUF)
    assert gifts_passed(others, DAY) == {}
    assert gifts_passed(others | _gifts(14), DAY) == {RAMI: (14, None)}        # another chain's day is no earlier count


def test_a_day_whose_promotions_were_not_read_is_no_count(tmp_path):
    """From the reports to the alert: 24 December 2026's own case, a day not read between two that were."""
    _table(tmp_path, RAMI, DAY, [_row(RAMI, A)], promotions={"gifts": 14})
    _table(tmp_path, RAMI, back(1), [_row(RAMI, A)], error="a promotion field changed")
    _table(tmp_path, RAMI, back(2), [_row(RAMI, A)], promotions={"gifts": 9})
    assert gifts_passed(load(tmp_path, DAY, [RAMI]).gifts, DAY) == {}
    _table(tmp_path, RAMI, back(2), [_row(RAMI, A)], promotions={"gifts": 0})
    assert gifts_passed(load(tmp_path, DAY, [RAMI]).gifts, DAY) == {RAMI: (14, (0, back(2)))}
