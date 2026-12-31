/* search.js, the site's one script, loaded on every page (docs/shopper-site.md, Q2 and Call 12; docs/store-first.md,
   "Q2's one script"): search, which finds a product's page from a typed name or barcode, and the store picker, which
   remembers the store type the shopper is in and arranges each page for it. No fact needs it: every price, verdict and
   chart is in the page's HTML, the browse pages reach every product, and the picker's links reach every store type's
   front page. It adds the class `js` to <html>, and only rules under it, or what it hides itself, hide anything.

   What it keeps: one key, `store`, in the browser's local storage, holding the key of the store type picked, one of the
   columns of shopper/columns.py, whose keys and names are the JSON between the two COLUMNS markers below (a test reads
   it back). It is never sent anywhere. Any other value counts as no pick, and where storage is blocked (reading it, or
   its getItem or setItem, throws) the site simply forgets the pick: no error stops the script.

   The picker. The site's root is read from the header's pick link (#pick-link, whose href is <root>index.html#pick), so
   the script works from a page in a folder. With a pick, the header reads "<store type> \u00b7 change" (a middle dot):
   the name links to the store type's front page (store/<key>.html), "change" to the picker (index.html#pick). A store
   type's front page (main[data-store]) sets the pick. The root page (#pick[data-page="root"]) never sends anyone on
   (the owner, 2026-11-16), and "change" is an ordinary link to its picker: with a pick, the script adds a shortcut to
   the store type's front page first on the page, <p class="yours"> right before the headline's block (div.hero),
   "Your store" (YOURS) and the store type's name, and hides the header's store line (the pick link's paragraph),
   leaving it as the build wrote it. A product page (nav.badges: a badge per store type selling it today, each linking
   to that store type's part, section[data-column] with id c-<key>; the row's heading h2.elsewhere, "Elsewhere today",
   hidden in the HTML):
   - with a pick it has a part for: that part shown and the others hidden, the row without the pick's own badge and,
     when another badge is left in it, moved after the part under its heading;
   - with a pick it has no part for: every part hidden, "Not sold at <store type> today" before the heading and the row;
   - with a pick, the heading is shown only over a row with a badge left in it, never over an empty one;
   - with no pick: the row stays first, as the picker, its heading hidden, the first badge's part shown (else the first
     part's).
   Tapping a badge shows its part, and the badge's link then scrolls to it; with no pick yet, the tap also sets the pick
   (the owner's answer of 2026-11-11), and with one, the pick stays as it was (store-first.md, call 6).

   Search, where a search box (#q) is. Every request and link starts from the site's root.

   Names. A query and a name are compared after the same steps as shopper/search.py's `normalize`: lower-case, each
   character through the table below (quotes, geresh and gershayim dropped; the five final letters made plain; tab,
   line break and no-break space made a space), runs of spaces collapsed, the ends trimmed. The table is the one in
   shopper/search.py, as JSON between the two NORMALIZE markers; a test reads it back.

   Pieces. search/pieces.json lists the keys of the index pieces; a key is the hex of the first character's code point
   ("05e9"), or of its first two ("05e9-05de") for a letter split in two levels. A query goes to the piece of its first
   character, or of its first two when the letter is split, so it needs two characters, counted after normalising (a
   typed quote or space does not count), before it is searched. A piece is a list of entries [barcode, title as
   published, normalised title, other normalised names...]; the products whose longest name starts with the query's
   letters are in it, and a query matches an entry when any of its names holds it. At most 50 entries are shown, in
   name order.

   Barcodes. A query of 8 to 14 ASCII digits is a barcode; with its leading zeros stripped it is the page p/<barcode>.html,
   and the script asks for that page with HEAD. Anything but 200 means the site has no page for it (the bucket answers a
   missing page with 403), and the script says so.

   The scan button (docs/barcode-scanner.md), button[data-scan]: under the search box of the root and of each store
   type's front page, with the results box between the two, and on every product page, which has no search box. The
   build writes it hidden; the script shows it and asks for nothing of the scanner before a tap. A tap turns it off and
   opens the scanner, scan.js's scanBarcode(handoff); the first tap adds scan.js's script element to the head, its src
   the button's data-scan as written. A file that does not load counts for nothing, so the next tap asks again; one
   that loads with no scanBarcode, or a scanBarcode that throws, could not start. The handoff is {codeOf, lookup,
   failed, closed}: codeOf is barcodeOf; lookup(code) asks for the code's page as a typed barcode does (pageFor) and
   resolves, never rejecting, to {page} on a 200, {none: NO_PAGE} on any other answer and {unreached: FAILED} with
   none; failed(reason) writes the reason and TYPE_INSTEAD in the results box and focuses the search box, or, on a page
   with none (the results box then added right after the button), links TYPE_INSTEAD to a search, the picked store
   type's front page or else the root's search box, and focuses the button; closed() focuses the button. Both turn it
   back on.

   The word index (docs/product-names.md, section 5), read by every search of a name; shopper/wordindex.py is its
   Python twin, and the tests hold the two together. Every name is walked by code point, and strings are ordered by
   code point, as Python orders them (`<` goes by UTF-16 unit). After today's lookup, a search whose list holds fewer
   than 50 and has a word of two characters reads the manifest (search/w/manifest.json, version 1 only), picks one
   node, reads its file or its parts, and adds the products every word of which starts a token of some name, each
   product once, ranked in eight steps, ties by the normalised title and then the barcode. The second step is for an
   English search alone (inEnglish, asked of the search as typed): a name whose main phrase (mainPhrase), what is left
   of it before a "with", a comma or a bracket and less its amounts and pack words, ends with the words typed, the last
   perhaps in the plural ("lemon" and "lemons", "cherry" and "cherries"), so that "ice cream" opens with vanilla ice
   cream and not with an ice cream scoop (docs/search-order-and-typos.md, change 1). Its words are the JSON between the
   two PHRASE markers below; a test reads it back. When the query's letters
   have no piece, or the list of pieces or the piece cannot be read, the word step runs with none of today's. A word
   file that cannot be read leaves today's list, and when nothing is shown after a request failed, the failure message
   shows. The list is followed by the flagged sentence when only a node's first 50 were stored. A manifest is read
   only when it is an object whose v is 1 (true is not) and whose nodes are an object, a node only when its value is
   three whole numbers, its parts from 0 to its count, and a word file only when it is a list of word entries, each a
   list of strings but for a whole number p in its fourth place, with one name or more: anything else reads as a file
   that cannot be read, as in Python. While today's lookup waits on the network (the list of pieces, or the query's
   piece, not answered yet) and the query has a word of two characters, the word step's first file is asked for at
   once, not after the lookup (q70): as soon as the manifest is in, the search asks for the file the word step reads
   first (firstWordKey: a leaf's file, or part 0), and the word step then reads that request; later parts wait for the
   word step. Once both are in, the lookup ends at once and the word step asks for its own files, so nothing is asked
   for early. A search whose list today holds 50 may ask for that file and read none. An early request still on its
   way when the word step reaches it is shared; one that has failed by then is asked for once more by the word step,
   which judges it as before.

   The model's English name (q50: docs/product-names.md, section 6; the product-names plan's Task 18 and its ruling
   T18-R5). A result whose word entry holds an English name, its third field (the name as the product's page shows it,
   "" for none, and "" in every entry read from today's pieces, which asWordEntry puts in the word layout), shows that
   name under the chain's when every word of the query (of a looser match, every word it matched on; in a close
   spelling's list, every word of the search as read) starts one of its words (tokensOf, startsOne): inside the
   result's link, so the row stays one tap, in the model's span with the name escaped, and nothing after it: the page
   says once, under the search box, that AI translated the names (shopper/pages.py). The span is in the JSON between
   the two ENGLISH markers below; a test holds it to shopper/readings.py's MODEL_SPAN.

   A looser search (docs/looser-search.md), whose words and rules are shopper/looser.py's: partsOf cuts a search into
   the parts a product must hold, each in one of its forms, and the things it must be without (thingsOf), fitsWithout
   says whether a product's names say it is without a thing, and takesNear whether a search may show near matches. Its
   table is the JSON between the two LOOSER
   markers below; a test reads it back. looserFor is what every search of a name shows: the word index's answer when it
   holds something and the search has no "without", else what the looser step makes of the word files of the search's
   cheapest part (rulesFor, both), and when that is nothing found, the list of a close spelling (respeltFor, below) or
   else the near matches (nearOf), the products that hold every part but one. The looser step's files, and every file
   read after them, are read quietly: one that fails never brings the failure message. One of the looser step's that
   fails leaves the word index's answer, of which a "without" search keeps the products whose names, as shown, say they
   are without the thing. So it does when the index keeps only the first 50 of what its cheapest part is read from.
   The page says TYPO_LINE above a close spelling's list, NEAR_LINE above near matches, and CAUTION last under any list
   of a "without" search. A product the looser step brought shows its English name when that holds every word the
   product matched on (looserFor's matched), any other when it holds every word typed or, in a close spelling's list,
   every word of the search as read.

   One letter off (docs/search-order-and-typos.md, change 2; the rules are in shopper/looser.py's docstring, under that
   name). A search that finds nothing, and names nothing to be without, may hold one misspelt word: of four letters or
   more, letters only, no unit of a size, and the start of no word listed. search/w/spell/<hex>.json lists the words of
   one first letter, each with the count of products that hold it. respeltFor reads the lists of the search's long words
   and runs the search again with each close spelling in the word's place (oneOff: a word one letter away), the
   commonest first and three at most: the first that shows a product is the answer, its respelt the search as read.
   Never toward a thing to avoid: no list is read for a search that may not show near matches (takesNear) or has a
   "without" half typed (isHalfWithout) or a word of the table's without_else ("minus"), and no spelling is tried when
   any close one, past the third too, would make it such a search: "vegn" may be "vegan", so it is read as no other
   word. Nor is a word one letter off one of the table's that takesNear refuses a search by (REFUSED), held by a name
   that day or not: "halla" may be "halal". Nor is a misspelt "without" read as another word (isNearlyWithout, by which
   "fred" may be "free"), since the food beside it may be the one to avoid: "corn fere" never shows a corn named
   "Ferre". looserFor tries none unless it is given todayOf, today's own list for another text, which the page reads as
   it reads today's list for the search typed.

   One request per piece, once: answers are kept, and a failed request is dropped from the keep so the next key asks
   again. The search box's first focus asks for search/pieces.json and the manifest, before a key is typed (q70). An
   answer that arrives after the query changed is not shown. Results are written as text the script has escaped; they
   go in a box it adds right before the scan button, under the search box and its small print. A search that finds
   nothing offers the browse pages where the page links them, which the root does not (NOTHING_AT_ROOT). It exports
   normalize, pieceFor, matches, barcodeOf and pageFor, the scanner's lines SCAN_FAILED, TYPE_INSTEAD, NO_PAGE and
   FAILED, the word index's tokensOf, asWordEntry, mainPhrase, stepOf, pickNode, wordsFor and firstWordKey, the looser
   search's partsOf, fitsWithout, takesNear, looserFor, oneOff, isHalfWithout and isNearlyWithout, and the picker's
   NAMES, PICK_KEY and functions, when `module` exists, for tests/search_harness.js. */
