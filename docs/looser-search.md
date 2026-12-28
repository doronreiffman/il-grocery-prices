# A looser search when nothing matches (q88)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships.

**Status:** approved by the owner on 23 December 2026, with one change of that day: a "without" search drops the products that do not fit it, those shown today included. The plan's reviews the same day tightened rules 6 to 8 (who may say "without", two things ruled out, which searches get no near match); the owner approved that text, the line under "without" lists and the plan, [looser-search-plan.md](looser-search-plan.md), the same day. Built on 23 December, each task reviewed on its own; the plan's "Deviations" say what changed on the way. Live since the site run of 24 December 2026, 12:33 Israel time; that morning was read clean for the search. The calls this document makes are listed in its last section, and the owner can overturn any.

## Why

A search finds a product when every typed word starts a word of one of its names ([product-names.md](product-names.md), section 5). So one small word the label lacks empties the list: "מיונז של יוחננוף" finds nothing, though "מיונז יוחננוף" does. Of the 450 shopper-style searches in the practice half of the test, 71 show an empty list today.

## Goal, non-goals, anti-goal

- **Goal:** a search that would show nothing shows the product when a small word, an attached letter, a size word or one odd word is all that stands in the way.
- **Not in this change:** typing mistakes (a wrong, missing or swapped letter), and the order of long lists. Of the 82 everyday searches that miss, 49 are of that second kind: "סוכר" shows the product at 23.
- **Anti-goal:** a list that works today changing: outside "without" searches, no product shown today moves or goes. And no product with peanuts for a search that says "without peanuts". Today "ללא בוטנים" shows three products and "peanut free" five, every one of them with peanuts.

## The design

Today's search runs first, unchanged. What follows runs in the browser, on the files the site already publishes.

1. **When.** The rules (3 to 5) run when today's list is empty and the search is more than a size. A "without" search (rule 6) always runs them.
2. **Parts.** The search is cut into parts, each a word or a short phrase with the forms it may take. A product matches when it holds every part in one of its forms, by today's rule: each word of the form starts a word of one of its names.
3. **Small words.** "של" and "עם" are left out.
4. **Attached letters.** A word of four characters or more starting with ב, ו, ל or מ may also match without that letter: "בפחית", "פחית".
5. **Size words.** An amount and a unit may also match the size word the index files: "2 קילו" and "2 kilo" as "2kg", "חצי ליטר" as "500ml", "רבע קילו" as "250g", "קילו וחצי" as "1.5kg". A lone "קילו" or "ליטר" is one of them. The units: kilograms, litres, grams and millilitres, in Hebrew and English, in full and in short; the one-letter forms only beside a number.
6. **"Without".** A search is a "without" search when it names a thing after "בלי", "ללא", "בלא" or a form of "נטול" (with ו in front or not), "no" or "without", or before "free" (a word in Latin letters, joined by a hyphen or not; "free range" is not one). "תוספת" and "added" may stand between: "ללא תוספת סוכר" is about the sugar.
   - **Who may say it.** A product must hold the thing as a word, as today, and be said to be without it, by one of:
     - a chain's own name: the phrase in one name ("ללת מלח" and "לת סוכר" count); the phrase cut off at the name's end with three letters or more left of one of the twelve things below; or a short form (לל"ג and ל"ג for gluten; לל"ס, ללת"ס, ל"ס and "zero" for sugar; ללת"מ for salt);
     - the English name the site shows, which the model wrote ("sugar free", "non-alcoholic", "decaf", "unsalted"), unless a chain's name calls the product low in the thing, or reduced;
     - the two together: a chain's name cut off with a letter or two of the thing left ("עוגיות מזרחיות ללא ג"), and any of the model's names saying the rest, for a product whose English name is shown. A name cut off at the "without" itself says nothing (the owner, 23 December): the model guessed both gluten and sugar for one "עוגיות שוקוציפס ללא".

     A name cut inside the thing's own word says nothing when it may be cut from another: "ללא חלבו" is not milk. Some words start with a thing's letters and are not it: "סוכרלוז" (sucralose) and "סוכריות" (sweets) are not sugar, "חלבון" (protein) and "חלבה" (halva) are not milk, "eggplant" is not egg, "nutmeg" is not a nut. "Free range", "free from" and "free of" say nothing about the word before them. A ל after a number, "חצי", "רבע" or "וחצי" is a litre, and after "מ" a millilitre, not a short "ללא". A short form of two letters at a name's end may be another word cut short ("לג" of "לגבר") and says nothing. ו or "and" carries a "without" on to the next thing only for sugar and salt ("ללת"ס ומלח").

     A name held back from the pages finds a product and vouches for nothing, and nor does a hidden Hebrew name of the model's on its own.
   - **Twelve things are known in both languages** (gluten, sugar, salt, lactose, milk, peanut, nut, egg, soy, fat, caffeine, alcohol), so a Hebrew name answers an English search and the other way round.
   - **The list** is today's products that fit, in today's order, then the others that match, up to 50. Every other product goes, and when none is left the page says "Nothing found".
   - **Two things.** Each with its own "without" word, a product must be without both. When another thing follows ו, "או", "and", "or" or "nor" with none of its own ("ללא גלוטן ובוטנים"), or stands behind a comma, a slash or a plus, nothing is added to today's list: a second thing cannot be told from a flavour ("נטול לקטוז וניל").
