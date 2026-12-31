"""A looser search: what a search that finds nothing, or says "without", is cut into, which products may be said to be
without a thing, and what the search then shows (docs/looser-search.md, "The design"; the looser-search plan's Tasks 2
to 4), one misspelt word forgiven (docs/search-order-and-typos.md, change 2; the typo plan's Task 2). The Python twin of
`static/search.js`'s `partsOf`, `fitsWithout`, `takesNear`, `oneOff` and `looserFor`, which tests/test_looser_js.py and
tests/test_typos_js.py hold to it.

The table. `WORDS` is every word the rules know, normalised (`shopper.search.normalize`: final letters plain, no quotes)
and split into Hebrew ("he") and English ("en") where a rule asks which. The script holds the same JSON between two
`/*LOOSER*/` markers, in ASCII, and a test reads it back.

Parts (`parse`). A search's words are read from the first on, and the first rule that fits takes one or more of them:
  1. a "before" word with a word after it: a part about the thing named, the word after it, or the one after that when
     an "added" word stands between ("ללא תוספת סוכר" is about the sugar). "אין" (`there_is_no`) opens one too, with "in
     it" (`inside`) after it or not ("אין בו בוטנים"), but not as the "In" of a name (`named_in`: "אול אין" is "All
     In"). In a product's name it is only ever that, so there it says nothing;
  2. "free" just after a word of rule 5 and not before the whole word "range": that word's part becomes one about the
     thing it names. The word is in the letters a to z, digits and hyphens, or any other that names a food a list rules
     out (`_foods`, below): "בוטנים free", "חמאה free", "eggs, free". After any other Hebrew word "free" is a brand.
     "fre" as the search's last word does as much, but only after such a food, in either language: elsewhere it may be
     "fresh". A word ending in "-free" is one about what stands before;
  3. a size: an amount (at most five digits and three decimals) and a unit, in two words or one; a fraction and a unit
     of kilos or litres; or a unit that stands alone, for one. "וחצי" after kilos or litres adds a half, but not after a
     fraction. It has two forms: the words as typed, and the size word the index files ("1.5kg"; below one, "500g");
  4. a small word: no part;
  5. any other word: itself and, from four characters, itself without a first letter that attaches (ב, ו, ל or מ).
A product holds a part when it holds every word of one of its forms.

A second thing. `adds` is False when the search names a second thing with no "without" of its own, since it cannot be
told from a flavour. A second thing is a word of `also` ("או", "and"), a word "ו" is attached to ("ובוטנים", but not
"וללא" or "וחצי"), or a word with one of `marks` in it ("חלב/סויה"). Beside a "before" word it counts only after the
thing; beside "free", anywhere. The word a "without" names is no second thing, unless it has a mark in it: "ללא
גלוטן/בוטנים" names two itself.

What a product must be without (`Parsed.things`, `_things`). Each thing a "without" names; and, since a wrong reading
could harm someone and "Nothing found" cannot, whatever a list may rule out besides. A list is two words joined by a
word of `also`, "ו" or a mark, not both of which have a "without" of their own: "ללא סוכר או סויה", but not "ללא סוכר
וללא סויה". It is looked for after the first thing or, beside "free", anywhere. In a search with one:
  - the word after "or" is ruled out, whatever it is, or the one after it when it is an "added" word; and so is the word
    before it, for "soy or gluten free";
  - so is each food of the table (`_foods`) the search names, joined or not, where a list is looked for: "ללא סוכר,
    חלב או סויה", "ללא סוכר ושקדים". Here the table has four foods more (`second_things`: butter, cheese, cream and
    yogurt), which nothing else in this module knows but "free" and "fre" (rule 2). One of the four that stands before
    the first "without", with no more than `pauses` between them, is what the shopper wants: "butter cookies, gluten
    free", but not "butter and gluten free", "butter & gluten free" or "butter free, gluten free". A word the table
    lacks may be a flavour: "נטול לקטוז וניל".
A word at the search's end may be half typed. When it is joined, or is a thing after the first, every food whose start
it begins is ruled out too ("ללא סוכר או ס"); and every food there is, when it is a joining word or a second "without"
with nothing after it ("ללא סוכר או", "ללא סוכר וללא"), or begins an "added" word or, right after "אין", "in it". Either
may be half typed too: the "without" anywhere ("sugar free chocolate witho", "ללא סוכר בל"), so "with" holds the list
back until the next word's first letter, and the joining word right after what a "without" names ("ללא סוכר א", "sugar
free o"). So from their first letter on, no list shows a food that the next letters rule out.

Who may say "without" (`fits_without`). A thing is known by the starts of its row in the table, in both languages: the
row with a start the thing starts with or, from four characters, that starts with the thing. A thing with no row is
known by itself; one of `things_whole` by the whole word, and never as a name's last run, which may be cut ("דג" is
fish, "דגנים" cereals). Some words start as a thing does and are another (`others`: "חלבון", protein, is no milk): one
of them is never read as the thing, and as the thing searched for it has no row. Nor is a name's last run, when it is
longer than the start and one of them starts with it: the name may be cut inside that word ("ללא חלבו"). A name is cut
into runs of letters and runs of digits, by the index's own test (`shopper.wordindex`, "Tokens"). It says it is without
the thing (`_says`) in one of these ways:
  - a short form of the row ("ללג", "ל.ג"), but for one of two letters as the last run: "לג" may be "לגבר" cut short;
  - a "said" word, or a lone "ל", before the thing, with an "added" word between them or not. A "ל" right after digits,
    a fraction or "וחצי" is a litre, and says nothing. Right after "מ" it is a millilitre, and opens no "ל.ג" either;
  - for a thing whose row is `carried`, sugar or salt, the same before another thing that "ו" or "and" joins this one
    to ("ללא סוכר ומלח"), or any row's short form that starts with "ל" before "ו" and the thing ("ללת"ס ומלח", but
    not "זירו ומלח"). Any other thing joined so may be in the product: "ללא סוכר ואגוזים" has nuts;
  - "free" after the thing in the letters a to z, but not before a word of `free_otherwise` ("free range", "free from").
    After a Hebrew word it is a brand: "4חט.בוטן+שקד+פיסטוק FREE" has pistachio.
A name is cut in the thing (`_left`) when it ends in the first letters of it after a "without", an "added" word between
them or not: chains cut long names short. A product fits when, in this order:
  - a published name says it, or, for a thing with a row, is cut with three letters or more of the thing left (a thing
    with no row can share them with another: "שומ" is the start of garlic, fat and sesame);
  - its English name is shown, no published name calls it low in the thing, and that English name says it, or a
    published name is cut in the thing, one letter enough, and any name of the model's says it.
So a name cut at "without" itself, with no letter of what, tells nothing beside a hidden name of the model's, which may
guess; and a name held back from the pages, whose entry shows no English, finds a product and vouches for nothing.

No near match (`takes_near`). A search about a diet, or that names a thing to avoid, gets none: a wrong one could harm
someone, and "Nothing found" cannot, so the rule is wide. It is a search with one of these:
  - a word that holds one of `diet_inside` ("free") or ends in "less", or that is one of `diet_whole` ("w/o", "0%");
  - a run of letters, or all of a word's letters read as one ("ל.ג" as "לג"), that is a short form of any row, a "said"
    word in Hebrew, or one of `diet_typed`. As typed alone: "מלא", whole wheat, less its first letter is "לא";
  - a run of letters, as it stands or without one letter that attaches, or two ("שמבוטנים"), that begins as a thing in
    the table does or one of `diet_things`, the other foods people avoid by name, and is none of `others`, or that is
    one of `things_whole` or `spelled_whole` (`_foods`). So no way of saying "without" has to be known: "נקי מבוטנים",
    "peanut safe". Both lists hold some foods as labels misspell them ("שמשום", "פסטוק"), whole where a start would take
    another word: "פסטו" is pesto, "אגזמה" eczema. "לקטז" stands with lactose itself, since a label cut in it says the
    same; a label cut in another ("ללא קופ") may be about something else;
  - a run of letters, as it stands or without one letter that attaches, that is a "before" or a "low" word or one of
    `diet_words`, or begins as one of `diet` or `diet_inside` does ("לל" opens the short forms).
A run begins so (`_begins`) when it starts with the start or, from four characters, is itself the beginning of it
("vega", "hazel"): so near matches do not come and go while such a word is typed.

The search (`search`, and `_rules` for all but what follows "Nothing found", below). The word index's own lookup runs
first (`shopper.wordindex.lookup`). Its answer stands, and the looser step reads nothing, when it shows something and
the search has no "without"; when it shows nothing and `adds` is False, so that nothing could be shown; when the search
is sizes alone; and when no word of a part has the two characters the index files, unless the "without" stands before
its thing ("ללא ג"): that search is answered as after a failure, below, while "g free" is a brand. Else the looser step
reads more of the same files, the manifest first.
  - Which files. A form is looked up by its best word (`shopper.wordindex.pick`), and is out when no product has one of
    its words; a part with every form out is held by nobody. A part is read from the files of all its forms, each file
    once; its kind is the worst of theirs and its count the sum. The one part read is the best by kind, then count, then
    place in the search. A part with a form of one-character words alone picks no file, but products must hold it too;
    when every part is such a one ("2 ג x"), the lookup's answer stands, or that of a failure for a "without" search.
  - Matches. The products in those files that hold every part and, by `fits_without`, are without each of `things`. They
    are ranked as the word index ranks, by the words of the first form each holds of each part. Whether the search is
    an English one ("An English search" in `shopper.wordindex`) is asked of it as typed: "without sugar" is, and puts
    "Cola zero sugar" before "Sugar free sweets"; "snack של" is not, though "snack" alone ranks what it finds.
  - The list. Without a "without", the matches. With one, the lookup's products that fit, in their order, each judged by
    its entry in the files read, else by the one the lookup showed; then, when `adds`, the other matches. With a part
    held by nobody there are no matches, and no file is read.
  - A start's first 50. The index keeps no more of a part-typed start. When a start of more is among those the part is
    read from, each asked on its own count, a "without" search reads no word file and is answered as after a failure,
    below, and any other of two parts or more is flagged.
A file that is missing, unreadable or of another shape ("Shapes" in `shopper.wordindex`), a node the search walks
included, ends the step, and nothing is added. The lookup's answer stands; but for a "without" search its products are
still judged, each by the entry the lookup showed, and those that fit are the list, not flagged. A failure may cost such
a list a product that fits; it never leaves one that does not. So the one "without" list left unjudged is that of a
brand of one letter ("g free").

Nothing found. The above has found nothing when it shows no product and is not flagged, every file the looser step asked
for was read, and the search is not sizes alone and names nothing to be without. Only then, and only when today's own
files were read, does a close spelling follow and, when that shows nothing, near matches.

One letter off (`_respelt`). One misspelt word is forgiven, when `search` is given `todays`, today's own list for
another text.
  - The word. A typed word of `SPELL_FROM` letters or more, letters only, that is no unit of a size and starts no listed
    word ("The words by first letter" in `shopper.wordindex`, which says what a letter is). The search must hold exactly
    one; the same word typed twice is two. As misspelt words, the units would find chicken livers for "10 liters".
  - Close spellings. The listed words of that word's own first letter that it is one letter off (`_one_off`): a letter
    of the word missing, a letter extra, two neighbours swapped, or, when the typed word has `WRONG_FROM` letters or
    more, one letter wrong.
  - Tried. The commonest first, a tie to the earlier word by code point; the first `SPELL_TRIES`. Each takes the typed
    word's place, and the search is run again whole: today's own list for that text, the lookup, the looser step; no
    near matches of its own and no second close spelling. The first that shows a product is the answer, as that search
    shows it, and `respelt` says what the search was read as.
  - Never toward a thing to avoid. No list is read for a search that may not show near matches (`takes_near`), nor for
    one with a word, "with" aside, that is the beginning, of two letters or more, of "free" or of a word of `WITHOUT`
    ("rasin fre" may be on its way to "free", "אי שמנתת" to "אין"), nor for one with a word of `without_else`, a row the
    other rules do not know: "minus strawberry". A search that names a thing to be without never comes so far. And no
    spelling is tried when any close spelling, one past the first `SPELL_TRIES` too, would make it a search that may
    not show near matches: the word may be that one, misspelt. "טבעני" is one letter off "טבעוני", vegan, so it is not
    read as "טבעי", natural, either. Nor is one when the misspelt word is one letter off one of the table's starts and
    whole words that keep a search from near matches, of `SPELL_FROM` letters or more (`REFUSED`; those known as typed
    alone, such as "zero", are not among them), whether a name holds it that day or not: "halla" may be "halal".
  - A "without" gone wrong is not read as another word (`_nearly_without`): the food beside it may be the one to avoid.
    "נטולל יוגורט", "free of yogurt" with a letter doubled, would be read as "נטורל יוגורט", natural yogurt. So no
    spelling is tried when the misspelt word is one letter off "free" or a word of `WITHOUT`, a wrong letter counting in
    a word of four letters too ("onion fred"), or begins with a word of `BEFORE` of `RUN_ON_FROM` letters or more, as
    when the next word is run on to it ("בלילימון"). Not so with "אין" or "no", which many words begin with: "אינסטנטט"
    is instant.
  - What is read. The list of each long word's first letter, in the words' order, each once, then what each close
    spelling's search reads. A list that cannot be read, or is of another shape, ends the step with nothing shown by it,
    and so does today's own list when its files cannot be read.

Near matches (`_near`). When nothing is found, no close spelling shows a product, and the search has `NEAR_PARTS` parts
or more and `takes_near`, the products that hold every part but one are shown, the first `NEAR` of them.
  - Here a word is held only as a whole token: as a start, "tub" would find Tuborg. So a word that ends on a part-typed
    start is held by nobody. One that ends on a leaf may be, too, which only the leaf's file tells.
  - Which files. A product that lacks one part holds at least one of any two, so those of the best two parts are read,
    or of the best one when a part is held by nobody, which is then the part lacked. None are, and nothing is shown,
    when two parts are held by nobody, or when fewer parts than that can be looked up.
  - The order. Products that lack the same part stand together: those that lack a size first, then the smallest group,
    then by the part's place in the search. Inside a group they are ranked as the matches are, by the words they hold,
    and by the search as typed whether it is an English one.
"""
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import groupby

