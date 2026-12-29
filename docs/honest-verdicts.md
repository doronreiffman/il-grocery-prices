# Honest verdicts (q76 to q79)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships, the owner's read of built pages before merge. The shelf check itself is a filled sheet, quick grade; a sentence that publishes its tally on the site is production.

**Status:** approved by the owner on 8 December 2026, with the questions of section 6 decided as recommended. Sections 2, 3 and 4 are live since the site run of 10 December 2026, with the owner's rulings after the build (section 6); section 1's official check has not started; a practice round was made on 29 December 2026, and its rules changed on 28 and 29 December, as marked there. On 28 December 2026 the owner took back the first test of section 4 and its ruling in section 6: from the first site run on that change, planned for 30 December 2026, how many stores sell a product no longer decides its verdict ([few-stores.md](few-stores.md)). Their text below stays as it was decided on 8 December. It changes parts of [store-first.md](store-first.md): S4, S6, "The front page's list" and "Words". Everything there that this document does not change stands.

## Why

A read of the live site on 8 December 2026 found four places where a true number can be read wrongly. The owner queued a change for each.

- **q76.** No verdict has been checked against a shelf, and no outsider has been watched using the site. The design names its own tests of success: a weekly hand check of ten deals against the chains' raw files, and a few outsiders asked (shopper-site.md:149). Neither is on record as done.
- **q77.** A DEAL at one store type can cost more than a NO DEAL at another. Read on the live page of 8 December: Merci 250 g is a DEAL at Carrefour City at ₪23.90 and a NO DEAL at Shufersal Deal at ₪19.90. The badges under "Elsewhere today" show no price.
- **q78.** The store headline says "promotions" and counts products, and it does not say how short the history is. "Last this low" names the day before on 392 of 402 verdicts in 400 product pages of 8 December (counted from saved pages), because that day is part of the same sale. No page says when the day's prices arrive.
- **q79.** The first row of a list can be the oddest. Osher Ad's first row on 8 December was a tequila, "₪319.00 off", whose sale price and listed price were both ₪499.00. Of 240 rows sampled from the top of the lists, 36 were products that fewer than half the store type's stores list.

## Ruled by the owner on 8 December 2026

- The days of history a claim rests on may stand beside its headline. Other precision stays in the fold-out.
- The headline's N and M count products. The fix is the headline's word, not the counting. The store page's lower line goes on counting promotion records.
- These four go before more motion work. A change deploys when it is ready.

## 1. The shelf check and the outsider sessions (q76)

No code. One afternoon of the owner's time for the shelf check, on a phone; the sessions are three short sittings.

**What a shelf can show.** Today's side of a verdict: the price, the sale and its conditions. It cannot show the usual price, which is history. It is also not the design's own hand check. That one reads the chains' raw files (shopper-site.md:149) and tests the code. The shelf check tests whether the files, and a store type's median, match one branch.

**Picking the branch.** Any branch of the five chains that is convenient, named before the visit and without looking at the site first. (Until 29 December 2026 it had to be the branch where the owner does the week's shop; the owner: that does not matter.) Its store type is read off the sign (Shufersal's four) or off the method page's table of stores (Carrefour's two: `CARREFOUR_DRAWN`, pages.py:414). If that store type's page says "too few files today", the check moves to another day, not to another branch. The visit starts after the day's prices arrive (section 3).

**Picking the 20 tags.** By position, fixed before any product is seen:
- Ten aisles: the first ten from the entrance that hold packaged goods. Counters and loose produce are left out: no barcode.
- Two tags an aisle: the first sale tag on the left at eye level, and the last sale tag on the right.
- A tag is passed over only when the pack has no barcode or the tag names no price. Each such tag is written down with its reason, and the next tag in the same direction takes its place.
- The row is filled from the shelf before the product is looked up. A row once started is never dropped.

**The sheet, one row a tag.**
- From the shelf: the time; the aisle and the position; the barcode; the sale terms as printed ("2 for ₪20", "₪9.90", club only, a limit); the sale price for one unit or one kilogram, worked as the site works it (N for ₪M is M ÷ N: pages.py:458-460); the regular price on the tag or the shelf edge, if printed; the sale's last day, if printed; a photo, kept private.
- From the site, the product's page at that store type: the line shown (DEAL, NO DEAL, or which plain line); "Price today"; the conditions named; the usual price; and from the fold-out the listed price, "N of M list it" and the stores' range.

