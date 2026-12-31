"""The shopper site's words: the word lists, the credit and date lines, the names of the views, the sentences of F10
and P10, by column, the verdict's and the store pages' (docs/shopper-site.md, "Words", "What a visitor sees", P5, P6,
P10, F10, and "Changed after the survey", its "Words"; docs/store-first.md, "Words" and "What a visitor sees" 4; the
plan's Task 15, questions J, K, M (f) and O; the first pre-flight's S10, the second's S7, N4, N7 and N23; the
store-first plan's Tasks 3 and 6 and its "Words this plan adds"). The older sentences on the gap to the median and on
the promotion history went with their page parts (store first, q33).

The lists. ALWAYS holds the four phrases the design puts beside every listed price and every promotion, and
ALWAYS_SENTENCE holds all four in one fixed sentence, so a product page carries them even for a product listed nowhere
today (S7), and a store page's fold-out on any day. It is written for the product and store pages, whose listed prices
are a store format's medians with the stores left out by rule (such as Shufersal Deal's online store) set aside, by the
rules the method page gives (it names the stores the store list leaves out and store 779, not a later store left out
by its files' names); never for basket.html, whose prices are each chain's median and which keeps the basket's own
sentence. NEVER is the basket's list followed by the design's own, unchanged in step one: a bare "will" would trip the
method page's plain sentences, and step three's odds line revisits F11's "will" and "likely" (N23). ODDS_WORDS are the
words a closed column's section may hold only inside F10's sentence (`no_odds_yet`). Every sentence here is free of a
NEVER phrase, of "we", "our" and "us", and, F10's sentence aside, of every odds word.

Names. A column is named by `shopper.columns` ("Shufersal Deal"; a whole chain by its own name); a chain by
`basket.words.CHAIN_NAMES`. F10's sentence names the column, P10's the chain, on each of its columns (question M (g)).
The site's name is "Deal or No Deal" (question J, as the owner changed it on 2026-11-10), one constant, so a rename is
one line; every page's header gives the day under it, then when the day's prices arrive (`date_line`: "Prices of
Tuesday 8 December 2026. New prices every day around 12:45.", ARRIVAL, q78: docs/honest-verdicts.md, section 3), and
the front page's alone names the five chains before the day (`CHAINS_LINE`; `shopper.shell.band`). The time is one
constant, NEW_PRICES, between the site run's start and its limit (RUN_START and RUN_LIMIT, which the method page
states), all three held to template.yaml by tests/test_shop_words.py.

What the words state (Task 15's review, fix round 1): never more than the figures shown and the records support. Every
comparison a sentence states is worked on the two-place figures it shows (half up: a listed price by
`basket.record.money`, a deal price by `shopper.deals.to_agora`), so the page agrees with itself.

The product page's fold-out labels (Task 16, kept by store first): the design's and the brief's phrases put together,
never a claim of their own. Today's listed price carries "before promotions" and "as listed in the chain's price files"
(`listed_price`), the listed price's definition; a deal's price is a unit's or a kilogram's (`deal_price`, P4), with "buy
N" for "N for ₪M"; a percent-off deal's range is the stores' (`stores_range`), never a listed price, so ALWAYS_SENTENCE
stays true; "minimum spend ₪150.00".

Conditions (P5, question K and S3). A promotion's restrictions read from `ClubID` are K's phrase for each code present,
joined in the order club, card, other ("club members only, and some customers only"); the programmes' names go beside
them, as published, in the chain's own span (the product page's). A store page's fold-out names the store's chain when
its files mark no restricted promotion that day ("Today Shufersal's files mark no deal this way.", `marked_none`), after
what the club-only filter hides.

The price chart (store first, q33: docs/store-first.md, "The chart"; the plan's "Words this plan adds", provisional
until the owner's read). Its labels are a kind and a price as shown, "usually ₪8.90", "lowest ₪6.90", "highest
₪8.90", "today ₪6.90" (`chart_label`); its key, after the SVG, names only the marks that need words, CHART_KEY's
"on sale" and "on sale, price not read" (the owner, 2026-11-16: one line, the price paid each day, which needs no
name); its text alternative names its figures in CHART_KINDS' order: "Price chart: usually ₪22.90, lowest
₪17.90, highest ₪24.90, today ₪17.90." (`chart_summary`), each when known: the usual price with a verdict of deal or no
deal, the lowest and the highest over the tracked days' day prices and today's price (the site look's call 3,
`shopper.verdict.extremes`), so a deal at a new low says so, and today's price; "Price chart." with none.

The verdict (store first, q33: docs/store-first.md, "Words", verbatim; the plan's "Words this plan adds", provisional
until the owner's read), from a `shopper.verdict.Verdict`. Shopper text says a day as its day and month, no year
(`on_day`: "12 October"), and names neither "shelf price" nor "listed price" (the owner, 2026-11-16); the fold-out
and the method page say "listed price" with its definition. The badge names the store type, so a pick left over from
last week shows itself: "At Carrefour Market: DEAL · ₪1.90 off" or "At Carrefour Market: NO DEAL" (`badge`), and a
store row's badge the verdict alone, "DEAL · ₪1.90 off" (`verdict_words`; the site look's "Word changes" 8); the
badge row's own, under "Elsewhere today" (ELSEWHERE), puts the name first, then (q77: docs/honest-verdicts.md, section
2) today's price as its part's "Price today" says it, and the conditions that price needs in the part's own words, when
it has them: "Rami Levy · ₪7.00 · DEAL · ₪1.90 off", "Rami Levy · ₪8.90 · Club members only · NO DEAL", or a call
without a verdict as its line in lower case without its full stop, "Rami Levy · ₪8.90 · no sale today", "Rami Levy · too
few files today" ("not sold today"; `short_badge` over `short_parts`: the name, the price, the conditions, then
`short_verdict`); no word ranks one store type against another. A sale that fails S9 (q79: docs/honest-verdicts.md,
section 6, the owner's ruling after reading the built pages) is a NO DEAL like any other
(`shopper.verdict.NO_DEAL_CALLS`), in every badge, its reason in the owner's words: "The sale price is no lower than
the regular price." (NO_LOWER). A product few of the store type's stores sell has a line of its own under its verdict,
whatever the verdict (q99: docs/few-stores.md), never a reason and never in a badge: "Only 20 of 74 Carrefour City
stores sell it." (`sold_at`: the stores listing it today, of the store type's stores with a price file, as the
fold-out's "20 of 74 list it" counts them; one store "1 of 74 ... sells it"). The reason (`reason`, S8) of any verdict
but S9's names the days it rests on, those with a day price: a deal "Usually ₪11.90, sales included (9 days
tracked)."; a no deal with no saving or a negative one, the always-on form, "It's been ₪10.90 or less on 9 of the 9
days tracked." (today's price, and the days at or below it); a saving above ₪0.00 and below ₪1.00, the small form,
"Only ₪0.40 below its usual ₪3.20 (12 days tracked)."; one day is "1 day". The two counts (the owner,
2026-11-15: site-look.md, "Word changes" 3): "days tracked" is always every tracked day, which "How often" counts, so
the reason and "Lowest in the ..." say "days tracked" only when every tracked day has a day price, and name their own
count when a sale day's price was not read: "Usually ₪22.90, sales included (83 days with a known price).", one day "1
day with a known price" (`_counted`); "Lowest in the ..." before this sale counts the days before it and never says "tracked"
(the owner, 2026-12-08); a page never shows two different numbers both called "days tracked". A product
sold by weight there, or whose promotion judged today is priced by the kilogram (W4, `Verdict.by_kilogram`), says "a
kilogram" after every price of today: its saving and usual price ("DEAL · ₪19.90 off a kilogram", "Usually ₪69.90 a
kilogram, …"), a store page's price cells (`price_text`: "₪50.00 a kilogram"), the listed price (`listed_price`) and the
chart's text (`chart_summary`); a judged promotion's deal price keeps its own unit (P4). Earlier prices stay bare ("Last
this low … at ₪65.00", "The last sale ended … at ₪50.00", W5). The conditions of the
promotion judged (`conditions`): question K's phrases with a capital letter, "Club members only", "The chain's card
holders only", "Some customers only", then the total of a sale for two or more, "2 for ₪26.00" (q71:
docs/whole-deal.md, "The line"; the total alone, the owner, 2026-12-30: the price each is "Price today"), or, where
there is none to say (`shopper.deals.total`: by the kilogram, a part quantity, not whole agorot), "When you buy 1.5
kilograms", then "Minimum spend ₪150.00"; a programme's name is the fold-out's, in the chain's span.
Without a verdict, NO_VERDICT's line by call (the
design's six and the plan's "No price history yet."), `basket.words.too_few` on a hole, or `not_sold`: "Not sold at
Carrefour Market today, last seen 3 November" ("today" alone with no such day). Last this low (S6, `last_low`): "Last
this low: 12 October, at ₪9.90." or "Lowest in the 10 days tracked." ("Lowest in the 83 days with a known price." when
the counts differ), only when today's price is known and a day before today has a day price; when today is on sale,
over the days before this sale alone, and said so (q78: docs/honest-verdicts.md, section 3): "Last this low before
this sale: 27 November, at ₪19.90." or "Lowest in the 22 days before this sale." (no "tracked": the owner, 2026-12-08,
the design's section 6; "Lowest in the 21 days with a known price before this sale." when the counts differ), nothing
when no day before this sale has a day price. How often (S7,
`how_often`), over every tracked day, said as the days before today (the owner, 2026-11-16: today is not a tracked
day, so beside a DEAL today "0 of the 13 days tracked" read wrong): "On sale on 12 of the 60 days before today.", then
"The last sale before this one ended 12 October, at ₪9.90." when today is on sale, "The last sale ended …" when it is
not, the price left out when it was not read; nothing with no tracked day. A coming sale (F2, `coming_sale`): "A sale
starts on 14 November". The fold-out's name: "How this is worked out" (WORKED_OUT).

A store type's front page (store first, q33: docs/store-first.md, "What a visitor sees" 4 and "Words", verbatim where
the design gives them; the plan's "Words this plan adds", provisional until the owner's read). The title asks the
owner's question (FRONT_TITLE, the owner's final framing of 2026-11-10); a line under it (FRONT_SUBTITLE), the
fold-out's first line (the owner, 2026-11-11), says what each promotion is checked against: what the product usually
costs, sales included, over "up to" 3 months, since the records start on 1 November 2026 and the 90-day window holds
fewer days until late January; the search box's label is the design's (SEARCH_LABEL). Then
the lead line (`store_lead`), the first that applies: `basket.words.too_few` on a hole, NOT_READ_TODAY on a promotion
hole, NONE_YET while the store type has no record on MIN_FRONT_DAYS of the RECENT_DAYS before today (the design's
"existing lead line"), else the headline (`headline`, q78: docs/honest-verdicts.md, section 3, the owner's question
4): "At Osher Ad today: 533 of 2,340 products on sale are actually deals. Based on 37 days of prices.", the noun
always plural, the verb by N ("1 of 3 products on sale is actually a deal."), its days the store type's days tracked
(one "1 day"), and "no products on sale to check" when M is none. The fold-out, "How a deal passes", opens with
FOLD_INTRO, the design's line, then the rules in shopper words (STORE_RULES, with the code's own constants), one deal's
story under STORY_HEADING, and the store type's promotions line (`store_promotions_line`): the promotions listed across
it today, carried by at least half its stores (the final review's finding 4), never every promotion in the chain's
files, and, where the headline states its M, how many of those products it counts: "2,340 of those products are
counted above: the ones this page could check." (q78).

The site's look (q36: docs/site-look.md, "Word changes", the owner's of 2026-11-15; the site-look plan's "Words"). The
front page's headline, ROOT_TITLE, "Deal or No Deal?", set in capitals, and the line under it, ROOT_LINE; the nine
store pages keep FRONT_TITLE. Under a product's verdict, "Price today: ₪14.00" (`price_line`, from `price_text`), none
without today's price. The chart's table heads (STATS_HEADS: Lowest, Highest, Today; the owner, 2026-11-16, dropped
Usual, which the chart writes at its own height), its short dates ("16 Aug", `short_day`) and month names ("Sep",
`month_name`), and "today" (TODAY_WORD) under today's price at the line's end (on the dates' line when today has no
price) and as the date of a lowest or highest that is today's; sentences keep `on_day`'s long form ("ended 11
November"). A store's label on the front page carries the M of its store page's headline, "3,659 on sale today", one
"1 on sale today" (`promotions_today`; q40; with no noun since q79, the owner's of 2026-12-08: "products on sale today"
ran past the label's box at 390 pixels; the store page's headline keeps "products on sale").

The front page's link preview card (q45: docs/link-preview.md, "What changes"), the design's words: its title
(CARD_TITLE), its one line, the front page's own sentence until q107, with the five chains (CARD_DESCRIPTION), and its
picture's alt text (CARD_ALT), the picture's words as it shows them: the site's name, the store pages' question and the
chains' line.

The barcode scanner (q35: docs/barcode-scanner.md, "What the shopper sees"): the button's words (SCAN_BUTTON), which
are also the title of the camera view; the view's other words are scan.js's own, and tests/test_scan_js.py holds both
to the design's table.

The model's English names (q50: docs/product-names.md, section 6; the product-names plan's Task 18 and its rulings
T18-R9 and T18-R10; who translated them is said once a page, the owner, 2026-12-22): the line under a store page's
search box, and the front page's, on a day whose pages show them, ENGLISH_NOTE, the owner's words, which stands for
every search result, so a result says nothing of its own; the product page's label after the name, ENGLISH_LABEL,
"(translated by AI)", in the form of the names above it, "(as Rami Levy lists it)"; the method page's section heading,
NAMES_TITLE, and its four sentences, the owner's of 2026-12-22: the names the pages show, counted each day (`english_counts`), how the
names were read before any showed (NAMES_READ), the read before that one (NAMES_FIRST_READ) and what they cost
(NAMES_COST). The figures of the last three are fixed text, true of the names written on 16 December 2026 and checked
and read on 21 December; names from a changed prompt need a new read, and new sentences with it. Where each figure comes
from: the two reads, their records in the archive, filed under the day the names were written,
names/reads/2026-12-16/085112Z-batch-7cd0.json (the first: 6 wrong of 200, failed) and
names/reads/2026-12-16/085112Z-batch-7cd0-2.json (the second: 2 wrong of 200, passed; the owner's 22 are the 2 a model
flagged and 20 random ones); the limit of 4, docs/product-names.md, section 6, "The pass mark"; the $72, spent_usd in
the records of the three runs behind the names, 32.108066 (the names), 15.101808 (the brands) and 25.2848755 (the
check), 72.49 together; the $8 a month, an estimate, docs/product-names.md, section 10: 3.41, 1.72 and 2.70 for the
same three.
"""
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from fractions import Fraction