from basket.units import plain
from shopper.search import normalize
from shopper.wordindex import (KINDS, MANIFEST, SHOWN, SPELL_FROM, TOP, VERSION, Node, _asked, _is_entry, _is_node,
                               _letter_or_digit, _load, _matches, _name_tokens, _order_key, in_english, lookup,
                               node_key, pick, spell_key)

WORDS: dict = {
    "small": ["של", "עמ"],
    "attached": ["ב", "ו", "ל", "מ"],                    # the letters rule 5 takes off
    "before": {"he": ["בלי", "ללא", "בלא", "נטול", "נטולת", "נטולי", "נטולות", "נטולה", "נטולימ", "ובלי", "וללא",
                      "ובלא", "ונטול", "ונטולת", "ונטולי", "ונטולות", "ונטולה", "ונטולימ"],
               "en": ["no", "without"]},
    "there_is_no": ["אינ", "ואינ"],                      # "without" too, in a search only,
    "inside": ["בו", "בה", "בהמ"],                       # with "in it" after it or not,
    "named_in": ["אול אינ", "קליק אינ", "בילד אינ"],     # but not in these: "All In", "Klik In", "built in"
    "without_else": ["minus", "מינוס", "היעדר", "משולל", "משוללת", "משוללי", "בלעדי",
                     "חסרימ"],                           # other ways to say it, which `_respelt` alone knows
    "said": {"he": ["ללת", "לת"], "en": ["non"]},        # beside the "before" words, in a product's name only
    "added": ["תוספת", "תוספ", "תוס", "תו", "ת", "added"],
    "also": ["או", "and", "or", "nor"],
    "marks": [",", "/", "+", "&", ";"],                  # in a word of a search, it names more than one thing;
    "pauses": [",", ";"],                                # these may stand between what is wanted and a "without"
    "free_otherwise": ["range", "from", "of"],           # after "free" in a name, it says nothing of the word before
    "low": ["דל", "דלת", "מופחת", "מופחתת", "מופחתי", "low", "reduced"],
    "units": {"kg": ["קילו", "קילוגרמ", "קג", "kilo", "kilos", "kg"],
              "l": ["ליטר", "ליטרימ", "ל", "liter", "liters", "litre", "litres", "l"],
              "g": ["גרמ", "גר", "ג", "gram", "grams", "g"],
              "ml": ["מיליליטר", "מל", "ml"]},
    "alone": ["קילו", "קילוגרמ", "ליטר", "kilo", "liter", "litre"],
    "fractions": {"0.5": ["חצי", "half"], "0.25": ["רבע", "quarter"]},
    "half_more": "וחצי",
    "vav": "ו",                                          # "and", attached
    "lamed": "ל",                                        # alone in a name, "ללא" cut short, or a litre;
    "mem": "מ",                                          # right after this, a millilitre
    "things": [{"starts": ["גלוטנ", "gluten"], "short": ["ללג", "לג"]},
               {"starts": ["סוכר", "sugar"],
                "short": ["ללס", "ללתס", "ללתסכ", "לס", "לתס", "זירו", "zero", "unsweetened"], "carried": True},
               {"starts": ["מלח", "salt"], "short": ["ללתמ", "ללמ", "unsalted"], "carried": True},
               {"starts": ["לקטוז", "לקטז", "lactose"], "short": []},
               {"starts": ["חלב", "milk", "dairy"], "short": []},
               {"starts": ["בוטנ", "peanut"], "short": []},
               {"starts": ["אגוז", "nut"], "short": []},
               {"starts": ["ביצ", "egg"], "short": []},
               {"starts": ["סויה", "soy"], "short": []},
               {"starts": ["שומנ", "fat"], "short": []},
               {"starts": ["קפאינ", "caffeine"], "short": ["decaf"]},
               {"starts": ["אלכוהול", "alcohol"], "short": []}],
    "others": ["סוכרלוז", "סוכרזית", "סוכריה", "סוכריו", "סוכריי", "סוכרית", "חלבונ", "חלבה", "eggplant",
               "nutmeg"],                                # never a thing above
    "diet": ["לל", "טבעונ", "טיבעונ", "צמחונ", "צמחי", "כשר", "פסח", "חלאל", "פרוו", "פרוה", "פארוו", "צליאק", "רגיש",
             "גלוטנ", "vegan", "vegetarian", "veggie", "plant", "kosher", "passover", "halal", "parve", "pareve",
             "gluten", "celiac", "coeliac", "sensitiv", "intoleran", "diabet", "כשלפ", "pesach", "ויגנ", "ויגאנ",
             "keto", "קטוג", "diet", "דיאט", "non", "low", "מופחת", "דייאט", "דייט", "צימחונ", "צימחי"],
    "diet_things": ["שומשומ", "שקד", "לוז", "קשיו", "פיסטוק", "פקאנ", "מקדמי", "קוקוס", "חיטה", "חיטימ", "כוסמ",
                    "שיפונ", "שעורה", "שיבולת", "דגימ", "חרדל", "טחינ", "סלרי", "תורמוס", "שרימפס", "סרטנ", "חסילונ",
                    "צדפ", "סולפיט", "גופרית", "sesame", "almond", "hazelnut", "cashew", "walnut", "pistachio", "pecan",
                    "macadamia", "coconut", "wheat", "spelt", "rye", "barley", "oat", "fish", "mustard", "tahini",
                    "celery", "lupin", "shrimp", "prawn", "crab", "lobster", "shellfish", "sulphite",
                    "sulfite",                           # beside the things above, for `takes_near` and `_things`
                    "בטנימ", "שמשומ", "שומשמ", "שבולת", "גולטנ", "פאקנ", "כסמינ", "קוקס", "חיטת", "shugar",
                    "tahina"],                           # and, as "לקטז" above, some of them misspelled on labels
    "things_whole": ["דג"],                              # and these, whole: cereals start with it;
    "spelled_whole": ["דגי", "פסטוק", "פסטוקי", "פסטוקימ", "אגז", "אגזי", "אגזימ", "בצימ", "קוסמינ",
                      "קופאינ"],                         # and these: another word starts so, or is the start of one
    "second_things": ["חמאה", "חמאת", "גבינ", "שמנת", "שמנית", "יוגור", "יוגרט", "butter", "chees", "cream", "yogur",
                      "yoghur"],                         # and these, for `_things` alone
    "diet_inside": ["free", "allerg", "אלרג"],           # these anywhere in a word
    "diet_words": ["not", "חסר", "חסרי", "חסרת", "gf", "דלי", "דלות", "קטו", "נקי", "נקייה", "נקיות", "נקיימ", "פחות",
                   "מהדרינ", "בדצ", "קיטו"],             # these whole, not as starts
    "diet_typed": ["לא", "ולא", "שלא", "אינ", "ואינ", "שאינ", "אינו", "אינה", "אינמ", "איננ", "שאינו", "שאינה", "שאינמ",
                   "שאיננ", "בלג", "בלס", "אפס", "safe", "veg"],     # these whole, and no letter taken off to find them
    "diet_whole": ["w/o", "0", "0%", "0.0", "0.0%"],     # these as the whole of a word, marks and all
    "diet_attached": ["ו", "ה", "ל", "ב", "ש", "מ", "כ"],     # the letters `takes_near` takes off
}
BEFORE = frozenset(WORDS["before"]["he"] + WORDS["before"]["en"])
WITHOUT = BEFORE | frozenset(WORDS["there_is_no"])                  # in a search
WITHOUT_ELSE = frozenset(WORDS["without_else"])                     # and these, for `_respelt` alone
CUT = frozenset(WORDS["before"]["he"] + WORDS["said"]["he"])        # after which a name may be cut in the thing
SAID = CUT | BEFORE | frozenset(WORDS["said"]["en"])
UNIT = {word: unit for unit, words in WORDS["units"].items() for word in words}
FRACTION = {word: Decimal(amount) for amount, words in WORDS["fractions"].items() for word in words}
HALVES = frozenset(FRACTION) | {WORDS["half_more"]}                 # before a "ל", what makes it a litre, as digits do
SMALLER = {"kg": "g", "l": "ml"}                                    # what less than one kilo or litre is written in
SHORT_LAMED = frozenset(word for row in WORDS["things"] for word in row["short"] if word.startswith(WORDS["lamed"]))
SHORT = frozenset(word for row in WORDS["things"] for word in row["short"])
AS_TYPED = SHORT | frozenset(WORDS["said"]["he"]) | frozenset(WORDS["diet_typed"])        # stop near matches as typed
AVOIDED = (*(start for row in WORDS["things"] for start in row["starts"]), *WORDS["diet_things"])
LISTED = (*AVOIDED, *WORDS["second_things"])                        # what a list rules out
WHOLE = (*WORDS["things_whole"], *WORDS["spelled_whole"])           # and these, by the whole word alone
EITHER = frozenset(WORDS["also"]) - {"and"}                         # "or": what stands beside it is ruled out
MARK = re.compile("[" + re.escape("".join(WORDS["marks"])) + "]")
APART = re.compile(f"({MARK.pattern})")                             # as MARK, to split by and keep the marks
OTHERS = tuple(WORDS["others"])
NOT_NEAR = BEFORE | frozenset(WORDS["low"]) | frozenset(WORDS["diet_words"])
DIET = (*WORDS["diet"], *WORDS["diet_inside"])
REFUSED = tuple(word for word in (*DIET, *AVOIDED, *WHOLE, *NOT_NEAR) if len(word) >= SPELL_FROM)   # known misspelt
ATTACHED_FROM = 4                    # the characters a word needs for its first letter to come off
START_FROM = 4                       # the characters a half-typed thing, or word of a diet, needs to be known
LEFT_ENOUGH = 3                      # the letters of the thing a cut name needs to say it alone
LAST_ENOUGH = 3                      # the letters a short form needs to say it as a name's last run
NEAR = 10                            # the near matches shown, at most
NEAR_PARTS = 3                       # the parts a search needs to have any
WRONG_FROM = 5                       # the letters a typed word needs for one wrong letter in it to be forgiven
SPELL_TRIES = 3                      # the close spellings a search is run again with, at most
RUN_ON_FROM = 3                      # the letters a "before" word needs to be known with the next word run on to it
AMOUNT = re.compile(r"([0-9]{1,5}(?:\.[0-9]{1,3})?)(.*)")           # and what is joined to it
LATIN = re.compile(r"[a-z0-9-]+")
ENGLISH = re.compile(r"[a-z]+")
FREE = "-free"
HALF_FREE = "fre"                    # as a search's last word


