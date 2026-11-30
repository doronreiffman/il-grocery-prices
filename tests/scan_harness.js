"use strict";
/* Loads src/shopper/static/scan.js under Node and prints its answers as JSON, for tests/test_scan_js.py, as
   tests/search_harness.js does for search.js.

   node tests/scan_harness.js <op>     the op's JSON on stdin, its answer as JSON on stdout; a throw fails with exit 1

   words        any JSON (null)                 -> {WORDS, FORMATS, FILES}: the script's three constants
   isGs1        [digits, ...]                   -> [true or false, ...]
   readOf       [[value, ...], ...]             -> [{code}, {many: true} or null, ...]: each list one attempt's raw
                values, with search.js's barcodeOf as codeOf
   confirmed    [[previous, read], ...]         -> [true or false, ...]: each a readOf answer or null
   formatsFor   [[format, ...], ...]            -> [[format, ...], ...]: each list the formats a detector supports
   usesBuiltIn  [[supported, search], ...]      -> [true or false, ...]: supported a detector's format list, or null
                where the browser has none; search the page's location.search
   together     [file, ...]                     -> [{file, error, changed, added}, ...]: the files (under
                src/shopper/static, in the page's order) run as classic scripts in one fresh context, which is what
                they share in a page. For each: the throw it raised, as text (null with none); the global properties
                there before it that it replaced or removed; the ones it added. A top-level function is such a
                property; a top-level const or let is not, but one that clashes with an earlier name throws.
   view         {search?, dialog?, style?, styleAfter?, camera?, cameraAfter?, tracks?, play?, playAfter?, builtIn?,
                library?, libraryAfter?, lookups?, lookupAfter?, steps?}
                -> {log, said, digits, constraints, tracks, timers, open, video, stream, streamAtShow, views, view,
                listening, detects, lists, head}
                scan.js loaded afresh in a fake page that gives only what a camera view touches: a document (head,
                body, currentScript, whose src is https://site.example/assets/scan.js while the script runs and null
                after, as in a browser, visibilityState, listeners), the window's listeners, navigator.mediaDevices,
                location (search, href https://site.example/, the page's address, and assign), a hand-stepped
                setTimeout and clearTimeout, a dialog (showModal, close, open, its cancel and close events: close()
                on an open dialog fires close on the clock at 0, as a browser fires it after the call), a video
                (srcObject, muted, playsInline, play()), a link that fires load or error once in the head, a script
                element that does the same, each able to leave the head (remove(), a browser's: nothing for one in no
                parent), the browser's own BarcodeDetector and the library's BarcodeDetectionAPI. Then
                globalThis.scanBarcode is called at time 0 with a recording handoff (its codeOf search.js's own
                barcodeOf, required before the fake page is made; its lookup answering as lookups says) and the steps
                run, every settled promise's handlers running before each timer. No one can press in a view that is not
                open: a press then throws. More than 1,000 timers in a row at one time, a loop that never lets the
                clock move, throw. Every key is optional:
                  search       location.search ("")
                  dialog       "opens" or "none" ("opens"): "none", a browser without <dialog>, whose made dialog is an
                               unknown element, with no showModal, close or open
                  style        "loads" or "fails" ("loads"): the stylesheet's event, always on the clock, styleAfter
                               milliseconds after its link joins the head (0): a link's answer comes from the
                               network, so even at 0 it comes after every settled promise. Either may be a list, one
                               item a link in the order they join the head, the default past its end; a link taken
                               out of the head still fires its event (whether a browser's does is UNVERIFIED)
                  camera       "plays", an error's name (getUserMedia rejects with that DOMException), "none" (no
                               navigator.mediaDevices) or "no getUserMedia" (a mediaDevices without it) ("plays")
                  cameraAfter  getUserMedia's answer, at once (0, the default) or on the clock after that many ms
                  tracks       the tracks in each stream the camera gives (2)
                  play         "plays" or an error's name (play() rejects with that DOMException) ("plays")
                  playAfter    play()'s answer, at once (0, the default) or on the clock after that many ms
                  builtIn      the browser's own reader: null (no BarcodeDetector) or {formats, frames, after,
                               formatsAfter, construct}, each key optional: formats, what getSupportedFormats() lists
                               (["ean_13"]), or "throws" (it rejects); formatsAfter, that answer's ms (0); frames, each
                               attempt's raw values, or "throws" (that detect() rejects), past the list [] ([]); after,
                               the ms a detect() takes (0); construct, "makes" or "throws" (its constructor throws, a
                               reader that will not start) ("makes"). Left out, a reader that lists EAN-13 and reads
                               nothing
                  library      the library's script: "fails" (its element fires error) or {formats, frames, after,
                               formatsAfter, construct} as builtIn's, formats LIBRARY_FORMATS below when left out
                               ({}): on its load it defines BarcodeDetectionAPI, whose prepareZXingModule and
                               constructor are recorded (it has no purgeZXingModule: scan.js never calls one)
                  libraryAfter its script's load or error, on the clock that many ms after its element joins the
                               head (0), as a link's. Either may be a list, one item a script element in the order
                               they join the head, the default past its end, as style's
                  lookups      {code: "page" | "none" | "unreached"}, how the handoff's lookup answers each code, any
                               other "none" ({}): {page: "p/<code>.html"}, {none: search.js's NO_PAGE} or {unreached:
                               search.js's FAILED}, as the handoff's lookup does at the site's root
                  lookupAfter  that answer, at once (0, the default) or on the clock after that many ms
                  steps        in order, each {wait: ms}, {press: "close" | "escape"} (Esc fires the dialog's cancel
                               and, unless the script prevents it, closes the dialog, as a browser does), {dialog:
                               "close"} (the open dialog closed by another way, its close() called from outside the
                               script: its close event and no cancel), {page: "hide" | "hidden" | "visible"} (the
                               window's pagehide, or the document's visibilityState and its visibilitychange) or
                               {again: true} (a second call, with a new handoff) ([])
                The answer: log, in order, "style <href>" (the stylesheet's link joins the head), "camera"
                (getUserMedia asked), "script <src>" (the library's script element joins the head), "prepare <what
                locateFile() answers>" (prepareZXingModule called), "detector built-in <formats>" or "detector
                library <formats>" (a reader made, its formats comma-joined), "shown" (showModal), "playing" (play()
                asked), "lookup <code>" (the handoff's lookup asked), "stopped" (a stream's first track stopped),
                "closed" and "failed <reason>" (the handoffs' answers) and "went <url>" (location.assign); said and
                digits, every text the state line and the digits line took, repeats running collapsed; constraints,
                the first camera ask's, or null; tracks, each track's stop count over every stream, in the order made;
                timers, the script's timers still set at the end; open, whether the dialog is; video, {playsinline,
                muted}, each true when the video carries the attribute and its property is true (null with no video);
                stream, whether the video holds a stream (its srcObject) at the end (null with no video);
                streamAtShow, for each showModal, whether the video held a stream as the view was shown; views, how
                many dialog elements the body holds, an unknown one among them; view, the dialog's markup at the end
                (null with none; open is not an attribute here); listening, how many listeners the window and the
                document still hold;
                detects, how many times detect() was called, over every reader; lists, {builtIn, library}, how many
                times each reader's getSupportedFormats() was called; head, what the head holds at the end, each
                element as its log entry when it joined ("style <href>" or "script <src>"). The frames of each kind of
                reader run on over every reader of that kind the page makes, so a second opening reads where the first
                stopped.
   library      {modules, scale, quiet, height} -> {found: [[format, rawValue], ...], asked: [url, ...]}
                the committed library, src/shopper/static/scanner/barcode-detector.js, run for real
                (vm.runInThisContext) with its committed zxing_reader.wasm, the one test of scan.js without stand-ins
                for the library: its reader made by scan.js's libraryDetector for EAN-13, EAN-8 and UPC-A, as the page
                at SCAN_SRC makes it, then asked once to detect() a picture of the modules ("1" a bar, as
                shopper.bars.modules gives them): an ImageData, white with black bars, scale pixels a module, quiet
                modules of white at each side, height pixels high. Node has neither ImageData nor DOMRectReadOnly (the
                library gives each code's box as one): plain stand-ins are given where it has none. fetch answers only
                SITE_WASM, the .wasm beside SCAN_SRC, with the committed file as a Response of type application/wasm,
                and refuses any other address. The answer: found, each code detect() gave, its format and its digits;
                asked, every address fetch was asked, in order.
   retry        {modules, scale, quiet, height} -> {first, again, found, asked}
                the library op's library, .wasm and picture, the network lost for the first reader: fetch refuses
                every address until that reader's detect() has answered (one load of the .wasm asks fetch twice,
                streaming and then the whole file, so one refusal alone is no failed load: measured 2026-11-29). Then,
                the network back, the same reader asked to detect() the same picture again, and a second reader made
                by libraryDetector as the first (no purgeZXingModule: scan.js never calls one), asked the same. The
                answer: first, again and found, what each of those three detect() calls gave, as the library op's
                found, or "rejected"; asked, as the library op's. */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const STATIC = path.join(__dirname, "..", "src", "shopper", "static");
