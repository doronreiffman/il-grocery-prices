"""The deal price (P4 as the survey amendment's S4 reads it; docs/shopper-site.md; the plan's question C and the
pre-flight's S4, S6 and S10).

A deal's price is a unit's price after the promotion when buying the least that qualifies, a kilogram's when the link
is weighed (`bIsWeighted` 1): the research sample's "2 for ₪100" on meat is stored as 1.5 for ₪75, the same ₪50 a
kilogram. By the link's kind (`shopper.promotions.kind`):

- A fixed price (`RewardType` 3) is the link's `DiscountedPrice`, except when weighed: then the chain's own kilogram
  figure, `DiscountedPricePerMida`, says what the price is for (`_weighed`, the owner's rule of 2026-11-17).
  Within ₪0.01 of the price, the price is a kilogram's (the 0.01 or 0.10 `MinQty` the chains write when any weight
  qualifies, or 1); asked second, within ₪0.01 of the price ÷ `MinQty`, it is the total for `MinQty` kilograms, read
  as "N for ₪M" (Osher Ad's "2 for ₪120" on meat is ₪114.00 for 1.9 kg, ₪60 a kilogram; Carrefour's ₪22.00 for 0.25
  kg); within ₪0.01 of neither, the price is not read. In the promotions tables of 1 to 10 and 16 November 2026, all
  28,367 weighed fixed-price rows agreed with one or the other (27,525 a kilogram's price, 842 a total: Carrefour
  627, Osher Ad 215); no kilogram's price there carried a `MinQty` of 0.25 or more other than 1 (only 0.01, 0.10 and
  1), and no total a `MinQty` below 0.25 (0.25 to 3), so the figure decides and no cut-off on `MinQty` is coded. By
  the piece the figure is another measure's price (a test fixture's ₪0.872 beside ₪8.72) and is never read.
- "N for ₪M" (1 and 10) is `DiscountedPrice` ÷ `MinQty`, with "buy N" kept as the condition (`buy`; 1.5 for that
  meat). Both read from the fields of the variant most of the column's stores carry (Task 5), and a price is read
  when both read as numbers, N above 0. Weighed, it is read by the kilogram figure as a weighed fixed price is (q46,
  the owner's word of 2026-11-18): read always as the total, a link whose figure is `DiscountedPrice` itself, a
  kilogram's price, came out a hundred times too high at the 0.01 `MinQty` of any weight (Rami Levy's chicken legs,
  ₪28.90 a kilogram, as ₪2,890). In the promotions tables of 1 to 10 and 16 to 22 November 2026, all 34,713 weighed
  "N for ₪M" rows agreed with one or the other (10,643 a kilogram's price, Rami Levy's and Yochananof's; 24,070 a
  total, Shufersal's, Yochananof's, Carrefour's and Osher Ad's). Every kilogram's price on a GS1 code carried the 0.01
  `MinQty`; the other minimums under a kilogram's price (0.30, 1, 1.90 and 2.80) sit on internal codes, which the
  items table never reads, so a kilogram's price keeps no "buy N", as on a fixed price.
- Percent off (2) is the stores' own figure: the median of the column's counted stores' `DiscountedPrice` on the
  link, its lowest and highest kept and shown as P2 shows the listed range. The rate is the check: the price agrees
  when `DiscountRate` is above 0 and below 100 and the price is within ₪0.01 of the column's median listed price ×
  (1 − rate/100) rounded half up to agorot (`rate_agrees` and its `agrees`, the one such rule; Task 5 applies it
  to each store's own price).
  The design first computed the price from the rate and kept `DiscountedPrice` as the check; the survey's shelf links
  of 7 November (coupons out) found `DiscountedPrice` to be each store's own price after the rate (Shufersal 240,777
  of 241,320, Carrefour all 13,664 with a store price), so S4 (the owner, 2026-11-08) turned them round. Checked so,
  Shufersal's percent-off links agree with their own formats' medians on 236,672 of 241,320 (98%). At Rami Levy the
  shelf `DiscountedPrice` is the store's own price × 0.75 or × 0.50 exactly (775 and 408 links), while the rate reads
  50.00 on 509 of its 2,045 shelf percent-off links and 25.32 to 25.70 on most of the others. A drifting rate
  disagrees wherever it moves the figure by more than an agora (25.32% off ₪10.00 is ₪7.47, the price ₪7.50): on 7
  November 138 of the 2,045 agreed with the chain's median listed price, Rami Levy being one column. Yochananof's 162
  links at rates of 3 to 6% agreed with neither price. The links that disagree show "price not read" until the
  reader, rather than a price a few agorot off.
  A percent-off link by the unit that asks for more than one (`MinQty` above 1) has no price: its `DiscountedPrice` is
  what a further item costs, never one item's (q101; docs/two-sided-deals.md, "The rule (step one)", its second test).
  Rami Levy writes "the second at half" so on two products, with no condition side (8410376044393, promotion
  0001424319; 4014400923711, promotion 0001430496); every other judged percent-off link of the 25 days read asked for
  1 or, by weight, 0.01. The rule's first test, a promotion whose condition side names a product, needs the
  promotion's other links, so `shopper.items` holds it: it gives the whole deal's price where the fields hold it
  (`whole_deal`, below) and takes the price away where they do not (`needs_more`).
- A `RewardType` 0 link has no kind and no deal (S2).

A deal on a further item ("the second at half price", "1 + 1"; q101: docs/whole-deal.md, "The reading") is read as the
whole deal: when Z items are asked for, N = Z + 1 items for Z × the listed price + what the further one costs, written
as "N for ₪M" is, the quantity N and the price each. `whole_deal` reads it from the priced link when that is by the
unit, asks for exactly 1 and carries a rate that agrees with its price: the carrying stores' median `DiscountedPrice`,
as percent off takes it. At a rate of 100 the further item is free, ₪0.00 at every store; under 100 the price is held
to the rate by percent off's own check (`rate_agrees`). What the promotion asks for, and of which product, is
`shopper.items`' to say.

Then, for every kind, the deal is valid only when its price is above ₪0.01 and below twice the listed price (both
ends exclusive; per kilogram when weighed). With no listed price there is nothing to check against, so no deal is
valid. A deal that is not valid keeps any price it read, so a page can show it, says why, and is never ranked.
The price is a `Fraction` and every check reads it exactly (the pre-flight's S6): 3 for ₪0.04 is 1/75 of a shekel,
above the floor, though it would round to ₪0.01. Two places are only for writing it out (`to_agora`: to the agora,
half up, from the exact price; the items table and the site's words both write it so), and a deal read back from the
items table takes its price from the fraction's text (`deal_from_row`, the pre-flight's S11).
"""
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Any

