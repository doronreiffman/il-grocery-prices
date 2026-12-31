# Search: in English the thing itself first, and one letter off still finds it (q100, q69)

**Grade:** production, a live public portfolio site: test-first, a planted bug for every rule, a fresh review before anything ships.

**Status:** approved by the owner on 28 December 2026, the three questions answered as recommended (the end of this document); measured the same day. The order is live since the site run of 31 December 2026, read clean. The typos were built that day ([typo-search-plan.md](typo-search-plan.md), whose "Deviations" say what the build changed) and are not live yet.

## The problem, as a shopper meets it

1. **English order.** "ice cream" opens with an ice cream scoop and truck erasers, "milk" with chocolate-coated hazelnuts, "butter" with butternut squash. A name that starts with the words typed ranks first, and in English the thing itself usually ends the name: "vanilla ice cream".
2. **Typos.** "קטשופ הייץ" (a letter missing) and "קשטופ היינץ" (two swapped) show "Nothing found": every typed word must start a word of a name, so one letter off finds nothing.

## Change 1: in English, the thing itself first

For a search in Latin letters with no Hebrew letter. A name's **main phrase** is its words up to the first "in", "with", "for", "of", "from", "on", "by", "without" or "no", a comma or a bracket, less the amounts and pack words at its end ("5%", "500g", "6 pack"). "No." is set aside as a pack word is ("spaghetti no. 8"). One of those joining words that opens a name is a word like any other: Of Tov is a brand. A name whose main phrase ends with the words typed, each whole, the last of them perhaps in the plural (an "s" after it, or an "es" where English puts one: "dishes", "boxes", "tomatoes"), ranks right after a name equal to the search and ahead of every name that only starts with the words. Amounts and pack words at the end of the search are set aside first, and must each stand in the same name: "milk 3%" opens with fresh milk 3%, and "gloves m" with gloves whose name says M. Among those, the fewer words stand before the typed ones the earlier: "Peanut butter", then "Crunchy peanut butter". The rest is today's: a chain's name before the model's, then the title, then the barcode. Near matches and the looser rules' lists take the same order. The order of a Hebrew search, or of one mixing the two, is untouched: in Hebrew the thing comes first, which today's order already rewards.

## Change 2: one letter off

It runs only when today's search and the looser rules show nothing, and before near matches.

1. **The word.** A typed word of four letters or more, letters only, that starts no word of any name and is no unit of a size ("10 liters" is not read as livers). The search must hold exactly one.
2. **Close spellings.** The words of four letters or more that some name holds, with the same first letter, one letter away: a letter missing, a letter extra, two neighbours swapped, or, when the typed word has five letters or more, one wrong letter.
3. **The list.** The search runs again with a close spelling in the word's place, the spelling most products have first, three at most. The first that finds products is shown as that search shows it, under the line "Nothing found. Closest matches:"
4. **Never toward a thing to avoid.** No step for a "without" search, or for a search that gets no near matches (looser-search.md, rules 6 and 8: a food people avoid, named; a diet word). And no word is read as such a word: when any close spelling is one, or the word is one letter off a word of the list itself, the step ends, and no other spelling is tried either ("טבעני", vegan with a letter missing, is not read as "טבעי", natural). So a misspelt allergen gets no typo help, as today, with a "without" beside it or alone (a search of three words or more may still bring near matches that lack it, under their own line): "שוקולד בוטינם" is not read as peanuts, "לחם ללה גלוטן" not as "ללא". Since 29 December 2026 the avoid list also holds foods as some labels misspell them, "בטנים" for peanuts among them (looser-search.md, rule 8): such a word names the food, and gets no typo help either. Nor does a "without" that is itself half typed, misspelt or run on to the next word: "נטולל יוגורט" is not read as "נטורל יוגורט", natural yogurt. Eight more words say it for this step alone, "minus", "מינוס", "היעדר" and "משולל" among them.
5. **Left as typed.** A word under four letters; a word with a digit or a mark (sizes, percentages, numbers); a barcode (its own path); the first letter; and any word that is right: one that starts a word of any name, however rare, is never replaced. A word no name has ("lego") is treated as a typo, and shows nothing unless a close spelling fits the rest of the search.