const SCAN = path.join(STATIC, "scan.js");
const scan = require(SCAN);
const { barcodeOf } = require(path.join(STATIC, "search.js"));   // search.js starts nothing without a document
const SCAN_SRC = "https://site.example/assets/scan.js";            // the fake page's address for scan.js
const PAGE_HREF = "https://site.example/";                          // the fake page's own address, the site's root
// The lookup's two lines, search.js's own, read from its text: it does not export them.
const SEARCH_TEXT = fs.readFileSync(path.join(STATIC, "search.js"), "utf8");
function searchLine(name) {
  const found = SEARCH_TEXT.match(new RegExp("^const " + name + " = (\"[^\"\\n]*\");$", "m"));
  if (found === null) throw new Error("search.js declares no " + name);
  return JSON.parse(found[1]);
}
const NO_PAGE = searchLine("NO_PAGE");
const FAILED = searchLine("FAILED");
// The readers' stand-ins. The default browser reader lists EAN-13 and reads nothing; the library's list stands in for
// barcode-detector's own, which holds these and many more.
const LIBRARY_FORMATS = ["aztec", "code_128", "ean_13", "ean_8", "qr_code", "upc_a", "upc_e"];
const BUILT_IN = { formats: ["ean_13"], frames: [], after: 0, formatsAfter: 0, construct: "makes" };
const LIBRARY = { formats: LIBRARY_FORMATS, frames: [], after: 0, formatsAfter: 0, construct: "makes" };
const LOOKUPS = ["page", "none", "unreached"];

