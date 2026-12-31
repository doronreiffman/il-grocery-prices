# A looser search when nothing matches (q88)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships.

**Status:** approved by the owner on 23 December 2026, with one change of that day: a "without" search drops the products that do not fit it, those shown today included. The plan's reviews the same day tightened rules 6 to 8 (who may say "without", two things ruled out, which searches get no near match); the owner approved that text, the line under "without" lists and the plan, [looser-search-plan.md](looser-search-plan.md), the same day. Built on 23 December, each task reviewed on its own; the plan's "Deviations" say what changed on the way. Live since the site run of 24 December 2026, 12:33 Israel time; that morning was read clean for the search. Changed on 29 December 2026 (q104), after two searches were found that showed the very food they ruled out: rule 6's "Two things" and "free" in a name, and fish in rule 8; "Changed on 29 December" below says what and why. That change is live since the site run of 30 December 2026, 12:33 Israel time, and that morning was read clean. Changed again the same day (q102): two more ways of saying "without", four dairy foods a list may rule out, foods as labels misspell them, and searches still being typed; live since the site run of 31 December 2026; "The second change of 29 December" says what and why. The calls of 23 December are listed in the last section, those of 29 December in the two sections named, and the owner can overturn any.

## Why

A search finds a product when every typed word starts a word of one of its names ([product-names.md](product-names.md), section 5). So one small word the label lacks empties the list: "מיונז של יוחננוף" finds nothing, though "מיונז יוחננוף" does. Of the 450 shopper-style searches in the practice half of the test, 71 show an empty list today.

## Goal, non-goals, anti-goal

- **Goal:** a search that would show nothing shows the product when a small word, an attached letter, a size word or one odd word is all that stands in the way.
- **Not in this change:** typing mistakes (a wrong, missing or swapped letter), and the order of long lists. Of the 82 everyday searches that miss, 49 are of that second kind: "סוכר" shows the product at 23.
- **Anti-goal:** a list that works today changing: outside "without" searches, no product shown today moves or goes. And no product with peanuts for a search that says "without peanuts". Today "ללא בוטנים" shows three products and "peanut free" five, every one of them with peanuts.

## The design

Today's search runs first, unchanged. What follows runs in the browser, on the files the site already publishes.

