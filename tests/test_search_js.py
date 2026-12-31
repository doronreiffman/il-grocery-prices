"""search.js (`src/shopper/static/search.js`; the plan's Task 17, and the store picker, docs/store-first.md, q33) under
Node, through `tests/search_harness.js`. Search: its normalisation agrees with `shopper.search`'s, it names the piece a
query belongs in, it matches in name order and stops at 50, it asks for a barcode's page by HEAD and says what the site
has, and it asks from the site's root on a page in a folder. The picker: its store names are the columns, a remembered
pick counts only when it is one of them and storage never stops the script, the header names the pick on every page
but the root, the root never sends anyone on and offers a remembered pick first, as "Your store" above the headline
(the owner, 2026-11-16: docs/site-look.md, "The front page stays put, with a shortcut to your store"), a store page
remembers its store, and a product page opens the pick's part and lists the rest under "Elsewhere today". Node is a CI
tool for this one file (Node 22.11.0 there); a machine without it fails these tests, as it should.

The fake page (the harness's `page`) is a small DOM, a search box (`#q`) alone unless a test gives one, with a storage, a
location and a fetch that records its requests; the answers are the results box's HTML, the page's HTML after the
script, what the storage holds and where `location.replace` was sent (nowhere, now, on any page).

The word index (the product-names plan's Tasks 2 and 9): the script's tokens, word entries, main phrases (q100), steps,
`pickNode` and `wordsFor` are held to their Python twins in `shopper.wordindex`, each name walked by code point, a
manifest or word file of another shape included, and every search of a name reads the word index after today's lookup,
whatever the page's address holds (the switch, `?words=on`, retired in Task 9).

The scan button (the barcode scanner, q35): the script shows it, asks for nothing of the scanner before a tap, asks for
the scanner's file once, on the first tap, hands scan.js typed search's barcode rule and page lookup, and writes each
failure's line under the search box, or under the button, linking a search, on a page with none. The harness's stand-in
for scan.js does each handoff's steps."""
import json
import random
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

import pytest

from basket.check import PRONOUNS, flatten
from shopper import words as shop_words
from shopper.columns import COLUMNS
from shopper.readings import MODEL_SPAN
from shopper.search import SCRIPT, normalize, pieces, today_lookup
from shopper.wordindex import (EMPTY_MANIFEST, MANIFEST, PHRASE, Extra, Node, as_word_entry, entry, files, lookup,
                               main_phrase, node_key, order_key, pick, step, tokens)
from shopper.words import NEVER, not_sold
from test_wordindex import (AMPERSAND_LIMITS, AMPERSAND_QUERIES, BERRY_SEARCHES, ENGLISH_CASES, FRUIT, IES_CASES, JAM,
                            NODES, PHRASE_CASES, STEP_CASES, STEP_QUERY, STEP_TIES, _ampersand, _catalogue, _item,
                            _milk_and_chocolate, _searches, _today_entries, _word, berries, cucumbers, full_today,
                            pointed, wrong_shapes)
from words_registry import extras, registry

ROOT = Path(__file__).parent.parent
NO_PAGE = "This site has no page for that barcode."
NOTHING = "Nothing found."
FAILED = "Could not reach the site just now."
CODE = "7290000000017"
NO_WORDS = {"status": 200, "body": json.loads(EMPTY_MANIFEST)}   # the word index naming no node: today's list alone


