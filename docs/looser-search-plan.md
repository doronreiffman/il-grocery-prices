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
| The rules below give the design's figures | 41 practice searches gained, none lost; no list moved outside "without" searches; two products dropped in the 11 that are | a prototype following these rules to the letter, over the site's own files |
| The "without" rule keeps what fits | nothing dropped from any of the 22 searches tried for no gluten, sugar, lactose, salt, skin, caffeine or alcohol that show something today; every product dropped from "ללא בוטנים", "peanut free", "nut free", "milk free chocolate", "שוקולד בלי חלב" | the same prototype |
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
- **A failed read ends the looser step** and today's answer stands. A failure never drops a product.
- **Words compare after `normalize`:** final letters are plain in every constant, test and planted bug.
- **`search.js` stays ASCII.** Hebrew in it is JSON with backslash-u escapes, written by a script, never typed. After any edit, `LC_ALL=C grep -c '[^ -~	]' src/shopper/static/search.js` prints 0.
- **Golden repin:** a task that edits `search.js` runs `tests/test_golden_90.py` and sees it fail on the pin alone, repins (`GOLDEN_90_REPIN=1 $PY -m pytest tests/test_golden_90.py -k pinned`), and checks with `git diff` that only `search.js`'s lines moved.
- **Planted bugs:** one for every rule and bound, named `"<the rule> (q88 <part>)"`, at the end of `MUTATIONS`. New targets: `SHOP_LOOSER = ("src/shopper/looser.py", ["tests/test_looser.py"])` and `SEARCH_JS_FOR_LOOSER = ("src/shopper/static/search.js", ["tests/test_looser_js.py"])`. An older entry whose text moved is re-pointed and named in the commit. The staleness check prints none stale before each commit.
- **Heavy runs** (a planted-bug group, the golden) go one at a time through the lock script the brief names. The full suite runs on CI, after each task's push of this branch.
- **Page words** pass `shopper.words.NEVER` and hold no "we", "our" or "us". Docs have no "we".
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file. Nobody reads or scores the held-out half.

## Review Focus

1. **A half-typed "without" search** ("ללא גל" on the way to "גלוטן"): the list neither empties nor flickers. A start stored as its first 50 only cannot judge the rest, so today's list stands. (Task 3)
2. **"ללא תוספת סוכר" and "no added sugar"** are about the sugar, not the word "added": nothing true is dropped. (Tasks 2 and 3)
3. **A word file that does not load** during a "without" search: today's list, never an emptied one. (Task 3)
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

- [ ] **Step 1: Failing tests.** Add `[1, 2, 0]`, `[1, 4294967296, 0]` and `[1, -1, 0]` to the shared wrong shapes (`wrong_shapes` in `tests/test_wordindex.py`, which the script's and the check's tests also read); each gives today's list, reads no word file and raises nothing. `[2, 2, 1]` still reads.
- [ ] **Step 2: Run them.** The huge count fails or hangs: run it under `perl -e 'alarm 60; exec @ARGV'`.
- [ ] **Step 3: Implement** in the three places.
- [ ] **Step 4: Run** the three test files, then the golden repin. Expected: all pass.
- [ ] **Step 5: Three planted bugs** `(q88 repair)`, one a file, each dropping the bound. All caught. Commit.

### Task 2: A search's parts and the "without" phrase (Opus)

**Files:** create `src/shopper/looser.py`, `tests/test_looser.py`, `tests/test_looser_js.py`; modify `search.js`, `tests/search_harness.js` (op `parts`: `[[word, ...], ...]` to `[{parts, near}, ...]`; op `says`: `[[names, word], ...]` to `[bool, ...]`).