from basket.chains import SLUGS
from basket.record import money
from basket.units import plain
from basket.words import CHAIN_NAMES, METHOD_TITLE, NEVER as BASKET_NEVER, joined, too_few
from shopper.columns import BY_KEY, COLUMNS, columns_of
from shopper.deals import deal_from_row, to_agora, total
from shopper.forecast import FIRST_RECORD_DAY
from shopper.history import READ_DAYS, ColumnDay
from shopper.measures import MIN_FRONT_DAYS, RECENT_DAYS
from shopper.verdict import DEAL_MIN, FRONT_LIMIT, NO_DEAL_CALLS, Verdict, extremes

SITE_NAME = "Deal or No Deal"                       # question J, as the owner changed it on 2026-11-10
CHAINS_LINE = " · ".join(CHAIN_NAMES[slug] for slug in SLUGS)              # the front page's header alone
FRONT_TITLE = "Is it actually a deal?"           # Q4, the owner's final framing of 2026-11-10; the store pages' (q36)
# the front page's headline and the line under it (the owner, 2026-11-15: site-look.md, "Word changes" 1 and 2)
ROOT_TITLE = "Deal or No Deal?"
ROOT_LINE = ("Find out if a sale is actually a deal: look up the product. Each sale is checked against what it usually "
             "costs at that store.")   # "pick the store you're in, then" until q107: a search needs no store picked