function together(files) {
  const context = vm.createContext({});   // no document and no module: search.js and scan.js start nothing
  return files.map((file) => {
    const before = new Map(Object.getOwnPropertyNames(context).map((name) => [name, context[name]]));
    let error = null;
    try {
      vm.runInContext(fs.readFileSync(path.join(STATIC, file), "utf8"), context, { filename: file });
    } catch (thrown) {
      error = String(thrown);
    }
    const changed = [...before].filter(([name, value]) => context[name] !== value).map(([name]) => name);
    const added = Object.getOwnPropertyNames(context).filter((name) => !before.has(name));
    return { file, error, changed, added };
  });
}

// The view's fake page. A Target holds listeners: the window, the document and each element.
class Target {
  constructor() { this.listeners = {}; }
  addEventListener(type, listener) { (this.listeners[type] = this.listeners[type] || []).push(listener); }
  removeEventListener(type, listener) {
    this.listeners[type] = (this.listeners[type] || []).filter((held) => held !== listener);
  }
  fire(type, event = {}) {
    for (const listener of [...(this.listeners[type] || [])]) listener({ type, target: this, ...event });
  }
  listening() { return Object.values(this.listeners).reduce((sum, held) => sum + held.length, 0); }
}

class Element extends Target {
  constructor(page, tag) {
    super();
    this.page = page;
    this.tag = tag;
    this.attributes = {};
    this.children = [];
    this.parent = null;
    this.texts = [];   // every text textContent was given, in order
  }

  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  append(...nodes) {
    for (const node of nodes) {
      if (!(node instanceof Element)) throw new Error("the fake page appends elements only");
      if (node.parent !== null) throw new Error("the fake page moves no element");
      node.parent = this;
      this.children.push(node);
      this.page.appended(node, this);
    }
  }
  remove() {   // as a browser's: out of its parent; nothing for one in no parent
    if (this.parent === null) return;
    this.parent.children.splice(this.parent.children.indexOf(this), 1);
    this.parent = null;
  }
  set textContent(text) {
    for (const child of this.children) if (child instanceof Element) child.parent = null;
    this.children = [String(text)];
    this.texts.push(String(text));
  }
  get textContent() {
    return this.children.map((child) => (child instanceof Element ? child.textContent : child)).join("");
  }
  get connected() { return this === this.page.document.body || (this.parent !== null && this.parent.connected); }

