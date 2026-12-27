# Past days in the site run: each day's price from the query, promotion details for today's rows alone

Grade: production. It changes the code that builds the live site every morning. It changes no page, no published file and nothing in the archive. This is a design, not a build plan.

Status: approved by the owner on 30 November 2026, with the calls below as written; the 600 MB limit later, on its own; to be deployed apart from the chart's cut. Built on the branch `q59-past-prices` on 1 December 2026, merged into main and deployed on 2 December 2026; its first morning, 3 December, read clean. What changed from this design during the build is in its plan's "Where the code differs from the design" and "Deviations" ([past-day-prices-plan.md](past-day-prices-plan.md)), and the built code's figures, on the Mac and on its first morning in Lambda, are in [operations.md](operations.md), "Sizing", "Measured for the past days' change".

## The problem, with its figures

The site run rebuilds every product page every morning from each chain's items table of the day and of the 90 days before it ([shopper-site.md](shopper-site.md), "Build and hosting"). Its longest step, the pass, streams every row of those tables from DuckDB into Python and makes the forecasts and about 25,500 product pages from them (`src/shopper/build.py:533-539`).

Measured on the Mac on 30 November 2026, building that day, with DuckDB held to Lambda's 2 threads and 1,200 MB. The days before 1 November are stand-ins: November's real tables with their dates moved back.

| Days of history | Rows read | The pass, Mac seconds | Peak memory during the pass |
|---|---|---|---|
| 30 | 3,907,595 | 115.4 | 1,365 MiB |
| 91 | 11,853,770 | 298 to 314 | 1,563 to 1,574 MiB |

- The pass grows by about 3.1 s of Mac time for each day of history. Lambda runs it at 1.6 to 1.7 times the Mac's seconds: 197.1 s of the run's 409.6 s on 30 November.
- At 91 days in Lambda, estimated: the pass about 480 to 535 s and the whole run about 730 to 820 s, scoring included (it starts in mid-December). The owner's bar for the run is 750 s; the function stops at 900 s (`template.yaml`, `Timeout`). The word index for the product names can add about 40 s more.
- Two jobs in the pass are done again every morning for days that are over:
  1. **Handing every row's promotions to Python.** Each row carries a list of promotion structs of 18 fields (`src/shopper/items.py:99-102`), and DuckDB makes a Python dict of each (`src/shopper/history.py:77-81`, `197-208`). Fetching every row and keeping nothing takes 101 s of CPU at 91 days with the promotions and 28 s without them.
  2. **Working out every past day's price.** For each part of each page, the price of each tracked day (rule S1 of [store-first.md](store-first.md)) is worked out from those dicts (`src/shopper/verdict.py:160-173`): 8.2 million calls and 36.7 s at 91 days.
- Memory: DuckDB sorts every row before the stream starts, and the promotions are over a third of what it sorts. From about day 30 the sort reaches DuckDB's 1,200 MB and spills to disk.

A page reads little of a past day: whether the store type listed the product, widely, on promotion, with a start listed ahead, and what it cost that day. Only today's row needs the promotions themselves.

## What is already on record

