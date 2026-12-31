# The whole deal, "2 for ₪149.85" (q101 step two, with q71) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "production, a live public portfolio site; a small change to how a promotion is read and one line of words."

**Goal:** a product on "the second at half price" or "1 + 1" shows the whole deal and a verdict where the chain's fields give it, and every sale by the unit for two or more says "2 for ₪26.00" in place of "When you buy 2".

**Architecture:** the morning's reading learns to price the whole deal, writing it into the fields an ordinary "2 for ₪26" already uses, so nothing after it changes. Then one function of words writes the total. After the release, the past days are read again by the same code.

**Tech stack:** Python 3.13, DuckDB, pytest; dbt-core 1.12.6 for the analysis tables' tests. No new dependency, no script or stylesheet edit.

**Spec:** [whole-deal.md](whole-deal.md), approved 30 December 2026: the total alone, no new sentence in the method page's dated note. Executors read both.

## Premises checked (30 December 2026)

| Premise | Result | Source |
|---|---|---|
| The design's code references, main 55e133c | right | read |
| The further item's price is always in the promotions table | yes: none of the 40,678 priced links on a product of its own condition side, over the 26 days held, lacks the stores' median; all are `RewardType` 10 or 1, none weighed | a query over the tables |
| Largest quantity on a condition side | 5,990; the items table holds a quantity below a billion | the same; items.py:110 |
| The entry already carries what the line needs | yes: `buy`, `per` and `price_exact`, in every entry `conditions` is given | words.py:520, pages.py:310, product.py:258 |
| No planted bug sits on the condition line's words; 11 sit on the reading's lines, 1 on P4's sentence | yes | `scripts/mutation_check.py`, 6,713 entries |
| The golden's U13 has `RewardType` 2 on its priced side | yes, and no real file does; Task 1 makes it 10 | tests/shopper_golden.py:389 |
| The check written for the re-read works | tried on 19 to 25 December, already read again by step one's code: every entry that differs is "now unread", no row's listed price, "on sale" or next sale moved, Rami Levy's 24 December apart | a query over both sets of tables |
| 30 December's raw files are on the Mac, for a preview | yes, all five chains | `data/raw` |
| The plan was reviewed | independently, 30 December, with a throwaway build of Tasks 1 and 2: the expected values, the golden's figures of 30 April and the design's counts came out as written; 4 Important and 7 Minor findings, checked at their sources and folded in, but one (the look beforehand stays at every day, as the design has it) | the review, kept in the project's records |
| How the line looks at phone width | seen in Task 3: no page wider than 390 pixels, the line on one row in the label, the badge and the list | pictures of the built pages |

**Four things settled here, beside the design.** The design adds a golden product that stays unread. This plan does not: U10 already holds "could not be read" in the golden, the forms that stay unread are unit tests, and a past sale day of unknown price is held by tests/test_chart.py and tests/test_product.py. A condition side in two groups ("buy one of these and one of those, get another at half") stays unread too: read as a whole deal it could say a false DEAL; the only one on the 26 days, Carrefour's cup, is unread already (Task 1). The analysis layer compares published pages from the re-read on, by one setting, since listing each earlier page by hand could take some 450 lines (Task 5). And from 30 December 2026 the stored entry of such a deal holds no price, so the re-read's check cannot compare with it on those few days; there it holds the further item's price between ₪0.00 and the listed price (Task 5).

## Owner-run steps

| Step | Task | Cost | Go point |
|---|---|---|---|
| Look at a few pictures of the built pages, phone width | 3 | none | before the merge |
| Merge into main and push | 4 | none | after the final review and a green CI |
| Deploy (a fresh AWS sign-in) | 4 | none | its own go, once the first site run of 31 December's code is read clean |
| The look beforehand: every day since 1 November read on the Mac | 5 | none; about eight hours of the Mac plugged in, in as many sittings as wanted | after the final commit and before the deploy, which waits for a clean one |
| Read the past days again in AWS | 5 | about $3, and up to about 12 hours in the background, both estimates | its own go, the afternoon of the first clean morning |
| Deploy the one sentence taken off the method page | 5 | none | its own go |