@dataclass(frozen=True)
class Part:
    """What a product must hold (the module's docstring, "Parts")."""
    forms: tuple[tuple[str, ...], ...]   # a product holds the part in any one form, by holding all the form's words
    without: bool = False                # forms is then the one word of the thing
    size: bool = False


@dataclass(frozen=True)
class Parsed:
    parts: tuple[Part, ...]
    adds: bool                           # False: a second thing with no "without" of its own, so nothing is added
    things: tuple[str, ...]              # what a product must be without; none when the search has no "without"


def parse(words: Sequence[str]) -> Parsed:
    """The parts of a normalised search's words, whether the looser step may add products, and what a product must be
    without (the module's docstring, "Parts" to "What a product must be without")."""
    parts = []
    things = set()                       # the places of the words a "without" names
    said = set()                         # and of the words that say it
    since = len(words)                   # the place a second thing counts from
    ordinary_at = None                   # the place of the word the last part was made of, by rule 5
    at = 0
    while at < len(words):
        word = words[at]
        size = _size(words, at)
        if word in WITHOUT and at + 1 < len(words) and not _in_name(words, at):
            thing = _named_at(words, at)
            parts.append(Part(((words[thing],),), without=True))
            things.add(thing)
            said.update(range(at, thing))
            since = min(since, thing + 1)
            at = thing + 1
        elif ordinary_at == at - 1 and _free(words, at):
            parts[-1] = Part(((words[at - 1],),), without=True)
            said.add(at)
            things.add(at - 1)
            since = 0
            at += 1
        elif word.endswith(FREE) and word != FREE:
            parts.append(Part(((word.removesuffix(FREE),),), without=True))
            things.add(at)
            since = 0
            at += 1
        elif size:
            used, filed = size
            parts.append(Part((tuple(words[at:at + used]), (filed,)), size=True))
            at += used
        else:
            if word not in WORDS["small"]:
                parts.append(Part(_forms(word)))
                ordinary_at = at
            at += 1
    second = any(_several(word) if place in things else place >= since and _second(word)
                 for place, word in enumerate(words))
    named = dict(zip(sorted(things), (part.forms[0][0] for part in parts if part.without)))
    ruled_out = _things(words, named, said, since, ordinary_at == len(words) - 1) if named else ()
    return Parsed(tuple(parts), not second, ruled_out)


