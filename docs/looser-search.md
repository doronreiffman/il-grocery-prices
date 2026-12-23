# A looser search when nothing matches (q88)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships.

**Status:** approved by the owner on 23 December 2026, with one change of that day: a "without" search drops the products that do not fit it, those shown today included (rule 6). Its plan is [looser-search-plan.md](looser-search-plan.md); nothing is built. The owner settled on 22 December that search changes before the held-out test searches are scored, and on 23 December that near matches are part of the change. The calls this document makes are listed in its last section, and the owner can overturn any.

## Why

A search finds a product when every typed word starts a word of one of its names ([product-names.md](product-names.md), section 5). So one small word the label lacks empties the list: "מיונז של יוחננוף" finds nothing, though "מיונז יוחננוף" does. Of the 450 shopper-style searches in the practice half of the test, 71 show an empty list today.

## Goal, non-goals, anti-goal

- **Goal:** a search that would show nothing shows the product when a small word, an attached letter, a size word or one odd word is all that stands in the way.
- **Not in this change:** typing mistakes (a wrong, missing or swapped letter), and the order of long lists. Of the 82 everyday searches that miss, 49 are of that second kind: "סוכר" shows the product at 23.
- **Anti-goal:** a list that works today changing: outside "without" searches, no product shown today moves or goes. And no product with peanuts for a search that says "without peanuts". Today "ללא בוטנים" shows three products and "peanut free" five, every one of them with peanuts.

## The design

Today's search runs first, unchanged. What follows runs in the browser, on the files the site already publishes.

1. **When.** The rules (3 to 5) run when today's list is empty. A "without" search (rule 6) always runs them.
2. **Parts.** The search is cut into parts, each a word or a short phrase with the forms it may take. A product matches when it holds every part in one of its forms, by today's rule: each word of the form starts a word of one of its names.
3. **Small words.** "של" and "עם" are left out.
4. **Attached letters.** A word of four letters or more starting with ב, ו, ל or מ may also match without that letter: "בפחית", "פחית".
5. **Size words.** An amount and a unit may also match the size word the index files: "2 קילו" and "2 kilo" as "2kg", "חצי ליטר" as "500ml", "קילו וחצי" as "1.5kg". A lone "קילו" or "ליטר" is one of them. The units: kilograms, litres, grams and millilitres, in Hebrew and English, in full and in short; the one-letter forms only beside a number.
6. **"Without".** A search is a "without" search when it holds one of these with the word it is about: "בלי", "ללא", "נטול", "נטולת", "נטולי", "no" or "without" before the word, or "free" after it, joined by a hyphen or not ("free range" is not one). "תוספת" and its short forms, and "added", may stand between: "ללא תוספת סוכר" is about the sugar. The two make one part, and a product holds that part only when one of its names says it as a phrase: any of the words before, or "free" after, right beside the word, "added" allowed between. So "בלי בוטנים" is not met by a name with "ללא סוכר" and "בוטנים" apart. The list is then today's products that hold the part, in today's order, and after them the others that match, up to 50. Every other product goes, and when none is left the page says "Nothing found".
7. **Near matches.** When the rules find nothing either, and the search has three parts or more, the products holding all the parts but one are shown, ten at most. Here a word must match a whole word, not only its start: otherwise "tub" finds Tuborg. The products that lack the same part stand together, the smallest group first, and inside a group in today's order.
8. **No near matches for a diet.** A search gets none when it holds any of rule 6's words, alone or joined by a hyphen, "non", a word starting with "לל" (the labels' short forms, such as לל"ג), or a word for vegan, vegetarian, kosher or parve, in either language. It shows "Nothing found", as today.

**What the page says.** Above near matches: "Nothing has all of those words. These have all but one." The rules say nothing. A product's English name shows under the chain's when it holds the words the product matched on, not every word typed: otherwise a near match for an English search would lose it.

**What it reads.** The manifest, already read, tells most of the words no product has. For the rules, the script reads the files of the one part with the fewest products. For near matches it reads those of the two parts with the fewest, since a product that lacks one part holds at least one of any two; when one part is known to be nowhere, one is enough. A "without" search judges today's products by the entries those files hold, and one they do not hold by the names today's search has for it. The index stores only the first 50 products for the start of a common word, so while such a word is half typed ("ללא גל"), today's list stands. A file that cannot be read ends the step, and the page shows what it shows today.

