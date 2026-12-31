"""The verdict: for one product at one store type (a column), whether today's promotion is a deal against what the
product usually costs there, sales included, and the measured facts beside it; and each store type's front list
(docs/store-first.md, "The rules", S0 to S8 and "The front page's list"; the plan's Task 1 and its "Where the design
leaves room"; S9, docs/honest-verdicts.md, section 4; a product few stores sell, docs/few-stores.md). Pure functions
over the history `shopper.history.load` reads: no table of its own.

Figures as shown (call 13). Every comparison works on two-place figures, half up: a listed price as
`basket.record.money` writes it, a deal's price as `shopper.deals.to_agora` writes it. A day price, the usual price,
today's price and the saving are `Decimal`s with two places, so "3 for ₪10.00", shown ₪3.33, is ₪1.00 off a usual
₪4.33 although its exact saving is ₪0.9966.

S3's filter (`counts_today`). A promotion counts on a day when its struct (one of the items table's `promotions`) is
`wide` (carried by at least half the column's counted stores), `valid` (its price read, P4), has a kind, and runs that
day (start <= day <= end). A struct with no kind, a `RewardType` 0 link, never counts and is never a sale, as the
items table never puts such an item on promotion. Club-only and buy-2 promotions count, their conditions kept. The
history's query (`shopper.history`) states the same filter for each row's day price (S1): a change to one is a change
to both.

S0 Days tracked, read per product. The tracked days of the day's verdict are the days of the READ_DAYS (90) before
it, today excluded, that `shopper.measures.promotion_points` reads: the column has a record (prices from enough
files), its promotions were read (no promotion hole) and the product is listed with a listed price. A day the product
is not listed is not one of its tracked days, so a product's days tracked are its own, as the golden's worked values
read them.

S1 Day price. On a tracked day, the lower of the listed price and the lowest price among the promotions that count that
day. A day on promotion (`Point.on_promotion`: a wide struct with a kind running that day) with no promotion that
counts is a sale day of unknown price: no day price, but on sale. The day price is worked out for every row by
`shopper.history`'s query (`Point.day_price`), from the row's own promotions on its own day, and the verdict reads it.

S2 Usual price. The day prices of the tracked days, sorted; the middle one, and of an even count the higher of the two
middle ones (element len // 2), so a product on sale on exactly half its days keeps its shelf price as usual. A sale day
of unknown price has no day price, so it never pushes the usual price up.

S3 Today's price. The lowest exact price among today's promotions that count; that promotion is the verdict's `struct`
(a tie to the first, in the items table's order), and its price as shown is today's price. With no promotion counting
today, today's price is the listed price (S6's today), except on price_unread: a promotion listed across the column
runs with its price not read, so there is no price today (the owner, 2026-11-11).

S4 The call, the first that applies (the plan's order):
  1. too_few: today the column is a hole (prices from too few files);
  2. not_sold: no point today, or no listed price;
  3. unread_today: today the column's promotions were not read;
  4. with no promotion counting today: price_unread when a wide promotion with a kind runs today (its price not
     read), else some_stores when one with a kind runs at fewer than half the stores, else no_sale;
  5. with a promotion counting today that fails S9, a NO DEAL with its reason: same_price when today's price is not
     below the listed price;
  6. new: no point on any day before today;
  7. mostly_unknown: the sale days of unknown price are more than half the tracked days;
  8. no_history: no tracked day has a day price;
  9. deal when the saving, the usual price minus today's price, is DEAL_MIN (₪1.00) or more; else no_deal.
  Only deal and no_deal have a usual price and a saving. The pages show no_deal and same_price alike as NO DEAL
  (NO_DEAL_CALLS), S9's with its reason in place of a saving. How many stores sell the product decides no call (the
  counts, below).

S5 Shade. A deal's saving of ₪1.00 to ₪2.99 is deal-1, ₪3.00 to ₪4.99 deal-2, ₪5.00 or more deal-3 (SHADES); a call
other than deal has none.

S6 Last this low. The latest tracked day before this sale (S7's, `before_this_sale`) with a day price at or below
today's price, an equal price included; none when no such day is in the window. When today is not on sale, or no run
reaches the last tracked day, every tracked day is before this sale (q78: docs/honest-verdicts.md, section 3, "Last
this low", the owner's question 3: S7's run, not the promotion's start date in the chain's file).

S7 How often on sale. Every tracked day counts, sale days of unknown price included: `sum(day.on_sale for day in
days)`. The runs on sale are made over the tracked days in order, so a day not tracked neither breaks nor extends a
run. When today is on sale (`Point.on_promotion`) and the latest run reaches the last tracked day, that run is this
sale; the last sale before it is the latest earlier run. The verdict gives that run's last day (`last_sale`), whose
`price` is None when it could not be read. S6 and S7 read this sale through one function (`before_this_sale`), so
their two lines cannot disagree on where it starts.

S8 Days tracked. Every verdict carries its tracked days (`days`) and those with a day price (`priced`), so every reason
can name the number of days it rests on.

S9 A sale that can be a deal (q79: docs/honest-verdicts.md, sections 4 and 6). A promotion that counts today (S3) is
judged by its saving only when it lowers today's price: today's price, S3's as shown, is below the listed price as
shown (`basket.record.money`); equal is not lower. Else the call is same_price, a NO DEAL with its reason (FAILS_S9;
the owner, 2026-12-08, after reading the built pages), which keeps today's price, the promotion, S6 and S7, as new
does, and has no usual price and no saving. S3's filter and the history's query do not change, so no day price and no
usual price moves. The rule switches on with the deploy (the owner, 2026-12-08): the code holds this one rule on every
day; JUDGED_FROM, the first page day built with it, dates the method page's note (`shopper.pages`) and is the dbt
layer's var `judged_from` (dbt/dbt_project.yml), from which day on its product_deals gives a row that fails it the
verdict no deal.
FEW_JUDGED_FROM, the first page day built without S9's other test, on the number of stores (below), dates the same
note. So does TWO_SIDED_UNREAD_FROM, the first page day on which the price of a deal that needs a second item is not
read (q101: docs/two-sided-deals.md), so the first with no such sale in N or M; one whose fields give the whole deal's
price is counted again (docs/whole-deal.md); the rule itself is the items table's (`shopper.items`), with no day in it.

The counts of a product few stores sell (q99: docs/few-stores.md, which took S9's other test, on the number of stores,
away: price alone decides). When a promotion counts today and the product's own point is not wide (`Point.wide`, B6:
fewer than half the column's stores with a price file list it; exactly half is wide), the verdict, whatever its call,
carries the two counts the page names under it (`sold_at`): the stores listing it today and the column's stores with
a price file, as the fold-out's "5 of 20 list it" counts them; None otherwise. They move no call and no figure; they
keep a deal off the list alone (the front list, below).

Lowest and highest (the site look's call 3: docs/site-look.md, "Calls made in this design" 3 and "The chart"). The
lowest and the highest price count today: they are taken over the tracked days' day prices and today's price, each with
the latest day at that price, a day None when today's price is that price (today being the latest), and none when no
price is known (`extremes`). The chart's table and its spoken summary both read them, so neither shows a "lowest" above
today's price.

The calls before today's promotions (too_few, not_sold, unread_today) know no price today: no struct, no today's price,
no last this low, no last sale, and not on sale today. Their tracked days are given all the same. price_unread knows
no price today either (S3), so it has no last this low; but today is on sale, so S7 reads its last sale as the one
before this sale.

The front list (per store type). A product is a counted deal (`counted_deal`, the headline's N) when its call is deal
and it passes the bar (`passes_bar`: at least MIN_FRONT_DAYS, 20, days with records in the RECENT_DAYS, 30, before the
day, P6's window, a promotion hole being a record); it is listed (`on_list`) when it is a counted deal whose `sold_at`
is None, so N is a number of its own, never the list's length (q99: docs/few-stores.md). It is checked (`checked`, the
headline's M) when a promotion counts today and it passes the bar, a sale that fails S9 included: a NO DEAL like any
other, in M and never in N, so on S9's first day only N moves. `front_list` sorts the listed rows by saving, largest
first, then by barcode as a number (`shopper.items.by_number`), and returns every one; the page shows the first
FRONT_LIMIT (100). The headline's days
(q78: docs/honest-verdicts.md, section 3) are the store type's days tracked (`column_days_tracked`): the days of the
READ_DAYS before the day, today excluded, on which the column has a record and its promotions were read, S0 without
the product's own listing, so the most days any verdict on the store page rests on.

W4 and W5 (q81: docs/weighed-prices.md). A verdict carries `weighed`, today's mark for the store type's product (W3,
passed by the build from `shopper.history`), and `by_kilogram` answers W4: the mark, or the judged promotion priced by
the kilogram (`struct["per"] == "kg"`). The mark is today's rows' only (W5): a part not sold today (`not_sold`) never
has it, and no price or call moves.

This module imports nothing from `shopper.words`, `shopper.product`, `shopper.pages` or `shopper.chart`, which import
it.
"""
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

