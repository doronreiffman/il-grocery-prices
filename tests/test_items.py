"""The day's items table, a row per column and product, and the reader's input (P1's day test, P2, the day's promotions;
the plan's Task 6 and the second pre-flight's B1, S3, S9, S11, S12 (d) and S19)."""
import gzip
import json
import shutil
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

import duckdb
import pytest

from basket.barcode import is_gs1, normalize
from basket.chains import EXCLUDED
from basket.extract import (COLUMNS as PRICE_COLUMNS, NULLABLE as PRICE_NULLABLE, Row, copy_sql, extract, table_path,
                            write_csv, write_table)
from basket.rules import apply_filters, chain_day, chain_prices, chain_sizes, open_day, stores_with_file_keys
from basket.stores import Store, chain_stores, included
from basket.units import Size
from shopper import items as items_module
from shopper.columns import members, outside
from shopper.deals import StorePrices, deal, deal_from_row
from shopper.forecast import forecasts, forecasts_csv, outcome
from shopper.history import load
from shopper.items import HORIZON, NULLABLE, items_path, texts_path, write_items
from shopper.promofile import PromotionFormatChanged
from shopper.promos import extract_promotions, promotions_path
from shopper.verdict import checked, counted_deal, passes_bar, verdict
from test_build import DAY as GOLDEN_DAY, EGGS, MILK, PASTA, golden_tree
from test_promos import _file, _group, _item, _name, _promotion

DAY = date(2026, 11, 7)
SLUG = "shufersal"
SHELI, DEAL, EXPRESS, UNIVERSE = "shufersal-sheli", "shufersal-deal", "shufersal-express", "shufersal-universe"
A, B, C, D, E = "2000000000046", "2000000000053", "2000000000060", "2000000000077", "2000000000084"  # synthetic
INTERNAL = "1234567"   # a chain's own code: no GS1 check digit, so no product (P1)
NAME = "מוצר"          # the fixtures' placeholder name


def _store(store_id, sub_chain):
    return Store(store_id, sub_chain, "סניף", "1")


# The synthetic Shufersal day: Sheli (sub-chain 1) stores 1 and 2, Deal (2) stores 3 and 4, store 6 in sub-chain 6
# (Yesh Chesed, in no column), and store 779, on the list in Express (7) with its price file named under Be's 005, as
# store 779 was on 2026-11-02. Universe (8) has no store. Store 12, added by a test on the list in Sheli (1), has its
# price file named under Be's 005 too.
STORES = (_store("1", "1"), _store("2", "1"), _store("3", "2"), _store("4", "2"), _store("6", "6"), _store("779", "7"))
FILE_SUB_CHAIN = {"779": "5", "12": "5"}   # the sub-chain a store's price file is named under, if not the list's
BEFORE_THE_FLAG = tuple(column for column in PRICE_COLUMNS if column[0] != "weighed")   # the prices table before q81


def _row(stores, store, code, price, name=NAME, quantity="", unit="", weighed=None):
    sub_chain = FILE_SUB_CHAIN.get(store) or next(s.sub_chain for s in stores if s.id == store)
    return Row(store, sub_chain, code, normalize(code), is_gs1(code), name, Decimal(price), quantity, unit, "", "",
               f"PriceFull-{store}", weighed)


def _mark(code, weighed, price="5.00"):
    """A listing for `_prices` with its row's weighed mark: True, False or None (the row says nothing)."""
    return code, price, NAME, "", "", weighed


def _prices(tables, priced, stores=STORES, flag=True):
    """The day's prices table, written with basket.extract's writer: `priced` maps a store to its rows, each (code,
    price), (code, price, name), or `_row`'s fields after the price up to the weighed mark (`_mark`). Without `flag`,
    the table as written before its last column `weighed` (q81): the same rows, no such column."""
    rows = [_row(stores, store, *listed) for store, rows in priced.items() for listed in rows]
    out = table_path(tables, SLUG, DAY)
    if flag:
        write_table(rows, out)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    csv_path = out.with_name("rows.csv")
    write_csv(([getattr(row, name) for name, _ in BEFORE_THE_FLAG] for row in rows), csv_path, BEFORE_THE_FLAG)
    with duckdb.connect() as con:
        con.execute(copy_sql(csv_path, out, BEFORE_THE_FLAG, [name for name in PRICE_NULLABLE if name != "weighed"]))
    csv_path.unlink()


def _promotions(raw, tables, stores, ids, files):
    """The day's promotions table (Task 5) over the columns' counted stores, as Task 7 counts them: each column's
    members with a price file that counts. `files` maps a store to the promotions its file holds."""
    folder = raw / f"chain={SLUG}" / f"date={DAY.isoformat()}"
    folder.mkdir(parents=True, exist_ok=True)
    for store, promotions in files.items():
        (folder / _name(store)).write_bytes(_file(store, *promotions))
    with open_day(tables, DAY, [SLUG]) as con:
        with_file = set(stores_with_file_keys(con, {SLUG: set(ids)}, {SLUG: EXCLUDED[SLUG].sub_chains})[SLUG])
    counted = {key: set(members_ & with_file) for key, members_ in members(SLUG, stores, ids).items()}
    in_no_column = {store.id for store in outside(SLUG, stores, ids)} & with_file
    return extract_promotions(raw, SLUG, DAY, counted, tables, in_no_column)


def _read(path, order='"column", code'):
    with duckdb.connect() as con:
        cursor = con.execute(f"SELECT * FROM read_parquet('{path}', hive_partitioning = false) ORDER BY {order}")
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


def _run(tmp_path, priced, promotions=None, stores=STORES, error=None, flag=True):
    """Write the day's prices (and with `promotions`, its promotions) table, then the items table; the report and the
    rows by (column, code). Without `flag`, the prices table as written before its column `weighed` (`_prices`)."""
    raw, tables = tmp_path / "raw", tmp_path / "tables"
    _prices(tables, priced, stores, flag)
    ids = included(list(stores), SLUG)
    promo = None if promotions is None else _promotions(raw, tables, stores, ids, promotions)
    report = write_items(tables, SLUG, DAY, stores, ids, EXCLUDED[SLUG].sub_chains, promo, error)
    rows = _read(items_path(tables, SLUG, DAY))
    return report, {(row["column"], row["code"]): row for row in rows}


def _at(stores_ids, *rows):
    """Each of `stores_ids` listing `rows`."""
    return {store: list(rows) for store in stores_ids}


def _price_on(row):
    return [(p["promotion_id"], p["kind"], p["price"], p["valid"], p["why"], p["wide"]) for p in row["promotions"]]


# P2 per column (B5, B4, B2)

def test_a_whole_chains_median_is_the_baskets(tmp_path):
    data = golden_tree(tmp_path)
    raw, tables = data / "raw", data / "tables"
    for slug in ("ramilevy", "osherad", "yochananof"):   # each chain one column, its key the slug
        extract(raw, slug, GOLDEN_DAY, tables)
        stores, _ = chain_stores(raw, slug, GOLDEN_DAY)
        ids = included(stores, slug)
        report = write_items(tables, slug, GOLDEN_DAY, stores, ids, EXCLUDED[slug].sub_chains, None, None)
        with open_day(tables, GOLDEN_DAY, [slug]) as con:
            apply_filters(con, {slug: ids}, {slug: EXCLUDED[slug].sub_chains})
            prices = chain_prices(con, [MILK, PASTA, EGGS])
            sizes = chain_sizes(con, [MILK, PASTA, EGGS])
        rows = _read(items_path(tables, slug, GOLDEN_DAY))
        assert {row["code"]: (row["listed"], row["low"], row["high"], row["listing"],
                              Size(Decimal(row["size_amount"]), row["size_kind"])) for row in rows} == {
            code: (price.median, price.low, price.high, price.listing, sizes[(chain, code)])
            for (chain, code), price in prices.items()}
        assert {row["column"] for row in rows} == {slug} and list(report.columns) == [slug]
        assert (report.columns[slug].included, report.columns[slug].with_file) == (2, 2)