def _in_name(words: Sequence[str], at: int) -> bool:
    """Whether the word at a place is the "In" of a name with the word before it: "אול אין"."""
    return " ".join(words[max(at - 1, 0):at + 1]) in WORDS["named_in"]


def _named_at(words: Sequence[str], at: int) -> int:
    """The place of the thing that the "without" at a place names: the word after it, but for "in it" after "אין" and
    an "added" word, which may stand between when a word follows them."""
    thing = at + 1
    if words[at] in WORDS["there_is_no"] and words[thing] in WORDS["inside"] and thing + 1 < len(words):
        thing += 1
    if words[thing] in WORDS["added"] and thing + 1 < len(words):
        thing += 1
    return thing


def _free(words: Sequence[str], at: int) -> bool:
    """Whether the word at a place is "free", or "fre" half typed, and says "without" of the word before it (the
    module's docstring, "Parts", 2)."""
    after, food = _at(words, at + 1), _foods(words[at - 1], LISTED) != []
    if words[at] == HALF_FREE:
        return food and after == ""
    return words[at] == "free" and after != "range" and (food or LATIN.fullmatch(words[at - 1]) is not None)


def _things(words: Sequence[str], named: Mapping[int, str], said: set[int], since: int,
            ordinary: bool) -> tuple[str, ...]:
    """What a product must be without (the module's docstring, "What a product must be without"), each once. `named` is
    what a "without" names, by its place, `said` the places of the words that say it, and `ordinary` whether the last
    word is one of rule 5."""
    found = [piece for thing in named.values() for piece in list(filter(None, MARK.split(thing))) or [thing]]
    several = len(found) > 1
    row = []                             # each word, whether a "without" is its own, and how it is joined to the last:
    joined = 0                           # 0 not at all, 1 by a pause, 2 by "and" or another mark, 3 by "or"
    for place in range(max(since - 1, 0), len(words)):
        own = place in named or place in said
        joined = max(joined, 2 * _attached(words[place]))
        for piece in APART.split(named.get(place, words[place])):
            if piece in WORDS["marks"]:
                joined = max(joined, 1 if piece in WORDS["pauses"] else 2)
            elif not own and (piece in WORDS["also"] or piece == WORDS["vav"]
                              or (piece in WITHOUT and not _in_name(words, place))):
                joined = max(joined, 3 if piece in EITHER else 2)
            elif piece:
                row.append((piece, own, joined))
                joined = 0
    listed = False
    for at, (word, own, how) in enumerate(row):
        if how and not (own and (at == 0 or row[at - 1][1])):
            listed = True
            after = at + 1 if word in WORDS["added"] and at + 1 < len(row) else at
            beside = [row[at - 1], row[after]] if at else [row[after]]
            found += [other for other, its_own, _ in beside if how == 3 and not its_own]
    first = next((at for at, (_, own, _) in enumerate(row) if own), 0)
    for at, (word, own, _) in enumerate(row):
        if own or listed:
            # butter cookies, a pause at most before the first "without", are what is wanted; "butter free," is not,
            # though its mark, glued on, keeps the "free" from being read as one
            wanted = at < first and all(how < 2 for _, _, how in row[at + 1:first + 1]) and not (
                word.endswith(FREE) or row[at + 1][0] == "free")
            found += _foods(word, AVOIDED if wanted else LISTED)
    if ordinary and row and not _in_name(words, len(words) - 1):
        beside = len(row) > 1 and row[-2][1]
        if any(word.startswith(row[-1][0]) for word in [*WITHOUT, *(WORDS["also"] if beside else [])]):
            joined = 1                   # a "without" half typed or, right after what one names, a joining word
    last, own, how = row[-1] if not joined else ("", False, joined)    # a joining word with nothing after it
    if how or (own and several):
        found += _on_the_way(last, own and "".join(words[-2:-1]) in WORDS["there_is_no"])
    return tuple(dict.fromkeys(found))


