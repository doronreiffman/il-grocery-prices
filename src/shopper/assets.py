"""The shopper site's shared files, its `assets/` folder (docs/site-look.md, "The shared stylesheet and the font
files"): the three fonts, the two families' licences and the one stylesheet every page links; the front page's link
preview picture (docs/link-preview.md, "What changes"); and the barcode scanner's six files (docs/barcode-scanner.md,
"How the files are served"): the library, its `.wasm` reader, their two licences, the view's stylesheet and the
scanner's own script, `scan.js`.

The repository keeps them under plain names: the stylesheet as `static/look.css` (the design's appendix), the fonts and
licences in `static/fonts/` (its README gives each file's source and SHA-256), the picture as `static/card.png`, a
1200 x 630 PNG drawn once and committed as made, the library, its `.wasm` and their licences in `static/scanner/` (its
README gives each file's source and SHA-256; none is ever edited), and the view's stylesheet and the script as
`static/scan.css` and `static/scan.js`. The site gets each font, the picture, the library, the `.wasm` and the view's
stylesheet under a hashed name, the licences under their own names, the stylesheet with each `url(<font>)` written as
the font's hashed name, under a hashed name of its own, and `scan.js` with the JSON object between its two FILES_MARKs
(`named_files`: the library, the `.wasm` and the view's stylesheet, by plain name) written as the same object of their
hashed names, under a hashed name of its own. A hashed name is the file's name with the first ten hex digits of its
bytes' SHA-256 before its last suffix: a name changes when its bytes do, so a page cached for its five minutes still
finds the stylesheet and the scanner it names, an app that keeps a link's preview never shows an old picture under a
new card, and no file ever needs replacing under its name. Each is the hash of the bytes as published, never of the
source's: the stylesheet's and `scan.js`'s bytes change with the names written into them, so a new font or a new
library renames the file that names it, which the upload (by name: a name the bucket holds is skipped) would otherwise
never replace. `STYLESHEET`, the stylesheet's path in the site, is worked out from the files when the module loads;
every page links it. `CARD_IMAGE`, the picture's path in the site, is worked out the same way; the front page's card
names it (`shopper.shell`). So are `SCANNER`, `scan.js`'s path in the site, and `SCANNER_FILES`, the scanner's six.

The code fingerprint (`code_sha`) covers `.py` files only, so it does not cover these files, as it does not cover
`search.js`; the golden pages' pin catches a change to them.
"""
import hashlib
import json
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent / "static"
FOLDER = "assets"                   # the site's folder of shared files
SHEET = "look.css"                  # in STATIC
FONTS = ("archivo-text.woff2", "archivo-narrow.woff2", "heebo-hebrew.woff2")   # in STATIC / "fonts"
LICENCES = ("OFL-archivo.txt", "OFL-heebo.txt")                                 # in STATIC / "fonts", published as named
CARD = "card.png"                   # in STATIC: the front page's link preview picture, 1200 x 630 (q45)
URL = re.compile(r"url\(([^)]*)\)")
# The barcode scanner's files (q35)
SCANNER_DIR = "scanner"                                         # in STATIC: the library as published, with its licences
LIBRARY, WASM = "barcode-detector.js", "zxing_reader.wasm"      # in STATIC / SCANNER_DIR, published under hashed names
SCANNER_LICENCES = ("LICENSE-barcode-detector.txt", "LICENSE-zxing-cpp.txt")   # in STATIC / SCANNER_DIR, as named
SCAN_SHEET, SCAN_SCRIPT = "scan.css", "scan.js"                 # in STATIC, published under hashed names
FILES_MARK = "/*FILES*/"


def hashed(name: str, data: bytes) -> str:
    """`name` with the first ten hex digits of `data`'s SHA-256 before its last suffix: "look.e3b0c44298.css"."""
    stem, _, suffix = name.rpartition(".")
    return f"{stem}.{hashlib.sha256(data).hexdigest()[:10]}.{suffix}"


