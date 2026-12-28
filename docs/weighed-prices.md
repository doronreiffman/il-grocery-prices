# A kilogram's price says so (q81)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships, the owner's read of built pages before merge.

**Status:** approved by the owner on 9 December 2026, with the answers to its questions (decisions 7 to 9; section 8); its plan [weighed-prices-plan.md](weighed-prices-plan.md); built on 9 December 2026 and deployed on 10 December 2026 (the code of 7667db2). Sections 1 to 3 rest on the owner's decisions of 9 December. The calls this document adds are listed in section 8, and the owner can overturn any. It changes one sentence of [site-look.md](site-look.md) ("The label", line 162: when "a kilogram" follows the price) and the rule behind those words in [honest-verdicts.md](honest-verdicts.md), section 2. No price, verdict, count or forecast changes.

## Why

A product sold by weight is priced by the kilogram. The site says "a kilogram" after such a price only on a day it judges a promotion on the product. The words are read from the promotion judged (`_per`, words.py:435-437), whose own link says whether it is weighed (deals.py:147). With no promotion judged, a kilogram's price stands bare and reads as the price of a pack.

- The owner's read of a build of 3 December 2026, product 7290000534718 (not built again for this document): the badge "Rami Levy · ₪110.00 · on sale at some stores only" beside "Shufersal Sheli · ₪73.33 a kilogram · …".
- Read for this document on a build of the 23 November day, the same page: "Price today" bare at four store types (₪106.00, ₪106.00, ₪110.00, ₪111.00) and with "a kilogram" at three (₪83.33, ₪100.00, ₪83.33).
- honest-verdicts.md:220 records the fault and queues this change.

The chains state the fact and the site drops it. A price file's `<Item>` carries `<bIsWeighted>`, 0 or 1. The parser keeps seven fields and not that one (pricefile.py:35-43, :91-99), so neither the prices table (extract.py:52-56) nor the items table (items.py:103-106) holds it. The size the site keeps cannot stand in: "קילוגרם" reads as 1,000 of the kind "gml" (units.py:37), the same as a 1 kg pack.

## Decided by the owner on 9 December 2026

1. Fix it: every price of a product sold by weight says "a kilogram".
2. A store type's product counts as weighed when most of that store type's stores listing it mark it `bIsWeighted` 1. "Most" is more than half: an exact half stays not weighed. The rule labels every product that is really weighed and holds back only on a real split.
3. Per store type, not per product: each part and each badge follows its own store type's stores.
4. Everywhere a price is written: "Price today", the badges, the store pages' lists, the fold-out's listed price. The chart's axis stays plain numbers; today's price at the line's end says "a kilogram".
5. A judged promotion keeps reading weight from its own link (`per`, deals.py:147), as now. The deal price and "When you buy 0.3 kilograms" are worked out from it.
6. `bIsWeighted` alone is read, never `UnitQty` or `UnitOfMeasure`.
7. Today's prices only. Every price of today says "a kilogram"; earlier prices ("Last this low: … at ₪9.90", "The last sale ended … at ₪9.90", the chart table's Lowest and Highest) stay bare, since the label above them says the unit.
8. An alert. The morning counts each store type's weighed products and raises one alert when a count falls to none after a day with some, or to under half the latest earlier count (W6; the half since q83, December 2026).
9. The size line under the barcode ("Barcode … · 1000 g/ml") stays as it is.

## Measured on the price files of 3 December 2026

The figures are the measurement's reports', read for this document and not run again. The measurement read every `<Item>` of the day's full price files at the five chains: 5,140,255 rows, each saying 0 or 1, none without the field.

