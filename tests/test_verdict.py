"""The verdict's rules, S0 to S9, and the front list (`shopper.verdict`; docs/store-first.md, "The rules"; the plan's
Task 1 and its "Where the design leaves room"; S9, the stricter deal row, docs/honest-verdicts.md, section 4, q79).

The pairs and column-days are built by hand, as tests/test_measures.py builds them, with promotion structs as
`shopper.items` writes them and `shopper.history` reads them back (dates and Decimals); the windows are
`shopper.history`'s and `shopper.measures`', tested there. Every figure is synthetic, the barcode included."""
import random
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest

import shopper_random
from basket.record import money
from basket.rules import covers
from shopper.deals import to_agora
from shopper.history import READ_DAYS, ColumnDay, Pair, Point
from shopper.measures import promotion_points
from shopper.verdict import (CALLS, DEAL_MIN, FAILS_S9, NO_DEAL_CALLS, Day, DealRow, Verdict, before_this_sale,
                             checked, column_days_tracked, counted_deal, counts_today, extremes, front_list,
                             on_list, passes_bar, tracked, usual_price, verdict)

DAY = date(2026, 11, 20)
COLUMN = "shufersal-deal"
CODE = "2000000000046"   # a synthetic GS1 code
D = Decimal


def back(n: int) -> date:
    return DAY - timedelta(days=n)


def _struct(price: str | Fraction | None = "4.20", *, wide: bool = True, valid: bool = True, kind: str | None = "3",
            start: date = back(60), end: date = DAY + timedelta(days=7), buy: str = "1.000", restrictions=(),
            promotion_id: str = "1") -> dict:
    """A promotion struct as the items table holds it, read back: a fixed price of `price` unless said."""
    exact = None if price is None else Fraction(price)
    return {"promotion_id": promotion_id, "description": "מבצע בדיקה", "start": start, "end": end, "kind": kind,
            "buy": D(buy), "price": None if exact is None else to_agora(exact),
            "price_exact": None if exact is None else str(exact), "per": "unit", "low": None, "high": None,
            "valid": valid, "why": None if valid else "not below twice the listed price",
            "restrictions": list(restrictions), "programmes": [], "min_spend": None, "stores": 4, "wide": wide}


def _point(day: date, listed: str = "5.00", *structs: dict, on_promotion: bool | None = None,
           unread: bool = False) -> Point:
    """A point on `day`; on promotion when a struct is wide, has a kind and runs that day, as the items table says,
    unless `on_promotion` says otherwise; `unread` as on a day whose promotions were not read (None, no struct)."""
    if unread:
        on_promotion, structs = None, ()
    elif on_promotion is None:
        on_promotion = any(found["wide"] and found["kind"] is not None and found["start"] <= day <= found["end"]
                           for found in structs)
    return shopper_random.priced(Point(day=day, listed=D(listed), low=D(listed), high=D(listed), listing=4, wide=True,
                                       on_promotion=on_promotion, next_start=None, promotions=tuple(structs),
                                       day_price=None))


def _shelf(n: int, listed: str = "5.00") -> Point:
    """n days back, at the listed price, no promotion."""
    return _point(back(n), listed)


def _sale(n: int, price: str, listed: str = "5.00") -> Point:
    """n days back, on a promotion that counts at `price`."""
    return _point(back(n), listed, _struct(price))


def _unknown(n: int, listed: str = "5.00") -> Point:
    """n days back, a sale day of unknown price: on promotion, its only struct's price not valid."""
    return _point(back(n), listed, _struct("13", valid=False))


def _today(listed: str = "5.00", *structs: dict, **kwargs) -> Point:
    return _point(DAY, listed, *structs, **kwargs)


def _narrow(point: Point, listing: int = 1) -> Point:
    """`point` listed at `listing` of the column's 4 stores with a price file (`_column_days`), wide as B6 gives it
    (`basket.rules.covers`, which the items table uses)."""
    return replace(point, listing=listing, wide=covers(listing, 4))


def _pair(points) -> Pair:
    return Pair(column=COLUMN, code=CODE, points={point.day: point for point in points})


def _column_days(holes=(), promo_holes=(), missing=(), first: int = READ_DAYS) -> dict[tuple[str, date], ColumnDay]:
    """The column's days from `first` (90) days back to the day, each a record with its promotions read unless it is a
    price hole (1 of 4 stores with a file), a promotion hole (1 of 4 with a promotion file) or its chain's table is
    missing."""
    found = {}
    for n in range(first, -1, -1):
        day = back(n)
        present = day not in missing
        with_file = 0 if not present else 1 if day in holes else 4
        promo_hole = day in promo_holes or not present
        found[(COLUMN, day)] = ColumnDay(column=COLUMN, slug="shufersal", day=day, present=present,
                                         hole=day in holes or not present, promo_hole=promo_hole,
                                         promotions_error=None, included=4 if present else 0, with_file=with_file,
                                         counted=with_file, promo_files=1 if promo_hole and present else with_file)
    return found


def _judge(points, **days) -> Verdict:
    return verdict(_pair(points), COLUMN, _column_days(**days), DAY)


