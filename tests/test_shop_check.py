"""The site check before every upload (`shopper.check`; the plan's Task 20 and its pre-flights' B5, B2, N3, N4 and N7):
a site `shopper.build.build_site` writes passes, and each fault put into it is named, alone where it can be, by its
file and its rule.

The site is tests/test_shop_build.py's tree (the basket's golden day and 40 days of Osher Ad), built once a module by
the hand build (the read-only freezer), with three things a real morning has and the tree lacks: Carrefour's
promotions not read today, with milk listed at both Carrefour columns, so P10's sentence is on both of milk's
Carrefour sections (question M (g)); a published ledger naming an earlier frozen day and the day itself, whose files
went up on their own day and are not in the build (B5); and a day scored 14 days back, listed in the site-day file's
`scored_days`, whose scores file is not in the build either (B2). Each test copies the site and breaks one thing; a
test of a store's name renames the store in a copy of the data's store list and builds the site again. Names,
barcodes and prices are synthetic."""
import gzip
import html
import json
import re
import shutil
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from basket.chains import SLUGS
from basket.check import NOT_ADVICE, NoPages, flatten, strip_tags
from basket.page import HE_SPAN
from basket.words import REVISED
from shopper.assets import CARD_IMAGE, FOLDER, FONTS, LICENCES, SCANNER, SCANNER_FILES, STYLESHEET, asset_files, hashed
from shopper.build import LEDGER, MARKER, build_site
from shopper.check import check_site, main
from shopper.extract import extract_chain_day
from shopper.freeze import Frozen, ReadOnlyFreezer, scores_site_key, site_key
from shopper.pages import store_path
from shopper.product import page_path
from shopper.readings import MODEL_SPAN
from shopper.score import DaySummary, summary_json, summary_path
from shopper.search import CHAIN_SPAN
from shopper.shell import ADDRESS, SCAN_TAG, SCRIPT_TAG, scan_button
from shopper.siteday import site_day_path
from shopper.words import ALWAYS, CREDIT_START, NEVER, ODDS_WORDS, date_line, no_odds_yet, unreadable
from shopper.wordindex import EMPTY_MANIFEST, node_key
from shopper.wordindex import MANIFEST as WORD_MANIFEST
from shopper.wordindex import files as word_files
from test_build import BASKET, DAY, EGGS, MILK, golden_tree
from test_history import _row, _table
from test_memory import Counting
from test_shop_build import NOW, OSHER, STAMP, _frozen_file, _history, _published_ledger, _sha, _synced
from test_wordindex import _milk_and_chocolate, wrong_shapes

ERROR = "carrefour: PromoFull7290055700007-001-002-20260101-0800.gz: RewardType 7 not seen in the chain's files"
EARLIER = DAY - timedelta(days=20)                    # a day frozen before, its file up since that day
T = DAY - timedelta(days=14)                          # the day scored on DAY, its scores file up since DAY
MILK_PAGE = page_path(MILK)
STORE = store_path(OSHER)                             # Osher Ad's front page, milk's row on it
SEARCH_SCRIPT = SCRIPT_TAG.format(up="")              # the one script at the root's depth
CITY, MARKET = "carrefour-city", "carrefour-market"
BODY = _frozen_file(((OSHER, EGGS),))
FROZEN = [Frozen(day=day, body=BODY, sha256=_sha(BODY), frozen_at=at, on_time=True, status="same")   # as published
          for day, at in ((EARLIER, datetime(2025, 12, 12, 10, 33, 7, tzinfo=timezone.utc)), (DAY, STAMP))]
ONLINE = "\u05e9\u05d5\u05e4\u05e8\u05e1\u05dc ONLINE"          # store 413's name in the tree's store list
FONT_FILES = dict(zip(FONTS, [key for key in asset_files() if key.endswith(".woff2")]))   # font to assets/<hashed>
LICENCE_FILES = [f"{FOLDER}/{licence}" for licence in LICENCES]
STRAY = ("in assets/, which holds only the stylesheet, the fonts it names, their licences, the card's picture and the "
         "scanner's files")
# The scanner's six files in assets/ (q35): the library, its .wasm, their two licences, the view's stylesheet and
# scan.js, which names the three it loads by their names in assets/
LIBRARY_FILE, WASM_FILE, _, _, VIEW_SHEET, _ = SCANNER_FILES
LOADED = {"library": LIBRARY_FILE, "wasm": WASM_FILE, "style": VIEW_SHEET}
OUTSIDE_ADDRESS = "an outside address (http: or https:)"


def build(data: Path, site: Path) -> Path:
    """The site the hand build writes from `data`, beside the published ledger of the two frozen days; its memory read
    by a Counting reader, so no test reads the machine (q85)."""
    _published_ledger(site, *FROZEN)
    build_site(DAY, data, site, NOW, "11:48", ReadOnlyFreezer(data), basket_path=BASKET, min_items=1, memory=Counting())
    return site


@pytest.fixture(scope="module")
def tree(tmp_path_factory) -> tuple[Path, Path]:
    """The data folder and the site (the module's docstring), built once."""
    root = tmp_path_factory.mktemp("built")
    data = golden_tree(root / "golden")
    for slug in SLUGS:
        extract_chain_day(data / "raw", slug, DAY, data / "tables")
    _history(data, 40)
    _table(data / "tables", "carrefour", DAY, rows=[_row(CITY, MILK, "7.20"), _row(MARKET, MILK, "7.35")], error=ERROR)
    assert _synced(data, DAY, BODY, STAMP) == FROZEN[1]
    path = summary_path(data / "tables", T)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(summary_json(DaySummary(day=T, frozen_at=datetime(2025, 12, 18, 10, 33, tzinfo=timezone.utc),
                                             on_time=True, model_version="1", target_version="1", by_column={})))
    return data, build(data, root / "site")


@pytest.fixture(scope="module")
def built(tree) -> Path:
    return tree[1]


@pytest.fixture
def site(built, tmp_path) -> Path:
    """A copy of the built site, for one test to break."""
    return Path(shutil.copytree(built, tmp_path / "site"))


def replace(site: Path, name: str, old: str, new: str, count: int = 1) -> None:
    """The page `name` with its `count` copies of `old` replaced by `new` (count=0: every copy, at least one)."""
    path = site / name
    text = path.read_text(encoding="utf-8")
    assert (text.count(old) == count) if count else old in text, old
    path.write_text(text.replace(old, new), encoding="utf-8")


def add(site: Path, name: str, markup: str) -> None:
    """`markup` put at the top of the page's <main> (a store page's carries its `data-store`)."""
    path = site / name
    text = path.read_text(encoding="utf-8")
    opening = re.search(r"<main\b[^>]*>\n", text)
    assert opening, name
    path.write_text(text[:opening.end()] + markup + "\n" + text[opening.end():], encoding="utf-8")


def in_section(site: Path, name: str, column: str, old: str, new: str) -> None:
    """In the page's section of `column`, its one copy of `old` replaced by `new`."""
    path = site / name
    text = path.read_text(encoding="utf-8")
    start = text.index(f'<section data-column="{column}"')
    end = text.index("</section>", start)
    section = text[start:end]
    assert section.count(old) == 1, old
    path.write_text(text[:start] + section.replace(old, new) + text[end:], encoding="utf-8")


def site_day(site: Path) -> dict:
    return json.loads(site_day_path(site, DAY).read_text(encoding="utf-8"))


def write_site_day(site: Path, found: dict) -> None:
    path = site / "site-days" / f"{found['day']}.json"
    path.write_text(json.dumps(found), encoding="utf-8")


# ---- the clean site ----

def test_a_clean_site_passes(site):
    found = site_day(site)
    assert found["chains"]["carrefour"]["promotions_error"] == {   # the premises (kind, file, field; never the value)
        "kind": "format changed", "file": "PromoFull7290055700007-001-002-20260101-0800.gz", "field": "RewardType"}
    assert not any(column["gate"]["open"] for column in found["columns"].values())
    milk = (site / MILK_PAGE).read_text(encoding="utf-8")
    for column in (CITY, MARKET):
        start = milk.index(f'<section data-column="{column}" id="c-{column}" data-chain="carrefour">')
        assert unreadable("carrefour") in milk[start:milk.index("</section>", start)]
    assert CHAIN_SPAN.split("{}")[0] in milk and SEARCH_SCRIPT in (site / "index.html").read_text(encoding="utf-8")
    assert len(named(site)) > 2 and all((site / key).is_file() for key in named(site))   # the build's word index
    assert check_site(site) == []


# ---- chains' spans ----

