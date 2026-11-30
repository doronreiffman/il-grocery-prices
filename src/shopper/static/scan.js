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
   for checks (usesBuiltIn). Otherwise the library's: its script, asked for at the tap, and its reader, each
   kept for the page, the reader told first to take its .wasm from beside this script (libraryDetector): made first, it
   fetches the .wasm from the library's own outside address at once. A browser's reader that throws on a read gives way
   to the library's, once; the library's throwing, or its script not loading, is a failure to start, and drops it (the
   reader by its own open opening only), so that the next tap asks again: a new reader loads the .wasm afresh.

   Reading (the design's "Reading a barcode"). One attempt at a time: the first once the picture moves and the reader is
   made, each next EVERY after the last one ended, none while the site is asked. A read shows its digits, starts the
   minute again and ends the hint for the opening, then asks the site through the handoff's lookup: a page opens after
   the camera is off and the button given back (closed()); otherwise the search's own line shows, the count starts
   again and reading goes on. A code the site has no page for is asked once an opening.

   The view and the camera's life (the design's "How it loads" and "The camera's life"). A call opens the view unless
   one is open; where the browser's <dialog> cannot open, it fails at once, asking for nothing. It asks for the view's
   stylesheet at the tap, shows the view once the stylesheet has loaded and only then asks for the camera, so that a
   view never shown asks for none; says "Starting the camera..." until the picture moves, then the aiming words; the
   hint comes 5 seconds after the picture moves, and the camera goes off a minute after its stream arrives, the picture
   moves or the last read. A view not shown 10 seconds after the tap (its stylesheet stalled) is a failure to start,
   since it leaves no Close to press. A stylesheet that fails or stalls so is dropped, and the next tap asks again; one
   still loading when its opening ends another way is kept. One function stops every track, takes the stream off the
   video, clears every timer, removes the page's listeners and closes the view, and every way out calls it: Close, Esc,
   the view closed any other way, the page left or hidden, the minute, the 10 seconds, a page opening and each
   failure. Each opening keeps its own state, and every answer that comes after its own opening has ended, a failure
   among them, drops itself (the stylesheet, the camera, the picture playing, a reader's format list, the library's
   script, an attempt and the site's answer): a camera that answers late goes off at once, and a later opening is never
   touched.

   Its files: the library's script, its .wasm reader and the view's stylesheet, by plain name, as one JSON object
   between the two FILES marks below. The site's build writes their hashed names in, and each is found beside this
   script's own address (HERE, read as the script runs).

   It reads no clock: every wait is a timer (setTimeout), which the tests step by hand. It keeps, sends and sounds
   nothing: no picture, frame or code is stored or sent, and the only request a read makes is the handoff's lookup. It
   is plain ASCII: its one character beyond it, the ellipsis, is written as its escape. When `module` exists it exports
   FILES, FORMATS, WORDS, the read rules, libraryDetector and scanBarcode, for tests/scan_harness.js. */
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
// The view's pace, in milliseconds. One attempt at a time, each next one EVERY after the last one ended (the design's
// [D21]). The hint comes HINT_AFTER after the picture moves, unless a code is read first; the camera goes off GIVE_UP
// after its stream arrives, the picture moves or the last read; a view not shown SHOW_WITHIN after the tap ends the
// opening.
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
let scanStyle = null;   // the view's stylesheet, {link, loaded}: kept for later openings until it fails or stalls
let scanning = null;    // the open view's own state; null when no view is open
let scanLibrary = null;         // the library's script: a promise settled by its load or its error, until it fails
let scanLibraryReader = null;   // the library's reader, made by the first opening still open to take it, until it fails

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
// Close. Close, Esc (the dialog's cancel) and the dialog closed any other way end the open view. Null, with nothing
// appended, where the browser has no <dialog>: an unknown element would show at the page's end.
function buildView() {
  if (scanView !== null) return scanView;
  const dialog = makeElement("dialog", { class: "scan-view", "aria-labelledby": "scan-title" });
  if (typeof dialog.showModal !== "function") return null;   // a dialog that cannot open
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
  dialog.addEventListener("close", () => {   // also after stop() closes it, the opening ended already
    if (scanning !== null) scanning.end();
  });
  dialog.append(makeElement("h2", { id: "scan-title" }, WORDS.title), frame, lines, small, close);
  document.body.append(dialog);
  scanView = { dialog, video, said, digits };
  return scanView;
}

// The view's stylesheet, beside this script, added to the page's head on the first opening: {link, loaded}, loaded a
// promise that settles with its load or its error. Later openings take the same one until it is dropped.
function askStylesheet() {
  if (scanStyle === null) {
    const link = makeElement("link", { rel: "stylesheet", href: addressOf(FILES.style) });
    const loaded = new Promise((resolve, reject) => {
      link.addEventListener("load", resolve);
      link.addEventListener("error", reject);
    });
    const asked = { link, loaded };
    link.addEventListener("error", () => dropStylesheet(asked));   // one that fails: the next opening asks again
    scanStyle = asked;
    document.head.append(link);
  }
  return scanStyle;
}

// The stylesheet `asked` dropped, its link out of the head, so that the next opening asks again; a newer one is left
// alone (a dropped link's error can come late).
function dropStylesheet(asked) {
  if (scanStyle !== asked) return;
  asked.link.remove();
  scanStyle = null;
}

// The library's script, beside this script, added to the page's head the first time an opening needs it: a promise
// that settles with its load or its error. Later openings take the same one, unless it failed.
function askLibrary() {
  if (scanLibrary === null) {
    const script = makeElement("script", { src: addressOf(FILES.library) });
    scanLibrary = new Promise((resolve, reject) => {
      script.addEventListener("load", resolve);
      script.addEventListener("error", reject);
    });
    script.addEventListener("error", () => {   // one that fails: out of the head, and the next opening asks again
      script.remove();
      scanLibrary = null;
    });
    document.head.append(script);
  }
  return scanLibrary;
}

// The library's reader for `formats`, from its API (`api`, the script's BarcodeDetectionAPI), told first to take its
// .wasm from beside `here`. The order matters and fails silently: a reader made first fetches the .wasm from the
// library's own outside address at once. Told again with a new function, the library drops the module it has and
// loads the .wasm afresh from the site (its prepareZXingModule compares the old and new settings value by value), so
// it is told with each reader made: the page's first, and the one after any read that failed in its open opening,
// which forgets the reader (a module whose .wasm did not load would otherwise keep failing).
function libraryDetector(api, here, formats) {
  api.prepareZXingModule({ overrides: { locateFile: () => new URL(FILES.wasm, here).href } });
  return new api.BarcodeDetector({ formats });
}

// The browser's own reader's format list, or null with none: no BarcodeDetector, or a list that throws.
function builtInList() {
  if (typeof BarcodeDetector !== "function") return Promise.resolve(null);
  return Promise.resolve().then(() => BarcodeDetector.getSupportedFormats()).catch(() => null);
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
  if (view === null) {   // nothing asked, nothing left in the page
    handoff.failed(WORDS.start);
    return;
  }
  const mine = { stream: null, timers: [], end };
  scanning = mine;
  // This opening's reading: its reader; whether that is the browser's own, which gives way to the library's once;
  // whether the picture moves; the attempt before's readOf; the hint's and the minute's timers; the codes the site has
  // no page for, each with the site's line.
  let reader = null;
  let fromBrowser = false;
  let moves = false;
  let previous = null;
  let hint = null;
  let minute = null;
  const unpaged = new Map();
  view.said.textContent = WORDS.starting;
  // A line already empty is left alone, so that the tests' record of every text the line takes holds no empty ones.
  if (view.digits.textContent !== "") view.digits.textContent = "";   // an earlier opening's read
  const sheet = askStylesheet();
  const styled = sheet.loaded;
  window.addEventListener("pagehide", onPageHide);
  document.addEventListener("visibilitychange", onVisibility);
  const showLimit = setTimeout(() => {   // a stylesheet that never comes, dropped so that the next opening asks again
    dropStylesheet(sheet);
    end(WORDS.start);
  }, SHOW_WITHIN);
  mine.timers.push(showLimit);
  // The view shown once its stylesheet has loaded, and only then the camera asked for: never on with no view in front.
  styled.then(() => {
    clearTimeout(showLimit);   // the view shows in time
    if (scanning !== mine) return;   // the stylesheet came after this opening ended: no view and no camera
    view.dialog.showModal();
    askCamera().then(watch, (error) => end(reasonOf(error)));
  }, () => end(WORDS.start));
  // The reader, asked for at the tap: the browser's own when it lists EAN-13, else the library's.
  builtInList().then((supported) => {
    if (scanning !== mine) return;   // the browser's list came after this opening ended
    if (!usesBuiltIn(supported, location.search)) {
      fromLibrary();
      return;
    }
    fromBrowser = true;
    ready(new BarcodeDetector({ formats: formatsFor(supported) }));
  }).catch(() => end(WORDS.start));   // the browser's reader would not start

  // The camera's stream: on the video, the minute started, then played.
  function watch(stream) {
    if (scanning !== mine) {
      stopTracks(stream);   // the view ended while the camera was asked: it goes off at once
      return;
    }
    mine.stream = stream;
    view.video.srcObject = stream;
    startMinute();   // from the stream's arrival, so that a picture that never plays ends too
    view.video.play().then(() => {
      if (scanning === mine) moving();
    }, () => end(WORDS.start));
  }
  // The library's reader: its script; then the formats it lists; then the reader, kept for later openings until a
  // read fails in its open opening. A script that does not load, or a reader that will not start, fails to start.
  function fromLibrary() {
    askLibrary().then(() => {
      if (scanning !== mine) return undefined;   // the library came after this opening ended
      const api = globalThis.BarcodeDetectionAPI;
      return api.BarcodeDetector.getSupportedFormats().then((supported) => {
        if (scanning !== mine) return;   // the library's list came after this opening ended
        if (scanLibraryReader === null) scanLibraryReader = libraryDetector(api, HERE, formatsFor(supported));
        ready(scanLibraryReader);
      });
    }).catch(() => end(WORDS.start));   // the library did not load or start
  }
  // The reader is made: the first attempt, once the picture moves too.
  function ready(made) {
    reader = made;
    if (moves) attempt();
  }
  // The picture moves: the aiming words, the hint's timer and the minute's, then the first attempt once the reader is
  // made too.
  function moving() {
    view.said.textContent = WORDS.aim;
    hint = setTimeout(() => { view.said.textContent = WORDS.hint; }, HINT_AFTER);
    mine.timers.push(hint);
    startMinute();
    moves = true;
    if (reader !== null) attempt();
  }
  // The minute's timer, from the picture moving or from the last read.
  function startMinute() {
    clearTimeout(minute);
    minute = setTimeout(() => end(WORDS.minute), GIVE_UP);
    mine.timers.push(minute);
  }
  // One attempt: the picture read, its codes through the guards. The next comes EVERY after this one ends, or, after a
  // read that asks the site, EVERY after the site's answer.
  function attempt() {
    reader.detect(view.video).then((found) => {
      if (scanning !== mine) return;   // the picture was read after this opening ended
      const read = readOf(found.map((one) => one.rawValue), handoff.codeOf);
      if (read !== null && read.many === true) view.said.textContent = WORDS.many;
      if (confirmed(previous, read)) {
        previous = null;   // the count starts again after a read
        readCode(read.code);
      } else {
        previous = read;
        next();
      }
    }, () => {
      if (scanning !== mine) return;   // the reader threw after this opening ended
      previous = null;   // a fault between two reads starts the count again
      if (!fromBrowser) {
        scanLibraryReader = null;   // enough: the next one, by libraryDetector, has the library load its .wasm afresh
        end(WORDS.start);   // the library's reader threw: the browser's own gave way already, or there is none
        return;
      }
      fromBrowser = false;   // the browser's own reader gives way to the library's, once
      fromLibrary();
    });
  }
  function next() {
    mine.timers.push(setTimeout(attempt, EVERY));
  }
  // A read: its digits shown, the hint gone for this opening and the minute started again; then the site asked for the
  // code's page, unless it said in this opening that it has none.
  function readCode(code) {
    view.digits.textContent = WORDS.barcode + code;
    clearTimeout(hint);   // the hint never again this opening
    startMinute();        // a minute from this read
    if (unpaged.has(code)) {
      view.said.textContent = unpaged.get(code);   // the site's line again, over any since
      next();
      return;
    }
    handoff.lookup(code).then((answer) => {
      if (scanning !== mine) return;   // the site answered after this opening ended
      if (answer.page !== undefined) {
        end();   // the camera off and the button given back, then the page
        location.assign(answer.page);
        return;
      }
      if (answer.none !== undefined) unpaged.set(code, answer.none);   // asked once an opening
      view.said.textContent = answer.none !== undefined ? answer.none : answer.unreached;
      next();
    });
  }
  function onPageHide() {
    end();
  }
  function onVisibility() {
    if (document.visibilityState === "hidden") end();
  }
  // Every track stopped, the stream off the video, every timer cleared, the page's listeners removed, the view closed.
  function stop() {
    if (mine.stream !== null) stopTracks(mine.stream);
    view.video.srcObject = null;   // no frame held in the page, or shown under the next opening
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
  module.exports = {
    FILES, FORMATS, WORDS, isGs1, readOf, confirmed, formatsFor, usesBuiltIn, libraryDetector, scanBarcode,
  };
}
