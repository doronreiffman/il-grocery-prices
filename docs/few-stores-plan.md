# A sale at few stores is judged by its price (q99) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "production, a live public portfolio site; a small rule change."

**Goal:** a product that few of a store type's stores sell gets the verdict its price gives, DEAL or NO DEAL, with a line under it saying how many stores sell it; the headline counts these deals, and the list leaves them out.

**Architecture:** the headline's count (N) first becomes a number of its own, apart from the list's rows, with no page changed. Then the verdict drops its test on the number of stores and carries the two counts beside whatever the price says, and the product page prints them. The words on the store pages and the method page follow, then the same switch in the dbt layer (the analysis tables on the Mac, compared with the published pages).

**Tech stack:** Python 3.13, DuckDB, dbt-core 1.12.6 with dbt-duckdb, pytest. No new dependency.

**Spec:** [few-stores.md](few-stores.md), approved 28 December 2026: no store count in a badge, no floor on the number of stores. Executors read both.

## Premises checked (28 December 2026)

"The prototype" is a throwaway copy of the branch, outside the repository, changed the way this plan says and run.

| Premise | Result | Source |
|---|---|---|
| The design's file and line references | right at 72bf246 | read |
| Golden product U11 | DEAL, ₪1.00 off its usual ₪5.00, with the line; in N (5 of 8), not listed. It is the golden's only sale at few stores, so none is no deal by price there; unit tests hold that case | the prototype's golden run, every product on every day |
| Golden lines that move | Task 1: none. Task 2: four. Tasks 2 and 3 together: 103 | three golden runs, one for each state |
| Older planted bugs touched, or to be run again | 58, each given to a task below | the prototype and the plan's review, against `scripts/mutation_check.py` |
| The plan was reviewed | independently, 28 December: 3 Important and 8 Minor, each checked at its source and folded in here and in the design | the review, kept in the project's records |
| The dbt switch, and the tests written out below | they pass | the prototype |
| 27 December's pages with the change | N 6,732 of M 30,305, the design's figure; every store page's rows and M as published; the site check passes; 2,750 parts carry the line, 45 of them under the 20-day bar | a build of the prototype, 81 s |
| How the line looks at phone width | UNVERIFIED: no page was opened in a browser | Task 5 |

## Owner-run steps

| Step | Task | Cost | Go point |
|---|---|---|---|
| Read the built pages at phone width | 5 | none | when the pictures are ready, before the merge |
| Merge into main | 6 | none | after the whole-branch review and a green CI |
| Push main | 6 | none | its own go |
| Deploy (needs the AWS sign-in to this project's profile) | 6 | none | its own go: after 29 December's pages are up, finished before 06:30 Israel time on 30 December |

Nothing here spends on a paid service.

## Parallel work

None. Every task edits `scripts/mutation_check.py`, and each rests on the one before.

## Global Constraints

- **Worktree:** `../il-grocery-prices-q99`, branch `q99-few-stores`, cut from main 66ddd77. `PY` is `../il-grocery-prices/.venv/bin/python`; dbt's environment is `.venv-dbt`, linked in the worktree. `$LOCK` is the lock script the brief names: `$LOCK <limit in seconds> <command>`.
- **Three names, one meaning each,** in `shopper.verdict`: `checked` is M, unchanged; `counted_deal` is N, a Deal that passes the 20-day bar; `on_list` is the list, a `counted_deal` whose `sold_at` is None.
- **The first day:** `FEW_JUDGED_FROM = date(2026, 12, 30)` in `shopper.verdict`, `few_judged_from: "2026-12-30"` in `dbt/dbt_project.yml`. If the deploy moves, before the merge or after it, the main session moves both, with the two planted bugs that hold the day and the three days in `tests/test_shop_pages.py`'s test of the note, and repins the golden (the method page prints it). Since 29 December a third constant moves with them; the whole list is in [two-sided-deals.md](two-sided-deals.md), "The first day".
- **The line's words are `shopper.words.sold_at`'s, unchanged.** Never in a badge. No stylesheet or script edit: `git diff main -- src/shopper/static` prints nothing at the end.
- **What does not change:** every day price and usual price, M, who gets a forecast, the site-day file's shape.
- **Docstrings and comments** that state the old rule are rewritten by the task that changes it: search `src/shopper`, `tests/shopper_golden.py` and the tests' own for "S9", "fewer than half", "few_stores" and "same set"; Task 1 also for "deals listed", "all N", "all of them", "every deal of the front" and "on_list" (`pages.py`'s comment on an empty table included: the lead line no longer says why).
- **Page words** pass `shopper.words.NEVER` and hold no "we", "our" or "us". Docs have no "we".
- **Planted bugs:** one for every new rule, named `"<the rule> (q99 <part>)"`, at the end of `MUTATIONS`. Older ones are given below by their line of `scripts/mutation_check.py` at 72bf246: one only re-anchored keeps its name, one replaced or retired is named in the commit. Before each commit the task's new entries and every older one it lists are run and CAUGHT (names passed from Python or as quoted arguments, never through a shell array), and `tests/test_mutation_targets.py` passes.
- **Golden repin:** run `tests/test_golden_90.py`; when only the pin fails, `GOLDEN_90_REPIN=1 $PY -m pytest tests/test_golden_90.py -k pinned`; `git diff tests/golden` shows the lines the task names and no other; then the whole file again. Each under `$LOCK 1800`.
- **Heavy runs** (the golden, dbt, a group of planted bugs, a build) go one at a time through `$LOCK`. The full suite runs on CI, after the main session's push of this branch at each task's end.
- **Subagents** never push, never run `gh`, touch no AWS and write no `.md` file.

