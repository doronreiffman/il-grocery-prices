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
                property; a top-level const or let is not, but one that clashes with an earlier name throws. */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const STATIC = path.join(__dirname, "..", "src", "shopper", "static");
const scan = require(path.join(STATIC, "scan.js"));
const { barcodeOf } = require(path.join(STATIC, "search.js"));   // search.js starts nothing without a document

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

const OPS = {
  together,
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