- [operations.md](operations.md), "Sizing": the function has 3,008 MB and 900 s, and DuckDB is held to 1,200 MB. Each morning's `step total` and `Max Memory Used` are read. Its projection of 12 November already put the run at 700 to 770 s at 91 days. It named two cuts to make if the run passed about 750 s: one height per price in the chart (being built separately) and only the top rows on a store page. The cut in this document was found by the measurement above.
- The same section records how a speed-up was proved before (the shopper plan's Task 25a). The code as it stood was kept in the tests and compared with the new code over random histories. The golden 90 days' bytes did not move. A full build before and after came out byte for byte the same. This design is proved the same way.
- Every page is rebuilt and uploaded every morning (the owner's decision of 10 November 2026; uploading only changed pages was deferred). So the saving has to come from less work for each page, not from skipping pages.
- Tables are derived and overwritable: a later run of a day replaces its tables ("Where things land"), and a past day's tables are extracted again after a parser fix ("Revising a day"). So a past day's price can change when its table is replaced.
- The rules for a day's price are fixed in [store-first.md](store-first.md): S0 (which days are tracked), S1 (a day's price), S3 (which promotions count). Every comparison is on figures as shown, two places, half up (`src/shopper/verdict.py:6-9`).
- The dbt layer already states S1 in SQL over the same items tables (`dbt/models/intermediate/int_day_prices.sql:36-59`), and compares its models with numbers the site published ([dbt-layer.md](dbt-layer.md)).
- [headline-basket.md](headline-basket.md) does not bear on this: the basket is priced from the day's prices table and reads no history.

## The design

### 1. A past day's price comes from the pass's own query

The query that streams the history (`_POINTS`, `src/shopper/history.py:77-81`) gains one column: the row's S1 price, worked out by DuckDB from the row's own promotions before anything reaches Python. The verdict reads that column and no longer works a day's price out itself.

The price is still worked out every morning, not once. It is worked out where it is cheap: about 12 s of CPU at 91 days on the Mac, inside DuckDB, in place of about 110 s in Python.

The rule, as the query states it, for a row of day `day`:

```sql
-- shown: the listed price as shown
-- deals: the two-place prices of the promotions that count that day (S3's filter)
round(listed, 2)                                                          AS shown
[p.price FOR p IN promotions
 IF p.wide AND p.valid AND p.kind IS NOT NULL
    AND p."start" <= day AND day <= p."end"]                              AS deals

CASE WHEN len(deals) > 0 THEN least(shown, list_min(deals))   -- the lower of the listed price and the lowest that counts
     WHEN on_promotion   THEN NULL                             -- a sale day of unknown price
     ELSE shown END                                            -- no promotion counting: the listed price
```

Each clause against the Python it replaces:

| The Python today | The query | Checked |
|---|---|---|
| `Decimal(money(point.listed))`: two places, half up (`verdict.py:163`, `src/basket/record.py:92-94`) | `round(listed, 2)` on a DECIMAL(13,3): decimal arithmetic, a half away from zero | DuckDB 1.5.6 gives 1.005 → 1.01, 2.675 → 2.68, 4.994 → 4.99. The archive holds 56 rows whose third decimal is a 5: all equal |
| `counts_today`: wide, valid, a kind, start ≤ day ≤ end (`verdict.py:150-157`) | the list's `IF`: the same five tests, on the row's own day | 983,294 archive rows have a promotion that counts: all equal |
| `to_agora(deal_from_row(found).price)`: the exact fraction's text parsed, then to the agora half up (`src/shopper/deals.py:171-183`) | the struct's `price`: the same fraction, written to the agora by the same `to_agora` when the table was made (`items.py:172-181`, `249-250`) | equal on all 983,294. A form that parses `price_exact` in SQL was measured too: equal on every row |
| `min(listed, *deals)` (`verdict.py:165-166`) | `least(shown, list_min(deals))` | as above |
| `None if point.on_promotion else listed` (`verdict.py:167`) | the last two branches. An unread day's `on_promotion` is NULL and falls to the listed price, as `None` does in Python | 25,522 archive rows are sale days of unknown price: all equal. No archive row has unread promotions, so that branch rests on its test |

One case the archive cannot hold. The items table writes no two-place price for a deal of ₪10,000,000,000 or more (`items.py:95-96`, `172-181`). Such a deal can count only against a listed price above ₪5,000,000,000, and is then never the lower of the two. The query agrees with the Python there too: `len(deals) > 0` sees the deal, and `least` passes over its NULL. A hand-made row shows it.

There is no floating point anywhere in the rule, so the Mac's DuckDB and Lambda's (the same pinned 1.5.6) give the same answer.

**Why the query, and not a stored price.** Three places could hold a past day's price:

- **A new column in the items table, written by the extraction.** The rule would stay in Python, and DuckDB would not read past days' promotions at all: about 10 to 12 s of CPU less at 91 days on the Mac than this design (40 s against 28 s for the stream, measured). But every table so far lacks the column. The site run would need the SQL above anyway, for 90 days and for any rebuild of an earlier day. The other way is a one-off job rewriting the archive's items tables: 150 today, 455 once 91 days are held. It also changes the extraction, which runs five times every morning. More parts, for about 12 s.
- **A table of day prices beside the items tables, written by the site run.** It would go stale whenever a past day's items table is extracted again, and would need a rule for noticing.
- **The query (chosen).** No table changes, nothing is written, nothing in the archive is touched, and going back is a code change alone. A table extracted again gives its new price the next morning with no rule. The cost is that the rule now lives in SQL; the proof and the tests below are that cost.

If the 12 s is wanted later, a stored column can replace the SQL expression without touching any reader: they all read the stream's one field.

### 2. Promotion details for today's rows alone

The same query sends a row's promotions only from a day its caller gives, and NULL before it:

- The pass asks from the build's day: today's rows carry their promotions, past rows none.
- Scoring asks for every day's (section 4).

A point (`history.Point`, `history.py:99-112`) changes in two ways:

- `day_price`, new: the row's S1 price, or None on a sale day of unknown price. A required field: a point made without one is an error, never "unknown".
- `promotions` is None when the stream did not carry them. Today `()` means "none, or not read that day" (`history.py:208`), and it keeps that meaning. None is a third state, "not carried". Code that reads a past day's promotions in the pass fails at once with a TypeError, and can never read "no promotions" by mistake.

### 3. Every reader of a past row's promotions, and what it needs after the change

Found by reading every use of `Point.promotions` and of the stream in `src/` and `scripts/`.

| Reader | What it reads of past days today | After the change |
|---|---|---|
| The verdict's tracked days (`verdict.py:170-173`, through `measures.py:47-52` and `history.py:369-378`) | every tracked day's promotions, for S1 (`verdict.py:160-167`); `on_promotion` for S7 | `Point.day_price` and `on_promotion`. `day_price()` leaves `verdict.py` |
| The verdict's today (`verdict.py:208-242`) | today's promotions (S3, the calls) | unchanged: today's are carried |
| The chart (`src/shopper/chart.py:185-227`) | nothing of a point: each tracked day's price and on-sale flag, from the verdict | unchanged |
| The words: reason, last this low, how often (`src/shopper/words.py`) | the verdict's days | unchanged |
| The forecasts: runs and the feature (`measures.py:55-75`, `forecast.py:253`) | `on_promotion` | unchanged |
| The forecasts: who is eligible (`forecast.py:151-161`) | `wide`, `on_promotion`, `next_start` | unchanged |
| The forecasts: closed days (`forecast.py:170-186`) | each closed day's window, judged by `_judged` (`forecast.py:129-143`). It also looks up the outcome's evidence, a promotion id, in the first sale day's promotions (`forecast.py:118-121`) | the value alone. `forecasts()` reads only each outcome's value (`forecast.py:256-262`), so the evidence was worked out and dropped. `closed_days` gives each closed day with its value; the evidence stays in `outcome()`, which scoring calls |
| Scoring (`src/shopper/score.py:165-192`) | the promotions of the 14 days after a frozen day, for the evidence it publishes (`first_day`, `promotion_id`) | needs them still: its own stream asks for every day's. A fixed 14 days of rows, so it does not grow with history |
| The front list's bar (`verdict.py:266-268`) | each window day's listed price | unchanged |
| The pass's count of today's promotions (`build.py:256-269`) | today's promotions | unchanged |
| The product page's fold-out and conditions (`src/shopper/product.py:140-145`, `203-210`, `239-241`) | today's promotions | unchanged |
| The store pages and the site-day file (`src/shopper/pages.py:274`, `src/shopper/siteday.py:131-135`) | the promotion the verdict judged today | unchanged |
| The covered registry (`history.py:84-96`, `281-293`) | no promotions; a query of its own | unchanged |
| `scripts/time_site_run.py` | the stream, and scoring through the build's own function | unchanged |
| The dbt layer | the items tables themselves | unchanged. Its model's opening comment names `verdict.py` for S1; it then names the query |

### 4. Scoring

`scores_csv` (`score.py:182-183`) asks the stream for every day's promotions. Its history is already cut to the window's 14 days of tables (`window_history`, `score.py:157-162`), so it costs what it costs today. If it did not ask, the first outcome with evidence would stop the build with the TypeError of section 2. It would never publish a scores file with its evidence missing: a scores file is written once and locked.

### 5. What is in, and what stays out

In, each in a sentence:

- **The price column:** it removes 8.2 million Python calls a morning at 91 days.
- **Promotions for today's rows alone:** it removes about three fifths of the stream's time.
- **None for "not carried":** a reader of past promotions that was missed fails loudly, never misreads.
- **Closed days by value:** required, since their evidence read past days' promotions and nothing read the evidence.
- **Scoring asks for every day's:** required, to keep the evidence it publishes.
- **The as-before test, pointed at real tables on request:** the proof on rows no random table holds, repeatable when DuckDB's version changes.

Out:

- **Past rows only for products with a page.** After this change it saves an estimated 2 s at 30 days and 6 s at 91 on the Mac, and it would tie the pass's query to the covered registry.
- **The forecasts reusing the verdict's points.** An estimated 5 to 15 s at 91 days, in the module whose rows are frozen records every morning: a change with its own proof.
- **A 600 MB DuckDB limit for the pass alone.** It lowers memory, which is not the bar this change is for, and its cost in Lambda (a larger spill on `/tmp`) is not measured. Question 1 below.
- **Past rows without their listed price, range and store count.** Measured: 11 s of CPU less at 91 days in the stream alone (29 s against 40 s). It changes what a past point is for every reader of `listed`. A candidate for a later change.
- **A stored column** (section 1).

## What changes in which files

- `src/shopper/history.py`: the query's price column and the day from which promotions are sent; `Point.day_price`; `Point.promotions` None when not carried; `History.pairs` takes the choice (today's alone by default, every day's on request); the module's words on pairs and points.
- `src/shopper/verdict.py`: `tracked` reads `point.day_price`; `day_price()` goes, and S1's words say where the price is worked out. `counts_today` stays: today's S3 reads it.
- `src/shopper/forecast.py`: a window's value and holes worked apart from its evidence; `closed_days` gives each closed day with its value; `forecasts()` reads the value.
- `src/shopper/score.py`: asks for every day's promotions.
- `src/shopper/build.py`: no rule changes; its words on the one pass.
- `scripts/mutation_check.py`: the planted bugs below; the four on `day_price` in the verdict's group move to the query.
- `tests/`: below. Every helper that makes a point by hand gives it a day price (`tests/test_verdict.py`, `test_chart.py`, `test_product.py`, `test_forecast.py`, `test_measures.py`, `test_history.py`, `shopper_random.py`).
- `dbt/models/intermediate/int_day_prices.sql` and `.yml`: the comment's pointer only.
- `docs/operations.md`, "Sizing": the figures before and after, on the Mac and on the first mornings. `README.md`: the test and planted-bug counts.
- Not changed: `src/shopper/items.py`, `extract.py` and everything the extraction calls; `src/basket/`; `template.yaml`; the archive's keys; every page, the site-day file, the forecasts and scores files.

## The proof that nothing visible changes

Done for this design on the Mac, on a copy of the archive's items tables of 1 to 30 November 2026 (byte for byte the archive's):

