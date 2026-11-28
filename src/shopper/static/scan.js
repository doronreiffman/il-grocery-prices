/* scan.js, the barcode scanner's own script (docs/barcode-scanner.md), loaded only when a shopper taps "Scan a
   barcode": search.js adds its script element on the first tap, so nothing of the scanner is asked for before one. It
   opens a camera view over the page, reads a product's barcode from the camera's picture on the device itself, asks
   the site for that product's page through search.js's lookup, as for a typed barcode, and opens the page when the
   site has it.

   The handoff. search.js calls scanBarcode(handoff) (globalThis.scanBarcode) to open the view once, with
   handoff = {codeOf, lookup, failed, closed}. codeOf is search.js's barcodeOf: 8 to 14 ASCII digits with
   their leading zeros stripped, else null. lookup(code) resolves, and never rejects, to {page} when the site answers
   200, {none} on any other answer and {unreached} on none, each of the last two with the search's own line.
   failed(reason) and closed() end the scan: exactly one of them once an opening, after every track it holds and every
   timer are stopped (a camera that answers later goes off as it arrives), and closed() before a product's page opens.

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

   The view and the camera's life (the design's "How it loads" and "The camera's life"). A call opens the view unless
   one is open: it asks for the view's stylesheet and the camera at once, shows the view once the stylesheet has
   loaded, says "Starting the camera..." until the picture moves, then the aiming words; the hint comes 5 seconds and
   the camera goes off a minute after the picture moves. A view not shown 10 seconds after the tap (its stylesheet
   stalled) is a failure to start, since it leaves no Close to press. One function stops every track, clears every
   timer, removes the page's listeners and closes the view, and every way out calls it: Close, Esc, the page left or
   hidden, the minute, the 10 seconds and each failure. Each opening keeps its own state, and every answer that comes
   after its own opening has ended, a failure among them, drops itself: a camera that answers late goes off at once,
   and a later opening is never touched.

   Its files: the library's script, its .wasm reader and the view's stylesheet, by plain name, as one JSON object
   between the two FILES marks below. The site's build writes their hashed names in, and each is found beside this
   script's own address (HERE, read as the script runs).

   It reads no clock: every wait is a timer (setTimeout), which the tests step by hand. It keeps, sends and sounds
   nothing: no picture, frame or code is stored or sent, and the only request a read makes is the handoff's lookup. It
   is plain ASCII: its one character beyond it, the ellipsis, is written as its escape. When `module` exists it exports
   FILES, FORMATS, WORDS, the read rules and scanBarcode, for tests/scan_harness.js. */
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
// The view's pace, in milliseconds. EVERY is for the reading loop, the plan's Task 6: at most one attempt every EVERY
// (the design's [D21]). The hint comes HINT_AFTER and the camera goes off GIVE_UP after the picture moves, with nothing
// read; a view not shown SHOW_WITHIN after the tap ends the opening, the camera off.
const EVERY = 150;
const HINT_AFTER = 5000;
const GIVE_UP = 60000;
const SHOW_WITHIN = 10000;
// The camera asked for (the design's [D24]): the back one as a preference, not a demand, so that a laptop's one camera
// still opens; a 1920 by 1080 picture, which keeps a barcode readable from a hand's length; no sound.
const CAMERA = {
  audio: false,
  video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
};
// This script's own address, read as it runs: once it has run, the browser names no current script.
const HERE = typeof document !== "undefined" && document.currentScript ? document.currentScript.src : null;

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

// The view and the camera's life. No top-level name here is one a browser gives its window (stop, close, name and
// the like), and none is one search.js declares: the two scripts share the page's one global scope.
let scanView = null;    // the view's elements, built on the first opening and kept for the page's life
let scanStyle = null;   // the view's stylesheet: a promise settled by its load or its error, asked once a page
let scanning = null;    // the open view's own state; null when no view is open

// A file of FILES by its address beside this script's own.
function addressOf(name) {
  return new URL(name, HERE).href;
}

// An element with its attributes, in their order, and its text, if any.
function makeElement(tag, attributes, text) {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) made.setAttribute(name, value);
  if (text !== undefined) made.textContent = text;
  return made;
}