It reads new small files, one for each first letter, listing the words of four letters or more with the count of products that have each, then whatever the right spelling's search reads.

## Measured

On the practice half only (945 searches; the held-out half is spent and was not opened), over the registry of 23 November 2026 with the names of release 2026-12-24.1. Today's search there gives the 24 December scoring's places exactly. Counts of searches whose product is among the first shown.

| The order | Today | Proposed |
|---|---|---|
| English (150): first, first 3, first 10, in the 50 | 35, 63, 91, 110 | 35, 67, 96, 112 |
| Everyday Hebrew (150): first 10, in the 50 | 69, 119 | 69, 119 |
| Brand or variant, Hebrew (150) | 113, 117 | 113, 117 |
| Another chain's name (495) | 491, 494 | 491, 494 |

The proposed column is the order as built, with the owner's four answers. Of the English searches 30 moved up and 15 down, 7 into the first ten and 2 out; no other search moved. That is inside the test's noise (a share of 150 is good to about 8 points, product-names.md section 8), and the test asks for one product where "hummus" has dozens. The eye is the better judge here.

For typos, every practice search was misspelt by rule, never by hand: one word drawn evenly from its words of three letters or more, one place in it drawn evenly, by a seed of the search's id; a letter dropped, a letter of the same alphabet put in, two neighbours swapped (2,830 searches), and a letter replaced (944). Below, the three kinds the owner named, for searches whose product is in the first 10 when spelt right:

| Product in the first 10 | Spelt right | Misspelt, today | Misspelt, proposed |
|---|---|---|---|
| English | 273 | 68 | 180 |
| Everyday Hebrew | 207 | 23 | 121 |
| Brand or variant | 339 | 159 | 219 |
| Another chain's name | 1,468 | 1,233 | 1,305 |
| All | 2,287 | 1,483 | 1,825 |

