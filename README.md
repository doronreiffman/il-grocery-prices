# Deal or No Deal? Israeli supermarket promotions, checked against each product's price history

[![CI](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/ci.yml/badge.svg)](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/ci.yml) [![Mutation check](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/mutations.yml/badge.svg)](https://github.com/doronreiffman/il-grocery-prices/actions/workflows/mutations.yml) ![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white) ![DuckDB](https://img.shields.io/badge/DuckDB-Parquet-FFF000?logo=duckdb&logoColor=black) ![AWS SAM](https://img.shields.io/badge/AWS%20SAM-Lambda%20%C2%B7%20S3%20%C2%B7%20CloudFront-232F3E)

https://github.com/user-attachments/assets/6365dc55-9e70-45ab-9bac-217c786e39fe

A shopper sees a promotion in an Israeli supermarket and wants to know: is it actually a deal? This site answers for the store they are in, by checking today's price against what the product usually costs there. The prices come from the files the chains must publish by law, collected every morning on AWS.

**Live site:** [d153udx05irk2f.cloudfront.net](https://d153udx05irk2f.cloudfront.net) · **Design notes:** [docs/](docs/README.md) · **Code:** [the collector](src/collector/), [the site](src/shopper/), [the basket](src/basket/), [the tests](tests/), the AWS templates ([functions and archive](template.yaml), [site](site-template.yaml)) · **Run it yourself:** [docs/operations.md](docs/operations.md)

**Stack:** Python 3.13 · AWS SAM (Lambda, EventBridge Scheduler, S3 Object Lock, SNS, CloudWatch Logs) · DuckDB and Parquet · dbt (DuckDB adapter) · Apache Airflow · S3 + CloudFront for the site · healthchecks.io · GitHub Actions

Built by Doron Reiffman ([LinkedIn](https://www.linkedin.com/in/doronreiffman)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/deal-page-dark.png">
  <img alt="A product page at desktop width. The product's label at Osher Ad reads DEAL · ₪1.10 off, usually ₪5.00, sales included (90 days tracked), with today's price, ₪3.90, beside its barcode. Under it, a step chart of the price paid each day from 20 January: ₪5.00, with four week-long sales drawn as green drops to ₪3.90 and today's drop at the end. Then the lowest, highest and today's prices, last this low on 5 April, and on sale on 28 of the 90 days before today. At the side, the same product's deal at six other store formats." src="docs/img/deal-page-light.png">
</picture>

*The screenshot does not reflect current data.*

## At a glance

| | |
|---|---|
| Chains | 5: Shufersal, Rami Levy, Osher Ad, Carrefour and Yochananof |
| Data | about 5 million price rows a day since 1 November 2026, every file kept for 10 years |
| Site | a page for each of about 26,000 products, comparing 9 store formats (Shufersal alone has 4) |
| Schedule | collected every morning from 06:30, on the site by about 12:45 (Israel time) |
| Tests | more than 6,000, covering 99.9% of the Python code they measure, and more than 6,400 planted bugs that they must catch |
| Cost | about $7 to $15 a month on AWS in the first year, more as the archive grows (an [estimate](docs/operations.md#cost); the AI-written names are extra) |

## Why

Under Israel's food-competition law, the big supermarket chains publish their prices as files on the web, one set per store for every day it is open, and anyone may use them freely. But the chains' sites show only recent files, so a price history exists only if someone collects the files every day.

This project collects them, keeps them exactly as published, and turns them into an answer for the person standing at the shelf.

https://github.com/user-attachments/assets/0ef3a28a-87ce-4293-ba36-9946de8a80fc

*43 seconds, silent. Prices and sales as listed by Shufersal Universe, 1 November to 24 December 2026.*

## What it does

- **Says whether a sale is a deal.** For the store format a shopper picks, the site compares today's sale price with what the product usually costs there: the median of its daily prices over the past 90 days (fewer while the history is shorter), sales included. At least ₪1.00 lower is a "Deal", with the shekels saved; anything less is "No deal". When it cannot judge, it says so.
- **Shows the history behind the answer.** A chart of the price paid each day, when the product was last this low, and how often it goes on sale.
- **Lists the day's deals** at each store format, the biggest saving first.
- **Finds a product** by name, in Hebrew or English, or by scanning its barcode with the camera (not yet tested on an iPhone). The picture never leaves the device.
- **Prices one basket at five chains.** 32 everyday products, matched by barcode, so each is the identical product at every chain.

## Does the AI help people find a product?

Most products on the site have an English name written by an AI. Search uses those names, plus everyday Hebrew names the AI also wrote, which are not shown. To see what they are worth, 927 test searches were set aside while the names and the search were tuned, then scored once, on 24 December 2026. A search counts as a hit when the product it was written for is among the first 10 results.

| What is typed | Searches | Old search | New search, no AI | New search with the AI names |
|---|---|---|---|---|
| Everyday Hebrew words | 150 | 20% | 30% | **52%** (44 to 60) |
| Brand or variant | 150 | 4% | 55% | **79%** (73 to 86) |
| English | 150 | 0% | 0% | **63%** (55 to 71) |
| Another chain's name for the product | 477 | 58% | 100% | 100% |

The old search is the site's before 4 December 2026. In brackets, the 95% range. The last row only checks that the AI names do no harm. Another AI wrote the everyday, brand and English searches, not shoppers.

Almost half of the everyday-word searches still miss, and [every miss](docs/product-names-misses.md) is listed with its reason. No AI runs when someone searches: the names are written ahead of time and checked, and the doubtful ones kept off the pages; in a sample of 200 that passed, 2 were still wrong. How the test was scored: [docs/product-names.md](docs/product-names.md#the-scorecard-of-24-december-2026).

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/flow-dark.png">
  <img alt="How it works: from 06:30 to 11:18 the collector, an AWS Lambda function in Tel Aviv, fetches the chains' portals (Shufersal, NCR, Carrefour) and writes files and manifests to the archive on S3, locked 10 years; its 11:48 check emails an alert when the morning falls short and pings a dead-man check; at 12:03 the price files are extracted to Parquet, at 12:33 the basket is priced with DuckDB SQL, and the site on S3 and CloudFront is updated." src="docs/img/flow-light.png">
</picture>

All times are Israel time. The diagram shows the main path; the last step also builds every product page. A Lambda function in Tel Aviv collects each chain's store list, prices and promotions through the morning, one run at a time for each chain, with a retry for whatever is still missing and a check that emails when something is. At 12:03 a second function turns the files into Parquet tables. At 12:33 it reads up to 90 days of them, prices the basket with DuckDB SQL, renders every page, checks them, and uploads the site. Through the day, more runs collect the changes four of the chains publish.

## Engineering choices worth a look

- **Nothing stored is ever replaced.** History can't be collected after the fact, so every file is written once and locked for ten years. The tables are worked out from the files, so a day can be rebuilt after a fix. [docs/collector.md](docs/collector.md#storage)
- **A polite collector that stops cold.** One request at a time per chain, a pause between files, and a User-Agent that names the project and a contact. A refusal stops that chain until a person clears it, and the collector never tries a way around it. [docs/collector.md](docs/collector.md)
- **Three portals, each with its own traps.** Ask Shufersal's list for a page past the end and it sends the last page again; its download links expire after 30 minutes. One Rami Levy store publishes ZIP files under `.gz` names. A Carrefour file can carry a store number that differs from its name. The tests run on small files with each portal's real layout and made-up products. [docs/portals.md](docs/portals.md)
- **Alerts for missing data, not for errors.** An error that recovers by itself stays in the logs. An email comes when a file a chain listed is still not stored after the retry, when a chain is stopped or its runs fail, or when no check reports at all. [docs/operations.md](docs/operations.md#what-runs-when)
- **Store formats, not chains.** Shufersal and Carrefour each run more than one kind of store, with prices and promotions of their own, so the site answers for a format, not for the chain. [docs/shopper-site.md](docs/shopper-site.md#changed-after-the-survey-2026-11-08-for-the-owner)
- **Forecasts that cannot be rewritten quietly.** Forecasts of what will go on sale are published and locked before the outcome is known, then scored 14 days later against two rules of thumb. The site shows no odds until a store format's forecasts beat both over 90 scored days. [docs/shopper-site.md](docs/shopper-site.md#the-forecast-the-projects-wait-for-the-sale-the-odds)
- **Claims no stronger than the evidence.** The site says "listed price", never "cheapest chain" or "you'll pay". A check before every upload refuses a page that uses a banned phrase. [docs/headline-basket.md](docs/headline-basket.md#words)
- **Tests that are themselves tested.** A [script](scripts/mutation_check.py) plants bugs in the code one at a time, each of which a test must catch. The tests run on every push, and the whole set of planted bugs every week.

## A dbt layer, where it earns its place

Beside the pipeline, a small dbt project ([dbt/](dbt/), design in [docs/dbt-layer.md](docs/dbt-layer.md)) reads the tables the morning writes and builds four analysis models from them. It runs on a laptop, costs nothing, and never touches the live site.

- **Tests on the real rows.** Every build checks the day's tables against rules the design notes state, such as one row per product, store format and day.
- **A second opinion on published numbers.** The models work out each store page's deals again, in SQL alone, and a test compares them with what the site published.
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

The extraction itself is not in dbt. dbt runs SQL over tables, and the extraction is mostly something else: reading XML in several forms, deciding which stores count, and pricing promotions in exact fractions. So that stays in Python and DuckDB, and dbt tests and explains the tables it writes.

## Airflow, for reading past days again

When a bug in the code that reads the price files is fixed, the days already read keep the old mistakes. A small [Apache Airflow](https://airflow.apache.org) job ([dags/](dags/), design in [docs/rebuild-past-days.md](docs/rebuild-past-days.md)) reads a range of past days again on a laptop, with the code as it stands, and reports which prices, sales and deals came out different. Nothing in AWS changes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/airflow-week-dark.png">
  <img alt="Airflow's grid for the week of 19 to 25 December 2026: seven columns, one a day, and seven rows, one a step: fetch, a read for each of the five chains, and clear. Every square is green but two, where Yochananof was skipped on the first two days. Above, a bar for each day's time, from under five minutes to over ten." src="docs/img/airflow-week-light.png">
</picture>

*Airflow's view of one week: a column a day, a row a step. Pink means skipped.*

**Why the daily run does not use it.** That is a few timed runs in AWS that need no computer at home switched on. A loop in a script would do this job too; Airflow is here because running the same steps for many days, and only the failed ones again, is what it is made for.

## What's next

- **The promotion reader:** an AI reading the files' fine print (club-only deals, conditions), with a published score for how often it is right. Until then the site says "fine print not read".
- **The odds** of a sale, on a product's page, for each format whose forecast record has earned them.
- **A history view** of the basket.

## Running it

Deploying, running it by hand, the alerts and what to do about them, development and costs: [docs/operations.md](docs/operations.md).

## Data and license

Source: the price and promotion files Shufersal, Rami Levy, Osher Ad, Carrefour and Yochananof publish under section 30 of the Food and Pharma Competition Promotion Law, 2014. Section 30(ה) lets anyone access the published data and use it freely and without payment, for private or commercial purposes ([Nevo's consolidated text](https://www.nevo.co.il/law_html/law00/132302.htm)). The clause and my reading of it, which is not legal advice, are in [docs/terms.md](docs/terms.md). Every page of the site credits the chains' files, the law and the files' date. The prices and promotions shown are as listed, not a promise of what a till charges, and not shopping advice. The raw files are never published, only numbers derived from them. This is an unofficial project, not affiliated with or endorsed by any of the chains or the State of Israel.

The code in this repository is under the [MIT License](LICENSE); the fonts in `src/shopper/static/fonts/` keep their own SIL Open Font License (`OFL-archivo.txt`, `OFL-heebo.txt` beside them).