## Review Focus

1. **Deals counted, none to list:** the headline says "1 of 3", the table "No deals to show.", with no story, and the page does not break. (Task 1)
2. **The line among the others:** reason, conditions, store line, coming sale, in that order. (Task 2)
3. **New today at few stores:** "New today: no price history yet." and the line, no reason. (Task 2)
4. **No sale judged today** (too few files, not sold, promotions or a sale price not read, no sale): no store line. (Task 2)
5. **The day moved in one place only:** the code's constant and dbt's var are held equal. (Task 4)

## Files

| File (under `src/shopper/` unless it says otherwise) | Responsibility | Task |
|---|---|---|
| `verdict.py` | N and the list; the calls and `sold_at`; the second day | 1, 2, 3 |
| `words.py`, `pages.py` | the headline's N; the reason; the rules, the method page | 1, 2, 3 |
| `build.py`, `siteday.py`, `scripts/time_site_run.py` | N counted, published, printed | 1 |
| `product.py` | the line in the label | 2 |
| `dbt/models/marts/product_deals.sql`, `.yml`; `dbt/dbt_project.yml` | the switch from its first day | 4 |

### Task 1: N, a number of its own (Opus)

**Files:** modify `verdict.py`, `pages.py` (`StoreFront`, `_lead`), `words.py` (`store_lead`), `build.py` (`_Pages`), `siteday.py` (`_column`), `scripts/time_site_run.py` (`one_pass`); test in `tests/test_verdict.py`, `test_shop_pages.py`, `test_shop_words.py`, `test_siteday.py`, `test_shop_build.py`.

**Interfaces:** Produces:

```python
def counted_deal(found: Verdict, pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> bool   # N
def on_list(...the same parameters...) -> bool      # found.sold_at is None and counted_deal(...)
class StoreFront:   # column, ready, rows, then the new field, then checked, days, promotions, products
    deals: int      # N; no default, so every call says it
```

`_Pages.deals: dict[str, int]` stands beside `_Pages.checked`, added to with `counted_deal`. The headline, its bold numbers and the site-day file's `deals` read `front.deals`; `time_site_run.py` prints `sum(pages.deals.values())`.

- [ ] **Step 1: Failing tests.** `_front` in `tests/test_shop_pages.py` gains `deals=None`, the rows' count by default. The three calls that build a `StoreFront` by position (`tests/test_shop_pages.py:376`, `tests/test_shop_words.py:656`, `:662`) gain N; `:656` gives 2 with no rows, and its headline says "2 of 3".