def test_each_columns_median_is_over_its_own_stores(tmp_path):
    priced = {"1": [(A, "11.90"), (B, "5.01")], "2": [(A, "11.90"), (B, "5.02")], "3": [(A, "9.90")],
              "4": [(A, "9.90")]}
    _, rows = _run(tmp_path, priced)
    assert {key: (row["listed"], row["low"], row["high"], row["listing"]) for key, row in rows.items()} == {
        (DEAL, A): (Decimal("9.90"), Decimal("9.90"), Decimal("9.90"), 2),
        (SHELI, A): (Decimal("11.90"), Decimal("11.90"), Decimal("11.90"), 2),
        (SHELI, B): (Decimal("5.015"), Decimal("5.01"), Decimal("5.02"), 2)}   # exact: half an agora kept


def test_placeholders_are_left_out_of_the_median(tmp_path):
    _, rows = _run(tmp_path, {"1": [(A, "0.01")], "2": [(A, "11.90")]})
    assert (rows[(SHELI, A)]["listed"], rows[(SHELI, A)]["listing"]) == (Decimal("11.90"), 1)


def test_a_listed_price_at_the_price_tables_limit_is_written(tmp_path):
    """The prices table holds a store price below ₪10,000,000,000 (basket.extract.PRICE_LIMIT); `listed` holds any
    median of such prices to the half agora (DECIMAL(13,3))."""
    _, rows = _run(tmp_path, {"1": [(A, "9999999999.99"), (B, "9999999999.99")], "2": [(A, "9999999999.99"),
                                                                                      (B, "9999999999.98")]})
    assert (rows[(SHELI, A)]["listed"], rows[(SHELI, B)]["listed"]) == (Decimal("9999999999.99"),
                                                                       Decimal("9999999999.985"))


def test_internal_codes_get_no_row(tmp_path):
    _, rows = _run(tmp_path, _at(("1", "2"), (A, "5.00"), (INTERNAL, "5.00")))
    assert set(rows) == {(SHELI, A)}


def test_the_size_is_the_columns_most_common(tmp_path):
    stores = STORES + (_store("7", "1"),)
    priced = {"1": [(A, "5.00", NAME, "1", "ליטר"), (B, "5.00")], "2": [(A, "5.00", NAME, "1000", "מיליליטר")],
              "7": [(A, "5.00", NAME, "500", "גרם")], "3": [(A, "5.00", NAME, "500", "גרם")]}
    _, rows = _run(tmp_path, priced, stores=stores)
    assert (rows[(SHELI, A)]["size_amount"], rows[(SHELI, A)]["size_kind"]) == ("1000", "gml")   # two litres, one 500 g
    assert (rows[(DEAL, A)]["size_amount"], rows[(DEAL, A)]["size_kind"]) == ("500", "gml")
    assert (rows[(SHELI, B)]["size_amount"], rows[(SHELI, B)]["size_kind"]) == (None, None)     # no size stated


@pytest.mark.parametrize("quantity", ["1E+1000000", "1E-5000"], ids=["past Decimal's exponent", "tiny"])
def test_a_quantity_no_chain_writes_states_no_size(tmp_path, quantity):
    # basket.units' bound: read, the first overflows Decimal in normal_size, and the second wins B7's tie to the smaller
    # amount over the other store's litre, a size_amount of 5,002 characters
    _, rows = _run(tmp_path, {"1": [(A, "5.00", NAME, "1", "ליטר")], "2": [(A, "5.00", NAME, quantity, "גרם")]})
    assert (rows[(SHELI, A)]["size_amount"], rows[(SHELI, A)]["size_kind"]) == ("1000", "gml")


# P1's day test: wide (B6 per column)

def test_wide_is_half_the_columns_stores_with_a_file(tmp_path):
    # Sheli: 5 included, 4 with a file (store 9 has none); Deal: 3 with a file
    stores = (_store("1", "1"), _store("2", "1"), _store("7", "1"), _store("8", "1"), _store("9", "1"),
              _store("3", "2"), _store("4", "2"), _store("10", "2"))
    priced = {"1": [(A, "5.00")], "2": [(A, "5.00")], "7": [(C, "1.00")], "8": [(C, "1.00")],
              "3": [(B, "5.00")], "4": [(C, "1.00")], "10": [(C, "1.00")]}
    report, rows = _run(tmp_path, priced, stores=stores)
    assert (report.columns[SHELI].included, report.columns[SHELI].with_file) == (5, 4)
    assert rows[(SHELI, A)]["wide"] is True    # 2 of 4 with a file
    assert rows[(DEAL, B)]["wide"] is False    # 1 of 3
    assert (report.columns[SHELI].wide, report.columns[DEAL].wide) == (2, 1)


# B8 per column: holes (the second pre-flight's B1)

def test_a_column_under_half_its_stores_is_a_hole_while_the_chain_is_not(tmp_path):
    stores = (_store("1", "1"), _store("2", "1"), _store("7", "1"), _store("8", "1"),
              _store("3", "2"), _store("4", "2"), _store("10", "2"), _store("11", "2"))
    priced = {"1": [(A, "5.00")], **_at(("3", "4", "10", "11"), (A, "4.00"))}
    report, rows = _run(tmp_path, priced, stores=stores)
    assert chain_day(SLUG, 8, 5).in_ranking   # the chain, 5 of its 8 stores with a file, is no hole
    assert (report.columns[SHELI].with_file, report.columns[SHELI].hole) == (1, True)
    assert (report.columns[DEAL].with_file, report.columns[DEAL].hole) == (4, False)
    assert rows[(SHELI, A)]["listed"] == Decimal("5.00")   # a hole's rows are written; later tasks mark them


def test_a_column_at_half_its_stores_is_no_hole(tmp_path):
    stores = (_store("1", "1"), _store("2", "1"), _store("7", "1"), _store("8", "1"))
    report, _ = _run(tmp_path, _at(("1", "2"), (A, "5.00")), stores=stores)
    sheli = report.columns[SHELI]
    assert (sheli.included, sheli.with_file, sheli.hole) == (4, 2, False)


def test_a_column_with_no_included_store_is_a_hole(tmp_path):
    report, _ = _run(tmp_path, _at(("1", "2"), (A, "5.00")))
    assert (report.columns[UNIVERSE].included, report.columns[UNIVERSE].with_file, report.columns[UNIVERSE].hole) == (
        0, 0, True)


def test_a_store_named_under_be_is_included_in_its_column_and_never_has_a_file(tmp_path):
    priced = {**_at(("1", "2"), (A, "5.00")), "779": [(C, "7.00"), (A, "1.00")]}
    report, rows = _run(tmp_path, priced)
    express = report.columns[EXPRESS]
    assert (express.included, express.with_file, express.hole, express.items) == (1, 0, True, 0)
    assert (EXPRESS, C) not in rows and (EXPRESS, A) not in rows


def test_stores_in_no_column_get_no_rows(tmp_path):
    report, rows = _run(tmp_path, {"6": [(C, "3.00"), (A, "1.00")], **_at(("1", "2"), (A, "5.00"))})
    assert set(rows) == {(SHELI, A)}
    assert rows[(SHELI, A)]["listing"] == 2
    assert report.outside == ["6"]
    assert list(report.columns) == [DEAL, EXPRESS, SHELI, UNIVERSE]   # every column of the chain, in name order


def test_the_name_is_the_most_common_then_the_longest(tmp_path):
    stores = STORES + (_store("7", "1"),)
    longer, first, second = NAME + " ארוך", NAME + " אא", NAME + " אב"
    priced = {"1": [(A, "5.00", NAME), (B, "5.00", NAME), (C, "5.00", second)],
              "2": [(A, "5.00", NAME), (B, "5.00", longer), (C, "5.00", first)],
              "7": [(A, "5.00", longer)]}
    _, rows = _run(tmp_path, priced, stores=stores)
    assert rows[(SHELI, A)]["name"] == NAME      # the most common, though shorter
    assert rows[(SHELI, B)]["name"] == longer    # a tie: the longest
    assert rows[(SHELI, C)]["name"] == first     # a tie of one length: the first in code-point order


