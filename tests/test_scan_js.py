"""scan.js (`src/shopper/static/scan.js`; docs/barcode-scanner.md, "What the shopper sees" and "Reading a barcode";
the barcode scanner plan's Task 3, q35) under Node, through `tests/scan_harness.js`: the rules that make a detector's
answer a read, and every word the view shows. The check digit is basket.barcode's twin; a read is the one valid code in
the picture, codes compared as search.js's barcodeOf gives them, so one UPC-A seen as its 12 digits and as its EAN-13
is one code; a code counts when two attempts running give it; the detector is asked for EAN-13, EAN-8 and UPC-A less
any it lacks; the browser's own reader is used when it lists EAN-13, unless the address asks for the library. The
script is also read as text: plain ASCII, no outside address, no clock, nothing kept, sent or sounded, and its three
files named between two marks.

The view and the camera's life (the plan's Task 4; the design's "How it loads" and "The camera's life"), in the
harness's fake page with its clock stepped by hand: the view shown on its stylesheet and the camera asked once it
shows (the ruling on the design's [D23], after the final review), so a view never shown asks for no camera; the back
camera by preference at 1920 by 1080 without sound, played in the page without sound; each failure's words; every way
out stopping every track and timer; the hint counted from the picture moving and the minute from the camera's stream,
again from the picture moving; a view whose stylesheet has not come ten seconds after the tap ending; and every
answer, a failure among them, that comes after its own opening ended dropped.

Reading through the view (the plan's Task 6; the design's "Reading a barcode"): the browser's own reader where it lists
EAN-13, else the library's, asked for at the tap and told to take its .wasm from the site before its reader is
made; the attempts, one at a time and at most one every 150 milliseconds, none while the site is asked; the four guards
before a product's page opens, the camera off and the button given back first; a code with no page asked once an
opening; a built-in reader that throws replaced by the library once; and every reading answer that comes after its own
opening ended dropped.

A failed file asked again on the next tap (the retry batch, between the plan's Tasks 8 and 9): a stylesheet that fails,
or is still loading when the ten seconds end its opening, leaves the head and is forgotten, though one still loading
when its opening ends another way is kept, and a dropped one's late error drops nothing newer; a library script that
fails leaves the head and is forgotten; a library reader whose read fails in its open opening is forgotten, so that
the next opening makes another, told where its .wasm is before it is made, and one whose read fails after its opening
ended is kept.

The final review's fix round (after the plan's Task 14): a browser whose dialog cannot open fails at once, asking for
nothing; a picture that never plays ends with the minute; the view closed by any way ends the opening; a closed view
holds no picture; and a code with no page read again puts back the site's line. Node is a CI tool for these tests, as
for search.js's (22.11.0 there); a machine without it fails them, as it should."""
import json
import random
import re
import subprocess
from pathlib import Path

import pytest

from basket.barcode import is_gs1
from basket.check import PRONOUNS, flatten
from shopper.words import NEVER, SCAN_BUTTON

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "src" / "shopper" / "static" / "scan.js"
DESIGN = (ROOT / "docs" / "barcode-scanner.md").read_text(encoding="utf-8")
SEES = DESIGN.split("\n## What the shopper sees\n")[1].split("\n## ")[0]   # the design's table of states and words

CODE = "7290000000015"    # passes the GS1 check digit
OTHER = "7290000000022"   # another that passes
BAD = "7290000000017"     # fails it: the typed-search tests' sample (tests/test_search_js.py's CODE)
UPC = "036000291452"      # a UPC-A
EAN8 = "96385074"         # an EAN-8

WORDS = {
    "title": "Scan a barcode",
    "starting": "Starting the camera\u2026",
    "aim": "Hold the barcode in the frame, about a hand's length away.",
    "small": "The picture never leaves your device.",
    "close": "Close",
    "hint": "Not reading? Move back a little and hold steady.",
    "many": "More than one barcode in view. Point at just one.",
    "barcode": "Barcode ",
    "camera": "No camera found.",
    "refused": "The camera was not allowed.",
    "start": "The scanner could not start.",
    "minute": "Nothing was read in a minute, so the camera was turned off.",
}
FILES = {"library": "barcode-detector.js", "wasm": "zxing_reader.wasm", "style": "scan.css"}


