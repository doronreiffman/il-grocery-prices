# Deal or No Deal? Israeli supermarket promotions, checked against each product's price history

[![CI](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/ci.yml/badge.svg)](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/ci.yml) [![Mutation check](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/mutations.yml/badge.svg)](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/mutations.yml) ![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white) ![DuckDB](https://img.shields.io/badge/DuckDB-Parquet-FFF000?logo=duckdb&logoColor=black) ![AWS SAM](https://img.shields.io/badge/AWS%20SAM-Lambda%20%C2%B7%20S3%20%C2%B7%20CloudFront-232F3E)

https://github.com/user-attachments/assets/6365dc55-9e70-45ab-9bac-217c786e39fe

A shopper sees a promotion in an Israeli supermarket and wants to know: is it actually a deal? This site answers for the store they are in, by checking today's price against what the product usually costs there. The prices come from the files the chains must publish by law, collected every morning on AWS.

**Live site:** [d153udx05irk2f.cloudfront.net](https://d153udx05irk2f.cloudfront.net) · **Design notes:** [docs/](docs/README.md) · **Code:** [the collector](src/collector/), [the site](src/shopper/), [the basket](src/basket/), [the tests](tests/), the AWS templates ([functions and archive](template.yaml), [site](site-template.yaml)) · **Run it yourself:** [docs/operations.md](docs/operations.md)

**Stack:** Python 3.13 · AWS SAM (Lambda, EventBridge Scheduler, S3 Object Lock, SNS, CloudWatch Logs) · DuckDB and Parquet · dbt (DuckDB adapter) · S3 + CloudFront for the site · healthchecks.io · GitHub Actions

Built by Doron Reiffman ([LinkedIn](https://www.linkedin.com/in/doronreiffman)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/deal-page-dark.png">
  <img alt="A product page at desktop width. The product's label at Osher Ad reads DEAL · ₪1.10 off, usually ₪5.00, sales included (90 days tracked), with today's price, ₪3.90, beside its barcode. Under it, a step chart of the price paid each day from 20 January: ₪5.00, with four week-long sales drawn as green drops to ₪3.90 and today's drop at the end. Then the lowest, highest and today's prices, last this low on 5 April, and on sale on 28 of the 90 days before today. At the side, the same product's deal at six other store formats." src="docs/img/deal-page-light.png">
</picture>

*The screenshot does not reflect current data.*

## At a glance

| | |
|---|---|
| Chains | 5 (Shufersal, Rami Levy, Osher Ad, Carrefour, Yochananof), on three portals |
| Every morning | 19 collection runs from 06:30 to 11:18 and a check at 11:48, then 6 basket runs at 12:03 and 12:33 (Israel time) |
| Through the day | 27 update-file polls from 12:20 to 23:50 for four of the chains, on a switch of their own |
| Price rows read | 5,140,268 on 2 November 2026 |
| Basket | 32 products, matched by barcode |
| Shopper site | a page per product at 9 store formats, about 24,000 products on 7 November 2026's tables; step one live since 10 November 2026 (25,003 files published on 11 November); the store picker and the verdict live since 12 November 2026; the barcode scanner live since 1 December 2026 |
| Kept for | 10 years, write-once (S3 Object Lock) |
| Tests | 6,695 (99.92% coverage) and 25 more that run with Airflow, plus 6,685 planted bugs, as of 30 December 2026; CI's weekly run of 26 December caught all 5,806 in the list when it ran, and those added since (the older store lists and their alert, the English names' monthly run, a sale at few stores judged by its price, the by-weight alert, the scripts' test runner, deals that need a second item, "without" searches, the order of English searches and reading past days again) were caught on their own branches; the full set runs weekly in CI, in five jobs side by side |
| Cost | about $1 to $3 a month in the first year, about $1 to $3 more for the update files through the day (an estimate; a check of its arithmetic gives $0.90 to $3.70), plus about $0.10 to $0.90 for the basket (about $3.50 at worst), and about $4.80 to $7.20 for the shopper site (an estimate; about $11 at worst) |

## Why

Under Israel's food-competition law, the big supermarket chains publish their prices as files on the web, one set per store for every day it is open, and anyone may use them freely. The chains' portals show only recent files; Shufersal's shows only the latest one per store and file type. The regulations make the chains keep their files for three months, not keep them online, so a price history exists only if someone collects the files every day.

This project collects them. It stores every morning's files exactly as published and turns them into what a visitor can check: what the same basket of everyday products costs at each chain, from that morning's files; and, for one product at the store the shopper is in, whether today's promotion is actually a deal against what the product usually costs there, sales included, and how often it goes on sale.

https://github.com/user-attachments/assets/0ef3a28a-87ce-4293-ba36-9946de8a80fc

*43 seconds, silent. Prices and sales as listed by Shufersal Universe, 1 November to 24 December 2026.*

## What it does today

The site, "Deal or No Deal", answers for the store a shopper is in, one of nine store formats across five chains. It compares today's promotion price with what the product usually costs at that store format (the middle of its daily prices over the past 90 days, sales included) and, when it can judge, says "Deal", with the shekels saved, when the promotion is at least ₪1.00 lower, else "No deal". Beside the answer: a chart of the price paid each day, when it was last this low, and how often it goes on sale.

- **Collector**, live on AWS since 1 November 2026. A Lambda function in Tel Aviv runs 20 times each morning, between 06:30 and 11:48 Israel time: a main run per chain (Shufersal's split by file type; Rami Levy's four, because a slow morning at its portal needs the time), a retry run three hours later that fetches only what is still missing, and a check at 11:48. Through the day, once their own switch is on, 27 polls from 12:20 to 23:50 collect the update files Osher Ad, Carrefour and Yochananof publish after the morning, and all of Rami Levy's, and the next morning's check judges what they kept. The schedules are set in Israel time, so daylight saving needs no handling.
- **Archive.** Shufersal, Rami Levy, Osher Ad, Carrefour and Yochananof, on three portals. For each chain: the day's store list and every store's full price and full promotions files. For Rami Levy, Osher Ad, Carrefour and Yochananof, also their update files (the `Price` and `Promo` files published through the day): for Osher Ad, Carrefour and Yochananof, those listed by the morning's runs and, while the polls are switched on, every one the day's polls list; for Rami Levy, whose morning runs take its store list and full files only ([docs/rami-levy-morning.md](docs/rami-levy-morning.md)), every one the day's polls list while they are switched on. Shufersal's update files wait for polls of their own. Every file is stored byte for byte as published, with a manifest per run of what was listed, stored and missing, all locked for ten years under S3 Object Lock (governance mode).
- **Headline basket**, scheduled every morning from 3 to 10 November 2026; since 11 November the shopper site's morning run prices it. A second Lambda function turns each chain's full price files into a Parquet table at 12:03 (5,140,268 rows across the five chains on 2 November 2026), then at 12:33 prices the basket with DuckDB SQL. The basket is 32 products identified by barcode, from milk and rice to bleach and shampoo, so each one is the identical product at every chain. A chain's price for an item is the median of its stores' listed prices, before promotions.
- **Site**, live at [d153udx05irk2f.cloudfront.net](https://d153udx05irk2f.cloudfront.net). Until 10 November 2026 it was the basket's alone: one page in English with each product's Hebrew name, a method page with the rules and the barcode list, and each day's numbers as a JSON file, rebuilt and uploaded by the basket run every morning. Since that evening it carries the shopper site's step one, the basket's page among it. Search engines are asked not to list it, so visitors arrive by link.
- **Shopper site, step one: live since 10 November 2026**, deployed that evening with the owner's hand upload of that day's pages ([docs/operations.md](docs/operations.md#the-shopper-site-by-hand)). Its first scheduled morning, 11 November 2026, published the day's pages (25,003 files) with no alerts. The function's five 12:03 extractions also read each chain's full promotion files, into a promotions table and an items table by store format, and its 12:33 run builds the whole site from the last 90 days: a page per covered product (about 24,000 on 7 November 2026's tables) with its listed prices and promotions at each store format, browse pages and a search box, a front page of deals below every price of the past 90 days (since 12 November, a front page per store format in its place), the method, record and basket pages, and each day's forecasts file and, 14 days on, its scores file, both written once and locked in the archive. Its front page listed no deal: on 11 November it read "None yet: a product needs 20 days of price history first.", and no product has 20 days of records until about 21 November.
- **Shopper site, store first: live since 12 November 2026.** A root page that asks which store the shopper is in; a front page per store format, listing its deals biggest saving first; and a page per covered product that says "Deal" or "No deal" of each store format's promotion of the day, when it can be judged, against what the product usually costs there, sales included, beside a price chart. Its morning of 15 November 2026 uploaded 25,217 pages with no alert.
- **Shopper site, barcode scanner: live since 1 December 2026.** Deployed on 30 November after that day's site run, it reached the pages with the next morning's run. A "Scan a barcode" button on the root page, each store format's front page and every product page opens the camera and, once it reads a product's barcode, opens that product's page when the site has one. The browser's own barcode reader is used where it can read grocery barcodes (EAN-13); elsewhere the site serves an open-source one (barcode-detector and zxing-wasm, about 385 KB compressed), fetched only when the button is tapped. The picture never leaves the device. Its first morning, 1 December 2026, published the scanner's files and 25,719 pages with no alert. Checked before release on a Mac in Chrome, with both readers; the check on an iPhone is still to come.

## Does the AI help people find a product?

Most products on the site have an English name written by an AI. Search uses those names, plus everyday Hebrew names the AI also wrote, which are not shown. To see what they are worth, 927 test searches were set aside while the names and the search were tuned, then scored once, on 24 December 2026. A search counts as a hit when the product it was written for is among the first 10 results.

| What is typed | Searches | Old search | New search, no AI | New search with the AI names |
|---|---|---|---|---|
| Everyday Hebrew words | 150 | 20% | 30% | **52%** (44 to 60) |
| Brand or variant | 150 | 4% | 55% | **79%** (73 to 86) |
| English | 150 | 0% | 0% | **63%** (55 to 71) |
| Another chain's name for the product | 477 | 58% | 100% | 100% |

The old search is the site's before 4 December 2026. In brackets, the 95% range. The first three rows are weighted by how many of the nine store formats sell a product, to match the site's list. The last row types names the new search already holds, so there the AI names could only do harm, and did none. The order of English searches was changed after this scoring, so that "milk" opens with milk and not with chocolate-coated hazelnuts. The set-aside searches were not scored again: the English row is the older order's.

- **Where it falls short:** almost half of the everyday-word searches still miss, and the AI names cost 8 searches that the new search found without them. [Every miss](docs/product-names-misses.md) is listed with its reason.
- **Who wrote the searches:** another AI wrote the everyday, brand and English ones, not shoppers.
- **Are the names right?** Two other AI models read 200 names, and a person judged those either called wrong, plus 20 picked at random. At least 6 were wrong, over the limit of 4 set beforehand, so none were published. After a check held back the doubtful ones, a fresh 200, read the same way, had 2 wrong.
- **No AI runs when someone searches.** The names are written ahead of time. A doubtful English name is kept off the pages, but search still uses it. [docs/product-names.md](docs/product-names.md)

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/flow-dark.png">
  <img alt="How it works: from 06:30 to 11:18 the collector, an AWS Lambda function in Tel Aviv, fetches the chains' portals (Shufersal, NCR, Carrefour) and writes files and manifests to the archive on S3, locked 10 years; its 11:48 check emails an alert when the morning falls short and pings a dead-man check; at 12:03 the price files are extracted to Parquet, at 12:33 the basket is priced with DuckDB SQL, and the site on S3 and CloudFront is updated." src="docs/img/flow-light.png">
</picture>

All times are Israel time. The diagram shows the headline basket's morning, as it ran from 3 to 10 November 2026. The shopper site's morning, scheduled since 11 November 2026, keeps those times: at 12:03 each chain's full price and promotion files become Parquet tables (its prices; its promotions, per store format, with their texts beside them; its items, a row per format and product); at 12:33 the site run reads the five chains' items tables of the last 90 days, scores the forecasts frozen 14 days back, freezes the day's own in the archive from a format's 30th day of records, prices the basket as before, renders every page, checks them, guards what is already published, and uploads.

## Engineering choices worth a look

- **Nothing stored is ever replaced.** History can't be collected after the fact, so every file, manifest and check record is written once and locked for ten years. A different file arriving under a stored name is kept beside it, its name marked with part of its hash. The basket's tables are derived, so a parser fix rebuilds a day from the raw files. [docs/collector.md](docs/collector.md#storage)
- **A polite collector that stops cold.** One request at a time per chain, a half-second pause between files, and a User-Agent that names the project and a contact. A refusal (a 401, 403 or 429, a captcha, an HTML page where a file belongs) stops that chain until a person clears it, and the collector never tries a way around it. Chains whose portal needs a password or shows a captcha were left out, and so were three whose portal terms claim ownership of the price list. [docs/collector.md](docs/collector.md#chains-in-version-one)
- **Three portals, each with its own traps.** Shufersal's pager returns its last page again past the end, and its download links expire after 30 minutes. The portal Rami Levy, Osher Ad and Yochananof share sends its totals as text. One Rami Levy store publishes ZIP files under `.gz` names, in a layout of its own. A Carrefour file can carry a store number that differs from its name. Each is written down from what the portal sent, and the tests run against trimmed sample files. [docs/portals.md](docs/portals.md)
- **Alerts for missing data, not for errors.** Errors that recover by themselves stay in the logs. The 11:48 check emails when a file a chain listed is still not stored after the retry run, when a chain is stopped, or when a retry run failed. While the polls are on, it also judges the day before's update files, and emails when a file a poll listed is still not stored, tried or never reached, or no poll read a chain's list that day; a poll that stops a chain emails at once. If no check reports at all, a dead-man check on healthchecks.io emails instead, and the basket run has a dead-man check of its own. [docs/operations.md](docs/operations.md#what-runs-when)
- **Store formats, not chains.** A survey of every store's promotion files on two days found that Shufersal and Carrefour each run several formats with promotions and prices of their own: on 7 November 2026 only 11 of Shufersal's 8,039 promotions that are not coupons were carried by half its stores, while within each of its four large formats most were carried by half the format's stores. So the shopper site's unit is the format, nine of them: Shufersal's by the store list's sub-chain, Carrefour's by the promotions its stores share. [docs/shopper-site.md](docs/shopper-site.md#changed-after-the-survey-2026-11-08-for-the-owner)
- **A forecast record that cannot be rewritten quietly** (deployed with the shopper site's step one on 10 November 2026). From a format's 30th day of records, each day's forecasts are frozen in the archive before their outcomes, written once and locked, published the same day with a line in a ledger that only grows, and scored 14 days later against two rules of thumb. No odds reach a product page until a format's record beats both, over 90 scored days and calibrated, and opening that gate is the owner's call. [docs/shopper-site.md](docs/shopper-site.md#the-forecast-the-projects-wait-for-the-sale-the-odds)
- **A number anyone can reproduce.** The barcodes and the rules are published, and the pricing rules run as DuckDB SQL, each with tests of its own. Every build writes a private record naming the basket version and a fingerprint of the code. A published day changes only with a dated reason shown on its page, the earlier figures kept beside it. [docs/headline-basket.md](docs/headline-basket.md#the-number-rules)
- **Claims no stronger than the evidence.** The page says "listed price" and "before promotions", never "cheapest chain", "you'll pay" or "at the till". A check before every upload refuses a page that uses a banned phrase or lacks the credit line. The shopper site adds its own banned words ("fake", "real deal", "you save" among them), and its product pages say "No deal" of a promotion less than ₪1.00 below what the product usually costs, never a motive. [docs/headline-basket.md](docs/headline-basket.md#words), [docs/shopper-site.md](docs/shopper-site.md#words), [docs/terms.md](docs/terms.md)
- **Tests that are themselves tested.** 6,695 tests covering 99.92% of the code of the collector, the basket, the shopper site and the offline tools (the product names' and the one that reads past days again), 25 more that run with Airflow, and 6,685 deliberate bugs that a [script](scripts/mutation_check.py) plants one at a time to prove a test catches each (as of 30 December 2026; CI's weekly run of 26 December caught all 5,806 in the list when it ran, and those added since (the older store lists and their alert, the English names' monthly run, a sale at few stores judged by its price, the by-weight alert, the scripts' test runner, deals that need a second item, "without" searches, the order of English searches and reading past days again) were caught on their own branches). CI runs the tests and a lint of the AWS templates on every push, with a check that every planted bug still finds its text, exactly once, and its tests, and that the weekly run's shares hold every planted bug exactly once. A full run, the tests and then all 3,639, took 3 h 56 min in one job in CI on 5 December, so it is scheduled weekly and runs on demand; it is now split into five jobs side by side, each running the tests and then every fifth planted bug; the first such run, on 12 December and in four jobs, took 66 to 102 minutes a job for the 4,343 planted bugs then in the list, depending on the machine. Template tests pin the settings safety depends on: the archive's lock, the functions' permissions, the schedules.
- **Cheap, boring infrastructure.** About $1 to $3 a month for the collector in its first year, about $1 to $3 more for the update files through the day (averaged over the year; a check of the arithmetic gives $0.90 to $3.70, and the first weeks' measurements replace both), about $0.10 to $0.90 more for the basket (about $3.50 at worst), under $0.05 for the basket's site, and about $4.80 to $7.20 for the shopper site (about $11 at worst), each estimate written down with its sources. [docs/operations.md](docs/operations.md#cost), [docs/headline-basket.md](docs/headline-basket.md#cost-monthly-estimates)

## A dbt layer, where it earns its place

Beside the pipeline, a small dbt project ([dbt/](dbt/), design in [docs/dbt-layer.md](docs/dbt-layer.md)) reads the three tables the morning writes and builds four analysis models from them. It runs on a laptop, costs nothing, and never touches the live site.

Installing it fetches one compiled wheel from dbt's GitHub release, its parser's, checked against a fingerprint the package carries.

- **Tests on the real rows.** Every build checks the day's tables against rules the design notes state: one price row per chain, store, item code and day, a promotion marked "at most branches" only when half the branches carry it, and, at Rami Levy, Osher Ad and Yochananof, a listed price that is the median of the prices table's rows.
- **A second opinion on published numbers.** The models work out again, in SQL alone, each store page's "N of M products on sale are actually deals" and the rows under it, and a test compares them with the files the site published. On 23 November 2026 all nine store types and all 800 rows agreed.
- **A lineage map.**

<!-- dbt lineage: made by scripts/dbt_lineage.py from dbt's manifest; tests/test_dbt_lineage.py holds it equal -->
```mermaid
graph LR
  basket[(the basket)]
  basket_days[(published basket day files)]
  items[(items)]
  items_reports[(items reports)]
  prices[(prices)]
  promotions[(promotions)]
  site_days[(published site-day files)]
  basket --> basket_prices
  basket_days --> stg_published_basket
  int_counted_prices --> basket_prices
  int_day_prices --> product_deals
  items --> stg_items
  items_reports --> stg_store_type_days
  left_out_stores --> int_counted_prices
  prices --> stg_prices
  product_deals --> store_type_deals
  promotions --> stg_promotions
  site_days --> stg_published_store_pages
  stg_items --> int_day_prices
  stg_items --> promotion_reach
  stg_prices --> int_counted_prices
  stg_promotions --> promotion_reach
  stg_store_type_days --> int_day_prices
  stg_store_type_days --> store_type_deals
```
<!-- end of dbt lineage -->

The extraction itself is not in dbt. dbt runs SQL over tables, and the extraction is mostly something else: it reads XML in two layouts, each arriving as a gzip, a ZIP or plain XML; decides from each chain's store list which stores count; and prices a promotion in exact fractions against the chain's own per-kilogram figure. Measured in this layer: the basket's prices, worked from the prices table alone, match the published ones at four chains (1,664 of 1,664 figures over 13 days). At Shufersal 344 of 416 agree. 40 miss by one store: the store list puts that store in a sub-chain the basket leaves out, and no table carries the store list. The other 32, every figure of 9 November, are a listed known difference, a day rebuilt after it was published: it was published from 171 Shufersal stores' files, the slow morning's, and that day's prices table was rebuilt later from 416. So the Python and DuckDB extraction stays as it is, and dbt tests and explains tables that already exist.

## Airflow, for reading past days again

When the code that reads the price files is fixed, the days already stored stay as the old code read them. A small [Apache Airflow](https://airflow.apache.org) job ([dags/](dags/), design in [docs/rebuild-past-days.md](docs/rebuild-past-days.md)) reads a range of past days again on a laptop, with the code as it stands, and reports which prices, sales and deals came out different. Nothing in AWS changes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/airflow-week-dark.png">
  <img alt="Airflow's grid for the week of 19 to 25 December 2026: seven columns, one a day, and seven rows, one a step: fetch, a read for each of the five chains, and clear. Every square is green but two, where Yochananof was skipped on the first two days. Above, a bar for each day's time, from under five minutes to over ten." src="docs/img/airflow-week-light.png">
</picture>

*The week of 19 to 25 December 2026, read again on the laptop in 58 minutes, downloads included. The archive holds no files of Yochananof's for the first two days, so its step was skipped. The report found no listed price changed. On 53 of the 61 store-type days some sales did, all for one reason: the code no longer reads a deal that needs a second item as the price of one. It also found 1,006 deals at Rami Levy on 24 December, a day whose sales the code of that morning could not read.*

**Why the mornings do not use it.** They are a few timed runs in AWS that need no computer at home switched on, and an Airflow there would cost from about $28 a month to do the same. A loop in a script would do this job too. Airflow is here because running the same steps for many days, and only the failed ones again, is what it is made for.

## What's next

- **The promotion reader:** an AI reading the files' fine print ("N for ₪M", club-only deals, conditions), with a published score for how often it is right; until then a product page shows "fine print not read" with every promotion, and a store page says it once, in its fold-out, for all its deals.
- **The odds,** on a product's page, for each format whose forecast record has earned them.
- **A history view** of the basket. Each day's numbers are kept as a JSON file from the first day, so a view over time needs no rebuild.

## Data and license

Source: the price and promotion files Shufersal, Rami Levy, Osher Ad, Carrefour and Yochananof publish under section 30 of the Food and Pharma Competition Promotion Law, 2014. Section 30(ה) lets anyone access the published data and use it freely and without payment, for private or commercial purposes ([Nevo's consolidated text](https://www.nevo.co.il/law_html/law00/132302.htm)). The clause and my reading of it, which is not legal advice, are in [docs/terms.md](docs/terms.md). Every page of the site credits the chains' files, the law and the files' date. The prices shown are listed prices (and, on the shopper site, promotions as listed), not a promise of what a till charges, and not shopping advice. The raw files are never published, only numbers derived from them. This is an unofficial project, not affiliated with or endorsed by any of the chains or the State of Israel.

The code in this repository is under the [MIT License](LICENSE); the fonts in `src/shopper/static/fonts/` keep their own SIL Open Font License (`OFL-archivo.txt`, `OFL-heebo.txt` beside them).

## Operating it

Deploying the collector and the site's function, the manual runs, building and publishing the shopper site by hand, clearing a stopped chain, dropping a chain, development and costs: [docs/operations.md](docs/operations.md). If a chain is stopped, see [A stopped chain](docs/operations.md#a-stopped-chain). If a site morning fails, see [What a /fail email means](docs/operations.md#what-a-fail-email-means).

This repository was recreated on 4 November 2026 after a visibility change on GitHub's side stayed stuck; its commit history carried over unchanged.
