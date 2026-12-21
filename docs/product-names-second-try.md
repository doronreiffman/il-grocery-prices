# The product names, a second try

Draft of 21 December 2026, for the owner. Grade: production, as the design's ([product-names.md](product-names.md)); the trial below is a throwaway.

**In short:** the first full set of AI-written English names failed its check, so none is shown. The cheapest likely fix is to keep the names and have a second AI check hold back the doubtful ones. A trial of $1 to $4 tells whether it works.

## What the check found

Two AI readers (Fable and Sonnet; Opus had written the names) each marked the same 200 names. The owner judged the 9 names either of them called wrong, and 20 random ones neither did. **6 of the 200 are wrong; the limit is 4.** All 20 random ones were fine.

| Published name | The AI's name | What went wrong |
|---|---|---|
| לפתניות צבעוני 25 יח | Colored lollipops 25 pack | dessert bowls: a word it did not know |
| 10מרקיה וינטג תכלת בראבו | Vintage light blue bravo markers | soup bowls: a word it did not know |
| פריגורט עיזים פרג 500 גר | Goat milk frozen yogurt with poppy seeds | nothing says frozen: a word it did not know |
| דאו ספריי בריז 150 מ | Dove deodorant spray breeze | דאו is "deo": an ordinary word taken for a brand |
| פתיתי ש.שועל דקה 400ג | Shual thin rolled oats | half of the word for oats taken for a brand |
| תמר עוגיות דניות בטע | Date Danish cookies | a brand taken for an ordinary word |

One pattern: where the model did not know a short Hebrew word, it guessed. Its instructions never let it leave a name out. It also ran at the lowest effort, where the November trial measured no thinking at all.

About 3% wrong has to fall to about 1% for a fresh 200 to pass reliably: the chance of 4 or fewer wrong is about 29% at 3%, 82% at 1.5% and 95% at 1%.

## Two fixes

**A. Write the names again,** with an instruction to leave the name empty when a word is not known, and with more effort. New instructions mean new runs of both models: $47 at last week's prices ($32.11 for Opus, $15.10 for Sonnet's brands), and more with more effort. That is over what is left of December's $75, and over January's $35.

**B. Keep the names and hold back the doubtful ones (recommended).** A second AI looks at each name beside its published names and answers "fits" or "doubtful". A doubtful name is not shown, but search still finds the product through it. The site can already hold a name back, so nothing on it is rebuilt.

- **Why it may work:** given the 200 to read, Fable caught 5 of the 6 wrong names, and questioned only 2 others. Sonnet caught 2 of the 6, so Sonnet is not the checker.
- **Why it may not:** Fable read them at length in a work session. A short, cheap check of each name may catch less. Only a trial tells.
- **Which names to check:** about 14,000. In the other 11,000 or so, last week's Opus and Sonnet runs chose the same words, and none of the 6 was among those. Comparing words alone is not enough: to catch 5 of the 6, it would hold back 10,000 names.

## The trial

On the same 200 names, whose answers are known: B with Opus and with Fable, and A at low and at medium effort, with the new instruction.

| Fix | It works when |
|---|---|
| B | at least 5 of the 6 wrong names are held back, and at most 20 of the others |
| A | at most 1 of the 6 is still wrong, no new wrong name appears among the 200, and at most 20 are left empty |

Six wrong names are few, so a pass here only earns the full run. The fresh 200 decides.

## Costs

| Step | Estimate |
|---|---|
| The trial, both fixes | $1 to $4; limit $8 |
| B on 14,000 names, with Opus | $10 to $24 |
| B on 14,000 names, with Fable | $19 to $47 |
| A, both models again | $47 or more |

December has $23.81 left of its $75. The ranges for B run from no thinking to about 100 tokens of it a name, which the trial measures. Before each paid step a free count gives a firmer figure, and the owner sets the limit.

## What the owner does

- One go for the trial and one for the full check, each with a dollar limit.
- After it, a fresh 200 checked as today: two AI readers, and one short list to judge.

## Two decisions

1. **Run the trial?** Recommended, with a limit of $8.
2. **Leave the held products held.** 656 products are held because the two models named different brands. The launch was to wait until a person had been through all of them. Recommended: drop that condition. Their pages show the chains' own names, as every page does today, search still finds them, and the method page counts them.

If B and A both fail the trial, the names stay what they are now: used in search, never shown, and the launch says so.

## Sources

The runs' records and readings of 16 December 2026; the 200's marks of 21 December 2026; prices from https://platform.claude.com/docs/en/about-claude/pricing, read 21 December 2026 (batch prices: Opus 5.5 $2 in and $10 out per million tokens, Fable 5.2 $4 and $20). The figures for B assume 110 tokens of a product's own text, 40 of answer and 1,000 of cached instructions a name; none of the three is measured yet.