"use strict";

const NORMALIZE = /*NORMALIZE*/{
  "'": "", "\"": "", "\u05f3": "", "\u05f4": "",
  "\u05da": "\u05db", "\u05dd": "\u05de", "\u05df": "\u05e0", "\u05e3": "\u05e4", "\u05e5": "\u05e6",
  "\t": " ", "\n": " ", "\r": " ", "\u00a0": " "
}/*NORMALIZE*/;
const MAX_SHOWN = 50;
const NO_PAGE = "This site has no page for that barcode.";
const NOTHING = "Nothing found. Try fewer letters, or browse by first letter.";
const NOTHING_AT_ROOT = "Nothing found. Try fewer letters.";   // the root links no browse page
const FAILED = "Could not reach the site just now. Try again.";
const SCAN_FAILED = "The scanner could not start.";
const TYPE_INSTEAD = "Type the numbers under the barcode instead.";

const NAMES = /*COLUMNS*/[
  ["carrefour-city", "Carrefour City"], ["carrefour-market", "Carrefour Market"], ["osherad", "Osher Ad"],
  ["ramilevy", "Rami Levy"], ["shufersal-deal", "Shufersal Deal"], ["shufersal-express", "Shufersal Express"],
  ["shufersal-sheli", "Shufersal Sheli"], ["shufersal-universe", "Shufersal Universe"], ["yochananof", "Yochananof"]
]/*COLUMNS*/;
const PICK_KEY = "store";
const PICKER = "index.html#pick";   // the picker, from the site's root
const ROOT_SEARCH = "index.html#q";   // the root's search box, from the site's root
const CHANGE = "change";
const YOURS = "Your store";          // the root's shortcut to the picked store type, before its name
const ENGLISH = /*ENGLISH*/{
  "span": "<span class=\"by-ai\" lang=\"en\">{}</span>"
}/*ENGLISH*/;
const PHRASE = /*PHRASE*/{
  "joining": ["in", "with", "for", "of", "from", "on", "by", "without", "no"],
  "pack": [
    "g", "gr", "kg", "ml", "l", "liter", "liters", "litre", "litres", "cm", "mm", "m", "meter", "meters", "metre",
    "metres", "pack", "packs", "multipack", "units", "unit", "pieces", "pcs", "x", "no."
  ],
  "es": ["s", "x", "z", "ch", "sh", "o"]
}/*PHRASE*/;   // what ends a main phrase, and the endings of a word whose plural is in "es": wordindex.py's PHRASE
const LOOSER = /*LOOSER*/{
  "small": ["\u05e9\u05dc", "\u05e2\u05de"],
  "attached": ["\u05d1", "\u05d5", "\u05dc", "\u05de"],
  "before": {
    "he": [
      "\u05d1\u05dc\u05d9", "\u05dc\u05dc\u05d0", "\u05d1\u05dc\u05d0", "\u05e0\u05d8\u05d5\u05dc",
      "\u05e0\u05d8\u05d5\u05dc\u05ea", "\u05e0\u05d8\u05d5\u05dc\u05d9", "\u05e0\u05d8\u05d5\u05dc\u05d5\u05ea",
      "\u05e0\u05d8\u05d5\u05dc\u05d4", "\u05e0\u05d8\u05d5\u05dc\u05d9\u05de", "\u05d5\u05d1\u05dc\u05d9",
      "\u05d5\u05dc\u05dc\u05d0", "\u05d5\u05d1\u05dc\u05d0", "\u05d5\u05e0\u05d8\u05d5\u05dc",
      "\u05d5\u05e0\u05d8\u05d5\u05dc\u05ea", "\u05d5\u05e0\u05d8\u05d5\u05dc\u05d9",
      "\u05d5\u05e0\u05d8\u05d5\u05dc\u05d5\u05ea", "\u05d5\u05e0\u05d8\u05d5\u05dc\u05d4",
      "\u05d5\u05e0\u05d8\u05d5\u05dc\u05d9\u05de"
    ],
    "en": ["no", "without"]
  },
  "there_is_no": ["\u05d0\u05d9\u05e0", "\u05d5\u05d0\u05d9\u05e0"],
  "inside": ["\u05d1\u05d5", "\u05d1\u05d4", "\u05d1\u05d4\u05de"],
  "named_in": [
    "\u05d0\u05d5\u05dc \u05d0\u05d9\u05e0", "\u05e7\u05dc\u05d9\u05e7 \u05d0\u05d9\u05e0",
    "\u05d1\u05d9\u05dc\u05d3 \u05d0\u05d9\u05e0"
  ],
  "without_else": [
    "minus", "\u05de\u05d9\u05e0\u05d5\u05e1", "\u05d4\u05d9\u05e2\u05d3\u05e8", "\u05de\u05e9\u05d5\u05dc\u05dc",
    "\u05de\u05e9\u05d5\u05dc\u05dc\u05ea", "\u05de\u05e9\u05d5\u05dc\u05dc\u05d9", "\u05d1\u05dc\u05e2\u05d3\u05d9",
    "\u05d7\u05e1\u05e8\u05d9\u05de"
  ],
  "said": {"he": ["\u05dc\u05dc\u05ea", "\u05dc\u05ea"], "en": ["non"]},
  "added": [
    "\u05ea\u05d5\u05e1\u05e4\u05ea", "\u05ea\u05d5\u05e1\u05e4", "\u05ea\u05d5\u05e1", "\u05ea\u05d5", "\u05ea",
    "added"
  ],
  "also": ["\u05d0\u05d5", "and", "or", "nor"],
  "marks": [",", "/", "+", "&", ";"],
  "pauses": [",", ";"],
  "free_otherwise": ["range", "from", "of"],
  "low": [
    "\u05d3\u05dc", "\u05d3\u05dc\u05ea", "\u05de\u05d5\u05e4\u05d7\u05ea", "\u05de\u05d5\u05e4\u05d7\u05ea\u05ea",
    "\u05de\u05d5\u05e4\u05d7\u05ea\u05d9", "low", "reduced"
  ],
  "units": {
    "kg": [
      "\u05e7\u05d9\u05dc\u05d5", "\u05e7\u05d9\u05dc\u05d5\u05d2\u05e8\u05de", "\u05e7\u05d2", "kilo", "kilos", "kg"
    ],
    "l": [
      "\u05dc\u05d9\u05d8\u05e8", "\u05dc\u05d9\u05d8\u05e8\u05d9\u05de", "\u05dc", "liter", "liters", "litre",
      "litres", "l"
    ],
    "g": ["\u05d2\u05e8\u05de", "\u05d2\u05e8", "\u05d2", "gram", "grams", "g"],
    "ml": ["\u05de\u05d9\u05dc\u05d9\u05dc\u05d9\u05d8\u05e8", "\u05de\u05dc", "ml"]
  },
  "alone": [
    "\u05e7\u05d9\u05dc\u05d5", "\u05e7\u05d9\u05dc\u05d5\u05d2\u05e8\u05de", "\u05dc\u05d9\u05d8\u05e8", "kilo",
    "liter", "litre"
  ],
  "fractions": {"0.5": ["\u05d7\u05e6\u05d9", "half"], "0.25": ["\u05e8\u05d1\u05e2", "quarter"]},
  "half_more": "\u05d5\u05d7\u05e6\u05d9",
  "vav": "\u05d5",
  "lamed": "\u05dc",
  "mem": "\u05de",
  "things": [
    {"starts": ["\u05d2\u05dc\u05d5\u05d8\u05e0", "gluten"], "short": ["\u05dc\u05dc\u05d2", "\u05dc\u05d2"]},
    {
      "starts": ["\u05e1\u05d5\u05db\u05e8", "sugar"],
      "short": [
        "\u05dc\u05dc\u05e1", "\u05dc\u05dc\u05ea\u05e1", "\u05dc\u05dc\u05ea\u05e1\u05db", "\u05dc\u05e1",
        "\u05dc\u05ea\u05e1", "\u05d6\u05d9\u05e8\u05d5", "zero", "unsweetened"
      ],
      "carried": true
    },
    {
      "starts": ["\u05de\u05dc\u05d7", "salt"],
      "short": ["\u05dc\u05dc\u05ea\u05de", "\u05dc\u05dc\u05de", "unsalted"],
      "carried": true
    },
    {"starts": ["\u05dc\u05e7\u05d8\u05d5\u05d6", "\u05dc\u05e7\u05d8\u05d6", "lactose"], "short": []},
    {"starts": ["\u05d7\u05dc\u05d1", "milk", "dairy"], "short": []},
    {"starts": ["\u05d1\u05d5\u05d8\u05e0", "peanut"], "short": []},
    {"starts": ["\u05d0\u05d2\u05d5\u05d6", "nut"], "short": []},
    {"starts": ["\u05d1\u05d9\u05e6", "egg"], "short": []},
    {"starts": ["\u05e1\u05d5\u05d9\u05d4", "soy"], "short": []},
    {"starts": ["\u05e9\u05d5\u05de\u05e0", "fat"], "short": []},
    {"starts": ["\u05e7\u05e4\u05d0\u05d9\u05e0", "caffeine"], "short": ["decaf"]},
    {"starts": ["\u05d0\u05dc\u05db\u05d5\u05d4\u05d5\u05dc", "alcohol"], "short": []}
  ],
  "others": [
    "\u05e1\u05d5\u05db\u05e8\u05dc\u05d5\u05d6", "\u05e1\u05d5\u05db\u05e8\u05d6\u05d9\u05ea",
    "\u05e1\u05d5\u05db\u05e8\u05d9\u05d4", "\u05e1\u05d5\u05db\u05e8\u05d9\u05d5",
    "\u05e1\u05d5\u05db\u05e8\u05d9\u05d9", "\u05e1\u05d5\u05db\u05e8\u05d9\u05ea", "\u05d7\u05dc\u05d1\u05d5\u05e0",
    "\u05d7\u05dc\u05d1\u05d4", "eggplant", "nutmeg"
  ],
  "diet": [
    "\u05dc\u05dc", "\u05d8\u05d1\u05e2\u05d5\u05e0", "\u05d8\u05d9\u05d1\u05e2\u05d5\u05e0",
    "\u05e6\u05de\u05d7\u05d5\u05e0", "\u05e6\u05de\u05d7\u05d9", "\u05db\u05e9\u05e8", "\u05e4\u05e1\u05d7",
    "\u05d7\u05dc\u05d0\u05dc", "\u05e4\u05e8\u05d5\u05d5", "\u05e4\u05e8\u05d5\u05d4",
    "\u05e4\u05d0\u05e8\u05d5\u05d5", "\u05e6\u05dc\u05d9\u05d0\u05e7", "\u05e8\u05d2\u05d9\u05e9",
    "\u05d2\u05dc\u05d5\u05d8\u05e0", "vegan", "vegetarian", "veggie", "plant", "kosher", "passover", "halal",
    "parve", "pareve", "gluten", "celiac", "coeliac", "sensitiv", "intoleran", "diabet", "\u05db\u05e9\u05dc\u05e4",
    "pesach", "\u05d5\u05d9\u05d2\u05e0", "\u05d5\u05d9\u05d2\u05d0\u05e0", "keto", "\u05e7\u05d8\u05d5\u05d2",
    "diet", "\u05d3\u05d9\u05d0\u05d8", "non", "low", "\u05de\u05d5\u05e4\u05d7\u05ea",
    "\u05d3\u05d9\u05d9\u05d0\u05d8", "\u05d3\u05d9\u05d9\u05d8", "\u05e6\u05d9\u05de\u05d7\u05d5\u05e0",
    "\u05e6\u05d9\u05de\u05d7\u05d9"
  ],
  "diet_things": [
    "\u05e9\u05d5\u05de\u05e9\u05d5\u05de", "\u05e9\u05e7\u05d3", "\u05dc\u05d5\u05d6", "\u05e7\u05e9\u05d9\u05d5",
    "\u05e4\u05d9\u05e1\u05d8\u05d5\u05e7", "\u05e4\u05e7\u05d0\u05e0", "\u05de\u05e7\u05d3\u05de\u05d9",
    "\u05e7\u05d5\u05e7\u05d5\u05e1", "\u05d7\u05d9\u05d8\u05d4", "\u05d7\u05d9\u05d8\u05d9\u05de",
    "\u05db\u05d5\u05e1\u05de", "\u05e9\u05d9\u05e4\u05d5\u05e0", "\u05e9\u05e2\u05d5\u05e8\u05d4",
    "\u05e9\u05d9\u05d1\u05d5\u05dc\u05ea", "\u05d3\u05d2\u05d9\u05de", "\u05d7\u05e8\u05d3\u05dc",
    "\u05d8\u05d7\u05d9\u05e0", "\u05e1\u05dc\u05e8\u05d9", "\u05ea\u05d5\u05e8\u05de\u05d5\u05e1",
    "\u05e9\u05e8\u05d9\u05de\u05e4\u05e1", "\u05e1\u05e8\u05d8\u05e0", "\u05d7\u05e1\u05d9\u05dc\u05d5\u05e0",
    "\u05e6\u05d3\u05e4", "\u05e1\u05d5\u05dc\u05e4\u05d9\u05d8", "\u05d2\u05d5\u05e4\u05e8\u05d9\u05ea", "sesame",
    "almond", "hazelnut", "cashew", "walnut", "pistachio", "pecan", "macadamia", "coconut", "wheat", "spelt", "rye",
    "barley", "oat", "fish", "mustard", "tahini", "celery", "lupin", "shrimp", "prawn", "crab", "lobster",
    "shellfish", "sulphite", "sulfite",
    "\u05d1\u05d8\u05e0\u05d9\u05de", "\u05e9\u05de\u05e9\u05d5\u05de", "\u05e9\u05d5\u05de\u05e9\u05de",
    "\u05e9\u05d1\u05d5\u05dc\u05ea", "\u05d2\u05d5\u05dc\u05d8\u05e0", "\u05e4\u05d0\u05e7\u05e0",
    "\u05db\u05e1\u05de\u05d9\u05e0", "\u05e7\u05d5\u05e7\u05e1", "\u05d7\u05d9\u05d8\u05ea", "shugar", "tahina"
  ],
  "things_whole": ["\u05d3\u05d2"],
  "spelled_whole": [
    "\u05d3\u05d2\u05d9", "\u05e4\u05e1\u05d8\u05d5\u05e7", "\u05e4\u05e1\u05d8\u05d5\u05e7\u05d9",
    "\u05e4\u05e1\u05d8\u05d5\u05e7\u05d9\u05de", "\u05d0\u05d2\u05d6", "\u05d0\u05d2\u05d6\u05d9",
    "\u05d0\u05d2\u05d6\u05d9\u05de", "\u05d1\u05e6\u05d9\u05de", "\u05e7\u05d5\u05e1\u05de\u05d9\u05e0",
    "\u05e7\u05d5\u05e4\u05d0\u05d9\u05e0"
  ],
  "second_things": [
    "\u05d7\u05de\u05d0\u05d4", "\u05d7\u05de\u05d0\u05ea", "\u05d2\u05d1\u05d9\u05e0", "\u05e9\u05de\u05e0\u05ea",
    "\u05e9\u05de\u05e0\u05d9\u05ea", "\u05d9\u05d5\u05d2\u05d5\u05e8", "\u05d9\u05d5\u05d2\u05e8\u05d8", "butter",
    "chees", "cream", "yogur", "yoghur"
  ],
  "diet_inside": ["free", "allerg", "\u05d0\u05dc\u05e8\u05d2"],
  "diet_words": [
    "not", "\u05d7\u05e1\u05e8", "\u05d7\u05e1\u05e8\u05d9", "\u05d7\u05e1\u05e8\u05ea", "gf", "\u05d3\u05dc\u05d9",
    "\u05d3\u05dc\u05d5\u05ea", "\u05e7\u05d8\u05d5", "\u05e0\u05e7\u05d9", "\u05e0\u05e7\u05d9\u05d9\u05d4",
    "\u05e0\u05e7\u05d9\u05d5\u05ea", "\u05e0\u05e7\u05d9\u05d9\u05de", "\u05e4\u05d7\u05d5\u05ea",
    "\u05de\u05d4\u05d3\u05e8\u05d9\u05e0", "\u05d1\u05d3\u05e6", "\u05e7\u05d9\u05d8\u05d5"
  ],
  "diet_typed": [
    "\u05dc\u05d0", "\u05d5\u05dc\u05d0", "\u05e9\u05dc\u05d0", "\u05d0\u05d9\u05e0", "\u05d5\u05d0\u05d9\u05e0",
    "\u05e9\u05d0\u05d9\u05e0", "\u05d0\u05d9\u05e0\u05d5", "\u05d0\u05d9\u05e0\u05d4", "\u05d0\u05d9\u05e0\u05de",
    "\u05d0\u05d9\u05e0\u05e0", "\u05e9\u05d0\u05d9\u05e0\u05d5", "\u05e9\u05d0\u05d9\u05e0\u05d4",
    "\u05e9\u05d0\u05d9\u05e0\u05de", "\u05e9\u05d0\u05d9\u05e0\u05e0", "\u05d1\u05dc\u05d2", "\u05d1\u05dc\u05e1",
    "\u05d0\u05e4\u05e1", "safe", "veg"
  ],
  "diet_whole": ["w/o", "0", "0%", "0.0", "0.0%"],
  "diet_attached": ["\u05d5", "\u05d4", "\u05dc", "\u05d1", "\u05e9", "\u05de", "\u05db"]
}/*LOOSER*/;   // the words of a looser search: shopper/looser.py's WORDS

