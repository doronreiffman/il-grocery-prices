"""The site's words (`shopper.words`; the plan's Task 15): the design's "Words", "What a visitor sees", P6, P7, P10,
F10 and the amendment's "Words"; the plan's questions J, K, M (f) and O; the first pre-flight's S10, the second's S7,
N4, N7 and N23; Task 9's review rulings on a change's dates; Task 15's review rulings (fix round 1) on the shown figures,
the bounds beside a gap in the records and "before today"; and store first's verdict words (docs/store-first.md,
"Words"; the store-first plan's Task 3); and the site look's decided words (q36: docs/site-look.md, "Word changes";
the site-look plan's Task 3). P8's sentences, the listed-price history and P9's words went with their page parts (store
first, q33).

The design's quoted sentences are read from docs/shopper-site.md and docs/site-look.md (and the plan's answers from
docs/shopper-site-plan.md), so a change on either side shows. The pairs and column-days are built as
tests/test_measures.py builds them."""
import re
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from basket.check import PRONOUNS, flatten, strip_tags
from basket.words import CHAIN_NAMES, NEVER as BASKET_NEVER
from names.prompt import FROZEN_PROMPT_SHA256
from shopper import words
from shopper.columns import COLUMNS
from shopper.deals import to_agora
from shopper.history import ColumnDay
from shopper.promotions import RESTRICTIONS
from shopper.verdict import DEAL_MIN, FAILS_S9, FRONT_LIMIT, NO_DEAL_CALLS
from shopper.words import (ALWAYS, ALWAYS_SENTENCE, AT_SOME_STORES, CHAINS_LINE, CREDIT_START, FINE_PRINT, FROM_FIELDS,
                           FROM_TEXT, FRONT_SUBTITLE, FRONT_TITLE, HIRING, METHOD_TITLE, NEVER, ODDS_WORDS,
                           PRICE_NOT_READ, RECORD_TITLE, SITE_NAME, TARGET_PHRASES, as_listed, columns_tested, credit,
                           date_line, date_range, formats_note, last_across, marked_none, no_odds_yet, targets,
                           unreadable)
from shopper.words import (BARCODE, BROWSE_LINK, FOLD_INTRO, NONE_YET, NOT_READ_TODAY, PER, SEARCH_LABEL, STORE_RULES,
                           STORY_HEADING, buy, deal_price, headline, listed_price, minimum_spend, store_lead,
                           store_promotions_line, stores_range)