def _history(n: int = 30, listed: str = "5.00") -> list[Point]:
    """The n days before the day at the listed price, no promotion."""
    return [_shelf(back_n, listed) for back_n in range(1, n + 1)]


# ---- S0 and S1 ----

def test_a_tracked_day_has_prices_and_promotions_read():
    """S0, per product: a day counts when the column's prices and promotions were read and the product is listed."""
    points = [_shelf(n) for n in range(1, READ_DAYS + 1) if n != 40]          # not listed 40 days back
    column_days = _column_days(holes={back(10)}, promo_holes={back(20)}, missing={back(30)})
    found = tracked(_pair(points), column_days, DAY)
    assert [day.day for day in found] == [back(n) for n in range(READ_DAYS, 0, -1) if n not in (10, 20, 30, 40)]
    assert {(day.price, day.on_sale) for day in found} == {(D("5.00"), False)}
    # today and a day before the 90 are never tracked
    older = _pair([_shelf(READ_DAYS + 1), _today()])
    assert tracked(older, _column_days(first=READ_DAYS + 1), DAY) == ()


def test_a_tracked_day_takes_its_points_day_price():
    """S1: a tracked day's price is its point's `day_price`, as the history's query worked it out; the verdict works
    nothing out. The points carry no promotions, so none of these prices could come from them, and today's own price
    is no tracked day's."""
    def made(day: date, day_price: str | None, on_promotion: bool) -> Point:
        return Point(day=day, listed=D("5.00"), low=D("5.00"), high=D("5.00"), listing=4, wide=True,
                     on_promotion=on_promotion, next_start=None, promotions=(),
                     day_price=None if day_price is None else D(day_price))

    pair = _pair([made(back(2), "4.20", True), made(back(1), "3.90", False), made(back(3), None, True),
                  made(DAY, "6.00", False)])
    assert tracked(pair, _column_days(), DAY) == (Day(back(3), None, True), Day(back(2), D("4.20"), True),
                                                  Day(back(1), D("3.90"), False))


def test_counts_today_is_wide_valid_with_a_kind_and_running():
    assert counts_today(_struct(), DAY)
    assert counts_today(_struct(start=DAY, end=DAY), DAY)
    for struct in (_struct(wide=False), _struct(valid=False), _struct(kind=None), _struct(end=back(1)),
                   _struct(start=DAY + timedelta(days=1))):
        assert not counts_today(struct, DAY), struct


def test_counts_today_is_the_filter_the_history_query_states():
    """S3's filter is stated twice: `counts_today` for today's price, and the history's query for each row's day price.
    The query is tested clause by clause against the rule as it stood (`shopper_random.counts_before`). This test holds
    `counts_today` to that same rule, so a change to one copy alone fails a test. Over random promotions, on the days
    around each one's start and end."""
    rng = random.Random(59)
    seen = set()
    for _ in range(400):
        struct = shopper_random.promotion(rng, DAY)
        for edge in (struct["start"], struct["end"]):
            for day in (edge - timedelta(days=1), edge, edge + timedelta(days=1)):
                found = counts_today(struct, day)
                assert found == shopper_random.counts_before(struct, day), (struct, day)
                seen.add(found)
    assert seen == {True, False}


def test_a_sale_day_of_unknown_price_has_no_day_price_and_is_on_sale():
    """S1 and S7: on promotion with no price that counts is a sale day of unknown price."""
    found = tracked(_pair([_unknown(1)]), _column_days(), DAY)
    assert found == (Day(day=back(1), price=None, on_sale=True),)
    assert tracked(_pair([_sale(1, "4.00")]), _column_days(), DAY) == (
        Day(day=back(1), price=D("4.00"), on_sale=True),)


# ---- S2 ----

def test_the_usual_price_is_the_higher_middle():
    assert usual_price([D("3"), D("1"), D("2")]) == D("2")
    assert usual_price([D("1"), D("2"), D("3"), D("4")]) == D("3")
    assert usual_price([D("7.90")] * 13 + [D("9.90")] * 13) == D("9.90")
    assert usual_price([D("9.90")] * 13 + [D("7.90")] * 13) == D("9.90")       # sorted first
    assert usual_price([D("4.00")]) == D("4.00")


def test_unknown_price_days_never_push_the_usual_price_up():
    """Call 9: the unknown-price sale days have no day price, so they never stand in at the listed price."""
    points = [*(_sale(n, "4.00", listed="6.00") for n in range(1, 11)), *(_unknown(n, "6.00") for n in range(11, 19)),
              *(_shelf(n, "6.00") for n in range(19, 28)), _today("6.00", _struct("3.00"))]
    found = _judge(points)
    assert (found.call, found.usual, found.saving, len(found.priced), len(found.days)) == (
        "deal", D("4.00"), D("1.00"), 19, 27)
    assert sum(day.on_sale for day in found.days) == 18


# ---- S3 and S4 ----