def _run(op, payload):
    done = subprocess.run(["node", "tests/scan_harness.js", op], input=json.dumps(payload), capture_output=True,
                          text=True, cwd=ROOT, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# guard 1: the GS1 check digit

def _check_digit(body):
    """The digit GS1 puts after `body`: counting left from it, the digits weigh 3, 1, 3, 1, ..., and the weighted sum
    plus it ends in 0. basket.barcode's rule written out, so that a code of 7 or 15 digits can hold it too."""
    weighted = sum(int(digit) * (3 if place % 2 == 0 else 1) for place, digit in enumerate(reversed(body)))
    return str(-weighted % 10)


def _digits(rng, length):
    """`length` random digits, the first 1 to 9: barcodeOf strips a code's leading zeros, so isGs1 never sees one."""
    return rng.choice("123456789") + "".join(rng.choices("0123456789", k=length - 1))


def test_the_check_digit_is_basket_barcodes_twin():
    """Over barcodeOf's outputs, isGs1 is basket.barcode.is_gs1: 2,000 random codes of 1 to 16 digits, then a code
    whose check digit holds at each length from 7 to 15 (7 and 15 fail on their length alone) and each with its last
    digit raised by one."""
    rng = random.Random(35)
    codes = [_digits(rng, rng.randint(1, 16)) for _ in range(2000)]
    held = [body + _check_digit(body) for body in (_digits(rng, length - 1) for length in range(7, 16))]
    assert [is_gs1(code) for code in held] == [False] + [True] * 7 + [False]   # the helper is basket.barcode's rule
    raised = [code[:-1] + str((int(code[-1]) + 1) % 10) for code in held]
    codes += held + raised
    assert _run("isGs1", codes) == [is_gs1(code) for code in codes]


# guard 2: the one valid code in the picture

@pytest.mark.parametrize("values, read", [
    ([], None), ([BAD], None), (["abc"], None),                        # nothing valid in the picture
    ([CODE], {"code": CODE}), ([EAN8], {"code": EAN8}),
    ([CODE, BAD], {"code": CODE}), ([BAD, CODE], {"code": CODE}),       # a code that fails is dropped
    ([CODE, CODE], {"code": CODE}),                                     # one code seen twice is one code
    (["0" + CODE], {"code": CODE}),                                     # the code as barcodeOf gives it
    ([CODE, OTHER], {"many": True}),                                    # two different codes open nothing
])
def test_a_read_is_the_one_valid_code_in_the_picture(values, read):
    assert _run("readOf", [values]) == [read]


def test_a_upc_a_with_or_without_its_leading_zero_is_one_code():
    """Review Focus 3: a UPC-A read as its 12 digits by one reader and as the 13-digit EAN-13 made of it (a leading 0)
    by another, or as both in one picture by a reader asked for both formats (the pre-flight's D8; whether one does is
    UNVERIFIED), is one code: one page, never "More than one barcode in view"."""
    reads = _run("readOf", [[UPC], ["0" + UPC], [UPC, "0" + UPC], ["0" + UPC, UPC]])
    assert reads == [{"code": "36000291452"}] * 4
    assert _run("confirmed", [[reads[0], reads[1]], [reads[1], reads[0]]]) == [True, True]


# guard 3: the same code on two attempts running

@pytest.mark.parametrize("previous, read, counts", [
    ({"code": CODE}, {"code": CODE}, True),
    (None, {"code": CODE}, False),               # nothing read on the attempt before
    ({"many": True}, {"code": CODE}, False),     # two codes in view on the attempt before
    ({"code": OTHER}, {"code": CODE}, False),    # another code on the attempt before
    ({"code": CODE}, None, False),
    ({"code": CODE}, {"many": True}, False),
    ({"many": True}, {"many": True}, False),     # two pictures with two codes in view are no read
])
def test_a_code_counts_on_two_attempts_running(previous, read, counts):
    assert _run("confirmed", [[previous, read]]) == [counts]


# what the detector is asked for, and which detector

def test_the_formats_are_ean_13_ean_8_and_upc_a_as_the_reader_lists_them():
    assert _run("words", None)["FORMATS"] == ["ean_13", "ean_8", "upc_a"]
    asked = _run("formatsFor", [["qr_code", "upc_a", "ean_13", "upc_e"], [], ["upc_a", "code_128", "ean_8", "ean_13"]])
    assert asked == [["ean_13", "upc_a"], [], ["ean_13", "ean_8", "upc_a"]]


@pytest.mark.parametrize("supported, search, built_in", [
    (["ean_13"], "", True),
    (["ean_8", "upc_a"], "", False),             # a reader of its own without EAN-13
    (None, "", False),                           # no reader of its own
    (["ean_13"], "?scan=library", False),        # the switch for checks
    (["ean_13"], "?words=on&scan=library", False),
    (["ean_13"], "?scan=other", True),
])
def test_the_built_in_reader_needs_ean_13_and_no_switch(supported, search, built_in):
    assert _run("usesBuiltIn", [[supported, search]]) == [built_in]


# the words

def test_the_views_words_are_the_designs():
    """The words of the design's table, each as it starts there in quotes; the view's title is the button's words."""
    assert _run("words", None)["WORDS"] == WORDS
    assert WORDS["title"] == SCAN_BUTTON
    assert [word for word in WORDS.values() if f'"{word}' not in SEES] == []


def test_the_scanners_words_keep_the_pages_rules():
    """No NEVER phrase and no "we", "our" or "us", flattened as the site check flattens (basket.check). The exact words
    above fix them today; this holds any later change to them to the pages' rules (the pre-flight's M7)."""
    for word in _run("words", None)["WORDS"].values():
        assert [phrase for phrase in NEVER if flatten(phrase) in flatten(word)] == [], word
        assert not PRONOUNS.search(flatten(word)), word


def test_the_scanners_could_not_start_line_is_the_pages():
    """search.js writes its own "could not start" line when the scanner's file does not load or will not start, and
    scan.js hands over WORDS.start when its camera or reader will not: the shopper reads one sentence either way."""
    done = subprocess.run(["node", "tests/search_harness.js", "scanwords"], input="null", capture_output=True, text=True,
                          cwd=ROOT, timeout=60)
    assert done.returncode == 0, done.stderr
    assert _run("words", None)["WORDS"]["start"] == json.loads(done.stdout)["SCAN_FAILED"]


# the script as text

def test_the_scanner_is_plain_ascii_and_names_no_outside_address():
    data = SCRIPT.read_bytes()
    assert [byte for byte in data if not (32 <= byte <= 126 or byte in (9, 10))] == []
    text = data.decode("ascii")
    assert not re.search(r"https?:", text, re.I)
    assert "innerHTML" not in text
    assert not re.search(r"\bDate\b", text)
    assert "performance" not in text


def test_the_scanner_keeps_sends_and_sounds_nothing():
    """The anti-goal "a picture, a frame or a read code kept or sent", and the design's "no sound, no vibration"."""
    text = SCRIPT.read_text(encoding="ascii")
    needles = ("fetch(", "XMLHttpRequest", "sendBeacon", "localStorage", "sessionStorage", "indexedDB", "vibrate",
               "Audio")
    assert [needle for needle in needles if needle in text] == []


def test_the_scanner_names_its_three_files_between_two_marks():
    """The JSON between the two marks is json.dumps' form, which the site's build rewrites with the hashed names."""
    parts = SCRIPT.read_text(encoding="ascii").split("/*FILES*/")
    assert len(parts) == 3, "scan.js holds its files between two /*FILES*/ marks"
    assert parts[1] == json.dumps(FILES)
    assert _run("words", None)["FILES"] == FILES


# the page's one global scope

def test_the_scanner_shares_no_top_level_name_with_the_search_script():
    """search.js and scan.js are classic scripts in the page's one global scope, search.js first and scan.js on the
    tap. The tests above load each file in a scope of its own, so they cannot see a name both declare at the top. In
    the page, a const or let that clashes stops scan.js with a SyntaxError (its script element still fires load), and a
    function both declare silently replaces search.js's own, so typed search would run the scanner's code (the review
    of the plan's Task 3)."""
    search, scan = _run("together", ["search.js", "scan.js"])
    assert (search["error"], scan["error"], scan["changed"]) == (None, None, [])
    assert {"barcodeOf", "link"} <= set(search["added"]) and "readOf" in scan["added"]   # both scripts really ran


# the view and the camera's life (the plan's Task 4)

HERE = "https://site.example/assets/"   # the harness's address for scan.js's folder
STYLE = f"style {HERE}scan.css"
CAMERA = {"audio": False,
          "video": {"facingMode": {"ideal": "environment"}, "width": {"ideal": 1920}, "height": {"ideal": 1080}}}
VIEW = ('<dialog class="scan-view" aria-labelledby="scan-title"><h2 id="scan-title">Scan a barcode</h2>'
        '<div class="frame"><video playsinline muted autoplay></video><div class="aim"></div></div>'
        '<div aria-live="polite"><p class="said">{said}</p><p class="digits">{digits}</p></div>'
        '<p><small>The picture never leaves your device.</small></p><button>Close</button></dialog>')


def _view(**payload):
    return _run("view", payload)


def _ends(answer):
    """The handoffs' answers in the log, in order: each "closed" or "failed <reason>"."""
    return [entry for entry in answer["log"] if entry == "closed" or entry.startswith("failed ")]


def _camera(answer):
    """The log without its readers made: the harness's default reader, the browser's own listing EAN-13 and reading
    nothing, is made in every opening at a moment that depends on the order promises settle in, and the reading's own
    tests below read it."""
    return [entry for entry in answer["log"] if not entry.startswith("detector ")]


def test_the_view_opens_on_its_stylesheet_and_the_camera_is_asked_once_it_shows():
    """The ruling on the design's [D23] (the final review's recommendation 3): the stylesheet at the tap, the view
    shown when it loads, and the camera asked right after, so the camera is never on with no view open and in front."""
    answer = _view()
    assert _camera(answer)[:3] == [STYLE, "shown", "camera"]
    assert answer["said"][0] == WORDS["starting"]
    # the view waits for its stylesheet, and the camera for the view
    waiting = _view(styleAfter=1000, steps=[{"wait": 999}])
    assert (_camera(waiting), waiting["open"], waiting["constraints"]) == ([STYLE], False, None)
    assert _view(styleAfter=1000, steps=[{"wait": 1000}])["open"]
    asking = _view(cameraAfter=3000, steps=[{"wait": 1}])
    assert (_camera(asking), asking["said"], asking["open"]) == ([STYLE, "shown", "camera"], [WORDS["starting"]], True)


def test_a_stylesheet_that_fails_cannot_start():
    """Review Focus 5: a view without its rules is no view, and no camera is asked for it."""
    answer = _view(style="fails")
    assert _camera(answer) == [STYLE, "failed The scanner could not start."]
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"], answer["listening"]) == ([], 0, False, 0)


def test_the_camera_asked_is_the_back_one_by_preference_at_1920_by_1080_without_sound():
    assert _view()["constraints"] == CAMERA


def test_the_video_plays_in_the_page_without_sound():
    assert _view()["video"] == {"playsinline": True, "muted": True}


def test_the_view_from_the_tap_to_a_moving_picture():
    answer = _view()
    assert answer["said"] == [WORDS["starting"], WORDS["aim"]]
    assert answer["view"] == VIEW.format(said=WORDS["aim"], digits="")
    assert (answer["open"], answer["views"], answer["timers"]) == (True, 1, 3)   # the hint, the minute, the next read


@pytest.mark.parametrize("payload, reason", [
    ({"camera": "NotAllowedError"}, "refused"),
    ({"camera": "NotFoundError"}, "camera"),
    ({"camera": "none"}, "camera"),              # no navigator.mediaDevices: a page the browser gives no camera
    ({"camera": "no getUserMedia"}, "camera"),
    ({"camera": "NotReadableError"}, "start"),   # the camera held by another program
    ({"play": "NotAllowedError"}, "start"),      # a picture that will not play: no refusal of the camera
])
def test_each_camera_fault_says_why(payload, reason):
    answer = _view(**payload)
    assert answer["log"][-1] == f"failed {WORDS[reason]}"
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["open"], answer["timers"], answer["listening"]) == (False, 0, 0)
    assert all(count == 1 for count in answer["tracks"])