from shopper.promotions import kind, number

AGREE = Decimal("0.01")         # question C: the percent-off rate check, to the agora
_FLOOR = Fraction(1, 100)       # the design's range: a deal above ₪0.01
_ONE = Decimal(1)
_AGORA = Fraction(AGREE)        # a weighed link's kilogram figure agrees with a price within this
_NO_PRICE = "no price in the fields"
_DISAGREE = "the price and its kilogram price disagree"
_NEEDS_MORE = "needs more than one item"


@dataclass(frozen=True)
class StorePrices:
    """One link's `DiscountedPrice` over the column's counted stores carrying it: B5's median, the lowest and the
    highest (Task 5's `discounted_median`, `discounted_low` and `discounted_high`)."""
    median: Decimal
    low: Decimal
    high: Decimal


@dataclass(frozen=True)
class Deal:
    """A link's deal (the module's docstring)."""
    price: Fraction | None   # a unit's price (a kilogram's when weighed) when buying the least that qualifies; exact
    per: str                 # "unit" or "kg" (bIsWeighted 1)
    buy: Decimal             # N for "N for ₪M" (1.5 for a weighed 1.5 for ₪75) and for a whole deal, else 1
    low: Decimal | None      # percent off: the stores' DiscountedPrice range; else None
    high: Decimal | None
    valid: bool
    why: str | None          # when not valid: why, in the page's words


def agrees(price: Decimal, base: Decimal, rate: Decimal) -> bool:
    """Whether `price` is within ₪0.01 of `base` × (1 − rate/100) rounded half up to agorot (question C). Exact while
    `base` and 100 − `rate` hold 28 digits between them, `Decimal`'s precision: the tables' prices hold at most 13,
    and a rate above 0 and below 100 that `number` reads at most 14."""
    figure = (base * (100 - rate) / 100).quantize(AGREE, rounding=ROUND_HALF_UP)
    return abs(price - figure) <= AGREE


def rate_agrees(text: str, price: Decimal, base: Decimal) -> bool:
    """Question C's percent-off check: the `DiscountRate` as published (`text`) reads as a number above 0 and below 100,
    and `price` agrees with `base` at that rate (`agrees`). The deal checks it against the column's median listed price,
    Task 5 measures it against each store's own; the bound comes first, so a rate such as 1E+30, whose figure would not
    compute, never agrees."""
    rate = number(text)
    return rate is not None and 0 < rate < 100 and agrees(price, base, rate)


def _checked(price: Fraction, per: str, buy: Decimal, low: Decimal | None, high: Decimal | None,
             listed: Decimal | None, disagrees: bool) -> Deal:
    """The deal with its checks in order: a listed price to check against, the rate (percent off), the range."""
    why = None
    if listed is None:
        why = "no listed price"
    elif disagrees:
        why = "the rate and the price disagree"
    elif price <= _FLOOR:
        why = "not above ₪0.01"
    elif price >= 2 * Fraction(listed):
        why = "not below twice the listed price"
    return Deal(price, per, buy, low, high, why is None, why)


def _near(figure: Fraction, price: Fraction) -> bool:
    """Whether a weighed link's kilogram figure agrees with `price`: within ₪0.01."""
    return abs(figure - price) <= _AGORA


