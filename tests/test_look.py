"""The shopper site's stylesheet, `src/shopper/static/look.css` (docs/site-look.md: "Colour", its "Contrast" table, "The
chart", "The header's name: green and yellow", "The front page stays put, with a shortcut to your store", "The shared
stylesheet and the font files", "What the tests should pin" 1, 2, 4 and 8, and its appendix, which the file is byte for
byte; the site-look plan's Task 1), and its motion rule (docs/site-motion.md; the motion plan's Tasks 1.1, 2.1 and
3.1).

The stylesheet is read by a small parser of its own: each rule as the @media around it, its selector and its
declarations in order. The light tokens are the top-level `:root` block's; the dark ones the `:root` block under
`@media (prefers-color-scheme:dark)`, laid over the light."""
import re
from pathlib import Path
from typing import NamedTuple

from shopper.shell import KINDS

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "src" / "shopper" / "static" / "look.css"
DARK = "@media (prefers-color-scheme:dark)"
PHONE = "@media (max-width:47.99rem)"
WIDE = "@media (min-width:64rem)"
PRINT = "@media print"
# The three font files the stylesheet names, by their plain names (shopper.assets refuses a stylesheet whose url()s
# are not exactly its FONTS).
FONT_FILES = ("archivo-text.woff2", "archivo-narrow.woff2", "heebo-hebrew.woff2")

# The design's "Colour" table, both themes.
LIGHT = {"--bg": "#ffffff", "--ink": "#111111", "--ink-2": "#555555", "--line": "#d6d6d6", "--soft": "#f1f1ee",
         "--d1": "#c8f1d5", "--d2": "#6fdc9b", "--d3": "#22b35e", "--on-deal": "#111111", "--nd": "#ffd60a",
         "--on-nd": "#111111", "--nd-edge": "#111111", "--sale": "#0b7a3b", "--plate": "#ffffff", "--bars": "#111111"}
DARK_TOKENS = {**LIGHT, "--bg": "#131313", "--ink": "#f2f2ef", "--ink-2": "#b4b4b0", "--line": "#3d3d3a",
               "--soft": "#222220", "--d1": "#27995a", "--d2": "#34b76a", "--d3": "#4fe08c", "--nd": "#ffd60a",
               "--on-nd": "#111111", "--nd-edge": "#ffd60a", "--sale": "#4fe08c"}

# The design's "Contrast" table, by token: words at 4.5:1, lines, edges and marks at 3:1. The hairlines (line on bg)
# are decoration and have no line. The green labels' edges are added from the stylesheet's own --edge rules.
WORDS = 4.5
MARKS = 3
PAIRS = [("ink", "bg", WORDS), ("ink-2", "bg", WORDS), ("on-deal", "d1", WORDS), ("on-deal", "d2", WORDS),
         ("on-deal", "d3", WORDS), ("on-nd", "nd", WORDS), ("sale", "bg", WORDS), ("bg", "ink", WORDS),
         ("ink", "soft", WORDS), ("ink-2", "soft", WORDS), ("bars", "plate", WORDS),
         ("ink", "bg", MARKS), ("ink-2", "bg", MARKS), ("nd-edge", "bg", MARKS)]
GREENS = ("deal-1", "deal-2", "deal-3")
EDGE_RULE = ".deal-1,.deal-2,.deal-3,.brand b,h1 .yes"

# CSS Color 4's named colours (section 6.1, "Named Colors"; the W3C's published draft, read 2026-11-16), all 148.
NAMED_COLOURS = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood
cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen
darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid
mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream
mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown
royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow
springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen
""".split())
COLOUR_FUNCTION = re.compile(r"\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", re.I)
HEX = re.compile(r"#[0-9a-f]{3,8}\b", re.I)
STRING = re.compile(r'"[^"]*"|\'[^\']*\'')
WORD = re.compile(r"(?<![\w-])[a-z]+(?![\w-])", re.I)


class Rule(NamedTuple):
    media: str                              # the @media prelude around the rule, "" at the top
    selector: str
    declarations: list[tuple[str, str]]     # (property, value), in order


def split(text: str, sep: str) -> list[str]:
    """`text` cut at each `sep` outside quotes and brackets, each part trimmed, empty parts dropped."""
    parts, depth, quote, start = [], 0, None, 0
    for at, char in enumerate(text):
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == sep and depth == 0:
            parts.append(text[start:at])
            start = at + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def rules(css: str) -> list[Rule]:
    """Every rule of `css` in order, a group's (an @media's) rules with its prelude."""
    found, groups, buffer, quote = [], [], "", None
    for char in css:
        if quote:
            buffer += char
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
            buffer += char
        elif char == "{":
            if groups:
                groups[-1][1] = True            # the block around this one holds rules: a group
            groups.append([buffer.strip(), False])
            buffer = ""
        elif char == "}":
            prelude, group = groups.pop()
            if not group:
                declarations = [tuple(part.strip() for part in item.split(":", 1)) for item in split(buffer, ";")]
                found.append(Rule(" ".join(outer for outer, _ in groups), prelude, declarations))
            buffer = ""
        else:
            buffer += char
    assert groups == [] and buffer.strip() == ""
    return found


def _rules() -> list[Rule]:
    return rules(SHEET.read_text(encoding="utf-8"))


def _roots() -> tuple[Rule, Rule]:
    light = [rule for rule in _rules() if rule.media == "" and rule.selector == ":root"]
    dark = [rule for rule in _rules() if rule.media == DARK and rule.selector == ":root"]
    assert len(light) == 1 and len(dark) == 1
    return light[0], dark[0]


def _colours(declarations: list[tuple[str, str]]) -> dict[str, str]:
    return {name: value for name, value in declarations if name.startswith("--") and re.fullmatch(r"#[0-9a-f]{6}", value)}


def themes() -> dict[str, dict[str, str]]:
    """The colour tokens of each theme, by name without its dashes: the dark theme's laid over the light."""
    light, dark = _roots()
    light_tokens = _colours(light.declarations)
    dark_tokens = {**light_tokens, **_colours(dark.declarations)}
    return {theme: {name.removeprefix("--"): value for name, value in tokens.items()}
            for theme, tokens in (("light", light_tokens), ("dark", dark_tokens))}


def _label_tokens(theme: str) -> dict[str, dict[str, str]]:
    """Each green label's --fill and --edge in `theme`, as the token each names (`var(--fill)` read as the fill's)."""
    medias = ("",) if theme == "light" else ("", DARK)
    found = {label: {} for label in GREENS}
    for media in medias:                        # the dark query's rules come after the top level's and win
        for rule in _rules():
            if rule.media != media:
                continue
            for label in GREENS:
                if f".{label}" in split(rule.selector, ","):
                    for name, value in rule.declarations:
                        if name in ("--fill", "--edge"):
                            found[label][name.removeprefix("--")] = value
    resolved = {}
    for label, values in found.items():
        fill = re.fullmatch(r"var\(--([\w-]+)\)", values["fill"])[1]
        edge = re.fullmatch(r"var\(--([\w-]+)\)", values["edge"])[1]
        resolved[label] = {"fill": fill, "edge": fill if edge == "fill" else edge}
    return resolved