1. **Every row.** For each of the 3,907,595 rows in the 150 tables, the query's price was compared with `verdict.day_price` over the same row's promotions: no row differs. Of them 983,294 have a promotion that counts, 25,522 are sale days of unknown price, and 56 have a listed price whose third decimal is a 5.
2. **Eighteen hand-made rows,** one for each clause and boundary: none differs. They are: a promotion starting or ending that day, one starting the day after, one ended the day before, not wide, not valid, no kind, unread, on promotion with nothing counting, and a deal with no two-place price.
3. **A whole site, before and after.** The day of 30 November 2026 was built twice from the same 30 days of tables: once with the code as it stands, once with this design patched in. The patch is the query, the point's two changes, the tracked days reading the price, and the closed days judged by value. All 27,489 files are the same byte for byte: the 25,439 product pages, the nine store pages, the front page, the record page, the browse pages, the search pieces and the word index. The forecasts file's 29,720 rows are the same (one SHA-256). No past row carried its promotions in the second build, and nothing asked for them.
4. **The same at 91 days,** on the stand-in tables, with every store type forecasting: all 27,489 files the same, and the forecasts file's 40,771 rows.

That was a prototype in a measuring harness. The built code repeats each step:

- **The suite:** the price rule's clause tests, the as-before test over random histories, and the golden 90 days. The golden pins every built day's written files and every file its run leaves on the site and in the scoring summaries. It must pass with no repin.
- **Every real row:** the as-before test pointed at the Mac's synced tables (`scripts/sync.sh` brings them under `data/tables/`) by an environment variable; skipped without it. About 65 s for 30 days of tables. Run before the merge, and again whenever DuckDB's version or the rule changes.
- **A whole real day:** the latest published day built on the Mac at the commit before and at the new one, from the same synced tables, into two folders; `diff -r` finds nothing. The Mac's build never freezes, so it does not stop on the day's frozen forecasts.