**What counts.**

| Count | It holds when |
|---|---|
| Product found | The barcode opens a product page, and that store type's part gives a price today. |
| Sale found | The part says the product is on sale today: a verdict, or a plain line about a sale. |
| Conditions matched | The part names the tag's conditions (club only, buy N, a minimum spend), or both name none. |
| Price matched | The tag's sale price for one unit equals "Price today", to the agora. |
| Regular price matched | The tag's regular price equals the fold-out's listed price. Counted apart: not equal, but inside the stores' range. |
| Verdict held | The part gives DEAL or NO DEAL, and the rule gives the same call with the tag's price in place of the page's: DEAL when the usual price less the tag's price is ₪1.00 or more (`DEAL_MIN`, verdict.py:96). |

**Counted apart (the owner, 28 December 2026: "yes, count it separately").** A tag whose part says "On sale at some stores only" counts as product found and sale found, and in nothing after them. The part's "Price today" is then the listed price and its label names no condition, so price matched, conditions matched and verdict held leave the tag out. It is no kind of miss and no bar is set on it; the result says how many tags had it, and which. The other plain lines stay "no verdict" misses.

**Not in the chain's files, counted apart (the owner, 29 December 2026: "yes").** A tag whose barcode is in none of the chain's price files of that day, at any of its stores, is counted apart too: the site cannot know a product the chain does not publish. It is looked up in the files after the visit, the row stays on the sheet, and no other tag takes its place. It is not product found and no kind of miss; the result says how many tags had it. A barcode that some store's file does list, and that has no page, stays a miss: not on the site. The reason is a practice round of 29 December 2026: of 24 sale tags, 5 were on kitchenware, a grill, a bathroom set and a toy that the chain's files do not list, and the bars below would have read them as the site not working.

Every miss is listed by its kind: not on the site; no sale on the page; another price; another condition; no verdict, with the plain line shown.

**What the result means, fixed before the visit.**
- Working: product found on nine in ten of the tags, less those not in the chain's files (18 of 20 when there are none); of those, sale found on nine in ten; of those, less the tags counted apart, price matched on nine in ten; verdict held on nine in ten of the tags with a verdict; and no kind of miss seen three times.
- Not working: any of those under three in four, or one kind of miss on five tags or more. The kind of miss names what to fix.
- In between: a second visit, to a branch of another chain, before anything is claimed.
- Twenty tags are a spot check. 18 of 20 fits a true rate anywhere from 70% to 97% (a 95% interval, worked out). The published words give counts, never a rate.

**Three outsider sessions.** They come after q77 to q79 are live, since they read those words, and before q80, which uses what they find.
- Who: three people who shop at one of the five chains and have not seen the site. Not engineers. One at least who reads English with effort: the site is in English, and the design names that cost (shopper-site.md:181).
- With what: the person's own phone, and a packaged product they bought lately, picked by them.
- The owner gives no help and explains nothing. One prompt is allowed: "What are you thinking?" A person stuck for three minutes stops, and that is written down.
- Step 1, the front page for half a minute: "What is this site for?"
- Step 2, the task: "You are in your usual supermarket. This product has a sale tag. Use the site to decide if the sale is worth it."
- Step 3, with the answer on screen: "What does it tell you?" "What does NO DEAL mean here?" "How sure is it?" "Where would you buy it today?"
- Step 4: "Would you open this before a shop, or during one? What would make you?"
- Written down for each session: the date; the chain the person shops at; the phone and the browser; each answer in the person's words; whether they picked the right store type, and whether they knew its name from the sign (store-first.md:62 leaves that UNVERIFIED); how they found the product (scan, name, barcode); the time to the verdict; each wrong turn; whether they noticed the days of history; whether they took a DEAL for the lowest price among the stores.
- Working: two of three reach a verdict alone inside two minutes; two of three say, in their own words, that NO DEAL means the price is its usual one; none takes a DEAL badge for the lowest price. Whatever two of three fail becomes a queued change before q80.