// search

function normalize(text) {
  let mapped = "";
  for (const char of String(text).toLowerCase()) {
    const to = NORMALIZE[char];
    mapped += to === undefined ? char : to;
  }
  return mapped.split(" ").filter(Boolean).join(" ");
}

function hex(char) {
  return char.codePointAt(0).toString(16).padStart(4, "0");
}

function pieceFor(query, pieces) {
  const letters = Array.from(normalize(query));
  if (letters.length === 0) return null;
  const whole = hex(letters[0]);
  if (pieces.includes(whole)) return whole;
  if (letters.length > 1 && pieces.includes(whole + "-" + hex(letters[1]))) return whole + "-" + hex(letters[1]);
  return null;
}

function byName(a, b) {
  if (a[2] !== b[2]) return a[2] < b[2] ? -1 : 1;
  return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0;
}

function matches(entries, query) {
  const wanted = normalize(query);
  if (wanted === "") return [];
  return entries
    .filter((entry) => entry.slice(2).some((name) => name.includes(wanted)))
    .sort(byName)
    .slice(0, MAX_SHOWN);
}

function barcodeOf(query) {
  const typed = String(query).trim();
  if (!/^[0-9]{8,14}$/.test(typed)) return null;
  return typed.replace(/^0+/, "") || null;
}

function pageFor(root, code) {   // whether the site has the barcode's page: a 200; rejects when there is no answer
  return fetch(root + "p/" + code + ".html", { method: "HEAD" }).then((response) => response.status === 200);
}

// the word index

const WORD_MANIFEST = "search/w/manifest.json";
const WORD_VERSION = 1;                      // the manifest's "v": any other is not read
const WORD_TOP = 50;                         // what a part-typed start stores
const AMOUNT = /^[0-9.,/%x*-]+[a-z]*$/;      // an amount in a name or a search: "82.5%", "6x330ml", "xl"
const IES = /^[a-z]{2,}ies$/;                // a word that has a "y" form
const KINDS = ["leaf", "whole", "start"];    // pickNode's preference, first to last
const FLAGGED = "There may be more matches. Type more letters to find them.";   // a flagged list of 1 to 49
const FLAGGED_FULL = "Showing the first " + MAX_SHOWN + ". There may be more: type more of the name to narrow them.";
const FLAGGED_NONE = "Nothing found yet. Type more of the name to find matches.";
const NEAR_LINE = "Nothing has all of those words. These have all but one.";      // above near matches
const TYPO_LINE = "Nothing found. Closest matches:";      // above a close spelling's list
const CAUTION = "Going by product names, some written by AI. Check the label.";   // last, under a "without" list

function textOrder(a, b) {   // -1, 0 or 1: two strings in Python's order, by code point
  let i = 0;
  while (i < a.length && i < b.length) {
    const x = a.codePointAt(i);
    const y = b.codePointAt(i);
    if (x !== y) return x < y ? -1 : 1;
    i += x > 0xffff ? 2 : 1;
  }
  return Math.sign(a.length - b.length);
}

function yForm(word) {   // a word in "ies" in its "y" form, "strawberries" as "strawberry"; any other word as it is
  return IES.test(word) ? word.slice(0, -3) + "y" : word;
}