def luminance(colour: str) -> float:
    """WCAG 2.2's relative luminance of a `#rrggbb` colour."""
    channels = [int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    high, low = sorted((luminance(one), luminance(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _pixels(size: str) -> float:
    number, unit = re.fullmatch(r"(\d*\.?\d+)([a-z%]+)", size).groups()
    assert unit in ("rem", "px"), f"a chart size in {unit}: {size}"
    return float(number) * (16 if unit == "rem" else 1)


def _font_size(name: str, value: str) -> str | None:
    """The size a `font-size` or `font` declaration sets, as written; None for any other property."""
    if name == "font-size":
        return value
    if name == "font":
        sizes = [word.split("/")[0] for word in value.split() if re.match(r"\d*\.?\d+[a-z%]", word)]
        assert sizes, f"a font shorthand with no size: {value}"
        return sizes[0]
    return None


# ---- the tokens ----

def test_the_tokens_are_the_designs():
    assert themes() == {"light": {name.removeprefix("--"): value for name, value in LIGHT.items()},
                        "dark": {name.removeprefix("--"): value for name, value in DARK_TOKENS.items()}}


def test_every_pair_holds_its_contrast_in_both_themes():
    """Design test 1: every pair of the "Contrast" table at or above its line, light and dark, each green label's edge
    against the page as the stylesheet's --edge rules give it (ink on paper, the label's own green on the dark page)."""
    failing = []
    for theme, tokens in themes().items():
        labels = _label_tokens(theme)
        pairs = PAIRS + [(labels[label]["edge"], "bg", MARKS) for label in GREENS]
        for words, ground, line in pairs:
            ratio = contrast(tokens[words], tokens[ground])
            if ratio < line:
                failing.append(f"{theme}: {words} on {ground} {ratio:.2f} < {line}")
    assert failing == []


def test_a_green_labels_edge_is_ink_on_paper_and_its_own_green_on_the_dark_page():
    edges = [(rule.media, value) for rule in _rules() if rule.selector == EDGE_RULE
             for name, value in rule.declarations if name == "--edge"]
    assert edges == [("", "var(--ink)"), (DARK, "var(--fill)")]
    assert {label: _label_tokens("light")[label]["edge"] for label in GREENS} == dict.fromkeys(GREENS, "ink")
    assert {label: _label_tokens("dark")[label]["edge"] for label in GREENS} == {"deal-1": "d1", "deal-2": "d2",
                                                                                "deal-3": "d3"}


def test_no_colour_outside_the_tokens():
    """Design test 2: with the two :root blocks taken out, no colour is written: no #colour, no colour function, no
    named colour as a whole word of a value (`transparent` is the one keyword allowed)."""
    roots = _roots()
    written = []
    for rule in _rules():
        if rule in roots:
            continue
        for name, value in rule.declarations:
            bare = STRING.sub("", value)
            words = {word.lower() for word in WORD.findall(bare)} & NAMED_COLOURS
            if HEX.search(bare) or COLOUR_FUNCTION.search(bare) or words:
                written.append(f"{rule.selector}{{{name}:{value}}}")
    assert written == []
    assert "transparent" not in NAMED_COLOURS and len(NAMED_COLOURS) == 148


def test_every_token_used_is_defined():
    css = SHEET.read_text(encoding="utf-8")
    used = set(re.findall(r"var\((--[\w-]+)", css))
    defined = {name for rule in _rules() for name, _ in rule.declarations if name.startswith("--")}
    assert used and used - defined == set()


# ---- the chart, the hidden parts, the layout ----

def test_the_charts_words_never_shrink():
    """Design test 4, its stylesheet half: every size in a rule of the chart, its table or its key is 12 pixels or
    more, and every stroke of the lines' SVG (its paths and lines) keeps its width whatever the SVG's stretch."""
    sizes = []
    for rule in _rules():
        if not re.search(r"\.(chart|stats|key)(?![\w-])", rule.selector):
            continue
        for name, value in rule.declarations:
            size = _font_size(name, value)
            if size is not None:
                sizes.append((rule.media, rule.selector, size))
    small = [entry for entry in sizes if _pixels(entry[2]) < 12]
    assert len(sizes) >= 8 and small == []
    strokes = [rule for rule in _rules() if rule.media == "" and rule.selector == ".chart path,.chart line"]
    assert len(strokes) == 1 and ("vector-effect", "non-scaling-stroke") in strokes[0].declarations


def _declared(selector: str) -> dict[str, str]:
    """The declarations of the one top-level rule with this selector."""
    (rule,) = [rule for rule in _rules() if rule.media == "" and rule.selector == selector]
    return dict(rule.declarations)


# Measured in Chrome 159 at the price's 15 pixels, in the site's fonts (2026-12-29); the figures are tabular, so every
# price of as many characters is as wide: "₪999.90", the widest price under ₪1,000, and "₪4990.00", any price from
# ₪1,000 to ₪9,999.99.
SEVEN_AT_15, EIGHT_AT_15 = 63.42, 72.39


def test_a_long_price_is_no_wider_than_the_widest_ordinary_one():
    """The chart's today column (q41): a price has the column's 64 pixels, less its start (`chart.NOW_X`), and main's
    side after them. On a phone that side is 16 pixels: 68 in all, in which "₪999.90" ends 4.58 pixels inside the
    screen and "₪4990.00" ended 4.39 past it, cut. There `.chart text.long`, the class a price of ₪1,000 or more
    carries (tests/test_chart.py), sets a size not under the chart's 12 pixels at which eight characters are no wider
    than seven at the price's own 15. From 48rem main's side is 32 pixels, 84 in all, the price was never cut and it
    keeps its 15 pixels: the rule is the phone's alone, the one rule for the class. It sets nothing else, so the price
    keeps its colour and weight; it comes after the price's rule, of the same weight, so on a phone it wins."""
    from shopper import chart

    price, long = ".chart text.paid,.chart text.sale", ".chart text.long"
    assert _declared(price) == {"font-size": ".9375rem"} and _pixels(".9375rem") == 15
    named = [rule for rule in _rules() if re.search(r"\.long(?![\w-])", rule.selector)]
    assert [(rule.media, rule.selector) for rule in named] == [(PHONE, long)]
    assert [name for name, _ in named[0].declarations] == ["font-size"]
    size = _pixels(dict(named[0].declarations)["font-size"])
    assert 12 <= size < 15
    column = _pixels(_declared(".chart .now")["width"]) - chart.NOW_X
    side = _pixels(_declared(".wrap,main")["padding"].split()[1])
    assert (side, column + side) == (16, 68) and SEVEN_AT_15 < column + side < EIGHT_AT_15
    assert EIGHT_AT_15 * size / 15 <= SEVEN_AT_15
    (wide,) = [rule for rule in _rules() if rule.media == TABLET and rule.selector == ".wrap,main"]
    assert dict(wide.declarations) == {"padding-left": "2rem", "padding-right": "2rem"}
    assert column + _pixels("2rem") == 84 > EIGHT_AT_15
    order = [(rule.media, rule.selector) for rule in _rules()]
    assert order.index(("", price)) < order.index((PHONE, long))


def test_the_date_line_is_quiet_and_the_dotted_stretch_is_not_the_usual_price():
    """The one line (docs/site-look.md, "The chart", the owner's of 2026-11-16): the date line and the dates' marks are
    1 pixel in the second ink, never the price line's colour or weight, so the date line never reads as a price; the
    dotted stretch over days with no price (`.gap`) and the usual price's dashes (`.usual`) each have a dash pattern,
    and not the same one; a sale's dotted stretch (`gap sale`) takes the sale's colour and weight from
    `.chart path.sale`, which sets no pattern of its own, so it keeps its dots."""
    line = _declared(".chart path.paid")["stroke"]
    assert line == "var(--ink)" and _declared(".chart path.paid")["stroke-width"] == "2"
    assert _declared(".chart .lines")["border-bottom"] == "1px solid var(--ink-2)"
    assert _declared(".chart line")["stroke"] == "var(--ink-2)" != line
    gap, usual = _declared(".chart .gap"), _declared(".chart .usual")
    assert gap["stroke"] == line and gap["stroke-width"] == "2"
    dots, dashes = gap.get("stroke-dasharray"), usual.get("stroke-dasharray")
    assert dots and dashes and dots != dashes
    assert "stroke-dasharray" not in _declared(".chart path.sale")
    selectors = [rule.selector for rule in _rules() if rule.media == ""]
    assert selectors.index(".chart .gap") < selectors.index(".chart path.sale")
    # the key's one swatch for a line is the sale's: the plain line has no entry
    assert _declared(".key i")["border-top"] == "3.5px solid var(--sale)" and ".key .sale" not in selectors
    assert not [selector for selector in selectors if re.search(r"\.listed(?![\w-])", selector)]


def test_nothing_is_hidden_but_by_a_named_rule():
    """`[hidden]` wins over every rule (so a part the script hides stays hidden); the only other rules that hide are
    the two filters' rows, the badge's hidden separator, the chart's dates near an end on a phone, and print's."""
    hiding = [(rule.media, rule.selector, re.sub(r"\s*!\s*", "!", value)) for rule in _rules()
              for name, value in rule.declarations if name == "display" and value.startswith("none")]
    assert hiding == [
        ("", "[hidden]", "none!important"),
        ("", "#f-club:checked~.table tbody tr[data-club],#f-spend:checked~.table tbody tr[data-spend]", "none"),
        ("", "nav .badge i", "none"),
        (PHONE, ".chart .near", "none"),
        (PRINT, ".store,.search,.scan,.letters,.toc,.deals>input,.deals>label,.yours", "none"),
    ]
    important = [rule.selector for rule in _rules() for name, value in rule.declarations
                 if name == "display" and "important" in value]
    assert important == ["[hidden]"]


def test_the_two_column_rules_need_the_script():
    """Design test 8: the product page's two columns are the stylesheet's alone, and only while the script runs."""
    wide = [rule for rule in _rules() if rule.media == WIDE]
    selectors = [selector for rule in wide for selector in split(rule.selector, ",")]
    assert selectors and [selector for selector in selectors if not selector.startswith(".js ")] == []


def test_the_phones_label_for_the_usual_price_is_the_tables_head():
    """A phone's store row writes the usual price's column head before it: the first `content` for browsers without
    alternative text, then the same words with none, so a screen reader reads the cell's own head. FRONT_HEADS is
    imported here, not at the top: once the pages import shopper.assets, which reads the stylesheet when it loads, a
    module-level import would turn a break of a url() into a collection error, which the mutation check does not count
    as caught."""
    from shopper.pages import FRONT_HEADS

    label =[rule for rule in _rules() if rule.media == PHONE and rule.selector == "table.front td:nth-child(4)::before"]
    assert len(label) == 1
    contents = [value for name, value in label[0].declarations if name == "content"]
    assert contents == [f'"{FRONT_HEADS[3]} "', f'"{FRONT_HEADS[3]} "/""']


def test_nothing_from_outside():
    css = SHEET.read_text(encoding="utf-8")
    assert "@import" not in css
    named = re.findall(r"url\(([^)]*)\)", css)
    assert named and [name for name in named if name not in FONT_FILES] == []


# ---- the motion rule (q62: docs/site-motion.md, the rules at its top, "2. Press", "Constraints, and how each is
# held" and "Tests and planted bugs"; the motion plan's Tasks 1.1, 2.1 and 3.1) ----

MOTION = "@media screen and (prefers-reduced-motion:no-preference)"
# The moves allowed past 1.4 s, by selector, each with its pinned end in seconds (its delay and duration together):
# the design's one exception, the chart's ruler and its marks (step 8). A later step adds to it by name.
LONGER: dict[str, float] = {}
# Every declaration that hides, outside a keyframe's first stage, as (media, selector, declaration): the look's own
# (`[hidden]`, the filters' rows, the badge's separator, a phone's dates near an end, print's controls), the filters'
# boxes, and three headings hidden from the eye but read aloud (the motion plan's "Where the code differs from the
# design", 1). A later step adds to it by name.
HIDES = [
    ("", "[hidden]", "display:none!important"),
    ("", "#f-club:checked~.table tbody tr[data-club],#f-spend:checked~.table tbody tr[data-spend]", "display:none"),
    ("", "nav .badge i", "display:none"),
    (PHONE, ".chart .near", "display:none"),
    (PRINT, ".store,.search,.scan,.letters,.toc,.deals>input,.deals>label,.yours", "display:none"),
    ("", ".deals>input", "opacity:0"),
    ("", "#pick h3", "clip-path:inset(50%)"),
    ("", ".t-product section[data-column]:has(.verdict b)>h2", "clip-path:inset(50%)"),
    (PHONE, "table.front thead", "clip-path:inset(50%)"),
]
# The labels pressed on: a Deal's three greens and No deal's yellow, the whole label (the design's "2. Press", product
# labels; S10).
PRESSED = ".tag:is(.deal-1,.deal-2,.deal-3,.no-deal)"
# The front page's DEAL and NO DEAL, slapped on (the design's "2. Press", the front page's headline): each rule by the
# set of keyframes it names, held equal. A later step adds to it by name (Task 13.2: the guessing card's two).
SLAPPED = {".hero .yes": "slap-yes", ".hero .no": "slap-no"}
# A fold-out's seam and corner (the design's "F3, bold. The back of the ticket"; the motion plan's Task 3.1): on a
# product page and a store page (their body classes, SEAM_PAGES) a fold-out ends in a dashed seam, solid once open;
# from the top of the fold-out a rule runs down the page's gutter, 11 pixels left of its edge (GUTTER); and a small
# corner (CORNER, the heading's own pseudo-element) lies along the seam from that rule in to the fold-out's edge while
# it is closed and turns a quarter clockwise about its outer end into a rule down the edge, on the gutter rule, when it
# opens (TURNED). SEAM_RULES holds every rule that draws them, as (media, selector), in the stylesheet's order. A later
# step adds to it by name.
SEAM_PAGES = ":is(.t-product,.t-store) "
SEAM = SEAM_PAGES + "details"
OPEN_SEAM = SEAM_PAGES + "details[open]"
GUTTER = SEAM_PAGES + "details::before"
CORNER = SEAM_PAGES + "summary::after"
TURNED = SEAM_PAGES + "details[open]>summary::after"
SEAM_RULES = [("", SEAM), ("", OPEN_SEAM), ("", GUTTER), ("", SEAM_PAGES + "summary"), ("", CORNER), ("", TURNED),
              (MOTION, CORNER)]
# A fold-out in a selector part: `details` or `summary` by its tag (inside brackets too), or a fold-out's content box.
FOLD_OUT = re.compile(r"(?<![\w.#:-])(?i:details|summary)(?![\w-])|::details-content(?![\w-])")
# What a rule naming a fold-out declares when it draws the seam or the corner: a place, a pseudo-element's words, a
# turn, an eased change or an animation, a tap's way through, an edge's style (with a dashed edge in any value).
SEAM_DRAWS = re.compile(r"position|content|transform(?:-origin)?|transition(?:-[a-z]+)?|animation(?:-[a-z]+)?"
                        r"|pointer-events|border(?:-[a-z]+)*-style")
# An edge that can draw a box's bottom: the shorthands and the bottom's (physical or logical), each with its longhands.
BOTTOM_EDGE = re.compile(r"border(?:-(?:bottom|block|block-end))?(?:-(?:style|width|color))?")
# A height a box is set to, physical or logical.
HEIGHTS = re.compile(r"(?:(?:min|max)-)?(?:height|block-size)")
# What can take a fold-out's own marker or its focus ring off its heading: the heading's kind of box and its list style
# (the browser's own rules give it `display:list-item` and `list-style:disclosure-closed inside`, so its marker is a
# list item's: the HTML standard, section 15.5.5, "The details and summary elements", read 2026-12-08), and its
# outline (the ring), each longhand and the outline's offset too.
MARKER_OR_RING = re.compile(r"display|list-style(?:-[a-z]+)?|outline(?:-[a-z]+)?")
# The selectors whose rules may set something moving (an animation, an eased change or smooth scrolling, a browser's
# prefix or not), one entry a rule, held equal: at this step the press, the headline's slap and a fold-out's corner. A
# later step adds to it by name.
MOVES = [PRESSED, ".hero .yes", ".hero .no", CORNER]
# The slap's names, and a set of keyframes of either (its media ends in it).
SLAPS = re.compile(r"(?<![\w-])slap-(?:yes|no)(?![\w-])")
SLAP_STAGE = re.compile(r"(?:^| )@(?:-[a-z]+-)?keyframes slap-(?:yes|no)$")
# The slap on the narrowest screens (the motion plan's Task 0.3 (b), measured on the demo's front page with the
# design's slap): at 320 pixels NO DEAL's first frame, 16% large, passed the screen's right edge, by 0.05 pixels in the
# site's font and by 26.39 in the fallback font; 6% large is the most that keeps both labels on a 320-pixel screen in
# either font (7% passed it by 0.76). So under 22.5rem, the stylesheet's narrowest break, the slap starts 6% large, at
# the same angles.
NARROW = "@media (max-width:22.49rem)"
# An animation's fill modes: what `_timing` reads beside the times and the easing (ANIMATION_EASINGS, below).
FILL_MODES = {"none", "forwards", "backwards", "both"}
# A value's words, a function (an easing's `cubic-bezier(...)`) kept whole.
VALUE_WORDS = re.compile(r"[\w-]+\([^()]*\)|[^\s()]+")
# The slap's cut (fix round 3, after the owner's pick of 2026-12-06): a pressed label's first frame is 10% larger than
# the label and tilted, its edges up to 61 pixels past the label's own a side, and a product page's main cuts it at
# its own edge, sideways, at widths up to SLAP_WIDTH. Measured in headless Chrome 158 on 3 December's build, every
# animation held at its start: a label as wide as main (with the script blocked, or before it runs) passed the screen
# up to 1,210 pixels wide (one with the longest words of the day's 31,217 such labels, 267 pixels high); at 1,216, the
# first width without the cut, a label that wide passes it only when over 360 pixels high (worked out from the tilt).
SLAP_WIDTH = "75.99rem"
SLAP_CUT = f"{MOTION} @media (max-width:{SLAP_WIDTH})"
# The headline's cut (step 2's fix wave, after the whole-step review's I1). Every animation held at its start, NO
# DEAL's first frame passed the screen's right edge, measured with `boxes` in headless Chrome 158 on the step's build of
# 3 December at every width from 320 to 1,400 pixels: in the site's fonts at 556 to 583 and 1,037 to 1,085 (up to 48.2
# pixels past), in the fallback font at 610 to 640 and 1,137 to FRONT_WIDEST (up to 55.1); each band opens where the
# whole headline first fits on one line, NO DEAL at its end. No first frame passed the left edge (8.1 pixels inside at
# the least). So the front page's main cuts it sideways up to FRONT_WIDTH, 1,239.84 pixels, about 8 past FRONT_WIDEST,
# as SLAP_WIDTH is about 6 past its own widest. Up to 72rem main spans the screen and the cut is at the screen's edge;
# from 1,153 pixels main's edge is inside the screen, and there NO DEAL's first frame passes it in the fallback font
# alone, by 40.1 pixels at every width, so the cut trims that corner for part of the slap's 0.52 s (in the site's
# fonts it stays 66.8 pixels inside main). A wider FRONT_WIDTH would trim it at more widths for nothing. These bands
# are a browser's that does not balance the headline's lines. With `text-wrap:balance` (2026-12-06; HEADLINE), measured
# again at every width from 280 to 1,400, no first frame passes the screen's edge or main's in either font; NO DEAL
# comes nearest, 4.15 pixels from the right edge where the whole headline first fits on one line (588 in the site's
# fonts, 645 in the fallback). The cut stays for browsers without balancing.
FRONT_WIDTH = "77.49rem"
FRONT_WIDEST = 1232
FRONT_CUT = f"{MOTION} @media (max-width:{FRONT_WIDTH})"
# What SLAP_WIDTH was measured against: main at most MAIN_WIDTH wide (`.wrap,main`, at every width) with MAIN_SIDES of
# padding a side from 48rem up (TABLET), its width including its padding (every box is `border-box`, the stylesheet's
# first rule after the tokens) and centred by its auto side margins (`margin:0 auto`), so past 72rem its edges are
# inside the screen. Changing either moves where a label's first frame meets the screen's edge: measure SLAP_WIDTH
# again (the review of fix round 3, M3: with main 76rem wide every other test passed). MAIN_BOX holds every width and
# side padding main is given, in the stylesheet's order, so a new one, which could outrank these, is seen too. Under
# 48rem main spans the screen, so the cut is at the screen's edge whatever its padding; but the headline's size there
# (QMARK_SIZE) takes main's 1rem a side off the screen as `2rem`, so the top level's `padding:0 1rem` is held for its
# value too (test_the_headlines_question_mark_stays_on_no_deals_line).
MAIN_WIDTH = "72rem"
MAIN_SIDES = "2rem"
TABLET = "@media (min-width:48rem)"
MAIN_BOX = [
    ("", ".wrap,main", f"max-width:{MAIN_WIDTH}"),
    ("", ".wrap,main", "padding:0 1rem"),
    (TABLET, ".wrap,main", f"padding-left:{MAIN_SIDES}"),
    (TABLET, ".wrap,main", f"padding-right:{MAIN_SIDES}"),
]
# The headline's "?" on a phone (the owner's look in Safari, 2026-12-06: "the question mark is on a new line"). Chrome
# and Safari break a line between NO DEAL's label, an inline-block, and the "?" after it, so at 4.4rem (70.4 pixels)
# the "?" stood alone on a third line on a screen narrower than QMARK_FITS. Measured in headless Chrome 158 on 3
# December's build, reduce motion on, the site's fonts in, at every width from 280 to 767 pixels: NO DEAL's label and
# the "?" are QMARK_EM of the headline's size wide (the words and the label's .14em of padding a side), and
# QMARK_EDGES pixels more (the label's two 3px edges); on the line, at 4.4rem, from QMARK_FITS up, with 0.31 pixels to
# spare at 324. So below 48rem the headline is the smaller of 4.4rem and the size at which the label and the "?" fill
# the line (the screen less main's 1rem a side) less QMARK_MARGIN: QMARK_SIZE. The margin is 2 pixels, not the 0.31
# the 324-pixel line spares (the scoped review of fix round 4, M1): the widths were measured in headless Chrome at a
# device pixel ratio of 1 alone, and Safari and Chrome on other systems can round a glyph's advance otherwise. So the
# headline is at 4.4rem from QMARK_FULL up; from QMARK_FITS to QMARK_FULL - 1, where the "?" fits at 4.4rem but with
# less than the margin, it is a fraction of a pixel smaller (69.98 and 70.22 pixels; 68.99 at 320; measured on 3
# December's build, the "?" then 2.02 pixels or more inside the line wherever NO DEAL starts it). In this Mac's
# fallback font (Arial Narrow, the fonts refused) the label and the "?" are 4.4303em and 6 pixels wide, so the "?"
# wraps there below 350 pixels, at 4.4rem or at QMARK_SIZE; a size that served both would shrink the site's font from
# QMARK_FULL to 351, where its "?" fits at 4.4rem with the margin. Where NO DEAL's label ends the headline's first line
# instead (556 to 587 pixels in the site's font, 610 to 644 in the fallback, and from 48rem 1,037 to 1,095 in the
# site's font and every width from 1,137 in the fallback) the "?" wrapped alone, and no size of this form serves those
# bands without shrinking the headline where the "?" fits: the headline's lines are balanced there instead
# (`text-wrap:balance`, HEADLINE; the owner's pick, 2026-12-06), which breaks it before NO DEAL, so "NO DEAL?" shares
# a line. A browser without it keeps the "?" alone in those bands.
QMARK_EM = 4.0581
QMARK_EDGES = 6
QMARK_FITS = 324
QMARK_MARGIN = 2
QMARK_FULL = 326
QMARK_SIZE = "min(4.4rem,(100vw - 2rem - 8px)*.2464)"
# What the headline's slap was measured against (the motion plan's Task 0.3 (b), and the full sweep of step 2's fix
# wave, every width from 320 to 1,400 pixels): the declarations that set the size of the front page's headline and of
# its DEAL and NO DEAL labels at rest or move where its lines break, with those of what they sit in and inherit from,
# as (media, selector, declaration), in the stylesheet's order, read by reach (HEADLINE_NAMES' note). Its first
# frame's fit at 320 pixels (NARROW) and where it passes the screen's edge (the front page's cut) were measured against
# these, and with QMARK_SIZE and the balanced lines its first frame again at every width from 280 to 1,400 (3
# December's build, both animations held at their start as `boxes` holds them: both labels inside the screen's edges
# and main's in both fonts, 8.1 pixels at the least on the left, 4.15 on the right, NO DEAL where the whole headline
# first fits on one line, at 588 in the site's font and 645 in the fallback), so changing one that can move the
# headline means sweeping its first frame again (`boxes`, fonts on and off). The entries the wider reach added (step
# 3, the step 2 review's N1) each stand as written since 16 November, before those measures. Some cannot change the
# headline's size or where its lines break and are held for the selectors they are written with: body's font, which
# h1's own `font` replaces, and the font stack it names (`--text`); main's top and bottom padding (both widths); the
# line under the headline (`.hero .lede`); and the block's top padding when the store shortcut comes before it
# (`.yours+.hero`).
HEADLINE = [
    ("", ":root", '--text:Shelf,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif'),
    ("", ":root", '--narrow:"Shelf Narrow","Arial Narrow","Roboto Condensed",Impact,sans-serif'),
    ("", "*,*::before,*::after", "box-sizing:border-box"),
    ("", "html", "-webkit-text-size-adjust:100%"),
    ("", "html", "text-size-adjust:100%"),
    ("", "body", "margin:0"),
    ("", "body", "font:400 1rem/1.5 var(--text)"),
    ("", ".wrap,main", f"max-width:{MAIN_WIDTH}"),
    ("", ".wrap,main", "margin:0 auto"),
    ("", ".wrap,main", "padding:0 1rem"),
    ("", "h1,h2,h3,p,ul,ol,dl,dd", "margin:0"),
    ("", "h1", "font:800 2.5rem/.95 var(--narrow)"),
    ("", "h1", "letter-spacing:-.005em"),
    ("", "h1", "text-transform:uppercase"),
    ("", "main", "padding-top:2rem"),
    ("", "main", "padding-bottom:1rem"),
    ("", ".hero", "padding:2.25rem 0"),
    ("", ".hero h1", f"font-size:{QMARK_SIZE}"),
    ("", ".hero h1", "line-height:.88"),
    ("", ".hero h1", "text-wrap:balance"),
    ("", "h1 .yes,h1 .no", "display:inline-block"),
    ("", "h1 .yes,h1 .no", "margin:.04em 0 0 -.06em"),
    ("", "h1 .yes,h1 .no", "padding:.07em .14em 0"),
    ("", "h1 .yes,h1 .no", "border:3px solid var(--ink)"),
    ("", "h1 .no", "margin-left:0"),
    ("", ".hero .lede", "max-width:31rem"),
    ("", ".hero .lede", "margin-top:1.4rem"),
    ("", ".yours+.hero", "padding-top:1.5rem"),
    (TABLET, ".wrap,main", f"padding-left:{MAIN_SIDES}"),
    (TABLET, ".wrap,main", f"padding-right:{MAIN_SIDES}"),
    (TABLET, "main", "padding-top:3rem"),
    (TABLET, "h1", "font-size:3.75rem"),
    (TABLET, ".hero", "padding:4rem 0 3.5rem"),
    (TABLET, ".hero h1", "font-size:8.25rem"),
    (TABLET, ".hero .lede", "max-width:35rem"),
    (TABLET, ".hero .lede", "margin-top:2rem"),
    (TABLET, ".hero .lede", "font-size:1.3125rem"),
    (TABLET, ".yours+.hero", "padding-top:2.5rem"),
]
# The reach HEADLINE is read by (`_reaches_headline`), part by part of each selector list. It read seven exact
# selectors until the step 2 review's N1, whose probes passed every test: `.hero h1 .no` or `h1>.no` with
# `letter-spacing:.2em`, `h1 span` with the same, `.t-front h1{font-size:9rem}`. Now it reads:
# - a part naming the headline (`h1`), its block (`.hero`) or a label (`.yes`, `.no`) in any of its compounds,
#   brackets included (`main .hero h1>.no`, `:where(.hero) span`; a sibling too, so `h1+p` would be held), unless it
#   can match only in the header's name (`.brand`, whose `b.no` is the other NO DEAL) or on another kind of page, by
#   its body's class (ELSEWHERE): one of its compounds names one of them outside brackets, or holds an `:is()` or
#   `:where()` each of whose arguments can match only there (`:is(.t-product,.t-store) h1`, the form the fold-outs'
#   seam is written in; `:is(.t-front,.t-store) h1` is held, and so is `:not(.t-store) h1`, which reaches the front
#   page): its SIZING declarations;
# - a part whose subject is what the headline sits in or inherits from (HEADLINE_ROOTS: the root, the body, main),
#   whatever comes before it, or whose subject is `*` as written (an implied one, as in a bare `::after`, is not read)
#   with nothing before it but such a root or another `*` (`*::before`, `main>*`, `body *`; not `details>*` or
#   `.picker>*`), unless the same: its SIZING declarations;
# - every declaration of such a part's rule when the part's subject is a pseudo-element (`::before`, `::after`,
#   `::first-letter`, `::first-line`, their one-colon forms, any other `::`), which can add words or size a first
#   letter or line;
# - every declaration of a custom property that a held font declaration names (the font stacks), wherever it is set.
# Not read: a part that could reach the headline naming none of these (`span`, `main div`, `main div *`,
# `[class~=no]`, `:first-child`); a property outside SIZING (`position`, `float`, `transform`, `vertical-align`,
# `content` but on a pseudo-element); a custom property named elsewhere than in a font declaration; the faces
# themselves (`@font-face`); and a rule nested in another rule (CSS nesting) or inside `@scope`, which is read by its
# own selector alone, the outer one taken as a group's condition (`.hero{span{letter-spacing:.2em}}` is not read).
HEADLINE_NAMES = re.compile(r"(?<![\w.#-])(?i:h1)(?![\w-])|\.(?:hero|yes|no)(?![\w-])")
HEADLINE_ROOTS = re.compile(r"(?<![\w.#-])(?i:html|body|main)(?![\w-])|:root(?![\w-])|\.(?:js|t-front)(?![\w-])")
# `*` as written, not an attribute's `*=`.
EVERY = re.compile(r"\*(?!=)")
# The end of the text before an `:is()`'s or a `:where()`'s bracket.
IS_OR_WHERE = re.compile(r":(?:is|where)$", re.I)
# The header's name and every kind of page but the front page, by its body's class (`t-<kind>`, shopper.shell.KINDS):
# the store pages' title has a `.yes` of its own, and a product page's `h1` is its product's name.
ELSEWHERE = re.compile(r"\.(?:brand|" + "|".join(re.escape(f"t-{kind}") for kind in KINDS if kind != "front")
                       + r")(?![\w-])")
PSEUDO_ELEMENT = re.compile(r"::|:(?:before|after|first-letter|first-line)(?![\w-])", re.I)
FONT_STACK = re.compile(r"var\(\s*(--[\w-]+)")
# The root element by itself, whose type size sets rem: `html`, `:root`, `.js` (the class the script puts on it) or
# `*` as written (an implied one, as in a bare `::after`, is not read), as a selector part's only compound.
THE_ROOT = re.compile(r"(?<![\w.#-])(?i:html)(?![\w-])|:root(?![\w-])|\.js(?![\w-])|\*(?!=)")
# The properties read as setting a box's size or moving where its lines break, each read without a browser's prefix:
# the type and the glyphs' widths (every font property: a longhand, a variant, a feature, kerning, a variation axis, a
# size adjustment, a width), spacing and case, the line-breaking rules (white space, word and line breaks, wrapping,
# hyphens, an indent), the box's kind, sizing, zoom and direction, its columns (`columns`, `column-count` and
# `column-width`: the step 3 review's probe, `.hero{column-count:2}`, passed every test), and every width, padding,
# margin and edge, physical or logical, with WebKit's old names for the logical ones (`-webkit-padding-start`,
# `-webkit-margin-before`, `-webkit-logical-width`) (the scoped review of fix round 4, M3: `padding-inline:.2em` on
# `h1 .no`, which replaces the label's .14em a side, so widens it .12em, about 8.4 pixels at 4.4rem, and puts the "?"
# off its line at every width up to about 332 pixels (worked out), passed every test).
SIZING = re.compile(r"font(?:-[a-z]+)*"
                    r"|line-height|letter-spacing|word-spacing|text-transform|text-indent|text-rendering"
                    r"|text-size-adjust|text-wrap(?:-mode|-style)?|text-spacing(?:-trim)?|text-autospace"
                    r"|hanging-punctuation|white-space(?:-collapse)?|word-break|overflow-wrap|word-wrap|line-break"
                    r"|hyphens|hyphenate-[a-z-]+|display|box-sizing|zoom|writing-mode|direction"
                    r"|columns|column-count|column-width"
                    r"|(?:(?:min|max)-)?(?:width|inline-size|block-size|logical-width|logical-height)"
                    r"|(?:padding|margin)(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?"
                    r"|-(?:start|end|before|after))?"
                    r"|border(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?"
                    r"|-(?:start|end|before|after))?(?:-width|-style)?")
# A box's width and its side padding, by property: what MAIN_BOX reads.
SIZES = re.compile(r"(?:(?:min|max)-)?(?:width|inline-size)|padding(?:-left|-right|-inline(?:-start|-end)?)?")
# Every cut at a box's edge, as (media, selector, declaration): each `overflow`, or a direction of it, that clips
# (`clip` or `hidden`), each `contain` that holds paint (`paint`, or `content` or `strict`, which include it: paint
# containment clips a box's contents at its edge, CSS Containment 2, sections 2 and 3.4; the W3C's published draft,
# read 2026-12-06), and each `content-visibility` that turns it on (`auto` or `hidden`, the same draft's section 4). A
# cut can hide a focus ring, a label's first frame or a wide table's columns, so each is named:
# the three headings hidden from the eye but read aloud, a label's own rounded corners, and the slaps' two cuts, on the
# front page and on a product page. A later step adds to it by name.
CUTS = [
    ("", "#pick h3", "overflow:hidden"),
    ("", ".t-product section[data-column]:has(.verdict b)>h2", "overflow:hidden"),
    ("", ".tag", "overflow:hidden"),
    (PHONE, "table.front thead", "overflow:hidden"),
    (FRONT_CUT, ".t-front main", "overflow-x:clip"),
    (SLAP_CUT, ".t-product main", "overflow-x:clip"),
]
# The two cuts at main's edge, in the stylesheet's order: the only cuts inside the motion rule.
MAIN_CUTS = [(FRONT_CUT, ".t-front main", "overflow-x:clip"), (SLAP_CUT, ".t-product main", "overflow-x:clip")]
OVERFLOW = re.compile(r"overflow(?:-x|-y|-inline|-block)?")
CLIPS = re.compile(r"(?<![\w-])(?:clip|hidden)(?![\w-])")
PAINTS = re.compile(r"(?<![\w-])(?:paint|content|strict)(?![\w-])")
# A clip margin, with or without a side: it moves a cut outward from the box's edge.
CLIP_MARGIN = re.compile(r"overflow-clip-margin(?:-[a-z-]+)?")
MOVABLE = {"transform", "opacity"}
# The words of a `transition` value that are not the property it eases: easings and behaviours.
EASINGS = {"ease", "ease-in", "ease-out", "ease-in-out", "linear", "step-start", "step-end", "normal", "allow-discrete"}
# An animation's easings by keyword: the transitions' without their two behaviours.
ANIMATION_EASINGS = EASINGS - {"normal", "allow-discrete"}
# The keyframes the stylesheet's animations name: the press's and the headline's slap. So an animation naming
# keyframes of its own (a fade beside the slap, which would undo "both labels are on the page at full colour from the
# first frame") names one the list does not hold. A later step adds to it by name.
ANIMATED = {"press", "slap-yes", "slap-no"}
# The words of an `animation` item that are not its keyframes' name: its count of plays, direction, fill mode and play
# state by keyword, `none`, and the keywords every property takes.
NOT_A_NAME = (ANIMATION_EASINGS | FILL_MODES | {"infinite", "normal", "reverse", "alternate", "alternate-reverse",
              "running", "paused", "initial", "inherit", "unset", "revert", "revert-layer"})
# The rules inside the motion rule that set nothing moving (outside a set of keyframes), as (media, selector, their
# declarations): main's two cuts. A moving rule's still declarations are its own test's (the press's rule whole, the
# slap's origin). A later step adds to it by name.
STILL_RULES = [(media, selector, [declaration]) for media, selector, declaration in MAIN_CUTS]
COMMENT = re.compile(r"/\*.*?\*/", re.S)
FUNCTION = re.compile(r"[\w-]+\([^()]*\)")
KEYFRAMES = re.compile(r"@(?:-[a-z]+-)?keyframes(?![\w-])")
TIME = re.compile(r"(?<![\w.])(-?\d*\.?\d+)(ms|s)(?![\w-])")
BARE = re.compile(r"(?<![\w.%-])\d*\.?\d+(?![\w.%])")
REPEATS = re.compile(r"(?<![\w-])(?:infinite|alternate|reverse|alternate-reverse)(?![\w-])")


def _motion(media: str) -> bool:
    """Inside the motion rule: its prelude alone, or with a group inside it (a set of keyframes, a width's
    condition)."""
    return media == MOTION or media.startswith(MOTION + " @")


def _stage(rule: Rule) -> bool:
    """A keyframe's stage: a rule inside a set of keyframes."""
    return KEYFRAMES.search(rule.media) is not None


def _first_stage(rule: Rule) -> bool:
    return _stage(rule) and all(stage in ("from", "0%") for stage in split(rule.selector, ","))


def _plain(name: str) -> str:
    """A property's name without a browser's prefix (`-webkit-transition` read as `transition`); a custom property
    (`--fill`) as written."""
    return re.sub(r"^-[a-z]+-(?=[a-z])", "", name)


def _unprefixed() -> list[Rule]:
    """The stylesheet's rules with every property's name read without a browser's prefix, so a prefixed move is held
    by the same tests as the plain one."""
    return [rule._replace(declarations=[(_plain(name), value) for name, value in rule.declarations])
            for rule in _rules()]


def _bare(value: str) -> str:
    """A value without its `!important`."""
    return re.sub(r"\s*!\s*important$", "", value).strip()


def _moves(rule: Rule) -> bool:
    """Whether a rule sets something moving: an animation, an eased change, or smooth scrolling (a `scroll-behavior`
    other than `auto`, which eases every jump to an anchor on the page)."""
    return any(_plain(name).startswith(("animation", "transition"))
               or _plain(name) == "scroll-behavior" and _bare(value) != "auto" for name, value in rule.declarations)


def _moving(rule: Rule) -> bool:
    """A rule of motion: one that sets something moving, a set of keyframes or a stage of one, the page-to-page
    transition's own rule or one of its pictures."""
    return (_moves(rule) or _stage(rule) or KEYFRAMES.match(rule.selector) is not None
            or rule.selector.startswith("@view-transition") or "::view-transition-" in rule.selector)


def _unwrapped(value: str) -> str:
    """`value` with its functions taken out (an easing's numbers, a `var()`), the innermost first."""
    while FUNCTION.search(value):
        value = FUNCTION.sub(" ", value)
    return value


def _times(value: str) -> list[float]:
    """The times written in `value`, in seconds, in order."""
    return [float(found[1]) / (1000 if found[2] == "ms" else 1) for found in TIME.finditer(_unwrapped(value))]


def _ends(declarations: list[tuple[str, str]], kind: str) -> list[float]:
    """When each of a rule's animations or eased changes (`kind`) is over, in seconds from its start: its delay and
    duration together, read from the shorthand and the longhands in order, each list repeated as a browser repeats it
    (the shorthand's first time is the duration, its second the delay)."""
    durations, delays = [0.0], [0.0]
    for name, value in declarations:
        if name == kind:
            items = [_times(item) for item in split(value, ",")]
            durations = [times[0] if times else 0.0 for times in items]
            delays = [times[1] if len(times) > 1 else 0.0 for times in items]
        elif name == f"{kind}-duration":
            durations = _times(value) or [0.0]
        elif name == f"{kind}-delay":
            delays = _times(value) or [0.0]
    count = max(len(durations), len(delays))
    return [round(durations[at % len(durations)] + delays[at % len(delays)], 3) for at in range(count)]


def _eased(value: str) -> list[str]:
    """The properties a `transition` value eases: in each of its transitions the words that are not a time, an easing
    or a behaviour; `all` for one that names none (the shorthand's default)."""
    eased = []
    for item in split(value, ","):
        words = [word for word in _unwrapped(item).split() if not TIME.fullmatch(word) and word not in EASINGS]
        eased.extend(words or ["all"])
    return eased


def _eased_by(rule: Rule) -> list[str]:
    """The properties a rule eases: those its `transition` and `transition-property` name; `all` for a rule that sets
    only a transition's longhands (its duration, delay or easing), since `transition-property` starts as `all` (CSS
    Transitions 1, section 2.1, its Initial line; the W3C's published draft, read 2026-12-06)."""
    eased, named = [], False
    for name, value in rule.declarations:
        if name == "transition":
            eased, named = eased + _eased(value), True
        elif name == "transition-property":
            eased, named = eased + split(value, ","), True
    if not named and any(name.startswith("transition-") for name, _ in rule.declarations):
        eased.append("all")
    return eased


def _declaration(name: str, value: str) -> str:
    """A declaration as HIDES writes it: `name:value`, with no space around `!important`'s mark."""
    return name + ":" + re.sub(r"\s*!\s*", "!", value)


def _small(part: str) -> bool:
    """Whether a scale's factor is under a hundredth: nothing left to see (a percentage read as its share)."""
    found = re.fullmatch(r"(-?\d*\.?\d+)(%?)", part)
    return found is not None and abs(float(found[1])) / (100 if found[2] else 1) < .01


def _far(part: str) -> bool:
    """Whether a translate's length takes a box out of sight: its whole size (100% or more), any length in a screen's
    units (vw, vh and their kin), or 100 pixels or more (a rem or an em read as 16 pixels)."""
    found = re.fullmatch(r"(-?\d*\.?\d+)(%|px|r?em|[sld]?v(?:w|h|i|b|min|max))", part)
    if found is None:
        return False
    size, unit = abs(float(found[1])), found[2]
    return size >= 100 if unit in ("%", "px") else size * 16 >= 100 if unit in ("em", "rem") else size > 0


def _hides(name: str, value: str) -> bool:
    """Whether a declaration hides what it is set on: no display, no opacity, hidden, clipped (`clip-path`, or the
    older `clip`), scaled under a hundredth, or moved out of sight (`_far`)."""
    bare = _bare(value)
    if name == "display":
        return bare == "none"
    if name == "opacity":
        return re.fullmatch(r"(?:0+\.?0*|0*\.0+)%?", bare) is not None
    if name == "visibility":
        return bare in ("hidden", "collapse")
    if name == "clip-path":
        return bare != "none"
    if name == "clip":
        return bare != "auto"
    if name == "transform":
        scales = [part for found in re.finditer(r"\bscale(?:[XYZ]|3d)?\(([^)]*)\)", bare)
                  for part in split(found[1], ",")]
        moves = [part for found in re.finditer(r"\btranslate(?:[XYZ]|3d)?\(([^)]*)\)", bare)
                 for part in split(found[1], ",")]
        return any(_small(part) for part in scales) or any(_far(part) for part in moves)
    return False


def _still(part: str) -> bool:
    """A selector part naming what never moves (the design's S10): a badge, a plain label, the scanner's view, a store
    page's title, or any title but the front page's headline."""
    h1 = re.search(r"(?<![\w.#-])h1(?![\w-])", part)
    return bool(re.search(r"\.(?:badges?|none|scan-view)(?![\w-])", part)
                or h1 and (re.search(r"\.t-store(?![\w-])", part)
                           or not re.search(r"\.hero(?![\w-])", part[:h1.start()])))


def _cuts(name: str, value: str) -> bool:
    """Whether a declaration cuts what passes its box's edge: an `overflow`, or a direction of it, that clips, a
    `contain` that holds paint, or a `content-visibility` that turns paint containment on."""
    return (OVERFLOW.fullmatch(name) is not None and CLIPS.search(_bare(value)) is not None
            or name == "contain" and PAINTS.search(_bare(value)) is not None
            or name == "content-visibility" and _bare(value) in ("auto", "hidden"))


def _cut() -> list[tuple[str, str, str]]:
    """Every cut in the stylesheet, as CUTS writes it."""
    return [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
            for name, value in rule.declarations if _cuts(name, value)]


def _subject(part: str) -> str:
    """A selector part's last compound: what its rule is set on (`main` in `.t-product main`)."""
    return re.split(r"\s*[>+~]\s*|\s+", part.strip())[-1]


def _compounds(part: str) -> list[str]:
    """A selector part's compounds, left to right, cut at each combinator (a space, `>`, `+`, `~`) outside brackets and
    quotes: `:where(.hero h1)` is one compound, and the last is the part's subject (`.no` in `main .hero h1>.no`)."""
    found, depth, quote, buffer = [], 0, None, ""
    for char in part:
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif depth == 0 and (char.isspace() or char in ">+~"):
            found.append(buffer)
            buffer = ""
            continue
        buffer += char
    return [compound for compound in [*found, buffer] if compound]


def _outside(compound: str) -> str:
    """A compound without what its brackets hold: `:not(.t-store)` names no `.t-store` here."""
    while (bare := re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", compound)) != compound:
        compound = bare
    return compound


def _is_or_where(compound: str) -> list[str]:
    """What each `:is()` or `:where()` of a compound holds, outside its other brackets: `.t-store` in
    `:is(.t-store)h1`, nothing in `:not(:is(.t-store))`."""
    found, depth, quote, start = [], 0, None, None
    for at, char in enumerate(compound):
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "([":
            if depth == 0 and char == "(" and IS_OR_WHERE.search(compound[:at]):
                start = at + 1
            depth += 1
        elif char in ")]":
            depth -= 1
            if depth == 0 and start is not None:
                found.append(compound[start:at])
                start = None
    return found


def _elsewhere(selector: str) -> bool:
    """Whether a selector part, or an argument of an `:is()` or `:where()` in one, can match only in the header's name
    or on another kind of page (ELSEWHERE): one of its compounds names one outside brackets, or holds an `:is()` or
    `:where()` each of whose arguments can; a `:not()` never does (`:not(.t-store) h1` reaches the front page)."""
    return any(ELSEWHERE.search(_outside(compound))
               or any(held.strip() and all(_elsewhere(argument) for argument in split(held, ","))
                      for held in _is_or_where(compound))
               for compound in _compounds(selector))


def _reaches_headline(part: str) -> bool:
    """Whether HEADLINE reads a selector part (HEADLINE_NAMES' note): one naming the headline, its block or a label in
    any compound, or whose subject is what the headline sits in or inherits from, or is `*` as written with nothing
    before it but those or another `*`; and none that can match only in the header's name or on another kind of page
    (`_elsewhere`)."""
    if _elsewhere(part):
        return False
    *before, subject = _compounds(part)
    return (any(HEADLINE_NAMES.search(compound) for compound in [*before, subject])
            or HEADLINE_ROOTS.search(subject) is not None
            or EVERY.search(subject) is not None
            and all(HEADLINE_ROOTS.search(compound) or EVERY.search(compound) for compound in before))


def _headline() -> list[tuple[str, str, str]]:
    """What HEADLINE holds, read from the stylesheet in its order (HEADLINE_NAMES' note): of each rule with a part
    that reaches the headline, its SIZING declarations (matched without a prefix, written as they are), or all of them
    when such a part's subject is a pseudo-element; and every declaration of a font stack a held font declaration
    names, wherever it is set."""
    def held(stacks: set[str]) -> list[tuple[str, str, str]]:
        found = []
        for rule in _rules():
            parts = [part for part in split(rule.selector, ",") if _reaches_headline(part)]
            whole = any(PSEUDO_ELEMENT.search(_outside(_compounds(part)[-1])) for part in parts)
            found += [(rule.media, rule.selector, _declaration(name, value)) for name, value in rule.declarations
                      if parts and (whole or SIZING.fullmatch(_plain(name))) or name in stacks]
        return found
    stacks = {name for *_, declaration in held(set()) if declaration.startswith("font")
              for name in FONT_STACK.findall(declaration)}
    return held(stacks)


def _timing(item: str) -> tuple[list[float], list[str], list[str]]:
    """One item of an `animation` value as the slap's test reads it: its times in seconds (its duration, then its
    delay), its easing and its fill mode, each as written. Its count of plays, its direction and its play state are
    left to the tests that hold every move (test_nothing_repeats, test_every_move_ends_at_the_page)."""
    words = VALUE_WORDS.findall(item)
    easings = [word for word in words if "(" in word or word in ANIMATION_EASINGS]
    return _times(item), easings, [word for word in words if word in FILL_MODES]


def test_one_motion_rule_screen_only():
    """Every move sits in one block, the motion rule, at the stylesheet's top level: on a screen only, and only when
    the visitor has not asked the device for less motion. Counted in the text, its comments taken out, a space before
    the brace counted too: the parser gives the rules of two blocks with one prelude alike."""
    css = COMMENT.sub("", SHEET.read_text(encoding="utf-8"))
    found = [match.start() for match in re.finditer(re.escape(MOTION) + r"\s*\{", css)]
    assert len(found) == 1
    before = STRING.sub("", css[:found[0]])
    assert before.count("{") == before.count("}")


def test_every_move_sits_in_the_motion_rule():
    """Every animation and eased change, every set of keyframes and the page-to-page transition's rules are the motion
    rule's, so in print and with reduce motion nothing moves."""
    outside = [(rule.media, rule.selector) for rule in _unprefixed() if _moving(rule) and not _motion(rule.media)]
    assert outside == []


def test_a_move_changes_transform_or_opacity_only():
    """A keyframe's stage declares `transform` or `opacity` and nothing else; an eased change names only those two,
    never `all`, and a rule that sets only a transition's longhands eases `all` (`_eased_by`)."""
    stages = [(rule.media, rule.selector) for rule in _unprefixed() if _stage(rule)
              and (not rule.declarations or {name for name, _ in rule.declarations} - MOVABLE)]
    eased = [(rule.selector, kind) for rule in _unprefixed() for kind in _eased_by(rule)
             if kind not in MOVABLE | {"none"}]
    assert stages == [] and eased == []


def test_every_move_ends_at_the_page():
    """Every move ends, at the element's own look: no set of keyframes has an end stage (`to`, `100%`), and no move is
    paused or given a timeline of its own (`animation-play-state`, `paused` in the shorthand, `animation-timeline`),
    which would hold a first stage for good or move with the scroll. So the page at rest is the page without the
    motion rule."""
    ends = [(rule.media, rule.selector) for rule in _rules() if _stage(rule)
            if any(re.fullmatch(r"to|100(?:\.0*)?%", stage) for stage in split(rule.selector, ","))]
    held = [(rule.selector, name) for rule in _unprefixed() for name, value in rule.declarations
            if name in ("animation-play-state", "animation-timeline")
            or name == "animation" and re.search(r"(?<![\w-])paused(?![\w-])", _unwrapped(value))]
    assert ends == [] and held == []


def test_nothing_repeats():
    """Each move plays once: nothing infinite, alternating or reversed, and no count of plays, written as its own
    declaration or as a bare number in an `animation` value (its functions, an easing's numbers, taken out)."""
    declared = [(rule.selector, name, value) for rule in _unprefixed() for name, value in rule.declarations]
    repeats = [entry for entry in declared if REPEATS.search(STRING.sub("", entry[2]))]
    counted = [entry for entry in declared if entry[1] == "animation-iteration-count"
               or entry[1] == "animation" and BARE.search(_unwrapped(entry[2]))]
    assert repeats == [] and counted == []


def test_each_move_is_over_within_1_4_s():
    """Each animation and eased change is over within 1.4 s of its start, its delay and duration together; a move
    LONGER names is over exactly at its pinned end."""
    late = [(rule.media, rule.selector, end) for rule in _unprefixed() for kind in ("animation", "transition")
            for end in _ends(rule.declarations, kind) if end > 1.4 and end != LONGER.get(rule.selector)]
    assert late == []


def test_what_may_hide_is_a_named_list():
    """The design's C3: nothing hides a chart's data, a label or a price at rest, or after its one move. Outside a
    keyframe's first stage, which always ends at the whole page, what hides is HIDES, by name: no display, no opacity,
    hidden, a clip, a scale under a hundredth, or a move out of sight (`_far`)."""
    hiding = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed() if not _first_stage(rule)
              for name, value in rule.declarations if _hides(name, value)]
    assert sorted(hiding) == sorted(HIDES)


def test_press_reaches_a_deals_and_a_no_deals_label_alone():
    """Press reaches a product's Deal and No deal labels, the whole label: the one rule naming it has their selector.
    No rule that moves anything names a badge, a plain label, the scanner's view, a store page's title or any title but
    the front page's headline (the design's S10)."""
    pressing = [rule.selector for rule in _unprefixed() for name, value in rule.declarations
                if name in ("animation", "animation-name")
                and re.search(r"(?<![\w-])press(?![\w-])", _unwrapped(value))]
    assert pressing == [PRESSED]
    still = [part for rule in _rules() if _moves(rule) for part in split(rule.selector, ",") if _still(part)]
    assert still == []


def test_press_lands_tilted_3_degrees_and_10_percent_large_in_0_28_s():
    """The owner's pick of 2026-12-06, "Bigger", over the quiet press (3% large in 0.16 s), which could not be seen in
    use: a label lands from 3 degrees anticlockwise and 10% large in 0.28 s, easing in, so it holds its tilt and lands
    at the end; held at its first stage from the first frame (`backwards`)."""
    stages = [(rule.media, rule.selector, rule.declarations) for rule in _rules()
              if re.search(r"(?:^| )@(?:-[a-z]+-)?keyframes press$", rule.media)]
    assert stages == [(f"{MOTION} @keyframes press", "from", [("transform", "rotate(-3deg) scale(1.1)")])]
    pressed = [(rule.media, rule.declarations) for rule in _rules() if rule.selector == PRESSED]
    assert pressed == [(MOTION, [("animation", "press .28s cubic-bezier(.55,0,.85,.45) backwards")])]


def test_the_slap_is_the_front_pages_headline_alone():
    """The stronger slap reaches the front page's DEAL and NO DEAL alone, each with its own keyframes (the design's "2.
    Press", "Only the front page's headline"; S10): the rules naming `slap-yes` or `slap-no` are SLAPPED, each naming
    the one SLAPPED gives it, once. They name the headline inside the front page's top block (`.hero`): `h1 .yes`
    alone would also slap the green word in a store page's title (`<h1 id="deals">`), which stays still, as every
    store page's title does (`.t-store h1`: MOVES, and the still half of
    test_press_reaches_a_deals_and_a_no_deals_label_alone)."""
    slapping = sorted((rule.selector, name) for rule in _unprefixed() for prop, value in rule.declarations
                      if prop in ("animation", "animation-name") for name in SLAPS.findall(_unwrapped(value)))
    assert slapping == sorted(SLAPPED.items())


def test_the_slap_turns_and_grows_from_the_left_edge():
    """The front page's headline, the stronger slap (the design's "2. Press"): DEAL starts 5 degrees anticlockwise and
    16% large and is flat in 0.3 s; NO DEAL starts 4 degrees clockwise and 16% large, holds so for 0.22 s and is flat
    0.3 s after that, 0.52 s in all; both ease in, as a product's label does. Each turns and grows from its left edge
    (`transform-origin:0`), into the page, so its first frame stays inside the screen's left edge (S08). Both are held
    at their first stage from the first frame (`backwards`): NO DEAL is tilted and large through its delay, never flat
    and then slapped. Each label's rule is the motion rule's alone and sets the slap in one `animation`, which no
    longhand changes or holds; it sets nothing else on the label but its origin (no size, place, scale or opacity), so
    the page at rest is the page without the motion rule. Which rule names which keyframes is the test above's; a count
    of plays, a direction and a play state are the tests' that hold every move (`_timing`), as an eased change is."""
    stages = [(rule.media, rule.selector, rule.declarations) for rule in _rules()
              if rule.media in (f"{MOTION} @keyframes slap-yes", f"{MOTION} @keyframes slap-no")]
    assert stages == [(f"{MOTION} @keyframes slap-yes", "from", [("transform", "rotate(-5deg) scale(1.16)")]),
                      (f"{MOTION} @keyframes slap-no", "from", [("transform", "rotate(4deg) scale(1.16)")])]
    slapped = [rule for rule in _unprefixed() if rule.selector in SLAPPED]
    assert [(rule.media, rule.selector) for rule in slapped] == [(MOTION, ".hero .yes"), (MOTION, ".hero .no")]
    found = {}
    for rule in slapped:
        rest = [(name, value) for name, value in rule.declarations if not name.startswith(("animation", "transition"))]
        animations = [(name, value) for name, value in rule.declarations if name.startswith("animation")]
        items = [item for _, value in animations for item in split(value, ",") if SLAPS.search(item)]
        found[rule.selector] = (rest, [name for name, _ in animations], [_timing(item) for item in items])
    ease, origin = "cubic-bezier(.55,0,.85,.45)", [("transform-origin", "0")]
    assert found == {".hero .yes": (origin, ["animation"], [([.3], [ease], ["backwards"])]),
                     ".hero .no": (origin, ["animation"], [([.3, .22], [ease], ["backwards"])])}


def test_the_slap_fits_a_320_pixel_screen():
    """On a screen under 22.5rem the slap starts 6% large, not 16%, at the same angles (NARROW's note: at 320 pixels
    NO DEAL's first frame at 16% passed the screen's right edge). Its two sets of keyframes sit in NARROW inside the
    motion rule, after the wide ones: of two sets of keyframes with one name the last in the stylesheet's order wins
    (CSS Animations 1, section 3; the W3C's published draft, read 2026-12-06), so the narrow ones, written first, would
    never play. They are the only other sets of the slap's keyframes."""
    found = [(at, rule) for at, rule in enumerate(_rules()) if SLAP_STAGE.search(rule.media)]
    wide = [at for at, rule in found if rule.media in (f"{MOTION} @keyframes slap-yes", f"{MOTION} @keyframes slap-no")]
    narrow = [(at, rule) for at, rule in found if at not in wide]
    assert [(rule.media, rule.selector, rule.declarations) for _, rule in narrow] == [
        (f"{MOTION} {NARROW} @keyframes slap-yes", "from", [("transform", "rotate(-5deg) scale(1.06)")]),
        (f"{MOTION} {NARROW} @keyframes slap-no", "from", [("transform", "rotate(4deg) scale(1.06)")])]
    assert wide and min(at for at, _ in narrow) > max(wide)


def test_what_may_cut_is_a_named_list():
    """A box that cuts what passes its edge can cut off a focus ring, a label's first frame or a wide table's columns:
    every `overflow`, or a direction of it, that clips (`clip` or `hidden`), every `contain` that holds paint (`paint`,
    `content` or `strict`), and every `content-visibility` that turns paint containment on (`auto` or `hidden`), is
    CUTS, by name."""
    assert sorted(_cut()) == sorted(CUTS)


def test_a_slapped_label_never_widens_the_page():
    """A slapped label's first frame is larger than the label and tilted, so where a product page's main meets the
    screen's edges, or nearly, it passes them, and a phone drew the whole page smaller to hold it (its first frames
    passed the screen by 10 to 12 pixels a side, and 390 pixels wide became 400 or 402). Main cuts it at its own edge,
    and nothing else in the motion rule cuts but the front page's main, for its headline's slap (the next test):
    sideways alone, `overflow-x:clip`, never `hidden`, no other `overflow` on main (`hidden`, or `auto` or `scroll` up
    and down, makes main a box that scrolls: measured in headless Chrome 158),
    and no clip margin on main (`overflow-clip-margin` moves the cut outward, and at 390 the page widens again: the
    review of fix round 3, M4); never at the page's root or body (a body-wide cut can hide a focus ring or a wide
    table, the design's "2. Press"), the body named by its tag or by its page's class (`.t-product`, or any `.t-`
    class); inside the motion rule, so with reduce motion and in print nothing moves and nothing is cut; and only up to
    SLAP_WIDTH: wider, main's edge is inside the screen, the label's first frame fits on it, and a cut at main's edge
    would nick the label."""
    cuts = _cut()
    assert [cut for cut in cuts if _motion(cut[0])] == MAIN_CUTS
    on_main = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
               for name, value in rule.declarations if OVERFLOW.fullmatch(name) or CLIP_MARGIN.fullmatch(name)
               for part in split(rule.selector, ",") if re.match(r"main(?![\w-])", _subject(part))]
    assert on_main == MAIN_CUTS
    rooted = [cut for cut in cuts for part in split(cut[1], ",")
              if re.match(r"(?:html|body)(?![\w-])", _subject(part)) or ":root" in _subject(part)
              or re.search(r"\.t-[\w-]", _subject(part))]
    assert rooted == []


def test_the_slapped_headline_never_widens_the_front_page():
    """The front page's DEAL and NO DEAL are slapped on 16% large and tilted, and NO DEAL's first frame passed the
    screen's right edge at widths where the whole headline first fits on one line (FRONT_WIDTH's note), where a phone
    would draw the whole page smaller to hold it, as on a product page (the test above). The front page's main
    (`<body class="t-front">`) cuts it at its own edge as a product page's main does: sideways alone, `overflow-x:clip`
    on `.t-front main` and nothing else naming the front page, never its root, body or class alone and with no clip
    margin (the test above), inside the motion rule, and only up to FRONT_WIDTH, past the widest width measured
    passing (FRONT_WIDEST): wider, every first frame fits on the screen, and a cut at main's edge would only trim the
    slap."""
    front = [cut for cut in _cut() if re.search(r"\.t-front(?![\w-])", cut[1])]
    assert front == [(FRONT_CUT, ".t-front main", "overflow-x:clip")]
    assert float(FRONT_WIDTH.removesuffix("rem")) * 16 > FRONT_WIDEST


def test_main_is_the_box_the_slaps_cut_was_measured_on():
    """SLAP_WIDTH holds only while main is as it was measured: at most 72rem wide, with 2rem of padding a side from
    48rem up. Wider, or with less padding, a label's first frame passes the screen past SLAP_WIDTH, where nothing cuts
    it, and the page would widen again (with main 76rem wide and the script blocked, from 1,216 pixels, worked out in
    the review of fix round 3, M3). Read from the stylesheet: every width and side padding main is given, in order, is
    MAIN_BOX."""
    box = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
           for name, value in rule.declarations if SIZES.fullmatch(name)
           for part in split(rule.selector, ",") if re.match(r"main(?![\w-])", _subject(part))]
    assert box == MAIN_BOX


def test_the_headline_is_the_size_its_slap_was_measured_at():
    """The headline's slap fits a 320-pixel screen at 6% (NARROW) and passes the screen's edge only where the front
    page's main cuts it, both measured against the headline's type and its labels' box at rest: HEADLINE, read from
    the stylesheet in its order by reach (HEADLINE_NAMES' note): each sizing declaration of a rule naming the headline,
    its block or a label, or set on what the headline sits in or inherits from, every declaration of such a rule on a
    pseudo-element, and the font stacks. Larger type, wider spacing, a thicker edge, added words or other line breaks
    (`text-wrap`) move where NO DEAL's first frame meets the screen's edge (the step 2 review's probe:
    `letter-spacing:.2em` on `h1 .no` passed every other test; its N1: the same on `.hero h1 .no`, `h1>.no` or
    `h1 span`, and `font-size:9rem` on `.t-front h1`, passed this one too), so a change here means sweeping the first
    frame again, or saying why the change cannot move it."""
    assert _headline() == HEADLINE


def test_the_headlines_question_mark_stays_on_no_deals_line():
    """Below 48rem the headline shrinks with the screen just as far as NO DEAL's label and the "?" need to share a line
    (QMARK_EM, QMARK_EDGES) with QMARK_MARGIN to spare, no further (a twentieth of a pixel of type allowed for the
    factor's rounding), and not at all from QMARK_FULL up, the first width at which 4.4rem leaves the margin: worked out
    from the stylesheet's own `.hero h1` size at every phone width from 280 to 767 pixels, main 1rem from the screen's
    edges a side (MAIN_BOX). QMARK_FITS, where the "?" fitted at 4.4rem with no margin, is the measure the others stand
    on. From 48rem the tablet's 8.25rem wins (HEADLINE). Where NO DEAL's label would end the first line, the balanced
    lines (HEADLINE's `text-wrap:balance`) keep the "?" with it, not the size. The pixels are worked out with rem at 16
    (the cap times 16; main's 1rem a side, which the size's own `2rem` stands for, as 32): nothing in the stylesheet
    sets the root's type size (a `font` or `font-size` on `html`, `:root`, `.js` or `*` as a part's only compound,
    THE_ROOT), so rem is the browser's default type size, which the measures took as 16 pixels; and the body's margin
    is 0 (HEADLINE), so the line is the screen less main's padding."""
    root = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
            for name, value in rule.declarations if name in ("font", "font-size")
            if any(len(_compounds(part)) == 1 and THE_ROOT.search(part) for part in split(rule.selector, ","))]
    assert root == []
    sizes = [value for rule in _unprefixed() if rule.media == "" and rule.selector == ".hero h1"
             for name, value in rule.declarations if name == "font-size"]
    assert len(sizes) == 1
    found = re.fullmatch(r"min\((\d*\.?\d+)rem,\(100vw - 2rem - (\d*\.?\d+)px\)\*(\d*\.?\d+)\)", sizes[0])
    assert found, sizes[0]
    cap, fixed, factor = (float(part) for part in found.groups())
    assert cap * 16 == 70.4
    line = QMARK_EM * 70.4 + QMARK_EDGES   # NO DEAL's label and the "?" at 4.4rem
    assert line <= QMARK_FITS - 32 < line + 1
    assert QMARK_FULL - 1 - 32 < line + QMARK_MARGIN <= QMARK_FULL - 32
    crowded, smaller, shrunk = [], [], []
    for width in range(280, 768):
        size = min(cap * 16, (width - 32 - fixed) * factor)
        needed = min(70.4, (width - 32 - QMARK_EDGES - QMARK_MARGIN) / QMARK_EM)
        if QMARK_EM * size + QMARK_EDGES > width - 32 - QMARK_MARGIN:
            crowded.append(width)
        if size < needed - .05:
            smaller.append(width)
        if width >= QMARK_FULL and size != 70.4:
            shrunk.append(width)
    assert crowded == [] and smaller == [] and shrunk == []
    assert ("", ".wrap,main", "padding:0 1rem") in MAIN_BOX and ("", "body", "margin:0") in HEADLINE


def _named(name: str, value: str) -> list[str]:
    """The keyframes an `animation` or `animation-name` declaration names: in each item of the shorthand the word that
    is not a time, a number, an easing or another keyword (NOT_A_NAME); each item of the longhand but `none`."""
    if name == "animation-name":
        return [item for item in split(value, ",") if item not in NOT_A_NAME | {"none"}]
    if name != "animation":
        return []
    return [word for item in split(value, ",") for word in VALUE_WORDS.findall(item)
            if "(" not in word and not TIME.fullmatch(word) and not BARE.fullmatch(word)
            and word not in NOT_A_NAME | {"none"}]


def test_every_animation_names_pinned_keyframes():
    """Every animation names keyframes ANIMATED holds: one added beside a pinned one (a second item in the slap's
    `animation`) can move a label only through keyframes of its own, which the list does not hold (the step 2 review's
    probes: a fade beside DEAL's slap, and `hold .1s 1.2s backwards` beside NO DEAL's, passed every other test). The
    stages of each are their own tests' (the press's, the slap's, the slap on the narrowest screens)."""
    named = {keyframes for rule in _unprefixed() for name, value in rule.declarations
             for keyframes in _named(name, value)}
    assert named and named <= ANIMATED       # which rule names which is the press's test's and the slap's


def test_the_motion_rule_holds_no_still_rule_but_the_named():
    """The motion rule changes the page only while something moves: outside its sets of keyframes, every rule in it
    that sets nothing moving is STILL_RULES, by name, with its declarations (main's two cuts). A still rule there, under
    any selector, would change the page at rest for visitors who allow motion alone (the step 2 review's probe:
    `.hero h1{opacity:.5}` there, half the headline's contrast for them alone, below WCAG 2.2 AA, passed every other
    test). A moving rule's still declarations are held by its own test. So the page at rest is the page without the
    motion rule (test_every_move_ends_at_the_page)."""
    still = [(rule.media, rule.selector, [_declaration(name, value) for name, value in rule.declarations])
             for rule in _unprefixed() if _motion(rule.media) and not _stage(rule) and not _moves(rule)]
    assert still == STILL_RULES


def test_only_the_named_rules_move():
    """Only the rules MOVES names set anything moving, one rule each: a second rule for a moving label (the press
    slowed, held back or paused for one kind), a move on anything else (every element, a store page's title) or an
    eased change that answers hover adds a rule the list does not hold."""
    moving = [rule.selector for rule in _unprefixed() if _moves(rule)]
    assert sorted(moving) == sorted(MOVES)


def _names_a_fold_out(rule: Rule) -> bool:
    return any(FOLD_OUT.search(part) for part in split(rule.selector, ","))


def _draws_a_seam(rule: Rule) -> bool:
    """Whether a rule draws a fold-out's seam or corner: it names a fold-out (FOLD_OUT) and is set on a pseudo-element
    of it, or declares what the seam's and the corner's rules declare (SEAM_DRAWS), or a dashed edge."""
    parts = [part for part in split(rule.selector, ",") if FOLD_OUT.search(part)]
    return bool(parts) and (any(PSEUDO_ELEMENT.search(_outside(_compounds(part)[-1])) for part in parts)
                            or any(SEAM_DRAWS.fullmatch(name) or re.search(r"(?<![\w-])dashed(?![\w-])", value)
                                   for name, value in rule.declarations))


def test_a_fold_outs_seam_is_dashed_closed_and_solid_open():
    """The design's "F3, bold": on a product page and a store page a fold-out ends in a seam, its bottom edge drawn as
    the page's rule is (`--rule`, 2.5 pixels of ink) but dashed while it is closed, a perforation, and solid once it is
    open, so the two states differ with nothing moving. Every other page's fold-outs keep the plain rule. Every bottom
    edge set by a rule whose subject is a `details` tag, at any width or in print, is one of those three, so no such
    rule redraws the seam (a rule whose subject names no tag, as `[open]`, is not read)."""
    assert _declared(SEAM) == {"position": "relative", "border-bottom": "2.5px dashed var(--ink)"}
    assert _declared(OPEN_SEAM) == {"border-bottom-style": "solid"}
    assert dict(_roots()[0].declarations)["--rule"] == "2.5px solid var(--ink)"
    edges = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
             for name, value in rule.declarations if BOTTOM_EDGE.fullmatch(name)
             if any(re.match(r"(?i:details)(?![\w-])", subject) and not PSEUDO_ELEMENT.search(_outside(subject))
                    for subject in (_compounds(part)[-1] for part in split(rule.selector, ",")))]
    assert edges == [("", "details", "border-bottom:var(--rule)"), ("", SEAM, "border-bottom:2.5px dashed var(--ink)"),
                     ("", OPEN_SEAM, "border-bottom-style:solid")]


