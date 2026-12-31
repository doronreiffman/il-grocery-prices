"use strict";
/* Loads src/shopper/static/search.js under Node and prints its answers as JSON, for tests/test_search_js.py,
   tests/test_looser_js.py and tests/test_typos_js.py.

   node tests/search_harness.js <op>     the op's JSON on stdin, its answer as JSON on stdout

   Search:
   normalize   [text, ...]                                  -> [normalised, ...]
   pieceFor    {pieces: [key, ...], queries: [text, ...]}   -> [key or null, ...]
   matches     {entries: [...], query: text}                -> the matching entries
   barcodeOf   [text, ...]                                  -> [barcode or null, ...]
   today       {files: {key: json}, queries: [text, ...]}   -> [[barcode, ...], ...]: pieceFor over the files'
               search/pieces.json, then matches over the piece it names; none when the key is null or a file is not
               there (shopper.search.today_lookup's twin)

   The word index (the product-names plan's Task 2):
   tokensOf    [name, ...]                                  -> [[token, ...], ...]
   asWordEntry [today's entry, ...]                         -> [word entry, ...]
   mainPhrase  [name, ...]                                  -> [[word, ...], ...]
   stepOf      [[query, entry], ...]                        -> [[step, words before, model], ...]
   pickNode    [[manifest, [word, ...]], ...]               -> [{kind, prefix, count, parts} or null, ...]
   words       {files: {key: json}, queries: [[query, today], ...]}
                                                            -> [{shown: [barcode, ...], flagged, read}, ...]: wordsFor
               with a get that resolves to the file's JSON and rejects for a key that is not there
   firstWordKey [[manifest, query], ...]                    -> [key or null, ...]: the word file a search asks for at
               once, beside today's lookup (q70); an answer neither a string nor null as {neither: its text}

   A looser search (docs/looser-search.md; shopper/looser.py's twins):
   parts       [[word, ...], ...]                           -> [{parts: [{forms, without, size}, ...], adds, things},
               ...]
   fits        [[word entry, thing], ...]                   -> [bool, ...]: fitsWithout
   near        [[word, ...], ...]                           -> [bool, ...]: takesNear
   oneOff      [[typed, word], ...]                         -> [bool, ...]: oneOff, whether typed is one letter off
   halfWithout [word, ...]                                  -> [bool, ...]: isHalfWithout
   nearlyWithout [word, ...]                                -> [bool, ...]: isNearlyWithout
   looser      {files: {key: json}, queries: [[query, today, todayRead?], ...], todays?: {key: json} or false}
                                                            -> [{shown: [word entry, ...], flagged, near, matched:
               {barcode: [word, ...]}, read, respelt}, ...]: looserFor, both its gets as the op words' one, todayRead
               true when left out. With todays, today's pieces, looserFor is given today's own list for another text,
               pieceFor and matches over those files: it rejects for a file that is not there, and for any with false.
               A list of such payloads gives the list of their answers, so that many indexes need one start of Node

   The picker, one op per function, each over a list of calls. A storage is described as null (none: reading
   localStorage threw), {value} (getItem gives the value; null is a missing key) or {throws: true} (getItem and setItem
   throw):
   readPick    [storage, ...]                               -> [pick or null, ...]
   writePick   [{storage, key}, ...]                        -> [{threw, stored: what the storage holds after}, ...]
   rootOf      [href, ...]                                  -> [root, ...]
   headerFor   [[pick, root], ...]                          -> [{name, href, change} or null, ...]
   arrange     [[pick, parts, badges], ...]                 -> [{open, notSold, elsewhere, heading}, ...]
   notSoldLine [key, ...]                                   -> [line, ...]
   onBadge     [[pick, key], ...]                           -> [{show, setPick}, ...]

   The scanner's lines:
   scanwords   any JSON (null)                              -> {SCAN_FAILED, TYPE_INSTEAD, NO_PAGE, FAILED}

   A page:
   page        {dom?, storage?, hash?, search?, clicks?, taps?, scanner?, focus?, inputs?, responses?}
               dom is the page's elements inside <html>, each [tag, {attribute: value}, [child, ...]], a child an
               element or a text; without it the page is a search box (#q) alone, at the site's root. storage is
               {key: value} (the default, {}), "throws" (getItem and setItem throw) or "blocked" (reading localStorage
               throws, as when the browser blocks site data). hash is location.hash and search location.search (each
               "" by default). The script runs; then
               each click taps the badge (a[data-column]) of that key; then the scan button (button[data-scan]) is
               tapped `taps` times (0 by default), a disabled button taking no tap, as in a browser; then the search box
               takes the focus `focus` times (0 by default; q70) by its focus(), each time waiting until every request
               is answered and what its answer starts has run, then losing it; then each input's
               value is typed into the search box, waiting for its answer unless wait is false (the next typed at once)
               or "asked" (the next typed a turn of the event loop later: every request the script makes before an
               answer comes is made, and an answer held back by a delay is still to come; q70), with a fake fetch that
               answers {status, body, delay?, reject?} and records every request. A listener added with {once: true}
               runs once, and an element's focus() fires its focus listeners unless it has the focus already, as in a
               browser (a tap gives no focus). The answer: {requests: [{url,
               method}, ...], waiting: [[url, ...], ...] (for each request, in order, the urls of the earlier requests
               not yet answered when it was made; q70), html: the results box's content, page: the page as HTML,
               stored: the storage's
               {key: value} after (null unless an object), replaced: the urls given to location.replace, and the
               scanner's below}. A throw anywhere in the script, or a promise it leaves rejected with no handler, fails
               the op (exit 1): each request's promise is the script's alone, with no handler of the harness's on it.
               scanner is {loads?, does?, defines?, rapid?}. An element appended to document.head is recorded, and a
               script element is answered after the tap's own code has run: loads holds each script element's answer
               in order, true (load) or false (error), true for any past its end. One that loads first defines
               window.scanBarcode, unless defines is false: scan.js's stand-in, which counts each call as a handoff and
               does that handoff's list in does (one list per handoff, none past its end) after the call has
               returned, each step in turn: {lookup: code} (the handoff's answer recorded in looked), {codeOf: raw}
               (its answer in coded), {failed: reason} or {closed: true}; {throws: true}, first in a list, makes the
               call itself throw. Each tap waits until every script element has answered and every handoff's list is
               done; with rapid true, the taps come one after another before any answer (a double tap on a slow
               network), and the answers follow. The answer gains appended ([tag, src] for each element appended to
               the head, in order), handoffs (the calls), looked, coded, focused (the id, else the tag, of the element
               last given the focus, null for none; a disabled element takes none, as in a browser) and disabled (the
               scan button's, null on a page with none). */
