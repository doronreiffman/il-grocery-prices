# The whole deal: "2 for ₪149.85" (q101 step two, with q71)

**Grade:** production, a live public portfolio site; a small change to how a promotion is read and one line of words.

**Status:** approved by the owner on 30 December 2026, with the two changes at the end of this document written in, and built the same day; released on 31 December 2026, its first site run that of 1 January 2027. What the build found is in the plan ([whole-deal-plan.md](whole-deal-plan.md), "Deviations"). It is step two of [two-sided-deals.md](two-sided-deals.md) and takes in the line for ordinary "N for ₪M" sales, drafted apart before (q71): one design, one release. Files are under `src/shopper/`, line numbers main's at 55e133c. Every figure is of 30 December 2026 unless it names another day, from the site's own verdict code run that day over the build machine's tables: items tables of all 60 days from 1 November, promotions tables of 26 of them ("the 26 days": 1 to 10, 16, 23 and 25 to 30 November; 1 to 3, 11, 15, 22, 27 and 30 December). A part is a product at a store type; counts are of parts whose product has a page, unless they say otherwise.

**In short.** Two things change for a shopper, in one release:

1. A product on "the second at half price", "1 + 1" or "2 + 1" stops saying "On sale, but the sale price could not be read". Where the chain's fields give the whole deal, the page says it, "2 for ₪149.85", over "Price today: ₪74.93", and judges that price each.
2. Every ordinary "2 for ₪26" sale says the same line, "2 for ₪26.00", where it says "When you buy 2" today.

Then, after the first clean morning and on the owner's word, the past days are read again, so that such a deal is judged against what it cost before.

## What a shopper sees

**1. The second at half price.** Carrefour City, 7290014637191 (one costs ₪99.90):

```
−On sale, but the sale price could not be read
+At Carrefour City: DEAL · ₪24.97 off
+Usually ₪99.90, sales included (59 days tracked).
+2 for ₪149.85
+Price today: ₪74.93
```

**2. "1 + 1".** Carrefour City, 3560071368517 (₪7.90). First day: "On sale most days; earlier sale prices could not be read", "2 for ₪7.90", "Price today: ₪3.95". Once the past is read again: "NO DEAL", "It's been ₪3.95 or less on 58 of the 59 days tracked."

**3. "2 + 1".** Shufersal Deal, 7296073756491 (₪35.90): the same two steps, with "3 for ₪71.80", "Price today: ₪23.93".

**4. An ordinary "2 for".** Rami Levy, 8718951603424, "DEAL · ₪11.90 off": "When you buy 2" becomes "2 for ₪26.00", over "Price today: ₪13.00" as now. One that does not divide, at Carrefour City: "3 for ₪13.00", "Price today: ₪4.33".

**5. One that stays unread.** Yochananof, 7290113634770 ("3 + 1 free"; ₪79.90): "On sale, but the sale price could not be read", before and after; no field says one is free.

**6. A verdict that changes with the past.** Shufersal Deal, 7296073263845 ("1+1"; ₪12.90). Today, judged on another promotion: "NO DEAL", "It's been ₪12.26 or less on 57 of the 57 days tracked." First day: "DEAL · ₪5.81 off", "2 for ₪12.90", "Price today: ₪6.45". Once the past is read again: "NO DEAL", "It's been ₪6.45 or less on 40 of the 57 days tracked.": a "1+1" ran on 40 of them.

## The reading

A promotion can have a condition side ("buy this": links of `RewardType` 0) and a priced side ("and get that for"). Since step one, one whose condition side names a product gives no price at all (items.py:250-256, :293-294). From step two, a product's entry gets the whole deal's price when all four hold at its store type:

1. **The product is on the condition side itself,** under its own barcode, on a link that at least half as many stores carry as list the product.
2. **One quantity, in one group.** Every condition link of the promotion there, a chain's own codes included, sits in one group and asks for the same whole number Z, 1 or more. (The group was added by the plan's review: "buy one of these and one of those" is a dearer deal than Z of this product.)
3. **The priced link** shown for the product (items.py:276-281) is by the unit, asks for exactly 1 and carries a rate.
4. **The rate and the further item's price agree.** The price is the middle store's `DiscountedPrice` on that link, the median percent off already takes. At a rate of 100 it is ₪0.00 at every store; under 100 it is within ₪0.01 of the listed price less the rate, percent off's own check (`rate_agrees`, deals.py:106-112).

The deal is then N = Z + 1 items for T = Z × the listed price + that price, written as "N for ₪M" is today (deals.py:169-178): the quantity N, and the price each, T ÷ N, kept exactly. Failing any test, the entry stays as step one left it: no price, still on sale, "On sale, but the sale price could not be read". So:

- **Quantities that conflict,** do not read or are not whole: unread. On the 26 days one promotion had two quantities, Carrefour's cup for four sleeves, and it prices no listed product.
- **Stores that differ in listed price:** the listed price is the store type's middle store's, as everywhere on the page, and test 4 holds the further item's price to it.
- **A condition link under a chain's internal code** counts for test 2. A barcode on the priced side only fails test 1: "buy that, get this" is not its price. Whether the condition link itself is by weight is not asked: of the 971 weighed ones on the 26 days, none asks for 1 or more.
- **A deal over several products,** the cheaper one discounted: the price is that of N of this product, which is exact. The method page says so in one sentence and the line stays short (the earlier design had "the line must say so").

On the 26 days, over every product listed, 17,339 of 22,362 such part-days read: the further item free on 15,481, at 50% off on 1,744, at 65% off on 114. Every total was whole agorot, and every priced link was already of the "N for ₪M" kind (`RewardType` 10 or 1), none weighed.

**What stays unread,** 28 parts, in the words the site has: Yochananof's "3 + 1 free" and "2 + 1" written with no free item, both sides asking N at the full price (17); a reward on another product, Shufersal's cup for four sleeves (9); a percent-off link that asks for 2, where the fields cannot tell "each at half" from "the second at half" (2).

**No stored field is added.** The entry has a quantity, an exact price and the kind "N for ₪M" already, so every reader of the items table takes it as it takes "2 for ₪26" today. A new field would stop the comparison of the tool that reads past days again.

## The line

`conditions` (words.py:562-571) writes "N for ₪T" in place of "When you buy N" when the judged promotion is priced by the unit, N is a whole number of 2 or more, and T, the exact price each times N, is whole agorot; otherwise today's words. T is the chain's own total, or the whole deal's. The price each is not in the line: it stands beside it everywhere the line shows, as "Price today" or as the badge's and the row's price.

It shows where "When you buy N" shows today: the label, in bold under the reason (product.py:258-260); a badge under "Elsewhere today" (words.py:514-521) and a row of a store page's list (pages.py:304-316), in small print. Unchanged: club, card and minimum-spend phrases; "When you buy 1.5 kilograms", since the shopper pays by the scale; the fold-out's "Deal price ₪13.00 per unit, buy 2".

It is the usual case: 19,829 of the 30,775 parts whose price today is a sale's, on 7,500 of 26,277 product pages; on 2,185 the price each is not whole agorot.

## What moves

- **Verdicts.** 257 parts on 185 products gain a price: 245 said "could not be read", 12 were judged on a dearer promotion. Were 30 December the first day, with the past as stored: 49 DEAL, 9 NO DEAL and 199 "On sale most days; earlier sale prices could not be read", beside their new price. With the past read again: 42 DEAL, 215 NO DEAL.
- **N and M** (a store page's "N of M products on sale are actually deals"; the front page's labels are M). On the first day N rises by 45, from 5,544 to 5,589 over the nine store types, and M by 245, from 30,633 to 30,878; Rami Levy's share is 30 and 111, Osher Ad's none. With the past read again, N stands 35 above today's.
- **The lists.** 12 new rows among the 100 shown on the nine lists; 6 with the past read again.
- **With the past read again,** 2,377 parts on 829 products change against the first day: the chart's lowest price on 1,498, "The last sale … at ₪X" on 665, the usual price on 341, the call on 212.
- **Forecasts and their record.** None: none reads a price (forecast.py).
- **The dbt models.** No edit. After the re-read, the comparison with the published store pages starts at its day, by one setting: listing each earlier page in `known_differences` could take some 450 lines.
- **The golden pages.** U13, "the second at 50% off" at ₪8.00, reads "2 for ₪12.00", "Price today: ₪6.00"; U8 reads "2 for ₪9.00".

## The method page

- **P4** (pages.py:508-509). Its sentence "A deal on a further item … so its price is not read." goes. In its place: "A deal on a further item ("the second at half price", "1 + 1") is read as the whole deal, "2 for ₪149.85", when the fields give the further item's price or say it is free; otherwise ("3 + 1 free" at one chain) its price is not read. Where such a deal spans several products, the price shown is for buying this product alone."
- **S3** (pages.py:674). "When you buy 2" becomes "2 for ₪26.00".
- **The dated note** (pages.py:628-630). Unchanged by the release. Its sentence "Charts may show such prices from earlier days until 29 March 2027." goes once the past is read again: one line and a pin, deployed on its own.

## The first day, and undoing it

The reading is in the morning's extractions (12:03) and the line in the site run after them, so both arrive on the first day whose extractions run the new build. No date is written in the code or on the page, so nothing moves if the deploy does.

Before 12:03 that day, the old build is deployed again and nothing stored has changed. After it, the day's tables hold whole-deal entries, which the old build reads as ordinary "N for ₪M": true, in the old words. To take the reading back too, the day's four extractions are run again with the old build, then the site run, within the limits of step one's undoing ([two-sided-deals.md](two-sided-deals.md), "Undoing it").

## The past