@pytest.mark.parametrize("words", ["a fake sale, we promise you", "the true price; trust us", "odds 1 in 3"])
def test_a_never_word_inside_a_chains_name_passes(site, words):
    """Call 11: a chain's text is read for markup only, so its own words count for no rule."""
    add(site, MILK_PAGE, CHAIN_SPAN.format(words))
    add(site, "method.html", CHAIN_SPAN.format(words))
    assert check_site(site) == []


@pytest.mark.parametrize("inside, more", [("<b>Milk</b>", []), ("Milk > water", []), ("Milk<", []),
                                          ("Milk<script>x</script>",
                                           [f"a script other than {SCRIPT_TAG.format(up='../')}"])])
def test_markup_inside_a_chains_span_fails(site, inside, more):
    add(site, MILK_PAGE, CHAIN_SPAN.format(inside))
    assert check_site(site) == [f"{MILK_PAGE}: {problem}" for problem in ["markup inside a chain's span", *more]]


@pytest.mark.parametrize("store", ["Trick Mall US", ONLINE + " US"])
def test_a_store_left_out_by_rule_named_with_a_never_word_passes(tree, tmp_path, store):
    """Call 11 (the task review's finding 1, the re-review's probe): a store left out by rule is named on basket.html
    and method.html as its chain publishes it, Latin letters and all, whole in basket.page's span for a Hebrew name, and
    so read for markup only. The store is renamed in Shufersal's store list, and the site built again from it."""
    data = Path(shutil.copytree(tree[0], tmp_path / "data"))
    listed = next((data / "raw" / "chain=shufersal" / f"date={DAY.isoformat()}").glob("Stores*.gz"))
    xml = gzip.decompress(listed.read_bytes()).decode()
    assert xml.count(f"<StoreName>{ONLINE}</StoreName>") == 1
    listed.write_bytes(gzip.compress(xml.replace(ONLINE, store).encode(), mtime=0))
    site = build(data, tmp_path / "site")
    assert check_site(site) == []
    for name in ("basket.html", "method.html"):
        assert f"store 413 \u201c{HE_SPAN.format(store)}\u201d" in (site / name).read_text(encoding="utf-8"), name


def test_markup_inside_the_baskets_hebrew_span_fails(site):
    add(site, "basket.html", HE_SPAN.format("<b>Mall</b>"))
    assert check_site(site) == ["basket.html: markup inside a chain's span"]


def test_a_span_with_markup_is_still_read(site):
    """A span refused for its markup is not cut out: what it holds is read like the page's own words."""
    add(site, "browse/05d1.html", CHAIN_SPAN.format("<b>we</b>"))
    assert check_site(site) == ["browse/05d1.html: markup inside a chain's span", "browse/05d1.html: the word 'we'"]


def test_no_phrase_a_page_must_carry_comes_from_a_chains_span(site):
    replace(site, STORE, "listed in the morning's files", "listed today", count=0)
    add(site, STORE, CHAIN_SPAN.format("as listed in the morning's files"))
    assert check_site(site) == [f"{STORE}: missing an always phrase: \"listed in the morning's files\""]


# ---- the model's span (q50, the product-names plan's Task 18 and its ruling T18-R1) ----

@pytest.mark.parametrize("written, problems", [
    ("Breaded scampi", []),                                  # "scam" inside a word: no never phrase
    ("Milk we like", ["the model's span: the word 'we'"]),
    ("Big <b>milk</b>", ["the model's span: markup: < or >"]),    # refused and left in: "Big milk" read as the page's
    ("Milk <b>we</b>", ["the model's span: markup: < or >", "the model's span: the word 'we'", "the word 'we'"]),
    ("Big scam&amp;aacute", ["the model's span: a never phrase: 'scam'"]),   # read as written: "Big scam&aacute"
])
def test_a_model_span_is_held_to_the_model_rules_then_cut(site, written, problems):
    """Docs/product-names.md, section 3: the model's span (`shopper.readings.MODEL_SPAN`) is read as written for the
    model's page rules (`shopper.readings.page_problems`: markup, a NEVER phrase as whole words, "we", "our" and "us"),
    a line a problem naming the file, then cut out, as a chain's span is, so its words count for no rule of the page's
    own: "scampi" passes, which the page's own rule, reading a phrase anywhere, would refuse. A name the model wrote as
    "Big scam&aacute" is written "Big scam&amp;aacute" and shows "Big scam&aacute": read as written, the span holds
    "scam" as a word (T18-R1; the plan's Deviations, Task 11). A span holding markup is refused and left in, as a
    chain's is, so what it holds is read as the page's own too: "we" twice."""
    assert html.escape("Big scam&aacute") == "Big scam&amp;aacute"
    add(site, MILK_PAGE, MODEL_SPAN.format(written))
    assert check_site(site) == [f"{MILK_PAGE}: {problem}" for problem in problems]


def test_no_phrase_a_page_must_carry_comes_from_the_model_s_span(site):
    replace(site, MILK_PAGE, "listed in the morning's files", "listed today", count=0)
    add(site, MILK_PAGE, MODEL_SPAN.format("as listed in the morning's files"))
    assert check_site(site) == [f"{MILK_PAGE}: missing an always phrase: \"listed in the morning's files\""]


# ---- the NEVER list ----

@pytest.mark.parametrize("name, markup, phrase", [
    ("method.html", "<p>Not a scam.</p>", "scam"),
    ("method.html", "<p>The best <b>deal</b> in town.</p>", "best deal"),          # split by a tag: read
    ("index.html", '<p title="rip-off">x</p>', "rip-off"),                           # in an attribute: as written
    ("index.html", "<p>Expected&nbsp;to fall.</p>", "expected to"),                  # an entity
    (MILK_PAGE, "<p>You\nsave.</p>", "you save"),                                    # a line break, any case
    ("index.html", '<ul id="never-words"><li>scam</li></ul>', "scam"),               # the list on another page
])
def test_a_never_phrase_outside_the_method_list_fails(site, name, markup, phrase):
    add(site, name, markup)
    assert check_site(site) == [f"{name}: a never phrase: {phrase!r}"]


@pytest.mark.parametrize("change, missing, extra", [
    (("<li>scam</li>", ""), ["scam"], []),
    (("<li>scam</li>", "<li>scam</li><li>bargain</li>"), [], ["bargain"]),
    (("<li>scam</li><li>rip-off</li>", "<li>rip-off</li><li>scam</li>"), [], []),      # out of order
])
def test_a_method_list_short_of_one_fails(site, change, missing, extra):
    replace(site, "method.html", *change)
    assert check_site(site) == [f"method.html: the never list is not NEVER, in order (missing {missing}, extra {extra})"]


def test_a_method_page_without_the_never_list_fails(site):
    replace(site, "method.html", '<ul id="never-words">', '<ul id="words">')
    problems = check_site(site)
    assert problems[0] == 'method.html: no never list (<ul id="never-words">)'
    assert set(problems[1:]) == {f"method.html: a never phrase: {phrase!r}" for phrase in NEVER}


# ---- every page's notices, words and date ----

@pytest.mark.parametrize("name", ["index.html", MILK_PAGE, "browse/05d1.html", "basket.html", "record.html"])
def test_a_page_without_the_credit_line_fails(site, name):
    replace(site, name, CREDIT_START, "Prices from the files")
    assert check_site(site) == [f"{name}: missing the credit line"]


def test_a_page_without_not_shopping_advice_fails(site):
    replace(site, "method.html", NOT_ADVICE, "")
    assert check_site(site) == ['method.html: missing "Not shopping advice."']


def test_a_page_without_noindex_fails(site):
    replace(site, "browse/05d1.html", '<meta name="robots" content="noindex">\n', "")
    assert check_site(site) == ["browse/05d1.html: missing noindex"]


@pytest.mark.parametrize("name", [MILK_PAGE, "index.html", "basket.html"])
def test_we_our_us_fail(site, name):
    add(site, name, "<p>We list our prices for US.</p><p>Users focus on ours.</p>")    # inside words: not words
    assert check_site(site) == [f"{name}: the word 'our'", f"{name}: the word 'us'", f"{name}: the word 'we'"]


def test_basket_html_is_read_for_never_phrases_and_the_words(site):
    """Task 18's deferral: basket.html's own test skips them; the site check reads basket.html as every page."""
    add(site, "basket.html", "<p>It saves you time.</p>")
    assert check_site(site) == ["basket.html: a never phrase: 'saves you'"]


@pytest.mark.parametrize("body_too", [False, True])
def test_a_page_with_yesterdays_date_line_fails(site, body_too):
    """The anti-goal "a page that looks current but is not": the header's date line is the newest site-day file's day,
    whatever the rest of the page says."""
    replace(site, MILK_PAGE, date_line(DAY), date_line(DAY - timedelta(days=1)))
    if body_too:
        add(site, MILK_PAGE, f"<p>{date_line(DAY)}</p>")
    assert check_site(site) == [f"{MILK_PAGE}: no date line of 2026-01-01 in its header"]