def test_the_corner_turns_and_nothing_else_moves():
    """The design's "F3, bold": the corner straightens into a rule down the edge in 0.12 s. Its "The words appear at
    once; the heading does not move" is not held here: the heading's place was measured on the build (Task 3.1,
    headless Chrome 158: the same closed, mid-turn and open), and this test holds only the last sentence below toward
    it. From the fold-out's top a rule runs down the page's gutter (GUTTER), 2.5 pixels wide and 11 pixels left of the
    fold-out's edge, to the seam's foot. The corner (CORNER), placed from the heading (its `position:relative`), is an
    11-by-2.5-pixel bar on the seam (the heading's foot is the seam's top while the fold-out is closed) from that rule
    in to the fold-out's edge; open, it is turned a quarter clockwise (TURNED) about the middle of its first 2.5 pixels
    (`1.25px 50%`), so it lies on the gutter rule, running 11 pixels down from the heading's foot. The only eased
    change or animation in a rule naming a fold-out is the corner's turn, `transform .12s`, in the motion rule alone;
    and no rule naming a fold-out sets a height (`height`, `block-size`, their least and most) but the corner's own
    2.5 pixels, so the fold-out opens at once, as it does with no stylesheet."""
    assert _declared(GUTTER) == {"content": '""', "position": "absolute", "left": "-11px", "top": "0",
                                 "bottom": "-2.5px", "width": "2.5px", "background": "var(--ink)",
                                 "pointer-events": "none"}
    assert _declared(SEAM_PAGES + "summary") == {"position": "relative"}
    assert _declared(CORNER) == {"content": '""', "position": "absolute", "left": "-11px", "bottom": "-2.5px",
                                 "width": "11px", "height": "2.5px", "background": "var(--ink)",
                                 "transform-origin": "1.25px 50%", "pointer-events": "none"}
    assert _declared(TURNED) == {"transform": "rotate(90deg)"}
    fold = [rule for rule in _unprefixed() if _names_a_fold_out(rule)]
    moving = [(rule.media, rule.selector, rule.declarations) for rule in fold if _moves(rule)]
    assert moving == [(MOTION, CORNER, [("transition", "transform .12s")])]
    heights = [(rule.media, rule.selector, _declaration(name, value)) for rule in fold
               for name, value in rule.declarations if HEIGHTS.fullmatch(name)]
    assert heights == [("", CORNER, "height:2.5px")]