# the front page's link preview card (q45: docs/link-preview.md, "What changes"): its title, its one line, and its
# picture's words as the picture shows them (src/shopper/static/card.png)
CARD_TITLE = f"{SITE_NAME}: is it actually a deal?"
CARD_DESCRIPTION = ("Pick the store you're in, look up the product: each sale is checked against what it usually costs "
                    f"there. {joined([CHAIN_NAMES[slug] for slug in SLUGS])}.")
CARD_ALT = f"{SITE_NAME}. {FRONT_TITLE} {CHAINS_LINE}"
# under the title on every store page, the fold-out's first line (FOLD_INTRO; the owner, 2026-11-11): READ_DAYS (90)
# as 3 months, "up to" while the records hold fewer (they start on 1 November 2026)
FRONT_SUBTITLE = ("Promotions checked against what the product usually costs, sales included, over up to "
                  f"{READ_DAYS // 30} months.")
RECORD_TITLE = "Track record"
ALWAYS = ("listed price", "as listed in the chain's price files", "before promotions", "listed in the morning's files")
ALWAYS_SENTENCE = ("Every listed price here is as listed in the chain's price files, before promotions: the median "
                   "across the stores of its store format that list the item, apart from the stores left out by rule "
                   f"({METHOD_TITLE} gives the rules); every promotion is as listed in the morning's files.")