@pytest.mark.parametrize("steps, ending", [
    ([{"press": "close"}], "closed"),
    ([{"press": "escape"}], "closed"),
    ([{"page": "hide"}], "closed"),
    ([{"page": "hidden"}], "closed"),
    ([{"wait": 60000}], f"failed {WORDS['minute']}"),
])
def test_every_way_out_stops_every_track_and_every_timer(steps, ending):
    answer = _view(steps=steps)
    assert (answer["tracks"], answer["timers"], answer["open"], answer["listening"]) == ([1, 1], 0, False, 0)
    assert _ends(answer) == [ending]
    assert answer["log"].index("playing") < answer["log"].index("stopped") < answer["log"].index(ending)


def test_the_hint_comes_five_seconds_after_the_picture_moves_once():
    assert _view(steps=[{"wait": 4999}])["said"][-1] == WORDS["aim"]
    assert _view(steps=[{"wait": 5000}])["said"][-1] == WORDS["hint"]
    assert _view(steps=[{"wait": 5000}, {"wait": 20000}])["said"] == [WORDS["starting"], WORDS["aim"], WORDS["hint"]]
    # counted from the picture moving, not from the tap
    assert _view(playAfter=2000, steps=[{"wait": 6999}])["said"][-1] == WORDS["aim"]
    assert _view(playAfter=2000, steps=[{"wait": 7000}])["said"][-1] == WORDS["hint"]


def test_a_minute_turns_the_camera_off():
    before = _view(steps=[{"wait": 59999}])
    assert before["open"] and _ends(before) == []
    after = _view(steps=[{"wait": 60000}])
    assert (after["log"][-1], after["open"]) == (f"failed {WORDS['minute']}", False)
    # counted from the picture moving, not from the tap
    assert _ends(_view(playAfter=2000, steps=[{"wait": 61999}])) == []
    assert _ends(_view(playAfter=2000, steps=[{"wait": 62000}])) == [f"failed {WORDS['minute']}"]