| Question | Found |
|---|---|
| Weighed (store type, product) pairs | 9,853 of 130,914 |
| Stores of one store type disagreeing | 1 pair: Rami Levy 7290002453802, a 1 kg kebab pack, 1 of 37 stores says weighed. No pair at an exact half |
| A store listing one product under two codes with two marks | none |
| Barcodes weighed at one chain and not at another | 36, never inside one chain. By a read of their names: 13 are one barcode on different products (7290000000091 is a delivery fee at Rami Levy, a red pepper at Shufersal, a drone at Yochananof); 23 are the same produce sold by the bag at one chain and by weight at others |
| Price rows against the day's promotions | 46,561 (store type, product) pairs compared, 0 disagree; 2,795 weighed on both sides |
| Product pages with a product weighed at one store type or more | 1,707 of 25,562; 1,117 of them with no promotion priced by the kilogram that day, so bare today |

**Is a weighed price a kilogram's?** The files say so in part, and the rest is this site's reading.

- `Quantity` is 1.00 on 172,625 of the 172,626 weighed rows the report lists, and `UnitOfMeasurePrice` equals `ItemPrice` on every one. So the price is for one of the row's unit.
- Shufersal and Yochananof name a kilogram on every weighed row (112,059 and 12,064), Rami Levy on 28,901 of 28,928, Carrefour on 6,725 of 7,470.
- Osher Ad names "יחידות" (units) on 12,000 of its 12,105 weighed rows. Some Carrefour stores name ליטר (622 rows), מטרים (46), or no unit beside "100 גרם" (57) or "לא ידוע" (20).
- Each chain's weighed prices were set against the other chains' kilogram prices for the same barcode. The medians of the groups with 100 products or more run from 0.92 to 1.07: Shufersal 1.07 over 1,141 products, Rami Levy 0.98 over 353, Osher Ad's "units" 0.94 over 283, Yochananof 0.92 over 240, Carrefour's kilogram rows 1.04 over 175.
- Carrefour's weighed rows under another unit were then set against the same barcode's kilogram-labelled weighed rows at other Carrefour stores (the median of those): under ליטר 621 of 622 rows had such a row, median ratio 1.00, 474 within 5%; under לא ידוע 77 of 77, 1.00, 76 within 5%; under מטרים 46 of 46, 1.00, 37 within 5%. They are a kilogram's prices sold under a wrong label.
- So at Osher Ad and at Carrefour, "a kilogram" is inferred from prices, not stated in the files. 551 of the 1,707 pages rest on it at one store type or more. The method page says so (section 3).

## Goals

- Every price of today that a part writes for a weighed product says "a kilogram", with or without a promotion: "Price today", the badge, the store page's cell, the fold-out's listed price, the chart's end, its table's Today cell and its text alternative's today. Earlier prices stay bare (decision 7).
- A chain that stops marking its weighed products is noticed the same morning (decision 8).
- One rule, read from one field, the same at every chain.
- A page never loses the words it has today.
- No price, verdict, headline count or forecast moves.

## Non-goals

- Loose produce under the chains' internal codes stays off the site ([shopper-site.md](shopper-site.md), P1; pages.py:447). Most weighed rows are such codes at Carrefour (47,465 of 57,609), Yochananof (20,438 of 32,502) and Rami Levy (11,717 of 40,660).
- One barcode naming different products at different chains is its own item (q82). This rule only keeps such a page from giving one chain's unit to another.
- No past day is written again: not the prices tables, the items tables, the covered registry (history.py:77-79) or a published file.
- Prices per 100 grams, per unit, or compared across sizes.
- The basket page. Whether any of its 32 items is weighed was not checked (UNVERIFIED).
- A part with no row today ("Not sold at … today") gains nothing: it has no mark to read (W5).
- The size line under the barcode stays as it is (decision 9).
- The mark is not carried through the 90 days of history (section 4).

## Anti-goals (a failure even if everything else works)

- A packaged product labelled "a kilogram": a 1 kg pack, or the kebab pack one store of 37 marks.
- A unit read from `UnitQty` or `UnitOfMeasure`, or guessed from a name or a price.
- One store type's unit on another store type's part.
- A part that says "a kilogram" today and stops saying it.
- A morning stopped because a table was written before the new column.

