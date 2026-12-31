"""Check a built shopper site before any upload (docs/shopper-site.md, "Checks before upload", Call 11 and the anti-goal
"a page that looks current but is not", with "Changed after the survey", "Where the key lives"; the plan's Task 20 and
its pre-flights' B5, B2, N3, N4, N7, N8, N9 and N13; docs/store-first.md, "Q2's one script", and the store-first plan's
Task 5).

    PYTHONPATH=src .venv/bin/python -m shopper.check site

How a page is read is the basket check's (`basket.check`): as written (attributes and markup included) and with tags
stripped (the text a reader sees), entities unescaped, whitespace collapsed, curly single quotes straightened and case
ignored, so neither an entity, a tag nor a line break can hide a phrase (`flatten`, `says`). What the check knows of the
day comes from the newest site-day file, `site-days/<day>.json` (ISO dates sort as dates): the day, each column's gate,
each chain's promotions error and every day scored to date. Every `.html` under the folder is checked:

- Each chain's span must hold no markup, `<` or `>`: `CHAIN_SPAN`, which holds every chain-supplied text, escaped, and
  `basket.page.HE_SPAN`, the basket's span for a Hebrew name, in which `basket.html` and `method.html` (the shopper
  site's frame) name each store left out by rule whole, as its chain publishes it, Latin letters and all (Call 11).
  Then it is cut out, so a chain's own words count for no rule below: a product or a store named with a NEVER phrase
  or the word "us" passes, and no phrase a page must carry can come from a chain's text. A span holding markup is
  refused and left in, so what it holds is read as the page's own.
- The model's span (`shopper.readings.MODEL_SPAN`, the English name a product page shows: q50, the product-names
  plan's Task 18 and its ruling T18-R1) is read first, as written, against the model's page rules
  (`shopper.readings.page_problems`: no `<` or `>`, no NEVER phrase as whole words, no "we", "our" or "us"), each
  problem a line naming the file; then it is cut out as a chain's span is, so "Breaded scampi" passes, its words count
  for no rule below and no phrase a page must carry can come from it; one holding markup is left in.
- No NEVER phrase as written or as read, except inside `method.html`'s `<ul id="never-words">`, whose items must be
  NEVER, in order, and which is cut out before the phrases are sought; "we", "our" and "us" never, as whole words in
  the text read.
- The credit line's fixed start (`shopper.words.CREDIT_START`) and "Not shopping advice." in the text read; `noindex`
  as written; and in the page's header the date line of the newest site-day file's day (`date_line`), whatever the rest
  of the page says.
- `<script` only as the site's one script at the page's own depth, `<script src="<up>search.js" defer></script>` with
  `up` "../" for each folder the page is in (`shopper.shell.SCRIPT_TAG`): "search.js" at the root, "../search.js" in
  `p/`, `browse/` and `store/`; any other form, depth or script is refused. No `src` and no `<link>` to another origin
  (a URL with a scheme, "https:" or "data:", or a host, "//").
- `<link` as written only as the site's one stylesheet at the page's own depth, `<link rel="stylesheet"
  href="<up>assets/look.<hash>.css">` (`shopper.assets.STYLESHEET`), exactly once: a second copy of it, any other
  `<link` (another depth or form, another file) or none is refused, but a `<link>` to another origin, refused above,
  is not refused again (docs/site-look.md, "The site check"; the site-look plan's Task 7).
- No inline style: no `<style` as written, and no tag with a `style` attribute.
- The barcode scanner's button (docs/barcode-scanner.md, "What the site check adds"): `index.html`, each store type's
  front page (`store/*.html`) and each product page (`p/*.html`) hold exactly one tag that carries `data-scan`, and as
  written the button's tag at the page's own depth, hidden, `<button data-scan="<up>assets/scan.<hash>.js" hidden>`
  (`shopper.shell.SCAN_TAG`), exactly once: none, a second, one shown (no `hidden`: a browser without the script
  would show a dead button) or one naming the scanner from another depth is refused. No other page holds a tag that
  carries `data-scan`. It is no link: the link rule below reads `href` and `src` alone.
- Every relative `href` and `src` resolves to a file in the build, and one with a fragment to a page that holds that id
  (`method.html#headline-basket`). The exceptions are the record's files, which went up on their own day and are never
  deleted (B5): a link to `forecasts/<d>.csv.gz` resolves when the build's `forecasts/ledger.csv` names day d, and one
  to `scores/<d>.csv.gz` when the newest site-day file lists d as scored (B2: it lists every day scored to date, and
  Lambda's build folder holds only the run day's site-day file). A link from the root ("/...") or out of the folder
  ("../" past it) resolves to nothing the check can see.

Then the front page's link preview card (docs/link-preview.md, "What the site check adds"), read from `index.html`'s
`<meta property>` tags (one missing, or not UTF-8, is the folder's or the page's own rule's):

- Each tag of the design's table (CARD_TAGS) given exactly once; a tag given by `name`, not `property`, is not one.
- `og:url` is the site's address (`shopper.shell.ADDRESS`), and `og:image` the site's address followed by a file the
  build holds under `assets/`: neither a path from the page or the root (an app needs a full address) nor another
  site's. A missing picture is this rule's.
- That file is a PNG by its header (its signature, then the IHDR chunk) of CARD_SIZE, 1200 x 630, and at most CARD_MAX
  bytes (LinkedIn's 5 MB, read as 5,000,000). Only its first 24 bytes are read.
- The card's words (CARD_WORDS: its title, its line and its picture's alt text) hold no "we", "our" or "us": the text
  read holds no attribute, so they are read on their own. A NEVER phrase in them is the page's own rule's, which reads
  the page as written, attributes and all.

Then the shared files, `assets/` (docs/site-look.md, "The shared stylesheet and the font files"; for the barcode
scanner's, docs/barcode-scanner.md, "What the site check adds"):

- `assets/` holds the stylesheet, each `.woff2` file the stylesheet names, the two licences
  (`shopper.assets.LICENCES`), the card's picture (`shopper.assets.CARD_IMAGE`) and the scanner's six files
  (`shopper.assets.SCANNER_FILES`: the library and its `.wasm`, their two licences, the view's stylesheet `scan.css`
  and `scan.js`), and nothing else: any other file there is refused by name (so is a stylesheet, a picture or a
  scanner an earlier build left there; empty `assets/` before building into a used folder), and the stylesheet, a
  licence or a scanner's file missing is named. A font the stylesheet names and `assets/` lacks is the next rule's.
- The stylesheet holds no `@import`, and each `url(` in it names a bare file name, with no scheme, no "/" and no quote
  mark, that ends ".woff2" and is in `assets/`. Both are sought in any case, as CSS reads them, and each name is judged
  once, however often the stylesheet names it. Bytes that are not UTF-8 are read as the replacement character, never
  a crash: the build never writes them, so the next rule names the file.
- The stylesheet, the card's picture, each font the stylesheet names, the library, the `.wasm`, `scan.css` and
  `scan.js` carry in their names the first ten hex digits of their own bytes' SHA-256 (`shopper.assets.hashed`), and
  a refusal gives the name the bytes would give: an upload skips a name the bucket holds, so a name that did not match
  its bytes would never be corrected.
- The built `scan.js` names, between its two `/*FILES*/` marks (`shopper.assets.named_files`), exactly the library,
  the `.wasm` and `scan.css` by their names in `assets/`, as the build writes them; and each name it gives is a file
  in `assets/`. Marks or an object it cannot read are a problem line, never a crash.
- The site's scripts and the view's stylesheet, `search.js`, `scan.js` and `scan.css`, hold no `http:` or `https:`,
  comments included: the library keeps its one outside address, which `scan.js` overrides before the library can use
  it, and these three may hold none. `scan.css` holds no `url(` and no `@import`: the view's stylesheet loads nothing.
  All are sought in any case, and bytes that are not UTF-8 are read as the replacement character, never a crash.

Then by page. Every store type's front page, `store/*.html`, and every `p/*.html` carry every ALWAYS phrase in the text
read; `index.html`, the picker, shows no price and is held to the rest alone. A product page holds at most 60,000 bytes
(`MAX_PAGE`), and in each of its sections of a column (`data-column`): when the column's own gate is closed in the
newest site-day file, F10's sentence naming the column (`no_odds_yet`), and once that is cut out, no odds word
(`ODDS_WORDS`) in the text read, a word from its start, so with its other forms ("forecasts", "chances", "forecasting"),
and the phrase "1 in" whole (N4: "21 in" and "1 inch" hold none); when the column's chain (read from the column, not the
section's `data-chain`) had its promotions unread that day, P10's sentence naming the chain (`unreadable`), on each of
the chain's columns (question M (g): both Carrefour's). A section of a column the site-day file does not name is
refused. A probability on a closed column's page is caught by the product page's tests (`tests/test_product.py`'s
`test_each_column_section_carries_f10_naming_the_column_and_no_probability`, the plan's Task 16), not here: no figure
pattern tells a probability from another percent a page could show (N9). `basket.html` is held to the basket's index
rules (`basket.check.index_problems`, naming basket.html: N3): the basket's ALWAYS phrases, and "Revised on" exactly
when the newest `days/` file is revised. Each search piece, `search/*.json`, holds at most 150,000 bytes (`PIECE_MAX`).
And `index.html`, each store type's front page (`shopper.pages.store_path`, one for each of the nine columns) and the
marker `.shopper-site` are there.

The word index, `search/w/` (`shopper.wordindex`; the product-names plan's call 9). Each file there but the manifest
holds at most `PIECE_MAX`. When the folder holds any file, its manifest, `search/w/manifest.json`, is there, holds at
most its own cap (`MANIFEST_MAX`), and is JSON of version 1 whose nodes are each [count, parts, whole], three whole
numbers, the parts from 0 to the count (`true` is neither 1 nor a whole number here, as in both twins of the lookup);
every file it names (a leaf's file, or each part of a big node) is in the build, the files missing given in one line,
their count and the first. A file the manifest does not name is allowed: a hand build's leftover, harmless since nothing
names it, and every node file when the empty manifest stands in for one over its cap (call 28). Each file under
`search/w/spell/`, a letter's words (q69), which the manifest never names, is a JSON object whose values are whole
numbers of one or more (`true` is none), so an empty one passes. A folder with no file at all is no word index, and no
fault.

A malformed page is a problem line too, never a crash: a page that is not UTF-8, or a link `urlsplit` refuses (a host in
brackets that is no IPv6 address). Exit 0 clean; 1 with problems, one a line on stderr naming the file and the rule; 2
when there is no page to check (`basket.check.main`). `check_site` is imported under its own name beside
`basket.check.check_site` (the first pre-flight's N13).
"""
import html
import json
import posixpath
import re
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from urllib.parse import SplitResult, unquote, urlsplit