def test_a_stylesheet_that_never_answers_ends_the_opening_ten_seconds_after_the_tap_with_no_camera_asked():
    """A stylesheet stalled on a shop's weak signal leaves no view to close, so the opening ends by itself, and the
    camera, asked only once the view shows, is never asked (the anti-goal "the camera on with no camera view open and
    in front"). A view shown in time waits for the camera as long as it takes, since Close is there."""
    waiting = _view(styleAfter=600000, steps=[{"wait": 9999}])
    assert (_camera(waiting), waiting["tracks"], waiting["open"], _ends(waiting)) == ([STYLE], [], False, [])
    ended = _view(styleAfter=600000, steps=[{"wait": 10000}])
    assert _camera(ended) == [STYLE, "failed The scanner could not start."]
    assert (ended["tracks"], ended["timers"], ended["open"], ended["listening"]) == ([], 0, False, 0)
    shown = _view(styleAfter=5000, cameraAfter=20000, steps=[{"wait": 15000}])
    assert (_camera(shown), shown["open"], shown["timers"]) == ([STYLE, "shown", "camera"], True, 0)


def test_a_camera_that_answers_after_the_view_closed_is_stopped_at_once():
    """Review Focus 1: the anti-goal "the camera on with no camera view open and in front"."""
    answer = _view(cameraAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"wait": 5000}])
    assert _camera(answer) == [STYLE, "shown", "camera", "closed", "stopped"]
    assert answer["tracks"] == [1, 1]
    assert (answer["open"], answer["timers"]) == (False, 0)


def test_a_second_opening_reuses_the_view_and_its_stylesheet():
    answer = _view(steps=[{"press": "close"}, {"again": True}])
    assert [entry for entry in answer["log"] if entry.startswith("style ")] == [STYLE]
    assert answer["log"].count("camera") == 2
    assert answer["views"] == 1
    assert answer["said"] == [WORDS["starting"], WORDS["aim"]] * 2
    assert (answer["open"], answer["tracks"]) == (True, [1, 1, 0, 0])


def test_a_hidden_page_does_not_come_back_with_the_camera_on():
    answer = _view(steps=[{"page": "hidden"}, {"page": "visible"}, {"wait": 1000}])
    assert answer["log"].count("camera") == 1
    assert (answer["tracks"], answer["open"]) == ([1, 1], False)


def test_a_call_while_the_view_is_open_does_nothing():
    answer = _view(steps=[{"again": True}, {"press": "close"}])
    assert _camera(answer) == [STYLE, "shown", "camera", "playing", "stopped", "closed"]


# every answer that comes after its own opening ended drops itself

def test_a_stylesheet_that_loads_after_the_view_ended_never_shows_it():
    """Nor asks for the camera: the opening ended before its view could show."""
    answer = _view(styleAfter=3000, steps=[{"wait": 1000}, {"page": "hidden"}, {"wait": 5000}])
    assert _camera(answer) == [STYLE, "closed"]
    assert (answer["open"], answer["said"], answer["tracks"], answer["timers"]) == (False, [WORDS["starting"]], [], 0)


def test_a_picture_that_moves_after_the_view_closed_sets_no_line_and_no_timer():
    answer = _view(playAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"wait": 5000}])
    assert answer["said"] == [WORDS["starting"]]
    assert (answer["timers"], answer["open"], answer["tracks"]) == (0, False, [1, 1])
    assert _ends(answer) == ["closed"]


def test_a_first_openings_late_camera_does_not_touch_the_second():
    """The first opening's camera answers during the second: it goes off at once, and the second's own picture is the
    one that plays, with its own timers."""
    answer = _view(cameraAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"again": True}, {"wait": 5000}])
    assert _camera(answer) == [STYLE, "shown", "camera", "closed", "shown", "camera", "stopped", "playing"]
    assert answer["tracks"] == [1, 1, 0, 0]
    assert (answer["open"], answer["timers"], answer["said"]) == (True, 3, [WORDS["starting"], WORDS["aim"]])


@pytest.mark.parametrize("payload, log, still_open", [
    # Close while the browser's prompt is up, then the prompt turned down
    ({"camera": "NotAllowedError", "cameraAfter": 3000, "steps": [{"wait": 1000}, {"press": "close"}, {"wait": 5000}]},
     [STYLE, "shown", "camera", "closed"], False),
    # a picture that fails to play after Close
    ({"play": "AbortError", "playAfter": 3000, "steps": [{"wait": 1000}, {"press": "close"}, {"wait": 5000}]},
     [STYLE, "shown", "camera", "playing", "stopped", "closed"], False),
    # a first opening's late refusal during a second opening: the second's view stays open
    ({"camera": "NotAllowedError", "cameraAfter": 3000,
      "steps": [{"wait": 1000}, {"press": "close"}, {"again": True}, {"wait": 2500}]},
     [STYLE, "shown", "camera", "closed", "shown", "camera"], True),
])
def test_a_failure_that_comes_after_its_opening_ended_ends_nothing(payload, log, still_open):
    """Exactly one of failed or closed once an opening (the review of the plan's Task 4, Important 1)."""
    answer = _view(**payload)
    assert (_camera(answer), answer["open"]) == (log, still_open)
    assert len(_ends(answer)) == 1


# reading through the view (the plan's Task 6)

LIBRARY_SCRIPT = f"script {HERE}barcode-detector.js"
PREPARE = f"prepare {HERE}zxing_reader.wasm"           # the library told to take its .wasm from the site
BUILT_IN = "detector built-in ean_13"                  # the harness's default reader, made
FROM_LIBRARY = "detector library ean_13,ean_8,upc_a"
ALL_FORMATS = ["ean_13", "ean_8", "upc_a", "qr_code"]
NO_PAGE = "This site has no page for that barcode."           # search.js's NO_PAGE, handed over by its lookup
NOT_REACHED = "Could not reach the site just now. Try again."  # search.js's FAILED
LATE = [{"wait": 1000}, {"press": "close"}, {"wait": 5000}]                  # an answer due after Close
DURING = [{"wait": 1000}, {"press": "close"}, {"again": True}, {"wait": 4500}]  # one due during a second opening


def _lookups(answer):
    return [entry for entry in answer["log"] if entry.startswith("lookup ")]


def _made(answer):
    """The readers made, in order: each "detector built-in <formats>" or "detector library <formats>"."""
    return [entry for entry in answer["log"] if entry.startswith("detector ")]


def _library(answer):
    """The library's entries in the log: its script asked for, its .wasm's address set, its reader made."""
    return [entry for entry in answer["log"] if entry.startswith(("script ", "prepare ", "detector library "))]


def _went(answer):
    return [entry for entry in answer["log"] if entry.startswith("went ")]


