# A looser search when nothing matches (q88) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships."

**Goal:** a search that finds nothing today finds the product when a small word, an attached letter, a size word or one odd word is in the way, and a search for something "without" an ingredient stops listing products that have it.

**Architecture:** today's search stays as it is: `wordsFor` in the script and `lookup` in its Python twin are not edited, but for one repair (Task 1). A new function wraps each, `looserFor` in `src/shopper/static/search.js` and `search` in a new module, `src/shopper/looser.py`: it asks today's search first and, on an empty list or a "without" search, reads one or two more of the word files the site already publishes. The words both twins know are one table, kept in Python and copied into the script as JSON, as the `NORMALIZE` table is.

**Tech stack:** plain JavaScript (no library), Python 3.13 standard library, pytest, Node for the script's tests (CI pins 22.11.0), `scripts/mutation_check.py`. No new dependency.

**Spec:** [looser-search.md](looser-search.md). Executors read both.

## Premises checked (23 December 2026)

| Premise | Result | Source |
|---|---|---|
| main is what is live | dccfcf0, deployed 22 December; the branch q88-looser-search is cut from it | `git worktree list`; the deploy's record |
| The baseline is clean | 4,985 planted bugs, none stale; `tests/test_wordindex.py` 45 passed (6 s), `tests/test_search_js.py` 233 passed (21 s) | run in this worktree |
| The full suite's baseline | 4,573 tests and 1 skipped, 99.91% coverage | README, from CI on 22 December |
| The rules below give the design's figures | 41 practice searches gained, none lost; no list moved outside "without" searches; seven products gone in the 11 that are, none searched for | a prototype following these rules to the letter, over the site's own files |
| The "without" rule keeps what fits and drops what does not | the design's table of 30 searches by hand | the same prototype |
| A held name can be told in the index | a word entry's English is "" for one | `shopper.wordindex.entry`; the design's file layout |
| The plan was reviewed | twice, independently, 23 December: 3 Critical and 10 Important, then 1 and 5 on the changes; each reproduced or read at its source, then folded in here and in the design | the reviews, kept in the project's records |
| `lookup` has one caller outside tests | `offline/names/score.py:167`; the site's build uses only `files` | grep |
| No file the index publishes changes | the rules read names and sizes already filed | `shopper.wordindex.entry` |
| Lambda's memory and time do not change | the site run neither imports `looser` nor writes another file | the same; read again on the first morning |

## Owner-run steps