def test_todays_price_is_the_lowest_counting_deal_club_only_included():
    found = _judge([*_history(), _today("5.00", _struct("4.20"), _struct("3.90", restrictions=["club"]))])
    assert (found.today_price, found.struct["restrictions"], found.counting) == (D("3.90"), ["club"], True)
    # a tie goes to the first struct; the lowest is the lowest exact price, not the first of those shown the same
    tie = _judge([*_history(), _today("5.00", _struct("3.90", restrictions=["club"]), _struct("3.90"))])
    assert tie.struct["restrictions"] == ["club"]
    exact = _judge([*_history(), _today("5.00", _struct("3.334", promotion_id="1"),
                                        _struct(Fraction(10, 3), promotion_id="2"))])
    assert (exact.struct["promotion_id"], exact.today_price) == ("2", D("3.33"))
    # a counting deal above the listed price is still today's price, and S9 makes it a NO DEAL
    above = _judge([*_history(), _today("5.00", _struct("5.50"))])
    assert (above.call, above.today_price, above.saving) == ("same_price", D("5.50"), None)


def _against(usual: str, deal: str | Fraction) -> Verdict:
    return _judge([*_history(listed=usual), _today(usual, _struct(deal))])


def test_deal_from_one_shekel_on_figures_as_shown():
    """S4 and call 13 (Review Focus 3): the saving compares as shown, to the agora."""
    found = _against("5.00", "4.00")
    assert (found.call, found.usual, found.today_price, found.saving) == ("deal", D("5.00"), D("4.00"), D("1.00"))
    found = _against("5.00", "4.01")
    assert (found.call, found.saving) == ("no_deal", D("0.99"))
    # "3 for ₪10.00" shows ₪3.33: ₪1.00 off a usual ₪4.33 as shown, though the exact saving is ₪0.9966...
    found = _against("4.33", Fraction(10, 3))
    assert (found.call, found.today_price, found.saving) == ("deal", D("3.33"), D("1.00"))
    assert str(found.saving) == "1.00" and DEAL_MIN == D("1.00")


def test_the_shades():
    """S5, a deal's only: ₪1.00 to ₪2.99, ₪3.00 to ₪4.99, ₪5.00 or more."""
    for saving, shade in (("1.00", "deal-1"), ("2.99", "deal-1"), ("3.00", "deal-2"), ("4.99", "deal-2"),
                          ("5.00", "deal-3"), ("19.90", "deal-3")):
        found = _against("25.00", str(D("25.00") - D(saving)))
        assert (found.call, found.saving, found.shade) == ("deal", D(saving), shade)
    found = _against("5.00", "4.50")
    assert (found.call, found.shade) == ("no_deal", None)
    assert _judge([*_history(), _today()]).shade is None


# ---- the calls without a verdict, in the plan's order ----

def _cases():
    sale = _struct("3.00")
    return {
        "too_few": ([*_history(), _today("5.00", sale)], {"holes": {DAY}}),
        "not_sold": (_history(), {}),
        "unread_today": ([*_history(), _today("5.00", sale)], {"promo_holes": {DAY}}),
        "no_sale": ([*_history(), _today()], {}),
        "some_stores": ([*_history(), _today("5.00", _struct("3.00", wide=False))], {}),
        "price_unread": ([*_history(), _today("5.00", _struct("13", valid=False))], {}),
        "few_stores": ([*_history(), _narrow(_today("5.00", sale))], {}),
        "same_price": ([*_history(), _today("5.00", _struct("5.00"))], {}),
        "new": ([_today("5.00", sale)], {}),
        "no_history": ([*(_point(back(n), unread=True) for n in range(1, 6)), _today("5.00", sale)],
                       {"promo_holes": {back(n) for n in range(1, 6)}}),
        "mostly_unknown": ([*(_unknown(n) for n in range(1, 15)), *(_shelf(n) for n in range(15, 28)),
                            _today("5.00", sale)], {}),
        "13 of 27": ([*(_unknown(n) for n in range(1, 14)), *(_shelf(n) for n in range(14, 28)),
                      _today("5.00", sale)], {}),
        "13 of 26": ([*(_unknown(n) for n in range(1, 14)), *(_shelf(n) for n in range(14, 27)),
                      _today("5.00", sale)], {}),
    }


@pytest.mark.parametrize("case, expected", [
    ("too_few", ("too_few", None)), ("not_sold", ("not_sold", None)), ("unread_today", ("unread_today", None)),
    ("no_sale", ("no_sale", None)), ("some_stores", ("some_stores", None)), ("price_unread", ("price_unread", None)),
    ("few_stores", ("few_stores", None)), ("same_price", ("same_price", None)), ("new", ("new", None)),
    ("no_history", ("no_history", None)), ("mostly_unknown", ("mostly_unknown", None)),
    ("13 of 27", ("deal", 14)), ("13 of 26", ("deal", 13))])
def test_each_no_verdict_call(case, expected):
    """Review Focus 2: today unreadable, or nothing to judge, gives no verdict; 13 unknown days of 27 or of 26 are not
    more than half, so they are judged on the priced days."""
    points, days = _cases()[case]
    found = _judge(points, **days)
    assert found.call in CALLS
    if expected[1] is None:
        assert (found.call, found.usual, found.saving, found.shade) == (expected[0], None, None, None)
    else:
        assert (found.call, len(found.priced), found.usual, found.saving) == (expected[0], expected[1], D("5.00"),
                                                                            D("2.00"))