def test_the_newest_site_day_file_gives_the_day(site):
    older = site_day(site) | {"day": (DAY - timedelta(days=1)).isoformat(), "scored_days": []}
    write_site_day(site, older)
    assert check_site(site) == []
    newer = site_day(site) | {"day": (DAY + timedelta(days=1)).isoformat()}
    write_site_day(site, newer)
    problems = check_site(site)
    assert "index.html: no date line of 2026-01-02 in its header" in problems
    assert len(problems) == len(list(site.rglob("*.html")))       # every page, from yesterday's files


def test_a_folder_without_a_site_day_file_fails(site):
    site_day_path(site, DAY).unlink()
    assert check_site(site) == [
        "method.html: a link to 'site-days/2026-01-01.json' reaches no file in the build",
        f"record.html: a link to '{scores_site_key(T)}' reaches no file in the build",
        "site-days/: no site-day file, so no day to read the pages by"]


# ---- ALWAYS ----

@pytest.mark.parametrize("name, phrase", [(STORE, "listed in the morning's files"),
                                          (MILK_PAGE, "before promotions"),
                                          (page_path(EGGS), "as listed in the chain's price files")])
def test_a_page_without_an_always_phrase_fails(site, name, phrase):
    replace(site, name, phrase, "x", count=0)
    assert check_site(site) == [f"{name}: missing an always phrase: {phrase!r}"]


def test_an_always_phrase_in_an_attribute_does_not_count(site):
    replace(site, STORE, "listed in the morning's files", "listed today", count=0)
    add(site, STORE, '<p title="listed in the morning\'s files">x</p>')
    assert check_site(site) == [f"{STORE}: missing an always phrase: \"listed in the morning's files\""]


@pytest.mark.parametrize("key", ["shufersal-deal", "carrefour-market", "yochananof"])
def test_a_store_page_without_an_always_phrase_fails(site, key):
    """Store first (q33): every store type's front page lists deals, so it is held to the four ALWAYS phrases, as the
    product pages are, whether or not it has a row."""
    name = store_path(key)
    replace(site, name, "before promotions", "x", count=0)
    assert check_site(site) == [f"{name}: missing an always phrase: 'before promotions'"]


def test_index_html_needs_no_always_phrase(site):
    """Store first (q33): the root is the picker and shows no price, so it is not held to the ALWAYS phrases (it
    carries "listed price" in the credit line alone)."""
    index = flatten(strip_tags((site / "index.html").read_text(encoding="utf-8")))
    assert [phrase for phrase in ALWAYS if flatten(phrase) not in index] == [
        "as listed in the chain's price files", "before promotions", "listed in the morning's files"]
    assert check_site(site) == []


# ---- basket.html under the basket's index rules ----

def test_basket_html_without_a_baskets_always_phrase_fails(site):
    """N3: the basket's index rules name basket.html, not index.html."""
    phrase = "lowest listed total for this basket"
    replace(site, "basket.html", phrase, "lowest total", count=0)
    assert check_site(site) == [f"basket.html: missing an always phrase: {phrase!r}"]


def test_basket_html_saying_revised_on_an_unrevised_day_fails(site):
    add(site, "basket.html", "<p>Revised on 3 January 2026: a parser fix.</p>")
    assert check_site(site) == [f"basket.html: {REVISED!r} on a day not revised (days/2026-01-01.json)"]


# ---- scripts and other origins ----

@pytest.mark.parametrize("markup", ["<script>alert(1)</script>", '<SCRIPT defer src="search.js"></SCRIPT>',
                                    "<script\nsrc=search.js defer></script>"])
def test_a_second_script_fails(site, markup):
    add(site, "index.html", markup)
    assert check_site(site) == [f"index.html: a script other than {SEARCH_SCRIPT}"]


def test_a_script_at_the_wrong_depth_fails(site):
    """Store first (q33): the one script is allowed at the page's own depth only, `../search.js` from a folder."""
    replace(site, "index.html", SEARCH_SCRIPT, SCRIPT_TAG.format(up="../"))
    replace(site, MILK_PAGE, SCRIPT_TAG.format(up="../"), SEARCH_SCRIPT)
    replace(site, STORE, SCRIPT_TAG.format(up="../"), SCRIPT_TAG.format(up="../../"))
    assert check_site(site) == [
        f"index.html: a script other than {SEARCH_SCRIPT}",
        f"{MILK_PAGE}: a script other than {SCRIPT_TAG.format(up='../')}",
        f"{STORE}: a script other than {SCRIPT_TAG.format(up='../')}",
        "index.html: a link to '../search.js' leaves the build",
        f"{MILK_PAGE}: a link to 'search.js' reaches no file in the build",
        f"{STORE}: a link to '../../search.js' leaves the build"]


def test_the_one_script_passes_on_every_page(site):
    """Store first (q33): the site's one script on every page the build writes, at the page's own depth, and the
    site passes."""
    pages = sorted(site.rglob("*.html"))
    assert {path.relative_to(site).parts[0] for path in pages if len(path.relative_to(site).parts) > 1} == {
        "p", "browse", "store"}
    for path in pages:
        name = path.relative_to(site).as_posix()
        text = path.read_text(encoding="utf-8")
        assert text.count("<script") == 1 and SCRIPT_TAG.format(up="../" * name.count("/")) in text, name
    assert check_site(site) == []


@pytest.mark.parametrize("markup, url", [
    ('<link rel="stylesheet" href="https://fonts.example.com/a.css">', "https://fonts.example.com/a.css"),
    ("<link rel=stylesheet href=//fonts.example.com/a.css>", "//fonts.example.com/a.css"),
    ('<img src="https://example.com/a.png" alt="">', "https://example.com/a.png"),
    ("<img src='data:image/png;base64,AAAA' alt=''>", "data:image/png;base64,AAAA"),
])
def test_an_outside_stylesheet_fails(site, markup, url):
    add(site, "index.html", markup)
    assert check_site(site) == [f"index.html: loads from another origin: {url!r}"]


def test_a_link_to_another_site_is_allowed(site):
    add(site, MILK_PAGE, '<a href="https://example.com/">x</a> <a href="mailto:a@example.com">y</a>')
    assert check_site(site) == []


# ---- the one stylesheet and no inline style (the site's look, q36) ----

def sheet_tag(up: str) -> str:
    """The link to the site's one stylesheet from a page `up` from the root ("" or "../")."""
    return f'<link rel="stylesheet" href="{up}{STYLESHEET}">'


@pytest.mark.parametrize("name", ["index.html", MILK_PAGE])
@pytest.mark.parametrize("second, problem", [
    ("{tag}", "the stylesheet linked 2 times"),
    ('<link rel="stylesheet" href="{up}' + STYLESHEET + '" media="print">', "a link other than {tag}"),
])
def test_a_second_stylesheet_fails(site, name, second, problem):
    up = "../" * name.count("/")
    tag = sheet_tag(up)
    add(site, name, second.format(tag=tag, up=up))
    assert check_site(site) == [f"{name}: {problem.format(tag=tag)}"]


@pytest.mark.parametrize("name, up, wrong, link", [
    (MILK_PAGE, "../", "", f"a link to '{STYLESHEET}' reaches no file in the build"),
    ("index.html", "", "../", f"a link to '../{STYLESHEET}' leaves the build"),
])
def test_a_stylesheet_at_the_wrong_depth_fails(site, name, up, wrong, link):
    """The stylesheet only at the page's own depth; the link rule names where the wrong one leads."""
    replace(site, name, sheet_tag(up), sheet_tag(wrong))
    assert check_site(site) == [f"{name}: a link other than {sheet_tag(up)}", f"{name}: {link}"]


@pytest.mark.parametrize("name", ["index.html", MILK_PAGE, STORE, "browse/05d1.html", "basket.html", "method.html"])
def test_a_page_without_the_stylesheet_fails(site, name):
    tag = sheet_tag("../" * name.count("/"))
    replace(site, name, tag + "\n", "")
    assert check_site(site) == [f"{name}: missing {tag}"]


@pytest.mark.parametrize("markup", ['<link rel="icon" href="search.js">', "<LINK rel=preload href=search.js>",
                                    "<link>"])
def test_another_link_fails(site, markup):
    add(site, "index.html", markup)
    assert check_site(site) == [f"index.html: a link other than {sheet_tag('')}"]


@pytest.mark.parametrize("markup", ["<style>p{color:red}</style>", "<STYLE media=print>p{}</STYLE>"])
def test_a_style_block_fails(site, markup):
    add(site, MILK_PAGE, markup)
    assert check_site(site) == [f"{MILK_PAGE}: a <style> block"]


@pytest.mark.parametrize("markup, tag", [('<p style="color:red">x</p>', "p"), ("<svg STYLE='x'></svg>", "svg"),
                                         ("<span data-x=1 style=color:red>x</span>", "span")])