- **Today is not zero** because near matches already show a long name that lacks one word.
- **The 462 still missed:** 186 the first letter, 96 a three-letter word, 118 a thing to avoid, 28 another list shown (today's, or a near one), 18 a misspelling that starts a real word, 10 no close spelling that fits, 4 a wrong spelling picked, 2 two unknown words.
- **No search without a typo changed:** none of the 945 as typed got a close-spelling list, on either index.
- **A wrong letter** (763 found when right): today 483; the three kinds 491; a wrong letter too, from five letters, 597; from four, 622.
- **Things to avoid:** 24 foods in each language under 12 ways of saying "without": 576 searches spelt right, 8,532 with the food misspelt every way (a letter dropped, doubled, two swapped), 1,248 with the "without" word misspelt. None got a close-spelling list. (True of these foods; a misspelt "without" beside a food the avoid list lacks did get one in the build's first form: rule 4's last sentences.)
- **While typing:** 80 practice searches drawn by seed and typed letter by letter on the published index. The 76 that end in a list never showed a close-spelling list on the way.
- **On the index as published** (27 December, 26,204 products): 2,269 found spelt right, 1,457 misspelt today, 1,796 proposed.
- **Run again on 29 December 2026.** The typo figures here are the trial's, on the code of 28 December: before the English order was built, and before the avoid list grew in the two changes of 29 December (looser-search.md). The same searches, misspelt the same way, on the code with all of these:

  | Product in the first 10 | Spelt right | Misspelt, today | Misspelt, proposed |
  |---|---|---|---|
  | English | 288 | 72 | 193 |
  | Everyday Hebrew | 207 | 23 | 121 |
  | Brand or variant | 339 | 158 | 217 |
  | Another chain's name | 1,468 | 1,225 | 1,297 |
  | All | 2,302 | 1,478 | 1,828 |

  Without the second change, the one that brought the labels' misspellings, the last figure is 1,833. Of the 474 still missed, 127 are a thing to avoid. A wrong letter (768 found when right): today 481, the three kinds 489, from five letters 599, from four 623. On the index as published: 2,284, 1,449 and 1,798. Still no close-spelling list for a search as typed, nor for one that avoids a food, and the misspellings under "By eye" answer as they did. The letter-by-letter typing, question 1's other rule and the downloads were not run again.
- **As built, 31 December 2026.** The same practice searches, on the code with today's "without" rules and rule 4 as it stands above: 1,811 of the 2,287 in the first 10, against 1,479 without the step; a wrong letter, 593 of 763 against 481. None of the 945 as typed is read as another, and every place is the English order's. On the names of 30 December 2026 (17,201 words in 48 lists):
  - **Searches nobody had listed.** 2,917: 400 English words no name has, 2,000 of the names' own words misspelt by rule, 300 written by an agent that had not seen the rules, that agent's right spellings of 200 of them, and the twenty under "By eye", less three that were there twice. All 559 that show products without the step show the same ones with it. Of the names' own words 1,393 are read as themselves, 77 as another word, 225 find nothing and 305 show the list they show without it.
  - **Everyday slips.** Of 100 English and 100 Hebrew searches with one word misspelt as people do, 55 and 29 are read as meant, and 9 as something else. Of the Hebrew slips missed, 35 are one letter that sounds the same as the right one, 18 of them the first letter.
  - **Things to avoid.** Some 160,000 searches that avoid a food, the "without" right or half typed: none shows it. Some 637,000 with the "without" misspelt too, for the foods of the avoid list: none. For butter, cheese, cream and yogurt, which that list does not hold: 1,142 of 54,969, each with the food misspelt and the "without" down to a few letters ("חממאה fren", butter).
- **Tried:** six orders (the first trial's three; one that let the last word be half typed, dropped because "milk" then opens with Milka; the proposed one; one with a store count, below) and six settings of the typo step (the three kinds; a wrong letter from four letters and from five; question 1's looser rule; near matches first; any first letter). Four letters, three tries and one word were set before the first run and not changed.

## By eye

**Order:** the 20 everyday English searches fixed before the first trial. The first ten change for 19.

| Search | Today opens with | Proposed opens with |
|---|---|---|
| ice cream | Ice cream scoop with black handle; Ice cream truck erasers | Mascarpone ice cream with cookies and milk chocolate; Tamara ricotta ice cream with apple crumble |
| milk | Milk chocolate coated hazelnuts; Milkinis milk chocolate fingers | Fresh milk 3%; Enriched milk 3% with vitamin D and calcium |
| butter | Butternut squash; a butterfly sink strainer | Roshen butter 82.5%; Ferma butter 82.5% |
| bread | Breaded mozzarella sticks; Breaded onion rings | Bread with chia and flax seeds; Ciabatta bread |
| cheese | Cheese phyllo bourekas fingers; Cheese and spinach bourekas | Gouda cheese 30%; Labneh cheese 5% |
| coffee | Coffee capsules intensity 10; Coffee teaspoons 100 pack (fourth) | Turkish coffee with cocoa and cinnamon flavor; Turkish coffee, pack of 3 |
| chocolate milk | Chocolate milk powder | Tnuva chocolate milk 2.7%; Yotvata chocolate milk |
| rice | Rice udon noodles | Persian rice in zip bag; Persian rice |
| pasta | Pasta Reggia thin soup noodles | Pasta with cheese sauce meal; Tagliatelle pasta |
| dish soap | Dish soap dispenser | Yochananof dish soap |
| peanut butter | Peanut butter; three protein bars | Peanut butter; Crunchy peanut butter |
| ice cream tub (near matches) | the scoop and the erasers | the ice creams |

The other eight (olive oil, orange juice, tomato sauce, tuna, shampoo, toilet paper, cream cheese, green tea) open the same or nearly.

**Typos:** 20 everyday misspellings written before they were run (five had been tried while the trial code was written). Fifteen now show the product, 14 of them from "Nothing found": "קטשופ הייץ" and "קשטופ היינץ" (the seven Heinz ketchups), "גבינה צהובבה", "אבקת כבסיה", "נייר טאולט", "קורנפלקסס תלמה", "שמפו הד אנד שולדס" (a near list today), "choclate", "tomatto sauce", "ornage juice", "toilet papper", "cofee", "yougurt", and with question 2's wrong letter "ketchop heinz" and "shampoo pantine". Two stay "Nothing found" by rule 4: "טחינה גולמת", "peanut buter". Three keep today's list: "שוקלד מריר" (a chain misspells it the same way: four products), "olive oli" ("oli" starts "olive": 50), "טונה סטארקיסט" (that is how the names spell it).

## Downloads and cost

- **Order:** no new file and no more reading. The index is the same 4,813 files and 147,799,846 bytes on the practice registry, with the common English words' files in another order; with the words in "ies" filed twice, 0.16 MB more. Building it took 4.2 to 4.7 CPU s on the Mac against 3.0 to 3.4, in the trial's plain Python; as built, 3.0 against 2.9 (the lowest of three runs each).
- **Typos, the lists:** 48 files, 253 KB in all on the published index (4,929 files, 153 MB); the largest 25 KB, 6.1 KB compressed (gzip, standing in for the site's compression). About 1.2 CPU s to make in the trial's plain Python; as built, 0.26 more for the whole index.
- **Typos, a search:** one that shows a list today reads nothing more. On the published index, of 2,830 misspelt searches: when a close-spelling list showed (1,274), 2 more files at the median, 4 at the 95th in 100, 6 at most; 7.0 KB compressed, 19.7 and 58.4. When the step found nothing (1,009): 2 files and 5.2 KB at the median, 6 files and 30.4 KB at most. "קטשופ הייץ": 2 files, 4.9 KB.
- **The site run:** 334 to 421 s against its 750 and 2,382 to 2,486 MB against its 3,500 on 25 to 28 December. The two changes add about 2.5 CPU s on the Mac and no memory that shows (17,000 words). Lambda's own time is UNVERIFIED: its word step took 6.2 to 6.4 s on 23 and 24 December, about twice the Mac's, so about 5 s.
- **A month:** under a cent, for the 48 more files written each morning. No new service, no model call.

## What changes where

- **Order:** `_step` and `_order_key` in `src/shopper/wordindex.py`, `stepIn` and `inOrder` in `src/shopper/static/search.js`, the joining and pack words one table a test reads back from the script, as the looser table is. No key, layout or manifest changes: the build ranks the big words' files with the same function, so they come out in the new order. Whether a search is English is asked of it as typed, never of the words a looser or near match goes by. A big word's count of files may change by one, which the script takes. An old script beside new files, or the reverse, shows the same products in the other order on 170 of 171 searches tried before plurals counted; for the minutes of the first morning's upload and five more of a browser's cache, a big word's files from two mornings can leave products out of a list, as on any morning ("cream cheese" lacked 12 of its 50 in one such mix). The order alone changes the products shown only where more fit than the list holds: 50, or ten near matches. The words in "ies" change more: a search word in "y", in any search, now finds products it did not (the owner's answers, below).
- **Typos:** the lists made with the word index and uploaded with it, under names no word file has, known to `shopper.check`; the step in `search` (`src/shopper/looser.py`) and `looserFor` (the script), between the rules and near matches; the scorer's cause of a miss. An old script never asks for a list; a new one that finds none ends the step quietly (the plan's "While old and new files mix").
- **Tests:** each rule on made-up names in Python and in the script, by shared cases; a planted bug for every rule and bound; every search that shows a list today keeps it; the sweep above as a test; the practice half rescored. Then the owner's look on the phone.
- **Docs:** product-names.md section 5, looser-search.md, operations.md "Sizing".