def _on_the_way(word: str, inside: bool) -> list[str]:
    """The foods of the table that a search's last word may become: all of them for "", on the way to "added" and,
    with `inside`, right after "אין", on the way to "in it"."""
    runs = _runs(word)
    typed = runs[-1] if runs else ""
    if len(runs) == 1 and _attached(word):
        typed = typed[1:]
    if any(between.startswith(typed) for between in WORDS["added"] + (WORDS["inside"] if inside else [])):
        typed = ""
    return [start for start in LISTED + WHOLE if start.startswith(typed)]


def _forms(word: str) -> tuple[tuple[str, ...], ...]:
    if len(word) >= ATTACHED_FROM and word[0] in WORDS["attached"]:
        return (word,), (word[1:],)
    return ((word,),)


def _several(word: str) -> bool:
    """Whether a word names more than one thing by itself: "חלב/סויה"."""
    return any(mark in word for mark in WORDS["marks"])


def _attached(word: str) -> bool:
    """Whether "and" is attached to a word."""
    return word.startswith(WORDS["vav"]) and word not in WITHOUT and word != WORDS["half_more"]


def _second(word: str) -> bool:
    """Whether a word names a second thing (the module's docstring, "A second thing")."""
    attached = _attached(word)
    return attached or word in WORDS["also"] or _several(word)