**Interfaces:** Produces, in Python (the script's `partsOf`, `saysWithout` and `takesNear` are the same):

```python
WORDS: dict      # the table both twins read; the script's copy sits between two LOOSER markers
@dataclass(frozen=True)
class Part:
    forms: tuple[tuple[str, ...], ...]   # a product holds the part in any one form, by holding all the form's words
    without: bool = False                # forms is then the one word it is about
def parts_of(words: Sequence[str]) -> tuple[Part, ...]
def says_without(names: Iterable[str], word: str) -> bool
def takes_near(words: Sequence[str]) -> bool
```

**The table's words** (each kept normalised): small: של עם. Before: בלי ללא נטול נטולת נטולי no without. After: free, not when the next word is range. Added: תוספת תוס ת added. Letters: ב ו ל מ. Units: kg: קילו קילוגרם קג kilo kilos kg; l: ליטר ליטרים ל liter liters litre litres l; g: גרם גר ג gram grams g; ml: מיליליטר מל ml. Units that stand alone: קילו קילוגרם ליטר kilo liter litre. Half: חצי; and a half: וחצי. No near matches: every "before" word, free, non, vegan, vegetarian, kosher, parve, pareve, טבעוני טבעונית טבעוניים צמחוני צמחונית צמחוניים כשר כשרה כשרים פרווה פרוה, and any word starting לל.

**`parts_of`, word by word, the first that fits:**
1. A "before" word with a word after it: a without part about that word; when that word is an "added" word with another after it, about the other.
2. "free", not followed by "range", with an ordinary word just before it: that word's part becomes a without part about the word as typed. A word ending "-free" is a without part about what stands before the hyphen.
3. A size: an amount (`[0-9]{1,5}` with at most three decimals) and a unit, apart or joined; חצי and a kilo or litre unit; or a unit that stands alone, for one. A following וחצי adds a half to kilos and litres. Two forms: the words as typed, and the size word the index files (`2kg`, `1.5l`; under one kilo or litre, `500g`, `500ml`).
4. A small word: no part.
5. Any other word: itself and, when it has four letters or more and starts with one of the four letters, itself without that letter.

**`says_without`:** in one name, cut into runs of letters and digits, a "before" word is followed by a run starting with the word, with one "added" run allowed between; or "free" is preceded by a run starting with it.

- [ ] **Step 1: Failing tests**, in Python, and the same cases through the script. Inputs are normalised first:

| Search | Parts (forms; W marks a without part) |
|---|---|
| מיונז של יוחננוף | מיונז, without "מ" too; יוחננופ |
| ספרייט זירו בפחית | ספרייט; זירו; בפחית or פחית |
| עוף בר | עופ; בר (three letters or fewer keep their first letter) |
| חומוס אסלי קילו | חומוס; אסלי; קילו or 1kg |
| 2 liter milk | "2" with "liter", or 2l; milk |
| 1.5 ליטר, 500 גרם, 750מל, חצי קילו, קילו וחצי, 2 קילו וחצי | 1.5l; 500g; 750ml; 500g; 1.5kg; 2.5kg (each beside its typed form) |
| ל, ג, גרם, 1234567 קילו | no size: each word itself |
| עוגיות בלי סוכר | עוגיות; W סוכר |
| ללא תוספת סוכר, no added sugar | W סוכר; W sugar |
| ללא תוספת | W תוספת |
| חלב בלי | חלב; בלי (nothing follows it), without its first letter too |
| gluten free bread, gluten-free bread, bread without gluten | each holds W gluten and bread |
| free range eggs, eggs free range | no without part |
| של עם | none |

  `says_without`: true for "עוגיות ללא סוכר", "ממרח ללא תוספת סוכר", "חלב נטול לקטוז" (לקטוז), "sugar-free cookies" (sugar), "no added sugar jam" (sugar), "לחם ללא גלו" (גלו). False for "חטיף קוקוס עם בוטנים ללא גלוטן" (בוטנים), "toso lactose-free milk chocolate" (milk), "free peanut bars" (peanut), "sugar free milk chocolate" (milk), and for two names holding "ללא" and "סוכר" apart.
  `takes_near`: false for one search holding each no-near word, for "dairy-free oat drink" and for one with ללג; true for "שקיות זיפ לוק".
  The script's table equals `WORDS` (read back between its markers, as `test_normalize_agrees_with_python` reads `NORMALIZE`).
- [ ] **Step 2: Run them:** they fail, the module missing.
- [ ] **Step 3: Implement** both. In the script, amounts are worked in thousandths (`Math.round`), so 0.29 kilo is 290g in both.
- [ ] **Step 4: Run** both test files, the ASCII check, the golden repin.
- [ ] **Step 5: Planted bugs** `(q88 parts)`: one for each of the five rules, for "added", "range", the four-letter bound, each side of `says_without`, one name against two, and לל; in both files where the rule stands in both. All caught. Commit.

### Task 3: The rules' search (Opus)

**Files:** modify `src/shopper/looser.py`, `search.js` (`looserFor`, and `withWords` calling it in place of `wordsFor`), `tests/search_harness.js` (op `looser`, shaped as `words`), `tests/words_registry.py`, both looser test files.

**Interfaces:** Consumes: Task 2's; `lookup`, `Found`, `_load`, `_order_key`, `SHOWN`, `TOP` of `shopper.wordindex`. Produces:

```python
@dataclass(frozen=True)
class Answer:
    shown: list[list]                    # word entries, at most SHOWN
    flagged: bool
    near: bool                           # Task 4; False here
    matched: dict[str, tuple[str, ...]]  # barcode -> the words it matched on, for a product the looser step brought
    read: list[str]                      # lookup's keys, then the looser step's, each once
def search(read: Callable[[str], bytes | None], query: str, today: list[list]) -> Answer
```

**The steps:**
1. `lookup(read, query, today)`. With something shown and no without part, or with no parts, that is the answer.
2. **Which files.** Each word of two letters or more is looked up in the manifest as `pick` walks it. A form with a word no product has is out; a part with every form out is held by nobody. A form's node is its words' best by `pick`'s order; a part's files are its forms' together, its kind the worst of theirs, its count their sum. A part whose words are all one letter picks no file but still filters. The part read is the best by kind, then count, then place in the search. With no part to read, and none held by nobody, the answer is step 1's.
3. **A first 50 only.** For a "without" search whose picked part is a start holding more than `TOP` products, the answer is step 1's.
4. **Matches:** the entries in those files that hold every part, a without part also by `says_without` over the entry's names. A product is ranked by `_order_key` on the words of the first form it holds of each part, joined by spaces.
5. **An empty list:** the matches, at most `SHOWN`, `flagged` when the picked part is a start holding more than `TOP` and there is more than one part.
6. **A "without" search:** step 1's products that say every without part, in their order, each judged by its entry in the files read, else by the entry step 1 showed; then the other matches; at most `SHOWN`. A part held by nobody leaves no matches, and step 1's products are judged all the same.
7. A file missing, unreadable or of another shape: step 1's answer, its keys and the failed one in `read`.

- [ ] **Step 1: Failing tests** in Python, on a small catalogue made in the test:
  - `test_a_small_word_an_attached_letter_and_a_size_word_find_the_product`: the four table examples of the design's rules.
  - `test_a_search_that_shows_something_is_todays`: over `_searches(world)` at both limits, every search without a without part whose `lookup` shows something gives an `Answer` equal to it, with `matched == {}`.
  - `test_without_peanuts_never_shows_peanuts`: a bar "חטיף קוקוס עם בוטנים" with the model's names "gluten-free coconut peanut snack bar" and "חטיף קוקוס ללא גלוטן": "ללא בוטנים", "חטיף בלי בוטנים" and "peanut free" show nothing; "ללא גלוטן" and "gluten free" show it.
  - `test_without_milk_drops_the_milk_chocolate_and_keeps_order`, `test_no_added_sugar_drops_nothing_true`, `test_bread_without_gluten_gains_the_others_after_todays`.
  - `test_a_full_today_is_judged_too`: 50 in today's list, one that does not fit goes.
  - `test_a_start_of_more_than_50_leaves_todays_list` (Review Focus 1); `test_a_failed_file_leaves_todays_list` (Review Focus 3), for the manifest, a leaf and a later part of a big node.
  - `test_the_rules_are_brute_force`: `brute_looser(entries, query, today)` in `words_registry.py` answers steps 4 to 6 from every entry with no index. Over searches made from the world's tokens (two joined by של, one with ב in front, one with a size phrase, one with ללא and one with free) at both limits, the answers are equal when not flagged. A `Counter` proves each kind was met: leaf, whole, start, added, dropped, empty.
- [ ] **Step 2: Run them:** they fail, `search` missing.
- [ ] **Step 3: Implement** `search`; run to green.
- [ ] **Step 4: The script.** `test_the_script_answers_as_python`: every search above through the op `looser` equals Python's `Answer`, `read` included; then `looserFor`, and `withWords` on it. `tests/test_search_js.py` passes unedited but for searches that now go on to read more, each named in the commit.
- [ ] **Step 5: Run** the looser, search and word index test files; the ASCII check; the golden repin.
- [ ] **Step 6: Planted bugs** `(q88 rules)`, in both files: one for each numbered step's rule, and for a dropped product kept, a kept product reordered and a failure that empties the list. All caught. Commit.

### Task 4: Near matches and the page's lines (Opus)

**Files:** as Task 3, and `search.js`'s `listing`.

**Interfaces:** Consumes: Task 3's `search` and steps. Produces: `NEAR = 10`, `NEAR_PARTS = 3`; `Answer.near`; in the script `listing(root, found, words, flagged, matched)`.

**The steps,** when the rules find nothing, the list is empty, there are `NEAR_PARTS` parts or more and `takes_near(words)`:
1. Here a word is held only as a whole token. In the manifest, a word with no node, or ending on a big node that is no whole token, is held by nobody.
2. Two parts or more held by nobody: nothing. One: read the files of the best remaining part. None: those of the best two.
3. A product holding all the parts but one is a near match. They are grouped by the part they lack, the smallest group first, then the part's place in the search; inside a group, Task 3's order on the words held. The first `NEAR` are shown, `near` true, `flagged` false.

**The page.** Above a near list: `<p>Nothing has all of those words. These have all but one.</p>`. A product in `matched` shows its English name when that name holds every word it matched on; any other, by the words typed, as today.

- [ ] **Step 1: Failing tests:**
  - `test_all_but_one_word_is_a_near_match`, for a word nobody has and for three words each held but never together; `test_a_near_word_is_a_whole_word` ("tub" does not find "Tuborg"); `test_two_words_get_none`; `test_a_search_for_a_diet_gets_none`, one for each no-near word; `test_the_smallest_group_comes_first`; `test_at_most_ten`.
  - `test_near_matches_are_brute_force`, with `brute_near` in `words_registry.py`, at both limits; the script equals Python on every case.
  - On the page: `test_the_near_line_stands_above_the_list`; `test_a_rules_match_has_no_line`; `test_an_english_near_match_keeps_its_english_name` (Review Focus 4); `test_a_slow_looser_answer_never_replaces_a_newer_one` (Review Focus 5), with the harness's `delay` on a word file; `test_a_near_file_that_fails_says_what_today_says`.
- [ ] **Step 2: Run them:** they fail.
- [ ] **Step 3: Implement** both twins and the page.
- [ ] **Step 4: Run** the looser, search, page-word (`tests/test_shop_words.py`) and golden tests; the ASCII check; the repin.
- [ ] **Step 5: Planted bugs** `(q88 near)` and `(q88 page)`: whole words, three parts, ten, each side of step 2, the groups' order, the diet words' use, the line, the English name. All caught. Commit.

### Task 5: The scorer, and the practice half again (Opus for the code; main session for the run)

**Files:** modify `offline/names/score.py` (`_ranked_lists`, the docstring's "The rows"); test `tests/test_names_score.py`.

**Interfaces:** Consumes: `shopper.looser.search`. Produces: rows B and C are the live search; row A is still commit 7ff9faf's code. A miss's cause is worked as before.

- [ ] **Step 1: Failing test** `test_rows_b_and_c_score_the_looser_search`: a search with של finds its product in rows B and C, not in A.
- [ ] **Step 2: Implement;** the test file passes; one planted bug `(q88 score)`, `lookup` put back. Commit.
- [ ] **Step 3 (main session): Score the practice half,** rows A, B and C, with the full run's names (`names score --half tuning`). Expected for row C, first 10: everyday 45.3%, brand or variant 76.7%, English 60.2%, another chain's name 99.2%. Any other figure is explained, search by search, before Task 6. The design's 28 hand searches are run through `search` and held to its text.

### Task 6: Docs, the whole-branch review, live (main session; the owner's steps as marked)

- [ ] **Step 1: Docs.** `docs/product-names.md` section 5 points to `looser-search.md` where it says every search word must start a word; `docs/README.md` lists the design and this plan; README's and `mutations.yml`'s counts from CI's run on this branch; the design's status.
- [ ] **Step 2: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on the branch's full diff; fixes, then a re-review of the fixes. CI green on the head.
- [ ] **Step 3 (owner's go): merge into main and push.**
- [ ] **Step 4 (owner's go): deploy,** after that day's site run and clear of the collector's schedules. Expected change set: both functions' code and the DuckDB layer's churn; nothing else. Search changes with the next day's site run, which uploads the new script.
- [ ] **Step 5: The first morning,** read-only: no alert, the run's seconds and memory against the day before, the live script's bytes equal to the build's.
- [ ] **Step 6 (owner): the phone.** On a store page: "חומוס אסלי קילו", "לחם בלי גלוטן" (over 30 products), "ללא בוטנים" (nothing with peanuts), "שקיות זיפ לוק" (the line, then zipper bags), and one search that worked before.

## Deviations

## Questions for the owner

1. **A line under "without" results?** The site knows products' names, not their ingredients. "Going by product names only. Check the label." would stand under every "without" list. Recommended: yes. It is one line in Task 4, and someone with an allergy may rely on the list.