# S7: the four ALWAYS phrases in one sentence, for every product and store page (never basket.html: the module's
# docstring)
NEVER = BASKET_NEVER + ("fake", "fake discount", "fake sale", "real deal", "scam", "rip-off", "trick", "inflated",
                        "misleading", "deceptive", "pretends", "true price", "you save", "best deal", "guaranteed",
                        "will be on sale", "will go on sale", "expected to", "likely to")
ODDS_WORDS = ("odds", "chance", "1 in", "forecast")
FROM_FIELDS = "from the chain's fields"
FROM_TEXT = "read from the fine print"
FINE_PRINT = "fine print not read: club-only or other conditions may apply"
PRICE_NOT_READ = "price not read"
AT_SOME_STORES = "at some stores"
TARGET_PHRASES = {"club": "club members only", "chain_card": "the chain's card holders only",
                  "other": "some customers only"}                         # question K, by RESTRICTIONS' words
CREDIT_START = (f"Prices and promotions from the price and promotion files {joined(list(CHAIN_NAMES.values()))} "
                "publish under section 30 of the Food and Pharma Competition Promotion Law, 2014:")   # N7
HIRING = (("Built by Doron Reiffman", "https://www.linkedin.com/in/doronreiffman"), (METHOD_TITLE, "method.html"),
          (RECORD_TITLE, "record.html"), ("Code on GitHub", "https://github.com/doronreiffman/il-grocery-prices"))
MORNING = "as listed in the morning's files"
# When the day's prices arrive (q78: docs/honest-verdicts.md, section 3): the site run's scheduled start and its limit
# in minutes (template.yaml: the Basket schedule, in Israel time, and the function's Timeout), and the time the header
# names, which tests/test_shop_words.py holds between the two, read from the template
RUN_START = "12:33"
RUN_LIMIT = 15
NEW_PRICES = "12:45"
ARRIVAL = f"New prices every day around {NEW_PRICES}."
NUMBER_WORDS = ("Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven",
                "Twelve")
# The product page's labels (the plan's Task 16, its controller's rulings): the design's and the brief's phrases put
# together, never a sentence of their own
BARCODE = "Barcode"
ENGLISH_LABEL = "(translated by AI)"                        # after the model's name on a product page (q50)
ENGLISH_NOTE = "English translations done by AI"            # under every search box, when names show
NAMES_TITLE = "English names written by AI"                 # the method page's section on them
# the section's sentences after the counts: fixed text, true of the names read in December 2026 (the module's docstring)
NAMES_READ = ("Before any showed, two other AI models each read the same 200 of them. The site's owner judged 22: the "
              "2 that either model called wrong, and 20 more picked at random. 2 of the 200 said something the product "
              "is not. That is a sample: other names here can be wrong too.")
NAMES_FIRST_READ = ("An earlier 200 had 6 wrong, over the limit of 4 set beforehand, so a check of the doubtful names "
                    "was added and a new 200 read.")
