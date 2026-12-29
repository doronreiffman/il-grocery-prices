# A deal of two sides is not the price of one item (q101)

**Grade:** production, a live public portfolio site; a small change to how a promotion is read, then a second piece of its own.

**Status:** a design for the owner to read; nothing is built. Files are under `src/shopper/` unless they say otherwise; line numbers are main's at b16ad12. Measured on 29 December 2026 on the build machine, with the site's own rule for the promotion a page judges (verdict.py:214-217, :294-303): the promotions tables of 25 days (1 to 10, 16, 23 and 25 to 30 November; 1 to 3, 11, 15, 22 and 27 December 2026), the items tables of all 57 days from 1 November to 27 December, and sixteen promotions opened in the chains' own files. A part is a product at a store type; a part-day is a part on one day. The words quoted are what main's code writes for 27 December's tables.

In short: a deal that needs a second item ("the second at half price", "3 + 1 free") is shown today as the price of one. Step one, small enough to go live alone: such a deal's price is not read, and the page says "On sale, but the sale price could not be read", as it already says of 475 parts like it. The past days are then read again. Step two, before `docs/multi-buy.md` (a draft): where both sides give the whole deal exactly, the page shows it, "2 for ₪149.85 · ₪74.93 each".

## The fault, as a shopper meets it

Carrefour's promotion 0011468930 is, in the chain's own words, bedding with "the second at 50% off". One item (7290014637191) is listed at ₪99.90. Its page reads "At Carrefour City: DEAL · ₪49.95 off", "Price today: ₪49.95", with no condition. It was the first row of Carrefour City's published list of 27 December and the second of Carrefour Market's.

The cause. A promotion in the files can have a condition side ("buy this": links of `RewardType` 0) and a priced side ("and get that for"). The reader holds that a condition link prices nothing (promotions.py:18-21) and, of a promotion's links on a product, shows the priced one (items.py:253-258). When the product is on both sides, the priced link's ₪49.95 is what the second item costs.