## Rejected

- **Order.** The whole name ending with the words: 36, 64, 90, 113, since amounts and "with ..." hide the thing. "and" as a joining word: "Cheese and spinach bourekas" becomes plain cheese. The last word half typed: Milka for "milk". More store types first inside a step: a new field in every entry, so new keys; run once, "butter" opens with Tnuva butter, the English test reads 34, 67, 93, 113 and everyday Hebrew's first ten fall from 69 to 66. Dropping a package word at a name's end ("milk 1% carton"): a bottle can be the product.
- **Typos.** Letter pieces (q67): a swap near a word's start shares no piece ("קשטופ", "קטשופ"), and every search would read more. Matching inside the files of the search's other words: no new file, and nothing for a one-word search. Close spellings from the manifest: it stops at each leaf, so each candidate costs a file. Any first letter: every list at once, 73 KB compressed, for 75 more of the 2,287. Near matches first: 42 fewer found (published index, 1,749 against 1,791 of 2,269).

## Together or apart

Apart, the order first. Neither needs the other; both change the script and its twin, so they are built one after the other, not side by side; and each then reaches the site on a morning of its own, where a fault has one cause. The order is the smaller (no new file), and the typo list is then ranked by it.

## Left as it is

- **"Chocolate without sugar" keeps today's order,** as does every search for a thing without another: such a list is ranked by all the words it matched, the unwanted one too, and no name's main phrase ends with both. Which products are listed is not touched.
- **The plural goes one way.** "Lemon" finds "Lemons"; "lemons" does not find a product named only "Lemon", as before.
- One-word English searches are better, not right: inside a kind the order is still the Hebrew titles'. "water" opens with rose water and coconut water, "sugar" with powdered sugar.
- A name that ends in its package ("Tnuva milk 1% carton", "beer can") is not read as the thing. A half-typed last word ("ice crea") keeps today's order until it is whole.
- **A flavour, a scent or a brand that ends a name is read as the thing.** Of some 1,330 searches a reviewer ran on the names of 27 December, eleven everyday ones opened worse than before: "cocoa" with dark chocolates ("dark chocolate 60% cocoa") ahead of cocoa powder, "curry" with ready meals, "parmesan" with garlic parmesan chips, "cotton" with kitchen towels, "lotus" with a laundry gel, and "spring", "salsa", "aloe vera", "nougat", "crispy" and "crunchy" by a place or two. Bare describing words ("brown", "silver", "large") drift too, to hair dyes and phones. No rule about where words stand tells "60% cocoa" from "fresh milk".
- The "in" of "3 in 1" ends a phrase (64 names).
- A word of digits and letters, or one that starts with an x, is read as an amount: "7up" and "xylitol" keep today's order when typed alone.
- A typo in the first letter or in a three-letter word, two typos, and a misspelling that is a real word's start. "nutela": rule 8 reads any word starting "nut" as a nut.
- **A guess can be another thing altogether.** Of the 200 everyday slips above, five were, these three among them: "ביקה" (beer) shows ovulation tests, since "בירה" is a wrong letter in a word of four; "אנבים" (grapes) clothespins, since the first letter is never guessed at; "פיטות" (pitas) fruit, on more products. The owner read twelve such rows beside what they show without the step: "no, they're all fine".
- **A word spelt right that no shop sells is taken for a typo:** 27 of the 400 English words and 17 of 100 Hebrew words and brands got a guess ("איקאה", caviar).
- **While a misspelt word is typed,** a list for a shorter or neighbouring word can show for a letter or two (159 of 494 words tried).
- **A "without" the step does not know can bring the food it is said of.** These show it, where the search before found nothing: "בלי" run on to the food with one of its own letters missing ("בלשוקולד" is read as "בשוקולד" and shows chocolate biscuits; of 852 such spellings, 681 get a list); "witht strawberry", read as "with"; and a word of rule 4's own row misspelt ("mins chocolate" shows M&M's Minis). The foods of the avoid list are refused here as everywhere.
- **A diet's word two slips away.** "המבורגר טיבוני" ("טבעוני", vegan, typed with a yod and without its ayin) is read as the brand Tivon and shows its beef hamburgers. Closing it would take the help from 18 of the 1,643 practice searches the step answers.
- **What the safety rules cost:** "ביירה" is still read as beer, but "קותקוס" (couscous) is one letter off "קוקוס", coconut, and says "Nothing found". 13 of the 1,657 practice searches the step answered went so.