  descendants() { return this.children.filter((c) => c instanceof Element).flatMap((c) => [c, ...c.descendants()]); }
  html() {
    const attributes = Object.entries(this.attributes).map(([name, value]) =>
      (value === "" ? " " + name : " " + name + "=\"" + value + "\"")).join("");
    const inside = this.children.map((child) => (child instanceof Element ? child.html() : child)).join("");
    return "<" + this.tag + attributes + ">" + inside + "</" + this.tag + ">";
  }
}

class Dialog extends Element {
  constructor(page) {
    super(page, "dialog");
    this.open = false;
  }
  showModal() {
    if (!this.connected) throw new Error("showModal on a dialog not in the page");   // a browser's InvalidStateError
    if (this.open) return;   // already open and modal: a browser does nothing
    this.open = true;
    this.page.log.push("shown");
    const video = this.descendants().find((element) => element instanceof Video);
    this.page.streamAtShow.push(video !== undefined && video.srcObject !== null);
  }
  close() {   // as a browser's: on an open dialog, its close event after the call; on a closed one, nothing
    if (!this.open) return;
    this.open = false;
    this.page.at(0, () => this.fire("close"));
  }
}

class Video extends Element {
  constructor(page) {
    super(page, "video");
    this.srcObject = null;
    this.muted = false;
    this.playsInline = false;
  }
  play() {
    const page = this.page;
    page.log.push("playing");
    return page.later(page.playAfter, (resolve, reject) =>
      (page.play === "plays" ? resolve() : reject(new DOMException("the video stand-in's answer", page.play))));
  }
}

// Every text a line took, repeats running collapsed.
function collapse(texts) {
  return texts.filter((text, index) => index === 0 || text !== texts[index - 1]);
}

// A per-request option's value for the request at `index` (0 the first): a list's item, `otherwise` past its end; a
// value that is no list, for every request.
function nth(option, index, otherwise) {
  if (!Array.isArray(option)) return option;
  return index < option.length ? option[index] : otherwise;
}