def _in_order(log, *entries):
    """True when every one of `entries` is in `log`, each after the one before it."""
    at = -1
    for entry in entries:
        if entry not in log[at + 1:]:
            return False
        at = log.index(entry, at + 1)
    return True


def test_a_built_in_reader_that_lists_ean_13_is_used():
    answer = _view(builtIn={"formats": ALL_FORMATS})
    assert _made(answer) == ["detector built-in ean_13,ean_8,upc_a"]
    assert _library(answer) == []
    assert answer["lists"] == {"builtIn": 1, "library": 0}


@pytest.mark.parametrize("payload", [
    {"builtIn": None},                                                  # no reader of its own
    {"builtIn": {"formats": ["qr_code"]}},                              # one without EAN-13
    {"builtIn": {"formats": ALL_FORMATS}, "search": "?scan=library"},   # the switch for checks
    {"builtIn": {"formats": "throws"}},                                 # a list that throws, read as none
])
def test_without_a_built_in_ean_13_reader_the_library_is_used(payload):
    """The anti-goal "the library's default .wasm address": the address is set before the library's reader is made."""
    answer = _view(**payload)
    assert _in_order(answer["log"], LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY)
    assert _made(answer) == [FROM_LIBRARY]


def test_the_library_and_the_browsers_list_are_asked_at_the_tap():
    """Not after the view shows, as the camera is (the ruling on the design's [D23]): with the stylesheet still loading,
    the library's script is in the head and the browser's own list asked, and no camera."""
    library = _view(builtIn=None, styleAfter=500)
    assert _camera(library) == [STYLE, LIBRARY_SCRIPT, PREPARE]
    built_in = _view(styleAfter=500)
    assert (_camera(built_in), built_in["lists"]) == ([STYLE], {"builtIn": 1, "library": 0})


def test_the_library_and_its_reader_come_once_a_page():
    """The script joins the head once a page, and the reader made in the first opening serves every later one: told
    the .wasm's address again, in a new function, the library drops the module it made and loads the .wasm afresh
    (its prepareZXingModule compares the overrides it holds with the new ones value by value; read in the vendored
    barcode-detector.js)."""
    answer = _view(builtIn=None, library={"frames": [[], [], [CODE], [CODE]]},
                   steps=[{"wait": 150}, {"press": "close"}, {"again": True}, {"wait": 150}])
    assert _library(answer) == [LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY]
    assert _lookups(answer) == [f"lookup {CODE}"]   # the second opening reads with it


def test_a_code_read_on_two_attempts_running_opens_its_page():
    """Review Focus 2: the camera off and the button given back, then the page."""
    answer = _view(builtIn={"frames": [[CODE], [CODE]]}, lookups={CODE: "page"}, steps=[{"wait": 150}])
    log = answer["log"]
    assert log[log.index(f"lookup {CODE}"):] == [f"lookup {CODE}", "stopped", "closed", f"went p/{CODE}.html"]
    assert answer["digits"] == [WORDS["barcode"] + CODE]
    assert (answer["tracks"], answer["timers"], answer["open"]) == ([1, 1], 0, False)


def test_a_code_read_once_opens_nothing():
    answer = _view(builtIn={"frames": [[CODE]]}, lookups={CODE: "page"}, steps=[{"wait": 1500}])
    assert (_lookups(answer), answer["digits"], answer["open"]) == ([], [], True)


def test_something_between_two_reads_starts_the_count_again():
    for between in ([], [CODE, OTHER]):   # nothing in the picture, or two codes
        frames = [[CODE], between, [CODE]]
        assert _lookups(_view(builtIn={"frames": frames}, steps=[{"wait": 1500}])) == []
        assert _lookups(_view(builtIn={"frames": frames + [[CODE]]}, steps=[{"wait": 1500}])) == [f"lookup {CODE}"]


def test_a_code_that_fails_its_check_digit_is_dropped_without_a_word():
    answer = _view(builtIn={"frames": [[BAD]] * 4}, steps=[{"wait": 600}])
    assert _lookups(answer) == []
    assert answer["said"] == [WORDS["starting"], WORDS["aim"]]
    assert (answer["digits"], answer["detects"]) == ([], 5)


def test_two_codes_in_view_open_nothing_and_say_so():
    answer = _view(builtIn={"frames": [[CODE, OTHER]] * 3}, steps=[{"wait": 600}])
    assert (_lookups(answer), answer["digits"]) == ([], [])
    assert answer["said"][-1] == WORDS["many"]


def test_a_code_with_no_page_is_asked_once_an_opening():
    frames = {"frames": [[CODE]] * 12}
    first = [{"wait": 1050}]   # 8 attempts, at 0, 150, ..., 1050
    answer = _view(builtIn=frames, steps=first)
    assert _lookups(answer) == [f"lookup {CODE}"]
    assert answer["said"][-1] == NO_PAGE
    assert (answer["detects"], answer["open"]) == (8, True)   # reading goes on
    again = _view(builtIn=frames, steps=first + [{"press": "close"}, {"again": True}, {"wait": 450}])
    assert _lookups(again) == [f"lookup {CODE}"] * 2


def test_a_site_not_reached_says_so_and_the_code_is_asked_again():
    """Review Focus 5. After the site's answer the count starts again: one more read of the code is not enough."""
    lookups = {CODE: "unreached"}
    once = _view(builtIn={"frames": [[CODE]] * 3}, lookups=lookups, steps=[{"wait": 600}])
    assert _lookups(once) == [f"lookup {CODE}"]
    assert (once["said"][-1], once["open"]) == (NOT_REACHED, True)
    twice = _view(builtIn={"frames": [[CODE]] * 4}, lookups=lookups, steps=[{"wait": 600}])
    assert _lookups(twice) == [f"lookup {CODE}"] * 2


def test_one_attempt_at_a_time_at_most_every_150_ms():
    assert _view(steps=[{"wait": 1499}])["detects"] == 10
    assert _view(steps=[{"wait": 1500}])["detects"] == 11   # at 0, 150, ..., 1500
    slow = {"after": 400}                                    # each detect takes 400 ms
    assert _view(builtIn=slow, steps=[{"wait": 1099}])["detects"] == 2
    assert _view(builtIn=slow, steps=[{"wait": 1100}])["detects"] == 3   # at 0, 550 and 1100