from basket.record import money
from shopper.deals import deal_from_row, to_agora
from shopper.history import READ_DAYS, ColumnDay, Pair, window
from shopper.items import by_number
from shopper.measures import MIN_FRONT_DAYS, RECENT_DAYS, promotion_points

DEAL_MIN = Decimal("1.00")                                                       # S4
SHADES = ((Decimal("5.00"), "deal-3"), (Decimal("3.00"), "deal-2"), (Decimal("1.00"), "deal-1"))   # S5, deepest first
FRONT_LIMIT = 100
CALLS = ("deal", "no_deal", "too_few", "not_sold", "unread_today", "no_sale", "some_stores", "price_unread",
         "same_price", "new", "mostly_unknown", "no_history")
FAILS_S9 = ("same_price",)           # S9: a sale that lowers no price: NO DEAL with its reason, in M, never in N
NO_DEAL_CALLS = ("no_deal", *FAILS_S9)               # the calls the pages show as NO DEAL
JUDGED_FROM = date(2026, 12, 10)  # S9's first page day (the owner, 2026-12-08: on with the deploy; moved if it moves)
FEW_JUDGED_FROM = date(2026, 12, 30)  # q99's first page day, the number of stores no test from it; moved if it moves
TWO_SIDED_UNREAD_FROM = date(2026, 12, 30)  # q101's first page day, one deploy with q99's: the two move together