NAMES_COST = "The names cost $72 to write and check, and about $8 a month to keep up."
KILOGRAM = "a kilogram"                                             # W4: after each price of today by the kilogram
PER = {"unit": "per unit", "kg": "per kilogram"}             # P4: a weighed deal's price is a kilogram's
BROWSE_LINK = "Browse by first letter"                       # search.js's own "browse by first letter"
# The price chart (store first, q33; the module's docstring). The key's words for the marks that need them (the site's
# look, q36, as the owner redrew it on 2026-11-16): the line's green sale stretch, the green ticks on the date line
CHART_KEY = ("on sale", "on sale, price not read")
CHART_KINDS = ("usually", "lowest", "highest", "today")               # the labels, in the text alternative's order
# The site's look (q36; the module's docstring)
PRICE_TODAY = "Price today:"                                          # before today's price, under the verdict
STATS_HEADS = ("Lowest", "Highest", "Today")                          # the chart's table
TODAY_WORD = "today"             # under today's price in the chart, and the date of a lowest or highest that is today's
# The verdict (store first, q33; the module's docstring)
ELSEWHERE = "Elsewhere today"                    # the badge row's heading
WORKED_OUT = "How this is worked out"            # the fold-out
NO_VERDICT = {                                   # the design's six lines by call, then the plan's provisional one
    "no_sale": "No sale today",
    "new": "New today: no price history yet.",
    "some_stores": "On sale at some stores only",
    "price_unread": "On sale, but the sale price could not be read",
    "unread_today": "Sale prices could not be read today",
    "mostly_unknown": "On sale most days; earlier sale prices could not be read",
    "no_history": "No price history yet.",
}
# S9 failed, a NO DEAL's reason (q79: docs/honest-verdicts.md, section 6, the owner's words)
NO_LOWER = "The sale price is no lower than the regular price."
SHORT = {"too_few": "too few files today", "not_sold": "not sold today"}    # the badge row's, for the two other calls
# A store type's front page (store first, q33; the module's docstring)
SEARCH_LABEL = "Type a product name or the barcode"                         # the design's search box
SCAN_BUTTON = "Scan a barcode"                    # the scanner's button and its view's title (scan.js's WORDS.title)
FOLD_INTRO = "Promotions checked against what the product usually costs, sales included, over up to 3 months."
STORY_HEADING = "One of today's deals"
NONE_YET = f"None yet: a product needs {MIN_FRONT_DAYS} days of price history first."
NOT_READ_TODAY = f"{NO_VERDICT['unread_today']}."                           # a promotion hole, as its own sentence
# the fold-out's rules (provisional): `shopper.verdict`'s S0 to S4, S9 and the front list, in shopper words; the deal
# rule names S9's test on the price in the design's words (q79), since a sale that fails it is checked, a NO DEAL, and
# the list rule says a deal at few stores counts and is left off (q99: docs/few-stores.md)
STORE_RULES = (
    "A promotion is checked when at least half of the store type's stores that sent price files today carry it and its "
    "sale price could be read.",
    f"The product needs a listed price there on at least {MIN_FRONT_DAYS} of the {RECENT_DAYS} days before today.",
    "What it usually costs is the middle of its day prices over the days tracked in the "
    f"{READ_DAYS} days before today: each day, the lower of its listed price and its sale price that day, so sales "
    "are included.",
    f"It is a deal when its sale price is below its price without the sale and today's price is at least ₪{DEAL_MIN} "
    "below what it usually costs; a promotion for club members or for buying 2 counts too, "
    f"its condition {FROM_FIELDS} named beside it.",
    "A day is tracked when the store type's prices and promotions were both read that day; a day not read is left "
    "out, never filled in.",
    f"Deals are listed by the shekels saved, biggest first; the top {FRONT_LIMIT} are shown. A deal on a product that "
    "fewer than half the stores sell still counts as a deal, but is left off the list. Every product is a search away.")


def _day(day: date) -> str:
    return f"{day:%-d %B %Y}"


def _plural(count: int, one: str, many: str) -> str:
    return one if count == 1 else many


def english_counts(covered: int, shown: int, held: int, without: int) -> str:
    """The method page's sentence of the model's English names the pages show (the module's docstring): of the
    covered products, how many show one, how many more have one that is not shown, because it did not pass a check
    (held: a check doubted it, two models named different brands, or the owner holds it), how many have none yet; a
    clause after the first whose number is 0 is left out, and each verb agrees with a 1."""
    sentence = (f"{shown:,} of the {covered:,} products here {_plural(shown, 'shows', 'show')} an English name "
                "written by AI")
    if held:
        sentence += (f"; {held:,} more {_plural(held, 'has', 'have')} one that is not shown, because it did not pass "
                     "a check")
    if without:
        sentence += f"; {without:,} {_plural(without, 'has', 'have')} none yet"
    return sentence + "."


def date_line(day: date) -> str:
    """The last line of every page's header, under the site's name and the pick link, and on the front page under the
    chains' line (`shopper.shell.band`): the day, then when the day's prices arrive (ARRIVAL, q78)."""
    return f"Prices of {day:%A %-d %B %Y}. {ARRIVAL}"


def credit(day: date, collected_by: str) -> str:
    """The credit line in every page's footer."""
    return (f"{CREDIT_START} the files of {_day(day)}, collected by {collected_by} Israel time. Listed prices and "
            "listed promotions, not a promise of what a till charges. Not shopping advice.")


def no_odds_yet(column: str) -> str:
    """F10's fixed sentence, naming the column (the amendment's "Words"): forecasts start on a column's 30th day of
    records and are frozen only on the days F2 allows, never "every day" (the owner, 2026-11-10)."""
    return (f"No odds yet for {BY_KEY[column].name}. From a store format's {FIRST_RECORD_DAY}th day of records, this "
            "site freezes forecasts on each day its rules allow and scores them two weeks later; the odds appear here "
            f"once they beat two rules of thumb over 90 days ({RECORD_TITLE}).")


def unreadable(slug: str) -> str:
    """P10's sentence, naming the chain; it goes on every section of the chain's columns (question M (g))."""
    return f"Promotions from {CHAIN_NAMES[slug]}'s files could not be read today."