# Weighed (q81, docs/weighed-prices.md W2 and W3): one say a store over the rows that count; weighed when more than half
# the column's stores listing the product mark it

def test_more_than_half_the_stores_marking_it(tmp_path):
    stores = STORES + (_store("7", "1"),)   # Sheli: stores 1, 2 and 7
    priced = {"1": [_mark(A, True), _mark(B, True), _mark(C, True), _mark(D, True)],
              "2": [_mark(A, True), _mark(B, False), _mark(C, False), _mark(D, True)],
              "7": [_mark(A, False), _mark(C, False)]}
    _, rows = _run(tmp_path, priced, stores=stores)
    assert {code: rows[(SHELI, code)]["weighed"] for code in (A, B, C, D)} == {
        A: True,    # 2 of 3
        B: False,   # 1 of 2: exactly half is not
        C: False,   # 1 of 3
        D: True}    # 2 of 2
    path = items_path(tmp_path / "tables", SLUG, DAY)
    with duckdb.connect() as con:
        described = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path}', hive_partitioning = false)").fetchall()
    assert (described[-1][:2], "weighed" in NULLABLE) == (("weighed", "BOOLEAN"), False)   # last, never NULL


def test_a_store_says_once(tmp_path):
    priced = {"1": [_mark("0" + A, True), _mark(A, True), _mark("0" + B, True), _mark(B, False),
                    _mark("0" + C, True), _mark(C, None)],
              "2": [_mark(A, False), _mark(B, True), _mark(C, True)]}
    _, rows = _run(tmp_path, priced)
    assert rows[(SHELI, A)]["weighed"] is False   # store 1's two marked rows are one say: 1 of 2
    assert rows[(SHELI, B)]["weighed"] is False   # store 1, split between its rows, does not mark it: 1 of 2
    assert rows[(SHELI, C)]["weighed"] is False   # nor does it with one row marked and one saying nothing: 1 of 2


def test_a_store_whose_rows_say_nothing_counts_against(tmp_path):
    _, rows = _run(tmp_path, {"1": [_mark(A, True)], "2": [_mark(A, None)]})
    assert rows[(SHELI, A)]["weighed"] is False   # 1 of the 2 stores listing it


def test_only_the_rows_that_count_have_a_say(tmp_path):
    stores = STORES + (_store("12", "1"),)   # a Sheli member whose price file is named under Be's 005, left out
    priced = {"1": [_mark("0" + A, False, "0.01"), _mark(A, True), _mark(B, True)], "2": [_mark(A, True)],
              "12": [_mark(B, False)]}
    _, rows = _run(tmp_path, priced, stores=stores)
    assert rows[(SHELI, A)]["weighed"] is True   # a placeholder at ₪0.01 has no say: 2 of 2
    assert rows[(SHELI, B)]["weighed"] is True   # nor has a row of a file named under a left-out sub-chain: 1 of 1


def test_each_store_type_has_its_own_mark(tmp_path):
    _, rows = _run(tmp_path, {**_at(("1", "2"), _mark(A, True)), **_at(("3", "4"), _mark(A, False))})
    assert (rows[(SHELI, A)]["weighed"], rows[(DEAL, A)]["weighed"]) == (True, False)


def test_each_columns_count_is_in_its_report(tmp_path):
    report, _ = _run(tmp_path, {**_at(("1", "2"), _mark(A, True), _mark(B, False)), **_at(("3", "4"), _mark(A, False))})
    assert (report.columns[SHELI].weighed, report.columns[DEAL].weighed) == (1, 0)


def test_an_items_table_over_a_prices_table_written_before_the_flag_marks_nothing(tmp_path):
    report, rows = _run(tmp_path, {**_at(("1", "2"), (A, "5.00"), (B, "6.00")), "3": [(A, "4.00")]}, flag=False)
    assert {row["weighed"] for row in rows.values()} == {False} and report.columns[SHELI].weighed == 0


# The day's promotions

LISTED = _at(("1", "2", "3", "4"), (A, "5.00"), (B, "5.00"), (C, "5.00"), (D, "5.00"))


def _one(promotion_id, *items, **more):
    return _promotion(promotion_id, _group(items=list(items)), **more)


def test_on_promotion_counts_a_wide_kind_link_whose_price_is_not_read(tmp_path):
    disagrees = _one("10", _item(A, reward="2", rate="20", price="3.00"))   # 20% off 5.00 is 4.00, not 3.00
    report, rows = _run(tmp_path, LISTED, {"1": [disagrees], "2": [disagrees]})
    row = rows[(SHELI, A)]
    assert row["on_promotion"] is True
    assert _price_on(row) == [("10", "percent_off", Decimal("3.00"), False, "the rate and the price disagree", True)]
    assert (report.columns[SHELI].on_promotion, report.columns[SHELI].valid_deals) == (1, 0)


def test_a_valid_wide_deal_is_on_promotion_and_counted(tmp_path):
    fixed = _one("11", _item(A, reward="3", price="4.00"))
    report, rows = _run(tmp_path, LISTED, {"1": [fixed], "2": [fixed]})
    assert rows[(SHELI, A)]["on_promotion"] is True and rows[(SHELI, B)]["on_promotion"] is False
    assert _price_on(rows[(SHELI, A)]) == [("11", "fixed_price", Decimal("4.00"), True, None, True)]
    assert (report.columns[SHELI].on_promotion, report.columns[SHELI].valid_deals) == (1, 1)
    assert rows[(DEAL, A)]["on_promotion"] is False and rows[(DEAL, A)]["promotions"] == []   # Deal's stores carry none


def test_a_zero_link_only_item_is_not_on_promotion_and_shows_price_not_read(tmp_path):
    zero = _one("20", _item(A, reward="0", price="4.00"))
    _, rows = _run(tmp_path, LISTED, {"1": [zero], "2": [zero]})
    row = rows[(SHELI, A)]
    assert row["on_promotion"] is False
    assert _price_on(row) == [("20", None, None, False, "no kind link", True)]
    assert row["promotions"][0]["price_exact"] is None


def test_a_promotion_at_some_stores_is_not_on_promotion(tmp_path):
    stores = STORES + (_store("7", "1"),)
    fixed = _one("30", _item(A, reward="3", price="4.00"))
    _, rows = _run(tmp_path, {**LISTED, "7": [(A, "5.00")]}, {"1": [fixed]}, stores=stores)
    row = rows[(SHELI, A)]
    assert row["on_promotion"] is False   # 1 of Sheli's 3 counted stores
    assert [(p["promotion_id"], p["stores"], p["wide"]) for p in row["promotions"]] == [("30", 1, False)]


def test_a_coupon_never_reaches_the_outcome(tmp_path):
    coupon = _one("40", _item(A, reward="3", price="4.00"), coupon="1")
    report, rows = _run(tmp_path, LISTED, {"1": [coupon], "2": [coupon]})
    assert rows[(SHELI, A)]["on_promotion"] is False and rows[(SHELI, A)]["promotions"] == []
    assert (report.promotions["coupons"], report.columns[SHELI].on_promotion) == (2, 0)


