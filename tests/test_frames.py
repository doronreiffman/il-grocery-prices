"""The frames tool's pure half (`scripts/frames/png.js` and `scripts/frames/checks.js`; the site's motion, q62, Task
0.1) under Node, through `tests/frames_harness.js`. A PNG of colour type 2 or 6 reads back pixel for pixel under each of
the five row filters, and any other kind is refused by name; a difference image is a plain PNG. The checks count the
pixels two images differ in and a chart's line pixels inside its box, name each frame whose line pixels fall by more
than the allowance, but not the first frame after the script's arrangement, and hold the last frame to the still page.
Node as for tests/test_search_js.py (22.11.0 in CI); a machine without it fails these tests, as it should. The tool's
Chrome half is checked by its selfcheck on the Mac, never here."""
import base64
import json
import random
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PAPER = (250, 248, 240, 255)
INK = (20, 20, 20, 255)
GREEN = (30, 120, 60, 255)
COLOURS = [list(INK[:3]), list(GREEN[:3])]


def _run(op, payload):
    done = subprocess.run(["node", "tests/frames_harness.js", op], input=json.dumps(payload), capture_output=True,
                          text=True, cwd=ROOT, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _refused(op, payload):
    """The harness's stderr for an op that must throw: exit 1, nothing answered."""
    done = subprocess.run(["node", "tests/frames_harness.js", op], input=json.dumps(payload), capture_output=True,
                          text=True, cwd=ROOT, timeout=60)
    assert (done.returncode, done.stdout) == (1, ""), done.stderr
    return done.stderr


def _image(width, height, pixel=PAPER):
    return {"width": width, "height": height, "pixels": [list(pixel)] * (width * height)}


def _with(image, *changes):
    """`image` with each (x, y, pixel) of `changes` written over it."""
    pixels = [list(pixel) for pixel in image["pixels"]]
    for x, y, pixel in changes:
        pixels[y * image["width"] + x] = list(pixel)
    return {**image, "pixels": pixels}


# PNG

def _samples(rng, count):
    """`count` sample values, many of them at the edges or repeated, so the filters wrap past 0 and 255 and Paeth meets
    its ties."""
    return [rng.choice((0, 1, 127, 128, 254, 255, rng.randrange(256))) for _ in range(count)]


@pytest.mark.parametrize("filters", [[0], [1], [2], [3], [4], [0, 1, 2, 3, 4]],
                         ids=["none", "sub", "up", "average", "paeth", "all five"])
@pytest.mark.parametrize("kind", [2, 6])
def test_a_png_reads_back_under_each_filter(kind, filters):
    channels = 3 if kind == 2 else 4
    rng = random.Random(62)
    pixels = [_samples(rng, channels) for _ in range(6 * len(filters))]
    read = _run("png", {"width": 6, "height": len(filters), "kind": kind, "depth": 8, "interlace": 0,
                        "filters": filters, "pixels": pixels})
    alpha = [255] if kind == 2 else []
    assert read == {"width": 6, "height": len(filters), "pixels": [pixel + alpha for pixel in pixels]}


@pytest.mark.parametrize(("kind", "depth", "interlace", "named"), [
    (3, 8, 0, "colour type 3"),
    (2, 16, 0, "bit depth 16"),
    (6, 8, 1, "interlace method 1"),
])
def test_another_png_kind_is_refused(kind, depth, interlace, named):
    channels = {2: 3, 3: 1, 6: 4}[kind]
    pixels = [[7 * place % 256] * channels for place in range(4)]
    assert named in _refused("png", {"width": 2, "height": 2, "kind": kind, "depth": depth, "interlace": interlace,
                                     "filters": [0, 1], "pixels": pixels})


def _chunks(data):
    """Each chunk of the PNG `data` as (type, body), its CRC checked by Python's own zlib."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    found, at = [], 8
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        assert struct.unpack(">I", data[at + 8 + length:at + 12 + length])[0] == zlib.crc32(kind + body)
        found.append((kind.decode("ascii"), body))
        at += 12 + length
    return found


def test_a_difference_image_is_a_plain_png():
    rng = random.Random(62)
    pixels = [_samples(rng, 4) for _ in range(5 * 3)]
    written = base64.b64decode(_run("encode", {"width": 5, "height": 3, "pixels": pixels}))
    chunks = _chunks(written)
    assert [kind for kind, _ in chunks] == ["IHDR", "IDAT", "IEND"]
    assert struct.unpack(">IIBBBBB", chunks[0][1]) == (5, 3, 8, 6, 0, 0, 0)
    rows = zlib.decompress(chunks[1][1])
    assert rows == b"".join(bytes([0] + [sample for pixel in pixels[y * 5:(y + 1) * 5] for sample in pixel])
                            for y in range(3))
    assert chunks[2][1] == b""


# The checks

def test_one_differing_pixel_is_counted_wherever_it_is():
    plain = _image(4, 3, (200, 150, 100, 255))
    others = [
        _with(plain, (0, 0, (201, 150, 100, 255))),   # red alone
        _with(plain, (3, 2, (200, 149, 100, 255))),   # green alone, the last pixel
        _with(plain, (1, 1, (200, 150, 90, 255))),    # blue alone
        _with(plain, (2, 1, (200, 150, 100, 254))),   # alpha alone
        plain,
        _with(plain, (0, 2, (0, 0, 0, 255)), (3, 0, (0, 0, 0, 255))),   # two, the first in row order (3, 0)
    ]
    assert _run("differing", [[plain, other] for other in others]) == [
        {"count": 1, "first": [0, 0]},
        {"count": 1, "first": [3, 2]},
        {"count": 1, "first": [1, 1]},
        {"count": 1, "first": [2, 1]},
        {"count": 0, "first": None},
        {"count": 2, "first": [3, 0]},
    ]
    refused = _refused("differing", [[plain, _image(3, 4, (200, 150, 100, 255))]])
    assert "4 x 3" in refused and "3 x 4" in refused


def test_line_pixels_are_counted_inside_the_rect_alone():
    """An 8 x 6 page, the rect [2, 1, 4, 3] its columns 2 to 5 and rows 1 to 3. Inside: ink, green, ink 8 off on red and
    8 off on blue (counted), ink 9 off on green (not); outside, each next to an edge: ink and green (not counted)."""
    image = _with(
        _image(8, 6),
        (2, 1, INK), (5, 3, GREEN), (3, 2, (28, 20, 20, 255)), (4, 1, (20, 20, 12, 255)),   # inside, counted
        (4, 2, (20, 29, 20, 255)),                                                         # inside, 9 off
        (6, 1, INK), (2, 4, INK), (1, 2, GREEN), (3, 0, INK),                              # outside, next to an edge
        (1, 3, INK), (7, 2, INK),                                                          # outside, for clipped rects
    )
    calls = [
        [image, [2, 1, 4, 3], COLOURS, 8],
        [image, [2, 1, 4, 3], COLOURS[:1], 8],      # ink alone: the green pixel not counted
        [image, [2, 1, 4, 3], COLOURS, 7],          # the pixels 8 off not counted
        [image, [0, 0, 8, 6], COLOURS, 8],          # the whole page: every ink pixel but the one 9 off
        [image, [5, 1, 10, 1], COLOURS, 8],         # past the right edge: row 1's columns 5 to 7, never row 2's
        [image, [-2, 3, 5, 1], COLOURS, 8],         # past the left edge: row 3's columns 0 to 2, never row 2's
        # a box in part pixels: every pixel it covers in part or whole, columns 1 to 5 and rows 1 to 3, ink in each
        # edge's part pixels
        [image, [1.5, 1.5, 4, 2], COLOURS, 8],
    ]
    assert _run("linePixels", calls) == [4, 3, 2, 10, 1, 1, 6]


def test_a_fall_beyond_the_allowance_is_named():
    calls = [[[10, 12, 11, 2, 2], 3, []], [[10, 8, 7], 3, []], [[], 3, []], [[10, 7], 3, []], [[10, 6], 3, []]]
    assert _run("falls", calls) == [[3], [], [], [], [1]]


def test_a_fall_at_the_scripts_arrangement_is_not_counted():
    assert _run("falls", [[[10, 2, 2], 3, [1]], [[10, 2, 1, 0], 0, [1]]]) == [[], [2, 3]]


def test_the_last_frame_must_match_the_still_page():
    calls = [[100, 100, 0.01], [99, 100, 0.01], [98, 100, 0.01], [101, 100, 0.01], [102, 100, 0.01]]
    assert _run("settled", calls) == [True, True, False, True, False]