def test_a_style_attribute_fails(site, markup, tag):
    add(site, "index.html", markup)
    assert check_site(site) == [f"index.html: a style attribute on <{tag}>"]


# ---- assets/: the stylesheet, the fonts it names and their licences, each named by its hash (q36) ----

def sheet_with(site: Path, before: str = "", after: str = "") -> str:
    """The built stylesheet with `before` and `after` written around it; the hash rule's line it then brings."""
    path = site / STYLESHEET
    data = before.encode() + path.read_bytes() + after.encode()
    path.write_bytes(data)
    return renamed(STYLESHEET, f"{FOLDER}/look.css", data)


def renamed(key: str, plain: str, data: bytes) -> str:
    """The hash rule's line for the asset `key`, plainly `plain`, whose bytes are now `data`."""
    return f"{key}: not named by its bytes' hash, which names it {hashed(plain, data)}"


def test_the_build_writes_the_stylesheet_the_fonts_their_licences_the_card_and_the_scanner(built):
    assert sorted(path.relative_to(built).as_posix() for path in (built / FOLDER).iterdir()) == sorted(
        [STYLESHEET, *FONT_FILES.values(), *LICENCE_FILES, CARD_IMAGE, *SCANNER_FILES])


def test_a_stray_file_in_assets_fails(site):
    (site / FOLDER / "notes.txt").write_text("x", encoding="utf-8")
    assert check_site(site) == [f"{FOLDER}/notes.txt: {STRAY}"]


@pytest.mark.parametrize("key", [*FONT_FILES.values(), *LICENCE_FILES])
def test_a_missing_font_or_licence_fails(site, key):
    """A licence missing is the folder rule's; a font missing, the stylesheet's own rule's (a url to a file not in
    assets/), named once though the stylesheet names it twice (Heebo)."""
    (site / key).unlink()
    name = key.removeprefix(f"{FOLDER}/")
    assert check_site(site) == [f"{STYLESHEET}: a url to a file not in assets/: {name!r}" if name.endswith(".woff2")
                                else f"{key}: missing"]


def test_a_missing_stylesheet_fails(site):
    """Every page's link to it reaches nothing, the folder rule names it missing, and with no stylesheet to name them
    the fonts are strays."""
    (site / STYLESHEET).unlink()
    pages = [path.relative_to(site).as_posix() for path in sorted(site.rglob("*.html"))]
    links = [f"{name}: a link to '{'../' * name.count('/')}{STYLESHEET}' reaches no file in the build" for name in pages]
    assert check_site(site) == [*links, f"{STYLESHEET}: missing",
                                *(f"{key}: {STRAY}" for key in sorted(FONT_FILES.values()))]


def test_a_second_stylesheet_in_assets_fails(site):
    data = (site / STYLESHEET).read_bytes() + b"\n"
    key = hashed(f"{FOLDER}/look.css", data)
    (site / key).write_bytes(data)
    assert check_site(site) == [f"{key}: {STRAY}"]


@pytest.mark.parametrize("css", ['@import "a.css";\n', "@IMPORT 'a.css';\n"])
def test_an_import_in_the_stylesheet_fails(site, css):
    line = sheet_with(site, before=css)
    assert check_site(site) == [f"{STYLESHEET}: an @import", line]


@pytest.mark.parametrize("call, url", [
    ("url", "https://example.org/a.woff2"), ("url", "//example.org/a.woff2"), ("url", "/a.woff2"),
    ("url", "../p/a.woff2"), ("url", '"a.woff2"'), ("URL", "https://example.org/a.woff2")])
def test_a_font_url_from_elsewhere_fails(site, call, url):
    line = sheet_with(site, after=f"@font-face{{font-family:X;src:{call}({url})}}")
    assert check_site(site) == [f"{STYLESHEET}: a url that is not a bare file name: {url!r}", line]


def test_a_url_to_a_file_not_in_assets_fails(site):
    """The font's plain name, as the repository's stylesheet writes it, is not in assets/: the build names it by its
    hash."""
    line = sheet_with(site, after="@font-face{font-family:X;src:url(archivo-text.woff2)}")
    assert check_site(site) == [f"{STYLESHEET}: a url to a file not in assets/: 'archivo-text.woff2'", line]


def test_a_url_to_a_file_that_is_not_a_font_fails(site):
    line = sheet_with(site, after=".x{background:url(OFL-heebo.txt)}")
    assert check_site(site) == [f"{STYLESHEET}: a url to a file that is not a font: 'OFL-heebo.txt'", line]


@pytest.mark.parametrize("font", FONTS)
def test_an_asset_whose_name_is_not_its_hash_fails(site, font):
    key = FONT_FILES[font]
    data = (site / key).read_bytes() + b"\0"
    (site / key).write_bytes(data)
    assert check_site(site) == [renamed(key, f"{FOLDER}/{font}", data)]


def test_a_font_under_its_plain_name_fails(site):
    """A build that named a font plainly, in assets/ and in the stylesheet alike: the line gives the name its bytes
    give it."""
    key, plain = FONT_FILES["archivo-text.woff2"], f"{FOLDER}/archivo-text.woff2"
    (site / key).rename(site / plain)
    replace(site, STYLESHEET, f"url({key.removeprefix(f'{FOLDER}/')})", "url(archivo-text.woff2)")
    font, sheet = (site / plain).read_bytes(), (site / STYLESHEET).read_bytes()
    assert hashed(plain, font) == key
    assert check_site(site) == [renamed(STYLESHEET, f"{FOLDER}/look.css", sheet), renamed(plain, plain, font)]


def test_a_stylesheet_that_is_not_utf8_is_still_read_not_a_crash(site):
    """Bytes the build never writes, so the hash rule names them, and the rest is read as ever."""
    path = site / STYLESHEET
    data = path.read_bytes() + b"\xff@import 'a.css';"
    path.write_bytes(data)
    assert check_site(site) == [f"{STYLESHEET}: an @import", renamed(STYLESHEET, f"{FOLDER}/look.css", data)]


# ---- the barcode scanner's files in assets/ (q35: docs/barcode-scanner.md, "What the site check adds") ----

def scanner_with(site: Path, old: str, new: str) -> str:
    """The built scan.js with its one copy of `old` written as `new`; the hash rule's line it then brings."""
    path = site / SCANNER
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    data = text.replace(old, new).encode("utf-8")
    path.write_bytes(data)
    return renamed(SCANNER, f"{FOLDER}/scan.js", data)


def bare(key: str) -> str:
    return key.removeprefix(f"{FOLDER}/")


def naming(files: dict[str, str]) -> str:
    """The line for a built scan.js naming `files` between its marks, not the scanner's three."""
    expected = {role: bare(key) for role, key in LOADED.items()}
    return f"{SCANNER}: names {files!r}, not the scanner's three files {expected!r}"


@pytest.mark.parametrize("key", SCANNER_FILES)
def test_assets_holds_the_scanners_files(site, key):
    """Each of the six missing is named; one of the three scan.js loads is also a file the built scan.js names and
    assets/ lacks."""
    (site / key).unlink()
    lacks = [f"{SCANNER}: names a file not in {FOLDER}/: {bare(key)!r}"] if key in LOADED.values() else []
    assert check_site(site) == [f"{key}: missing", *lacks]


def test_an_old_scanner_in_assets_is_stray(site):
    (site / FOLDER / "scan.0000000000.js").write_text("x", encoding="utf-8")
    assert check_site(site) == [f"{FOLDER}/scan.0000000000.js: {STRAY}"]


@pytest.mark.parametrize("key, plain", [(LIBRARY_FILE, "barcode-detector.js"), (WASM_FILE, "zxing_reader.wasm"),
                                        (VIEW_SHEET, "scan.css"), (SCANNER, "scan.js")])
def test_a_scanner_file_named_by_another_hash_is_refused(site, key, plain):
    """The library, its .wasm, the view's stylesheet and scan.js each carry their own bytes' hash: the upload skips a
    name the bucket holds, so a name that did not match its bytes would never be corrected."""
    data = (site / key).read_bytes() + b"\n"
    (site / key).write_bytes(data)
    assert check_site(site) == [renamed(key, f"{FOLDER}/{plain}", data)]


def test_the_built_scanner_names_its_three_files(site):
    """A file assets/ lacks, in place of the library's, is another file and one assets/ lacks; a fourth that assets/
    holds (the stylesheet) is another file alone."""
    library, other = bare(LIBRARY_FILE), "barcode-detector.0000000000.js"
    line = scanner_with(site, f'"library": "{library}"', f'"library": "{other}"')
    files = {role: bare(key) for role, key in LOADED.items()} | {"library": other}
    assert check_site(site) == [line, naming(files), f"{SCANNER}: names a file not in {FOLDER}/: {other!r}"]