def test_a_store_pages_fold_out_starts_at_its_lists_last_rule():
    """A store page's list ends on a hairline: each row's bottom edge, a cell's on a desktop and the row's own on a
    phone. A plain fold-out starts 24 pixels lower with a hairline of its own, so under the list "How a deal passes"
    stood between two rules with an empty band above it, which read as an empty row (q41; measured in headless Chrome
    159 on the golden pages, 2026-12-29: 24 pixels from rule to rule at 320 and 390 pixels, 24.5 at 1,280). On a store
    page the fold-out takes neither the space nor the edge, so it starts at the list's last rule; a product page's
    keeps its edge, under facts that are ruled above, not below; every other page's keeps both."""
    plain = _declared("details")
    assert (plain["margin-top"], plain["border-top"]) == ("1.5rem", "1px solid var(--line)")
    assert _declared(".t-store details") == {"margin-top": "0", "border-top": "0"}
    assert _declared("section[data-column]>details") == {"margin-top": "0"}
    hairline = "1px solid var(--line)"
    assert _declared("th,td")["border-bottom"] == hairline                    # a desktop's row: each cell's edge
    (row,) = [rule for rule in _rules() if rule.media == PHONE and rule.selector == "table.front tr"]
    assert dict(row.declarations)["border-bottom"] == hairline                 # a phone's row: its own edge
    (cells,) = [rule for rule in _rules() if rule.media == PHONE and rule.selector == "table.front th,table.front td"]
    assert dict(cells.declarations)["border"] == "0"                           # so a phone's row has the one rule
    # no other rule whose subject is a `details` tag sets the space above it or its top edge, at any width
    top = re.compile(r"margin(?:-(?:top|block|block-start))?"
                     r"|border(?:-(?:top|block|block-start))?(?:-(?:style|width|color))?")
    tops = [(rule.media, rule.selector) for rule in _unprefixed()
            if any(top.fullmatch(name) for name, _ in rule.declarations)
            and any(re.match(r"(?i:details)(?![\w-])", subject) and not PSEUDO_ELEMENT.search(_outside(subject))
                    for subject in (_compounds(part)[-1] for part in split(rule.selector, ",")))]
    assert tops == [("", "details"), ("", "section[data-column]>details"), ("", ".t-store details")]