def _run(op, payload):
    done = subprocess.run(["node", "tests/search_harness.js", op], input=json.dumps(payload), capture_output=True,
                          text=True, cwd=ROOT, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _page(inputs, responses):
    return _run("page", {"inputs": inputs, "responses": responses})


def _entry(code, title, *names):
    return [code, title, *(names or (normalize(title),))]


# normalising

NAMES = [
    "קוטג' תנובה 5%", 'גר"ם', "צ\u05f3יפס", "מ\u05f4ל", "\u05da\u05dd\u05df\u05e3\u05e5", "שלום עולם", "Coca COLA", "ÉCLAIR",
    "  spaces   everywhere  ", "tab\tnewline\ncr\rnbsp\u00a0end", "", "   ", "5% שמן 1.5L", 'א " ב', "İSTANBUL", "ΑΣ ΣΑΣ",
    "ß ẞ", "ǅ", "🍫 שוקולד", "שוקולד מריר 70%", "חלב 3% 1 ליטר", "ילד'ים", "MIXED שפה Mixed", "פ\u05f4ץ ף ץ", "ﬁsh",
    "א\u05b0ב", "a\u200bb", "a\ufeffb", "x\x1fy", "ＡＢＣ ａｂｃ",
]


def test_normalize_agrees_with_python():
    assert len(NAMES) == 30
    assert _run("normalize", NAMES) == [normalize(name) for name in NAMES]


# the piece a query belongs in

PIECES = ["0061", "05d0", "05e9-0020", "05e9-05d0", "05e9-05de", "1f36b"]


@pytest.mark.parametrize("query, key", [
    ("אבג", "05d0"), ("א", "05d0"),            # a whole letter
    ("שמן", "05e9-05de"), ("שא", "05e9-05d0"), ("ש מ", "05e9-0020"),   # a split letter: the second letter picks
    ("ש", None),                               # a split letter needs a second letter
    ("שזכ", None), ("שך", None),               # a second letter no piece has (a final letter is a plain one)
    ("קוטג", None), ("", None), ("   ", None),   # no piece for the letter; nothing typed
    ("Apple", "0061"), ("APPLE", "0061"),      # Latin in lower case
    ('"אבג', "05d0"), ("  אבג  ", "05d0"),     # as typed: quotes and spaces do not count
    ("🍫x", "1f36b"),                          # a code point above U+FFFF, in hex of its own
])
def test_the_piece_for_a_split_letter(query, key):
    assert _run("pieceFor", {"pieces": PIECES, "queries": [query]}) == [key]


# the matches

def test_matches_at_most_50_in_name_order():
    entries = [_entry(f"72900{i:08d}", f"חלב {i:02d}") for i in range(60)]
    entries += [_entry("7290000009999", "שמן")]   # no match
    shuffled = random.Random(7).sample(entries, len(entries))
    found = _run("matches", {"entries": shuffled, "query": "חלב"})
    assert [entry[0] for entry in found] == [f"72900{i:08d}" for i in range(50)]   # the first 50 by name, not the first met


def test_matches_with_a_tie_go_by_code_and_none_for_no_query():
    entries = [_entry("7290000000003", "חלב"), _entry("7290000000001", "חלב"), _entry("7290000000002", "חלב")]
    assert [e[0] for e in _run("matches", {"entries": entries, "query": "חל"})] == [
        "7290000000001", "7290000000002", "7290000000003"]
    assert _run("matches", {"entries": entries, "query": ""}) == []
    assert _run("matches", {"entries": entries, "query": "  "}) == []


def test_matches_read_every_name_and_the_query_as_typed():
    cheese = _entry("7290000000001", "גבינה צהובה פרוסה", "גבינה צהובה פרוסה", "פרוסות גבינה")
    cola = _entry("7290000000002", "Coca-Cola ZERO", "coca-cola zero")
    oil = _entry("7290000000003", "שמן זית", "שמנ זית")
    entries = [cheese, cola, oil]

    def codes(query):
        return [entry[0] for entry in _run("matches", {"entries": entries, "query": query})]

    assert codes("פרוסות") == [cheese[0]]            # a name of another column
    assert codes("גבינה") == [cheese[0]]
    assert codes("צהובה פרוסות") == []               # never across two names
    assert codes("COLA") == [cola[0]]                # Latin in any case
    assert codes("שמן") == [oil[0]]                  # a final letter typed for a plain one
    assert codes('"שמ') == [oil[0]]                  # quotes do not count
    assert codes("זית") == [oil[0]]                  # inside a name, not only at its start
    assert codes("xyz") == []


# barcodes

@pytest.mark.parametrize("query, code", [
    ("7290000000017", "7290000000017"), ("07290000000017", "7290000000017"),   # leading zeros stripped
    ("00000000012345", "12345"), (" 7290000000017 ", "7290000000017"),
    ("12345678", "12345678"), ("12345678901234", "12345678901234"),           # 8 and 14 digits
    ("1234567", None), ("123456789012345", None),                             # 7 and 15
    ("7290000a00017", None), ("729 0000 00017", None), ("\u0667\u0669\u0660\u0660\u0660\u0660\u0660\u0660", None),   # not ASCII digits
    ("00000000", None), ("", None), ("חלב", None),                            # no digits left
])
def test_barcode_of(query, code):
    assert _run("barcodeOf", [query]) == [code]


@pytest.mark.parametrize("status", [403, 404, 500, 204, 301])
def test_a_barcode_is_asked_for_by_its_page(status):
    found = _page([{"value": "0" + CODE}], {"search/pieces.json": {"status": 200, "body": []},
                                              f"p/{CODE}.html": {"status": status}})
    assert {"url": f"p/{CODE}.html", "method": "HEAD"} in found["requests"]
    assert NO_PAGE in found["html"]
    assert "href" not in found["html"]


def test_a_barcode_with_a_page_is_linked():
    found = _page([{"value": CODE}], {"search/pieces.json": {"status": 200, "body": []},
                                      f"p/{CODE}.html": {"status": 200}})
    assert [r for r in found["requests"] if r["url"] != "search/pieces.json"] == [{"url": f"p/{CODE}.html", "method": "HEAD"}]
    assert f'<a href="p/{CODE}.html">' in found["html"]
    assert NO_PAGE not in found["html"]


@pytest.mark.parametrize("typed", ["1234567", "123456789012345", "7290000a00017", "חלב"])
def test_only_a_barcode_is_asked_for_by_its_page(typed):
    found = _page([{"value": typed}], {"search/pieces.json": {"status": 200, "body": []}})
    assert [r for r in found["requests"] if r["method"] == "HEAD"] == []


def test_a_late_answer_for_an_old_barcode_is_ignored():
    older, newer = "7290000000017", "7290000000024"
    found = _page([{"value": older, "wait": False}, {"value": newer}],
                  {"search/pieces.json": {"status": 200, "body": []},
                   f"p/{older}.html": {"status": 200, "delay": 150}, f"p/{newer}.html": {"status": 403}})
    assert NO_PAGE in found["html"]
    assert older not in found["html"]


def test_a_barcode_check_that_gets_no_answer_does_not_say_the_page_is_missing():
    found = _page([{"value": CODE}], {"search/pieces.json": {"status": 200, "body": []},
                                      f"p/{CODE}.html": {"reject": True}})
    assert FAILED in found["html"]
    assert NO_PAGE not in found["html"]


# the names

def test_a_name_is_searched_in_the_piece_its_letters_name():
    pieces = ["05d0", "05e9-05de", "05e9-05e7"]
    oil = _entry("7290000000009", '<b>שמן "x"</b>', '<b>שמנ "x"</b>')
    yeast = _entry("7290000000008", "שמרים")
    responses = {"search/pieces.json": {"status": 200, "body": pieces},
                 "search/05e9-05de.json": {"status": 200, "body": [oil, yeast]}, MANIFEST: NO_WORDS}
    found = _page([{"value": "ש"}, {"value": "שמ"}, {"value": "שמן"}], responses)
    assert found["requests"] == [{"url": "search/pieces.json", "method": "GET"},   # each once; the list first
                                 {"url": MANIFEST, "method": "GET"},   # asked for beside the piece (q70)
                                 {"url": "search/05e9-05de.json", "method": "GET"}]
    assert 'href="p/7290000000009.html"' in found["html"]
    assert "&lt;b&gt;" in found["html"] and "<b>" not in found["html"]   # the title is escaped, in a span of its own
    assert '<span class="as-listed" lang="he" dir="rtl">' in found["html"]
    assert "7290000000008" not in found["html"]   # the yeast does not match "שמנ"


def test_one_letter_searches_nothing_but_the_list_is_fetched_on_the_first_keystroke():
    found = _page([{"value": "ש"}], {"search/pieces.json": {"status": 200, "body": ["05e9"]}})
    assert found["requests"] == [{"url": "search/pieces.json", "method": "GET"}]
    assert found["html"] == ""


def test_a_name_nothing_has_says_so():
    responses = {"search/pieces.json": {"status": 200, "body": ["05e9"]},
                 "search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]}, MANIFEST: NO_WORDS}
    assert NOTHING in _page([{"value": "שק"}], responses)["html"]   # the piece is there, no name has it
    assert NOTHING in _page([{"value": "קוטג"}], responses)["html"]   # no piece for the letter


def test_the_list_stops_at_50_and_says_so():
    responses = {"search/pieces.json": {"status": 200, "body": ["05d7"]},
                 "search/05d7.json": {"status": 200, "body": [_entry(f"72900{i:08d}", f"חלב {i:02d}") for i in range(60)]}}
    html = _page([{"value": "חל"}], responses)["html"]
    assert html.count("<li>") == 50
    # deploy prep: exactly 50 matches show the line too, so it never says there are more
    assert "<p>Showing up to 50 names. Type more of the name to narrow them.</p>" in html


def test_a_list_that_cannot_be_fetched_says_so_and_is_fetched_again_on_the_next_key():
    responses = {"search/pieces.json": [{"status": 500}, {"status": 200, "body": ["05e9"]}],
                 "search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]}}
    first = _page([{"value": "שמ"}], responses)
    assert FAILED in first["html"]
    second = _page([{"value": "שמ"}, {"value": "שמר"}], responses)   # the first key fails, the second asks again
    assert 'href="p/7290000000008.html"' in second["html"]
    assert [r["url"] for r in second["requests"]].count("search/pieces.json") == 2


def test_a_title_and_a_code_are_escaped_in_the_results():
    entry = ["7290&\"<x>'1", "<b>A&B \"q\" it's</b>", "<b>a&b qq its</b>"]
    responses = {"search/pieces.json": {"status": 200, "body": ["0061"]},
                 "search/0061.json": {"status": 200, "body": [entry]}}
    html = _page([{"value": "a&b"}], responses)["html"]
    code, title = "7290&amp;&quot;&lt;x&gt;&#39;1", "&lt;b&gt;A&amp;B &quot;q&quot; it&#39;s&lt;/b&gt;"
    assert html == (f'<ul><li><a href="p/{code}.html"><span class="as-listed" lang="he" dir="rtl">{title}</span></a> '
                    f"<small>{code}</small></li></ul>")


@pytest.mark.parametrize("typed", ["ש ", "ש'", '"ש"', " ש", "ש\u00a0"])
def test_the_two_characters_are_counted_after_normalising(typed):
    found = _page([{"value": typed}], {"search/pieces.json": {"status": 200, "body": ["05e9"]}})
    assert found["requests"] == [{"url": "search/pieces.json", "method": "GET"}]   # one letter and a mark is one letter
    assert found["html"] == ""


# the picker: its names and words

KEYS = [column.key for column in COLUMNS]
PICK = "Pick your store"
ELSEWHERE = "Elsewhere today"
PARTS = ["carrefour-city", "osherad", "ramilevy", "yochananof"]   # a product page's parts, in COLUMNS order
BADGES = ["ramilevy", "osherad", "yochananof"]                    # its badges, by saving


def test_the_scripts_store_names_are_the_columns():
    script = (ROOT / "src" / "shopper" / "static" / "search.js").read_text(encoding="utf-8")
    parts = script.split("/*COLUMNS*/")
    assert len(parts) == 3, "search.js holds its store names between two /*COLUMNS*/ markers"
    assert json.loads(parts[1]) == [[column.key, column.name] for column in COLUMNS]


def test_the_scripts_not_sold_line_is_the_words():
    # shopper.words.not_sold without the last-seen day: the script writes the line only for a store type the page has
    # no part for, so it knows no day the product was last seen there.
    assert _run("notSoldLine", KEYS) == [not_sold(key, None) for key in KEYS]


# the pick (Review Focus 1: a pick that no longer fits is no pick, and storage never stops the script)

@pytest.mark.parametrize("storage, pick", [
    *[({"value": key}, key) for key in KEYS],                                                 # each of the nine
    ({"value": "carrefour"}, None), ({"value": "Osherad"}, None), ({"value": ""}, None),      # an old value, garbage
    ({"value": "toString"}, None), ({"value": "__proto__"}, None),                            # names every object has
    ({"value": None}, None),                                                                  # nothing remembered
    ({"throws": True}, None),                                                                 # getItem throws
    (None, None),                                                                             # reading storage threw
])
def test_read_pick(storage, pick):
    assert _run("readPick", [storage]) == [pick]


def test_write_pick_never_throws():
    calls = [{"storage": {"value": None}, "key": "osherad"}, {"storage": {"throws": True}, "key": "osherad"},
             {"storage": None, "key": "osherad"}]
    assert _run("writePick", calls) == [{"threw": False, "stored": {"store": "osherad"}},   # under the one key
                                        {"threw": False, "stored": {}}, {"threw": False, "stored": {}}]


# the root and the header

def test_root_of():
    assert _run("rootOf", ["index.html#pick", "../index.html#pick", "../../index.html#pick"]) == ["", "../", "../../"]
    assert _run("rootOf", ["../index.html", "../about.html#pick"]) == ["", ""]   # not the picker's: the page's folder


def test_header_for():
    assert _run("headerFor", [["carrefour-market", "../"], ["osherad", ""], [None, "../"]]) == [
        {"name": "Carrefour Market", "href": "../store/carrefour-market.html", "change": "../index.html#pick"},
        {"name": "Osher Ad", "href": "store/osherad.html", "change": "index.html#pick"}, None]


# a product page's parts and badges (Review Focus 4: a pick the page has no part for, no badges)

def _layout(open_=None, not_sold=None, elsewhere=(), heading=False):
    return {"open": open_, "notSold": not_sold, "elsewhere": list(elsewhere), "heading": heading}


@pytest.mark.parametrize("pick, parts, badges, layout", [
    # a pick among the parts: its part open, the other badges under Elsewhere today
    ("osherad", PARTS, BADGES, _layout("osherad", elsewhere=["ramilevy", "yochananof"], heading=True)),
    # no other badge (the pick's own alone, or none): no heading over an empty row (the whole-branch review)
    ("osherad", PARTS, ["osherad"], _layout("osherad")),
    ("osherad", ["osherad"], [], _layout("osherad")),
    # sold there before, not today: its part (with its last-seen line) open, every badge under Elsewhere
    ("carrefour-city", PARTS, BADGES, _layout("carrefour-city", elsewhere=BADGES, heading=True)),
    # a pick the page has no part for: the not-sold line, then every badge
    ("shufersal-deal", PARTS, BADGES, _layout(not_sold="shufersal-deal", elsewhere=BADGES, heading=True)),
    # sold nowhere today: the line and an empty row, with no heading over it
    ("shufersal-deal", ["carrefour-city"], [], _layout(not_sold="shufersal-deal")),
    ("shufersal-deal", [], [], _layout(not_sold="shufersal-deal")),
    # no pick: the row first, as the picker, the first badge open, no heading
    (None, PARTS, BADGES, _layout("ramilevy", elsewhere=BADGES)),
    (None, PARTS, [], _layout("carrefour-city")),     # no badges: the first part
    (None, [], [], _layout()),                         # nothing at all
])
def test_arrange(pick, parts, badges, layout):
    assert _run("arrange", [[pick, parts, badges]]) == [layout]


def test_on_badge():
    # Question 1 (answered 2026-11-11): with no pick, a tap also sets it; with a pick (call 6), it only shows its part.
    assert _run("onBadge", [[None, "osherad"], ["ramilevy", "osherad"], ["osherad", "osherad"]]) == [
        {"show": "osherad", "setPick": "osherad"}, {"show": "osherad", "setPick": None},
        {"show": "osherad", "setPick": None}]


# the pages, as Tasks 3 and 5 render them

def _el(tag, attributes=None, *children):
    return [tag, attributes or {}, list(children)]


def _header(up):
    """Every page's header: the store line, `p.store`, holding the pick link, whose href leads up to the site's root
    (`shopper.shell.band`)."""
    return _el("header", {}, _el("p", {"class": "store"}, _el("a", {"id": "pick-link", "href": f"{up}index.html#pick"},
                                                                PICK)))


def _root_page(up="", search=False):
    """The root page: the hero (the headline's block), then the picker. `search` puts a bare search box after them;
    `up` makes a root page no build writes, one in a folder, to show what the script reads its root from."""
    links = [_el("a", {"href": f"{up}store/{column.key}.html"}, column.name) for column in COLUMNS]
    box = [_el("input", {"id": "q"})] if search else []
    return [_header(up), _el("main", {}, _el("div", {"class": "hero"}, _el("h1", {}, "Deal or No Deal?")),
                             _el("section", {"id": "pick", "data-page": "root"}, *links), *box)]


def _store_page(key):
    return [_header("../"), _el("main", {"data-store": key}, _el("input", {"id": "q"}))]


def _product_page(parts, badges):
    """A product page: the badge row after the name block, its heading hidden, then every part in COLUMNS order."""
    row = [_el("a", {"data-column": key, "href": f"#c-{key}"}, key) for key in badges]
    sections = [_el("section", {"data-column": key, "id": f"c-{key}"}, key) for key in parts]
    heading = _el("h2", {"class": "elsewhere", "hidden": ""}, ELSEWHERE)
    return [_header("../"),
            _el("main", {}, _el("h1", {}, "חלב"), heading, _el("nav", {"class": "badges"}, *row), *sections)]


def _site(dom, storage=None, **more):
    return _run("page", {"dom": dom, "storage": {} if storage is None else storage, **more})


def _open(page):
    """The parts shown, in page order."""
    return re.findall(r'<section data-column="([\w-]+)" id="c-[\w-]+">', page)


def _listed(page):
    """The badges shown, in page order."""
    return re.findall(r'<a data-column="([\w-]+)" href="#c-[\w-]+">', page)


def _named(up, key, name):
    return (f'<header><p class="store"><a href="{up}store/{key}.html">{name}</a> · '
            f'<a id="pick-link" href="{up}index.html#pick">change</a></p></header>')


def _asking(up="", hidden=False):
    """The header as the build writes it, "Pick your store", untouched by the script; its store line hidden or not."""
    line = '<p class="store" hidden>' if hidden else '<p class="store">'
    return f'<header>{line}<a id="pick-link" href="{up}index.html#pick">{PICK}</a></p></header>'


def _shortcut(up, key, name):
    """The root's shortcut to the remembered store type, first in the main part, right before the headline's block."""
    return (f'<main><p class="yours"><a href="{up}store/{key}.html"><small>Your store</small> {name}</a></p>'
            '<div class="hero">')


@pytest.mark.parametrize("dom", [None, _root_page(), _store_page("osherad"), _product_page(PARTS, BADGES)])
def test_the_script_marks_every_page_js(dom):
    # Only .js rules hide anything, so a page whose script did not run shows every part.
    found = _run("page", {"dom": dom} if dom else {})
    assert found["page"].startswith('<html class="js">')


@pytest.mark.parametrize("before", [{}, {"store": "osherad"}, {"store": "ramilevy"}, {"store": "garbage"}])
def test_a_store_page_remembers_its_store(before):
    found = _site(_store_page("osherad"), before)
    assert found["stored"] == {"store": "osherad"}    # another store type's page replaces the pick (Review Focus 5)
    assert found["replaced"] == []


@pytest.mark.parametrize("hash_", ["", "#pick"])
@pytest.mark.parametrize("storage", [{"store": "ramilevy"}, {}, {"store": "garbage"}, "blocked", "throws"])
def test_the_root_never_sends_anyone_on(storage, hash_):
    # The owner (2026-11-16): the site's name leads to the front page, and the shopper stays there; "change"
    # (index.html#pick) is an ordinary link to the picker. A remembered pick, none, one that no longer fits, storage
    # blocked: location.replace is never called, and the root never writes the pick.
    found = _site(_root_page(), storage, hash=hash_)
    assert found["replaced"] == []
    assert found["stored"] == (storage if isinstance(storage, dict) else None)


@pytest.mark.parametrize("hash_", ["", "#pick"])
@pytest.mark.parametrize("column", COLUMNS, ids=lambda column: column.key)
def test_the_root_offers_the_remembered_store_first(column, hash_):
    # "Your store", then the store type's name, a link to its front page, first on the page, right before the
    # headline's block; the header's store line hidden there and left as the build wrote it (call 10).
    page = _site(_root_page(), {"store": column.key}, hash=hash_)["page"]
    assert _shortcut("", column.key, column.name) in page
    assert page.count('class="yours"') == 1
    assert _asking(hidden=True) in page


@pytest.mark.parametrize("storage", [{}, {"store": "garbage"}, "blocked", "throws"])
def test_the_root_with_no_store_remembered_has_no_shortcut(storage):
    page = _site(_root_page(), storage)["page"]
    assert "yours" not in page and "Your store" not in page
    assert _asking() in page


def test_the_roots_shortcut_and_search_go_from_the_root():
    # The pick link's address is read as before, its line hidden or not: on a root page in a folder (none is built so),
    # the shortcut and a search both start from the site's root.
    responses = {"../search/pieces.json": {"status": 200, "body": []}, f"../p/{CODE}.html": {"status": 200}}
    found = _site(_root_page("../", search=True), {"store": "osherad"}, inputs=[{"value": CODE}], responses=responses)
    assert _shortcut("../", "osherad", "Osher Ad") in found["page"]
    assert _asking(up="../", hidden=True) in found["page"]
    assert found["requests"] == [{"url": "../search/pieces.json", "method": "GET"},
                                 {"url": f"../p/{CODE}.html", "method": "HEAD"}]


@pytest.mark.parametrize("dom, up", [
    (_store_page("carrefour-market"), "../"), (_product_page(["carrefour-market"], ["carrefour-market"]), "../")])
def test_the_header_names_the_pick_on_every_page_but_the_root(dom, up):
    found = _site(dom, {"store": "carrefour-market"}, hash="#pick")
    assert _named(up, "carrefour-market", "Carrefour Market") in found["page"]
    assert "yours" not in found["page"]                       # the shortcut is the root's alone


@pytest.mark.parametrize("storage", [{}, {"store": "garbage"}, "blocked"])
def test_the_header_without_a_pick_asks_for_one(storage):
    found = _site(_product_page(PARTS, BADGES), storage)
    assert _asking("../") in found["page"]


@pytest.mark.parametrize("storage", [{}, {"store": "ramilevy"}, "blocked"])
def test_a_store_pages_header_names_its_own_store(storage):
    # On its first visit too, and with storage blocked: the page is that store type's.
    assert _named("../", "osherad", "Osher Ad") in _site(_store_page("osherad"), storage)["page"]


def test_a_product_page_opens_the_picks_part_and_lists_the_rest_elsewhere():
    found = _site(_product_page(PARTS, BADGES), {"store": "osherad"})
    page = found["page"]
    assert _open(page) == ["osherad"]                          # the pick's part; the others hidden
    assert _listed(page) == ["ramilevy", "yochananof"]         # the pick's badge not under Elsewhere today
    assert (f'<section data-column="osherad" id="c-osherad">osherad</section>'      # the row moved after the open part,
            f'<h2 class="elsewhere">{ELSEWHERE}</h2><nav class="badges">') in page   # its heading shown
    assert "Not sold at" not in page
    assert found["stored"] == {"store": "osherad"}             # opening a product page never changes the pick


def test_elsewhere_today_never_heads_an_empty_row():
    # The pick's own badge is the row's only one, as on every page of a product one store type sells: its part open,
    # no badge shown, and "Elsewhere today" left hidden over the empty row (the whole-branch review).
    page = _site(_product_page(PARTS, ["osherad"]), {"store": "osherad"})["page"]
    assert _open(page) == ["osherad"] and _listed(page) == []
    assert f'<h2 class="elsewhere" hidden>{ELSEWHERE}</h2>' in page and "Not sold at" not in page


@pytest.mark.parametrize("parts, badges", [(PARTS, BADGES), (["carrefour-city"], [])])
def test_a_product_page_without_the_picks_part_says_not_sold(parts, badges):
    page = _site(_product_page(parts, badges), {"store": "shufersal-deal"})["page"]
    assert _open(page) == []
    assert _listed(page) == badges                             # every badge, or an empty row
    hidden = "" if badges else " hidden"                       # no heading over an empty row
    assert ('</h1><p class="not-sold">Not sold at Shufersal Deal today</p>'
            f'<h2 class="elsewhere"{hidden}>{ELSEWHERE}</h2><nav class="badges">') in page


@pytest.mark.parametrize("storage", [{}, {"store": "garbage"}])
def test_a_product_page_with_no_pick_opens_the_first_badge_and_keeps_the_row_first(storage):
    page = _site(_product_page(PARTS, BADGES), storage)["page"]
    assert _open(page) == ["ramilevy"]
    assert _listed(page) == BADGES
    assert f'</h1><h2 class="elsewhere" hidden>{ELSEWHERE}</h2><nav class="badges">' in page   # as the picker
    assert "Not sold at" not in page


def test_a_badge_tap_shows_its_part_and_keeps_the_pick():
    found = _site(_product_page(PARTS, BADGES), {"store": "osherad"}, clicks=["yochananof"])
    assert _open(found["page"]) == ["osherad", "yochananof"]   # shown on this page, beside the pick's part
    assert found["stored"] == {"store": "osherad"}             # call 6: the pick stays as it was


def test_a_badge_tap_with_no_pick_shows_its_part_and_sets_the_pick():
    found = _site(_product_page(PARTS, BADGES), {}, clicks=["yochananof", "osherad"])
    assert _open(found["page"]) == ["osherad", "ramilevy", "yochananof"]
    assert found["stored"] == {"store": "yochananof"}          # Question 1: the first tap picks; the next only shows


def test_search_from_a_store_page_asks_from_the_root():
    code = _site(_store_page("osherad"), inputs=[{"value": CODE}],
                 responses={"../search/pieces.json": {"status": 200, "body": []}, f"../p/{CODE}.html": {"status": 200}})
    assert code["requests"] == [{"url": "../search/pieces.json", "method": "GET"},
                                {"url": f"../p/{CODE}.html", "method": "HEAD"}]
    assert f'<a href="../p/{CODE}.html">' in code["html"]
    name = _site(_store_page("osherad"), inputs=[{"value": "שמר"}],
                 responses={"../search/pieces.json": {"status": 200, "body": ["05e9"]},
                            "../search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]},
                            f"../{MANIFEST}": NO_WORDS})
    assert [r["url"] for r in name["requests"]] == ["../search/pieces.json", f"../{MANIFEST}", "../search/05e9.json"]
    assert '<a href="../p/7290000000008.html">' in name["html"]


@pytest.mark.parametrize("storage", ["blocked", "throws"])
def test_blocked_storage_leaves_search_working(storage):
    # Reading localStorage throws ("blocked"), or getItem and setItem do: no error stops the script (the harness exits 1
    # on one), search works, and a product page is as with no pick.
    found = _site(_store_page("osherad"), storage, inputs=[{"value": "שמר"}],
                  responses={"../search/pieces.json": {"status": 200, "body": ["05e9"]},
                             "../search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]}})
    assert '<a href="../p/7290000000008.html">' in found["html"]
    page = _site(_product_page(PARTS, BADGES), storage, clicks=["osherad"])["page"]
    assert _open(page) == ["osherad", "ramilevy"]
    assert _listed(page) == BADGES


def test_a_pick_link_with_no_href_leaves_search_working():
    # The root is then the page's own folder, as before q33, and nothing stops the script (the harness exits 1 on a throw).
    page = [_el("header", {}, _el("a", {"id": "pick-link"}, PICK)),
            _el("main", {"data-store": "osherad"}, _el("input", {"id": "q"}))]
    found = _site(page, {}, inputs=[{"value": "שמר"}],
                  responses={"search/pieces.json": {"status": 200, "body": ["05e9"]},
                             "search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]}})
    assert '<a href="p/7290000000008.html">' in found["html"]
    assert found["stored"] == {"store": "osherad"}


# the scan button (the barcode scanner, q35: docs/barcode-scanner.md): the button, the tap and the shared lookup

GOOD = "7290000000015"   # passes the GS1 check digit, as every code scan.js hands over does
SCAN_FILE = "assets/scan.0123456789.js"
SCAN_FAILED = "The scanner could not start."
TYPE_INSTEAD = "Type the numbers under the barcode instead."
UNREACHED = "Could not reach the site just now. Try again."   # FAILED above, whole
NO_CAMERA = "No camera found."
SCAN_KINDS = ["store", "product", "root"]
WITH_A_BOX = ("store", "root")   # the pages with a search box; a product page has the button alone


def _scan_button(up):
    """The button as the build writes it: hidden, naming the scanner's file at the page's depth."""
    return _el("button", {"data-scan": f"{up}{SCAN_FILE}", "hidden": ""}, "Scan a barcode")


def _shown_button(up):
    return f'<button data-scan="{up}{SCAN_FILE}">Scan a barcode</button>'


def _scanning(kind, up=None):
    """A page with the scan button: a store page's search section holds the label, the box, the button and the browse
    link; the root's, at the end of the headline's block, the same but the link; a product page holds `div.scan` with
    the button. Returns the page and its `up`."""
    up = ("" if kind == "root" else "../") if up is None else up
    if kind == "product":
        dom = _product_page(PARTS, BADGES)
        dom[0] = _header(up)
        dom[1][2].insert(1, _el("div", {"class": "scan"}, _scan_button(up)))   # after the name
        return dom, up
    section = _el("section", {"class": "search"}, _el("label", {"for": "q"}, "Find a product"), _el("input", {"id": "q"}),
                  _scan_button(up))
    if kind == "store":
        section[2].append(_el("p", {}, _el("a", {"href": f"{up}browse/index.html"}, "Browse")))
        return [_header(up), _el("main", {"data-store": "osherad"}, section)], up
    dom = _root_page(up)
    dom[1][2][0][2].append(section)   # the hero's last part
    return dom, up


def _scan(kind, storage=None, up=None, **more):
    dom, _ = _scanning(kind, up)
    return _site(dom, storage, **more)


def _failure_line(reason, kind, href=None):
    """The results box's line after a failure: under the search box, the reason and TYPE_INSTEAD as text; on a page
    with none, TYPE_INSTEAD links to a search."""
    if kind in WITH_A_BOX:
        return f"<p>{reason} {TYPE_INSTEAD}</p>"
    return f'<p>{reason} <a href="{href}">{TYPE_INSTEAD}</a></p>'


def test_the_scanners_lines_are_the_designs():
    assert _run("scanwords", None) == {"SCAN_FAILED": SCAN_FAILED, "TYPE_INSTEAD": TYPE_INSTEAD, "NO_PAGE": NO_PAGE,
                                       "FAILED": UNREACHED}
    assert UNREACHED.startswith(FAILED)


def test_the_scanners_lines_keep_the_pages_rules():
    """The script's own two lines: no NEVER phrase and no "we", "our" or "us", flattened as the site check flattens
    (basket.check)."""
    lines = _run("scanwords", None)
    for word in (lines["SCAN_FAILED"], lines["TYPE_INSTEAD"]):
        assert [phrase for phrase in NEVER if flatten(phrase) in flatten(word)] == [], word
        assert not PRONOUNS.search(flatten(word)), word


@pytest.mark.parametrize("kind", SCAN_KINDS)
def test_the_scan_button_shows_once_the_script_runs(kind):
    dom, up = _scanning(kind)
    page = _site(dom)["page"]
    assert _shown_button(up) in page
    assert page.count("<button") == 1


@pytest.mark.parametrize("kind", SCAN_KINDS)
def test_nothing_of_the_scanner_is_asked_before_a_tap(kind):
    found = _scan(kind)
    assert (found["appended"], found["requests"], found["handoffs"]) == ([], [], 0)


@pytest.mark.parametrize("kind, follows", [
    ("store", '<input id="q"></input><div id="results" aria-live="polite"></div>' + _shown_button("../") +
              '<p><a href="../browse/index.html">Browse</a></p></section>'),
    ("product", '<div class="scan">' + _shown_button("../") + '<div id="results" aria-live="polite"></div></div>'),
    ("root", '<input id="q"></input><div id="results" aria-live="polite"></div>' + _shown_button("") + '</section></div>'),
], ids=SCAN_KINDS)
def test_the_results_go_between_the_search_box_and_the_scan_button(kind, follows):
    """The owner, 2026-12-31: "I don't think "scan a barcode" should come between the search box and the results". On a
    store page and the root the section reads the box, the results box and the button; on a page with no search box the
    script adds the results box, for a failure's line, right after the button. One results box on every page."""
    page = _scan(kind)["page"]
    assert follows in page
    assert page.count('id="results"') == 1


@pytest.mark.parametrize("kind", WITH_A_BOX)
def test_the_note_on_the_english_names_stays_between_the_box_and_the_results(kind):
    """On a day whose pages show English names, the search section holds one more line, right under the box
    (`shopper.words.ENGLISH_NOTE`; the owner, 2026-12-22): the results go under it, still above the scan button."""
    dom, up = _scanning(kind)
    section = dom[1][2][0] if kind == "store" else dom[1][2][0][2][-1]   # main's one child; the hero's last
    section[2].insert(2, _el("small", {}, shop_words.ENGLISH_NOTE))      # after the label and the box
    page = _site(dom)["page"]
    assert ('<input id="q"></input><small>English translations done by AI</small>'
            f'<div id="results" aria-live="polite"></div>{_shown_button(up)}') in page


@pytest.mark.parametrize("storage", [{}, {"store": "ramilevy"}], ids=["none-picked", "a-store-picked"])
def test_a_search_on_the_root_works_with_or_without_a_store_picked(storage):
    """The owner, 2026-12-31: "search should work right away". The root's search asks from the site's root and links the
    product's page there, where the pick, or having none, arranges it; it picks no store of its own."""
    found = _scan("root", storage, inputs=[{"value": "שמר"}],
                  responses={"search/pieces.json": {"status": 200, "body": ["05e9"]},
                             "search/05e9.json": {"status": 200, "body": [_entry("7290000000008", "שמרים")]}})
    assert '<a href="p/7290000000008.html">' in found["html"]
    assert found["stored"] == storage


@pytest.mark.parametrize("rapid", [False, True], ids=["taps-apart", "a-double-tap"])
def test_a_tap_asks_for_the_scanners_file_once(rapid):
    # Review Focus 4: the button is off from the tap, so a second and a third tap, before the file answers or while
    # the view is open, ask for nothing twice.
    found = _scan("store", taps=3, scanner={"rapid": rapid})
    assert found["appended"] == [["script", f"../{SCAN_FILE}"]]
    assert found["handoffs"] == 1
    assert found["disabled"] is True
    assert found["requests"] == []


def test_a_second_scan_reuses_the_scanner():
    found = _scan("store", taps=2, scanner={"does": [[{"closed": True}], []]})
    assert found["appended"] == [["script", f"../{SCAN_FILE}"]]
    assert found["handoffs"] == 2


@pytest.mark.parametrize("kind", SCAN_KINDS)
def test_the_view_closed_gives_the_button_back(kind):
    # Review Focus 2: on, and focused, the shopper back where the tap was.
    found = _scan(kind, taps=1, scanner={"does": [[{"closed": True}]]})
    assert (found["disabled"], found["focused"]) == (False, "button")
    assert found["html"] == ""


@pytest.mark.parametrize("answer, looked", [
    ({"status": 200}, {"page": f"../p/{GOOD}.html"}),
    ({"status": 403}, {"none": NO_PAGE}), ({"status": 404}, {"none": NO_PAGE}), ({"status": 500}, {"none": NO_PAGE}),
    ({"reject": True}, {"unreached": UNREACHED}),
], ids=["200", "403", "404", "500", "no-answer"])
def test_the_scanners_lookup_is_the_typed_searchs(answer, looked):
    found = _scan("store", taps=1, scanner={"does": [[{"lookup": GOOD}]]}, responses={f"../p/{GOOD}.html": answer})
    assert found["looked"] == [looked]
    assert found["requests"] == [{"url": f"../p/{GOOD}.html", "method": "HEAD"}]


def test_the_scanners_code_is_the_typed_searchs():
    steps = [{"codeOf": "0" + GOOD}, {"codeOf": " 12345678 "}, {"codeOf": "1234567"}, {"codeOf": "7290000a00015"}]
    found = _scan("root", taps=1, scanner={"does": [steps]})
    assert found["coded"] == [GOOD, "12345678", None, None]


@pytest.mark.parametrize("kind", WITH_A_BOX)
def test_a_search_that_finds_nothing_offers_the_browse_pages_only_where_they_are_linked(kind):
    """A store page's section links the browse pages; the root links none (test_shop_pages holds both), so its line
    leaves them out."""
    dom, up = _scanning(kind)
    found = _site(dom, inputs=[{"value": "שק"}], responses={
        f"{up}search/pieces.json": {"status": 200, "body": []}, f"{up}{MANIFEST}": NO_WORDS})
    assert found["html"] == (NOTHING_LINE if kind == "store" else "<p>Nothing found. Try fewer letters.</p>")
    assert ("browse/" in found["page"]) is ("browse" in found["html"]) is (kind == "store")


@pytest.mark.parametrize("kind, href", [("store", None), ("product", "../index.html#q"), ("root", None)])
def test_a_scanner_that_does_not_load_could_not_start(kind, href):
    found = _scan(kind, taps=1, scanner={"loads": [False]})
    assert found["html"] == _failure_line(SCAN_FAILED, kind, href)
    assert (found["disabled"], found["focused"]) == (False, "q" if kind in WITH_A_BOX else "button")
    assert found["handoffs"] == 0


@pytest.mark.parametrize("scanner, handoffs", [({"defines": False}, 0), ({"does": [[{"throws": True}]]}, 1)],
                         ids=["defines-none", "throws"])
def test_a_scanner_that_will_not_start_could_not_start(scanner, handoffs):
    found = _scan("store", taps=1, scanner=scanner)
    assert found["html"] == _failure_line(SCAN_FAILED, "store")
    assert (found["disabled"], found["focused"], found["handoffs"]) == (False, "q", handoffs)


def test_a_scanner_that_did_not_load_is_asked_for_again_on_the_next_tap():
    found = _scan("store", taps=2, scanner={"loads": [False, True]})
    assert found["appended"] == [["script", f"../{SCAN_FILE}"]] * 2
    assert found["handoffs"] == 1


def test_a_scanner_file_that_defined_no_scanner_is_asked_for_again_on_the_next_tap():
    found = _scan("store", taps=2, scanner={"defines": False})
    assert found["appended"] == [["script", f"../{SCAN_FILE}"]] * 2
    assert found["html"] == _failure_line(SCAN_FAILED, "store")
    assert found["disabled"] is False


@pytest.mark.parametrize("kind", WITH_A_BOX)
def test_a_failure_on_a_page_with_a_search_box_shows_under_it(kind):
    found = _scan(kind, taps=1, scanner={"does": [[{"failed": NO_CAMERA}]]})
    assert found["html"] == f"<p>{NO_CAMERA} {TYPE_INSTEAD}</p>"
    assert (found["disabled"], found["focused"]) == (False, "q")


@pytest.mark.parametrize("up, storage, href", [
    ("../", {"store": "osherad"}, "../store/osherad.html"), ("../", {}, "../index.html#q"),
    ("../", {"store": "garbage"}, "../index.html#q"), ("../", "blocked", "../index.html#q"),
    ("", {"store": "osherad"}, "store/osherad.html"), ("", {}, "index.html#q"),   # a depth no build gives the page
])
def test_a_failure_on_a_page_with_no_search_box_links_a_search(up, storage, href):
    # The picked store type's front page, or the root's own search box with none picked.
    found = _scan("product", storage, up, taps=1, scanner={"does": [[{"failed": NO_CAMERA}]]})
    assert (f'<div class="scan">{_shown_button(up)}<div id="results" aria-live="polite"><p>{NO_CAMERA} '
            f'<a href="{href}">{TYPE_INSTEAD}</a></p></div></div>') in found["page"]
    assert (found["disabled"], found["focused"]) == (False, "button")


def test_a_failures_line_is_escaped():
    reason = "<b>\"x\" & 'y'</b>"
    escaped = "&lt;b&gt;&quot;x&quot; &amp; &#39;y&#39;&lt;/b&gt;"
    store = _scan("store", taps=1, scanner={"does": [[{"failed": reason}]]})
    assert store["html"] == f"<p>{escaped} {TYPE_INSTEAD}</p>"
    product = _scan("product", up="a\"b&/", taps=1, scanner={"does": [[{"failed": reason}]]})   # a root no build writes
    assert product["html"] == f'<p>{escaped} <a href="a&quot;b&amp;/index.html#q">{TYPE_INSTEAD}</a></p>'


@pytest.mark.parametrize("status", [403, 404, 500, 204, 301, 200, "reject"])
def test_typed_barcode_search_is_unchanged_beside_the_button(status):
    # The typed-barcode cases above, on a store page with the button and on one without: the same requests and lines.
    answer = {"reject": True} if status == "reject" else {"status": status}
    responses = {"../search/pieces.json": {"status": 200, "body": []}, f"../p/{CODE}.html": answer}
    typed = {"inputs": [{"value": "0" + CODE}], "responses": responses}
    beside, alone = _scan("store", **typed), _site(_store_page("osherad"), **typed)
    assert (beside["requests"], beside["html"]) == (alone["requests"], alone["html"])
    assert {"url": f"../p/{CODE}.html", "method": "HEAD"} in beside["requests"]
    line = (f'<p><a href="../p/{CODE}.html">Open the page for barcode {CODE}</a></p>' if status == 200
            else f"<p>{UNREACHED}</p>" if status == "reject" else f"<p>{NO_PAGE}</p>")
    assert beside["html"] == line


# the word index, held to its Python twin (the product-names plan's Tasks 2 and 9), read by every search of a name

FLAGGED = "<p>There may be more matches. Type more letters to find them.</p>"


def _parsed(built):
    """Built files (key -> bytes) as the harness takes them: key -> JSON."""
    return {key: json.loads(body) for key, body in built.items()}


def _words(built, queries):
    """The script's `wordsFor` over the built files, for each [query, today]: {shown: barcodes, flagged, read}."""
    return _run("words", {"files": _parsed(built), "queries": queries})


def _python(built, query, today):
    found = lookup(built.get, query, today)
    return {"shown": [item[0] for item in found.shown], "flagged": found.flagged, "read": found.read}


def _served(*builds, failing=(), rejecting=()):
    """The fake fetch's answers: every built file, then a 403 for each key in `failing` and no answer at all (the
    network down) for each in `rejecting`."""
    responses = {key: {"status": 200, "body": json.loads(body)} for built in builds for key, body in built.items()}
    responses.update({key: {"status": 403} for key in failing})
    responses.update({key: {"reject": True} for key in rejecting})
    return responses


def _search(typed, responses, search=""):
    """A search box page with `search` as its address's query string (none by default), each of `typed` typed in
    turn."""
    return _run("page", {"search": search, "inputs": [{"value": value} for value in typed], "responses": responses})


def _listed_codes(html):
    return re.findall(r'<li><a href="p/([^"]+)\.html">', html)


def _milk_index(n=120):
    """`n` products "שוקולד חלב <n>" ("חלב" and "שוקולד" whole tokens, "שוק" and "שוקו" only starts) and three "חלב
    טרי <n>", the only titles that start with ח: today's pieces and the word index cut at 2,000 bytes, so "חלב" is a
    big node in parts and today's search for it finds three."""
    covered = _catalogue(*(_item(f"72900000{number:05d}", {"ramilevy": f"שוקולד חלב {number}"}) for number in range(n)),
                         *(_item(f"72900000{900 + number:05d}", {"osherad": f"חלב טרי {number}"}) for number in range(3)))
    return covered, pieces(covered), dict(files(covered, None, 2000))


def _small_index():
    """Four products, three with a name in English the model wrote (no title starts with a Latin letter)."""
    a = _item("7290000000031", {"ramilevy": "חלב תנובה 3%"})
    b = _item("7290000000048", {"ramilevy": "משקה חלב"})
    c = _item("7290000000055", {"ramilevy": "שוקו בשקית"})
    d = _item("7290000000062", {"ramilevy": "חחלב"})      # holds "חלב" inside a word only
    covered = _catalogue(a, b, c, d)
    extra = {a.code: Extra("Tnuva milk 3%", ("Tnuva milk 3%", "חלב טרי")), b.code: Extra("Milk drink", ("Milk drink",)),
             c.code: Extra("Chocolate milk", ("Chocolate milk",))}
    return covered, pieces(covered), dict(files(covered, extra))


def test_tokens_agree_with_python():
    names = ["דאו.דריי", "3%", "½", "שָׁלוֹם", "a_b", "x2y", "٣", "a-b", "\U0001d400lpha.b", "a.b a b.a", "%", "",
             "\U0001d400 \U0001d400\U0001d400.x", *(name for name, _ in IES_CASES)]
    names += sorted({normalize(name) for item in registry(400, "q50-a").values() for name in item.names.values()})
    assert _run("tokensOf", names) == [tokens(name) for name in names]
    assert tokens("\U0001d400lpha.b") == ["\U0001d400lpha.b", "\U0001d400lpha", "b"]   # one character, not two


def test_as_word_entry_agrees_with_python():
    today = [item for key, body in pieces(registry(400, "q50-a")).items() if key != "search/pieces.json"
             for item in json.loads(body)]
    assert len(today) == 400
    assert _run("asWordEntry", today) == [as_word_entry(item) for item in today]


def test_steps_agree_with_python():
    everything = [item for item, _ in STEP_CASES] + STEP_TIES
    queries = [STEP_QUERY, "milk", "MILK 3 pack", "fresh", "3", "cream milk", "semimilk", "milk 3%", "pack", "fresh 3",
               "zzz", ""]
    calls = [[query, item] for query in queries for item in everything]
    assert _run("stepOf", calls) == [list(step(query, item)) for query, item in calls]
    # Their order: every crafted entry that holds both words of the search, in one leaf the manifest names.
    leaf = {MANIFEST: json.dumps({"v": 1, "nodes": {"mi": [len(everything), 0, 1]}}).encode(),
            node_key("mi"): json.dumps(everything).encode()}
    expected = _python(leaf, STEP_QUERY, [])
    assert expected["shown"] == [item[0] for item in sorted(everything, key=lambda item: order_key(STEP_QUERY, item))
                                 if item[0] not in {"7290000000701", "7290000000702", "7290000000703"}]
    assert _words(leaf, [[STEP_QUERY, []]]) == [expected]


def test_the_scripts_phrase_table_is_the_pythons():
    parts = SCRIPT.read_text(encoding="utf-8").split("/*PHRASE*/")
    assert len(parts) == 3, "search.js holds its table between two /*PHRASE*/ markers"
    assert parts[1].isascii() and json.loads(parts[1]) == PHRASE


def test_main_phrases_agree_with_python():
    names = [name for name, _ in PHRASE_CASES]
    made = extras(registry(400, "q50-a"), "q50-a")
    names += sorted({normalize(name) for extra in made.values() for name in extra.names})
    assert _run("mainPhrase", names) == [main_phrase(name) for name in names]


def test_the_thing_itself_first_as_python_has_it():
    products = [_word("7290000000999", names, published) for _, names, published, _ in ENGLISH_CASES]
    calls = [[query, item] for query in dict.fromkeys(query for query, *_ in ENGLISH_CASES) for item in products]
    assert _run("stepOf", calls) == [list(step(query, item)) for query, item in calls]


def test_ties_go_by_title_then_barcode_in_code_point_order():
    # Python orders strings by code point, the script's `<` by UTF-16 unit; they differ for a character from U+E000 to
    # U+FFFF (here a full-width "a") against one above U+FFFF (U+1D400), and the script must order as Python does.
    covered = _catalogue(_item("7290000000093", {"ramilevy": "חלב טרי"}), _item("7290000000086", {"ramilevy": "חלב טרי"}),
                         _item("7290000000079", {"ramilevy": "חלב \U0001d400"}), _item("7290000000062", {"ramilevy": "חלב \uff41"}))
    built = dict(files(covered))
    expected = _python(built, "חלב", [])
    assert expected["shown"] == ["7290000000086", "7290000000093", "7290000000062", "7290000000079"]
    assert _words(built, [["חלב", []]]) == [expected]


def test_pick_agrees_with_python():
    calls = [[NODES, ["abc"]], [NODES, ["abcz"]], [NODES, ["ab"]], [NODES, ["abd"]], [NODES, ["abde"]], [NODES, ["ax"]],
             [NODES, ["abx"]], [NODES, ["cd", "ax"]], [NODES, ["cd", "abc"]], [NODES, ["abc", "cd"]],
             [NODES, ["xy", "abd"]], [NODES, ["ef", "gh"]], [NODES, ["ef", "abd"]], [NODES, ["gh", "ab"]],
             [NODES, ["abc", "xz"]], [NODES, ["pr", "pq"]], [NODES, ["a", "abc"]], [NODES, ["a", "b"]]]
    # A prefix's length and its order go by code point: "\U0001d400b" is two characters, shorter than "abc", and a
    # full-width "a" (U+FF41) comes before U+1D400.
    wide = {"\U0001d400b": [3, 0, 0], "\uff41b": [3, 0, 0], "abc": [3, 0, 0], "ab": [10, 2, 0]}
    calls += [[wide, ["\U0001d400b", "\uff41b"]], [wide, ["abc", "\U0001d400b"]], [wide, ["\U0001d400"]]]
    expected = [pick({"v": 1, "nodes": nodes}, words) for nodes, words in calls]
    assert expected[-3:] == [Node("leaf", "\uff41b", 3, 0), Node("leaf", "\U0001d400b", 3, 0), None]   # one character walks nothing
    found = _run("pickNode", [[{"v": 1, "nodes": nodes}, words] for nodes, words in calls])
    assert found == [None if node is None else asdict(node) for node in expected]


def test_word_lookup_agrees_with_python():
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    entries = [entry(item, extra.get(code)) for code, item in covered.items()]
    built = dict(files(covered, extra, 600))
    todays = pieces(covered)
    calls = [[query, today_lookup(todays.get, query)] for query in _searches(covered, extra, entries)]
    expected = [_python(built, query, today) for query, today in calls]
    assert _words(built, calls) == expected
    kinds = {("flagged" if found["flagged"] else "read" if len(found["read"]) > 1 else
              "manifest only" if found["read"] else "nothing read") for found in expected}
    assert kinds == {"flagged", "read", "manifest only", "nothing read"}


@pytest.mark.parametrize("limit", AMPERSAND_LIMITS)
def test_a_hebrew_name_with_an_ampersand_is_split_and_found_as_python_does(limit):
    """"&" in a model's Hebrew name (the owner, 15 December 2026): the script normalises a name with "&", splits it
    into tokens and finds it, in a leaf and through a big node's "&" child, as `shopper.wordindex` does
    (tests/test_wordindex.py)."""
    names = ["הד&שולדרס", "שמפו הד&שולדרס", "h&s", "&", "a&&b", "הד & שולדרס"]
    assert _run("normalize", names) == [normalize(name) for name in names]
    assert _run("tokensOf", names) == [tokens(name) for name in names]
    built, todays = _ampersand(limit)
    calls = [[query, today_lookup(todays.get, query)] for query in AMPERSAND_QUERIES]
    assert _words(built, calls) == [_python(built, query, today) for query, today in calls]


def test_a_manifest_and_files_from_two_builds_never_throw_and_show_each_product_once():
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    entries = [entry(item, extra.get(code)) for code, item in covered.items()]
    other = registry(400, "q50-b")
    mixed = {**dict(files(covered, extra, 600)), MANIFEST: dict(files(other, extras(other, "q50-b"), 600))[MANIFEST]}
    todays = pieces(covered)
    calls = [[query, today_lookup(todays.get, query)] for query in _searches(covered, extra, entries)[::7]]
    found = _words(mixed, calls)                         # the harness exits 1 on a throw
    assert found == [_python(mixed, query, today) for query, today in calls]
    assert any(len(result["read"]) > 1 and result["shown"] for result in found)
    for (query, today), result in zip(calls, found):
        assert len(result["shown"]) == len(set(result["shown"])) <= 50, query
        assert {item[0] for item in today} <= set(result["shown"]), query
    # Parts from two builds: part 1 as an earlier build left it, holding part 0's products again.
    covered, _, built = _milk_index()
    mixed = {**built, node_key("חלב", 1): built[node_key("חלב", 0)]}
    today = [as_today for as_today in json.loads(pieces(covered)["search/05d7.json"])[:1]]
    for query in ("חלב", "חלב שוק"):
        [result] = _words(mixed, [[query, today]])
        assert len(result["shown"]) == len(set(result["shown"])) == 50 and result["shown"].count(today[0][0]) == 1
        assert result == _python(mixed, query, today)


def test_an_unknown_manifest_version_reads_no_word_file():
    covered, todays, built = _small_index()
    today = today_lookup(todays.get, "חלב")
    assert [item[0] for item in today] == ["7290000000062", "7290000000031"]    # "חחלב" holds it inside a word
    read = _words(built, [["חלב", today]])
    assert read == [_python(built, "חלב", today)] and "7290000000048" in read[0]["shown"]   # version 1: read
    today_only = {"shown": ["7290000000031", "7290000000062"], "flagged": False, "read": [MANIFEST]}
    manifest = json.loads(built[MANIFEST])
    for other in ({**manifest, "v": 2}, {**manifest, "v": "1"}, {"nodes": manifest["nodes"]}, [manifest], None):
        broken = {**built, MANIFEST: json.dumps(other).encode()}
        assert _words(broken, [["חלב", today]]) == [today_only] and _python(broken, "חלב", today) == today_only
    page = _search(["חלב"], _served(todays, {**built, MANIFEST: json.dumps({**manifest, "v": 2}).encode()}))
    assert [r["url"] for r in page["requests"] if r["url"].startswith("search/w/")] == [MANIFEST]
    assert _listed_codes(page["html"]) == today_only["shown"]


def test_a_search_with_no_piece_reads_the_word_index():
    # Task 2's test, for every visitor: no address field.
    covered, todays, built = _small_index()
    assert today_lookup(todays.get, "milk") == []                       # no title starts with a Latin letter
    english = [item[0] for item in lookup(built.get, "milk", []).shown]
    hebrew = [item[0] for item in lookup(built.get, "חלב", []).shown]
    assert sorted(english) == ["7290000000031", "7290000000048", "7290000000055"]
    assert hebrew == ["7290000000031", "7290000000048"]                 # "חחלב" holds it inside a word only
    cases = [("milk", _served(todays, built), english),                                  # no piece for the letters
             ("חלב", _served(todays, built, failing=["search/pieces.json"]), hebrew),       # the list of pieces fails
             ("חלב", _served(todays, built, failing=["search/05d7.json"]), hebrew)]         # the piece fails
    for typed, responses, expected in cases:
        html = _search([typed], responses)["html"]
        assert _listed_codes(html) == expected, typed
        assert FAILED not in html and NOTHING not in html, typed


def test_offline_shows_the_failure_message():
    covered, todays, built = _small_index()
    everything = [*todays, *built]
    offline = _search(["חלב"], _served(rejecting=everything))
    assert FAILED in offline["html"] and NOTHING not in offline["html"]
    assert MANIFEST in [r["url"] for r in offline["requests"]]          # the word step ran, and read no manifest either
    # The letters have no piece, and the manifest cannot be read.
    for broken in ({"failing": [MANIFEST]}, {"rejecting": [MANIFEST]}):
        html = _search(["milk"], _served(todays, built, **broken))["html"]
        assert FAILED in html and NOTHING not in html
    # Today's piece failed and the word index has nothing: what today's search would have found is not known.
    html = _search(["חלבון"], _served(todays, built, failing=["search/05d7.json"]))["html"]
    assert FAILED in html and NOTHING not in html
    # Everything read, and nothing found: nothing found.
    for typed in ("milkshake", "חלבון", "xq"):
        html = _search([typed], _served(todays, built))["html"]
        assert NOTHING in html and FAILED not in html, typed


def test_a_search_with_fewer_than_50_today_reads_the_word_index():
    """No address field: a search whose list today holds fewer than 50 reads the manifest and the node's file, asked
    for beside today's piece (q70), and shows the word index's matches with today's. The address changes nothing: the
    old switch, on or off, reads the same."""
    covered, todays, built = _small_index()
    today = today_lookup(todays.get, "חלב")
    expected = _python(built, "חלב", today)
    assert 0 < len(today) < len(expected["shown"]) and len(expected["read"]) == 2
    for search in ("", "?words=on", "?words=off", "?words=ON"):
        page = _search(["חלב"], _served(todays, built), search)
        assert [r["url"] for r in page["requests"]] == ["search/pieces.json", MANIFEST, "search/05d7.json",
                                                        *expected["read"][1:]]
        assert _listed_codes(page["html"]) == expected["shown"], search


def test_a_start_s_stored_50_puts_the_thing_itself_first_as_python_has_it():
    built, green = cucumbers()
    expected = _python(built, "cucumber", [])
    assert expected["shown"][:5] == green
    assert _words(built, [["cucumber", []]]) == [expected]


def test_a_word_in_y_finds_the_plural_in_ies_as_python_does():
    """And the page shows a product found only so with its English name, as any other the model's name found."""
    covered, built = berries()
    found = _words(built, [[query, []] for query in BERRY_SEARCHES])
    assert found == [_python(built, query, []) for query in BERRY_SEARCHES]
    assert [answer["shown"] for answer in found] == list(BERRY_SEARCHES.values())
    html = _search(["strawberry"], _served(pieces(covered), built))["html"]
    assert _rows(html) == {FRUIT: _row(FRUIT, "תותים קפואים", "Strawberries 500 g"),
                           JAM: _row(JAM, "ריבת תות", "Strawberry jam")}


def test_todays_own_list_puts_the_thing_itself_first_as_python_has_it():
    built, today = full_today()
    expected = _python(built, "milk", today)
    assert expected["read"] == [] and expected["shown"] != [item[0] for item in today]
    assert _words(built, [["milk", today]]) == [expected]


def test_a_search_with_50_today_reads_no_word_file():
    covered, todays, built = _milk_index()
    today = today_lookup(todays.get, "שוקו")
    assert len(today) == 50
    page = _search(["שוקו"], _served(todays, built))
    [first] = _first_keys([[json.loads(built[MANIFEST]), "שוקו"]])   # asked for early and never read (q70)
    assert [r["url"] for r in page["requests"] if r["url"].startswith("search/w/")] == [MANIFEST, first]
    ranked = sorted(map(as_word_entry, today), key=lambda item: order_key("שוקו", item))
    assert _listed_codes(page["html"]) == [item[0] for item in ranked] == _python(built, "שוקו", today)["shown"]
    for broken in ({"failing": [MANIFEST, first]}, {"failing": [first]}, {"rejecting": [first]}):
        assert page["html"] == _search(["שוקו"], _served(todays, built, **broken))["html"], broken


def test_a_manifest_or_word_file_of_another_shape_shows_todays_list():
    """The Phase 1 review's wrong shapes (`test_wordindex.wrong_shapes`): a manifest of version 1 without nodes, a node
    whose value is null, a null in a part, `"v": true` (which Python's `True == 1` read as version 1) and the rest of
    their kinds each read as missing, so the search shows today's list ranked, never an error (the harness exits 1 on a
    throw), in the script as in Python."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    for what, query, key, value in wrong_shapes(built):
        broken = {**built, key: json.dumps(value, ensure_ascii=False).encode()}
        ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key(query, item))]
        read = [MANIFEST] if key == MANIFEST else [MANIFEST, key]
        expected = {"shown": ranked, "flagged": False, "read": read}
        assert _python(broken, query, today) == expected, what
        assert _words(broken, [[query, today]]) == [expected], what
    # On a page: a node whose value is null, today's list ranked, no failure line.
    covered, todays, built = _small_index()
    manifest = json.loads(built[MANIFEST])
    assert manifest["nodes"]["חל"]
    broken = {**built, MANIFEST: json.dumps({**manifest, "nodes": {**manifest["nodes"], "חל": None}}).encode()}
    today = today_lookup(todays.get, "חלב")
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("חלב", item))]
    html = _search(["חלב"], _served(todays, broken))["html"]
    assert len(ranked) == 2 and _listed_codes(html) == ranked and FAILED not in html


@pytest.mark.parametrize("value", [[1, 2, 0], [1, -1, 0], [1, 4294967296, 0]])
def test_a_node_with_more_parts_than_products_reads_as_missing(value):
    """The search that ends on the bad node, where its parts would be read: today's list ranked, not flagged, the
    manifest the one key read, in the script as in Python. As many parts as products is still a node."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    today_entries = _today_entries(covered)
    today = [today_entries["7290000000000"], today_entries["7290000000001"]]
    manifest = json.loads(built[MANIFEST])
    nodes = {**manifest["nodes"], "חל": value}
    broken = {**built, MANIFEST: json.dumps({**manifest, "nodes": nodes}, ensure_ascii=False).encode()}
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("חל", item))]
    assert _words(broken, [["חל", today]]) == [{"shown": ranked, "flagged": False, "read": [MANIFEST]}]
    assert _run("pickNode", [[{"nodes": {"חל": [2, 2, 1]}}, ["חל"]]]) == [
        {"kind": "whole", "prefix": "חל", "count": 2, "parts": 2}]


def test_whole_numbers_written_with_a_point_read_alike():
    """A manifest and a leaf whose whole numbers are written with a point (1.0): the script's JSON.parse reads them
    whole, and Python reads them so too, so both search as with the build's own."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    written = pointed(built)
    today = [_today_entries(covered)["7290000000000"]]
    calls = [[query, today] for query in ("חלב", "חלב 17", "10")]
    expected = [_python(built, query, today) for query, today in calls]
    assert [_python(written, query, today) for query, today in calls] == expected
    assert _words(written, calls) == expected


def test_a_word_file_that_parses_but_is_not_a_list_shows_todays_list():
    """A word file that is JSON but no list (an object, a number, a string, true: another layout's file, or an error
    answer in JSON) gives today's list ranked, in the script as in Python, and never throws (Review Focus 2; the Phase 1
    review's F3)."""
    covered, todays, built = _milk_index()
    today = today_lookup(todays.get, "חלב")
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("חלב", item))]
    for odd in ({"entries": []}, 5, "חלב טרי", True):
        for part in (0, 1):
            broken = {**built, node_key("חלב", part): json.dumps(odd, ensure_ascii=False).encode()}
            expected = _python(broken, "חלב", today)
            assert (expected["shown"], expected["flagged"]) == (ranked, False)
            assert expected["read"][-1] == node_key("חלב", part)                 # the odd part, read last
            assert _words(broken, [["חלב", today]]) == [expected], (odd, part)   # the harness exits 1 on a throw


def test_a_word_that_names_an_inherited_property_is_no_node():
    """The manifest's nodes are its own keys only: a search word such as "constructor" or "__proto__", whose every
    shorter start is a big node, ends on no node, as in Python, never on what every JavaScript object inherits (the Phase
    1 review's F3)."""
    nodes = {word[:end]: [500, 3, 0] for word in ("constructor", "__proto__") for end in range(2, len(word))}
    manifest = {"v": 1, "nodes": nodes}
    calls = [["constructor"], ["__proto__"], ["co", "constructor"], ["constructo"]]
    expected = [pick(manifest, words) for words in calls]
    assert expected == [None, None, None, Node("start", "constructo", 500, 3)]
    assert _run("pickNode", [[manifest, words] for words in calls]) == [
        None if node is None else asdict(node) for node in expected]   # the harness exits 1 on a throw


def test_a_missing_word_file_shows_todays_list():
    covered, todays, built = _milk_index()
    nodes = json.loads(built[MANIFEST])["nodes"]
    assert nodes["חלב"][1] > 1                                        # a big node, in parts
    today = today_lookup(todays.get, "חלב")
    assert len(today) == 3
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("חלב", item))]
    for part in (0, 1):
        failing = node_key("חלב", part)
        assert [item[0] for item in lookup({**built, failing: None}.get, "חלב", today).shown] == ranked
        page = _search(["חלב"], _served(todays, built, failing=[failing]))
        assert _listed_codes(page["html"]) == ranked
        assert FAILED not in page["html"] and NOTHING not in page["html"]
        asked = [r["url"] for r in page["requests"] if r["url"].startswith("search/w/")]
        assert list(dict.fromkeys(asked)) == [   # the parts before it, then it (a part that fails early may be asked
            MANIFEST, *(node_key("חלב", number) for number in range(part + 1))]   # again: q70)


CAPPED = "<p>Showing up to 50 names. Type more of the name to narrow them.</p>"
FLAGGED_50 = "<p>Showing the first 50. There may be more: type more of the name to narrow them.</p>"
FLAGGED_NONE = "<p>Nothing found yet. Type more of the name to find matches.</p>"
NOTHING_LINE = "<p>Nothing found. Try fewer letters, or browse by first letter.</p>"


def _flag_index():
    """60 "שוקולד מריר <n>", 70 "חלבון מי <n>" and 5 "שוקולד חלבון <n>": "שוקו", "חלבו" and "מרי" are only starts,
    each of more than 50 products, and "מריר" a whole token. Today's pieces and the word index cut at 2,000 bytes."""
    covered = _catalogue(*(_item(f"72900001{number:05d}", {"ramilevy": f"שוקולד מריר {number}"}) for number in range(60)),
                         *(_item(f"72900002{number:05d}", {"osherad": f"חלבון מי {number}"}) for number in range(70)),
                         *(_item(f"72900003{number:05d}", {"ramilevy": f"שוקולד חלבון {number}"}) for number in range(5)))
    return covered, pieces(covered), dict(files(covered, None, 2000))


def _ends(html, todays, built, typed):
    """The search's list as the Python twin gives it, and whether it is flagged; the page's rows must be that list."""
    found = lookup(built.get, typed, today_lookup(todays.get, typed))
    assert _listed_codes(html) == [item[0] for item in found.shown], typed
    return len(found.shown), found.flagged


def test_the_flagged_list_says_so():
    """The owner's words (4 December 2026) for a list flagged because the index keeps only the first 50 of a common
    start: 50 shown end with one line, "Showing the first 50. There may be more: ...", in place of the cap's line and
    the flagged line; none shown is "Nothing found yet. ...", not "Nothing found." and the flagged line; 1 to 49 shown
    end with the flagged line, as before. Unflagged, 50 end with the cap's line and none is "Nothing found. ..."."""
    covered, todays, built = _milk_index()
    html = _search(["שוקו שוק"], _served(todays, built))["html"]                   # flagged, 50
    assert _ends(html, todays, built, "שוקו שוק") == (50, True)
    assert html.endswith("</ul>" + FLAGGED_50) and html.count("<p>") == 1
    html = _search(["שוקו"], _served(todays, built))["html"]                       # one word: never flagged
    assert _ends(html, todays, built, "שוקו") == (50, False)
    assert html.endswith("</ul>" + CAPPED) and html.count("<p>") == 1
    covered, todays, built = _flag_index()
    html = _search(["שוקו חלבו"], _served(todays, built))["html"]                  # flagged, 5
    assert _ends(html, todays, built, "שוקו חלבו") == (5, True)
    assert html.endswith("</ul>" + FLAGGED) and html.count("<p>") == 1
    html = _search(["מרי חלבו"], _served(todays, built))["html"]                   # flagged, none
    assert _ends(html, todays, built, "מרי חלבו") == (0, True)
    assert html == FLAGGED_NONE
    html = _search(["מריר חלבו"], _served(todays, built))["html"]                  # a whole token: not flagged, none
    assert _ends(html, todays, built, "מריר חלבו") == (0, False)
    assert html == NOTHING_LINE
    for typed in ("חלב שוק", "שוקו"):
        assert FLAGGED not in _search([typed], _served(*_milk_index()[1:]))["html"], typed


def test_the_measure_line_never_shows():
    """Phase 1's measure line ("Word index: 3 files read (5 KB), 12 ms.") is gone, the old switch in the address or not,
    on a search that reads word files and on one that reads the manifest alone."""
    covered, todays, built = _milk_index()
    for search in ("", "?words=on"):
        for typed in ("חלב", "xq"):
            page = _search([typed], _served(todays, built), search)
            assert MANIFEST in [r["url"] for r in page["requests"]], (search, typed)
            assert "Word index" not in page["html"] and "measure" not in page["html"], (search, typed)


# the files a search asks for at once (q70): the word index's first file beside today's lookup, and the list of pieces
# and the word index's manifest on the search box's first focus. Measured on the live site (2026-12-06): a file not yet
# at the CDN's edge took 180 to 413 ms, and a new word's second letter waited for two such files in a row (742 and
# 775 ms); what is on screen stays as it was, only when each file is asked for changes.

def _first_keys(calls):
    """The script's `firstWordKey` for each [manifest, query]."""
    return _run("firstWordKey", calls)


def _late(responses, key, delay=30):
    """`responses` with the answer at `key` held back `delay` ms: a file not yet at the CDN's edge."""
    return {**responses, key: {**responses[key], "delay": delay}}


def _from_store(responses):
    """`responses` as a store page asks for them, one folder down from the site's root."""
    return {f"../{key}": answer for key, answer in responses.items()}


def _before_answer(page, early, late):
    """Whether `early` was asked for before `late` was answered: before `late` was asked for, or while it was
    unanswered (each the first request of its url)."""
    urls = [r["url"] for r in page["requests"]]
    return urls.index(early) < urls.index(late) or late in page["waiting"][urls.index(early)]


def test_the_early_word_file_is_the_one_the_search_reads_first():
    """`firstWordKey` names the word file `wordsFor` reads first (the second key it reads, after the manifest), or null
    where it reads none, for every search of the built indexes with no list today: a leaf, a node's part 0, and none
    (a word of one character, a word the index has no node for), the query as typed (capitals, final letters)."""
    covered = registry(400, "q50-a")
    extra = extras(covered, "q50-a")
    entries = [entry(item, extra.get(code)) for code, item in covered.items()]
    _, _, milk = _milk_index()
    builds = [(dict(files(covered, extra, 600)), _searches(covered, extra, entries)),
              (milk, ["חלב", "חלב שוק", "שוקו", "שוקו שוק", "חל", "ח ל", "xq", '"חלב', "שוקולד חלבם"])]
    kinds = set()
    for built, queries in builds:
        read = _words(built, [[query, []] for query in queries])
        expected = [found["read"][1] if len(found["read"]) > 1 else None for found in read]
        assert _first_keys([[json.loads(built[MANIFEST]), query] for query in queries]) == expected
        kinds.update("none" if key is None else "part 0" if key.endswith(".0.json") else "leaf" for key in expected)
    assert kinds == {"none", "leaf", "part 0"}


def test_no_early_word_file_where_the_search_reads_none():
    """Null wherever `wordsFor` reads no word file for a reason known before today's list: a manifest of another
    version or shape (each of `wrong_shapes`' manifests, and JSON that is no object), no word of two characters, no
    node, a node of parts below zero. A list of 50 today is not known then: the file is named, and asked for unread
    (`test_a_search_with_50_today_reads_no_word_file`)."""
    covered = _milk_and_chocolate(120)
    built = dict(files(covered, None, 2000))
    manifest = json.loads(built[MANIFEST])
    cases = [(value, query) for what, query, key, value in wrong_shapes(built) if key == MANIFEST]
    cases += [(other, "חלב") for other in (None, [], [manifest], 1, "חלב", True, {**manifest, "v": 2},
                                           {**manifest, "v": "1"}, {"nodes": manifest["nodes"]})]
    cases += [(manifest, query) for query in ("ח", "ח ל", "2 מ", "", "  ", "xq", "חלב xq")]
    cases += [({"v": 1, "nodes": {"חל": [5, -1, 1]}}, "חל")]   # parts below zero: no node, so no file
    assert len(cases) == 32
    for value, query in cases:
        broken = {**built, MANIFEST: json.dumps(value, ensure_ascii=False).encode()}
        assert _python(broken, query, [])["read"] in ([], [MANIFEST]), (value, query)
        assert _words(broken, [[query, []]])[0]["read"] in ([], [MANIFEST]), (value, query)
    assert _first_keys([[value, query] for value, query in cases]) == [None] * len(cases)
    [held] = _words(built, [["חלב", []]])                       # the same manifest, a word it holds
    assert len(held["read"]) > 1 and _first_keys([[manifest, "חלב"]]) == [held["read"][1]]


def test_the_search_box_asks_for_the_index_lists_on_its_first_focus():
    """On its first focus, before a key is typed, the box asks for the list of pieces and the word index's manifest,
    from the site's root; never again on a later focus, though the first answers failed; and a search then finds both
    kept, asking for neither again."""
    lists = {"search/pieces.json": {"status": 200, "body": []}, MANIFEST: NO_WORDS}
    found = _run("page", {"focus": 1, "responses": lists})
    assert found["requests"] == [{"url": "search/pieces.json", "method": "GET"}, {"url": MANIFEST, "method": "GET"}]
    assert found["html"] == ""
    store = _site(_store_page("osherad"), focus=1,
                  responses={"../search/pieces.json": {"status": 200, "body": []}, f"../{MANIFEST}": NO_WORDS})
    assert [r["url"] for r in store["requests"]] == ["../search/pieces.json", f"../{MANIFEST}"]
    failed = {"search/pieces.json": {"status": 500}, MANIFEST: {"status": 500}}
    failing = _run("page", {"focus": 3, "responses": failed})
    assert [r["url"] for r in failing["requests"]] == ["search/pieces.json", MANIFEST]
    covered, todays, built = _small_index()
    typed = _run("page", {"focus": 1, "inputs": [{"value": "חלב"}], "responses": _served(todays, built)})
    urls = [r["url"] for r in typed["requests"]]
    assert urls[:2] == ["search/pieces.json", MANIFEST] and len(urls) == len(set(urls))   # each file once
    assert typed["html"] == _search(["חלב"], _served(todays, built))["html"]


def test_the_word_file_is_asked_for_while_todays_piece_is_on_its_way():
    """A search asks for the word index's first file as soon as the manifest is in, while today's piece is still on
    its way, so the two misses at the CDN overlap; each file once, the parts after the first only once today's list is
    in, and the list on screen the same as with no wait."""
    covered, todays, built = _small_index()
    expected = _python(built, "חלב", today_lookup(todays.get, "חלב"))
    first = expected["read"][1]
    page = _search(["חלב"], _late(_served(todays, built), "search/05d7.json"))
    urls = [r["url"] for r in page["requests"]]
    assert sorted(urls) == sorted(["search/pieces.json", "search/05d7.json", *expected["read"]])   # each once
    assert _before_answer(page, first, "search/05d7.json")
    assert _listed_codes(page["html"]) == expected["shown"]
    page = _search(["חלב"], _late(_served(todays, built), MANIFEST))   # the manifest late: the piece never waits on it
    assert _before_answer(page, "search/05d7.json", MANIFEST)
    assert _listed_codes(page["html"]) == expected["shown"]
    covered, todays, built = _milk_index()                            # a node in parts: part 0 alone early
    expected = _python(built, "חלב", today_lookup(todays.get, "חלב"))
    later = expected["read"][2:]
    assert expected["read"][1] == node_key("חלב", 0) and later
    page = _search(["חלב"], _late(_served(todays, built), "search/05d7.json"))
    urls = [r["url"] for r in page["requests"]]
    assert sorted(urls) == sorted(["search/pieces.json", "search/05d7.json", *expected["read"]])
    assert _before_answer(page, node_key("חלב", 0), "search/05d7.json")
    assert not any(_before_answer(page, key, "search/05d7.json") for key in later)
    assert _listed_codes(page["html"]) == expected["shown"]


def test_an_early_word_file_that_fails_changes_nothing_on_screen():
    """The early file failing (an error answer, or none) is dropped from the keep and asked for once more by the word
    step, which then fails as before: today's list, or the failure line when today's is empty. A manifest that fails
    early is asked for again by the word step in the same way, and no failure stops the script (the harness exits 1 on a
    rejection left unhandled)."""
    covered, todays, built = _small_index()
    today = today_lookup(todays.get, "חלב")
    first = _python(built, "חלב", today)["read"][1]
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("חלב", item))]
    assert _python({**built, first: None}, "חלב", today)["shown"] == ranked
    milk = _python(built, "milk", [])["read"][1]
    for broken in ("failing", "rejecting"):
        page = _search(["חלב"], _late(_served(todays, built, **{broken: [first]}), "search/05d7.json"))
        urls = [r["url"] for r in page["requests"]]
        assert _listed_codes(page["html"]) == ranked and FAILED not in page["html"], broken
        assert urls.count(first) == 2 and urls.count(MANIFEST) == 1, broken   # early, then the word step's own
        html = _search(["milk"], _served(todays, built, **{broken: [milk]}))["html"]
        assert FAILED in html and NOTHING not in html, broken
        page = _search(["חלב"], _late(_served(todays, built, **{broken: [MANIFEST]}), "search/05d7.json"))
        assert [r["url"] for r in page["requests"]].count(MANIFEST) == 2, broken
        assert _listed_codes(page["html"]) == ranked and FAILED not in page["html"], broken