const fs = require("fs");
const path = require("path");

const SCRIPT = path.join(__dirname, "..", "src", "shopper", "static", "search.js");
let focused = null;   // the id, else the tag, of the element last given the focus
let active = null;    // the element that has the focus

// The fake page: only the DOM the script uses. A selector is one compound selector (a tag, #id, .class, [attribute]),
// never a combinator; any other throws, so a script that needs more of the DOM fails here instead of passing by luck.
function matcher(selector) {
  const found = /^([a-z0-9]+)?((?:[#.][\w-]+|\[[\w-]+\])*)$/.exec(selector);
  if (!found) throw new Error("the fake page cannot match " + selector);
  const bits = found[2].match(/[#.][\w-]+|\[[\w-]+\]/g) || [];
  return (element) => (!found[1] || element.tag === found[1]) && bits.every((bit) =>
    bit[0] === "#" ? element.getAttribute("id") === bit.slice(1)
      : bit[0] === "." ? (element.getAttribute("class") || "").split(" ").includes(bit.slice(1))
        : element.hasAttribute(bit.slice(1, -1)));
}

class Element {
  constructor(tag, attributes = {}, children = []) {
    this.tag = tag;
    this.attributes = { ...attributes };
    this.children = [];
    this.parent = null;
    this.listeners = {};
    this.value = "";
    this.innerHTML = "";
    this.append(...children.map((child) => (Array.isArray(child) ? new Element(...child) : child)));
  }

  adopt(node) {
    if (!(node instanceof Element)) return String(node);
    if (node.parent) node.parent.children.splice(node.parent.children.indexOf(node), 1);
    node.parent = this;
    return node;
  }
  append(...nodes) { this.children.push(...nodes.map((node) => this.adopt(node))); }
  insert(nodes, offset) {
    const siblings = this.parent.children;
    const adopted = nodes.map((node) => this.parent.adopt(node));   // moved out first, then placed
    siblings.splice(siblings.indexOf(this) + offset, 0, ...adopted);
  }
  before(...nodes) { this.insert(nodes, 0); }
  after(...nodes) { this.insert(nodes, 1); }

  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  removeAttribute(name) { delete this.attributes[name]; }
  get id() { return this.getAttribute("id") || ""; }
  set id(value) { this.setAttribute("id", value); }
  set className(value) { this.setAttribute("class", value); }
  get parentElement() { return this.parent; }
  get hidden() { return this.hasAttribute("hidden"); }
  set hidden(value) { if (value) this.setAttribute("hidden", ""); else this.removeAttribute("hidden"); }
  get disabled() { return this.hasAttribute("disabled"); }
  set disabled(value) { if (value) this.setAttribute("disabled", ""); else this.removeAttribute("disabled"); }
  focus() {   // a disabled element takes no focus, and one that has it already fires nothing, as in a browser
    if (this.disabled || active === this) return;
    active = this;
    focused = this.id || this.tag;
    this.fire("focus", { type: "focus", target: this });
  }
  get classList() {
    return {
      add: (name) => {
        const names = (this.getAttribute("class") || "").split(" ").filter(Boolean);
        if (!names.includes(name)) this.setAttribute("class", [...names, name].join(" "));
      },
    };
  }
  set textContent(text) {
    for (const child of this.children) if (child instanceof Element) child.parent = null;
    this.children = [String(text)];
  }

  addEventListener(type, listener, options) {   // {once: true} runs it once, as in a browser
    (this.listeners[type] = this.listeners[type] || []).push({ listener, once: Boolean(options && options.once) });
  }
  fire(type, event) {
    const called = this.listeners[type] || [];
    this.listeners[type] = called.filter((added) => !added.once);
    return Promise.all(called.map((added) => added.listener(event)));
  }

  descendants() { return this.children.filter((c) => c instanceof Element).flatMap((c) => [c, ...c.descendants()]); }
  querySelectorAll(selector) { return this.descendants().filter(matcher(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }

  html() {
    const attributes = Object.entries(this.attributes).map(([name, value]) =>
      ((name === "hidden" || name === "disabled") && value === "" ? " " + name : " " + name + "=\"" + value + "\"")).join("");
    const inside = this.children.map((child) => (child instanceof Element ? child.html() : child)).join("");
    return "<" + this.tag + attributes + ">" + inside + this.innerHTML + "</" + this.tag + ">";
  }
}

// A storage as the header describes it; what is set goes into held.
function storageFrom(description, held = {}) {
  if (description === null) return null;
  if (description.throws) {
    const refuse = () => { throw new Error("SecurityError: the storage is blocked"); };
    return { getItem: refuse, setItem: refuse };
  }
  return {
    getItem: (key) => (Object.hasOwn(held, key) ? held[key] : (description.value ?? null)),
    setItem: (key, value) => { held[key] = String(value); },
  };
}

// scan.js's side of a page: the head's script elements answered, and a stand-in scanBarcode doing each handoff's steps.
function scannerSide({ loads = [], does = [], defines = true }) {
  const side = { appended: [], handoffs: 0, looked: [], coded: [], started: [] };
  let scripts = 0;
  async function perform(handoff, steps) {
    await null;   // after the call has returned, as scan.js's camera answers
    for (const step of steps) {
      if (step.lookup !== undefined) side.looked.push(await handoff.lookup(step.lookup));
      else if (step.codeOf !== undefined) side.coded.push(handoff.codeOf(step.codeOf));
      else if (step.failed !== undefined) handoff.failed(step.failed);
      else if (step.closed === true) handoff.closed();
      else throw new Error("the scanner has no step " + JSON.stringify(step));
    }
  }
  function scanBarcode(handoff) {
    const steps = does[side.handoffs] || [];
    side.handoffs += 1;
    if (steps.length > 0 && steps[0].throws === true) throw new Error("the scanner would not start");
    side.started.push(perform(handoff, steps));
  }
  async function answer(script, loaded) {
    await new Promise((resolve) => setTimeout(resolve, 0));   // the network's answer, after the tap's own code
    if (loaded && defines) globalThis.scanBarcode = scanBarcode;
    await script.fire(loaded ? "load" : "error", { type: loaded ? "load" : "error", target: script });
  }
  side.head = new Element("head");
  side.head.append = (...nodes) => {
    Element.prototype.append.apply(side.head, nodes);
    for (const node of nodes) {
      side.appended.push([node.tag, node.getAttribute("src")]);
      if (node.tag === "script") side.started.push(answer(node, loads[scripts++] ?? true));
    }
  };
  side.settled = async () => {   // every script element answered and every handoff's steps done, however many follow
    let seen = -1;
    while (seen !== side.started.length) {
      seen = side.started.length;
      await Promise.all(side.started);
    }
  };
  return side;
}

async function page({ dom, storage = {}, hash = "", search = "", clicks = [], taps = 0, scanner = {}, focus = 0,
  inputs = [], responses = {} }) {
  const requests = [];
  const waiting = [];      // for each request, the urls of the earlier ones not yet answered
  const unanswered = new Set();
  const answering = [];    // every request's answer, settled either way
  const replaced = [];
  const root = new Element("html", {}, dom || [["input", { id: "q" }, []]]);
  const side = scannerSide(scanner);
  globalThis.document = {
    documentElement: root,
    head: side.head,
    getElementById: (id) => root.querySelectorAll("[id]").find((element) => element.id === id) || null,
    querySelector: (selector) => root.querySelector(selector),
    querySelectorAll: (selector) => root.querySelectorAll(selector),
    createElement: (tag) => new Element(tag),
  };
  const held = typeof storage === "object" ? { ...storage } : null;
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    get() {
      if (storage === "blocked") throw new Error("SecurityError: the browser blocks site data");
      return storage === "throws" ? storageFrom({ throws: true }) : storageFrom({ value: null }, held);
    },
  });
  globalThis.location = { hash, search, replace: (url) => { replaced.push(url); } };
  globalThis.window = globalThis;
  async function answerFor(url, number, settled) {
    try {
      let answer = responses[url];
      if (Array.isArray(answer)) answer = answer.length > 1 ? answer.shift() : answer[0];
      if (!answer) throw new Error("no answer set for " + url);
      if (answer.delay) await new Promise((resolve) => setTimeout(resolve, answer.delay));
      if (answer.reject) throw new Error("the network is down");
      return { status: answer.status, json: async () => answer.body };
    } finally {
      unanswered.delete(number);
      settled();
    }
  }
  globalThis.fetch = (url, options = {}) => {
    waiting.push(Array.from(unanswered, (number) => requests[number].url));
    unanswered.add(requests.length);
    requests.push({ url, method: options.method || "GET" });
    let settled;
    answering.push(new Promise((resolve) => { settled = resolve; }));   // the harness's own: none on the script's
    return answerFor(url, requests.length - 1, settled);
  };
  async function quiet() {   // every request answered, and what its answer starts run, however many follow
    let seen = -1;
    while (seen !== answering.length) {
      seen = answering.length;
      await Promise.all(answering);
      await new Promise((resolve) => setTimeout(resolve, 0));
    }
  }
  require(SCRIPT);
  for (const key of clicks) {
    const badge = root.querySelectorAll("a[data-column]").find((a) => a.getAttribute("data-column") === key);
    if (!badge) throw new Error("no badge for " + key);
    await badge.fire("click", { type: "click", target: badge, preventDefault() {} });
  }
  const button = root.querySelector("button[data-scan]");
  if (taps > 0 && button === null) throw new Error("no scan button to tap");
  const tapped = [];
  for (let tap = 0; tap < taps; tap++) {
    if (!button.disabled) tapped.push(button.fire("click", { type: "click", target: button, preventDefault() {} }));
    if (!scanner.rapid) await Promise.all(tapped).then(side.settled);
  }
  await Promise.all(tapped).then(side.settled);
  const box = document.getElementById("q");
  if (focus > 0 && box === null) throw new Error("no search box to focus");
  for (let turn = 0; turn < focus; turn++) {
    box.focus();
    await quiet();
    active = null;   // the box loses the focus before the next turn
  }
  const pending = [];
  for (const input of inputs) {
    box.value = input.value;
    const done = box.fire("input", { type: "input", target: box });
    if (input.wait === false || input.wait === "asked") pending.push(done);
    else await done;
    if (input.wait === "asked") await new Promise((resolve) => setTimeout(resolve, 0));
  }
  await Promise.all(pending);
  const results = document.getElementById("results");
  return {
    requests, waiting, html: results ? results.innerHTML : "", page: root.html(), stored: held, replaced,
    appended: side.appended, handoffs: side.handoffs, looked: side.looked, coded: side.coded, focused,
    disabled: button === null ? null : button.disabled,
  };
}

function picker(op, payload, script) {
  if (op === "readPick") return payload.map((storage) => script.readPick(storageFrom(storage)));
  if (op === "writePick") {
    return payload.map(({ storage, key }) => {
      const held = {};
      let threw = false;
      try {
        script.writePick(storageFrom(storage, held), key);
      } catch (error) {
        threw = true;
      }
      return { threw, stored: held };
    });
  }
  if (op === "rootOf") return payload.map((href) => script.rootOf(href));
  if (op === "headerFor") return payload.map(([pick, root]) => script.headerFor(pick, root));
  if (op === "arrange") return payload.map(([pick, parts, badges]) => script.arrange(pick, parts, badges));
  if (op === "notSoldLine") return payload.map((key) => script.notSoldLine(key));
  if (op === "onBadge") return payload.map(([pick, key]) => script.onBadge(pick, key));
  throw new Error("unknown op " + op);
}

function today({ files, queries }, script) {
  return queries.map((query) => {
    const key = script.pieceFor(query, files["search/pieces.json"] || []);
    const piece = key === null ? undefined : files["search/" + key + ".json"];
    return piece === undefined ? [] : script.matches(piece, query).map((entry) => entry[0]);
  });
}

function getOf(files) {   // resolves to a file's JSON, and rejects for a key that is not there
  return async (key) => {
    if (!Object.hasOwn(files, key)) throw new Error("no file " + key);
    return files[key];
  };
}

async function words({ files, queries }, script) {
  const get = getOf(files);
  const found = [];
  for (const [query, todays] of queries) {
    const { shown, flagged, read } = await script.wordsFor(get, query, todays);
    found.push({ shown: shown.map((entry) => entry[0]), flagged, read });
  }
  return found;
}

async function wordIndex(op, payload, script) {
  if (op === "tokensOf") return payload.map((name) => script.tokensOf(name));
  if (op === "asWordEntry") return payload.map((entry) => script.asWordEntry(entry));
  if (op === "mainPhrase") return payload.map((name) => script.mainPhrase(name));
  if (op === "stepOf") return payload.map(([query, entry]) => script.stepOf(query, entry));
  if (op === "pickNode") return payload.map(([manifest, terms]) => script.pickNode(manifest, terms));
  if (op === "words") return words(payload, script);
  if (op === "firstWordKey") {
    return payload.map(([manifest, query]) => {
      const key = script.firstWordKey(manifest, query);
      return key === null || typeof key === "string" ? key : { neither: String(key) };   // undefined is no null
    });
  }
  return looser(op, payload, script);
}

function todayOfFiles(files, script) {   // today's own list for a text, as the page has it from today's pieces
  const get = getOf(files || {});
  return async (text) => {
    const key = script.pieceFor(text, await get("search/pieces.json"));
    return key === null ? [] : script.matches(await get("search/" + key + ".json"), text);
  };
}

async function looserSearches({ files, queries, todays }, script) {
  const get = getOf(files);
  const todayOf = todays === undefined ? undefined : todayOfFiles(todays, script);
  const found = [];
  for (const [query, list, todayRead = true] of queries) {
    found.push(await script.looserFor(get, get, query, list, todayRead, todayOf));
  }
  return found;
}

function looser(op, payload, script) {
  if (op === "looser" && Array.isArray(payload)) return Promise.all(payload.map((one) => looserSearches(one, script)));
  if (op === "looser") return looserSearches(payload, script);
  if (op === "parts") return payload.map((terms) => script.partsOf(terms));
  if (op === "fits") return payload.map(([entry, thing]) => script.fitsWithout(entry, thing));
  if (op === "near") return payload.map((terms) => script.takesNear(terms));
  if (op === "oneOff") return payload.map(([typed, word]) => script.oneOff(typed, word));
  if (op === "halfWithout") return payload.map((word) => script.isHalfWithout(word));
  if (op === "nearlyWithout") return payload.map((word) => script.isNearlyWithout(word));
  return picker(op, payload, script);
}

async function main() {
  const op = process.argv[2];
  const payload = JSON.parse(fs.readFileSync(0, "utf8"));
  let answer;
  if (op === "page") {
    answer = await page(payload);
  } else {
    const search = require(SCRIPT);
    if (op === "normalize") answer = payload.map((text) => search.normalize(text));
    else if (op === "pieceFor") answer = payload.queries.map((query) => search.pieceFor(query, payload.pieces));
    else if (op === "matches") answer = search.matches(payload.entries, payload.query);
    else if (op === "barcodeOf") answer = payload.map((text) => search.barcodeOf(text));
    else if (op === "today") answer = today(payload, search);
    else if (op === "scanwords") {
      const { SCAN_FAILED, TYPE_INSTEAD, NO_PAGE, FAILED } = search;
      answer = { SCAN_FAILED, TYPE_INSTEAD, NO_PAGE, FAILED };
    }
    else answer = await wordIndex(op, payload, search);
  }
  process.stdout.write(JSON.stringify(answer));
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack ? error.stack : error) + "\n");
  process.exit(1);
});