class Page {
  constructor({ search = "", dialog = "opens", style = "loads", styleAfter = 0, camera = "plays", cameraAfter = 0,
                tracks = 2, play = "plays", playAfter = 0, builtIn = {}, library = {}, libraryAfter = 0, lookups = {},
                lookupAfter = 0 }) {
    if (!["opens", "none"].includes(dialog)) throw new Error("unknown dialog " + dialog);
    for (const one of [].concat(style)) if (!["loads", "fails"].includes(one)) throw new Error("unknown style " + one);
    const libraries = [].concat(library).map((one) => {
      if (one === "fails") return one;
      if (one === null || typeof one !== "object" || Array.isArray(one)) {
        throw new Error("unknown library " + JSON.stringify(one));
      }
      return { ...LIBRARY, ...one };
    });
    for (const [code, kind] of Object.entries(lookups)) {
      if (!LOOKUPS.includes(kind)) throw new Error("unknown lookup " + kind + " for " + code);
    }
    Object.assign(this, { search, dialog, style, styleAfter, camera, cameraAfter, trackCount: tracks, play, playAfter,
                          libraryAfter, lookups, lookupAfter });
    this.builtIn = builtIn === null ? null : { ...BUILT_IN, ...builtIn };
    this.library = Array.isArray(library) ? libraries : libraries[0];
    for (const spec of [this.builtIn, ...libraries]) {
      if (spec !== null && spec !== "fails" && !["makes", "throws"].includes(spec.construct)) {
        throw new Error("unknown construct " + spec.construct);
      }
    }
    this.joined = { link: 0, script: 0 };   // how many of each have joined the head, for the per-request options
    this.detects = 0;
    this.lists = { builtIn: 0, library: 0 };
    this.frameAt = { builtIn: 0, library: 0 };   // each kind's next frame, over every reader of that kind
    this.log = [];
    this.streamAtShow = [];   // for each showModal, whether the video held a stream then
    this.asked = [];   // each camera ask's constraints
    this.stops = [];   // each track's stop count, over every stream, in the order made
    this.now = 0;
    this.queue = [];   // {id, due, run, mine}: mine for the script's timers, not the page's own answers
    this.seq = 0;
    this.window = new Target();
    this.document = Object.assign(new Target(), {
      head: new Element(this, "head"),
      body: new Element(this, "body"),
      currentScript: { src: SCAN_SRC },
      visibilityState: "visible",
      createElement: (tag) => (tag === "dialog" && this.dialog === "opens" ? new Dialog(this)
        : tag === "video" ? new Video(this) : new Element(this, tag)),   // with dialog "none", an unknown element
    });
  }

  // The fake globals, set before scan.js loads.
  install() {
    globalThis.document = this.document;
    globalThis.window = this.window;
    globalThis.location = { search: this.search, href: PAGE_HREF, assign: (url) => { this.log.push("went " + url); } };
    if (this.builtIn === null) delete globalThis.BarcodeDetector;
    else globalThis.BarcodeDetector = this.builtInReader();
    delete globalThis.BarcodeDetectionAPI;   // the library's script defines it when it loads
    Object.defineProperty(globalThis, "navigator", {
      value: { mediaDevices: this.devices() }, configurable: true, writable: true,
    });
    globalThis.setTimeout = (run, ms) => {
      if (typeof run !== "function") throw new Error("setTimeout takes a function here");
      return this.at(ms, run, true);
    };
    globalThis.clearTimeout = (id) => { this.queue = this.queue.filter((entry) => !(entry.mine && entry.id === id)); };
  }

  devices() {
    if (this.camera === "none") return undefined;
    if (this.camera === "no getUserMedia") return {};
    return {
      getUserMedia: (constraints) => {
        this.log.push("camera");
        this.asked.push(JSON.parse(JSON.stringify(constraints)));
        return this.later(this.cameraAfter, (resolve, reject) => (this.camera === "plays" ? resolve(this.stream())
          : reject(new DOMException("the camera stand-in's answer", this.camera))));
      },
    };
  }

  stream() {
    let stopped = false;
    const tracks = Array.from({ length: this.trackCount }, () => {
      const index = this.stops.push(0) - 1;
      return {
        stop: () => {
          this.stops[index] += 1;
          if (!stopped) this.log.push("stopped");
          stopped = true;
        },
      };
    });
    return { getTracks: () => tracks.slice() };
  }

  // One attempt on a reader of `kind` ("builtIn" or "library", whose stand-in is `spec`): that kind's next frame, its
  // raw values as detect()'s results, or a rejection for "throws"; past the list, nothing.
  detect(kind, spec) {
    this.detects += 1;
    const index = this.frameAt[kind];
    this.frameAt[kind] += 1;
    const frame = index < spec.frames.length ? spec.frames[index] : [];
    return this.later(spec.after, (resolve, reject) => (frame === "throws"
      ? reject(new DOMException("the reader stand-in's answer", "NotSupportedError"))
      : resolve(frame.map((rawValue) => ({ rawValue, format: "ean_13" })))));
  }