def test_the_built_scanner_naming_a_fourth_file_is_refused(site):
    style = bare(VIEW_SHEET)
    line = scanner_with(site, f'"style": "{style}"}}', f'"style": "{style}", "sheet": "{bare(STYLESHEET)}"}}')
    files = {role: bare(key) for role, key in LOADED.items()} | {"sheet": bare(STYLESHEET)}
    assert check_site(site) == [line, naming(files)]


@pytest.mark.parametrize("old, new, problem", [
    ("/*FILES*/;", ";", "not two /*FILES*/ marks but 1"),
    ('/*FILES*/{"library"', '/*FILES*/["library"', "not a JSON object of strings between its /*FILES*/ marks"),
])
def test_a_built_scanner_whose_files_cannot_be_read_is_named_not_a_crash(site, old, new, problem):
    line = scanner_with(site, old, new)
    assert check_site(site) == [line, f"{SCANNER}: {problem}"]


@pytest.mark.parametrize("key, plain", [("search.js", None), (SCANNER, "scan.js"), (VIEW_SHEET, "scan.css")])
@pytest.mark.parametrize("address", ["https://example.invalid/", "HTTP://example.invalid/"])
def test_no_outside_address_in_the_sites_scripts(site, key, plain, address):
    """search.js, scan.js and the view's stylesheet hold no http: or https:, in any case, comments included: the
    library keeps its one, which scan.js overrides, and these three may hold none."""
    path = site / key
    data = path.read_bytes() + address.encode("utf-8")
    path.write_bytes(data)
    hash_line = [] if plain is None else [renamed(key, f"{FOLDER}/{plain}", data)]
    assert check_site(site) == [*hash_line, f"{key}: {OUTSIDE_ADDRESS}"]


def test_a_script_that_is_not_utf8_is_still_read_not_a_crash(site):
    path = site / "search.js"
    path.write_bytes(path.read_bytes() + b"\xffhttps://example.invalid/")
    assert check_site(site) == [f"search.js: {OUTSIDE_ADDRESS}"]


@pytest.mark.parametrize("css, problem", [("url(x)", "a url("), (".x{background:URL(x)}", "a url("),
                                          ("@import 'x.css';", "an @import"), ("@IMPORT 'x.css';", "an @import")])
def test_the_views_stylesheet_loads_nothing(site, css, problem):
    path = site / VIEW_SHEET
    data = path.read_bytes() + css.encode("utf-8")
    path.write_bytes(data)
    assert check_site(site) == [renamed(VIEW_SHEET, f"{FOLDER}/scan.css", data), f"{VIEW_SHEET}: {problem}"]


# ---- the barcode scanner's button on the pages (q35: docs/barcode-scanner.md, "What the site check adds") ----

HOLDERS = ["index.html", STORE, MILK_PAGE]          # the root, a store type's front page and a product page
UNHELD = ["method.html", "record.html", "basket.html", "browse/05d1.html"]


def depth(name: str) -> str:
    """The path from the page's folder to the site's root: "" for a root page, "../" for one in a folder."""
    return "../" * name.count("/")


def shown(tag: str) -> str:
    """The button's tag without `hidden`: a browser without the script would show it."""
    assert tag.count(" hidden>") == 1, tag
    return tag.replace(" hidden>", ">")


def test_the_build_writes_one_hidden_button_on_each_page_that_holds_one(site):
    """The root, every store type's front page and every product page hold the button's tag as the build writes it
    (`shopper.shell.SCAN_TAG`: hidden, naming the scanner at the page's depth), once; no other page holds a
    `data-scan`; and the site passes."""
    names = set()
    for path in sorted(site.rglob("*.html")):
        name = path.relative_to(site).as_posix()
        names.add(name)
        text = path.read_text(encoding="utf-8")
        held = int(name == "index.html" or name.startswith(("store/", "p/")))
        assert text.count("data-scan") == text.count(SCAN_TAG.format(up=depth(name))) == held, name
    assert {*HOLDERS, *UNHELD} <= names
    assert check_site(site) == []


@pytest.mark.parametrize("name", HOLDERS)
@pytest.mark.parametrize("count", [0, 2])
def test_a_page_that_holds_the_button_holds_one(site, name, count):
    """The button taken out, or a second put in, is the count's line alone."""
    button = scan_button(depth(name))
    if count:
        add(site, name, button)
    else:
        replace(site, name, button, "")
    assert check_site(site) == [f"{name}: {count} scan buttons, not one"]


@pytest.mark.parametrize("name, wrong", [
    ("index.html", shown(SCAN_TAG.format(up=""))),
    (STORE, shown(SCAN_TAG.format(up="../"))),
    (MILK_PAGE, shown(SCAN_TAG.format(up="../"))),
    ("index.html", SCAN_TAG.format(up="../")),
    (STORE, SCAN_TAG.format(up="")),
    (MILK_PAGE, SCAN_TAG.format(up="")),
], ids=["root-shown", "store-shown", "product-shown", "root-a-folder-down", "store-from-the-root",
        "product-from-the-root"])
def test_the_button_is_hidden_at_the_pages_depth(site, name, wrong):
    """The button shown (no `hidden`: a browser without the script would show a dead button) or naming the scanner
    from another depth (its script would not load) is another button than the build's. `data-scan` is no link, so
    the link rule names nothing."""
    tag = SCAN_TAG.format(up=depth(name))
    replace(site, name, tag, wrong)
    assert check_site(site) == [f"{name}: a scan button other than {tag}"]


def test_the_buttons_tag_is_written_once(site):
    """The page as written holds the button's tag exactly once: the tag a second time, as the page's text (escaped, so
    no tag), is another button than the build's."""
    tag = SCAN_TAG.format(up="")
    add(site, "index.html", f"<p>{html.escape(tag)}</p>")
    assert check_site(site) == [f"index.html: a scan button other than {tag}"]


@pytest.mark.parametrize("name, markup", [
    *((name, scan_button(depth(name))) for name in UNHELD),
    ("method.html", scan_button("") * 2),               # two: one line
    ("browse/05d1.html", '<p data-scan="">x</p>'),      # any tag carrying data-scan
], ids=[*UNHELD, "method.html-two", "browse-any-tag"])
def test_no_other_page_holds_a_button(site, name, markup):
    add(site, name, markup)
    assert check_site(site) == [f"{name}: a scan button, on a page that holds none"]


# ---- the front page's link preview card (q45: docs/link-preview.md, "What the site check adds") ----

CARD_TAGS = ["og:type", "og:title", "og:description", "og:url", "og:image", "og:image:alt", "og:image:width",
             "og:image:height"]
CARD_WORDS = ["og:title", "og:description", "og:image:alt"]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
OUTSIDE = "not the site's address followed by a file the build holds in assets/"


def card_line(site: Path, name: str) -> str:
    """The front page's line of the card's tag `name`."""
    [line] = [line for line in (site / "index.html").read_text(encoding="utf-8").splitlines()
              if line.startswith(f'<meta property="{name}" ')]
    return line


def with_content(site: Path, name: str, content: str) -> None:
    """The card's tag `name` given `content`, escaped as the shell escapes it."""
    replace(site, "index.html", card_line(site, name), f'<meta property="{name}" content="{html.escape(content)}">')


def card_with(site: Path, data: bytes) -> str:
    """The card's picture's bytes replaced by `data` under its name; the hash rule's line it then brings."""
    (site / CARD_IMAGE).write_bytes(data)
    return renamed(CARD_IMAGE, f"{FOLDER}/card.png", data)


def png(width: int, height: int) -> bytes:
    """A PNG's signature and IHDR chunk (8-bit colour, with its CRC) for `width` x `height`, and nothing after."""
    ihdr = b"IHDR" + struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return PNG_SIGNATURE + struct.pack(">I", 13) + ihdr + struct.pack(">I", zlib.crc32(ihdr))


def test_the_built_front_page_carries_the_card_and_its_picture(built):
    lines = (built / "index.html").read_text(encoding="utf-8").splitlines()
    assert [line.split('"')[1] for line in lines if line.startswith("<meta property=")] == CARD_TAGS
    assert card_line(built, "og:image") == f'<meta property="og:image" content="{ADDRESS}{CARD_IMAGE}">'
    assert (built / CARD_IMAGE).read_bytes()[:8] == PNG_SIGNATURE


@pytest.mark.parametrize("name", CARD_TAGS)
def test_a_card_tag_missing_fails(site, name):
    replace(site, "index.html", card_line(site, name) + "\n", "")
    assert check_site(site) == [f"index.html: the card's {name} given 0 times, not once"]