| Step | Task | Cost | Go point |
|---|---|---|---|
| Merge into main and push | 6 | none | after the whole-branch review and a green CI |
| Deploy with `sam deploy` (needs an AWS sign-in to this project's profile) | 6 | none | after that day's site run, on its own go |
| Look at the live search on a phone | 6 | none | the first morning after the deploy |

Nothing here spends on a paid service. The held-out scoring and the scorecard come after, under [product-names-plan.md](product-names-plan.md), Task 22.

## Parallel work

None. Every task edits `search.js`, the pinned page bytes and `scripts/mutation_check.py`, and each rests on the one before.

## Global Constraints

- **Worktree:** `../il-grocery-prices-q88`, branch `q88-looser-search`. `PY` is `../il-grocery-prices/.venv/bin/python`.
- **Today's search does not change:** for a search with something in today's list that is not a "without" search, the products and their order are today's, exactly.
- **The index does not change:** `git diff main -- src/shopper/build.py src/basket template.yaml site-template.yaml` prints nothing at the end, and no word file's bytes move in the golden pin.
- **The twins agree.** The Python function and the script give the same products, order, `flagged`, `near`, `matched` and keys read, on every shared case.
- **A failed read ends the looser step** and today's answer stands. A failure never drops a product, but on a "without" search, whose products are then judged by the names today's search has for them (Deviations, Task 4b).
- **Words compare after `normalize`:** final letters are plain in every constant, test and planted bug.
- **`search.js` stays ASCII.** Hebrew in it is JSON with backslash-u escapes, written by a script, never typed. After any edit, `LC_ALL=C grep -c '[^ -~	]' src/shopper/static/search.js` prints 0.
- **Golden repin:** a task that edits `search.js` runs `tests/test_golden_90.py` and sees it fail on the pin alone, repins (`GOLDEN_90_REPIN=1 $PY -m pytest tests/test_golden_90.py -k pinned`), and checks with `git diff` that only `search.js`'s lines moved.
- **Planted bugs:** one for every rule and bound, named `"<the rule> (q88 <part>)"`, at the end of `MUTATIONS`. New targets: `SHOP_LOOSER = ("src/shopper/looser.py", ["tests/test_looser.py"])` and `SEARCH_JS_FOR_LOOSER = ("src/shopper/static/search.js", ["tests/test_looser_js.py"])`. An older entry whose text moved is re-pointed and named in the commit. The staleness check prints none stale before each commit.
- **Heavy runs** (a planted-bug group, the golden) go one at a time through the lock script the brief names. The full suite runs on CI, after each task's push of this branch.
- **Page words** pass `shopper.words.NEVER` and hold no "we", "our" or "us". Docs have no "we".
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file. Nobody reads or scores the held-out half.

## Review Focus

1. **Two things ruled out** ("ללא גלוטן ובוטנים", "no gluten or soy"): nothing holding the second thing is ever added. (Task 3)
2. **A half-typed "without" search:** a start stored as its first 50 only cannot bring others in, so nothing is added; today's products are judged by the names today's search has for them (Deviations, the fix wave). (Task 3)
3. **A word file that does not load** during a "without" search: today's products, judged the same way (Deviations, Task 4b); and no near line about a list nobody could read. (Tasks 3 and 4)
4. **An English near match keeps its English name,** though the product lacks one of the words typed. (Task 4)
5. **A quick typist:** an old search's slower answer never replaces a newer one's, with more files to wait for. (Task 4)

## Files

| File | Responsibility | Task |
|---|---|---|
| `src/shopper/looser.py` (new) | the word table, a search's parts, the "without" phrase, the looser search | 2, 3, 4 |
| `src/shopper/static/search.js` | the script's twin of it, and the page's lines | 1 to 4 |
| `src/shopper/wordindex.py`, `src/shopper/check.py` | the repair only | 1 |
| `offline/names/score.py` | rows B and C score the looser search | 5 |
| `tests/test_looser.py`, `tests/test_looser_js.py` (new) | the module's tests; the script held to it, and the page | 2, 3, 4 |
| `tests/words_registry.py` | the brute-force answers for the rules and near matches | 3, 4 |
| `tests/search_harness.js` | the ops `parts` and `looser` | 2, 3 |

### Task 1: The repair: a node naming more parts than products (Sonnet)

**Files:** modify `src/shopper/wordindex.py` (`_is_node`, the docstring's "Shapes"), `src/shopper/static/search.js` (`isNode`), `src/shopper/check.py` (`_named`); test in `tests/test_wordindex.py`, `tests/test_search_js.py`, `tests/test_shop_check.py`.

**Interfaces:** Produces: a node is `[count, parts, whole]`, three whole numbers with `0 <= parts <= count`; any other reads as no node in both twins, and as "not a manifest of version 1" in the site check.

- [ ] **Step 1: Failing tests.** Add `[1, 2, 0]`, `[1, -1, 0]` and `[1, 4294967296, 0]`, in that order, to the shared wrong shapes (`wrong_shapes` in `tests/test_wordindex.py`, which the script's and the check's tests also read; the two counts of cases, 20 and 12, rise by three). Each gives today's list, reads no word file and raises nothing, in a search that ends on the bad node as well as one that passes it. `[2, 2, 1]` still reads.
- [ ] **Step 2: Run them** under `perl -e 'alarm 5; exec @ARGV'`: the huge count fills memory fast, so it never runs longer before the fix.
- [ ] **Step 3: Implement** in the three places.
- [ ] **Step 4: Run** the three test files, then the golden repin. Expected: all pass.
- [ ] **Step 5: Three planted bugs** `(q88 repair)`, one a file, each dropping the bound. All caught. Commit.

### Task 2: A search's parts, and who may say "without" (Opus)

**Files:** create `src/shopper/looser.py`, `tests/test_looser.py`, `tests/test_looser_js.py`; modify `search.js`, `tests/search_harness.js` (ops `parts`, `fits` and `near`, each a list of calls).

**Interfaces:** Produces, in Python (the script's `partsOf`, `fitsWithout` and `takesNear` are the same):

```python
WORDS: dict      # the table both twins read; the script's copy sits between two LOOSER markers
@dataclass(frozen=True)
class Part:
    forms: tuple[tuple[str, ...], ...]   # a product holds the part in any one form, by holding all the form's words
    without: bool = False                # forms is then the one word of the thing
    size: bool = False
@dataclass(frozen=True)
class Parsed:
    parts: tuple[Part, ...]
    adds: bool                           # False: a second thing with no "without" of its own; the looser step adds nothing
def parse(words: Sequence[str]) -> Parsed
def fits_without(entry: list, thing: str) -> bool      # a word entry, as shopper.wordindex files it
def takes_near(words: Sequence[str]) -> bool
```

**The table's words** (each kept normalised):
- small: של עם. Letters that attach: ב ו ל מ (for rule 8: ו ה ל ב ש מ כ).
- before: בלי ללא נטול נטולת נטולי, each also with ו in front; no without. Said, in names only: the "before" words, non, ללת, לת. Added: תוספת תוספ תוס תו ת added. Second thing: a word starting with ו that is no "before" word and not וחצי, and או, and, or, nor, &.
- low: דל דלת מופחת מופחתת מופחתי low reduced.
- units: kg: קילו קילוגרם קג kilo kilos kg; l: ליטר ליטרים ל liter liters litre litres l; g: גרם גר ג gram grams g; ml: מיליליטר מל ml. Alone: קילו קילוגרם ליטר kilo liter litre. Fractions: חצי half; רבע quarter. And a half: וחצי.
- things, each by its starts in Hebrew and English, with its short forms: גלוטנ gluten (ללג לג); סוכר sugar (ללס ללתס ללתסכ לס לתס זירו zero unsweetened); מלח salt (ללתמ ללמ unsalted); לקטוז lactose; חלב milk dairy; בוטנ peanut; אגוז nut; ביצ egg; סויה soy; שומנ fat; קפאינ caffeine (decaf); אלכוהול alcohol.
- diet starts: טבעונ טיבעונ צמחונ צמחי כשר פסח חלאל פרוו פרוה פארוו צליאק אלרג רגיש סוכרת גלוטנ; vegan vegetarian veggie plant kosher passover halal parve pareve gluten celiac coeliac allerg sensitiv intoleran diabet.

**`parse`, word by word, the first that fits:**
1. A "before" word with a word after it: a without part about that word; when that word is an "added" word with another after it, about the other. When any later word is a second thing, `adds` is False.
2. "free" just after an ordinary part whose typed word is all Latin letters, digits or hyphens, and not before a start of "range": that part becomes a without part about the word as typed. A word ending "-free", with something before the hyphen, is a without part about that. When any other word of the search is a second thing, `adds` is False.
3. A size: an amount (`[0-9]{1,5}` with at most three decimals) and a unit, apart or joined; a fraction and a kilo or litre unit; or a unit that stands alone, for one. A following וחצי adds a half to kilos and litres, not after a fraction. Two forms: the words as typed, and the size word the index files (`2kg`, `1.5l`; under one kilo or litre, `500g`, `500ml`), written as `basket.units.plain` writes the `Decimal`.
4. A small word: no part.
5. Any other word: itself and, when it has four characters or more and starts with one of the four letters, itself without that letter.

**`fits_without`.** The thing's row is the one with a start the thing starts with, or, from four characters, a start that starts with it; its starts are then the row's and the thing itself. With no row, the thing alone. Names are cut into runs of letters and runs of digits, by the index's own test ("ללתס250" is ללתס and 250). **A name says it** when one of these holds:
- a run is one of the row's short forms, or a run ל is followed by a run that makes one with it (ל.ג);
- a run is a "said" word, or a ל that no run of digits stands right before (1ל is a litre), and the next run starts with a start of the row, one "added" run allowed between, or the run after that is ו and such a run, or "and" and then such a run ("ללא תוספת סוכר ומלח" says no salt); a Hebrew short form of any row, followed by ו and such a run, says it too ("ללת"ס ומלח");
- "free" is preceded by such a run.

**A name is cut at "without"** when it ends in a Hebrew "before" word, ללת or לת, after which only an "added" run, or a run that a start of the row starts with, or both, may stand.

A product fits when, in this order: a published name (the entry's first `p`) says it, or is cut with three letters or more of the thing left; else, for an entry whose English is not "" and none of whose published names has a "low" word right before a run starting with a start of the row: the English says it, or a published name is cut and any of the model's names says it. Nothing else fits.

**`takes_near`** is False when some word or a run in it, each also with one attached letter taken off, is a "before" or "low" word, "non", or starts with לל or a diet start; or when a word holds "free" or ends in "less".

- [ ] **Step 1: Failing tests**, in Python, and the same cases through the script. Inputs are normalised first:

| Search | Parts (forms; W marks a without part) |
|---|---|
| מיונז של יוחננוף | מיונז or יונז; יוחננופ |
| ספרייט זירו בפחית | ספרייט; זירו; בפחית or פחית |
| עוף בר | עופ; בר (under four characters keeps its first letter) |
| חומוס אסלי קילו | חומוס; אסלי; קילו or 1kg |
| 2 liter milk | "2" with "liter", or 2l; milk |
| 1.5 ליטר, 500 גרם, 750מל, חצי קילו, רבע קילו, half kilo | 1.5l; 500g; 750ml; 500g; 250g; 500g (each beside its typed form) |
| קילו וחצי, 2 קילו וחצי, 12345.678 קילו | 1.5kg; 2.5kg; 12345.678kg |
| ל, ג, גרם | no size: each word itself |
| 1234567 קילו | 1234567; קילו or 1kg |
| עוגיות בלי סוכר, עוגיות ובלי סוכר | עוגיות; W סוכר |
| ללא תוספת סוכר, no added sugar | W סוכר; W sugar |
| ללא תוספת | W תוספת |
| חלב בלי | חלב; בלי (nothing follows it) |
| gluten free bread, gluten-free bread, bread without gluten | each holds W gluten and bread |
| ללא גלוטן ובוטנים, ללא גלוטן או סויה, no gluten or soy, peanut and gluten free | W on the gluten in each; `adds` False |
| ללא סוכר חלב ואגוזים | W סוכר; חלב; ואגוזימ or אגוזימ; `adds` False |
| ללא גלוטן וללא בוטנים | W גלוטנ; W בוטנימ; `adds` True |
| free range eggs, eggs free range, eggs free ra, חטיף free בוטנים, a lone -free | no without part |
| 500 ml free | the size, then free |
| של עם | none |

  `fits_without`, over entries made in the test. True: "עוגיות ללא סוכר" (סוכר, sugar); "ממרח ללא תוספת סוכר"; "ברנפלקס לת סוכר"; "קטשופ ללת"ס ומלח" (מלח); "עוגיות ללת"ס250"; "לחמניות ל.ג 3*120גר" and "לחם ללא גלו" (גלוטן); a shown "Gluten free buns" over "לחמניות"; a shown "Corn tortillas" with the hidden name "טורטיה ללא גלוטן" over the cut "טורטיה תירס ללא"; "קולה זירו" (סוכר); shown "Non-alcoholic beer" (אלכוהול) and "Decaf coffee" (קפאין). False: "חטיף קוקוס עם בוטנים ללא גלוטן" (בוטנים); a shown "Sugar free milk chocolate" (milk); a held "חלב ללא לקטוז" over "חלב מועשר"; a shown "Brilly breadcrumbs" with the hidden name "פירורי לחם ללא גלוטן" over "פירורי לחם 250"; a shown "Milk 2% lactose free" over "חלב דל לקטוז 2%" (לקטוז, lactose); "זיתים ללא ג" with no model name (גלוטן); "עוגיות ללא ג" with the hidden name "עוגיות ללא סוכר" (סוכר); "משקה 1ל סויה" (סויה); two names, one with ללא and one with סוכר.
  `takes_near`: false for one search for each word and kind of the rule, among them "חטיף לאלרגיים", "גלידה לטבעונים", "מטרנה רגישים לחלב", "עוגיות לפסח", "glutenfree cookies", "peanut-less bar", "low-sugar cookies", "dairy-free drink", "לחם ובלי סוכר"; true for "שקיות זיפ לוק".
  The script's table equals `WORDS` (read back between its markers, as `test_normalize_agrees_with_python` reads `NORMALIZE`).
- [ ] **Step 2: Run them:** they fail, the module missing.
- [ ] **Step 3: Implement** both. Characters are counted by code point (`Array.from`). In the script, amounts are worked in whole thousandths.
- [ ] **Step 4: Run** both test files, the ASCII check, the golden repin.
- [ ] **Step 5: Planted bugs** `(q88 parts)` and `(q88 without)`: one for each rule, bound and kind above; in both files where the rule stands in both. All caught. Commit.

### Task 3: The rules' search (Opus)

**Files:** modify `src/shopper/looser.py`, `search.js` (`looserFor`, and `withWords` calling it in place of `wordsFor`), `tests/search_harness.js` (op `looser`, shaped as `words`), `tests/words_registry.py`, both looser test files.

**Interfaces:** Consumes: Task 2's; `lookup`, `_load`, `_is_node`, `_is_entry`, `_order_key`, `SHOWN`, `TOP` of `shopper.wordindex`. Produces:

```python
@dataclass(frozen=True)
class Answer:
    shown: list[list]                    # word entries, at most SHOWN
    flagged: bool
    near: bool                           # Task 4; False here
    matched: dict[str, tuple[str, ...]]  # barcode -> the words it matched on, for a product the looser step brought
    read: list[str]                      # lookup's keys, then the looser step's, each once
def search(read: Callable[[str], bytes | None], query: str, today: list[list], today_read: bool = True) -> Answer
```

`today_read` is False when today's own files could not be read: Task 4 then gives no near match.

**The steps:**
1. `lookup(read, query, today)`. With something shown and no without part, with no parts, or with sizes alone, that is the answer.
2. **Which files.** Each word of two characters or more is walked in the manifest as `pick` walks it (`pick` itself cannot serve: it says None both for a word no product has and for nothing to look up). A form with a word no product has is out; a part with every form out is held by nobody. A part with a form left whose words are all of one character picks no file but still filters. Any other part's files are its forms' together, each form's those of its best word by `pick`'s order; its kind is the worst of its forms', its count their sum. The part read is the best by kind, then count, then place in the search. With no part to read, and none held by nobody, the answer is step 1's.
3. **A first 50 only.** For a "without" search whose picked part is a start holding more than `TOP` products, the answer is step 1's, the manifest in `read`.
4. **Matches:** the entries in those files that hold every part, a without part also by `fits_without`. A product is ranked by `_order_key` on the words of the first form it holds of each part, joined by spaces.
5. **An empty list:** the matches, at most `SHOWN`, `flagged` when the picked part is a start holding more than `TOP` and there is more than one part.
6. **A "without" search:** step 1's products that fit every without part, in their order, each judged by its entry in the files read, else by the entry step 1 showed; then, when `adds`, the other matches; at most `SHOWN`, never flagged. With a part held by nobody there are no matches, and step 1's products are judged all the same.
7. A file missing, unreadable or of another shape: step 1's answer, the failed key in `read`.

**The page.** The looser step reads through a `get` of its own, whose failure does not set `withWords`'s `failed`: a looser file that fails leaves what today's search says, "Nothing found" on an empty list, not the line about the network.

- [ ] **Step 1: Failing tests** in Python, on a small catalogue made in the test:
  - `test_a_small_word_an_attached_letter_and_a_size_word_find_the_product`; `test_a_size_alone_is_todays`.
  - `test_a_search_that_shows_something_is_todays`: over `_searches(world)` at both limits, every search without a without part whose `lookup` shows something gives an `Answer` equal to it, with `matched == {}`.
  - `test_without_peanuts_never_shows_peanuts`: a bar "חטיף קוקוס עם בוטנים" that one chain lists as "חטיף קוקוס ל.גלוטן", with the shown name "Gluten-free coconut peanut snack bar": "ללא בוטנים", "חטיף בלי בוטנים", "peanut free", "ללא גלוטן ובוטנים", "ללא גלוטן וללא בוטנים" and "no gluten or peanuts" show nothing; "ללא גלוטן" and "gluten free" show it.
  - `test_without_milk_drops_the_milk_chocolate_and_keeps_order`; `test_no_added_sugar_drops_nothing_true`; `test_bread_without_gluten_gains_the_others_after_todays`; `test_low_lactose_is_not_without`; `test_a_held_name_finds_and_never_vouches`.
  - `test_a_full_today_is_judged_too`: 50 in today's list, one that does not fit goes.
  - `test_a_start_of_more_than_50_leaves_todays_list`; `test_a_failed_file_leaves_todays_list`, for the manifest, a leaf and a later part of a big node.
  - `test_the_rules_are_brute_force`: `brute_looser(entries, query, today)` in `words_registry.py` answers steps 4 to 6 from every entry with no index, over a second small registry made there, whose names hold "before" words, short forms and "free" (the first registry's vocabulary stays, since other suites rest on it). Searches made from its tokens (two joined by של, one with ב in front, one with a size, with ללא, with free, with two things) at both limits; equal but where flagged or stopped by step 3, each such case counted by name. A `Counter` proves each kind was met: leaf, whole, start, added, dropped, empty.
- [ ] **Step 2: Run them:** they fail, `search` missing.
- [ ] **Step 3: Implement** `search`; run to green.
- [ ] **Step 4: The script.** `test_the_script_answers_as_python`: every search above through the op `looser` equals Python's `Answer`, `read` included; then `looserFor`, and `withWords` on it. On the page: `test_a_without_search_that_empties_the_list_says_nothing_found`; `test_a_looser_file_that_fails_says_what_today_says`. `tests/test_search_js.py` passes unedited but for searches that now go on to read more, each named in the commit.
- [ ] **Step 5: Run** the looser, search and word index test files; the ASCII check; the golden repin.
- [ ] **Step 6: Planted bugs** `(q88 rules)`, in both files: one for each numbered step's rule, and for a dropped product kept, a kept product reordered, `adds` ignored and a failure that empties the list. All caught. Commit.

### Task 4: Near matches and the page's lines (Opus)

**Files:** as Task 3, and `search.js`'s `listing`.

**Interfaces:** Consumes: Task 3's `search` and steps. Produces: `NEAR = 10`, `NEAR_PARTS = 3`; `Answer.near`; in the script `listing(root, found, words, flagged, matched)` and `CAUTION`, shown when the search has a without part.

**The steps,** when there is no without part, the list is empty, the rules found nothing and were not flagged, `today_read` is True, there are `NEAR_PARTS` parts or more and `takes_near(words)`:
1. Here a word is held only as a whole token. In the manifest, a word with no node, or ending on a big node that is no whole token, is held by nobody.
2. Two parts or more held by nobody: nothing. One: read the files of the best remaining part. None: those of the best two; with fewer than two that can be looked up, nothing.
3. A product holding all the parts but one is a near match. They are grouped by the part they lack: the size parts' groups first, then the smallest group, then the part's place in the search; inside a group, Task 3's order on the words held. The first `NEAR` are shown, `near` true, `flagged` false.

**The page.** Above a near list: `<p>Nothing has all of those words. These have all but one.</p>`. Under a "without" list with a product in it, last: `<p>Going by product names, some written by AI. Check the label.</p>`, step 1's answers to a "without" search included (a first 50, a failed file); none when the list is empty. A product in `matched` shows its English name when that name holds every word it matched on; any other, by the words typed, as today.

- [ ] **Step 1: Failing tests:**
  - `test_all_but_one_word_is_a_near_match`, for a word nobody has and for three words each held but never together; `test_a_near_word_is_a_whole_word` ("tub" does not find "Tuborg"); `test_two_words_get_none`; `test_a_search_for_a_diet_gets_none`; `test_the_group_lacking_the_size_comes_first_then_the_smallest`; `test_at_most_ten`; `test_no_near_match_when_todays_files_failed`.
  - `test_near_matches_are_brute_force`, with `brute_near` in `words_registry.py`, at both limits; the script equals Python on every case.
  - On the page: `test_the_near_line_stands_above_the_list`; `test_a_rules_match_has_no_line`; `test_a_without_list_ends_with_the_caution`, with an empty one and an ordinary search that have none; `test_an_english_near_match_keeps_its_english_name`; `test_a_slow_looser_answer_never_replaces_a_newer_one`, with the harness's `delay` on a word file; `test_the_near_line_passes_the_page_words` (`shopper.words.NEVER`, and no "we", "our" or "us"), the caution with it.
- [ ] **Step 2: Run them:** they fail.
- [ ] **Step 3: Implement** both twins and the page.
- [ ] **Step 4: Run** the looser, search and golden tests; the ASCII check; the repin.
- [ ] **Step 5: Planted bugs** `(q88 near)` and `(q88 page)`: whole words, three parts, ten, each side of step 2, the groups' order, `takes_near`'s use, `today_read`, the line, the caution and when it shows, the English name. All caught. Commit.

### Task 5: The scorer, and the practice half again (Opus for the code; main session for the run)

**Files:** modify `offline/names/score.py` (`_ranked_lists`, the docstring's "The rows"); test `tests/test_names_score.py`.

**Interfaces:** Consumes: `shopper.looser.search`. Produces: rows B and C are the live search; row A is still commit 7ff9faf's code. A miss's cause is worked as before, with one more: "dropped: a 'without' search it does not fit".

- [ ] **Step 1: Failing test** `test_rows_b_and_c_score_the_looser_search`: a search with של finds its product in rows B and C, not in A; a product a "without" search drops has the new cause.
- [ ] **Step 2: Implement;** the test file passes; one planted bug `(q88 score)`, `lookup` put back. Commit.
- [ ] **Step 3 (main session): Score the practice half,** rows A, B and C, with the full run's names (`names score --half tuning`). Expected for row C, first 10: everyday 45.3%, brand or variant 76.7%, English 60.2%, another chain's name 99.2%. Any other figure is explained, search by search, before Task 6. The design's table of 30 searches by hand is run through `search` and held to it.

### Task 6: Docs, the whole-branch review, live (main session; the owner's steps as marked)

- [x] **Step 1: Docs.** `docs/product-names.md` section 5 points to `looser-search.md` where it says every search word must start a word; `docs/README.md` lists the design and this plan; README's and `mutations.yml`'s counts from CI's run on this branch; the design's status.
- [x] **Step 2: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on the branch's full diff; fixes, then a re-review of the fixes. CI green on the head.
- [x] **Step 3 (owner's go): merge into main and push.**
- [x] **Step 4 (owner's go): deploy,** after that day's site run and clear of the collector's schedules. Expected change set: both functions' code and the DuckDB layer's churn; nothing else. Search changes with the next day's site run, which uploads the new script.
- [x] **Step 5: The first morning,** read-only: no alert, the run's seconds and memory against the day before, the live script's bytes equal to the build's. Read on 24 December 2026: 327.3 s against 332.3 the day before, 2,349 MB against 2,351, the live script main's. The morning's one alert was not the search's (Rami Levy's promotion files).
- [ ] **Step 6 (owner): the phone.** On a store page: "חומוס אסלי קילו", "לחם בלי גלוטן" (over 30 products, the caution under them), "ללא בוטנים" ("Nothing found"), "שקיות זיפ לוק" (the line, then zipper bags), and one search that worked before.

## Deviations

- **2026-12-23, Task 1:** an older planted bug, "a node of no parts given an early word file (q70)", is retired: only parts below zero gave a node no file, and that is no node now.
- **2026-12-23, Task 2, who may say "without", stricter.** The task's review found the build faithful to this plan and the plan's rules too loose in places where no product of the registry stands today and a new one could. Seven changes, each so that fewer products are wrongly vouched for (one lists more: "דלת חלבון", low in protein, no longer reads as low in milk), each first tried over the registry (25,229 products and 36 things: seven answers changed, all for "חלבון"), the practice half (41 gained, none lost, as before) and the design's hand table (unchanged):
  1. In a name, "free" says nothing when the next run is range, from or of.
  2. Words that start with a thing's letters and are not it: סוכרלוז סוכרזית סוכריה סוכריו סוכריי סוכרית חלבונ חלבה eggplant nutmeg. A thing that starts with one has no row; a run that starts with one is not the thing, unless the thing itself is one.
  3. A name cut with three letters or more left says it alone only for a thing with a row.
  4. A ל right after a fraction word or וחצי is a litre, as after digits.
  5. A word holding a comma, slash, plus, ampersand or semicolon is a second thing.
  6. A short form followed by ו says the next thing too only when it starts with ל ("ללת"ס ומלח", not "זירו ומלח").
  7. A name's last run is not the thing when it is longer than the start it matched and one of the words of point 2 starts with it ("ללא חלבו" may be cut from "חלבון"); after a "low" word it still counts, which keeps the product out.
- **2026-12-23, Task 3:** two rules made exact. "Holds more than `TOP`" (steps 3 and 5) is asked of each start the picked part reads, not of the sum of their counts, since only a start over 50 is stored in part. A "without" search with an empty list and `adds` False reads nothing more, since nothing could be shown.
- **2026-12-23, Task 4, more searches get no near match.** The task's review found that the plan's list let the everyday short form ל"ג through: "לחם ל"ג פרוס" showed ordinary bread. `takes_near` is now False also for: every short form of the table, whole, in one run, or when its runs are joined ("ל.ג"); ללת and לת; לא, ולא, שלא as typed; not, חסר, חסרי, חסרת, gf, דלי, דלות, מופחתות, קטו; the starts כשלפ, pesach, ויגנ, keto, קטוג, diet, דיאט, non, low, מופחת; and a run of four characters or more that begins a diet start, unless it is itself a thing's start ("סוכר" begins "סוכרת"). On the practice half: the same 41 gained, none lost, the same 27 near lists.
- **2026-12-23, Task 4b, the owner's decision.** Step 7 left today's list unjudged when a file failed on a "without" search, so "peanut free" could list peanuts. The owner: what cannot be confirmed goes, then too. Step 3's stop, a half-typed word, stays as it is.
- **2026-12-23, Task 5, found before it was built.** The scorer gives every product `Extra("", names)`, an English name never shown, and rule 6 lets only a shown one vouch: row C would have judged "without" searches as the site does not. `names score` gains `--release <release file>`: a name is shown unless the release holds it back. The practice run uses the live release, 2026-12-22.1.
- **2026-12-23, Task 5 Step 3, the practice half scored** with the real scorer (201901Z-score-33e8, at 343e6d4, over release 2026-12-22.1): row C, first 10: everyday 45.3%, brand or variant 76.7%, English 60.2%, another chain's name 99.2%, each the plan's expected figure. Row B, the published names alone on this search: 27.3%, 58.9%, 0.0%, 99.2%. The held-out half was not scored.

- **2026-12-23, Task 3, four rulings the plan's text does not show.** `pick` serves after all, one form at a time behind a check of length. The test that ordinary searches are today's takes one in seven of the generated searches, at both limits. The looser step asks once more for a manifest today's search could not read, which rescues a single failure. When the manifest itself is down, an emptied "without" list shows the line about the network, since today's search needed that file too.
- **2026-12-24, the whole-branch review and its fix wave** (3dcc416, 5e2588a). The review: ready to merge, with fixes. Its one Critical point: any way of saying "without" that the tables lack brought a near list of the very products ("חטיף נקי מבוטנים": ten peanut snacks). Changed:
  1. No near match for a search that names one of the twelve things, or sesame, however it says so. Tried on 723 phrasings over real names: 356 brought a near list holding the thing before, none after. The practice half keeps 40 of its 41 gains.
  2. נטולות, נטולה, נטולים and בלא are "before" words; more words stop near matches (the design, rule 8).
  3. In a name, ו and "and" carry a "without" on for sugar and salt alone. A two-letter short form says nothing at a name's end. A ל after מ is a millilitre.
  4. Step 3's stop judges a "without" search as a failed file does.
  5. **The owner, 23 December:** a label cut off at "without" itself no longer counts with a hidden name of the model's; at least one letter of the thing must be left. 13 products leave the gluten lists and 13 the sugar lists; four of the design's 30 hand rows change.
  6. The scorer refuses a release that is not the run's, or whose names are off or not shown.
  7. The one re-review found the list of point 1 too short: "nuts" stopped near matches, each nut by name did not ("שוקולד נגד לוז": ten hazelnut chocolates). The common food allergens by name joined it, a second attached letter comes off for them, and the half-typed rule covers them (018c074). Checked on the finished code over real names: 2,088 phrasings, 24 foods in each language, no near list; the design's 30 hand rows as its table.
- **2026-12-24, the practice half scored for the last time** (225232Z-score-17dd, at 018c074, release 2026-12-22.1): row C, first 10: everyday 45.3%, brand or variant 75.0%, English 60.2%, another chain's name 99.2%: 38 gained, none lost. The three given up name milk, wheat and mustard.

## Questions for the owner

**Answered, 23 December 2026: yes to both as recommended.** Built by the subagent-driven-development skill, a review after each task.

1. **A line under "without" results?** The site knows products' names, not their ingredients, and some names are written by AI. "Going by product names, some written by AI. Check the label." would stand under every "without" list. Recommended: yes. It is one line in Task 4, and someone with an allergy may rely on the list.
2. **Who may say "without"** (the design's rule 6, tightened by the reviews): a chain's label; the English name the site shows, unless a label says low; or a label cut off at "without" with the model's name for the thing. Recommended: as written.