def test_next_start_is_within_fourteen_days(tmp_path):
    def starting(promotion_id, code, days, reward="3"):
        start = (DAY + timedelta(days=days)).isoformat()
        return _one(promotion_id, _item(code, reward=reward, price="4.00"), start=start, end="2026-12-31")

    assert HORIZON == 14
    carried = [starting("50", A, 14), starting("51", A, 15), starting("52", B, 15), starting("53", C, 0),
               starting("54", C, 3), starting("55", D, 2, reward="0")]
    _, rows = _run(tmp_path, LISTED, {"1": carried, "2": carried})
    assert rows[(SHELI, A)]["next_start"] == DAY + timedelta(days=14)    # d + 14 in, d + 15 out
    assert rows[(SHELI, B)]["next_start"] is None
    assert rows[(SHELI, C)]["next_start"] == DAY + timedelta(days=3)     # not the promotion of the day itself
    assert rows[(SHELI, D)]["next_start"] is None                        # a zero link starts nothing
    assert (rows[(SHELI, A)]["on_promotion"], rows[(SHELI, C)]["on_promotion"]) == (False, True)
    assert [p["promotion_id"] for p in rows[(SHELI, A)]["promotions"]] == ["50", "51"]   # those starting after it too


def test_a_promotion_at_some_stores_starts_nothing(tmp_path):
    stores = STORES + (_store("7", "1"),)
    soon = _one("56", _item(A, reward="3", price="4.00"), start="2026-11-09", end="2026-11-30")
    _, rows = _run(tmp_path, {**LISTED, "7": [(A, "5.00")]}, {"1": [soon]}, stores=stores)
    assert rows[(SHELI, A)]["next_start"] is None


def test_unread_promotions_make_a_promotion_hole_in_every_column_and_no_promotion_rows(tmp_path):
    report, rows = _run(tmp_path, LISTED, error="a promotion field changed")
    assert all(column.promo_hole for column in report.columns.values())
    assert all((row["on_promotion"], row["next_start"], row["promotions"]) == (None, None, None)
               for row in rows.values())
    assert (report.promotions_error, report.promotions, report.texts) == ("a promotion field changed", None, 0)
    assert not texts_path(tmp_path / "tables", SLUG, DAY).exists()
    assert report.columns[SHELI].counted == report.columns[SHELI].with_file == 2


def test_a_column_with_promotion_files_from_under_half_its_counted_stores_is_a_promotion_hole(tmp_path):
    stores = (_store("1", "1"), _store("2", "1"), _store("7", "1"), _store("8", "1"),
              _store("3", "2"), _store("4", "2"), _store("10", "2"), _store("11", "2"))
    fixed = _one("60", _item(A, reward="3", price="4.00"))
    priced = _at(("1", "2", "7", "8", "3", "4", "10", "11"), (A, "5.00"))
    report, _ = _run(tmp_path, priced, {"1": [fixed], "3": [fixed], "4": [fixed]}, stores=stores)
    sheli, deal_ = report.columns[SHELI], report.columns[DEAL]
    assert (sheli.counted, sheli.promo_files, sheli.promo_hole) == (4, 1, True)
    assert (deal_.counted, deal_.promo_files, deal_.promo_hole) == (4, 2, False)   # half is enough


def test_the_deal_price_is_exact_in_the_table(tmp_path):
    six = _one("70", _item(A, reward="1", min_qty="6", price="8.72"))
    _, rows = _run(tmp_path, _at(("1", "2"), (A, "2.00")), {"1": [six], "2": [six]})
    (struct,) = rows[(SHELI, A)]["promotions"]
    assert (struct["price_exact"], struct["price"], struct["buy"], struct["valid"]) == (
        "109/75", Decimal("1.45"), Decimal("6.000"), True)


def test_a_deal_read_back_from_the_table_is_the_deal(tmp_path):
    """A real write and read of the struct through deal_from_row (Task 4's carry): every kind, a weighed link, a MinQty
    of three places, percent off with its stores' range, a zero link and a deal that does not validate."""
    listed = {"1": [(A, "5.50"), (B, "120.00"), (C, "5.00"), (D, "5.00"), (E, "5.00")],
              "2": [(A, "5.50"), (B, "120.00"), (C, "5.00"), (D, "5.00"), (E, "5.00")]}
    at_1 = [_one("80", _item(A, reward="2", rate="20", price="4.40")),
            _one("81", _item(B, reward="1", min_qty="1.5", price="75.00", weighed="1", figure="50.000")),
            _one("82", _item(C, reward="10", min_qty="1.125", price="3.00")),
            _one("83", _item(D, reward="0", price="1.00")), _one("84", _item(E, reward="3", price="11.00"))]
    at_2 = [_one("80", _item(A, reward="2", rate="20", price="4.50"))] + at_1[1:]
    raw, tables = tmp_path / "raw", tmp_path / "tables"
    _prices(tables, listed)
    ids = included(list(STORES), SLUG)
    promo = _promotions(raw, tables, STORES, ids, {"1": at_1, "2": at_2})
    write_items(tables, SLUG, DAY, STORES, ids, EXCLUDED[SLUG].sub_chains, promo, None)
    rows = {row["code"]: row for row in _read(items_path(tables, SLUG, DAY)) if row["column"] == SHELI}
    links = {row["code_norm"]: row for row in _read(promotions_path(tables, SLUG, DAY), "code")}
    for code, row in rows.items():
        link = links[code]
        stores = None if link["discounted_median"] is None else StorePrices(
            link["discounted_median"], link["discounted_low"], link["discounted_high"])
        expected = deal(SLUG, json.loads(link["fields"])["item"], row["listed"], stores)
        (struct,) = row["promotions"]
        assert deal_from_row(struct) == expected, code
    assert (rows[A]["promotions"][0]["low"], rows[A]["promotions"][0]["high"]) == (Decimal("4.40"), Decimal("4.50"))
    assert (rows[B]["promotions"][0]["per"], rows[B]["promotions"][0]["price_exact"]) == ("kg", "50")
    assert (rows[C]["promotions"][0]["buy"], rows[C]["promotions"][0]["price"]) == (Decimal("1.125"), Decimal("2.67"))
    assert rows[C]["promotions"][0]["price_exact"] == "8/3"   # 3.00 for 1.125, written half up for the eye
    assert rows[E]["promotions"][0]["valid"] is False   # 11.00 is not below twice 5.00


def test_a_min_qty_the_table_cannot_hold_stops_the_chains_promotions(tmp_path):
    odd = _one("85", _item(A, reward="1", min_qty="1.2345", price="3.00"))
    with pytest.raises(PromotionFormatChanged, match=r"MinQty '1\.2345'"):
        _run(tmp_path, _at(("1", "2"), (A, "5.00")), {"1": [odd], "2": [odd]})
    assert not items_path(tmp_path / "tables", SLUG, DAY).exists()


def test_a_percent_off_price_the_promotions_table_set_aside_is_not_read(tmp_path):
    """A percent-off link whose DiscountedPrice at every carrying store is too large for the promotions table's
    DECIMAL(12,3) has no stores' figures there (Task 5); the deal does not fall back to the link's own price, which the
    table set aside, so it has no price and no range, and it still counts as on promotion (valid or not)."""
    links = [_one("87", _item(A, reward="2", rate="20", price="1000000000.00")),
             _one("88", _item(B, reward="2", rate="20", price="999999999.9999")),
             _one("89", _item(C, reward="2", rate="20", price="12345678901.00"))]
    _, rows = _run(tmp_path, LISTED, {"1": links, "2": links})
    for code in (A, B, C):
        (struct,) = rows[(SHELI, code)]["promotions"]
        assert (struct["kind"], struct["price"], struct["price_exact"], struct["low"], struct["high"], struct["valid"],
                struct["why"]) == ("percent_off", None, None, None, None, False, "no price in the fields"), code
        assert rows[(SHELI, code)]["on_promotion"] is True


def test_a_deal_price_too_large_to_show_keeps_its_fraction(tmp_path):
    huge = _one("86", _item(A, reward="3", price="12345678901.00"))
    _, rows = _run(tmp_path, _at(("1", "2"), (A, "5.00")), {"1": [huge], "2": [huge]})
    (struct,) = rows[(SHELI, A)]["promotions"]
    assert (struct["price"], struct["price_exact"], struct["valid"]) == (None, "12345678901", False)
    assert deal_from_row(struct).price == Fraction(12345678901)