On 27 December: 150 parts (Rami Levy 79, Carrefour 37, Yochananof 34), 125 with no "When you buy". With main's code 102 read DEAL: 22 on products most stores sell, and 80 on products few stores sell, which read NO DEAL until the few-stores change ([few-stores.md](few-stores.md)) goes live and DEAL from then. 13 rows of that day's published lists are such parts. Over the 25 days the count runs from 62 parts (11 December) to 1,597 (9 November, Shufersal's club "1+1").

## What the files hold

Over the 25 days, 152 promotions were judged on a product that also stands on their own condition side: 4,836 part-days, 653 barcodes. The chains' descriptions name a second or a free item on 144 of them. Osher Ad's files hold no condition side.

| The chain writes | The site shows | Part-days |
|---|---|---|
| Buy 1, the next at R% off: the condition asks 1; the priced side is 1 item, the rate, and the price after it | the next item's price, no condition: "₪49.95" | 1,735: Rami Levy 1,030, Yochananof 311, Shufersal 225, Carrefour 169 |
| "3 + 1 free", "2 + 1 gift": both sides ask N at the full price, no rate; no field says one is free | "N for" the price of one: ₪26.63, "When you buy 3", where four cost ₪239.70 | 509, Yochananof |
| "1+1" with rate 50, or none, and the full price on the priced side | the full price; as today's code writes it, NO DEAL, "The sale price is no lower than the regular price." | 2,556, Shufersal, 3 to 10 November |
| A kilogram price with a limit ("schnitzel at ₪33.90, up to 3 kg"): the condition asks 0.010 kg, the chains' mark for any weight | ₪33.90 a kilogram: true | 36, Rami Levy, 4 parts |
| "N + 1 free" with the free item priced: 1 item, rate 100, ₪0.00 | "On sale, but the sale price could not be read", since ₪0.00 fails P4 | 15,082, all four chains; never judged |

Three more shapes. A minimum spend has one all-zero code (0000000000000) on its condition side, the amount on its group: 14,693 part-days judged, read rightly today. Another product on the condition side ("buy four sleeves, get the cup") was never listed across a store type with a price read. And Rami Levy wrote "the second at half" on two products with no condition side at all, as one percent-off link that asks for 2 (8410376044393, promotion 0001424319; 4014400923711, promotion 0001430496); the site's percent-off price keeps no quantity (deals.py:151-158).

## The rule (step one)

A priced link is not read as one item's price when either holds in its store type:

1. **The promotion's condition side names a product.** One of its `RewardType` 0 links has an item code other than the all-zero one and asks for 1 or more (`MinQty`; a quantity that does not read counts as asking). Then none of the promotion's priced links is one item's price: not the same product's, not another's.
2. **A percent-off link asks for more than one** (`MinQty` above 1, by the unit).

Everything else about the promotion stays: its kind, dates, conditions and the stores carrying it. Only the price goes: its entry in the items table is written as any unread price is (no price, not valid, the reason "needs more than one item"). So the product is still on sale for the count of sale days, the chart's ticks, a coming sale's line and the forecast, and every reader of the table already knows what follows. The page says **"On sale, but the sale price could not be read"**, with no "Price today" (the owner's ruling of 11 November 2026) and no verdict, unless another promotion on the product counts, which is then judged.

On the 25 days, test 1 changes the 4,800 part-days of the table's first three rows and no other judged part. A condition that asks for under 1 is no condition, so the four weighed parts keep their true kilogram price; the bare test "the product is also on a condition link" would take them too. Test 2 finds Rami Levy's two products. What no reading of the fields can see is a deal written with no condition in them: a sweep of the descriptions of every other judged promotion found only those two, and Carrefour's descriptions seldom name the deal, so there it is unchecked.

**Why this answer, of three.**

- *Say the sale price could not be read* (picked). True of every row, the two whose fields cannot give the price at all included (3,065 of the 4,800 part-days). 475 parts already said it on 27 December, because their chain wrote the free item at ₪0.00. No new words, call or field.
- *Show the true price each, with its condition.* Right where the fields give it: step two. A second reading rule with checks of its own, which raises N and moves usual prices. Not small.
- *Leave the promotion out.* The page would say "No sale today" under a shelf tag that says otherwise; real sale days would leave the chart and the count of days on sale; and the forecast's target, which counts a promotion whose price was not read (forecast.py:6-9), would change under forecasts already frozen.

## What a shopper sees

A line marked − goes and one marked + comes. How each line breaks at 390 pixels is for the owner's read of the built page.

**1. Carrefour City, 7290014637191** (promotion 0011468930; one costs ₪99.90):

```
−At Carrefour City: DEAL · ₪49.95 off
−Usually ₪99.90, sales included
−(56 days tracked).
+On sale, but the sale price could not be
+read
 ──────────────────────────────────────────
−Price today:
−₪49.95                          ▌▌▐▌▐▐▌▌▐
+                                ▌▌▐▌▐▐▌▌▐
```

Its badge under "Elsewhere today" reads "Carrefour City · on sale, but the sale price could not be read", and it leaves Carrefour City's list, where it was first. With step two: "DEAL · ₪24.97 off", "Usually ₪99.90, sales included (56 days tracked).", "2 for ₪149.85 · ₪74.93 each" (the multi-buy line; "When you buy 2" without it), "Price today: ₪74.93".

**2. Rami Levy, 4792038504044** (promotion 0001435672, "1 and the second at half price"; one costs ₪16.90):

```
−At Rami Levy: DEAL · ₪8.45 off
−Usually ₪16.90, sales included
−(53 days tracked).
−Only 19 of 96 Rami Levy stores sell it.
−Price today: ₪8.45
+On sale, but the sale price could not be
+read
```

**3. Yochananof, 7290113634770** (promotion 370206, "3 + 1 free, the cheapest of them"; one costs ₪79.90). The same after step two, since no field says one is free:

```
−At Yochananof: NO DEAL
−It's been ₪26.63 or less on 52 of the 54
−days tracked.
−When you buy 3
−Price today: ₪26.63
+On sale, but the sale price could not be
+read
```

**4. Rami Levy, 7290019932277**, on two promotions, ₪24.90 for one and the second at half: "DEAL · ₪9.95 off", "Price today: ₪14.95" becomes "NO DEAL", "It's been ₪24.90 or less on 53 of the 53 days tracked.", "Price today: ₪24.90".

**5. The past: Rami Levy, 7290002333456**, at 20% off today, ₪10.00, and on "1 and the second at half" until early December. First with the past as written, then with it read again:

```
 At Rami Levy: NO DEAL
 It's been ₪10.00 or less on 53 of the 53
 days tracked.
 (its chart: usually ₪6.25, lowest ₪6.25)

 On sale most days; earlier sale prices
 could not be read
 (its chart: lowest ₪10.00)
```

It never cost ₪6.25 for one.

## The first day, and the past

**The first day.** The rule is in the morning's reading of the files, so it holds from the first day whose 12:03 extractions run the new code. A third constant beside `JUDGED_FROM` and `FEW_JUDGED_FROM` (verdict.py:141-142) names that day for the method page's note; if the deploy moves, it moves first. No date test in the code.

**The past.** Every one of the 57 days' items tables holds such prices: 5,195 rows below the listed price (260 parts, 207 barcodes) and 2,556 of Shufersal's "1+1" at the full price. This is a floor: on the 32 days with no promotions table on the build machine, a promotion counts only if its number was seen on one of the 25. Each morning a past day's price is worked out from that day's own table ([past-day-prices.md](past-day-prices.md)), so left alone these stay in every "usually", "lowest" and "last sale" for 90 days. With the rule from 27 December and the past as written, that day's pages would still have held 219 charts whose lowest price is such a price, 97 lines "The last sale … ended …, at ₪X" naming one, and 20 verdicts resting on them (116 on 22 December's pages).

**Picked: the past days are read again.** As after the fixes to weighed prices in November, when that month's tables were written again (dbt/dbt_project.yml:57-65), the deployed code reads each chain-day again and replaces its stored tables: Shufersal, Rami Levy, Carrefour and Yochananof, from 1 November 2026 to the day before the first day (Osher Ad's files hold neither shape). By hand, on the owner's go. Each day's price is then one rule's, with no second rule at reading time. What goes with it:

- **A look beforehand.** A re-read applies every change to the reading code since the day was first read, not this one alone. It goes ahead when a comparison shows nothing moving but the prices this rule names: on every row the listed price, the stores listing it, "on sale" and the coming sale's date equal. `docs/rebuild-past-days.md` (a draft) designs that report; until it exists, the comparison is run for the 25 days whose files the build machine holds.
- **Published days stay as published.** A re-read writes tables and runs no site run, so no past page is built again and no frozen forecast is met. Forecasts and scores read only whether a promotion with a kind runs across the store type (forecast.py:118-122), which the rule keeps.
- **The days read again become sale days of unknown price,** the chart's "on sale, price not read" ticks. A product on such a deal for more than half its days then reads "On sale most days; earlier sale prices could not be read" when a later sale is judged (18 parts on 27 December), until step two prices those days.

Not picked: leaving them. The last such day would leave the 90 days about three months after the first day.

## What moves

On 27 December's tables, with main's code:

- **Verdicts.** Of the 150 parts, 137 read "On sale, but the sale price could not be read" (89 were DEAL, 40 NO DEAL, 8 "On sale most days…"); 13 are judged on another promotion (10 stay DEAL, 3 become NO DEAL).
- **N and M.** N falls by 92 and M by 130 over the nine store types: Carrefour City 12 and 16, Carrefour Market 15 and 19, Rami Levy 61 and 61, Yochananof 4 and 34; Shufersal and Osher Ad none that day. The front page's labels are M.
- **The lists.** 19 rows fewer by rule, 13 of them among the rows published that day; the next deals move up.
- **The fold-out.** "Deal price ₪49.95 per unit" becomes "price not read", on these and on 100 lines at some stores.
- **The method page.** P4 gains the rule. The note where N and M are defined (pages.py:607-623) gains a dated sentence: "Until <the day before>, a sale that needs a second item for its price (\"the second at half price\", \"3 + 1 free\") was read as one item's price and counted in N and M; from <first day> its price is not read, so it is in neither."
- **Forecasts and their record.** None: no forecast, score or ledger line reads a price.
- **The dbt models.** No edit: they read each entry's "valid" as the history query does (dbt/models/intermediate/int_day_prices.sql:34-35). After the re-read, the published store pages of past days no longer come out of the tables, and each such store-type day goes into `known_differences` (dbt/dbt_project.yml:57-71) with one reason: 166 of the 423 published from 10 November to 26 December hold at least one such row.
- **The rest.** The site-day file and the items report keep their shape, their count of valid deals lower (by 250 on 27 December). Search, browse, the basket and the record page hold no sale price.