## The draft's calls

1. Four letters, for the typed word and the one it is read as: the owner's own "הייץ" has four.
2. The first letter is right: one small list instead of all, and fewer wrong guesses. How often shoppers miss the first letter is UNVERIFIED.
3. Three tries, the commonest spelling first: on the published index the right word was the commonest close spelling for 1,459 of 1,504 misspelt words, and the second for 40.
4. One misspelt word a search.
5. Close spellings before near matches.
6. For the order, typed words whole.

## The owner's answers

Two more on the order, the same evening: a joining word that opens a name counts as an ordinary word ("Yes, ordinary word"), and a search that ends in a number takes the new order when the product's own name holds the number ("Yes, if the name has it"); a size letter is held to the same (the plan's review).

And two after the final review, which found "onion", "peach", "banana" and "lemon" opening with flavoured products and cleaners, since the produce itself is named in the plural: a plural counts as the word ("Yes, count plurals"), and "no." is set aside at a name's end ("Yes, ignore it"). "Lemon" then opens with lemons, "orange" with oranges, "potato" with potatoes, "egg" with eggs; the practice half reads as in the table above.

And one the same evening ("do the strawberry fix now"): **a word in "y" finds its plural in "ies".** A search word must start a word of a name, and "strawberry" does not start "strawberries", so it found none, before this change or with it. A word of a name with two letters or more before its "ies" is now filed and matched under its "y" form too, and counts as the plural in the order above. On the registry of 27 December "strawberry" opens with strawberries, "battery" finds 39 products where it found 3, "patty" 20 where it found 1, "frozen cherry" opens with frozen cherries where it found nothing. 35 such words stand in the names; a few give a form nobody types ("cookies", "cooky"), and "crispies" gives "crispy", so that search opens with rice crispies. No practice search's product moves; the index keeps its count of files and grows by 0.16 MB of 156.