@pytest.mark.parametrize("text", ["1E+5000", "1E-5000"], ids=["huge", "tiny"])
def test_a_deal_of_an_exponent_no_chain_writes_has_no_price(tmp_path, text):
    # read, the fixed price was a Fraction too long for price_exact's text (Python prints 4,300 digits), and the MinQty
    # a buy the table cannot hold: shopper.promotions.number's bound reads neither
    fixed = _one("92", _item(A, reward="3", price=text))
    bundle = _one("93", _item(B, reward="1", min_qty=text, price="8.72"))
    _, rows = _run(tmp_path, _at(("1", "2"), (A, "5.00"), (B, "5.00")), {"1": [fixed, bundle], "2": [fixed, bundle]})
    for code in (A, B):
        (struct,) = rows[(SHELI, code)]["promotions"]
        assert (struct["price"], struct["price_exact"], struct["buy"], struct["valid"], struct["why"]) == (
            None, None, Decimal("1.000"), False, "no price in the fields"), code


def test_an_item_takes_the_kind_link_of_the_lowest_group_as_a_number(tmp_path):
    two_groups = _promotion("90", _group("10", [_item(A, reward="3", price="3.00")]),
                            _group("9", [_item(A, reward="3", price="4.00")]))
    zero_first = _promotion("91", _group("1", [_item(B, reward="0", price="1.00")]),
                            _group("2", [_item(B, reward="3", price="4.50")]))
    _, rows = _run(tmp_path, LISTED, {"1": [two_groups, zero_first], "2": [two_groups, zero_first]})
    assert _price_on(rows[(SHELI, A)]) == [("90", "fixed_price", Decimal("4.00"), True, None, True)]   # group 9's
    # not the 0 link, which has no kind; its price is not read, since the 0 link asks for one first and the priced link
    # carries no rate to say what the next one costs (q101)
    assert _price_on(rows[(SHELI, B)]) == [("91", "fixed_price", None, False, "needs more than one item", True)]


def test_an_item_on_promotion_shows_a_wide_link_before_a_lower_group(tmp_path):
    """Task 6's review and the final review's finding 9: the item is on promotion by a wide kind link, so the struct
    shown is a wide one, though a link of a lower group, at some stores only, has a kind too: never "at some stores"
    beside a day counted as on promotion across the column."""
    stores = STORES + (_store("7", "1"),)                # Sheli's three counted stores
    both = _promotion("92", _group("1", [_item(A, reward="3", price="3.00")]),
                      _group("2", [_item(A, reward="3", price="4.00")]))
    wide_only = _promotion("92", _group("2", [_item(A, reward="3", price="4.00")]))
    _, rows = _run(tmp_path, {**LISTED, "7": [(A, "5.00")]}, {"1": [both], "2": [wide_only], "7": [wide_only]},
                   stores=stores)
    row = rows[(SHELI, A)]
    assert row["on_promotion"] is True
    assert _price_on(row) == [("92", "fixed_price", Decimal("4.00"), True, None, True)]   # group 2's, not group 1's


def test_an_items_promotions_are_listed_by_start_then_id_as_a_number(tmp_path):
    first = _one("200", _item(A, reward="3", price="4.20"), start="2026-11-01")
    hundred = _one("100", _item(A, reward="3", price="4.00"), start="2026-11-05")
    ninety_nine = _one("99", _item(A, reward="3", price="4.10"), start="2026-11-05")
    carried = [hundred, ninety_nine, first]
    _, rows = _run(tmp_path, LISTED, {"1": carried, "2": carried})
    assert [p["promotion_id"] for p in rows[(SHELI, A)]["promotions"]] == ["200", "99", "100"]
    struct = rows[(SHELI, A)]["promotions"][0]
    assert (struct["description"], struct["start"], struct["end"], struct["restrictions"], struct["programmes"],
            struct["min_spend"], struct["per"]) == ("מבצע לדוגמה 200", date(2026, 11, 1), date(2026, 11, 28), [], [],
                                                    None, "unit")


LONG = "1" + "0" * 4300   # a 4,301-digit id: past the 4,300 digits Python's int() reads from a text


def test_ids_of_any_length_order_as_numbers(tmp_path):
    """Promotion ids, group ids and store ids are published text: they order as numbers ("9" before "10", "009" before
    "9", the text breaking a tie), then any other text, however many digits they have."""
    promotions = [_one(promotion_id, _item(A, reward="3", price="4.00"))
                  for promotion_id in ("10", "A1", LONG, "9", "009")]
    two_groups = _promotion("95", _group(LONG, [_item(B, reward="3", price="3.00")]),
                            _group("9", [_item(B, reward="3", price="4.00")]))
    long_store = _store("2" + "0" * 4300, "6")   # on the list in Yesh Chesed's sub-chain: in no column
    report, rows = _run(tmp_path, LISTED, {"1": promotions + [two_groups], "2": promotions + [two_groups]},
                        stores=STORES + (long_store,))
    assert [p["promotion_id"] for p in rows[(SHELI, A)]["promotions"]] == ["009", "9", "10", LONG, "A1"]
    assert _price_on(rows[(SHELI, B)]) == [("95", "fixed_price", Decimal("4.00"), True, None, True)]   # group 9's
    assert report.outside == ["6", long_store.id]


def test_a_promotions_conditions_reach_its_struct(tmp_path):
    club = _promotion("110", _group(items=[_item(A, reward="3", price="4.00")], min_purchase="100"), club="1 - a club")
    _, rows = _run(tmp_path, LISTED, {"1": [club], "2": [club]})
    (struct,) = rows[(SHELI, A)]["promotions"]
    assert (struct["restrictions"], struct["programmes"], struct["min_spend"]) == (["club"], ["a club"],
                                                                                 Decimal("100.00"))


# A deal of two sides is not the price of one item (q101, docs/two-sided-deals.md): it is the whole deal's where the
# fields give it (docs/whole-deal.md), and not read where they do not

NEEDS_MORE = "needs more than one item"
ZEROS = "0" * 13     # the code a chain writes on the condition side of a minimum spend
CLUB = {"club": "1 - a club"}


def _sides(promotion_id, condition, priced, spend="", **more):
    """A promotion of two sides: `condition`, the items it asks for (`RewardType` 0), and `priced`, those it prices."""
    return _promotion(promotion_id, _group("1", condition, min_purchase=spend), _group("2", priced), **more)


def _buy(code=A, min_qty="1", price="", weighed="0"):
    return _item(code, reward="0", min_qty=min_qty, price=price, weighed=weighed)


def _half(code=A, price="2.50"):
    """The second at 50% off: a percent-off link for one item, at half the listed 5.00."""
    return _item(code, reward="2", rate="50.00", price=price)


def _full(code=A):
    """"1 + 1" written at the full price, the listed 5.00, with no rate: no field says what the second one costs."""
    return _item(code, reward="10", min_qty="1", price="5.00")


def _priced(row):
    """Each of the row's promotions: its price as each field holds it, whether it is valid, and why not."""
    return [(p["price"], p["price_exact"], p["low"], p["high"], p["valid"], p["why"]) for p in row["promotions"]]


UNREAD = (None, None, None, None, False, NEEDS_MORE)
HALF = (Decimal("2.50"), "5/2", Decimal("2.500"), Decimal("2.500"), True, None)
WHOLE = (Decimal("3.75"), "15/4", None, None, True, None)   # one at 5.00 and one at 2.50: 2 for 7.50


def _at_sheli(tmp_path, *promotions, priced=LISTED):
    return _run(tmp_path, priced, {"1": list(promotions), "2": list(promotions)})