1. **When.** The rules (3 to 5) run when today's list is empty and the search is more than a size. A "without" search (rule 6) always runs them.
2. **Parts.** The search is cut into parts, each a word or a short phrase with the forms it may take. A product matches when it holds every part in one of its forms, by today's rule: each word of the form starts a word of one of its names, or, ending in "y", a word of one of them that ends in "ies" ([product-names.md](product-names.md), section 5: "candy" finds "candies").
3. **Small words.** "של" and "עם" are left out.
4. **Attached letters.** A word of four characters or more starting with ב, ו, ל or מ may also match without that letter: "בפחית", "פחית".
5. **Size words.** An amount and a unit may also match the size word the index files: "2 קילו" and "2 kilo" as "2kg", "חצי ליטר" as "500ml", "רבע קילו" as "250g", "קילו וחצי" as "1.5kg". A lone "קילו" or "ליטר" is one of them. The units: kilograms, litres, grams and millilitres, in Hebrew and English, in full and in short; the one-letter forms only beside a number.
6. **"Without".** A search is a "without" search when it names a thing after "בלי", "ללא", "בלא" or a form of "נטול" (with ו in front or not), "no" or "without", or before "free" (a word in Latin letters, joined by a hyphen or not; "free range" is not one, once "range" is whole). "תוספת" and "added" may stand between: "ללא תוספת סוכר" is about the sugar. Two more ways count in a search and never in a product's name:
   - "אין" ("there is no") as a whole word, with ו in front or not, and with "בו", "בה" or "בהם" after it or not: "אין בו בוטנים". But not where it is the "In" of a name: "אול אין" (All In), "קליק אין" (Klik In) and "בילד אין" (built in) find what they name.
   - "free" after a Hebrew word that names a food of rule 8 ("בוטנים free"), or butter, cheese, cream or yogurt ("חמאה free"). After any other Hebrew word it is a brand, as it always is in a name. "fre" at the search's end counts as "free" after any of these foods, in Hebrew or English ("peanut fre").

   Then:
   - **Who may say it.** A product must hold the thing as a word, as today, and be said to be without it, by one of:
     - a chain's own name: the phrase in one name ("ללת מלח" and "לת סוכר" count); the phrase cut off at the name's end with three letters or more left of one of the twelve things below; or a short form (לל"ג and ל"ג for gluten; לל"ס, ללת"ס, ל"ס and "zero" for sugar; ללת"מ for salt);
     - the English name the site shows, which the model wrote ("sugar free", "non-alcoholic", "decaf", "unsalted"), unless a chain's name calls the product low in the thing, or reduced;
     - the two together: a chain's name cut off with a letter or two of the thing left ("עוגיות מזרחיות ללא ג"), and any of the model's names saying the rest, for a product whose English name is shown. A name cut off at the "without" itself says nothing (the owner, 23 December): the model guessed both gluten and sugar for one "עוגיות שוקוציפס ללא".

     A name cut inside the thing's own word says nothing when it may be cut from another: "ללא חלבו" is not milk. Some words start with a thing's letters and are not it: "סוכרלוז" (sucralose) and "סוכריות" (sweets) are not sugar, "חלבון" (protein) and "חלבה" (halva) are not milk, "eggplant" is not egg, "nutmeg" is not a nut. "Free range", "free from" and "free of" say nothing about the word before them, and in a name "free" says something only of an English word: after a Hebrew one it is a brand ("4חט.בוטן+שקד+פיסטוק FREE" has pistachio). A ל after a number, "חצי", "רבע" or "וחצי" is a litre, and after "מ" a millilitre, not a short "ללא". A short form of two letters at a name's end may be another word cut short ("לג" of "לגבר") and says nothing. ו or "and" carries a "without" on to the next thing only for sugar and salt ("ללת"ס ומלח").

     A name held back from the pages finds a product and vouches for nothing, and nor does a hidden Hebrew name of the model's on its own.
   - **Twelve things are known in both languages** (gluten, sugar, salt, lactose, milk, peanut, nut, egg, soy, fat, caffeine, alcohol), so a Hebrew name answers an English search and the other way round.
   - **The list** is today's products that fit, in today's order, then the others that match, up to 50. Every other product goes, and when none is left the page says "Nothing found".
   - **Two things or more.** Each with its own "without" word, a product must be without both. When another thing follows ו, "או", "and", "or" or "nor" with none of its own ("ללא גלוטן ובוטנים"), or stands behind a comma, a slash or a plus, nothing is added to today's list, and since 29 December what the list shows must be without the other thing too:
     - after "או", "or" or "nor", whatever it is, judged as the first is ("ללא סוכר או סויה"), and so must it be without the word before, for "soy or gluten free";
     - after ו, "and", a comma or another mark, when it is a food rule 8 names ("ללא סוכר ושקדים"), or butter, cheese, cream or yogurt ("ללא סוכר ו חמאה"). Any other word may be a flavour, and the list stands: "נטול לקטוז וניל" keeps its milk;
     - in such a search every one of these foods counts, joined or not, after the first thing or, beside "free", anywhere: "ללא סוכר, חלב או סויה", "without sugar milk or soy". What stands before "without" is what the shopper wants: "שקדים ואגוזים ללא סוכר". So is butter, cheese, cream or yogurt before the first "free" with no more than a comma or a semicolon between them: "butter cookies, gluten free" shows gluten-free butter cookies. "Butter and gluten free", "butter & gluten free" and "butter free, gluten free" rule out both;
     - the last word may be half typed. One that is joined, or is a second thing, counts as every food it may become ("ללא סוכר או ס"), and a joining word or a second "without" with nothing after it as any food at all ("ללא סוכר או", "ללא סוכר ואין בו"). So does the start of a joining word right after the first thing ("ללא סוכר א", "sugar free o"), and the start of a second "without" anywhere after it ("sugar free chocolate witho", "ללא סוכר בל"). So from the first letter of either on, no list shows the food on the way; the list comes back when the word turns out to be another ("ללא סוכר אור", "ללא סוכר בלו"), and after "with" at the first letter of the next word ("gluten free doughnuts with j").