def test_the_calls_before_todays_promotions_know_no_price_today():
    """too_few, not_sold and unread_today: no struct, no today's price, no last this low, no last sale."""
    for case in ("too_few", "not_sold", "unread_today"):
        points, days = _cases()[case]
        found = _judge(points, **days)
        assert (found.struct, found.today_price, found.last_low, found.last_sale, found.on_sale_today,
                found.counting) == (None, None, None, None, False, False), case
        assert len(found.days) == 30
    assert verdict(None, COLUMN, _column_days(), DAY) == Verdict(
        column=COLUMN, call="not_sold", days=(), today_price=None, struct=None, usual=None, saving=None, last_low=None,
        last_sale=None, on_sale_today=False)
    assert verdict(None, COLUMN, _column_days(holes={DAY}), DAY).call == "too_few"


def test_a_point_today_without_a_listed_price_is_not_sold():
    point = Point(day=DAY, listed=None, low=None, high=None, listing=0, wide=False, on_promotion=False, next_start=None,
                  promotions=(), day_price=None)
    assert _judge([*_history(), point]).call == "not_sold"


def test_no_sale_and_some_stores_take_the_listed_price():
    """S6's today with no promotion counting and none listed across the column running: the listed price."""
    for case in ("no_sale", "some_stores"):
        points, days = _cases()[case]
        found = _judge(points, **days)
        assert (found.today_price, found.struct, found.counting) == (D("5.00"), None, False), case
        assert found.last_low.day == back(1), case
    assert _judge(*_cases()["some_stores"][:1]).on_sale_today is False


def test_an_unread_sale_price_gives_no_price_today():
    """price_unread (the owner, 2026-11-11): a sale listed across the column runs today with its price not read, so
    there is no today's price, never the listed price, and no last this low; today is on sale all the same, so S7
    counts it, and a run reaching yesterday is this sale, the last sale the one before it."""
    found = _judge(*_cases()["price_unread"][:1])
    assert (found.call, found.today_price, found.struct, found.counting, found.last_low, found.on_sale_today) == (
        "price_unread", None, None, False, None, True)
    points = [*_history(), *(_sale(n, "4.00") for n in (10, 9, 8)), *(_sale(n, "3.50") for n in (2, 1)),
              _today("5.00", _struct("13", valid=False))]
    running = _judge(points)
    assert (running.call, running.today_price, running.last_low) == ("price_unread", None, None)
    assert (running.on_sale_today, running.last_sale.day, running.last_sale.price) == (True, back(8), D("4.00"))


def test_a_wide_promotion_of_unknown_price_comes_before_one_at_some_stores():
    found = _judge([*_history(), _today("5.00", _struct("3.00", wide=False), _struct("13", valid=False))])
    assert found.call == "price_unread"


# ---- S9: a sale that is judged (q79) ----

def test_a_product_at_fewer_than_half_the_stores_is_not_judged():
    """S9, test 1: a promotion counts today (wide, valid, running), but the product's own row is not wide, 1 of the 4
    stores with a price file listing it: few_stores, a NO DEAL, never a deal, however much it takes off, carrying the
    two counts its reason names (1 of 4). Exactly half, 2 of 4, is wide (B6), and judged by its saving."""
    assert (covers(1, 4), covers(2, 4)) == (False, True)
    narrow = _judge([*_history(), _narrow(_today("5.00", _struct("3.00")))])
    assert (narrow.call, narrow.usual, narrow.saving, narrow.shade) == ("few_stores", None, None, None)
    assert narrow.sold_at == (1, 4) and narrow.call in NO_DEAL_CALLS
    half = _judge([*_history(), _narrow(_today("5.00", _struct("3.00")), listing=2)])
    assert (half.call, half.usual, half.saving, half.sold_at) == ("deal", D("5.00"), D("2.00"), None)


def test_the_few_stores_counts_are_the_points_listing_and_the_days_stores_with_a_file():
    """S9's reason counts as the fold-out's "1 of 4 list it" does (q79, the owner's ruling): the stores listing the
    product today (`Point.listing`), of the column's stores with a price file that day (`ColumnDay.with_file`), never
    its included stores nor its counted ones, which differ here; no other call carries them."""
    days = _column_days()
    days[(COLUMN, DAY)] = replace(days[(COLUMN, DAY)], included=9, with_file=4, counted=3)
    narrow = verdict(_pair([*_history(), _narrow(_today("5.00", _struct("3.00")))]), COLUMN, days, DAY)
    assert (narrow.call, narrow.sold_at) == ("few_stores", (1, 4))
    level = verdict(_pair([*_history(), _today("5.00", _struct("5.00"))]), COLUMN, days, DAY)
    assert (level.call, level.sold_at) == ("same_price", None)
    for call in ("deal", "no_deal", "no_sale", "new", "too_few", "not_sold"):
        points, more = (_cases()[call] if call in _cases() else
                        ([*_history(), _today("5.00", _struct("3.00" if call == "deal" else "4.50"))], {}))
        found = _judge(points, **more)
        assert (found.call, found.sold_at) == (call, None)