@pytest.mark.parametrize("name", CARD_TAGS)
def test_a_card_tag_given_twice_fails(site, name):
    line = card_line(site, name)
    replace(site, "index.html", line, f"{line}\n{line}")
    assert check_site(site) == [f"index.html: the card's {name} given 2 times, not once"]


def test_a_card_tag_by_name_not_property_is_none(site):
    """Open Graph names a tag by `property`: a `name` is not read as one."""
    replace(site, "index.html", '<meta property="og:title"', '<meta name="og:title"')
    assert check_site(site) == ["index.html: the card's og:title given 0 times, not once"]


@pytest.mark.parametrize("url", ["https://example.org/", ADDRESS.removesuffix("/"), ADDRESS.replace("https:", "http:"),
                                 "/", ""])
def test_the_cards_url_not_the_sites_address_fails(site, url):
    with_content(site, "og:url", url)
    assert check_site(site) == [f"index.html: the card's og:url is {url!r}, not the site's address {ADDRESS}"]


@pytest.mark.parametrize("image", [
    CARD_IMAGE,                                     # from the page: an app needs a full address (link-preview.md)
    f"/{CARD_IMAGE}",                               # from the site's root
    f"https://example.org/{CARD_IMAGE}",            # another site's
    f"{ADDRESS}index.html",                         # a file the build holds, outside assets/
    f"{ADDRESS}{FOLDER}/card.0123456789.png",       # a file the build lacks
    f"{ADDRESS}{CARD_IMAGE}?v=2",
])
def test_the_cards_picture_not_a_file_of_assets_at_the_sites_address_fails(site, image):
    with_content(site, "og:image", image)
    assert check_site(site) == [f"index.html: the card's og:image is {image!r}, {OUTSIDE}"]


def test_a_missing_card_picture_fails(site):
    """The front page's own rule names it: the card is the build's, as the fonts are the stylesheet's."""
    (site / CARD_IMAGE).unlink()
    assert check_site(site) == [f"index.html: the card's og:image is {ADDRESS + CARD_IMAGE!r}, {OUTSIDE}"]


def test_the_card_naming_another_file_of_assets_fails_as_no_png(site):
    with_content(site, "og:image", f"{ADDRESS}{STYLESHEET}")
    assert check_site(site) == [f"{STYLESHEET}: the card's picture is not a PNG"]


@pytest.mark.parametrize("data", [
    b"", b"GIF89a" + bytes(40), png(1200, 630)[:23],             # no PNG, or too short for its size
    PNG_SIGNATURE + struct.pack(">I", 13) + b"IDAT" + bytes(17),   # no IHDR after the signature
    b"\x89PNG\r\n\x1a\r" + png(1200, 630)[8:],                    # a signature one byte off
])
def test_a_card_picture_that_is_no_png_fails(site, data):
    line = card_with(site, data)
    assert check_site(site) == [f"{CARD_IMAGE}: the card's picture is not a PNG", line]


@pytest.mark.parametrize("width, height", [(1200, 627), (630, 1200), (2400, 1260), (1199, 630), (1200, 631)])
def test_a_card_picture_of_another_size_fails(site, width, height):
    line = card_with(site, png(width, height))
    assert check_site(site) == [f"{CARD_IMAGE}: the card's picture is {width} × {height}, not 1200 × 630", line]


def test_a_card_picture_whose_name_is_not_its_hash_fails(site):
    """A 1200 x 630 PNG by its header passes the picture's own rules; its bytes changed under the old name are the
    hash rule's: an upload skips a name the bucket holds."""
    line = card_with(site, png(1200, 630))
    assert check_site(site) == [line]


@pytest.mark.parametrize("size, over", [(5_000_000, False), (5_000_001, True)])
def test_a_card_picture_over_5_mb_fails(site, size, over):
    data = (site / CARD_IMAGE).read_bytes()
    line = card_with(site, data + bytes(size - len(data)))          # after the picture's end: its header unchanged
    problems = [f"{CARD_IMAGE}: 5,000,001 bytes, over the 5,000,000 bytes the card's picture may hold"] if over else []
    assert check_site(site) == [*problems, line]


def test_an_old_card_picture_in_assets_fails(site):
    """A picture an earlier build left there is refused by name, as an old stylesheet is."""
    data = (site / CARD_IMAGE).read_bytes() + b"\0"
    key = f"{FOLDER}/{hashed('card.png', data)}"
    (site / key).write_bytes(data)
    assert check_site(site) == [f"{key}: {STRAY}"]


@pytest.mark.parametrize("name", CARD_WORDS)
def test_we_our_us_in_the_cards_words_fail(site, name):
    """The text read holds no attribute, so the card's words are read on their own; inside a word, not a word."""
    with_content(site, name, "We list our prices for US. Users focus on ours.")
    assert check_site(site) == [f"index.html: the word {word!r} in the card's {name}" for word in ("our", "us", "we")]


@pytest.mark.parametrize("name", CARD_WORDS)
def test_a_never_phrase_in_the_cards_words_fails_once(site, name):
    """The page's own rule reads the page as written, attributes and all, so the card's words too."""
    with_content(site, name, "Not a scam.")
    assert check_site(site) == ["index.html: a never phrase: 'scam'"]


def test_a_front_page_that_is_not_utf8_is_named_once_not_a_crash(site):
    """The page's own rule names it; its card is not read, and its ids neither, so the links to its picker reach
    none."""
    path = site / "index.html"
    path.write_bytes(path.read_bytes().replace(b"<main>", b"<main>\xff", 1))
    problems = check_site(site)
    assert problems[0] == "index.html: not UTF-8" and len(problems) > 1
    assert all(line.endswith("index.html holds no id 'pick'") for line in problems[1:])


# ---- product pages: sizes, F10 and P10 by column ----

@pytest.mark.parametrize("size, problems", [
    (60_000, []), (61_000, [f"{MILK_PAGE}: 61,000 bytes, over the 60,000 bytes a product page may hold"])])
def test_a_61_kb_product_page_fails(site, size, problems):
    """Task 16's carry: the refusal names the page, its size and the cap."""
    add(site, MILK_PAGE, " " * (size - (site / MILK_PAGE).stat().st_size - 1))
    assert (site / MILK_PAGE).stat().st_size == size
    assert check_site(site) == problems


@pytest.mark.parametrize("word", ODDS_WORDS)
def test_an_odds_word_in_a_closed_columns_section_fails(site, word):
    in_section(site, MILK_PAGE, OSHER, "<h2>Osher Ad</h2>", f"<h2>Osher Ad</h2><p>Say {word} 3.</p>")
    assert check_site(site) == [f"{MILK_PAGE}: the odds word {word!r} in the section of {OSHER}, its gate closed"]


def test_an_odds_word_inside_a_word_or_a_number_passes(site):
    """N4: the phrase "1 in" is matched whole, so "21 in" or "1 inch" holds none; a word is matched from its start, so a
    word that only ends in one ("perchance") holds none."""
    in_section(site, MILK_PAGE, OSHER, "<h2>Osher Ad</h2>",
               "<h2>Osher Ad</h2><p>On 21 in a row; 1 inch; perchance.</p>")
    assert check_site(site) == []


@pytest.mark.parametrize("said, word", [("forecasts", "forecast"), ("chances", "chance"), ("forecasting", "forecast"),
                                        ("Odds-on", "odds")])
def test_an_odds_words_other_forms_in_a_closed_columns_section_fail(site, said, word):
    """The design's odds words with their other forms: a word is matched from its start (the task review's point 2)."""
    in_section(site, MILK_PAGE, OSHER, "<h2>Osher Ad</h2>", f"<h2>Osher Ad</h2><p>The {said} here.</p>")
    assert check_site(site) == [f"{MILK_PAGE}: the odds word {word!r} in the section of {OSHER}, its gate closed"]


def test_f10_missing_fails(site):
    in_section(site, MILK_PAGE, CITY, f"<p>{no_odds_yet(CITY)}</p>", "")
    assert check_site(site) == [f"{MILK_PAGE}: no F10 sentence in the section of {CITY}, its gate closed"]


def test_f10_naming_another_column_fails(site):
    in_section(site, MILK_PAGE, CITY, no_odds_yet(CITY), no_odds_yet(MARKET))
    assert check_site(site) == [f"{MILK_PAGE}: no F10 sentence in the section of {CITY}, its gate closed",
                                f"{MILK_PAGE}: the odds word 'odds' in the section of {CITY}, its gate closed",
                                f"{MILK_PAGE}: the odds word 'forecast' in the section of {CITY}, its gate closed"]


def test_an_odds_word_outside_a_closed_columns_section_is_not_this_rule(site):
    add(site, MILK_PAGE, "<p>The forecast is on the record page.</p>")
    assert check_site(site) == []