  // A reader of `kind` ("built-in" or "library") made, as its stand-in `spec` says: recorded, or a throw.
  made(kind, spec, options) {
    if (spec.construct === "throws") throw new DOMException("the reader stand-in's answer", "NotSupportedError");
    this.log.push("detector " + kind + " " + options.formats.join(","));
  }

  // The browser's own BarcodeDetector, as builtIn says.
  builtInReader() {
    const page = this;
    const spec = this.builtIn;
    return class {
      static getSupportedFormats() {
        page.lists.builtIn += 1;
        return page.later(spec.formatsAfter, (resolve, reject) => (spec.formats === "throws"
          ? reject(new DOMException("the reader stand-in's answer", "NotSupportedError"))
          : resolve(spec.formats.slice())));
      }
      constructor(options) { page.made("built-in", spec, options); }
      detect() { return page.detect("builtIn", spec); }
    };
  }

  // The library's BarcodeDetectionAPI, as its script's spec says: its prepareZXingModule records what locateFile
  // answers.
  libraryApi(spec) {
    const page = this;
    return {
      prepareZXingModule(options) {
        const locate = options && options.overrides && options.overrides.locateFile;
        page.log.push("prepare " + (typeof locate === "function" ? locate("zxing_reader.wasm", "") : "no locateFile"));
      },
      BarcodeDetector: class {
        static getSupportedFormats() {
          page.lists.library += 1;
          return page.later(spec.formatsAfter, (resolve, reject) => (spec.formats === "throws"
            ? reject(new DOMException("the reader stand-in's answer", "NotSupportedError"))
            : resolve(spec.formats.slice())));
        }
        constructor(options) { page.made("library", spec, options); }
        detect() { return page.detect("library", spec); }
      },
    };
  }

  appended(node, parent) {
    if (parent !== this.document.head) return;
    if (node.tag === "link") {
      const index = this.joined.link++;
      node.entry = "style " + node.getAttribute("href");
      this.log.push(node.entry);
      const answer = nth(this.style, index, "loads");
      this.at(nth(this.styleAfter, index, 0), () => node.fire(answer === "loads" ? "load" : "error"));
    } else if (node.tag === "script") {
      const index = this.joined.script++;
      node.entry = "script " + node.getAttribute("src");
      this.log.push(node.entry);
      const spec = nth(this.library, index, LIBRARY);
      this.at(nth(this.libraryAfter, index, 0), () => {
        if (spec === "fails") {
          node.fire("error");
        } else {
          globalThis.BarcodeDetectionAPI = this.libraryApi(spec);
          node.fire("load");
        }
      });
    } else {
      throw new Error("the fake page's head takes the stylesheet's link and the library's script only");
    }
  }

  // The clock. at: a run due `ms` from now. later: a promise that `settle` settles at once (after 0) or on the clock.
  at(ms, run, mine = false) {
    this.seq += 1;
    this.queue.push({ id: this.seq, due: this.now + Math.max(0, Number(ms) || 0), run, mine });
    return this.seq;
  }
  later(after, settle) {
    return new Promise((resolve, reject) => {
      if (after > 0) this.at(after, () => settle(resolve, reject));
      else settle(resolve, reject);
    });
  }
  async advance(ms) {
    const until = this.now + ms;
    let still = 0;   // timers run in a row without the clock moving
    for (;;) {
      await new Promise((resolve) => setImmediate(resolve));   // every settled promise's handlers run first
      const due = this.queue.filter((entry) => entry.due <= until).sort((a, b) => a.due - b.due || a.id - b.id)[0];
      if (due === undefined) break;
      this.queue.splice(this.queue.indexOf(due), 1);
      still = due.due === this.now ? still + 1 : 0;
      if (still > 1000) throw new Error("over 1,000 timers in a row at " + this.now + " ms: the clock cannot move");
      this.now = due.due;
      due.run();
    }
    this.now = until;
  }