In Lambda the same day cannot be run twice across a deploy. Every forecast row names the code that made it, and a rerun of a frozen day at other code is refused (`src/shopper/freeze.py:17-21`). Lambda's before and after are therefore read across mornings (below).

## Tests and planted bugs

The rule now has clauses in SQL. Each gets a row that it alone decides, and a planted bug that only that row catches.

**The price, through real tables** (`tests/test_history.py`, which already writes small items tables):

| Row | Expects | Planted bug it catches |
|---|---|---|
| listed 4.995, no promotion | 5.00 | the listed price not rounded; rounded down |
| listed 4.994 | 4.99 | rounded up always |
| two promotions counting, 4.50 and 4.20, listed 5.00 | 4.20 | the highest counting price; the listed price alone |
| one counting at 5.50, listed 5.00 | 5.00 | the promotion's price whatever the listed price |
| a lower promotion at some stores only | the listed price | `wide` not asked |
| a lower promotion whose price was not read, beside one counting | the counting one's price | `valid` not asked |
| a lower promotion with no kind | the listed price | the kind not asked |
| a promotion that starts that day; one that starts the day after | its price; the listed price | the start not asked; `<` for `<=` |
| a promotion that ends that day; one that ended the day before | its price; the listed price | the end not asked; `<` for `<=` |
| a promotion that ran on the row's day and ended before the build's day | its price | promotions judged on the build's day, not the row's |
| on promotion, nothing counting | no price | the listed price given |
| on promotion, one counting | its price | the two branches in the other order |
| promotions not read that day | the listed price | an unread day read as a sale day of unknown price |
| a counting deal with no two-place price, listed 5.00; the same beside one at 4.10 | 5.00; 4.10 | the day read as unknown |
| a price of 4.20 | the text "4.20", two places kept | the price's places dropped in the stream |