def test_no_attempt_while_the_site_is_asked():
    payload = {"builtIn": {"frames": [[CODE], [CODE]]}, "lookupAfter": 1000}   # asked at 150, answered at 1150
    asked = _view(**payload, steps=[{"wait": 150}])
    waited = _view(**payload, steps=[{"wait": 1299}])
    assert _lookups(asked) == _lookups(waited) == [f"lookup {CODE}"]
    assert asked["detects"] == waited["detects"] == 2
    assert _view(**payload, steps=[{"wait": 1300}])["detects"] == 3   # the next, 150 ms after the answer


def test_a_read_restarts_the_minute():
    payload = {"builtIn": {"frames": [[]] * 333 + [[CODE], [CODE]]}}   # the read at 50,100 milliseconds
    before = _view(**payload, steps=[{"wait": 110099}])
    assert (_lookups(before), before["open"]) == ([f"lookup {CODE}"], True)
    after = _view(**payload, steps=[{"wait": 110100}])
    assert (after["log"][-1], after["open"]) == (f"failed {WORDS['minute']}", False)


def test_the_hint_never_comes_after_a_read():
    answer = _view(builtIn={"frames": [[CODE], [CODE]]}, steps=[{"wait": 6000}])
    assert answer["said"] == [WORDS["starting"], WORDS["aim"], NO_PAGE]


def test_a_second_opening_shows_no_digits_from_the_first():
    answer = _view(builtIn={"frames": [[CODE], [CODE]]}, steps=[{"wait": 300}, {"press": "close"}, {"again": True}])
    assert answer["digits"] == [WORDS["barcode"] + CODE, ""]
    assert answer["view"] == VIEW.format(said=WORDS["aim"], digits="")


def test_a_built_in_reader_that_throws_gives_way_to_the_library_once():
    answer = _view(builtIn={"frames": ["throws"]}, library={"frames": [[CODE], [CODE]]}, steps=[{"wait": 300}])
    assert _in_order(answer["log"], BUILT_IN, LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY, f"lookup {CODE}")
    assert (_made(answer), answer["open"]) == ([BUILT_IN, FROM_LIBRARY], True)


@pytest.mark.parametrize("payload", [
    {"builtIn": {"frames": ["throws"]}, "library": {"frames": ["throws"]}},   # the browser's, then the library's
    {"builtIn": None, "library": {"frames": ["throws"]}},                     # the library's alone
])
def test_a_second_fault_cannot_start(payload):
    answer = _view(**payload, steps=[{"wait": 300}])
    assert answer["log"][-1] == "failed The scanner could not start."
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"]) == ([1, 1], 0, False)


def test_a_library_that_does_not_load_cannot_start():
    """Review Focus 5."""
    answer = _view(builtIn=None, library="fails")
    assert answer["log"][-1] == f"failed {WORDS['start']}"
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"], _made(answer)) == ([1, 1], 0, False, [])


def test_a_reader_fault_between_two_reads_starts_the_count_again():
    """The fix round's Important 1: a fault is something between two reads, so the code read by the browser's reader,
    then its fault, then the same code read once by the library is no read."""
    payload = {"builtIn": {"frames": [[CODE], "throws"]}, "steps": [{"wait": 600}]}
    once = _view(**payload, library={"frames": [[CODE]]})
    assert (_lookups(once), _made(once)) == ([], [BUILT_IN, FROM_LIBRARY])
    assert _lookups(_view(**payload, library={"frames": [[CODE], [CODE]]})) == [f"lookup {CODE}"]


def test_a_browser_reader_that_will_not_start_cannot_start():
    """The fix round's Minor 2: a browser's reader whose constructor throws, a reader that will not start. Its list
    answers once the camera is on, which the failure turns off (at once, the opening would end before the view shows,
    no camera asked: the final review's ruling on [D23])."""
    answer = _view(builtIn={"construct": "throws", "formatsAfter": 100}, steps=[{"wait": 100}])
    assert answer["log"][-1] == f"failed {WORDS['start']}"
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"]) == ([1, 1], 0, False)
    assert (_made(answer), _library(answer)) == ([], [])


@pytest.mark.parametrize("library", [{"formats": "throws"}, {"construct": "throws"}])   # its list, or its constructor
def test_a_library_reader_that_will_not_start_cannot_start(library):
    """The fix round's Minor 2: the library's script loads, but its reader will not start."""
    answer = _view(builtIn=None, library=library)
    assert answer["log"][-1] == f"failed {WORDS['start']}"
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"], _made(answer)) == ([1, 1], 0, False, [])


# every reading answer that comes after its own opening ended drops itself

@pytest.mark.parametrize("formats", [["ean_13"], ["qr_code"]])   # the browser's own reader, or the library's
def test_a_format_list_that_comes_after_its_opening_ended_makes_no_reader(formats):
    late = _view(builtIn={"formats": formats, "formatsAfter": 3000}, steps=LATE)
    assert (_made(late), _library(late)) == ([], [])
    assert (late["detects"], late["timers"], _ends(late)) == (0, 0, ["closed"])


def test_a_first_openings_late_format_list_does_not_touch_the_second():
    answer = _view(builtIn={"formatsAfter": 3000}, steps=DURING)   # the first's at 3000, the second's at 4000
    assert _made(answer) == [BUILT_IN]
    assert (answer["open"], answer["timers"], _ends(answer)) == (True, 3, ["closed"])


def test_a_library_that_loads_after_its_opening_ended_asks_nothing():
    late = _view(builtIn=None, libraryAfter=3000, steps=LATE)
    assert (_library(late), late["lists"]["library"]) == ([LIBRARY_SCRIPT], 0)
    assert (late["detects"], late["timers"], _ends(late)) == (0, 0, ["closed"])
    during = _view(builtIn=None, libraryAfter=3000, steps=DURING)   # it loads at 3000, during the second
    assert (_library(during), during["lists"]["library"]) == ([LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY], 1)
    assert (during["open"], during["timers"], _ends(during)) == (True, 3, ["closed"])


def test_a_library_that_fails_after_its_opening_ended_ends_nothing():
    late = _view(builtIn=None, library="fails", libraryAfter=3000, steps=LATE)
    assert (_ends(late), late["timers"], late["open"]) == (["closed"], 0, False)