ROOT = Path(__file__).parent.parent
DESIGN = (ROOT / "docs" / "shopper-site.md").read_text(encoding="utf-8")
PLAN = (ROOT / "docs" / "shopper-site-plan.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
FRIDAY = date(2026, 11, 6)
MORNING = "as listed in the morning's files"


def _line(text: str, start: str) -> str:
    [line] = [line for line in text.splitlines() if line.startswith(start)]
    return line


def _quoted(text: str) -> list[str]:
    return re.findall(r'"([^"]+)"', text)


def _found(pattern: str, text: str = DESIGN) -> str:
    match = re.search(pattern, text)
    assert match, pattern
    return match.group(1)


# The lists

def test_the_lists_are_the_designs_verbatim():
    always = _quoted(_line(DESIGN, "Always: "))
    assert ALWAYS == tuple(always[:4])                                  # the four beside prices and promotions
    assert (FROM_FIELDS, FROM_TEXT) == tuple(always[4:6])               # the sources of a condition
    assert f'"{FINE_PRINT}"' in DESIGN and FINE_PRINT.startswith(always[6] + ":")
    # S7: one fixed sentence holds the four, so every product page carries them, a product listed nowhere today too
    assert all(phrase in ALWAYS_SENTENCE for phrase in ALWAYS)
    # true of a product page's prices with the stores left out by rule (Deal's online store 413, Express's 779), which
    # the method page names (fix round 1, ruling 5); in the site's public words, no "column"
    assert "apart from the stores left out by rule" in ALWAYS_SENTENCE and METHOD_TITLE in ALWAYS_SENTENCE
    # deploy prep: the method page gives the rules (by the store list, and by a file's name, store 779's case) but names
    # only the stores the store list leaves out and store 779, never a later store left out by its files' names
    assert f"({METHOD_TITLE} gives the rules)" in ALWAYS_SENTENCE and "names them" not in ALWAYS_SENTENCE
    assert "column" not in ALWAYS_SENTENCE
    never = _quoted(_line(DESIGN, "Never: "))
    basket_part = never[:never.index("the chain charges") + 1]
    assert set(basket_part) <= set(BASKET_NEVER)                        # the basket's list, whole, first
    assert NEVER == BASKET_NEVER + tuple(never[len(basket_part):])      # then the design's own, in its order (N23)
    assert ODDS_WORDS == tuple(_quoted(_found(r"no other odds word (\([^)]*\))")))
    assert FRONT_TITLE == _quoted(_line(DESIGN, "The public names (Q4)"))[0]
    assert f'**"{METHOD_TITLE}"** (`method.html`)' in DESIGN and f'**"{RECORD_TITLE}"** (`record.html`)' in DESIGN
    assert f'"{PRICE_NOT_READ}"' in DESIGN and f'"{AT_SOME_STORES}"' in DESIGN
    # question K: the phrases by code, in the order the field reads its codes (club, card, other: N2)
    k = _line(PLAN, "- (Owner, 2026-11-07: as recommended.) **K.")
    assert tuple(TARGET_PHRASES) == tuple(RESTRICTIONS.values())
    assert tuple(TARGET_PHRASES.values()) == tuple(_quoted(k)[:3])
    # question J, as the owner changed it on 2026-11-10: one constant, so a rename is one line
    assert SITE_NAME == "Deal or No Deal"
    j = _line(PLAN, "- (Owner, 2026-11-07: as recommended.) **J.")
    assert f'Changed by the owner on 2026-11-10: "{SITE_NAME}"' in j
    # question M (f): the hiring line, its LinkedIn link the README's
    assert HIRING == (("Built by Doron Reiffman", "https://www.linkedin.com/in/doronreiffman"),
                      ("How this is made", "method.html"), ("Track record", "record.html"),
                      ("Code on GitHub", "https://github.com/doronreiffman/il-grocery-prices"))
    assert f"({HIRING[0][1]})" in README and HIRING[3][1] in PLAN


def test_credit_date_line_and_f10_are_the_designs():
    assert credit(FRIDAY, "12:03") == _found(r'the credit line in the footer \("([^"]+)"\)')
    assert credit(FRIDAY, "12:03").startswith(CREDIT_START)            # N7: the start the site check looks for
    assert "section 30 of the Food and Pharma Competition Promotion Law, 2014" in CREDIT_START
    assert credit(date(2026, 12, 25), "11:48").endswith(
        "the files of 25 December 2026, collected by 11:48 Israel time. Listed prices and listed promotions, not a "
        "promise of what a till charges. Not shopping advice.")
    # the day as shopper-site.md gives it (the owner, 2026-11-10), then when the day's prices arrive (q78:
    # docs/honest-verdicts.md, section 3, "When the day's prices arrive")
    designed = _found(r'the date line: "([^"]+)"')
    assert date_line(FRIDAY) == f"{designed}. New prices every day around 12:45."
    assert date_line(date(2026, 11, 10)) == "Prices of Tuesday 10 November 2026. New prices every day around 12:45."
    # the chains' line under the site's name, in slug order (the owner, 2026-11-10)
    assert CHAINS_LINE == "Shufersal · Rami Levy · Osher Ad · Carrefour · Yochananof"
    assert CHAINS_LINE == _found(r'the five chains\' names \("([^"]+)"\)')
    # F10, naming the column (the amendment's "Words": "No odds yet for Shufersal Deal.")
    f10 = _found(r'one fixed sentence: "(No odds yet for Shufersal\. [^"]+)"')
    assert '("No odds yet for Shufersal Deal.")' in DESIGN
    assert no_odds_yet("shufersal-deal") == f10.replace("for Shufersal.", "for Shufersal Deal.")
    for column in COLUMNS:
        assert no_odds_yet(column.key) == f10.replace("for Shufersal.", f"for {column.name}.")
    assert "two weeks later" in f10
    # deploy prep (the owner, 2026-11-10): forecasts are frozen from a format's 30th day of records (FIRST_RECORD_DAY), on
    # the days F2 allows, never "every day"
    assert no_odds_yet("shufersal-deal") == (
        "No odds yet for Shufersal Deal. From a store format's 30th day of records, this site freezes forecasts on each "
        "day its rules allow and scores them two weeks later; the odds appear here once they beat two rules of thumb "
        "over 90 days (Track record).")
    # P10's sentence, per chain (on each of its columns: question M (g))
    p10 = _found(r'\("(Promotions from Carrefour\'s files could not be read today)"\)')
    assert unreadable("carrefour") == p10 + "."
    assert unreadable("ramilevy") == "Promotions from Rami Levy's files could not be read today."


def test_the_front_title_and_subtitle_are_the_owners_plain_words():
    """The owner's final framing (2026-11-10, 22:30): the site asks whether a promotion is actually a deal. The title
    is that question; a line under it says what each promotion is checked against, "up to" 3 months (READ_DAYS, 90
    days), since the records start on 1 November 2026 and the 90-day window holds fewer days until late January. On
    every store page that line is the fold-out's first line, the design's (the owner, 2026-11-11), since "3 months of
    shelf prices" described the old rule: the usual price includes sales."""
    assert FRONT_TITLE == _quoted(_line(DESIGN, "The public names (Q4)"))[0] == "Is it actually a deal?"
    assert FRONT_SUBTITLE == FOLD_INTRO == (
        "Promotions checked against what the product usually costs, sales included, over up to 3 months.")
    assert f'"{FRONT_SUBTITLE}"' in STORE_FIRST and "shelf prices" not in FRONT_SUBTITLE


def test_marked_none_names_the_chains_marking_none():
    """Question K's label, now a sentence of the fold-out: the chains whose files mark no restricted promotion today,
    in slug order; nothing when every chain marks one."""
    assert marked_none([]) == ""
    assert marked_none(["shufersal"]) == "Today Shufersal's files mark no deal this way."
    assert marked_none(["yochananof", "shufersal"]) == ("Today Shufersal's and Yochananof's files mark no deal this "
                                                       "way.")
    assert marked_none(["osherad", "ramilevy", "carrefour"]) == ("Today Rami Levy's, Osher Ad's and Carrefour's files "
                                                                 "mark no deal this way.")


def test_targets_join_every_code_present():
    """S3: K's phrase for each code present, joined, in the order club, card, other (N2), each code once."""
    assert '("club members only, and some customers only")' in DESIGN
    assert targets(["club"]) == "club members only"
    assert targets(["chain_card"]) == "the chain's card holders only"
    assert targets(["other"]) == "some customers only"
    assert targets(["club", "other"]) == "club members only, and some customers only"
    assert targets(["other", "club"]) == "club members only, and some customers only"
    assert targets(["chain_card", "other"]) == "the chain's card holders only, and some customers only"
    assert targets(["other", "chain_card", "club"]) == ("club members only, the chain's card holders only, and some "
                                                         "customers only")
    assert targets(["other", "other"]) == "some customers only"
    assert targets([]) == ""


def test_column_words():
    assert as_listed(["ramilevy"]) == "(as Rami Levy lists it)"
    assert as_listed(["shufersal-sheli", "shufersal-deal"]) == "(as Shufersal Deal and Shufersal Sheli list it)"
    assert as_listed(["shufersal-sheli", "shufersal-express", "shufersal-deal", "shufersal-deal"]) == (
        "(as Shufersal Deal, Shufersal Express and Shufersal Sheli list it)")
    with pytest.raises(ValueError):
        as_listed([])
    # deploy prep: "seen", since the registry knows record days only, and a hole day after it could have been across
    assert last_across("carrefour-city", date(2026, 11, 3)) == (
        "last seen listed across Carrefour City on 3 November 2026")
    assert last_across("yochananof", date(2027, 1, 1)) == "last seen listed across Yochananof on 1 January 2027"


def test_the_short_sentences():
    # deploy prep: B5's median is over the stores whose file lists the item, not over all the included stores
    assert formats_note() == ("The product pages show Shufersal's and Carrefour's store formats apart; the basket "
                              "takes each chain's median over its included stores whose file lists the item.")
    # deploy prep: no closing rule is built (F9 states none), so the sentence names none
    assert columns_tested(9) == ("Nine columns are tested at once: the more are tested, the likelier one passes the "
                                 "gate by luck.")
    assert columns_tested(2).startswith("Two columns are tested at once: ")
    assert columns_tested(1).startswith("One column is tested at once: ")
    assert columns_tested(13).startswith("13 columns are tested at once: ")
    assert date_range(date(2026, 11, 3), date(2026, 11, 9)) == "3 to 9 November 2026"
    assert date_range(date(2026, 10, 31), date(2026, 11, 2)) == "31 October to 2 November 2026"
    assert date_range(date(2026, 12, 28), date(2027, 1, 3)) == "28 December 2026 to 3 January 2027"
    assert date_range(date(2026, 11, 5), date(2026, 11, 5)) == "5 November 2026"


def test_the_product_pages_labels():
    """Task 16's labels (the controller's rulings): the design's and the brief's phrases put together. Today's listed
    price carries the three ALWAYS phrases a listed price takes; a deal's price is a unit's or a kilogram's (P4), to the
    agora half up; the stores' range is labelled as the stores'."""
    assert listed_price(Decimal("11.895")) == (
        "Listed price ₪11.90, before promotions, as listed in the chain's price files")
    assert all(phrase in listed_price(Decimal(1)).lower() for phrase in ALWAYS[:3])
    assert PER == {"unit": "per unit", "kg": "per kilogram"}
    assert deal_price(Fraction(10, 3), "unit") == "Deal price ₪3.33 per unit"
    assert deal_price(Fraction("4.34") / 3, "kg") == "Deal price ₪1.45 per kilogram"
    assert buy(Decimal("3.000")) == "buy 3" and buy(Decimal("1.500")) == "buy 1.5"
    # deploy prep: never the listed price's own "stores ₪X to ₪Y" beside it in the same section
    assert stores_range(Decimal("4.355"), Decimal("4.6")) == "stores' deal prices ₪4.36 to ₪4.60"
    assert minimum_spend(Decimal("150")) == "minimum spend ₪150.00"
    assert (BROWSE_LINK, BARCODE) == ("Browse by first letter", "Barcode")


def test_the_english_names_sentences_word_for_word():
    """The method page's four sentences on the model's English names (q50, the product-names plan's Task 22), the
    owner's of 2026-12-22, word for word: the counts, how the names were read, the read before it, what they cost."""
    assert words.english_counts(26000, 23020, 2598, 382) == (
        "23,020 of the 26,000 products here show an English name written by AI; 2,598 more have one that is not shown, "
        "because it did not pass a check; 382 have none yet.")
    assert words.english_counts(26000, 25617, 1, 382) == (
        "25,617 of the 26,000 products here show an English name written by AI; 1 more has one that is not shown, "
        "because it did not pass a check; 382 have none yet.")
    assert words.NAMES_READ == (
        "Before any showed, two other AI models each read the same 200 of them. The site's owner judged 22: the 2 that "
        "either model called wrong, and 20 more picked at random. 2 of the 200 said something the product is not. That "
        "is a sample: other names here can be wrong too.")
    assert words.NAMES_FIRST_READ == (
        "An earlier 200 had 6 wrong, over the limit of 4 set beforehand, so a check of the doubtful names was added and "
        "a new 200 read.")
    assert words.NAMES_COST == "The names cost $72 to write and check, and about $8 a month to keep up."


def test_the_pages_words_beside_the_english_names():
    """Who translated the English names, said once a page (the owner, 2026-12-22): on a store page the line under the
    search box, the owner's words; on a product page the words after the name, in the form of the names above it,
    "<name> (as Rami Levy lists it)"."""
    assert words.ENGLISH_NOTE == "English translations done by AI"
    assert words.ENGLISH_LABEL == "(translated by AI)"
    assert re.fullmatch(r"\(.+\)", as_listed(["ramilevy"])) and re.fullmatch(r"\(.+\)", words.ENGLISH_LABEL)


def test_the_english_names_words_are_the_design_s():
    """The two above stand in the design in quotes (docs/product-names.md, section 6)."""
    design = (ROOT / "docs" / "product-names.md").read_text(encoding="utf-8")
    assert [said for said in (words.ENGLISH_NOTE, words.ENGLISH_LABEL) if f'"{said}"' not in design] == []


# Every sentence

def _every_sentence() -> list[str]:
    slugs = list(CHAIN_NAMES)
    return [SITE_NAME, CHAINS_LINE, FRONT_TITLE, FRONT_SUBTITLE, METHOD_TITLE, RECORD_TITLE,
            ALWAYS_SENTENCE, FROM_FIELDS, FROM_TEXT, FINE_PRINT, PRICE_NOT_READ, AT_SOME_STORES,
            *TARGET_PHRASES.values(), *(name for name, _ in HIRING), formats_note(), columns_tested(9),
            columns_tested(1), credit(FRIDAY, "12:03"), date_line(FRIDAY), marked_none(slugs), marked_none(["shufersal"]),
            targets(list(TARGET_PHRASES)), targets(["club", "other"]),
            *(text for column in COLUMNS for text in (no_odds_yet(column.key), last_across(column.key, FRIDAY),
                                                      as_listed([column.key]), headline(column.key, 1130, 4210, 37),
                                                      headline(column.key, 1, 1, 1), headline(column.key, 0, 0, 0),
                                                      store_promotions_line(column.key, 1840, 6210, None),
                                                      store_promotions_line(column.key, 1840, 6210, 4210),
                                                      store_promotions_line(column.key, 1, 1, 1),
                                                      words.sold_at(column.key, 20, 74),
                                                      words.sold_at(column.key, 1, 74))),
            as_listed([column.key for column in COLUMNS]), *(unreadable(slug) for slug in slugs),
            listed_price(Decimal("11.90")), deal_price(Fraction(1), "unit"), deal_price(Fraction(1), "kg"),
            buy(Decimal(3)), stores_range(Decimal(1), Decimal(2)), minimum_spend(Decimal(150)), BROWSE_LINK,
            BARCODE, SEARCH_LABEL, FOLD_INTRO, NONE_YET, NOT_READ_TODAY, STORY_HEADING, *STORE_RULES,
            words.ARRIVAL, words.NO_LOWER, *words.promotions_today(3659), *_site_look_words(),
            words.ENGLISH_LABEL, words.ENGLISH_NOTE, words.NAMES_TITLE,
            words.english_counts(25071, 24549, 11, 511), words.english_counts(3, 1, 1, 1),
            words.english_counts(2, 0, 2, 0), words.NAMES_READ, words.NAMES_FIRST_READ, words.NAMES_COST]


def test_no_sentence_says_a_never_phrase_or_we():
    """Every word list and function over a spread of inputs, flattened as the site check flattens (`basket.check`):
    entities, tags, whitespace, curly quotes and case cannot hide a phrase."""
    for text in _every_sentence():
        for version in (flatten(text), flatten(strip_tags(text))):
            for phrase in NEVER:
                assert flatten(phrase) not in version, (phrase, text)
            assert not PRONOUNS.search(version), text


def test_no_sentence_but_f10s_says_an_odds_word():
    """The site check cuts F10's sentence out of a closed column's section and then refuses any odds word, matched
    as a plain substring here (stricter than the word match the second pre-flight's N4 asks of the check)."""
    f10 = {no_odds_yet(column.key) for column in COLUMNS}
    for text in _every_sentence():
        if text not in f10:
            for word in ODDS_WORDS:
                assert flatten(word) not in flatten(text), (word, text)


# Store first (q33): the verdict's words (docs/store-first.md, "Words", verbatim; the plan's "Words this plan adds")

STORE_FIRST = (ROOT / "docs" / "store-first.md").read_text(encoding="utf-8")
OCT = date(2026, 10, 1)


def _table(where: str) -> list[str]:
    """The quoted words of the design's Words table row `where`."""
    return _quoted(_line(STORE_FIRST, f"| {where} |"))


def _days_of(*prices, on=()):
    """Tracked days from 1 October, one a day: each price (None for a sale day of unknown price), on sale on the `on`
    indexes (an unknown price is always on sale)."""
    from shopper.verdict import Day
    return tuple(Day(OCT + timedelta(days=n), None if price is None else Decimal(price),
                     price is None or n in on) for n, price in enumerate(prices))


def _verdict(call="deal", column="carrefour-market", days=(), today=None, usual=None, saving=None, struct=None,
             low=None, sale=None, on_sale=False, sold_at=None, weighed=False):
    from shopper.verdict import Verdict
    return Verdict(column=column, call=call, days=days, today_price=None if today is None else Decimal(today),
                   struct=struct, usual=None if usual is None else Decimal(usual),
                   saving=None if saving is None else Decimal(saving), last_low=low, last_sale=sale,
                   on_sale_today=on_sale, sold_at=sold_at, weighed=weighed)


def _condition_struct(price="13.00", **more) -> dict:
    """A promotion's entry in the items table, `price` its exact price each: the fields its conditions are read from."""
    exact = None if price is None else Fraction(price)
    found = {"restrictions": [], "programmes": [], "min_spend": None, "buy": Decimal("1"), "per": "unit",
             "price": None if exact is None else to_agora(exact), "price_exact": None if exact is None else str(exact),
             "low": None, "high": None, "valid": exact is not None, "why": None}
    return found | more


def test_on_day_is_a_shopper_date():
    """Shopper text says the day and month, no year: "12 October"."""
    assert words.on_day(date(2026, 10, 12)) == "12 October"
    assert words.on_day(date(2027, 1, 3)) == "3 January"


def test_the_verdicts_words_are_the_designs_verbatim():
    """The design's Words table, each row's examples: the badges, the three reasons, the condition, last this low,
    how often, the no-verdict lines, the coming sale and "Elsewhere today"."""
    nine = _days_of(*["10.90"] * 9)
    deal = _verdict(days=_days_of(*["11.90"] * 9), today="10.00", usual="11.90", saving="1.90", struct={"per": "unit"})
    assert [words.badge(deal)] == _table("Deal badge")
    assert words.reason(deal) == "Usually ₪11.90, sales included (9 days tracked)." == _table("Deal reason")[0]
    no_deal = _verdict("no_deal", days=nine, today="10.90", usual="10.90", saving="0.00", struct={"per": "unit"})
    assert [words.badge(no_deal)] == _table("No deal badge")
    assert [words.reason(no_deal)] == _table("No deal reason, always on")
    small = _verdict("no_deal", days=_days_of(*["3.20"] * 12), today="2.80", usual="3.20", saving="0.40",
                     struct={"per": "unit"})
    assert [words.reason(small)] == _table("No deal reason, small")
    assert [*words.conditions(_condition_struct(restrictions=["club"])),
            *words.conditions(_condition_struct("13.00", buy=Decimal("2")))] == _table("Condition")
    low = _verdict(days=_days_of(*["12.90"] * 3), today="9.90")
    found = _days_of(*["12.90"] * 9, "9.90")
    lowered = _verdict(days=found, today="9.90", low=found[-1])
    assert words.last_low(lowered) == "Last this low: 10 October, at ₪9.90."
    from shopper.verdict import Day
    on_12 = Day(date(2026, 10, 12), Decimal("9.90"), False)
    assert [words.last_low(_verdict(days=(*_days_of(*["12.90"] * 9), on_12), today="9.90", low=on_12)),
            words.last_low(_verdict(days=_days_of(*["12.90"] * 10), today="9.90"))] == _table("Last this low")
    assert words.last_low(low) == "Lowest in the 3 days tracked."
    assert [words.how_often(_verdict(days=_days_of(*["9.90"] * 9, on=range(9))))] == _table("How often")
    lines = _table("No verdict")
    assert [words.NO_VERDICT[call] for call in ("no_sale", "new", "some_stores", "price_unread", "unread_today",
                                                "mostly_unknown")] == lines[:6]
    assert words.not_sold("carrefour-market", date(2026, 11, 3)) == lines[6]
    assert [words.coming_sale(date(2026, 11, 14))] == _table("Coming sale")
    assert [words.ELSEWHERE] == _table("Other store types")
    assert f'the fold-out "{words.WORKED_OUT}"' in STORE_FIRST
    # S7's example in the design's rules
    sale = Day(date(2026, 10, 12), Decimal("9.90"), True)
    sixty = _verdict(days=_days_of(*["12.90"] * 48, *[None] * 12), sale=sale, on_sale=True)
    assert f'"{words.how_often(sixty)}"' in STORE_FIRST


def test_the_no_verdict_lines_and_the_plans_words():
    """The design's six lines, the plan's provisional one for no day price, and the not-sold line with and without
    its last-seen day; `reason` is None for every call without a verdict. A sale that fails S9 is a NO DEAL, with no
    plain line of its own (q79: the owner's ruling, docs/honest-verdicts.md, section 6)."""
    assert words.NO_VERDICT == {
        "no_sale": "No sale today", "new": "New today: no price history yet.",
        "some_stores": "On sale at some stores only", "price_unread": "On sale, but the sale price could not be read",
        "unread_today": "Sale prices could not be read today",
        "mostly_unknown": "On sale most days; earlier sale prices could not be read",
        "no_history": "No price history yet."}
    assert words.not_sold("ramilevy", date(2026, 11, 3)) == "Not sold at Rami Levy today, last seen 3 November"
    assert words.not_sold("ramilevy", None) == "Not sold at Rami Levy today"
    for call in ("too_few", "not_sold", *words.NO_VERDICT):
        assert words.reason(_verdict(call, days=_days_of("9.90"), today="9.90")) is None, call
        with pytest.raises(ValueError, match=call):                    # a badge only for a deal or a no deal
            words.badge(_verdict(call))


def test_the_reason_names_its_own_count_when_it_differs():
    """S8 and site-look.md's "Word changes" 3: the reason and "Lowest in the ..." rest on the days with a day price and
    say "days tracked" when every tracked day has one, as before; when a sale day's price was not read, the counts
    differ and they name their own, "days with a known price", so "days tracked" is only ever every tracked day;
    `how_often` counts every tracked day as "days before today" (the owner, 2026-11-16); one day is "1 day"."""
    days = _days_of("11.90", None, "11.90", "11.90", on=[0])
    deal = _verdict(days=days, today="9.90", usual="11.90", saving="2.00", struct={"per": "unit"})
    assert words.reason(deal) == "Usually ₪11.90, sales included (3 days with a known price)."
    assert words.last_low(deal) == "Lowest in the 3 days with a known price."
    assert words.how_often(deal) == "On sale on 2 of the 4 days before today."
    always = _verdict("no_deal", days=_days_of("9.90", None, "9.90", "10.90"), today="9.90", usual="9.90",
                      saving="0.00", struct={"per": "unit"})
    assert words.reason(always) == "It's been ₪9.90 or less on 2 of the 3 days with a known price."
    small = _verdict("no_deal", days=_days_of("5.00", None, "5.00"), today="4.10", usual="5.00", saving="0.90",
                     struct={"per": "unit"})
    assert words.reason(small) == "Only ₪0.90 below its usual ₪5.00 (2 days with a known price)."
    # every day priced: the two counts are one, said "days tracked" as before
    equal = _verdict(days=_days_of("11.90", "11.90", "11.90"), today="9.90", usual="11.90", saving="2.00",
                     struct={"per": "unit"})
    assert words.reason(equal) == "Usually ₪11.90, sales included (3 days tracked)."
    assert words.reason(_verdict(days=_days_of("6.00", None), today="4.50", usual="6.00", saving="1.50",
                                 struct={"per": "unit"})) == "Usually ₪6.00, sales included (1 day with a known price)."
    one = _verdict(days=_days_of("6.00"), today="4.50", usual="6.00", saving="1.50", struct={"per": "unit"})
    assert words.reason(one) == "Usually ₪6.00, sales included (1 day tracked)."
    assert words.last_low(one) == "Lowest in the 1 day tracked."
    assert words.how_often(_verdict(days=_days_of("6.00", on=[0]))) == "On sale on 1 of the 1 day before today."
    # a saving above ₪0.00 and below ₪1.00 is the small form; at ₪0.00 or below, the always-on form
    above = _verdict("no_deal", days=_days_of("5.00", "5.00"), today="5.40", usual="5.00", saving="-0.40",
                     struct={"per": "unit"})
    assert words.reason(above) == "It's been ₪5.40 or less on 2 of the 2 days tracked."
    tiny = _verdict("no_deal", days=_days_of("5.00", "5.00"), today="4.99", usual="5.00", saving="0.01",
                    struct={"per": "unit"})
    assert words.reason(tiny) == "Only ₪0.01 below its usual ₪5.00 (2 days tracked)."


def test_how_often_and_the_last_sale():
    """S7: every tracked day counts, unknown prices too, said as "days before today" (the owner, 2026-11-16: today is
    not a tracked day, so beside a DEAL today "0 of the 13 days tracked" read wrong); the last sale before this one
    when today is on sale, the last sale when it is not; its price left out when it was not read; nothing with no
    tracked day."""
    from shopper.verdict import Day
    days = _days_of("9.90", None, "12.90", "12.90", on=[0])
    ended = Day(date(2026, 10, 12), Decimal("9.90"), True)
    unread = Day(date(2026, 10, 12), None, True)
    assert words.how_often(_verdict(days=days, sale=ended, on_sale=True)) == (
        "On sale on 2 of the 4 days before today. The last sale before this one ended 12 October, at ₪9.90.")
    assert words.how_often(_verdict(days=days, sale=ended, on_sale=False)) == (
        "On sale on 2 of the 4 days before today. The last sale ended 12 October, at ₪9.90.")
    assert words.how_often(_verdict(days=days, sale=unread, on_sale=True)) == (
        "On sale on 2 of the 4 days before today. The last sale before this one ended 12 October.")
    assert words.how_often(_verdict(days=days, sale=unread)) == (
        "On sale on 2 of the 4 days before today. The last sale ended 12 October.")
    assert words.how_often(_verdict(days=days)) == "On sale on 2 of the 4 days before today."
    assert words.how_often(_verdict(days=())) is None                          # never "0 days before today"
    assert "tracked" not in words.how_often(_verdict(days=days, sale=ended, on_sale=True))


def test_last_this_low_needs_todays_price_and_a_day_price():
    """S6 shows only when today's price is known and a day before today has a day price; never "0 days tracked"."""
    assert words.last_low(_verdict(days=_days_of("9.90"))) is None                        # today unknown
    assert words.last_low(_verdict(days=(), today="9.90")) is None                        # nothing before today
    assert words.last_low(_verdict(days=_days_of(None, None), today="9.90")) is None      # no day price
    assert words.last_low(_verdict(days=_days_of(None, "12.00"), today="9.90")) == (
        "Lowest in the 1 day with a known price.")                                       # 2 tracked, 1 with a price


def test_an_unread_sale_price_says_no_last_this_low():
    """price_unread, worked by `shopper.verdict` (the owner, 2026-11-11): a sale runs today whose price could not be
    read, so there is no today's price and no "Last this low", though every day tracked before today is at or below
    the listed price; "How often on sale" counts today as on sale, so a past sale is the last one before this one."""
    from test_verdict import _cases, _history, _judge, _sale, _struct, _today
    found = _judge(*_cases()["price_unread"][:1])
    assert (found.call, found.today_price, words.last_low(found)) == ("price_unread", None, None)
    past = _judge([*_history(), _sale(5, "4.00"), _today("5.00", _struct("13", valid=False))])
    assert words.how_often(past) == (
        "On sale on 1 of the 30 days before today. The last sale before this one ended 15 November, at ₪4.00.")


def test_the_badge_rows_words():
    """The plan's "Words this plan adds": each badge under "Elsewhere today" names its store type, then (q77) today's
    price when it has one, then the verdict, or the no-verdict line in lower case without its full stop."""
    deal = _verdict(column="ramilevy", today="7.00", usual="8.90", saving="1.90", struct=_condition_struct())
    assert words.short_badge(deal) == "Rami Levy · ₪7.00 · DEAL · ₪1.90 off"
    assert words.short_badge(_verdict("no_deal", column="ramilevy", today="8.90", usual="8.90", saving="0.00",
                                      struct=_condition_struct())) == "Rami Levy · ₪8.90 · NO DEAL"
    said = {call: words.short_badge(_verdict(call, column="ramilevy")) for call in ("too_few", "not_sold",
                                                                                   *words.NO_VERDICT)}
    assert said == {"too_few": "Rami Levy · too few files today", "not_sold": "Rami Levy · not sold today",
                    "no_sale": "Rami Levy · no sale today", "new": "Rami Levy · new today: no price history yet",
                    "some_stores": "Rami Levy · on sale at some stores only",
                    "price_unread": "Rami Levy · on sale, but the sale price could not be read",
                    "unread_today": "Rami Levy · sale prices could not be read today",
                    "mostly_unknown": "Rami Levy · on sale most days; earlier sale prices could not be read",
                    "no_history": "Rami Levy · no price history yet"}
    # a sale that fails S9 (q79): a NO DEAL like any other, with today's price (q77), its judged promotion's
    assert words.short_badge(_verdict("same_price", column="ramilevy", today="8.90", struct=_condition_struct())) == (
        "Rami Levy · ₪8.90 · NO DEAL")


def test_a_weighed_verdict_is_a_kilograms():
    """The plan's words for weighed products: the saving and the usual price a kilogram's, the condition in
    kilograms; a badge's price under "Elsewhere today" a kilogram's too (q77)."""
    kg = _condition_struct(per="kg")
    deal = _verdict(column="ramilevy", days=_days_of(*["69.90"] * 82), today="50.00", usual="69.90", saving="19.90",
                    struct=kg)
    assert words.badge(deal) == "At Rami Levy: DEAL · ₪19.90 off a kilogram"
    assert words.short_badge(deal) == "Rami Levy · ₪50.00 a kilogram · DEAL · ₪19.90 off a kilogram"
    assert words.reason(deal) == "Usually ₪69.90 a kilogram, sales included (82 days tracked)."
    assert words.reason(_verdict("no_deal", days=_days_of("9.90"), today="9.90", usual="9.90", saving="0.00",
                                 struct=kg)) == "It's been ₪9.90 a kilogram or less on 1 of the 1 day tracked."
    assert words.reason(_verdict("no_deal", days=_days_of("9.90"), today="9.50", usual="9.90", saving="0.40",
                                 struct=kg)) == "Only ₪0.40 below its usual ₪9.90 a kilogram (1 day tracked)."
    assert words.conditions(_condition_struct(buy=Decimal("1.500"), per="kg")) == ["When you buy 1.5 kilograms"]


@pytest.mark.parametrize("price, buy, said", [
    ("13.00", "2.000", ["2 for ₪26.00"]),
    ("10/3", "3", ["3 for ₪10.00"]),                    # the total of the exact price, not of the ₪3.33 shown
    ("74.925", "2", ["2 for ₪149.85"]),                 # "the second at half price", read as the whole deal (q101)
    ("13.00", "1", []),
    ("1/3", "2", ["When you buy 2"]),                   # two at ₪0.33 are neither ₪0.66 nor ₪0.67: no total is said
    (None, "2", ["When you buy 2"]),
    ("50.00", "2.5", ["When you buy 2.5"]),
], ids=["a pair", "a total that does not divide", "a whole deal", "one", "not whole agorot", "no price",
        "a part quantity"])
def test_a_sale_for_two_or_more_says_its_total(price, buy, said):
    """q71 (docs/whole-deal.md, "The line"; the owner, 2026-12-30: the total alone): "2 for ₪26.00" in place of "When
    you buy 2", the price each being "Price today"; where there is no whole total to say, the quantity as before."""
    assert words.conditions(_condition_struct(price, buy=Decimal(buy))) == said


def test_a_kilograms_deal_says_no_total():
    """q71: a deal by the kilogram keeps its quantity, a whole number of kilograms too: the scale sets what is paid."""
    assert words.conditions(_condition_struct("50.00", buy=Decimal("2"), per="kg")) == ["When you buy 2 kilograms"]


def test_the_total_stands_between_who_it_is_for_and_the_minimum_spend():
    club = _condition_struct("3.50", restrictions=["club"], buy=Decimal("2"), min_spend=Decimal("150"))
    assert words.conditions(club) == ["Club members only", "2 for ₪7.00", "Minimum spend ₪150.00"]


def test_the_conditions_in_shopper_words():
    """Question K's phrases with a capital letter, then the total of a sale for two or more, then the minimum spend;
    none for a plain promotion; never a programme's name (the fold-out's, in the chain's span)."""
    assert words.conditions(_condition_struct()) == []
    assert words.conditions(_condition_struct(restrictions=["other", "chain_card", "club"], programmes=["תו זהב"],
                                              buy=Decimal("3"), min_spend=Decimal("150"))) == [
        "Club members only", "The chain's card holders only", "Some customers only", "3 for ₪39.00",
        "Minimum spend ₪150.00"]


def test_the_store_first_words_say_no_never_phrase_or_we():
    """Every new word, over the calls and forms above: no NEVER phrase, no "we", "our" or "us", no odds word."""
    from shopper.verdict import Day
    sale = Day(date(2026, 10, 12), Decimal("9.90"), True)
    every = _condition_struct(restrictions=list(TARGET_PHRASES), buy=Decimal("2"), min_spend=Decimal("150"))
    verdicts = [_verdict(days=_days_of("11.90", None), today="9.90", usual="11.90", saving="2.00",
                         struct=_condition_struct(per=per), low=sale, sale=sale, on_sale=on_sale)
                for per in ("unit", "kg") for on_sale in (True, False)]
    verdicts += [_verdict("no_deal", days=_days_of("9.90"), today=today, usual="9.90", saving=saving,
                          struct=every) for today, saving in (("9.90", "0.00"), ("9.50", "0.40"))]
    verdicts += [_verdict(call, days=_days_of("9.90"), today="9.90") for call in ("too_few", "not_sold",
                                                                                   *words.NO_VERDICT)]
    verdicts += [_verdict("same_price", days=_days_of("9.90"), today="9.90", struct=every)]
    said = [words.ELSEWHERE, words.WORKED_OUT, *words.NO_VERDICT.values(), words.on_day(FRIDAY),
            words.not_sold("osherad", FRIDAY), words.not_sold("osherad", None), words.coming_sale(FRIDAY),
            *words.conditions(_condition_struct(restrictions=list(TARGET_PHRASES), buy=Decimal("2"),
                                                min_spend=Decimal("150")))]
    for found in verdicts:
        said += [words.short_badge(found), *([words.badge(found)] if found.call in ("deal", *NO_DEAL_CALLS) else [])]
        said += [line for line in (words.reason(found), words.last_low(found), words.how_often(found)) if line]
    for text in said:
        for version in (flatten(text), flatten(strip_tags(text))):
            assert not [phrase for phrase in NEVER if flatten(phrase) in version], text
            assert not PRONOUNS.search(version), text
            assert not [word for word in ODDS_WORDS if flatten(word) in version], text


# Store first (q33): a store type's front page (docs/store-first.md, "What a visitor sees" 4 and "Words"; the plan's
# "Words this plan adds", provisional until the owner's read)

def _column_day(record=True, promo_hole=False) -> ColumnDay:
    return ColumnDay(column="shufersal-sheli", slug="shufersal", day=FRIDAY, present=True, hole=not record,
                     promo_hole=promo_hole, promotions_error=None, included=20, with_file=20 if record else 5,
                     counted=20 if record else 5, promo_files=5 if promo_hole else 20)


def test_the_store_pages_words():
    """The plan's forms of the front headline, in q78's words (the design's own are pinned below): the noun always
    plural, its verb by N, "no products on sale to check" when M is none, thousands separated, its days of prices, one
    "1 day"; the design's search box and fold-out line verbatim; the store type's promotions line; the story's heading;
    "None yet", the design's "existing lead line"; the promotion hole's line, the no-verdict line with its full stop;
    and the fold-out's rules, pinned, with the code's own constants."""
    assert headline("shufersal-sheli", 1, 3, 37) == (
        "At Shufersal Sheli today: 1 of 3 products on sale is actually a deal. Based on 37 days of prices.")
    assert headline("shufersal-sheli", 0, 3, 1) == (
        "At Shufersal Sheli today: 0 of 3 products on sale are actually deals. Based on 1 day of prices.")
    assert headline("shufersal-sheli", 2, 2, 90) == (
        "At Shufersal Sheli today: 2 of 2 products on sale are actually deals. Based on 90 days of prices.")
    assert headline("ramilevy", 0, 0, 90) == "At Rami Levy today: no products on sale to check."
    assert headline("ramilevy", 1_234, 21_973, 88) == (
        "At Rami Levy today: 1,234 of 21,973 products on sale are actually deals. Based on 88 days of prices.")
    assert f'the search box ("{SEARCH_LABEL}")' in STORE_FIRST and SEARCH_LABEL == "Type a product name or the barcode"
    assert ["How a deal passes", FOLD_INTRO] == _table("Front fold-out")
    assert store_promotions_line("shufersal-sheli", 1840, 6210, None) == (
        "Today Shufersal Sheli lists 1,840 promotions carried by at least half its stores, on 6,210 products.")
    assert store_promotions_line("ramilevy", 1, 1, None) == (
        "Today Rami Levy lists 1 promotion carried by at least half its stores, on 1 product.")
    assert STORY_HEADING == "One of today's deals"
    assert NONE_YET == "None yet: a product needs 20 days of price history first." and f'"{NONE_YET}"' in STORE_FIRST
    assert NOT_READ_TODAY == words.NO_VERDICT["unread_today"] + "." == "Sale prices could not be read today."
    assert (DEAL_MIN, FRONT_LIMIT) == (Decimal("1.00"), 100)
    assert STORE_RULES == (
        "A promotion is checked when at least half of the store type's stores that sent price files today carry it and "
        "its sale price could be read.",
        "The product needs a listed price there on at least 20 of the 30 days before today.",
        "What it usually costs is the middle of its day prices over the days tracked in the 90 days before today: each "
        "day, the lower of its listed price and its sale price that day, so sales are included.",
        "It is a deal when its sale price is below its price without the sale and today's price is at least ₪1.00 "
        "below what it usually costs; a promotion for club members or for buying 2 counts too, its condition from the "
        "chain's fields named beside it.",
        "A day is tracked when the store type's prices and promotions were both read that day; a day not read is left "
        "out, never filled in.",
        "Deals are listed by the shekels saved, biggest first; the top 100 are shown. A deal on a product that fewer "
        "than half the stores sell still counts as a deal, but is left off the list. Every product is a search away.")


# The stricter deal row (q79: docs/honest-verdicts.md, section 4, "The fold-out's first rule", and section 6, the
# owner's ruling after reading the built pages: a sale that fails S9 is a NO DEAL with its reason)

HONEST = (ROOT / "docs" / "honest-verdicts.md").read_text(encoding="utf-8")
RULED = HONEST[HONEST.index("**Ruled by the owner after the build"):]          # the design's section 6, its rulings


def test_a_sale_that_fails_s9_is_a_no_deal_with_its_reason():
    """S9 (q79), the owner's ruling: a sale whose price is not below the listed price is a NO DEAL wherever one shows
    (the part's verdict, its badge, the badge row, there with today's price, q77), its reason under it in the owner's
    words: "The sale price is no lower than the regular price."; it has no saving, so its reason names no day. The two
    plain labels q79 replaced are gone from every word list."""
    assert f'"{words.NO_LOWER}"' in RULED and words.NO_LOWER == "The sale price is no lower than the regular price."
    same = _verdict("same_price", column="carrefour-city", days=_days_of("9.90"), today="9.90",
                    struct=_condition_struct())
    assert words.reason(same) == words.NO_LOWER
    assert words.verdict_words(same) == words.short_verdict(same) == "NO DEAL"
    assert words.badge(same) == "At Carrefour City: NO DEAL"
    assert words.short_badge(same) == "Carrefour City · ₪9.90 · NO DEAL"                 # with today's price (q77)
    assert NO_DEAL_CALLS == ("no_deal", "same_price")
    every = " ".join([*words.NO_VERDICT.values(), *words.SHORT.values(), *STORE_RULES]).lower()
    assert "sold at some stores only" not in every and "takes nothing off" not in every
    assert "same_price" not in (*words.NO_VERDICT, *words.SHORT)


def test_few_stores_is_a_line_of_its_own_never_a_reason_nor_in_a_badge():
    """q99 (docs/few-stores.md): the owner's words of 8 December, unchanged, say how few stores sell a product: "Only 20
    of 74 Carrefour City stores sell it." (the stores listing it today, of the store type's stores with a price file;
    one store "sells"). They are no verdict's reason: a deal, a no deal and a sale at the listed price carrying the
    counts keep the reason their price gives; and no badge names the stores."""
    assert '"Only 20 of 74 Carrefour City stores sell it."' in RULED
    assert words.sold_at("carrefour-city", 20, 74) == "Only 20 of 74 Carrefour City stores sell it."
    assert words.sold_at("carrefour-city", 1, 74) == "Only 1 of 74 Carrefour City stores sells it."
    assert words.sold_at("shufersal-deal", 1_234, 2_000) == "Only 1,234 of 2,000 Shufersal Deal stores sell it."
    few = {"column": "carrefour-city", "days": _days_of("9.90"), "struct": _condition_struct(), "sold_at": (20, 74)}
    deal = _verdict(today="8.90", usual="9.90", saving="1.00", **few)
    assert words.reason(deal) == "Usually ₪9.90, sales included (1 day tracked)."
    assert words.badge(deal) == "At Carrefour City: DEAL · ₪1.00 off"
    assert words.short_badge(deal) == "Carrefour City · ₪8.90 · DEAL · ₪1.00 off"
    no_deal = _verdict("no_deal", today="9.50", usual="9.90", saving="0.40", **few)
    assert words.reason(no_deal) == "Only ₪0.40 below its usual ₪9.90 (1 day tracked)."
    assert words.short_badge(no_deal) == "Carrefour City · ₪9.50 · NO DEAL"
    same = _verdict("same_price", today="9.90", **few)
    assert words.reason(same) == words.NO_LOWER
    assert words.short_badge(same) == "Carrefour City · ₪9.90 · NO DEAL"
    new = _verdict("new", today="8.90", **few)
    assert words.reason(new) is None
    assert words.short_badge(new) == "Carrefour City · ₪8.90 · new today: no price history yet"


def test_the_fold_outs_rules_are_the_designs():
    """The fold-out's two rules q99 rewords are the design's (docs/few-stores.md, "The fold-out's rules"): the deal
    rule, up to its semicolon, keeps the test of the price and no test of the number of stores; the list rule says a
    deal at few stores counts and is left off. The rule for what is checked names neither."""
    design = (ROOT / "docs" / "few-stores.md").read_text(encoding="utf-8")
    assert f"{STORE_RULES[3].split(';')[0]};" in design
    assert STORE_RULES[5] in design
    assert STORE_RULES[0] == ("A promotion is checked when at least half of the store type's stores that sent price "
                              "files today carry it and its sale price could be read.")
    assert "sell the product" not in STORE_RULES[0] and "without the sale" not in STORE_RULES[0]


def test_the_store_pages_lead_line():
    """`store_lead`, the first that applies: a hole today (prices from too few files) says the too-few line; a
    promotion hole, that sale prices could not be read; a store type without 20 days of records in the 30, "None
    yet"; else the headline over the front's deals (N, never its rows' count: here 2, with no row) and its checked."""
    from shopper.pages import StoreFront
    front = StoreFront("shufersal-sheli", True, (), 2, 3, 41, 1840, 6210)
    assert store_lead(front, _column_day()) == (
        "At Shufersal Sheli today: 2 of 3 products on sale are actually deals. Based on 41 days of prices.")
    assert store_lead(front, _column_day(record=False)) == "too few files today: 5 of 20 stores"
    assert store_lead(front, _column_day(record=False, promo_hole=True)) == "too few files today: 5 of 20 stores"
    assert store_lead(front, _column_day(promo_hole=True)) == NOT_READ_TODAY
    unready = StoreFront("shufersal-sheli", False, (), 0, 3, 41, 1840, 6210)
    assert store_lead(unready, _column_day()) == NONE_YET
    assert store_lead(unready, _column_day(promo_hole=True)) == NOT_READ_TODAY


# The headline's words and basis, "Last this low" before this sale, and when the day's prices arrive (q78:
# docs/honest-verdicts.md, section 3, with the owner's questions 3 and 4 of section 6)

def _designed(pattern: str) -> str:
    """A quoted phrase of the design's section 3, its bold marks dropped."""
    return _found(pattern, HONEST).replace("**", "")


def test_the_headline_is_the_designs():
    """The design's headline verbatim: "products on sale" (the owner's question 4), the verb by N, then the days of
    prices it rests on; the one-deal and nothing-to-check forms; the root label's words and the fold-out's count line,
    which joins its count of products to the headline's M only where the headline states one."""
    assert headline("osherad", 533, 2340, 37) == _designed(r"> (At Osher Ad today: .*? days of prices\.)") == (
        "At Osher Ad today: 533 of 2,340 products on sale are actually deals. Based on 37 days of prices.")
    one = _designed(r'One deal: "([^"]+)"')
    assert headline("osherad", 1, 3, 37) == f"At Osher Ad today: {one} Based on 37 days of prices."
    assert headline("osherad", 0, 0, 37) == _designed(r'Nothing to check: "([^"]+)"')
    assert headline("osherad", 0, 0, 0) == "At Osher Ad today: no products on sale to check."
    # the root's label: the same M, with no noun since the owner's ruling after the build (q79, section 6)
    assert " ".join(words.promotions_today(3659)) == _found(r'The front page\'s label for a store says "([^"]+)"',
                                                            RULED)
    assert words.promotions_today(3659) == ("3,659", "on sale today")
    assert words.promotions_today(1) == ("1", "on sale today")
    # the fold-out's count line, and its sentence joining the two counts of products
    assert store_promotions_line("osherad", 808, 2699, 2340) == _designed(r'joins the two: "([^"]+)"') == (
        "Today Osher Ad lists 808 promotions carried by at least half its stores, on 2,699 products. 2,340 of those "
        "products are counted above: the ones this page could check.")
    assert store_promotions_line("ramilevy", 1, 1, 1) == (
        "Today Rami Levy lists 1 promotion carried by at least half its stores, on 1 product. 1 of those products is "
        "counted above: the one this page could check.")
    assert store_promotions_line("osherad", 808, 2699, None) == (
        "Today Osher Ad lists 808 promotions carried by at least half its stores, on 2,699 products.")


def test_last_this_low_before_this_sale_is_the_designs():
    """S6 (q78): when today is on sale, the line names the days before this sale, S7's: the design's two forms, its
    count by `_counted`'s rule over those days alone, never this sale's, and never called "tracked" (the owner's ruling
    of 8 December 2026, now the design's "None found" words); nothing with no day before this sale that has a day
    price; today not on sale, the words as before."""
    from shopper.verdict import Day
    before = [Day(date(2026, 11, n), Decimal("23.90"), False) for n in range(1, 27)]
    before += [Day(date(2026, 11, 27), Decimal("19.90"), True), Day(date(2026, 11, 28), Decimal("23.90"), False)]
    sale = tuple(Day(date(2026, 12, n), Decimal("19.90"), True) for n in range(1, 8))
    found = _verdict("no_deal", days=(*before, *sale), today="19.90", low=before[26], on_sale=True)
    assert found.days_before_sale == tuple(before)
    assert words.last_low(found) == _designed(r'A day found: "([^"]+)"') == (
        "Last this low before this sale: 27 November, at ₪19.90.")
    # none found: the 22 days before this sale, all priced; one of them unknown, its own count
    sold = _verdict(days=_days_of(*["12.90"] * 22, *["9.90"] * 5, on=range(22, 27)), today="9.90", on_sale=True)
    assert words.last_low(sold) == _designed(r'None found: "([^"]+)"') == (
        "Lowest in the 22 days before this sale.")
    unknown = _verdict(days=_days_of(*["12.90"] * 10, None, *["12.90"] * 11, *["9.90"] * 5, on=range(22, 27)),
                       today="9.90", on_sale=True)
    assert words.last_low(unknown) == "Lowest in the 21 days with a known price before this sale."
    one = _verdict(days=_days_of("12.90", *["9.90"] * 3, on=range(1, 4)), today="9.90", on_sale=True)
    assert words.last_low(one) == "Lowest in the 1 day before this sale."
    # no tracked day before this sale: nothing, though every day of the sale has a day price
    always = _verdict(days=_days_of(*["9.90"] * 37, on=range(37)), today="9.90", on_sale=True)
    assert (always.days_before_sale, words.last_low(always)) == ((), None)
    assert words.how_often(always) == "On sale on 37 of the 37 days before today."
    # today not on sale: the words as before
    plain = _verdict("no_sale", days=_days_of(*["12.90"] * 22, *["9.90"] * 5, on=range(22, 27)), today="12.90",
                     low=_days_of(*["12.90"] * 22)[-1])
    assert words.last_low(plain) == "Last this low: 22 October, at ₪12.90."
    lowest = _verdict("no_sale", days=_days_of(*["12.90"] * 22, *["9.90"] * 5, on=range(22, 27)), today="8.90")
    assert words.last_low(lowest) == "Lowest in the 27 days tracked."


def test_the_arrival_time_is_inside_the_site_runs_window():
    """When the day's prices arrive (q78): one constant, "around" a time that lies between the site run's scheduled
    start and that start plus the run's limit, both read from template.yaml (the Basket schedule, a daily cron in
    Israel time, and the function's Timeout); the method page's start and limit are the template's too."""
    import json

    from cfnlint.decode import decode
    from test_template import DAILY, ISRAEL

    decoded, matches = decode(str(ROOT / "template.yaml"))
    assert not matches, matches
    function = decoded["Resources"]["BasketFunction"]["Properties"]
    [run] = [event["Properties"] for event in function["Events"].values()
             if json.loads(event["Properties"]["Input"])["mode"] == "basket"]
    assert run["ScheduleExpressionTimezone"] == ISRAEL
    cron = DAILY.fullmatch(run["ScheduleExpression"])
    start = int(cron["hour"]) * 60 + int(cron["minute"])                     # minutes after Israel midnight
    limit = function["Timeout"] // 60

    def minutes(clock: str) -> int:
        hour, minute = clock.split(":")
        return int(hour) * 60 + int(minute)

    assert (minutes(words.RUN_START), words.RUN_LIMIT) == (start, limit) == (12 * 60 + 33, 15)
    assert start <= minutes(words.NEW_PRICES) <= start + limit
    assert words.NEW_PRICES == "12:45"
    assert words.ARRIVAL == "New prices every day around 12:45." == _designed(r'\d{4}\. (New prices [^"]+)"')
    assert date_line(date(2026, 12, 8)) == _designed(r'\(`date_line`[^)]*\): "([^"]+)"') == (
        "Prices of Tuesday 8 December 2026. New prices every day around 12:45.")


# The site's look (q36): the decided words (docs/site-look.md, "Word changes"; the site-look plan's "Words")

SITE_LOOK = (ROOT / "docs" / "site-look.md").read_text(encoding="utf-8")


def _site_look_words() -> list[str]:
    """The site look's new words over their forms, for the NEVER, pronoun and odds checks above."""
    deal = _verdict(days=_days_of("11.90", None, "11.90"), today="9.90", usual="11.90", saving="2.00",
                    struct={"per": "kg"})
    no_deal = _verdict("no_deal", days=_days_of("9.90", None, "9.90"), today="9.90", usual="9.90", saving="0.00",
                       struct={"per": "unit"})
    small = _verdict("no_deal", days=_days_of("9.90", None, "9.90"), today="9.50", usual="9.90", saving="0.40",
                     struct={"per": "unit"})
    return [words.ROOT_TITLE, words.ROOT_LINE, words.PRICE_TODAY, *words.STATS_HEADS, words.TODAY_WORD,
            words.short_day(FRIDAY), words.month_name(FRIDAY), words.price_line(deal), words.price_line(no_deal),
            words.verdict_words(deal), words.verdict_words(no_deal), words.short_verdict(deal),
            *(words.short_verdict(_verdict(call)) for call in ("too_few", "not_sold", *words.NO_VERDICT)),
            words.reason(deal), words.reason(no_deal), words.reason(small), words.last_low(deal),
            " ".join(words.promotions_today(1347)), " ".join(words.promotions_today(1)), words.chart_summary(deal)]


def test_a_page_never_shows_two_numbers_called_days_tracked():
    """The owner's rule (site-look.md, "Word changes" 3): over tests/shopper_random.py's histories, today a record
    with its promotions read, the numbers before "days tracked" (or "day tracked") in the reason, "Lowest in the ..."
    and "How often on sale" are one number; and the histories hold verdicts whose two counts differ, so the rule is
    tried. "Lowest in the 22 days before this sale." (q78, as the owner ruled on 8 December 2026) names another set,
    the days before this sale, and never calls them tracked; test_last_this_low_before_this_sale_is_the_designs holds
    its words."""
    import random

    import shopper_random
    from shopper.history import READ_DAYS
    from shopper.verdict import verdict
    from test_verdict import COLUMN, DAY, _column_days, back
    rng = random.Random(36)
    differing = before = 0
    for n in range(400):
        column_days = shopper_random.column_days(rng, COLUMN, "shufersal", back(READ_DAYS + 5), back(1))
        column_days[(COLUMN, DAY)] = _column_days()[(COLUMN, DAY)]
        pair = shopper_random.pair(rng, COLUMN, shopper_random.code(n), back(READ_DAYS + 5), DAY)
        found = verdict(pair, COLUMN, column_days, DAY)
        said = [line for line in (words.reason(found), words.last_low(found), words.how_often(found)) if line]
        tracked = re.findall(r"(\d+) days? tracked", " ".join(said))
        assert len(set(tracked)) <= 1, said
        differing += words.reason(found) is not None and len(found.priced) != len(found.days)
        before += any("before this sale" in line for line in said)
    assert differing > 10, differing
    assert before > 10, before


def test_the_front_pages_words():
    """The front page's headline and the line under it, the owner's (site-look.md, "Word changes" 1 and 2): "Deal"
    and "No Deal" each set on its label."""
    assert words.ROOT_TITLE == "Deal or No Deal?" and f'(written "{words.ROOT_TITLE}"' in SITE_LOOK
    assert words.ROOT_LINE == ("Find out if a sale is actually a deal: pick the store you're in, then look up the "
                               "product. Each sale is checked against what it usually costs there.")
    assert f'"{words.ROOT_LINE}"' in SITE_LOOK
    assert words.ROOT_TITLE.removesuffix("?").split(" or ") == ["Deal", "No Deal"]


def test_the_price_line():
    """"Price today: ₪14.00" under the verdict (site-look.md, "Word changes" 8), a weighed deal's a kilogram's (P4);
    none without today's price: on a hole, not sold, sale prices not read today, or a sale whose price was not
    read."""
    from test_verdict import _cases, _judge
    assert words.PRICE_TODAY == "Price today:"
    assert words.price_line(_verdict("no_sale", today="14.00")) == "Price today: ₪14.00"
    deal = _verdict(column="ramilevy", today="50.00", usual="69.90", saving="19.90", struct={"per": "kg"})
    assert words.price_line(deal) == "Price today: ₪50.00 a kilogram"
    for call in ("unread_today", "price_unread", "not_sold", "too_few"):
        points, days = _cases()[call]
        found = _judge(points, **days)
        assert (found.call, words.price_line(found)) == (call, None)


def test_the_charts_words():
    """The chart's short dates, month names, table heads and key (site-look.md, "Word changes" 5, 6 and 9); "today"
    under today's price at the line's end, on the dates' line when today has none, and as the date of a lowest or
    highest that is today's."""
    assert words.short_day(date(2026, 8, 16)) == "16 Aug"
    assert words.short_day(date(2026, 11, 7)) == "7 Nov"
    assert words.month_name(date(2026, 9, 1)) == "Sep"
    assert words.STATS_HEADS == ("Lowest", "Highest", "Today")
    assert words.TODAY_WORD == "today"
    # the key names only the marks that need words (the owner, 2026-11-16: one line; "what does 'shelf price' even
    # mean in this context?")
    assert words.CHART_KEY == ("on sale", "on sale, price not read")


def test_the_verdict_alone_and_the_badge_rows_words():
    """A store row's badge is the verdict alone, without "At <store>:" (site-look.md, "Word changes" 8); a badge under
    "Elsewhere today" is the store type's name, then (q77) today's price when it has one, then what follows it
    (`short_verdict`)."""
    from shopper.columns import BY_KEY
    deal = _verdict(column="ramilevy", today="7.00", usual="8.90", saving="1.90", struct=_condition_struct())
    no_deal = _verdict("no_deal", column="ramilevy", today="8.90", usual="8.90", saving="0.00",
                       struct=_condition_struct())
    assert (words.verdict_words(deal), words.verdict_words(no_deal)) == ("DEAL · ₪1.90 off", "NO DEAL")
    with pytest.raises(ValueError, match="no_sale"):
        words.verdict_words(_verdict("no_sale"))
    assert words.short_verdict(deal) == "DEAL · ₪1.90 off"
    assert [words.short_verdict(_verdict(call)) for call in ("no_sale", "too_few", "not_sold")] == [
        "no sale today", "too few files today", "not sold today"]
    assert (words.short_badge(deal), words.short_badge(no_deal)) == ("Rami Levy · ₪7.00 · DEAL · ₪1.90 off",
                                                                      "Rami Levy · ₪8.90 · NO DEAL")
    for found in (_verdict(call, column="ramilevy") for call in ("too_few", "not_sold", *words.NO_VERDICT)):
        assert words.short_badge(found) == f"{BY_KEY[found.column].name} · {words.short_verdict(found)}"


def test_promotions_today():
    """A store's label on the front page: its count, then the words (site-look.md, "Word changes" 4; with no noun
    since q79, the owner's of 2026-12-08: "products on sale today" ran past the label's box at 390 pixels), so one and
    many read alike."""
    assert words.promotions_today(1347) == ("1,347", "on sale today")
    assert words.promotions_today(1) == ("1", "on sale today")
    assert words.promotions_today(0) == ("0", "on sale today")


def test_the_summary_counts_today():
    """The chart's spoken summary takes its lowest and highest over the tracked days' day prices and today's price
    (site-look.md, "Calls made in this design" 3), so a deal at a new low says it: the design's example (its chart,
    "The chart"); and a price today above every day's says it as the highest. The figures are day prices, as the one
    line draws them (a tracked day carries no listed price)."""
    from shopper.verdict import Day
    days = (Day(date(2026, 11, 9), Decimal("9.90"), False),
            Day(date(2026, 11, 10), Decimal("10.00"), False),
            Day(date(2026, 11, 11), Decimal("9.90"), True),
            Day(date(2026, 11, 12), Decimal("9.90"), False))
    deal = _verdict(days=days, today="2.90", usual="9.90", saving="7.00", struct={"per": "unit"})
    assert words.chart_summary(deal) == "Price chart: usually ₪9.90, lowest ₪2.90, highest ₪10.00, today ₪2.90."
    assert f'aria-label="{words.chart_summary(deal)}"' in SITE_LOOK
    dearer = _verdict("no_sale", days=days, today="11.50")
    assert words.chart_summary(dearer) == "Price chart: lowest ₪9.90, highest ₪11.50, today ₪11.50."


# q77: today's price in each "Elsewhere today" badge (docs/honest-verdicts.md, section 2, and section 6's question 6;
# the design is HONEST, read above for q79)

def _badge_examples() -> list[str]:
    """The quoted words of the design's "What each badge shows", in its order."""
    return _quoted(HONEST.split("**What each badge shows.**", 1)[1].split("\n\n", 1)[0])


def test_a_badge_says_todays_price_in_the_designs_words():
    """Section 2's examples verbatim: a badge is the store type's name, then today's price, its part's own "Price
    today" in `price_text`'s words (a weighed product's a kilogram's), then the verdict or the plain line as before;
    the conditions that price needs in the part's own words."""
    price_today, city, shufersal_deal, rami, weighed, buy_2, club = _badge_examples()
    assert f"{price_today}:" == words.PRICE_TODAY
    plain = _condition_struct()
    assert words.short_badge(_verdict(column="carrefour-city", today="23.90", usual="32.90", saving="9.00",
                                      struct=plain)) == city
    assert words.short_badge(_verdict("no_deal", column="shufersal-deal", today="19.90", usual="19.90",
                                      saving="0.00", struct=plain)) == shufersal_deal
    assert words.short_badge(_verdict("no_sale", column="ramilevy", today="26.80")) == rami
    kilogram = _verdict(column="ramilevy", today="50.00", usual="69.90", saving="19.90",
                        struct=_condition_struct(per="kg"))
    assert words.short_parts(kilogram)[1] == weighed
    two = _verdict(column="ramilevy", today="13.00", usual="24.90", saving="11.90",
                   struct=_condition_struct("13.00", buy=Decimal("2")))
    members = _verdict("no_deal", column="ramilevy", today="8.50", usual="8.90", saving="0.40",
                       struct=_condition_struct(restrictions=["club"]))
    assert [words.short_parts(two)[2], words.short_parts(members)[2]] == [buy_2, club]
    assert words.short_badge(members) == "Rami Levy · ₪8.50 · Club members only · NO DEAL"


def test_a_badges_price_is_its_parts_price_today_for_every_call():
    """Section 2: a badge's price is its part's own "Price today" (`price_line`'s figure), today's price and never the
    usual price, for every call that has one, a sale that fails S9 (q79) among them, its price the sale's; no price
    where the part has none (too few files, not sold, sale prices not read today, a sale whose price was not read), and
    such a badge reads as before, the name then its line. The verdicts are `shopper.verdict`'s own, over test_verdict's
    cases: a sale at ₪3.00 against a listed ₪5.00 (at ₪5.00, the listed price, for same_price)."""
    from test_verdict import _cases, _history, _judge, _struct, _today
    found = {case: _judge(points, **days) for case, (points, days) in _cases().items()}
    found["no_deal"] = _judge([*_history(), _today("5.00", _struct("4.50"))])
    expected = {"too_few": None, "not_sold": None, "unread_today": None, "price_unread": None, "no_sale": "₪5.00",
                "some_stores": "₪5.00", "few stores": "₪3.00", "same_price": "₪5.00", "new": "₪3.00",
                "no_history": "₪3.00", "mostly_unknown": "₪3.00", "13 of 27": "₪3.00", "13 of 26": "₪3.00",
                "no_deal": "₪4.50"}
    assert {case: words.short_parts(verdict)[1] for case, verdict in found.items()} == expected
    assert (found["13 of 27"].call, found["13 of 27"].usual, found["no_deal"].call) == ("deal", Decimal("5.00"),
                                                                                        "no_deal")
    assert [found[call].call for call in FAILS_S9] == list(FAILS_S9)
    for case, verdict in found.items():
        line = words.price_line(verdict)
        assert (None if line is None else line.removeprefix(f"{words.PRICE_TODAY} ")) == expected[case], case
        price = "" if expected[case] is None else f" · {expected[case]}"
        assert words.short_badge(verdict) == f"Shufersal Deal{price} · {words.short_verdict(verdict)}", case


def test_a_badge_names_the_conditions_its_price_needs():
    """Section 2 and section 6's question 6: when the promotion judged has conditions, the badge names them after its
    price, in the part's own words (`conditions`, joined as the label joins them), so a price that needs a card never
    sits bare beside one that does not; a badge whose promotion has none, or with no promotion judged (its price the
    listed price), names none and has no empty part."""
    every = _condition_struct("23.90", restrictions=["club"], buy=Decimal("2"), min_spend=Decimal("150"))
    deal = _verdict(column="carrefour-city", today="23.90", usual="32.90", saving="9.00", struct=every)
    named = "; ".join(words.conditions(every))
    assert words.short_parts(deal) == ("Carrefour City", "₪23.90", named, "DEAL · ₪9.00 off")
    assert named == "Club members only; 2 for ₪47.80; Minimum spend ₪150.00"
    assert words.short_badge(deal) == f"Carrefour City · ₪23.90 · {named} · DEAL · ₪9.00 off"
    unknown = _verdict("mostly_unknown", column="osherad", today="3.00", struct=_condition_struct(restrictions=["club"]))
    assert words.short_badge(unknown) == ("Osher Ad · ₪3.00 · Club members only · on sale most days; earlier sale "
                                          "prices could not be read")
    plain = _verdict(column="carrefour-city", today="23.90", usual="32.90", saving="9.00", struct=_condition_struct())
    shelf = _verdict("no_sale", column="carrefour-city", today="23.90")
    assert [words.short_parts(found)[2] for found in (plain, shelf)] == [None, None]
    assert [words.short_badge(found) for found in (plain, shelf)] == ["Carrefour City · ₪23.90 · DEAL · ₪9.00 off",
                                                                      "Carrefour City · ₪23.90 · no sale today"]


@pytest.mark.parametrize("call", FAILS_S9)
def test_a_badge_of_a_sale_that_fails_s9_gives_its_price_and_conditions(call):
    """Section 2, with section 6's ruling after the build: a sale that fails S9 (q79) is a NO DEAL like any other
    wherever a NO DEAL shows, the badges included, so its badge too gives its part's own "Price today" (`price_line`'s
    figure) and the conditions that price needs, in section 2's order: the name, the price, the conditions, then NO
    DEAL; a weighed product's price a kilogram's; with no conditions, none, and no empty part."""
    every = _condition_struct("8.90", restrictions=["club"], buy=Decimal("2"))
    found = _verdict(call, column="carrefour-city", today="8.90", struct=every)
    named = "; ".join(words.conditions(every))
    assert named == "Club members only; 2 for ₪17.80"
    assert words.price_line(found) == f"{words.PRICE_TODAY} ₪8.90"
    assert words.short_parts(found) == ("Carrefour City", "₪8.90", named, "NO DEAL")
    assert words.short_badge(found) == f"Carrefour City · ₪8.90 · {named} · NO DEAL"
    weighed = _verdict(call, column="carrefour-city", today="50.00", struct=_condition_struct(per="kg"))
    assert words.short_badge(weighed) == "Carrefour City · ₪50.00 a kilogram · NO DEAL"


# The front page's link preview card (q45: docs/link-preview.md, "What changes")

def test_the_cards_words_are_the_designs():
    """The card's title and description are the design's table, verbatim, and its picture's alt text gives the
    picture's words as it shows them: the site's name, the question, the five chains' line."""
    spec = (ROOT / "docs" / "link-preview.md").read_text(encoding="utf-8")
    assert words.CARD_TITLE == "Deal or No Deal: is it actually a deal?"
    assert f"| `og:title` | {words.CARD_TITLE} |" in spec
    assert words.CARD_DESCRIPTION == ("Pick the store you're in, look up the product: each sale is checked against "
                                      "what it usually costs there. Shufersal, Rami Levy, Osher Ad, Carrefour and "
                                      "Yochananof.")
    assert f"| `og:description` | {words.CARD_DESCRIPTION} |" in spec
    assert words.CARD_ALT == ("Deal or No Deal. Is it actually a deal? "
                              "Shufersal · Rami Levy · Osher Ad · Carrefour · Yochananof")


def test_the_cards_words_say_no_never_phrase_or_we():
    for text in (words.CARD_TITLE, words.CARD_DESCRIPTION, words.CARD_ALT):
        assert not [phrase for phrase in NEVER if flatten(phrase) in flatten(text)], text
        assert not PRONOUNS.search(flatten(text)), text


WITH_PRICE = ("no_sale", "some_stores", "new", "no_history", "mostly_unknown", "deal", "no_deal", "same_price")


@pytest.mark.parametrize("call", WITH_PRICE)
def test_a_weighed_products_price_today_says_a_kilogram_on_every_call_with_one(call):
    """W4: a weighed product's price today says a kilogram, whatever the call and whether or not a promotion is judged."""
    for struct in (None, _condition_struct()):
        found = _verdict(call, today="69.90", weighed=True, struct=struct)
        assert words.price_line(found) == "Price today: ₪69.90 a kilogram"
        assert words.short_parts(found)[1] == "₪69.90 a kilogram"


def test_the_designs_badge():
    found = _verdict("some_stores", column="ramilevy", today="110.00", weighed=True)
    assert words.short_badge(found) == "Rami Levy · ₪110.00 a kilogram · on sale at some stores only"


def test_a_judged_kilogram_promotion_labels_its_part_when_the_rows_say_nothing():
    found = _verdict("deal", today="50.00", struct=_condition_struct(per="kg"))
    assert words.price_line(found) == "Price today: ₪50.00 a kilogram"


def test_a_unit_product_stays_bare():
    assert words.price_line(_verdict("no_sale", today="14.00", struct=None)) == "Price today: ₪14.00"
    assert words.price_line(_verdict("deal", today="14.00", struct=_condition_struct())) == "Price today: ₪14.00"


def test_the_listed_price_says_a_kilogram_when_asked():
    assert words.listed_price(Decimal("69.90"), kilogram=True) == \
        "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files"
    assert words.listed_price(Decimal("69.90")) == \
        "Listed price ₪69.90, before promotions, as listed in the chain's price files"


def test_the_charts_text_says_todays_kilogram_alone():
    found = _verdict("no_sale", days=_days_of("69.90", "69.90", "50.00"), today="50.00", usual="69.90", weighed=True)
    assert words.chart_summary(found) == \
        "Price chart: usually ₪69.90, lowest ₪50.00, highest ₪69.90, today ₪50.00 a kilogram."
    bare = _verdict("no_sale", days=_days_of("69.90", "69.90", "50.00"), today="50.00", usual="69.90")
    assert words.chart_summary(bare).endswith("today ₪50.00.")


def test_earlier_prices_stay_bare_beside_a_kilogram():
    """Decision 7: only today's prices say a kilogram."""
    days = _days_of("65.00", "69.90", "50.00", "69.90", "69.90", on=(2,))
    found = _verdict("no_sale", days=days, today="69.90", weighed=True, low=days[0], sale=days[2])
    assert words.last_low(found) == "Last this low: 1 October, at ₪65.00."
    assert words.how_often(found).endswith("The last sale ended 3 October, at ₪50.00.")


def test_the_method_page_s_fixed_sentences_are_of_the_prompt_that_wrote_the_names():
    """How the English names were read and what they cost (NAMES_READ, NAMES_FIRST_READ, NAMES_COST) is fixed text, true
    of the names written under this one prompt."""
    assert FROZEN_PROMPT_SHA256 == "33355af866a33f63115c0bb2a23223ba3625239512a37055e41be7cf5415cafc", (
        "the names' prompt changed: names written under a new prompt need a new read of 200 of them, and new sentences "
        "in place of shopper.words' NAMES_READ, NAMES_FIRST_READ and NAMES_COST; then pin the new prompt here")