## 1. The rule

- **W1 A row's mark.** A price row says weighed when its `<bIsWeighted>` is exactly "1", as the promotion side reads its own (deals.py:147). "0" says not weighed. Anything else, a missing element among them, says nothing. No other field is read for this.
- **W2 A store's say.** A store says once. It marks the product weighed when every row of its that counts for the product says weighed. A store can have two such rows: the same digits under two codes (rules.py:19-22). The rows that count are the rows the listed price is worked from: `column_rows` (items.py:191-201), which holds included stores, kept sub-chains, a price above ₪0.01 and GS1 codes.
- **W3 A store type's product.** Weighed when the stores marking it, doubled, are more than the stores listing it (`listing`, rules.py:81). Exactly half is not weighed. A store whose rows say nothing still counts among those listing. This differs from the site's other halves on purpose: there, exactly half is enough (`covers`, rules.py:249-251).
- **W4 A part by the kilogram.** A product page's part, its badge and its row in a store's list are by the kilogram when the store type's product is weighed today (W3), or the promotion judged today is priced by the kilogram (its `per`, decision 5). The second half is today's rule, kept so that no label is lost. On 3 December the two never disagreed.
- **W5 Today only.** The mark is today's row's. No earlier day's mark labels today's price.
- **W6 A chain that stops marking.** Each morning gives each store type's count of weighed products (W3) in the site run's summary line. The count is compared with that of the latest earlier day with a record and a count. When it is under half of it, none after one or more included, the run raises one alert, as its other alerts are raised; exactly half raises none. It comes on the day of the fall: the next morning at the low level is compared with the low count and raises nothing, unless the count falls under half again. A count that drifts down without halving from one day to the next raises nothing until it reaches none. From 11 to 27 December 2026 (nine store types, 142 day-to-day steps) no count fell under half; the largest fall was Rami Levy's 13.9%, 1,645 to 1,416 on 19 December, a morning with files from 58 of its 98 stores. Where the count is kept and how the earlier day's is read are the builder's; the prices report gains no key (section 4).

## 2. Where the flag is carried

| Step | Where | Change |
|---|---|---|
| Parser | `Item`, pricefile.py:35-43; `_parse`, :91-99 | `Item` gains the field's text, read as the other fields are (`field_text`, :104-111): "" when missing |
| Prices table | extract.py:52-57 (`COLUMNS`, `NULLABLE`), :69-83 (`Row`), :162-165 (`_row`), :179-181 (`_write_csv`) | A last column `weighed BOOLEAN`: true for "1", false for "0", NULL otherwise (W1). The CSV already writes true, false and "" (extract.py:184-194), and a nullable column reads "" as NULL (:209-214) |
| The day's view | `open_day`, rules.py:131-144 | Reads each table by column name; a table written before the column gives NULL (section 4) |
| Items table | items.py:103-107 (`COLUMNS`), :274-296 (`_rows`), :343-345 | One more figure per (store type, product), worked over `column_rows` beside the name (`_names`, items.py:204-211), by W2 and W3. A last column `weighed BOOLEAN`, true or false |
| History | the view, history.py:266-271 | It never reads the mark. It names the columns it reads in place of `i.*` (history.py:268), so old and new tables read in any order (section 4). `Point` is unchanged |
| Verdict | `Verdict`, verdict.py:142-154; `_unknown_today`, :232-235; `_judged`, :238-250 | `Verdict` gains today's mark, from a map of (store type, product) to the mark read from today's items tables; false with no row today |
| Words | `_per`, words.py:435-437 | Reads W4 |

Unchanged: the promotions table and its `weighed` (promos.py:106, :260); a struct's `per` (items.py:250); the site-day file's `per`, which stays the judged promotion's (siteday.py:134); the forecasts; `search.js`, which names none of `.now`, `.cost`, `.price` or "kilogram" (searched).