7. **Near matches.** When the rules find nothing either, nor does the search with one misspelt word put right ([search-order-and-typos.md](search-order-and-typos.md), change 2), and the search has three parts or more, the products holding all the parts but one are shown, ten at most. Here a word must match a whole word, not only its start: otherwise "tub" finds Tuborg. The products that lack the same part stand together: those lacking the size first, then the smallest group, and inside a group in the order of the word index's list ([product-names.md](product-names.md), section 5). That order's step for English searches is taken, in every list of these rules, when the search as typed is an English one: "snack של" is not, whatever words it is matched by.
8. **No near matches for a thing to avoid, or a diet.** A search gets none when it names one of the twelve things, or another common food allergen by name (each tree nut, sesame, wheat and the other gluten grains, fish, shellfish, mustard, celery, lupin, sulphites, coconut), with up to two attached letters taken off, or half typed from its fourth letter. "דג", a fish, counts only as a whole word, since "דגנים", cereals, starts with it. The list also knows these foods as some labels misspell them ("שמשום", "שבולת", "לקטז"), the ones that are part of another word only whole: "פסטוק" is pistachio and "פסטו" pesto. Butter, cheese, cream and yogurt are not on it, so an ordinary search for them keeps its near matches. So it does not matter how the shopper says "without": "חטיף נקי מבוטנים" and "peanut safe chocolate bar" say it in words no list would hold, and the product with the peanuts is the one that lacks only that word. It also gets none when a word in it is about a diet: any of rule 6's words and short forms, "not", "לא", "אין", "אינו", "נקי", "safe", "w/o", a zero amount, low, less or reduced, anything holding "free" or "allerg", ending in "less" or starting with "non" or "low", a word starting with "לל", and the starts of the words for vegan, vegetarian, plant, kosher, passover, halal, parve, coeliac, sensitive, intolerant, diabetic, keto and diet, in both languages where both have one. So does the beginning of one of those last starts from its fourth letter ("vega"), so no near list shows while it is typed. The search then says "Nothing found", as today.

**What the page says.** Above near matches: "Nothing has all of those words. These have all but one." Under every "without" list with a product in it: "Going by product names, some written by AI. Check the label." The other rules say nothing. A product's English name shows under the chain's when it holds the words the product matched on, not every word typed: otherwise a near match for an English search would lose it.

**What it reads.** The manifest, already read, tells most of the words no product has. For the rules, the script reads the files of the one part that is cheapest by today's own order: one whole file first, then a whole word's, then the fewest products. For near matches it reads those of the two cheapest, since a product that lacks one part holds at least one of any two; when one part is known to be nowhere, one is enough. A "without" search judges today's products by the entries those files hold, and one they do not hold by the names today's search has for it; so it does for all of them when no word of the search has the two letters the index files ("ללא ג"). The index stores only the first 50 products for the start of a common word; while such a word is half typed, a "without" search judges today's products by the names today's search has for them, and adds nothing. A file that cannot be read ends the step, and the page shows what it shows today; it never says "these have all but one" about a list it could not read. A "without" search is stricter (the owner, 23 December): when a file fails, today's products are still judged, by the names today's search has for them, and those that do not fit go.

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

## Changed on 29 December 2026

Two kinds of whole, ordinary "without" search showed the food they ruled out. The owner agreed four changes the same day.

1. **"Free" after a Hebrew word.** "ללא פיסטוק" showed one product, a snack with pistachio, whose label ends in the brand's name: "4חט.בוטן+שקד+פיסטוק FREE". It now says "Nothing found". Eight products have "free" after a Hebrew word in a label, and in none does it say that the product is without that word.
2. **After "or".** "ללא סוכר או סויה" was judged on the sugar alone. "או" starts "אורגני" as "or" starts "organic", so the list was not empty: it showed a soy drink, "ללא גלוטן או סויה" a soy sauce, and "ללא סוכר או שקדים" an almond drink. All three now say "Nothing found". The cost: "ללא סוכר או חלב" loses its three plant drinks, since none says it is without milk.
3. **After "and".** "ללא סוכר ושקדים" showed a chocolate with almonds. This replaces the call of 23 December that a second thing never judges the list because it cannot be told from a flavour: a food on the list of rule 8 now does, since a wrong product can harm someone and "Nothing found" cannot. Someone who wanted the almonds finds nothing with that search; "שקדים ללא סוכר" finds them.
4. **"דג"** joins rule 8. The list knew only the plural.

