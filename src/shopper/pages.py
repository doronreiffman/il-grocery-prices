"""The root, the store types' front pages, and the method, record and basket pages (docs/shopper-site.md, "What a
visitor sees" 1, 4, 5 and 6, P1 to P10, F1 to F11, "Words" and Q1 to Q4, with "Changed after the survey", S1 and "The
column"; the plan's Task 18, its questions A, K, M (c), (d) and (f) and O, and the second pre-flight's S1, S6 and S13;
docs/store-first.md, "What a visitor sees" 1, 3 and 4, and the store-first plan's Tasks 5 to 7; docs/site-look.md, "Page
by page", and the site-look plan's Tasks 6 and 9). Every page is on the site's shared shell (`shopper.shell`: the band
with the site's name, the pick link and the date line, the chains' line on the root alone, `noindex`, the one stylesheet
and the one script, the page's kind on its body, the credit line), and holds no style of its own; every chain-supplied
text (a product's name, a programme's, a store's) is escaped inside `CHAIN_SPAN`.

The root page, `index.html`, also the portfolio's landing page, its tab titled with the site's name alone
(`shopper.words.SITE_NAME`): the hero, the headline "Deal or No Deal?" (`shopper.words.ROOT_TITLE`, set in capitals by
the stylesheet) with "Deal" on the green label (`class="yes"`) and "No Deal" on the yellow one (`class="no"`), "or" and
the question mark plain, and under it, after a line break, the owner's line on what the site does
(`shopper.words.ROOT_LINE`), then the search section, a store page's below but for the browse link (`_search`; q107,
the owner, 2026-12-31: a search works with no store picked), which ends the hero; the picker; then the hiring line
(question M (f)), its four links side by side, a single space between them, which the stylesheet's flex row does not
draw (it draws no text of white space alone), so without the stylesheet the four do not run together. The picker is
`<section id="pick" data-page="root">`, the pick link's target and search.js's mark for the root (with a remembered
pick it shows "Your store" above the headline, a link to that store type's front page; it never sends the shopper on:
the owner, 2026-11-16): "Which store are you in?" (PICK_TITLE), then each chain as `<div class="chain">`, its name as a
heading the stylesheet hides from sight alone
(every label carries its chain's name), over a label linking to each of its store types' front pages (`store_path`), in
the design's order by chain (PICK_GROUPS), never COLUMNS' order by name. A label is the store type's name and the M
of its store page's headline, the products checked, the figure in bold ("3,659 on sale today", one "1 on sale today",
with no noun since q79, as "products on sale today" ran past the label's box at 390 pixels: the owner, 2026-12-08;
`shopper.words.promotions_today`; `checked_shown`, the owner's word of 2026-11-22, q40, in place of the promotions
line's count by id); where the headline states no M (a hole, a promotion
hole, a store type not yet ready, none checked), the name alone, never "0". The root shows no price, so it carries no
ALWAYS phrase, and `shopper.check` holds it to none.

A store type's front page, `store/<key>.html` (`store_path`), one folder down (UP), with its main part marked
`data-store` (`shopper.shell.page`), from which search.js sets the pick (docs/store-first.md, "What a visitor sees" 4
and "The front page's list"; the store-first plan's Task 6). It is a function of the store type's front (`StoreFront`),
which the build makes in its one pass: its list's rows, the verdicts that are Deal, pass the 20-day bar and carry no
`sold_at` (`shopper.verdict.on_list`), every one, in `shopper.verdict.front_list`'s order (by saving, largest first,
then by barcode as a number); its deals, how many are Deal and pass the bar (`shopper.verdict.counted_deal`), a number
of its own, never the rows' count (q99); how many products it checked (`shopper.verdict.checked`: a promotion counts
today and the bar is passed, a sale that fails S9 among them, a NO DEAL); the days of prices its headline rests on,
the store type's days tracked
(`shopper.verdict.column_days_tracked`, q78); whether any product could pass the bar yet (`column_ready`); and its
promotions line's two numbers. The page neither sorts nor filters by store type: it shows the first FRONT_LIMIT (100)
rows, and none when today is a hole or a promotion hole there (`shown_rows`), whatever it is handed. Top to bottom, in
the owner's plain
words: the store type's name as a small label over the title, the owner's question (`shopper.words.FRONT_TITLE`), its
last word on the green label (`class="yes"`); the line under it (`shopper.words.FRONT_SUBTITLE`); the search box,
`<input id="q">` (`shopper.words.SEARCH_LABEL`), directly under it, on a day whose pages show the model's English
names (`english`: the release used has names on and is shown), one line of small print saying who translated them
(`shopper.words.ENGLISH_NOTE`, q50, the owner, 2026-12-22), then the barcode scanner's button
(`shopper.shell.scan_button`, q35), before which search.js puts the results (q107), and a link to the browse pages,
which need no script; the lead line (`shopper.words.store_lead`: the too-few line on a hole, the promotion hole's line,
"None yet" until `column_ready`,
else the headline, "At Osher Ad today: 533 of 2,340 products on sale are actually deals. Based on 37 days of prices.",
whose N is the front's `deals`, listed or not, its two numbers, "533 of 2,340", in bold); the filters,
CSS only: two checkboxes,
the club-only one (hiding every restricted promotion, question K) and the minimum-spend one, each ruled by a `:checked`
sibling selector over the rows' `data-club` and `data-spend`, read from the promotion each row's verdict judges; the
table, which writes its roles (`table`, `rowgroup`, `row`, `columnheader`, `rowheader`, `cell`), since on a phone the
stylesheet lays each row out as a block, which would take them away; a row per deal: the product's link with its name
and barcode, the deal badge in its shade (`shopper.product.badge_class`), the verdict alone
(`shopper.words.verdict_words`: the page is the store type's), with its conditions beside it
(`shopper.words.conditions`), today's price and the usual price, each a kilogram's for a weighed product; then the
fold-out, `<details>` "How a deal passes", closed, needing no script, in the design's order: its first line
(`shopper.words.FOLD_INTRO`), the rules in shopper words (`shopper.words.STORE_RULES`), what the two filters hide, with
the store's chain when its files mark no restricted promotion today (`shopper.words.marked_none`), where the rows'
conditions come from and that the fine print was not read (CONDITIONS_NOTE: the design's Always, the source of every
condition), the top row's story under "One of today's deals" (its badge, `shopper.words.badge`, naming the store type,
its reason, last this low and how often, the product page's words), the store type's promotions line
(`shopper.words.store_promotions_line`, its count `promotions_shown`), left out on a hole or a promotion hole, whose
promotions the build does not count, joined to the headline's M where the headline states one (`checked_shown`, q78),
one note carrying the four ALWAYS phrases (`shopper.words.ALWAYS_SENTENCE`), so the
page carries them on any morning, and the method page. Every link leads up to the site's root. The badges' shades, like
every rule of the look, are the site's one stylesheet's (docs/site-look.md).

The method page: after its lead, the row of links to its own sections (docs/site-look.md, "Page by page"; the site-look
plan's Task 10), `<nav class="toc" aria-label="On this page">` (ON_THIS_PAGE, which screen readers speak and the page
does not show) over a list with a link to each of the page's top-level sections, in order, its words the section's
heading as the section writes it (`_section_links`); then what a column is and the nine, with how each one's stores are
chosen and how many the chain's latest store list includes (it may be weeks old, q96, so no word calls it today's,
q97); the stores left out by rule, which of them sit in a column's part of the store list, and store 779 (Task 15's
carry: ALWAYS_SENTENCE says this page gives the rules); Carrefour's table, store by store, and how it was drawn; the
included stores in no column, chain by chain, each by id and its listed name (with its sub-chain where the columns go by
sub-chain); any column under the floor that day; the rules in plain words with the code's own constants: P1 to P6 and
P10, with what sold by weight means after P2 (RULES, q81), then store first's S0 to S8, the front page's list, the pick,
the barcode scanner and when the day's new prices come (`store_rules`, in place of P7, P8 and P9: built with the page,
from the constants as they stand, so a changed constant changes the page; the pick's key is search.js's, PICK_KEY), then
F1 to F11 (FORECAST_RULES); the NEVER list as `<ul id="never-words">`, the only place its phrases appear; what is
measured and what is inferred; when the pages show the model's English names (q50: `NamesShown`, given only when the
release used has names on and is shown), the section NAMES_TITLE, four paragraphs of `shopper.words`' (T18-R10, Task
22): their counts (`english_counts`), how they were read before any showed (NAMES_READ), the read before that one
(NAMES_FIRST_READ) and what they cost (NAMES_COST); the law; how to reproduce a page; and the headline basket's method,
`basket.page.method_parts` byte for byte, in a section whose id (`BASKET_SECTION`) is not its inner heading's (S6).

The record page: `scorecard_section`, a function of the scorecard alone, so the guard can render it again from the
site-day file (Task 21): how many columns are tested at once, the model versions scored so far (the scorecard's
`versions_tried`, which counts the versions with a scored day: Task 14's carry), the version in force and the
bootstrap's numbers; "No forecast has been scored yet." before any scored day; then per column its gate, closed (an
open gate stops the page: step one shows no odds), its three conditions and whether each holds, with the reasons; and
per model version the whole and each month (the days on time and late, the scored days, the forecasts, scored and
unscored, the outcome-1 share; the three Brier scores, the model's less each baseline's and the two skills, each with
its 95% interval or "too few days"), the calibration as a table and an inline chart, and a sentence for each bin
holding 1% or more of the version's scored forecasts (`shopper.record.holds_share`). The scorecard has no
column-pooled block to show. After it: "Promotion fine print is not read yet."; the days the ledger names as frozen,
on time (`shopper.freeze.on_time`) and late, the days since the first with no forecasts file, and where the record
starts (the first day frozen on time, F6); every forecasts and scores file and the ledger, linked as test records, not
advice; and the days read with each column's days short of price files, of promotion files, or with no table.

The basket page, `basket.html` (question M (c), (d)): the basket's index page (`basket.page.render_index`) in the site's
frame: the site's head (the stylesheet and the script) in place of the basket's style block, its kind on the body, the
site's band and credit line, an item linked to its product page only when the build has that page, and `formats_note()`
under its table, since the basket keeps each chain's median (the amendment). Never ALWAYS_SENTENCE, which is the product
pages'.

Words. The sentences are `shopper.words`' and `basket.words`', and the method and record pages' own below; they state
no more than the figures shown and the records support. Every page is a pure function of its inputs: the same bytes
whatever order the rows, mappings or files come in.
"""
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from html import escape