**The stream** (`tests/test_history.py`):

- A past day's point carries no promotions (None). Today's carries them: `()` when it has none or they were not read. Planted: every row's promotions sent; today's not sent; sent from the day after.
- Asked for every day's, every point carries them, with the same prices.
- **As before:** `verdict.day_price` as it stands today is kept in the tests, the way `_pairs_before` is (`tests/test_history.py:394-429`). It is compared with the stream's price for every point of two chains' random tables of 91 days.
- **The generator's fix:** the random promotion in `tests/shopper_random.py:55` writes a fixed two-place price (4.49) beside a random exact one. It changes to write the exact price to the agora, as `shopper.items` does. Otherwise the comparison fails on the test's own data.

**The verdict** (`tests/test_verdict.py`): the helpers that make a point from promotions fill its `day_price` through the kept rule, so S2 to S8's tests stand as they are. `tracked` takes the point's price and its on-sale flag. Planted: the listed price taken for the day price; a day's price taken from another day's point.

**The forecast** (`tests/test_forecast.py`): the closed-day tests compare days and values; the evidence's tests stay on `outcome()`. The as-before test for `closed_days` (`tests/test_forecast.py:659-689`) compares values. A new test makes a pair as the pass gives it, past promotions None, and asks for the forecasts: the same rows as with them carried. The planted bugs on the window's rules are re-anchored to the split code.