def named_files(script: str) -> dict[str, str]:
    """The JSON object between `script`'s two FILES_MARKs: the files scan.js loads, by what each is for. ValueError
    without exactly two marks, or when what is between them is not a JSON object of strings."""
    parts = script.split(FILES_MARK)
    if len(parts) != 3:
        raise ValueError(f"not two {FILES_MARK} marks but {len(parts) - 1}")
    try:
        named = json.loads(parts[1])
    except ValueError:                       # not JSON
        named = None
    if not isinstance(named, dict) or not all(isinstance(name, str) for name in named.values()):
        raise ValueError(f"not a JSON object of strings between its {FILES_MARK} marks")
    return named


def asset_files() -> dict[str, bytes]:
    """The site's shared files, "assets/<name>" to bytes, in a fixed order: the fonts under their hashed names, the
    licences, the library and the `.wasm` under their hashed names, the scanner's licences, the view's stylesheet
    under its hashed name, `scan.js` naming those three by their hashed names, under its own, the card's picture under
    its hashed name, then the stylesheet naming the fonts by their hashed names, under its own. ValueError when the
    stylesheet's `url()`s name anything but the fonts, or leave one out; and, naming scan.js, when scan.js's FILES are
    not exactly the library, the `.wasm` and the view's stylesheet."""
    plain = (STATIC / SHEET).read_bytes()
    named = set(URL.findall(plain.decode("utf-8")))
    if named != set(FONTS):
        raise ValueError(f"{SHEET} names {sorted(named)}, not the fonts {sorted(FONTS)}")
    script = (STATIC / SCAN_SCRIPT).read_text(encoding="utf-8")
    loads = {"library": LIBRARY, "wasm": WASM, "style": SCAN_SHEET}   # scan.js's FILES, as the source writes them
    try:
        listed = named_files(script)
    except ValueError as error:
        raise ValueError(f"{SCAN_SCRIPT}: {error}") from error
    if listed != loads:
        raise ValueError(f"{SCAN_SCRIPT} names {listed}, not {loads}")
    files, names = {}, {}
    for font in FONTS:
        data = (STATIC / "fonts" / font).read_bytes()
        names[font] = hashed(font, data)
        files[f"{FOLDER}/{names[font]}"] = data
    for licence in LICENCES:
        files[f"{FOLDER}/{licence}"] = (STATIC / "fonts" / licence).read_bytes()
    for name in (LIBRARY, WASM):
        data = (STATIC / SCANNER_DIR / name).read_bytes()
        names[name] = hashed(name, data)
        files[f"{FOLDER}/{names[name]}"] = data
    for licence in SCANNER_LICENCES:
        files[f"{FOLDER}/{licence}"] = (STATIC / SCANNER_DIR / licence).read_bytes()
    view = (STATIC / SCAN_SHEET).read_bytes()
    names[SCAN_SHEET] = hashed(SCAN_SHEET, view)
    files[f"{FOLDER}/{names[SCAN_SHEET]}"] = view
    head, _, tail = script.split(FILES_MARK)
    shown = json.dumps({role: names[name] for role, name in loads.items()})   # the source's own form: json.dumps'
    published = f"{head}{FILES_MARK}{shown}{FILES_MARK}{tail}".encode("utf-8")
    files[f"{FOLDER}/{hashed(SCAN_SCRIPT, published)}"] = published
    card = (STATIC / CARD).read_bytes()
    files[f"{FOLDER}/{hashed(CARD, card)}"] = card
    sheet = URL.sub(lambda url: f"url({names[url[1]]})", plain.decode("utf-8")).encode("utf-8")
    files[f"{FOLDER}/{hashed(SHEET, sheet)}"] = sheet
    return files


_SHARED = [*asset_files()]                       # the shared files' paths in the site, worked out once
SCANNER_FILES = tuple(_SHARED[-8:-2])            # the scanner's six, the library to scan.js: before the last two
SCANNER, CARD_IMAGE, STYLESHEET = _SHARED[-3:]   # scan.js's, the picture's and the stylesheet's paths: the last three