from basket.barcode import normalize
from basket.basket_file import Basket
from basket.chains import EXCLUDED, SLUGS
from basket.page import Frame, method_parts, render_index
from basket.stores import Store
from basket.words import CHAIN_NAMES, TITLE as BASKET_TITLE, joined
from shopper.columns import BY_KEY, COLUMNS, FIXED_ON, FLOOR, FORMATS_ON_FIXED_DAY, column_of, columns_of
from shopper.forecast import A_MIN_DAYS, DAYS_SINCE_CAP, FIRST_RECORD_DAY, MAX_HOLES, MODEL_VERSION, N0, TARGET_VERSION
from shopper.freeze import on_time
from shopper.history import READ_DAYS, ColumnDay
from shopper.items import HORIZON, by_number
from shopper.measures import MIN_FRONT_DAYS, RECENT_DAYS, whole
from shopper.product import CHAIN_SPAN, badge_class, page_path
from shopper.record import BIN_OFF, BIN_SHARE, BLOCK, CAL_MAX, DRAWS, GATE_DAYS, LEVEL, MIN_DAYS, SEED, holds_share
from shopper.shell import band, head, page, scan_button, text
from shopper.verdict import (DEAL_MIN, FEW_JUDGED_FROM, FRONT_LIMIT, JUDGED_FROM, SHADES, TWO_SIDED_UNREAD_FROM,
                             DealRow)
from shopper.words import (ALWAYS_SENTENCE, ARRIVAL, BROWSE_LINK, ELSEWHERE, ENGLISH_NOTE, FINE_PRINT, FOLD_INTRO,
                           FROM_FIELDS, FRONT_SUBTITLE, FRONT_TITLE, HIRING, METHOD_TITLE, NAMES_COST,
                           NAMES_FIRST_READ, NAMES_READ, NAMES_TITLE, NEVER, NO_LOWER, NO_VERDICT, NONE_YET,
                           NUMBER_WORDS,
                           RECORD_TITLE, ROOT_LINE, ROOT_TITLE, RUN_LIMIT, RUN_START, SCAN_BUTTON, SEARCH_LABEL,
                           SITE_NAME, STORE_RULES, STORY_HEADING,
                           badge, columns_tested, conditions, credit, date_range, english_counts, formats_note,
                           headline, how_often, last_low, marked_none, no_odds_yet, price_text, promotions_today,
                           reason, sold_at, store_lead, store_promotions_line, unreadable, verdict_words)

BASKET_SECTION = "headline-basket"     # the basket's method on the method page: not its inner heading's id, "basket"
BASKET_PAGE = "the basket page"        # what the basket's method section speaks of on the method page
ON_THIS_PAGE = "On this page"          # the method page's row of links to its sections, spoken, not shown (site look)
GITHUB = HIRING[-1][1]
# The root's own words (store first, q33; provisional until the owner's read): the picker's title is the design's
PICK_TITLE = "Which store are you in?"
# The picker's store types by chain, in the design's order ("What a visitor sees" 1), never COLUMNS' (by name)
PICK_GROUPS = (("shufersal", ("shufersal-deal", "shufersal-express", "shufersal-sheli", "shufersal-universe")),
               ("carrefour", ("carrefour-city", "carrefour-market")), ("ramilevy", ("ramilevy",)),
               ("osherad", ("osherad",)), ("yochananof", ("yochananof",)))
UP = "../"                  # a store type's front page, store/<key>.html, to the site's root
# The store pages' own words (the owner's plain words, 2026-11-10, and store first's): plain labels; the rule in full
# in the fold-out
CLUB_FILTER = "Hide club-only deals"
SPEND_FILTER = "Hide deals with a minimum spend"
NO_DEALS = "No deals to show."                 # no row; the lead line above may still count deals (N, q99)
FRONT_HEADS = ("Product", "Deal", "Price today", "Usually")
RULES_TITLE = "How a deal passes"
CLUB_NOTE = (f'"{CLUB_FILTER}" hides the deals the chains\' fields mark for club members, the chain\'s card holders or '
             "some customers only.")                         # question K: every restricted promotion, `data-club`
SPEND_NOTE = f'"{SPEND_FILTER}" hides the deals whose fields give a minimum spend.'    # `min_spend`, the fields' alone
# the design's Always: the source of every condition, and that the fine print was not read (step one reads none)
CONDITIONS_NOTE = f"The conditions beside each deal are {FROM_FIELDS}; {FINE_PRINT}."
RULES_LINK = f"All the rules: {METHOD_TITLE}"
# The record page's own words
FINE_PRINT_UNREAD = "Promotion fine print is not read yet."
NOTHING_SCORED = "No forecast has been scored yet."
COLUMN_NOTHING_SCORED = "No forecast of this column has been scored yet."
GATE_CLOSED = "Gate: closed."
_BIN_SHARE = whole(100 * Fraction(BIN_SHARE))   # 1: the share of the scored forecasts a checked bin holds, in percent
CONDITIONS = {
    "days": f"At least {GATE_DAYS} scored days of the version in force, each frozen on time",
    "brier": f"The model's Brier score below both baselines', each difference's {LEVEL}% interval wholly below zero",
    "calibration": (f"A calibration error of at most {CAL_MAX}, with no bin holding {_BIN_SHARE}% or more of the "
                    f"scored forecasts off by more than {BIN_OFF}"),
}
TOO_FEW = "too few days"
SCORED_SO_FAR = ("Each column's tables below count only the days whose forecasts file has been scored so far: a "
                 f"day's file is scored {HORIZON} days after it is frozen (the days frozen are counted further down).")
FILES_LABEL = ("These files are this site's test records of its forecasts, published so that anyone can check them; "
               "they are not advice.")
# The method page: Shufersal's formats in no column on the fixed day, named where the design names them
FORMAT_NAMES = {"shufersal": {"6": "Yesh Chesed"}}
FOUR = 4                    # the digits of a figure on the record page
_NINE = NUMBER_WORDS[len(COLUMNS)].lower()


@dataclass(frozen=True)
class StoreFront:
    """A store type's front page's facts, as the build's one pass makes them (the module's docstring)."""
    column: str
    ready: bool                 # column_ready
    rows: tuple[DealRow, ...]   # the list: shopper.verdict.on_list's deals, in front_list order
    deals: int                  # N: shopper.verdict.counted_deal's count, never the rows' (q99)
    checked: int                # M
    days: int                   # the headline's days of prices: shopper.verdict.column_days_tracked (q78)
    promotions: int             # the column's wide promotions running today, distinct by id
    products: int               # their products


@dataclass(frozen=True)
class NamesShown:
    """The method page's counts of the model's English names the pages show (q50, T18-R10), from the names block of
    the site-day file the pages show: the covered products, those showing an English name, those whose name is held
    back, those with none."""
    covered: int
    shown: int
    held: int
    without: int


@dataclass(frozen=True)
class ColumnsToday:
    """The method page's account of the columns that day (`shopper.columns`): each column's included stores by key,
    each chain's included stores in no column by slug, the columns under the floor, and Carrefour's table."""
    members: dict[str, frozenset[str]]
    outside: dict[str, list[Store]]
    under_floor: list[str]
    carrefour: Mapping[str, str]


def _span(value: str) -> str:
    return CHAIN_SPAN.format(text(value))


def _day(day: date) -> str:
    return f"{day:%-d %B %Y}"


def _scroller(label: str, table: str) -> str:
    """A wide table's box, scrolling on a narrow screen and reachable by keyboard, named `label`."""
    return f'<div class="table" tabindex="0" role="region" aria-label="{escape(label)}">{table}</div>'


# A store type's front page

def store_path(column: str) -> str:
    """A store type's front page in the site: store/<column key>.html (search.js's own path for it)."""
    return f"store/{column}.html"


def column_ready(column_days: Mapping[tuple[str, date], ColumnDay], column: str, day: date) -> bool:
    """Whether `column` has a record on at least MIN_FRONT_DAYS of the RECENT_DAYS days before `day`: a product's days
    of records at a column are days the column has a record (P6), so before then none of its products can pass the
    front list's bar (`shopper.verdict.passes_bar`), and its lead line says none can be listed yet."""
    first = day - timedelta(days=RECENT_DAYS)
    held = sum(1 for (key, seen), found in column_days.items()
               if key == column and first <= seen < day and found.record)
    return held >= MIN_FRONT_DAYS


def shown_rows(front: StoreFront, today: ColumnDay) -> tuple[DealRow, ...]:
    """The rows a store page shows (the module's docstring): the first FRONT_LIMIT, none on a hole or a promotion hole;
    the site-day file records the same."""
    if not today.record or today.promo_hole:
        return ()
    return front.rows[:FRONT_LIMIT]


def promotions_shown(front: StoreFront, today: ColumnDay) -> int | None:
    """The store type's count of promotions today, distinct by id, its store page's promotions line's number: the
    front's on a day read; None on a hole or a promotion hole, whose promotions the build does not count
    (`shopper.build`), so on those days the page shows no count rather than a 0."""
    read = today.record and not today.promo_hole
    return front.promotions if read else None


def checked_shown(front: StoreFront, today: ColumnDay) -> int | None:
    """The store type's label figure on the root, the owner's word of 2026-11-22 (q40): its store page's headline's M,
    the products checked, exactly when that headline states one (`shopper.words.store_lead`: a day with a record, no
    promotion hole, the store type ready, and at least one checked); else None, so the label is the name alone, never
    a 0 or a number that counts something else."""
    if today.record and not today.promo_hole and front.ready and front.checked:
        return front.checked
    return None