def test_a_letter_whose_piece_is_in_asks_for_no_early_file():
    """The early start runs only while today's lookup waits on the network (fix round 1): once the list of pieces and
    the query's piece are in, the word step asks for its own file at once, and an early start would only add a file
    that a list of 50 never reads. So with 50 today, "שוקו" after "שוק" (the same piece, in) asks for nothing at all,
    at the site's root and from a store page."""
    covered, todays, built = _milk_index()
    today = today_lookup(todays.get, "שוקו")
    assert len(today_lookup(todays.get, "שוק")) == len(today) == 50
    [first] = _first_keys([[json.loads(built[MANIFEST]), "שוקו"]])
    ranked = [item[0] for item in sorted(map(as_word_entry, today), key=lambda item: order_key("שוקו", item))]

    def at_store(typed, responses):
        return _site(_store_page("osherad"), inputs=[{"value": value} for value in typed], responses=responses)

    for opened, responses in ((_search, _served(todays, built)), (at_store, _from_store(_served(todays, built)))):
        one, two = opened(["שוק"], responses), opened(["שוק", "שוקו"], responses)
        assert two["requests"] == one["requests"]
        assert first not in [r["url"].removeprefix("../") for r in one["requests"]]   # what an early start would add
        assert re.findall(r'<li><a href="(?:\.\./)?p/([^"]+)\.html">', two["html"]) == ranked