// Each space-separated word of a normalised name, and each run in it of letters and digits; then the "y" forms of those
// in "ies", so that "strawberry" finds strawberries.
function tokensOf(name) {
  const found = new Set();
  for (const word of name.split(" ")) {
    if (word === "") continue;
    found.add(word);
    for (const run of word.match(/[\p{L}\p{N}]+/gu) || []) found.add(run);
  }
  for (const token of Array.from(found)) found.add(yForm(token));
  return Array.from(found);
}

function asWordEntry(today) {   // today's [barcode, title, normalised title, other names...], every name published
  return [today[0], today[1], "", today.length - 2, ...today.slice(2)];
}

function startsOne(word, tokens) {
  return tokens.some((token) => token.startsWith(word));
}

function inEnglish(query) {   // whether a normalised search is an English one: a Latin letter and no Hebrew one
  return /[a-z]/.test(query) && !/[\u05d0-\u05ea]/.test(query);
}

function trimmed(words) {   // the words less the pack words and amounts at their end, one after another
  let end = words.length;
  while (end > 0 && (PHRASE.pack.includes(words[end - 1]) || AMOUNT.test(words[end - 1]))) end -= 1;
  return words.slice(0, end);
}

function mainPhrase(name) {   // the words of a normalised name that say what the thing is
  const kept = [];
  for (const [place, word] of name.split(" ").entries()) {
    if ((place > 0 && PHRASE.joining.includes(word)) || word.startsWith("(")) break;
    if (word.endsWith(",")) {
      if (word !== ",") kept.push(word.slice(0, -1));
      break;
    }
    kept.push(word);
  }
  return trimmed(kept);
}

// What the words a product is ranked by ask of a name: its main phrase to end with the words left, the last of them in
// the plural or not (ends; each starts with start), and the pack words and amounts set aside to stand in it too. Null
// when the search as typed is no English one, or when no word is left.
function askedOf(words, english) {
  const left = english ? trimmed(words) : [];
  if (left.length === 0) return null;
  const text = left.join(" ");
  const last = left[left.length - 1];
  const inIes = yForm(last.slice(0, -1) + "ies") === last;   // "cherry", the "y" form of "cherries"
  const start = inIes ? text.slice(0, -1) : text;
  const ends = [text, text + "s"];
  if (PHRASE.es.some((ending) => text.endsWith(ending))) ends.push(text + "es");
  if (inIes) ends.push(start + "ies");
  return { left, ends, start, aside: words.slice(left.length) };
}

function wordsBefore(name, { left, ends, start, aside }) {   // the words of its main phrase before those left, or null
  if (!name.includes(start)) return null;   // a main phrase is a run of the name's words: most names need no more
  const phrase = mainPhrase(name);
  const before = phrase.length - left.length;
  if (before < 0 || !ends.includes(phrase.slice(before).join(" "))) return null;
  const held = name.split(" ");
  return aside.every((word) => held.includes(word) || held.includes(word + ",")) ? before : null;
}

// [the first step, 1 to 8, that fits; in step 2 the words before those asked for, else 0; 1 when only a model's name
// fits it]
function stepIn(query, words, entry, asked) {
  const names = entry.slice(4);
  const published = entry[3];
  const equal = names.indexOf(query);
  if (equal !== -1) return [1, 0, equal >= published ? 1 : 0];
  if (asked !== null) {
    const fitting = names.map((name, i) => [wordsBefore(name, asked), i >= published ? 1 : 0])
      .filter(([before]) => before !== null)
      .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (fitting.length > 0) return [2, ...fitting[0]];
  }
  const tokens = names.map(tokensOf);
  const fits = [
    (name, i) => i === 0 && name.startsWith(query),
    (name, i) => i > 0 && name.startsWith(query),
    (name, i) => words.every((word) => tokens[i].includes(word)),
    (name, i) => words.every((word) => startsOne(word, tokens[i])),
  ];
  for (let step = 0; step < fits.length; step++) {
    const first = names.findIndex(fits[step]);
    if (first !== -1) return [step + 3, 0, first >= published ? 1 : 0];
  }
  const firsts = words.map((word) => tokens.findIndex((held) => startsOne(word, held)));
  if (!firsts.includes(-1)) return [7, 0, Math.max(...firsts) >= published ? 1 : 0];
  return [8, 0, names.slice(0, published).some((name) => name.includes(query)) ? 0 : 1];
}

function stepOf(query, entry) {
  const wanted = normalize(query);
  const words = wanted.split(" ");
  return stepIn(wanted, words, entry, askedOf(words, inEnglish(wanted)));
}

function inOrder(stepped) {   // each [its step, the entry]: by step, then the normalised title, then the barcode
  return stepped
    .sort(([a, x], [b, y]) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2] ||
      textOrder(x[4], y[4]) || textOrder(x[0], y[0]))
    .map(([, entry]) => entry);
}

function ranked(query, words, asked, entries) {
  return inOrder(entries.map((entry) => [stepIn(query, words, entry, asked), entry]));
}

function holdsWords(words, entry) {   // every word starts a token of some name
  const tokens = entry.slice(4).map(tokensOf);
  return words.every((word) => tokens.some((held) => startsOne(word, held)));
}

function isNode(value) {   // a manifest's node: [count, parts, whole], whole numbers, parts from 0 to count
  return Array.isArray(value) && value.length === 3 && value.every(Number.isInteger) &&
    value[1] >= 0 && value[1] <= value[0];
}

function isWordEntry(value) {   // a list of strings but for a whole number p in its fourth place, with one name or more
  return Array.isArray(value) && value.length > 4 && Number.isInteger(value[3]) &&
    value.every((field, place) => place === 3 || typeof field === "string");
}

function nodeKey(prefix, part) {
  return "search/w/" + Array.from(prefix, hex).join("-") + (part === undefined ? "" : "." + part) + ".json";
}

function pickNode(manifest, words) {   // the node whose files a search reads, or null
  const nodes = manifest.nodes;
  if (typeof nodes !== "object" || nodes === null || Array.isArray(nodes)) return null;   // no nodes to walk
  const found = [];
  for (const word of words) {
    const letters = Array.from(word);
    for (let end = 2; end <= letters.length; end++) {
      const prefix = letters.slice(0, end).join("");
      const node = nodes[prefix];   // missing, inherited (never a list) or of another shape: read as no token
      if (!isNode(node)) return null;
      const [count, parts, whole] = node;
      if (parts === 0) {
        found.push({ kind: "leaf", prefix, count, parts });
        break;
      }
      if (end === letters.length) found.push({ kind: whole ? "whole" : "start", prefix, count, parts });
    }
  }
  if (found.length === 0) return null;
  const length = (node) => Array.from(node.prefix).length;
  return found.reduce((best, node) => (KINDS.indexOf(node.kind) - KINDS.indexOf(best.kind) || node.count - best.count ||
    length(node) - length(best) || textOrder(node.prefix, best.prefix)) < 0 ? node : best);
}

function hasWordOfTwo(words) {   // some word of two characters or more: the word index files none shorter
  return words.some((word) => Array.from(word).length >= 2);
}

function nodeFor(manifest, words) {   // the node a search of the words reads, or null: a manifest not read, or no node
  if (manifest === null || typeof manifest !== "object" || manifest.v !== WORD_VERSION) return null;
  return pickNode(manifest, words);
}

function nodeKeys(node) {   // the files a node's search reads, in order: a leaf's one, or its parts
  return node.kind === "leaf" ? [nodeKey(node.prefix)]
    : Array.from({ length: node.parts }, (_, part) => nodeKey(node.prefix, part));
}

function firstWordKey(manifest, query) {   // the word file wordsFor reads first, known before today's list, or null
  const node = nodeFor(manifest, normalize(query).split(" "));   // a word of one character walks nothing (pickNode)
  return node === null ? null : nodeKeys(node)[0];
}

async function wordsFor(get, query, today) {   // today's list and the word index's best matches, ranked
  const wanted = normalize(query);
  const words = wanted.split(" ");
  const asked = askedOf(words, inEnglish(wanted));
  const read = [];
  async function load(key) {   // the key's JSON, or null when it cannot be read
    read.push(key);
    try {
      return await get(key);
    } catch (error) {
      return null;
    }
  }
  const todays = () => ({ shown: ranked(wanted, words, asked, today.map(asWordEntry)), flagged: false, read });
  if (today.length >= MAX_SHOWN || !hasWordOfTwo(words)) return todays();
  const node = nodeFor(await load(WORD_MANIFEST), words);
  if (node === null) return todays();
  const room = MAX_SHOWN - today.length;
  const known = new Set(today.map((entry) => entry[0]));
  const held = new Map();
  let added = [];
  for (const key of nodeKeys(node)) {
    const part = await load(key);
    if (!Array.isArray(part)) return todays();
    if (!part.every(isWordEntry)) return todays();   // an entry of another shape: the file reads as missing
    for (const entry of part) {
      if (held.has(entry[0])) continue;   // once, though files from two builds both hold it
      held.set(entry[0], entry);
      if (!known.has(entry[0]) && holdsWords(words, entry)) added.push(entry);
    }
    if (words.length === 1 && added.length >= room) break;
  }
  added = ranked(wanted, words, asked, added).slice(0, room);
  const shown = today.map((entry) => held.get(entry[0]) || asWordEntry(entry));
  const flagged = node.kind === "start" && words.length > 1 && node.count > WORD_TOP;
  return { shown: ranked(wanted, words, asked, shown.concat(added)).slice(0, MAX_SHOWN), flagged, read };
}

// a looser search: its parts, who may say "without", and what it shows (shopper/looser.py's twin, rule by rule)