## Step two: the whole deal, where both sides give it

Not needed for step one to be honest: a short design and plan of its own, built before the multi-buy line.

**The reading.** The product is on a condition link that asks for a whole number Z, 1 or more, and on a priced link by the unit that asks for 1 and carries a rate: above 0 and under 100 with a price that is the listed price less that rate, to the agora (the check percent off has today, deals.py:99-105), or 100 with ₪0.00. Then the deal is Z + 1 items for Z × the listed price + the priced link's price, read as "N for ₪M" is today: the second at 50% off at ₪99.90 is 2 for ₪149.85; "1+1" at ₪15.90 is 2 for ₪15.90; "2+1" at ₪7.90 is 3 for ₪15.80. No field is added.

**Do the fields support it?** On the 25 days the rate and the price agree with the listed price on 1,735 of the 1,737 judged part-days with a rate under 100. The condition link's price, where the chain writes one (Shufersal, Yochananof), equals the listed price on all 536 of those and on 3,107 of the 3,108 free-item part-days.

**What it prices.** On 27 December: the 125 parts of the table's first row, and 482 written with a free item, 475 of which say "could not be read" today. Left unread: Yochananof's "3 + 1 free" with no rate (25 parts that day), Shufersal's "1+1" with the full price on the priced side (1,503 parts on 9 November, none on 27 December), a percent-off link asking for 2, a reward on another product, anything weighed.

**For its design to settle.** *A mixed group:* every such promotion names more than one product, up to 59, and where the chain says so the cheaper of two takes the discount, so "2 for ₪149.85" is the price of two of this product, and the line must say so. *The chain's words against its fields:* Yochananof describes promotions 375139 and 377301 as "35% off" where the fields give the second item at 65% off (114 part-days); a shelf settles which is right, and none was read here. *N rises and usual prices move,* and the past is read once more after it.

## Beside what is waiting

- **Few stores judged by price** (main b16ad12, not live). It turns 80 of the 150 parts from NO DEAL to DEAL (Rami Levy 52, Carrefour Market 14, Carrefour City 11, Yochananof 3) and counts them in N. Recommended: one deploy for both, `FEW_JUDGED_FROM` moved to the shared first day (question 1).
- **English search order.** No file in common but the golden pages' pin; either order.
- **`docs/multi-buy.md`.** After step one, since its line would otherwise print "3 for ₪79.90 · ₪26.63 each" on Yochananof's "3 + 1 free". After step two it needs no change: a pair is "2 for ₪M" in the fields it reads.
- **The files' own "grams" or "millilitres" in the stored tables.** Neither step adds a field to a stored table: step one writes a new reason into a field that is there, step two a quantity and a price. There is no layout change to share, so the two need not go in one change.

## What changes where (step one)