from basket.check import INDEX, NOINDEX, NOT_ADVICE, PRONOUNS, NoPages, flatten, index_problems, says, strip_tags
from basket.check import main as check_main
from basket.page import HE_SPAN
from shopper.assets import CARD_IMAGE, FOLDER, LICENCES, SCANNER, SCANNER_FILES, STYLESHEET, hashed, named_files
from shopper.build import LEDGER, MARKER, read_ledger
from shopper.columns import BY_KEY, COLUMNS
from shopper.freeze import scores_site_key, site_key
from shopper.pages import store_path
from shopper.product import CHAIN_SPAN, MAX_PAGE
from shopper.readings import MODEL_SPAN, page_problems
from shopper.search import PIECE_MAX
from shopper.shell import ADDRESS, SCAN_TAG, SCRIPT_TAG
from shopper.words import ALWAYS, CREDIT_START, NEVER, ODDS_WORDS, date_line, no_odds_yet, unreadable
from shopper.wordindex import FOLDER as WORD_FOLDER
from shopper.wordindex import MANIFEST as WORD_MANIFEST
from shopper.wordindex import MANIFEST_MAX, SPELL_FOLDER, node_key
from shopper.wordindex import VERSION as WORD_VERSION

__all__ = ["NoPages", "check_site", "main"]