// The view, once a page, appended to the body: a dialog with its title; the camera's picture in a frame, with the
// aiming outline over it; the state's line and the digits' line, read aloud as they change; the small print; and
// Close. Close and Esc (the dialog's cancel) end the open view.
function buildView() {
  if (scanView !== null) return scanView;
  const dialog = makeElement("dialog", { class: "scan-view", "aria-labelledby": "scan-title" });
  const video = makeElement("video", { playsinline: "", muted: "", autoplay: "" });
  video.muted = true;         // the attribute alone leaves a made element's sound on
  video.playsInline = true;   // an iPhone plays it in the page, not full screen
  const frame = makeElement("div", { class: "frame" });
  frame.append(video, makeElement("div", { class: "aim" }));
  const said = makeElement("p", { class: "said" });
  const digits = makeElement("p", { class: "digits" });
  const lines = makeElement("div", { "aria-live": "polite" });
  lines.append(said, digits);
  const small = makeElement("p", {});
  small.append(makeElement("small", {}, WORDS.small));
  const close = makeElement("button", {}, WORDS.close);
  close.addEventListener("click", () => scanning.end());
  dialog.addEventListener("cancel", () => scanning.end());
  dialog.append(makeElement("h2", { id: "scan-title" }, WORDS.title), frame, lines, small, close);
  document.body.append(dialog);
  scanView = { dialog, video, said, digits };
  return scanView;
}

// The view's stylesheet, beside this script, added to the page's head on the first opening: a promise that settles
// with its load or its error. Later openings take the same one.
function askStylesheet() {
  if (scanStyle === null) {
    const link = makeElement("link", { rel: "stylesheet", href: addressOf(FILES.style) });
    scanStyle = new Promise((resolve, reject) => {
      link.addEventListener("load", resolve);
      link.addEventListener("error", reject);
    });
    document.head.append(link);
  }
  return scanStyle;
}

// The camera's stream, asked as CAMERA. A browser that gives the page no camera API (none at all, or none on a page it
// does not trust) answers as one with no camera found.
function askCamera() {
  const devices = navigator.mediaDevices;
  if (!devices || typeof devices.getUserMedia !== "function") {
    return Promise.reject(new DOMException("No camera API", "NotFoundError"));
  }
  return devices.getUserMedia(CAMERA);
}

// The words for why the camera did not start, from its error's name.
function reasonOf(error) {
  if (error.name === "NotAllowedError") return WORDS.refused;
  if (error.name === "NotFoundError") return WORDS.camera;
  return WORDS.start;
}

// Every track of `stream` stopped: the camera goes off.
function stopTracks(stream) {
  for (const track of stream.getTracks()) track.stop();
}

// Opens the view with search.js's handoff, unless a view is open. Every step that waits checks, when its answer comes,
// that its own opening is still the open one, and drops itself if not.
function scanBarcode(handoff) {
  if (scanning !== null) return;   // a view is open
  const view = buildView();
  const mine = { stream: null, timers: [], end };
  scanning = mine;
  view.said.textContent = WORDS.starting;
  const styled = askStylesheet();
  const camera = askCamera();
  window.addEventListener("pagehide", onPageHide);
  document.addEventListener("visibilitychange", onVisibility);
  const showLimit = setTimeout(() => end(WORDS.start), SHOW_WITHIN);   // a stylesheet that never comes
  mine.timers.push(showLimit);
  styled.then(() => {
    clearTimeout(showLimit);   // the view shows in time
    if (scanning === mine) view.dialog.showModal();
  }, () => end(WORDS.start));
  camera.then((stream) => {
    if (scanning === mine) mine.stream = stream;
    else stopTracks(stream);   // the view ended while the camera was asked: it goes off at once
  }, (error) => end(reasonOf(error)));
  Promise.all([styled, camera]).then(() => {
    if (scanning !== mine) return;
    view.video.srcObject = mine.stream;
    view.video.play().then(() => {
      if (scanning === mine) moving();
    }, () => end(WORDS.start));
  }, () => {});   // each failure is answered above

  // The picture moves: the aiming words, then the hint's timer and the minute's.
  function moving() {
    view.said.textContent = WORDS.aim;
    mine.timers.push(setTimeout(() => { view.said.textContent = WORDS.hint; }, HINT_AFTER));
    mine.timers.push(setTimeout(() => end(WORDS.minute), GIVE_UP));
  }
  function onPageHide() {
    end();
  }
  function onVisibility() {
    if (document.visibilityState === "hidden") end();
  }
  // Every track stopped, every timer cleared, the page's listeners removed, the view closed.
  function stop() {
    if (mine.stream !== null) stopTracks(mine.stream);
    for (const timer of mine.timers) clearTimeout(timer);
    window.removeEventListener("pagehide", onPageHide);
    document.removeEventListener("visibilitychange", onVisibility);
    view.dialog.close();
  }
  // Ends this opening, once: stop(), then failed(reason), or closed() with no reason.
  function end(reason) {
    if (scanning !== mine) return;   // ended already
    scanning = null;
    stop();
    if (reason === undefined) handoff.closed();
    else handoff.failed(reason);
  }
}
globalThis.scanBarcode = scanBarcode;

if (typeof module !== "undefined" && module.exports) {
  module.exports = { FILES, FORMATS, WORDS, isGs1, readOf, confirmed, formatsFor, usesBuiltIn, scanBarcode };
}