def test_a_library_format_list_that_comes_after_its_opening_ended_makes_no_reader():
    late = _view(builtIn=None, library={"formatsAfter": 3000}, steps=LATE)
    assert _library(late) == [LIBRARY_SCRIPT]
    assert (late["detects"], late["timers"], _ends(late)) == (0, 0, ["closed"])
    during = _view(builtIn=None, library={"formatsAfter": 3000}, steps=DURING)   # the second's list at 4000
    assert _library(during) == [LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY]
    assert (during["detects"], during["open"], during["timers"], _ends(during)) == (11, True, 3, ["closed"])


def test_a_picture_read_after_its_opening_ended_counts_for_nothing():
    """The second attempt's detect, from 550 to 950 ms, ends after Close at 700: its code would be the second read."""
    payload = {"builtIn": {"frames": [[CODE], [CODE]], "after": 400}}
    late = _view(**payload, steps=[{"wait": 700}, {"press": "close"}, {"wait": 5000}])
    assert (_lookups(late), late["digits"], late["timers"], _ends(late)) == ([], [], 0, ["closed"])
    during = _view(**payload, steps=[{"wait": 700}, {"press": "close"}, {"again": True}, {"wait": 1000}])
    assert (_lookups(during), during["digits"], during["open"], _ends(during)) == ([], [], True, ["closed"])
    assert during["timers"] == 3


def test_a_reader_fault_after_its_opening_ended_asks_for_nothing():
    late = _view(builtIn={"frames": ["throws"], "after": 3000}, steps=LATE)
    assert _library(late) == []
    assert (late["timers"], _ends(late)) == (0, ["closed"])


@pytest.mark.parametrize("kind", ["page", "none", "unreached"])
def test_a_site_answer_that_comes_after_its_opening_ended_does_nothing(kind):
    payload = {"builtIn": {"frames": [[CODE], [CODE]]}, "lookups": {CODE: kind}, "lookupAfter": 3000}
    late = _view(**payload, steps=LATE)   # asked at 150, answered at 3150
    assert (_went(late), late["said"]) == ([], [WORDS["starting"], WORDS["aim"]])
    assert (late["tracks"], late["timers"], _ends(late)) == ([1, 1], 0, ["closed"])


def test_a_first_openings_late_page_does_not_close_the_second():
    payload = {"builtIn": {"frames": [[CODE], [CODE]]}, "lookups": {CODE: "page"}, "lookupAfter": 3000}
    answer = _view(**payload, steps=DURING)
    assert _went(answer) == []
    assert (answer["open"], answer["tracks"], _ends(answer)) == (True, [1, 1, 0, 0], ["closed"])


# a failed file is asked again on the next tap (the retry batch, between the plan's Tasks 8 and 9)

FAILED_START = f"failed {WORDS['start']}"


def _styles(answer):
    """The stylesheet's links that joined the head, in order."""
    return [entry for entry in answer["log"] if entry.startswith("style ")]


def test_a_stylesheet_that_fails_is_dropped_and_the_next_opening_asks_again():
    """The retry batch's rule 1: the failed link leaves the head and is forgotten, the opening that saw it still fails
    to start, and the next opening adds a new link and shows the view when that one loads."""
    failed = _view(style=["fails"])
    assert (_ends(failed), failed["head"]) == ([FAILED_START], [])
    again = _view(style=["fails"], steps=[{"again": True}])
    assert (_styles(again), again["head"]) == ([STYLE, STYLE], [STYLE])
    assert (again["open"], _ends(again)) == (True, [FAILED_START])


def test_a_stylesheet_still_loading_at_ten_seconds_is_dropped_and_the_next_opening_asks_again():
    """Rule 2: the stalled link leaves the head and is forgotten with the ten seconds, so the next opening adds a new
    link rather than wait on the stuck one."""
    dropped = _view(styleAfter=[600000], steps=[{"wait": 10000}])
    assert (_ends(dropped), dropped["head"]) == ([FAILED_START], [])
    again = _view(styleAfter=[600000], steps=[{"wait": 10000}, {"again": True}])
    assert (_styles(again), again["head"], again["open"]) == ([STYLE, STYLE], [STYLE], True)


def test_a_stylesheet_still_loading_when_its_opening_ends_another_way_is_kept():
    """Rule 3: Close cannot be pressed yet, the view not being shown; the next opening takes the same request, and no
    second link joins the head while one is loading. Its own ten seconds drop it if it stalls (rule 2). Here the page
    is hidden while the link loads, then a second opening is shown when the one link loads. (A camera refused while
    the link loads, this test's second case before the final review, can no longer happen: the camera is asked once
    the view shows.)"""
    answer = _view(styleAfter=5000,
                   steps=[{"wait": 1000}, {"page": "hidden"}, {"page": "visible"}, {"again": True}, {"wait": 4000}])
    assert (_styles(answer), answer["head"], _ends(answer)) == ([STYLE], [STYLE], ["closed"])
    assert (answer["open"], "shown" in answer["log"]) == (True, True)


def test_a_dropped_stylesheets_late_error_drops_nothing_newer():
    """Rule 4: the first link stalls and is dropped at ten seconds; a second opening's link is still loading when the
    first link's error comes, at twelve (whether a browser fires one on a link out of the head is UNVERIFIED; the
    harness fires it): the second link stays in the head, its load at thirteen shows the view, and a third opening
    takes it, adding no link."""
    payload = {"style": ["fails", "loads"], "styleAfter": [12000, 3000]}
    first = [{"wait": 10000}, {"again": True}, {"wait": 2500}]   # to 12.5 seconds
    late = _view(**payload, steps=first)
    assert (_styles(late), late["head"], late["open"], _ends(late)) == ([STYLE, STYLE], [STYLE], False, [FAILED_START])
    after = _view(**payload, steps=first + [{"wait": 500}, {"press": "close"}, {"again": True}])
    assert (_styles(after), after["head"], after["log"].count("shown")) == ([STYLE, STYLE], [STYLE], 2)
    assert (after["open"], _ends(after)) == (True, [FAILED_START, "closed"])