def test_the_seam_dresses_product_and_store_pages_alone():
    """The seam and the corner dress every fold-out of a product page ("How this is worked out", in each store's
    part) and of a store page ("How a deal passes"), and no other page's: the method page's fold-outs keep the plain
    rule. Every rule that draws them (`_draws_a_seam`) is SEAM_RULES, and every part of each of their selectors starts
    with the two pages' body classes (SEAM_PAGES)."""
    drawn = [(rule.media, rule.selector) for rule in _unprefixed() if _draws_a_seam(rule)]
    assert drawn == SEAM_RULES
    assert [part for _, selector in drawn for part in split(selector, ",") if not part.startswith(SEAM_PAGES)] == []


def test_the_corner_takes_no_tap():
    """The corner and the gutter rule are drawn in the page's gutter, outside the fold-out's heading, and both let a
    press through to what is under them, main (`pointer-events:none`); no other rule naming a fold-out sets it. The
    corner is the heading's own pseudo-element, so a click on it would open or close the fold-out from the gutter, where
    nothing says it would. Measured in headless Chrome 158 on the build of the day 3 December 2026, made on 8 December,
    at 320 pixels: a mouse click at the corner's middle opened the fold-out when the corner took clicks and did nothing
    with this rule; a phone's tap there opened it either way (Chrome's touch adjustment, presumably, moving it onto the
    heading). The gutter rule is the fold-out's own, which a click does not open or close; it lets a press through as
    the corner does."""
    taps = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed() if _names_a_fold_out(rule)
            for name, value in rule.declarations if name == "pointer-events"]
    assert taps == [("", GUTTER, "pointer-events:none"), ("", CORNER, "pointer-events:none")]