const BEFORE = LOOSER.before.he.concat(LOOSER.before.en);
const WITHOUT = BEFORE.concat(LOOSER.there_is_no);   // in a search
const CUT = LOOSER.before.he.concat(LOOSER.said.he);   // after which a name may be cut in the thing
const SAID = BEFORE.concat(LOOSER.said.he, LOOSER.said.en);
const SHORT = LOOSER.things.flatMap((row) => row.short);
const SHORT_LAMED = SHORT.filter((word) => word.startsWith(LOOSER.lamed));
const AS_TYPED = SHORT.concat(LOOSER.said.he, LOOSER.diet_typed);   // stop near matches as typed
const AVOIDED = LOOSER.things.flatMap((row) => row.starts).concat(LOOSER.diet_things);   // no near match for these
const LISTED = AVOIDED.concat(LOOSER.second_things);   // what a list rules out
const WHOLE = LOOSER.things_whole.concat(LOOSER.spelled_whole);   // and these, by the whole word alone
const EITHER = LOOSER.also.filter((word) => word !== "and");   // "or": what stands beside it is ruled out
const MARK = new RegExp("[" + LOOSER.marks.join("") + "]");
const APART = new RegExp("(" + MARK.source + ")");   // as MARK, to split by and keep the marks
const DIET = LOOSER.diet.concat(LOOSER.diet_inside);
const HALVES = Object.values(LOOSER.fractions).flat().concat(LOOSER.half_more);   // before a lamed: a litre
const NOT_NEAR = BEFORE.concat(LOOSER.low, LOOSER.diet_words);
const SMALLER = { kg: "g", l: "ml" };   // what less than one kilo or litre is written in
const ATTACHED_FROM = 4;   // the characters a word needs for its first letter to come off
const START_FROM = 4;      // the characters a half-typed thing, or word of a diet, needs to be known
const LEFT_ENOUGH = 3;     // the letters of the thing a cut name needs to say it alone
const LAST_ENOUGH = 3;     // the letters a short form needs to say it as a name's last run
const NEAR = 10;           // the near matches shown, at most
const NEAR_PARTS = 3;      // the parts a search needs to have any
const SPELL_FROM = 4;      // the letters a typed word needs to be read as another: wordindex.py's SPELL_FROM
const WRONG_FROM = 5;      // the letters a typed word needs for one wrong letter in it to be forgiven
const SPELL_TRIES = 3;     // the close spellings a search is run again with, at most
const RUN_ON_FROM = 3;     // the letters a "before" word needs to be known with the next word run on to it
const FREE = "-free";
const HALF_FREE = "fre";   // as a search's last word
const REFUSED = DIET.concat(AVOIDED, WHOLE, NOT_NEAR)   // which respeltFor knows misspelt
  .filter((word) => lengthOf(word) >= SPELL_FROM);

function lengthOf(text) {   // in code points, as Python counts
  return Array.from(text).length;
}

function unitOf(word) {   // "kg", "l", "g" or "ml", or undefined
  return Object.keys(LOOSER.units).find((unit) => LOOSER.units[unit].includes(word));
}

function thousandths(amount) {   // "1.5" as 1500: amounts are worked in whole thousandths, never in parts of one
  const [whole, part = ""] = amount.split(".");
  return Number(whole) * 1000 + Number(part.padEnd(3, "0"));
}

function sizeAt(words, at) {   // [how many words from `at` make a size, the size word the index files], or null
  const word = words[at];
  const after = words[at + 1] ?? "";
  const typed = /^([0-9]{1,5}(?:\.[0-9]{1,3})?)(.*)$/.exec(word);
  const fraction = Object.keys(LOOSER.fractions).find((amount) => LOOSER.fractions[amount].includes(word));
  let amount = 1000;
  let unit;
  let used = 1;
  if (typed !== null) {
    amount = thousandths(typed[1]);
    unit = unitOf(typed[2] || after);
    if (typed[2] === "") used = 2;
  } else if (fraction !== undefined && SMALLER[unitOf(after)] !== undefined) {
    amount = thousandths(fraction);
    unit = unitOf(after);
    used = 2;
  } else if (LOOSER.alone.includes(word)) {
    unit = unitOf(word);
  }
  if (unit === undefined) return null;
  if (SMALLER[unit] !== undefined) {
    if (fraction === undefined && words[at + used] === LOOSER.half_more) {
      amount += 500;
      used += 1;
    }
    if (amount < 1000) return [used, amount + SMALLER[unit]];   // thousandths of a kilo are grams
  }
  return [used, amount / 1000 + unit];
}

function formsOf(word) {   // the word and, from four characters, the word without a first letter that attaches
  return lengthOf(word) >= ATTACHED_FROM && LOOSER.attached.includes(word[0]) ? [[word], [word.slice(1)]] : [[word]];
}

function isSeveral(word) {   // a word that names more than one thing by itself, a mark between them
  return LOOSER.marks.some((mark) => word.includes(mark));
}

function isAttached(word) {   // whether "and" is attached to a word
  return word.startsWith(LOOSER.vav) && !WITHOUT.includes(word) && word !== LOOSER.half_more;
}

function isSecond(word) {   // a second thing: "or" and "and", a word "and" is attached to, or a word with a mark
  const attached = isAttached(word);
  return attached || LOOSER.also.includes(word) || isSeveral(word);
}

function inName(words, at) {   // whether the word at a place is the "In" of a name with the word before it: "All In"
  return LOOSER.named_in.includes(words.slice(Math.max(at - 1, 0), at + 1).join(" "));
}

function namedAt(words, at) {   // the place of the thing a "without" names: past "in it" and "added", if words follow
  let thing = at + 1;
  const follows = () => thing + 1 < words.length;
  if (LOOSER.there_is_no.includes(words[at]) && LOOSER.inside.includes(words[thing]) && follows()) thing += 1;
  if (LOOSER.added.includes(words[thing]) && follows()) thing += 1;
  return thing;
}

// Whether the word at a place is "free", or "fre" half typed, and says "without" of the word before it.
function isFree(words, at) {
  const food = foodsIn(words[at - 1], LISTED).length > 0;
  if (words[at] === HALF_FREE) return food && at === words.length - 1;
  return words[at] === "free" && words[at + 1] !== "range" && (food || /^[a-z0-9-]+$/.test(words[at - 1]));
}

// The foods a search's last word may become: all, for "", on the way to "added" and, with inside (right after "there is
// no"), on the way to "in it".
function onTheWay(word, inside) {
  const runs = runsOf(word);
  let typed = runs.length > 0 ? runs[runs.length - 1] : "";
  if (runs.length === 1 && isAttached(word)) typed = typed.slice(1);
  if (LOOSER.added.concat(inside ? LOOSER.inside : []).some((between) => between.startsWith(typed))) typed = "";
  return LISTED.concat(WHOLE).filter((start) => start.startsWith(typed));
}

// What a product must be without: each thing a "without" names (named, by its place; said holds the places of the words
// that say it) and, where words are joined and not both have a "without" of their own, what the list may rule out
// besides: the word on each side of an "or", every food the table knows, and each food a last word may become. ordinary
// is whether the last word is one that partsOf's other rules leave.
function thingsOf(words, named, said, since, ordinary) {
  const pieces = Array.from(named.values(), (thing) => [thing, thing.split(MARK).filter((piece) => piece !== "")]);
  const found = pieces.flatMap(([thing, parts]) => (parts.length > 0 ? parts : [thing]));
  const several = found.length > 1;
  // each word, whether a "without" is its own, and how it is joined to the last: 0 not at all, 1 by a pause, 2 by "and"
  // or another mark, 3 by "or"
  const row = [];
  let joined = 0;
  words.forEach((word, place) => {
    if (place < since - 1) return;
    const own = named.has(place) || said.has(place);
    if (isAttached(word)) joined = Math.max(joined, 2);
    (named.has(place) ? named.get(place) : word).split(APART).forEach((piece) => {
      if (LOOSER.marks.includes(piece)) {
        joined = Math.max(joined, LOOSER.pauses.includes(piece) ? 1 : 2);
      } else if (!own && (LOOSER.also.includes(piece) || piece === LOOSER.vav ||
          (WITHOUT.includes(piece) && !inName(words, place)))) {
        joined = Math.max(joined, EITHER.includes(piece) ? 3 : 2);
      } else if (piece !== "") {
        row.push([piece, own, joined]);
        joined = 0;
      }
    });
  });
  let listed = false;
  row.forEach(([word, own, how], at) => {
    if (how === 0 || (own && (at === 0 || row[at - 1][1]))) return;
    listed = true;
    const after = LOOSER.added.includes(word) && at + 1 < row.length ? at + 1 : at;
    const beside = at > 0 ? [row[at - 1], row[after]] : [row[after]];
    if (how === 3) found.push(...beside.filter(([, itsOwn]) => !itsOwn).map(([other]) => other));
  });
  const first = row.findIndex(([, own]) => own);
  row.forEach(([word, own], at) => {
    // butter cookies, a pause at most before the first "without", are what is wanted; "butter free," is not, though its
    // mark, glued on, keeps the "free" from being read as one
    const wanted = at < first && row.slice(at + 1, first + 1).every(([, , how]) => how < 2) &&
      !word.endsWith(FREE) && row[at + 1][0] !== "free";
    if (own || listed) found.push(...foodsIn(word, wanted ? AVOIDED : LISTED));
  });
  const [end, before] = [row[row.length - 1], row[row.length - 2]];
  if (ordinary && end && !inName(words, words.length - 1) &&
      WITHOUT.concat(before?.[1] ? LOOSER.also : []).some((word) => word.startsWith(end[0]))) {
    joined = 1;   // a "without" half typed or, right after what one names, a joining word
  }
  const [last, own, how] = joined === 0 ? end : ["", false, joined];   // a joining word, then nothing
  if (how > 0 || (own && several)) {
    found.push(...onTheWay(last, own && LOOSER.there_is_no.includes(words[words.length - 2])));
  }
  return Array.from(new Set(found));
}

// a normalised search's parts, whether the looser step may add products, and what a product must be without
function partsOf(words) {
  const parts = [];
  const things = new Map();       // what a "without" names, by its place
  const said = new Set();         // the places of the words that say it
  let since = words.length;       // the place a second thing counts from
  let ordinaryAt = null;          // the place of the word the last part was made of, by rule 5
  let at = 0;
  const without = (place, word) => {
    things.set(place, word);
    return { forms: [[word]], without: true, size: false };
  };
  while (at < words.length) {
    const word = words[at];
    const size = sizeAt(words, at);
    if (WITHOUT.includes(word) && at + 1 < words.length && !inName(words, at)) {
      const thing = namedAt(words, at);
      parts.push(without(thing, words[thing]));
      for (let place = at; place < thing; place += 1) said.add(place);
      since = Math.min(since, thing + 1);
      at = thing + 1;
    } else if (ordinaryAt === at - 1 && isFree(words, at)) {
      said.add(at);
      parts[parts.length - 1] = without(at - 1, words[at - 1]);
      since = 0;
      at += 1;
    } else if (word.endsWith(FREE) && word !== FREE) {
      parts.push(without(at, word.slice(0, -FREE.length)));
      since = 0;
      at += 1;
    } else if (size !== null) {
      const [used, filed] = size;
      parts.push({ forms: [words.slice(at, at + used), [filed]], without: false, size: true });
      at += used;
    } else {
      if (!LOOSER.small.includes(word)) {
        parts.push({ forms: formsOf(word), without: false, size: false });
        ordinaryAt = at;
      }
      at += 1;
    }
  }
  const second = words.some((word, place) =>
    (things.has(place) ? isSeveral(word) : place >= since && isSecond(word)));
  const ordinary = ordinaryAt === words.length - 1;
  return { parts, adds: !second, things: things.size > 0 ? thingsOf(words, things, said, since, ordinary) : [] };
}