## 3. What each page shows

| Place | Today | After |
|---|---|---|
| "Price today" on a part's label (product.py:222-232; words.py:561-566) | "a kilogram" only beside a judged kilogram promotion | By W4: "Price today: ₪69.90 a kilogram" with no sale too. The markup is there: the unit in `<small>` (product.py:231) |
| A badge under "Elsewhere today" (product.py:282-301; words.py:464-471) | the same | By W4: "Rami Levy · ₪110.00 a kilogram · on sale at some stores only". The markup is there (product.py:293-295) |
| The verdict and its reason: "DEAL · ₪19.90 off a kilogram", "Usually ₪69.90 a kilogram, …" (words.py:440-447, :488-504) | by the judged promotion | By W4. A verdict always has a judged promotion, so these change only where the two sides disagree |
| A store page's list cells (pages.py:292-293) and its story | the same | By W4 |
| The fold-out's listed price (product.py:202; words.py:297-299) | bare | "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files". On a hole, the median from too few files says it too (product.py:205) |
| The fold-out's stores' range, under that line (product.py:200) | bare | Bare: the line above it carries the unit |
| The fold-out's promotions: "Deal price ₪50.00 per kilogram" (product.py:184; words.py:302-304) | the promotion's own | Unchanged (decision 5) |
| The chart's axis (chart.py:180-182, :239) | plain | Plain (decision 4) |
| Today's price at the line's end (chart.py:278-280) | bare | The price, then "a kilogram" in small print |
| The chart table's Today cell (chart.py:290-293) | bare | By W4: "a kilogram" in small print (decision 7) |
| The chart's "usually ₪8.90" (chart.py:252) and its table's Lowest and Highest cells (chart.py:290-293) | bare | Bare (decision 7) |
| The chart's text alternative (words.py:330-338) | bare | "… today ₪69.90 a kilogram." It says what the drawing says |
| "Last this low: 12 October, at ₪9.90." and "The last sale ended 12 October, at ₪9.90." (words.py:539, :552-553) | bare, also beside a kilogram's deal | Bare (decision 7) |
| The method page | P4 and S3 name the weighed deal price (pages.py:469-473, :625) | Gains the rule, below |
| Search, browse, the front page, the record page, the basket page | | Unchanged |

**The method page's sentence**, in P2's neighbourhood (pages.py:451-459): "A product is sold by weight at a column when more than half the column's stores listing it that day mark it weighed in their price files (bIsWeighted 1); exactly half is not enough. Its prices there are then a kilogram's and say so. The mark alone is read, never the unit beside it. Shufersal's, Rami Levy's and Yochananof's files name a kilogram on such rows. Osher Ad's name a unit and some Carrefour stores' a litre or a metre: there, that the price is a kilogram's is this site's reading, checked against the other chains' kilogram prices on 3 December 2026."

**The look.** No new element on the label or the badge: both already draw the unit ([site-look.md](site-look.md), lines 162 and 182; `.price small` and `nav .cost strong small`, look.css:142, :198), and the owner read a kilogram's price in the badge row at 390 pixels (honest-verdicts.md:219). The one new drawing is the chart's end. Line 162's "when the promotion judged today prices it by the kilogram" becomes "when the product is sold by weight there".

## 4. What the code imposes

**Tables with and without the column.** Each run overwrites its day's tables and no earlier day is written again (extract.py:23-24; items.py:63). So the site run reads items tables of both layouts for 90 days, and the dbt layer reads both for as long as its folder holds old days. No reader says `union_by_name` today (searched in `src/`, `dbt/`, `scripts/` and `tests/`: none). Tried for this document on 9 December 2026 with DuckDB 1.5.6, the version pinned for the build machine and for Lambda (requirements-dev.txt:25; layer/requirements.txt:1), on small Parquet files with and without a column `weighed`:

- A list or a glob read takes its columns from its first file. A later file's extra column is dropped without a word, and a query naming it fails ("Referenced column … not found").
- With the new file first, the read fails on a later old file ("schema mismatch in glob"), but only when the query reads that column or `*`. A query naming other columns reads both.
- With `union_by_name = true` the column is NULL from a file without it, in either order.
- With `union_by_name = true` and no file holding the column, a query naming it still fails.
- `SELECT *` from an old file `UNION ALL` a new one fails on the column count. `UNION ALL BY NAME` gives NULL for the old one.
- Columns are matched by name, not place.

What follows:

- **The history's read** (history.py:266-271) lists its tables earliest day first (history.py:317) and reads `i.*` (history.py:268). An old table first and a new one after reads, the new column dropped; a new table before an old one fails on `*` (checked again on 9 December 2026, DuckDB 1.5.6). That order comes only from a past day extracted again on new code, but the read must not rest on it: it names the columns it uses, never the mark, and needs no `union_by_name`. Today's mark comes from today's items tables alone (section 2), so the 90 days of history and the site run's hottest loop (history.py:248-251) carry nothing new. The site run's time is the reason: its growth, measured on 30 November 2026, projects about 730 to 820 s at 91 days on today's code, against a bar of 750 s.
- **The day's view** (`open_day`, rules.py:140-143) joins the chains' tables by place. The basket's build opens all five (basket/build.py:109). A day whose five tables differ in layout would stop it. That happens when one chain's day is extracted again by newer code, as Rami Levy's items tables of 1 to 22 November were written again (dbt/dbt_project.yml:58-60; that their prices tables were extracted again with them, as shopper/extract.py:127 extracts the prices first, is UNVERIFIED), or when a deploy lands among the five 12:03 extractions (template.yaml:714-750). So `open_day` reads by name and gives NULL where a table has no flag.
- A chain's three tables of a day come from one run (shopper/extract.py:127, :147), so the morning's items step never meets an old prices table. `open_day` gives the column all the same, for a test or a script that does.
- **The dbt sources** (dbt/models/sources.yml:12, :28) are globs with no `union_by_name`, and the staging models name their columns (stg_prices.sql:2-11; stg_items.sql:2-14). Left as they are, they read old and new files alike and never see the flag. dbt-layer.md:65, "every file's column names and types are the same", stops being true, as its trap 7 foresaw (dbt-layer.md:334).
- `scripts/time_site_run.py` writes its synthetic items tables from `shopper.items.COLUMNS` (:64, :170): it gives the new column a value.
- **The prices report gains no key.** It is read back with `ExtractReport(**…)` (basket/build.py:136), so an older commit running a day again would stop on a key it does not know.

**The deploy's hour, and a published day.** Every forecast row names its code (forecast.py:100; basket/record.py:168-171). A published day run again on new code stops with ForecastsDiffer and nothing goes up (freeze.py:71, :178-182; basket/handler.py:178). So the words reach the site with the first day whose 12:03 extraction and 12:33 run (template.yaml:759) both ran the new code. A deploy between the two is safe by the rules above: every flag reads as not known and the pages come out as today's. Nothing switches on a date and no number changes meaning, so there is no dated note and no first-day constant, unlike S9's (verdict.py:129).

**Lambda.** The function had 3,008 MB when this was written, 4,096 MB since 15 December 2026, DuckDB 1,200 MB of it, and 900 s (template.yaml:615, :617, :641).

- The extraction holds one file's items at a time (pricefile.py:46-48): one more short string an item. The rows' temporary CSV grows by a quoted "true" or "false" a row. Worked out, not measured: under 20 MB more for Shufersal's 2.3 million rows, of a `/tmp` of 10,240 MB ([operations.md](operations.md), "Sizing").
- The items step gains one grouping over `column_rows`. That step once ran out of DuckDB's memory at Lambda's thread count after passing on the build machine (rules.py:205-208; operations.md, "Sizing"). So the new query is run on Shufersal's day at 1 and at 2 threads with 1,200 MB before it ships.
- The site run reads today's items tables once more for the mark, and the history's read names its columns: their cost is measured with `scripts/time_site_run.py` and the first morning's step lines.