```python
# tests/test_verdict.py, in test_the_front_list
thin = replace(deal, sold_at=(1, 4))
assert counted_deal(deal, passing, days, DAY) and counted_deal(thin, passing, days, DAY)
assert on_list(deal, passing, days, DAY) and not on_list(thin, passing, days, DAY)
assert not counted_deal(deal, failing, days, DAY) and not counted_deal(no_deal, passing, days, DAY)

def test_the_headlines_n_is_a_number_of_its_own():                                    # tests/test_shop_pages.py
    two = [_deal_row(code="1"), _deal_row(code="2", price="8.00")]
    page = _storepage(_front(rows=two, deals=7, checked=9))
    assert "today: <b>7 of 9</b> products on sale are actually deals." in page and _table_rows(page) == ["1", "2"]
    none = _storepage(_front(rows=[], deals=1, checked=3))
    assert _lede(none).startswith("At Shufersal Sheli today: 1 of 3 products on sale is actually a deal.")
    assert "No deals to show." in none and "One of today's deals" not in none
```

  - `tests/test_siteday.py`, `test_the_files_n_is_the_fronts_own_and_its_rows_those_shown`: Sheli's front given `deals=3` with its two rows publishes `deals` 3 and two rows.
  - `tests/test_shop_build.py`, `test_the_build_counts_each_store_types_deals_and_checked`: `(fronts[deal].deals, fronts[sheli].deals) == (1, 2)`.