def _search(up: str, browse: str | None, english: bool) -> str:
    """The search box (search.js, the shell's one script, finds it), directly under it the line on the English names
    when the pages show any (`english`), the scanner's button (q35), before which the script puts the results, and the
    browse link, the last two from the site's root (`up`)."""
    note = f"<small>{text(ENGLISH_NOTE)}</small>" if english else ""
    link = f'<p><a href="{up}{escape(browse)}">{text(BROWSE_LINK)}</a></p>' if browse else ""
    return (f'<section class="search"><label for="q">{text(SEARCH_LABEL)}</label>'
            f'<input id="q" type="search" autocomplete="off">{note}{scan_button(up)}{link}</section>')


def _filters() -> str:
    """The two checkboxes, siblings of the table, so CSS alone filters its rows (the module's docstring)."""
    return (f'<input type="checkbox" id="f-club"><label for="f-club">{text(CLUB_FILTER)}</label>'
            f'<input type="checkbox" id="f-spend"><label for="f-spend">{text(SPEND_FILTER)}</label>')


def _row(row: DealRow) -> str:
    """A deal's row (the module's docstring): the filters read the promotion its verdict judges."""
    found = row.verdict
    struct = found.struct
    marks = (' data-club=""' if struct["restrictions"] else "") + (' data-spend=""' if struct["min_spend"] is not None
                                                                   else "")
    named = conditions(struct)
    said = f"<small>{text('; '.join(named))}</small>" if named else ""
    return (f'<tr data-column="{row.column}"{marks} role="row"><th scope="row" role="rowheader">'
            f'<a href="{UP}{page_path(row.code)}">{_span(row.title)}</a><small>{text(row.code)}</small></th>'
            f'<td role="cell"><span class="badge {badge_class(found)}">{text(verdict_words(found))}</span>{said}</td>'
            f'<td role="cell">{text(price_text(found, found.today_price))}</td>'
            f'<td role="cell">{text(price_text(found, found.usual))}</td></tr>')


def _deals(shown: Sequence[DealRow]) -> str:
    """The filters and the table (the module's docstring), the table writing its roles, which a phone's block layout
    would otherwise take away."""
    heads = "".join(f'<th scope="col" role="columnheader">{text(head)}</th>' for head in FRONT_HEADS)
    body = "".join(_row(row) for row in shown) or (
        f'<tr role="row"><td colspan="{len(FRONT_HEADS)}" role="cell">{text(NO_DEALS)}</td></tr>')
    table = (f'<table class="front" role="table"><thead role="rowgroup"><tr role="row">{heads}</tr></thead>'
             f'<tbody role="rowgroup">{body}</tbody></table>')
    return f'<section class="deals">{_filters()}{_scroller(FRONT_TITLE, table)}</section>'


def _story(row: DealRow) -> str:
    """One of today's deals: the top row's badge, reason, last this low and how often, in the product page's words."""
    found = row.verdict
    lines = "".join(f"<p>{text(line)}</p>" for line in (reason(found), last_low(found), how_often(found)) if line)
    return (f'<h3>{text(STORY_HEADING)}</h3><p class="story-head"><a href="{UP}{page_path(row.code)}">'
            f'{_span(row.title)}</a></p><p class="badge {badge_class(found)}">{text(badge(found))}</p>{lines}')


def _rules(front: StoreFront, today: ColumnDay, shown: Sequence[DealRow], marking_none: Sequence[str]) -> str:
    """The fold-out "How a deal passes" (the module's docstring): closed until opened, with no script."""
    slug = BY_KEY[front.column].slug
    rules = "".join(f"<li>{text(rule)}</li>" for rule in STORE_RULES)
    club = " ".join(part for part in (CLUB_NOTE, marked_none([found for found in marking_none if found == slug]))
                    if part)
    story = _story(shown[0]) if shown else ""
    # the promotions line only on a day read: on a hole or a promotion hole the build counts none (`shopper.build`)
    count = promotions_shown(front, today)
    counts = (f"<p>{text(store_promotions_line(front.column, count, front.products, checked_shown(front, today)))}</p>"
              if count is not None else "")
    return (f'<details><summary>{text(RULES_TITLE)}</summary><p>{text(FOLD_INTRO)}</p><ul>{rules}</ul>'
            f"<p>{text(club)}</p><p>{text(SPEND_NOTE)}</p><p>{text(CONDITIONS_NOTE)}</p>{story}{counts}"
            f'<p class="note">{text(ALWAYS_SENTENCE)}</p>'
            f'<p><a href="{UP}method.html">{text(RULES_LINK)}</a></p></details>')


def _hiring() -> str:
    """The hiring line: its four links side by side, a space between them (the module's docstring; the stylesheet
    spaces them)."""
    links = " ".join(f'<a href="{escape(href)}">{text(label)}</a>' for label, href in HIRING)
    return f'<p class="hiring">{links}</p>'


def _label(key: str, front: StoreFront, today: ColumnDay) -> str:
    """A store type's label in the picker (the module's docstring): its name, then its headline's M when the store
    page states one (`checked_shown`)."""
    count = checked_shown(front, today)
    said = ""
    if count is not None:
        figure, words = promotions_today(count)
        said = f" <small><b>{text(figure)}</b> {text(words)}</small>"
    return f'<li><a href="{store_path(key)}">{text(BY_KEY[key].name)}{said}</a></li>'