**Scoring** (`tests/test_score.py`): `test_a_frozen_day_scored_through_load` (`tests/test_score.py:281-299`) already scores a past day's evidence through real tables. Planted: scoring asking for today's promotions alone.

**The build** (`tests/test_shop_build.py`, `tests/test_golden_90.py`): no new rule. The golden's pin proves that all of it together moves no byte.

The coverage floor of 95% needs nothing new: no branch is added that a test above does not run. About 25 to 30 planted bugs are new and four move. That is an estimate; the rule is one for every clause.

## Figures after

All on the Mac, DuckDB at 2 threads and 1,200 MB, building 30 November 2026. Seconds are the estimate as if all on the performance cores. "Prototype" is this design patched into the measuring harness, not built code. Each pair was run back to back on the same afternoon, with the Mac busy (load averages 3 to 6), so the 30-day figure for the code as it stands is higher than the morning's 115.4 s.

| | 30 days | 91 days | |
|---|---|---|---|
| The pass, as the code stands | 133.8 s | 303.9 s | measured |
| The pass, prototype | 94.5 s | 192.9 s | measured |
| Less | 39.3 s (29%) | 111.0 s (37%) | measured |
| The stream alone, CPU seconds (as it stands / design / no promotions at all) | 29.9 / 11 to 14 / 7.5 | 101.4 / 40 / 28.0 | measured |
| DuckDB's sort at the first pair, in memory and spilled | 848 → 609 MiB, none spilled | 1,626 → 1,221 MiB | measured |
| Spill files | 54 → 0 MiB | 867 → 345 MiB | measured |
| Peak memory during the pass | 1,395 → 1,143 MiB | 1,611 → 1,525 MiB | measured |
| The pass in Lambda | about 140 s where 30 November took 197.1 s | about 310 to 330 s, against 480 to 535 | estimated |
| The whole run in Lambda, scoring included | about 55 to 65 s less | about 540 to 640 s, against 730 to 820 | estimated |
| With the chart's cut as well (its own estimate, 75 to 80 s) | | about 460 to 570 s, before the word index's 40 s | estimated |

- **Growth.** The pass grows by about 1.6 to 1.8 s a day on the Mac after the change, against about 2.8 to 3.1.
- **Memory at 91 days falls little: 86 MiB.** The sort still reaches DuckDB's 1,200 MB, later (at about day 75, not day 30), and DuckDB holds what its limit lets it. The sort shrinks by less than the promotions' bytes because a column that is NULL on past rows still takes its fixed room in each sorted row, and the price is a column more. At 30 days the peak falls 252 MiB.
- **With a 600 MB limit on the pass's DuckDB as well,** at 91 days: peak 875 MiB, the pass 202.9 s, spill files 654 MiB (measured, one run; 10 s more is inside the 5% spread between runs).
- **Lambda's seconds** are the Mac's times 1.6 to 1.7, the ratio of the mornings since 26 November. Whether the ratio holds for the work that remains is UNVERIFIED until the first morning.
- **Lambda's `Max Memory Used`** read 2,013 MB on 30 November, about 550 MiB above the Mac's peak for reasons not known. What it reads after the change is UNVERIFIED. The owner's bar was 2,700 MB then; it is 3,500 since 24 December 2026.

## Shipping, and going back

**Order of build.**

1. The stream: the query, the point, the clause tests, the kept rule and the as-before test, the generator's fix.
2. The verdict, the forecast's closed days and scoring moved onto it, with their tests.
3. The planted bugs; the full suite; the golden with no repin.
4. On the Mac: every real row, a whole real day before and after, and the timing at the days the archive then holds.
5. A review by a fresh reader who has not seen the build's reasoning.
6. The docs' figures.