def test_a_product_on_both_sides_of_a_deal_is_priced_as_the_whole_deal(tmp_path):
    """Carrefour's bedding, "the second at 50% off" (7290014637191, promotion 0011468930): the priced link's price is
    what the second one costs, so the entry's is the two's, each. Everything but the price and the quantity stays: the
    kind, the dates, the conditions, the stores."""
    report, rows = _at_sheli(tmp_path, _sides("150", [_buy()], [_half()], spend="30", **CLUB))
    row = rows[(SHELI, A)]
    assert _priced(row) == [WHOLE]
    (struct,) = row["promotions"]
    assert (struct["promotion_id"], struct["kind"], struct["buy"], struct["per"], struct["start"], struct["end"],
            struct["restrictions"], struct["programmes"], struct["min_spend"], struct["stores"], struct["wide"]) == (
        "150", "percent_off", Decimal("2.000"), "unit", date(2026, 11, 1), date(2026, 11, 28), ["club"], ["a club"],
        Decimal("30.00"), 2, True)
    assert row["on_promotion"] is True and row["listed"] == Decimal("5.00")
    assert (report.columns[SHELI].on_promotion, report.columns[SHELI].valid_deals) == (1, 1)
    assert deal_from_row(struct).price == Fraction(15, 4)


@pytest.mark.parametrize("asked, link, kind, buy", [
    ("3", _item(A, reward="1", min_qty="3", price="15.00"), "n_for_m", "3"),   # "3 + 1 free", at the price of three
    ("1", _full(), "n_for_m", "1"),                                            # "1+1" with the full price
    ("1", _item(A, reward="3", price="2.50"), "fixed_price", "1"),
], ids=["3 + 1 free", "1 + 1", "a fixed price"])
def test_every_form_of_a_two_sided_deal_with_no_rate_has_no_price(tmp_path, asked, link, kind, buy):
    _, rows = _at_sheli(tmp_path, _sides("151", [_buy(min_qty=asked)], [link]))
    row = rows[(SHELI, A)]
    assert _priced(row) == [UNREAD] and row["on_promotion"] is True
    assert (row["promotions"][0]["kind"], row["promotions"][0]["buy"]) == (kind, Decimal(buy))


def test_a_free_further_item_is_priced_as_the_whole_deal(tmp_path):
    """"1 + 1" written with a rate of 100 and 0.00 for the further item: two for the price of one."""
    _, rows = _at_sheli(tmp_path, _sides("151", [_buy()], [_item(A, reward="2", rate="100.00", price="0.00")]))
    row = rows[(SHELI, A)]
    assert _priced(row) == [(Decimal("2.50"), "5/2", None, None, True, None)] and row["on_promotion"] is True
    assert (row["promotions"][0]["kind"], row["promotions"][0]["buy"]) == ("percent_off", Decimal(2))


def test_a_further_item_on_an_n_for_m_link_is_priced_as_the_whole_deal(tmp_path):
    """The files' own form (docs/whole-deal.md, "The reading"): the link of the further item is of the "N for ₪M" kind,
    `RewardType` 10, asks for 1 and carries the rate and the further item's price."""
    link = _item(A, reward="10", min_qty="1", rate="50.00", price="2.50")
    _, rows = _at_sheli(tmp_path, _sides("177", [_buy()], [link]))
    row = rows[(SHELI, A)]
    assert _priced(row) == [WHOLE]
    assert (row["promotions"][0]["kind"], row["promotions"][0]["buy"]) == ("n_for_m", Decimal(2))


def test_a_two_sided_deal_to_come_is_still_said_to_start(tmp_path):
    later = _sides("152", [_buy()], [_half()], start="2026-11-09", end="2026-11-30")
    _, rows = _at_sheli(tmp_path, later)
    row = rows[(SHELI, A)]
    assert (row["next_start"], row["on_promotion"], _priced(row)) == (date(2026, 11, 9), False, [WHOLE])


def test_a_condition_on_another_product_takes_the_price_too(tmp_path):
    """"Buy B, get A for 2.50": A alone is not 2.50 either. B, on the condition side alone, has no kind, as before."""
    _, rows = _at_sheli(tmp_path, _sides("153", [_buy(B)], [_item(A, reward="3", price="2.50")]))
    assert _priced(rows[(SHELI, A)]) == [UNREAD]
    assert _priced(rows[(SHELI, B)]) == [(None, None, None, None, False, "no kind link")]
    assert (rows[(SHELI, A)]["on_promotion"], rows[(SHELI, B)]["on_promotion"]) == (True, False)


@pytest.mark.parametrize("code", [INTERNAL, "0" + INTERNAL, "ABC-1"])
def test_a_condition_under_a_chains_own_code_is_a_condition(tmp_path, code):
    # no product of the site's (P1), so no row of the links read for the items table: found before that test
    _, rows = _at_sheli(tmp_path, _sides("154", [_buy(code)], [_half()]))
    assert _priced(rows[(SHELI, A)]) == [UNREAD]


@pytest.mark.parametrize("zeros", [ZEROS, "0"])
def test_the_all_zero_code_is_a_minimum_spend_and_the_price_stands(tmp_path, zeros):
    """The files write a minimum spend as one all-zero code asking for 1, the amount on its group: no product."""
    report, rows = _at_sheli(tmp_path, _sides("155", [_buy(zeros)], [_half()], spend="100"))
    (struct,) = rows[(SHELI, A)]["promotions"]
    assert _priced(rows[(SHELI, A)]) == [HALF] and struct["min_spend"] == Decimal("100.00")
    assert report.columns[SHELI].valid_deals == 1


def test_a_product_beside_the_all_zero_code_is_still_a_condition(tmp_path):
    _, rows = _at_sheli(tmp_path, _sides("156", [_buy(ZEROS), _buy(B)], [_half()], spend="100"))
    assert _priced(rows[(SHELI, A)]) == [UNREAD]


TWO_AND_ONE = (Decimal("4.17"), "25/6", None, None, True, None)   # two at 5.00 and one at 2.50: 3 for 12.50


@pytest.mark.parametrize("asked, found, buy", [
    ("0.010", HALF, 1), ("0.99", HALF, 1), ("0", HALF, 1), ("1", WHOLE, 2), ("1.00", WHOLE, 2), ("2", TWO_AND_ONE, 3),
    ("", UNREAD, 1), ("-", UNREAD, 1), ("1E+5000", UNREAD, 1), ("1.5", UNREAD, 1),
    ("999999999", UNREAD, 1), ("9999999999", UNREAD, 1)])   # with one more, past the nine digits the table holds
def test_a_condition_asks_from_one_up_or_when_its_quantity_is_no_number(tmp_path, asked, found, buy):
    _, rows = _at_sheli(tmp_path, _sides("157", [_buy(min_qty=asked)], [_half()]))
    row = rows[(SHELI, A)]
    assert _priced(row) == [found] and row["promotions"][0]["buy"] == buy


def test_a_condition_too_large_for_the_table_stops_no_other_promotion(tmp_path):
    """Its own price is not read; the day's other promotions are, as is every other product's."""
    _, rows = _at_sheli(tmp_path, _sides("157", [_buy(min_qty="9999999999")], [_half()]),
                        _sides("171", [_buy(B)], [_half(B)]))
    assert _priced(rows[(SHELI, A)]) == [UNREAD] and _priced(rows[(SHELI, B)]) == [WHOLE]


@pytest.mark.parametrize("condition, found", [
    ([_buy(), _buy(B, "2")], UNREAD), ([_buy(), _buy(B, "0.010", weighed="1")], UNREAD),
    ([_buy(), _buy(INTERNAL, "2")], UNREAD), ([_buy(), _buy(B)], WHOLE), ([_buy(), _buy(B, "1.00")], WHOLE),
], ids=["1 or 2 of another", "1, or any weight of another", "1, or 2 under a chain's own code", "1 of either",
        "1 of either, written 1.00"])
def test_a_condition_side_that_asks_for_two_quantities_gives_no_whole_deal(tmp_path, condition, found):
    _, rows = _at_sheli(tmp_path, _sides("172", condition, [_half()]))
    assert _priced(rows[(SHELI, A)]) == [found]