7. **Near matches.** When the rules find nothing either, and the search has three parts or more, the products holding all the parts but one are shown, ten at most. Here a word must match a whole word, not only its start: otherwise "tub" finds Tuborg. The products that lack the same part stand together: those lacking the size first, then the smallest group, and inside a group in the order of the word index's list ([product-names.md](product-names.md), section 5). That order's step for English searches is taken, in every list of these rules, when the search as typed is an English one: "snack של" is not, whatever words it is matched by.
8. **No near matches for a thing to avoid, or a diet.** A search gets none when it names one of the twelve things, or another common food allergen by name (each tree nut, sesame, wheat and the other gluten grains, fish, shellfish, mustard, celery, lupin, sulphites, coconut), with up to two attached letters taken off, or half typed from its fourth letter. So it does not matter how the shopper says "without": "חטיף נקי מבוטנים" and "peanut safe chocolate bar" say it in words no list would hold, and the product with the peanuts is the one that lacks only that word. It also gets none when a word in it is about a diet: any of rule 6's words and short forms, "not", "לא", "אין", "אינו", "נקי", "safe", "w/o", a zero amount, low, less or reduced, anything holding "free" or "allerg", ending in "less" or starting with "non" or "low", a word starting with "לל", and the starts of the words for vegan, vegetarian, plant, kosher, passover, halal, parve, coeliac, sensitive, intolerant, diabetic, keto and diet, in both languages where both have one. So does the beginning of one of those last starts from its fourth letter ("vega"), so no near list shows while it is typed. The search then says "Nothing found", as today.

**What the page says.** Above near matches: "Nothing has all of those words. These have all but one." Under every "without" list with a product in it: "Going by product names, some written by AI. Check the label." The other rules say nothing. A product's English name shows under the chain's when it holds the words the product matched on, not every word typed: otherwise a near match for an English search would lose it.

**What it reads.** The manifest, already read, tells most of the words no product has. For the rules, the script reads the files of the one part that is cheapest by today's own order: one whole file first, then a whole word's, then the fewest products. For near matches it reads those of the two cheapest, since a product that lacks one part holds at least one of any two; when one part is known to be nowhere, one is enough. A "without" search judges today's products by the entries those files hold, and one they do not hold by the names today's search has for it. The index stores only the first 50 products for the start of a common word; while such a word is half typed, a "without" search judges today's products by the names today's search has for them, and adds nothing. A file that cannot be read ends the step, and the page shows what it shows today; it never says "these have all but one" about a list it could not read. A "without" search is stricter (the owner, 23 December): when a file fails, today's products are still judged, by the names today's search has for them, and those that do not fit go.

**Where it lives.** `src/shopper/static/search.js`, and its Python twin, a new module `src/shopper/looser.py`, which the tests hold to each other and the scorer uses. No file of the index changes, so no key, layout or upload does.

**One repair goes with it,** left by the names' build for the next change to the script: a manifest naming more file parts for a word than it has products is read as damaged, by the script, the twin and the site check. Today a huge count could stop the script or hang the check. No build writes one.

## Measured

On the practice half of the test, 23 December 2026, with a prototype in Python over the site's own files: the registry of 23 November (25,229 products) and the full run's names. The held-out half was not touched.

| Product in the first 10 | Today | This design |
|---|---|---|
| Brand or variant (150 searches) | 52.7% | 75.0% |
| English (150) | 57.4% | 60.2% |
| Everyday (150) | 44.7% | 45.3% |
| Another chain's name (495) | 99.2% | 99.2% |

- **38 searches gained, none lost,** by the project's own scorer on the finished code, 24 December. Of the 71 empty lists, the rules fill 24, four of them "without" searches (the product in the first 10 for 20), and near matches 23 (17); 24 stay empty. One more gain is a "without" search whose list was short.
- **Nothing shown today moved** in the 931 different searches that are not "without" searches. In the 11 that are, seven products went, none of them the one searched for.
- **"Without" searches, by hand:** 30, in the table below.
- **Near matches need three parts.** On searches of two words the product reached the first 10 for 3 of 18, among much noise ("lm blue" gave soap); on three or more, 20 of 29.
- **Downloads,** on the prototype: the rules read up to 2 more files, 14 KB compressed at most; near matches 1 or 2, 15 KB at the median and 53 at most; the "without" searches by hand up to 49 KB, and 118 KB typed letter by letter. The heaviest search the branch's review found, "בגרם", reads 5 files, 154 KB. A search that finds something today read nothing more, in 80 drawn at random and typed letter by letter.
- **While typing,** lists can come and go before the last word is whole. "eggs free" empties the list until the "r" of "range", and "עוגיות ללא סוכר" is down to a few products until its last letter.