def _at(words: Sequence[str], place: int) -> str:
    """The word at a place, or "" past the last."""
    return words[place] if place < len(words) else ""


def _size(words: Sequence[str], at: int) -> tuple[int, str] | None:
    """How many words from the place `at` make a size, and the size word the index files; None when they make none."""
    word, after = words[at], _at(words, at + 1)
    typed = AMOUNT.fullmatch(word)
    if typed:
        amount, unit, used = Decimal(typed[1]), UNIT.get(typed[2] or after), 1 if typed[2] else 2
    elif word in FRACTION and UNIT.get(after) in SMALLER:
        amount, unit, used = FRACTION[word], UNIT[after], 2
    elif word in WORDS["alone"]:
        amount, unit, used = Decimal(1), UNIT[word], 1
    else:
        return None
    if unit is None:
        return None
    if unit in SMALLER:
        if word not in FRACTION and _at(words, at + used) == WORDS["half_more"]:
            amount, used = amount + Decimal("0.5"), used + 1
        if amount < 1:
            amount, unit = amount * 1000, SMALLER[unit]
    return used, plain(amount) + unit


def _kind(char: str) -> str:
    """"letter", "digit" or "": the index's own test, and `str.isalpha`, which is true of the categories L alone."""
    if not _letter_or_digit(char):
        return ""
    return "letter" if char.isalpha() else "digit"


def _runs(name: str) -> list[str]:
    """A normalised name's runs of letters and runs of digits, in order."""
    return ["".join(run) for kind, run in groupby(name, _kind) if kind]


@dataclass(frozen=True)
class _Thing:
    """A thing as names may write it (the module's docstring, "Who may say")."""
    starts: tuple[str, ...]
    short: frozenset[str]
    others: tuple[str, ...]              # the starts of the words that are never it
    row: bool                            # False: known by itself alone
    carried: bool = False                # whether "and" brings it the "without" of the thing before it
    whole: bool = False                  # whether a longer word that starts as it does is another

    def named(self, run: str, last: bool) -> bool:
        """Whether a run of a name is the thing. The last run may be another word cut short, and is then not."""
        if self.whole:
            return run in self.starts and not last
        cut = last and run not in self.starts and any(other.startswith(run) for other in self.others)
        return run.startswith(self.starts) and not run.startswith(self.others) and not cut


def _thing(word: str) -> _Thing:
    """The thing a normalised word of a search names: its row in the table, or the word alone."""
    if word.startswith(OTHERS):
        return _Thing((word,), frozenset(), (), False)
    if word in WORDS["things_whole"]:
        return _Thing((word,), frozenset(), OTHERS, False, whole=True)
    half_typed = len(word) >= START_FROM
    for row in WORDS["things"]:
        if any(word.startswith(start) or (half_typed and start.startswith(word)) for start in row["starts"]):
            return _Thing((*row["starts"], word), frozenset(row["short"]), OTHERS, True, "carried" in row)
    return _Thing((word,), frozenset(), OTHERS, False)


def _says(name: str, thing: _Thing) -> bool:
    """Whether one name says it is without the thing."""
    runs = _runs(name)
    last = len(runs) - 1

    def held(place: int) -> bool:                      # the thing
        return thing.named(_at(runs, place), place == last)

    def joined(place: int) -> bool:                    # the thing, "and" attached to it
        run = _at(runs, place)
        return thing.carried and run.startswith(WORDS["vav"]) and thing.named(run[1:], place == last)

    for at, run in enumerate(runs):
        before, after = runs[at - 1] if at else "", _at(runs, at + 1)
        lamed = run == WORDS["lamed"] and before != WORDS["mem"]                            # never in "250 מ.ל"
        short = run in thing.short and (at < last or len(run) >= LAST_ENOUGH)
        if short or (lamed and run + after in thing.short):
            return True
        if run in SHORT_LAMED and joined(at + 1):
            return True
        if run == "free" and ENGLISH.fullmatch(before) and thing.named(before, False) and (
                after not in WORDS["free_otherwise"]):
            return True
        litre = lamed and before != "" and (before in HALVES or not before.isalpha())       # "1ל", "חצי ל"
        if run in SAID or (lamed and not litre):
            place = at + 2 if after in WORDS["added"] else at + 1
            if held(at + 1) or held(place) or joined(place + 1):
                return True
            if thing.carried and _at(runs, place + 1) == "and" and held(place + 2):
                return True
    return False


def _left(name: str, thing: _Thing) -> int:
    """How many letters of the thing a name cut in it ends with; 0 for any other name."""
    runs = _runs(name)
    ends = [place for place, run in enumerate(runs) if run in CUT]
    rest = runs[ends[-1] + 1:] if ends else []
    if rest and rest[0] in WORDS["added"]:
        rest = rest[1:]
    return len(rest[0]) if len(rest) == 1 and any(start.startswith(rest[0]) for start in thing.starts) else 0


def _low(name: str, thing: _Thing) -> bool:
    """Whether a name calls the product low in the thing, or reduced. A last run that may be another word cut short
    counts as the thing here: in doubt, a product is not said to be without it."""
    runs = _runs(name)
    return any(run in WORDS["low"] and thing.named(after, False) for run, after in zip(runs, runs[1:]))


def fits_without(entry: list, thing: str) -> bool:
    """Whether a name that may vouch for it says a product is without `thing`, a normalised word (the module's
    docstring, "Who may say"). `entry` is a word entry, as `shopper.wordindex` files it."""
    known = _thing(thing)
    published, model = entry[4:4 + entry[3]], entry[4 + entry[3]:]
    left = max((_left(name, known) for name in published), default=0)
    if any(_says(name, known) for name in published) or (known.row and left >= LEFT_ENOUGH):
        return True
    if entry[2] == "" or any(_low(name, known) for name in published):
        return False
    if _says(normalize(entry[2]), known):
        return True
    return left > 0 and any(_says(name, known) for name in model)


def _begins(run: str, starts: tuple[str, ...]) -> bool:
    """Whether a run starts with one of the starts or, from four characters, is itself the beginning of one."""
    return run.startswith(starts) or (len(run) >= START_FROM and any(start.startswith(run) for start in starts))


def _bare(run: str) -> list[str]:
    """A run, then without one letter that attaches, then without two."""
    forms = [run]
    while len(forms) < 3 and forms[-1][:1] in WORDS["diet_attached"]:
        forms.append(forms[-1][1:])
    return forms


def _foods(word: str, starts: tuple[str, ...]) -> list[str]:
    """The foods that a word of a search names, by `starts` or whole, each as the word has it, less the letters
    attached."""
    return [form for run in _runs(word) for form in _bare(run) if form in WHOLE
            or (_begins(form, starts) and not form.startswith(OTHERS))]


