# One letter off still finds it (q69) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "production, a live public portfolio site: test-first, a planted bug for every rule, a fresh review before anything ships."

**Goal:** a search with one letter missing, extra, swapped or (in a word of five letters or more) wrong still finds the product: "קטשופ הייץ" and "קשטופ היינץ" show Heinz ketchup instead of "Nothing found".

**Architecture:** each morning the site run writes, beside the word index, one small file for each first letter: every word of four letters or more that some product's name holds, with the count of products that hold it. When a search shows nothing, the page reads the lists of its long words' first letters. If exactly one long word starts no word of any name, the search is run again with that word's close spellings in its place, the commonest first, three at most, and the first that finds products is shown under one line. The step never runs for a search that says "without", is on its way to saying it, or names a food on the avoid list or a diet, and never reads a word as one of those. The same rules are written twice, in Python (which also makes the lists and scores the test searches) and in the page's script, and tests hold the two to each other.

**Tech stack:** Python 3.13, plain JavaScript (Node runs its tests; CI pins 22.11.0), pytest, `scripts/mutation_check.py`. No new dependency, no new part of AWS.

**Spec:** [search-order-and-typos.md](search-order-and-typos.md), change 2 and everything after it, approved 28 December 2026. Executors read both. Change 1, the order of English searches (q100), is live since the site run of 31 December 2026.

**Revised 31 December 2026** on main as it is (9d8811c), with the owner's go to build it that day. Since the plan was written main has gained new ways of saying "without", "אין" and a half-typed "free" among them (q102, q104), and the front page's search box (q107). What the revision changes: one more thing stops the step, a search that names something to be without; the half-typed rule knows "אין"; the figures, run again; the tests that go with them.

## Premises checked (29 December 2026; again 31 December)

"The prototype" is a throwaway copy of main, changed the way this plan says and run: of 852454c on 29 December, of main 399a488 on 31 December, then of main 9d8811c with this revision's rule in its final place. The last two give the same answer, field by field, for 16,477 searches, each with the step and without. A figure below is of 31 December unless it says otherwise. The data is the first run's: the names of 27 December with release 2026-12-28.1, and the practice registry with release 2026-12-24.1.

| Premise | Result | Source |
|---|---|---|
| The code this lands on | main 9d8811c: `search` (`looser.py`:592), `looserFor` and `withWords` (`search.js`:993, 1232), `files` (`wordindex.py`:357), `_words` (`build.py`:544), `_word_problems` (`check.py`:564), `_ranked_lists` (`offline/names/score.py`:208) | read |
| The rules below are the design's | over the design's own misspelt practice searches (the trial's texts, from its record), the prototype gives the trial's answer, list or none and the spelling used, for 3,760 of 3,774. 13 of the others hold a word the avoid list has gained since the trial (q102, q104). The last is rule 5 kept to the letter: "וליי" starts "וליימ16ג", a word of a name, so it is left as typed, where the trial replaced it | one run, to check the plan against the trial, never to choose a rule |
| What the step adds | product in the first 10, misspelt in the owner's three kinds: 1,815 of 2,287, against 1,479 on main: 336 more. English 181 of 273, everyday 121 of 207, brand or variant 216 of 339, another chain's name 1,297 of 1,468. A wrong letter: 594 of 763, against 481. (The design, before the avoid list grew: 1,825, and 597.) | the same run |
| Nothing else moves | none of the 945 practice searches as typed gets a close-spelling list, and no place moves. Of 16,477 searches, the 6,990 that show a list on main (near matches aside) or are flagged give the same answer with the step, and none of the 5,978 that name something to be without gets a close spelling or a near match. Of the 1,935 tests of the word index, the looser search and the script, 1,933 pass on the prototype with no edit but one field added to the twin's answer; the two that fail are one test, at its two limits, that lists the index's files | main against the prototype; `tests/test_wordindex.py`, `test_looser.py`, `test_looser_js.py`, `test_search_js.py` |
| The two languages agree | no difference on 1,618 misspelt names of things to avoid, 105,443 searches on the shelves of q102's and q104's tests, 1,150 misspelt searches over the tests' registry at both file limits (334 lists; 29 December), 4,003 random pairs of words (29 December), and the shared cases of Task 2 | the prototype's script against its Python |
| The step against an answer worked with no index | equal on 1,200 more such searches (670 lists): each close spelling made from the typed word, each list from every product | a brute-force twin, Task 2's `brute_respelt` |
| The plan's own cases | every case written out in Tasks 1 and 2 was run on the prototype, this revision's too, and gives what the plan says; the page's line, the quiet failure of a list and the scorer's cause were tried by hand; the tests named but not written out (the page's, the build's, the check's) were not run | the prototype |
| "One letter off" as code | equal to making every one-letter change, on 2,658,009 pairs of words of one to six letters over three letters (29 December), and on 1,192,464 pairs again | the prototype's `_one_off` |
| The lists' size | registry of 27 December (26,204 products), names of release 2026-12-28.1: 48 files, 255,775 bytes in all, 73,978 compressed; the largest, מ, 25,545 bytes (6,160 compressed) against the limit of 150,000 a search file may hold; 17,185 words | the prototype's build |
| The lists' time and memory | 0.25 to 0.27 CPU s on the Mac; under 1 MB. The index took 3.55 CPU s with them | the same build |
| Lambda's own time | UNVERIFIED: its word step runs about twice as long as the Mac's (the design), so about half a second more | the first morning, Task 5 |
| What a search downloads | on the practice registry, of 2,830 misspelt searches: a list showed for 1,279, reading 2 more files at the median, 4 at the 95th in 100, 6 at most; 6.8 KB compressed, 18.1 and 56.6. The step read and found nothing for 992: 2 files and 5.1 KB at the median, 7 files and 69 KB at most. 559 read nothing more. Not counted: one more of today's own pieces, when the misspelt letter is the second of the search (47 of 494 words tried in the plan's review; 4.8 KB compressed at the median, 16.4 at most) | the first run; the review |
| Things to avoid, on real names | the design's sweep on the prototype, a wrong letter added: 13,920 searches that say they avoid one of 24 foods in each language (576 spelt right, 8,532 with the food misspelt by a letter dropped, doubled or swapped, 3,060 by a wrong letter, 1,752 with the "without" word misspelt): no close-spelling list. q102's ways ("אין", "אין בו", "אין בה", "אין בהם", a food then "free" or "fre"), spelt right, with every one-letter misspelling of the food: 115,820 searches, none. "אין" half typed: 40,270, none | the registry of 27 December |
| **The gap that stays;** its first part told to the owner with the question he answered with his go, the cut words to be told before the merge | one of q102's ways with a letter wrong in the "without" word itself *and* the food misspelt: 104 of 587,498 show the food. In all 104 the food is typed in two or three letters, and the "without" word is the one replaced: "אואין בוט" shows peanut bars, "mil freh" fresh milk. Of the same cause: "minus mil" shows M&M's milk chocolate, on the way to "minus milk", which shows nothing. Butter, cheese, cream and yogurt are not on the avoid list, so theirs is wider: 27 of 4,668 with the food spelt right ("cheese freh" shows fresh ricotta), 1,175 of 50,301 with it misspelt. And a label's *cut* word that the avoid list lacks is read as any word, with more letters typed: "מחיטט" as "מחיט", so "לחם מחיטט", which says nothing about avoiding, shows whole wheat bread (10 of 11). The plan's reader tried some 370,000 misspelt names of things to avoid under some 40 ways of naming or avoiding them: none of the ways that say "without" showed the food for four letters typed or more, but "תחליף לסוכב" ("a substitute for" sugar), which shows sweeteners | the same; the revision's read |
| A misspelt food typed alone, or after one word | 93 of 1,932 show a list, most of another word (pears for "אגזים"). The 33 that showed the food in a label's own other spelling on 29 December ("שמושום", "וטנים") are on the avoid list since q102. Three still show some of the food, by a brand or a cut word: "sallt" (Salit cooking salt, both products), "sugak" (Sugat, mostly rice; 7 of 50 are sugar) and "חטיף ומשומ" (8 of 16 snacks hold sesame) | the same; question 1 |
| Searches nobody listed | 400 real English words no name has, drawn by a seed from the Mac's word list: 25 show a list ("senior": an air conditioner's sensor; "globe": gloves). 1,854 of the index's own words, drawn by their product counts and misspelt by rule after the first letter: the word itself 1,373, another word 104 ("peper": baking paper, not pepper), nothing 163, today's own list 214. With a wrong letter tried last: 1,330 and 147, so the approved order stays | the same registry |
| Older planted bugs whose text moves | 54 of 6,753 on the prototype: 26 in `looser.py`, 27 in the script (18 in Task 2, 9 in Task 3) and one in `score.py` (Task 3). A guide, not a target: it goes by how the lines are written | each text sought in the prototype's files, as `tests/test_mutation_targets.py` does |
| Golden lines that move | `site/search.js` and the 91 `day/` lines; 12 new lines, one for each list; no other | the prototype's repin |
| Other tests that must change | three in `tests/test_shop_build.py` and three in `tests/test_basket_handler.py`, each on the word index's figures (Task 1); `tests/test_shop_check.py` (277) and `tests/test_names_score.py` (74) pass with no edit | run on the prototype |
| Where the lists go up | under `search/w/`, so with the word files: before the script and before the manifest, in the site run (`basket/site.py`, `upload`) and in the hand upload (`scripts/publish.sh`) | read |
| The lists at the edge | `search/*` already covers them: the search files' cache policy, compression, and the 30-day rule on old versions (`site-template.yaml`). No stack changes | read |
| A month's cost | about a cent: 48 more files a morning, 1,440 writes a month at the runbook's $0.0055 a thousand ([operations.md](operations.md), "Cost"); storage and Lambda time round to nothing | the runbook's rate, not AWS's page |
| The plan's own review | done 29 December by a fresh reviewer, "ready with changes"; its findings are in this text. The two that touch safety were run again before they were taken: the half-typed "without" (question 2) and the sweep that could not fail (Task 2, Step 2). The revision of 31 December was read against the code by another fresh reviewer, "ready with changes": the units of sizes, a failed manifest, two bounds of the half-typed rule and the store page's address, each untested before, are in this text, and every new case was run on the prototype and seen to fail with its rule broken; the figures of these premises were then run again, and moved by one search in the downloads | the plan-writing rules |