**Where the tally is published, and in what words.**
- In this document under a "Results" heading, and in the README, where q80 places it: the date, the store type, the counts above and the misses by kind; for the sessions, the counts and each finding in one sentence. No branch, no product, no price, no name. A person's words only with their yes.
- The words, with letters for the counts: "Checked on a shelf on <day>, at one <store type> branch: 20 sale tags against that day's pages. Not in the chain's price files: H. Product found: A of the other K. Sale found: B. Of those, on sale at some stores only, where the page judges no price: F. Same price to the agora: C of the other G. Verdict held: D of the E with a verdict. Misses: <kinds and counts>. A spot check, not a measure of how often the site is right."
- On the site: one dated sentence on the record page, built once a first result exists. It needs a second edit. The method page says "Every number here is derived from those files" (`LAW`, pages.py:431-433), and a count made by hand in a store is not. Question 2.
- The filled sheet and the photos stay private. Together they are one branch's prices.

## 2. Today's price in each "Elsewhere today" badge (q77)

**Where the badges are built.** In Python, not in the script. `_badge` writes a badge (product.py:271-276): the store type's name, a separator the stylesheet hides, and the verdict in `<b>`. `_row` picks and orders them (product.py:279-285; `_rank`, :265-267). The words are `short_verdict` and `short_badge` (words.py:416-428). The script only arranges the row: it hides the picked store's own badge and moves the row under the open part (search.js:383-391, :435-466). So `search.js` is not edited.

**What each badge shows.** The name, then today's price, then the verdict or the plain line as now.
- The price is the part's own "Price today": `Verdict.today_price` in `price_text`'s words (words.py:487-489). "Carrefour City · ₪23.90 · DEAL · ₪9.00 off". "Shufersal Deal · ₪19.90 · NO DEAL". "Rami Levy · ₪26.80 · no sale today". A weighed product: "₪50.00 a kilogram".
- No price where the part has none: too few files, sale prices not read today, a sale whose price was not read (verdict.py:186-189, :221). Such a badge reads as it does now.
- When the promotion judged has conditions, the badge names them in small print, in the part's own words (`conditions`, words.py:451-460): "When you buy 2", "Club members only". A price that needs a card must not sit bare beside one that does not.
- The order stays: by saving, largest first; then a NO DEAL of a sale that fails S9, which has no saving (section 6); then the rest; each tie in the store types' fixed order (product.py:265-271). Sorting by price would rank the stores without saying so.

**Words.** A price and nothing more. No word that ranks one store against another. The banned list stands as it is (`NEVER`, words.py:156-158), and the site check refuses a page that carries one of its phrases (check.py:20-21). The heading stays "Elsewhere today", so the price needs no "today" of its own.

**With the script off.** The row stays where the build writes it, above the parts, its heading hidden (product.py:285), and every part shows in full (store-first.md:73). The price is in the HTML. So the row reads as a short list of store types and prices, each a link to its part. With the stylesheet off as well, the separators show and a badge reads as the sentences above.

**The look.** The price sits in its own element, so the stylesheet can set the prices in one column, their points in line; the row already sets tabular figures (look.css:53). The drawing is the builder's, inside [site-look.md](site-look.md). The owner reads it at phone width before merge: a long name, a kilogram's price and a condition must fit 390 pixels. An edit to `look.css` is also an edit to its copy in site-look.md's appendix (tests/test_look_appendix.py:28).

**Tests, then a planted bug for each** (tests/test_product.py, tests/test_shop_words.py, tests/test_shop_pages.py, tests/test_look.py):
- a badge's price is its part's "Price today", for every call that has one: "a badge without its price", "a badge's price the usual price";
- no price on a badge whose part has none: "a price on a badge with no price today";
- "a weighed badge's price without its kilogram";
- "a badge's conditions left off", "conditions named on a badge with none";
- the order: the existing "the badge row in COLUMNS order (q33 product)", and a new "the badge row sorted by price";
- the method page's example of a badge (pages.py:604) carries a price: "the method page's badge without its price";
- size: the largest built page stays under the 45,000-byte line (store-first.md:87).

**The golden pin's moved names** (tests/golden/golden-90.sha256, 618 lines; pinned anew as tests/test_golden_90.py:13-16 says, the reason in the commit): the 16 `site/p/<barcode>.html`, `site/method.html`, and all 91 `day/<day>` lines, since a day's written files include its product pages. If `look.css` changes, `site/assets/look.<hash>.css` is replaced by a new name, and then every HTML page moves, since each links the stylesheet by that name: `index`, `method`, `record`, `basket`, the 12 browse pages and the 9 store pages. `site/search.js` does not move.

## 3. The headline's words and basis (q78)

**The headline.** Today: "At Osher Ad today: 533 of 2,340 promotions are actually deals." (`headline`, words.py:502-509). New:

> At Osher Ad today: **533 of 2,340** products on sale are actually deals. Based on 37 days of prices.

- One deal: "1 of 3 products on sale is actually a deal." Nothing to check: "At Osher Ad today: no products on sale to check."
- The day count is the store type's days tracked: the days, of the 90 before today, on which the store type has a record and its promotions were read. That is rule S0 without the product's own listing (verdict.py:18-22; measures.py:47-52). So it is the most days any verdict on the page can rest on. Each product's page goes on giving its own count.
- `StoreFront` gains the count (pages.py:181-188). So does the site-day file's `front` block, which holds the numbers the store page shows (siteday.py:14-16).
- The root page's label carries the same M (`promotions_today`, words.py:524-527; pages.py:329-337). Its word follows: "2,340 products on sale today". (After the build it ran past its box at 390 pixels: "3,659 on sale today", section 6.)
- The fold-out's count line (`store_promotions_line`, words.py:530-535) would then show a second count of products: 2,699 against 2,340 at Osher Ad on 8 December. It gains a sentence that joins the two: "Today Osher Ad lists 808 promotions carried by at least half its stores, on 2,699 products. 2,340 of those products are counted above: the ones this page could check." The fold-out's rules say what "could check" means (words.py:208-221; section 4 adds to them).
- The headline is quoted on the method page (pages.py:645-654), in README.md:81, in docs/operations.md and in docs/dbt-layer.md:84. Each takes the new words. Approved designs and plans keep theirs.

**"Last this low".** Today it is the latest tracked day whose day price is at or below today's price (verdict.py:196-199). In a sale that began before today, that day is nearly always the day before. The new rule:
- "This sale" is S7's: when today is on sale and the last tracked day is on sale, the unbroken run of tracked days on sale that ends at the last tracked day, with today (verdict.py:56-60, :177-183). A day not tracked neither breaks the run nor extends it. S6 and S7 then share one meaning of "this sale", so their two lines cannot disagree.
- "Last this low" looks only at the tracked days before this sale's first day. With no such run, it looks at every tracked day, as now.
- A day found: "Last this low before this sale: 27 November, at ₪19.90." None found: "Lowest in the 22 days before this sale." (no "tracked": the owner, after the build; section 6) Today not on sale: the words as now. No tracked day before this sale: nothing is said, and "On sale on 37 of the 37 days before today." stands right under.
- The count in "Lowest in the …" keeps the rule for naming days (`_counted`, words.py:391-394), over the days before this sale.
- Worked out from the live page's own lines, not built: Merci at Shufersal Deal on 8 December says "Last this low: 7 December, at ₪19.90." and "The last sale before this one ended 27 November, at ₪19.90." It would say "Last this low before this sale: 27 November, at ₪19.90."