def test_a_library_script_that_fails_is_dropped_and_the_next_opening_asks_again():
    """Rule 5: the failed script leaves the head and is forgotten; the next opening that needs the library adds a new
    script and reads with it."""
    payload = {"builtIn": None, "library": ["fails", {"frames": [[CODE], [CODE]]}]}
    failed = _view(**payload)
    assert (_ends(failed), failed["head"]) == ([FAILED_START], [STYLE])
    again = _view(**payload, steps=[{"again": True}, {"wait": 150}])
    assert _library(again) == [LIBRARY_SCRIPT, LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY]
    assert (again["head"], _lookups(again), again["open"]) == ([STYLE, LIBRARY_SCRIPT], [f"lookup {CODE}"], True)


# a library reader whose read fails in its open opening, then a second opening that reads
THROWN = {"builtIn": None, "library": {"frames": ["throws", [CODE], [CODE]]}, "steps": [{"again": True}, {"wait": 150}]}


def test_a_library_reader_that_fails_is_forgotten_and_the_next_opening_makes_another():
    """Rule 6: the opening that saw the fault still fails to start; the next opening makes a new reader, through
    libraryDetector, and reads with it. The reader kept would fail again: tests/test_scan_library.py's retry test."""
    answer = _view(**THROWN)
    assert _library(answer) == [LIBRARY_SCRIPT, PREPARE, FROM_LIBRARY, PREPARE, FROM_LIBRARY]
    assert _in_order(answer["log"], FROM_LIBRARY, FAILED_START, FROM_LIBRARY)
    assert (_lookups(answer), answer["open"], _ends(answer)) == ([f"lookup {CODE}"], True, [FAILED_START])


def test_the_next_reader_is_told_where_its_wasm_is_before_it_is_made():
    """Rule 7: the reader made after one that failed comes through libraryDetector, so the library is told first where
    its .wasm is; told again with a new locateFile function, it drops the failed module and loads the .wasm afresh
    from the site (tests/test_scan_library.py's retry test). Made without, it would keep the failed module."""
    log = _view(**THROWN)["log"]
    after = log[log.index(FAILED_START):]
    assert [entry for entry in after if entry.startswith(("prepare ", "detector library "))] == [PREPARE, FROM_LIBRARY]


@pytest.mark.parametrize("steps, ends", [
    (LATE + [{"again": True}], ["closed"]),                                   # the fault after Close, then an opening
    (DURING + [{"press": "close"}, {"again": True}], ["closed", "closed"]),   # the fault during a second, then a third
])
def test_a_library_reader_that_fails_after_its_opening_ended_is_kept(steps, ends):
    """Rule 8: a fault that comes after its opening ended forgets nothing: every later opening reads with the one
    reader, and none makes another."""
    answer = _view(builtIn=None, library={"frames": ["throws"], "after": 3000}, steps=steps)
    assert (_made(answer), _ends(answer), answer["open"]) == ([FROM_LIBRARY], ends, True)


# the final review's fix round (after the plan's Task 14)

@pytest.mark.parametrize("built_in", [{}, None])   # a browser's own reader, or none
def test_a_browser_whose_dialog_cannot_open_cannot_start(built_in):
    """The final review's Important 1: in a browser without <dialog> (the made element has no showModal) the opening
    fails at once with the design's line, asking for nothing (no stylesheet, camera, library or format list), adding
    no listener or timer, and leaving nothing in the page: no unknown element at its end. The next tap does the same."""
    answer = _view(dialog="none", builtIn=built_in, steps=[{"again": True}])
    assert answer["log"] == [FAILED_START, FAILED_START]
    assert (answer["head"], answer["lists"], answer["constraints"]) == ([], {"builtIn": 0, "library": 0}, None)
    assert (answer["views"], answer["timers"], answer["listening"], answer["tracks"]) == (0, 0, 0, [])


def test_a_picture_that_never_plays_ends_with_the_minute():
    """The final review's Minor 5: the minute starts when the camera's stream arrives, so a play() that never settles
    still turns the camera off; it starts again when the picture moves (test_a_minute_turns_the_camera_off) and at each
    read (test_a_read_restarts_the_minute)."""
    stuck = {"playAfter": 10 ** 9}
    before = _view(**stuck, steps=[{"wait": 59999}])
    assert (before["open"], _ends(before), before["said"]) == (True, [], [WORDS["starting"]])
    after = _view(**stuck, steps=[{"wait": 60000}])
    assert _camera(after) == [STYLE, "shown", "camera", "playing", "stopped", f"failed {WORDS['minute']}"]
    assert (after["tracks"], after["timers"], after["open"], after["listening"]) == ([1, 1], 0, False, 0)
    # counted from the stream's arrival, not from the tap
    late = {**stuck, "cameraAfter": 2000}
    assert _ends(_view(**late, steps=[{"wait": 61999}])) == []
    assert _ends(_view(**late, steps=[{"wait": 62000}])) == [f"failed {WORDS['minute']}"]


def test_the_view_closed_another_way_turns_the_camera_off():
    """The final review's Minor 7: whatever closes the dialog ends the open opening, so a closed view always means the
    camera off; here its close() called from outside the script, which fires its close event and no cancel."""
    answer = _view(steps=[{"dialog": "close"}])
    assert _ends(answer) == ["closed"]
    assert (answer["tracks"], answer["timers"], answer["open"], answer["listening"]) == ([1, 1], 0, False, 0)


def test_a_closed_view_holds_no_picture_and_the_next_shows_none():
    """The final review's Minor 3: the stream comes off the video as the opening ends, so no frame of a scan is held
    in the page after its view closes, or shows under the next one's "Starting the camera..." before its own camera
    answers."""
    assert _view()["stream"] is True
    assert _view(steps=[{"press": "close"}])["stream"] is False
    answer = _view(steps=[{"press": "close"}, {"again": True}])
    assert (answer["streamAtShow"], answer["stream"]) == ([False, False], True)


def test_a_code_with_no_page_read_again_says_so_again():
    """The final review's Minor 2 (its probe's frames): a code the site has no page for, read again after "More than
    one barcode in view", puts back the site's line, kept with the code; it is still asked for once an opening, and
    reading goes on."""
    frames = [[CODE], [CODE], [CODE, OTHER]] + [[CODE]] * 5
    answer = _view(builtIn={"frames": frames}, steps=[{"wait": 1200}])
    assert _lookups(answer) == [f"lookup {CODE}"]
    assert answer["said"] == [WORDS["starting"], WORDS["aim"], NO_PAGE, WORDS["many"], NO_PAGE]
    assert (answer["open"], answer["detects"]) == (True, 9)
