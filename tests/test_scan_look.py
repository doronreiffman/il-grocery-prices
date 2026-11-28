"""The barcode scanner's view stylesheet, `src/shopper/static/scan.css` (docs/barcode-scanner.md, "The look", [D4] and
[D10]; the barcode scanner plan's Task 5, q35). The view is scan.js's `<dialog class="scan-view">`, shown once this file
has loaded: full screen on the page's paper, the title as the look's h2, the camera's picture in a label's frame
(docs/site-look.md, "The label"), the aim over it as the empty slot's dashed outline ("The empty slot"), the state's
line in bold, the small print in the second ink, and Close in the scan button's dress, at least 48 pixels high.

The file is read with tests/test_look.py's parser, its comments taken out first, and held to the look's rules: every
rule inside the view, the site's tokens only, no motion, nothing loaded, plain ASCII with no outside address, no
display on the dialog's own rule (the closed view stays hidden), only the classes scan.js sets, and under 1,000 bytes
after gzip -9 (the design's line)."""
import gzip
import re
from pathlib import Path

from test_look import COLOUR_FUNCTION, HEX, NAMED_COLOURS, STRING, WORD, rules, split

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "src" / "shopper" / "static"
SHEET = STATIC / "scan.css"
LOOK = STATIC / "look.css"
SCRIPT = STATIC / "scan.js"
COMMENT = re.compile(r"/\*.*?\*/", re.S)
VIEW = re.compile(r"\.scan-view(?![\w-])")   # the dialog's class, as a whole class name
SELF = re.compile(r"\.scan-view(?![\w-])[^\s>+~]*")   # the dialog itself: its class and no combinator after it

# The brief's values, verbatim, by the selector that wears them.
DRESS = {
    ".scan-view": {"margin": "0", "width": "100%", "height": "100%", "max-width": "none", "max-height": "none",
                   "border": "0", "background": "var(--bg)", "color": "var(--ink)"},
    ".scan-view::backdrop": {"background": "var(--bg)"},
    ".scan-view .frame": {"position": "relative", "overflow": "hidden", "border": "var(--rule)",
                          "border-radius": "5px"},
    ".scan-view video": {"width": "100%"},
    ".scan-view .aim": {"position": "absolute", "border": "2.5px dashed var(--ink)", "border-radius": "5px"},
    ".scan-view .said": {"font-weight": "700"},
    ".scan-view small": {"color": "var(--ink-2)"},
    ".scan-view button": {"border": "var(--rule)", "border-radius": "5px", "font-weight": "700",
                          "background": "var(--bg)", "color": "var(--ink)"},
}


def _css() -> str:
    """The stylesheet as the browser reads it: its comments taken out."""
    return COMMENT.sub("", SHEET.read_text(encoding="utf-8"))


def _rules():
    return rules(_css())


def _declared(selector: str) -> dict[str, str]:
    """The declarations of the one top-level rule with this selector."""
    (rule,) = [rule for rule in _rules() if rule.media == "" and rule.selector == selector]
    return dict(rule.declarations)


def test_the_views_rules_stay_inside_the_view():
    """Every part of every selector starts with the dialog's class, so no rule of the view's reaches the page under it
    (an @-rule, which has no such selector, fails too)."""
    parts = [part for rule in _rules() for part in split(rule.selector, ",")]
    assert parts and [part for part in parts if not VIEW.match(part)] == []


def test_the_view_uses_the_sites_tokens_only():
    """As test_look.py's test_no_colour_outside_the_tokens: no #colour, no colour function and no named colour as a
    whole word of a value (`transparent` is allowed). Every var(--x) is a token look.css's :root defines, so the view
    turns with the page's theme."""
    written = []
    for rule in _rules():
        for name, value in rule.declarations:
            bare = STRING.sub("", value)
            words = {word.lower() for word in WORD.findall(bare)} & NAMED_COLOURS
            if HEX.search(bare) or COLOUR_FUNCTION.search(bare) or words:
                written.append(f"{rule.selector}{{{name}:{value}}}")
    assert written == []
    (root,) = [rule for rule in rules(LOOK.read_text(encoding="utf-8")) if rule.media == "" and rule.selector == ":root"]
    tokens = {name for name, _ in root.declarations if name.startswith("--")}
    used = set(re.findall(r"var\((--[\w-]+)", _css()))
    assert used and used - tokens == set()