  call() {
    globalThis.scanBarcode({
      codeOf: barcodeOf,
      lookup: (code) => {
        this.log.push("lookup " + code);
        const kind = Object.hasOwn(this.lookups, code) ? this.lookups[code] : "none";
        return this.later(this.lookupAfter, (resolve) => resolve(kind === "page" ? { page: "p/" + code + ".html" }
          : kind === "unreached" ? { unreached: FAILED } : { none: NO_PAGE }));
      },
      failed: (reason) => { this.log.push("failed " + reason); },
      closed: () => { this.log.push("closed"); },
    });
  }
  views() { return this.document.body.children.filter((child) => child instanceof Element && child.tag === "dialog"); }
  pressable(what) {
    const dialog = this.views()[0];
    if (dialog === undefined || !dialog.open) throw new Error(what + " with no view open");
    return dialog;
  }
  async step(step) {
    if (step.wait !== undefined) return this.advance(step.wait);
    if (step.press === "close") {
      this.pressable("Close pressed").descendants().find((element) => element.tag === "button").fire("click");
    } else if (step.press === "escape") {
      const dialog = this.pressable("Esc pressed");
      let prevented = false;
      dialog.fire("cancel", { preventDefault() { prevented = true; } });
      if (!prevented) dialog.close();
    } else if (step.dialog === "close") {
      this.pressable("The dialog closed").close();
    } else if (step.page === "hide") {
      this.window.fire("pagehide");
    } else if (step.page === "hidden" || step.page === "visible") {
      this.document.visibilityState = step.page;
      this.document.fire("visibilitychange");
    } else if (step.again === true) {
      this.call();
    } else {
      throw new Error("unknown step " + JSON.stringify(step));
    }
    return this.advance(0);
  }

  answer() {
    const views = this.views();
    const dialog = views[0] || null;
    const inView = (match) => (dialog === null ? undefined : dialog.descendants().find(match));
    const lineOf = (name) => collapse((inView((element) => element.getAttribute("class") === name) || { texts: [] })
      .texts);
    const video = inView((element) => element instanceof Video);
    return {
      log: this.log,
      said: lineOf("said"),
      digits: lineOf("digits"),
      constraints: this.asked.length > 0 ? this.asked[0] : null,
      tracks: this.stops,
      timers: this.queue.filter((entry) => entry.mine).length,
      open: dialog !== null && dialog.open === true,
      video: video === undefined ? null : {
        playsinline: video.hasAttribute("playsinline") && video.playsInline === true,
        muted: video.hasAttribute("muted") && video.muted === true,
      },
      stream: video === undefined ? null : video.srcObject !== null,
      streamAtShow: this.streamAtShow,
      views: views.length,
      view: dialog === null ? null : dialog.html(),
      listening: this.window.listening() + this.document.listening(),
      detects: this.detects,
      lists: this.lists,
      head: this.document.head.children.map((element) => element.entry),
    };
  }
}

async function view(payload) {
  const { steps = [], ...options } = payload;
  const page = new Page(options);
  page.install();
  delete require.cache[require.resolve(SCAN)];   // afresh, so that it reads this page's currentScript as it runs
  require(SCAN);
  page.document.currentScript = null;
  page.call();
  await page.advance(0);
  for (const step of steps) await page.step(step);
  return page.answer();
}

// The library op: the committed library and its .wasm, for real.
const SCANNER = path.join(STATIC, "scanner");
const SITE_WASM = "https://site.example/assets/zxing_reader.wasm";   // the .wasm beside SCAN_SRC

// The browser's ImageData and DOMRectReadOnly as far as the library uses them: their fields.
class ImageDataStandIn {
  constructor(data, width, height) { Object.assign(this, { data, width, height }); }
}
class DOMRectReadOnlyStandIn {
  constructor(x = 0, y = 0, width = 0, height = 0) { Object.assign(this, { x, y, width, height }); }
}