**Checked** on the names of 27 December (26,204 products), against what each product's own visible names say, by a judge written apart from the search's code: 14,380 searches that rule out one food, 54,964 two, 19,680 three, and 12,609 with the second food half typed. One list shows a product that carries a food named: "eggs, free" shows free range eggs. Before the change 179 did. Of 1,464 searches that end in the joining word, whole or half typed, 72 showed another food before and none does now. Of 991 ordinary searches none changed. A search of three words or more with "דג" in it no longer gets near matches, as rule 8 now says: "קציצות דג טרי" showed ten and says "Nothing found". Of 2,024 searches for a product by a name of its own that says "without" or the like, five no longer find it: "almond labneh, dairy-free", "sugar-free granola with raisins and almonds", and three labels cut after a lone ו or א ("פילה סלמון ללא עור ו"). Typed letter by letter, 299 true "without" searches show nothing at 350 of 4,450 letters, where they did at 322: "gluten free o" and "or", on the way to "oranges".

## The second change of 29 December 2026

Some wordings were not understood as "without", and listed the very food the shopper avoids. The owner agreed the first three and the spellings that day, then the others once the first four were built.

1. **"Free" after a Hebrew food.** "בוטנים free" showed five bars with peanuts, four of them of the FREE brand. It now shows only products said to be without peanuts, and today there are none: "Nothing found". So for any food of rule 8, and for butter, cheese, cream and yogurt: "חלב free" had 28 products, 18 with milk, and keeps the one said to be dairy free; "חמאה free" had six butter biscuits and candies. The cost: someone after the FREE brand's peanut bars finds nothing with that search; "FREE תמר" still finds the brand. A mark between the two counts as well, so "eggs, free", the one search the first change left, no longer shows free range eggs.
2. **"אין".** "אין בוטנים" showed peanut bars of the brand "אול אין". It is now read as "ללא בוטנים" is. A search that names the brand finds its bars as before, "אול אין בוטנים" among them.
3. **Butter, cheese, cream and yogurt after "and".** "ללא סוכר ו חמאה" showed sugar-free butter candies, and now says "Nothing found". A word that starts as one of the four counts as it ("creamy", "buttermilk", "ice cream", "גבינתי"), and so does "שמנית", sour cream. "שמן", oil, does not when a word follows it; at the search's end it may still become "שמנת". Without the "and", "ללא סוכר חמאה" still shows them.
4. **Foods as labels spell them.** Eighteen more spellings, from "שבולת" for oats on 13 products to "גולטן" for gluten on one, get no near match, and a list rules them out. Six count only as whole words, since otherwise they would take pesto ("פסטו"), eczema ("אגזמה"), "with raisins" ("בצימוקים") and the like. Five spellings of vegetarian, diet and keto stop near matches too. Only "לקטז" also vouches for a product as its right spelling does: a label cut in another ("ללא קופ") may be about something else, a box.
5. **Butter before a comma.** "Butter cookies, gluten free" is a gluten-free butter cookie, and is found. With "and", "or", "&", "+" or a slash between them it is a list, and butter is ruled out as well; so it is in "butter free, gluten free". The foods of rule 8 count either way: "almond cookies, gluten free" says "Nothing found", as since the first change.
6. **"Range" half typed.** "Egg free r", on the way to "egg free range" or to "egg free rice", showed seven free range eggs. The eggs now show only once "range" is whole. "Gluten free ra" goes on listing gluten-free products.
7. **A second "without" half typed.** "Sugar free with", on the way to "sugar free without dairy", showed three products with milk among its seven. It now shows none until the next word begins. The price is a letter here and there: "gluten free w" shows nothing, and "gluten free wa" the wafers.
8. **"Free" half typed, and one letter.** "בוטנים fre" and "peanut fre" still showed the five peanut bars, and "אין ב" two of the brand's. None of them shows one now, and "ללא ג" has 44 products where it had 50. "G free" is a brand, and keeps its list. The price: "milk fre" shows nothing on the way to fresh milk, and "milk fres" shows it. "f" and "fr" are left alone, since they start much else: after 96 foods in five wordings, reading "f" so would take 2,211 products off the lists, 1,934 of them there for flour, fish or fruit, and "fr" 977, 669 of them for fruit, fresh or frozen.

