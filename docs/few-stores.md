# A sale at few stores is judged by its price (q99)

**Grade:** production, a live public portfolio site; a small rule change.

**Status:** approved by the owner on 28 December 2026, both questions answered as recommended (the end of this document); built the same day, each task reviewed on its own ([few-stores-plan.md](few-stores-plan.md)); live since the site run of 30 December 2026, 12:33 Israel time, and that morning was read clean. It replaces the first test of rule S9 ([honest-verdicts.md](honest-verdicts.md), section 4) and the ruling of 8 December 2026 on it (section 6). S9's second test, a sale price no lower than the listed price, stays. Files are under `src/shopper/` unless they say otherwise.

In short: price alone decides on the product page and its badges, N counts these deals, and the store page's list leaves them out.

## The problem, as a shopper meets it

A shopper looks up a pastrami at Carrefour City and reads "NO DEAL. Only 11 of 72 Carrefour City stores sell it." The price was never judged. The owner, on that page, 28 December 2026: "the *reason* it's a No Deal is because only 11 stores sell it? or is that just another detail? because that's obviously not a good reason".

Measured on 28 December with the site's own verdict code, on 27 December's prices: of the 30,305 products on sale that the store pages checked, 2,705 were NO DEAL for this reason alone. By price, 939 of them are a deal, 1,752 are no deal anyway (the pastrami: ₪90.00 today, ₪90.00 usually), 11 fail S9's second test and 3 have mostly unread sale prices.

## The rule, before and after