**Where it lives.** `src/shopper/static/search.js`, and its Python twin `src/shopper/wordindex.py`, which the tests hold to each other and the scorer uses. No file of the index changes, so no key, layout or upload does.

**One repair goes with it,** left by the names' build for the next change to the script: a manifest naming more file parts for a word than it has products is read as damaged, by the script, the twin and the site check. Today a huge count would stop the script or hang the check. No build writes one.

## Measured

On the practice half of the test, 23 December 2026, with a prototype in Python over the site's own files: the registry of 23 November (25,229 products) and the full run's names. The held-out half was not touched.

| Product in the first 10 | Today | This design |
|---|---|---|
| Brand or variant (150 searches) | 52.7% | 76.7% |
| English (150) | 57.4% | 60.2% |
| Everyday (150) | 44.7% | 45.3% |
| Another chain's name (495) | 99.2% | 99.2% |

- **41 searches gained, none lost.** Of the 71 empty lists, the rules fill 24 (the product in the first 10 for 20) and near matches 27 (20); 20 stay empty. One more gain is a "without" search whose list was short.
- **Nothing shown today moved** in the 934 searches that are not "without" searches. In the 11 that are, two products went, neither the one searched for.
- **"Without" searches, by hand.** 28 common ones, 14 in each language, 23 December. Every product went from "ללא בוטנים" (3), "peanut free" (5), "nut free" (2), "milk free chocolate" (10) and "שוקולד בלי חלב" (1), and 49 of 50 from "ללא חלב". None went from the searches for no gluten, sugar, lactose, caffeine or alcohol, and "לחם בלי גלוטן" grew from 3 to 37.
- **Near matches need three parts.** On searches of two words the product reached the first 10 for 3 of 18, among much noise ("lm blue" gave soap); on three or more, 20 of 29.
- **Downloads.** The rules read 1 or 2 more files, 4.5 KB compressed at the median and 21 at most; near matches 1 or 2 more, 16.5 KB and 49; the "without" searches by hand, 0 to 2 more and 46 KB at most. Typed letter by letter, a search that finds something today read nothing more, in 80 drawn at random.
- **While typing,** near matches can come and go before the last word is whole: at 111 of the 876 letters typed over the 71 searches.

**What these figures are not.** The rules were chosen on these same searches, so the held-out half will likely show less. A model that had seen the products' names wrote the searches; no shopper did.

## Left as it is

- The site reads names, not ingredients. A "without" search shows the products whose names say so; it is no statement about allergens, and a product that has none of the thing but does not say so in its names is not shown.
- A word file whose name is too long for the disk: it needs over 150,000 bytes of products sharing one word's first 51 letters.

## Tests

- Each rule tested on made-up names, in Python and in the script, by the shared cases that hold the two together; a planted bug for each rule and each bound.
- For every case where today's list is not empty and the search is not a "without" search: the same products in the same places.
- The peanuts and milk chocolate cases in both languages, "ללא תוספת סוכר", "free range", and one for each diet word: no near match.
- The practice half rescored by the project's own scorer, and set against the table above; a difference is explained before the change ships.
- Then the owner's look on the phone, after the first morning.

## Cost

None a month: no new file, no model call, no new part of AWS. A looser search asks for one or two more of the files already published.

## After it ships

The held-out half is scored once, with rows B and C on this search and row A on the search before the word index, and the scorecard goes out with a new release (owner, 22 December 2026).

## The draft's calls

1. The rules run on an empty list only, "without" searches apart (the owner's change). Run on every search, their matches added after today's, they gained 2 more practice searches, for looser products and more downloads on lists that already work.
2. "של" and "עם" only. "את", "או" and "גם", and in English "with", "of", "and", "for", "the", "in" and "a", recovered no practice search.
3. Four letters (ב, ו, ל, מ): adding ה, ש and כ recovered none.
4. Near matches stop at ten.
5. The words of rule 8, wider than the practice searches need: a wrong near match there can harm someone, and "Nothing found" cannot.
6. The line above near matches, as worded.
7. English "without" searches are read as the Hebrew ones are: the wrong lists are as wrong there.