def _on_a_heading(part: str) -> bool:
    """Whether a selector part naming a fold-out (FOLD_OUT) can be set on a fold-out's heading itself: its subject is
    `summary` by its tag, or names no element (`details>*`, `details :focus-visible`), but not the fold-out's body
    (`details>:not(summary)`) or a pseudo-element (the seam's tests hold those: a marker taken away through `::marker`
    or `::-webkit-details-marker` is a rule SEAM_RULES does not name)."""
    subject = _compounds(part)[-1]
    tag = re.match(r"[a-z][\w-]*", _outside(subject), re.I)
    return (FOLD_OUT.search(part) is not None and not PSEUDO_ELEMENT.search(_outside(subject))
            and not re.search(r":not\(\s*summary\s*\)", subject, re.I)
            and (tag is None or tag[0].lower() == "summary"))


def test_a_fold_outs_own_marker_and_focus_ring_stay():
    """The design's "F3, bold": "The fold-out's own marker and focus ring stay". No rule naming a fold-out and set on
    its heading (`_on_a_heading`) declares a `display`, a list style or an outline (MARKER_OR_RING), so no rule naming a
    fold-out takes the browser's own marker or `:focus-visible`'s ink ring off its heading (a rule that names none, as
    `main :focus-visible{outline:0}`, is not read here) (the step 3 review's m1:
    `summary{list-style:none}` and `summary{display:block}`, each of which takes the marker away, and
    `summary:focus-visible{outline:0}`, which takes the ring off every fold-out's heading, passed every test)."""
    found = [(rule.media, rule.selector, _declaration(name, value)) for rule in _unprefixed()
             if any(_on_a_heading(part) for part in split(rule.selector, ","))
             for name, value in rule.declarations if MARKER_OR_RING.fullmatch(name)]
    assert found == []