@pytest.mark.parametrize("listed, deal, call", [
    ("5.00", "5.00", "same_price"),                    # a sale at the listed price takes nothing off
    ("5.00", "5.50", "same_price"),                    # nor does one above it
    ("5.00", "4.99", "no_deal"),                       # one agora under is lower: judged
    ("5.00", Fraction("4.996"), "same_price"),         # shown ₪5.00: the figure shown, not the exact ₪4.996
    ("5.004", "5.00", "same_price"),                   # the listed price shown ₪5.00, not the exact ₪5.004
    ("5.005", "5.00", "no_deal"),                      # the listed price shown ₪5.01, half up: ₪5.00 is lower
])
def test_a_sale_that_takes_nothing_off_todays_price_is_not_judged(listed, deal, call):
    """S9, test 2: today's price (S3's, as shown) must be below today's listed price as shown (`money`); equal is not
    lower. The history is at the listed price as shown, so a judged sale here is no deal."""
    found = _judge([*_history(listed=money(D(listed))), _today(listed, _struct(deal))])
    assert found.call == call, (listed, deal)
    assert found.today_price == to_agora(Fraction(deal))


def test_the_calls_s9_does_not_judge_keep_todays_price_and_nothing_else():
    """S9: few_stores and same_price keep today's price, the promotion judged, S6 and S7, as new does, and have no
    usual price and no saving; each is a NO DEAL like any other (the owner's ruling after the build, q79): checked (M)
    once it passes the bar, never a counted deal (N) and never listed."""
    sales = [_sale(n, "4.50") for n in (3, 2, 1)]
    narrow = _judge([*_history(), *sales, _narrow(_today("5.00", _struct("4.50", restrictions=["club"])))])
    level = _judge([*_history(), *sales, _today("5.00", _struct("5.00", restrictions=["club"]))])
    # last this low over the days before this sale (q78): none at or below ₪4.50 there, and 4 back at ₪5.00
    for found, call, price, low in ((narrow, "few_stores", D("4.50"), None),
                                    (level, "same_price", D("5.00"), Day(back(4), D("5.00"), False))):
        assert (found.call, found.today_price, found.struct["restrictions"], found.counting) == (
            call, price, ["club"], True)
        assert (found.usual, found.saving, found.shade, found.on_sale_today) == (None, None, None, True)
        assert found.last_low == low and len(found.days) == 30
        assert found.last_sale is None                     # the run of 3 to 1 back runs into today: this sale
        pair = _pair([*_history(), *sales, _today()])
        assert passes_bar(pair, _column_days(), DAY)
        assert checked(found, pair, _column_days(), DAY) and not on_list(found, pair, _column_days(), DAY)
        assert not counted_deal(found, pair, _column_days(), DAY)
        short = _pair([*_history(10), *sales, _today()])                  # 10 days with records: under the bar
        assert not checked(found, short, _column_days(), DAY) and not on_list(found, short, _column_days(), DAY)
    assert FAILS_S9 == ("few_stores", "same_price") and NO_DEAL_CALLS == ("no_deal", *FAILS_S9)


def test_s9_comes_before_new():
    """S4's order: a product new today whose sale S9 does not judge gets S9's call, not new's; and S9's own order, its
    first test before its second: a row both narrow and at the listed price is few_stores, new today or not."""
    assert _judge([_narrow(_today("5.00", _struct("3.00")))]).call == "few_stores"
    assert _judge([_today("5.00", _struct("5.00"))]).call == "same_price"
    assert _judge([_today("5.00", _struct("3.00"))]).call == "new"
    assert _judge([_narrow(_today("5.00", _struct("5.00")))]).call == "few_stores"
    assert _judge([*_history(), _narrow(_today("5.00", _struct("5.00")))]).call == "few_stores"


def test_a_zero_link_promotion_is_not_a_sale():
    """A RewardType 0 struct has no kind: running and wide, it is no sale, not even one of unknown price."""
    zero = _struct(None, kind=None, valid=False)
    found = _judge([*_history(), _today("5.00", zero, on_promotion=False)])
    assert (found.call, found.on_sale_today) == ("no_sale", False)


# ---- S6 and S7 ----

def test_last_this_low():
    """S6: the latest priced day at or below today's price, an equal price included."""
    points = [*_history(), _sale(20, "3.90"), _sale(10, "4.00"), _unknown(5), _today("5.00", _struct("4.00"))]
    found = _judge(points)
    assert (found.last_low.day, found.last_low.price) == (back(10), D("4.00"))
    lower = _judge([*points[:-1], _today("5.00", _struct("3.95"))])
    assert (lower.last_low.day, lower.last_low.price) == (back(20), D("3.90"))
    assert _judge([*points[:-1], _today("5.00", _struct("3.80"))]).last_low is None
    # on a no_sale, today's price is the listed price: the latest day at or below 5.00
    plain = _judge([*points[:-1], _today("5.00")])
    assert (plain.call, plain.today_price, plain.last_low.day) == ("no_sale", D("5.00"), back(1))
    # on unread_today, today's price is not known
    unread = _judge([*points[:-1], _today("5.00", _struct("4.00"))], promo_holes={DAY})
    assert (unread.call, unread.today_price, unread.last_low) == ("unread_today", None, None)