def test_a_search_of_one_letter_words_asks_for_no_manifest():
    """A query with no word of two characters reads no word file, so nothing of the word index is asked for early."""
    covered, todays, built = _small_index()
    page = _search(["ח ל"], _served(todays, built))
    assert [r["url"] for r in page["requests"]] == ["search/pieces.json", "search/05d7.json"]
    assert page["html"] == NOTHING_LINE


def test_a_new_piece_still_brings_the_word_file_early():
    """With the list of pieces in, from the box's focus, a letter whose piece is not in still asks for the word index's
    first file before that piece is answered: a piece never asked for, one asked for by the key before and still on
    its way, and one whose answer failed on the key before (dropped from the keep, so asked for again)."""
    covered, todays, built = _milk_index()
    manifest = json.loads(built[MANIFEST])
    first, before = _first_keys([[manifest, "חלב"], [manifest, "חל"]])
    assert first == node_key("חלב", 0) and before not in (None, first)
    late = _late(_served(todays, built), "search/05d7.json", 200)   # past the turn of the event loop "asked" waits
    expected = _python(built, "חלב", today_lookup(todays.get, "חלב"))
    for typed in ([{"value": "חלב"}], [{"value": "חל", "wait": "asked"}, {"value": "חלב"}]):
        page = _run("page", {"focus": 1, "inputs": typed, "responses": late})
        urls = [r["url"] for r in page["requests"]]
        assert urls[:2] == ["search/pieces.json", MANIFEST] and len(urls) == len(set(urls)), typed
        assert _before_answer(page, first, "search/05d7.json"), typed
        assert _listed_codes(page["html"]) == expected["shown"], typed
    failed_once = {**late, "search/05d7.json": [{"status": 500}, late["search/05d7.json"]]}
    page = _run("page", {"focus": 1, "inputs": [{"value": "חל"}, {"value": "חלב"}], "responses": failed_once})
    urls = [r["url"] for r in page["requests"]]
    again = len(urls) - 1 - urls[::-1].index("search/05d7.json")   # the piece's second request, after its failure
    assert urls.count("search/05d7.json") == 2
    assert urls.index(first) < again or "search/05d7.json" in page["waiting"][urls.index(first)]
    assert _listed_codes(page["html"]) == expected["shown"]


