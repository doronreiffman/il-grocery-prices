"""The barcode scanner's library for real (the barcode scanner plan's Task 7, q35; docs/barcode-scanner.md, "The
library: pinned, checked, licensed"): the committed barcode-detector.js and zxing_reader.wasm, run once under Node
through tests/scan_harness.js's `library` op, read a barcode drawn from shopper.bars' modules, the library's reader made
by scan.js's libraryDetector, which tells the library to take its .wasm from beside scan.js; and the only address the
library asks for is that .wasm on the site. Every other test of scan.js drives it with stand-ins. The retry batch
(between the plan's Tasks 8 and 9) adds the `retry` op: the library agrees with scan.js forgetting a reader whose .wasm
did not load and making another by libraryDetector. No test reaches the network: the ops' fetch answers the site's
.wasm with the committed file and refuses any other address. Node is a CI tool for these tests, as for scan.js's
(22.11.0 there); a machine without it fails them, as it should."""
from shopper.bars import modules
from test_scan_js import CODE, _run

SITE_WASM = "https://site.example/assets/zxing_reader.wasm"   # the .wasm beside the op's scan.js address


def test_the_real_library_reads_a_drawn_barcode_from_the_sites_own_wasm():
    answer = _run("library", {"modules": modules(CODE), "scale": 3, "quiet": 12, "height": 60})
    assert answer == {"found": [["ean_13", CODE]], "asked": [SITE_WASM]}


def test_after_a_wasm_that_did_not_load_the_same_reader_fails_again_and_a_new_one_reads_from_the_sites_wasm():
    """The retry batch's rule 9: with the network lost for the first reader, its .wasm does not load and its read
    rejects. With the network back, the same reader's read rejects again: the library keeps the failed module for it,
    which is why scan.js forgets that reader. A second reader made by libraryDetector, with no purge, reads the code:
    told again with a new locateFile function, the library drops the failed module. Every address the library asked
    for is the site's .wasm: two for the load that failed (streaming, then the whole file) and one for the next."""
    answer = _run("retry", {"modules": modules(CODE), "scale": 3, "quiet": 12, "height": 60})
    assert answer == {"first": "rejected", "again": "rejected", "found": [["ean_13", CODE]], "asked": [SITE_WASM] * 3}