def test_how_often_and_the_last_sale_before_this_one():
    """S7, over the tracked days: runs by on_sale, an untracked day neither breaking nor extending one."""
    def history(today: Point, **days) -> Verdict:
        points = [*_history(), *(_sale(n, "4.00") for n in (10, 9, 8)), *(_sale(n, "3.50") for n in (4, 3, 2, 1)),
                  today]
        return _judge(points, **days)

    # three back is a promotion hole: the run of 4 to 1 back is one run, running into today, so the last sale before
    # this one is the run of 10 to 8
    found = history(_today("5.00", _struct("3.50")), promo_holes={back(3)})
    assert (found.on_sale_today, found.last_sale.day, found.last_sale.price) == (True, back(8), D("4.00"))
    assert sum(day.on_sale for day in found.days) == 6 and len(found.days) == 29
    # with no sale today, the latest run is the last sale
    found = history(_today(), promo_holes={back(3)})
    assert (found.call, found.on_sale_today, found.last_sale.day, found.last_sale.price) == (
        "no_sale", False, back(1), D("3.50"))
    # a sale starting today: the run that ended before is the last one
    starting = _judge([*_history(), *(_sale(n, "4.00") for n in (10, 9, 8)), _today("5.00", _struct("3.50"))])
    assert starting.last_sale.day == back(8)
    # a last day of unknown price
    unknown = _judge([*_history(), _sale(6, "4.00"), _unknown(5), _today()])
    assert (unknown.last_sale.day, unknown.last_sale.price) == (back(5), None)
    # no sale before this one
    only = _judge([*_history(), *(_sale(n, "4.00") for n in (2, 1)), _today("5.00", _struct("4.00"))])
    assert only.last_sale is None
    assert _judge([*_history(), _today()]).last_sale is None


# ---- S6 before this sale (q78: docs/honest-verdicts.md, section 3, "Last this low") ----

def test_last_this_low_looks_before_this_sale():
    """S6 (q78): when today is on sale and the last tracked day is on sale, this sale is S7's run of tracked days on
    sale that ends at the last tracked day, and last this low looks only at the tracked days before its first day, so
    the day before, inside the same sale, is never named; S7's last sale is the last day on sale before it, so the two
    lines read one sale."""
    points = [*_history(), _sale(20, "3.90"), *(_sale(n, "4.00") for n in (3, 2, 1)), _today("5.00", _struct("4.00"))]
    found = _judge(points)
    assert (found.call, found.on_sale_today, found.today_price) == ("deal", True, D("4.00"))
    assert found.days_before_sale == found.days[:-3] == before_this_sale(found.days, True)
    assert [day.day for day in found.days_before_sale] == [back(n) for n in range(30, 3, -1)]
    assert (found.last_low.day, found.last_low.price) == (back(20), D("3.90"))      # never 1 back, inside this sale
    assert found.last_sale == found.last_low == Day(back(20), D("3.90"), True)
    # a sale starting today: no run reaches the last tracked day, so every tracked day is before this sale
    fresh = _judge([*_history(), _sale(20, "3.90"), _sale(10, "4.00"), _today("5.00", _struct("4.00"))])
    assert fresh.days_before_sale == fresh.days and len(fresh.days) == 30
    assert (fresh.last_low.day, fresh.last_low.price) == (back(10), D("4.00"))
    # on sale on every tracked day: no tracked day before this sale, no last this low and no last sale
    always = _judge([*(_sale(n, "4.00") for n in range(1, 31)), _today("5.00", _struct("4.00"))])
    assert (always.days_before_sale, always.last_low, always.last_sale, len(always.days)) == ((), None, None, 30)


def test_this_sale_is_not_cut_at_a_day_not_tracked():
    """S6 and S7's this sale runs over the tracked days: a day not tracked (a promotion hole, 2 back) neither ends it
    nor extends it, so the sale of 4 to 1 back is one run, and last this low looks before 4 back."""
    points = [*_history(), _sale(20, "3.90"), *(_sale(n, "4.00") for n in (4, 3, 1)), _point(back(2), unread=True),
              _today("5.00", _struct("4.00"))]
    found = _judge(points, promo_holes={back(2)})
    assert back(2) not in [day.day for day in found.days] and len(found.days) == 29
    assert found.days_before_sale[-1].day == back(5) and len(found.days_before_sale) == 26
    assert (found.last_low.day, found.last_low.price) == (back(20), D("3.90"))
    assert found.last_sale.day == back(20)


def test_with_no_sale_today_last_this_low_looks_at_every_tracked_day():
    """S6 as before when today is not on sale: a sale that ended yesterday is no "this sale", and its last day is the
    latest at or below today's price, the listed ₪5.00."""
    ended = _judge([*_history(), *(_sale(n, "4.00") for n in (3, 2, 1)), _today()])
    assert (ended.call, ended.on_sale_today, ended.today_price) == ("no_sale", False, D("5.00"))
    assert ended.days_before_sale == ended.days == before_this_sale(ended.days, False)
    assert (ended.last_low.day, ended.last_low.price) == (back(1), D("4.00"))
    assert ended.last_sale.day == back(1)
    # the calls before today's promotions are read: never on sale today, every tracked day theirs
    unread = _judge([*_history(), *(_sale(n, "4.00") for n in (3, 2, 1)), _today("5.00", _struct("4.00"))],
                    promo_holes={DAY})
    assert (unread.call, unread.on_sale_today, unread.days_before_sale) == ("unread_today", False, unread.days)