def as_listed(columns: Sequence[str]) -> str:
    """Which columns list a name as published (Call 4): "(as Rami Levy lists it)", in the columns' order."""
    names = [column.name for column in COLUMNS if column.key in set(columns)]
    if not names:
        raise ValueError("a name is listed by at least one column")
    return f"(as {joined(names)} {_plural(len(names), 'lists', 'list')} it)"


def listed_price(price: Decimal, kilogram: bool = False) -> str:
    """Today's listed price (P2) as shown (`basket.record.money`), with the ALWAYS phrases a listed price takes, a
    kilogram's price saying so when W4 does (`kilogram`)."""
    unit = f" {KILOGRAM}" if kilogram else ""
    return f"Listed price ₪{money(price)}{unit}, before promotions, as listed in the chain's price files"


def deal_price(price: Fraction, per: str) -> str:
    """A deal's price as shown (`shopper.deals.to_agora`), a unit's or a kilogram's (P4)."""
    return f"Deal price ₪{to_agora(price)} {PER[per]}"


def buy(quantity: Decimal) -> str:
    """The condition of "N for ₪M" (P4)."""
    return f"buy {plain(quantity)}"


def stores_range(low: Decimal, high: Decimal) -> str:
    """A percent-off deal's range over the stores carrying it (S4), labelled as the stores' deal prices, never a listed
    price nor the listed price's own range beside it (deploy prep)."""
    return f"stores' deal prices ₪{money(low)} to ₪{money(high)}"


def minimum_spend(amount: Decimal) -> str:
    """P5's minimum spend, from `MinPurchaseAmount`."""
    return f"minimum spend ₪{money(amount)}"


def chart_label(kind: str, price: Decimal) -> str:
    """A label on the price chart, one of CHART_KINDS and the price as shown: "usually ₪8.90"."""
    if kind not in CHART_KINDS:
        raise ValueError(f"no chart label {kind!r}")
    return f"{kind} ₪{money(price)}"


def chart_summary(found: Verdict) -> str:
    """The price chart's text alternative: its figures in CHART_KINDS' order, each when known, the lowest and the
    highest counting today's price (`shopper.verdict.extremes`; the module's docstring); "Price chart." with none."""
    ends = extremes(found)
    low, high = (None, None) if ends is None else (ends[0][0], ends[1][0])
    prices = {"usually": found.usual, "lowest": low, "highest": high,
              "today": found.today_price}
    said = [chart_label(kind, prices[kind]) + (_per(found) if kind == "today" else "")
            for kind in CHART_KINDS if prices[kind] is not None]
    return f"Price chart: {', '.join(said)}." if said else "Price chart."


def last_across(column: str, day: date) -> str:
    """When a product was last seen listed across a column (Call 10): "seen", since the registry keeps the last such
    day with a record, and a hole day after it could have been one (deploy prep)."""
    return f"last seen listed across {BY_KEY[column].name} on {_day(day)}"


def marked_none(marking_none: Sequence[str]) -> str:
    """A store page's fold-out sentence after what the club-only filter hides (question K): the chains (slugs) whose
    files mark no restricted promotion today, in slug order; "" when every chain's files mark one."""
    named = [f"{CHAIN_NAMES[slug]}'s" for slug in SLUGS if slug in set(marking_none)]
    return f"Today {joined(named)} files mark no deal this way." if named else ""


def targets(restrictions: Sequence[str]) -> str:
    """Question K's phrase for each restriction present (`shopper.promotions.Target.restrictions`), each once, in the
    order club, card, other, joined (S3); "" for none."""
    phrases = [phrase for code, phrase in TARGET_PHRASES.items() if code in set(restrictions)]
    if len(phrases) < 2:
        return "".join(phrases)
    return f"{', '.join(phrases[:-1])}, and {phrases[-1]}"


def coming_sale(start: date) -> str:
    """An item with a wide promotion listed to start within 14 days (F2, Call 22), in shopper words: measured, and not
    forecast."""
    return f"A sale starts on {on_day(start)}"


def formats_note() -> str:
    """The basket page's sentence: the basket keeps each chain's median (the amendment's S1)."""
    split = joined([f"{CHAIN_NAMES[slug]}'s" for slug in SLUGS if len(columns_of(slug)) > 1])
    return (f"The product pages show {split} store formats apart; the basket takes each chain's median over its "
            "included stores whose file lists the item.")


def columns_tested(count: int) -> str:
    """The record page's sentence on how many columns are tested at once (the amendment's "Words", F9); no closing
    rule, which no step has built (deploy prep)."""
    number = NUMBER_WORDS[count] if count < len(NUMBER_WORDS) else f"{count:,}"
    return (f"{number} {_plural(count, 'column is', 'columns are')} tested at once: the more are tested, the likelier "
            "one passes the gate by luck.")


def date_range(start: date, end: date) -> str:
    """A run's days, both pinned: "3 to 9 November 2026", "31 October to 2 November 2026", "5 November 2026"."""
    if start == end:
        return _day(start)
    if (start.year, start.month) == (end.year, end.month):
        return f"{start.day} to {_day(end)}"
    if start.year == end.year:
        return f"{start:%-d %B} to {_day(end)}"
    return f"{_day(start)} to {_day(end)}"


# The verdict (store first, q33)

def on_day(day: date) -> str:
    """A day in shopper text: its day and month, no year ("12 October")."""
    return f"{day:%-d %B}"


def short_day(day: date) -> str:
    """A day in the chart and its table: its day and short month, no year ("16 Aug"); sentences keep `on_day`."""
    return f"{day:%-d %b}"


