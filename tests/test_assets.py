"""The site's shared files (`shopper.assets`; docs/site-look.md, "The shared stylesheet and the font files", "What the
tests should pin" 9 and 10; the site-look plan's Task 1): the three fonts under hashed names, the two licences, and the
stylesheet naming the fonts by their hashed names, under a hashed name of its own; and the front page's link preview
picture under its hashed name (q45: docs/link-preview.md, "What changes"); and the barcode scanner's six files
(q35: docs/barcode-scanner.md, "How the files are served"; the barcode scanner plan's Task 9): the library and its
.wasm under hashed names, their two licences, the view's stylesheet under its hashed name, and scan.js naming the
other three by their hashed names, under the hashed name of the bytes as published."""
import hashlib
import re
import shutil

import pytest

import shopper.assets as assets
from shopper.assets import (CARD, CARD_IMAGE, FILES_MARK, FOLDER, FONTS, LICENCES, SCANNER, SCANNER_FILES,
                            SCANNER_LICENCES, SHEET, STATIC, STYLESHEET, asset_files, hashed, named_files)

FONT_DIR = STATIC / "fonts"
# The design's five files: bytes and SHA-256 (site-look.md, "The shared stylesheet and the font files").
FILES = {
    "archivo-text.woff2": (25660, "97c5421649b850b9161c7e708d16a93edf171ce7411eac77718a522cf413505c"),
    "archivo-narrow.woff2": (11420, "d5c5f1b561f4f5d6f922928132dfde05cdce396c1a6b64cceb14da856f10aad3"),
    "heebo-hebrew.woff2": (6072, "e5e35b81dd2288b1f96083c0d456861645c74fda66056d3bea1cfc40c15883c2"),
    "OFL-archivo.txt": (4388, "108b4e57c9c796d3d38d0428ca7ee39de47ad93187302718d9b2d8864b9b716b"),
    "OFL-heebo.txt": (4474, "866747cbccae229433e946b90fcfc457b81c33ac89e593855770851354f9e6c3"),
}
HASHED = ("archivo-text.97c5421649.woff2", "archivo-narrow.d5c5f1b561.woff2", "heebo-hebrew.e5e35b81dd.woff2")
README_FILE = re.compile(r"^\| `([^`]+)` \| ([\d,]+) \| `([0-9a-f]{64})` \|$", re.M)
URL = re.compile(r"url\(([^)]*)\)")
SCANNER_DIR = STATIC / "scanner"
# The library and its .wasm under hashed names: the first ten hex digits of the SHA-256s Task 1 pins
# (tests/test_scanner_files.py)
SCANNER_HASHED = {"barcode-detector.js": "barcode-detector.915a6febe3.js",
                  "zxing_reader.wasm": "zxing_reader.5003fb4b88.wasm"}


def test_each_font_and_licence_is_the_one_its_readme_names():
    """Design test 9: each committed file's bytes and SHA-256 are the README's, and the README's are the design's."""
    readme = {name: (int(size.replace(",", "")), sha256)
              for name, size, sha256 in README_FILE.findall((FONT_DIR / "README.md").read_text(encoding="utf-8"))}
    assert readme == FILES
    committed = {name: (len(data), hashlib.sha256(data).hexdigest())
                 for name in (*FONTS, *LICENCES) for data in [(FONT_DIR / name).read_bytes()]}
    assert committed == readme


def test_a_hashed_name_carries_ten_hex_of_its_bytes():
    assert hashed("archivo-text.woff2", (FONT_DIR / "archivo-text.woff2").read_bytes()) == "archivo-text.97c5421649.woff2"
    assert hashed("look.css", b"") == "look.e3b0c44298.css"


def test_the_shared_files_are_the_fonts_the_licences_the_scanner_the_card_and_the_stylesheet():
    files = asset_files()
    view = f"{FOLDER}/" + hashed("scan.css", (STATIC / "scan.css").read_bytes())
    scanner = [f"{FOLDER}/{name}" for name in (*SCANNER_HASHED.values(), *SCANNER_LICENCES)] + [view, SCANNER]
    assert SCANNER_LICENCES == ("LICENSE-barcode-detector.txt", "LICENSE-zxing-cpp.txt")
    assert list(files) == ([f"{FOLDER}/{name}" for name in (*HASHED, *LICENCES)] + scanner
                           + [CARD_IMAGE, STYLESHEET])
    assert SCANNER_FILES == tuple(scanner)
    assert re.fullmatch(r"assets/scan\.[0-9a-f]{10}\.js", SCANNER)
    assert SCANNER == f"{FOLDER}/" + hashed("scan.js", files[SCANNER])
    assert files[view] == (STATIC / "scan.css").read_bytes()
    assert CARD == "card.png" and re.fullmatch(r"assets/card\.[0-9a-f]{10}\.png", CARD_IMAGE)
    assert CARD_IMAGE == f"{FOLDER}/" + hashed(CARD, (STATIC / CARD).read_bytes())
    assert files[CARD_IMAGE] == (STATIC / CARD).read_bytes()
    assert FOLDER == "assets" and re.fullmatch(r"assets/look\.[0-9a-f]{10}\.css", STYLESHEET)
    assert STYLESHEET == f"{FOLDER}/" + hashed("look.css", files[STYLESHEET])
    for name, published in zip((*FONTS, *LICENCES), (*HASHED, *LICENCES)):
        assert files[f"{FOLDER}/{published}"] == (FONT_DIR / name).read_bytes()


