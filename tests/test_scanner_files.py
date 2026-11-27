"""The barcode scanner's library, committed as published (q35: docs/barcode-scanner.md, "The library: pinned, checked,
licensed"; the barcode scanner plan's Task 1): barcode-detector 3.2.3's one-file build, zxing-wasm 3.1.6's reader and
the two licences, each the file its README names, and the README naming each npm tarball and its integrity value."""
import hashlib
import re

from shopper.assets import STATIC
from test_assets import README_FILE

SCANNER_DIR = STATIC / "scanner"
README = SCANNER_DIR / "README.md"
LIBRARY = SCANNER_DIR / "barcode-detector.js"
WASM = SCANNER_DIR / "zxing_reader.wasm"
# The design's four files: bytes and SHA-256 (barcode-scanner.md, "The library: pinned, checked, licensed").
FILES = {
    "barcode-detector.js": (43758, "915a6febe3edd6dab6a7c5a21f69cadd54e1d095cdde9a3eb62605b3db71bf60"),
    "zxing_reader.wasm": (946860, "5003fb4b88c4fbd1fd518a2fd8c8ad365c519e183a08c03a322dddfea3cea84e"),
    "LICENSE-barcode-detector.txt": (1068, "fb506e4ade12d7a9efa67c9d76a9a28c8e15d347ca49a69e48e29b40b34ad2ab"),
    "LICENSE-zxing-cpp.txt": (11358, "c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08"),
}
# Each npm tarball's address and integrity value (the npm registry, read 2026-11-27).
TARBALLS = {
    "https://registry.npmjs.org/barcode-detector/-/barcode-detector-3.2.3.tgz":
        "sha512-PLinpWGiOQoQH4X+YObWZ6iXeffXKDM3d4vnOD86481SvukIfvkf7jEE/tud9oI4HTDxtDdlHaFilA5Kn7Xa7A==",
    "https://registry.npmjs.org/zxing-wasm/-/zxing-wasm-3.1.6.tgz":
        "sha512-mU7UNuvl+hOT+nlSOQTMHZ2tM8lRMsbjDIp5IO/+HmBl/FOq77q0OSZPJ3cm42A9c1MKU6Uve67FiGdkhsrT9g==",
}
ZXING_CPP_COMMIT = "2c3dcfeffa7878950a58c1703c86774a428b0c91"
JSDELIVR = "https://fastly.jsdelivr.net/npm/zxing-wasm@3.1.6/dist/"


def _bound(text: str, export: str, value: str) -> list[str]:
    """The values written into the variable the library's `e.<export>=<variable>` names, as template literals of
    `value`'s pattern."""
    name, = re.findall(rf"\be\.{export}=([\w$]+)[,;}}]", text)
    return re.findall(rf"(?<![\w$.]){re.escape(name)}=`({value})`", text)


def test_each_scanner_file_is_the_one_its_readme_names():
    readme = {name: (int(size.replace(",", "")), sha256)
              for name, size, sha256 in README_FILE.findall(README.read_text(encoding="utf-8"))}
    assert readme == FILES
    committed = {name: (len(data), hashlib.sha256(data).hexdigest())
                 for name in FILES for data in [(SCANNER_DIR / name).read_bytes()]}
    assert committed == readme


def test_the_wasm_is_the_one_the_library_names():
    """The library exports the `.wasm`'s SHA-256 as ZXING_WASM_SHA256 through a variable: that variable holds the
    committed `.wasm`'s SHA-256, written nowhere else in the library. Its ZXING_CPP_COMMIT is the commit of zxing-cpp's
    licence the README names."""
    text = LIBRARY.read_text(encoding="utf-8")
    wasm = hashlib.sha256(WASM.read_bytes()).hexdigest()
    assert _bound(text, "ZXING_WASM_SHA256", "[0-9a-f]{64}") == [wasm]
    assert text.count(wasm) == 1
    assert _bound(text, "ZXING_CPP_COMMIT", "[0-9a-f]{40}") == [ZXING_CPP_COMMIT]
    licence = f"https://raw.githubusercontent.com/zxing-cpp/zxing-cpp/{ZXING_CPP_COMMIT}/LICENSE"
    assert licence in README.read_text(encoding="utf-8")


def test_the_library_names_one_outside_address():
    text = LIBRARY.read_text(encoding="utf-8")
    found = [match.start() for match in re.finditer(r"(?i)https?:", text)]
    assert len(found) == 1
    assert text.startswith(JSDELIVR, found[0])


def test_the_library_is_the_one_file_build():
    text = LIBRARY.read_text(encoding="utf-8")
    assert text.startswith("var BarcodeDetectionAPI=(function(e){")
    assert text.endswith("})({});")
    assert "e.BarcodeDetector=" in text and "e.prepareZXingModule=" in text


def test_the_licences_are_mit_and_apache():
    mit = (SCANNER_DIR / "LICENSE-barcode-detector.txt").read_text(encoding="utf-8")
    assert mit.startswith("MIT License\n\nCopyright (c) 2023 Ze-Zheng Wu")
    apache = (SCANNER_DIR / "LICENSE-zxing-cpp.txt").read_text(encoding="utf-8")
    assert "Apache License" in apache and "Version 2.0, January 2004" in apache


def test_the_readme_names_each_tarball_and_its_integrity():
    lines = README.read_text(encoding="utf-8").splitlines()
    for address, integrity in TARBALLS.items():
        assert any(address in line and integrity in line for line in lines), address
