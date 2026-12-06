"use strict";
/* Loads the frames tool's pure half (scripts/frames/png.js and checks.js; the site's motion, q62) under Node and prints
   its answers as JSON, for tests/test_frames.py, as tests/search_harness.js does for search.js.

   node tests/frames_harness.js <op>     the op's JSON on stdin, its answer as JSON on stdout; a throw fails with exit 1

   An image is {width, height, pixels}: pixels the image's pixels row by row, each [r, g, b, a].

   png         {width, height, kind, depth, interlace, filters, pixels}
                                                     -> {width, height, pixels}: the harness writes a PNG with its own
               small encoder (below, not png.js's), its header holding the colour type (kind), bit depth and interlace
               method given, each row filtered by its entry in filters (0 to 4: none, Sub, Up, Average, Paeth), then
               png.js's decode reads it back. pixels are given row by row, each with the kind's samples (3 for kind 2,
               4 for kind 6, 1 for kind 3), each sample written in depth / 8 bytes; the data are never interlaced, so a
               header that says they are is refused at the header or not at all
   encode      {width, height, pixels}               -> the PNG png.js's encode writes, in base64
   differing   [[image, image], ...]                 -> [{count, first}, ...]
   linePixels  [[image, rect, colours, tolerance], ...]
                                                     -> [count, ...]
   falls       [[counts, allowance, breaks], ...]    -> [[index, ...], ...]
   settled     [[last, still, share], ...]           -> [true or false, ...] */
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const png = require(path.join(__dirname, "..", "scripts", "frames", "png.js"));
const checks = require(path.join(__dirname, "..", "scripts", "frames", "checks.js"));

const SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const SAMPLES = { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 };   // samples a pixel, by colour type

function rgbaOf({ width, height, pixels }) {
  if (pixels.length !== width * height) throw new Error(`${pixels.length} pixels for a ${width} x ${height} image`);
  return { width, height, rgba: Uint8Array.from(pixels.flat()) };
}

function pixelsOf({ width, height, rgba }) {
  const pixels = Array.from({ length: width * height }, (_, i) => Array.from(rgba.subarray(4 * i, 4 * i + 4)));
  return { width, height, pixels };
}

// The PNG predictor (the PNG specification, 9.4), written here apart from png.js's, so a round trip tests one against
// the other: a the byte to the left, b the one above, c the one above and to the left.
function predictor(a, b, c) {
  const p = a + b - c;
  const [pa, pb, pc] = [Math.abs(p - a), Math.abs(p - b), Math.abs(p - c)];
  if (pa <= pb && pa <= pc) return a;
  return pb <= pc ? b : c;
}

function chunk(type, body) {
  const length = Buffer.alloc(4);
  length.writeUInt32BE(body.length);
  const typed = Buffer.concat([Buffer.from(type, "latin1"), body]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(zlib.crc32(typed));
  return Buffer.concat([length, typed, crc]);
}

function written({ width, height, kind, depth, interlace, filters, pixels }) {
  const samples = SAMPLES[kind];
  const size = depth / 8;
  if (pixels.length !== width * height || pixels.some((pixel) => pixel.length !== samples)) {
    throw new Error(`the pixels are not ${width} x ${height} of ${samples} samples`);
  }
  if (filters.length !== height || filters.some((filter) => ![0, 1, 2, 3, 4].includes(filter))) {
    throw new Error(`filters must be one of 0 to 4 for each of the ${height} rows`);
  }
  const step = Math.max(1, samples * size);   // bytes a pixel: the filters' "left"
  const rows = [];
  let above = new Uint8Array(width * samples * size);
  for (let y = 0; y < height; y += 1) {
    const raw = new Uint8Array(width * samples * size);
    pixels.slice(y * width, (y + 1) * width).flat().forEach((sample, i) => {
      for (let byte = 0; byte < size; byte += 1) raw[i * size + byte] = (sample >> (8 * (size - 1 - byte))) & 0xff;
    });
    const out = Array.from(raw, (byte, i) => {
      const a = i >= step ? raw[i - step] : 0;
      const b = above[i];
      const c = i >= step ? above[i - step] : 0;
      const guess = [0, a, b, Math.floor((a + b) / 2), predictor(a, b, c)][filters[y]];
      return (byte - guess + 256) % 256;
    });
    rows.push(filters[y], ...out);
    above = raw;
  }
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header.set([depth, kind, 0, 0, interlace], 8);
  return Buffer.concat([SIGNATURE, chunk("IHDR", header), chunk("IDAT", zlib.deflateSync(Buffer.from(rows))),
    chunk("IEND", Buffer.alloc(0))]);
}

const OPS = {
  png: (payload) => pixelsOf(png.decode(written(payload))),
  encode: (payload) => png.encode(rgbaOf(payload)).toString("base64"),
  differing: (payload) => payload.map(([a, b]) => checks.differing(rgbaOf(a), rgbaOf(b))),
  linePixels: (payload) => payload.map(([image, rect, colours, tolerance]) =>
    checks.linePixels(rgbaOf(image), rect, colours, tolerance)),
  falls: (payload) => payload.map(([counts, allowance, breaks]) => checks.falls(counts, allowance, breaks)),
  settled: (payload) => payload.map(([last, still, share]) => checks.settled(last, still, share)),
};

function main() {
  const op = process.argv[2];
  if (!Object.hasOwn(OPS, op)) throw new Error("unknown op " + op);
  const payload = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify(OPS[op](payload)));
}

try {
  main();
} catch (error) {
  process.stderr.write(String(error && error.stack ? error.stack : error) + "\n");
  process.exit(1);
}