@dataclass(frozen=True)
class Day:
    """One tracked day (S0) of the window: its day price (S1, None on a sale day of unknown price) and whether it was
    on sale (S7: `Point.on_promotion`)."""
    day: date
    price: Decimal | None
    on_sale: bool


@dataclass(frozen=True)
class Verdict:
    """A product's verdict at a column on a day (the module's docstring)."""
    column: str
    call: str                    # one of CALLS
    days: tuple[Day, ...]        # the tracked days of the READ_DAYS before the day, in day order
    today_price: Decimal | None  # S6's today: S3's price when one counts, else the listed price; None when unknown (S3)
    struct: Mapping | None       # S3: the counting promotion with the lowest exact price; a tie to the first
    usual: Decimal | None        # S2, with call deal or no_deal
    saving: Decimal | None       # usual - today_price, with call deal or no_deal
    last_low: Day | None         # S6
    last_sale: Day | None        # S7: the last day of the last sale before this one
    on_sale_today: bool
    sold_at: tuple[int, int] | None = None   # q99, few stores sell it: those listing it, of those with a price file
    weighed: bool = False        # W3 today, W5: the store type's product weighed in today's rows; False with no row today

    @property
    def priced(self) -> tuple[Day, ...]:
        """The tracked days with a day price."""
        return tuple(day for day in self.days if day.price is not None)

    @property
    def days_before_sale(self) -> tuple[Day, ...]:
        """The tracked days S6 looks at: those before this sale (`before_this_sale`), every tracked day when today is not
        on sale."""
        return before_this_sale(self.days, self.on_sale_today)

    @property
    def shade(self) -> str | None:
        """S5: a deal's band; None for any other call."""
        if self.call != "deal":
            return None
        return next(name for floor, name in SHADES if self.saving >= floor)

    @property
    def counting(self) -> bool:
        """Whether a promotion counts today."""
        return self.struct is not None

    @property
    def by_kilogram(self) -> bool:
        """W4: the part is by the kilogram when today's rows are weighed or the judged promotion is priced by the
        kilogram."""
        return self.weighed or (self.struct is not None and self.struct["per"] == "kg")