// The modules as a picture: white, a module's `scale` columns black for each "1", `quiet` white modules at each side.
function drawn(modules, scale, quiet, height) {
  if (!/^[01]+$/.test(modules)) throw new Error("modules are 1s and 0s, not " + JSON.stringify(modules));
  const row = "0".repeat(quiet) + modules + "0".repeat(quiet);
  const width = row.length * scale;
  const data = new Uint8ClampedArray(width * height * 4).fill(255);   // white and opaque
  for (let x = 0; x < width; x += 1) {
    if (row[Math.floor(x / scale)] !== "1") continue;
    for (let y = 0; y < height; y += 1) data.fill(0, (y * width + x) * 4, (y * width + x) * 4 + 3);   // black, opaque
  }
  return new ImageData(data, width, height);
}

// The committed library run for real, its BarcodeDetectionAPI returned. fetch records every address in `asked`,
// refuses every one while `network.lost`, and otherwise answers only SITE_WASM, with the committed file.
function realLibrary(network, asked) {
  const wasm = fs.readFileSync(path.join(SCANNER, "zxing_reader.wasm"));
  globalThis.fetch = (url) => {
    asked.push(String(url));
    if (network.lost) return Promise.reject(new TypeError("the harness's network is lost"));
    if (String(url) !== SITE_WASM) return Promise.reject(new TypeError("the harness's fetch refuses " + url));
    return Promise.resolve(new Response(wasm, { headers: { "Content-Type": "application/wasm" } }));
  };
  if (typeof globalThis.ImageData === "undefined") globalThis.ImageData = ImageDataStandIn;
  if (typeof globalThis.DOMRectReadOnly === "undefined") globalThis.DOMRectReadOnly = DOMRectReadOnlyStandIn;
  vm.runInThisContext(fs.readFileSync(path.join(SCANNER, "barcode-detector.js"), "utf8"),
    { filename: "barcode-detector.js" });
  return globalThis.BarcodeDetectionAPI;
}

// A library reader made by scan.js's libraryDetector, as the page at SCAN_SRC makes it.
function readerOf(api) {
  return scan.libraryDetector(api, SCAN_SRC, ["ean_13", "ean_8", "upc_a"]);
}

function codesOf(found) {
  return found.map((code) => [code.format, code.rawValue]);
}

async function library({ modules, scale, quiet, height }) {
  const asked = [];
  const found = await readerOf(realLibrary({ lost: false }, asked)).detect(drawn(modules, scale, quiet, height));
  return { found: codesOf(found), asked };
}

async function retry({ modules, scale, quiet, height }) {
  const asked = [];
  const network = { lost: true };
  const api = realLibrary(network, asked);
  const picture = drawn(modules, scale, quiet, height);
  const read = (reader) => reader.detect(picture).then(codesOf, () => "rejected");
  const reader = readerOf(api);
  const first = await read(reader);
  network.lost = false;
  const again = await read(reader);
  return { first, again, found: await read(readerOf(api)), asked };
}

const OPS = {
  together,
  view,
  library,
  retry,
  words: () => ({ WORDS: scan.WORDS, FORMATS: scan.FORMATS, FILES: scan.FILES }),
  isGs1: (payload) => payload.map((digits) => scan.isGs1(digits)),
  readOf: (payload) => payload.map((values) => scan.readOf(values, barcodeOf)),
  confirmed: (payload) => payload.map(([previous, read]) => scan.confirmed(previous, read)),
  formatsFor: (payload) => payload.map((supported) => scan.formatsFor(supported)),
  usesBuiltIn: (payload) => payload.map(([supported, search]) => scan.usesBuiltIn(supported, search)),
};

async function main() {
  const op = process.argv[2];
  if (!Object.hasOwn(OPS, op)) throw new Error("unknown op " + op);
  const payload = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify(await OPS[op](payload)));
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack ? error.stack : error) + "\n");
  process.exit(1);
});
