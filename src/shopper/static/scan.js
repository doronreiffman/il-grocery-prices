/* scan.js, the barcode scanner's own script (docs/barcode-scanner.md), loaded only when a shopper taps "Scan a
   barcode": search.js adds its script element on the first tap, so nothing of the scanner is asked for before one. It
   opens a camera view over the page, reads a product's barcode from the camera's picture on the device itself, asks
   the site for that product's page through search.js's lookup, as for a typed barcode, and opens the page when the
   site has it.

   The handoff. search.js calls scanBarcode(handoff) (globalThis.scanBarcode, added with the view) to open the view
   once, with handoff = {codeOf, lookup, failed, closed}. codeOf is search.js's barcodeOf: 8 to 14 ASCII digits with
   their leading zeros stripped, else null. lookup(code) resolves, and never rejects, to {page} when the site answers
   200, {none} on any other answer and {unreached} on none, each of the last two with the search's own line.
   failed(reason) and closed() end the scan: exactly one of them once an opening, after the camera and every timer are
   stopped, and closed() before a product's page opens.

   What counts as a read: four guards, in order (the design's "What counts as a read").
   1. The digits pass codeOf and the GS1 check digit (isGs1, the twin of basket.barcode.is_gs1, which a test holds it
      to). A code that fails is dropped without a word.
   2. It is the only valid code in the picture (readOf). Codes are compared as codeOf gives them, so one UPC-A seen as
      both its 12 digits and the 13-digit EAN-13 made of it is one code.
   3. The same code comes from two attempts running (confirmed); anything else between them starts the count again.
   4. The site has its page: the handoff's lookup.
   The detector is asked for EAN-13, EAN-8 and UPC-A, less any it does not list, and never UPC-E (formatsFor). The
   browser's own detector is used when it lists EAN-13, unless the page's address carries ?scan=library, the switch
   for checks (usesBuiltIn).

   Its files: the library's script, its .wasm reader and the view's stylesheet, by plain name, as one JSON object
   between the two FILES marks below. The site's build writes their hashed names in, and each is found beside this
   script's own address.

   It reads no clock: every wait is a timer, which the tests step by hand. It keeps, sends and sounds nothing: no
   picture, frame or code is stored or sent, and the only request a read makes is the handoff's lookup. It is plain
   ASCII: its one character beyond it, the ellipsis, is written as its escape. When `module` exists it exports FILES,
   FORMATS, WORDS and the read rules, for tests/scan_harness.js. */
"use strict";

const FILES = /*FILES*/{"library": "barcode-detector.js", "wasm": "zxing_reader.wasm", "style": "scan.css"}/*FILES*/;
const FORMATS = ["ean_13", "ean_8", "upc_a"];   // not UPC-E (the design's "Reading a barcode")
// The view's words (the design's "What the shopper sees"). The title is the button's words, shopper.words.SCAN_BUTTON;
// "barcode" goes before the digits read.
const WORDS = {
  title: "Scan a barcode",
  starting: "Starting the camera\u2026",
  aim: "Hold the barcode in the frame, about a hand's length away.",
  small: "The picture never leaves your device.",
  close: "Close",
  hint: "Not reading? Move back a little and hold steady.",
  many: "More than one barcode in view. Point at just one.",
  barcode: "Barcode ",
  camera: "No camera found.",
  refused: "The camera was not allowed.",
  start: "The scanner could not start.",
  minute: "Nothing was read in a minute, so the camera was turned off.",
};

// Guard 1. True when `digits` is 8 to 14 ASCII digits and its last is the GS1 check digit: counting left from it, the
// digits weigh 3, 1, 3, 1, ..., and the weighted sum plus the check digit ends in 0. basket.barcode.is_gs1 strips
// leading zeros first; codeOf already has, so over codeOf's answers the two agree.
function isGs1(digits) {
  if (!/^[0-9]{8,14}$/.test(digits)) return false;
  let sum = 0;
  for (let place = 1; place < digits.length; place += 1) {
    sum += Number(digits[digits.length - 1 - place]) * (place % 2 === 1 ? 3 : 1);
  }
  return (sum + Number(digits[digits.length - 1])) % 10 === 0;
}

// Guards 1 and 2 over one attempt's raw values: {code}, as codeOf gives it, when exactly one valid code is in the
// picture, seen once or more and in either of a UPC-A's two forms; {many: true} for more than one; else null.
function readOf(values, codeOf) {
  const valid = values.filter((value) => isGs1(codeOf(value)));
  if (valid.length === 0) return null;
  const code = codeOf(valid[0]);
  return valid.every((value) => codeOf(value) === code) ? { code } : { many: true };
}

// Guard 3: true when `read` is a code and `previous`, the attempt before's readOf, is the same code.
function confirmed(previous, read) {
  return previous !== null && read !== null && read.code !== undefined && previous.code === read.code;
}

// The formats to ask the detector for: FORMATS, in its order, less any `supported` lacks.
function formatsFor(supported) {
  return FORMATS.filter((format) => supported.includes(format));
}

// The browser's own detector when its format list (`supported`, null with none) holds EAN-13: the list is the test,
// not the name's presence. Not when the page's address (`search`, as location.search) carries ?scan=library.
function usesBuiltIn(supported, search) {
  return supported !== null && supported.includes("ean_13") && new URLSearchParams(search).get("scan") !== "library";
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { FILES, FORMATS, WORDS, isGs1, readOf, confirmed, formatsFor, usesBuiltIn };
}