**Before.** With a promotion counting, a product whose row is not wide (fewer than half the store type's stores with a price file list it) gets the call `few_stores`: NO DEAL, the two counts as its reason, no usual price, no saving (verdict.py:296-298; words.py:542-543).

**After.** The test and the call go (verdict.py:130-133). Price alone decides, by the calls that follow today, in their order: `same_price`, `new`, `mostly_unknown`, `no_history`, then `deal` or `no_deal` (verdict.py:299-312). When the row is not wide, each of those verdicts carries the two counts in `sold_at`, the field that holds them now (verdict.py:159, :250-262); otherwise it is None. A page prints the detail line wherever `sold_at` is set, whatever the call.

**N, M and the list.** M stays: it counts these sales already (verdict.py:346-349). N is every Deal that passes the 20-day bar (today's `on_list`, verdict.py:341-343), so it now counts these. The list takes N's rule and `sold_at` None. A store's front therefore holds N as a number of its own; today N is the length of its rows (pages.py:201, :395-396; words.py:647; siteday.py:124).

**A floor on the number of stores: none.** A day's listed price is the median over the stores that list the product, one price a store, with no least number of stores (items.py:16-18; basket/rules.py:224-230); the usual price is the middle of the tracked days' day prices, each the lower of that and the lowest sale that counts (history.py:120-131; verdict.py:227-230). The sale itself must still be carried by at least half the store type's counted stores (verdict.py:206-209; promos.py:50). Measured for this design on 28 December, over the 939 and the tables of 1 November to 27 December: 63 are listed by one store and 42 by two. The 63 have a row on a median of 56 of the 56 earlier days; 45 kept one listed price throughout and 3 had three or more (of the 758 at six stores or more: 675 and 28). The largest saving at one or two stores is ₪12.00; none of the 17 savings of ₪20.00 or more is there. So such a usual price is one store's own steady shelf history, and the line under the verdict says how few stores it speaks for. A floor would again withhold a verdict for a reason that is not the price. Why Carrefour lists so thinly stays UNVERIFIED (honest-verdicts.md, section 4); 682 of the 939 are at its two store types.

## The words on the page

The line is the owner's of 8 December, unchanged (`sold_at`, words.py:531-535), on a line of its own:

> At Carrefour City: **DEAL · ₪7.00 off**
> Usually ₪17.90, sales included (D days tracked).
> Only 1 of 74 Carrefour City stores sells it.

> At Carrefour City: **NO DEAL**
> It's been ₪90.00 or less on A of the D days tracked.
> Only 11 of 72 Carrefour City stores sell it.

The first is one product's figures of 27 December, the second the pastrami; A and D are the page's own counts of days.

- **Place.** In the label's saying part, after the reason and the conditions, before a coming sale's line (product.py:253-260): a plain paragraph, which the stylesheet already spaces (look.css:137), so no stylesheet or script edit. Under a plain line ("New today: no price history yet.") it is the same line. The owner reads the built page at phone width before merge.
- **"Elsewhere today".** The badge shows the verdict the price gives, "Carrefour City · ₪10.90 · DEAL · ₪7.00 off", in its place by saving (product.py:282-287), and no store count: a badge names none today beside "no sale today" for such a product, and one tap opens the part, which has the line. Question 1.
- **Store page.** "At Carrefour City today: **1,362 of 3,169** products on sale are actually deals.", where 27 December's page said 950. The list is as now. The larger count cannot puzzle where the list is full: on 27 December every list showed 100 rows under an N of 103 or more. Where fewer than 100 deals can be listed, the list is shorter than N, and the fold-out says why. No new number goes on the page.
- **The fold-out's rules** (words.py:278-284). The deal rule loses its first test: "It is a deal when its sale price is below its price without the sale and today's price is at least ₪1.00 below what it usually costs; …". The list rule gains a sentence: "Deals are listed by the shekels saved, biggest first; the top 100 are shown. A deal on a product that fewer than half the stores sell still counts as a deal, but is left off the list. Every product is a search away."
- **Method page.** S4 no longer gives No deal for a product that fewer than half the stores list; it says the product page names how many do, under the verdict or the plain line (pages.py:678-680). "The front page's list" says a Deal is listed only when at least half the stores list the product, and that N counts every Deal that passes the bar, listed or not (pages.py:716-724). The dated note (`judged_note`, pages.py:605-616), in both: "From 10 December 2026, a sale is a Deal only when the sale price is below the listed price that day; otherwise it is No deal." In the list's entry alone: "From 10 December 2026 to <the day before>, a sale was also No deal when fewer than half the store type's stores with a price file listed the product that day; before 10 December 2026 neither test applied. M counts the same way throughout. So N is not like for like across 10 December 2026, or across <first day>." (Changed on 29 December 2026, before it went live: [two-sided-deals.md](two-sided-deals.md), "Deviations", on the sentence about M.)

## What changes where

| Where | Today | Change |
|---|---|---|
| The verdict | verdict.py:130-133, :159, :296-298 | `few_stores` leaves the calls; `sold_at` on every verdict from `same_price` on when the row is not wide |
| N and the list | verdict.py:341-343; build.py:335-337, :358-365; pages.py:196-205, :392-398; words.py:647 | N counted apart from the rows; the rows are the Deals with `sold_at` None; the headline reads N |
| Product label | product.py:250-260; words.py:538-545 | the reason no longer names the stores; the detail line after the conditions |
| Badges, the chart | words.py:505-521; product.py:282-287; chart.py:247-258 | no edit: a saving ranks the badge, a usual price draws its dashed line |
| Fold-out, method page | words.py:278-284; pages.py:605-616, :678-680, :716-724 | reworded as above |
| Site-day file | siteday.py:124-127 | same shape: `deals` stays N, `rows` the shown rows; scripts/time_site_run.py:375 prints N |
| dbt | dbt/models/marts/product_deals.sql:21; its .yml:7-10, :55-56, :401, :432, :469, :507; dbt/dbt_project.yml:34; tests/test_dbt_project.py:196; tests/test_dbt_golden.py:184 | the wide test holds only before the new day: `day < judged_from or ((wide or day >= <new var>) and sale_price < listed_shown)`; the new var held to the new constant and set in the four unit tests that set `judged_from`; one new test on the day itself. `store_type_deals` and the comparisons with the published files (dbt/macros/published_differences.sql:6-52) need no edit and guard the new date as they guard the first |
| Forecasts, track record | forecast.py:162-172 | none: who gets a forecast is read from the row's own `wide`, never from the verdict |
| Search, site check, front page's labels | search.py, wordindex.py and check.py name no verdict; a label is M (pages.py:275-282) | none |
| Golden pages | U11, NO DEAL at one store of three (tests/shopper_golden.py:223-224; tests/test_golden_90.py:406, :444-447) | becomes "DEAL · ₪1.00 off" with the line, in N, off the list (as built). Pinned anew: its page, the 9 store pages, method.html, the last day's site-day file, the day lines. The golden holds no product at few stores that is no deal by price; unit tests cover it |
| Planted bugs | 34 lines of scripts/mutation_check.py name `few_stores`, `sold_at`, `FAILS_S9`, `NO_DEAL_CALLS`, `JUDGED_FROM`, `judged_from` or `same_price`; :3638 and :6805 anchor on `len(front.rows)` | each re-anchored, replaced or retired. New: the old test put back; the line missing on a deal, a no deal, a plain line; the line on a wide product; exactly half said as few; a deal at few stores out of N; one listed; N read from the rows; the note without its second day; dbt's switch a day early, a day late, its var not the code's |
| Docs | honest-verdicts.md, sections 4 and 6; site-look.md:161; dbt-layer.md:83, :203; README.md:33, :95 | a pointer here; the label's lines; the rule; the counts of tests and planted bugs |

## The first day

As on 8 December (honest-verdicts.md, section 6, question 5), the deploy switches the rule on and the code holds one rule for every day. A second constant beside `JUDGED_FROM` (verdict.py:134) names the first page day built with it: the first day whose 12:33 site run (template.yaml:799-800) runs the new code. It dates the method page's note and is the new dbt var; it is set before merge, and if the deploy moves, it moves first.

No past day is touched. The site's pages are the day's own, built anew each day; an earlier day's site-day file stays as published (siteday.py:52-55); and a past day cannot be built again on the new code, since every forecast row names its code and the freeze refuses a file that differs (forecast.py:100; basket/record.py:168-171; freeze.py:178-182).

## Cost

- **A month:** $0 new. No new AWS resource, request or dependency: the same pages go up each morning, one line longer on the 2,705 parts counted on 27 December and on those under the 20-day bar, which were not counted.
- **Build size,** an estimate: six source files (verdict.py, words.py, product.py, pages.py, build.py, siteday.py), three dbt files, about eleven test files, the planted bugs, one golden pin, four docs.

## Rejected

- **Keep the rule, reword the reason.** The objection is to the verdict.
- **The plain line first designed on 8 December, "Sold at some stores only".** It withholds a price verdict from the same 939.
- **List them too, the count in each row.** On 27 December they would take 37 of Carrefour City's first 100 rows and 6 of its first 10; 26 and 3 at Carrefour Market, 29 and 2 at Rami Levy, 8 and 0 at Osher Ad.
- **N counts only what the list can show.** A page would say DEAL for a product its store's count leaves out, while M counts its sale.
- **Take them out of M as well.** A second number, and the front page's labels, would break on the same day.
- **A date test inside the code.** One rule in the code, as decided on 8 December.

## The owner's answers

Asked and answered on 28 December 2026: no store count in a badge, and no floor ("1. no 2. yes. approved"). The questions as put:

1. **Does an "Elsewhere today" badge name the store count?** No (recommended): "Carrefour City · ₪10.90 · DEAL · ₪7.00 off", the line one tap away; nothing in the badge row is built. Yes: "Carrefour City · ₪10.90 · 1 of 74 stores · DEAL · ₪7.00 off", the count in the small print where conditions sit (product.py:304-305), which adds a part to the badge and a read of the row at 390 pixels. The outsider sessions (q76) can show whether anyone is misled without it.
2. **Is DEAL said of a product one or two stores sell?** Yes (recommended, on the measurements above): 105 products of 27 December read DEAL with the line under it, and N over the nine store types is 6,732 where 5,793 was published. No, a floor of three stores listing the product today: those 105 show a new plain line and no verdict, and N is 6,627.

Two wordings changed on 28 December 2026 after the plan's review, to be read by the owner on the built pages: the method page's note dates the price test from 10 December 2026, when it began (the first draft dated it from the new day), and the list rule says such a deal "still counts as a deal, but is left off the list" (the first draft said "counted above", which also prints on a page with no count above it).