## Parallel work

None: Tasks 1 and 2 both edit `scripts/mutation_check.py` and the golden's pin, and Task 2's golden rests on Task 1's.

## Global Constraints

- **Worktree:** `../il-grocery-prices-q101-whole-deal`, branch `q101-whole-deal`, cut from main 55e133c. `PY` is `../il-grocery-prices/.venv/bin/python`; dbt's environment is the main checkout's `.venv-dbt`, linked in the worktree before Task 1. `$LOCK` is the lock script the brief names: `$LOCK <limit in seconds> <command>`.
- **No stored field is added or renamed,** and `kind`, dates, conditions, `stores` and `wide` of an entry stay as they are.
- **No date in the code.** The three constants in `shopper.verdict` and the dated note stay as they are.
- **Untouched:** `git diff main -- src/shopper/static src/shopper/verdict.py src/shopper/forecast.py dbt/models` prints nothing at the end.
- **The words when a price is not read** stay "On sale, but the sale price could not be read".
- **Page words** pass `shopper.words.NEVER`; no "we", "our" or "us" on pages or in docs.
- **Docstrings** that state the old rule are rewritten by the task that changes it: search `src/shopper` and `tests` for "q101", "further item", "second item" and "When you buy".
- **Planted bugs:** one for every new rule, at the end of `MUTATIONS`, named "<the break> (q101 whole)" for the reading, "(q71 line)" for the line, "(q101 method)" for the method page. An older one whose text moved is re-anchored and keeps its name; one retired is named in the commit. Before a commit the task's new entries and every older one it touched are run and CAUGHT, names passed from Python, and `tests/test_mutation_targets.py` passes.
- **Golden repin:** run `tests/test_golden_90.py`; when only the pin fails, `GOLDEN_90_REPIN=1 $PY -m pytest tests/test_golden_90.py -k pinned`; `git diff tests/golden` shows the pages the task names and no other; then the whole file again. Each under `$LOCK 1800`.
- **Heavy runs** (the golden, dbt, planted bugs, a build) one at a time through `$LOCK`. The full suite runs on CI, after the main session's push of the branch at each task's end.
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file.

## Review Focus

1. **A condition quantity too large for the table** ("buy 9999999999"): the deal stays unread, and the chain's other promotions are read. It must not stop the chain. (Task 1)
2. **A real condition beside a "any weight" one** (1 and 0.010): two quantities, so unread. (Task 1)
3. **A plain sale cheaper than the whole deal's price each:** the plain sale is judged, as the lowest price is today. (Task 1)
4. **A club's whole deal with a minimum spend:** "Club members only; 2 for ₪7.00; Minimum spend ₪150.00", in that order. (Task 2)
5. **A total that is not whole agorot:** today's words, never a rounded total. (Task 2)

## Files

| File | Responsibility | Task |
|---|---|---|
| `src/shopper/deals.py` | `whole_deal`, the price of the whole deal from its fields; `total`, what the N cost together | 1, 2 |
| `src/shopper/items.py` | which quantity a promotion's condition side asks, whether the product is on it, the entry | 1 |
| `src/shopper/words.py` | the line | 2 |
| `src/shopper/pages.py` | the method page, P4 and S3 | 2 |
| `tests/test_deals.py`, `tests/test_items.py`, `tests/test_shop_words.py`, `tests/test_product.py`, `tests/test_shop_pages.py` | their tests | 1, 2 |
| `tests/shopper_golden.py`, `tests/test_golden_90.py`, `tests/test_dbt_golden.py`, `tests/golden/golden-90.sha256` | the golden days | 1, 2 |
| `scripts/mutation_check.py` | planted bugs | 1, 2 |
| `docs/store-first.md`, `docs/honest-verdicts.md` | the two lines tests/test_shop_words.py takes its words from | 2 (main session) |
| `docs/shopper-site.md`, `docs/site-look.md`, `docs/two-sided-deals.md`, `docs/whole-deal.md`, `docs/README.md`, `.github/workflows/mutations.yml` | P4, the line's example, the status lines, the count | 3 |