def test_print_leaves_out_the_controls():
    hidden = {selector for rule in _rules() if rule.media == PRINT and ("display", "none") in rule.declarations
              for selector in split(rule.selector, ",")}
    assert hidden == {".store", ".search", ".scan", ".letters", ".toc", ".deals>input", ".deals>label", ".yours"}


def test_the_english_line_is_styled_and_printed():
    """The model's English name (q50, the product-names plan's Task 18 and its ruling T18-R9): its line, the product
    page's `li.english` and a search result's `span.english`, is the one rule `.english`, a line of its own,
    small and muted with the existing --ink-2 token (no new colour) and not bold inside a result's bold link; print
    keeps it: no rule hides it, and the stylesheet keeps a single print rule."""
    (found,) = [rule for rule in _rules() if ".english" in rule.selector]
    assert (found.media, found.selector) == ("", ".english")
    assert dict(found.declarations) == {"display": "block", "color": "var(--ink-2)", "font-size": ".875rem",
                                        "font-weight": "400"}
    hidden = [rule for rule in _rules() if ("display", "none") in rule.declarations
              and any("english" in part or "by-ai" in part for part in split(rule.selector, ","))]
    assert hidden == []
    assert SHEET.read_text(encoding="utf-8").count("@media print{") == 1


def test_the_english_name_wears_the_listed_names_ink():
    """On a product page the English name reads as one of the names above it (the owner, 2026-12-22): in the names list
    the model's span takes the chains' span's ink and weight, from the one rule that sets both, and no other rule
    dresses it."""
    dressed = {name: [(rule.media, rule.declarations) for rule in _rules()
                      if f".names .{name}" in split(rule.selector, ",")] for name in ("as-listed", "by-ai")}
    assert dressed["as-listed"] == [("", [("color", "var(--ink)"), ("font-weight", "500")])]
    assert dressed["by-ai"] == dressed["as-listed"]
    assert sum("by-ai" in rule.selector for rule in _rules()) == 1


def test_the_note_under_the_search_box_is_small_print():
    """A search section's one line on the English names (the owner, 2026-12-22; src/shopper/pages.py's `_search`), a
    `<small>` of the search section itself: small print on a line of its own in the second ink, as every section's
    (`small`, `section small`), so the button starts under it at every width; .6rem under the box, clear of the 6 pixels
    the box's focus ring takes there while a shopper types, and the button's own 1rem over the button. No other rule
    dresses it, and a result's small print, deeper in the section, is not it."""
    notes = [(rule.media, rule.declarations) for rule in _rules() if ".search>small" in split(rule.selector, ",")]
    assert notes == [("", [("margin-top", ".6rem")])]
    assert not [rule.selector for rule in _rules() if ".search small" in rule.selector]
    assert _declared("small")["font-size"] == ".8125rem"
    (section,) = [dict(rule.declarations) for rule in _rules() if "section small" in split(rule.selector, ",")]
    assert section == {"display": "block", "color": "var(--ink-2)", "font-weight": "400"}
    ring = _declared(":focus-visible")
    assert (ring["outline"].split()[0], ring["outline-offset"]) == ("3px", "3px")
    assert _declared("[data-scan]")["margin-top"] == "1rem"


def test_a_link_to_the_search_box_stops_with_its_label_in_view():
    """A failed scan on a product page can link the front page's search box (search.js's ROOT_SEARCH, `index.html#q`),
    and a browser scrolls a linked element to the top of the screen: 3rem kept over the box, clear of its label, a line
    of 1.5rem and .4rem under it, so that the words saying what to type are on the screen (q108). The label has no size
    or space of its own beside those, so a taller one means measuring again."""
    boxes = [(rule.media, dict(rule.declarations).get("scroll-margin-top")) for rule in _rules()
             if ".search input" in split(rule.selector, ",") and "scroll-margin-top" in dict(rule.declarations)]
    assert boxes == [("", "3rem")]
    assert _declared(".search label") == {"display": "block", "margin-bottom": ".4rem", "font-weight": "700"}


def test_the_headers_no_deal_is_the_yellow_label():
    """The owner (2026-11-16): the header's name drawn as the front page's headline, "No Deal" on the yellow label,
    with the yellow label's three tokens, so light and dark follow."""
    found = [rule for rule in _rules() if rule.selector == ".brand .no"]
    assert len(found) == 1 and found[0].media == ""
    taken = dict(found[0].declarations)
    assert ((taken["border-color"], taken["background"], taken["color"])
            == ("var(--nd-edge)", "var(--nd)", "var(--on-nd)"))


def test_the_shortcuts_arrow_is_not_read_aloud():
    """The root's "Your store" ends in an arrow the stylesheet draws: the first `content` for browsers without
    alternative text, then the same arrow with none, so a screen reader says "Your store Shufersal Deal, link"."""
    arrow = [rule for rule in _rules() if rule.media == "" and rule.selector == ".yours a::after"]
    assert len(arrow) == 1
    contents = [value for name, value in arrow[0].declarations if name == "content"]
    assert contents == ['"\\2192"', '"\\2192"/""']


# ---- the answer's colours and the marks that carry meaning, read from the rules (the whole-branch review, I3) ----

VAR = re.compile(r"var\(--([\w-]+)\)")
# The rules that set a ground and hold no words: a ticked filter's square and the barcode's plate in the dark theme,
# each held by a test of its own below, the key's swatch for an unread sale price (a pattern in the sale's green), and
# a fold-out's gutter rule and corner, ink bars whose words are empty (`content:""`, held by
# test_the_corner_turns_and_nothing_else_moves).
NO_WORDS = {".deals>input:checked+label::before", ".code svg", ".key .unread", GUTTER, CORNER}
# Each label, by its rule: the ground it takes, as the tokens of every label it serves, and its words' token. A Deal is
# green in the shade of its saving, No deal yellow, both with dark words (site-look.md, "The label", "Small labels",
# "The front page", "The header's name: green and yellow").
LABELS = {
    ":is(.deal-1,.deal-2,.deal-3)>.say": ({"d1", "d2", "d3"}, "on-deal"),
    ".no-deal>.say": ({"nd"}, "on-nd"),
    "span.badge:is(.deal-1,.deal-2,.deal-3),nav :is(.deal-1,.deal-2,.deal-3) b": ({"d1", "d2", "d3"}, "on-deal"),
    "span.badge.no-deal,nav .no-deal b": ({"nd"}, "on-nd"),
    "h1 .yes": ({"d3"}, "on-deal"),
    "h1 .no": ({"nd"}, "on-nd"),
    ".brand b": ({"d3"}, "on-deal"),
    ".brand .no": ({"nd"}, "on-nd"),
}


def _token(value: str) -> str | None:
    """The token a value is, `var(--x)` read as "x"; None for anything else."""
    found = VAR.fullmatch(value)
    return found[1] if found else None


def _carriers(part: str) -> list[str]:
    """The selectors a selector part takes its `--fill` from: the classes inside its `:is(...)`, else itself."""
    inside = re.search(r":is\(([^)]*)\)", part)
    return split(inside[1], ",") if inside else [part]


def _fill(carrier: str) -> str:
    """The token of a label's `--fill`: the one top-level rule that lists `carrier` and sets `--fill`."""
    (value,) = [value for rule in _rules() if rule.media == "" and carrier in split(rule.selector, ",")
                for name, value in rule.declarations if name == "--fill"]
    return _token(value)


def _grounds(token: str, part: str) -> set[str]:
    """The tokens a ground of `token` set by the selector part `part` stands for: `fill` read as each label's own."""
    return {_fill(carrier) for carrier in _carriers(part)} if token == "fill" else {token}


def _in(rule: Rule, theme: str) -> bool:
    return theme == "dark" or DARK not in rule.media