@pytest.mark.parametrize("column", [CITY, MARKET])
def test_an_unread_chain_without_p10s_sentence_fails(site, column):
    """Question M (g): P10's sentence on every section of the chain's columns, both Carrefour's."""
    in_section(site, MILK_PAGE, column, f'<p class="warn">{unreadable("carrefour")}</p>', "")
    assert check_site(site) == [f"{MILK_PAGE}: no P10 sentence in the section of {column}: carrefour's promotions "
                                "were not read"]


@pytest.mark.parametrize("chain", ['', ' data-chain="osherad"'])
def test_p10_is_read_from_the_column_not_the_sections_chain_attribute(site, chain):
    """The final review's finding 11: a section of an unread chain's column without P10's sentence fails though its
    `data-chain` is missing or names another chain: the rule takes the chain from the column, so a markup slip cannot
    skip it."""
    in_section(site, MILK_PAGE, CITY, f'<p class="warn">{unreadable("carrefour")}</p>', "")
    replace(site, MILK_PAGE, f'<section data-column="{CITY}" id="c-{CITY}" data-chain="carrefour">',
            f'<section data-column="{CITY}" id="c-{CITY}"{chain}>')
    assert check_site(site) == [f"{MILK_PAGE}: no P10 sentence in the section of {CITY}: carrefour's promotions "
                                "were not read"]


def test_a_read_chain_needs_no_p10_sentence(site):
    found = site_day(site)
    found["chains"]["carrefour"]["promotions_error"] = None
    write_site_day(site, found)
    for column in (CITY, MARKET):
        in_section(site, MILK_PAGE, column, f'<p class="warn">{unreadable("carrefour")}</p>', "")
    assert check_site(site) == []


def test_a_section_of_a_column_the_site_day_file_does_not_name_fails(site):
    replace(site, MILK_PAGE, f'<section data-column="{OSHER}"', '<section data-column="osherad-online"')
    assert check_site(site) == [f"{MILK_PAGE}: a section of 'osherad-online', which the site-day file does not name"]


# ---- links ----

@pytest.mark.parametrize("name, markup, problem", [
    ("index.html", '<a href="nowhere.html">x</a>', "a link to 'nowhere.html' reaches no file in the build"),
    (MILK_PAGE, '<a href="../p/2000000000999.html">x</a>',
     "a link to '../p/2000000000999.html' reaches no file in the build"),
    (MILK_PAGE, '<a href="p/2000000000015.html">x</a>',              # relative to the page's folder
     "a link to 'p/2000000000015.html' reaches no file in the build"),
    ("browse/05d1.html", '<img src="logo.png" alt="">', "a link to 'logo.png' reaches no file in the build"),
    ("index.html", '<a href="browse/">x</a>', "a link to 'browse/' reaches no file in the build"),
    ("basket.html", '<a href="method.html#nowhere">x</a>', "a link to 'method.html#nowhere': method.html holds no id "
                                                           "'nowhere'"),
    (MILK_PAGE, '<a href="#nowhere">x</a>', f"a link to '#nowhere': {MILK_PAGE} holds no id 'nowhere'"),
    ("index.html", '<a href="../index.html">x</a>', "a link to '../index.html' leaves the build"),
    ("index.html", '<a href="/index.html">x</a>', "a link to '/index.html' from the root, not relative to the page"),
])
def test_a_link_to_a_missing_file_fails(site, name, markup, problem):
    add(site, name, markup)
    assert check_site(site) == [f"{name}: {problem}"]


@pytest.mark.parametrize("markup, url", [('<a href="https://[x]/">x</a>', "https://[x]/"),
                                         ('<img src="//[::1" alt="">', "//[::1")])
def test_a_link_that_is_not_a_url_is_named_not_a_crash(site, markup, url):
    """The task review's finding 2: `urlsplit` refuses a host in brackets that is no IPv6 address."""
    add(site, MILK_PAGE, markup)
    assert check_site(site) == [f"{MILK_PAGE}: a link that is not a URL: {url!r}"]


def test_a_page_that_is_not_utf8_is_named_not_a_crash(site):
    path = site / MILK_PAGE
    path.write_bytes(path.read_bytes().replace(b"<main>", b"<main>\xff", 1))
    assert check_site(site) == [f"{MILK_PAGE}: not UTF-8"]


def test_a_link_with_a_fragment_resolves_to_the_id(site):
    """Task 18's carry: basket.html's method link holds a fragment; the file must exist and hold that id. So does each
    link of the method page's row to its own sections (the site look's Task 10), held to the ids on its own page."""
    assert 'href="method.html#headline-basket"' in (site / "basket.html").read_text(encoding="utf-8")
    add(site, MILK_PAGE, f'<a href="#c-{OSHER}">x</a> <a href="../method.html?x=1#headline-basket">y</a>')
    assert check_site(site) == []
    replace(site, "method.html", '<section id="headline-basket">', '<section id="basket-method">')
    assert check_site(site) == ["basket.html: a link to 'method.html#headline-basket': method.html holds no id "
                                "'headline-basket'",
                                "method.html: a link to '#headline-basket': method.html holds no id 'headline-basket'",
                                f"{MILK_PAGE}: a link to '../method.html?x=1#headline-basket': method.html holds no id "
                                "'headline-basket'"]


def test_a_record_link_to_a_frozen_day_resolves_by_the_ledger(site):
    """B5: the record page links every frozen day's forecasts file, which went up on its own day; the build holds the
    ledger naming it, not the file."""
    record = (site / "record.html").read_text(encoding="utf-8")
    for day in (EARLIER, DAY):
        assert f'href="{site_key(day)}"' in record and not (site / site_key(day)).exists()
    assert check_site(site) == []


def test_a_record_link_to_a_day_the_ledger_lacks_fails(site):
    path = site / LEDGER
    path.write_text("".join(line for line in path.read_text().splitlines(keepends=True)
                            if not line.startswith(EARLIER.isoformat())))
    assert check_site(site) == [f"record.html: a link to '{site_key(EARLIER)}' reaches no file in the build"]


def test_a_record_link_with_no_ledger_fails(site):
    (site / LEDGER).unlink()
    assert check_site(site) == [f"record.html: a link to '{LEDGER}' reaches no file in the build",
                                f"record.html: a link to '{site_key(DAY)}' reaches no file in the build",
                                f"record.html: a link to '{site_key(EARLIER)}' reaches no file in the build"]


def test_a_record_link_to_a_day_scored_long_ago_resolves_by_the_newest_site_day(site):
    """B2: the newest site-day file lists every day scored to date, and the build folder (Lambda's) holds only it."""
    assert [path.name for path in (site / "site-days").iterdir()] == ["2026-01-01.json"]
    long_ago = DAY - timedelta(days=60)
    found = site_day(site)
    found["scored_days"] = [long_ago.isoformat(), T.isoformat()]
    write_site_day(site, found)
    replace(site, "record.html", f'<li><a href="{scores_site_key(T)}">',
            f'<li><a href="{scores_site_key(long_ago)}">x</a></li><li><a href="{scores_site_key(T)}">')
    assert not (site / scores_site_key(long_ago)).exists() and check_site(site) == []
    found["scored_days"] = [T.isoformat()]
    write_site_day(site, found)
    assert check_site(site) == [f"record.html: a link to '{scores_site_key(long_ago)}' reaches no file in the build"]


def test_a_scores_link_to_a_day_not_scored_fails(site):
    found = site_day(site)
    found["scored_days"] = []
    write_site_day(site, found)
    assert check_site(site) == [f"record.html: a link to '{scores_site_key(T)}' reaches no file in the build"]


# ---- search pieces ----

@pytest.mark.parametrize("piece", ["search/05d1.json", "search/05de-05d0.json"])
@pytest.mark.parametrize("size, over", [(150_000, False), (151_000, True)])
def test_a_151_kb_piece_fails(site, piece, size, over):
    (site / piece).write_bytes(b"[" + b" " * (size - 2) + b"]")
    assert check_site(site) == ([f"{piece}: {size:,} bytes, over the 150,000 bytes a search piece may hold"]
                                if over else [])


# ---- the word index (q50, the product-names plan's Task 3, call 9) ----

def named(site: Path) -> list[str]:
    """The files the site's word manifest names, in its order: a leaf's file, or each of a big node's parts."""
    nodes = json.loads((site / WORD_MANIFEST).read_bytes())["nodes"]
    return [key for prefix, (_, parts, _) in nodes.items()
            for key in ([node_key(prefix)] if parts == 0 else [node_key(prefix, n) for n in range(parts)])]