### Task 1: The reading (opus)

**Files:**
- Modify: `src/shopper/deals.py` (new `whole_deal`; the module's docstring), `src/shopper/items.py` (`_needing_more`, `_on_item`, `_struct`, `_rows`; the module's docstring)
- Test: `tests/test_deals.py`, `tests/test_items.py`, `tests/shopper_golden.py`, `tests/test_golden_90.py`, `tests/test_dbt_golden.py`, `tests/golden/golden-90.sha256`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `rate_agrees`, `_checked`, `needs_more`, `StorePrices`, `Deal` (deals.py); `covers` (basket.rules); `number` (shopper.promotions).
- Produces:
  - `deals.whole_deal(item: Mapping[str, str], asked: Decimal, listed: Decimal | None, stores: StorePrices | None) -> Deal | None`: the deal of `asked` + 1 items, or None when the priced link's fields do not give it. Its `buy` is `asked` + 1, `per` "unit", `low` and `high` None.
  - `items._needing_more(con, path) -> dict[tuple[str, str], Decimal | None]`: the promotions step one's rule holds, each with the one whole quantity all its condition links ask for, or None when they differ, sit in more than one group, do not read, are not whole, or would not fit the table with one added (`BUY_LIMIT`).

- [ ] **Step 1: Write the failing tests of `whole_deal`** in `tests/test_deals.py`, with the file's own link helper. `S(x)` is `StorePrices(x, x, x)`.

| Case | Link: reward, MinQty, rate, price | asked, listed, stores | Result |
|---|---|---|---|
| the second at 50% off | 10, 1, 50.00, 49.95 | 1, 99.90, S(49.95) | `Deal(Fraction("74.925"), "unit", Decimal(2), None, None, True, None)` |
| "1 + 1" | 10, 1, 100, 0.00 | 1, 7.90, S(0) | price `Fraction("3.95")`, buy 2, valid |
| "2 + 1", a fraction kept | 1, 1, 100, 0.00 | 2, 35.90, S(0) | price `Fraction("71.80") / 3`, buy 3, valid |
| the kind makes no difference | 2, 1, 50.00, 2.50 | 1, 5.00, S(2.50) | price `Fraction(15, 4)`, buy 2 |
| the stores' median, not the link's own | 10, 1, 50.00, 9.99 | 1, 5.00, S(2.50) | price `Fraction(15, 4)` |
| asks for 2 | 10, 2, 50.00, 2.50 | 1, 5.00, S(2.50) | None |
| its quantity does not read | 10, "", 50.00, 2.50 | 1, 5.00, S(2.50) | None |
| weighed | 10, 1, 50.00, 2.50, `bIsWeighted` 1 | 1, 5.00, S(2.50) | None |
| no rate | 10, 1, "", 5.00 | 1, 5.00, S(5.00) | None |
| free, but a price at some store | 10, 1, 100, 0.00 | 1, 5.00, `StorePrices(0, 0, 1)` | None |
| the rate and the price disagree | 10, 1, 50.00, 2.40 | 1, 5.00, S(2.40) | None |
| no stores' price; no listed price | 10, 1, 50.00, 2.50 | stores None; listed None | None, None |

