"use strict";
/* The frames tool's checks (the site's motion, q62): pure functions over images as png.js's decode gives them
   ({width, height, rgba}) and over counts, which frames.js calls and tests/test_frames.py tests under Node.

   differing(a, b) -> {count, first}     the pixels whose red, green, blue or alpha differ between two images of one
                                         size: their count, and the first in row order as [x, y] (null for none);
                                         images of two sizes throw
   linePixels(image, rect, colours, tolerance) -> count
                                         the pixels inside rect, [x, y, w, h], within tolerance on each of red, green
                                         and blue of one of colours, [[r, g, b], ...]: a chart's line in a frame. A
                                         pixel the rect covers in part counts as inside; a rect past the image's edge
                                         counts the part inside the image
   falls(counts, allowance, breaks) -> [index, ...]
                                         each frame whose count is below the frame before's by more than allowance,
                                         but a frame in breaks, which is judged against no frame before it: the first
                                         frame after the script's arrangement, and only for a chart whose box changes
                                         size there or that is not wholly on screen on both sides of it
   settled(last, still, share) -> bool   the last frame's count within share of the still page's: |last - still| is
                                         share * still or less */

function differing(a, b) {
  if (a.width !== b.width || a.height !== b.height) {
    throw new Error(`differing: a ${a.width} x ${a.height} image against a ${b.width} x ${b.height} one`);
  }
  let count = 0;
  let first = null;
  for (let i = 0; i < a.rgba.length; i += 4) {
    if (a.rgba[i] !== b.rgba[i] || a.rgba[i + 1] !== b.rgba[i + 1] || a.rgba[i + 2] !== b.rgba[i + 2]
      || a.rgba[i + 3] !== b.rgba[i + 3]) {
      count += 1;
      if (first === null) first = [(i / 4) % a.width, Math.floor(i / 4 / a.width)];
    }
  }
  return { count, first };
}

function linePixels(image, rect, colours, tolerance) {
  const [x, y, w, h] = rect;
  const right = Math.min(image.width, Math.ceil(x + w));
  const bottom = Math.min(image.height, Math.ceil(y + h));
  let count = 0;
  for (let row = Math.max(0, Math.floor(y)); row < bottom; row += 1) {
    for (let column = Math.max(0, Math.floor(x)); column < right; column += 1) {
      const at = (row * image.width + column) * 4;
      const [r, g, b] = [image.rgba[at], image.rgba[at + 1], image.rgba[at + 2]];
      if (colours.some(([cr, cg, cb]) => Math.abs(r - cr) <= tolerance && Math.abs(g - cg) <= tolerance
        && Math.abs(b - cb) <= tolerance)) count += 1;
    }
  }
  return count;
}

function falls(counts, allowance, breaks) {
  const named = [];
  for (let index = 1; index < counts.length; index += 1) {
    if (breaks.includes(index)) continue;
    if (counts[index - 1] - counts[index] > allowance) named.push(index);
  }
  return named;
}

function settled(last, still, share) {
  return Math.abs(last - still) <= share * still;
}

module.exports = { differing, linePixels, falls, settled };