METHOD, BASKET = "method.html", "basket.html"
PRODUCT = re.compile(r"p/[^/]+\.html")                        # a product page, p/<barcode>.html
STORE = re.compile(r"store/[^/]+\.html")                      # a store type's front page, store/<key>.html
PIECES = "search/*.json"
SITE_DAYS = "site-days/????-??-??.json"
SCRIPT = "<script"
LINK, STYLE_BLOCK = "<link", "<style"
SHEET_TAG = '<link rel="stylesheet" href="{up}' + STYLESHEET + '">'   # the site's one stylesheet, at depth `up`
REQUIRED = (STYLESHEET, *(f"{FOLDER}/{licence}" for licence in LICENCES), *SCANNER_FILES)   # each missing named
IMPORT, FONT = "@import", ".woff2"
URL = re.compile(r"url\(([^)]*)", re.I)                       # each url( to its closing bracket, or to the end
BARE = re.compile(r"""[^:/'"]+""")                             # a bare file name: no scheme, no "/", no quote mark
NOTICES = {"the credit line": CREDIT_START, f'"{NOT_ADVICE}"': NOT_ADVICE}   # every page, in the text read
SPANS = tuple(re.compile("(.*?)".join(map(re.escape, span.split("{}"))), re.S) for span in (CHAIN_SPAN, HE_SPAN))
MARKUP = re.compile("[<>]")
MODEL = re.compile("(.*?)".join(map(re.escape, MODEL_SPAN.split("{}"))), re.S)   # the model's span (q50)
NEVER_LIST = '<ul id="never-words">'                           # method.html's NEVER list (shopper.pages)
LISTED = re.compile(re.escape(NEVER_LIST) + "(.*?)</ul>", re.S)
ITEM = re.compile(r"<li>(.*?)</li>", re.S)
HEADER = re.compile(r"<header\b[^>]*>(.*?)</header>", re.S | re.I)
SECTION = re.compile(r"<section\b([^>]*)>(.*?)</section>", re.S | re.I)
TAG = re.compile(r"<([a-z][a-z0-9-]*)(\s[^>]*)?>", re.I)
ATTRIBUTE = re.compile(r"""([^\s"'<>/=]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")
# The barcode scanner's six files in assets/ (q35), in shopper.assets' order: the library, its .wasm, their two
# licences, the view's stylesheet and scan.js, which names the three it loads, as here, by their names in assets/
SCAN_LIBRARY, SCAN_WASM, _, _, SCAN_STYLE, _ = SCANNER_FILES
SCAN_HASHED = (SCAN_LIBRARY, SCAN_WASM, SCAN_STYLE, SCANNER)                   # the four under hashed names
LOADS = {role: key.removeprefix(f"{FOLDER}/") for role, key in
         (("library", SCAN_LIBRARY), ("wasm", SCAN_WASM), ("style", SCAN_STYLE))}
SEARCH_JS = "search.js"                                        # the site's one script, at its root (shopper.build)
OUTSIDE = re.compile("https?:")                                # an outside address, sought in the text lower-cased
# The front page's link preview card (q45): the design's table, the tags read for the words, and its picture's rules
CARD_TAGS = ("og:type", "og:title", "og:description", "og:url", "og:image", "og:image:alt", "og:image:width",
             "og:image:height")
CARD_WORDS = ("og:title", "og:description", "og:image:alt")
PNG = b"\x89PNG\r\n\x1a\n"                                     # a PNG's signature; its IHDR chunk follows
CARD_SIZE = (1200, 630)
CARD_MAX = 5_000_000                                           # bytes: LinkedIn's 5 MB
# A word from its start, with its other forms ("forecasts"); a phrase whole, so "21 in" and "1 inch" hold no "1 in" (N4)
ODDS = {word: re.compile(rf"\b{re.escape(flatten(word))}" + (r"\b" if " " in word else "")) for word in ODDS_WORDS}


def _attributes(text: str | None) -> dict[str, str]:
    """A tag's attributes by lower-case name, each value unescaped; the first of a name given twice."""
    found: dict[str, str] = {}
    for name, double, single, bare in ATTRIBUTE.findall(text or ""):
        found.setdefault(name.lower(), html.unescape(double or single or bare))
    return found


def _tags(raw: str) -> list[tuple[str, dict[str, str]]]:
    """Every start tag of the page: its lower-case name and its attributes."""
    return [(found.group(1).lower(), _attributes(found.group(2))) for found in TAG.finditer(raw)]


def _split(url: str) -> SplitResult | None:
    """The URL's parts, or None for a text `urlsplit` refuses (a host in brackets that is no IPv6 address)."""
    try:
        return urlsplit(url)
    except ValueError:
        return None


def _elsewhere(found: SplitResult) -> bool:
    """Whether a URL names another origin: it has a scheme ("https:", "data:") or a host ("//")."""
    return bool(found.scheme or found.netloc)


def _cut_spans(raw: str) -> tuple[str, bool]:
    """The page with each chain span (of either kind) that holds no markup cut out (a space in its place), and whether
    a span held markup (left in: what it holds is read as the page's own)."""
    marked = False

    def cut(found: re.Match) -> str:
        nonlocal marked
        if MARKUP.search(found.group(1)):
            marked = True
            return found.group(0)
        return " "

    for span in SPANS:
        raw = span.sub(cut, raw)
    return raw, marked


def _model_problems(written: str) -> list[str]:
    """What each model span holds, as written, against the model's page rules (`shopper.readings.page_problems`), each
    problem once, in the order found."""
    found: list[str] = []
    for span in MODEL.finditer(written):
        found += [problem for problem in page_problems(span.group(1)) if problem not in found]
    return found


def _cut_model(raw: str) -> str:
    """The page with each model span cut out (a space in its place), as a chain's is; one holding markup left in."""
    return MODEL.sub(lambda found: found.group(0) if MARKUP.search(found.group(1)) else " ", raw)


def _never_list(raw: str) -> tuple[str, list[str]]:
    """method.html with its NEVER list cut out, and the list's problems: none when its items are NEVER, in order."""
    found = LISTED.search(raw)
    if found is None:
        return raw, [f"{METHOD}: no never list ({NEVER_LIST})"]
    items = [html.unescape(item).strip() for item in ITEM.findall(found.group(1))]
    cut = raw[:found.start()] + " " + raw[found.end():]
    if tuple(items) == NEVER:
        return cut, []
    missing = [phrase for phrase in NEVER if phrase not in items]
    extra = [item for item in items if item not in NEVER]
    return cut, [f"{METHOD}: the never list is not NEVER, in order (missing {missing}, extra {extra})"]


def _dated(raw: str, line: str) -> bool:
    """Whether the page's header carries the date line `line`."""
    header = HEADER.search(raw)
    return header is not None and says(line, flatten(strip_tags(header.group(1))))


def _sheet_problems(name: str, written: str, tags: list[tuple[str, dict[str, str]]]) -> list[str]:
    """The page's `<link`s and inline style (the module's docstring): one line a fault. A `<link>` to another origin is
    the origin rule's alone; a stylesheet at another depth is another link, not also a missing one."""
    sheet = SHEET_TAG.format(up="../" * name.count("/"))
    pieces = written.split(flatten(sheet))
    linked = len(pieces) - 1
    outside = [found for tag, found in tags if tag == "link"
               and (parts := _split(found.get("href", ""))) is not None and _elsewhere(parts)]
    others = " ".join(pieces).count(LINK) - len(outside)
    problems = []
    if linked > 1:
        problems.append(f"{name}: the stylesheet linked {linked} times")
    if others:
        problems.append(f"{name}: a link other than {sheet}")
    elif not linked:
        problems.append(f"{name}: missing {sheet}")
    if STYLE_BLOCK in written:
        problems.append(f"{name}: a <style> block")
    styled = sorted({tag for tag, found in tags if "style" in found})
    problems += [f"{name}: a style attribute on <{tag}>" for tag in styled]
    return problems


def _scan_problems(name: str, written: str, tags: list[tuple[str, dict[str, str]]]) -> list[str]:
    """The page's scan button (the module's docstring): on a page that holds one, a line when other than one tag
    carries `data-scan`, and a line when the page as written does not hold the button's tag at its depth as often as
    tags carry `data-scan` (each tag the button's, and the tag written nowhere else); on any other page, a line when a
    tag carries `data-scan`."""
    held = sum("data-scan" in found for _, found in tags)
    if not (name == INDEX or STORE.fullmatch(name) or PRODUCT.fullmatch(name)):
        return [f"{name}: a scan button, on a page that holds none"] if held else []
    tag = SCAN_TAG.format(up="../" * name.count("/"))
    problems = [f"{name}: {held} scan buttons, not one"] if held != 1 else []
    if written.count(flatten(tag)) != held:
        problems.append(f"{name}: a scan button other than {tag}")
    return problems


def _section_problems(name: str, attributes: Mapping[str, str], body: str, shown: Mapping) -> list[str]:
    """A product page's section of a column: F10 when the column's gate is closed, P10 when its chain's promotions
    were not read (the module's docstring). The chain is the column's, never the section's `data-chain`, so a markup
    slip cannot skip P10 (the final review's finding 11)."""
    column = attributes["data-column"]
    block = shown["columns"].get(column)
    if block is None:
        return [f"{name}: a section of {column!r}, which the site-day file does not name"]
    chain = BY_KEY[column].slug
    read = flatten(strip_tags(body))
    problems = []
    if not block["gate"]["open"]:
        if not says(no_odds_yet(column), read):
            problems.append(f"{name}: no F10 sentence in the section of {column}, its gate closed")
        rest = read.replace(flatten(no_odds_yet(column)), " ")
        problems += [f"{name}: the odds word {word!r} in the section of {column}, its gate closed"
                     for word, pattern in ODDS.items() if pattern.search(rest)]
    unread = chain in shown["chains"] and shown["chains"][chain]["promotions_error"] is not None
    if unread and not says(unreadable(chain), read):
        problems.append(f"{name}: no P10 sentence in the section of {column}: {chain}'s promotions were not read")
    return problems


def _page(site_dir: Path, name: str, path: Path, day: date | None, shown: Mapping | None,
          line: str) -> tuple[list[str], list[str], set[str]]:
    """The page's own problems (the module's docstring), its links (each `href` and `src` once, in order) and its
    ids; `day` and `shown` the newest site-day file's (None without one), `line` the day's date line."""
    try:
        page_text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [f"{name}: not UTF-8"], [], set()
    model = _model_problems(page_text)
    raw, marked = _cut_spans(_cut_model(page_text))
    problems = [f"{name}: markup inside a chain's span"] if marked else []
    problems += [f"{name}: the model's span: {problem}" for problem in model]
    if name == METHOD:
        raw, listed = _never_list(raw)
        problems += listed
    written, read = flatten(raw), flatten(strip_tags(raw))
    problems += [f"{name}: a never phrase: {phrase!r}" for phrase in NEVER if says(phrase, written, read)]
    problems += [f"{name}: missing {which}" for which, notice in NOTICES.items() if not says(notice, read)]
    if not says(NOINDEX, written):
        problems.append(f"{name}: missing noindex")
    if day is not None and not _dated(raw, line):
        problems.append(f"{name}: no date line of {day.isoformat()} in its header")
    words = sorted({found.group(0).lower() for found in PRONOUNS.finditer(read)})
    problems += [f"{name}: the word {word!r}" for word in words]
    script = SCRIPT_TAG.format(up="../" * name.count("/"))      # the one script, at the page's own depth
    if SCRIPT in written.replace(flatten(script), " "):
        problems.append(f"{name}: a script other than {script}")
    tags = _tags(raw)
    loaded = [found["src"] for _, found in tags if "src" in found]
    loaded += [found["href"] for tag, found in tags if tag == "link" and "href" in found]
    problems += [f"{name}: loads from another origin: {url!r}" for url in loaded
                 if (parts := _split(url)) is not None and _elsewhere(parts)]      # one not a URL: the link rule's
    problems += _sheet_problems(name, written, tags)
    problems += _scan_problems(name, written, tags)
    product = PRODUCT.fullmatch(name) is not None
    if STORE.fullmatch(name) or product:
        problems += [f"{name}: missing an always phrase: {phrase!r}" for phrase in ALWAYS if not says(phrase, read)]
    if product:
        size = path.stat().st_size
        if size > MAX_PAGE:
            problems.append(f"{name}: {size:,} bytes, over the {MAX_PAGE:,} bytes a product page may hold")
        if shown is not None:
            for attributes, body in SECTION.findall(raw):
                found = _attributes(attributes)
                if "data-column" in found:
                    problems += _section_problems(name, found, body, shown)
    if name == BASKET:
        problems += index_problems(site_dir, written, read, BASKET)
    links = [value for _, found in tags for key, value in found.items() if key in ("href", "src")]
    return problems, list(dict.fromkeys(links)), {found["id"] for _, found in tags if "id" in found}


def _newest(site_dir: Path) -> tuple[date | None, dict | None]:
    """The newest site-day file's day and content; (None, None) without one."""
    days = sorted(site_dir.glob(SITE_DAYS))
    if not days:
        return None, None
    newest = days[-1]
    return date.fromisoformat(newest.stem), json.loads(newest.read_text(encoding="utf-8"))


def _records(site_dir: Path, shown: Mapping | None) -> set[str]:
    """The record files a link may name though the build does not hold them (B5): the forecasts file of each day the
    build's ledger names, and the scores file of each day the newest site-day file lists as scored (B2)."""
    ledger = site_dir / LEDGER
    frozen = read_ledger(ledger.read_bytes() if ledger.is_file() else None)
    scored = [] if shown is None else shown["scored_days"]
    return {site_key(day) for day in frozen} | {scores_site_key(date.fromisoformat(day)) for day in scored}


def _link_problem(name: str, url: str, files: set[str], records: set[str], ids: Mapping[str, set[str]]) -> str | None:
    """The problem with a link from the page `name`, or None: a link to another origin is not this rule's; a relative
    one resolves to a file in the build (with a fragment, to a page holding that id) or to a record file (`_records`);
    a text `urlsplit` refuses is no link."""
    link = _split(url)
    if link is None:
        return f"{name}: a link that is not a URL: {url!r}"
    if _elsewhere(link):
        return None
    path = unquote(link.path)
    if path.startswith("/"):
        return f"{name}: a link to {url!r} from the root, not relative to the page"
    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
    if target == ".." or target.startswith("../"):
        return f"{name}: a link to {url!r} leaves the build"
    if target in files:
        if link.fragment and link.fragment not in ids.get(target, set()):
            return f"{name}: a link to {url!r}: {target} holds no id {link.fragment!r}"
        return None
    if target in records:
        return None
    return f"{name}: a link to {url!r} reaches no file in the build"


def _png_size(head: bytes) -> tuple[int, int] | None:
    """A PNG's width and height from its first 24 bytes: the signature, then the IHDR chunk's length, type, width and
    height; None for bytes that are no PNG's."""
    if len(head) < 24 or head[:8] != PNG or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def _picture_problems(site_dir: Path, key: str) -> list[str]:
    """The card's picture, `key`, a file of the build: a PNG of CARD_SIZE by its header, of at most CARD_MAX bytes."""
    path = site_dir / key
    with path.open("rb") as file:
        size = _png_size(file.read(24))
    problems = []
    if size is None:
        problems.append(f"{key}: the card's picture is not a PNG")
    elif size != CARD_SIZE:
        problems.append(f"{key}: the card's picture is {size[0]} × {size[1]}, not {CARD_SIZE[0]} × {CARD_SIZE[1]}")
    if (length := path.stat().st_size) > CARD_MAX:
        problems.append(f"{key}: {length:,} bytes, over the {CARD_MAX:,} bytes the card's picture may hold")
    return problems


def _card_problems(site_dir: Path, files: set[str]) -> list[str]:
    """The front page's link preview card (the module's docstring), `files` the build's; none to read when
    `index.html` is missing or not UTF-8, which other rules name."""
    path = site_dir / INDEX
    try:
        raw = path.read_text(encoding="utf-8") if path.is_file() else None
    except UnicodeDecodeError:      # the page's own rule names it
        raw = None
    if raw is None:
        return []
    given: dict[str, list[str]] = {}
    for tag, found in _tags(raw):
        if tag == "meta" and found.get("property") in CARD_TAGS:
            given.setdefault(found["property"], []).append(found.get("content", ""))
    problems = [f"{INDEX}: the card's {name} given {len(given.get(name, []))} times, not once"
                for name in CARD_TAGS if len(given.get(name, [])) != 1]
    content = {name: values[0] for name, values in given.items()}
    if "og:url" in content and content["og:url"] != ADDRESS:
        problems.append(f"{INDEX}: the card's og:url is {content['og:url']!r}, not the site's address {ADDRESS}")
    if "og:image" in content:
        image = content["og:image"]
        key = image.removeprefix(ADDRESS)
        if image.startswith(ADDRESS) and key.startswith(f"{FOLDER}/") and key in files:
            problems += _picture_problems(site_dir, key)
        else:
            problems.append(f"{INDEX}: the card's og:image is {image!r}, not the site's address followed by a file the "
                            f"build holds in {FOLDER}/")
    for name in CARD_WORDS:
        words = sorted({found.group(0).lower() for found in PRONOUNS.finditer(flatten(content.get(name, "")))})
        problems += [f"{INDEX}: the word {word!r} in the card's {name}" for word in words]
    return problems


def _unhashed(key: str) -> str:
    """A hashed name without its hash, "assets/look.css" for "assets/look.dc1312dbfc.css"; a plain name as it is."""
    stem, _, suffix = key.rpartition(".")
    plain, dot, _ = stem.rpartition(".")
    return f"{plain}.{suffix}" if dot else key


def _asset_problems(site_dir: Path, files: set[str]) -> list[str]:
    """The problems of `assets/` (the module's docstring), `files` the build's: what the folder holds, what the
    stylesheet names, and each hashed file's name against its bytes, the card's picture's among them."""
    text = (site_dir / STYLESHEET).read_bytes().decode("utf-8", "replace") if STYLESHEET in files else ""
    urls = list(dict.fromkeys(URL.findall(text)))
    fonts = [f"{FOLDER}/{url}" for url in urls if BARE.fullmatch(url) and url.endswith(FONT)]
    problems = [f"{key}: missing" for key in REQUIRED if key not in files]
    problems += [f"{key}: in {FOLDER}/, which holds only the stylesheet, the fonts it names, their licences, the "
                 "card's picture and the scanner's files" for key in sorted(files)
                 if key.startswith(f"{FOLDER}/") and key not in {*REQUIRED, *fonts, CARD_IMAGE}]
    if IMPORT in text.lower():
        problems.append(f"{STYLESHEET}: an {IMPORT}")
    for url in urls:
        if not BARE.fullmatch(url):
            problems.append(f"{STYLESHEET}: a url that is not a bare file name: {url!r}")
        elif not url.endswith(FONT):
            problems.append(f"{STYLESHEET}: a url to a file that is not a font: {url!r}")
        elif f"{FOLDER}/{url}" not in files:
            problems.append(f"{STYLESHEET}: a url to a file not in {FOLDER}/: {url!r}")
    for key in [STYLESHEET, CARD_IMAGE, *SCAN_HASHED, *fonts]:
        if key in files and (right := hashed(_unhashed(key), (site_dir / key).read_bytes())) != key:
            problems.append(f"{key}: not named by its bytes' hash, which names it {right}")
    return problems


def _scanner_problems(site_dir: Path, files: set[str]) -> list[str]:
    """The scanner's rules (the module's docstring), `files` the build's: the files the built scan.js names, and what
    the site's scripts and the view's stylesheet may not hold."""
    read = {key: (site_dir / key).read_bytes().decode("utf-8", "replace") for key in (SEARCH_JS, SCANNER, SCAN_STYLE)
            if key in files}
    problems = []
    if SCANNER in read:
        try:
            named = named_files(read[SCANNER])
        except ValueError as error:
            problems.append(f"{SCANNER}: {error}")
        else:
            if named != LOADS:
                problems.append(f"{SCANNER}: names {named!r}, not the scanner's three files {LOADS!r}")
            problems += [f"{SCANNER}: names a file not in {FOLDER}/: {name!r}" for name in named.values()
                         if f"{FOLDER}/{name}" not in files]
    lowered = {key: text.lower() for key, text in read.items()}   # sought in any case
    problems += [f"{key}: an outside address (http: or https:)" for key in (SEARCH_JS, SCANNER, SCAN_STYLE)
                 if key in lowered and OUTSIDE.search(lowered[key])]
    sheet = lowered.get(SCAN_STYLE, "")
    if "url(" in sheet:
        problems.append(f"{SCAN_STYLE}: a url(")
    if IMPORT in sheet:
        problems.append(f"{SCAN_STYLE}: an {IMPORT}")
    return problems


def _named(body: bytes) -> list[str] | None:
    """The keys of the files a word manifest names, in its order; None when it is not JSON of version 1 whose nodes
    are each [count, parts, whole], three whole numbers, the parts from 0 to the count. `true` is no version 1 and no
    whole number, though Python's `True == 1`: both twins read such a manifest as no index (`shopper.wordindex`,
    "Shapes")."""
    try:
        manifest = json.loads(body)
    except ValueError:                       # not JSON, or not UTF-8
        return None
    version = manifest.get("v") if isinstance(manifest, dict) else None
    nodes = manifest.get("nodes") if version == WORD_VERSION and version is not True else None
    if not isinstance(nodes, dict):
        return None
    named = []
    for prefix, node in nodes.items():
        if not (isinstance(node, list) and len(node) == 3 and all(type(value) is int for value in node)):
            return None
        count, parts, _ = node
        if not 0 <= parts <= count:          # more files than products, or fewer than none: a damaged count
            return None
        named += [node_key(prefix)] if parts == 0 else [node_key(prefix, part) for part in range(parts)]
    return named


def _is_spellings(body: bytes) -> bool:
    """Whether a file under SPELL_FOLDER is a letter's words as the search reads them (`shopper.wordindex`, "Shapes"):
    a JSON object whose values are whole numbers of one or more (`true` is none). 2.0, which the search reads as 2, is
    refused all the same: the build writes none."""
    try:
        words = json.loads(body)
    except ValueError:                       # not JSON, or not UTF-8
        return False
    return isinstance(words, dict) and all(type(count) is int and count >= 1 for count in words.values())


def _word_problems(site_dir: Path, files: set[str]) -> list[str]:
    """The word index's problems (the module's docstring), `files` the build's."""
    held = sorted(key for key in files if key.startswith(f"{WORD_FOLDER}/"))
    problems = [f"{key}: {size:,} bytes, over the {PIECE_MAX:,} bytes a word file may hold" for key in held
                if key != WORD_MANIFEST and (size := (site_dir / key).stat().st_size) > PIECE_MAX]
    problems += [f"{key}: not a list of words the search can read" for key in held
                 if key.startswith(f"{SPELL_FOLDER}/") and not _is_spellings((site_dir / key).read_bytes())]
    if not held:
        return problems
    if WORD_MANIFEST not in files:
        return problems + [f"{WORD_MANIFEST}: missing, though {WORD_FOLDER}/ holds word files"]
    body = (site_dir / WORD_MANIFEST).read_bytes()
    if len(body) > MANIFEST_MAX:
        problems.append(f"{WORD_MANIFEST}: {len(body):,} bytes, over the {MANIFEST_MAX:,} bytes the manifest may hold")
    named = _named(body)
    if named is None:
        return problems + [f"{WORD_MANIFEST}: not a manifest of version {WORD_VERSION}"]
    missing = [key for key in named if key not in files]
    if missing:
        problems.append(f"{WORD_MANIFEST}: names {len(missing):,} {'file' if len(missing) == 1 else 'files'} the build "
                        f"lacks, the first {missing[0]}")
    return problems


def check_site(site_dir: Path) -> list[str]:
    """The site's problems, one line each naming the file and the rule; [] for a site fit to upload."""
    site_dir = Path(site_dir)
    pages = sorted(path for path in site_dir.rglob("*.html") if path.is_file())
    if not pages:
        raise NoPages(f"no HTML pages under {site_dir}")
    day, shown = _newest(site_dir)
    line = "" if day is None else date_line(day)
    problems: list[str] = []
    links: dict[str, list[str]] = {}
    ids: dict[str, set[str]] = {}
    for path in pages:
        name = path.relative_to(site_dir).as_posix()
        found, links[name], ids[name] = _page(site_dir, name, path, day, shown, line)
        problems += found
    files = {path.relative_to(site_dir).as_posix() for path in site_dir.rglob("*") if path.is_file()}
    records = _records(site_dir, shown)
    for name, urls in links.items():
        problems += [problem for url in urls if (problem := _link_problem(name, url, files, records, ids))]
    problems += _card_problems(site_dir, files)
    problems += _asset_problems(site_dir, files)
    problems += _scanner_problems(site_dir, files)
    for path in sorted(site_dir.glob(PIECES)):
        if (size := path.stat().st_size) > PIECE_MAX:
            problems.append(f"{path.relative_to(site_dir).as_posix()}: {size:,} bytes, over the {PIECE_MAX:,} bytes "
                            "a search piece may hold")
    problems += _word_problems(site_dir, files)
    if shown is None:
        problems.append("site-days/: no site-day file, so no day to read the pages by")
    if not (site_dir / INDEX).is_file():
        problems.append(f"{INDEX}: missing")
    for column in COLUMNS:
        if not (site_dir / store_path(column.key)).is_file():
            problems.append(f"{store_path(column.key)}: missing")
    if not (site_dir / MARKER).is_file():
        problems.append(f"{MARKER}: missing; not a shopper site")
    return problems


def main(argv: list[str]) -> int:
    """The command, `basket.check.main` by this check: exit 0 clean, 1 with problems, 2 with no page."""
    return check_main(argv, check_site)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