def test_the_store_types_days_tracked():
    """The store page headline's basis (q78: docs/honest-verdicts.md, section 3): the days of the 90 before the day,
    today left out, on which the column has a record and its promotions were read: S0 without the product's own
    listing, so a product listed every day is tracked on exactly those days, and no product on more."""
    days = _column_days(holes={back(10)}, promo_holes={back(20)}, missing={back(30)}, first=READ_DAYS + 1)
    assert days[(COLUMN, DAY)].record and not days[(COLUMN, DAY)].promo_hole           # today read, and left out
    assert days[(COLUMN, back(READ_DAYS + 1))].record                                   # the 91st day back, left out
    assert column_days_tracked(days, COLUMN, DAY) == 87          # 90 less a hole, a promotion hole, a missing table
    every = _pair([_shelf(n) for n in range(1, READ_DAYS + 2)] + [_today()])
    assert len(tracked(every, days, DAY)) == 87
    some = _pair([_shelf(n) for n in range(1, 41)])                                    # listed 40 days, 3 not tracked
    assert len(tracked(some, days, DAY)) == 37
    assert column_days_tracked(days, "ramilevy", DAY) == 0                              # a column the days do not hold
    assert column_days_tracked(_column_days(), COLUMN, DAY) == READ_DAYS


# ---- lowest and highest (the site look's call 3) ----

def _priced(prices, today: str | None) -> Verdict:
    """A verdict over the days `prices` gives, each (day, day price), a day price None for a sale day of unknown price;
    `today` None when today's price is unknown."""
    days = tuple(Day(found, None if price is None else D(price), price is None) for found, price in prices)
    return Verdict(column=COLUMN, call="deal", days=days, today_price=None if today is None else D(today), struct=None,
                   usual=None, saving=None, last_low=None, last_sale=None, on_sale_today=False)


def test_lowest_and_highest_count_today():
    """docs/site-look.md, "Calls made in this design" 3: the lowest and the highest over the tracked days' day prices
    and today's price, each with the latest day at that price, None for that day when today's price is it (today is
    the latest); a sale day of unknown price has no price to count; None when no price is known."""
    def nov(n: int) -> date:
        return date(2026, 11, n)

    assert extremes(_priced([(nov(13), "24.90"), (nov(14), "19.90")], "17.90")) == (
        (D("17.90"), None), (D("24.90"), date(2026, 11, 13)))
    # today's price equal to an earlier lowest: today is the latest day at that price; and so for the highest
    assert extremes(_priced([(nov(12), "19.90"), (nov(13), "24.90"), (nov(14), "21.90")], "19.90")) == (
        (D("19.90"), None), (D("24.90"), nov(13)))
    assert extremes(_priced([(nov(12), "4.00"), (nov(13), "5.00")], "5.00")) == (
        (D("4.00"), nov(12)), (D("5.00"), None))
    # today above every day price: the highest is today's
    assert extremes(_priced([(nov(13), "4.00"), (nov(14), "4.50"), (nov(15), None)], "5.00")) == (
        (D("4.00"), nov(13)), (D("5.00"), None))
    # no today's price: a tie is dated by its later day, in whatever order the days come
    ties = [(nov(12), "4.00"), (nov(13), "5.00"), (nov(14), "4.00"), (nov(15), "5.00"), (nov(16), None)]
    for given in (ties, ties[::-1]):
        assert extremes(_priced(given, None)) == ((D("4.00"), nov(14)), (D("5.00"), nov(15)))
    # nothing known: no day price and no today's price
    assert extremes(_priced([(nov(13), None)], None)) is None
    assert extremes(_priced([], None)) is None
    # today's price alone: both, today's
    assert extremes(_priced([(nov(13), None)], "3.00")) == ((D("3.00"), None), (D("3.00"), None))
    assert extremes(_priced([], "3.00")) == ((D("3.00"), None), (D("3.00"), None))


# ---- the front list ----

def test_the_bar_is_twenty_days_with_records_in_the_thirty():
    assert not passes_bar(_pair(_history(19)), _column_days(), DAY)
    assert passes_bar(_pair(_history(20)), _column_days(), DAY)
    assert passes_bar(_pair(_history(20)), _column_days(promo_holes={back(5)}), DAY)    # a promotion hole is a record
    assert not passes_bar(_pair(_history(20)), _column_days(holes={back(5)}), DAY)       # a price hole is not
    assert not passes_bar(_pair([_shelf(n) for n in range(12, 32)]), _column_days(), DAY)   # 19 of them in the 30


def _verdict(call: str, saving: str | None, struct: dict | None = None) -> Verdict:
    return Verdict(column=COLUMN, call=call, days=(), today_price=D("3.00"), struct=struct,
                   usual=None if saving is None else D("3.00") + D(saving),
                   saving=None if saving is None else D(saving), last_low=None, last_sale=None,
                   on_sale_today=struct is not None)