def test_the_words_on_every_ground_hold_their_contrast():
    """Goal 3 ("every text ... passes WCAG 2.2 AA in both themes, checked by a test from the stylesheet's own
    colours"), read from the rules themselves rather than from a list of pairs. Each rule that sets a ground (a
    `background` token), but the three that hold no words, has words in the colour it names, or in the page's ink when
    it names none; a rule that names a colour and no ground stands on the ground of the rule whose selector it extends
    (`#pick a:hover small` on `#pick a:hover`'s ink), else on the page. A `var(--fill)` ground is read as each label it
    serves: the three greens of `.deal-1` to `.deal-3`, the full green of `.brand b` and `h1 .yes`. Every pair holds
    4.5:1 in each theme its rule applies in."""
    tokens = themes()
    grounds = {}                                # selector part: (its rule, the tokens it stands for)
    for rule in _rules():
        background = dict(rule.declarations).get("background")
        if background is None or rule.selector in NO_WORDS:
            continue
        token = _token(background)
        assert token, f"a ground that is not a token: {rule.selector}{{background:{background}}}"
        for part in split(rule.selector, ","):
            grounds[part] = (rule, _grounds(token, part))
    checked, failing = [], []
    for rule in _rules():
        declared = dict(rule.declarations)
        if "color" not in declared and ("background" not in declared or rule.selector in NO_WORDS):
            continue
        if declared.get("color") == "inherit":          # a link's words are the words around it
            continue
        words = _token(declared.get("color", "var(--ink)"))
        assert words, f"words not in a token: {rule.selector}{{color:{declared['color']}}}"
        for part in split(rule.selector, ","):
            if part in grounds:
                ground_rule, under = grounds[part]
            else:
                around = [ground for ground in grounds if part.startswith((ground + " ", ground + ">"))]
                ground_rule, under = grounds[max(around, key=len)] if around else (rule, {"bg"})
            for theme in ("light", "dark"):
                if not (_in(rule, theme) and _in(ground_rule, theme)):
                    continue
                for ground in sorted(under):
                    ratio = contrast(tokens[theme][words], tokens[theme][ground])
                    checked.append((part, theme, ground))
                    if ratio < WORDS:
                        failing.append(f"{theme}: {part} {words} on {ground} {ratio:.2f}")
    assert failing == []
    named = {part for part, _, _ in checked}
    assert {part for selector in LABELS for part in split(selector, ",")} <= named
    assert {".tile.lowest", "#pick a:hover", ".yours a:hover", "#pick a:hover small", "#pick a:hover b",
            ".yours a:hover small", ".letters a[aria-current]", "td.low"} <= named


def test_a_deal_is_green_and_no_deal_yellow_with_dark_words():
    """Each label's rule takes the ground its call has and the dark words on it: a Deal's own shade of green (the
    three for the label and the small labels, the full green for the headline's and the header's DEAL), No deal's
    yellow."""
    found = {}
    for selector in LABELS:
        (rule,) = [rule for rule in _rules() if rule.media == "" and rule.selector == selector]
        declared = dict(rule.declarations)
        ground = _token(declared["background"])
        found[selector] = ({token for part in split(selector, ",") for token in _grounds(ground, part)},
                           _token(declared["color"]))
    assert found == LABELS


def test_the_sale_is_drawn_in_the_sales_green():
    """The chart's sale stretch, today's sale price and its dot, and the ticks of an unread sale price take `--sale`
    (the "Contrast" table: 5.44:1 on paper, 10.95:1 on the dark page), never the line's ink or a label's green."""
    assert _declared(".chart path.sale")["stroke"] == "var(--sale)"
    assert _declared(".chart text.sale")["fill"] == "var(--sale)"
    assert _declared(".chart circle.sale")["fill"] == "var(--sale)"
    assert _declared(".chart .unread")["stroke"] == "var(--sale)"
    assert contrast(themes()["light"]["sale"], themes()["light"]["bg"]) >= WORDS


def test_the_bars_stand_on_their_plate():
    """The barcode (site-look.md, "The barcode"): its bars are `--bars`, dark in both themes, on what they stand on:
    the label's paper in the light theme, which draws no plate, and in the dark theme the white plate (`--plate`) it
    draws behind them, so a scanner reads them; 4.5:1 or more in both."""
    bars = _token(_declared("#ean")["stroke"])
    assert bars == "bars"
    light = [rule for rule in _rules() if rule.media == "" and rule.selector == ".code svg"
             and "background" in dict(rule.declarations)]
    (dark,) = [rule for rule in _rules() if rule.media == DARK and rule.selector == ".code svg"]
    assert light == [] and _token(dict(dark.declarations)["background"]) == "plate"
    tokens = themes()
    assert contrast(tokens["light"][bars], tokens["light"]["bg"]) >= WORDS
    assert contrast(tokens["dark"][bars], tokens["dark"]["plate"]) >= WORDS


def test_the_focus_and_a_ticked_filter_are_drawn_in_ink():
    """Focus (site-look.md, "Focus"): `:focus-visible` draws a 3-pixel ink ring; the filters' boxes are hidden, so
    their labels take it; and a ticked filter's square fills with ink ("Filters"), 18.88:1 on paper and 16.57:1 on the
    dark page."""
    assert _declared(":focus-visible")["outline"] == "3px solid var(--ink)"
    assert _declared(".deals>input:focus-visible+label")["outline"] == "3px solid var(--ink)"
    assert _declared(".deals>input:checked+label::before")["background"] == "var(--ink)"
    assert all(contrast(tokens["ink"], tokens["bg"]) >= MARKS for tokens in themes().values())


# ---- the whole-branch review's layout and access fixes (I1, I5, M9) ----

DARK_TABLET = "@media (prefers-color-scheme:dark) and (min-width:48rem)"
FORCED = "@media (forced-colors:active)"
# CSS Color 4's system colours (section 6.2, "System Colors"; the W3C's published draft, read 2026-11-17), all 19.
SYSTEM_COLOURS = frozenset(word.lower() for word in """
AccentColor AccentColorText ActiveText ButtonBorder ButtonFace ButtonText Canvas CanvasText Field FieldText GrayText
Highlight HighlightText LinkText Mark MarkText SelectedItem SelectedItemText VisitedText
""".split())
# The quiet zones a scanner needs beside the bars, in modules: 11 at the left of an EAN-13 and 7 at its right (an
# EAN-8 asks 7 a side). GS1's figures as the whole-branch review gives them: not read here from GS1's own text.
QUIET = {"left": 11, "right": 7}


def _sides(declarations: list[tuple[str, str]], sides: dict[str, str]) -> dict[str, str]:
    """The left and right padding `declarations` set, the shorthand and the longhands in order, over `sides`."""
    found = dict(sides)
    for name, value in declarations:
        if name == "padding":
            values = value.split()
            right = values[1] if len(values) > 1 else values[0]
            found = {"right": right, "left": values[3] if len(values) == 4 else right}
        elif name in ("padding-left", "padding-right"):
            found[name.removeprefix("padding-")] = value
    return found


def test_a_products_name_breaks_rather_than_run_off_the_screen():
    """A product page's name (`.t-product h1`, 30 pixels on a phone) can be one unbroken run of letters, digits and
    signs: the widest of the real day of 16 November is 398 pixels wide at 30, against a 358-pixel column at 390 pixels
    wide and 288 at 320. It breaks anywhere rather than run off the screen. The same names set as the product page's
    list of the chains' names (14 pixels), a store page's rows (15), a browse list and the search results (16) are at
    most 213 pixels wide, inside every column they are set in, so they need no such rule."""
    assert _declared(".t-product h1").get("overflow-wrap") == "anywhere"


def test_the_badges_prices_stand_in_one_column_their_points_in_line():
    """q77 (docs/honest-verdicts.md, section 2, "The look"): each badge under "Elsewhere today" keeps its first line,
    the name at the left and the verdict at the right (a grid of two columns set at the row's two edges, the verdict in
    the first row's right-hand one); when the part has a price today, the price's line (`.cost`) runs the badge's
    whole width under it, the price (`strong`) at its right end, its first element laid out last, and the conditions
    at its left in small print in the second ink, beside the price they belong to and with the line's width to wrap
    in. Every price so ends at the row's right edge and, written to the agora in tabular figures (`.badge`), has its
    point in line with the others'. A kilogram's unit drops under its figure, so the figure stays in line."""
    badge = _declared("nav .badge")
    assert (badge["display"], badge["grid-template-columns"], badge["justify-content"]) == (
        "grid", "auto auto", "space-between")
    assert _declared("nav .badge b") == {"grid-area": "1/2", "justify-self": "end"}
    line = _declared("nav .cost")
    assert (line["grid-column"], line["display"], line["flex-direction"], line["justify-content"]) == (
        "1/-1", "flex", "row-reverse", "space-between")
    price = _declared("nav .cost strong")
    assert (price["flex"], price["text-align"]) == ("none", "right")
    assert _declared("nav .cost strong small") == {"display": "block"}
    assert _declared("nav .cost small")["color"] == "var(--ink-2)"
    assert ("font-variant-numeric", "tabular-nums") in _declared(".badge,.verdict b,.price b,.stats td").items()


def test_the_dark_plate_leaves_the_bars_quiet_zones():
    """In the dark theme the white plate is all the light ground the bars have, so its padding holds the quiet zones
    (QUIET) at each width the label is drawn: a module is 1.5 pixels on a phone (95 modules in 8.90625rem, EAN-8's 67
    in 6.28125rem) and 2 from 48rem (11.875rem and 8.375rem)."""
    (phone,) = [rule for rule in _rules() if rule.media == DARK and rule.selector == ".code svg"]
    plate = {"phone": _sides(phone.declarations, {})}
    plate["desktop"] = plate["phone"]
    for rule in _rules():
        if rule.media == DARK_TABLET and rule.selector == ".code svg":
            plate["desktop"] = _sides(rule.declarations, plate["desktop"])
    short = []
    for kind, modules in ((".code svg", 95), (".code svg.short", 67)):
        (desktop,) = [dict(rule.declarations)["width"] for rule in _rules()
                      if rule.media == TABLET and rule.selector == kind]
        for width, size in (("phone", _declared(kind)["width"]), ("desktop", desktop)):
            module = _pixels(size) / modules
            for side, needed in QUIET.items():
                held = _pixels(plate[width][side]) / module
                if held < needed:
                    short.append(f"{kind} on a {width}: {held:.2f} modules at the {side}, {needed} needed")
    assert short == []


def test_a_ticked_filter_shows_in_forced_colours():
    """Forced colours (Windows' high contrast, `@media (forced-colors:active)`) replace a page's backgrounds with the
    user's palette and drop its shadows, so a ticked filter's ink square would look like an empty one; a system colour
    is kept (CSS Color Adjustment 1, "Properties Affected by Forced Colors Mode"), so there the ticked square fills
    with the user's text colour, `CanvasText`. A system colour is written in that block alone."""
    found = [rule for rule in _rules() if rule.media == FORCED and rule.selector == ".deals>input:checked+label::before"]
    assert len(found) == 1 and dict(found[0].declarations).get("background") == "CanvasText"
    outside = [f"{rule.selector}{{{name}:{value}}}" for rule in _rules() if rule.media != FORCED
               for name, value in rule.declarations
               if {word.lower() for word in WORD.findall(STRING.sub("", value))} & SYSTEM_COLOURS]
    assert outside == [] and len(SYSTEM_COLOURS) == 19


def test_the_warnings_bar_is_the_warning_lines_alone():
    """A warning (site-look.md, "A warning") is bold text behind a 6-pixel ink bar: a chain's unread promotions
    (`.warn`), a hole's too-few line in a store type's part (`p.few`) and a revised basket day (`.revised`). The
    fold-out's own `<span class="few">`, a phrase inside a hole morning's listed price, takes neither."""
    barred = [part for rule in _rules() for name, value in rule.declarations
              if name == "border-left" and value == ".375rem solid var(--ink)" for part in split(rule.selector, ",")]
    assert sorted(barred) == [".revised", ".warn", "p.few"]


# ---- the barcode scanner's button (q35, docs/barcode-scanner.md: "What the shopper sees", "Where the button sits") ----

def test_the_scan_button_wears_the_search_boxs_dress():
    """"Scan a barcode" (`button[data-scan]`) wears the search box's dress: the 2.5-pixel ink edge (`--rule`) and
    5-pixel corners, bold words, at least 3rem (48 pixels) high; the column's full width on a phone, as wide as its
    words from 48rem; and, while it is on, the picker's hover, ink ground and paper words. Print leaves it out with
    its block (`.scan`, test_print_leaves_out_the_controls)."""
    button = _declared("[data-scan]")
    assert ((button.get("border"), button.get("border-radius"), button.get("min-height"), button.get("width"))
            == ("var(--rule)", "5px", "3rem", "100%"))
    assert button["font"].split()[0] == "700"
    desktop = [rule.declarations for rule in _rules() if rule.media == TABLET and rule.selector == "[data-scan]"]
    assert desktop == [[("width", "auto")]]
    (hover,) = [rule for rule in _rules() if rule.media == "" and "#pick a:hover" in split(rule.selector, ",")]
    assert "[data-scan]:enabled:hover" in split(hover.selector, ",")


def test_the_scan_button_dims_while_it_is_off():
    """The owner's word on the final review's Minor 4 (2026-11-30): the button is off from the tap until the view
    closes or a failure line shows (search.js), and dims while it is off, to 60 per cent; the hover's inverted colours
    take it only while it is on, so a tapped button never looks live."""
    assert _declared("[data-scan]:disabled") == {"opacity": ".6"}
    hovers = [part for rule in _rules() for part in split(rule.selector, ",")
              if "[data-scan]" in part and ":hover" in part]
    assert hovers == ["[data-scan]:enabled:hover"]