def test_the_scanner_names_its_files_by_their_hashed_names():
    """scan.js as published names the library, the .wasm and the view's stylesheet by their hashed names, as the
    source's own JSON form; with the plain names written back it is the repository's scan.js byte for byte. The library,
    the .wasm and the licences are the committed files."""
    files = asset_files()
    view = hashed("scan.css", (STATIC / "scan.css").read_bytes())
    published = files[SCANNER].decode("utf-8")
    assert named_files(published) == {"library": "barcode-detector.915a6febe3.js",
                                      "wasm": "zxing_reader.5003fb4b88.wasm", "style": view}
    plain = published
    for name, named in [*SCANNER_HASHED.items(), ("scan.css", view)]:
        plain = plain.replace(f'"{named}"', f'"{name}"')
    assert plain.encode("utf-8") == (STATIC / "scan.js").read_bytes()
    for name, published_as in [*SCANNER_HASHED.items(), *zip(SCANNER_LICENCES, SCANNER_LICENCES)]:
        assert files[f"{FOLDER}/{published_as}"] == (SCANNER_DIR / name).read_bytes()


@pytest.mark.parametrize("change", [
    lambda js: js.replace('"style": "scan.css"}', '"style": "scan.css", "sheet": "look.css"}'),   # a fourth name
    lambda js: js.replace(', "wasm": "zxing_reader.wasm"', ""),                                  # one left out
    lambda js: js.replace('"scan.css"}/*FILES*/', '"scan.css"}'),                                # one mark gone
])
def test_a_scanner_naming_another_file_is_refused(tmp_path, monkeypatch, change):
    shutil.copytree(STATIC, tmp_path / "static")
    script = tmp_path / "static" / "scan.js"
    text = script.read_text(encoding="utf-8")
    assert change(text) != text
    script.write_text(change(text), encoding="utf-8")
    monkeypatch.setattr(assets, "STATIC", tmp_path / "static")
    with pytest.raises(ValueError, match="scan.js"):
        asset_files()


@pytest.mark.parametrize("name", ["scanner/barcode-detector.js", "scanner/zxing_reader.wasm", "scan.css"])
def test_a_change_to_a_file_the_scanner_names_renames_the_scanner(tmp_path, monkeypatch, name):
    """scan.js's hashed name is that of its bytes as published, the hashed names written in, never of its source: the
    upload skips a name the bucket holds, so a new library under the old scan.js name would never reach a browser."""
    shutil.copytree(STATIC, tmp_path / "static")
    path = tmp_path / "static" / name
    path.write_bytes(path.read_bytes() + b"\n")
    monkeypatch.setattr(assets, "STATIC", tmp_path / "static")
    scanner = [*asset_files()][-3]
    assert re.fullmatch(r"assets/scan\.[0-9a-f]{10}\.js", scanner) and scanner != SCANNER


def test_the_files_between_the_marks_are_read_as_one_json_object():
    assert named_files('const FILES = /*FILES*/{"library": "a.js", "style": "b.css"}/*FILES*/;') == {
        "library": "a.js", "style": "b.css"}
    assert named_files(f"{FILES_MARK}{{}}{FILES_MARK}") == {}


@pytest.mark.parametrize("script", [
    'const FILES = {"library": "a.js"};',                               # no mark
    'const FILES = /*FILES*/{"library": "a.js"};',                      # one
    '/*FILES*/{"library": "a.js"}/*FILES*/ /*FILES*/',                  # three
    "/*FILES*/[]/*FILES*/",                                             # a list
    '/*FILES*/"a.js"/*FILES*/',                                         # a string
    '/*FILES*/{"library": 1}/*FILES*/',                                 # a value not a string
    '/*FILES*/{"library": "a.js",}/*FILES*/',                           # not JSON
])
def test_files_not_one_object_of_strings_between_two_marks_are_refused(script):
    with pytest.raises(ValueError, match="FILES"):
        named_files(script)


def test_the_stylesheet_names_the_fonts_by_their_hashed_names():
    published = asset_files()[STYLESHEET].decode("utf-8")
    assert URL.findall(published) == [HASHED[0], HASHED[2], HASHED[1], HASHED[2]]
    plain = published
    for font, name in zip(FONTS, HASHED):
        plain = plain.replace(f"url({name})", f"url({font})")
    assert plain.encode("utf-8") == (STATIC / SHEET).read_bytes()


@pytest.mark.parametrize("change", [
    lambda css: css.replace("}", ";src:url(other.woff2)}", 1),                  # a fourth file named
    lambda css: css.replace("url(archivo-narrow.woff2)", "local(Archivo)"),     # one font no longer named
])
def test_a_stylesheet_naming_another_file_is_refused(tmp_path, monkeypatch, change):
    shutil.copytree(STATIC, tmp_path / "static")
    sheet = tmp_path / "static" / SHEET
    sheet.write_text(change(sheet.read_text(encoding="utf-8")), encoding="utf-8")
    monkeypatch.setattr(assets, "STATIC", tmp_path / "static")
    with pytest.raises(ValueError, match="look.css"):
        asset_files()


def test_the_shared_files_stay_small():
    """Design test 10: the stylesheet under 31,500 bytes as published (the owner, 2026-12-05: the cap raised once, for
    the site's motion, q62), the three fonts under 45,000 together."""
    files = asset_files()
    assert len(files[STYLESHEET]) < 31_500
    assert sum(len(files[f"{FOLDER}/{name}"]) for name in HASHED) < 45_000


def test_the_card_is_a_1200_by_630_png_of_at_most_5_mb():
    """The design's picture (link-preview.md, "What changes"): LinkedIn's 1.91:1 at 1200 x 627 or more, at most 5 MB,
    read from the PNG's own header: its signature, then the IHDR chunk's width and height."""
    data = (STATIC / CARD).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    assert (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) == (1200, 630)
    assert len(data) <= 5_000_000


def test_the_shared_files_are_the_same_bytes_twice():
    assert asset_files() == asset_files()