Asked and answered on 28 December 2026 ("approved, go with your three picks"): no typo help for a search that names a food on the avoid list; a wrong letter is forgiven too, in words of five letters or more; the line is "Nothing is spelled like that. These are one letter off." On 31 December 2026, at his read of the table, the owner changed the line ("something like, 'nothing found, closest matches'"): it is "Nothing found. Closest matches:". The questions as put:

1. **A search that names a food on the avoid list** (milk, sugar, salt, eggs, nuts, tahini, wheat and the rest of rule 8). *As drafted, recommended:* no typo help: "חלב תנובבה", "peanut buter" and "טחינה גולמת" stay "Nothing found". *Or* help unless the search says "without" or a diet word: those show Tnuva milk, peanut butter and raw tahini, and 67 more of the 2,287 are found (1,887 against 1,820, both run with a wrong letter forgiven from four letters). The sweep found no wrong list either way; the drafted rule guards the phrasing nobody tried.
2. **A wrong letter too?** *The three kinds named, only:* "ketchop heinz", "קטשופ היינז" and "shampoo pantine" find nothing. *Recommended, also a wrong letter in words of five letters or more:* those three show; 597 of 763 against 491; 10 lists without the product against 8, of about 1,030. *From four letters:* 622, 21 such lists, and "lego" shows a charcoal grill with legs.
3. **The line above the list.** *Recommended:* "Nothing is spelled like that. These are one letter off." *Or naming the word,* 'Showing "היינץ"': the index keeps final letters plain, so the word needs its final form put back by rule, and that rule turns "קטשופ" into "קטשוף".
