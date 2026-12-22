# The product names, a second try

21 December 2026. The owner's go the same day: the trial, at a limit of $8, and the held products left held. The full check is his to decide after the trial. Corrected after a fresh review, the same day. Grade: production, as the design's ([product-names.md](product-names.md)); the trial below is a throwaway. It ran the same evening: [what it found](#what-the-trial-found); then the full check and a fresh 200, which passed: [the full check](#the-full-check-and-a-fresh-200).

**In short:** the first full set of AI-written English names failed its check, so none is shown. The cheapest likely fix is to keep the names and have a second AI check hold back the doubtful ones. A trial for $1.86 says it works: the check held back all 6 of the known wrong names. Running it on every name in doubt cost $25.28 with Opus on 21 December 2026, more than the $10 to $24 first estimated, and a fresh 200 then passed.

## What the check found

Two AI readers (Fable and Sonnet; Opus had written the names) each marked the same 200 names. The owner judged the 9 names either of them called wrong, and 20 random ones neither did. **At least 6 of the 200 are wrong; the limit is 4.** All 20 random ones were fine. Two of the 9 stay unsettled: one brand name, and one barcode that two chains use for different products. Nobody has judged the other 171, and 0 wrong in 20 leaves room for some.

| Published name | The AI's name | What went wrong |
|---|---|---|
| לפתניות צבעוני 25 יח | Colored lollipops 25 pack | dessert bowls: a word it did not know |
| 10מרקיה וינטג תכלת בראבו | Vintage light blue bravo markers | soup bowls: a word it did not know |
| פריגורט עיזים פרג 500 גר | Goat milk frozen yogurt with poppy seeds | nothing says frozen: a word it did not know |
| דאו ספריי בריז 150 מ | Dove deodorant spray breeze | דאו is "deo": an ordinary word taken for a brand |
| פתיתי ש.שועל דקה 400ג | Shual thin rolled oats | half of the word for oats taken for a brand |
| תמר עוגיות דניות בטע | Date Danish cookies | a brand taken for an ordinary word (from the same line's other products; the pack not seen) |

One pattern: where the model did not know a short Hebrew word, it guessed. Its instructions never let it leave a name out. It also ran at the lowest effort, where the November trial measured no thinking at all.

About 3% wrong has to fall to about 1% for a fresh 200 to pass reliably: the chance of 4 or fewer wrong is about 28% at 3%, 82% at 1.5% and 95% at 1%.

## Two fixes

**A. Write the names again,** with an instruction to leave the name empty when a word is not known, and with more effort. New instructions mean new runs of both models: $47 at last week's prices ($32.11 for Opus, $15.10 for Sonnet's brands), and more with more effort. That is over what is left of December's $75, and over January's $35 (B can pass them too: "Costs").

**B. Keep the names and hold back the doubtful ones (recommended).** A second AI looks at each name beside its published names and answers "fits" or "doubtful". A doubtful name is not shown, but search still finds the product through it. The site can already hold a name back, so nothing on it is rebuilt.

- **Why it may work:** given the 200 to read, Fable caught 5 of the 6 known wrong names, and questioned only 2 others. Sonnet caught 2 of the 6, so Sonnet is not the checker. This flatters both: the 6 are known only because one of the two questioned them.
- **Why it may not:** Fable read them at length in a work session. A short, cheap check of each name may catch less. Only a trial tells. Opus as the checker would be judging names Opus wrote, and may repeat its own mistakes; the trial shows that on the 6.
- **Which names to check:** about 14,000. In the other 11,000 or so, last week's Opus and Sonnet runs chose the same words, and none of the 6 was among those. Comparing words alone is not enough: to catch 5 of the 6, it would hold back 10,000 names.

## The trial

On the same 200 names, 6 known to be wrong and the rest taken as fine: B with Opus and with Fable, and A at low and at medium effort, with the new instruction.

| Fix | It works when |
|---|---|
| B | at least 5 of the 6 wrong names are held back, and at most 20 of the others |
| A | at most 1 of the 6 is still wrong, no new wrong name appears among the 200, and at most 20 are left empty |

Six wrong names are few, so a pass here only earns the full run. The fresh 200 decides, and **the model that checked the names is not one of its two readers**, nor is Opus, which wrote them. With Opus as the checker, the readers stay Fable and Sonnet; with Fable, another reader is needed, and the owner picks it before that check is paid for.

## What the trial found

Run on 21 December 2026, 18:45 to 18:52 Israel time, for $1.86 of its $8: four batches of 200, every one of the 800 requests answered. The code and its rules, fixed before any answer was in, are in `experiments/names_second_try/`.

| Variant | Of the 6 wrong names | Of the other 194 | Result | Paid |
|---|---|---|---|---|
| B, Opus checks | all 6 held back | 15 held back | works | $0.31 |
| B, Fable checks | all 6 held back | 13 held back | works | $0.59 |
| A, Opus writes again, low effort | 2 still wrong, 1 left empty | 6 with no name | fails: the limit is 1 still wrong | $0.29 |
| A, Opus writes again, medium effort | none wrong, 3 left empty | 2 with no name | not settled: 103 changed names not read | $0.67 |

- **Both checkers gave the right reason** for all 6: "לפתניות are small dessert bowls, not lollipops". Many of the other names they held have a real doubt too: "Sliced smoked turkey breast", where no published name says turkey.
- **Opus did not repeat its own mistakes** when it checked its own names, the worry above. So Opus can be the checker, and Fable and Sonnet stay the two readers of the fresh 200.
- **A at medium effort is ruled out by its cost,** about $90 for Opus alone, so its 103 changed names were not read for new mistakes.
- **What this does not show:** 6 wrong names are few, and the instructions were written knowing what kinds of mistake they were. The fresh 200 decides.

The full check costs more than estimated, because the names in doubt take more thought. On the names where Opus and Sonnet had chosen different words (120 of the 200, all 6 wrong ones among them), Opus spent 116 tokens of thinking a name, against 16 on the others.

| Step, measured | Likely cost | Range |
|---|---|---|
| B with Opus, on 14,242 names | $29 | $26 to $33 |
| B with Fable, on 14,242 names | $55 | $47 to $63 |
| A at medium effort, both models | $105 or more | not worked out |

The 14,242 are the 13,995 names where the two models' words differ and the 247 that have no reading from Sonnet to compare. The ranges cover the spread in the answers' length alone, and assume the shared instructions are read from the cache for nearly every request, as they were here and in the full run of 16 December.

**What a shopper would notice:** about 2,400 more products, 1 in 10 of those with an English name, would show the chains' own names alone. Search would still find them by the AI's names.

December had $21.95 left of its $75, so the check with Opus did not fit this month as measured. The owner raised the month's limit to $100.

## The full check and a fresh 200

Run on 21 December 2026, the owner's go at a limit of $45, from 20:34 to 22:16 Israel time. The tool is `names batch --role check`; a release holds what the check holds (`names release make --check`).

- **The check:** 14,242 names sent in 15 batches, all answered, for $25.28 (the free count's estimate was $28.29). 12,300 fit; 1,942 are held back. With the 656 held for their brands, 23,020 English names would show, on the registry of covered products the names were read from (15 December 2026).
- **A fresh 200,** drawn from the names left to show, none of the first 200 among them. Fable and Sonnet marked them apart, neither told of the check. Fable called 2 wrong, Sonnet none. The owner judged those 2 and 20 random others: both wrong, "Dao Bio Carline breathable panty liners gel" for a Careline deodorant gel, and "Barry frozen salmon fillet", where בארי is most likely the start of a word cut off, not a brand.
- **One of the 20 was doubtful:** "Twinings Earl Grey tea bags, 50 pack", for a box the chains list at 50 g, sold abroad under the same barcode as 25 bags. Opus's name was right; its size reading took the 50 grams for 50 items, and the site's code added the ending from that reading. The check never saw the ending, since it reads the model's name alone. The rule set before any marks were read says one wrong name among the 20 voids a pass.
- **The owner's choice:** the code no longer adds a count to any name (397 of 23,020 names carried one; the count always stands in the chains' own names on the same page), and the read is judged on the names as they now show. **2 wrong of 200: passed.** This changed a rule after a result was seen. It removes a whole kind of mistake from every name, not one row.

**What a pass here says.** Two AI readers read all 200; the owner saw 22. A name both readers miss is seen by a person only if it is among the 20 random ones, so this read says less than a full read by people would. The 1,942 held names keep their published names on their pages and are found by search through the AI's names.

## Costs, as estimated before the trial

| Step | Estimate |
|---|---|
| The trial, both fixes | $1 to $4; limit $8 |
| B on 14,000 names, with Opus | $10 to $24 |
| B on 14,000 names, with Fable | $19 to $47 |
| A, both models again | $47 or more |

December has $23.81 left of its $75, and about $16 to $23 after the trial. So B with Opus fits this month only toward its low end, and most of Fable's range does not; Fable's top passes January's $35 too. The full check may have to wait for January or a higher limit. The ranges for B run from no thinking to about 100 tokens of it a name, which the trial measures. Before each paid step a free count gives a firmer figure, and the owner sets the limit.

## What the owner does

- One go for the trial and one for the full check, each with a dollar limit.
- After it, a fresh 200 checked as today: two AI readers, and one short list to judge.

## What had to be built first

Built on 21 December 2026, before the read was put. The tools allowed one draw of 200 and one stored record a run. That fits A, which makes a new run. B keeps the same run, so its fresh 200 needs a second draw and a second record for it, and the draw must leave out the names B holds back. This comes before today's marks are put in the archive, which cannot be undone for ten years.

## Decided on 21 December 2026

1. **The trial runs,** with a limit of $8.
2. **The held products stay held.** 656 products are held because the two models named different brands. The launch was to wait until a person had been through all of them; it no longer does. Their pages show the chains' own names, as every page does today; search will find them by the AI's names once those are released, and the method page will count them.

If B and A both fail the trial, the names would be used in search only, never shown, and the launch says so. (On that day the live site used none of them: no release existed. The first was put on 22 December 2026.)

## Sources

The runs' records and readings of 16 December 2026; the 200's marks of 21 December 2026; prices from https://platform.claude.com/docs/en/about-claude/pricing, read 21 December 2026 (batch prices: Opus 5.5 $2 in and $10 out per million tokens, Fable 5.2 $4 and $20). The figures for B assume 110 tokens of a product's own text, 40 of answer and 1,000 of cached instructions a name; the trial then measured B's output and thinking ("What the trial found"), and the full check its cost.