function runsOf(name) {   // a normalised name's runs of letters and runs of digits, in order
  return name.match(/\p{L}+|\p{N}+/gu) || [];
}

function startsWithOne(text, starts) {
  return starts.some((start) => text.startsWith(start));
}

// a thing as names may write it: its starts, its short forms, the starts of what is never it, whether it has a row,
// whether "and" brings it the "without" of the thing before it, and whether a longer word that starts so is another
function thingOf(word) {
  const other = startsWithOne(word, LOOSER.others);
  if (LOOSER.things_whole.includes(word)) {
    return { starts: [word], whole: true, short: [], others: LOOSER.others, row: false };
  }
  const row = other ? undefined : LOOSER.things.find(({ starts }) => starts.some((start) =>
    word.startsWith(start) || (lengthOf(word) >= START_FROM && start.startsWith(word))));
  return row === undefined ? { starts: [word], short: [], others: other ? [] : LOOSER.others, row: false }
    : { starts: row.starts.concat(word), short: row.short, others: LOOSER.others, row: true, carried: row.carried };
}

function named(run, { starts, others, whole }, last) {   // whether a run of a name is the thing
  if (whole) return starts.includes(run) && !last;
  const cut = last && !starts.includes(run) && others.some((other) => other.startsWith(run));   // another, cut short
  return startsWithOne(run, starts) && !startsWithOne(run, others) && !cut;
}

function says(name, thing) {   // whether one name says it is without the thing
  const runs = runsOf(name);
  const runAt = (place) => runs[place] ?? "";
  const isLast = (place) => place === runs.length - 1;
  const held = (place) => named(runAt(place), thing, isLast(place));
  const joined = (place) =>   // the thing, "and" attached to it
    thing.carried && runAt(place).startsWith(LOOSER.vav) && named(runAt(place).slice(1), thing, isLast(place));
  return runs.some((run, at) => {
    const before = runAt(at - 1);
    const after = runAt(at + 1);
    const lamed = run === LOOSER.lamed && before !== LOOSER.mem;   // after a mem, a millilitre
    if (thing.short.includes(run) && (!isLast(at) || lengthOf(run) >= LAST_ENOUGH)) return true;
    if (lamed && thing.short.includes(run + after)) return true;
    if (SHORT_LAMED.includes(run) && joined(at + 1)) return true;
    if (run === "free" && /^[a-z]+$/.test(before) && named(before, thing, false) &&
        !LOOSER.free_otherwise.includes(after)) return true;
    const litre = lamed && (HALVES.includes(before) || /^\p{N}/u.test(before));
    if (!SAID.includes(run) && (!lamed || litre)) return false;
    const place = LOOSER.added.includes(after) ? at + 2 : at + 1;
    return held(at + 1) || held(place) || joined(place + 1) ||
      (thing.carried && runAt(place + 1) === "and" && held(place + 2));
  });
}

function leftOf(name, { starts }) {   // how many letters of the thing a name cut in it ends with; 0: any other name
  const runs = runsOf(name);
  const end = Math.max(-1, ...runs.map((run, place) => (CUT.includes(run) ? place : -1)));
  const rest = end === -1 ? [] : runs.slice(end + 1);
  if (rest.length > 0 && LOOSER.added.includes(rest[0])) rest.shift();
  return rest.length === 1 && starts.some((start) => start.startsWith(rest[0])) ? lengthOf(rest[0]) : 0;
}

function callsLow(name, thing) {   // whether a name calls the product low in the thing; in doubt at its end, it does
  const runs = runsOf(name);
  return runs.some((run, at) => LOOSER.low.includes(run) && named(runs[at + 1] ?? "", thing, false));
}

function fitsWithout(entry, word) {   // whether a name that may vouch for it says a word entry is without the thing
  const thing = thingOf(word);
  const published = entry.slice(4, 4 + entry[3]);
  const left = Math.max(0, ...published.map((name) => leftOf(name, thing)));
  if (published.some((name) => says(name, thing))) return true;
  if (thing.row && left >= LEFT_ENOUGH) return true;
  if (entry[2] === "" || published.some((name) => callsLow(name, thing))) return false;
  if (says(normalize(entry[2]), thing)) return true;
  return left > 0 && entry.slice(4 + entry[3]).some((name) => says(name, thing));
}

function begins(run, starts) {   // starts with one of the starts or, from four characters, is the beginning of one
  return startsWithOne(run, starts) || (lengthOf(run) >= START_FROM && starts.some((start) => start.startsWith(run)));
}

function lessLetters(run) {   // a run, then without one letter that attaches, then without two
  const forms = [run];
  while (forms.length < 3 && LOOSER.diet_attached.includes(run[forms.length - 1])) forms.push(run.slice(forms.length));
  return forms;
}

function foodsIn(word, starts) {   // the foods a word of a search names, by the starts or whole, less letters attached
  return runsOf(word).flatMap(lessLetters).filter((form) => WHOLE.includes(form) ||
    (begins(form, starts) && !startsWithOne(form, LOOSER.others)));
}

function takesNear(words) {   // whether a search may show near matches: not one about a diet, or a thing to avoid
  const asTyped = (word) => runsOf(word).concat(word.replace(/\P{L}/gu, "")).some((run) => AS_TYPED.includes(run));
  const isDiet = (form) => NOT_NEAR.includes(form) || begins(form, DIET);
  return !words.some((word) => LOOSER.diet_whole.includes(word) || word.endsWith("less") ||
    LOOSER.diet_inside.some((part) => word.includes(part)) || asTyped(word) ||
    foodsIn(word, AVOIDED).length > 0 || runsOf(word).map(lessLetters).some((forms) => forms.slice(0, 2).some(isDiet)));
}

function canWalk(manifest, words) {   // whether it is a manifest, and each node on the way to one of the words a node
  const nodes = manifest?.v === WORD_VERSION ? manifest.nodes : null;
  if (nodes === null || typeof nodes !== "object" || Array.isArray(nodes)) return false;
  return words.every((word) => Array.from(word).every((_, at, letters) => {
    const start = letters.slice(0, at + 1).join("");
    return at === 0 || !Object.prototype.hasOwnProperty.call(nodes, start) || isNode(nodes[start]);
  }));
}

function startsOnly(manifest, word) {   // whether products have words that start with it, and none that is it
  const node = pickNode(manifest, [word]);
  return node !== null && node.kind === "start";
}

// The nodes whose files hold every product that holds a part; null: none does. With whole, a word is held only as a
// whole token.
function nodesOf(manifest, { forms }, whole = false) {
  const found = new Map();
  for (const form of forms) {
    if (!hasWordOfTwo(form)) return [];   // no file to read for it: the part only filters
    const node = whole && form.some((word) => startsOnly(manifest, word)) ? null : pickNode(manifest, form);
    if (node !== null) found.set(node.prefix, node);   // once, though two forms share it
  }
  return found.size === 0 ? null : Array.from(found.values());
}

function costOf(nodes) {   // what a part is picked by, the least first: its nodes' worst kind, then their products
  return [Math.max(0, ...nodes.map(({ kind }) => KINDS.indexOf(kind))),
    nodes.reduce((sum, { count }) => sum + count, 0)];
}

function byCost(a, b) {   // the order of two parts' nodes, the least costly first
  const [kind, count] = costOf(a);
  const [otherKind, otherCount] = costOf(b);
  return kind - otherKind || count - otherCount;
}

function cheapest(nodes) {   // the nodes of the one part to read, given each part's, or null when no part has any
  if (nodes.includes(null)) return [];   // a part held by nobody: nothing matches, so nothing is read
  const some = nodes.filter((held) => held.length > 0);
  return some.length === 0 ? null : some.sort(byCost)[0];   // a tie: the first in the search, as sort keeps it
}

async function entriesOf(load, nodes) {   // the products the nodes' files hold, by barcode, or null: a file not read
  const held = new Map();
  for (const key of nodes.flatMap(nodeKeys)) {
    const part = await load(key);
    if (!Array.isArray(part) || !part.every(isWordEntry)) return null;
    for (const entry of part) if (!held.has(entry[0])) held.set(entry[0], entry);
  }
  return held;
}

// The near matches in order, each [its entry, the words of the parts it holds]: the products that hold every part but
// one, a word held only as a whole token. None when a file cannot be read. english: whether the search as typed is an
// English one.
async function nearOf(load, manifest, parts, english) {
  const nodes = parts.map((part) => nodesOf(manifest, part, true));
  const nowhere = nodes.filter((held) => held === null).length;
  const wanted = nowhere > 0 ? 1 : 2;   // a product that lacks one part holds one of any two
  const best = nodes.filter((held) => held !== null && held.length > 0).sort(byCost).slice(0, wanted);
  if (nowhere > 1 || best.length < wanted) return [];
  const held = await entriesOf(load, best.flat());
  if (held === null) return [];
  const groups = parts.map(() => []);   // by the place of the part they lack
  const matched = new Map();
  for (const entry of held.values()) {
    const tokens = new Set(entry.slice(4).flatMap(tokensOf));
    const forms = parts.map((part) => part.forms.find((form) => form.every((word) => tokens.has(word))));
    if (forms.filter((form) => form === undefined).length !== 1) continue;
    const words = forms.flatMap((form) => form || []);
    matched.set(entry, words);
    groups[forms.indexOf(undefined)].push([stepIn(words.join(" "), words, entry, askedOf(words, english)), entry]);
  }
  const places = Array.from(parts.keys()).sort((a, b) =>   // those that lack a size, then the smallest group
    parts[b].size - parts[a].size || groups[a].length - groups[b].length);   // a tie: the search's order
  return places.flatMap((place) => inOrder(groups[place])).slice(0, NEAR).map((entry) => [entry, matched.get(entry)]);
}

function quietly(quietGet, read) {   // gives a key's JSON, or null when it cannot be read; the key is added to read
  return (key) => {
    read.add(key);
    return quietGet(key).catch(() => null);
  };
}