## Owner-run steps

| Step | Task | Cost | Go point |
|---|---|---|---|
| Questions 1 and 2 (at the end) | none | none | answered 29 December 2026 |
| Read the table of searches, before and after | 4 | none | before the merge |
| Merge into main | 5 | none | after the whole-branch review, a green CI, and the deploy of the front page's search box (q107), which is on main and not live: merged first, the next deploy would carry both |
| Push main | 5 | none | its own go |
| Deploy (needs the AWS sign-in to this project's profile) | 5 | none | its own go: once the first run with the front page's search box (q107) has been read, so each morning has one cause |
| Try the search on the live site, on the phone | 5 | none | after the first run with the change |

Nothing here spends on a paid service.

## Parallel work

None. Tasks 1 to 3 each edit the golden pin and `scripts/mutation_check.py`, Tasks 2 and 3 the script, and each rests on the one before.

## Global Constraints

- **Worktree:** `../il-grocery-prices-q69`, branch `q69-typos`, on main 9d8811c or later. `PY` is `../il-grocery-prices/.venv/bin/python`, `NPY` `../il-grocery-prices-q50-names/.venv/bin/python` (it holds the package `tests/test_names_score.py` needs). `$LOCK` is the lock script the brief names: `$LOCK <limit in seconds> <command>`.
- **If main has moved.** Before Task 1, `git diff --stat 9d8811c main -- src/shopper/wordindex.py src/shopper/looser.py src/shopper/static/search.js src/shopper/build.py src/shopper/check.py src/basket/handler.py src/basket/site.py offline/names/score.py scripts/publish.sh tests/search_harness.js tests/words_registry.py tests/test_wordindex.py tests/test_looser.py tests/test_looser_js.py tests/test_search_js.py` prints nothing, or `build.py` for its docstring alone (q108). If it prints more: read the functions the premises name again; find Task 2's older planted bugs by name, not by line; take the counts (tests, planted bugs) from README at the base; and run `tests/test_mutation_targets.py` before the first edit.
- **When the step runs:** only when the word index and the looser rules show no product, nothing is flagged, the search names nothing to be without, every file the rules asked for was read, and today's own files were read. It comes before near matches, so a search that shows near matches today may show a close spelling's list in their place. A search that shows any other product today is never touched: same products, same order, same files read.
- **A listed word:** for each token of each name of a product (the index's own tokens, the "y" forms among them), its letters up to the first character that is no letter, when they are `SPELL_FROM = 4` or more: "omega3" lists "omega", "coca-cola" lists "coca", "b12" lists nothing. Beside it, the count of products that hold it, a product counted once. A letter is a character of Unicode's categories L, and letters are counted by code point, in both languages. So a typed word of letters starts a word of some name exactly when it starts a listed word.
- **The lists:** `search/w/spell/<hex>.json`, `<hex>` the first letter's code point in four hex digits or more, as the word index writes a character. A JSON object, the words in code-point order, each with its count, written as the index's own files are (no spaces, Hebrew as itself). No node file's name has a "/" after `search/w/`, so no name clashes. A list over 150,000 bytes is not written: `{}` goes in its place, which switches the step off for that letter.
- **The word:** a typed word of four letters or more, letters only, that is no unit of a size (`UNIT`; the script's `unitOf`) and starts no listed word. The search must hold exactly one; the same word typed twice is two. The units are rule 5's "sizes": as misspelt words, "10 liters" showed chicken livers and "3 grams" artificial grass, and "cofee 200 grams" held two unknown words and found nothing. A search of sizes alone gets no step at all. A barcode never reaches the step: the page answers it first, as now.
- **Close spellings:** the listed words of that word's own first letter that it is one letter off: a letter of the word missing, a letter extra, two neighbours swapped, or, when the typed word has `WRONG_FROM = 5` letters or more, one letter wrong.
- **Tried:** the commonest first, a tie to the earlier word by code point; the first `SPELL_TRIES = 3`. Each takes the typed word's place wherever it stands, and the search is run again whole: today's own list for that text, the word index, the looser rules; no near matches of its own and no second respelling. The first that shows a product is the answer, as that search shows it: its order, its `flagged`, its `matched`.
- **Never toward a thing to avoid.** Four things stop the step, the first three before it reads a list:
  1. The search names something to be without (`parse(words).things`). `_rules` never counts such a search as nothing found, so neither a close spelling nor near matches follow. One condition, in one place: the next new way of saying "without" is covered the day `parse` learns it. (The recheck's suggestion, put where near matches need it too: q102's own `not things` before them goes, since this does its work.)
  2. The search as typed is not one that may show near matches (`takes_near`, [looser-search.md](looser-search.md), rule 8). The same is asked of the search with each close spelling of the word in its place, the ones past the third too: when *any* of them may not, the step ends, and no other spelling is tried. A misspelt "vegan" ("טבעני") was read as "טבעי", natural, the next word along, and showed cream cheese.
  3. A typed word of two letters or more, other than "with", is the beginning of "free" or of a word of `WITHOUT` (question 2). `WITHOUT` is the "before" words and "אין", "ואין"; never `BEFORE`, which lacks the last two: with it, 1,408 of 3,720 searches such as "אי גבינט" showed the food, and no test of the first draft failed. Nor is there a step when a typed word is one of the table's new row `without_else`: "minus", "מינוס", "היעדר", "משולל" ("minus strawberry" was read as "minis strawberry").
  4. The misspelt word is itself a "without" gone wrong, which the step would mend into a product's word: it is one letter off (`_one_off`) "free" or a word of `WITHOUT` ("נטולל יוגורט" was read as "נטורל יוגורט" and showed yogurts), or it begins with a word of `BEFORE` of three letters or more and goes on ("סלט בלילמון", "בלי לימון" run together, showed the salad with lemon). "אין" is not among those: "אינסטנט" is instant.
- **What is read:** the list of each long word's first letter, in the words' order, each once; the first that cannot be read (missing, not JSON, another shape) ends the step with nothing shown by it. Then whatever each close spelling's search reads. Every one of these reads is quiet: a failure never brings the line about the network.
- **The line,** word for word: `Nothing found. Closest matches:` It stands above the list. The English name under a result goes by the search as read.
- **The twins agree:** the Python function and the script give the same products, order, `flagged`, `near`, `matched`, `respelt` and keys read, on every shared case.
- **`search.js` stays ASCII** and is edited by a script, never by retyping its backslash-u escapes. After any edit, `LC_ALL=C grep -c '[^ -~	]' src/shopper/static/search.js` prints 0.
- **Golden repin:** a task that changes the script or the site's files runs `$LOCK 1800 $PY -m pytest tests/test_golden_90.py -k pinned`, sees it fail on the pin alone, repins (`GOLDEN_90_REPIN=1` with the same command) and checks with `git diff tests/golden` that only the lines its task names moved.
- **Planted bugs:** one for every rule and bound, named `"<the rule> (q69 lists)"`, `(q69 step)`, `(q69 avoid)`, `(q69 page)` or `(q69 score)`, at the end of `MUTATIONS`. Before each commit the new ones and every older one the task names run and are CAUGHT (names passed from Python, under `$LOCK`), and `tests/test_mutation_targets.py` passes.
- **Heavy runs** (the golden, a group of planted bugs, a build over real tables) go one at a time through `$LOCK`. The full suite runs on CI, after the main session's push of this branch.
- **The test searches:** the held-out half is never opened. The practice half has judged many variants and chooses nothing here: it is scored once, in Task 4, only to confirm that no search as typed moved.
- **Left out on purpose:** no alert when a list passes its limit (the run's summary shows the largest list, a sixth of the limit today); no typo help in the first letter, in a word of three letters, or for two misspelt words (the design's "Left as it is").
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file. Docs have no "we". Page words pass `shopper.words.NEVER`.

## What the page downloads, what the site run adds, what a month costs

- **A search that shows a list reads nothing more,** in the prototype's run of the 945 practice searches and by a test of Task 2.
- **A search that shows nothing** and names nothing to avoid reads one list for each first letter among its words of four letters or more: 5 to 6 KB compressed for the largest, a few hundred bytes for most. The script keeps every file it has read, so a list is asked for once a page. Then the files of each close spelling's search, three at most, most of them already read. The premises give the measured figures.
- **The site run:** the lists are made from the tokens the word index has already worked out, in about a quarter of a second on the Mac and under 1 MB; 48 more small files go up in the upload's `words` call, beside about 5,000. The run's summary gains two figures, `lists` and `lists_largest`.
- **A month:** about a cent, for the 48 more writes a morning. No new service, no model call.

## While old and new files mix

| Paired | When | What a visitor sees |
|---|---|---|
| Old script, new lists | the first morning's upload, and a cached script for 5 minutes | the day before's search: an old script asks for no list |
| New script, no list for a letter | never from an upload's order: both uploads put the lists before the script. Every day for a letter that starts no listed word, which has no list (the bucket answers a missing file with 403), and for a list emptied to `{}` | the missing or empty list ends the step quietly: "Nothing found", or near matches, as before the change |
| New script, a list and word files from two mornings | every morning, for the minutes of the upload and 5 more of a browser's cache; an edge keeps a file up to a day, until the upload's last step clears it | a list only proposes a spelling; the products come from the search run again on the word files as they are. A word the list still holds and no product has finds nothing, and the next spelling is tried. No list shows a product the index lacks |

A letter that no word starts with any more keeps its last list in the bucket, since nothing deletes: read the same way, it proposes spellings that find nothing. How long an edge keeps a "not there" answer for a list is UNVERIFIED; only a new script asks for one, by which time the lists are up, and each upload ends by clearing every path.

Going back is a deploy of the commit before: the next morning's script asks for no list, and the lists stay in the bucket, unread. A rerun of the same day on the older code is refused, as for any change (`shopper/freeze.py`, `ForecastsDiffer`). Nothing stored needs undoing.

## Review Focus

1. **A search that avoids a food, with the food misspelt and the "without" in words no table knows, half typed or misspelt** ("snack minus penuts", "חטיף נקי מבוטניים", "chese fre", "בל שמנתת", "אי שמנתת"): "Nothing found", or what today shows. For a food the avoid table names, never the food in a spelling the table knows. For any other food (cheese, butter, garlic), nothing while a typed word is the beginning of "free", "בלי", "אין" or another "without" word (question 2). What stays is the premises' gap: a food typed in two or three letters beside a "without" word that is itself misspelt. (Task 2, on made-up names; Task 4, on real ones.)
2. **A list that is not there or cannot be read** (the first morning's old files, a 403, `{}`, a list of another shape): the step ends with no error and no line about the network, in both languages. (Tasks 2 and 3)
3. **A word that is right:** a rare one, a half-typed one, and one that starts only a word with digits after it ("omega" of "omega3"): never replaced. (Tasks 1 and 2)
4. **A quick typist:** an older search's slower close-spelling answer never replaces a newer one's. (Task 3)

## Files

| File | Responsibility | Task |
|---|---|---|
| `src/shopper/wordindex.py` | the lists: what is listed, their keys, their place among the index's files | 1 |
| `src/shopper/build.py` | the limit on a list, the two figures | 1 |
| `src/shopper/check.py` | a list is one the search can read | 1 |
| `src/basket/handler.py` | the summary's words (docstring only) | 1 |
| `src/shopper/looser.py` | one letter off, the step, its place between the rules and near matches | 2 |
| `src/shopper/static/search.js` | the same, and the page's line | 2, 3 |
| `offline/names/score.py` | rows B and C score the search with the step | 3 |
| `tests/test_typos.py`, `tests/test_typos_js.py` (new) | the step's cases, shared; the script held to Python; the page | 2, 3 |
| `tests/words_registry.py`, `tests/search_harness.js` | the brute-force answer; the harness's ops | 2 |
| `tests/test_wordindex.py`, `test_shop_build.py`, `test_shop_check.py`, `test_basket_handler.py`, `test_looser_js.py`, `test_names_score.py`; the golden pin | the lists and their figures; the twin's answer; the scorer | 1 to 3 |
| docs, README | the rules in words, the figures | 4 |

### Task 1: The words by first letter (Opus)

**Files:** modify `src/shopper/wordindex.py` (`files`; new `spell_key`, `_listed`, `_spellings`; the docstring's "Nodes and files" and "Shapes"), `src/shopper/build.py` (`_words`, `WordFigures`, the `word index:` line `main` prints, the docstring's point 11), `src/shopper/check.py` (`_word_problems`; new `_is_spellings`; the docstring), `src/basket/handler.py` (the docstring's `words`); tests in `tests/test_wordindex.py`, `tests/test_shop_build.py`, `tests/test_shop_check.py`, `tests/test_basket_handler.py`.

**Interfaces:** Produces:

```python
# shopper.wordindex
SPELL_FOLDER = "search/w/spell"
SPELL_FROM = 4
EMPTY_SPELLINGS = b"{}"
def spell_key(letter: str) -> str      # f"{SPELL_FOLDER}/{ord(letter):04x}.json"
def files(covered, extras=None, limit=PIECE_MAX)   # the node files as now, then each list in the letters' order, then the manifest
# shopper.build
WordFigures(files, bytes, largest, manifest, nodes, published, lists: int, lists_largest: int)
```

`files`, `bytes` and `largest` stay the node files' alone, so each morning's figures compare with the day before's. `lists` is the count of lists written; `lists_largest` the largest's bytes as made, over the limit or not.

- [ ] **Step 1: Failing tests,** `tests/test_wordindex.py`.

```python
LISTED_CASES = [("קטשופ", "קטשופ"), ("omega3", "omega"), ("abcd5efgh", "abcd"), ("coca-cola", "coca"), ("b12", None),
                ("abc", None), ("500גרמ", None), ("3d", None), ("דאו.דריי", None)]      # a token, the word it is listed as
```

  - `test_what_a_token_is_listed_as`: `_listed(token) == word` for each.
  - `test_the_words_by_first_letter`: four products, `7290000000001` named "קטשופ היינץ 570 גרם" at one chain and "קטשופ היינץ" at another, with the model's names `Extra("Heinz ketchup", ("Heinz ketchup", "קטשופ"))`; `…002` "קטשופ אסם"; `…003` "Omega3 capsules b12"; `…004` "Strawberries". The lists `files` yields, each read as JSON, are exactly:

```python
{"search/w/spell/0063.json": {"capsules": 1}, "search/w/spell/0068.json": {"heinz": 1},
 "search/w/spell/006b.json": {"ketchup": 1}, "search/w/spell/006f.json": {"omega": 1},
 "search/w/spell/0073.json": {"strawberries": 1, "strawberry": 1},
 "search/w/spell/05d4.json": {"היינצ": 1}, "search/w/spell/05e7.json": {"קטשופ": 2}}
```

    They come in that order, after every node file and before the manifest, which is last; the first's bytes are `b'{"capsules":1}'`. `list(files({}))` is still the empty manifest alone.
  - `test_files_are_pure_and_within_the_limit`: the keys under `SPELL_FOLDER` are set apart before its checks of the node files, and the lists too are the same bytes for the products in any order.
- [ ] **Step 2: Failing tests of the build, the check and the summary.**
  - `tests/test_shop_build.py`: `_figures` counts the lists apart; `test_the_build_takes_no_probe` lists the two new fields; `test_the_command_prints_the_word_index_on_a_line_of_its_own` expects the line `word index: {files} files, {bytes} bytes, the largest {largest}; the manifest {manifest} bytes, {nodes} nodes; {lists} lists of words, the largest {lists_largest}; {seconds} s` and `len(words) == figures.files + figures.lists + 1`. New, `test_a_list_over_its_limit_publishes_an_empty_list`, shaped as `test_a_manifest_over_its_cap_publishes_the_empty_manifest`: with `shop_build.PIECE_MAX` set one byte under the largest list, every list of that size (two in this tree) is `b"{}"`, every other file is as in the whole build, `lists_largest` is the list's bytes as made, and the site check finds no problem; at the list's own size, the list is written.
  - `tests/test_shop_check.py`, by the helpers of `test_a_word_file_over_the_limit_is_refused`: `test_a_list_of_words_the_search_cannot_read_is_refused`, one problem line `search/w/spell/05e7.json: not a list of words the search can read` for each of `[]`, `{"קטשופ": 0}`, `{"קטשופ": true}`, `{"קטשופ": "2"}`, bytes that are no JSON; `{}` and `{"קטשופ": 2}` pass; a list over 150,000 bytes is refused by the rule that holds every word file.
  - `tests/test_basket_handler.py`: `figures_of` gives `lists` and `lists_largest`, the lists apart from the node files; `test_first_run_publishes_the_day_and_pings` names the two new fields after the six; `test_pages_uploaded_counts_no_word_file` and `test_the_summary_carries_the_word_figures_and_upload_steps` pass with them.
- [ ] **Step 3: Run** `$PY -m pytest tests/test_wordindex.py tests/test_shop_build.py tests/test_shop_check.py tests/test_basket_handler.py`. Expected: import errors for `spell_key` and `_listed`.
- [ ] **Step 4: Implement.** In `wordindex.py`, called from `files` between the nodes and the manifest (`yield from _spellings(toks)`):

```python
def _listed(token: str) -> str | None:
    """The word a token is listed as: its letters up to the first character that is none, when they are SPELL_FROM or
    more; else None."""
    end = next((place for place, char in enumerate(token) if not char.isalpha()), len(token))
    return token[:end] if end >= SPELL_FROM else None


def _spellings(toks: list[list[tuple[str, ...]]]) -> Iterator[tuple[str, bytes]]:
    """(site key, bytes) of each letter's words, in the letters' order: a JSON object of each listed word of the
    products' tokens with the count of products that hold it, the words in order."""
    counts = defaultdict(int)
    for names in toks:
        for word in {_listed(token) for name in names for token in name} - {None}:
            counts[word] += 1
    for letter, words in groupby(sorted(counts), key=lambda word: word[0]):
        yield spell_key(letter), _encode({word: counts[word] for word in words})
```

  In `build._words`, a key under `SPELL_FOLDER` is counted in the two new figures and, when its body is over `PIECE_MAX`, written as `EMPTY_SPELLINGS`. In `check._word_problems`, each file under `SPELL_FOLDER` must be a JSON object whose values are whole numbers of one or more (`true` is none), else the problem line above.
- [ ] **Step 5: Run** the four files to green; the golden repin (the 91 `day/` lines move, and one new line appears for each list; `site/search.js` does not move in this task).
- [ ] **Step 6: Planted bugs** `(q69 lists)`, fifteen. `wordindex.py`: a word of three letters listed; a word listed with the digits after it; a word with digits after it not listed; a product counted once for each name that holds the word; a word filed under its second letter; a list after the manifest; the words out of order; a key of fewer than four hex digits. `build.py`: a list over its limit written; a list at its limit emptied; the lists counted among the node files; the largest list's bytes taken after the emptying. `check.py`: a list of another shape passes; a count of zero passes; `true` passes as a count. All caught. Commit; the main session pushes the branch and reads CI's run.

### Task 2: One letter off, in Python and in the script (Opus)

**Files:** modify `src/shopper/looser.py` (`search` becomes `_rules` and a new `search`; new `_one_off`, `_half_without`, `_respelt`, `_is_spellings`; `Answer.respelt`; the docstring gains "One letter off"), `src/shopper/static/search.js` (`looserFor` becomes `rulesFor` and a new `looserFor`; new `spellKey`, `isSpellings`, `oneOff`, `respeltFor`; the header comment; `oneOff` exported), `tests/search_harness.js` (the op `oneOff`; `looser` takes `todays`), `tests/words_registry.py` (`brute_respelt`), `tests/test_looser_js.py` (`_python` gains `respelt`); create `tests/test_typos.py`, `tests/test_typos_js.py`. The page does not change in this task: `withWords` (which since q107 says `nothing`, the page's own line, when a search finds nothing) still calls `looserFor` with five arguments.

**Interfaces:** Consumes Task 1's `spell_key`, `SPELL_FROM`. Produces:

```python
# shopper.looser
WRONG_FROM = 5        # the letters a typed word needs for one wrong letter in it to be forgiven
SPELL_TRIES = 3       # the close spellings a search is run again with, at most
class Answer:         # one more field, last
    respelt: str = ""                    # the search the list is of, one word in a close spelling, normalised; "": as typed
def search(read, query, today, today_read=True, todays: Callable[[str], list[list] | None] | None = None) -> Answer
```

`todays` gives today's own list for another text, or None when its files cannot be read. Without it no close spelling is tried, so every call that gives none answers as before. In the script: `looserFor(get, quietGet, query, today, todayRead, todayOf)`, `todayOf` an async function that rejects where Python's returns None; every answer carries `respelt`. The harness's `looser` payload takes `todays`: today's pieces as `{key: json}`, or `false` for files that cannot be read; with it the op gives `looserFor` a `todayOf` made of `pieceFor` and `matches`.

**`_rules`** is today's `search` with four things changed: it takes the list `keys` to add to, in place of `today_read`; it never works out near matches; it returns three values; and it alone decides that a search with something to be without gets no help. Every return but three goes through one helper:

```python
    def last(given: Answer, near: tuple | None = None) -> tuple[Answer, bool, tuple | None]:
        """An answer no read failed on. It is nothing found when it has no product, is not flagged, and the search names
        nothing to be without: such a search gets neither a close spelling nor near matches."""
        return given, not (given.shown or given.flagged or things), near
```

| Where `search` returns today | `_rules` returns |
|---|---|
| `answer()`: sizes alone | `(answer(), False, None)`, asked first, on its own: no word of it is misspelt, and the word index's own read may have failed |
| `answer()`: something shown and no `things`; nothing shown and nothing to add | `last(answer())` |
| no word of two characters | `last(answer() if WITHOUT.isdisjoint(words) else failed())`: main's own judged answer for "ללא ג" |
| no part has a file to read; a "without" search met a start's first 50 | `last(failed())`: no read failed |
| the manifest, or a word file, could not be read | `(failed(), False, None)`: a failed read |
| the near matches | gone. `may_near = not matched and not first_only and len(parts) >= NEAR_PARTS and takes_near(words)`; `not things` is `last`'s, and `today_read` is `search`'s |
| the end | `last(<the answer as today>, (manifest, parts, english) if may_near else None)` |

The rest is complete here, since the tests leave more than one reading:

```python
def search(read, query, today, today_read=True, todays=None) -> Answer:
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


def _one_off(typed: str, word: str) -> bool:
    """Whether a typed word is one letter away from a word: a letter of it missing, a letter extra, two neighbours
    swapped or, in a typed word of WRONG_FROM letters or more, one letter wrong."""
    short, long = sorted((typed, word), key=len)
    if len(long) - len(short) == 1:
        return any(long[:at] + long[at + 1:] == short for at in range(len(long)))
    differ = [at for at in range(len(typed)) if typed[at] != word[at]] if len(typed) == len(word) else []
    if len(differ) == 1:
        return len(typed) >= WRONG_FROM
    return len(differ) == 2 and differ[1] == differ[0] + 1 and typed[differ[0]] == word[differ[1]] and (
        typed[differ[1]] == word[differ[0]])


def _half_without(word: str) -> bool:
    """Whether a typed word is the beginning, two letters or more, of "free" or of a word of `WITHOUT`; "with" is a word."""
    return len(word) >= 2 and word != "with" and any(whole.startswith(word) for whole in (*WITHOUT, "free"))


def _respelt(read, words: Sequence[str], todays, keys: list[str]) -> Answer | None:
    """The list of the first close spelling that finds products, or None. The keys read are added to `keys`."""
    if not takes_near(words) or any(_half_without(word) for word in words):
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
    close = sorted((known for known in listed if _one_off(word, known)), key=lambda known: (-listed[known], known))
    for known in close[:SPELL_TRIES]:
        respelt = [known if typed == word else typed for typed in words]
        if not takes_near(respelt):
            continue
        text = " ".join(respelt)
        today = todays(text)
        if today is None:
            return None
        found, _, _ = _rules(read, text, today, keys)
        if found.shown:
            return replace(found, read=list(dict.fromkeys(keys)), respelt=text)
    return None


def _is_spellings(value) -> bool:
    return isinstance(value, dict) and all(type(count) is int and count >= 1 for count in value.values())
```

The script's twin is the same, line for line: `rulesFor(get, quietGet, query, today, read)` gives `{ found, nothing, near }`, `near` the object `{ manifest, parts, english }` or null, `read` a set shared with the step, and has the same `last`, `things.length === 0` in it; `respeltFor(quietGet, words, todayOf, read)` reads every file through `quietGet` and runs each close spelling's search as `rulesFor(quietGet, quietGet, text, today, read)`. Four things differ in JavaScript; the first three are held by a case, and the order of ties matters only for letters no name here has: letters are counted and cut with `Array.from`, never by `length`; a typed word is letters only by `/^\p{L}+$/u` (and no unit by `unitOf`); a list's words are its own keys (`Object.keys`), never looked up by name; ties are ordered with `textOrder`.

- [ ] **Step 1: Failing tests,** `tests/test_typos.py`, on shelves made with `test_looser`'s `_shelf` and `_product`. `ask(shelf, typed)` is `search(shelf.built.get, typed, shelf.today(typed), True, lambda text: today_lookup(shelf.todays.get, text))`. On a small shelf a letter that starts no listed word has no list, and a list that is not there ends the step: every letter a case's long words start with needs a word on its shelf.

```python
ONE_OFF_CASES = [                                       # typed, a word, whether typed is one letter off it
    ("הייצ", "היינצ", True), ("היינזצ", "היינצ", True), ("קשטופ", "קטשופ", True),      # missing, extra, swapped
    ("היינז", "היינצ", True), ("purt", "pure", False),                                  # wrong: from five letters typed
    ("abcd", "abcd", False), ("abcde", "abcde", False),                                  # the word itself
    ("abcde", "abc", False), ("abc", "abcde", False), ("abcdef", "abxdyf", False),       # two letters off
    ("abcdef", "adcbef", False), ("abcdef", "bacdfe", False),                            # swapped, not neighbours; two swaps
    ("aabcd", "abcd", True), ("abcd", "aabcd", True), ("abcd", "abcdd", True),           # a doubled letter, either way
    ("abcd", "abdc", True), ("abcd", "bacd", True),                                      # swapped at the end, at the start
    ("ab\U00010400de", "ab\U00010401de", True), ("ab\U00010400d", "ab\U00010401d", False),   # letters are code points
    ("ab\U00010400d", "abd", True), ("ab\U00010400\U00010401d", "ab\U00010401\U00010400d", True),
]
KETCHUP = _shelf({
    "heinz": _product("קטשופ היינץ", shown="Heinz ketchup"),
    "osem": _product("קטשופ אסם", shown="Osem ketchup"),
    "mayonnaise": _product("מיונז היינץ", shown="Heinz mayonnaise"),
    "soap": _product("סבון טהור", shown="Pure soap"),
    "beans": _product("שעועית היינסברג", shown="Heinsberg beans"),
    "omega": _product("כמוסות אומגה3", shown="Omega3 capsules"),
    "water": _product("בקבוק מים", shown="Water bottle"),          # so that words in ב have a list
})
RESPELT = {                                            # a search, the search it is read as, the products shown
    "קטשופ הייץ": ("קטשופ היינצ", ["heinz"]),           # a letter missing
    "קטשופ היינזץ": ("קטשופ היינצ", ["heinz"]),         # a letter extra
    "קשטופ היינץ": ("קטשופ היינצ", ["heinz"]),          # two neighbours swapped
    "קטשופ היינז": ("קטשופ היינצ", ["heinz"]),          # one wrong letter, in a word of five
    "ketchop heinz": ("ketchup heinz", ["heinz"]),
    "KETCHOP  Heinz": ("ketchup heinz", ["heinz"]),     # normalised first
    "קשטופ": ("קטשופ", ["osem", "heinz"]),              # one word, the list in that search's own order
    "קשטופ של היינץ": ("קטשופ של היינצ", ["heinz"]),    # the rules run on the search as read
    "prue soap": ("pure soap", ["soap"]),               # four letters: swapped
    "puree soap": ("pure soap", ["soap"]),              # five typed, four read
    "omega capsuls": ("omega capsules", ["omega"]),     # "omega" starts "omega3", a word of a name
}
AS_TYPED = [                                           # nothing shown, nothing respelt
    "purt soap",                                       # one wrong letter in a word of four
    "sop pure",                                        # three letters
    "ketch4p heinz", "ketch-p heinz",                  # a digit, a mark
    "etchup heinz", "eketchup heinz", "hketchup heinz",   # the first letter
    "ketchop hienz",                                   # two words no name has
    "ketchop ketchop",                                 # the same word twice is two
    "ketchup heins",                                   # "heins" starts "heinsberg": right, however rare
    "kechop heinz",                                    # two letters off
    "soap heinz",                                      # every word right: nothing has both
    "bomega omega",                                    # the first letter again: "omega" is read for the other word
    "קשטופ בהיינץ",                                    # two words no name has, though the rules take the second
]                                                      # without its first letter ("קטשופ בהיינץ" finds the ketchup)
TRIES = _shelf({
    **{f"pasta {n}": _product(f"pasta shape {n}") for n in range(4)},
    **{f"paste {n}": _product(f"paste jar {n}") for n in range(3)},
    **{f"pasty {n}": _product(f"pasty pie {n}") for n in range(2)},
    "pasts": _product("pasts museum"), "pasto": _product("pasto museum"),
})
TRY_CASES = {"pastx shape": ("pasta shape", 4), "pastx jar": ("paste jar", 3), "pastx pie": ("pasty pie", 2),
             "pastx museum": ("", 0)}                  # the search read as, how many shown: the fourth is never tried
WRONG_LISTS = [b"[]", b'["pure"]', b"null", b'"pure"', b"3", b'{"pure": 0}', b'{"pure": -1}', b'{"pure": 1.5}',
               b'{"pure": true}', b'{"pure": "2"}', b'{"pure": null}', b'{"pure": [1]}', b"{", b'{"pure": NaN}', b"\xff"]
```

  - `test_one_letter_off`: `_one_off` on each case.
  - `test_a_close_spelling_finds_the_product`: each of `RESPELT` gives that `respelt` and those products, `near` and `flagged` False. For "קטשופ הייץ", `read` is the manifest, the node file of "קט", then `spell_key("ק")`, `spell_key("ה")`. For "קשטופ של היינץ", `matched` is `{heinz's barcode: ("קטשופ", "היינצ")}`.
  - `test_what_is_left_as_typed`: each of `AS_TYPED` answers `([], False, False, {})` with `respelt == ""`.
  - `test_a_close_spelling_s_list_keeps_its_flag`: sixty products "Omega3 capsules NN", files cut at 2,000 bytes. "omeag cap" reads as "omega cap", shows 50, `flagged` True.
  - `test_three_tries_the_commonest_first`: `TRY_CASES`. `test_a_tie_goes_to_the_earlier_word`: products "pastb roll" and "pasta roll"; "pastx roll" reads as "pasta roll", also with the list of p replaced by `b'{"pastb":1,"pasta":1}'`.
  - `test_a_search_that_shows_a_list_is_untouched`: over `test_looser._first_world()`, every search whose answer without `todays` shows a product that is no near match, or is flagged, gives an equal answer with it; one that shows nothing or near matches and gets no close spelling gives the same products, and the same keys but for those under `SPELL_FOLDER`.
  - `test_a_flagged_search_is_not_respelt`: sixty products "פחית מספר NN", sixty "קופסה ירוקה NN" and one "קופסה בפרחי שדה", files cut at 2,000 bytes. "בפחי קופ" stays flagged with nothing shown, though "בפרחי קופ" finds the last.
  - `test_today_s_list_is_asked_of_the_search_as_read`: products "קופסת מיניקטשופ היינץ" and "קטשופ אסם". "קשטופ היינץ" shows the first, which only today's own list of "קטשופ היינצ" holds; `todays` was called with that text alone.
  - `test_a_close_spelling_comes_before_near_matches`, on `test_looser.BAGS`: "שקיות זיפ גדולת" reads as "שקיות זיפ גדולות" and shows the large bags alone; with no `todays` it shows the three near matches, as today. "שקיות גליל גדולת" (no bag is both) shows the near matches of the search as typed, `respelt == ""`: the search as read gets none of its own. "שקיות זיפ תלמה" shows its near matches with the two lists' keys in `read` before the near step's.
  - `test_no_close_spelling_without_today_s_files`: `today_read=False` gives nothing; a `todays` that returns None gives the near matches or nothing, as with none.
  - `test_a_size_is_never_misspelt`: products `_product("Paper liners 2")`, `_product("Ground coffee", size=(Decimal("200"), "gml"))` and `_product("Quartet game", size=(Decimal("1000"), "gml"))`. "paper 2 liters", "paper 2 litres", "2 liters" and "quarter kilo" show nothing, `respelt == ""`, the last reading no key under `SPELL_FOLDER`; "cofee 200 grams" reads as "coffee 200 grams" and "quartat kilo" as "quartet kilo", one product each.
  - `test_a_failed_today_s_list_ends_the_step`: on `TRIES`, "pastx jar" with a `todays` that returns None for "pasta jar": nothing shown, and `todays` was asked for that text alone, not for "paste jar", which has three.
  - `test_a_list_that_cannot_be_read_ends_the_step`: "prue soap" with the list of p missing, and as each of `WRONG_LISTS`: nothing shown, no error, and `read` ends `[MANIFEST, spell_key("p")]` (the list of s is not asked for). `b'{"pure": 2.0}'` reads. For "קטשופ הייץ", with the word file the rules read taken away nothing is shown; with the manifest taken away nothing is shown and `read` holds the manifest alone (today's own list has the ketchup, so a failed read taken for "nothing found" would show it).
  - `test_close_spellings_are_brute_force`: 600 searches made by a seed from the names of `registry(400, "q50-a")`, one word of each (four letters or more) misspelt after its first letter in one of the four ways, at both file limits. Where the search without `todays` shows nothing, or near matches, the answer's `respelt` and barcodes equal `brute_respelt(entries, typed, todays)`. A `Counter` proves each kind was met: a close spelling, near matches, nothing, today's own list (670, 32, 338 and 160 on the prototype's draw).
  - `tests/words_registry.py`, `brute_respelt(entries, query, todays) -> tuple[str, list[str]]`: worked from every entry, with no index and no list. The listed words are counted from the entries' tokens; each close spelling is *made* from the typed word (a letter taken out, a letter of the listed words' own put in at each place, two neighbours swapped, a letter replaced from five), never compared with it; each is answered by `brute_looser`.
- [ ] **Step 2: Failing tests of rule 4,** in the same file. They are their own tests because a wrong guess here can harm someone.

```python
GUARDED = _shelf({
    "peanut bar": _product("חטיף בוטנים קראנץ", shown="Peanut crunch snack"),
    "date bar": _product("חטיף תמרים קראנץ", shown="Date crunch snack"),
    "gluten free bread": _product("לחם ללא גלוטן", shown="Bread without gluten"),
    "vegan burger": _product("המבורגר טבעוני", shown="Vegan burger"),
    "wheat": _product("wheat cracker"), "wheel": _product("wheel cracker"),
    "garlic bread": _product("לחם שום", shown="Bread without crust"),
})
NAMED = ["חטיף בוטנים קראנצץ", "peanut cruch snack", "חטיף בוטנימם", "לחם ללא גלוטנן", "לחם ללה גלוטן",
         "bread withuot gluten", "המבורגרר טבעוני", "המבורגר טבעונני", "vegan burgr", "snack date-free cruch",
         "date free cruch", "דל תמרים קראנצץ", "חטיף תמרים קראנצץ 0%", "non date cruch"]
READ_AS = {"חטיף בטנים": ("", []), "vegn burger": ("", []), "crust withuot": ("", []),
           "bread withuot crust": ("", ["garlic bread"]),          # its near match, as today: never read as "without"
           "wheet cracker": ("wheel cracker", ["wheel"])}          # "wheat" is refused; the next spelling is tried
ALLOWED = {"חטיף תמרים קראנצץ": ("חטיפ תמרימ קראנצ", ["date bar"]), "date cruch snack": ("date crunch snack", ["date bar"])}
AWAY = {"חטיף בוטנים קראנצץ": "peanut bar", "peanut cruch snack": "peanut bar", "חטיף בוטנימם": "peanut bar",
        "חטיף בטנים": "peanut bar", "bread withuot gluten": "gluten free bread",
        "vegn burger": "vegan burger", "vegan burgr": "vegan burger", "המבורגר טבעונני": "vegan burger",
        "המבורגרר טבעוני": "vegan burger", "bread withuot crust": "garlic bread", "crust withuot": "garlic bread",
        "wheet cracker": "wheat"}                                  # what each shows with the rule taken away
```

  - `test_a_search_that_names_a_thing_to_avoid_gets_no_close_spelling`: each of `NAMED` has `respelt == ""`, shows nothing, and reads no key under `SPELL_FOLDER`; each of `ALLOWED`, the same typing mistake beside a food nobody avoids, is respelt.
  - `test_no_word_is_read_as_a_thing_to_avoid`: `READ_AS`, the search read as and the products.
  - `test_with_the_rule_away_the_very_thing_shows`: with `shopper.looser.takes_near` patched to answer True and `_half_without` to answer False, each of `AWAY` is respelt and shows that product, so those cases bite by what they show. The rest of `NAMED` bites by the lists it must not read, or is held by `_rules` too ("snack date-free cruch"). ("לחם ללא גלוטנן" says "without" in full, so `_rules` stops it as well: it is in `NAMED` and not in `AWAY`.)
  - `test_a_refused_spelling_takes_one_of_the_three`: four "wheat biscuit N", three "wheel cover N", two "whelt pad N" and one "wheft museum". "wheet cover" reads as "wheel cover" and "wheet pad" as "whelt pad"; "wheet museum" shows nothing, since "wheft" would be a fourth.
  - `test_a_misspelt_thing_to_avoid_is_never_read_as_it`: on `test_looser.TREATS`, a snack for each of the 98 names of things to avoid. Every spelling of each name one letter away that keeps its first letter (a letter dropped, a letter doubled, two neighbours swapped, and at each place one wrong letter drawn by a seed), typed as "<spelling> snack" or "חטיף <spelling>" (1,618 different searches on the prototype), and, on a second shelf `SAID`, under each way of saying "without" that `test_looser` holds (`AVOIDING_HEBREW`, `AVOIDING_ENGLISH`). `SAID` holds one product for each way and each name, named by the phrase itself (`_product(how.format(word))`, 604 products; 9,903 searches, 9,774 of them different), so that the food is the one unknown word: on `TREATS` the way's own word would be a second one, and the step would never run. `respelt == ""` for all. With both rules patched away (`takes_near`, `_half_without`), some spelling of the first kind is respelt and shows the name's own snack for 90 of the 98; the other eight have three letters ("soy", "fat", "rye", "מלח", "חלב", "לוז", "דגי", "אגז") and are never a close spelling. On `SAID`, 95 of the 98 bring their own product, all but "soy", "fat" and "rye".
  - `test_a_search_with_something_to_be_without_is_never_nothing_found`: the searches of `test_looser.PART_CASES` whose `parse` gives `things` (278, which are all those with a "without" part), each word of `WITHOUT` followed by "dates", "dates free", "dates-free", "חמאה free" and "חמאה fre", on the shelves `KETCHUP`, `GUARDED` and `test_looser.TREATS`; and "cookies danish butter fre" on a shelf with "Danish butter cookies", long enough for near matches: `_rules` gives `nothing` False, and the search with `todays` has `respelt == ""`, `near` False and no key under `SPELL_FOLDER` in `read`. 16 of them pass `takes_near` (15 of the 278, "snack butter fre" among them), so that rule alone would not do.
  - `test_a_half_typed_without_gets_no_close_spelling`: products `_product("עוגיות צימוקים", shown="Sugar free raisin cookies")`, `_product("גלידת שמנת בלונדי", shown="Blondie cream ice cream")`, `_product("שמנת איטלקית ואפרסק")` and `_product("גבינה ואיכותית")`, so that each half-typed word starts a word of the product it would bring. "rasin fre", "rasin fre cookies", "rasin fr", "בל שמנתת", "אי שמנתת", "ואי גבינהה" and "וא שמנתת" show nothing, `respelt == ""`; "rasin cookies", "שמנתת גלידת" and "גבינהה" are respelt. With `_half_without` patched to answer False, each of the seven is respelt and shows its product. Its two bounds, on products `_product("Cookies with raisins")` and `_product("קטשופ אסם")`: "cookeis with raisins" reads as "cookies with raisins", and "קשטופ א", its last word one letter, as "קטשופ א".
- [ ] **Step 3: Failing tests of the script,** `tests/test_typos_js.py`: `test_one_letter_off_as_python` (the op `oneOff` on `ONE_OFF_CASES`); `test_the_script_answers_as_python`: every search of Steps 1 and 2 with the files it is asked of, through `test_typos.asked()` (shaped as `test_looser.asked()`, each payload with its `todays`), equal to Python's answer in every field, `read` and `respelt` included; the wrong lists that are JSON; `todays` as `false`; and "constructor set" with the product "Constructer set", which reads as "constructer set": a script that looked a typed word up in the list by name would find every object's own `constructor`. `tests/test_looser_js.py`'s `_python` gains `respelt`, and its tests pass with no other edit.
- [ ] **Step 4: Run** `$PY -m pytest tests/test_typos.py tests/test_typos_js.py`: they fail, `todays` unknown.
- [ ] **Step 5: Implement** both, the docstrings with them: `looser.py`'s gains "One letter off (`_respelt`)", in the words of this plan's Global Constraints, and "The search" says where the step stands; the script's header comment the same. Run `$PY -m pytest tests/test_typos.py tests/test_typos_js.py tests/test_looser.py tests/test_looser_js.py tests/test_search_js.py tests/test_wordindex.py`; the ASCII check; the golden repin (`site/search.js` and the 91 `day/` lines).
- [ ] **Step 6: Planted bugs.** New targets `SHOP_LOOSER_FOR_TYPOS = ("src/shopper/looser.py", ["tests/test_typos.py"])` and `SEARCH_JS_FOR_TYPOS = ("src/shopper/static/search.js", ["tests/test_typos_js.py"])`.
  - `(q69 step)`, each in both languages, "in the script" in the second's name (68): a size's unit respelt; a search of sizes alone respelt; a close spelling though the manifest failed; the next spelling tried after today's list of one failed; a word of three letters respelt; a word with a digit respelt; two unknown words respelt; a word typed twice counted once; a word that starts a rare word respelt; one wrong letter forgiven in a word of four; one wrong letter never forgiven; a missing letter not forgiven; an extra letter not forgiven; swapped neighbours not forgiven; a swap of letters that are not neighbours forgiven; two wrong letters forgiven; the rarest spelling first; a tie in the file's order; a fourth spelling tried; only two tried; the first spelling's empty list ends the step; the close spelling searched alone, the other words dropped; a flagged search respelt; the lists read on after one could not be; a list of another shape read; today's list of the search as read not asked for; near matches before a close spelling; a close spelling though today's files failed; a close spelling after a file of the rules failed; the search as read given near matches of its own; the search respelt before it is normalised; the answer of a close spelling not marked as one; close spellings of another first letter; a close spelling's list not flagged.
  - The script alone (2): letters counted in UTF-16 units; a listed word looked up by name.
  - `(q69 avoid)`, each in both languages (14): "with" taken for a half-typed without; one letter taken for a half-typed without; the lists read for a search that names a thing to avoid; a word read as a thing to avoid; a refused spelling replaced by a fourth; a half-typed without respelt; "אין" half typed not known (`BEFORE` in place of `WITHOUT`). The condition on `things` has its planted bug already, in both languages: q102's "a "without" search given near matches", re-pointed to `last`. The step asks `takes_near` twice. The second asking, of the whole search as read, also refuses whatever the first would, so that either alone keeps the food off the page: the first is caught by the lists it must not read, the second by the product it must not show, and both together by `test_with_the_rule_away_the_very_thing_shows`.
  - Older, re-pointed: the ones `tests/test_mutation_targets.py` names once the code is written, and named again in the commit. On the prototype, `looser.py` 26: `(q88 rules)` 11, `(q88 near)` 8, `(q88 failure)` 2, `(q88 wave)` 1, `(q102 words)` 4. The script 18: `(q88 rules)` 6, `(q88 near)` 7, `(q88 wave)` 1, `(q102 words)` 4. Other counts are no fault by themselves: they go by how the lines are written. Each keeps its name and its meaning, and runs again. One that cannot fail any more is a finding for the report, never dropped or reworded to pass.

  All caught. Commit; the main session pushes and reads CI.

### Task 3: The page's line, and the scorer (Opus)

**Files:** modify `src/shopper/static/search.js` (`withWords`; new `TYPO_LINE`; the header comment), `offline/names/score.py` (`_ranked_lists`; the docstring's "The rows" and "The misses"); tests in `tests/test_typos_js.py`, `tests/test_names_score.py`.

**Interfaces:** Consumes Task 2's `looserFor(…, todayOf)` and `Answer.respelt`. Produces: `TYPO_LINE = "Nothing found. Closest matches:"`; `withWords` gives `looserFor` a `todayOf` that asks for the pieces through the page's kept requests (`fetched`) and rejects when one fails; a list with `respelt` set is written under `<p>` + `TYPO_LINE` + `</p>`, its results' English names matched by the words of `respelt`; the line under a "without" list is still judged by the search as typed. In the scorer, `_ranked_lists` passes `todays`, so rows B and C score the search the page has.

- [ ] **Step 1: Failing tests of the page,** `tests/test_typos_js.py`, with `test_looser_js`'s `_page`, `_lines` and `_asked_for`, on Task 2's shelves:
  - `test_the_typo_line_stands_above_the_list`: for "קטשופ הייץ" and "קשטופ היינץ" the page starts with the line, then `<ul>`; its only `<p>` is the line; it lists Heinz ketchup. Asked at the root and from a store page (`test_search_js`'s `_site(_store_page("osherad"), …)` with `_from_store(…)`): a store page asks for every file from the site's root, and a wrong address there would end the step quietly on every store page.
  - `test_the_english_name_goes_by_the_search_as_read`: "ketchop heinz" shows the row with "Heinz ketchup" under the chain's name.
  - `test_a_search_that_shows_a_list_asks_for_no_list_of_words`: "קטשופ היינץ" asks for no key under `search/w/spell/`.
  - `test_a_list_that_fails_says_nothing_found`: each list of "קטשופ הייץ" in turn, `failing` and `rejecting`: "Nothing found", never the line about the network, and the list was asked for. With every list answering 403, as before the first morning, the same; and `test_looser.BAGS`' "שקיות זיפ תלמה" still shows its near matches under their own line. And for "היינץ קשטופ", whose product today's list does not hold, the word file `node_key("קט")` failing and rejecting: "Nothing found", never the line about the network.
  - `test_a_name_to_avoid_says_nothing_found`: "חטיף בטנים" and "peanut cruch snack" on `GUARDED`.
  - `test_today_s_list_of_the_search_as_read_is_the_page_s`: Task 2's box of ketchup is listed for "קשטופ היינץ".
  - `test_a_slow_close_spelling_never_replaces_a_newer_answer` (Review Focus 4): with the list of ה held back 100 ms, "קטשופ הייץ" typed, then "קטשופ אסם" a turn later: the page shows Osem's ketchup and no line.
  - `test_the_typo_line_passes_the_page_words`: no `NEVER` phrase and no "we", "our" or "us", as `test_the_near_line_passes_the_page_words` checks.
- [ ] **Step 2: Failing tests of the scorer,** `tests/test_names_score.py`: `test_rows_b_and_c_score_the_close_spellings`: with products "קטשופ היינץ" and "קטשופ אסם", the search "קטשופ הייץ" finds the first in rows B and C; a search "קשטופ אסם" whose product is the Heinz one is a miss with the cause "a word starts no token of it", as a near list's miss is.
- [ ] **Step 3: Run** both files: they fail. **Implement.** Run them, `tests/test_looser_js.py` and `tests/test_search_js.py` (`$NPY` for the scorer's file); the ASCII check; the golden repin (`site/search.js` and the 91 `day/` lines).
- [ ] **Step 4: Planted bugs.** `(q69 page)`, nine: today's list of a close spelling asked from the page's own folder; no line above a close spelling's list; the line under the list; the near line in its place; the English name by the words typed; the search box without the close spellings; a list that fails said to be the network; a close spelling's word file that fails said to be the network; today's list asked of the search as typed. `(q69 score)`, one: rows B and C without the close spellings. Older, re-pointed: nine of the script's in `withWords` (`(q88 rules)` 2: "the search box without the looser step" and "a looser file that fails said to be the network"; `(q88 page)` 7), and the scorer's "row B without today's list (q50 score)". Each keeps its name and meaning, and runs again. All caught. Commit; push; CI.

### Task 4: On real names, the owner's table, the docs (main session; a fresh reviewer; the read is the owner's)

- [ ] **Step 1: CI's full run on Task 3's commit is green.**
- [ ] **Step 2: The practice half, once, to confirm that nothing else moved.** From the worktree, everything committed, row A's checkout made as [operations.md](operations.md), "The scoring and the scorecard", says:

```sh
$LOCK 600 env PYTHONPATH=src:offline $NPY -m names --data ../il-grocery-prices/data score --half tuning --rows C \
  --extras ../il-grocery-prices/data/names/runs/2026-12-16/085112Z-batch-7cd0 \
  --release ../il-grocery-prices/data/names/releases/2026-12-24.1.json --checkout <row A's checkout>
```

  Expected: the place of each of the 945 searches equals the record of the English order's last scoring, search by search; and, by a count the main session makes over the same files, none of the 945 answers has `respelt` set. **Any difference stops the task.** No rule is changed on what this run shows.
- [ ] **Step 3: The index's time.** `shopper.wordindex.files` over the practice registry, with main's `src` and then the branch's, three runs each, taken in turn, Low Power Mode off: the lowest of the branch's is at most 0.5 CPU s above main's (the prototype's lists took 0.27). More stops the task.
- [ ] **Step 4: Things to avoid, on real names.** Over the newest registry on the Mac with the newest names release, the branch's `search` with `todays`: the design's sweep, 24 foods in each language under 12 ways of saying "without"; each food spelt right, with a letter dropped, doubled, two swapped, and one wrong letter at each place by a seed; and the "without" word misspelt the same ways; then q102's ways ("אין", "ואין", "אין בו", "אין בה", "אין בהם", a food then "free" or "fre") spelt right and half typed, with the food misspelt the same ways. Expected: no answer with `respelt` set. **One such answer stops the task.** The known gap, a letter wrong in one of q102's ways beside a food of two or three letters, is counted apart and set beside the premises' 104 of 587,498; a food on the avoid list shown for four letters typed or more **stops the task**. Then each misspelt food typed alone, and after "חטיף" or "snack": every list is kept, with the search read as and its first two products, for question 1.
- [ ] **Step 5: Searches nobody listed, main against the branch.** The lesson of the English order: the owner's table and the design's twenty searches missed "lemon" and "onion", which a reviewer's own words found. So, before any table, over the same registry, by both codes:
  - **400 real English words no name has,** drawn by a seed from the Mac's word list (`/usr/share/dict/words`, four to nine letters, starting no listed word).
  - **2,000 of the index's own words,** drawn by a seed in proportion to their products, each misspelt by rule after its first letter (a letter dropped, added, two swapped, one wrong, in turn), typed alone.
  - **300 searches a fresh agent writes** without seeing the design, this plan or any list in them: 100 everyday misspellings of produce, flavours, materials and describing words in each language, and 100 Hebrew words and brand names a supermarket's names may lack.

  Expected: wherever main shows a product that is no near match, the branch shows the same list, the same order. **Any other difference stops the task.** Every search where the branch shows a close-spelling list is written down with the search read as and the first three products. For the index's own words: the counts of the word itself, another word, nothing and today's own list (the prototype: 1,373, 104, 163 and 214 of 1,854; 25 lists for the 400 absent words). A fresh reviewer reads every list of the first and third groups and every "another word" of the second, and marks each: the product meant, a fair guess, a wrong guess, or toward a thing to avoid. **One "toward a thing to avoid" stops the task.**
- [ ] **Step 6: The design's twenty misspellings,** by the branch: fifteen show the product ("קטשופ הייץ", "קשטופ היינץ", "גבינה צהובבה", "אבקת כבסיה", "נייר טאולט", "קורנפלקסס תלמה", "שמפו הד אנד שולדס", "choclate", "tomatto sauce", "ornage juice", "toilet papper", "cofee", "yougurt", "ketchop heinz", "shampoo pantine"), two stay "Nothing found" ("טחינה גולמת", "peanut buter"), three keep today's list ("שוקלד מריר", "olive oli", "טונה סטארקיסט"). The prototype gives exactly these. Another outcome is explained before Step 7.
- [ ] **Step 7 (owner): the table.** With it, in two lines, the part of the gap he has not been told: a wheat word cut short on a label ("לחם מחיטט" shows wheat bread) and brands ("sugak", Sugat's sugar among its rice). Twelve rows, each a search with what main shows and what the branch shows, first three products: the owner's two; five of Step 6; and the five worst wrong guesses Step 5's reviewer marked. Beside it, Step 5's counts in two lines. Asked: is any row worse than "Nothing found"?
- [ ] **Step 8: Docs.**
  - `search-order-and-typos.md`: its status; the lists' key, what is listed and the figures as built; the mix table above in place of its sentence; "Left as it is": a real word no name has can get a guess, and a misspelling can be read as a commoner word ("peper"), each with Step 5's count; while a misspelt word is typed, a list for a shorter or neighbouring word can show for a letter or two (159 of 494 words tried); the premises' gap, a food typed in two or three letters beside a "without" word that is itself misspelt, and a label's cut word ("מחיטט" read as "מחיט"); rule 4 with the half-typed "without" as question 2 is answered.
  - `looser-search.md`, rule 7: a close spelling is tried before near matches. `product-names.md`, section 5: the lists among the index's files, their limit, the check.
  - `operations.md`: "Sizing" (the lists' figures; the summary's `lists` and `lists_largest`, and that a `lists_largest` over 150,000 means that letter's list went up empty); "Cost" (48 more writes a morning).
  - `docs/README.md`: this plan. `README.md`: the counts in two places and the comment in `mutations.yml`, from CI's run.

### Task 5: Review, live (main session; the owner's steps as marked)

- [ ] **Step 1: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on `git diff main...q69-typos`; each finding checked against its source; fixes, then a re-review of the fixes. CI green on the head.
- [ ] **Step 2 (owner's go): merge into main,** once q107's deploy is done.
- [ ] **Step 3 (owner's go): push main.** CI green on main.
- [ ] **Step 4 (owner's go): deploy,** once the first run with the front page's search box (q107) has been read, after that day's site run and any rerun of it, and finished before 06:30 Israel time. Expected change set: both functions' code and the DuckDB layer's churn; no schedule, permission or bucket. The search changes with the next day's site run.
- [ ] **Step 5: The first morning,** read-only: no alert from this change; the summary's `lists` (about 48) and `lists_largest` (about 25,500, under 150,000); the `words` step's seconds, the run's total and its memory beside the day before's; the count of word files as the day before's, give or take the day's own products; the live `search.js` is main's by SHA-256; one list read from the live site is the build's.
- [ ] **Step 6 (owner): the search on the phone.** "קטשופ הייץ" and "קשטופ היינץ" (Heinz ketchup under the line), "cofee", "peanut buter" ("Nothing found"), "לחם בלי גלוטן" (as before, its line under it), and one search that worked before. `search-order-and-typos.md` then says the typos are live, and since when.

## Deviations

- **31 December 2026, Task 2.** `may_near` is `len(parts) >= NEAR_PARTS and takes_near(words)`, in both languages, without the table's `not matched and not first_only`. `last` already decides both: a product that matched is shown, and a start's first 50 flags a search of two parts or more, so neither is nothing found. Asked twice, two older planted bugs in each language could no longer fail. No answer changes (22,298 searches against the code before, 16,610 against the prototype).
- **31 December 2026, Task 2, after its review.** The fourth rule of "Never toward a thing to avoid" and the row `without_else`. The reviewer found that the step mended a misspelt "without" into a product's word, beside a food spelt right that the avoid list need not hold; the plan had looked at misspelt foods and at a half-typed "without", never at this. On the names of 27 December, 18,990 searches of a slip in each such word beside 30 common words: 226 lists before. The rule leaves 84 in that draw: 74 of a misspelt "minus", "מינוס", "היעדר" or "משולל", 7 of "ורין" for "ואין" and 3 of "וקלי" for "ובלי". It costs 1 of the 1,657 practice lists ("ואיזן" for a brand). Holding the four words to one letter off too would leave 10, and cost mayonnaise its commonest slip ("מינוז" is one letter off "מינוס"): not taken.
- **31 December 2026, Task 4's Step 5, before its stop.** A refused spelling ended nothing: the next one was tried. Of 225 guesses on searches nobody had listed, a fresh reader marked 4 "toward a thing to avoid", two of them "vegan" misspelt: "טבעני" as "טבעי" (natural cream cheese, salmon), "טעוני" as "טוני" (Tony's milk chocolate). The design's rule 4 has it right ("a misspelt allergen gets no typo help"), and this plan's "the next spelling is tried" was wrong. Now the step ends when any close spelling is one the search may not be read as. Of the 225, 10 go: both of these and 8 wrong ones ("בותנים", peanuts, showed a hair conditioner). It costs 13 of the 1,657 practice lists ("קותקוס" for couscous: "קוקוס", coconut, is one letter off) and 4 of 1,400 of the index's own words. `READ_AS`' "wheet cracker" shows nothing, and the test that a refused spelling takes one of the three gives way to one that it ends the step. The other two of the 4 stay, on the owner's table: "ממתלק" (sweetener) read as candy, and "נדול", a wrong letter in a four-letter "without", read as noodles.
- **31 December 2026, accepted with it:** the rule knows a word to avoid only when some product's name holds it that day. 55 of the table's 204 words start no listed word, most of them starts nobody types whole: "חטיימ" (wheat) is read as a snack mix. (The whole-branch review found the reason first given here, that such a search says nothing about avoiding, wrong for a diet's word: the next entry.) And when the network drops in the middle of the step the page says "Nothing found", as it does for the same search without the step.
- **31 December 2026, the whole-branch review:** ready to merge, with fixes. Closed in one wave: a wrong letter in a "without" of four letters ("onion fred", "cheese freh": 189 of 2,010 such searches showed the food), for 5 of 1,643 practice lists; a table word that no product's name holds that day ("halal", "celiac": 523 of 17,217 slips of 23 such words were read as another), for 2; four more words in `without_else`; tests for an emptied list and for the script's own half of two rules. Left, by name: "המבורגר טיבוני", two slips from "טבעוני", shows Tivon beef hamburgers; "משוללות" and "משוללים" are read as triangles. Measured whole again after the wave, on the names of 30 December: 1,811 of the 2,287 practice misspellings (1,479 without the step), no place moved; the premises' gap of 104 searches is none of 636,921 for the foods of the avoid list, and 1,142 of 54,969 for butter, cheese, cream and yogurt.
- **31 December 2026, Task 3, after CI.** `offline/names/tune.py` and `tests/test_names_tune.py` changed too, against the premise that no other test does: the tuning report counts results found only through a model's Hebrew name, and the help now finds "טורטיה" for "טורטייה" without one. The brief had named the scorer's own test file and not the other users of `_ranked_lists`.
- **31 December 2026, the premises' two examples of the gap** no longer show: "לחם מחיטט" and "sugak" find nothing since the step ends at a refused spelling, so Step 7's table did not carry them.
- **31 December 2026, the owner's read of the table** (Task 4, Step 7): "no, they're all fine, keep going"; and of the line, "Nothing is spelled like that. These are one letter off.": "is not good. change it to something like, \"nothing found, closest matches\"". It is now "Nothing found. Closest matches:", which is also true of a word spelt right that no shop sells.
- **31 December 2026, accepted after the fix's own review,** each two mistakes or a word likelier to be the product's; Task 4 names them in the design's "Left as it is". (1) "בלי" or "בלא" run on to the food with one of its own letters missing: "בלשוקולד" is read as "בשוקולד" and shows chocolate-coated biscuits; of 852 such spellings, over 213 listed words with "ב" attached, 681 get a list. The design leaves two typos as they are; the foods of the avoid list are refused here as everywhere; and closing it would take the help from 172 of 9,813 plain slips of words with "ב", "ביירה" for beer among them. (2) One wrong letter in a "without" of four letters, which the step forgives in no word: "נטרל יוגורט", "onion fred". (3) "witht strawberry", read as "with".

## Questions for the owner

Both answered on 29 December 2026, as recommended.

1. **A misspelt food from the avoid list, typed with no word of avoiding** ("וטנים", "חטיף וטנים"). The rules refuse to read a word as a food *the list knows*; they could not refuse a label's own other spelling of it, which the list did not hold: 33 of 1,932 such searches showed the food itself.
   - **Answered:** build as approved, and add those label spellings to the avoid list as an item of their own. **Done:** that item (q102) is live since 31 December 2026. The 33 are none, and "חטיף נגד ובטנים", which showed that bar among the near matches, says "Nothing found". 93 of the 1,932 still show a list; three of them show some of the food, by a brand or a cut word (the premises).
2. **A search still on its way to "free" or "בלי", with the food misspelt** ("chese fre", "בל שמנתת"): cheese or cream products until the last letter is typed, or no typo help while a word is the beginning of "free" or of a "without" word.
   - **Answered:** no help. It costs nothing measured, and "Nothing found" cannot harm. Since q102 "cheese fre" spelt right shows nothing either, and "אין" is one of the words.