def test_the_view_has_no_motion_and_loads_nothing():
    """The look's "Motion. None", and a stylesheet that asks for no other file: no url(), no @import."""
    text = SHEET.read_text(encoding="utf-8").lower()
    moving = [(rule.selector, name) for rule in _rules() for name, _ in rule.declarations
              if "transition" in name or "animation" in name]
    assert moving == [] and "@keyframes" not in text
    assert "url(" not in text and "@import" not in text


def test_the_views_stylesheet_is_plain_ascii_and_names_no_outside_address():
    """The plan's rule for the site's scripts and stylesheets, comments included, as scan.js's own test holds it."""
    data = SHEET.read_bytes()
    assert [byte for byte in data if not (32 <= byte <= 126 or byte in (9, 10))] == []
    assert not re.search(r"https?:", data.decode("ascii"), re.I)


def test_the_view_wears_the_looks_dress():
    """The dialog full screen on the page's paper and ink, its backdrop the paper too; the picture in a label's frame
    (a 2.5-pixel ink edge, 5-pixel corners), the aim placed by the frame over the picture at an inset, as the empty
    slot's dashed 2.5-pixel outline with the same corners; the state's line bold, the small print in the second ink;
    Close in the scan button's dress. The title keeps the look's h2: no rule of the view's sets its type."""
    worn = {selector: {name: _declared(selector).get(name) for name in dress} for selector, dress in DRESS.items()}
    assert worn == DRESS
    inset = _declared(".scan-view .aim").get("inset", "").split()
    assert 1 <= len(inset) <= 4 and all(re.fullmatch(r"[1-9][0-9]?%", side) for side in inset)
    titles = [(rule.selector, name) for rule in _rules() if re.search(r"\bh2\b", rule.selector)
              for name, _ in rule.declarations if name.startswith(("font", "letter-spacing", "text-transform"))]
    assert titles == []


def test_the_closed_view_stays_hidden():
    """The browser hides a closed dialog with its own `dialog:not([open]){display:none}` (the HTML standard's rendering
    section, "Flow content"), and an author's rule outranks the browser's whatever its specificity (CSS Cascade 4,
    "Cascade Sorting Order"). So a `display` on the dialog's own rule would leave a closed view on the page after a
    scan ends: no rule whose selector is the dialog itself (not one of its parts or its backdrop) sets one unless it
    asks for `[open]` (outside a `:not()`). A layout that needs a display goes on `.scan-view[open]`."""
    shown = [(rule.selector, value) for rule in _rules() for part in split(rule.selector, ",")
             if SELF.fullmatch(part) and "::" not in part and "[open]" not in re.sub(r":not\([^)]*\)", "", part)
             for name, value in rule.declarations if name == "display"]
    assert shown == []


def test_the_views_close_button_is_48_pixels_high():
    """3rem is 48 pixels at the page's 16-pixel root: the design's "at least 48 pixels high"."""
    assert _declared(".scan-view button").get("min-height") == "3rem"


def test_the_views_classes_are_the_scripts():
    """Each class a selector names is one scan.js sets on an element it makes (`class: "..."`), so no rule waits for
    markup that never comes."""
    set_by_script = {name for value in re.findall(r'\bclass: "([^"]*)"', SCRIPT.read_text(encoding="ascii"))
                     for name in value.split()}
    named = {name for rule in _rules() for name in re.findall(r"\.(-?[_a-zA-Z][\w-]*)", rule.selector)}
    assert {"scan-view", "frame", "aim"} <= set_by_script
    assert "scan-view" in named and named - set_by_script == set()


def test_the_views_stylesheet_is_under_1000_bytes_compressed():
    """The design's line: under 1,000 bytes after gzip -9 (no file time in the header, so the size is the bytes')."""
    assert len(gzip.compress(SHEET.read_bytes(), 9, mtime=0)) < 1000