def _weighed(item: Mapping[str, str], amount: Decimal, listed: Decimal | None) -> Deal:
    """A weighed fixed price or "N for ₪M" (`amount`, its `DiscountedPrice`) by the link's kilogram figure (the
    module's docstring): a kilogram's price, the total for `MinQty` kilograms, or not read."""
    figure = number(item["DiscountedPricePerMida"])
    if figure is None:
        return Deal(None, "kg", _ONE, None, None, False, _NO_PRICE)
    if _near(Fraction(figure), Fraction(amount)):
        return _checked(Fraction(amount), "kg", _ONE, None, None, listed, False)
    minimum = number(item["MinQty"])
    if minimum is not None and minimum > 0 and _near(Fraction(figure), Fraction(amount) / Fraction(minimum)):
        return _checked(Fraction(amount) / Fraction(minimum), "kg", minimum, None, None, listed, False)
    return Deal(None, "kg", _ONE, None, None, False, _DISAGREE)


def deal(slug: str, item: Mapping[str, str], listed: Decimal | None, stores: StorePrices | None = None) -> Deal:
    """The deal of one link (`item`, the link's fields as published) against the column's median listed price
    (`listed`, Task 6), percent off at the carrying stores' `DiscountedPrice` (`stores`; with none, the link's own
    `DiscountedPrice` as a one-store median). A `RewardType` the chain's files never carried stops the chain (P10)."""
    found = kind(slug, item)
    per = "kg" if item["bIsWeighted"] == "1" else "unit"
    if found is None:
        return Deal(None, per, _ONE, None, None, False, "no kind link")
    amount = number(item["DiscountedPrice"])
    if found == "percent_off":
        asked = number(item["MinQty"])
        if per == "unit" and asked is not None and asked > 1:
            return Deal(None, per, _ONE, None, None, False, _NEEDS_MORE)
        if stores is None and amount is not None:
            stores = StorePrices(amount, amount, amount)
        if stores is None:
            return Deal(None, per, _ONE, None, None, False, _NO_PRICE)
        price = Fraction(stores.median)
        disagrees = listed is not None and not rate_agrees(item["DiscountRate"], stores.median, listed)
        return _checked(price, per, _ONE, stores.low, stores.high, listed, disagrees)
    quantity: Decimal | None = _ONE
    if found == "n_for_m":
        quantity = number(item["MinQty"])
        if quantity is not None and quantity <= 0:
            quantity = None
    if amount is None or quantity is None:
        return Deal(None, per, _ONE if quantity is None else quantity, None, None, False, _NO_PRICE)
    if per == "kg":   # a weighed fixed price or "N for ₪M": the percent off and the kind-less returned above
        return _weighed(item, amount, listed)
    return _checked(Fraction(amount) / Fraction(quantity), per, quantity, None, None, listed, False)


def whole_deal(item: Mapping[str, str], asked: Decimal, listed: Decimal | None,
               stores: StorePrices | None) -> Deal | None:
    """The deal of `asked` items at the listed price and a further one at the priced link's (`item`, at the carrying
    stores' `stores`): the price each of all `asked` + 1 (the module's docstring); None when the fields do not give
    what the further one costs."""
    if listed is None or stores is None or item["bIsWeighted"] == "1" or number(item["MinQty"]) != 1:
        return None
    rate = item["DiscountRate"]
    agreed = stores.low == stores.high == 0 if number(rate) == 100 else rate_agrees(rate, stores.median, listed)
    if not agreed:
        return None
    total = Fraction(asked) * Fraction(listed) + Fraction(stores.median)
    return _checked(total / Fraction(asked + 1), "unit", asked + 1, None, None, listed, False)


def needs_more(found: Deal) -> Deal:
    """The deal of a link whose promotion needs another item for its price, where the fields do not give the whole
    deal's (q101; `shopper.items`): no price, no range, not valid; what it is for (`per`) and its quantity (`buy`)
    kept."""
    return replace(found, price=None, low=None, high=None, valid=False, why=_NEEDS_MORE)


def total(found: Deal) -> Decimal | None:
    """What the N of an "N for ₪M" cost together (q71: docs/whole-deal.md, "The line"): the exact price times N, for a
    deal by the unit whose N is a whole number of 2 or more; None for any other, with no price, or when that is not
    whole agorot, so a page never says a total no till would ask."""
    if found.price is None or found.per != "unit" or found.buy < 2 or found.buy != found.buy.to_integral_value():
        return None
    together = found.price * Fraction(found.buy)
    return to_agora(together) if (together * 100).denominator == 1 else None


def to_agora(price: Fraction) -> Decimal:
    """`price` to the agora, half up (a tie away from zero), read from the exact value: the deal price for the eye."""
    cents = math.floor(abs(price) * 100 + Fraction(1, 2))
    return Decimal(-cents if price < 0 else cents).scaleb(-2)


def deal_from_row(struct: Mapping[str, Any]) -> Deal:
    """The deal a row of the items table's `promotions` struct holds (Task 6; the pre-flight's S11), the one place a
    `Deal` is rebuilt: the price from `price_exact`, the `Fraction`'s text ("109/75"), None when NULL, and never from
    the two-place `price`, which is for the eye."""
    exact = struct["price_exact"]
    return Deal(None if exact is None else Fraction(exact), struct["per"], struct["buy"], struct["low"],
                struct["high"], struct["valid"], struct["why"])