def test_a_condition_side_in_two_groups_gives_no_whole_deal(tmp_path):
    """"Buy one of A and one of B, and the next A is at half": dearer than two of A. A minimum spend's all-zero code, in
    a group of its own, is no product to buy."""
    both = _promotion("173", _group("1", [_buy()]), _group("2", [_buy(B)]), _group("3", [_half()]))
    _, rows = _at_sheli(tmp_path / "both", both)
    assert _priced(rows[(SHELI, A)]) == [UNREAD]
    spend = _promotion("173", _group("1", [_buy(ZEROS)], min_purchase="100"), _group("2", [_buy()]),
                       _group("3", [_half()]))
    _, rows = _at_sheli(tmp_path / "spend", spend)
    assert _priced(rows[(SHELI, A)]) == [WHOLE]


def test_a_kilogram_price_with_a_limit_stays_a_kilograms_price(tmp_path):
    """Rami Levy's "schnitzel at 33.90, up to 3 kg": the condition side asks 0.010 kg, the chains' mark for any
    weight."""
    kilogram = _sides("158", [_buy(min_qty="0.010", weighed="1")],
                      [_item(A, reward="10", min_qty="0.010", price="33.90", weighed="1", figure="33.900")])
    _, rows = _at_sheli(tmp_path, kilogram, priced=_at(("1", "2"), (A, "39.90")))
    assert _priced(rows[(SHELI, A)]) == [(Decimal("33.90"), "339/10", None, None, True, None)]


def test_one_condition_of_several_is_enough(tmp_path):
    _, rows = _at_sheli(tmp_path, _sides("159", [_buy(B, "0.010", weighed="1"), _buy(C)], [_half()]))
    assert _priced(rows[(SHELI, A)]) == [UNREAD]


def test_a_store_type_whose_files_give_no_condition_side_reads_the_price(tmp_path):
    """One promotion, written with its condition side at Sheli's stores and without it at Deal's: each store type is
    read by its own files. One of Sheli's two stores writes the condition, half of those listing the product: enough
    for the whole deal."""
    both, priced_only = _sides("160", [_buy()], [_half()]), _promotion("160", _group("2", [_half()]))
    _, rows = _run(tmp_path, LISTED, {"1": [both], "2": [priced_only], "3": [priced_only], "4": [priced_only]})
    assert _priced(rows[(SHELI, A)]) == [WHOLE] and _priced(rows[(DEAL, A)]) == [HALF]


def test_one_store_of_three_writing_the_condition_takes_the_price_and_gives_none(tmp_path):
    """Shufersal's "1+1" on candles (promotion 4673299, November 2026): the condition side in the files of fewer than
    half a store type's stores, the priced link in most of them. One store writing the condition is enough to say the
    price is not one item's, and too few for the whole deal."""
    stores = STORES + (_store("7", "1"),)                # Sheli's three counted stores
    both, priced_only = _sides("169", [_buy()], [_half()]), _promotion("169", _group("2", [_half()]))
    _, rows = _run(tmp_path, {**LISTED, "7": [(A, "5.00")]}, {"1": [both], "2": [priced_only], "7": [priced_only]},
                   stores=stores)
    row = rows[(SHELI, A)]
    assert _priced(row) == [UNREAD]
    assert (row["promotions"][0]["wide"], row["promotions"][0]["stores"], row["on_promotion"]) == (True, 3, True)


def test_the_conditions_stores_are_held_to_those_listing_the_product(tmp_path):
    """Two of Sheli's three stores list the product: one of the two writing its condition side is half of them, and
    fewer than half of all three."""
    stores = STORES + (_store("7", "1"),)
    both, priced_only = _sides("174", [_buy()], [_half()]), _promotion("174", _group("2", [_half()]))
    _, rows = _run(tmp_path, {**LISTED, "7": [(B, "5.00")]}, {"1": [both], "2": [priced_only], "7": []}, stores=stores)
    assert rows[(SHELI, A)]["listing"] == 2 and _priced(rows[(SHELI, A)]) == [WHOLE]


def test_a_two_sided_deal_at_some_stores_has_no_price_either(tmp_path):
    """Its entry is in the fold-out, "at some stores": never with the price of the second item."""
    stores = STORES + (_store("7", "1"),)                # one of Sheli's three counted stores carries it
    _, rows = _run(tmp_path, {**LISTED, "7": [(A, "5.00")]},
                   {"1": [_sides("170", [_buy()], [_half()])], "2": [], "7": []}, stores=stores)
    row = rows[(SHELI, A)]
    assert _priced(row) == [UNREAD]
    (struct,) = row["promotions"]
    assert (struct["wide"], struct["kind"], row["on_promotion"]) == (False, "percent_off", False)


def test_another_promotion_on_the_product_keeps_its_price(tmp_path):
    plain = _one("162", _item(A, reward="3", price="4.00"))
    report, rows = _at_sheli(tmp_path, _sides("161", [_buy()], [_full()]), plain)
    row = rows[(SHELI, A)]
    assert [(p["promotion_id"], p["price"], p["valid"], p["why"]) for p in row["promotions"]] == [
        ("161", None, False, NEEDS_MORE), ("162", Decimal("4.00"), True, None)]
    assert report.columns[SHELI].valid_deals == 1


def test_a_percent_off_link_that_asks_for_two_has_no_price(tmp_path):
    """Rami Levy's "the second at half" with no condition side (8410376044393, promotion 0001424319): the rule's second
    test, at the stores' own prices too."""
    two = _one("163", _item(A, reward="2", min_qty="2", rate="50.00", price="2.50"))
    one = _one("164", _item(B, reward="2", min_qty="1.00", rate="50.00", price="2.50"))
    _, rows = _at_sheli(tmp_path, two, one)
    assert _priced(rows[(SHELI, A)]) == [UNREAD] and _priced(rows[(SHELI, B)]) == [HALF]
    assert rows[(SHELI, A)]["on_promotion"] is True


def test_a_quantity_the_table_cannot_hold_still_stops_a_two_sided_deal(tmp_path):
    with pytest.raises(PromotionFormatChanged, match=r"MinQty '1\.2345'"):
        _at_sheli(tmp_path, _sides("165", [_buy()], [_item(A, reward="1", min_qty="1.2345", price="3.00")]))


def _read_back(tables, day, column, code):
    """The product's verdict on `day` as the site run reads it, from the items tables: the verdict and its pair."""
    history = load(tables, day, [SLUG])
    pair = next(pair for pair in history.pairs() if (pair.column, pair.code) == (column, code))
    return verdict(pair, column, history.column_days, day), pair, history


def _copied(tables, days):
    """The items table of DAY, with its report, as each of `days`' too."""
    here = items_path(tables, SLUG, DAY).parent
    for day in days:
        shutil.copytree(here, items_path(tables, SLUG, day).parent)


def test_a_two_sided_deal_not_read_through_the_verdict(tmp_path):
    """With no edit of its own past the items table: no price today and no verdict, in neither count of the headline;
    each past day of the deal a sale day of unknown price; and a second promotion that counts is judged."""
    plain = _one("167", _item(B, reward="3", price="3.00"))
    _at_sheli(tmp_path, _sides("166", [_buy(), _buy(B)], [_full(), _full(B)]), plain)
    tables = tmp_path / "tables"
    _copied(tables, [DAY + timedelta(days=n) for n in range(1, 21)])
    last = DAY + timedelta(days=20)
    found, pair, history = _read_back(tables, last, SHELI, A)
    assert (found.call, found.today_price, found.struct, found.on_sale_today) == ("price_unread", None, None, True)
    assert [(day.price, day.on_sale) for day in found.days] == [(None, True)] * 20
    assert passes_bar(pair, history.column_days, last)
    assert not checked(found, pair, history.column_days, last)
    assert not counted_deal(found, pair, history.column_days, last)
    other, pair, history = _read_back(tables, last, SHELI, B)
    assert (other.today_price, other.struct["promotion_id"]) == (Decimal("3.00"), "167")
    assert checked(other, pair, history.column_days, last)