| Where | Today | Change |
|---|---|---|
| The links read for the items table | items.py:120-125, :278-293 | each link learns whether its promotion, in its store type, has a condition link naming a product for 1 or more; worked out before the GS1 test, since a condition link often carries a chain's internal code |
| A promotion's entry | items.py:261-275 | for such a promotion: no price, not valid, the reason; the rest as today |
| Percent off | deals.py:151-158 | a link by the unit asking for more than 1 has no price, the same reason |
| Method page and the rule's own words | pages.py:499-511, :607-623; verdict.py:141-142; promotions.py:18-21; [shopper-site.md](shopper-site.md), P4 | P4 names the rule; the note gains its sentence and its constant |
| Day prices, verdicts, labels, badges, the chart, the lists, the site-day file, forecasts, search, basket | history.py:124-125; verdict.py:214-217, :294-299; words.py:253; chart.py:239; forecast.py:118-122 | no edit: each reads "not valid" as a sale whose price was not read, or reads no price at all |
| dbt | dbt/dbt_project.yml:57-71 | none for the rule; the known differences after the re-read |
| Golden pages | tests/shopper_golden.py | it holds no deal of two sides; one is added, its pages pinned |

## Tests and planted bugs

Tests first. The reading: a product on both sides (no price, still "on sale", its kind and reach kept); the same promotion at a store type whose files give it no condition side; a condition on another product; the all-zero code with a minimum spend; a condition asking 0.010; a condition link under an internal code; a quantity that does not read; a second, plain promotion on the product, still judged. Percent off asking 2, asking 1, and weighed. Then, with no new code: a sale day of unknown price in the history; no price today, in neither N nor M; the label, the badge, the chart's tick, the fold-out; the forecasts file byte-equal with and without the rule. The method page's sentence and its date.

Planted bugs: test 1 dropped; held only when the condition names the same product; the all-zero code taken for a product (every minimum-spend deal unread); a condition under 1 taken as one; the mark worked out after the GS1 test; the mark taken across store types; the kind dropped with the price (the product off sale, the forecast's target moved); the entry left valid; test 2 dropped, held at 1, held on a weighed link; the note without its sentence, its date not the constant's.

## Cost

- **A month:** $0 new. No new AWS resource, request, table or dependency.
- **Once, the re-read:** about 230 runs of the extraction. From the times of 10 November 2026 (Shufersal's 405 s, the others 21 to 162 s: [operations.md](operations.md), "Sizing") and the function's 4,096 MB, about 155,000 GB-seconds: about $2.60 at the rate [shopper-site.md](shopper-site.md) uses, if none of it falls inside the free tier, and under $1 of S3 requests. An estimate.
- **Build size,** an estimate: three source files and a constant, about six test files, the planted bugs, one golden pin, three docs.

## Rejected

- **The listed price as today's price, with a note.** One item does cost the listed price; but the next morning the same day is drawn as on sale with no price, the contradiction the owner ruled out on 11 November 2026.
- **Telling the forms apart by the chain's description.** Fine print, which the site does not read; Carrefour's names no deal on 3 of its 4 such promotions.
- **A rule at reading time for the past.** The past tables do not say which price came from a deal of two sides. A list of past promotions shipped with the code (5,425 from the 25 days alone, and incomplete) is a second rule to keep; a test against today's table gives a past day its false price back the day its promotion ends.
- **A new column marking a deal of two sides.** The reason field carries it; a new column means two layouts for 90 days ([weighed-prices.md](weighed-prices.md), section 4).
- **A date test in the code.** One rule in the code, as for the two changes before this one ([few-stores.md](few-stores.md), "The first day").

## Left as it is

- A deal a chain writes with no condition in its fields: the shelf check ([honest-verdicts.md](honest-verdicts.md), section 1) is the test for it.
- A limit per customer (`MaxQty`, `RedemptionLimit`), read nowhere; and promotions whose price needs a voucher or a way of paying that the fields do not mark. Not measured here.
- A plain price with a limit that a chain writes by the unit as a deal of two sides (one seen, at some stores only: Rami Levy's leek, 7290122182125, promotion 0001425376): unread, a true price withheld, never a false one shown.

## Questions for the owner

1. **Does the few-stores change go live before step one, or with it?** Recommended: with it, one deploy and one first day.
2. **Step one's words: the line the site has, or a new one that says why?** Recommended: the line the site has.
3. **The past: read again, or left for 90 days?** Recommended: read again, after the look beforehand.
4. **Step two: is it wanted?** Recommended: yes, as its own short design, before the multi-buy line.