def _picker(fronts: Mapping[str, StoreFront], column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> str:
    """The picker (the module's docstring): each chain's heading over its store types' labels, in PICK_GROUPS'
    order."""
    groups = "".join(f'<div class="chain"><h3>{text(CHAIN_NAMES[slug])}</h3><ul>'
                     + "".join(_label(key, fronts[key], column_days[(key, day)]) for key in keys)
                     + "</ul></div>" for slug, keys in PICK_GROUPS)
    return f'<section id="pick" data-page="root"><h2>{text(PICK_TITLE)}</h2>{groups}</section>'


def render_root(day: date, collected_by: str, fronts: Mapping[str, StoreFront],
                column_days: Mapping[tuple[str, date], ColumnDay], english: bool = False) -> str:
    """`index.html` (the module's docstring): `fronts` each store type's front, as the build hands them in;
    `column_days` holding each store type's day, for its label's count; `english` as a store page's."""
    yes, no = ROOT_TITLE.removesuffix("?").split(" or ")
    hero = (f'<div class="hero"><h1><span class="yes">{text(yes)}</span> or <span class="no">{text(no)}</span>?</h1>'
            f'\n<p class="lede">{text(ROOT_LINE)}</p>{_search("", None, english)}</div>')
    parts = [hero, _picker(fronts, column_days, day)]
    parts.append(_hiring())
    links = [(BASKET_TITLE, "basket.html"), (RECORD_TITLE, "record.html"), (METHOD_TITLE, "method.html")]
    return page(SITE_NAME, "\n".join(parts), day, collected_by, links, "front", up="")


def _lead(front: StoreFront, today: ColumnDay) -> str:
    """The lead line, `store_lead`'s words; when it is the headline, its two numbers ("14 of 4,196") in bold."""
    said = text(store_lead(front, today))
    if said == text(headline(front.column, front.deals, front.checked, front.days)):
        numbers = f"{front.deals:,} of {front.checked:,}"
        said = said.replace(numbers, f"<b>{numbers}</b>", 1)
    return said


def render_store(front: StoreFront, column_days: Mapping[tuple[str, date], ColumnDay], day: date, collected_by: str,
                 marking_none: Sequence[str], browse: str | None = None, english: bool = False) -> str:
    """`store/<column>.html` (the module's docstring): `front` the store type's, as the build hands it in;
    `column_days` holding the store type's day; `marking_none` the chains (slugs) whose files mark no restricted
    promotion today; `browse` a browse page's path from the root for the link to them, None when there is none;
    `english` whether the day's pages show the model's English names, for the line under the search box."""
    column = front.column
    name = BY_KEY[column].name
    today = column_days[(column, day)]
    shown = shown_rows(front, today)
    asked, last = FRONT_TITLE.rsplit(" ", 1)          # its last word on the green label
    parts = [f'<p class="at">{text(name)}</p>',
             f'<h1 id="deals">{text(asked)} <span class="yes">{text(last)}</span></h1>',
             f'<p class="sub">{text(FRONT_SUBTITLE)}</p>', _search(UP, browse, english),
             f'<p class="lede">{_lead(front, today)}</p>', _deals(shown),
             _rules(front, today, shown, marking_none)]
    links = [(BROWSE_LINK, browse)] if browse else []
    links += [(BASKET_TITLE, "basket.html"), (RECORD_TITLE, "record.html"), (METHOD_TITLE, "method.html")]
    return page(f"{name} - {SITE_NAME}", "\n".join(parts), day, collected_by, links, "store", up=UP, store=column)


# The method page

COLUMN_INTRO = ("A column is a store format this site shows as its own unit. Shufersal's and Carrefour's formats carry "
                "different promotions and list different prices (measured on the files of 5 and 7 November 2026), so "
                f"each of their formats with at least {FLOOR} included stores on the store lists of {_day(FIXED_ON)} "
                "is a column of its own (the floor below; the smaller ones then are in no column), and every measure "
                "on the front, product and record pages is a column's: which products are covered, listed prices, "
                "promotions listed across a column, the history, the forecasts and the record. The headline basket, "
                "in its section below, takes each chain's median instead. "
                f"{joined([CHAIN_NAMES[slug] for slug in SLUGS if len(columns_of(slug)) == 1])} are each shown as one "
                "format, whole.")
COLUMNS_FIXED = (f"The {_NINE} columns are fixed in the code for target version {TARGET_VERSION}. A format of a "
                 f"chain split into formats is a column when it had at least {FLOOR} included stores on the store "
                 f"lists of {_day(FIXED_ON)}; a chain shown whole is a column whatever its size. A column whose stores "
                 "later fall under that floor stays a column, and is named below; adding or dropping a column is a new "
                 "target version.")
LEFT_OUT_BY_RULE = ("The stores left out by rule are in no column either: the online stores named in the chains' store "
                    "lists, and Shufersal's Be sub-chain (the headline basket's rule B2, its stores named under "
                    "\"Stores left out\" in its section below).")
STORE_779 = ("A store is left out too on a day its price files are named under a sub-chain left out, whatever the "
             "store list says: on 2 and 7 November 2026, Shufersal's store 779, which the store list puts in Shufersal "
             "Express, had its files named under Be's sub-chain. The table above counts by the store list, so such a "
             "store is among its column's included stores there, though none of its files counts.")
CARREFOUR_DRAWN = ("Carrefour's store list names no format. Its stores were grouped by the promotions they carry, "
                   "measured on 5 and 7 November 2026: two stores were joined when at least half of the promotions, "
                   "coupons aside, that either one carries are carried by both, and a group is the stores joined "
                   "directly or through others. Each of the two largest groups is a column, named "
                   "after the word most of its stores' names carry (\"City\" or \"Market\", in Hebrew). A store the "
                   "table does not list is in no column until it is added.")
METHOD_LEDE = ("How these pages are made from the chains' own files: the columns this site shows and their stores, the "
               "rules each number follows, the words the site does not use, and how anyone with the files can make the "
               "same pages. The headline basket's own method comes last.")
NEVER_INTRO = ("This site does not use these words and phrases anywhere but in this list, nor any sentence that gives "
               "a chain a motive:")
MEASURED = ("Measured, from the files by rule: listed prices and their ranges, promotions and their dates, deal prices "
            "where the fields check out, the conditions the fields give, the days tracked, the last day this low, the "
            "days on sale and the last sale (S0, S6 to S8). Computed by rule and named as such: a column's median, "
            "whether a promotion is listed across a column, a product's day prices and usual price, the saving and the "
            "verdict, Deal or No deal (S1 to S5). Inferred, and labelled: the forecast, which no product page shows "
            "before its column's gate opens. Nothing here is read from a promotion's fine print yet.")
LAW = ("The five chains publish these price and promotion files under section 30 of the Food and Pharma Competition "
       "Promotion Law, 2014. Every number here is derived from those files; product and store names are shown as the "
       "chains publish them, and no file and no store's price list is republished.")
_LOW, _HIGH = f"{(100 - LEVEL) / 2:g}", f"{(100 + LEVEL) / 2:g}"
RULES = (
    ("P1 A product.",
     "A barcode that passes the GS1 check digit, leading zeros stripped; a chain's internal codes (weighed produce, "
     "its own codes) are not products here. The site covers a product once, on some day with records, at least half of "
     "a column's stores with a price file list it; from then on it keeps its page, rebuilt every morning, which says "
     "when it was last seen listed across each column."),
    ("P2 Listed price.",
     "A column's listed price for a product on a day is its price as listed in the chain's price files, before "
     "promotions: the median of the product's price across the column's included stores whose latest full price file "
     "that day lists it (with an even count, the mean of the two middle prices), prices of ₪0.01 or less dropped as "
     "placeholders; the lowest and highest store prices are shown beside it. A column whose files that day come from "
     "fewer than half its included stores is a hole: its prices are shown as "
     "from too few files, no listed price is claimed, every promotion that day is shown \"at some stores\", with no "
     "verdict (S4), no promotion is said to be listed to start, and the day counts in no window, front page or "
     "forecast."),
    ("Sold by weight.",                                     # q81: docs/weighed-prices.md, section 3
     "A product is sold by weight at a column when more than half the column's stores listing it that day mark it "
     "weighed in their price files (bIsWeighted 1); exactly half is not enough. Its prices there are then a "
     "kilogram's and say so. The mark alone is read, never the unit beside it. Shufersal's, Rami Levy's and "
     "Yochananof's files name a kilogram on such rows. Osher Ad's name a unit and some Carrefour stores' a litre or a "
     "metre: there, that the price is a kilogram's is this site's reading, checked against the other chains' "
     "kilogram prices on 3 December 2026."),
    ("P3 A promotion.",
     "A promotion in a chain's full promotion files of the day (each counted store's latest), linked to the product's "
     "barcode through its groups' items, whose start is on or before the day and whose end is on or after it. A "
     "column's counted stores are its stores whose price file counts that day (P2). A promotion is listed across a "
     "column when the promotion files of at least half those stores carry it; one carried by fewer is shown \"at some "
     "stores\" and never ranked. Coupons are counted and never shown, and so are promotions holding a link of "
     "RewardType 12 (a reward on a whole basket) or 6 (which this site reads as a gift). A link of RewardType 0 "
     "carries no price: an item named only by such links shows its promotion with \"price not read\" and is not on "
     "promotion."),
    ("P4 Deal price.",
     "The price per unit after the promotion, per kilogram when the item is weighed, when buying the least that "
     "qualifies: a fixed price (RewardType 3) is the link's DiscountedPrice; \"N for ₪M\" (1 and 10) is M ÷ N, shown "
     "with \"buy N\"; on a weighed item, of either kind, the chain's own price per kilogram, DiscountedPricePerMida, "
     "says what DiscountedPrice buys (if that figure is within ₪0.01 of DiscountedPrice, one kilogram; if not, but "
     "that figure is within ₪0.01 of DiscountedPrice ÷ MinQty, MinQty kilograms, read as \"N for ₪M\"; if neither, "
     "the price is not read); percent off (2) is the median of the counted stores' own "
     "DiscountedPrice, its lowest and highest shown, and it must agree with the rate: within ₪0.01 of the column's "
     "listed price × (1 − DiscountRate ÷ 100), rounded to agorot. A deal on a further item (\"the second at "
     "half price\", \"1 + 1\") is read as the whole deal, \"2 for ₪149.85\", when the fields give the further item's "
     "price or say it is free; otherwise (\"3 + 1 free\" at one chain) its price is not read. Where such a deal spans "
     "several products, the price shown is for buying this product alone. Every deal must be above ₪0.01 "
     "and below twice the listed price. A deal that fails a check, "
     "or whose fields give no price, is shown as \"price not read\" and never ranked. A deal price is kept exactly, as "
     "a fraction; the pages show it to the agora, and every comparison a page states is worked on the figures it "
     "shows."),
    ("P5 Conditions.",
     "Who a promotion is for comes from its ClubID field, every code in it: 1 club members only, 2 the chain's card "
     "holders only, 3 some customers only, and a programme named under code 0 some customers only; every programme's "
     "name is shown as the chain publishes it. A minimum spend is the largest MinPurchaseAmount above zero on any of "
     "the promotion's groups. The fine print is not read yet. On a product page, the fold-out lists every promotion "
     "running today with each of these conditions and its source, \"from the chain's fields\", and "
     f"\"{FINE_PRINT}\"; beside the verdict, the conditions of the promotion it judges are in shopper words. A "
     "store page names its deals' conditions in shopper words and says once, in its fold-out: "
     f"\"{CONDITIONS_NOTE}\""),
    ("P6 Windows.",
     f"The past {RECENT_DAYS} and {READ_DAYS} days are the calendar days before the page's day, counting only the days "
     "on which the column has a record and the product a listed price; holes are skipped, never filled. The front "
     f"page's list counts such days in the past {RECENT_DAYS}; the verdict counts its days tracked (S0) in the past "
     f"{READ_DAYS}, and every count a page gives over them says how many days it is out of (S8)."),
    ("P10 A format change.",
     "A promotion file whose fields differ from what the chain's files were seen to carry, or a RewardType, ClubID or "
     "DiscountType value not seen, or an IsGiftItem of another form, stops that chain's promotions for the day with an "
     "error naming the field. Its prices still build, every section of its columns says so (\""
     f"{unreadable('carrefour')}\" for Carrefour), and the day is none of its columns' days tracked (S0) and a hole "
     "for their forecasts."),
)
FORECAST_RULES = (
    (f"F1 Target, version {TARGET_VERSION}.",
     "For a product at a column on day d: 1 if a promotion carried by at least half the column's counted stores, with "
     "a price effect on the item (a link of RewardType 1, 2, 3 or 10; club-only and \"price not read\" included), is "
     f"listed in the morning full files of at least one of days d + 1 to d + {HORIZON}, else 0. A new definition is a "
     "new target version; no later reading changes a past outcome."),
    ("F2 Who gets a forecast.",
     "Every covered product listed across a column on day d and not on a promotion listed across it that day, on a day "
     "the column has a record and its promotions were read; a product with a promotion listed to start in d + 1 to "
     f"d + {HORIZON} gets none, and its page says when it is listed to start. A column's forecasts start on its "
     f"{FIRST_RECORD_DAY}th day of records, once it has a closed day to learn from."),
    ("F3 Inputs pinned to the day.",
     f"A forecast for day d reads only the files of days up to d, and learns only from past days t whose {HORIZON} "
     f"days have closed by then (t at most d − {HORIZON}), within the {READ_DAYS} days read and with at most "
     f"{MAX_HOLES} holes in their window."),
    (f"F4 Model, version {MODEL_VERSION}.",
     "For each column, the share of outcome 1 over its closed days among the products with the same days since their "
     f"last run (S7) ended (0 to {DAYS_SINCE_CAP}, more counted as {DAYS_SINCE_CAP}, or no run seen), blended with the "
     "product's own share (baseline A) by weight n ÷ (n + n0): n the product's closed days, n0 = "
     f"{N0}, fixed before the version's first frozen day."),
    ("F5 Two baselines.",
     "A, the product's base rate: its share of outcome 1 over its closed days, or the column's share with fewer than "
     f"{A_MIN_DAYS}. B, \"the last gap repeats\": with two or more runs seen, the next is taken to start at the last "
     "run's end plus the days from the end of the run before it to the start of the last; B says yes when that falls "
     f"in d + 1 to d + {HORIZON}, and is scored as the column's share of outcome 1 over its closed days on which B "
     "gave the same answer. Both are frozen beside the model and scored on the same forecasts."),
    ("F6 The daily freeze.",
     "Each day's forecasts file is written once, in the archive, write-once and locked, and published with the same "
     "bytes (forecasts/<day>.csv.gz); a later run with other rows stops. A day counts only when its file was stored "
     "before midnight ending it, Israel time, by the storage's clock, not the writer's. The ledger, "
     "forecasts/ledger.csv, gains a line per frozen day (the day, the file's SHA-256 and its storage time) and only "
     "grows. The record starts on the first day frozen on time."),
    ("F7 Scoring.",
     f"Day d's forecasts are scored once day d + {HORIZON}'s files are in, against F1's outcome, and the scores file "
     "(scores/<day>.csv.gz) is written once, each row with its outcome and its evidence (the first day in the window a "
     "promotion was listed across the column, and its PromotionID) or why it is unscored. A forecast whose window "
     f"holds more than {MAX_HOLES} holes is unscored and counted, the same for the model and both baselines. The Brier "
     "score is the mean of (p − outcome)² over a day's scored forecasts, then over days; the skill against a baseline "
     "is 1 − the model's Brier score ÷ the baseline's."),
    ("F8 Intervals and calibration.",
     f"Intervals come from a moving-block bootstrap over the scored days: blocks of {BLOCK} consecutive scored days, "
     f"{DRAWS:,} draws, seed {SEED}; {LEVEL}% intervals from the {_LOW}th and {_HIGH}th percentiles, none under "
     f"{MIN_DAYS} scored days. Calibration buckets the scored forecasts by the model's probability into ten bins of "
     "width 0.1; the calibration error is the count-weighted mean absolute gap between a bin's mean forecast and its "
     "share of outcome 1. With the published forecasts and scores files and this code, anyone gets the same tables, "
     "and the same intervals to rounding, on Python 3.13."),
    ("F9 The gate.",
     "A column's product pages show odds only when all of these hold for that column, and then only on the owner's go: "
     f"at least {GATE_DAYS} scored days of the model version in force, each frozen on time; the model's Brier score "
     f"below both baselines', with the {LEVEL}% interval of each difference wholly below zero; and a calibration error "
     f"of at most {CAL_MAX}, with no bin holding {_BIN_SHARE}% or more of the scored forecasts off by more than "
     f"{BIN_OFF}. A new version (new constants or a new target) starts its count from zero, and every version's days "
     "stay on the record page. In this version of the site no gate opens."),
    ("F10 Before the gate.",
     "While a column's gate is closed, its sections on a product page show the verdict and the measured history "
     "(S4 to S8) and, in the fold-out, the fixed sentence that begins "
     f"\"{no_odds_yet('shufersal-deal').split('. ')[0]}.\", with no other odds word; the record page shows the "
     "scorecard, the gate's conditions and which hold, and the files, as test records, not advice."),
    ("F11 How the record is shown.",
     "Per column, per month and in all, per model version: the days frozen on time and late, and the days scored; the "
     "forecasts scored and unscored; the share of outcome 1; the Brier scores of the model and both baselines, their "
     "differences and the skills, with intervals; the calibration table and chart, and a sentence for each bin holding "
     f"{_BIN_SHARE}% or more of the scored forecasts."),
)
PICK_KEY = "store"          # search.js's PICK_KEY, the one key the pick is kept under (a test reads both)
AGORA = Decimal("0.01")


def _bands() -> str:
    """S5's bands, from SHADES' floors as they stand: "₪1.00 to ₪2.99, ₪3.00 to ₪4.99 and ₪5.00 or more"."""
    floors = sorted(floor for floor, _ in SHADES)
    return joined([f"₪{low} to ₪{high - AGORA}" for low, high in zip(floors, floors[1:])] + [f"₪{floors[-1]} or more"])


def judged_note() -> tuple[str, str]:
    """The dated note on when a sale can be a deal (q79 and q99: docs/few-stores.md, "Method page"; q101:
    docs/two-sided-deals.md, "What moves"), its first sentence and the rest: "The front page's list" gives both, where
    N and M are defined, and S4 the first alone (the owner, 2026-12-08: docs/honest-verdicts.md, section 6), so the
    page gives the note in full once. The price test holds from JUDGED_FROM; the test of the number of stores held from
    JUDGED_FROM to the day before FEW_JUDGED_FROM, the first page day built without it; what a second item costs is
    not read as the price of one from TWO_SIDED_UNREAD_FROM (P4 says how such a sale is read: docs/whole-deal.md), and
    since the days before it were not read again, it stays among a page's past prices to the last page day whose
    READ_DAYS before it hold one of them. N changes across each of the three days, named once where two are one. Short
    on purpose (the owner, 2026-12-29). The days are read as the page is built and written as the page writes a day
    (`_day`)."""
    day = _day(JUDGED_FROM)
    last = _day(FEW_JUDGED_FROM - timedelta(days=1))
    unread = _day(TWO_SIDED_UNREAD_FROM)
    read_until = _day(TWO_SIDED_UNREAD_FROM + timedelta(days=READ_DAYS - 1))
    changed = [_day(found) for found in sorted({JUDGED_FROM, FEW_JUDGED_FROM, TWO_SIDED_UNREAD_FROM})]
    return (f"From {day}, a sale is a Deal only when "
            "the sale price is below the listed price that day; otherwise it is No deal.",
            f"From {day} to {last}, a sale was also No deal when fewer than half the store type's stores with a price "
            f"file listed the product that day; before {day} neither test applied. "
            f"From {unread}, a sale that needs a second item (\"the second at half price\", \"3 + 1 free\") is no "
            f"longer read as the price of one. Charts may show such prices from earlier days until {read_until}. "
            f"So N is not like for like across {', or across '.join(changed)}.")


def store_rules() -> tuple[tuple[str, str], ...]:
    """S0 to S8, the front page's list, the pick (docs/store-first.md, "The rules", "The front page's list" and "Q2's
    one script"; as built: `shopper.verdict`'s docstring, the store pages' and search.js's) and the barcode scanner
    (q35: docs/barcode-scanner.md, "What the shopper sees", the method page's entry, as docs/barcode-scanner-plan.md's
    "Questions for the owner" 1 words it) and when the day's new prices come (q78: docs/honest-verdicts.md, section 3:
    the run's start, that it takes a few minutes and RUN_LIMIT at most, and that until it ends a page may still show
    the day before: the owner, 2026-12-08, the design's section 6), in plain words. Built when the page is, from the
    code's constants as they stand (DEAL_MIN, SHADES, READ_DAYS, MIN_FRONT_DAYS, RECENT_DAYS, FRONT_LIMIT, JUDGED_FROM,
    FEW_JUDGED_FROM, TWO_SIDED_UNREAD_FROM, RUN_START, RUN_LIMIT) and the words the pages say (NO_VERDICT, NONE_YET,
    SCAN_BUTTON, ARRIVAL), so a changed constant or word changes the page. `shopper.verdict`'s S9 is no rule of its own
    here: S4 states it, a No deal with no saving and its reason (NO_LOWER, the product page's words), in its place among
    the plain lines, and "The front page's list" counts it in M. A product few stores sell (q99) changes no verdict: S4
    says its part names how many do (`shopper.words.sold_at`), and "The front page's list" that it is left off the list
    and counted in N.
    S4 gives the dated note's first sentence, "The front page's list" the note in full (`judged_note`)."""
    judged, before = judged_note()
    return (
        ("S0 Days tracked.",
         f"A product's days tracked at a column are the days, of the {READ_DAYS} before the page's day, on which the "
         "column has a record (P2), its promotions were read (the chain's files read, P10, and promotion files from at "
         "least half its counted stores) and the product has a listed price there. A day not tracked is left out of "
         "the usual price, \"Last this low\", \"How often on sale\" and every count of days tracked. In the price "
         "chart it has no price: between two days with a price, the line goes on dotted over seven days or fewer in "
         "a row with none, and stops for more."),
        ("S1 Day price.",
         "On a day tracked, the lower of the listed price and the lowest price among the promotions that count that "
         "day (S3), each as shown, to the agora. A day on a promotion listed across the column (P3) of which none "
         "counts, its price not read (P4), is a sale day of unknown price: it has no day price, and it counts as on "
         "sale (S7)."),
        ("S2 Usual price.",
         "What the product usually costs at the column: the middle of the day prices over the days tracked in the "
         f"{READ_DAYS} days before the page's day, the page's day left out; with an even number of days, the higher of "
         "the two middle values, so a product at one listed price and on sale on exactly half its days keeps that "
         "listed price as its usual price. A sale day of unknown price has no day price, so it is left out. Since a "
         "day price takes the day's sale price, the usual price includes sales (\"Usually ₪11.90, sales "
         "included\")."),
        ("S3 Today's price.",
         "The lowest price per unit, or per kilogram when the item is weighed (P4), among today's promotions that "
         "count: listed across the column (P3), their price read (P4), with a price effect (RewardType 1, 2, 3 or 10, "
         "as in F1) and running today. Today's price is that promotion's price as shown, to the agora. Club-only and "
         "buy-N promotions count, their conditions from the chain's fields (P5) named beside the verdict (\"Club "
         "members only\", \"2 for ₪26.00\"). With none counting, today's price is the listed price (S6), unless one "
         "listed across the column runs with its price not read: then there is no price today."),
        ("S4 Verdict.",
         "Deal when the saving, the usual price less today's price, "
         f"is ₪{DEAL_MIN} or more, worked on the figures as shown (\"3 for ₪10.00\" is ₪3.33 a unit, P4); No deal "
         "otherwise. A product page's badge names the store type (\"At Carrefour Market: DEAL · ₪1.90 off\"; under "
         "\"Elsewhere today\" each badge also gives that store type's price today, and the conditions that price "
         "needs, if any: \"Rami Levy · ₪7.00 · DEAL · ₪1.90 off\"), as does a store page's \"One of today's "
         "deals\"; a store page's rows leave it out (\"DEAL · ₪1.90 off\"), the page being that store type's. A No "
         "deal's reason, when it has a saving, "
         "says on how many days it was at today's price or less when that is at or above the usual price (\"It's been "
         "₪10.90 or less on 9 of the 9 days tracked.\"), else how little it is below it (\"Only ₪0.40 below its "
         "usual ₪3.20 (12 days tracked).\"). Before the saving is worked out, the first of these that applies gives "
         "the call, a plain line and no verdict, or a No deal with no saving whose reason is the test its sale fails: "
         "too few files today (P2); not sold there "
         "today, with the last day it "
         f"was listed across the column; \"{NO_VERDICT['unread_today']}\" (P10, or promotion files from fewer than "
         "half its counted stores); with no promotion counting today, "
         f"\"{NO_VERDICT['price_unread']}\" when one listed across the column runs with its price not read, "
         f"\"{NO_VERDICT['some_stores']}\" when one runs at fewer than half the stores, else "
         f"\"{NO_VERDICT['no_sale']}\"; with one counting, "
         f"No deal when today's price is not below the listed price, both as shown (\"{NO_LOWER}\"); "
         f"\"{NO_VERDICT['new']}\" when the column's files list the product on no "
         f"earlier day read; \"{NO_VERDICT['mostly_unknown']}\" when the sale days of unknown price are more than "
         f"half the days tracked; \"{NO_VERDICT['no_history']}\" when no day tracked has a day price. "
         "When a promotion counts today and fewer than half the column's stores with a price file list the product "
         "(P1), the product page also says how many do, under the verdict or the plain line "
         f"(\"{sold_at('carrefour-city', 20, 74)}\"); that changes no verdict. "
         f"{judged}"),
        ("S5 Shade.",
         f"A Deal's badge is a shade of green by its saving, one for each band: {_bands()}; a No deal's badge is "
         "yellow. Every Deal and No deal badge writes its verdict in words, a Deal's with the shekels off "
         "(\"NO DEAL\" has none), so colour is never the only signal, and each badge's text contrasts at least 4.5:1 "
         "with its background, in the light and the dark theme."),
        ("S6 Last this low.",
         "Today's price here is S3's when a promotion counts, else the listed price, and none when one listed across "
         "the column runs with its price not read (S3). The latest day tracked whose day price is at or below it, "
         "with that price (\"Last this low: 12 October, at ₪9.90.\"), or, when none is, "
         "\"Lowest in the 10 days tracked.\", counting the days tracked with a day price, named as days with a known "
         "price when some have none (\"Lowest in the 83 days with a known price.\"). When today is on sale, only the "
         "days tracked before this sale count, this sale being S7's (its run of days on sale reaching the last day "
         "tracked), and the line says so: \"Last this low before this sale: 27 November, at ₪19.90.\" or \"Lowest in "
         "the 22 days before this sale.\" Said only when today's price is known and some day tracked that it "
         "looks at has a day price."),
        ("S7 How often on sale.",
         "Of the days tracked, on how many the product was on a promotion listed across the column (P3), its price "
         "read or not (\"On sale on 12 of the 60 days before today.\"). A run is the days tracked on sale in a row; a "
         "day not tracked neither ends nor extends one. When today is on sale and the latest run reaches the last day "
         "tracked, that run is this sale, not the last one. The last sale's last day is given, with its day price "
         "when it was read: \"The last sale before this one ended 12 October, at ₪9.90.\" (\"The last sale "
         "ended …\" when today is not on sale). On a day with too few files, not sold, "
         "or with its promotions not read, only the count is given. The forecast's runs (F4, F5) are these runs."),
        ("S8 Days tracked.",
         "Every reason beside a verdict worked from the saving names the days it rests on, the days tracked with a "
         "day price: \"days "
         "tracked\" when every day tracked has one (\"Usually ₪11.90, sales included (9 days tracked).\"), else their "
         "own count, since a sale day of unknown price (S1) has none (\"Usually ₪22.90, sales included (83 days with "
         "a known price).\"), so a page never shows two different numbers both called days tracked. \"How often on "
         "sale\" counts out of every day tracked, so a short history shows on the page itself. A No deal with no "
         "saving (S4) names the test its sale fails instead."),
        ("The front page's list.",
         "Each store type has a front page of its own, store/<key>.html. A product is listed there when its verdict "
         f"there is Deal (S4), it has a listed price there on at least {MIN_FRONT_DAYS} of the {RECENT_DAYS} days "
         "before the page's day, counting the days the column has a record (P6), and at least half the column's stores "
         "with a price file list it that day (P1). The list is sorted by the saving as "
         f"shown, largest first, then by barcode as a number; the top {FRONT_LIMIT} are shown, and every other "
         "product is a search away. In the headline, \"At Carrefour Market today: N of M "
         "products on sale are actually deals. Based on D days of prices.\", N is every product whose verdict there is "
         "Deal and that passes the same bar of days, listed or not, "
         "M every product with a "
         "promotion counting today (S3) that passes the same bar, a No deal with no saving among them "
         "(S4), and D the store type's days "
         f"tracked: the days of the {READ_DAYS} before the page's day on which the column has a record and its "
         "promotions were read, S0 without the product's own listing, so the most days any verdict on the page "
         f"rests on. {judged} {before} On a day with too "
         "few files (P2) or its "
         "promotions not read, the page lists no deal and says why; until the column has a record on "
         f"{MIN_FRONT_DAYS} of the {RECENT_DAYS} days before the page's day, it says \"{NONE_YET}\""),
        ("The store you pick.",
         f"The root page asks \"{PICK_TITLE}\" and lists the {_NINE} columns, the shopper pages' store types, by "
         "chain, each a link to its front page labelled with its name and the M of its headline (\"The front page's "
         "list\"), or with its name alone where the headline states none. Opening a store type's front page picks it, "
         "and so does tapping a "
         "store type's badge on a product page while nothing is picked. The pick is kept in this browser's local "
         f"storage, under the one key \"{PICK_KEY}\", and sent nowhere: the site's one script, search.js, reads it "
         "only to offer the picked front page first on the root page (\"Your store\"), to name it in the header "
         "beside a \"change\" link back to the picker, and to arrange a product page, the picked store type's part "
         f"with the others as badges under \"{ELSEWHERE}\". Where storage is blocked the site forgets the pick; with "
         "the script blocked, a product page shows every one of its parts, and the root's links still reach each "
         "front page."),
        ("Scanning a barcode.",
         f"On a store type's front page, a product's page and the root page, \"{SCAN_BUTTON}\" opens this device's "
         "camera and reads a product's barcode from its picture, on the device itself: no picture is sent or kept, "
         "and the camera stops when the view closes, a page opens or the page is hidden. A code counts when its check "
         "digit holds, it is the only one in the picture and it reads the same twice in a row; the site is then asked "
         "for that product's page, as for a typed barcode. Where the browser has no barcode reader of its own, the "
         "site serves one: zxing-cpp (Apache License 2.0) through the barcode-detector library (MIT License), both "
         "from this site, with their licence texts beside them (assets/LICENSE-zxing-cpp.txt and "
         "assets/LICENSE-barcode-detector.txt)."),
        ("New prices each day.",
         f"Every page is built anew each day by a run that starts at {RUN_START} Israel time and takes a few minutes, "
         f"{RUN_LIMIT} at most. Until it ends, a page may still show the day before, under that day's date, so each "
         f"page's header says when the new prices come: \"{ARRIVAL}\""),
    )

def _section(id_: str, heading: str, *parts: str) -> str:
    return f'<section id="{id_}"><h2>{text(heading)}</h2>{"".join(parts)}</section>'


SECTION_HEAD = re.compile(r'<section id="([^"]+)"><h2>(.*?)</h2>')     # a method section's id and heading, as written


def _section_links(sections: Sequence[str]) -> str:
    """The method page's row of links to its own sections (the module's docstring): each section's id and heading read
    from the section as written, in order, so a link's words are its section's heading whatever it says."""
    links = "".join(f'<li><a href="#{found[1]}">{found[2]}</a></li>'
                    for found in (SECTION_HEAD.match(section) for section in sections))
    return f'<nav class="toc" aria-label="{escape(ON_THIS_PAGE)}"><ol>{links}</ol></nav>'


def _stores_of(column) -> str:
    """How a column's stores are chosen, in the method page's table."""
    if column.sub_chain is not None:
        return f"sub-chain {column.sub_chain} on the chain's latest store list"
    if len(columns_of(column.slug)) > 1:
        return "Carrefour's table, below"
    return "every included store"


def _left_out_in_columns(exclusions: Mapping[str, Sequence[Store]], table: Mapping[str, str]) -> str:
    """The stores left out by rule whose part of the store list is a column's, each with that column."""
    named = [f"{CHAIN_NAMES[slug]}'s store {store.id} ({BY_KEY[key].name})"
             for slug in SLUGS for store in exclusions.get(slug, ())
             if store.id in EXCLUDED[slug].stores and (key := column_of(slug, store, table)) is not None]
    if not named:
        return ""
    return f"<p>Of them, these are on the store list in a column's part and left out of it: {text(joined(named))}.</p>"


def _columns_section(columns: ColumnsToday, exclusions: Mapping[str, Sequence[Store]]) -> str:
    rows = "".join(f"<tr><td>{text(column.name)}</td><td>{text(CHAIN_NAMES[column.slug])}</td>"
                   f"<td>{text(_stores_of(column))}</td><td>{len(columns.members.get(column.key, ()))}</td></tr>"
                   for column in COLUMNS)
    table = ('<table class="columns"><thead><tr><th scope="col">Column</th><th scope="col">Chain</th>'
             '<th scope="col">Its stores</th>'
             '<th scope="col">Included stores on the chain\'s latest store list</th></tr></thead>'
             f"<tbody>{rows}</tbody></table>")
    return _section("columns", "What a column is", f"<p>{text(COLUMN_INTRO)}</p>", f"<p>{text(COLUMNS_FIXED)}</p>",
                    _scroller("The columns", table),
                    f"<p>{text(LEFT_OUT_BY_RULE)}</p>", _left_out_in_columns(exclusions, columns.carrefour),
                    f"<p>{text(STORE_779)}</p>")


def _carrefour_section(table: Mapping[str, str]) -> str:
    lines = []
    for column in columns_of("carrefour"):
        ids = sorted((store for store, key in table.items() if key == column.key), key=by_number)
        said = f"{'store' if len(ids) == 1 else 'stores'} {joined(ids)}" if ids else "no store"
        lines.append(f"<p><b>{text(column.name)}</b>: {text(said)}.</p>")
    return _section("carrefour", "Carrefour's two columns, store by store", f"<p>{text(CARREFOUR_DRAWN)}</p>", *lines)


def _fixed_day_outside() -> str:
    """The formats in no column on the day the nine were fixed, from `shopper.columns.FORMATS_ON_FIXED_DAY`."""
    chosen = {column.sub_chain for column in columns_of("shufersal")}
    small = sorted(((key, count) for key, count in FORMATS_ON_FIXED_DAY["shufersal"].items() if key not in chosen),
                   key=lambda pair: (-pair[1], by_number(pair[0])))
    names = FORMAT_NAMES["shufersal"]
    shufersal = joined([f"sub-chain {key} ({names[key] + ', ' if key in names else ''}{count} "
                        f"{'store' if count == 1 else 'stores'})" for key, count in small])
    keys = {column.key for column in columns_of("carrefour")}
    carrefour = joined([f"the {name} ({count} {'store' if count == 1 else 'stores'})"
                        for name, count in FORMATS_ON_FIXED_DAY["carrefour"].items() if name not in keys])
    return (f"On the store lists of {_day(FIXED_ON)}, Shufersal's included stores in no column were those of "
            f"{shufersal}, each format under the floor; Carrefour's, over 5 and 7 November 2026, were {carrefour}. No "
            "product page shows them; the headline basket counts them in its chains' medians.")


def _outside_section(columns: ColumnsToday) -> str:
    parts = [f"<p>{text(_fixed_day_outside())}</p>"]
    for slug in SLUGS:
        stores = sorted(columns.outside.get(slug, ()), key=lambda store: by_number(store.id))
        if not stores:
            continue
        by_sub_chain = any(column.sub_chain is not None for column in columns_of(slug))
        items = "".join(f"<li>store {text(store.id)}"
                        + (f", sub-chain {text(store.sub_chain or 'none')}," if by_sub_chain else "")
                        + f" {_span(store.name)}</li>" for store in stores)
        count = f"{len(stores)} {'store' if len(stores) == 1 else 'stores'}"
        parts.append(f"<p>{text(CHAIN_NAMES[slug])}: {count} in no column today.</p>"
                     f"<details><summary>The {count} by id</summary><ul>{items}</ul></details>")
    if len(parts) == 1:
        parts.append("<p>Every included store is in a column today.</p>")
    return _section("outside", "Included stores in no column", *parts)


def _floor_section(columns: ColumnsToday) -> str:
    lines = [f"<p>{text(BY_KEY[key].name)}: {len(columns.members.get(key, ()))} included stores today, under the floor "
             f"of {FLOOR}; it stays a column, since the {_NINE} are fixed for target version {TARGET_VERSION}."
             "</p>" for key in columns.under_floor]
    return _section("floor", "Columns under the floor today", *lines or [
        f"<p>No column of a chain split into formats has fewer than {FLOOR} included stores today.</p>"])


def _rules_section() -> str:
    rules = "".join(f"<li><b>{text(name)}</b> <span>{text(said)}</span></li>"
                    for name, said in (*RULES, *store_rules(), *FORECAST_RULES))
    return _section("rules", "The rules", f'<ol class="rules">{rules}</ol>')


def _never_section() -> str:
    items = "".join(f"<li>{text(phrase)}</li>" for phrase in NEVER)
    return _section("never", "Words this site does not use", f"<p>{text(NEVER_INTRO)}</p>",
                    f'<ul id="never-words">{items}</ul>')


def _reproduce_section(day: date, code_sha: str) -> str:
    site_day = f"site-days/{day.isoformat()}.json"
    # the archive holds no day before the collector's first morning, 1 November 2026: the build reads such a day as a
    # hole (the owner, 2026-11-10)
    take = (f"Take each chain's full price and promotion files and its store list of every day from {READ_DAYS} days "
            "before this site's first day to the day (this site has none from before 1 November 2026, when its "
            "collection began, and reads such a day as one without records), as the chains published them, this "
            f"site's code on GitHub at the fingerprint {code_sha}")
    same = ("and the rules above: the same files and code give the same numbers on every page, the record's "
            f"intervals to rounding (F8). A page's measures read the day and the {READ_DAYS} days before it; which "
            "products have a page, their names and sizes, and when each was last seen listed across a column come from "
            "a record carried from day to day since the site's first. The day's inputs are named in")
    rest = ("; the forecasts and scores files and the ledger, linked from the record page, let anyone recompute the "
            "record.")
    return _section("reproduce", "To reproduce a page",
                    f'<p>{text(take)} (<a href="{escape(GITHUB)}">{text(GITHUB)}</a>), {text(same)} '
                    f'<a href="{site_day}">{site_day}</a>{text(rest)}</p>')


def _names_section(names: NamesShown) -> str:
    """The model's English names the pages show (q50, the product-names plan's Tasks 18 and 22, T18-R3 and T18-R10):
    their counts, how they were read, the read before it and what they cost, a paragraph each; never the scorecard,
    which goes in the README alone (the owner, 2026-12-24)."""
    said = (english_counts(names.covered, names.shown, names.held, names.without), NAMES_READ, NAMES_FIRST_READ,
            NAMES_COST)
    return _section("names", NAMES_TITLE, *(f"<p>{text(sentence)}</p>" for sentence in said))


def render_method(basket: Basket, exclusions: Mapping[str, Sequence[Store]], columns: ColumnsToday, day: date,
                  collected_by: str, code_sha: str, public: dict, names: NamesShown | None = None) -> str:
    """`method.html` (the module's docstring): `exclusions` each chain's stores left out by rule, by slug; `code_sha`
    the site's code fingerprint; `public` the basket's day as its pages show it, for its method's parts; `names` the
    counts of the model's English names the pages show, None for no section."""
    sections = [_columns_section(columns, exclusions), _carrefour_section(columns.carrefour), _outside_section(columns),
                _floor_section(columns), _rules_section(), _never_section(),
                _section("measured", "Measured and inferred", f"<p>{text(MEASURED)}</p>"),
                *([] if names is None else [_names_section(names)]),
                _section("law", "The law", f"<p>{text(LAW)}</p>"), _reproduce_section(day, code_sha),
                f'<section id="{BASKET_SECTION}"><h2>{text(BASKET_TITLE)}</h2>'
                f'{"".join(method_parts(basket, exclusions, public, BASKET_PAGE))}</section>']
    parts = [f"<h1>{text(METHOD_TITLE)}</h1>", f'<p class="lede">{text(METHOD_LEDE)}</p>', _section_links(sections),
             *sections]
    links = ((RECORD_TITLE, "record.html"), (BASKET_TITLE, "basket.html"))
    return page(f"{METHOD_TITLE} - {SITE_NAME}", "\n".join(parts), day, collected_by, links, "method", up="")


# The record page

def _figure(value: str | Decimal | None, places: int = FOUR) -> str:
    """A record's number as the page shows it: `places` decimals, half up; "none" for none."""
    if value is None:
        return "none"
    return str(Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def _percent(share: Fraction | str | None) -> str:
    return "none" if share is None else f"{whole(100 * Fraction(share))}%"


def _month(month: str) -> str:
    return f"{date.fromisoformat(month + '-01'):%B %Y}"


def _interval(intervals: dict | None, name: str) -> str:
    if intervals is None:
        return f"<small>{text(TOO_FEW)}</small>"
    span = intervals[name]
    if span is None:
        return "<small>no interval</small>"
    return f"<small>{LEVEL}%: {span['low']:.{FOUR}f} to {span['high']:.{FOUR}f}</small>"


def _counts_row(period: str, record: dict) -> str:
    cells = (record["days_on_time"], record["days_late"], record["days_scored"], f"{record['forecasts']:,}",
             f"{record['scored']:,}", f"{record['unscored']:,}", _percent(record["outcome_1_share"]))
    return f'<tr><th scope="row">{text(period)}</th>{"".join(f"<td>{cell}</td>" for cell in cells)}</tr>'


def _scores_row(period: str, record: dict) -> str:
    brier, skill, spans = record["brier"], record["skill"], record["intervals"]
    if brier is None:
        cells = ["<td>none</td>"] * 7
    else:
        model, a, b = (Decimal(brier[key]) for key in ("model", "a", "b"))
        cells = [f"<td>{_figure(model)}</td>", f"<td>{_figure(a)}</td>", f"<td>{_figure(b)}</td>",
                 f"<td>{_figure(model - a)}{_interval(spans, 'model_minus_a')}</td>",
                 f"<td>{_figure(model - b)}{_interval(spans, 'model_minus_b')}</td>",
                 f"<td>{_figure(skill['a'])}{_interval(spans, 'skill_a')}</td>",
                 f"<td>{_figure(skill['b'])}{_interval(spans, 'skill_b')}</td>"]
    return f'<tr><th scope="row">{text(period)}</th>{"".join(cells)}</tr>'


def _calibration(name: str, calibration: dict, scored: int) -> str:
    """The calibration's table, its chart (hidden from screen readers: the table says the same) and a sentence for
    each bin holding 1% or more of the version's scored forecasts."""
    rows, points, said = [], [], []
    for row in calibration["bins"]:
        span = f"{row['low']} to {row['high']}"
        filled = row["count"] > 0
        rows.append(f'<tr><th scope="row">{span}</th><td>{row["count"]:,}</td>'
                    f"<td>{_figure(row['mean_p'], 3) if filled else 'none'}</td>"
                    f"<td>{_figure(row['share'], 3) if filled else 'none'}</td></tr>")
        if filled:
            x, y = Decimal(row["mean_p"]) * 100 + 10, 110 - Decimal(row["share"]) * 100
            points.append(f'<circle cx="{_figure(x, 1)}" cy="{_figure(y, 1)}" r="2.5"/>')
            if holds_share(row["count"], scored):
                said.append(f"Of the scored forecasts from {span} ({_percent(Fraction(row['count'], scored))} of this "
                            f"version's), {_percent(row['share'])} had a promotion listed across {name} in the "
                            f"{HORIZON} days after.")
    table = ('<table class="calibration"><thead><tr><th scope="col">Model\'s probability</th><th scope="col">Scored'
             '</th><th scope="col">Mean forecast</th><th scope="col">Share of outcome 1</th></tr></thead>'
             f"<tbody>{''.join(rows)}</tbody></table>")
    chart = ('<svg class="calibration" viewBox="0 0 120 120" aria-hidden="true" focusable="false">'
             '<line x1="10" y1="110" x2="110" y2="110"/><line x1="10" y1="110" x2="10" y2="10"/>'
             f'<line x1="10" y1="110" x2="110" y2="10"/>{"".join(points)}</svg>')
    error = f"<p>Calibration error: {_figure(calibration['error'])}.</p>"
    return table + chart + error + "".join(f"<p>{text(sentence)}</p>" for sentence in said)


def _version(name: str, version: dict) -> str:
    periods = [("All", version["all"]), *((_month(month["month"]), month) for month in version["months"])]
    counts_head = "".join(f'<th scope="col">{head}</th>' for head in (
        "Period", "Files scored, frozen on time", "Files scored, frozen late (not counted)",
        "Days with a scored forecast", "Forecasts", "Scored", "Unscored",
        "Outcome-1 share"))
    scores_head = "".join(f'<th scope="col">{head}</th>' for head in (
        "Period", "Brier score: model", "A", "B", "Model − A", "Model − B", "Skill against A", "Skill against B"))
    counts = (f'<table class="counts"><thead><tr>{counts_head}</tr></thead>'
              f"<tbody>{''.join(_counts_row(period, record) for period, record in periods)}</tbody></table>")
    scores = (f'<table class="scores"><thead><tr>{scores_head}</tr></thead>'
              f"<tbody>{''.join(_scores_row(period, record) for period, record in periods)}</tbody></table>")
    head = f"Model {version['model_version']}, target {version['target_version']}"
    whole_record = version["all"]
    return (f"<h3>{text(head)}</h3>{_scroller(f'{name}, {head}: days', counts)}"
            f"{_scroller(f'{name}, {head}: scores', scores)}"
            f"{_calibration(name, whole_record['calibration'], whole_record['scored'])}")


def _gate(column: str, found: dict) -> str:
    if found["open"]:
        raise ValueError(f"the gate is open at {column}, and step one shows no odds")
    held = found["conditions"]
    conditions = "".join(f"<li>{text(CONDITIONS[key])}: {'holds' if held[key] else 'does not hold'}.</li>"
                         for key in CONDITIONS)       # their order, not the mapping's: a file read back sorts its keys
    reasons = "".join(f"<li>{text(reason)}</li>" for reason in found["reasons"])
    return f"<p><b>{text(GATE_CLOSED)}</b></p><ul>{conditions}</ul><p>Why:</p><ul>{reasons}</ul>"


def scorecard_section(scorecard: dict) -> str:
    """The record page's tables, from the scorecard alone (the module's docstring). ValueError for an open gate."""
    columns = scorecard["columns"]
    force = scorecard["version_in_force"]
    boot = scorecard["bootstrap"]
    parts = [f"<p>{text(columns_tested(scorecard['columns_tested']))}</p>",
             f"<p>Model versions scored so far: {scorecard['versions_tried']}; the version in force is model "
             f"{text(force['model_version'])}, target {text(force['target_version'])}.</p>",
             f"<p>Intervals: a moving-block bootstrap over the scored days, blocks of {boot['block']} scored days, "
             f"{boot['draws']:,} draws, seed {boot['seed']}, {boot['level']}% intervals; none under {boot['min_days']} "
             "scored days.</p>"]
    if any(found["versions"] for found in columns.values()):        # only above a column's tables
        parts.append(f"<p>{text(SCORED_SO_FAR)}</p>")
    if not any(version["all"]["scored"] for found in columns.values() for version in found["versions"]):
        parts.append(f"<p><b>{text(NOTHING_SCORED)}</b></p>")
    for column in COLUMNS:       # their order, not the mapping's: the site-day file is written with its keys sorted
        key, found = column.key, columns[column.key]
        body = [f"<h2>{text(found['name'])}</h2>", _gate(key, found["gate"])]
        body += [_version(found["name"], version) for version in found["versions"]] or [
            f"<p>{text(COLUMN_NOTHING_SCORED)}</p>"]
        parts.append(f'<section data-column="{key}">{"".join(body)}</section>')
    return f'<div id="scorecard">{"".join(parts)}</div>'


def _ranges(days: Sequence[date]) -> str:
    """Days as runs of consecutive days ("3 to 5 December 2026; 9 December 2026"), or "none"."""
    runs: list[list[date]] = []
    for seen in sorted(days):
        if runs and runs[-1][1] + timedelta(days=1) == seen:
            runs[-1][1] = seen
        else:
            runs.append([seen, seen])
    return "; ".join(date_range(start, end) for start, end in runs) or "none"


def _frozen(ledger_days: Mapping[date, datetime], day: date) -> str:
    """The days the ledger names: frozen, on time and late, the days since the first with no file, the record's
    start."""
    frozen = sorted(ledger_days)
    if not frozen:
        return (f"<p>No forecasts have been frozen yet: a column's forecasts start on its {FIRST_RECORD_DAY}th day of "
                "records.</p>")
    timely = [seen for seen in frozen if on_time(seen, ledger_days[seen])]
    missed = [frozen[0] + timedelta(days=n) for n in range((day - frozen[0]).days + 1)
              if frozen[0] + timedelta(days=n) not in ledger_days]
    said = [f"Forecasts frozen on {len(frozen)} {'day' if len(frozen) == 1 else 'days'}, from {_day(frozen[0])} to "
            f"{_day(frozen[-1])}: {len(timely)} on time, {len(frozen) - len(timely)} late.",
            f"Days since {_day(frozen[0])} with no forecasts file: {_ranges(missed)}.",
            f"The record starts on {_day(timely[0])}, the first day frozen on time." if timely
            else "No day has been frozen on time yet, so the record has not started."]
    return "".join(f"<p>{text(sentence)}</p>" for sentence in said)


def _files(files: Sequence[str]) -> str:
    """The ledger, then each forecasts file and each scores file, newest first."""
    ledger = [path for path in files if path.endswith("ledger.csv")]
    forecasts = sorted((path for path in files if path.startswith("forecasts/") and path not in ledger), reverse=True)
    scores = sorted((path for path in files if path.startswith("scores/")), reverse=True)
    others = sorted(set(files) - set(ledger) - set(forecasts) - set(scores))
    links = "".join(f'<li><a href="{escape(path)}">{text(path)}</a></li>'
                    for path in (*ledger, *forecasts, *scores, *others))
    return f"<ul>{links}</ul>" if links else "<p>No file yet.</p>"


def _days_read(column_days: Mapping[tuple[str, date], ColumnDay]) -> str:
    days = sorted({seen for _, seen in column_days})
    rows = []
    for column in COLUMNS:
        mine = [column_days[(column.key, seen)] for seen in days if (column.key, seen) in column_days]
        cells = (str(sum(found.record for found in mine)),
                 _ranges([found.day for found in mine if found.present and found.hole]),
                 _ranges([found.day for found in mine if found.record and found.promo_hole]),
                 _ranges([found.day for found in mine if not found.present]))
        rows.append(f'<tr><th scope="row">{text(column.name)}</th>{"".join(f"<td>{cell}</td>" for cell in cells)}</tr>')
    head = "".join(f'<th scope="col">{label}</th>' for label in (
        "Column", "Days with records", "Short of price files", "Promotions short of files or not read", "No table"))
    said = "No day is read."
    if days:
        said = (f"The site's build reads the {len(days)} days from {_day(days[0])} to {_day(days[-1])}. A day short "
                "of price files is a hole (P2); a day whose promotions were short of files or not read is counted as "
                "neither on nor off promotion (S0); a day with no table is one its chain's extraction did not write.")
    table = f'<table class="days"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    return f"<p>{text(said)}</p>{_scroller('The days read', table)}"


def render_record(scorecard: dict, ledger_days: Mapping[date, datetime], files: Sequence[str],
                  column_days: Mapping[tuple[str, date], ColumnDay], day: date, collected_by: str) -> str:
    """`record.html` (the module's docstring): `ledger_days` each day the ledger names with its file's S3 time,
    `files` the site's paths of the ledger and every forecasts and scores file, `column_days` the days read."""
    # "on each day the rules allow": F2 gives a column no forecast on a hole for it or a day its promotions were not
    # read (deploy prep)
    lede = (f"From a column's {FIRST_RECORD_DAY}th day of records, once it has a closed day to learn from, this site "
            "freezes that column's forecasts on each day the rules allow (F2), before their outcomes are known, and "
            f"scores them {HORIZON} days later against two rules of thumb (F5). No product page shows odds: each column's gate (F9) is "
            "closed, and below are its conditions and which of them hold.")
    parts = [f"<h1>{text(RECORD_TITLE)}</h1>", f'<p class="lede">{text(lede)}</p>', scorecard_section(scorecard),
             f"<p>{text(FINE_PRINT_UNREAD)}</p>",
             _section("frozen", "The days frozen", _frozen(ledger_days, day)),
             _section("files", "The files: test records, not advice", f"<p>{text(FILES_LABEL)}</p>", _files(files)),
             _section("days", "The days read", _days_read(column_days))]
    links = ((METHOD_TITLE, "method.html"), (BASKET_TITLE, "basket.html"))
    return page(f"{RECORD_TITLE} - {SITE_NAME}", "\n".join(parts), day, collected_by, links, "record", up="")


# The basket page

def render_basket(public: dict, basket: Basket, exclusions: Mapping[str, Sequence[Store]], day: date,
                  collected_by: str, product_pages: set[str]) -> str:
    """`basket.html` (the module's docstring): `public` the basket's day as its pages show it, `product_pages` the
    barcodes whose page the build has, leading zeros stripped, so an item's code is stripped to match (the final
    review's finding 12)."""
    frame = Frame(band=band(day, ""), credit=credit(day, collected_by),
                  item_link=lambda code: page_path(normalize(code)) if normalize(code) in product_pages else None,
                  method_href=f"method.html#{BASKET_SECTION}", note=formats_note(),
                  head=head(""), kind="basket")
    return render_index(public, basket, exclusions, frame)