**When the day's prices arrive.** Measured: the site run starts at 12:33 Israel time (template.yaml:759-761). On each of the 15 days from 24 November to 8 December 2026, the day's file was stored between 12:36:35 and 12:38:53 Israel time (the published files' `Last-Modified`, read on 8 December). A browser may keep a page five minutes more (src/basket/site.py:5). The run's limit is 15 minutes (template.yaml:586).
- The line goes in the header's date line, on every page (`date_line`, words.py:231-234; shell.py:88-96): "Prices of Tuesday 8 December 2026. New prices every day around 12:45." The site check reads the header through the same function (check.py:243-246), so it follows.
- The method page says it in full: the start time, that a run takes a few minutes and 15 at most, and that until it ends a page may still show the day before, under that day's date (the owner, after the build; section 6).
- The time is one constant in `shopper.words`. A test reads the schedule and the limit from template.yaml and holds the constant between the start and the start plus the limit.

**Tests, then a planted bug for each** (tests/test_shop_words.py, tests/test_verdict.py, tests/test_shop_pages.py, tests/test_siteday.py, tests/test_shop_build.py):
- "the headline's noun left as promotions", "the headline without its days", "one product on sale said as many";
- the day count: "a day with promotions unread counted", "today counted", "a day past the 90 counted", "a product's own days in place of the store type's";
- "the root label's noun left as promotions", "the fold-out's count line without M";
- S6: "last this low inside this sale", "this sale cut at a day not tracked", "the days before a sale used with no sale today", "lowest counted over this sale's days", "a line said with no day before this sale";
- "the arrival time outside the run's window", "the date line without the arrival line";
- the golden history's hand-worked values for S6 are worked again by hand (tests/shopper_golden.py): for one, G3 at Sheli on day 120, on sale on the 45 days before it.

**The golden pin's moved names:** every HTML page (the date line is in every header), every `site/site-days/<day>.json` (the new count) and every `day/<day>` line.

## 4. The stricter deal row (q79)

Test 1 below ended with the change in [few-stores.md](few-stores.md); test 2 stands.

**The rule, S9: a sale that is judged.** A promotion that counts today (S3: verdict.py:158-161, :216-225) is judged only when both hold.
1. **Most stores sell the product.** The product's own row is wide today: at least half the store type's stores with a price file list it. That is `Point.wide` (history.py:147), rule B6 (items.py:21-22; basket/rules.py:249-251, `listing * 2 >= with_file`). It is the half the site uses everywhere, and exactly half is enough.
2. **The sale lowers today's price.** Today's price, the counting promotion's lowest price to the agora (verdict.py:223-225), is below today's listed price as shown (`money(point.listed)`, as verdict.py:221 takes it). Equal is not lower. Both are figures as shown, as in every comparison (verdict.py:6-9).

**Where it sits.** In `verdict`, right after a promotion is found to count (verdict.py:223-225) and before "new" (verdict.py:228-229). Two new calls, the first that applies: `few_stores` when test 1 fails, `same_price` when test 2 fails. Each keeps today's price and the promotion, as "new" does, and has no usual price and no saving. S3's filter and the history's query do not change (verdict.py:158-161; history.py:104-115). So no past day price moves, and no usual price moves: a sale at the listed price already gives the listed price as that day's price.

**A row that fails** (as first designed; after the build the owner replaced the plain labels with NO DEAL and its reason: section 6). It keeps its page. Its part shows a plain label in place of DEAL or NO DEAL. The rest stays: the conditions, "Price today", the chart, "Last this low", "How often on sale", the fold-out. The fold-out already gives the fact behind each line: "16 of 44 list it", and the listed price beside the deal price (product.py:168-198).
- `few_stores`: "Sold at some stores only". It echoes the line the site has for a thin promotion, "On sale at some stores only" (words.py:193).
- `same_price`: "On sale, but the sale takes nothing off today's price".
- Under "Elsewhere today", with q77: "Carrefour Market · ₪109.00 · sold at some stores only". As built after section 6, a NO DEAL like any other, its price and any conditions before it: "Carrefour Market · ₪109.00 · NO DEAL".
- Neither is on a store page's list.

**N and M, one rule.** N is the products whose call is deal and that pass the 20-day bar (verdict.py:266-268). A product that fails S9 is never a deal, so N follows with no edit. M is every product with a promotion counting that passes the bar (verdict.py:326-329), and it stays so: a sale that fails S9 is a NO DEAL like any other (the owner, after the build; section 6), in M and never in N. So on the rule's first day only N changes.

**The fold-out's first rule** (words.py:209-210) gains the two tests in shopper words: "… at least half of those stores sell the product, and its sale price is below its price without the sale." (After the build a sale that fails a test is checked, a NO DEAL, section 6, so the two tests moved to the rule for a deal: "It is a deal when at least half of the store type's stores that sent price files today sell the product, its sale price is below its price without the sale, and today's price is at least ₪1.00 below what it usually costs; …")

**The method page's dated note**, in full in "The front page's list", S4 giving its first sentence alone (the owner, after the build; section 6) (pages.py:600-618, :645-654): "From <day>, a sale is a Deal only when at least half the store type's stores with a price file list the product that day and the sale price is below the listed price that day; otherwise it is No deal. Before <day>, N also counted the deals that fail either test, so N before and after that day is not like for like." The day is one constant in the code: the first page day built with the rule.

**The dbt check.** `int_day_prices` already carries `wide`, `listed_shown` and `sale_price` (dbt/models/intermediate/int_day_prices.sql:31-35). In `product_deals`, today's rows (dbt/models/marts/product_deals.sql:16-25) take the two tests from the rule's first day on: a row that fails either is no deal, with no usual price and no saving (section 6). That day is a new var beside the other constants (dbt/dbt_project.yml:28-33), held equal to the code's constant by the test that holds the others (tests/test_dbt_project.py:189-190). `store_type_deals` then gives the new N and M with no edit (dbt/models/marts/store_type_deals.sql:6-7), and the comparisons with the published pages run as they are (dbt/macros/published_differences.sql:6-20). They also guard the date: a wrong first day shows as published days that differ.

**Expected effect on 8 December's numbers.** Worked out from saved copies of that day's pages, not measured by a build.
- The eight lists together published N 5,101 and M 25,131 (the day's site-day file).
- In 400 product pages picked at random there are 402 verdicts. 32 fail test 1: 4 of 85 DEAL and 28 of 317 NO DEAL. None fails test 2. So N would fall by about 5% (2% to 12%), to about 4,900, and M stays where it is (section 6: a sale that fails S9 counts in M); as first designed, M would have fallen by about 8% (6% to 11%), to about 23,100. The sample was not held to the 20-day bar; 6 of its 402 verdicts rest on fewer than 20 days.
- The fall is uneven. Verdicts failing, of those sampled: Carrefour City 16 of 49, Carrefour Market 8 of 51, Osher Ad 7 of 43, Shufersal's four store types 1 of 196, Yochananof 0 of 63.
- At the top of the lists: of 240 rows (each list's top 20 and every 8th after), 36 fail test 1 and 1 fails test 2, the tequila. Carrefour City 13 of 30, Carrefour Market 8 of 30, Osher Ad 8 of 30.
- Why Carrefour's products are listed so thinly is UNVERIFIED. It may be its shelves, or the hand-kept table that sorts its stores into two types.

**Tests, then a planted bug for each** (tests/test_verdict.py, tests/test_shop_words.py, tests/test_product.py, tests/test_shop_build.py, tests/test_dbt_units.py, tests/test_dbt_project.py):
- "a product at fewer than half the stores judged", "exactly half the stores not enough";
- "a sale at the listed price judged", "a sale one agora under the listed price not judged", "the price test on the exact price, not the figure shown";
- "new today said before sold at some stores only", "a product not judged given a usual price";
- "a sale that fails S9 left out of M", "a sale that fails S9 listed" (section 6);
- each reason's words, NO DEAL in every badge and on the yellow label (section 6);
- dbt: "a product at fewer than half the stores counted", "a sale at the listed price counted", "the stricter rule applied before its first day", "the first day not the code's";
- "the method page's note without its day";
- the golden history gains both cases if it lacks them (UNVERIFIED whether it has either): a wide promotion on a product one of Universe's three stores lists, and a promotion at the listed price.

**The golden pin's moved names:** `site/method.html` and the 9 store pages (the fold-out's rule); with the two cases added, the product pages, site-day files and `day/<day>` lines they touch.

## 5. How the four fit together

| | `verdict.py` | `words.py` | `pages.py` | `product.py` | `look.css` | dbt | Golden pin |
|---|---|---|---|---|---|---|---|
| q77 | | badge words | S4's example | `_badge` | likely | | product pages, method, days; every page if the stylesheet moves |
| q78 | S6 | headline, last low, date line, labels | `StoreFront`, lead, method | | | docs' words | every page, site-days |
| q79 | S4, `checked` | two lines, the first rule | S4, the list, the note | | | `product_deals`, a var | method, store pages, new cases |

- Each code change adds tests and planted bugs to `scripts/mutation_check.py`, and moves the golden pin and the counts README states. Two branches that both pin anew are never merged by hand: the later one rebases, runs the full suite expecting only the pin to fail, pins anew, and runs the golden test.
- **q79 first.** The other two speak of its results. q77's badges need its two lines. q78's fold-out sentence and the method page's text name its tests.
- **q78 after q79, in the same working copy.** Both edit S4's neighbours in `verdict.py`, the fold-out's rules and the method page's "The front page's list".
- **q77 in a working copy of its own, beside q79.** It shares no function with it. It rebases onto q79 before merge, to give the two new calls their badges.
- The motion work's third step sits in a working copy of its own and edits the stylesheet and its appendix (docs/site-motion-plan.md:173; the branch itself was not read). Whichever of it and q77 merges second rebases and pins anew.
- Two working copies save writing time, not suite time: a full suite runs one at a time on the build machine. CI runs the suite on every push of any branch (.github/workflows/ci.yml:3-5).
- **q76** needs none of the three. The shelf check can run on any afternoon. A tag on a thinly listed product reads differently before and after q79, so the sheet keeps the part's line as shown that day. The sessions wait for q77 to q79 to be live.
- **Deploys:** each when ready. q78 and q79 are best on one morning: the headline then changes its word, its basis and its counting once, under one dated note.

## 6. Decided on 8 December 2026

The ruling below on a product that fewer than half the stores sell was taken back on 28 December 2026 ([few-stores.md](few-stores.md)).

The owner answered questions 1, 2, 4 and 6 as recommended. Questions 3 and 5 were decided as recommended and the owner told, with no objection.

1. **q79: does a product that fails S9 lose its verdict on its own page, or only its place in the list and the counts?** Recommended: it loses the verdict, as designed above. One rule then holds for the page, the list, N and M, and the site never says DEAL on a page for a product its list leaves out. The cost: about a third of Carrefour City's sampled verdicts become "Sold at some stores only".
2. **q76: does the tally go on the site?** Recommended: this document and the README first; one dated sentence on the record page once a first result exists, with the method page's "Every number here is derived from those files" (pages.py:431-433) changed to except it.
3. **q78: is "this sale" S7's run of days on sale, or the judged promotion's own start date in the chain's file?** Recommended: S7's run, as designed. The start date would call a promotion issued again a new sale, and then "Last this low before this sale" could name a day inside what "The last sale before this one ended …" calls this sale.
4. **q78: the headline's noun.** Recommended: "products on sale". It is what a shopper would say. It counts the products the page could check, which is fewer than every product on sale; the fold-out's new sentence says so. The exact wording, "of the 2,340 products on sale that could be checked", is not a headline.
5. **q79: is the rule switched on by the deploy, or by a date the code tests?** Recommended: by the deploy. The code then holds one rule, and the golden history can exercise it (its days are January to April 2026: tests/test_golden_90.py:1-3). The first day is a constant that the method note and the dbt var read. If the deploy moves, the constant moves first.
6. **q77: does a badge name the conditions of its price?** Recommended: yes, as designed. Without them the row sets a club price beside an open one.

**Ruled by the owner after the build, on 8 December 2026,** on the reviews' questions:

- The line with no day found drops "tracked": "Lowest in the 22 days before this sale." A page then shows one number called "days tracked", as docs/site-look.md's word rules ask.
- The method page gives the dated note in full once, under "The front page's list"; S4 keeps its first sentence.
- The method page says that until the run ends a page may still show the day before: while the pages upload, some are new and some are not.
- A headline resting on 0 days of prices (a store type whose promotions went unread on all 90 days before today) stays as built.
- After reading the built pages (8 December 2026, evening), the owner replaced question 1's answer and section 4's two plain labels: a sale that fails S9 shows NO DEAL, with its reason under it, "Only 20 of 74 Carrefour City stores sell it." when fewer than half the stores list the product, "The sale price is no lower than the regular price." when the sale does not lower today's price. It is a NO DEAL like any other: it counts in M and never in N, wherever a NO DEAL shows (the product page, the badges, the counts). On the rule's first day only N changes, which the dated note says.
- The front page's label for a store says "3,659 on sale today": "products on sale today" ran past the label's box at 390 pixels.

**Ruled by the owner on 9 December 2026,** on q77's review after its rebase onto sections 3 and 4:

- A sale that fails S9's second test keeps its sale price and its conditions as today's price, in its badge as in its part, as built, even where the shelf's listed price is the same or lower ("2 for ₪20" shown as ₪10.00 beside a listed ₪9.90); the part's reason says the sale is no lower.
- The badge row as built, read at 390 pixels on 3 December's prices: the name and verdict on the first line, the conditions and the price under them.
- A weighed product's price says "a kilogram" only where a promotion is judged (`_per`, words.py), so a badge and a part with no sale judged show a kilogram's price bare. Queued as its own change.

Suggested, and built only on the owner's word: a notice from the script on a page whose date is before today ("These are yesterday's prices"); the badge row in the store types' fixed order.

## 7. Cost and dependencies

No new dependency in any of the four. No new AWS resource and no new request: every page is already uploaded every morning.

| Change | A month | How |
|---|---|---|
| q76 | $0 | The owner's time. |
| q77 | under $0.01 | Worked out: a price on about 2.9 badges a page (1,178 parts with a price on 400 sampled pages), some 50 bytes each, on about 25,700 product pages (a count of 8 December's browse pages, not counted again here): about 4 MB a day before compression, in the 30 days of old versions the site bucket keeps. The storage rate is UNVERIFIED; under $1 a GB a month it stays under $0.15. |
| q78 | under $0.01 | About 40 bytes on every page, by the same sum. |
| q79 | $0 | The same pages with other lines. The dbt layer runs on the owner's machine. |
