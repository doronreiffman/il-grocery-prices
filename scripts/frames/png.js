"use strict";
/* PNG reading and writing for the frames tool (the site's motion, q62), with Node's own zlib alone: enough for Chrome's
   screenshots and screencast frames, and for the tool's own difference images. Tested by tests/test_frames.py.

   decode(buffer) -> {width, height, rgba}   buffer a whole PNG file; rgba a Buffer of width * height * 4 bytes, row by
                                             row, each pixel's red, green, blue and alpha (255 for an RGB image). Reads
                                             8-bit PNGs without interlacing, of colour type 2 (RGB) or 6 (RGBA), under
                                             all five row filters; any other kind throws an error naming it
   encode({width, height, rgba}) -> Buffer   a PNG of colour type 6 with filter 0 (none) on every row; rgba a Buffer or
                                             Uint8Array as decode gives it */
const zlib = require("zlib");

const SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const SAMPLES = { 2: 3, 6: 4 };   // the colour types read, and the samples (bytes, at 8 bits) of a pixel of each
const READS = "png.js reads 8-bit PNGs of colour type 2 or 6 without interlacing";

// The IHDR chunk's fields, or an error naming the first one png.js does not read.
function header(body) {
  const [depth, kind, compression, filtering, interlace] = body.subarray(8, 13);
  const refused = SAMPLES[kind] === undefined ? `colour type ${kind}`
    : depth !== 8 ? `bit depth ${depth}`
      : interlace !== 0 ? `interlace method ${interlace}`
        : compression !== 0 ? `compression method ${compression}`
          : filtering !== 0 ? `filter method ${filtering}` : null;
  if (refused) throw new Error(`${READS}; this one has ${refused}`);
  return { width: body.readUInt32BE(0), height: body.readUInt32BE(4), samples: SAMPLES[kind] };
}

// Paeth's predictor (the PNG specification, 9.4): of the bytes to the left, above and above-left, the one nearest
// left + above - above-left, ties going to the left, then to the one above.
function paeth(left, up, upLeft) {
  const estimate = left + up - upLeft;
  const toLeft = Math.abs(estimate - left);
  const toUp = Math.abs(estimate - up);
  const toUpLeft = Math.abs(estimate - upLeft);
  if (toLeft <= toUp && toLeft <= toUpLeft) return left;
  return toUp <= toUpLeft ? up : upLeft;
}

// The rows' bytes with each row's filter undone: each row is its filter's byte, then its bytes as filtered.
function unfilter(rows, height, stride, step) {
  const out = Buffer.alloc(height * stride);
  for (let y = 0; y < height; y += 1) {
    const filter = rows[y * (stride + 1)];
    if (filter > 4) throw new Error(`png.js: row ${y} has filter ${filter}, not one of 0 to 4`);
    const from = y * (stride + 1) + 1;
    const at = y * stride;
    for (let i = 0; i < stride; i += 1) {
      const left = i >= step ? out[at + i - step] : 0;
      const up = y > 0 ? out[at - stride + i] : 0;
      const upLeft = y > 0 && i >= step ? out[at - stride + i - step] : 0;
      let value = 0;
      switch (filter) {
        case 1: value = left; break;                         // Sub
        case 2: value = up; break;                           // Up
        case 3: value = Math.floor((left + up) / 2); break;  // Average
        case 4: value = paeth(left, up, upLeft); break;      // Paeth
      }
      out[at + i] = (rows[from + i] + value) & 0xff;
    }
  }
  return out;
}

function decode(buffer) {
  if (!buffer.subarray(0, 8).equals(SIGNATURE)) throw new Error("png.js: not a PNG file (no PNG signature)");
  let head = null;
  const data = [];
  for (let at = 8; at < buffer.length;) {
    const length = buffer.readUInt32BE(at);
    const type = buffer.toString("latin1", at + 4, at + 8);
    const body = buffer.subarray(at + 8, at + 8 + length);
    at += 12 + length;   // the length, the type, the body and its CRC
    if (type === "IHDR") head = header(body);
    else if (type === "IDAT") data.push(body);
    else if (type === "IEND") break;
  }
  if (head === null) throw new Error("png.js: no IHDR chunk");
  const { width, height, samples } = head;
  const stride = width * samples;
  const rows = zlib.inflateSync(Buffer.concat(data));
  if (rows.length !== height * (stride + 1)) {
    throw new Error(`png.js: ${rows.length} bytes of rows, not the ${height * (stride + 1)} of a ${width} x ${height} `
      + "image");
  }
  const pixels = unfilter(rows, height, stride, samples);
  if (samples === 4) return { width, height, rgba: pixels };
  const rgba = Buffer.alloc(width * height * 4, 255);
  for (let i = 0; i < width * height; i += 1) pixels.copy(rgba, 4 * i, 3 * i, 3 * i + 3);
  return { width, height, rgba };
}

function chunk(type, body) {
  const out = Buffer.alloc(12 + body.length);
  out.writeUInt32BE(body.length, 0);
  out.write(type, 4, "latin1");
  body.copy(out, 8);
  out.writeUInt32BE(zlib.crc32(out.subarray(4, 8 + body.length)), 8 + body.length);   // over the type and the body
  return out;
}

function encode({ width, height, rgba }) {
  const stride = width * 4;
  if (rgba.length !== height * stride) {
    throw new Error(`png.js: ${rgba.length} bytes of pixels, not the ${height * stride} of a ${width} x ${height} `
      + "image");
  }
  const rows = Buffer.alloc(height * (stride + 1));   // each row's first byte its filter, 0: none
  for (let y = 0; y < height; y += 1) rows.set(rgba.subarray(y * stride, (y + 1) * stride), y * (stride + 1) + 1);
  const head = Buffer.alloc(13);
  head.writeUInt32BE(width, 0);
  head.writeUInt32BE(height, 4);
  head.set([8, 6, 0, 0, 0], 8);   // bit depth 8, colour type 6 (RGBA), deflate, the one filter method, no interlacing
  return Buffer.concat([SIGNATURE, chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(rows)),
    chunk("IEND", Buffer.alloc(0))]);
}

module.exports = { decode, encode };
