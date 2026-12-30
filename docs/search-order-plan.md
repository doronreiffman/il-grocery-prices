# In English, the thing itself first (q100) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "production, a live public portfolio site: test-first, a planted bug for every rule, a fresh review before anything ships."

**Goal:** a search typed in English lists the thing itself first: "ice cream" opens with ice creams, not with a scoop, and "milk" with milk, not with chocolate-coated hazelnuts.

**Architecture:** the order of a search's list is worked out by the same rules in two places, Python (which also orders the index's files each morning) and the site's script. Both gain one step, right after "a name equal to the search": the part of a name that says what the thing is ends with the words typed. A search with a Hebrew letter in it never takes the step.

**Tech stack:** Python 3.13, plain JavaScript (Node runs its tests), pytest. No new dependency, no new file on the site, nothing a month.

**Spec:** [search-order-and-typos.md](search-order-and-typos.md), change 1, approved 28 December 2026. Executors read both. Change 2, the typos (q69), has a plan of its own later; nothing here is built for it.

## Premises checked (28 December 2026)

"The prototype" is a throwaway copy of the branch, outside the repository, changed the way this plan says and run; it is deleted.

| Premise | Result | Source |
|---|---|---|
| The design's figures | reproduced by the prototype through the project's own scorer: the place of each of the 945 practice searches is the one recorded with the design | a scoring kept apart, against the design's own record |
| Chain's name first, or fewer words before first? The design's text says fewer words; its trial sorted the chain's name first | the same lists for all 960 searches tried, either way. This plan follows the text | three runs |
| The site run's time | the index takes 2.9 to 3.0 CPU s on the Mac against 2.6 to 2.8 today (the trial's code: 3.7), so no cache and nothing worked out beforehand | three builds each, the practice registry |
| The script's time | no slower: 1.8 to 5.6 ms a search in Node, 1.8 to 6.2 today | five searches, 15 runs each |
| What moves in the index | 48 of 4,813 files, each a part of a big English word; no other file, and the same manifest (the index's list of its files) | the two indexes compared |
| Which lists hold other products | 32 of the 960 searches, each a list of 50 or a near list of ten | the same run |
| A Hebrew or mixed search | the same lists and Hebrew files as today, once the step asks the search as typed. The design's trial asked the words a product matched on, and so moved mixed searches such as "snack של" | digests of both codes, in Task 1 |
| Tests that pin today's order | `test_steps` (its numbers) and the brute-force answers in `tests/words_registry.py`; no other | the prototype against 14 test files, the search's, the build's, the site check's and the names' among them; CI runs the rest |
| Golden lines that move | 92: `site/search.js` and the 91 `day/` lines, whose files include it; no index file | the prototype's repin |
| Older planted bugs whose text moves | 8, listed in Task 1; the list holds 5,898 | the prototype against `scripts/mutation_check.py` at b16ad12 |
| `PY` runs the search tests in the worktree | yes, but not `tests/test_names_score.py`, which needs the `anthropic` package: that one runs with `NPY` | both run |
| The docs branch `q76-counted-apart` | one commit on main b16ad12, `docs/honest-verdicts.md` alone, merges with no conflict | `git merge-tree` |
| The owner's two answers of 28 December, after the plan was written (at the end) | with both, the practice half still reads 34, 67, 96 and 112 of 150; one place of the 945 moves (`7290006708014-english`, 6th to 7th) and two lists change ("turkey shawarma", "italian salami"). The record a build must meet was made again with them | a trial over the same half |
| The plan, reviewed by a fresh agent, 28 December 2026 | ready after fixes, folded in the same day: it built the plan in a copy of its own, met the figures, the digests and the 48 files, caught the first 52 planted bugs, and found no difference between the two languages in 80,000 made-up inputs | the review's report; its main claims run again |
| The owner's two answers after the whole-branch review (plurals, "no."; at the end) | the practice half reads 35, 67, 96 and 112 of 150; against the build before them three places move (2nd to 1st, 4th to 9th, 17th to 19th); the twelve searches of Task 2's table open the same | the built code with the two changes tried on it, the record made again |
| Lambda's own time for the index | UNVERIFIED: 6.2 and 6.4 s on 24 and 23 December, so under a second more by the same ratio | the first morning, Task 3 |

## Owner-run steps

| Step | Task | Cost | Go point |
|---|---|---|---|
| Read the table of twelve searches, before and after | 2 | none | before the merge |
| Merge into main, and with it the docs branch `q76-counted-apart` | 3 | none | after the whole-branch review and a green CI |
| Push main | 3 | none | its own go |
| Deploy (needs the AWS sign-in to this project's profile) | 3 | none | its own go: once the first run of the change now waiting on main (q99) has been read, so each morning has one cause |
| Try the search on the live site, on the phone | 3 | none | after the first run with the change |

Nothing here spends on a paid service.

## Parallel work

None. The two languages and the golden pin move together, and each later task reads the one before.

## Global Constraints

- **Worktree:** `../il-grocery-prices-q100`, branch `q100-english-order`, cut from main b16ad12. `PY` is `../il-grocery-prices/.venv/bin/python`, `NPY` `../il-grocery-prices-q50-names/.venv/bin/python`. `$LOCK` is the lock script the brief names: `$LOCK <limit in seconds> <command>`.
- **An English search** has a letter a to z and no Hebrew letter (U+05D0 to U+05EA), normalised. Whether a search is English is always asked of it **as typed**, never of the words a looser or near match goes by; the words compared with the names are those the list is ranked by.
- **A name's main phrase:** its words, split at spaces, up to the first joining word that has a word before it, or the first word that opens with "(", neither kept, or through the first word that ends in a comma, kept without the comma, or not kept when the comma is all of it. A joining word that opens a name is a word like any other ("of tov chicken hot dogs"). Then every pack word and amount at its end goes, one after another. An amount is a whole word of the shape `[0-9.,/%x*-]+[a-z]*`: digits 0 to 9 only, so both languages agree. By that shape "xl" is one too.
- **The table,** one for both languages:
  - joining: in, with, for, of, from, on, by, without, no
  - pack: g, gr, kg, ml, l, liter, liters, litre, litres, cm, mm, m, meter, meters, metre, metres, pack, packs, multipack, units, unit, pieces, pcs, x, no.
- **What a search asks for:** once a search, the pack words and amounts at its end are set aside, one after another. With nothing left, no name fits.
- **The step:** a name fits when its main phrase ends with the words left, in their order, each equal to the name's word, but that the phrase's last word may be the last of them with "s" after it, or with "es" when that word ends in s, x, z, ch, sh or o ("lemon" and "organic lemons", "dish" and "glass dishes", never "lemonade", nor "tub" and "tubes"), or may be a word in "ies" whose "y" form, by the rule below, is that last word ("cherry" and "frozen cherries"; not "ty" and "ties"), and every word set aside, pack words too, stands in that same name as a whole word, with or without a comma after it. So "milk 3%" opens with fresh milk 3%, "milk 1" does not open with it, and "gloves m" puts first only gloves whose name holds the M. A product takes its name with the fewest words before them, a tie going to a chain's name. So a product's place is: the step, the words before, a chain's name before the model's, the title, the barcode.
- **What follows from that, each held by a case:** the empty phrase ("1.5kg", "6 pack") never fits; a search that is all amounts and pack words ("6 pack"), or that holds a joining word after the first of the words it is ranked by, keeps today's order ("without sugar" is ranked by "sugar", so its list takes the step); two typed words apart in the phrase, a half-typed last word and a part of a hyphenated word do not fit; Hebrew words inside a Latin name count as words before.
- **A word in "ies"** of a name, all letters a to z with two or more before the "ies", is a token in its "y" form too ("strawberries", also "strawberry"; not "pies"): it is filed under it, matched by it and counts as a whole word, in both languages. The name itself, and what is shown, do not change.
- **The steps are eight:** 1 as now, the new one 2, today's 2 to 7 become 3 to 8. No key, entry or manifest layout changes.
- **What is shown stays shown** by the order, but in two places (a search word in "y" also finds more, by the rule on words in "ies"): a list of 50 that more than 50 products could fill, and a near list of ten that more than ten could. Today's search's own products always stay. A start that is no whole word ("choc") keeps the same stored 50, unless it is the singular of a word that ends some English phrase. (It could change only for a word with a mark inside and a comma after it, "coca-cola,", that no product has without the comma; no English main phrase in the practice registry ends in one.)
- **`search.js` stays ASCII** and is edited by a script, never by retyping its backslash-u escapes; a search of the file for any character outside ASCII finds none after each edit.
- **Planted bugs:** a deliberate bug for every rule, named `"<the rule> (q100 order)"`, at the end of `MUTATIONS`. Older ones are given by their line of `scripts/mutation_check.py` at b16ad12. Before the commit the new ones and every older one listed run and are CAUGHT (names passed from Python, under `$LOCK`), and `tests/test_mutation_targets.py` passes.
- **Heavy runs** (the golden, a group of planted bugs, a scoring) go one at a time through `$LOCK`. The full suite runs on CI, after the main session's push of this branch.
- **The held-out half of the test searches is never opened.**
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file. Docs have no "we". No date in the code.

## While old and new files mix

The design says an old script beside new files, or the reverse, shows the same products in the other order. Checked on 171 searches in Latin letters over the practice registry (28 December, before plurals and the words in "ies" were added), that is nearly so, and one pairing can lose a product:

| Paired | When | What a visitor sees |
|---|---|---|
| Old script, new files | the first morning's upload, about a minute and a half (86.7 s on 24 December), and a cached script for 5 minutes | 170 of 171 lists exactly as the day before |
| New script, old files | copies kept at the network's edge until the upload ends by clearing them, then 5 minutes in a browser | 170 of 171 lists as they will be |
| One big word's files from both mornings | the same minutes | **a product can be missing:** the files are cut in ranked order, so a product may have been in the old second file and be in the new first. In five such mixes one list was short of products it should hold: "cream cheese" lacked 12 of its 50, others in their place |

The same can happen on any morning; on this one more products change files. A word's count of files may also change by one (seen on the tests' registry, not on the practice one), which the script already takes. New file names would avoid it and are not worth it for minutes on one morning. An upload that stops half-way keeps the mix until it is run again.

## Review Focus

1. **A mixed search that matched on Latin words alone** ("snack של", "ice cream מגבת"): today's order. (Task 1)
2. **More products than the list holds:** 26 of each kind changes the 50, 25 of each does not; the same for near lists at ten. (Task 1)
3. **A search that is itself a joining or pack word, or nothing but amounts:** today's order, no error. **One that ends in a size** ("gloves m", "eggs m"): only names that hold the size take the step. (Task 1)
4. **A digit of another script** ("milk ٣"): the two languages agree. (Task 1)
5. **A fuller chain's name beside a shorter model's:** fewer words before wins, whoever wrote the name. (Task 1)

## Files

| File | Responsibility | Task |
|---|---|---|
| `src/shopper/wordindex.py` | the table, the main phrase, the step, the order of the big words' files | 1 |
| `src/shopper/looser.py` | the looser and near lists in that order, by the search as typed | 1 |
| `src/shopper/static/search.js` | the same three, and the table between two markers | 1 |
| `offline/names/score.py` | a miss's cause ranked as the site ranks | 1 |
| `tests/`: `test_wordindex.py`, `test_looser.py`, `test_search_js.py`, `search_harness.js`, `words_registry.py`, `test_names_score.py`; the golden pin | the shared cases and the proofs | 1 |
| docs, README | the rule in words, the figures | 2 |

### Task 1: The order, in Python and in the script (Opus)

**Interfaces:** Produces, in `shopper.wordindex`:

```python
PHRASE: dict[str, list[str]]                  # {"joining": [...], "pack": [...]}, in the order above
def in_english(query: str) -> bool            # of a normalised search
def main_phrase(name: str) -> list[str]       # of a normalised name
def step(query: str, entry: list) -> tuple[int, int, int]    # (1 to 8, the words before in step 2, else 0; 0 or 1 as now)
def order_key(query: str, entry: list, typed: str | None = None) -> tuple    # typed: the search as typed, when query is
                                                                             # the words a looser match goes by; normalised
                                                                             # here, as query is
```

`_step` and `_order_key` take one more argument: what the search asks for (the words left, their text, the words set aside), or None when the search is not English or nothing is left. A private helper makes it from the words ranked by and whether the search as typed is English, once a search and once a node in `_node`; in the looser and near lists, whose words differ by product, once for each set of words. One helper trims the pack words and amounts at an end, a name's and a search's. `looser.search` asks `in_english` of the search as typed and hands the answer to `_near` too. `score._below_every_added` gains the search's text and passes it as `typed`. In the script: `PHRASE` between two `/*PHRASE*/` markers, `inEnglish(query)`, `mainPhrase(name)` (exported; the harness gains an op `mainPhrase`, a list of names to their phrases), `stepIn(query, words, entry, asked)`, where `asked` is Python's fourth argument, `nearOf` with `english`; `stepOf` returns what `step` does.

One thing the tests do not show: the main phrase is worked out only for a name that holds the text of the words left (`left in name`, `name.includes(left)`), never the whole search: the words set aside need not stand next to them ("fresh milk 1l 3%"). A main phrase is a run of the name's own words, so no answer changes, and it is what keeps the index's time.

- [ ] **Step 1: Pin a Hebrew or mixed search on the unchanged code.** `test_a_hebrew_or_mixed_search_keeps_its_order`, one in each of two files, passing before anything else is touched. A digest is the first 16 hex digits of the SHA-256 of `_encode(value)`.

```python
# tests/test_wordindex.py, on `world` at 600 bytes; HEBREW = [\u05d0-\u05ea], LATIN = [a-z] in either case
searches = [query for query in _searches(covered, extra, entries) if HEBREW.search(query)]
lists = [[query, _codes(lookup(read.get, query, today_lookup(todays.get, query)))] for query in searches]
hebrew_files = [[key, body.decode()] for key, body in built[600] if key.startswith("search/w/05")]
assert (len(searches), sum(bool(LATIN.search(query)) for query in searches), len(hebrew_files)) == (5822, 2645, 790)
assert (_digest(lists), _digest(hebrew_files)) == ("ca0783f35ac1b1d4", "78897d08808169f5")
# tests/test_looser.py, the searches with a Hebrew letter: _loose_world() "9e0b627acbca0175", _near_world() "b64372918a986698"
lists = [[typed, [item[0] for item in search(read.get, typed, today).shown]] for read in built for typed, today in kept]
```

- [ ] **Step 2: Failing tests of the rule,** in `tests/test_wordindex.py`, shared with the script's tests. `JOINING` and `PACKS` are written out there by hand.

```python
PHRASE_CASES = [                                   # a name, its main phrase
    ("mascarpone ice cream with cookies and milk chocolate", "mascarpone ice cream"),
    ("cheese and spinach bourekas", "cheese and spinach bourekas"), ("mac & cheese 500 g", "mac & cheese"),
    ("turkish coffee, pack of 3", "turkish coffee"), ("milk 3%, fresh", "milk"), ("cookies,cream bar", "cookies,cream bar"),
    ("salami (sliced) 200g", "salami"), ("cola(can)", "cola(can)"), ("roshen butter 82.5%", "roshen butter"),
    ("beer 6x330ml", "beer"), ("cola 6 pack 1.5 l", "cola"), ("pack organizer", "pack organizer"),
    ("socks xl", "socks"), ("gum 3d-mix", "gum 3d-mix"), ("tnuva milk 1% carton", "tnuva milk 1% carton"),
    ("milk \u0663", "milk \u0663"), ("no frost freezer", "no frost freezer"), ("1.5kg", ""), ("6 pack", ""),
    ("of tov chicken hot dogs", "of tov chicken hot dogs"), ("milk , fresh", "milk"), ("tea with, lemon", "tea with"),
    *[(f"iced tea {word} lemon", "iced tea") for word in JOINING], *[(f"iced tea 2 {word}", "iced tea") for word in PACKS]]
ENGLISH_CASES = [                                  # a search, a product's names, how many are published, its step
    ("peanut butter", ["peanut butter"], 1, (1, 0, 0)), ("peanut butter", ["peanut butter 340g"], 1, (2, 0, 0)),
    ("peanut butter", ["crunchy peanut butter"], 1, (2, 1, 0)), ("peanut butter", ["peanut butter bars"], 1, (3, 0, 0)),
    ("ice cream", ["גלידה", "vanilla ice cream"], 1, (2, 1, 1)),
    ("ice cream", ["vanilla ice cream", "mango ice cream"], 1, (2, 1, 0)),
    ("ice cream", ["rich vanilla ice cream", "mango ice cream"], 1, (2, 1, 1)),
    ("ice tub", ["ice cream tub"], 1, (5, 0, 0)), ("ice crea", ["vanilla ice cream"], 1, (6, 0, 0)),
    ("cream", ["vanilla ice-cream"], 1, (5, 0, 0)), ("milk 3%", ["fresh milk 3%"], 1, (2, 1, 0)),
    ("pack", ["beer 6 pack"], 1, (5, 0, 0)), ("with", ["tea with milk"], 1, (5, 0, 0)), ("7", ["fresh 7"], 1, (5, 0, 0)),
    ("coca cola", ["קוקה coca cola"], 1, (2, 1, 0)), ("חלב", ["משקה חלב"], 1, (5, 0, 0)),
    ("חלב milk", ["משקה חלב milk"], 1, (5, 0, 0)),
    ("50+", ["sunscreen spf 50+"], 1, (5, 0, 0)), ("hot dogs", ["of tov chicken hot dogs"], 1, (2, 3, 0)),
    ("milk 3%", ["fresh milk 1l 3%"], 1, (2, 1, 0)), ("milk 1", ["ramat hagolan fresh milk 1%"], 1, (5, 0, 0)),
    ("milk 3%", ["חלב 3%", "fresh milk"], 1, (7, 0, 1)), ("gloves m", ["medium nitrile gloves 80 pack"], 1, (6, 0, 0)),
    ("eggs m", ["medium eggs m, 12 pack"], 1, (2, 1, 0)), ("beer 6 pack", ["goldstar beer 6 pack"], 1, (2, 1, 0)),
    ("6 pack", ["beer 6 pack"], 1, (5, 0, 0)), ("7 up", ["diet 7 up"], 1, (2, 1, 0))]
```

  - `test_the_main_phrase`, `test_the_thing_itself_first`: each case. `STEP_CASES`: a pair (1, m) becomes (1, 0, m), any other (n, m) becomes (n + 1, 0, m), but for 7290000000301 and 7290000000302, whose "milk 3 pack" takes the step: (2, 0, 0) and (2, 0, 1), so in `test_steps`' expected order both come before 7290000000201; `order_key` of the first tie is `(5, 0, 0, "b fresh milk 3%", "7290000000404")`, and of 7290000000301 with `typed="MILK 3"`, which is normalised, `(2, 0, 0, "fresh milk", "7290000000301")`.
  - `test_the_order_changes_what_is_shown_only_past_50`: n products the model calls "Milk biscuit <k>" and n "Fresh milk <k>", Hebrew titles, files cut at 2,000 bytes, the search "milk". The fresh milks come first; against the same with `in_english` patched to answer False, the order differs, and the products shown are the same for n of 20 and 25 and not for 26 and 60.
  - `test_only_a_whole_english_word_s_parts_and_full_lists_move`, on `world` at 600, against the same patch: the manifest's counts and whole marks are equal; every node whose files differ is a whole English word in parts, "milk" among them; each search with no Hebrew letter shows the same products, or both lists hold 50; all three outcomes occur (the same list, another order, other products).
  - `tests/words_registry.py`: `brute_looser` and `brute_near` pass the search as `typed`.
- [ ] **Step 3: Failing tests of the looser and near lists,** in `tests/test_looser.py`, each shelf added to `asked()`, so the script answers them too.
  - `test_near_matches_put_the_thing_itself_first`: six products shown as "Ice cream scoop <k>" and six as "Vanilla ice cream <k>". "ice cream tub" gives the six vanillas, then scoops 0 to 3; "ice cream מגבת" gives, as today, the six scoops, then vanillas 0 to 3. With five of each, "ice cream tub" shows the same ten as with the step patched off, in another order.
  - `test_the_rules_take_the_order_of_the_search_as_typed`: "Sugar free sweets", "Cola zero sugar", "Snack time", "Salty snack". "without sugar": the cola, then the sweets. "snack": the salty snack, then "Snack time"; "snack של": the reverse, as today.
  - `tests/test_names_score.py`, `test_a_mixed_search_s_miss_is_ranked_as_typed`: 50 products titled "snack bar <n>" and one "salty snack"; for "snack של" that one's cause is "50 better matches".
- [ ] **Step 4: Failing tests of the script,** in `tests/test_search_js.py`: `test_the_scripts_phrase_table_is_the_pythons` (two markers, ASCII between them, equal to `PHRASE`); `test_main_phrases_agree_with_python` (the names of `PHRASE_CASES`, and every name of `extras(registry(400, "q50-a"), "q50-a")`, normalised); `test_the_thing_itself_first_as_python_has_it` (every search of `ENGLISH_CASES` on every entry of it, `stepOf` against `step`).
- [ ] **Step 5: Run** `$PY -m pytest tests/test_wordindex.py tests/test_looser.py tests/test_search_js.py tests/test_looser_js.py` and `$NPY -m pytest tests/test_names_score.py`. Expected: import errors for `main_phrase` and `PHRASE`; the scorer's new test alone passes, since its rule is broken only once the step exists.
- [ ] **Step 6: Implement,** the docstrings with it: `wordindex.py`'s "The ranking" (eight steps, an English search, the main phrase) and `order_key`'s use in `looser.py` and `score.py`; the script's opening comment ("ranked in seven steps") and the harness's list of ops. Step 1 is asked before the loop over the others, since step 2 stands between. The same commands pass; the script's ASCII check prints 0.
- [ ] **Step 7: The golden repin.** `$LOCK 1800 $PY -m pytest tests/test_golden_90.py -k pinned` fails on the pin alone; `GOLDEN_90_REPIN=1` with the same command; `git diff tests/golden` moves `site/search.js` and the 91 `day/` lines and no other; then the whole file passes.
- [ ] **Step 8: Planted bugs.** 73 new. The reviewer's copy caught the 52 of them the plan first held.
  - Twenty-nine in each language, "in the script" in the second's name: a Hebrew search takes the step; a mixed one does; a joining word, a bracket, a comma does not end the phrase (three); the comma left on the word; amounts kept; pack words kept; one word dropped at the end and no more; a part of a word read as an amount; a half-typed last word fits; the words anywhere in the phrase fit; the first name that fits taken, not the one with the fewest words before; a chain's name before fewer words; a model's name before a chain's in step 2; the same in step 1; an equal name after step 2; the words before left out of the order; the title alone asked; a search with no letter in it takes the step; a comma inside a word ends the phrase; a comma standing alone is kept as a word; a joining word that opens a name ends the phrase; nothing set aside; a word set aside not asked for; it asked for as part of a word; it asked for in another of the product's names; it not found before a comma; a search with nothing left fits every name.
  - Python alone: `typed` taken as it comes, not normalised; any script's digit in an amount; "and" a joining word; a big word's files in the old order.
  - The script alone: a joining word missing from its table; the word step's list in the old order.
  - The looser and the near lists, in each language: in the old order; asked by the words matched (eight).
  - The scorer: asked by the words matched.

  Older:
  - Re-anchored: 3920, 3923, 3931, 3969, 5793, 7937, 7990, 8099.
  - Renamed for the new numbers: "step 4 across two names" is step 5 (3922 and its script twin, 3970), "step 6 judged by its first word's name" is step 7 (3931 and its twin, 3988).
  - Unchanged, run again: 3921 and 3987 (the title's step merged), 3965, 5794, 7886, 7944, 8021, 8098.

  Commit. The list holds 5,971.

### Task 2: The practice half, the owner's table, the docs (main session; the read is the owner's)

- [ ] **Step 1: Push the branch;** CI's full run on Task 1's commit is green.
- [ ] **Step 2: The practice half, once.** From the worktree, everything committed, with row A's checkout made as [operations.md](operations.md), "The scoring and the scorecard", says:

```sh
$LOCK 600 env PYTHONPATH=src:offline $NPY -m names --data ../il-grocery-prices/data score --half tuning --rows C \
  --extras ../il-grocery-prices/data/names/runs/2026-12-16/085112Z-batch-7cd0 \
  --release ../il-grocery-prices/data/names/releases/2026-12-24.1.json --checkout <row A's checkout>
```

  Expected, of the searches pooled: English first 35, first 3 67, first 10 96, in the 50 112, of 150; everyday 69 and 119 (first 10, in the 50); brand or variant 113 and 117; another chain's name 491 and 494 of 495. The scoring's `places` equal those of the record made again with the owner's four answers, search by search. **Any other figure stops the task.** The release is the design's, not the newest.
- [ ] **Step 3: The index's time:** the time of `shopper.wordindex.files` over the practice registry, with main's `src` and then the branch's, three runs each, alternating: the lowest of the branch's is at most 0.5 CPU s above main's (0.3 on the prototype, 0.4 on the reviewer's copy with the owner's two answers in it, one run each). More stops the task.
- [ ] **Step 4 (owner): the table.** The first three products of twelve searches, by main's code and by the branch's, over the newest registry on the Mac: ice cream, milk, butter, bread, cheese, coffee, chocolate milk, dish soap, peanut butter, ice cream tub, milk 3%, gloves m. Asked: is any of the twelve worse than today?
- [ ] **Step 5: Docs.**
  - `product-names.md`, section 5: the list of steps, eight, with the main phrase and the English search in two sentences and a pointer to the design; decision 12's "seven steps" becomes "the steps of section 5".
  - `looser-search.md`, rule 7: in an English search the lists of all the rules take that order; a mixed one keeps its own.
  - `operations.md`, "Sizing": Step 3's figures.
  - `search-order-and-typos.md`: its status; what mixes (the section above, in place of its sentence); the count of files that may change by one; near lists of ten beside lists of 50; that the search as typed is asked.
  - `docs/README.md`: the design and this plan. `README.md`: the counts in two places and the comment in `mutations.yml`, from CI's run; and under the table of 24 December, that the order of English searches has changed since and the set-aside searches were not scored again.

### Task 3: Review, live (main session; the owner's steps as marked)

- [ ] **Step 1: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on `git diff main...q100-english-order`; each finding checked against its source; fixes, then a re-review of the fixes. CI green on the head.
- [ ] **Step 2 (owner's go): merge into main,** and with it the docs branch `q76-counted-apart` (one commit, `docs/honest-verdicts.md`).
- [ ] **Step 3 (owner's go): push main.** CI green on main.
- [ ] **Step 4 (owner's go): deploy,** once q99's first run has been read, after that day's pages are up, any rerun included, and finished before 06:30 Israel time. Expected change set: both functions' code and the DuckDB layer's churn; no schedule, permission or bucket.
- [ ] **Step 5: The first morning,** read-only: no alert from this change; the `words` step's seconds, the run's total and its memory beside the day before's; the count of word files as the day before's, give or take the day's own products; the live `search.js` is main's by SHA-256.
- [ ] **Step 6 (owner): the search on the phone,** a few of the twelve, "ice cream tub", one Hebrew search. `search-order-and-typos.md` then says the order is live, and since when.

Going back is a deploy of the commit before; the next day's run writes the old order, with the same minutes of mixing. A rerun of the same day on the older code is refused, since the day's stored forecasts name the newer code (`shopper/freeze.py`, `ForecastsDiffer`), so a bad order stays up until then. Nothing stored needs undoing.

## Deviations

- **28 December 2026, Task 1.** In the looser and near lists, what a search asks for is worked out once for each product, not once for each set of words: one short trim, and a cache would be more code than it saves. No answer changes.
- **28 December 2026, after the whole-branch review.** The review tried words nobody had listed: "onion", "peach", "banana" and "lemon" opened with flavoured products and cleaners, worse than before the change, since the produce itself is named in the plural. The owner's answer: a plural counts as the word. With it "no." joins the pack words, so "Osem spaghetti no. 8" is spaghetti. The review also found that today's own list, shown when the word index is not read, had no test of the new order, and that four marks of an amount had no case: both added. The planted bugs grow from 73 to 91, the list to 5,989.
- **28 December 2026, the owner's word after that: "do the strawberry fix now".** A name's word in "ies" is also filed and matched in its "y" form. It changes which products a search finds, not only their order, so it is a commit of its own; 8 more planted bugs, the list 5,997. Tried first on the real names: no practice place moves, the index keeps its 4,813 files.
- **28 December 2026, after the review of the two commits.** "es" had counted after any word, so "tub" took "tubes" for its plural and the half-typed "noodl" took "noodles": now only after the six endings that take it. Four rules had no case that failed without them (letters alone before "ies"; a typed plural does not take a singular; near matches by the "y" form; the "es" rule itself): cases and 8 planted bugs added, the list 6,005.
- **28 December 2026, Task 2, Step 4.** The table is made over the registry of 27 December with the names of release 2026-12-28.1, the newest of each on the Mac.
- **29 December 2026, main merged into the branch before Task 3.** Main had gained the new rules of a "without" search (q104, [looser-search.md](looser-search.md)) and the deals that need a second item (q101). Both of the search's changes stand whole. The pin of `test_a_hebrew_or_mixed_search_keeps_its_order` in `tests/test_looser.py`, `9e0b627acbca0175` in Task 1, is now `8c0c0aa6c8c503c9`: of its 787 searches six changed, each ending in a "without" with nothing after it, which q104 made show nothing; main alone gives the same lists. The planted bugs are 6,121.
- **29 December 2026, the second change to "without" searches merged in, before Task 3** (q102, [looser-search.md](looser-search.md)). Both changes stand whole. The pin of `test_a_hebrew_or_mixed_search_keeps_its_order` is now `8dc4e08c6c774048`: of its 787 searches 14 changed, 12 a Hebrew food then "free" and two a Hebrew food then "fre", which q102 reads as "without"; q102's code without the English order gives the same lists. The planted bugs are 6,220.

## Questions for the owner

None open. The design's three questions were answered on 28 December 2026; all three concern the typos. Two on the order, asked and answered the same evening:

1. **Does a joining word that opens a name, as in the brand Of Tov, count as an ordinary word?** "Yes, ordinary word": "hot dogs" then lists Of Tov's chicken hot dogs, 46th to 48th of 50, where the plan as first written showed none. It touches 65 names, 63 opening with "of" (39 of them Of Tov) and 2 with "no".
2. **Does a search that ends in a number, "milk 3%", take the new order?** "Yes, if the name has it." The review found that a size letter needs the same guard ("gloves m" opened with gloves of no size), so every word set aside must stand in the name, pack words too: this plan's reading of the answer.

Two more, after the whole-branch review:

3. **Does a plural count as the word?** "Yes, count plurals": "lemon" opens with lemons, not with toilet gel, "onion" with onions, "egg" with eggs.
4. **Is "no." set aside at a name's end, as in "Osem spaghetti no. 8"?** "Yes, ignore it": 99 names.