**The golden history has no weighed price row.** Its price files write six fields an item and no `<bIsWeighted>` or `UnitOfMeasure` (tests/shopper_golden.py:446-455). G4, its "weighed" product, is weighed only on its promotion's link (tests/shopper_golden.py:28-31, :301), so its pages say "a kilogram" on its sale's days alone (day 85: tests/test_golden_90.py:177-190). The golden gains the field on every item, with no new product, so no worked forecast moves:

- G4 says 1 at both Rami Levy stores. On day 120, with no sale: "Price today: ₪69.90 a kilogram", the same in its badge, its fold-out and at its chart's end.
- U6, a 1 kg pack, says 1 at store 81 alone: 1 of 3, not weighed. This is the kebab pack's case.
- G5 at Deal says 1 at store 21 alone: 1 of 2, an exact half, not weighed.
- Every other item says 0. U2 and U7, 1 kg packs, stay bare: the anti-goal, held by the golden.

**The page line.** Every product page stays under 45,000 bytes (store-first.md:87; tests/test_golden_90.py:697-705); the site check's limit is 60,000 (product.py:120). Worked out from the markup, not measured: about 150 bytes a weighed part (product.py:231, :294; the chart's new text), so at most about 1,350 on a page weighed at all nine store types. The last largest page on record is 33,120 bytes, on a build of the 26 November day (site-motion.md:336). Today's largest is UNVERIFIED: the builder measures the largest page with a weighed part on a real build.

**The chart's today column** is 64 pixels wide (look.css:157; site-look.md:244). Today's price is set at 15 pixels (look.css:172), bold (look.css:175), with "today" 14 pixels under it (chart.py:110, :280). Whether "a kilogram" fits there at 320 and 390 pixels is UNVERIFIED. The drawing is the builder's, inside site-look.md, and the owner reads it at phone width before merge. An edit to `look.css` is also an edit to its copy in site-look.md's appendix (honest-verdicts.md:90).

**How a size is picked, against this rule.**

| | The size (`chain_sizes`, rules.py:227-246) | Weighed (W2, W3) |
|---|---|---|
| Counts | rows: a store listing the product under two codes counts twice | stores: one say a store, as the listed price takes one price a store (rules.py:186-192) |
| Who votes | only rows stating a readable size | every store listing it; one that says nothing counts against |
| Wins | the size with the most rows, though fewer than half | more than half |
| A tie | the smaller amount | not weighed |
| Over | the store type's rows at the shopper site (items.py:344) | the same rows |

A size is one of many values, so the commonest is the best there is. The mark is yes or no, and a wrong yes is the anti-goal, so yes needs most of the stores.

## 5. Tests, then a planted bug for each

Tests first, in tests/test_pricefile.py, test_extract.py, test_rules.py, test_items.py, test_history.py, test_verdict.py, test_shop_words.py, test_product.py, test_chart.py, test_shop_pages.py and test_golden_90.py. Then a planted bug for each in `scripts/mutation_check.py`:

- **W1:** "the weighed mark not read from a price file", in both layouts; "any mark but 0 read as weighed"; "a missing mark read as not weighed" (it is NULL); "a row's mark lost when its code repeats" (the last row wins, extract.py:144-159).
- **Never the unit:** a row of "יחידות" marked 1 is weighed, and a row of 1 "קילוגרם" marked 0 is not: "a kilogram's unit read as weighed".
- **W2:** "a store's two rows counted as two stores"; "a store split between its rows counted as weighed"; "a placeholder row's mark counted"; "a left-out store's mark counted".
- **W3:** "exactly half the stores enough"; "any one store enough"; "every store needed"; "a store with no mark left out of the count".
- **Per store type** (decision 3): "the chain's mark given to each of its store types", on one barcode weighed at Sheli and not at Deal; "one store type's mark given to the whole page".
- **W4:** "a weighed product with no sale left bare", for each call with a price today (no sale, on sale at some stores, new, no history, sale prices mostly unknown, and the verdicts); "a judged kilogram promotion left bare when the rows say nothing"; "every price called a kilogram's".
- **W5:** "an earlier day's mark used today".
- **Old tables:** "the history's read takes every column" (a new table read before an old one); "a day's five tables joined by place"; "today's mark read from an earlier day's table".
- **W6:** "a store type's weighed count left out of the summary"; "no alert when a count falls to none"; "an alert when the day before's count was none too"; since q83, "no alert when a count falls to under half"; "exactly half taken for under half"; "half an odd count rounded down"; "the low level said again the second morning"; "a store type under half said to mark none"; "a store type under half left out of the line".
- **The pages:** "the fold-out's listed price without its kilogram"; "the chart table's Today cell without its kilogram"; "an earlier price called a kilogram's" (decision 7); "a hole's median without its kilogram"; "the chart's end price without its kilogram"; "a kilogram on the chart's axis"; "the chart's text without its kilogram"; "the method page without the weighed rule".
- **Already planted, kept:** "a weighed badge's price without its kilogram" (honest-verdicts.md:95); "a weighed row's prices without a kilogram", "a kilogram's price without its unit" and "the price line without a kilogram" (scripts/mutation_check.py:3489, :3595, :3625). "A weighed saving without its kilogram" (:3611) is planted on `_per`'s present line and follows the new one.
- **The golden:** the values worked in section 4, and that no forecast, score or site-day line moves.
- **Size:** the largest golden page stays under the 45,000-byte line.

Every test that builds an `Item`, a `Row`, a `Point`, a `Verdict` or a table by hand follows the new field (tests/test_extract.py:29, :256, for one).

## 6. The golden pin's moved names

tests/golden/golden-90.sha256 has 623 lines. Pinned anew as tests/test_golden_90.py:13-16 says, the reason in the commit.

- **Move:** `site/p/<G4>.html`; `site/method.html`; all 91 `day/<day>` lines, since each day writes the method page and G4's page.
- **If `look.css` changes:** `site/assets/look.<hash>.css` under a new name, and then every HTML page.
- **If W6's count is written into a file the golden pins** (a record or a site-day file), those lines move too; the builder names them in the commit.
- **Must not move:** the 92 forecasts lines, the 77 scores lines, the 77 scoring summaries, the 91 site-day files, the 91 basket day files, the search files and `site/search.js`. One of these moving means the change touched what it must not.

## 7. The dbt check

One data test, across the two tables, beside the one that works the listed price again (dbt/tests/across/listed_price_is_the_median_of_the_prices_table.sql): the items table's `weighed` equals W2 and W3 worked again from the prices table's rows that count. Like that test, it runs at the chains of one store type (its lines 1-5): Rami Levy, Osher Ad and Yochananof. It reads only rows whose flag is not NULL, so it starts by itself on the first day whose tables carry the column and needs no date.

- The prices and items sources gain `union_by_name = true` (dbt/models/sources.yml:12, :28). `stg_prices` and `stg_items` gain the column.
- A trap: a folder in which no file has the column stops any model naming it (section 4). Whether dbt's unit tests, which CI runs with no tables (dbt-layer.md:328), read a source's columns from its files is UNVERIFIED. The builder checks it first. If they do, the test reads the flag through a model of its own and the staging models stay as they are.
- The golden's dbt build runs the test on Rami Levy's G4. A bad row, an items row with its flag turned, makes it fail (tests/test_dbt_golden.py:22). Planted bugs: "exactly half the stores enough (dbt)", "a store counted once a row (dbt)".
- dbt-layer.md:65 is corrected: the layouts are two, by day.

## 8. Calls made in this design, and questions for the owner