@dataclass(frozen=True)
class DealRow:
    """A row of a store type's front list: the column, the barcode, the product's title and its verdict there."""
    column: str
    code: str
    title: str
    verdict: Verdict


def _running(struct: Mapping, day: date) -> bool:
    """A promotion with a kind running on `day`; a `RewardType` 0 struct, with no kind, never is."""
    return struct["kind"] is not None and struct["start"] <= day <= struct["end"]


def counts_today(struct: Mapping, day: date) -> bool:
    """S3's filter: the promotion is wide, valid, has a kind and runs on `day`. The history's query states the same
    filter for each row's day price (`shopper.history`, S1): a change here is a change there too."""
    return bool(struct["wide"] and struct["valid"] and _running(struct, day))


def tracked(pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> tuple[Day, ...]:
    """S0 and S1: the tracked days of the READ_DAYS before `day`, in day order, each with its point's day price (the
    history's query worked it out)."""
    return tuple(Day(point.day, point.day_price, bool(point.on_promotion))
                 for point in promotion_points(pair, column_days, day, READ_DAYS))


def column_days_tracked(column_days: Mapping[tuple[str, date], ColumnDay], column: str, day: date) -> int:
    """The store type's days tracked, its store page headline's basis (the module's docstring): the days of the
    READ_DAYS before `day`, today excluded, on which `column` has a record and its promotions were read."""
    return sum(1 for back in range(1, READ_DAYS + 1)
               if (found := column_days.get((column, day - timedelta(days=back)))) is not None
               and found.record and not found.promo_hole)


def usual_price(prices: Sequence[Decimal]) -> Decimal:
    """S2: the middle of the sorted prices, the higher middle of an even count."""
    ordered = sorted(prices)
    return ordered[len(ordered) // 2]


def before_this_sale(days: Sequence[Day], on_sale_today: bool) -> tuple[Day, ...]:
    """The tracked days before this sale, S6's and S7's (the module's docstring): when today is on sale, this sale is
    the run of tracked days on sale that ends at the last tracked day, and the days before its first day are given;
    every tracked day when today is not on sale or the last tracked day is not."""
    start = len(days)
    if on_sale_today:
        while start and days[start - 1].on_sale:
            start -= 1
    return tuple(days[:start])


def _unknown_today(call: str, column: str, days: tuple[Day, ...]) -> Verdict:
    """A call before today's promotions: no price, promotion, last this low or last sale today."""
    return Verdict(column=column, call=call, days=days, today_price=None, struct=None, usual=None, saving=None,
                   last_low=None, last_sale=None, on_sale_today=False)


def _judged(call: str, column: str, days: tuple[Day, ...], today_price: Decimal | None, struct: Mapping | None,
            on_sale_today: bool, usual: Decimal | None = None, saving: Decimal | None = None,
            sold_at: tuple[int, int] | None = None) -> Verdict:
    """A call after today's promotions are read: S6 against today's price over the days before this sale, none when
    the price is unknown (price_unread), and S7's last sale, the last day on sale before this sale; `sold_at`, the
    counts of a product few stores sell, None with none to give."""
    before = before_this_sale(days, on_sale_today)
    low = ([] if today_price is None
           else [found for found in before if found.price is not None and found.price <= today_price])
    sales = [found for found in before if found.on_sale]
    return Verdict(column=column, call=call, days=days, today_price=today_price, struct=struct, usual=usual,
                   saving=saving, last_low=low[-1] if low else None, last_sale=sales[-1] if sales else None,
                   on_sale_today=on_sale_today, sold_at=sold_at)


def verdict(pair: Pair | None, column: str, column_days: Mapping[tuple[str, date], ColumnDay], day: date,
            weighed: bool = False) -> Verdict:
    """W5: the pair's verdict (`_verdict`) carrying `weighed`, today's mark for the store type's product; the mark is
    today's rows', so a part not sold today never has it."""
    found = _verdict(pair, column, column_days, day)
    return found if found.call == "not_sold" else replace(found, weighed=weighed)


def _verdict(pair: Pair | None, column: str, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> Verdict:
    """The pair's verdict at `column` on `day` (the module's docstring); `pair` None when the column never listed the
    product in the days read."""
    today = column_days[(column, day)]
    point = None if pair is None else pair.points.get(day)
    days = () if pair is None else tracked(pair, column_days, day)
    if not today.record:
        return _unknown_today("too_few", column, days)
    if point is None or point.listed is None:
        return _unknown_today("not_sold", column, days)
    if today.promo_hole:
        return _unknown_today("unread_today", column, days)
    on_sale_today = bool(point.on_promotion)
    counting = [struct for struct in point.promotions if counts_today(struct, day)]
    if not counting:
        running = [struct for struct in point.promotions if _running(struct, day)]
        call = ("price_unread" if any(struct["wide"] for struct in running)
                else "some_stores" if running else "no_sale")
        listed = None if call == "price_unread" else Decimal(money(point.listed))   # a sale price unread: no price today
        return _judged(call, column, days, listed, None, on_sale_today)
    best = min(counting, key=lambda struct: deal_from_row(struct).price)     # the lowest exact price, a tie to the first
    price = deal_from_row(best).price
    today_price = to_agora(price)
    sold_at = None if point.wide else (point.listing, today.with_file)      # few stores: as the fold-out counts them
    if today_price >= Decimal(money(point.listed)):                 # S9: equal is not lower, as shown
        return _judged("same_price", column, days, today_price, best, on_sale_today, sold_at=sold_at)
    priced = [found.price for found in days if found.price is not None]
    unknown = len(days) - len(priced)
    if not any(seen < day for seen in pair.points):
        return _judged("new", column, days, today_price, best, on_sale_today, sold_at=sold_at)
    if 2 * unknown > len(days):
        return _judged("mostly_unknown", column, days, today_price, best, on_sale_today, sold_at=sold_at)
    if not priced:
        return _judged("no_history", column, days, today_price, best, on_sale_today, sold_at=sold_at)
    usual = usual_price(priced)
    saving = usual - today_price
    call = "deal" if saving >= DEAL_MIN else "no_deal"
    return _judged(call, column, days, today_price, best, on_sale_today, usual, saving, sold_at)


def _latest(found: Verdict, price: Decimal) -> date | None:
    """The latest day at `price` (the module's docstring): None when today's price is that price, else the latest
    tracked day with that day price."""
    if price == found.today_price:
        return None
    return max(day.day for day in found.priced if day.price == price)


def extremes(found: Verdict) -> tuple[tuple[Decimal, date | None], tuple[Decimal, date | None]] | None:
    """The site look's call 3: (lowest, highest) over the tracked days' day prices and today's price, each with the
    latest day at that price, None for that day when it is today's; None when no price is known."""
    prices = [day.price for day in found.priced]
    if found.today_price is not None:
        prices.append(found.today_price)
    if not prices:
        return None
    lowest = min(prices)
    highest = max(prices)
    return (lowest, _latest(found, lowest)), (highest, _latest(found, highest))


def passes_bar(pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> bool:
    """The front list's bar: at least MIN_FRONT_DAYS days with records in the RECENT_DAYS before `day` (P6's window)."""
    return window(pair, column_days, day, RECENT_DAYS).days >= MIN_FRONT_DAYS


def counted_deal(found: Verdict, pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> bool:
    """Whether the product is one the headline counts as a deal (N): a deal that passes the bar, listed or not."""
    return found.call == "deal" and passes_bar(pair, column_days, day)


def on_list(found: Verdict, pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> bool:
    """Whether the product is on its store type's front list: a counted deal whose `sold_at` is None."""
    return found.sold_at is None and counted_deal(found, pair, column_days, day)


def checked(found: Verdict, pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> bool:
    """Whether the product is one the headline counts as checked (M): a promotion counts today and it passes the bar;
    a sale that fails S9 is a NO DEAL like any other, in M."""
    return found.counting and passes_bar(pair, column_days, day)


def front_list(rows: Iterable[DealRow]) -> list[DealRow]:
    """The rows by saving, largest first, then by barcode as a number; all of them."""
    return sorted(rows, key=lambda row: (-row.verdict.saving, by_number(row.code)))