- [ ] **Step 2: Run** the five files. Expected: they fail on `counted_deal` and `deals`.
- [ ] **Step 3: Implement;** the five files and `tests/test_time_site_run.py` pass (no test reads the timing script's N: say so in the report).
- [ ] **Step 4: The golden pin does not move:** `tests/test_golden_90.py -k pinned` passes, no repin.
- [ ] **Step 5: Planted bugs.** Six new, `(q99 list)`: a deal at few stores listed; the same left out of N; N read from the rows in `store_lead`, in `_lead`'s bold numbers, in the site-day file; a no deal listed (`on_list` to `checked` in the build). Older:
  - 3604, 3642: their replacements build a `StoreFront` by position and gain the new field, `len(shown)` and 0.
  - 3608, a no deal counted in N: re-anchored on the new N line, `counted_deal` to `checked`.
  - 3638, 6805: re-anchored on `front.deals`.
  - 6851, a sale that fails S9 listed, and 3586, a no deal on the front list: unchanged, their text now `counted_deal`'s; run them.

  Commit. The list holds 5,867.

### Task 2: Price alone decides, and the line under the verdict (Opus)

**Files:** modify `verdict.py` (`CALLS`, `FAILS_S9`, `Verdict.sold_at`, `_judged`, `_verdict`), `words.py` (`reason`), `product.py` (`_label`); test in `tests/test_verdict.py`, `test_shop_words.py`, `test_product.py`, `test_shop_build.py`, `test_golden_90.py`, and the docstring of `tests/shopper_golden.py`.

**Interfaces:** Consumes: Task 1's. Produces: `few_stores` is no call; `FAILS_S9 = ("same_price",)`, `NO_DEAL_CALLS = ("no_deal", *FAILS_S9)` as now; `Verdict.sold_at` is `(point.listing, today.with_file)` on `same_price`, `new`, `mostly_unknown`, `no_history`, `deal` and `no_deal` when the product's row is not wide, None everywhere else.

`_verdict` works the counts once, on a line of its own after today's price, and hands them to each of its last five returns, so each has its planted bug. `_label` prints a `<p>` with no class wherever `found.sold_at` is set, after the conditions and before the coming sale, in `sold_at`'s words. `reason` loses its first branch.

- [ ] **Step 1: Failing tests.** In `_cases()` of `tests/test_verdict.py` "few_stores" becomes "few stores", expected `("deal", 30)`. The two S9 tests on the number of stores give way to this one:

```python
@pytest.mark.parametrize("call", ["deal", "no_deal", "same_price", "new", "mostly_unknown", "no_history"])
def test_a_product_at_few_stores_is_judged_by_its_price_and_carries_the_counts(call):
    priced = {"deal": "3.00", "no_deal": "4.50"}
    points, more = (([*_history(), _today("5.00", _struct(priced[call]))], {}) if call in priced else _cases()[call])
    days = _column_days(**more)
    days[(COLUMN, DAY)] = replace(days[(COLUMN, DAY)], included=9, with_file=4, counted=3)
    wide, half, few = (verdict(_pair([*points[:-1], _narrow(points[-1], listing=n)]), COLUMN, days, DAY) for n in (4, 2, 1))
    assert (wide.call, wide.sold_at) == (call, None) and half == wide      # exactly half the stores is enough (B6)
    assert few == replace(wide, sold_at=(1, 4))
```

  - `test_no_store_count_without_a_counting_sale`: the six other calls of `_cases()` that are in `CALLS`, the last point narrowed: the call as before, `sold_at` None.
  - `test_s9_comes_before_new`: at the listed price, new or not, narrow or not, `same_price`; new at 3.00 and narrow, `new`; each narrow one with (1, 4).
  - `test_random_histories_keep_the_rules`: with a counting sale, `same_price` exactly when today's price is not below the listed price as shown, and the two counts exactly when the point is not wide; without one, None. Calls met with the counts include deal, no_deal and same_price.
  - `tests/test_shop_words.py`: a deal with `sold_at=(20, 74)` keeps its own reason, "Usually ₪9.90, sales included (1 day tracked).", and its badge names no store count, "Carrefour City · ₪8.90 · DEAL · ₪1.00 off"; `few_stores` leaves every list of calls.

```python
@pytest.mark.parametrize("price, known, shade, said, why", [                           # tests/test_product.py
    ("7.00", 1, "deal-2", "At Shufersal Deal: <b>DEAL · ₪3.00 off</b>", "Usually ₪10.00, sales included (90 days tracked)."),
    ("9.50", 1, "no-deal", "At Shufersal Deal: <b>NO DEAL</b>", "Only ₪0.50 below its usual ₪10.00 (90 days tracked)."),
    ("10.00", 1, "no-deal", "At Shufersal Deal: <b>NO DEAL</b>", words.NO_LOWER),
    ("7.00", 0, "none", "New today: no price history yet.", None)])
def test_a_product_at_few_stores_says_so_under_its_verdict(price, known, shade, said, why):
    pair = _pair(DEAL, _listed("10.00") if known else {DAY: "10.00"}, on=[DAY], next_start=DAY + timedelta(days=9),
                 promotions=[_struct(price, restrictions=["club"])])
    head = f'<p class="verdict">{said}</p>' + (f'<p class="reason">{why}</p>' if why else "")
    line, coming = "<p>Only 5 of 20 Shufersal Deal stores sell it.</p>", "<p>A sale starts on 29 November</p>"
    for found, middle in ((_narrow(pair), line), (pair, "")):
        page = _render(_covered({DEAL: "שם"}), {DEAL: found})
        assert _label(_sections(page)[DEAL])[:2] == (shade, f'{head}<p class="conditions">Club members only</p>{middle}{coming}')
        assert page.count("stores sell it") == bool(middle)            # once in the part, never in the badge row
```

  - `test_a_sale_s9_does_not_judge_keeps_the_rest_of_its_part` and its twin in `tests/test_verdict.py` keep their `same_price` half alone. In the badge row's order test Shufersal Deal's product becomes a wide one on sale at its listed price; a deal of ₪3.00 at few stores stands before a wide one of ₪2.00. `test_the_badge_class`: the narrow deal is `deal-2`.
  - `tests/test_shop_build.py`, `test_the_build_counts_each_store_types_deals_and_checked`: at Deal N is 2, the rows are product 1 alone, checked 3; product 6's page says "DEAL · ₪4.00 off" with its reason and the line.
  - The golden, U11: `("deal", D("5.00"), D("1.00"), "deal-1", 27, 27, None, 0, None)`, `sold_at == (1, 3)`; `counted_deal` holds for U2, U3, U7, U8 and U11; the front list and M's eight stay; its part says "DEAL · ₪1.00 off", "Usually ₪5.00, sales included (27 days tracked)." and "Only 1 of 3 Shufersal Universe stores sells it."; Universe's headline says "5 of 8".

- [ ] **Step 2: Run** the four unit test files. Expected: they fail on `few_stores` and the missing line.
- [ ] **Step 3: Implement;** the four files pass.
- [ ] **Step 4: The golden repin.** Four lines: `day/2026-04-30`, `site/p/2000000000268.html`, `site/site-days/2026-04-30.json`, `site/store/shufersal-universe.html`.
- [ ] **Step 5: Planted bugs.** Fourteen new. `(q99 verdicts)`: the counts dropped at each of the five returns; the counts on a product most stores sell. `(q99 label)`: a deal's reason giving the store count; a badge naming it; the line missing on a deal, on a no deal, under a plain line; the line before the conditions; the line after the coming sale; the build's N read from its rows. Older:
  - 6777 and its golden twin 6786: replaced by "the old test put back (q99 verdicts)" and "the old test put back, in the golden (q99 verdicts)", a product not wide returned as `same_price` before its price is judged.
  - 6783: replaced by "new today said before a sale that takes nothing off (q99 verdicts)".
  - 6784, 6837: retired, the call and the order they broke being gone.
  - 6785, 6852 to 6854: re-anchored.
  - 6855: its replacement is `("no_deal",)`. 6905 to 6907: theirs name `same_price` alone.
  - 6862, the two reasons swapped: replaced by "a sale that takes nothing off given no reason (q99 label)".
  - 6778 (exactly half the stores), 6848 to 6851, 6856 to 6861, 6866 to 6868, 6884, 6898: unchanged; run them, since the tests that caught them change.

  Commit. The list holds 5,879.

### Task 3: The words on the store pages and the method page (Sonnet)

**Files:** modify `verdict.py` (the constant), `words.py` (`STORE_RULES`), `pages.py` (`judged_note`, `store_rules`); test in `tests/test_shop_words.py`, `test_shop_pages.py`, `test_shop_build.py`.

**Interfaces:** Produces: `FEW_JUDGED_FROM: date` beside `JUDGED_FROM`; `judged_note() -> tuple[str, str]` as now, read from both constants as the page is built.

**The words, exactly** (numbers and quoted lines from the code's constants, as now):

- **`STORE_RULES[3]`:** "It is a deal when its sale price is below its price without the sale and today's price is at least ₪1.00 below what it usually costs; a promotion for club members or for buying 2 counts too, its condition from the chain's fields named beside it."
- **`STORE_RULES[5]`:** "Deals are listed by the shekels saved, biggest first; the top 100 are shown. A deal on a product that fewer than half the stores sell still counts as a deal, but is left off the list. Every product is a search away."
- **S4:** "…; with one counting, No deal when today's price is not below the listed price, both as shown ("The sale price is no lower than the regular price.");", the three plain lines as now, then: "When a promotion counts today and fewer than half the column's stores with a price file list the product (P1), the product page also says how many do, under the verdict or the plain line ("Only 20 of 74 Carrefour City stores sell it."); that changes no verdict.", then the note's first sentence.
- **"The front page's list.":** "A product is listed there when its verdict there is Deal (S4), it has a listed price there on at least 20 of the 30 days before the page's day, counting the days the column has a record (P6), and at least half the column's stores with a price file list it that day (P1)." And in place of "The headline counts the same set: in …": "In the headline, "At Carrefour Market today: N of M products on sale are actually deals. Based on D days of prices.", N is every product whose verdict there is Deal and that passes the same bar of days, listed or not, M every product with a promotion counting today (S3) that passes the same bar, a No deal with no saving among them (S4), and D …". The rest as now, the note in full where it stands.
- **The note:** "From 10 December 2026, a sale is a Deal only when the sale price is below the listed price that day; otherwise it is No deal." Then: "From 10 December 2026 to 29 December 2026, a sale was also No deal when fewer than half the store type's stores with a price file listed the product that day; before 10 December 2026 neither test applied. M counts the same way throughout. So N is not like for like across 10 December 2026, or across 30 December 2026." The days are `JUDGED_FROM`, `FEW_JUDGED_FROM` and the day before it. (The words as this plan built them. The note changed on 29 December 2026, before it went live, with a third day, `TWO_SIDED_UNREAD_FROM`: [two-sided-deals.md](two-sided-deals.md), "Deviations".)

These source texts stay as they are, on one line, since planted bugs hold them: `its condition {FROM_FIELDS} named beside it`, `f"rests on. {judged} {before} On a day with too "`, `return (f"From {day}, a sale is a Deal`, `f"{judged}"),`. The anchors of 2571 and 3654 sit in sentences this task rewrites too; `tests/test_mutation_targets.py` names any left stale.

- [ ] **Step 1: Failing tests.**
  - `test_the_store_pages_words` pins the two rules; `test_the_fold_outs_rules_are_the_designs`, in place of `test_the_fold_outs_deal_rule_names_s9s_two_tests`, finds `STORE_RULES[3]` up to its semicolon and the whole of `STORE_RULES[5]` in `docs/few-stores.md`.
  - `test_the_method_page_says_when_a_sale_is_judged_and_dates_the_change`, with `_judged_note(first, last, day)`: S4 holds the words above and ends with the note's first sentence; the page holds the whole note once and its first sentence twice; with the constants set to 3 January and 1 February 2027 the note says 3 January, 31 January and 1 February 2027, and neither of the code's own days is left on the page.
  - `test_the_method_page_quotes_the_headline_with_its_days`: the list's words above; "The headline counts the same set" is gone.
- [ ] **Step 2: Run** the three files. Expected: they fail on the words.
- [ ] **Step 3: Implement;** the three files pass.
- [ ] **Step 4: The golden repin.** The 91 `day/` lines, `site/method.html` and the 9 `site/store/` pages.
- [ ] **Step 5: Planted bugs.** Six new, `(q99 words)`: the list rule without the deals left off; the list's entry without its half of the stores; N said to be the products listed; the note without its second day; that day written by hand; the old test ended a day late (the day before not taken). Older:
  - 6787, 6864: replaced by "S4 without its line on the stores (q99 words)" and "the fold-out's deal rule without its test (q99 words)".
  - 6788, 6814, 6870: re-anchored.
  - 6789 to 6791, 6838, 6842, 6871, 6872, 6882: unchanged in what they break, re-anchored where a sentence moved; run them, since the two method-page tests that catch them change.
  - 6869, the dated note saying M changed too: re-anchored on "M counts the same way throughout.", dropped.

  Commit. The list holds 5,885.

### Task 4: The dbt layer, from the same day (Sonnet)

**Files:** modify `dbt/models/marts/product_deals.sql`, `product_deals.yml` (the description, the `verdict` column's, the unit tests), `dbt/dbt_project.yml`; test in `tests/test_dbt_project.py`, `test_dbt_golden.py`.

**Interfaces:** Consumes: `FEW_JUDGED_FROM`. Produces: the var `few_judged_from`, and in `product_deals`:

```sql
d.day < date '{{ var('judged_from') }}'
    or ((d.wide or d.day >= date '{{ var('few_judged_from') }}') and d.sale_price < d.listed_shown) as judged
```

- [ ] **Step 1: Failing tests.**
  - `test_the_rule_constants_are_the_python_s`: `found["few_judged_from"] == FEW_JUDGED_FROM.isoformat()`, and `found["judged_from"] < found["few_judged_from"]`.
  - The four unit tests that set `judged_from` also set `few_judged_from: "2026-05-01"`, the day after theirs; their rows do not change.
  - A new unit test, `a_product_at_few_stores_is_judged_by_its_price_from_its_first_day`, `judged_from` "2026-04-28", `few_judged_from` "2026-04-30": 2000000000231 and 2000000000232 wide at 5.00 with no sale on 28 April, not wide on 29 and 30 April, on sale at 4.00 and at the listed 5.00. Each row on 29 April: no deal, no usual price, no saving. On 30 April: 231 a deal, usual 5.00, saving 1.00 (2 days tracked, 2 priced, 1 on sale); 232 no deal, neither figure.
  - `tests/test_dbt_golden.py`: `GOLDEN_VARS` sets `few_judged_from` to the golden's first page day, as it sets `judged_from`; U11 is `(D("4.00"), D("5.00"), D("1.00"), 27, 27, 0, True, "deal")`; Universe has 5 deals of 8, `front(5, 8, …)` in `published` with the same four rows, and `front(5, 7, …)` in the bad rows, so M alone still differs there. The test's name and the docstrings say 5.
- [ ] **Step 2: Run** `$LOCK 900 $PY -m pytest tests/test_dbt_project.py tests/test_dbt_units.py tests/test_dbt_golden.py`. Expected: they fail on the var and the rows.
- [ ] **Step 3: Implement,** the SQL's comments and the descriptions with it: from `judged_from` a sale must be below the listed price, and until the day before `few_judged_from` the product's row had to be wide too. `dbt/tests/published/_published.yml` and `dbt/models/staging/stg_published_store_pages.yml` describe N as the deals on the front list: say it is every deal that passes the bar, listed or not. `store_type_deals` and the comparisons are not edited. The same command passes.
- [ ] **Step 4: Planted bugs.** Three new, `(q99 dbt)`: the switch a day early, a day late, the var not the code's. Older:
  - 6792 to 6795: re-anchored; 6792 drops the wide test on the days that had it.
  - 6796: replaced by "the old test kept past its last day, in the golden (q99 dbt)", `d.wide` alone.
  - 6873, 6874: their replacements take the new predicate. 6797: unchanged; run it.

  Commit. The list holds 5,888.

### Task 5: 27 December's pages, and the owner's read (main session; the read is the owner's)

Nothing here is committed. `$SCRATCH` is a new folder outside the repository; the main checkout's `data/` and `site/` are only read.

- [ ] **Step 1: The folders.** `$SCRATCH/data`: links to the main checkout's `raw`, `manifests`, `forecasts`, `scores`, `names` and to `tables/items`, `prices`, `promotions`, `scored`; `tables/covered` copied, since a build writes the day's file there. `$SCRATCH/site`: copies of `days/`, `forecasts/ledger.csv` and `site-days/` without `2026-12-27.json` (with it the build stops, its numbers being other ones).
- [ ] **Step 2: Build and check,** from the worktree, each under `$LOCK 1200`: `PYTHONPATH=src $PY -m shopper.build --day 2026-12-27 --collected-by 12:03 --data $SCRATCH/data --site $SCRATCH/site`, then `PYTHONPATH=src $PY -m shopper.check $SCRATCH/site`. Expected: "store pages: 6,732 deals of 30,305 checked", "basket day: unchanged", both exit 0.
- [ ] **Step 3: Against the published day.** In the two `site-days/2026-12-27.json` each store type's `front` is equal but for `deals`: Carrefour City 950 to 1,362, Carrefour Market 1,022 to 1,292, Osher Ad 353 to 415, Rami Levy 1,000 to 1,195, the other five unchanged. Any other difference stops the task.
- [ ] **Step 4: The pictures,** with `scripts/frames/frames.js` (its `selfcheck` first), 390 pixels, light, reduced motion; for an open fold-out, the page copied beside itself with `<details open>`, after the check.

| Page | What it shows |
|---|---|
| `p/7290108352443.html` | DEAL · ₪7.00 off at Carrefour City, 1 of 74 stores |
| `p/1230000292009.html` | NO DEAL at Osher Ad, a condition above the line, 1 of 24 |
| `p/7290014637252.html` | a plain line at Carrefour City, 19 of 74 |
| `p/7290000534718.html`, the script off, so every part shows | the pastrami the change began with |
| `store/carrefour-city.html`, closed and open | "1,362 of 3,169", and the fold-out's rules |
| `method.html` | S4, "The front page's list." and the note |

  `frames.js boxes --selector ".say p" --widths 320,390` on the first three: exit 0, no line past the screen's edge.
- [ ] **Step 5 (owner): the read,** of the pictures or the same folder served on the Mac. Asked: does the line read as a detail under the verdict, and is anything in the way at phone width? A change is a fix round, test first, then this task's build again.

### Task 6: Docs, the whole-branch review, live (main session; the owner's steps as marked)

- [ ] **Step 1: Docs.** `honest-verdicts.md`, sections 4 and 6: a pointer to the design, their own text left as it is (tests quote it). `site-look.md`, "The label": the store line between the conditions and a coming sale. `store-first.md`, "The front page's list", and `dbt-layer.md` (the paragraph on `product_deals`; the list of constants): the new rule. `docs/README.md`: the design and this plan. `few-stores.md`: its status, and what the golden holds. `README.md` (two places) and the comment in `mutations.yml`: the counts, from CI's run on this branch. The tests that read these docs pass.
- [ ] **Step 2: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on `git diff main...q99-few-stores`; each finding checked against its source; fixes, then a re-review of the fixes. A fix that changes a page the owner has read is shown again. CI green on the head.
- [ ] **Step 3 (owner's go): merge into main,** once the day is right: if the deploy will not fall between 29 December's pages and 06:30 on 30 December, both constants move first (Global Constraints).
- [ ] **Step 4 (owner's go): push main.** CI green on main.
- [ ] **Step 5 (owner's go): deploy.** First, both constants, and `TWO_SIDED_UNREAD_FROM` since 29 December ([two-sided-deals.md](two-sided-deals.md), "The first day"), equal the date of the next 12:33 run, and the last run's pages are up; if not, stop, move them on main, CI green, then deploy. Expected change set: both functions' code and the DuckDB layer's churn; no schedule, permission or bucket.
- [ ] **Step 6: The first morning,** 30 December, read-only: no alert from this change; the run's seconds and memory, and each store type's M, against the day before; N and M as the two changes of this deploy move them together, this one and [two-sided-deals.md](two-sided-deals.md), on 27 December's prices against the published day: Carrefour City N +411, M -4; Carrefour Market +269, -4; Rami Levy +172, -22; Osher Ad +62, 0; Yochananof -1, -22; Shufersal's four 0, 0; a page of each kind above on the live site; the note's days. After the sync, `dbt run` and then `dbt test` on the Mac ([operations.md](operations.md), "The dbt layer, on the Mac": never one `dbt build`): no failing row is dated 29 or 30 December, which proves the date (Rami Levy's 21 December fails on main as well, its own open question). `few-stores.md`'s status then says it is live, and since when. If 30 December's run fails and is mended with the new code kept, the day stands, since no page of that day exists under the old rule; if the code is rolled back and the day is published on the old rule, both constants move before the next deploy.

## Deviations

- **28 December 2026, Task 2:** four older planted bugs beyond the task's list, 6779 to 6782, were re-anchored, names kept: their text held the comment "S9, 2:", and S9 has one test now. All four caught.
- **28 December 2026, Task 2:** the test of a weighed product's mark took the calls of `_cases()` that are in `CALLS`, so renaming a case dropped it without a word (found by the task's review). Task 3 makes it read every case.
- **28 December 2026, Task 3:** S4's new sentence reworded after the task's review ("With one counting" came right after a sentence on days, and could be read as one day); the planted bug "the dated note saying M changed too (q79 no deal)" is "the dated note without M's sentence (q99 words)", since that is what it breaks now.
- **28 December 2026, Task 6:** the whole-branch review (Fable) found nothing Critical or Important, and four Minor points, all in the docs: Step 6 rewritten above (`dbt run` then `dbt test`; a failed first run; the status to update), and `honest-verdicts.md` dated, with a pointer in section 6 as well.

## Questions for the owner

None open. Both of the design's questions were answered on 28 December 2026.