def test_a_whole_deal_through_the_verdict(tmp_path):
    """With no edit of its own past the items table: on its first day, after 20 at the listed 5.00, "the second at 50%
    off" is judged at its price each, a deal in both counts of the headline; beside a plain 3.00, the cheaper one is."""
    plain = _one("176", _item(B, reward="3", price="3.00"))
    _at_sheli(tmp_path / "on", _sides("175", [_buy(), _buy(B)], [_half(), _half(B)]), plain)
    _at_sheli(tmp_path / "off")
    tables, last = tmp_path / "off" / "tables", DAY + timedelta(days=20)
    _copied(tables, [DAY + timedelta(days=n) for n in range(1, 20)])
    shutil.copytree(items_path(tmp_path / "on" / "tables", SLUG, DAY).parent, items_path(tables, SLUG, last).parent)
    found, pair, history = _read_back(tables, last, SHELI, A)
    assert (found.call, found.today_price, found.struct["promotion_id"], found.struct["buy"], found.usual,
            found.saving) == ("deal", Decimal("3.75"), "175", Decimal(2), Decimal("5.00"), Decimal("1.25"))
    assert checked(found, pair, history.column_days, last) and counted_deal(found, pair, history.column_days, last)
    other, _, _ = _read_back(tables, last, SHELI, B)
    assert (other.today_price, other.struct["promotion_id"]) == (Decimal("3.00"), "176")


def test_the_forecasts_and_their_outcomes_are_the_same_with_and_without_the_rule(tmp_path, monkeypatch):
    """No forecast reads a price: the day's forecasts file is the same bytes, and a frozen day scores the same, whether
    a two-sided deal's price is read or not. A is on the deal on some days, B never; the deal's days are the table with
    it, the others the table without it."""
    deal_ = _sides("168", [_buy()], [_half()])
    files, outcomes, prices = [], [], []
    for ruled in (True, False):
        if not ruled:
            monkeypatch.setattr(items_module, "_needing_more", lambda con, path: {})
        root = tmp_path / ("with" if ruled else "without")
        _at_sheli(root / "on", deal_)
        _run(root / "off", LISTED, {"1": [], "2": []})
        tables, last = root / "tables", DAY + timedelta(days=59)
        for n in range(60):
            kind = "on" if n % 12 < 4 and n < 55 else "off"
            here = items_path(root / kind / "tables", SLUG, DAY).parent
            shutil.copytree(here, items_path(tables, SLUG, DAY + timedelta(days=n)).parent)
        history = load(tables, last, [SLUG])
        files.append(forecasts_csv(forecasts(history, last), "0123456789ab"))
        pair = next(pair for pair in history.pairs(every_day=True) if (pair.column, pair.code) == (SHELI, A))
        outcomes.append([outcome(pair, history.column_days, DAY + timedelta(days=n)) for n in range(46)])
        prices.append([point.day_price for point in pair.points.values()])
    assert files[0] == files[1] and gzip.decompress(files[0]).count(b"\n") > 1
    assert outcomes[0] == outcomes[1] and {"168"} <= {found.promotion_id for found in outcomes[0]}
    assert prices[0] != prices[1]                                     # the rule does move the day's prices


# The reader's input (the design's "What the site needs from the reader"; the second pre-flight's S9)

def test_texts_carry_every_input_field_and_the_listed_prices(tmp_path):
    groups = (_group("1", [_item(A, reward="3", price="4.00"), _item(B, reward="3", price="4.00")]),
              _group("2", [], min_purchase="100"))
    text = _promotion("120", *groups)
    other_text = _promotion("120", *groups, description="מבצע אחר")   # the same promotion, another description
    priced = {**_at(("1", "2"), (A, "5.00"), (B, "6.00")), **_at(("3", "4"), (A, "4.00"))}
    report, _ = _run(tmp_path, priced, {"1": [text], "2": [text], "3": [text], "4": [other_text]})
    texts = _read(texts_path(tmp_path / "tables", SLUG, DAY), "promotion_id, description")
    assert report.texts == 2 == len(texts)
    first = next(t for t in texts if t["description"] == "מבצע לדוגמה 120")
    assert (first["chain"], first["promotion_id"], first["start_at"], first["end_at"], first["update_time"],
            first["stores"]) == (SLUG, "120", "2026-11-01T00:00:00.000", "2026-11-28T23:59:00.000",
                                 "2026-10-26T00:00:00.000", 3)
    fields = json.loads(first["fields"])
    assert list(fields) == ["promotion", "groups"]
    assert fields["promotion"]["PromotionID"] == "120" and "Groups" not in fields["promotion"]
    assert [(g["group"]["GroupID"], [item["ItemCode"] for item in g["items"]]) for g in fields["groups"]] == [
        ("1", [A, B]), ("2", [])]
    assert fields["groups"][1]["group"]["MinPurchaseAmount"] == "100"
    listed = json.loads(first["listed"])
    assert listed == {DEAL: {A: "4.00"}, SHELI: {A: "5.00", B: "6.00"}}   # by column, then code; B unlisted at Deal
    assert (list(listed), list(listed[SHELI])) == ([DEAL, SHELI], [A, B])
    second = next(t for t in texts if t["description"] == "מבצע אחר")
    assert (second["stores"], json.loads(second["listed"])) == (1, {DEAL: {A: "4.00"}})   # store 4, a Deal store


def test_the_report_is_written_beside_the_table(tmp_path):
    fixed = _one("130", _item(A, reward="3", price="4.00"))
    later = _one("131", _item(B, reward="3", price="4.00"), start="2026-11-09")   # valid, but not on the day
    report, _ = _run(tmp_path, {**_at(("1", "2"), (A, "5.00"), (B, "5.00")), "3": [(A, "4.00")]},
                     {"1": [fixed, later], "2": [fixed, later]})
    written = json.loads((items_path(tmp_path / "tables", SLUG, DAY).parent / "report.json").read_text())
    assert written == json.loads(json.dumps(asdict(report)))
    sheli = report.columns[SHELI]
    assert (sheli.items, sheli.wide, sheli.on_promotion, sheli.valid_deals, sheli.under_floor) == (2, 2, 1, 1, True)
    assert (report.slug, report.day, report.promotions_error, report.texts) == (SLUG, "2026-11-07", None, 2)
    assert report.promotions["files"] == [_name("1"), _name("2")] and "texts" not in report.promotions


def test_a_whole_chain_is_never_under_the_floor(tmp_path):
    data = golden_tree(tmp_path)
    raw, tables = data / "raw", data / "tables"
    extract(raw, "osherad", GOLDEN_DAY, tables)
    stores, _ = chain_stores(raw, "osherad", GOLDEN_DAY)
    report = write_items(tables, "osherad", GOLDEN_DAY, stores, included(stores, "osherad"), frozenset(), None, None)
    assert report.columns["osherad"].under_floor is False


# basket.rules read through another view, for every code (the second pre-flight's S3)

def test_chain_prices_and_sizes_read_the_view_named_for_every_code(tmp_path):
    with duckdb.connect() as con:
        con.execute("CREATE VIEW other AS SELECT * FROM (VALUES ('x', '8', '1', 2.00::DECIMAL(12,2), '1', 'ליטר'), "
                    "('x', '8', '2', 3.00::DECIMAL(12,2), '1', 'ליטר'), ('x', '9', '1', 1.00::DECIMAL(12,2), '', '')) "
                    "t(chain, code_norm, store, price, quantity, unit)")
        every = chain_prices(con, None, rows="other")
        some = chain_prices(con, ["8"], rows="other")
        sizes = chain_sizes(con, None, rows="other")
        sized = chain_sizes(con, ["9"], rows="other")
    assert {key: (price.median, price.listing) for key, price in every.items()} == {
        ("x", "8"): (Decimal("2.50"), 2), ("x", "9"): (Decimal("1.00"), 1)}
    assert list(some) == [("x", "8")]
    assert sizes == {("x", "8"): Size(Decimal(1000), "gml"), ("x", "9"): None} and sized == {("x", "9"): None}
