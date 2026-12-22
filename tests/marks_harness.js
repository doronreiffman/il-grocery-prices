"use strict";
/* Runs offline/names/marks.js, the marking script of the read's page and the review page (q50), under Node over a page
   given to it, and prints what the page then holds as JSON, for tests/test_names_read.py, as tests/search_harness.js
   does for search.js.

   node tests/marks_harness.js     {dom, storage?, clipboard?, steps?} on stdin, the answer as JSON on stdout

   dom is the page's body, [tag, {attribute: value}, [child, ...]], a child an element or a text. storage is
   {key: value} (the default, {}), "blocked" (reading localStorage throws, as when the browser blocks site data) or
   "full" (getItem answers, setItem throws). clipboard is "works" (the default), "refuses" (writeText rejects) or
   "missing" (no navigator.clipboard, as on a page the browser does not trust). The script runs, then each step:
   ["mark", barcode, name, value]   the row's control of that name set (a tick box by true or false), and its input
                                    event, which rises to the row and past it as in a browser
   ["pair", place, value]           the place-th pair menu (from 0) set, and its input event
   ["copy"]                         the button clicked, and what the click starts waited for

   The answer: {box: the CSV box's value, copied: the clipboard's text (null for none), progress, kept, told: the three
   lines' text, pairs: what each pair menu shows, stored: the storage's {key: value} after}. A throw anywhere in the
   script fails the run (exit 1). */
const fs = require("fs");
const path = require("path");

const SCRIPT = path.join(__dirname, "..", "offline", "names", "marks.js");

// The fake page: only the DOM the script uses. A selector is one compound selector (a tag, #id, [attribute],
// [attribute="value"]), never a combinator; any other throws, so a script that needs more of the DOM fails here.
const PART = /#[\w-]+|\[[\w-]+(?:="[^"]*")?\]/g;

function matcher(selector) {
  const found = /^([a-z0-9]+)?((?:#[\w-]+|\[[\w-]+(?:="[^"]*")?\])*)$/.exec(selector);
  if (!found) throw new Error("the fake page cannot match " + selector);
  const bits = found[2].match(PART) || [];
  return (element) => (!found[1] || element.tag === found[1]) && bits.every((bit) => {
    if (bit[0] === "#") return element.getAttribute("id") === bit.slice(1);
    const [name, value] = bit.slice(1, -1).split("=");
    const held = element.getAttribute(name);
    return value === undefined ? held !== null : held === value.slice(1, -1);
  });
}

class Element {
  constructor(tag, attributes, children) {
    this.tag = tag;
    this.attributes = attributes;
    this.parent = null;
    this.listeners = {};
    this.children = children.map((child) => {
      if (typeof child === "string") return child;
      const element = new Element(...child);
      element.parent = this;
      return element;
    });
    this.held = tag === "select" ? this.options()[0] : this.textContent;   // a menu opens on its first choice
    this.checked = Object.hasOwn(attributes, "checked");
  }

  options() { return this.querySelectorAll("option").map((option) => option.getAttribute("value")); }
  get type() { return this.getAttribute("type") || ""; }
  get value() {
    if (this.tag !== "select" && this.tag !== "textarea") throw new Error("no value on a fake " + this.tag);
    return this.held;
  }
  set value(value) {   // a menu takes only its own choices, and a text box holds every line break as a line feed
    const text = String(value);
    this.held = this.tag === "select" ? (this.options().includes(text) ? text : "") : text.replace(/\r\n?/g, "\n");
  }
  get textContent() { return this.children.map((c) => (c instanceof Element ? c.textContent : c)).join(""); }
  set textContent(text) { this.children = [String(text)]; }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  closest(selector) {
    const matches = matcher(selector);
    let element = this;
    while (element !== null && !matches(element)) element = element.parent;
    return element;
  }

  addEventListener(type, listener) { (this.listeners[type] = this.listeners[type] || []).push(listener); }
  async fire(type) {   // an event rises from the element to each one around it
    for (let element = this; element !== null; element = element.parent) {
      for (const listener of element.listeners[type] || []) await listener({ type, target: this });
    }
  }

  descendants() { return this.children.filter((c) => c instanceof Element).flatMap((c) => [c, ...c.descendants()]); }
  querySelectorAll(selector) { return this.descendants().filter(matcher(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

function storageOf(description, held) {
  if (description === "blocked") throw new Error("SecurityError: the browser blocks site data");
  return {
    getItem: (key) => (Object.hasOwn(held, key) ? held[key] : null),
    setItem: (key, value) => {
      if (description === "full") throw new Error("QuotaExceededError: the storage is full");
      held[key] = String(value);
    },
  };
}

async function main() {
  const { dom, storage = {}, clipboard = "works", steps = [] } = JSON.parse(fs.readFileSync(0, "utf8"));
  const body = new Element(...dom);
  const held = typeof storage === "object" ? { ...storage } : {};
  let copied = null;
  const writeText = async (text) => {
    if (clipboard === "refuses") throw new Error("NotAllowedError: the clipboard is refused");
    copied = text;
  };
  globalThis.document = {
    getElementById: (id) => body.querySelector("#" + id),
    querySelector: (selector) => body.querySelector(selector),
    querySelectorAll: (selector) => body.querySelectorAll(selector),
  };
  Object.defineProperty(globalThis, "localStorage", { configurable: true, get: () => storageOf(storage, held) });
  Object.defineProperty(globalThis, "navigator", {
    configurable: true, value: clipboard === "missing" ? {} : { clipboard: { writeText } },
  });
  require(SCRIPT);
  for (const [kind, ...given] of steps) {
    if (kind === "mark") {
      const [barcode, name, value] = given;
      const control = body.querySelector(`article[data-barcode="${barcode}"]`).querySelector(`[name="${name}"]`);
      if (control.type === "checkbox") control.checked = value;
      else control.value = value;
      await control.fire("input");
    } else if (kind === "pair") {
      const menu = body.querySelectorAll("select[data-pair]")[given[0]];
      menu.value = given[1];
      await menu.fire("input");
    } else if (kind === "copy") {
      await document.getElementById("copy").fire("click");
    } else {
      throw new Error("unknown step " + kind);
    }
  }
  const line = (id) => document.getElementById(id).textContent;
  process.stdout.write(JSON.stringify({
    box: document.getElementById("csv").value, copied, progress: line("progress"), kept: line("kept"),
    told: line("told"), pairs: body.querySelectorAll("select[data-pair]").map((menu) => menu.value), stored: held,
  }));
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack ? error.stack : error) + "\n");
  process.exit(1);
});