**What these figures are not.** The rules were chosen on these same searches, so the held-out half will likely show less. A model that had seen the products' names wrote the searches; no shopper did.

**"Without" searches, by hand:** products today, how many of them go, and the list after.

| Search | Today | Go | After | Search | Today | Go | After |
|---|---|---|---|---|---|---|---|
| ללא גלוטן | 50 | 0 | 50 | gluten free bread | 21 | 1 | 20 |
| לחם בלי גלוטן | 3 | 0 | 32 | gluten-free pasta | 4 | 0 | 15 |
| לחם ללא גלוטן | 37 | 5 | 32 | sugar free chocolate | 29 | 4 | 33 |
| ללא סוכר | 50 | 0 | 50 | lactose free milk | 11 | 3 | 8 |
| שוקולד ללא סוכר | 49 | 11 | 38 | no added sugar | 50 | 2 | 50 |
| עוגיות ללא סוכר | 46 | 11 | 35 | cookies without sugar | 0 | 0 | 24 |
| קטשופ ללא תוספת סוכר | 2 | 0 | 2 | ketchup no salt | 1 | 0 | 1 |
| קולה ללא סוכר | 10 | 0 | 12 | ללא בוטנים | 3 | 3 | 0 |
| ללא לקטוז | 21 | 10 | 14 | חטיף גרנולה בלי בוטנים | 0 | 0 | 0 |
| חלב בלי לקטוז | 2 | 0 | 8 | שוקולד בלי חלב | 1 | 1 | 0 |
| ללא מלח | 29 | 3 | 26 | ללא חלב | 50 | 49 | 1 |
| קפה נטול קפאין | 10 | 1 | 9 | peanut free | 5 | 5 | 0 |
| gluten free | 50 | 0 | 50 | nut free | 2 | 2 | 0 |
| milk free chocolate | 10 | 10 | 0 | ללא גלוטן ובוטנים | 0 | 0 | 0 |
| ללא גלוטן וללא בוטנים | 0 | 0 | 0 | שוקולד ללא סוכר וללא חלב | 0 | 0 | 0 |

A product that goes is one that no label and no shown English name says is without the thing. Some of them do fit: "ניוקי תפוחי אדמה ללא" is likely a gluten-free gnocchi whose label is cut.

## Left as it is

- A food avoided by a name the list lacks ("אלמונד" for almond, butter, cheese) can still bring near matches, under their line.
- Two kilograms and two litres are one size in the index, so "2 קילו סוכר" shows a two-litre cola whose name says "ללא סוכר".
- An attached letter can be part of the word: "מסטיק עם שוקולד" finds a chocolate "סטיק".
- "שום" (garlic) is also the start of "שומן" (fat), so a label that says fat free in full would count as garlic free. No product in the registry is listed for it.
- The site reads names, not ingredients. A "without" search shows the products said to be without the thing, by a label or by an English name written by AI that passed its check; it is no statement about allergens. A product that has none of the thing but does not say so is not shown.
- A word file whose name is too long for the disk: it needs over 150,000 bytes of products sharing one word's first 51 letters.

## Tests

- Each rule tested on made-up names, in Python and in the script, by the shared cases that hold the two together; a planted bug for each rule and each bound.
- For every case where today's list is not empty and the search is not a "without" search: the same products in the same places.
- The table above, by hand; and one search for each kind of rule 8: no near match.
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
4. Near matches stop at ten, and those lacking only the size come first: otherwise "שישיית מים 1.5 ליטר" leads with beer.
5. Rule 8 by the thing named, not by the phrase. Of 723 phrasings of "without" tried on real names, half brought a near list holding the thing under the first list of words, a quarter under a longer one, and none under this rule; of 2,088 tried on the finished code, 24 foods by name in each language, none brought any near list. It costs three practice searches, whose words name milk, wheat and mustard, and "אבקת סוכר סוגת" its near list: a wrong near match there can harm someone, and "Nothing found" cannot.
6. The line above near matches, as worded.
7. Who may say "without". The labels alone would lose about a fifth of the products said to be without gluten, since chains cut names short. Every model name would let hidden guesses count: cookies whose label says only "no added sugar" as gluten free, plain breadcrumbs as gluten free.