@pytest.mark.parametrize("named_by_it", [True, False])
@pytest.mark.parametrize("size, over", [(150_000, False), (150_001, True)])
def test_a_word_file_over_the_limit_is_refused(site, named_by_it, size, over):
    """Every node file under search/w/, named by the manifest or not, holds at most 150,000 bytes (PIECE_MAX)."""
    key = named(site)[0] if named_by_it else "search/w/ffff-ffff.json"
    (site / key).write_bytes(b"[" + b" " * (size - 2) + b"]")
    assert check_site(site) == ([f"{key}: {size:,} bytes, over the 150,000 bytes a word file may hold"]
                                if over else [])


KETCHUP_LIST = "search/w/spell/05e7.json"           # the words that start with "ק" (q69)


@pytest.mark.parametrize("body, read", [
    (b"[]", False), ('{"קטשופ": 0}'.encode(), False), ('{"קטשופ": true}'.encode(), False),
    ('{"קטשופ": "2"}'.encode(), False), ('{"קטשופ": 2.0}'.encode(), False), (b"not JSON", False), (b"\xff", False),
    (b"{}", True), ('{"קטשופ": 2}'.encode(), True)])
def test_a_list_of_words_the_search_cannot_read_is_refused(site, body, read):
    """Each file under search/w/spell/ is a JSON object of words, each with the count of products that hold it, a whole
    number of one or more (`true` is none, nor is 2.0); an empty one stands in for a list over the limit."""
    (site / KETCHUP_LIST).write_bytes(body)
    assert check_site(site) == ([] if read else [f"{KETCHUP_LIST}: not a list of words the search can read"])


@pytest.mark.parametrize("size, over", [(150_000, False), (150_001, True)])
def test_a_list_of_words_over_the_limit_is_refused(site, size, over):
    """A list is held to the rule that holds every word file: at most 150,000 bytes (PIECE_MAX), however valid."""
    body = '{"קטשופ": 2}'.encode()
    (site / KETCHUP_LIST).write_bytes(body[:-1] + b" " * (size - len(body)) + b"}")
    assert check_site(site) == ([f"{KETCHUP_LIST}: {size:,} bytes, over the 150,000 bytes a word file may hold"]
                                if over else [])


def test_a_file_the_manifest_names_missing_is_refused(site):
    """Every file the manifest names is in the build: a leaf's file, and each part of a big node, from 0 to its parts
    less one. One line, the count and the first missing."""
    first, second = named(site)[:2]
    (site / first).unlink()
    assert check_site(site) == [f"{WORD_MANIFEST}: names 1 file the build lacks, the first {first}"]
    (site / second).unlink()
    assert check_site(site) == [f"{WORD_MANIFEST}: names 2 files the build lacks, the first {first}"]
    (site / WORD_MANIFEST).write_bytes(b'{"v":1,"nodes":{"ab":[80,2,1]}}')       # a big node of two parts
    (site / node_key("ab", 0)).write_bytes(b"[]")
    assert check_site(site) == [f"{WORD_MANIFEST}: names 1 file the build lacks, the first {node_key('ab', 1)}"]
    (site / node_key("ab", 1)).write_bytes(b"[]")
    assert check_site(site) == []                                               # no leaf file asked of a big node


def test_a_node_of_as_many_parts_as_products_is_taken(site):
    """A node's parts run from 0 to its count, the count included: a big node with one product a file."""
    (site / WORD_MANIFEST).write_bytes(b'{"v":1,"nodes":{"ab":[2,2,1]}}')
    for part in range(2):
        (site / node_key("ab", part)).write_bytes(b"[]")
    assert check_site(site) == []


def test_word_files_without_a_manifest_are_refused(site):
    (site / WORD_MANIFEST).unlink()
    assert check_site(site) == [f"{WORD_MANIFEST}: missing, though search/w/ holds word files"]
    shutil.rmtree(site / "search" / "w")
    assert check_site(site) == []                                               # no word index at all


@pytest.mark.parametrize("body", [b'{"v":2,"nodes":{}}', b'{"nodes":{}}', b"[]", b"not JSON", b"\xff",
                                  b'{"v":1,"nodes":[]}', b'{"v":1,"nodes":{"ab":[1,0]}}',
                                  b'{"v":1,"nodes":{"ab":"leaf"}}', b'{"v":1,"nodes":{"ab":[1,"0",1]}}',
                                  b'{"v":true,"nodes":{}}', b'{"v":1,"nodes":{"ab":[true,0,1]}}',
                                  b'{"v":1,"nodes":{"ab":[1,false,1]}}', b'{"v":1,"nodes":{"ab":[1,0,true]}}'])
def test_a_manifest_of_another_version_is_refused(site, body):
    """The manifest is JSON of version 1, its nodes each [count, parts, whole], three whole numbers; anything else is
    named, never a crash. `true` is no 1 and `false` no 0, though Python's `True == 1`: both twins read them as no
    index."""
    (site / WORD_MANIFEST).write_bytes(body)
    assert check_site(site) == [f"{WORD_MANIFEST}: not a manifest of version 1"]


def test_each_manifest_the_twins_read_as_no_index_is_refused(site):
    """Each manifest of `test_wordindex.wrong_shapes` reads as no index in both twins, the script and Python (its
    `"v": true` and a node's count true among them, which the check once passed), so the check, the last guard before
    the upload, refuses it too. The site's word folder holds that index's own files, which pass as built."""
    built = dict(word_files(_milk_and_chocolate(120), None, 2000))
    shutil.rmtree(site / "search" / "w")
    for key, body in built.items():
        (site / key).parent.mkdir(parents=True, exist_ok=True)
        (site / key).write_bytes(body)
    assert check_site(site) == []                                               # the premise: the twins' index passes
    cases = [(what, value) for what, _, key, value in wrong_shapes(built) if key == WORD_MANIFEST]
    assert len(cases) == 15 and {"version true", "a node's count true"} <= {what for what, _ in cases}
    for what, value in cases:
        (site / WORD_MANIFEST).write_bytes(json.dumps(value, ensure_ascii=False).encode())
        assert check_site(site) == [f"{WORD_MANIFEST}: not a manifest of version 1"], what


def test_a_word_file_the_manifest_does_not_name_is_allowed(site):
    """A file under search/w/ that the manifest does not name is a hand build's leftover, harmless: nothing names it.
    So is every node file when the empty manifest stands in for one over its cap (call 28)."""
    (site / "search" / "w" / "ffff-ffff.json").write_bytes(b"[]")
    assert check_site(site) == []
    (site / WORD_MANIFEST).write_bytes(EMPTY_MANIFEST)
    assert check_site(site) == []


@pytest.mark.parametrize("size, over", [(150_000, False), (150_001, True)])
def test_a_manifest_over_its_cap_is_refused(site, size, over):
    """The manifest holds at most its own cap, MANIFEST_MAX (150,000 bytes), however valid."""
    body = (site / WORD_MANIFEST).read_bytes()
    padded = body[:-1] + b" " * (size - len(body)) + b"}"
    assert json.loads(padded) == json.loads(body) and len(padded) == size
    (site / WORD_MANIFEST).write_bytes(padded)
    assert check_site(site) == ([f"{WORD_MANIFEST}: {size:,} bytes, over the 150,000 bytes the manifest may hold"]
                                if over else [])


# ---- the folder ----

def test_a_folder_without_the_marker_fails(site):
    (site / MARKER).unlink()
    assert check_site(site) == [".shopper-site: missing; not a shopper site"]


def test_a_folder_without_the_index_fails(site):
    (site / "index.html").unlink()
    problems = check_site(site)
    assert problems[-1] == "index.html: missing"
    assert all(re.search(r"a link to '(\.\./)?index\.html(#pick)?' reaches no file in the build$", line)
               for line in problems[:-1])


def test_a_missing_store_page_fails(site):
    """Store first (q33): each store type's front page must be in the build, whatever links to it."""
    (site / store_path("ramilevy")).unlink()
    assert check_site(site) == ["index.html: a link to 'store/ramilevy.html' reaches no file in the build",
                                "store/ramilevy.html: missing"]
    replace(site, "index.html", '<li><a href="store/ramilevy.html">Rami Levy</a></li>', "")
    assert check_site(site) == ["store/ramilevy.html: missing"]


def test_no_pages_exit_2(site, tmp_path, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    for page in site.rglob("*.html"):
        page.unlink()                                       # the marker, the data files and the pieces stay
    for folder in (empty, site, tmp_path / "absent"):
        with pytest.raises(NoPages):
            check_site(folder)
        assert main([str(folder)]) == 2
        assert capsys.readouterr().err == f"no HTML pages under {folder}\n"


def test_main_exit_codes(site, capsys):
    assert main([str(site)]) == 0
    assert capsys.readouterr() == ("", "")
    add(site, "index.html", "<p>We checked.</p>")
    (site / MARKER).unlink()
    assert main([str(site)]) == 1
    assert capsys.readouterr() == ("", "index.html: the word 'we'\n.shopper-site: missing; not a shopper site\n")
