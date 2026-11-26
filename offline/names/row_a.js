"use strict";
/* Row A of the scoring (offline/names/score.py; docs/product-names.md section 8): today's search as a checkout's own
   search.js answers it, through its normalize, pieceFor and matches.

   node offline/names/row_a.js <checkout>/src/shopper/static/search.js

   stdin:  {"files": {key: JSON}, "texts": [text, ...]}, the checkout's pieces as its own search.py built them
   stdout: [[barcode, ...], ...], one list a text, in order: the piece search/pieces.json names for the text, then the
           entries of that piece that match it, in the script's name order, at most 50; none when no piece is named.

   score.py sends only texts of two characters or more after normalising, as the script's search box does. */
const fs = require("fs");
const path = require("path");

const script = require(path.resolve(process.argv[2]));
const { files, texts } = JSON.parse(fs.readFileSync(0, "utf8"));
const listed = files["search/pieces.json"];
const answers = texts.map((text) => {
  const query = script.normalize(text);   // as the script's search box does, before it picks the piece
  const key = script.pieceFor(query, listed);
  if (key === null) return [];
  return script.matches(files["search/" + key + ".json"], query).map((entry) => entry[0]);
});
process.stdout.write(JSON.stringify(answers));