def month_name(day: date) -> str:
    """A month's name under the chart: its short name ("Sep")."""
    return f"{day:%b}"


def _tracked(count: int) -> str:
    return f"{count} {_plural(count, 'day', 'days')} tracked"


def _before(count: int) -> str:
    return f"{count} {_plural(count, 'day', 'days')} before today"


def _known(count: int) -> str:
    return f"{count} {_plural(count, 'day', 'days')} with a known price"


def _days(count: int) -> str:
    return f"{count} {_plural(count, 'day', 'days')}"


def _counted(priced: int, tracked: int, equal=_tracked) -> str:
    """The days a line resting on the day prices names (the module's docstring): `equal`'s words ("days tracked" unless
    the line says otherwise) when every day it looks at has a day price, its own count, "days with a known price", when
    not."""
    return equal(priced) if priced == tracked else _known(priced)


def _per(found: Verdict) -> str:
    """" a kilogram" after each of today's prices when W4 says so (`Verdict.by_kilogram`: the product weighed, or the
    promotion judged today priced by the kilogram, P4); else ""."""
    return f" {KILOGRAM}" if found.by_kilogram else ""


def verdict_words(found: Verdict) -> str:
    """The verdict's words: "DEAL · ₪1.90 off" or "NO DEAL", a sale that fails S9 too (NO_DEAL_CALLS); a store
    row's badge, without the store's name."""
    if found.call == "deal":
        return f"DEAL · ₪{found.saving} off{_per(found)}"
    if found.call in NO_DEAL_CALLS:
        return "NO DEAL"
    raise ValueError(f"no verdict for the call {found.call!r}")


def badge(found: Verdict) -> str:
    """A deal's or a no deal's badge, naming the store type: "At Carrefour Market: DEAL · ₪1.90 off"."""
    return f"At {BY_KEY[found.column].name}: {verdict_words(found)}"


def short_verdict(found: Verdict) -> str:
    """The last part of a badge of the row under "Elsewhere today" (`short_parts`): the verdict, or the line of a call
    without one in lower case, without its full stop ("no sale today")."""
    if found.call in ("deal", *NO_DEAL_CALLS):
        return verdict_words(found)
    line = SHORT.get(found.call) or NO_VERDICT[found.call]
    return (line[0].lower() + line[1:]).removesuffix(".")


def short_parts(found: Verdict) -> tuple[str, str | None, str | None, str]:
    """A badge's parts under "Elsewhere today" (q77): the store type's name; today's price, its part's own "Price
    today" in `price_text`'s words ("₪23.90", "₪50.00 a kilogram"), None where the part has none (`price_line`); the
    conditions that price needs, the judged promotion's in the part's own words (`conditions`, joined as its label
    joins them), None with none; then `short_verdict`."""
    price = None if found.today_price is None else price_text(found, found.today_price)
    named = "" if found.struct is None else "; ".join(conditions(found.struct))
    return BY_KEY[found.column].name, price, named or None, short_verdict(found)


def short_badge(found: Verdict) -> str:
    """A badge of the row under "Elsewhere today", read as text: each part it has (`short_parts`), a " · " between
    them ("Carrefour City · ₪23.90 · Club members only · DEAL · ₪9.00 off", "Rami Levy · ₪26.80 · no sale today",
    "Osher Ad · too few files today")."""
    return " · ".join(part for part in short_parts(found) if part is not None)


def sold_at(column: str, listing: int, with_file: int) -> str:
    """The line under the verdict of a product fewer than half the store type's stores with a price file list today
    (q99, `Verdict.sold_at`'s counts; the owner's words): "Only 20 of 74 Carrefour City stores sell it.", one store
    "sells"."""
    return (f"Only {listing:,} of {with_file:,} {BY_KEY[column].name} stores "
            f"{_plural(listing, 'sells', 'sell')} it.")


def reason(found: Verdict) -> str | None:
    """The reason beside a verdict: a NO DEAL by S9, NO_LOWER; any other (S8: the days with a day price it rests on,
    `_counted`), the deal's, the always-on form when the saving is ₪0.00 or less, else the small form; None without a
    verdict. How few stores sell the product is no reason (`sold_at`, a line of its own)."""
    if found.call == "same_price":
        return NO_LOWER
    if found.call not in ("deal", "no_deal"):
        return None
    days = _counted(len(found.priced), len(found.days))
    if found.call == "deal":
        return f"Usually ₪{found.usual}{_per(found)}, sales included ({days})."
    if found.saving <= 0:
        at_or_below = sum(1 for day in found.priced if day.price <= found.today_price)
        return f"It's been ₪{found.today_price}{_per(found)} or less on {at_or_below} of the {days}."
    return f"Only ₪{found.saving} below its usual ₪{found.usual}{_per(found)} ({days})."


def not_sold(column: str, last: date | None) -> str:
    """The line of a store type not selling it today, with the last day it was seen listed across it (Call 10's)."""
    seen = "" if last is None else f", last seen {on_day(last)}"
    return f"Not sold at {BY_KEY[column].name} today{seen}"