def takes_near(words: Sequence[str]) -> bool:
    """Whether a search may show near matches: not one about a diet, or that names a thing to avoid (the module's
    docstring, "No near match")."""
    for word in words:
        runs = _runs(word)
        letters = "".join(run for run in runs if run.isalpha())
        if word in WORDS["diet_whole"] or word.endswith("less") or any(part in word for part in WORDS["diet_inside"]):
            return False
        if not AS_TYPED.isdisjoint([*runs, letters]):
            return False
        if _foods(word, AVOIDED):
            return False
        for run in runs:
            forms = _bare(run)
            if any(form in NOT_NEAR or _begins(form, DIET) for form in forms[:2]):
                return False
    return True


@dataclass(frozen=True)
class Answer:
    """What a search shows (the module's docstring, "The search")."""
    shown: list[list]                    # word entries, at most SHOWN, in order, each product once
    flagged: bool                        # a start's first 50 only, with more that may match
    near: bool                           # the list is near matches: each product lacks one part of the search
    matched: dict[str, tuple[str, ...]]  # barcode -> the words it matched on, for a product the looser step brought
    read: list[str]                      # every key read, in order, each once: the lookup's, then the looser step's
    respelt: str = ""                    # the search it is of, a word in a close spelling, normalised; "": as typed


def search(read: Callable[[str], bytes | None], query: str, today: list[list], today_read: bool = True,
           todays: Callable[[str], list[list] | None] | None = None) -> Answer:
    """The list a search shows, the looser step included (the module's docstring, "The search"). `read` gives a site
    key's bytes, or None when the file cannot be had. `today_read` is False when today's own files could not be read:
    then there is neither a close spelling nor a near match. `todays` gives the list today's search shows for another
    text, or None when its files cannot be read; without it no close spelling is tried."""
    keys: list[str] = []
    found, nothing, near = _rules(read, query, today, keys)
    if not nothing or not today_read:
        return found
    if todays is not None:
        respelt = _respelt(read, normalize(query).split(" "), todays, keys)
        if respelt is not None:
            return respelt
    if near is None:
        return replace(found, read=list(dict.fromkeys(keys)))
    close = _near(read, *near, keys)
    return Answer([item for item, _ in close], False, bool(close), {item[0]: by for item, by in close},
                  list(dict.fromkeys(keys)))


def _rules(read: Callable[[str], bytes | None], query: str, today: list[list],
           keys: list[str]) -> tuple[Answer, bool, tuple | None]:
    """What the lookup and the looser step show for a search, near matches aside; whether that is nothing found, which
    a close spelling or near matches may then follow (`last`, below); and what `_near` takes when the search may have
    near matches: the manifest, the parts and whether the search is an English one. The keys read are added to
    `keys`."""
    found = lookup(read, query, today)
    typed = normalize(query)
    words, english = typed.split(" "), in_english(typed)
    parsed = parse(words)
    parts = parsed.parts
    things = parsed.things
    keys += found.read

    def answer(shown: list[list] = found.shown, flagged: bool = found.flagged, matched: dict | None = None) -> Answer:
        return Answer(shown, flagged, False, matched or {}, list(dict.fromkeys(keys)))

    def last(given: Answer, near: tuple | None = None) -> tuple[Answer, bool, tuple | None]:
        """An answer no read failed on. It is nothing found when it has no product, is not flagged, and the search names
        nothing to be without: a search that does gets neither a close spelling nor near matches."""
        return given, not (given.shown or given.flagged or things), near

    filed = {word for part in parts for form in part.forms for word in form if len(word) >= 2}
    if all(part.size for part in parts):                     # no word of it is misspelt
        return answer(), False, None
    if found.shown and not things:
        return last(answer())
    if not found.shown and not parsed.adds:                  # nothing to judge, and nothing to add
        return last(answer())

    def judged(held: Mapping[str, list]) -> list[list]:
        """The lookup's products that fit, each by its entry in the files read, else by the one the lookup showed."""
        return [item for item in (held.get(item[0], item) for item in found.shown) if _fits(item, things)]

    def failed() -> Answer:
        """What is left when there is no file to read, or it cannot be had, or holds a start's first 50 and no more."""
        return answer(judged({}), False) if things else answer()

    if not filed:                                            # "ללא ג"; but "g free" is a brand, and stands
        return last(answer() if WITHOUT.isdisjoint(words) else failed())
    manifest = _manifest(read, filed, keys)
    if manifest is None:
        return failed(), False, None
    nodes = [_nodes(manifest, part) for part in parts]
    picked = [] if None in nodes else min(filter(None, nodes), key=_cost, default=None)
    if picked is None:                                       # no part has a file to read
        return last(failed())
    first_only = any(node.kind == "start" and node.count > TOP for node in picked)
    if first_only and things:
        return last(failed())
    held = _entries(read, picked, keys)
    if held is None:
        return failed(), False, None

    toks = {code: _name_tokens(item) for code, item in held.items()}
    matched = {}
    for code, item in held.items():
        forms = [next((form for form in part.forms if _matches(form, toks[code])), None) for part in parts]
        if None not in forms and _fits(item, things):
            matched[code] = tuple(word for form in forms for word in form)
    kept = judged(held)

    def place(code: str) -> tuple:
        asked = _asked(matched[code], english)
        return _order_key(" ".join(matched[code]), matched[code], held[code], toks[code], asked)

    others = matched.keys() - {item[0] for item in found.shown} if parsed.adds else ()
    brought = sorted(others, key=place)[:SHOWN - len(kept)]
    may_near = len(parts) >= NEAR_PARTS and takes_near(words)      # beside what `last` asks: nothing shown or flagged
    return last(answer(kept + [held[code] for code in brought], first_only and len(parts) > 1,
                       {code: matched[code] for code in brought}),
                (manifest, parts, english) if may_near else None)


def _one_off(typed: str, word: str, wrong_from: int = WRONG_FROM) -> bool:
    """Whether a typed word is one letter away from a word: a letter of it missing, a letter extra, two neighbours
    swapped or, in a typed word of `wrong_from` letters or more, one letter wrong."""
    short, long = sorted((typed, word), key=len)
    if len(long) - len(short) == 1:
        return any(long[:at] + long[at + 1:] == short for at in range(len(long)))
    differ = [at for at in range(len(typed)) if typed[at] != word[at]] if len(typed) == len(word) else []
    if len(differ) == 1:
        return len(typed) >= wrong_from
    return len(differ) == 2 and differ[1] == differ[0] + 1 and typed[differ[0]] == word[differ[1]] and (
        typed[differ[1]] == word[differ[0]])