def test_the_early_word_file_on_a_store_page_asks_from_the_root():
    """A store page's search box is one folder down: the early manifest and word file are asked for from the site's
    root, each once, and the word file before the late piece is answered."""
    covered, todays, built = _small_index()
    expected = _python(built, "חלב", today_lookup(todays.get, "חלב"))
    responses = _from_store(_late(_served(todays, built), "search/05d7.json"))
    page = _site(_store_page("osherad"), inputs=[{"value": "חלב"}], responses=responses)
    urls = [r["url"] for r in page["requests"]]
    assert sorted(urls) == sorted(f"../{key}" for key in ["search/pieces.json", "search/05d7.json", *expected["read"]])
    assert _before_answer(page, f"../{expected['read'][1]}", "../search/05d7.json")
    assert re.findall(r'<li><a href="\.\./p/([^"]+)\.html">', page["html"]) == expected["shown"]


def test_a_rejection_the_script_leaves_unhandled_fails_the_page_op(tmp_path):
    """The harness hands the script a promise of its own for each request, so a request the script leaves rejected with
    no handler fails the op (exit 1), as Node fails any script that does. Shown with a stand-in for search.js beside a
    copy of the harness: its box's focus asks for a file no answer is set for, bare, then with a handler."""
    harness = tmp_path / "tests" / "search_harness.js"
    script = tmp_path / "src" / "shopper" / "static" / "search.js"
    harness.parent.mkdir(parents=True)
    script.parent.mkdir(parents=True)
    harness.write_bytes((ROOT / "tests" / "search_harness.js").read_bytes())
    asked = {}
    for ending in ("", ".catch(() => {})"):
        script.write_text('"use strict";\nif (typeof document !== "undefined") {\n  document.getElementById("q")'
                          '.addEventListener("focus", () => { fetch("unanswered.json")' + ending + '; });\n}\n')
        asked[ending] = subprocess.run(["node", "tests/search_harness.js", "page"], input=json.dumps({"focus": 1}),
                                       capture_output=True, text=True, cwd=tmp_path, timeout=60)
    assert asked[".catch(() => {})"].returncode == 0, asked[".catch(() => {})"].stderr
    assert asked[""].returncode == 1 and "no answer set for unanswered.json" in asked[""].stderr