**Deploy,** on the owner's go, after a morning's site run has published. The new code then first runs the next morning, and the day between is there to go back in. The function's code alone changes: no parameter, no template line, no table. The steps are the runbook's ([operations.md](operations.md), "Deploying the function").

**The first morning is read for:**

- the summary: no alert, `promotions_errors` empty, the pages' count a few more than the day before, the forecasts' status `frozen`;
- `step pass`: about 30% below the morning before, about 55 to 70 s; `step build` and `step total` lower by the same;
- `Max Memory Used`: read, not predicted;
- each store page's headline (N of M promotions are deals) against the day before's: a day's drift, no jump;
- one product page with a sale in its chart: the notch, the "usually" line and the reason, as the day before.

Then, on the Mac, that morning's day is synced, built at both commits and compared (the proof's third step, on the live day).

**Scoring's first morning** is about 14 December: the first frozen day, 30 November, and 14 days. That run is the first in Lambda to score at all, under either code. Its scores file's `first_day` and `promotion_id` columns are read that morning.

**Going back:** deploy the commit before. Nothing else needs undoing. The change writes nothing new anywhere, and the forecasts frozen under it stay valid records, each row naming its code.

## Cost

Lambda, at il-central-1's arm64 rate of $0.0000140001 a GB-second ([operations.md](operations.md), "Sizing") and the function's 3,008 MB: each second of the daily run costs about $0.0012 a month, before any free tier.

| | The run | A month |
|---|---|---|
| 30 November, as measured | 411.2 s | $0.51 |
| The same day after the change (estimated) | about 350 s | about $0.44 |
| 91 days, as the code stands (estimated) | 730 to 820 s | $0.90 to $1.01 |
| 91 days, after the change (estimated) | 540 to 640 s | $0.67 to $0.79 |

About $0.07 a month less now and about $0.22 less at 91 days. Nothing is added: no table, no S3 write, read or storage, no new resource. The proof runs on the Mac, at no cost. The money is not the reason; the 750 s bar is.

## Calls made in this design (the owner can overturn any)

1. The price is worked out in the query, not stored (section 1).
2. The query reads the struct's two-place `price`, not `price_exact`. `deals.py` says a deal read back takes its price from the exact text and never from the two-place one, which is for the eye. That rule is for rebuilding a deal, whose checks need the exact price. S1 is defined on the figure as shown, and the two-place price is that figure, written by the same function; the dbt layer already reads it so. Parsing the exact text in SQL was measured: equal on every row, 3.5 s of CPU more at 91 days.
3. `verdict.day_price` leaves the code and is kept in the tests as the code as it stood, the project's way of proving a speed-up. Kept in `src/`, it would be a second statement of the rule that no build reads.
4. A past point's promotions are None, not `()`.
5. `closed_days` gives values, not whole outcomes.
6. The cuts under "Out" stay out.

## The owner's answers (30 November 2026)

1. The 600 MB limit: later, on its own.
2. The deploys: one each.

The questions as they were put:

1. **The 600 MB limit on the pass's DuckDB: in this change, or later on its own?**
   - *In:* one more setting on the pass's connection, with its test. On the first morning `Max Memory Used` should fall further (on the Mac at 91 days: 875 MiB against 1,525), if Lambda's figure follows the process, which is not known. That morning's seconds then cover two changes at once. One of them is a spill of about 650 MiB on Lambda's `/tmp`, whose speed nobody has measured.
   - *Later (the design's call):* the first mornings show this change alone. `Max Memory Used` is expected level or a little lower, and stays under 2,700 MB on the present projection. If it climbs toward the bar, the limit ships as a small change read on its own morning.
2. **One deploy with the chart's cut, or one each?**
   - *One each (recommended):* two mornings; each cut's saving in Lambda is read by itself, and going back names one change.
   - *Together:* one deploy and one morning; the saving is read as a sum, and only the Mac's figures say which cut gave what.
