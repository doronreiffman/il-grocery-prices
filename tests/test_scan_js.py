"""scan.js (`src/shopper/static/scan.js`; docs/barcode-scanner.md, "What the shopper sees" and "Reading a barcode";
the barcode scanner plan's Task 3, q35) under Node, through `tests/scan_harness.js`: the rules that make a detector's
answer a read, and every word the view shows. The check digit is basket.barcode's twin; a read is the one valid code in
the picture, codes compared as search.js's barcodeOf gives them, so one UPC-A seen as its 12 digits and as its EAN-13
is one code; a code counts when two attempts running give it; the detector is asked for EAN-13, EAN-8 and UPC-A less
any it lacks; the browser's own reader is used when it lists EAN-13, unless the address asks for the library. The
script is also read as text: plain ASCII, no outside address, no clock, nothing kept, sent or sounded, and its three
files named between two marks.

The view and the camera's life (the plan's Task 4; the design's "How it loads" and "The camera's life"), in the
harness's fake page with its clock stepped by hand: the stylesheet and the camera asked at once and the view shown on
the stylesheet; the back camera by preference at 1920 by 1080 without sound, played in the page without sound; each
failure's words; every way out stopping every track and timer; the hint and the minute counted from the picture
moving; a view whose stylesheet has not come ten seconds after the tap ending with the camera off; and every answer,
a failure among them, that comes after its own opening ended dropped. Node is a CI tool for these tests, as for
search.js's (22.11.0 there); a machine without it fails them, as it should."""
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


def test_the_stylesheet_and_the_camera_are_asked_at_once_and_the_view_opens_on_the_stylesheet():
    answer = _view()
    assert sorted(answer["log"][:2]) == sorted([STYLE, "camera"])
    assert answer["log"].index("shown") > 1
    assert answer["said"][0] == WORDS["starting"]
    # the view waits for its stylesheet, and only for it: not for the camera's answer
    assert "shown" not in _view(styleAfter=1000, steps=[{"wait": 999}])["log"]
    assert _view(styleAfter=1000, steps=[{"wait": 1000}])["open"]
    asking = _view(cameraAfter=3000, steps=[{"wait": 1}])
    assert (asking["log"], asking["said"], asking["open"]) == ([STYLE, "camera", "shown"], [WORDS["starting"]], True)


def test_a_stylesheet_that_fails_cannot_start():
    """Review Focus 5: a view without its rules is no view; the camera, already asked, goes off."""
    answer = _view(style="fails")
    assert "shown" not in answer["log"]
    assert answer["log"][-1] == "failed The scanner could not start."
    assert _ends(answer) == [answer["log"][-1]]
    assert (answer["tracks"], answer["timers"], answer["open"]) == ([1, 1], 0, False)


def test_the_camera_asked_is_the_back_one_by_preference_at_1920_by_1080_without_sound():
    assert _view()["constraints"] == CAMERA


def test_the_video_plays_in_the_page_without_sound():
    assert _view()["video"] == {"playsinline": True, "muted": True}


def test_the_view_from_the_tap_to_a_moving_picture():
    answer = _view()
    assert answer["said"] == [WORDS["starting"], WORDS["aim"]]
    assert answer["view"] == VIEW.format(said=WORDS["aim"], digits="")
    assert (answer["open"], answer["views"], answer["timers"]) == (True, 1, 2)   # the hint's and the minute's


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


def test_a_stylesheet_that_never_answers_turns_the_camera_off_ten_seconds_after_the_tap():
    """The anti-goal "the camera on with no camera view open and in front": a stylesheet stalled on a shop's weak
    signal leaves no view to close, so the opening ends by itself. A view shown in time waits for the camera as long as
    it takes, since Close is there."""
    waiting = _view(styleAfter=600000, steps=[{"wait": 9999}])
    assert (waiting["log"], waiting["tracks"], waiting["open"]) == ([STYLE, "camera"], [0, 0], False)
    ended = _view(styleAfter=600000, steps=[{"wait": 10000}])
    assert ended["log"] == [STYLE, "camera", "stopped", "failed The scanner could not start."]
    assert (ended["tracks"], ended["timers"], ended["open"], ended["listening"]) == ([1, 1], 0, False, 0)
    shown = _view(styleAfter=5000, cameraAfter=20000, steps=[{"wait": 15000}])
    assert (shown["log"], shown["open"], shown["timers"]) == ([STYLE, "camera", "shown"], True, 0)