def test_a_scanner_failure_under_the_search_box_brings_the_index_lists():
    """The script's own focus() fires the box's focus listeners, as in a browser (the fake's focus() does, and not on an
    element that has the focus already): a scanner that cannot start hands the focus to the search box, whose first
    focus asks for the list of pieces and the manifest. A second failure finds the box with the focus already, so nothing
    more is asked (that a later focus asks nothing is held by test_the_search_box_asks_for_the_index_lists_on_its_first_focus).
    On a page with no search box the scan button takes the focus, and nothing is asked for."""
    lists = {"../search/pieces.json": {"status": 200, "body": []}, f"../{MANIFEST}": NO_WORDS}
    for taps, loads in ((1, [False]), (2, [False, False])):
        found = _scan("store", taps=taps, scanner={"loads": loads}, responses=lists)
        assert [r["url"] for r in found["requests"]] == ["../search/pieces.json", f"../{MANIFEST}"], taps
        assert (found["focused"], found["html"]) == ("q", _failure_line(SCAN_FAILED, "store")), taps
    found = _scan("store", taps=1, scanner={"does": [[{"failed": NO_CAMERA}]]}, responses=lists)
    assert [r["url"] for r in found["requests"]] == ["../search/pieces.json", f"../{MANIFEST}"]
    found = _scan("root", taps=1, scanner={"loads": [False]},
                  responses={"search/pieces.json": {"status": 200, "body": []}, MANIFEST: NO_WORDS})
    assert ([r["url"] for r in found["requests"]], found["focused"]) == (["search/pieces.json", MANIFEST], "q")
    found = _scan("product", taps=1, scanner={"loads": [False]})
    assert (found["requests"], found["focused"]) == ([], "button")