def _half_without(word: str) -> bool:
    """Whether a typed word is the beginning, two letters or more, of "free" or of a word of `WITHOUT`; "with" is a
    word."""
    return len(word) >= 2 and word != "with" and any(whole.startswith(word) for whole in (*WITHOUT, "free"))


def _nearly_without(word: str) -> bool:
    """Whether a typed word that no name has may be a "without" gone wrong: one letter off "free" or a word of
    `WITHOUT`, a wrong letter counting from SPELL_FROM letters here, or one that begins with a word of `BEFORE` of
    RUN_ON_FROM letters or more, the next word run on to it."""
    return any(_one_off(word, said, SPELL_FROM) for said in (*WITHOUT, "free")) or any(
        word.startswith(before) for before in BEFORE if len(before) >= RUN_ON_FROM)


def _respelt(read: Callable[[str], bytes | None], words: Sequence[str], todays: Callable[[str], list[list] | None],
             keys: list[str]) -> Answer | None:
    """The list of the first close spelling that finds products (the module's docstring, "One letter off"), or None.
    The keys read are added to `keys`."""
    if not takes_near(words) or any(_half_without(word) for word in words):
        return None
    if not WITHOUT_ELSE.isdisjoint(words):
        return None
    long = [word for word in words if len(word) >= SPELL_FROM and word.isalpha() and word not in UNIT]
    lists = {}
    for key in dict.fromkeys(spell_key(word[0]) for word in long):
        lists[key] = _load(read, key, keys)
        if not _is_spellings(lists[key]):
            return None
    unknown = [word for word in long if not any(known.startswith(word) for known in lists[spell_key(word[0])])]
    if len(unknown) != 1:
        return None
    [word], listed = unknown, lists[spell_key(unknown[0][0])]
    if _nearly_without(word) or any(_one_off(word, refused) for refused in REFUSED):
        return None
    close = sorted((known for known in listed if _one_off(word, known)), key=lambda known: (-listed[known], known))
    searches = [[known if typed == word else typed for typed in words] for known in close]
    if not all(takes_near(respelt) for respelt in searches):     # the word may be a thing to avoid, misspelt
        return None
    for respelt in searches[:SPELL_TRIES]:
        text = " ".join(respelt)
        today = todays(text)
        if today is None:
            return None
        found, _, _ = _rules(read, text, today, keys)
        if found.shown:
            return replace(found, read=list(dict.fromkeys(keys)), respelt=text)
    return None


def _is_spellings(value) -> bool:
    """A letter's words: an object of whole numbers of one or more (`true` is none), as "Shapes" in
    `shopper.wordindex` has them."""
    return isinstance(value, dict) and all(type(count) is int and count >= 1 for count in value.values())


def _near(read: Callable[[str], bytes | None], manifest: Mapping, parts: Sequence[Part], english: bool,
          keys: list[str]) -> list[tuple[list, tuple[str, ...]]]:
    """The near matches in order, each with the words of the parts it holds (the module's docstring, "Near matches");
    none when a file cannot be read. `english` is whether the search as typed is an English one."""
    nodes = [_nodes(manifest, part, whole=True) for part in parts]
    nowhere = nodes.count(None)
    wanted = 1 if nowhere else 2
    best = sorted(filter(None, nodes), key=_cost)[:wanted]
    if nowhere > 1 or len(best) < wanted:
        return []
    held = _entries(read, [node for picked in best for node in picked], keys)
    if held is None:
        return []
    groups = [[] for _ in parts]                             # by the place of the part they lack
    for item in held.values():
        toks = _name_tokens(item)
        whole = {token for name in toks for token in name}
        forms = [next((form for form in part.forms if whole.issuperset(form)), None) for part in parts]
        if forms.count(None) == 1:
            by = tuple(word for form in forms if form for word in form)
            place = _order_key(" ".join(by), by, item, toks, _asked(by, english))
            groups[forms.index(None)].append((place, item, by))
    places = sorted(range(len(parts)), key=lambda place: (not parts[place].size, len(groups[place]), place))
    return [(item, by) for place in places for _, item, by in sorted(groups[place])][:NEAR]


def _fits(item: list, things: Iterable[str]) -> bool:
    return all(fits_without(item, thing) for thing in things)


def _manifest(read: Callable[[str], bytes | None], words: Iterable[str], keys: list[str]) -> dict | None:
    """The manifest, or None when it cannot be had, or when it or a node on the way to one of the words is of another
    shape."""
    manifest = _load(read, MANIFEST, keys)
    if not isinstance(manifest, dict) or type(manifest.get("v")) is not int or manifest["v"] != VERSION:
        return None
    nodes = manifest.get("nodes")
    if not isinstance(nodes, dict):
        return None
    starts = {word[:end] for word in words for end in range(2, len(word) + 1)}
    return manifest if all(_is_node(nodes[start]) for start in starts if start in nodes) else None


def _nodes(manifest: Mapping, part: Part, whole: bool = False) -> list[Node] | None:
    """The nodes whose files hold every product that holds the part: each form's, each once. None when nobody holds it;
    none to read when a form's words are all of one character. With `whole`, a word is held only as a whole token."""
    found = {}
    for form in part.forms:
        if all(len(word) < 2 for word in form):
            return []
        node = None if whole and any(_starts_only(manifest, word) for word in form) else pick(manifest, form)
        if node:
            found[node] = None
    return list(found) or None


def _starts_only(manifest: Mapping, word: str) -> bool:
    """Whether the manifest tells that products have words that start with this one and none that is it."""
    node = pick(manifest, [word])
    return node is not None and node.kind == "start"


def _cost(nodes: Sequence[Node]) -> tuple[int, int]:
    """What a part's files are chosen by, the least first: the worst of their kinds, then their products."""
    return max((KINDS.index(node.kind) for node in nodes), default=0), sum(node.count for node in nodes)


def _entries(read: Callable[[str], bytes | None], nodes: Iterable[Node], keys: list[str]) -> dict[str, list] | None:
    """The products the nodes' files hold, by barcode, each once; None when a file cannot be read."""
    held = {}
    for node in nodes:
        for part in range(node.parts) if node.parts else [None]:
            items = _load(read, node_key(node.prefix, part), keys)
            if not isinstance(items, list) or not all(_is_entry(item) for item in items):
                return None
            for item in items:
                held.setdefault(item[0], item)
    return held