- [ ] **Step 2: Run them and watch them fail.** `$PY -m pytest tests/test_deals.py` → "cannot import name 'whole_deal'".
- [ ] **Step 3: Implement `whole_deal`.** Total = `asked` × `listed` + `stores.median`, the price each kept as a `Fraction`, then `_checked`, so P4's range holds for it too. At a rate of 100 the stores' highest must be 0; otherwise `rate_agrees` with the median.
- [ ] **Step 4: Run them and watch them pass.**
- [ ] **Step 5: Write the failing tests of the entry** in `tests/test_items.py`, through `_at_sheli`, `_sides`, `_buy` and `_half` (listed 5.00). `WHOLE = (Decimal("3.75"), "15/4", None, None, True, None)`.
  - `test_a_product_on_both_sides_of_a_deal_is_priced_as_the_whole_deal`: today's test of 7290014637191's shape, now `WHOLE`, `buy` 2, `valid_deals` 1, every other assertion as it stands.
  - Of `test_every_form_of_a_two_sided_deal_has_no_price`, "free at 0.00" moves to a test of its own: `(Decimal("2.50"), "5/2", None, None, True, None)`, `buy` 2. The three forms with no rate stay `UNREAD`.
  - `test_a_condition_asks_from_one_up_…`: "0.010", "0.99" and "0" stay `HALF`; "1" and "1.00" give `WHOLE`; "2" gives `(Decimal("4.17"), "25/6", None, None, True, None)` with `buy` 3; "", "-" and "1E+5000" stay `UNREAD`, and so do two new ones, "1.5" and "9999999999".
  - After "9999999999": a second promotion on B in the same run is still read. (Review Focus 1)
  - Two quantities: `[_buy(), _buy(B, "2")]` → `UNREAD`; `[_buy(), _buy(B, "0.010", weighed="1")]` → `UNREAD` (Review Focus 2); `[_buy(), _buy(INTERNAL, "2")]` → `UNREAD`; `[_buy(), _buy(B)]` → `WHOLE`.
  - Two groups, A in one and B in the other, each asking 1 → `UNREAD`; the all-zero code of a minimum spend in a group of its own beside A's → `WHOLE`.
  - On the priced side only: the tests with the condition on B, or on a chain's own code alone, stay `UNREAD`.
  - The condition link's stores: at 1 of Sheli's 2 stores, the priced link at both → `WHOLE`; at 1 of 3 (today's two tests) → `UNREAD`.
  - Each store type by its own files: Sheli `WHOLE`, Deal `HALF`.
  - A deal to come: `next_start` as today, `WHOLE`.
  - Through the verdict: today's test keeps its assertions on a form with no rate. A new one, 20 days before without the promotion and the last day with it: `today_price` 3.75, `struct["buy"]` 2, call "deal", saving 1.25, in `checked` and `counted_deal`. With a plain 3.00 beside it, the plain one is judged. (Review Focus 3)
  - `test_another_promotion_on_the_product_keeps_its_price`: its two-sided promotion takes a form with no rate, the rest as it stands.
  - The forecasts test: unchanged but for the stand-in's empty value, `{}`.
- [ ] **Step 6: Run them and watch the new ones fail.** `$PY -m pytest tests/test_items.py`
- [ ] **Step 7: Implement in `items.py`.** `_needing_more` collects each pair's quantities before judging them. The own condition link is one of the promotion's links on the product with `RewardType` 0, its `stores` tested with `covers(stores, listing)`, `listing` being the row's `ChainPrice.listing`. An entry step one's rule holds becomes `whole_deal`'s when the quantity is one, the own link is there and the fields give it; else `needs_more`, as today.
- [ ] **Step 8: Run both files and watch them pass.**
- [ ] **Step 9: The golden.** U13's priced link becomes `RewardType` 10. Worked by hand in the docstring: 8.00 + 4.00 = 12.00 for 2, 6.00 each, on days 117 to 120. So U13 is `("deal", D("8.00"), D("2.00"), "deal-1", 27, 27, None, 3, None)`, 24 days before this sale; N is 6 and M is 9; U13 joins the front list among the 2.00 savings, by barcode; "9 of those products are counted above" and "6 of 9 products on sale are actually deals". `tests/test_dbt_golden.py` takes the same figures: U13's row in `product_deals`, in `UNIVERSE_SHOWN`, N 6 and M 9, and the published files' wrong-on-purpose figures kept one off the right ones. U13's sale runs from 27 April, so on 28 and 29 April Universe is 3 of 4: `front(3, 4, …)` in the two site-day files at tests/test_dbt_golden.py:801 and :804, and in their docstring's lines, since those pages must differ by one thing alone. What moves in the pin: U13's page, Universe's store page, the front page, `site-days/2026-04-27.json` to `2026-04-30.json` and the day lines; anything else is explained before the repin.
- [ ] **Step 10: Repin, then the dbt golden** (`$LOCK 1800 $PY -m pytest tests/test_dbt_golden.py`), both green.
- [ ] **Step 11: Planted bugs.** Re-anchor those of the 11 on the reading's lines whose text moved; the three that write `frozenset()` for the promotions held write `{}`, so that they are caught by a wrong price and not by a crash. Run too "a listed store page's rows not read (q28 checks published)" and "a listed store page's promotions count not read (q28 checks published)". New: the total without the condition's items; N equal to the quantity asked; the rate not asked for; the rate and the price not compared; free with a price written; a link asking for 2; a weighed link; the link's own price for the stores' median; the first of two quantities taken; two groups taken for one; a quantity that is not whole; one too large for the table; the product on the priced side only; the condition link at any number of stores; exactly half the stores refused; a further item's range kept on the entry.
- [ ] **Step 12: Commit.** "A deal on a further item is read as the whole deal where the fields give it (q101)"

### Task 2: The line and the method page (opus)

**Files:**
- Modify: `src/shopper/deals.py` (`total`), `src/shopper/words.py` (`conditions`; the module's docstring), `src/shopper/pages.py` (P4, S3)
- Test: `tests/test_deals.py`, `tests/test_shop_words.py`, `tests/test_product.py`, `tests/test_shop_pages.py`, `tests/test_golden_90.py`, `tests/golden/golden-90.sha256`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `deals.deal_from_row(struct) -> Deal`; an entry whose `buy` and `price_exact` may be a whole deal's (Task 1).
- Produces: `deals.total(found: Deal) -> Decimal | None`: what the N cost together, when the deal is by the unit, `buy` is a whole number of 2 or more, a price is there, and price × `buy` is whole agorot; else None.

- [ ] **Step 0 (main session): two docs the tests read.** docs/store-first.md:102 and docs/honest-verdicts.md:87 say "2 for ₪26.00" where they say "When you buy 2"; committed before Step 1. The two tests (tests/test_shop_words.py:350 and :929) give their entries the price ₪13.00.
- [ ] **Step 1: Write the failing tests.**
  - `total`: 13 each for 2 → `Decimal("26.00")`; `Fraction(10, 3)` for 3 → `Decimal("10.00")`; `Fraction("74.925")` for 2 → `Decimal("149.85")`; for 1, for 1.5, by the kilogram, `Fraction(1, 3)` for 2, and no price → None.
  - `conditions`: `["2 for ₪26.00"]`; `["3 for ₪10.00"]` at 10/3; `["When you buy 1.5 kilograms"]` unchanged; for 1, `[]`; a total not whole agorot → `["When you buy 2"]` (Review Focus 5); a club's, with a minimum spend → `["Club members only", "2 for ₪7.00", "Minimum spend ₪150.00"]` (Review Focus 4). The files' entry helpers gain the fields a stored entry has.
  - The label, the badge and the store page's row each say it: the tests that say "When you buy 2" or "When you buy 3" today (tests/test_shop_words.py:514, :970, :991; tests/test_product.py:809-810, :866, :1119; tests/test_shop_pages.py:496) take the new words at their own prices, "2 for ₪6.00" at ₪3.00 and "2 for ₪7.00" at ₪3.50. The fold-out's "Deal price ₪3.00 per unit, buy 2" stays.
  - The method page: P4 holds, word for word, `A deal on a further item ("the second at half price", "1 + 1") is read as the whole deal, "2 for ₪149.85", when the fields give the further item's price or say it is free; otherwise ("3 + 1 free" at one chain) its price is not read. Where such a deal spans several products, the price shown is for buying this product alone.`; S3's example is `"2 for ₪26.00"`; "When you buy 2" is nowhere on the page; the dated note's test passes unedited.
- [ ] **Step 2: Run the four files and watch them fail.**
- [ ] **Step 3: Implement.** `conditions` writes `f"{plain(buy)} for ₪{money(total)}"` where `total` gives one, today's words where it gives None.
- [ ] **Step 4: Run them and watch them pass.**
- [ ] **Step 5: The golden.** U8 reads "2 for ₪9.00", U13 "2 for ₪12.00", on their pages, badges and Universe's store page; G4 keeps "When you buy 1.5 kilograms". Repin: those pages, `method.html` and the day lines, no other.
- [ ] **Step 6: Planted bugs.** The total from the price shown, not the exact one; a kilogram's deal given a total; a part quantity given one; a total rounded to fit; "When you buy N" kept beside the line; the line after the minimum spend; P4 without the whole deal, without what stays unread, without the several-products sentence; S3 with the old words. The older "P4 without a deal of two sides (q101 words)" is re-anchored.
- [ ] **Step 7: Commit.** "A sale for two or more says its total, \"2 for ₪26.00\" (q71)"

### Task 3: The docs, a real day built, and the final review (main session)

- [ ] **Step 1: Docs.** `docs/shopper-site.md`, P4: a dated amendment with the design's four tests, in place of "nor is the price…read" for the deals now read. `docs/site-look.md:161`: "2 for ₪26.00". `docs/two-sided-deals.md`: step two points to whole-deal.md. `docs/whole-deal.md`: built, with what the build found. `docs/README.md`: the two new files, if it lists its neighbours. The planted-bug count in `.github/workflows/mutations.yml`.
- [ ] **Step 2: Build 30 December twice from the same files,** with main's code and the branch's, in the session's scratch folder, every table on the Mac read only: the five extractions, then the site, as step one's build did (its scripts are in the project's records). Expected, from the design: 257 parts with a page gain a price, 49 DEAL, 9 NO DEAL, 199 "On sale most days"; N 5,544 to 5,589 and M 30,633 to 30,878; "2 for" on 19,829 parts plus the 257; the forecasts' rows the same but for the column that names the code. Any other figure is explained before going on.
- [ ] **Step 3: Pictures at 390 pixels** for the owner: 7290014637191 (Carrefour City), 8718951603424 (Rami Levy), 7296073756491 (Shufersal Deal), and Rami Levy's store page.
- [ ] **Step 4: Push the branch; CI green** on the exact commit.
- [ ] **Step 5: The whole-branch review** by a fresh Fable reviewer, with the design, this plan and the diff; its findings checked at the source, fixed, CI green again.

### Task 4: The release (main session; each go the owner's)

- [ ] **Step 1: Not before** the first site run of 31 December 2026 (the search and page fixes) is read clean, so that one change is judged at a time; and not before Task 5's Steps 1 and 2 are clean (the owner's order, 30 December 2026).
- [ ] **Step 2: On his go, merge and push;** CI green on main's commit.
- [ ] **Step 3: On his go, deploy** by the project's scripts, after that day's pages are up and before 06:30 Israel time.
- [ ] **Step 4: Read the first morning:** no alert; the counts of Step 2 of Task 3, as they fall that day; the four products of Step 3 on the live pages; two counts that were 0 on 30 December's build: "When you buy N" without "kilograms" on every live product and store page and the method page, and a total beside "a kilogram" on the product pages; memory and time beside the day before. And one look at a Carrefour flyer or shelf: of its 13 promotions read as whole deals over the 26 days, 12 name no such deal in words.
- [ ] **Undoing it:** the design, "The first day, and undoing it".

### Task 5: The past days (main session; the spending on the owner's go)

- [ ] **Step 1: The look beforehand, before the deploy.** The rebuild tool's checkout moves to the release's commit; every day from 1 November is read with "All Runs" and Drain, in ranges the owner's Mac and sign-in allow; the days since, up to the day before the first day, are read before the re-read. The report: nothing under "Not in both", "Prices changed" or "Other", and none at Osher Ad.
- [ ] **Step 2: The check,** a script kept in the project's records, over both sets of tables. For every row, `on_promotion` and `next_start` are equal. For every entry that differs, one of two holds: (a) it is now unread, "needs more than one item"; (b) it is now for N, valid, and its total less N − 1 listed prices equals the price the stored entry held, or, on days from 30 December 2026 whose stored entry holds none, lies between ₪0.00 and the listed price. Rami Levy's 24 December is left out. It prints both kinds by chain and day, since neither proves the count N by itself: on the 26 days with a promotions table, the entries listed across a store type and running are 17,339 read and 5,023 unread, as the design counted. Tried first on 19 to 25 December. Anything else stops the re-read until it is explained.
- [ ] **Step 3: On his go, the re-read, from the afternoon of the first clean morning,** about 260 extractions: the project's re-read script with Shufersal, Rami Levy, Carrefour and Yochananof, 1 November to the day before the first day, Rami Levy's 24 December skipped, the deployed build's fingerprint checked; one run at a time. A run is good when its rows being none or some, its promotions read or not, and each store type's two hole marks are the stored report's; otherwise the script stops. (As it stands the script would stop on good runs of five chain-days: Shufersal's 8 November, Rami Levy's 8 and 9 December, Yochananof's 19 and 20 December.) It takes a chain and a day to go on from. It starts on a fresh sign-in once the day's site run has ended, and begins no run after 11:30; what is left goes on after that day's site run.
- [ ] **Step 4: The next morning:** of the products on such deals, almost none still "On sale most days"; the verdicts near the design's 42 and 215.
- [ ] **Step 5: The tidying:** "Charts may show such prices from earlier days until 29 March 2027." leaves the note, with its two planted bugs on that day and its test, and the golden's pin; the dbt layer gets one setting, `pages_compared_from`, the re-read's day, read in the macro `without_known_store_pages` alone (dbt/macros/published_differences.sql), with a golden case on each side of it and a planted bug; `known_differences` stays as it is. CI, his go, a deploy.

## Deviations

- **Task 1 (30 December 2026).** The plan did not name `tests/test_rebuild_deals.py`, which counts the golden's Universe deals through dbt: 6 and 5 on 30 April and 3 and 2 on the 29th, where it held 5 and 4, and 2 and 1. Found by the task's review. A test of the whole deal from a `RewardType` 10 link, the files' own form, joined `tests/test_items.py`. One clause was added to the docstring of `shopper.verdict` on the day such a deal's price was first not read; its code is untouched.
- **Task 3 (30 December 2026).** 30 December's site, built with main's code and with the branch's, moves as the design counted: 257 parts gain a price; N 5,544 to 5,589, M 30,633 to 30,878, 12 rows new among the lists' first 100; a total on 20,086 labels, "When you buy" left on 290, all by the kilogram; "could not be read" on 55 labels, 300 before.
- **The whole-branch review (30 December 2026).** The branch's reading, run over every promotions table held, gave the design's 17,339 and 5,023, and read none cheaper than its description says. After it, a free further item is held to ₪0.00 at the lowest store as well as the highest. Its advice on the order of the release: on the past as stored, 7 parts (two Shufersal products at three store types, one at Yochananof) say DEAL until the past is read again, so the deploy waits for a clean look beforehand and the re-read starts on the first morning's afternoon. The owner chose this, over a re-read before the first morning.
- **Task 5, Steps 1 and 2 (31 December 2026).** Every day from 1 November to 30 December read again on the Mac: 60 days, nothing to explain. 54,420 entries become the whole deal and 22,182 unread, Osher Ad's none, and on the 26 days with a promotions table the counts are the design's, day by day. It took two sittings, since an AWS sign-in lasted 3 hours 50 minutes. With the past read again N stands 21 above 30 December's published figure, not the design's 35: on the days it had to infer, the design missed Shufersal's "1+1" of mid-November on some products, whose usual price now falls.

## Questions for the owner

None. The four choices beside the design are under "Premises checked".