def test_a_camera_that_answers_after_the_view_closed_is_stopped_at_once():
    """Review Focus 1: the anti-goal "the camera on with no camera view open and in front"."""
    answer = _view(cameraAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"wait": 5000}])
    assert answer["log"] == [STYLE, "camera", "shown", "closed", "stopped"]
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
    assert answer["log"] == [STYLE, "camera", "shown", "playing", "stopped", "closed"]


# every answer that comes after its own opening ended drops itself

def test_a_stylesheet_that_loads_after_the_view_ended_never_shows_it():
    answer = _view(styleAfter=3000, steps=[{"wait": 1000}, {"page": "hidden"}, {"wait": 5000}])
    assert answer["log"] == [STYLE, "camera", "stopped", "closed"]
    assert (answer["open"], answer["said"], answer["tracks"], answer["timers"]) == (False, [WORDS["starting"]],
                                                                                    [1, 1], 0)


def test_a_picture_that_moves_after_the_view_closed_sets_no_line_and_no_timer():
    answer = _view(playAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"wait": 5000}])
    assert answer["said"] == [WORDS["starting"]]
    assert (answer["timers"], answer["open"], answer["tracks"]) == (0, False, [1, 1])
    assert _ends(answer) == ["closed"]


def test_a_first_openings_late_camera_does_not_touch_the_second():
    """The first opening's camera answers during the second: it goes off at once, and the second's own picture is the
    one that plays, with its own timers."""
    answer = _view(cameraAfter=3000, steps=[{"wait": 1000}, {"press": "close"}, {"again": True}, {"wait": 5000}])
    assert answer["log"] == [STYLE, "camera", "shown", "closed", "camera", "shown", "stopped", "playing"]
    assert answer["tracks"] == [1, 1, 0, 0]
    assert (answer["open"], answer["timers"], answer["said"]) == (True, 2, [WORDS["starting"], WORDS["aim"]])


@pytest.mark.parametrize("payload, log, still_open", [
    # Close while the browser's prompt is up, then the prompt turned down
    ({"camera": "NotAllowedError", "cameraAfter": 3000, "steps": [{"wait": 1000}, {"press": "close"}, {"wait": 5000}]},
     [STYLE, "camera", "shown", "closed"], False),
    # a picture that fails to play after Close
    ({"play": "AbortError", "playAfter": 3000, "steps": [{"wait": 1000}, {"press": "close"}, {"wait": 5000}]},
     [STYLE, "camera", "shown", "playing", "stopped", "closed"], False),
    # a first opening's late refusal during a second opening: the second's view stays open
    ({"camera": "NotAllowedError", "cameraAfter": 3000,
      "steps": [{"wait": 1000}, {"press": "close"}, {"again": True}, {"wait": 2500}]},
     [STYLE, "camera", "shown", "closed", "camera", "shown"], True),
])
def test_a_failure_that_comes_after_its_opening_ended_ends_nothing(payload, log, still_open):
    """Exactly one of failed or closed once an opening (the review of the plan's Task 4, Important 1)."""
    answer = _view(**payload)
    assert (answer["log"], answer["open"]) == (log, still_open)
    assert len(_ends(answer)) == 1


def test_a_stylesheet_that_fails_before_the_camera_answers_turns_the_late_camera_off():
    answer = _view(style="fails", cameraAfter=3000, steps=[{"wait": 5000}])
    assert answer["log"] == [STYLE, "camera", "failed The scanner could not start.", "stopped"]
    assert (answer["tracks"], answer["timers"], answer["open"], answer["listening"]) == ([1, 1], 0, False, 0)