def conditions(struct: Mapping) -> list[str]:
    """The conditions of a promotion (a struct of the items table's `promotions`) in shopper words: question K's
    phrases with a capital letter, in the order club, card, other; what a sale for two or more costs together
    (`shopper.deals.total`, from the exact price), or its quantity where there is no such total; the minimum spend."""
    found = [phrase[0].upper() + phrase[1:] for code, phrase in TARGET_PHRASES.items()
             if code in set(struct["restrictions"])]
    if struct["buy"] != 1:
        quantity, together = plain(struct["buy"]), total(deal_from_row(struct))
        if together is not None:
            found.append(f"{quantity} for ₪{money(together)}")
        else:
            found.append(f"When you buy {quantity}{' kilograms' if struct['per'] == 'kg' else ''}")
    if struct["min_spend"] is not None:
        found.append(f"Minimum spend ₪{money(struct['min_spend'])}")
    return found


def last_low(found: Verdict) -> str | None:
    """S6: the latest day at or below today's price, or that none was, over the days S6 looks at, those before this
    sale when today is on sale (`Verdict.days_before_sale`, q78), and said so; its count by `_counted` over those days
    alone, never "days tracked" before this sale (the owner, 2026-12-08: "Lowest in the 22 days before this sale."), so
    a page's one number called "days tracked" counts every tracked day. None unless today's price is known and one of
    those days has a day price."""
    before = found.days_before_sale
    priced = [day for day in before if day.price is not None]
    if found.today_price is None or not priced:
        return None
    sale = " before this sale" if found.on_sale_today else ""
    if found.last_low is None:
        equal = _days if found.on_sale_today else _tracked          # before this sale, never "tracked": the owner's
        return f"Lowest in the {_counted(len(priced), len(before), equal)}{sale}."
    return f"Last this low{sale}: {on_day(found.last_low.day)}, at ₪{found.last_low.price}."


def how_often(found: Verdict) -> str | None:
    """S7: the tracked days on sale, unknown prices included, out of every tracked day, said as the days before today
    (the module's docstring), and the last sale's end and price; None with no tracked day."""
    if not found.days:
        return None
    said = f"On sale on {sum(day.on_sale for day in found.days)} of the {_before(len(found.days))}."
    sale = found.last_sale
    if sale is None:
        return said
    before = " before this one" if found.on_sale_today else ""
    price = "" if sale.price is None else f", at ₪{sale.price}"
    return f"{said} The last sale{before} ended {on_day(sale.day)}{price}."


def price_text(found: Verdict, price: Decimal) -> str:
    """A price of the verdict's as a store page's cell shows it: "₪6.90", or a weighed product's "₪50.00 a kilogram"."""
    return f"₪{price}{_per(found)}"


def price_line(found: Verdict) -> str | None:
    """The line under the verdict: "Price today: ₪14.00", a weighed deal's "Price today: ₪50.00 a kilogram"; None
    without today's price (a hole, not sold, sale prices not read today, a sale whose price was not read)."""
    if found.today_price is None:
        return None
    return f"{PRICE_TODAY} {price_text(found, found.today_price)}"


# A store type's front page (store first, q33)

def _based(days: int) -> str:
    """The days of prices a headline rests on, the store type's days tracked (q78): "Based on 37 days of prices."."""
    return f"Based on {days:,} {_plural(days, 'day', 'days')} of prices."


def headline(column: str, deals: int, checked: int, days: int) -> str:
    """The headline over a store type's list (the module's docstring): N, the deals that pass the 20-day bar, listed or
    not (`shopper.verdict.counted_deal`), of M, the products checked (`shopper.verdict.checked`), "products on sale"
    (the owner's question 4, q78), then the days of prices it rests on, the store type's days tracked
    (`shopper.verdict.column_days_tracked`)."""
    name = BY_KEY[column].name
    if not checked:
        return f"At {name} today: no products on sale to check."
    verb = "is actually a deal" if deals == 1 else "are actually deals"
    return f"At {name} today: {deals:,} of {checked:,} products on sale {verb}. {_based(days)}"


def store_lead(front: "StoreFront", today: ColumnDay) -> str:
    """The lead line of a store type's front page (`shopper.pages.StoreFront`), the first that applies: a hole today,
    a promotion hole, the store type not yet ready, else the headline over the front's deals (N, never its rows' count:
    q99), its checked and its days."""
    if not today.record:
        return too_few(today.with_file, today.included)
    if today.promo_hole:
        return NOT_READ_TODAY
    if not front.ready:
        return NONE_YET
    return headline(front.column, front.deals, front.checked, front.days)


def promotions_today(count: int) -> tuple[str, str]:
    """A store's label on the front page: its figure and the words after it, "3,659" and "on sale today", one too
    (q79: the owner's, 2026-12-08, as "products on sale today" ran past the label's box at 390 pixels); the figure is
    its store page's headline's M (`shopper.pages.checked_shown`, q40)."""
    return f"{count:,}", "on sale today"


def store_promotions_line(column: str, promotions: int, products: int, checked: int | None) -> str:
    """A store page's fold-out count: the promotions listed across the store type today, distinct by id, and their
    products (`shopper.build`), said as what they are, carried by at least half its stores (the final review's finding
    4), never every promotion in the chain's files; then, where the headline states its M (`checked`, else None), a
    sentence joining that count of products to M, the ones the page could check (q78)."""
    said = (f"Today {BY_KEY[column].name} lists {promotions:,} {_plural(promotions, 'promotion', 'promotions')} "
            f"carried by at least half its stores, on {products:,} {_plural(products, 'product', 'products')}.")
    if checked is None:
        return said
    return (f"{said} {checked:,} of those products {_plural(checked, 'is', 'are')} counted above: "
            f"{_plural(checked, 'the one', 'the ones')} this page could check.")