def test_a_list_of_pieces_of_another_shape_answers_as_before():
    """A list of pieces that is JSON but no list, which pieceFor cannot read, fails today's lookup at once, as before:
    the early start's check, reading the same list on the next key, never stops the search, and the word step answers
    alone, with no failure line."""
    covered, todays, built = _small_index()
    responses = {**_served(todays, built), "search/pieces.json": {"status": 200, "body": {"05d7": 1}}}
    html = _search(["חל", "חלב"], responses)["html"]
    assert _listed_codes(html) == _python(built, "חלב", [])["shown"] and FAILED not in html


# The model's English name in the results (q50, the product-names plan's Task 18 and its ruling T18-R5)

ROW = re.compile(r'<li><a href="p/([^"]+)\.html">.*?</li>')


def _rows(html):
    """Each result's row, by barcode."""
    return {found.group(1): found.group(0) for found in ROW.finditer(html)}


def _row(code, title, english=None):
    """A result's row as the script writes it: the chain's name in its span inside the link, then, for a matched
    English name, its line, still inside the link: the name in the model's span and nothing after it; then the
    barcode."""
    line = "" if english is None else f'<span class="english">{MODEL_SPAN.format(english)}</span>'
    return (f'<li><a href="p/{code}.html"><span class="as-listed" lang="he" dir="rtl">{title}</span>{line}</a> '
            f"<small>{code}</small></li>")