Every stored day before the first day was read by older code: before 30 December a second item's price stands as one item's, and a free-item deal has no price. The first day's pages rest on that past: the 199 above, and 7 parts that say DEAL and will say NO DEAL (example 6). So, on the owner's answer of 30 December 2026, the past is read again right after the first clean morning:

1. **A look beforehand, free.** Once the release's commit is final, the rebuild tool ([rebuild-past-days.md](rebuild-past-days.md)) reads every day from 1 November on the Mac with it. The deploy and the re-read both wait for it to come out clean. It takes about eight minutes a day (4.6 to 10.6 on 19 to 25 December), about eight hours in all.
2. **What its report must show.** Prices are meant to change, so "the same" is not the test. On every store-type day: nothing under "Not in both", "Prices changed" or "Other" (so no listed price, "on sale" or coming sale's date moved), and changes under "Sales changed" alone, none at Osher Ad. Then a short script, written for this one re-read, passes each entry that differs as one of two kinds only: now unread for needing a second item, or now "N for" with a total of N − 1 listed prices plus the price the stored entry held. Anything else stops the re-read until it is explained.
3. **The first day's morning read clean.**
4. **The owner's word, asked again; then the re-read, from that afternoon:** the four chains' days from 1 November to the day before the first day, in AWS with the deployed build, by hand ([operations.md](operations.md), "The manual runs"). Osher Ad's files hold no condition side. Rami Levy's 24 December is left as stored: its sales, unread that morning, would come back, and that is not this change (this document's call).
5. **The next morning's run** reads the new past. After it, the note's sentence about charts goes, and the dbt layer compares published pages from that day on.

**What stays as published:** the forecasts, their scores and the ledger; each past day's day file and site-day file; the archive's raw files. No past page is built again. The tables read again read well under the old build too; taking them back is a second re-read.

**Why some stay unknown even then.** The 28 parts above have no price in the fields, and a product whose earlier days were mostly on such a deal stays "On sale most days" (one part). None of the 257 does in this count, which is exact on the 26 days and inferred on the other 34 (on 19 to 25 December, 28 of 9,702 such entries were of a promotion the 26 days never showed). A handful may differ.

## Where the chain's words and its fields disagree

Yochananof's promotion 376200 (granola at ₪24.90, four products, to 2 January 2027) is described as "50% off". Its fields give the second item at 50% off, and its `Remarks` field reads "the cheaper of them", which fits a deal on a second item. No shelf has been read, and the site reads fields, never descriptions. So until this release its products keep "On sale, but the sale price could not be read"; if the release is live before the promotion ends, they read "2 for ₪37.35", "Price today: ₪18.68" (NO DEAL on the one checked); and its past days take ₪18.68. If the description is the true one, the page shows a dearer price than the till's ₪12.45, never a cheaper one, and a later sale on these four is measured against a usual price too high. The ended promotions 375139 and 377301 are alike: "35% off" in words, the second at 65% off in the fields.

## Code, tests and planted bugs

Code: items.py reads each condition link's product, quantity and stores (:136-139, :250-256) and writes the whole deal where it writes `needs_more` today (:284-301, deals.py:181-184); words.py, the line; pages.py and verdict.py, the method page. Nothing else changes.

Tests first:

- **The reading:** the second at 50% off; "1 + 1"; "2 + 1", its fraction kept. Each test failing in turn: the product on the priced side only; a condition link at too few stores; two quantities; a priced link that asks for 2, or is weighed; no rate; a rate of 100 with a price written; a rate and a price that disagree. The promotion's kind, dates and conditions kept.
- **The line:** a pair; a total that does not divide; a whole deal; kilograms and a deal for one keep today's words; the label, the badge, the row.
- **With no new code:** a whole deal counted in M and judged; the forecasts file byte-equal with and without the rule. **The method page:** its words.

Planted bugs: the total without the condition's items; N not Z + 1; Z from another product's link; each of tests 1 to 4 dropped; the entry left without its kind; the line's total worked from the shown price; a kilogram's deal given a total; "When you buy N" kept beside the line; the method page naming the old words.

## Cost

- **A month:** $0 new. No resource, request, table or dependency; the line is about as long as the words it replaces.
- **Once:** the look beforehand, $0 (about 30 GB out of the archive, inside AWS's free 100 GB a month). The re-read, about $3: about 260 extractions if the first day falls in early January 2027, at 10 November's run times ([operations.md](operations.md), "Sizing") and 4,096 MB, with under $1 of requests. December's run times were not read: UNVERIFIED.

## The owner's answers

30 December 2026.

1. **The line in full, or the total alone?** The total alone, everywhere: with the price each beside it, the full line said one number twice.
2. **A sentence in the method page's dated note?** No. P4 says how such a deal is read.
3. **The order of the release** (after the build's review): the look beforehand, the deploy, the first morning, and the re-read that afternoon, so that the 7 parts stand for about a day; not a re-read before the first morning.
