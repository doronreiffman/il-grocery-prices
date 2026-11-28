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
   view         {search?, style?, styleAfter?, camera?, cameraAfter?, tracks?, play?, playAfter?, steps?}
                -> {log, said, digits, constraints, tracks, timers, open, video, views, view, listening}
                scan.js loaded afresh in a fake page that gives only what a camera view touches: a document (head,
                body, currentScript, whose src is https://site.example/assets/scan.js while the script runs and null
                after, as in a browser, visibilityState, listeners), the window's listeners, navigator.mediaDevices,
                location.search, a hand-stepped setTimeout and clearTimeout, a dialog (showModal, close, open, its
                cancel), a video (srcObject, muted, playsInline, play()) and a link that fires load or error once in
                the head. Then globalThis.scanBarcode is called at time 0 with a recording handoff (its codeOf
                search.js's own barcodeOf, required before the fake page is made) and the steps run, every settled
                promise's handlers running before each timer. No one can press in a view that is not open: a press
                then throws. Every key is optional:
                  search       location.search ("")
                  style        "loads" or "fails" ("loads"): the stylesheet's event, always on the clock, styleAfter
                               milliseconds after its link joins the head (0): a link's answer comes from the
                               network, so even at 0 it comes after every settled promise
                  camera       "plays", an error's name (getUserMedia rejects with that DOMException), "none" (no
                               navigator.mediaDevices) or "no getUserMedia" (a mediaDevices without it) ("plays")
                  cameraAfter  getUserMedia's answer, at once (0, the default) or on the clock after that many ms
                  tracks       the tracks in each stream the camera gives (2)
                  play         "plays" or an error's name (play() rejects with that DOMException) ("plays")
                  playAfter    play()'s answer, at once (0, the default) or on the clock after that many ms
                  steps        in order, each {wait: ms}, {press: "close" | "escape"} (Esc fires the dialog's cancel
                               and, unless the script prevents it, closes the dialog, as a browser does), {page:
                               "hide" | "hidden" | "visible"} (the window's pagehide, or the document's
                               visibilityState and its visibilitychange) or {again: true} (a second call, with a new
                               handoff) ([])
                The answer: log, in order, "style <href>" (the stylesheet's link joins the head), "camera"
                (getUserMedia asked), "shown" (showModal), "playing" (play() asked), "stopped" (a stream's first
                track stopped), "closed" and "failed <reason>" (the handoffs' answers); said and digits, every text
                the state line and the digits line took, repeats running collapsed; constraints, the first camera
                ask's, or null; tracks, each track's stop count over every stream, in the order made; timers, the
                script's timers still set at the end; open, whether the dialog is; video, {playsinline, muted}, each
                true when the video carries the attribute and its property is true (null with no video); views, how
                many dialogs the body holds; view, the dialog's markup at the end (null with none; open is not an
                attribute here); listening, how many listeners the window and the document still hold. */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const STATIC = path.join(__dirname, "..", "src", "shopper", "static");
const SCAN = path.join(STATIC, "scan.js");
const scan = require(SCAN);
const { barcodeOf } = require(path.join(STATIC, "search.js"));   // search.js starts nothing without a document
const SCAN_SRC = "https://site.example/assets/scan.js";            // the fake page's address for scan.js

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
  set textContent(text) {
    for (const child of this.children) if (child instanceof Element) child.parent = null;
    this.children = [String(text)];
    this.texts.push(String(text));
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
  }
  close() { this.open = false; }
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

class Page {
  constructor({ search = "", style = "loads", styleAfter = 0, camera = "plays", cameraAfter = 0, tracks = 2,
                play = "plays", playAfter = 0 }) {
    if (!["loads", "fails"].includes(style)) throw new Error("unknown style " + style);
    Object.assign(this, { search, style, styleAfter, camera, cameraAfter, trackCount: tracks, play, playAfter });
    this.log = [];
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
      createElement: (tag) => (tag === "dialog" ? new Dialog(this) : tag === "video" ? new Video(this)
        : new Element(this, tag)),
    });
  }

  // The fake globals, set before scan.js loads.
  install() {
    globalThis.document = this.document;
    globalThis.window = this.window;
    globalThis.location = { search: this.search };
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

  appended(node, parent) {
    if (parent !== this.document.head) return;
    if (node.tag !== "link") throw new Error("the fake page's head takes the stylesheet's link only");
    this.log.push("style " + node.getAttribute("href"));
    this.at(this.styleAfter, () => node.fire(this.style === "loads" ? "load" : "error"));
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
    for (;;) {
      await new Promise((resolve) => setImmediate(resolve));   // every settled promise's handlers run first
      const due = this.queue.filter((entry) => entry.due <= until).sort((a, b) => a.due - b.due || a.id - b.id)[0];
      if (due === undefined) break;
      this.queue.splice(this.queue.indexOf(due), 1);
      this.now = due.due;
      due.run();
    }
    this.now = until;
  }

  call() {
    globalThis.scanBarcode({
      codeOf: barcodeOf,
      lookup: () => { throw new Error("the view op has no lookups"); },
      failed: (reason) => { this.log.push("failed " + reason); },
      closed: () => { this.log.push("closed"); },
    });
  }
  views() { return this.document.body.children.filter((child) => child instanceof Dialog); }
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
      open: dialog !== null && dialog.open,
      video: video === undefined ? null : {
        playsinline: video.hasAttribute("playsinline") && video.playsInline === true,
        muted: video.hasAttribute("muted") && video.muted === true,
      },
      views: views.length,
      view: dialog === null ? null : dialog.html(),
      listening: this.window.listening() + this.document.listening(),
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

const OPS = {
  together,
  view,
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