// What the word index and the looser step show for a search, near matches aside (found); whether that is nothing found,
// which a close spelling or near matches may then follow (nothing: last, below); and what nearOf takes when the search
// may have near matches, else null (near). wordsFor reads through get, the looser step through quietGet, and the keys
// read are added to read, a set. A manifest wordsFor could not read is asked for once more by the looser step, which
// makes up for a single failure.
async function rulesFor(get, quietGet, query, today, read) {
  const found = await wordsFor(get, query, today);
  const typed = normalize(query).split(" ");
  const english = inEnglish(normalize(query));   // of the search as typed, whatever words a product is ranked by
  const { parts, adds, things } = partsOf(typed);
  for (const key of found.read) read.add(key);
  const answer = (shown = found.shown, flagged = found.flagged, matched = {}) =>
    ({ shown, flagged, near: false, matched, read: Array.from(read), respelt: "" });
  // An answer no read failed on. It is nothing found when it has no product, is not flagged, and the search names
  // nothing to be without: a search that does gets neither a close spelling nor near matches.
  const last = (given, near = null) =>
    ({ found: given, nothing: given.shown.length === 0 && !given.flagged && things.length === 0, near });
  const stopped = (given) => ({ found: given, nothing: false, near: null });   // nothing may follow it
  const load = quietly(quietGet, read);
  const filed = parts.flatMap(({ forms }) => forms.flat());
  if (parts.every((part) => part.size)) return stopped(answer());   // no word of it is misspelt
  if (found.shown.length > 0 && things.length === 0) return last(answer());
  if (found.shown.length === 0 && !adds) return last(answer());   // nothing to judge, and nothing to add
  const fits = (entry) => things.every((thing) => fitsWithout(entry, thing));
  const judged = (held) => found.shown.map((entry) => held.get(entry[0]) || entry).filter(fits);
  // what is left when there is no file to read, or it cannot be had, or holds a start's first 50 and no more
  const failed = () => (things.length > 0 ? answer(judged(new Map()), false) : answer());
  if (!hasWordOfTwo(filed)) {   // "g free" is a brand, and stands
    return last(typed.some((word) => WITHOUT.includes(word)) ? failed() : answer());
  }
  const manifest = await load(WORD_MANIFEST);
  if (!canWalk(manifest, filed)) return stopped(failed());
  const picked = cheapest(parts.map((part) => nodesOf(manifest, part)));
  if (picked === null) return last(failed());   // no part has a file to read
  const firstOnly = picked.some(({ kind, count }) => kind === "start" && count > WORD_TOP);
  if (firstOnly && things.length > 0) return last(failed());
  const held = await entriesOf(load, picked);
  if (held === null) return stopped(failed());

  const kept = judged(held);
  const listed = new Set(found.shown.map((entry) => entry[0]));
  const matched = new Map();
  const others = [];
  for (const entry of adds ? held.values() : []) {
    const forms = parts.map((part) => part.forms.find((form) => holdsWords(form, entry)));
    if (listed.has(entry[0]) || forms.includes(undefined) || !fits(entry)) continue;
    const words = forms.flat();
    matched.set(entry[0], words);
    others.push([stepIn(words.join(" "), words, entry, askedOf(words, english)), entry]);
  }
  const brought = inOrder(others).slice(0, MAX_SHOWN - kept.length);
  const mayNear = parts.length >= NEAR_PARTS && takesNear(typed);   // beside what last asks: nothing shown or flagged
  return last(answer(kept.concat(brought), firstOnly && parts.length > 1,
    Object.fromEntries(brought.map(([code]) => [code, matched.get(code)]))),
  mayNear ? { manifest, parts, english } : null);
}

function spellKey(word) {   // the file of the words that start with a word's first letter: wordindex.py's spell_key
  return "search/w/spell/" + hex(word) + ".json";
}

function isSpellings(value) {   // a letter's words: an object of whole numbers of one or more
  return typeof value === "object" && value !== null && !Array.isArray(value) &&
    Object.values(value).every((count) => Number.isInteger(count) && count >= 1);
}

// Whether a typed word is one letter away from a word: a letter of it missing, a letter extra, two neighbours swapped
// or, in a typed word of wrongFrom letters or more, one letter wrong. A letter is a code point, as Python counts.
function oneOff(typed, word, wrongFrom = WRONG_FROM) {
  const [a, b] = [Array.from(typed), Array.from(word)];
  const [short, long] = a.length <= b.length ? [a, b] : [b, a];
  if (long.length - short.length === 1) {
    return long.some((_, at) => long.slice(0, at).concat(long.slice(at + 1)).join("") === short.join(""));
  }
  if (a.length !== b.length) return false;
  const differ = a.flatMap((letter, at) => (letter === b[at] ? [] : [at]));
  if (differ.length === 1) return a.length >= wrongFrom;
  return differ.length === 2 && differ[1] === differ[0] + 1 && a[differ[0]] === b[differ[1]] &&
    a[differ[1]] === b[differ[0]];
}

function isHalfWithout(word) {   // but for "with", the beginning, two letters or more, of "free" or a word of WITHOUT
  return lengthOf(word) >= 2 && word !== "with" && WITHOUT.concat("free").some((whole) => whole.startsWith(word));
}

// Whether a typed word that no name has may be a "without" gone wrong: one letter off "free" or a word of WITHOUT, a
// wrong letter counting from SPELL_FROM letters here, or one that begins with a word of BEFORE of RUN_ON_FROM letters
// or more, the next word run on to it.
function isNearlyWithout(word) {
  return WITHOUT.concat("free").some((said) => oneOff(word, said, SPELL_FROM)) ||
    BEFORE.some((before) => lengthOf(before) >= RUN_ON_FROM && word.startsWith(before));
}

// The list of the first close spelling that finds products, or null. words: the search's, normalised; todayOf: today's
// own list for another text, which rejects when its files cannot be read. The keys read are added to read.
async function respeltFor(quietGet, words, todayOf, read) {
  if (!takesNear(words) || words.some(isHalfWithout)) return null;
  if (words.some((word) => LOOSER.without_else.includes(word))) return null;
  const long = words.filter((word) =>
    lengthOf(word) >= SPELL_FROM && /^\p{L}+$/u.test(word) && unitOf(word) === undefined);
  const load = quietly(quietGet, read);
  const lists = new Map();
  for (const key of new Set(long.map(spellKey))) {
    lists.set(key, await load(key));
    if (!isSpellings(lists.get(key))) return null;
  }
  // a list's words are its own keys, never looked up by name: every object has a "constructor"
  const listedWith = (word) => Object.keys(lists.get(spellKey(word)));
  const unknown = long.filter((word) => !listedWith(word).some((known) => known.startsWith(word)));
  if (unknown.length !== 1) return null;
  const [word] = unknown;
  if (isNearlyWithout(word) || REFUSED.some((refused) => oneOff(word, refused))) return null;
  const listed = lists.get(spellKey(word));
  const close = listedWith(word).filter((known) => oneOff(word, known))
    .sort((a, b) => listed[b] - listed[a] || textOrder(a, b));
  const searches = close.map((known) => words.map((typed) => (typed === word ? known : typed)));
  if (!searches.every((respelt) => takesNear(respelt))) return null;   // the word may be a thing to avoid, misspelt
  for (const respelt of searches.slice(0, SPELL_TRIES)) {
    const text = respelt.join(" ");
    let today;
    try {
      today = await todayOf(text);
    } catch (error) {
      return null;
    }
    const { found } = await rulesFor(quietGet, quietGet, text, today, read);
    if (found.shown.length > 0) return { ...found, read: Array.from(read), respelt: text };
  }
  return null;
}

// What a search of a name shows: rulesFor's answer or, when that is nothing found, the list of a close spelling
// (respeltFor), else the near matches (nearOf). todayRead is false when today's own files could not be read: then there
// is neither. todayOf gives today's own list for another text; without it no close spelling is tried.
async function looserFor(get, quietGet, query, today, todayRead, todayOf) {
  const read = new Set();
  const { found, nothing, near } = await rulesFor(get, quietGet, query, today, read);
  if (!nothing || !todayRead) return found;
  if (todayOf !== undefined) {
    const respelt = await respeltFor(quietGet, normalize(query).split(" "), todayOf, read);
    if (respelt !== null) return respelt;
  }
  if (near === null) return { ...found, read: Array.from(read) };
  const close = await nearOf(quietly(quietGet, read), near.manifest, near.parts, near.english);
  return { shown: close.map(([entry]) => entry), flagged: false, near: close.length > 0,
    matched: Object.fromEntries(close.map(([[code], words]) => [code, words])), read: Array.from(read), respelt: "" };
}