def test_a_matched_english_name_shows_under_the_chain_s():
    """T18-R5: a result whose English name (its word entry's third field, the name as its page shows it) holds every
    word of the search, each the start of one of its words (`tokensOf`, `startsOne`), shows it under the chain's name
    inside the result's link, so the row stays one tap: in the model's span, escaped, alone (the owner, 2026-12-22: who
    translated it is said once, under the search box). A match through the Hebrew names, or a search with a word the
    English name lacks, shows none, though the product has one."""
    covered, todays, built = _small_index()
    milk = _rows(_search(["milk"], _served(todays, built))["html"])
    assert milk == {"7290000000031": _row("7290000000031", "חלב תנובה 3%", "Tnuva milk 3%"),
                    "7290000000048": _row("7290000000048", "משקה חלב", "Milk drink"),
                    "7290000000055": _row("7290000000055", "שוקו בשקית", "Chocolate milk")}
    assert _rows(_search(["Tnu MIL"], _served(todays, built))["html"]) == {   # each word starts one of its words
        "7290000000031": _row("7290000000031", "חלב תנובה 3%", "Tnuva milk 3%")}
    for typed in ("חלב", "milk טרי"):                     # a Hebrew match; a word only its Hebrew name holds
        rows = _rows(_search([typed], _served(todays, built))["html"])
        assert "7290000000031" in rows and 'class="english"' not in "".join(rows.values()), typed
    # A word found inside one of the English name's words, not at its start, shows none; the words' starts show it.
    latin = _item("7290000000109", {"ramilevy": "Milk fresh"})
    inside = _served(pieces(_catalogue(latin)), dict(files(_catalogue(latin), {
        latin.code: Extra("Buttermilk fresh", ("Buttermilk fresh",))})))
    assert _rows(_search(["milk"], inside)["html"]) == {latin.code: _row(latin.code, "Milk fresh")}
    assert _rows(_search(["fresh butter"], inside)["html"]) == {
        latin.code: _row(latin.code, "Milk fresh", "Buttermilk fresh")}
    # Escaped: a name that looks like markup shows as text, and a "$&" as written (no replace() pattern).
    odd = _item("7290000000093", {"ramilevy": "חלב ביתי"})
    built = dict(files(_catalogue(odd), {odd.code: Extra('<b>Milk</b> & "co" $&', ('<b>Milk</b> & "co" $&',))}))
    html = _search(["milk"], _served(pieces(_catalogue(odd)), built))["html"]
    escaped = "&lt;b&gt;Milk&lt;/b&gt; &amp; &quot;co&quot; $&amp;"
    assert _rows(html) == {odd.code: _row(odd.code, "חלב ביתי", escaped)}
    assert "<b>" not in html


def test_a_product_shown_from_today_s_entry_shows_no_english_line():
    """A today's entry holds the chain's normalised title third, a Hebrew name, never an English one: every entry the
    list shows is in the word layout (Task 1's `Found.shown`), a today's entry with "" there, so a product shown from
    its today's entry shows no English line. With today's list full no word file is read, and no title shows as an
    English name; and a product today's list holds that the word files read do not (word files of an earlier build,
    which lack a product new today) shows none, beside a word file's product that shows its own."""
    covered, todays, built = _milk_index()
    html = _search(["שוקו"], _served(todays, built))["html"]
    assert len(_listed_codes(html)) == 50
    assert 'class="english"' not in html and "by-ai" not in html
    fresh = _item("7290000000079", {"ramilevy": "Milk fresh"})       # a chain's name in Latin letters, new today
    tnuva = _item("7290000000086", {"ramilevy": "חלב תנובה"})
    earlier = dict(files(_catalogue(tnuva), {tnuva.code: Extra("Tnuva milk", ("Tnuva milk",))}))
    html = _search(["milk"], _served(pieces(_catalogue(fresh, tnuva)), earlier))["html"]
    assert _rows(html) == {fresh.code: _row(fresh.code, "Milk fresh"),
                           tnuva.code: _row(tnuva.code, "חלב תנובה", "Tnuva milk")}


def test_the_script_s_english_span_is_the_site_s():
    """The script's copy of the span an English name stands in, the JSON between its two /*ENGLISH*/ markers, is the
    site's (`shopper.readings.MODEL_SPAN`), as its store names are the columns
    (test_the_scripts_store_names_are_the_columns); it holds no words of its own."""
    script = (ROOT / "src" / "shopper" / "static" / "search.js").read_text(encoding="utf-8")
    parts = script.split("/*ENGLISH*/")
    assert len(parts) == 3, "search.js holds its English span between two /*ENGLISH*/ markers"
    assert json.loads(parts[1]) == {"span": MODEL_SPAN}