**Calls**, each the owner's to overturn:

1. W4's second half: a judged kilogram promotion still labels its part when the price rows do not. No label is lost; none differed on 3 December.
2. W2: one say a store; a store split between its rows, or saying nothing, is not a yes and still counts among those listing.
3. The prices table keeps three states (yes, no, not said); the items table two.
4. A hole's median says "a kilogram" too: the few files that give the price give the mark.
5. The chart's text alternative says it. The axis and "usually" stay plain.
6. The site-day file's `per` stays the judged promotion's (siteday.py:134). Where the rows and the promotion differ, the page would say "a kilogram" and the file "unit". None was measured.
7. The dbt layer carries the flag, for one test.
8. The golden gains marks only, no product.
9. The mark comes from today's items tables, not through the 90 days of history (section 4: the site run's time).
10. A part not sold today stays bare (question 2's recommendation, not asked separately).

**Questions**, answered by the owner on 9 December 2026 (decisions 7 to 9), kept as asked:

1. **Earlier prices in a part's sentences and in the chart's table.** "Last this low: 12 October, at ₪9.90.", "The last sale ended …, at ₪9.90.", and the Lowest, Highest and Today cells are bare today, even beside a kilogram's deal. Recommended: leave them bare. The label above them and the chart's end say the unit, and three more "a kilogram" in a part is noise. The other reading of decision 4 labels all of them: about 60 bytes more a part, and the table's cells must be drawn again. **Answered:** earlier prices bare; the table's Today cell, a price of today, says it (decision 7).
2. **A part not sold today** has a chart and "The last sale ended …" with no mark to read. Recommended: bare, as now. Later it can take the mark of the last day listed, with no new table: each day's items table keeps its own. **Not asked separately:** bare (call 10).
3. **The size line.** A weighed product's page says "Barcode … · 1000 g/ml" (product.py:332-337; units.py:37), which reads as a pack. Suggested, built only on the owner's word: no size line when every store type listing the product weighs it. **Answered:** as it is (decision 9).
4. **A chain that drops or respells the field** would turn every kilogram's price bare without a word. Suggested, built only on the owner's word: each store type's count of weighed products in the morning's summary line, and an alert when a count falls to none after a day with some. **Answered:** yes (decision 8, W6).

## 9. Cost and dependencies

No new dependency, AWS resource or request. Every page already goes up every morning.

| Part | A month | How |
|---|---|---|
| Lambda | under $0.02 | Worked out, on a guess of 10 s more a day across the six runs at 3,008 MB: about 880 GB-seconds, at $0.0000166667 a GB-second (shopper-site.md:165). Measured at the first morning's runs |
| S3, the pages | under $0.01 | Worked out: about 150 bytes on each of 9,853 parts, about 1.5 MB a day before compression, in the 30 days of old versions the site bucket keeps: about 45 MB at $0.025 a GB-month (shopper-site.md:165) |
| S3, the tables | about $0 | One boolean column, nearly all one value. Its bytes are UNVERIFIED |
| The dbt layer | $0 | It runs on the owner's machine |

## 10. Left to the builder

- Where W2 and W3's query lives (beside `_names` in `shopper.items`, or in `basket.rules`), and how `open_day` finds out that a table has no flag.
- Where W6's count is kept, and how the day before's is read.
- Whether `Verdict` holds the row's mark or W4's answer.
- The chart's end: where "a kilogram" stands in the 64-pixel column, measured at 320 and 390 pixels in both themes.
- The measures of section 4: the items step at 1 and 2 threads under 1,200 MB; the site run's pass before and after; the largest page with a weighed part.
- The basket's 32 barcodes against the first day's flags.
- The count of planted bugs, the minutes they add to the weekly run, and the README's counts.
- The documents that state the old rule: site-look.md:162, `shopper.words`' and `shopper.product`'s own notes, and operations.md where it lists a table's columns. honest-verdicts.md:220 is history and stays.