def test_the_front_list():
    """`front_list`'s order; N (`counted_deal`), a deal that passes the bar, at however many stores; the list
    (`on_list`), such a deal unless few stores sell it (`sold_at`); M (`checked`), a sale that passes the bar."""
    rows = [DealRow(COLUMN, code, f"מוצר {code}", _verdict("deal", saving, _struct()))
            for code, saving in (("10", "2.00"), ("8", "1.00"), ("9", "2.00"), ("7", "3.00"), ("11", "1.00"))]
    assert [row.code for row in front_list(rows)] == ["7", "9", "10", "8", "11"]
    assert [row.code for row in front_list(reversed(rows))] == ["7", "9", "10", "8", "11"]
    passing, failing = _pair(_history(20)), _pair(_history(19))
    days = _column_days()
    deal, no_deal = _judge([*_history(20), _today("5.00", _struct("4.00"))]), _judge(
        [*_history(20), _today("5.00", _struct("4.50"))])
    assert (deal.call, no_deal.call) == ("deal", "no_deal")
    assert on_list(deal, passing, days, DAY) and not on_list(deal, failing, days, DAY)
    assert not on_list(no_deal, passing, days, DAY)
    thin = replace(deal, sold_at=(1, 4))
    assert counted_deal(deal, passing, days, DAY) and counted_deal(thin, passing, days, DAY)
    assert on_list(deal, passing, days, DAY) and not on_list(thin, passing, days, DAY)
    assert not counted_deal(deal, failing, days, DAY) and not counted_deal(no_deal, passing, days, DAY)
    assert checked(no_deal, passing, days, DAY) and checked(deal, passing, days, DAY)
    assert not checked(no_deal, failing, days, DAY)
    no_sale = _judge([*_history(20), _today()])
    assert not checked(no_sale, passing, days, DAY) and not on_list(no_sale, passing, days, DAY)


# ---- random histories ----

def test_random_histories_keep_the_rules():
    """Over tests/shopper_random.py's histories, today a record with its promotions read: the usual price is a priced
    price, the saving is usual minus today's, every Day is one promotion_points reads, a deal exactly from ₪1.00."""
    rng = random.Random(33)
    calls = set()
    for n in range(400):
        column_days = shopper_random.column_days(rng, COLUMN, "shufersal", back(READ_DAYS + 5), back(1))
        column_days[(COLUMN, DAY)] = _column_days()[(COLUMN, DAY)]
        pair = shopper_random.pair(rng, COLUMN, shopper_random.code(n), back(READ_DAYS + 5), DAY)
        found = verdict(pair, COLUMN, column_days, DAY)
        calls.add(found.call)
        read = promotion_points(pair, column_days, DAY)
        assert [day.day for day in found.days] == [point.day for point in read]
        assert all(day.price is None or day.price <= D(money(point.listed)) for day, point in zip(found.days, read))
        point = pair.points.get(DAY)
        if found.call in ("deal", "no_deal"):
            assert found.usual in [day.price for day in found.priced]
            assert found.saving == found.usual - found.today_price
            assert (found.call == "deal") == (found.saving >= DEAL_MIN)
            assert found.counting
        else:
            assert (found.usual, found.saving) == (None, None)
        if found.counting:                       # S9: judged exactly when wide and lower than the listed price
            judged = point.wide and found.today_price < D(money(point.listed))
            assert (found.call not in FAILS_S9) == judged, found.call
            assert found.call == ("same_price" if point.wide else "few_stores") or judged
            # a NO DEAL that fails S9 is in M with the rest, its counts the fold-out's
            assert checked(found, pair, column_days, DAY) == passes_bar(pair, column_days, DAY)
            assert found.sold_at == ((point.listing, column_days[(COLUMN, DAY)].with_file)
                                     if found.call == "few_stores" else None)
    assert calls >= {"deal", "no_deal", "no_sale", "not_sold", *FAILS_S9}, calls


# ---- q81: today's weighed mark, and W4's answer ----

@pytest.mark.parametrize("call", [name for name in _cases() if name in CALLS])
def test_the_verdict_carries_todays_mark_on_every_call(call):
    """W5: the mark is today's rows', given on every call but not_sold, which has no row today."""
    points, days = _cases()[call]
    pair, column_days = _pair(points), _column_days(**days)
    assert verdict(pair, COLUMN, column_days, DAY, weighed=True).weighed is (call != "not_sold")
    assert verdict(pair, COLUMN, column_days, DAY, weighed=False).weighed is False
    assert verdict(pair, COLUMN, column_days, DAY).weighed is False


def test_a_part_with_no_row_today_is_never_weighed():
    assert verdict(_pair(_history()), COLUMN, _column_days(), DAY, weighed=True).weighed is False
    assert verdict(None, COLUMN, _column_days(), DAY, weighed=True).weighed is False


@pytest.mark.parametrize("weighed, per, by_kilogram", [(True, None, True), (False, "kg", True), (False, "unit", False),
                                                       (True, "unit", True), (False, None, False)])
def test_by_the_kilogram_is_the_mark_or_the_judged_promotion(weighed, per, by_kilogram):
    struct = None if per is None else {**_struct(), "per": per}
    found = replace(_verdict("deal", "2.00", struct), weighed=weighed)
    assert found.by_kilogram is by_kilogram