function escapeHtml(text) {
  const escapes = { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" };
  return String(text).replace(/[&<>"']/g, (char) => escapes[char]);
}

function link(root, code, label) {   // root: "" or "../"s, from the page's own pick link
  return "<a href=\"" + root + "p/" + escapeHtml(code) + ".html\">" + label + "</a>";
}

function englishLine(english, words) {   // a word entry's English name under the chain's, when it holds every word
  if (english === "") return "";
  const tokens = tokensOf(normalize(english));
  if (!words.every((word) => startsOne(word, tokens))) return "";
  const [open, close] = ENGLISH.span.split("{}");
  return "<span class=\"english\">" + open + escapeHtml(english) + close + "</span>";
}

// words: the search's, as read; flagged: the 50 end with FLAGGED_FULL; matched: barcode -> the words a looser match
// goes by
function listing(root, found, words, flagged, matched) {
  const wordsOf = (code) => (Object.prototype.hasOwnProperty.call(matched, code) ? matched[code] : words);
  const rows = found.map(([code, title, english]) =>
    "<li>" + link(root, code, "<span class=\"as-listed\" lang=\"he\" dir=\"rtl\">" + escapeHtml(title) + "</span>" +
      englishLine(english, wordsOf(code))) + " <small>" + escapeHtml(code) + "</small></li>");
  const more = found.length !== MAX_SHOWN ? "" : flagged ? "<p>" + FLAGGED_FULL + "</p>"
    : "<p>Showing up to " + MAX_SHOWN + " names. Type more of the name to narrow them.</p>";
  return "<ul>" + rows.join("") + "</ul>" + more;
}

// the picker

function nameOf(key) {
  const found = NAMES.find(([known]) => known === key);
  return found ? found[1] : null;
}

function readPick(storage) {
  let value;
  try {
    value = storage.getItem(PICK_KEY);   // no storage (null) throws here too
  } catch (error) {
    return null;
  }
  return nameOf(value) === null ? null : value;
}

function writePick(storage, key) {
  try {
    storage.setItem(PICK_KEY, key);
  } catch (error) {
    // blocked, full or none: the site forgets the pick
  }
}

function rootOf(href) {
  return href.endsWith(PICKER) ? href.slice(0, href.length - PICKER.length) : "";
}

function headerFor(pick, root) {
  const name = nameOf(pick);
  if (name === null) return null;
  return { name, href: root + "store/" + pick + ".html", change: root + PICKER };
}

function arrange(pick, parts, badges) {
  if (pick === null) {
    return { open: badges[0] ?? parts[0] ?? null, notSold: null, elsewhere: badges.slice(), heading: false };
  }
  const layout = parts.includes(pick)
    ? { open: pick, notSold: null, elsewhere: badges.filter((key) => key !== pick) }
    : { open: null, notSold: pick, elsewhere: badges.slice() };
  return { ...layout, heading: layout.elsewhere.length > 0 };   // never a heading over an empty row
}

function notSoldLine(key) {
  return "Not sold at " + nameOf(key) + " today";
}

function onBadge(pick, key) {
  return { show: key, setPick: pick === null ? key : null };
}

// the page

function storageOf() {
  try {
    return window.localStorage;
  } catch (error) {
    return null;   // reading it throws where the browser blocks site data
  }
}

function showHeader(pickLink, header) {
  if (pickLink === null || header === null) return;
  const name = document.createElement("a");
  name.setAttribute("href", header.href);
  name.textContent = header.name;
  pickLink.before(name, " \u00b7 ");
  pickLink.setAttribute("href", header.change);
  pickLink.textContent = CHANGE;
}

function showShortcut(hero, pickLink, header) {
  if (hero === null || pickLink === null || header === null) return;
  const words = document.createElement("small");
  words.textContent = YOURS;
  const link = document.createElement("a");
  link.setAttribute("href", header.href);
  link.append(words, " " + header.name);
  const line = document.createElement("p");
  line.className = "yours";
  line.append(link);
  hero.before(line);
  pickLink.parentElement.hidden = true;   // the header's store line: the shortcut and the picker stand in for it here
}

function arrangeProduct(nav, pick, storage) {
  const keyOf = (element) => element.getAttribute("data-column");
  const parts = Array.from(document.querySelectorAll("section[data-column]"));
  const badges = Array.from(nav.querySelectorAll("a[data-column]"));
  const heading = document.querySelector("h2.elsewhere");
  const layout = arrange(pick, parts.map(keyOf), badges.map(keyOf));
  for (const part of parts) part.hidden = keyOf(part) !== layout.open;
  for (const badge of badges) badge.hidden = !layout.elsewhere.includes(keyOf(badge));
  const open = parts.find((part) => keyOf(part) === layout.open);
  if (open !== undefined && layout.heading) open.after(nav);
  if (heading !== null) {
    nav.before(heading);
    heading.hidden = !layout.heading;
  }
  if (layout.notSold !== null) {
    const line = document.createElement("p");
    line.className = "not-sold";
    line.textContent = notSoldLine(layout.notSold);
    (heading === null ? nav : heading).before(line);
  }
  let current = pick;
  for (const badge of badges) {
    badge.addEventListener("click", () => {   // not prevented: the link then scrolls to the part
      const tap = onBadge(current, keyOf(badge));
      for (const part of parts) if (keyOf(part) === tap.show) part.hidden = false;
      if (tap.setPick !== null) {
        writePick(storage, tap.setPick);
        current = tap.setPick;
      }
    });
  }
}

function resultsBox() {   // the box results and failure lines go in, read out as it changes
  const results = document.createElement("div");
  results.id = "results";
  results.setAttribute("aria-live", "polite");
  return results;
}

function startSearch(box, root, nothing) {   // nothing: the line under a search that finds nothing
  const scan = document.querySelector("button[data-scan]");
  const results = resultsBox();
  if (scan === null) box.after(results);
  else scan.before(results);   // under the box and its small print, never past the button (the owner, 2026-12-31)
  const kept = {};
  const answered = new Map();   // url -> JSON, for each kept request answered
  let latest = 0;

  function fetched(url) {
    if (!kept[url]) {
      kept[url] = fetch(url).then((response) => {
        if (response.status !== 200) throw new Error(url + ": " + response.status);
        return response.json();
      });
      kept[url].then((body) => { answered.set(url, body); }, () => {});
      kept[url].catch(() => { delete kept[url]; });
    }
    return kept[url];
  }

  function todayWaits(query) {   // whether today's lookup will wait on the network: on the list of pieces, or a piece
    const list = root + "search/pieces.json";
    if (!answered.has(list)) return true;   // asked for and on its way, or failed and to be asked again
    try {
      const key = pieceFor(query, answered.get(list));
      return key !== null && !answered.has(root + "search/" + key + ".json");
    } catch (error) {
      return false;   // a list pieceFor cannot read: today's lookup ends at once, waiting on nothing
    }
  }

  async function todayOf(text) {   // today's own list for a text; rejects when a file it needs cannot be read
    const key = pieceFor(text, await fetched(root + "search/pieces.json"));
    return key === null ? [] : matches(await fetched(root + "search/" + key + ".json"), text);
  }

  async function withWords(query) {   // today's lookup, then the word index's and the steps that follow it
    if (hasWordOfTwo(query.split(" ")) && todayWaits(query)) {   // only then does an early start win time
      fetched(root + WORD_MANIFEST).then((manifest) => {   // the word index's first file asked for now, beside today's
        const first = firstWordKey(manifest, query);
        if (first !== null) fetched(root + first);   // kept, so the word step below reads this request
      }).catch(() => {});   // a failure here shows nothing: the word step asks again and judges
    }
    let failed = false;
    let today = [];
    try {
      today = await todayOf(query);
    } catch (error) {
      failed = true;   // today's list not known: the word step runs without it
    }
    const quietGet = (key) => fetched(root + key);
    const get = (key) => quietGet(key).catch((error) => {
      failed = true;
      throw error;
    });
    const found = await looserFor(get, quietGet, query, today, !failed, todayOf);
    if (found.shown.length === 0 && failed) throw new Error("nothing could be read");   // the failure message
    if (found.shown.length === 0) return "<p>" + (found.flagged ? FLAGGED_NONE : nothing) + "</p>";
    const words = query.split(" ");
    const asRead = (found.respelt || query).split(" ");   // which the English names go by
    const list = listing(root, found.shown, asRead, found.flagged, found.matched);   // a full one ends with its line
    return (found.respelt ? "<p>" + TYPO_LINE + "</p>" : "") + (found.near ? "<p>" + NEAR_LINE + "</p>" : "") + list +
      (found.flagged && found.shown.length < MAX_SHOWN ? "<p>" + FLAGGED + "</p>" : "") +
      (partsOf(words).parts.some((part) => part.without) ? "<p>" + CAUTION + "</p>" : "");
  }

  async function answer(raw) {
    const code = barcodeOf(raw);
    if (code) {
      if (!(await pageFor(root, code))) return "<p>" + NO_PAGE + "</p>";
      return "<p>" + link(root, code, "Open the page for barcode " + code) + "</p>";   // code: ASCII digits (barcodeOf)
    }
    const query = normalize(raw);
    if (Array.from(query).length < 2) return "";
    return withWords(query);
  }

  async function run(raw) {
    const mine = ++latest;
    fetched(root + "search/pieces.json");   // the first key starts it; a barcode never waits for it
    let html;
    try {
      html = await answer(raw);
    } catch (error) {
      html = "<p>" + FAILED + "</p>";
    }
    if (mine === latest) results.innerHTML = html;
  }

  box.addEventListener("focus", () => {   // the list of pieces and the word index's manifest, before the first key
    fetched(root + "search/pieces.json");
    fetched(root + WORD_MANIFEST);
  }, { once: true });
  box.addEventListener("input", () => run(box.value));
}

function startScan(button, root) {
  const box = document.getElementById("q");
  const results = box === null ? resultsBox() : document.getElementById("results");
  if (box === null) button.after(results);
  const handoff = { codeOf: barcodeOf, lookup, failed, closed };

  function lookup(code) {   // never rejects
    const page = root + "p/" + code + ".html";
    return pageFor(root, code).then((found) => (found ? { page } : { none: NO_PAGE }), () => ({ unreached: FAILED }));
  }
  function giveBack(element) {   // the button on, then the focus: a disabled button takes none
    button.disabled = false;
    element.focus();
  }
  function failed(reason) {
    if (box !== null) {
      results.innerHTML = "<p>" + escapeHtml(reason + " " + TYPE_INSTEAD) + "</p>";
      giveBack(box);
      return;
    }
    const header = headerFor(readPick(storageOf()), root);   // a search: the picked store type's, else the root's
    const target = header === null ? root + ROOT_SEARCH : header.href;
    results.innerHTML = "<p>" + escapeHtml(reason) + " <a href=\"" + escapeHtml(target) + "\">" + TYPE_INSTEAD +
      "</a></p>";
    giveBack(button);
  }
  function closed() {
    giveBack(button);
  }
  function open() {
    try {
      window.scanBarcode(handoff);
    } catch (error) {
      failed(SCAN_FAILED);   // no scanBarcode, or one that throws
    }
  }
  function ask() {
    const script = document.createElement("script");
    script.setAttribute("src", button.getAttribute("data-scan"));
    script.addEventListener("load", () => {
      open();
    });
    script.addEventListener("error", () => {
      failed(SCAN_FAILED);   // and the next tap asks again
    });
    document.head.append(script);
  }

  button.hidden = false;
  button.addEventListener("click", () => {
    button.disabled = true;   // off from the tap until the view closes or a failure line shows
    if (typeof window.scanBarcode === "function") open();
    else ask();
  });
}

function start() {
  document.documentElement.classList.add("js");
  const storage = storageOf();
  const pickLink = document.getElementById("pick-link");
  const root = pickLink === null ? "" : rootOf(pickLink.getAttribute("href") || "");   // no href: the page's folder
  let pick = readPick(storage);
  const store = document.querySelector("main[data-store]");
  if (store !== null) {
    pick = store.getAttribute("data-store");   // this page is the store type's, remembered or not
    writePick(storage, pick);
  }
  const picker = document.getElementById("pick");
  const atRoot = picker !== null && picker.getAttribute("data-page") === "root";
  if (atRoot) showShortcut(document.querySelector(".hero"), pickLink, headerFor(pick, root));
  else showHeader(pickLink, headerFor(pick, root));
  const nav = document.querySelector("nav.badges");
  if (nav !== null) arrangeProduct(nav, pick, storage);
  const box = document.getElementById("q");
  if (box !== null) startSearch(box, root, atRoot ? NOTHING_AT_ROOT : NOTHING);
  const scan = document.querySelector("button[data-scan]");
  if (scan !== null) startScan(scan, root);
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    normalize, pieceFor, matches, barcodeOf, pageFor, SCAN_FAILED, TYPE_INSTEAD, NO_PAGE, FAILED,
    tokensOf, asWordEntry, mainPhrase, stepOf, pickNode, wordsFor, firstWordKey,
    partsOf, fitsWithout, takesNear, looserFor, oneOff, isHalfWithout, isNearlyWithout,
    NAMES, PICK_KEY, readPick, writePick, rootOf, headerFor, arrange, notSoldLine, onBadge,
  };
}
if (typeof document !== "undefined") {
  start();
}