**Checked** on the same names (27 December, 26,204 products), again by a judge written apart from the search's code. How many searches list a product whose visible names carry a food they rule out:

| Searches | Number | Before | Now |
|---|---|---|---|
| A Hebrew food, then "free" | 4,884 | 295 | 0 |
| "אין" and a food | 8,484 | 110 | 0 |
| Two foods, said in these ways | 59,517 | 294 | 0 |
| Butter, cheese, cream or yogurt second | 12,891 | 5 | 0 |
| The same four before or after a comma or a joining word, beside "free" | 95,990 | 8 | 0 |
| The second food half typed | 44,800 | 483 | 0 |
| A second "without" and its food, letter by letter | 18,972 | 193 | 0 |
| A food, "free", and a start of "range" or another word | 6,840 | 36 | 0 |
| A food and "fre" | 855 | 236 | 0 |
| A food said so, then another word begun | 1,425 | 108 | 0 |

The 736 searches of a "without" word and one letter listed 7,211 products and list 504. "אין גלוטן" had one product and has fifty. None of the 991 ordinary searches, of the 942 practice searches or of 3,901 "without" searches in the older wordings changed; typed letter by letter, the first two kinds changed at two of 16,089 beginnings, "lactose fre" and "sugar fre", both for the better. With every name of every product typed whole (125,097), nine products are no longer found by one of their own: two bars of the FREE brand, and seven labels cut after a lone ב or ל ("וופל בלגי ללא סוכר ב"), the first letter of "בלי" and "ללא". Two lactose-free milks with "לקטז" on the label are found where they were not. Typed letter by letter, the 299 true "without" searches show nothing at 372 of 4,450 letters, where they did at 350: mostly at the first letter after the first "without" ("without l", "ללא ל"), and the next letter brings the list back.

## Left as it is

- "Corn free" shows "Corny Free" cereal bars: "free" follows an English word that starts as "corn" does. Corn is not a food rule 8 names, and the bars' names do not say whether they hold any.
- Other ways of saying "without" are read as ordinary words, and today's list for them may show the food: "0% חלב" shows low-fat yogurts, and the words the other way round, "free בוטנים" and "בוטנים אין", the two brands' peanut bars. Rule 8 only keeps near matches from them.
- "Free" is read with the one word before it, so a Hebrew food of two words, the second no food by itself, is not ruled out by it: "שיבולת שועל free" shows nine products, most with oats. "ללא שיבולת שועל" and "שיבולת free" are read, and show none of them.
- "Free" typed only as far as "f" or "fr" is not read yet: "peanut f" lists 23 products and "peanut fr" seven, most with peanuts.
- After ו, "and", a comma or another mark, a food neither list knows is still a flavour: "ללא גלוטן ותירס" shows a gluten-free pasta of rice and corn.
- A word that only starts with ו counts as "and": "נטול לקטוז חלב וניל" says "Nothing found", where "חלב נטול לקטוז וניל" finds the lactose-free vanilla milk.
- A dash, "but", or nothing between the two leaves the second food a flavour: "ללא גלוטן - קוקוס" shows a gluten-free coconut cream, and "ללא סוכר שקדים" what has almonds and no sugar.
- The first thing half typed counts as itself alone, as before: "ללא סו", on the way to "ללא סויה", shows what is without sugar.
- A food's word as a label cuts it ("אגו" for nuts, "חיט" for wheat) is not known to the list. A misspelling a new label brings is not either, until it is added.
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
