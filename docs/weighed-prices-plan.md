# A kilogram's price says so (q81) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every price of today that a product page or a store page writes for a product most of a store type's stores mark `bIsWeighted` 1 says "a kilogram", with or without a sale, and the morning raises one alert when a store type's weighed products fall to none.

**Architecture:** The mark travels from each price file's `<Item>` (`basket.pricefile.Item.weighed`) into a nullable last column of the prices table, then from the rows that count into a true-or-false last column of the items table (W2, W3), with each store type's count in the items report. The site run reads today's marks from today's items tables alone (`History.weighed_today`) into `Verdict.weighed`, and `Verdict.by_kilogram` (W4) is the one question every word, label, badge, cell, fold-out line and the chart's end ask. Every reader that can meet tables of both layouts reads them by column name (`basket.rules.open_day`, the history's view, today's marks, the dbt sources), and the site run's summary carries each store type's count, with one alert when one falls to none (W6).

**Tech Stack:** Python 3.13 standard library; `duckdb==1.5.6` (pinned for the build machine and Lambda); pytest and pytest-cov; `scripts/mutation_check.py`; dbt-core 1.12.6 and dbt-duckdb 1.11.0 in `.venv-dbt`; on the Mac only, Node and Google Chrome for `scripts/frames/`. No new dependency.

**Spec:** docs/weighed-prices.md

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships, the owner's read of built pages before merge.

## How this plan runs

- **Before Task 1** (the controller): on main in the main checkout, commit this plan as `docs/weighed-prices-plan.md`, with its line in `docs/README.md`'s list of build plans and the design's status line naming it (`git status`, then `git add docs/weighed-prices-plan.md docs/README.md docs/weighed-prices.md && git commit -m "A kilogram's price says so (q81), the plan"`). Then `git worktree add ../il-grocery-prices-q81 -b q81-weighed-prices main`, and in it `ln -s ../il-grocery-prices/.venv-dbt .venv-dbt` (the dbt tests need it). The baseline, written in Deviations: the staleness check (read for this plan at ee47289: `4250 none stale`) and CI's run on the branch's first push (README gives 4,031 tests and 4,250 planted bugs on 9 December 2026).
- **One worktree, one task at a time.** Every task edits `scripts/mutation_check.py`, so no two run side by side. Run by superpowers:subagent-driven-development: a fresh implementer a task, a fresh task review a task, the whole-branch review at the end (Task 14).
- **The full suite never runs on this Mac.** After each task's commit the controller pushes the feature branch (allowed without asking; never main); a task's review closes on CI's green run of that commit, its run id in Deviations. Subagents never push, never run `gh`, never touch AWS.
- **Markdown files are the controller's to write** (the harness refuses a subagent's write to a `.md` file). A step that changes one gives the exact edits in its reply and stops; the controller writes them, the implementer then runs the task's checks and commits.
- **Deviations has one writer,** the controller. A step that says "for Deviations" means: put it in the reply.
- **Merge and deploy** are on the owner's go, outside this plan. The words reach the site with the first day whose 12:03 extraction and 12:33 site run both ran the new code (design, section 4); a deploy between the two is safe (Review Focus 1).

## Global Constraints

- The grade binds every task: test-first, a planted bug for every rule, a fresh review per task and of the whole branch, the owner's read of a real day's built pages before merge (Task 13).
- Commits: one per task (fix rounds add their own), each message naming q81 and stating only measured figures. Before each, `git status`; stage the task's files and every file the message names.
- `PY` is `../il-grocery-prices/.venv/bin/python` (the main checkout's); pytest's `pythonpath` (`src`, `tests`) tests the worktree's code. Commands run from the worktree's root.
- `$LOCK` stands for the heavy-run lock command written out in full, `python3 <the lock script's path>`, as each brief gives it; never a shell variable holding it (zsh does not split one into words). Heavy runs (a planted-bug run, `tests/test_golden_90.py`, a dbt golden build outside a planted-bug run, a site build, an extraction, `scripts/time_site_run.py`, a frames run) go one at a time across all worktrees, each through `$LOCK <limit s> <command...>`, the limit at most 1,800 s but for the golden's planted bugs (3,600). Focused test files need no lock.
- pytest already runs with `-q` (pyproject): never add `-q`; read the exit code (0: all passed) and the summary line.
- **W1:** a row is weighed when its `<bIsWeighted>` is exactly "1", not weighed when "0"; anything else, a missing element among them, says nothing (NULL). `bIsWeighted` alone is read, never `UnitQty`, `UnitOfMeasure`, a name or a price (decision 6).
- **W2:** one say a store, over `column_rows` (included stores, kept sub-chains, a price above ₪0.01, GS1 codes): a store marks the product when every row of its that counts says weighed.
- **W3:** a store type's product is weighed when the stores marking it, doubled, are more than the stores listing it; exactly half is not; a store whose rows say nothing still counts among those listing.
- **Per store type** (decision 3): each part and each badge follows its own store type's stores.
- **W4:** a part, its badge and its row in a store's list are by the kilogram when the store type's product is weighed today or the promotion judged today is priced by the kilogram (`struct["per"] == "kg"`). A judged promotion keeps its own `per` for its deal price and "When you buy 0.3 kilograms" (decision 5).
- **W5 and decision 7:** today's prices only. "Last this low … at ₪9.90", "The last sale ended … at ₪9.90", the chart table's Lowest and Highest, the chart's "usually" and its axis stay bare; the size line under the barcode stays as it is (decision 9); a part not sold today gains nothing.
- **The prices report gains no key** (`ExtractReport(**…)`, src/basket/build.py:136). W6's count lives in the items report, never in a file the golden pins.
- Unchanged: `Point`, the promotions table and its `weighed`, a struct's `per`, the site-day file (its `per` stays the judged promotion's, siteday.py:134), the forecasts, the scores. No price, verdict, headline count or forecast moves. No past day is written again.
- `src/shopper/static/search.js` is untouched: `LC_ALL=C grep -c '[^ -~	]' src/shopper/static/search.js` prints 0 and `git diff main -- src/shopper/static/search.js` prints nothing at the end.
- `look.css` is not changed by this plan. If the chart's end needs a rule there, that is the owner's decision (Task 13); a change then carries its copy in docs/site-look.md's appendix (tests/test_look_appendix.py) and moves every HTML line of the golden pin.
- Every datetime time-zone aware; test data never reads the clock: fixed days and times, `gzip.compress(..., mtime=0)`.
- Fixtures keep the portals' real structure, at most three items a file, synthetic prices, names and barcodes. Every price fixture already carries `<bIsWeighted>0</bIsWeighted>` (both layouts; read for this plan); a test that needs a "1" builds inline XML.
- Public page words: the design's, verbatim: "Price today: ₪69.90 a kilogram", "Rami Levy · ₪110.00 a kilogram · on sale at some stores only", "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files", the chart's text alternative "… today ₪69.90 a kilogram.", and the method page's sentence (Task 11). Never "we", "our" or "us"; never a NEVER phrase.
- Docs, this plan included, in plain words with no "we"; public: no pointer to the owner's private notes, no email address, no claude.ai link, no site address.
- **Planted bugs:** each rule's entry in `scripts/mutation_check.py`, `"<what the break does> (q81 <part>)": (TARGET, old_text, new_text)`, added in the task that adds the rule, at the end of `MUTATIONS`; new targets go right before `MUTATIONS = {` under `# A kilogram's price says so (q81: docs/weighed-prices.md)`. Each break leaves its file importable; only pytest's exit 1 counts as caught. A test a task adds gets a planted bug, or the task names the planted bug that already breaks what it holds. An older entry whose text a task moves is re-pointed with the same break and named in the commit message.
- **Running them:** from a Python driver, never a shell array: `$LOCK 1800 $PY -I -c "import subprocess, sys; sys.exit(subprocess.run([sys.executable, 'scripts/mutation_check.py', 'q81 parser', 'q81 prices table']).returncode)"`, each argument a group or a substring of a re-pointed name with no quote mark in it. Expected: every one CAUGHT, exit 0. The check edits files in place: nothing else runs from the worktree meanwhile; a run the harness stops leaves its break in the file: `git diff` and restore before anything else runs.
- **The staleness check** (reads only): `$PY -I -c "import importlib.util as u; s = u.spec_from_file_location('m', 'scripts/mutation_check.py'); m = u.module_from_spec(s); s.loader.exec_module(m); bad = [n for n, ((f, _), old, _) in m.MUTATIONS.items() if (m.ROOT / f).read_text().count(old) != 1]; print(len(m.MUTATIONS), bad or 'none stale', m.duplicate_names(open('scripts/mutation_check.py').read()) or 'no duplicates')"`.
- **The golden repin** (only in Task 11): `$LOCK 1400 $PY -m pytest -p no:cacheprovider tests/test_golden_90.py` expected exit 1 with `test_the_golden_bytes_are_pinned` the only failure; `GOLDEN_90_REPIN=1 $LOCK 1400 $PY -m pytest -p no:cacheprovider tests/test_golden_90.py -k pinned`; the file once more, exit 0; then `git diff -U0 tests/golden/golden-90.sha256 | grep '^[-+][0-9a-f]' | awk '{print $2}' | sort -u` against Task 11's expected list.
- Models: implementers and task reviews on the newest Opus (`opus`); the whole-branch review on Fable (`fable`), or the newest Opus while Fable is at its usage limit, the report naming the swap; a task still open after fix round 3 escalates to Fable.
- Any rule here may be argued: an implementer or reviewer who feels strongly that a rule is wrong names it, says why and what it would do instead, and keeps following it until the controller decides.

## Review Focus

1. **A deploy between the 12:03 extractions and the 12:33 site run:** today's items tables and reports were written before the column. The build must finish, every flag reads as not known, the pages come out as they would with every mark 0, the counts are none and no alert is raised. Test: Task 9, `test_a_day_whose_items_tables_came_before_the_flag_builds_its_pages_as_before`; Task 4, the old-layout case of `test_todays_marks_come_from_todays_tables_alone`.
2. **The dbt layer over a folder no file of which holds the flag** (the Mac's synced tables between the merge and the first morning on the new code), and over one holding both layouts: `dbt build` must pass, the weighed test reading only flagged rows. Test: Task 12, `test_the_dbt_build_reads_tables_of_both_layouts_and_of_the_old_alone`.
3. **The items step over a prices table written before the column** (a script, or a rewrite such as Rami Levy's items tables of 1 to 22 November): every product not weighed, the count 0, no error. Test: Task 3, `test_an_items_table_over_a_prices_table_written_before_the_flag_marks_nothing`.
4. **Rows weighed beside a judged promotion priced per unit** (the design's call 6, none measured on 3 December): the label and badge say "a kilogram", the fold-out's deal stays "Deal price ₪50.00 per unit", the site-day file's `per` stays "unit". Tests: Task 7, `test_rows_weighed_beside_a_unit_promotion` and `test_the_site_day_files_per_stays_the_judged_promotions`.
5. **Today's price at the chart's foot:** with "a kilogram" a third line in the 64-pixel today column, "today" must stay within the chart's 224 pixels; on a phone the unit's box must not cross the screen's edge. Tests: Task 8, `test_a_weighed_price_at_the_charts_foot_keeps_today_inside_the_column`; Task 13's `boxes` run at 320 and 390 pixels.

## Where the design leaves room, this plan decides

The owner can overturn any of these (design, section 10).

- **W2 and W3's query** is `shopper.items._weighed(con, rows="column_rows")`, beside `_names`, over the same view the listed price is worked from: per (column, code, store), `bool_and(coalesce(weighed, false))`; then per (column, code), `2 * count(*) FILTER (WHERE marks) > count(*)`.
- **How a reader meets a table with no flag:** by name, with a typed empty relation so the column is there even when no table holds it: `... UNION ALL BY NAME SELECT NULL::BOOLEAN AS weighed WHERE false`. Checked for this plan on DuckDB 1.5.6 in a scratch folder: one old table gives the column NULL; old, new and a table with its columns in another order read by name; two old tables still give the column. `open_day` builds its view this way; `History.weighed_today` reads today's tables with `union_by_name = true` and the same relation; the dbt staging views add it too (Task 12).
- **Today's marks** are read once per pass by `shopper.build._Pages` when it starts (`history.weighed_today()`), inside the timed pass, so `scripts/time_site_run.py` times them with no change to its calls.
- **`Verdict` holds the row's mark** (`weighed`, W3 today, False with no row today); W4 is the property `Verdict.by_kilogram`.
- **W6:** the count is `ColumnReport.weighed` in each items report (no prices-report key, no pinned file); `ColumnDay.weighed` carries it into the site run (None for a report written before it, or a missing table). "The day before's" is the latest earlier day of the read on which the column has a record and a count, so a missing day or a hole before a chain stops marking hides nothing; a column with no record today (a hole) raises nothing. One alert line names every store type that fell, in `COLUMNS` order: `weighed: none marked today at Osher Ad, 98 on 2026-12-07; Rami Levy, 412 on 2026-12-08`. The summary's `weighed` gives all nine counts.
- **The chart's end:** the price, then "a kilogram" on its own line `WORD_DROP` (14) pixels under it, as a `<text>` with no class (the chart's own small print: 12.5 pixels, the second ink, bold as the column is), then "today" another 14 pixels down. No `look.css` change. Task 13 measures it at 320 and 390 pixels in both themes; a misfit goes to the owner with the shots.
- **The chart table's Today cell:** `₪69.90<small>a kilogram</small>`, which the stylesheet already sets under the figure (`td small{display:block}`), as the dates under Lowest and Highest.
- **The method page's rule** is an entry "Sold by weight." right after P2, uncoded like "The front page's list." (tests/test_shop_pages.py:941-942 pins the coded names' order), holding the design's sentence verbatim.
- **The dbt check** stays one data test, its edges proved by bad rows that are right and fail only a weakened rule, as the dbt golden's other tests are (Task 12).
- **The real day:** both builds of 3 December read scratch data folders, never the main checkout's `data/tables`: "after" extracts the day's five chains on the new code beside 90 days of the old tables (the first morning's mix); "before" is the branch base's code over the day's old tables (Task 13).
- **The basket's 32 barcodes** are read against 3 December's flags and listed for the owner; the basket page does not change (a non-goal).
- **The planted bugs:** 62 new (by task below), 10 older ones re-pointed. About 6 minutes more for each of the weekly run's four jobs, most of it the two golden ones (Task 14 measures nothing here; the estimate is the comment's arithmetic).

## Words this plan adds

- The method page's entry name: "Sold by weight." (the sentence is the design's).
- The alert line (the owner's email, not a page): `weighed: none marked today at <store type>, <count> on <YYYY-MM-DD>`, several joined by "; ".

## File Structure

| File | Responsibility |
|---|---|
| `src/basket/pricefile.py` | `Item.weighed`: the field's text, "" when missing (W1's input) |
| `src/basket/extract.py` | `weighed_mark`; `Row.weighed`; the prices table's last column `weighed BOOLEAN`, nullable (W1) |
| `src/basket/rules.py` | `open_day`: the chains' tables joined by name, `weighed` always there |
| `src/shopper/items.py` | `_weighed` (W2, W3); the items table's last column `weighed BOOLEAN`; `ColumnReport.weighed` (W6's count) |
| `src/shopper/history.py` | the history's view names its columns; `History.weighed_today` (W5); `ColumnDay.weighed`; `stopped_marking` (W6) |
| `src/shopper/verdict.py` | `Verdict.weighed`, `verdict(..., weighed=)`, `Verdict.by_kilogram` (W4) |
| `src/shopper/words.py` | `KILOGRAM`; `_per` reads W4; `listed_price(price, kilogram)`; `chart_summary`'s today |
| `src/shopper/product.py` | the fold-out's listed price and a hole's median by the kilogram |
| `src/shopper/chart.py` | the chart's end and its Today cell by the kilogram |
| `src/shopper/build.py` | `_Pages` passes each section its mark; `SiteOutcome.weighed`, `SiteOutcome.stopped` |
| `src/basket/handler.py` | the summary's `weighed`; the alert |
| `src/shopper/pages.py` | the method page's "Sold by weight." |
| `scripts/time_site_run.py` | its synthetic tables and reports gain the column and the count |
| `dbt/models/sources.yml`, `dbt/models/staging/stg_prices.*`, `stg_items.*`, `dbt/models/intermediate/int_counted_prices.*`, `dbt/tests/across/weighed_is_more_than_half_the_stores_marks.sql`, `dbt/tests/across/_across.yml` | the dbt check (section 7) |
| `tests/shopper_golden.py`, `tests/test_golden_90.py`, `tests/golden/golden-90.sha256` | the golden's marks and their worked values |
| `scripts/mutation_check.py` | the planted bugs |
| docs (the controller's): `docs/site-look.md`, `docs/operations.md`, `docs/dbt-layer.md`, `README.md`, `docs/weighed-prices.md`'s status, this plan's Deviations | |

---

### Task 1: A price row's mark (W1): the parser and the prices table

**Files:**
- Modify: `src/basket/pricefile.py:1-14` (docstring), `:34-43` (`Item`), `:86-101` (`_parse`)
- Modify: `src/basket/extract.py:14-29` (docstring: B3's rows and the CSV's nullable columns), `:52-57` (`COLUMNS`, `NULLABLE`), `:69-83` (`Row`), `:162-165` (`_row`), `:179-181` (`_write_csv`); a new `weighed_mark`
- Modify (tests): `tests/test_pricefile.py:22-44`, `tests/test_extract.py:28-32` (`TABLE_COLUMNS`) and new tests; every `Row(...)` built by hand: `tests/test_items.py:44-48` (`_row`, a `weighed=None` argument), `tests/test_rules.py:29`, `tests/test_duck.py:70`, `tests/test_candidates.py:32`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:

```python
# basket.pricefile
@dataclass(frozen=True)
class Item:            # ..., updated: str, then:
    weighed: str       # <bIsWeighted> as published, stripped; "" when missing
# basket.extract
COLUMNS = (... ("file", "VARCHAR"), ("weighed", "BOOLEAN"))
NULLABLE = ("sub_chain", "code_norm", "price", "weighed")
@dataclass(frozen=True)
class Row:             # ..., file: str, then:
    weighed: bool | None   # W1
def weighed_mark(text: str) -> bool | None    # "1" True, "0" False, anything else None
```

- [ ] **Step 1: Write the failing tests.**
  - `tests/test_pricefile.py`: the two layouts' items gain their mark, and a missing field is "":
    ```python
    assert items[0] == Item("2000000000015", "מוצר לדוגמה 1", "10.90", "100.00", "גרם", "100 גרם", "2026-07-21T13:42:46.000", "0")
    assert items[0] == Item("2000000000015", "פריט בדיקה 1", "450", "1", "00000", "0000000000", "2026-10-31 07:00:00", "0")  # store 039
    assert item == Item("96385074", "", "", "", "", "", "", "")
    def test_the_weighed_mark_is_read_as_published():   # inline XML: <bIsWeighted>1</bIsWeighted>, 0, " 1 ", <bIsWeighted/>, none
        assert [item.weighed for item in read_items("plain.xml", data)] == ["1", "0", "1", "", ""]
    ```
  - `tests/test_extract.py`: `TABLE_COLUMNS` gains `("weighed", "BOOLEAN")` last, and:
    ```python
    def test_a_rows_mark_is_true_false_or_nothing(tmp_path):     # marks "1", "0", "", "2", "true", "1.0", missing
        assert [row.weighed for row in rows] == [True, False, None, None, None, None, None]
        assert [r[12] for r in _read_table(out)] == [True, False, None, None, None, None, None]   # NULL, never ""
    def test_the_unit_never_decides_weighed(tmp_path):
        # UnitQty "יחידות" marked 1; Quantity 1, UnitQty "קילוגרם", UnitOfMeasure "1 קילוגרם" marked 0
        assert [row.weighed for row in rows] == [True, False]
    def test_a_repeated_codes_last_mark_wins(tmp_path):         # one code twice in a file: "0" then "1", and "1" then "0"
        assert {row.code: row.weighed for row in rows} == {A: True, B: False}
    def test_the_prices_report_gains_no_key(tmp_path):
        assert set(json.loads(report_path.read_text())) == {"slug", "day", "files", "skipped", "stores", "rows",
                                                            "unreadable_prices", "repeated", "conflicting"}
    ```
- [ ] **Step 2: Run them:** `$PY -m pytest -p no:cacheprovider tests/test_pricefile.py tests/test_extract.py`. Expected: exit 1; `TypeError` from the eight-value `Item(...)`, `ImportError`/`AttributeError` for `weighed`, the `TABLE_COLUMNS` assertion.
- [ ] **Step 3: Implement.** `Item.weighed` last; `_parse` reads `weighed=field_text(element, "bIsWeighted")` (the same tag in both layouts). `weighed_mark(text)` returns `{"1": True, "0": False}.get(text)`. `Row.weighed` last; `_row` sets `weighed=weighed_mark(item.weighed)`; `_write_csv` writes `row.weighed` last; the CSV already writes True, False and None as "true", "false" and "", and a nullable column reads "" as NULL. Both docstrings say the mark, its three states, and that no other field is read for it. Update the hand-built `Row`s in the four test files (`weighed=None` unless a test needs a mark).
- [ ] **Step 4: Run** the step 2 command and `tests/test_items.py tests/test_rules.py tests/test_duck.py tests/test_candidates.py tests/test_build.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs.** New targets: none (`PRICEFILE`, `EXTRACT` exist).
  - `"the weighed mark not read from a price file (q81 parser)": (PRICEFILE, 'weighed=field_text(element, "bIsWeighted")', 'weighed=""')`: both layouts' fixture tests.
  - `"any mark but 0 read as weighed (q81 prices table)": (EXTRACT, '{"1": True, "0": False}.get(text)', 'text != "0"')`.
  - `"a missing mark read as not weighed (q81 prices table)": (EXTRACT, '{"1": True, "0": False}.get(text)', 'text == "1"')`.
  - `"a row's mark lost when its code repeats (q81 prices table)": (EXTRACT, "        latest[row.code] = row", "        latest[row.code] = row if earlier is None else Row(**{**asdict(row), 'weighed': earlier.weighed})")`.
  - `"a kilogram's unit read as weighed (q81 prices table)": (EXTRACT, "weighed=weighed_mark(item.weighed)", 'weighed=weighed_mark("1" if "קילוגרם" in item.unit else item.weighed)')`.
  - `"the prices report given a key (q81 prices table)"`: the `report.json` write gains `"weighed": 0` in its dict.
  - Re-point `"extract None written as empty text"` to the new `NULLABLE` line, its break dropping `sub_chain` and `code_norm` and keeping `weighed`.
  Run `'q81 parser'`, `'q81 prices table'`, `'extract None written as empty text'`; then the staleness check. Expected: all CAUGHT; `4257 none stale no duplicates`.
- [ ] **Step 6: Commit:** `git add src/basket/pricefile.py src/basket/extract.py tests/test_pricefile.py tests/test_extract.py tests/test_items.py tests/test_rules.py tests/test_duck.py tests/test_candidates.py scripts/mutation_check.py && git commit -m "A kilogram's price says so (q81): each price row's bIsWeighted, true, false or not said, a last column of the prices table"`.

### Task 2: The day's view reads its tables by name

**Files:**
- Modify: `src/basket/rules.py:1-14` (docstring), `:131-144` (`open_day`)
- Test: `tests/test_rules.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `basket.extract.COLUMNS`, `NULLABLE` (Task 1).
- Produces: `open_day(tables_dir, day, slugs)`, signature unchanged: the view `prices` is `chain`, then every table's columns matched by name, with `weighed BOOLEAN` always present, NULL for a table written before it.

- [ ] **Step 1: Write the failing tests** (a helper writes a table of the old layout: `OLD = tuple(c for c in COLUMNS if c[0] != "weighed")` through `write_csv` and `copy_sql(csv, out, OLD, ("sub_chain", "code_norm", "price"))`):
  ```python
  def test_a_day_of_both_layouts_reads_by_name(tmp_path):        # ramilevy old, osherad new and marked
      assert con.execute("SELECT chain, store, code, price, weighed FROM prices ORDER BY chain").fetchall() == [
          ("osherad", "1", A, Decimal("5.00"), True), ("ramilevy", "1", A, Decimal("6.00"), None)]
  def test_a_table_whose_columns_stand_in_another_order_reads_by_name(tmp_path):   # price written before name
      assert con.execute("SELECT name, price FROM prices").fetchall() == [("מוצר", Decimal("5.00"))]
  def test_a_day_no_table_of_which_holds_the_flag_still_has_it(tmp_path):
      assert ("weighed", "BOOLEAN") in [(n, k) for n, k, *_ in con.execute("DESCRIBE prices").fetchall()]
      assert con.execute("SELECT DISTINCT weighed FROM prices").fetchall() == [(None,)]
  def test_the_basket_prices_a_day_of_both_layouts_as_one(tmp_path):
      assert chain_prices(mixed, None) == chain_prices(all_new, None)   # apply_filters first, both days alike
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_rules.py`. Expected: exit 1 (a `BinderException` on the union's column count; "weighed" not found).
- [ ] **Step 3: Implement** `open_day`: each chain's `SELECT <slug> AS chain, * FROM read_parquet(...)` joined with `UNION ALL BY NAME`, then `UNION ALL BY NAME SELECT NULL::BOOLEAN AS weighed WHERE false`. Every reader of `prices`, `rows` and `column_rows` reads by name (src/basket/rules.py:156, :174; src/basket/build.py:145; src/basket/candidates.py:58, :82; src/shopper/items.py:199, :209; read for this plan). The docstring says the view is read by name and why.
- [ ] **Step 4: Run** `tests/test_rules.py tests/test_build.py tests/test_items.py tests/test_promos.py tests/test_shop_extract.py tests/test_candidates.py tests/test_survey.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`RULES`):
  - `"a day's tables joined by place (q81 day view)"`: the joins back to `UNION ALL`.
  - `"a day no table of which holds the flag left without it (q81 day view)"`: the typed empty relation dropped.
  Run `'q81 day view'`; staleness. Expected: CAUGHT; `4259 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): a day's prices tables joined by column name, the flag NULL from a table written before it"`.

### Task 3: A store type's product, weighed (W2, W3), and its count

**Files:**
- Modify: `src/shopper/items.py:1-66` (docstring: a paragraph "Weighed (W2, W3)" after "The rows"), `:103-107` (`COLUMNS`), `:119-134` (`ColumnReport`), beside `:204-211` (`_weighed`), `:274-296` (`_rows`), `:337-361` (`write_items`)
- Modify: `scripts/time_site_run.py:93-119` (`_column_rows` gains `(i % 13 = 0) AS weighed`, about 7.7%, as 9,853 of 130,914 were on 3 December), `:181-185` (`ColumnReport(..., weighed=(items + 12) // 13)`)
- Modify (tests): `tests/test_items.py` (`_row` and `_prices` carry a mark), `tests/test_history.py:63-76` and `tests/test_siteday.py:60` (`ColumnReport` by hand), `tests/test_time_site_run.py` if it reads the columns
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `Row.weighed` (Task 1); `open_day`'s `weighed` (Task 2).
- Produces:

```python
COLUMNS = (... ("promotions", _STRUCT), ("weighed", "BOOLEAN"))   # NULLABLE unchanged: true or false
@dataclass(frozen=True)
class ColumnReport:    # ..., under_floor: bool, then:
    weighed: int       # its products weighed today (W3): W6's count
def _weighed(con: duckdb.DuckDBPyConnection, rows: str = "column_rows") -> dict[tuple[str, str], bool]
```

  `_weighed`'s SQL, the grouping the design leaves open:
  ```sql
  SELECT chain, code_norm, 2 * count(*) FILTER (WHERE marks) > count(*) FROM (
      SELECT chain, code_norm, store, bool_and(coalesce(weighed, false)) AS marks
      FROM {rows} GROUP BY chain, code_norm, store)
  GROUP BY chain, code_norm
  ```

- [ ] **Step 1: Write the failing tests** in `tests/test_items.py`, each over `_run` (a 3-store case gives Sheli a third store in its own `stores`; the left-out store is a Sheli member whose file is named under a sub-chain Shufersal leaves out, as `FILE_SUB_CHAIN` names store 779):
  ```python
  def test_more_than_half_the_stores_marking_it(tmp_path):    # Sheli 1, 2, 3
      # 2 of 3 True; 1 of 2 False (an exact half); 1 of 3 False; 2 of 2 True
  def test_a_store_says_once(tmp_path):
      # store 1: "0"+A and A both marked, store 2: A unmarked -> 1 of 2: False
      # store 1: "0"+A marked, A unmarked; store 2: A marked -> 1 of 2: False
  def test_a_store_whose_rows_say_nothing_counts_against(tmp_path):   # store 1 marked, store 2 NULL -> False
  def test_only_the_rows_that_count_have_a_say(tmp_path):
      # store 1: "0"+A at 0.01 unmarked (a placeholder) and A marked; store 2: A marked -> True
      # store 1: A marked; a member whose file names a left-out sub-chain: A unmarked -> True
  def test_each_store_type_has_its_own_mark(tmp_path):        # A marked at Sheli 1, 2; unmarked at Deal 3, 4
      assert (rows[(SHELI, A)]["weighed"], rows[(DEAL, A)]["weighed"]) == (True, False)
  def test_each_columns_count_is_in_its_report(tmp_path):
      assert (report.columns[SHELI].weighed, report.columns[DEAL].weighed) == (1, 0)
  def test_an_items_table_over_a_prices_table_written_before_the_flag_marks_nothing(tmp_path):   # Review Focus 3
      assert {row["weighed"] for row in rows.values()} == {False} and report.columns[SHELI].weighed == 0
  ```
  The items table's column is last, `BOOLEAN`, never NULL (an existing describe test, or one line in the first test).
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_items.py`. Expected: exit 1 (`KeyError: 'weighed'`).
- [ ] **Step 3: Implement** `_weighed` beside `_names`, called after it in `write_items`; `_rows` takes `weighed: Mapping[tuple[str, str], bool]` after `names`, yields `weighed[key]` last and counts `counts[column]["weighed"]`; `ColumnReport(..., weighed=counts[key]["weighed"], under_floor=key in floor)` (keeping `under_floor=key in floor` as written, so the planted bug "under the floor never named (q22 items)" stays pointed). Update the hand-built reports and `scripts/time_site_run.py`.
- [ ] **Step 4: Run** `tests/test_items.py tests/test_shop_extract.py tests/test_history.py tests/test_siteday.py tests/test_time_site_run.py tests/test_promos.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`SHOP_ITEMS`), each its own break in `_weighed` or its call:
  - `"a store's two rows counted as two stores (q81 items)"`: the inner grouping by store dropped (each row a say).
  - `"a store split between its rows counted as weighed (q81 items)"`: `bool_and` → `bool_or`.
  - `"a placeholder row's mark counted (q81 items)"`: the call's `rows` a view built as `column_rows` without the price floor.
  - `"a left-out store's mark counted (q81 items)"`: the call's `rows` a view built as `column_rows` without the sub-chain rule.
  - `"exactly half the stores enough (q81 items)"`: `>` → `>=`.
  - `"any one store enough (q81 items)"`: `2 * count(*) FILTER (WHERE marks) > count(*)` → `count(*) FILTER (WHERE marks) >= 1`.
  - `"every store needed (q81 items)"`: → `count(*) FILTER (WHERE marks) = count(*)`.
  - `"a store with no mark left out of the count (q81 items)"`: `count(*)` → `count(*) FILTER (WHERE marks IS NOT NULL)` with `bool_and(weighed)` in place of the coalesce.
  - `"the chain's mark given to each of its store types (q81 items)"`: the outer grouping by `code_norm` alone, every column of the code given it.
  - `"a column's weighed count left out of its report (q81 items)"`: `weighed=counts[key]["weighed"]` → `weighed=0`.
  Run `'q81 items'`; staleness. Expected: CAUGHT; `4269 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): a store type's product weighed when more than half its stores listing it mark it (one say a store), a last column of the items table, its count in the report"`.

### Task 4: The history: its columns by name, and today's marks (W5)

**Files:**
- Modify: `src/shopper/history.py:1-54` (docstring: what is read, today's marks), `:260-272` (`_connect`), a new `History.weighed_today`
- Test: `tests/test_history.py` (`_row` gains `weighed=False`; `_table` gains `columns=ITEM_COLUMNS` and writes the report's count from its rows)
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: the items table's `weighed` (Task 3).
- Produces: the view `items` names its columns (`t.day`, `"column"`, `code`, `name`, `size_amount`, `size_kind`, `listed`, `low`, `high`, `listing`, `wide`, `on_promotion`, `next_start`, `promotions`), never `weighed`; `History.weighed_today(self) -> frozenset[tuple[str, str]]`: the (column, code) pairs whose row says weighed in the tables of the history's own day, none from a table written before the flag.

- [ ] **Step 1: Write the failing tests:**
  ```python
  def test_a_new_table_before_an_old_one_reads(tmp_path):    # back(2) with the flag, back(1) and DAY without
      history = load(tmp_path, DAY, [RAMI])
      assert [sorted(pair.points) for pair in history.pairs()] == [[back(2), back(1), DAY]]
      covered(history, None, tmp_path / "covered.parquet")      # the listings' read too
  def test_todays_marks_come_from_todays_tables_alone(tmp_path):
      # DAY: (SHELI, A) True, (SHELI, B) False; back(1): (SHELI, B) True; back(10): (DEAL, C) True
      assert load(tmp_path, DAY, [SHUF]).weighed_today() == frozenset({(SHELI, A)})
      # DAY's Rami Levy table written before the flag, Shufersal's with it: Shufersal's marks alone, no error
      assert load(tmp_path, DAY, [SHUF, RAMI]).weighed_today() == frozenset({(SHELI, A)})
      # every table of DAY old: none
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_history.py`. Expected: exit 1 (`schema mismatch in glob` on `i.*`; `AttributeError: weighed_today`).
- [ ] **Step 3: Implement** the named list in `_connect`'s view (`_POINTS` and `_LISTINGS` read the view by name already) and `weighed_today`: today's paths (`seen == self.day` in `self.tables`), `SELECT "column", code FROM (SELECT * FROM read_parquet([...], hive_partitioning = false, union_by_name = true) UNION ALL BY NAME SELECT NULL::BOOLEAN AS weighed WHERE false) WHERE weighed`; an empty frozenset with no table.
- [ ] **Step 4: Run** `tests/test_history.py tests/test_forecast.py tests/test_measures.py tests/test_score.py tests/test_verdict.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`SHOP_HISTORY`):
  - `"the history's read takes every column (q81 history)"`: the named list → `i.* EXCLUDE (filename)`.
  - `"today's mark read from an earlier day's table (q81 history)"`: `seen == self.day` → `seen == self.day - timedelta(days=1)`.
  - `"an earlier day's mark used today (q81 history)"`: `seen == self.day` → `seen <= self.day`.
  - `"a table without the flag stopping today's marks (q81 history)"`: the typed empty relation dropped.
  Run `'q81 history'`; staleness. Expected: CAUGHT; `4273 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): the history reads its columns by name, so tables of both layouts read in any order; today's marks from today's items tables alone"`.

### Task 5: The verdict carries today's mark; W4's answer

**Files:**
- Modify: `src/shopper/verdict.py:1-110` (docstring: W4, W5), `:141-177` (`Verdict`), `:232-235` (`_unknown_today`), `:238-250` (`_judged`), `:253-292` (`verdict`)
- Test: `tests/test_verdict.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: nothing from Tasks 1-4 (the build passes the mark in Task 9).
- Produces:

```python
@dataclass(frozen=True)
class Verdict:         # ..., sold_at: tuple[int, int] | None = None, then:
    weighed: bool = False      # W3 today, W5: the store type's product weighed in today's rows; False with no row today
    @property
    def by_kilogram(self) -> bool    # W4: self.weighed, or the judged promotion's per is "kg"
def verdict(pair, column, column_days, day, weighed: bool = False) -> Verdict
```

- [ ] **Step 1: Write the failing tests:**
  ```python
  @pytest.mark.parametrize("call", CALLS)    # one case a call, built as the file's call tests build them
  def test_the_verdict_carries_todays_mark_on_every_call(call):
      assert case(call, weighed=True).weighed is (call != "not_sold")
      assert case(call, weighed=False).weighed is False
  def test_a_part_with_no_row_today_is_never_weighed():
      assert verdict(_pair(_history()), COLUMN, _column_days(), DAY, weighed=True).weighed is False
  @pytest.mark.parametrize("weighed, per, by_kilogram", [(True, None, True), (False, "kg", True), (False, "unit", False),
                                                         (True, "unit", True), (False, None, False)])
  def test_by_the_kilogram_is_the_mark_or_the_judged_promotion(weighed, per, by_kilogram):
      struct = None if per is None else {**_struct(), "per": per}
      assert replace(base, weighed=weighed, struct=struct).by_kilogram is by_kilogram
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_verdict.py`. Expected: exit 1 (`TypeError: verdict() got an unexpected keyword argument 'weighed'`).
- [ ] **Step 3: Implement.** `_unknown_today(call, column, days, weighed)` and `_judged(..., weighed=...)` set it; `not_sold` passes False; `by_kilogram` returns `self.weighed or (self.struct is not None and self.struct["per"] == "kg")`.
- [ ] **Step 4: Run** `tests/test_verdict.py tests/test_shop_words.py tests/test_product.py tests/test_chart.py tests/test_shop_pages.py tests/test_siteday.py`. Expected: exit 0 (nothing reads the mark yet).
- [ ] **Step 5: Planted bugs** (`SHOP_VERDICT`):
  - `"today's mark dropped from the verdict (q81 verdict)"`: `_judged` builds its verdict with `weighed=False`.
  - `"a mark kept on a part not sold today (q81 verdict)"`: `not_sold` passed the given mark.
  - `"a weighed product with no sale left bare (q81 verdict)"`: `by_kilogram` → the struct's half alone.
  - `"a judged kilogram promotion left bare when the rows say nothing (q81 verdict)"`: → `return self.weighed`.
  - `"every price called a kilogram's (q81 verdict)"`: → `return True`.
  Run `'q81 verdict'`; staleness. Expected: CAUGHT; `4278 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): the verdict carries today's mark, and a part is by the kilogram when its rows are weighed or its judged promotion is"`.

### Task 6: The words: every price of today by W4; earlier prices bare

**Files:**
- Modify: `src/shopper/words.py:1-133` (docstring: "A weighed product's …" now W4's), `:297-299` (`listed_price`), `:330-338` (`chart_summary`), `:435-437` (`_per`); a constant `KILOGRAM`
- Test: `tests/test_shop_words.py` (`_verdict`, :279-285, gains `weighed=False`)
- Modify: `scripts/mutation_check.py`
- Docs (the controller): `docs/site-look.md:162`, "when the promotion judged today prices it by the kilogram" → "when the product is sold by weight there".

**Interfaces:**
- Consumes: `Verdict.weighed`, `Verdict.by_kilogram` (Task 5).
- Produces: `KILOGRAM = "a kilogram"`; `_per(found)` returns `f" {KILOGRAM}"` when `found.by_kilogram`; `listed_price(price: Decimal, kilogram: bool = False) -> str`; `chart_summary(found)` gives today's price its unit.

- [ ] **Step 1: Write the failing tests:**
  ```python
  WITH_PRICE = ("no_sale", "some_stores", "new", "no_history", "mostly_unknown", "deal", "no_deal", "few_stores", "same_price")
  @pytest.mark.parametrize("call", WITH_PRICE)
  def test_a_weighed_products_price_today_says_a_kilogram_on_every_call_with_one(call):
      found = _verdict(call, today="69.90", weighed=True, ...)    # a judged struct per "unit" on the calls that judge one
      assert words.price_line(found) == "Price today: ₪69.90 a kilogram"
      assert words.short_parts(found)[1] == "₪69.90 a kilogram"
  def test_the_designs_badge():
      assert words.short_badge(_verdict("some_stores", column="ramilevy", today="110.00", weighed=True)) == \
          "Rami Levy · ₪110.00 a kilogram · on sale at some stores only"
  def test_a_judged_kilogram_promotion_labels_its_part_when_the_rows_say_nothing():
      assert words.price_line(_verdict("deal", today="50.00", struct=_condition_struct(per="kg"), ...)) == "Price today: ₪50.00 a kilogram"
  def test_a_unit_product_stays_bare():
      assert words.price_line(_verdict("no_sale", today="14.00", struct=None)) == "Price today: ₪14.00"
  def test_the_listed_price_says_a_kilogram_when_asked():
      assert words.listed_price(Decimal("69.90"), kilogram=True) == \
          "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files"
      assert words.listed_price(Decimal("69.90")) == "Listed price ₪69.90, before promotions, as listed in the chain's price files"
  def test_the_charts_text_says_todays_kilogram_alone():
      assert words.chart_summary(weighed_deal) == "Price chart: usually ₪69.90, lowest ₪50.00, highest ₪69.90, today ₪50.00 a kilogram."
  def test_earlier_prices_stay_bare_beside_a_kilogram():          # decision 7
      assert words.last_low(found) == "Last this low: 12 October, at ₪65.00."
      assert words.how_often(found).endswith("The last sale ended 14 October, at ₪50.00.")
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_shop_words.py`. Expected: exit 1 (`TypeError` on `weighed`; "Price today: ₪69.90" without its unit).
- [ ] **Step 3: Implement** as Produces gives it; `chart_summary` adds `_per(found)` after today's label alone.
- [ ] **Step 4: Run** `tests/test_shop_words.py tests/test_product.py tests/test_shop_pages.py tests/test_chart.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`SHOP_WORDS`):
  - `"a weighed product with no sale left bare (q81 words)"`: `_per` reads the struct alone.
  - `"the listed price's words without their kilogram (q81 words)"`: the flag ignored.
  - `"the chart's text without its kilogram (q81 words)"`: today's unit dropped.
  - `"last this low's price called a kilogram's (q81 words)"`: `at ₪{found.last_low.price}."` → `at ₪{found.last_low.price}{_per(found)}."` (words.py:539).
  - `"the last sale's price called a kilogram's (q81 words)"`: `f", at ₪{sale.price}"` → `f", at ₪{sale.price}{_per(found)}"` (words.py:552).
  - Re-point `"a weighed saving without its kilogram (q33 words)"` to `_per`'s new line (break `return ""`), `"a listed price without before promotions (q22 words)"` to `listed_price`'s new line, and `"the summary without today's price (q33 chart)"` if its text moved.
  Run `'q81 words'`, `'a weighed saving without its kilogram'`, `'a listed price without before promotions'`, `'the summary without today'`; staleness. Expected: CAUGHT; `4283 none stale no duplicates`.
- [ ] **Step 6: Commit** (with docs/site-look.md): `... && git commit -m "A kilogram's price says so (q81): every price of today says a kilogram by W4, the listed price and the chart's text too; earlier prices bare"`.

### Task 7: The product page's fold-out, the store page's rows, the site-day file's `per`

**Files:**
- Modify: `src/shopper/product.py:1-95` (docstring), `:195-209` (`_today`), `:212-219` (`_worked_out`), `:258-271` (`_section`)
- Test: `tests/test_product.py` (`_verdicts` and `_render`, :117-124, take `weighed: frozenset = frozenset()`), `tests/test_shop_pages.py`, `tests/test_siteday.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `listed_price(price, kilogram)`, `KILOGRAM` (Task 6); `Verdict.by_kilogram` (Task 5).
- Produces: `_today(key, today, point, covered, kilogram: bool)`; `_worked_out(..., kilogram: bool)`; `_section` passes `found.by_kilogram`.

- [ ] **Step 1: Write the failing tests:**
  ```python
  def test_a_weighed_part_with_no_sale_says_a_kilogram_wherever_todays_price_stands():
      body = _sections(_render(*_one("69.90"), weighed={(DEAL, CODE)}))[DEAL]
      assert '<p class="price">Price today: <b><i>₪</i>69<sup>.90</sup></b><small> a kilogram</small></p>' in body
      assert "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files" in _read(_fold(body))
      assert '<strong>₪69.90<small> a kilogram</small></strong>' in the DEAL badge
      assert "kilogram" not in the stores' range line                      # bare under the listed price
  def test_a_holes_median_says_a_kilogram():                             # _days(holes={DAY})
      assert '</span> ₪69.90 a kilogram<small>' in _fold(body)
  def test_rows_weighed_beside_a_unit_promotion():                      # Review Focus 4
      body = _sections(_render(*_one("69.90", _struct("50.00")), weighed={(DEAL, CODE)}))[DEAL]
      assert "Price today: ₪50.00 a kilogram" in _read(body) and "Deal price ₪50.00 per unit" in _read(_fold(body))
  # tests/test_shop_pages.py
  def test_a_weighed_rows_cells_say_a_kilogram_beside_a_unit_promotion():
      assert ("₪50.00 a kilogram", "₪69.90 a kilogram") in the row's two price cells
  # tests/test_siteday.py
  def test_the_site_day_files_per_stays_the_judged_promotions():
      assert site_day_row(weighed_row_with_unit_struct)["per"] == "unit"
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_product.py tests/test_shop_pages.py tests/test_siteday.py`. Expected: exit 1 (the fold-out's listed price and the hole's median bare).
- [ ] **Step 3: Implement:** `listed_price(point.listed, kilogram)`; the hole's line `f"{few} ₪{money(point.listed)}{unit}{stores}"` with `unit` `f" {text(KILOGRAM)}"` when `kilogram`. The label and the badge already follow `price_line` and `short_parts`.
- [ ] **Step 4: Run** the step 2 files. Expected: exit 0.
- [ ] **Step 5: Planted bugs:**
  - `"the fold-out's listed price without its kilogram (q81 product)"` (`SHOP_PRODUCT`): `listed_price(point.listed, kilogram)` → `listed_price(point.listed)`.
  - `"a hole's median without its kilogram (q81 product)"` (`SHOP_PRODUCT`): the hole's unit dropped.
  - `"a weighed part with no sale left bare on its page (q81 product)"` (`VERDICT_FOR_SHOP_PRODUCT`): `by_kilogram` reads the struct alone.
  - `"the site-day file's per taken from the rows (q81 siteday)"` (`SHOP_SITEDAY`): `"per": struct["per"]` → `"per": "kg" if found.weighed else struct["per"]`.
  - The store page's test is held by `"a weighed row's prices without a kilogram (q33 front)"` (named, not new).
  - Re-point `"a hole's price claimed as listed (q22 product)"` and `"the stores' range left off a listed price (q22 product)"` to the new `listed_price(...)` call, each with its break.
  Run `'q81 product'`, `'q81 siteday'`, `'a weighed row'`, `'price claimed as listed'`, `'range left off a listed price'`; staleness. Expected: CAUGHT; `4287 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): the fold-out's listed price and a hole's median say a kilogram; a store page's cells and the site-day file's per as before"`.

### Task 8: The chart's end and its Today cell

**Files:**
- Modify: `src/shopper/chart.py:1-75` (docstring: today's column, the table), `:275-282` (`now`), `:289-293` (the cells)
- Test: `tests/test_chart.py` (`_verdict`, :58-67, gains `weighed=False`)
- Modify: `scripts/mutation_check.py`
- Docs (the controller): `docs/site-look.md`, "The chart": the "**Today:**" bullet ("a weighed product's 'a kilogram' under the price, in the chart's small print, then 'today'") and the "**The table:**" bullet ("'Today', with 'a kilogram' under a weighed product's price").

**Interfaces:**
- Consumes: `Verdict.by_kilogram` (Task 5); `KILOGRAM` (Task 6).
- Produces: with a price today and `found.by_kilogram`: `<text class="{mark}" x="12" y="{h + 5}">₪…</text><text x="12" y="{h + 5 + WORD_DROP}">a kilogram</text><text class="end" x="12" y="{h + 5 + 2 * WORD_DROP}">today</text>`; the Today cell `₪…<small>a kilogram</small>`. Unweighed charts: the same bytes as before.

- [ ] **Step 1: Write the failing tests:**
  ```python
  def test_a_weighed_charts_end_says_a_kilogram():
      now = _now_svg(render_chart(_verdict(days, today="69.90", weighed=True), DAY))
      price, unit, word = re.findall(r'<text[^>]* y="(\d+)">([^<]*)</text>', now)
      assert (price[1], unit[1], word[1]) == ("₪69.90", "a kilogram", "today")
      assert int(unit[0]) - int(price[0]) == int(word[0]) - int(unit[0]) == WORD_DROP
  def test_the_today_cell_says_a_kilogram():
      assert "<td>₪69.90<small>a kilogram</small></td>" in chart
  def test_the_axis_and_the_earlier_figures_stay_bare():
      assert "kilogram" not in ax_svg and "kilogram" not in over_svg      # "usually" bare
      assert lowest and highest cells hold no "kilogram"
  def test_a_unit_products_chart_is_unchanged():
      assert render_chart(_verdict(days, today="69.90"), DAY) == the same verdict's chart with weighed=False and no struct
  def test_a_weighed_price_at_the_charts_foot_keeps_today_inside_the_column():   # Review Focus 5
      # today's price the lowest drawn, at the axis's bottom step
      assert int(word[0]) <= DATES_Y
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_chart.py`. Expected: exit 1.
- [ ] **Step 3: Implement** as Produces gives it.
- [ ] **Step 4: Run** `tests/test_chart.py tests/test_product.py tests/test_shop_words.py tests/test_look.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`SHOP_CHART`):
  - `"the chart's end price without its kilogram (q81 chart)"`: the unit's `<text>` dropped.
  - `"today written over the kilogram (q81 chart)"`: "today" kept one `WORD_DROP` under the price.
  - `"the chart table's Today cell without its kilogram (q81 chart)"`.
  - `"a kilogram on the chart's axis (q81 chart)"`: the unit after each axis figure.
  - `"an earlier price called a kilogram's (q81 chart)"`: the unit in the Lowest and Highest cells.
  - The foot test is also held by `"a price on the date line (q36 chart)"` (named).
  - Re-point `"today left on the dates' line beside a price (q36 chart)"` to the new "today" line, its break the same (`y="{DATES_Y}"`).
  Run `'q81 chart'`, `'today left on the dates'`, `'a price on the date line'`; staleness. Expected: CAUGHT; `4292 none stale no duplicates`.
- [ ] **Step 6: Commit** (with docs/site-look.md): `... && git commit -m "A kilogram's price says so (q81): the chart's end and its Today cell say a kilogram; the axis, usually, lowest and highest stay bare"`.

### Task 9: The build gives each section its mark

**Files:**
- Modify: `src/shopper/build.py:1-114` (docstring, step 5), `:235-248` (`_Pages.__init__`: `self.weighed = history.weighed_today()`), `:289-296` (`_page`)
- Test: `tests/test_shop_build.py` (its days' items tables come from `tests/test_history.py`'s `_table` and `_row`, which carry the mark since Task 4)
- Modify: `scripts/mutation_check.py` (a new target `HISTORY_FOR_SHOP_BUILD = ("src/shopper/history.py", ["tests/test_shop_build.py"])`)

**Interfaces:**
- Consumes: `History.weighed_today` (Task 4); `verdict(..., weighed=)` (Task 5).
- Produces: `_page` calls `verdict(pairs.get(key), key, self.column_days, self.day, weighed=(key, found.code) in self.weighed)`. `_Pages`' signature is unchanged, so `scripts/time_site_run.py` times the marks' read inside its pass.

- [ ] **Step 1: Write the failing tests:**
  ```python
  def test_a_weighed_product_says_a_kilogram_at_its_own_store_type_alone(tmp_path):
      # DAY's Shufersal table: X weighed at Sheli, not at Deal; no promotion on X
      assert "Price today: ₪7.00 a kilogram" in sheli_part and "kilogram" not in deal_part
  def test_a_day_whose_items_tables_came_before_the_flag_builds_its_pages_as_before(tmp_path):   # Review Focus 1
      # the same day twice: tables with every mark false, then DAY's tables and reports written without the column
      assert _snapshot(first / "p") == _snapshot(second / "p") and every outcome alike but its run
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_shop_build.py`. Expected: exit 1 (no "a kilogram" at Sheli).
- [ ] **Step 3: Implement** as Interfaces gives it.
- [ ] **Step 4: Run** `tests/test_shop_build.py tests/test_basket_handler.py tests/test_time_site_run.py`. Expected: exit 0.
- [ ] **Step 5: Planted bugs:**
  - `"a section's verdict worked without today's mark (q81 build)"` (`SHOP_BUILD`): `weighed=(key, found.code) in self.weighed` dropped.
  - `"one store type's mark given to the whole page (q81 build)"` (`SHOP_BUILD`): → `weighed=any(code == found.code for _, code in self.weighed)`.
  - `"a table without the flag stopping the build (q81 build)"` (`HISTORY_FOR_SHOP_BUILD`): Task 4's break of the typed empty relation.
  - Re-point `"a section's verdict worked from no pair (q33 product)"` to `'verdict(pairs.get(key), key, self.column_days, self.day, weighed='` → `'verdict(None, key, self.column_days, self.day, weighed='`.
  Run `'q81 build'`, `'worked from no pair'`; staleness. Expected: CAUGHT; `4295 none stale no duplicates`.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): each section's verdict takes its store type's mark of today; a day of tables written before the flag builds as before"`.

### Task 10: W6: each store type's count, the summary and the alert

**Files:**
- Modify: `src/shopper/history.py:154-172` (`ColumnDay` + `weighed`), `:284-289` (`_column_day`), a new `stopped_marking`
- Modify: `src/shopper/build.py:188-214` (`SiteOutcome` + `weighed`, `stopped`), `:607-610`
- Modify: `src/basket/handler.py:1-113` (docstring: the summary's `weighed`, the alert), `:432-441` (`_alerts`), `:519-527` (the summary)
- Test: `tests/test_history.py`, `tests/test_shop_build.py`, `tests/test_basket_handler.py` (`test_the_alert_names_the_cap_in_full`, :1530-1535, its `SimpleNamespace` gains `stopped={}`)
- Modify: `scripts/mutation_check.py`
- Docs (the controller): `docs/operations.md:625` (the site run's summary gains `weighed`, each store type's count of products sold by weight today, null for a day whose report came before the count) and "What a /fail email means" (the `weighed:` line: a chain stopped marking its weighed products, or respelled the field; its prices now read bare; read that chain's raw files of the day for `<bIsWeighted>`).

**Interfaces:**
- Consumes: `ColumnReport.weighed` (Task 3).
- Produces:

```python
# shopper.history
@dataclass(frozen=True)
class ColumnDay:       # ..., promo_files: int, then:
    weighed: int | None = None   # the report's count (W6); None for a report written before it, or no table
def stopped_marking(column_days: Mapping[tuple[str, date], ColumnDay], day: date) -> dict[str, tuple[int, date]]
    # in COLUMNS order: a column with a record today and a count of 0, whose latest earlier day of the read with a
    # record and a count had 1 or more: that count and that day
# shopper.build.SiteOutcome
weighed: dict[str, int | None]        # today's count by column, COLUMNS order
stopped: dict[str, tuple[int, date]]  # stopped_marking(history.column_days, day)
# basket.handler: summary["weighed"] = dict(outcome.weighed); one alert line when outcome.stopped
```

- [ ] **Step 1: Write the failing tests:**
  ```python
  def test_a_column_days_count_is_its_reports(tmp_path):
      assert history.column_days[(SHELI, DAY)].weighed == 2
      assert history.column_days[(SHELI, back(1))].weighed is None     # a report written before the count
      assert history.column_days[(SHELI, back(3))].weighed is None     # no table
  def test_stopped_marking():
      assert stopped_marking(days(today=0, before=[5]), DAY) == {SHELI: (5, back(1))}
      assert stopped_marking(days(today=0, before=[0, 5]), DAY) == {}               # none the day before too
      assert stopped_marking(days(today=0, before=[None, 5]), DAY) == {SHELI: (5, back(2))}   # an old report skipped
      assert stopped_marking(days(today=0, before=[0], hole_before=True, earlier=[5]), DAY) == {SHELI: (5, back(2))}
      assert stopped_marking(days(today=0, hole_today=True, before=[5]), DAY) == {}  # a hole today
      assert stopped_marking(days(today=3, before=[5]), DAY) == {}
  # tests/test_shop_build.py
  def test_the_outcome_gives_each_store_types_count_today(tmp_path):
      assert outcome.weighed == {column.key: history_count(column.key) for column in COLUMNS}
  def test_a_store_type_that_stops_marking_is_in_the_outcome(tmp_path):      # weighed rows on DAY - 1, none on DAY
      assert outcome.stopped == {OSHER: (1, DAY - timedelta(days=1))}
  # tests/test_basket_handler.py
  def test_the_summary_gives_each_store_types_weighed_count(site_morning, tmp_root, outcomes):
      assert summary["weighed"] == dict(outcome.weighed) and list(summary["weighed"]) == [c.key for c in COLUMNS]
  def test_a_store_type_that_stops_marking_raises_one_alert():
      outcome = SimpleNamespace(..., stopped={"osherad": (98, date(2026, 12, 7)), "ramilevy": (412, date(2026, 12, 8))})
      assert handler_module._alerts(outcome) == [
          "weighed: none marked today at Osher Ad, 98 on 2026-12-07; Rami Levy, 412 on 2026-12-08"]
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_history.py tests/test_shop_build.py tests/test_basket_handler.py`. Expected: exit 1.
- [ ] **Step 3: Implement** as Produces gives it: `_column_day` reads `found.get("weighed")`; `stopped_marking` walks the READ_DAYS before the day, latest first.
- [ ] **Step 4: Run** the step 2 files. Expected: exit 0.
- [ ] **Step 5: Planted bugs** (`SHOP_HISTORY` for the first five, `SHOP_BUILD`, `BASKET_HANDLER`):
  - `"an old report's missing count read as zero (q81 alert)"`: `found.get("weighed")` → `found.get("weighed", 0)`.
  - `"no alert when a count falls to none (q81 alert)"`: `stopped_marking` returns `{}`.
  - `"an alert when the day before's count was none too (q81 alert)"`: the earlier count's `>= 1` → `>= 0`.
  - `"the day before read through a hole (q81 alert)"`: the earlier day's record test dropped.
  - `"a hole today taken for a store type that stopped marking (q81 alert)"`: today's record test dropped.
  - `"the outcome's counts read from the day before (q81 alert)"` (`SHOP_BUILD`): `(column.key, day)` → `(column.key, day - timedelta(days=1))`.
  - `"a store type that stops marking left out of the outcome (q81 alert)"` (`SHOP_BUILD`): `stopped={}`.
  - `"a store type's weighed count left out of the summary (q81 alert)"` (`BASKET_HANDLER`).
  - `"a store type that stops marking left out of the alerts (q81 alert)"` (`BASKET_HANDLER`).
  Run `'q81 alert'`; staleness. Expected: CAUGHT; `4304 none stale no duplicates`.
- [ ] **Step 6: Commit** (with docs/operations.md): `... && git commit -m "A kilogram's price says so (q81): each store type's count of weighed products in the site run's summary, and one alert when a count falls to none after a day with some"`.

### Task 11: The golden's marks and the method page's rule (one repin)

**Files:**
- Modify: `tests/shopper_golden.py:1-218` (docstring: a paragraph on the marks and their worked values), `:446-455` (`price_file` writes `<bIsWeighted>` on every item), a set `WEIGHED`
- Modify: `tests/test_golden_90.py` (a new test), `tests/golden/golden-90.sha256` (repinned)
- Modify: `src/shopper/pages.py:445-459` (`RULES`: "Sold by weight." after P2), `tests/test_shop_pages.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `WEIGHED = {("ramilevy", "1", G4), ("ramilevy", "2", G4), ("shufersal", "81", U6), ("shufersal", "21", G5)}`: those items say 1, every other item 0 (design, section 4). No new product.

- [ ] **Step 1: Write the failing tests.** In `tests/test_shop_pages.py`:
  ```python
  WEIGHED_RULE = ("A product is sold by weight at a column when more than half the column's stores listing it that day mark "
                  "it weighed in their price files (bIsWeighted 1); exactly half is not enough. Its prices there are then a "
                  "kilogram's and say so. The mark alone is read, never the unit beside it. Shufersal's, Rami Levy's and "
                  "Yochananof's files name a kilogram on such rows. Osher Ad's name a unit and some Carrefour stores' a litre "
                  "or a metre: there, that the price is a kilogram's is this site's reading, checked against the other "
                  "chains' kilogram prices on 3 December 2026.")
  def test_the_method_page_states_the_weighed_rule():
      rules = _rules_of(_method())
      assert unescape(_rule(rules, "Sold by weight.")) == WEIGHED_RULE
      assert rules.index("<b>P2 ") < rules.index("<b>Sold by weight.</b>") < rules.index("<b>P3 ")
  ```
  In `tests/test_golden_90.py`, the values worked for this plan from the golden's docstring ("30 April (day 120)" and "The verdicts"), each checked against the built page before the pin:
  ```python
  def test_the_golden_weighed_marks(golden):
      page = golden.page(DAYS, f"p/{G4}.html"); rami = _section(page, "ramilevy")
      assert '<p class="price">Price today: <b><i>₪</i>69<sup>.90</sup></b><small> a kilogram</small></p>' in rami
      assert "Listed price ₪69.90 a kilogram, before promotions, as listed in the chain's price files" in _text(rami)
      assert "Rami Levy · ₪69.90 a kilogram · no sale today" == _text(the ramilevy badge)
      assert re.search(r'>₪69\.90</text><text x="12" y="\d+">a kilogram</text><text class="end"', rami)
      assert "<td>₪69.90<small>a kilogram</small></td>" in rami
      assert 'aria-label="Price chart: lowest ₪50.00, highest ₪69.90, today ₪69.90 a kilogram."' in rami
      assert "Last this low: 29 April, at ₪69.90." in _text(rami)                                   # decision 7
      assert "On sale on 14 of the 88 days before today. The last sale ended 8 April, at ₪50.00." in _text(rami)
      for code, column in ((U6, "shufersal-universe"), (U2, "shufersal-universe"), (U7, "shufersal-universe"),
                           (G5, "shufersal-deal")):
          assert "kilogram" not in _section(golden.page(DAYS, f"p/{code}.html"), column), code   # 1 of 3; 1 kg packs; 1 of 2
  ```
- [ ] **Step 2: Run:** `$PY -m pytest -p no:cacheprovider tests/test_shop_pages.py` (exit 1: no "Sold by weight."), then `$LOCK 1400 $PY -m pytest -p no:cacheprovider tests/test_golden_90.py -k weighed_marks` (exit 1: G4 bare at day 120).
- [ ] **Step 3: Implement** the RULES entry and the golden's marks and docstring.
- [ ] **Step 4: Run** `tests/test_shop_pages.py` (exit 0), then the golden repin (Global Constraints). Expected moved names, 93: `site/p/2000000000107.html`, `site/method.html` and the 91 `day/2026-01-30` to `day/2026-04-30`. Must not move: the 92 forecasts lines, the 77 scores lines, the 77 `tables/scored` summaries, the 91 site-day files, the 91 basket day files, the search files, `site/search.js`, `site/assets/`, `site/store/`, every other `site/p/`. Any other moved name stops the task.
- [ ] **Step 5: Planted bugs:**
  - `"exactly half the stores enough (q81 golden)"` (`ITEMS_FOR_SHOP_GOLDEN`): Task 3's `>` → `>=` (G5 at Deal turns weighed).
  - `"any one store enough (q81 golden)"` (`ITEMS_FOR_SHOP_GOLDEN`): Task 3's break (U6 turns weighed).
  - `"the method page without the weighed rule (q81 method)"` (`SHOP_PAGES`): the entry removed.
  Run `'q81 golden'` under `$LOCK 3600`, then `'q81 method'`; staleness. Expected: CAUGHT; `4307 none stale no duplicates`. For Deviations: each golden bug's seconds.
- [ ] **Step 6: Commit:** `... && git commit -m "A kilogram's price says so (q81): the golden's items marked (G4 weighed at both Rami Levy stores; U6 at 1 of 3 and G5 at 1 of 2 not) and the method page's rule; golden repinned: <the moved names as listed>"`.

### Task 12: The dbt check

**Files:**
- Modify: `dbt/models/sources.yml:12`, `:28` (`union_by_name = true`)
- Modify: `dbt/models/staging/stg_prices.sql`, `stg_items.sql` (+ `weighed`, through the typed empty relation), their `.yml` (the column's description)
- Modify: `dbt/models/intermediate/int_counted_prices.sql`, `.yml` (+ `weighed`; its unit test's rows gain the column)
- Create: `dbt/tests/across/weighed_is_more_than_half_the_stores_marks.sql`; Modify: `dbt/tests/across/_across.yml`
- Modify: `tests/test_dbt_golden.py` (the clean value, `plant_bad_rows`, `EXPECTED_BAD`, a new test), `tests/test_dbt_project.py` if it lists the tests
- Modify: `scripts/mutation_check.py` (new target `DBT_WEIGHED = ("dbt/tests/across/weighed_is_more_than_half_the_stores_marks.sql", ["tests/test_dbt_golden.py"])`)
- Docs (the controller): `docs/dbt-layer.md:65` (the layouts are two, by day: a table written from the day the column began has `weighed`, an earlier one not; the sources read by name), section 3's list of data tests, trap 7 ("a layout change in a table": met, and how).

**Interfaces:**
- Consumes: the prices and items tables' `weighed` (Tasks 1, 3); the golden's marks (Task 11).
- Produces: the data test: at each chain of one store type (`var('store_types')`), from `int_counted_prices`' GS1 rows: per (chain, day, barcode, store), `bool_and(coalesce(weighed, false))`; per (chain, day, barcode), `2 * count(*) filter (where marks) > count(*)`; one row for each `stg_items` row whose `weighed` is not NULL and differs from it (a product with no counted row is not weighed).

- [ ] **Step 1: The design's check first.** Add `weighed` to `stg_prices` naming the column directly; run `$PY -m pytest -p no:cacheprovider tests/test_dbt_units.py` and `tests/test_dbt_project.py`. For Deviations: whether dbt's unit tests read a source's columns from its files (they fail with the column not found) or not. Either way the staging views take the column through the typed empty relation (Review Focus 2 needs it on the Mac).
- [ ] **Step 2: Write the failing tests** in `tests/test_dbt_golden.py`:
  - the clean build: the new test passes; `stg_items`' G4 at Rami Levy on 30 April has `weighed` true.
  - the bad rows (each one clause, every other rule kept): G4's items flag at Rami Levy turned false (the one failing row); right rows that fail only a weakened rule: G2 at Rami Levy marked at store 1 alone (1 of 2), items false; G2 at Osher Ad under its code and under "0" + its code at store 1, both marked, store 2 not (one say a store: 1 of 2), items false; G2 at Yochananof marked at store 1, store 2's row saying nothing, items false. `EXPECTED_BAD["weighed_is_more_than_half_the_stores_marks"] == ("fail", 1)`; every other count as before.
  - `test_the_dbt_build_reads_tables_of_both_layouts_and_of_the_old_alone(tmp_path)` (Review Focus 2): a copy of the golden's tables with the column dropped from every prices and items file (`COPY (SELECT * EXCLUDE (weighed) ...)`), and a copy with it dropped from every file but 30 April's: each `dbt build` passes; in the second, `stg_items`' G4 of 30 April is true.
- [ ] **Step 3: Run:** `$LOCK 600 $PY -m pytest -p no:cacheprovider tests/test_dbt_golden.py`. Expected: exit 1 (no such test; the column missing).
- [ ] **Step 4: Implement** the sources, the staging views, `int_counted_prices`, the data test and its description in `_across.yml`.
- [ ] **Step 5: Run** `tests/test_dbt_golden.py tests/test_dbt_units.py tests/test_dbt_project.py tests/test_dbt_lineage.py` under `$LOCK 900`. Expected: exit 0 (the lineage map has no new edge).
- [ ] **Step 6: Planted bugs** (`DBT_WEIGHED`, `DBT_SOURCES_FOR_GOLDEN`, `DBT_STG_ITEMS_FOR_GOLDEN`):
  - `"exactly half the stores enough (q81 dbt)"`: `>` → `>=` (Rami Levy's G2 fails: count 2).
  - `"a store counted once a row (q81 dbt)"`: the grouping by store dropped (Osher Ad's G2 fails).
  - `"a store with no mark left out of the count (q81 dbt)"` (Yochananof's G2 fails).
  - `"items rows with no flag compared (q81 dbt)"`: `where item.weighed is not null` dropped (the old-alone build fails).
  - `"a folder with no flag stopping the staging views (q81 dbt)"` (`DBT_STG_ITEMS_FOR_GOLDEN`): the typed empty relation dropped.
  - `"the sources read by place (q81 dbt)"` (`DBT_SOURCES_FOR_GOLDEN`): `union_by_name = true` dropped from the items source (the both-layouts build reads G4's flag NULL).
  Run `'q81 dbt'` under `$LOCK 1800`; staleness. Expected: CAUGHT; `4313 none stale no duplicates`.
- [ ] **Step 7: Commit** (with docs/dbt-layer.md): `... && git commit -m "A kilogram's price says so (q81): the dbt check, the items table's weighed worked again from the prices rows that count; the sources read both layouts by name"`.

### Task 13: A real day: Lambda's limits, the preview, the owner's read

Nothing here is committed but the docs; every figure goes to Deviations. `$SCRATCH` is a folder in the session's scratch folder; the main checkout's `data/` is read, never written.

- [ ] **Step 1: Two scratch data folders** made by a helper kept in the session's scratch folder: `$SCRATCH/after/data` and `$SCRATCH/before/data`, each with `raw`, `manifests`, `forecasts` and `scores` as links to the main checkout's `data/`; `tables/items` and `tables/covered` copied but for 2026-12-03; an empty `tables/scored`; `before` also takes copies of the day's prices, promotions and items tables (each with its report). Then `find $SCRATCH -path '*tables*' -type l` prints nothing, and every link points into the main checkout's `data/raw`, `data/manifests`, `data/forecasts` or `data/scores`.
- [ ] **Step 2: The items step held to Lambda** (design, section 4): Shufersal's day extracted into `$SCRATCH/after/data` on the branch's code, with every DuckDB connection held to `SET threads = 1`, then 2, `DUCKDB_MEMORY_LIMIT=1200MB` and a `DUCKDB_TEMP_DIRECTORY` in the scratch folder (the wrapper the docs/operations.md "Sizing" measurements used, pointed at the worktree; the controller gives its path), running `shopper.extract --data $SCRATCH/after/data --day 2026-12-03 --chains shufersal`, each under `$LOCK 1800 /usr/bin/time -l`. Expected: exit 0 at both, no out-of-memory error. For Deviations: the JSON line's `items_seconds`, `promotion_seconds` and `seconds`, the peak resident; and, for comparison, the branch base's code at 2 threads into a third scratch folder.
- [ ] **Step 3: The other four chains** extracted by the "after" build itself (their tables are missing there). Build both, each under `$LOCK 3600 /usr/bin/time -l`, into site folders seeded with the main checkout's `site/days`, `site/site-days` (without 2026-12-03's) and `site/forecasts/ledger.csv`: "before" from the main checkout at the branch base (main as it stands if unmoved, else a detached scratch worktree), `PYTHONPATH=src $PY -m shopper.build --day 2026-12-03 --collected-by 12:03 --data $SCRATCH/before/data --site $SCRATCH/before/site`; "after" the same from the worktree over `$SCRATCH/after/data`. Then `shopper.check` on each: exit 0. Expected: "basket day: unchanged" in both (the basket's numbers through the by-name view equal the published ones).
- [ ] **Step 4: Nothing else moves.** `diff -rq $SCRATCH/before/site $SCRATCH/after/site` lists only `method.html`, `site-days/2026-12-03.json` and product pages with a part by the kilogram (about 1,707, the design's measure of pages with a weighed product at one store type or more; the count and any gap's reason to Deviations). The two site-day files equal once `run_id`, `code_sha` and `built_at` are set aside. Any other difference stops the task.
- [ ] **Step 5: Counts.** Each store type's `weighed` from the five items reports of 3 December (expected to sum to 9,853, the design's count of weighed (store type, product) pairs; a gap is explained before the task closes); any store type under about 20 is named to the owner (its alert could come and go). The basket's 32 barcodes (`src/basket/baskets/v1.json`) against the day's flags: those weighed at any store type, listed for the owner.
- [ ] **Step 6: Pages.** The largest product page of "after" and the largest with " a kilogram" (`grep -l`, then `stat -f '%z %N'`), against 45,000 bytes.
- [ ] **Step 7: The site run's pass, before and after:** `scripts/time_site_run.py --work <folder> --make --days 91`, each tree's own copy, held to 2 threads and 1,200 MB by the same wrapper, before and after in turn, twice, each under `$LOCK 1800`; ask the owner first whether the Docker VM may be stopped. For Deviations: the pass's and the whole run's CPU seconds (the script's performance-core estimate) and the peaks.
- [ ] **Step 8: The frames.** `node scripts/frames/frames.js shots --site $SCRATCH/after/site --pages method.html,p/7290000534718.html,p/<the largest weighed page>.html --widths 320,390 --modes reduce,noscript --out $SCRATCH/after-shots`, the same from "before", then `frames.js diff` (expected: weighed parts and the method page alone). `frames.js boxes --site $SCRATCH/after/site --page p/7290000534718.html --selector ".now text" --widths 320,390`, light and dark: exit 0 (no box crosses the screen's edge). A misfit stops here: the shots go to the owner, who decides the drawing (a `look.css` change included).
- [ ] **Step 9: The owner's read,** on the Mac: `$PY -m http.server --bind 127.0.0.1 --directory $SCRATCH/after/site 8000` in the background (stopped after), and a reading list: p/7290000534718.html at 390 pixels in Chrome's device mode, light and dark, each part's "Price today … a kilogram", each badge, the fold-out's listed price, the chart's end and its Today cell; the method page's "Sold by weight."; a unit product's page as before. The owner navigates; this session never drives the owner's browser. The owner's words are a fix round, test-first.
- [ ] **Step 10: Docs** (the controller): `docs/operations.md`, "Sizing", gains the measures of steps 2, 6 and 7, and what to read on the first morning: the summary's `weighed` (nine counts, none zero), no alert, each extraction's `items_seconds`, `step pass`, `step total`, `Max Memory Used`. Commit: `git add docs/operations.md && git commit -m "A kilogram's price says so (q81): measured on 3 December 2026 (<the figures>)"`.

### Task 14: The counts and the close

- [ ] **Step 1:** The staleness check (expected `4312` to `4313 none stale no duplicates`, as built; the figure to Deviations); `LC_ALL=C grep -c '[^ -~	]' src/shopper/static/search.js` prints 0; `git diff main -- src/shopper/static/search.js src/shopper/static/look.css` prints nothing.
- [ ] **Step 2: Docs** (the controller): `README.md:31` and `:71` with CI's test count and coverage of the branch's head and the planted bugs' count; `.github/workflows/mutations.yml`'s estimate comment (`16 + count x 3.6 / 60 / 4` minutes a job); `docs/weighed-prices.md`'s status line ("built; not yet deployed"). Commit and push; CI green, its run id to Deviations.
- [ ] **Step 3: The whole-branch review** (Fable, or the newest Opus, the report naming the swap): `git diff main...q81-weighed-prices`, the design, this plan and the line on arguing a rule; findings by severity against W1 to W6, the decisions, the anti-goals, this plan's Review Focus and "Where the design leaves room", each golden repin's reason. The controller checks each finding against its source; fixes are test-first, each with its planted bug, then a scoped re-review (Opus).
- [ ] **Step 4:** The owner's go for the merge and the deploy (outside this plan); the deploy's hour as the design's section 4 gives it.

## Self-review against the design

- **Rules.** W1: Task 1 (and the dbt check, Task 12). W2 and W3: Task 3; the golden's cases, Task 11; dbt, Task 12. W4: Task 5 (the rule), Tasks 6 to 8 (every place a price of today is written), Task 9 (the build's wiring). W5: Task 4 (`weighed_today`), Task 5 (no row today), Task 6 and Task 8 (earlier prices bare). W6: Task 3 (the count), Task 10 (the comparison, the summary, the alert).
- **Sections.** 1: above. 2's table: parser and prices table T1; the day's view T2; items T3; history T4; verdict T5; words T6; "unchanged" rows held by Global Constraints and by T11's must-not-move list. 3's table: "Price today" and badges T6 (words) and T7 (markup); the verdict and reason T6; store page cells T7; fold-out listed price and a hole's median T7; the stores' range bare T7; the promotions' deal price unchanged T7 (Review Focus 4); the axis, the end, the Today cell, usual, Lowest and Highest T8; the text alternative T6; "Last this low" and the last sale T6; the method page T11; search, browse, front, record and basket pages unchanged (Task 13's diff). 4: by-name reads T2, T4, T12; the prices report T1; `time_site_run.py` T3; the deploy's hour (How this plan runs; Review Focus 1, T9); Lambda T13; the golden T11; the page line T13 step 6 and the golden's existing 45,000-byte test; the chart's column T8 and T13. 5: every listed test and planted bug lands in Tasks 1 to 12 (named there); the "already planted" four are named where they hold a new test (T6, T7). 6: T11. 7: T12. 8: the calls are built as stated (call 1: T5; 2: T3; 3: T1, T3; 4: T7; 5: T6, T8; 6: T7; 7: T12; 8: T11; 9: T4, T9; 10: T5). 9: T13 measures. 10: "Where the design leaves room".
- **Types.** `Item.weighed: str` → `weighed_mark` → `Row.weighed: bool | None` → the prices table's nullable `weighed` → `_weighed` → the items table's `weighed` (true or false) and `ColumnReport.weighed: int` → `History.weighed_today() -> frozenset[tuple[str, str]]` and `ColumnDay.weighed: int | None` → `verdict(..., weighed: bool)` → `Verdict.weighed: bool`, `Verdict.by_kilogram: bool` → `SiteOutcome.weighed: dict[str, int | None]`, `SiteOutcome.stopped: dict[str, tuple[int, date]]` → the summary and the alert. Every name is used the same in each task that consumes it.
- **Proportion.** About 250 lines of code, 62 planted bugs and about 45 tests for six rules and their places; the two golden planted bugs are the costly ones (Task 11).
- **Fixed inline on review:** `_Pages` reads the marks itself, so the two planted bugs pinned to its call (`(q22 build)`) need no re-point; `ColumnReport(... weighed=..., under_floor=key in floor)` keeps "under the floor never named (q22 items)" pointed; the store page's test is held by an existing planted bug, named; the method page's entry is uncoded, so tests/test_shop_pages.py:942's pinned list holds.

## Deviations

- **The plan's planted-bug counts** were one too high from Task 1 on (Task 1 adds six, not seven); with the planted bugs added below, the branch ends at 4,326 (`4326 none stale`), against the plan's 4,312 to 4,313: 76 added against the plan's 62. The weekly run gains about 1 minute a job at 3.6 s each, and about 3.6 minutes more in each job holding one of the two golden planted bugs (219 s each on the Mac, against CI's 3.6 s; an estimate until a split run measures it), against the plan's "about 6 minutes more for each". Re-pointed with the same break, each named in its commit, nine against the plan's ten: "extract None written as empty text" (Task 1); "wide over included stores, not stores with a file (q22 P1)" (Task 3); "a weighed saving without its kilogram (q33 words)" and "a listed price without before promotions (q22 words)" (Task 6); "a hole's price claimed as listed (q22 product)" and "the stores' range left off a listed price (q22 product)" (Task 7); "today left on the dates' line beside a price (q36 chart)" and "a Usual cell in the table (q36 chart)" (Task 8); "a section's verdict worked from no pair (q33 product)" (Task 9).
- **The baseline:** `4250 none stale` at 4ef799f; CI 48293976169 green on the branch's first push. The full suite ran on CI after each task's push, never on the Mac. At the branch's head before the docs, CI 48353318282: 4,113 passed, 1 skipped, coverage 99.89%.
- **Task 1:** tests/test_promos.py also builds a `Row` positionally (:71) and gained the new last value. CI 48298049652.
- **Task 2:** the column-order test writes two tables, one reordered, so a union by place can fail it (with one table, by place and by name agree). CI 48299286405.
- **Task 3:** tests/test_history.py's shared `_row` (`weighed=False`) and `_table`'s report count moved here from Task 4: the items table gains its column in this task, and six modules import them. Two planted bugs more: "a prices table without the flag stopping the items step (q81 items)" (the Review Focus 3 test had none) and "a row that says nothing counted as weighed by its store (q81 items)" (dropping the `coalesce` in `bool_and(coalesce(weighed, false))` survived the brief's tests; a case added). scripts/time_site_run.py's count is the column's product count (`(counts[0] + 12) // 13`). CI 48303423849.
- **Task 4:** step 2's expected failure did not occur. On DuckDB 1.5.6 a new-layout file before an old one fails ("schema mismatch in glob") only on a `*` read; a query naming its columns reads both in either order, and the history's queries name theirs. The order test gained a read of every column through the view, a test pins the view's columns, and `union_by_name` stays off the view (design, section 4) and on `weighed_today`'s read. Fix round 1 also tested `weighed_today` with no table today and the mixed day in both orders. CI 48309710383.
- **Task 5:** the mark is set once, not threaded through `_judged` and `_unknown_today`, whose calls are the old texts of q79's planted bugs: the former `verdict` is `_verdict`, and `verdict(..., weighed=False)` returns it as is for `not_sold`, else a copy with the mark. Its two planted bugs break that line. CI 48307533029.
- **Tasks 6 to 8 moved the golden.** G4's judged kilogram promotion (days 85 to 98) gained "a kilogram" in its chart's text, its fold-out and its chart's end, so CI's pin failed from Task 6 (the pin alone each time: 48310535280, 48312918036, 48314671910, 48315354279, 48316624326; 28 lines). On the owner's word (failure emails), the golden was re-pinned after Task 9 at 3d58030: exactly the 14 names `day/2026-03-26` to `day/2026-04-08` moved; tests/test_golden_90.py 11 passed in 918.34 s on the Mac; CI 48325222413 green. Task 11 re-pinned it again.
- **Task 6:** one planted bug more, "every price of today called a kilogram's (q81 words)" (the unit test had none). CI: the pin alone, as above.
- **Task 7:** the plan's choice that a judged kilogram promotion on rows that say nothing labels the fold-out's listed price had no test that could fail: an assertion and the planted bug "the fold-out's listed price by the rows' mark alone (q81 product)" added, with "the stores' range called a kilogram's (q81 product)", "a unit promotion's deal price called a kilogram's (q81 product)" and, from Task 6's review, "every figure of the chart's text called a kilogram's (q81 words)". The module docstring says the fold-out's rule.
- **Task 8:** `test_a_unit_products_chart_is_unchanged` asserts today's column as before and no "kilogram" (comparing against a chart with no promotion changed more than the kilogram), held by "every chart's end called a kilogram's (q81 chart)". The table test compares each cell's whole text. The foot test's five cases never reached the axis's 8% rule: "9.05" (the rule fires; with it off "today" falls past the dates' line) and "9.08" (its boundary) added; "a price on the date line (q36 chart)" now fails it. Not covered: an axis from zero lets "today" fall a few pixels under the chart for a weighed price under about a twentieth of its 90-day top (none on 3 December); the owner, 9 December 2026: leave it as built.
- **Task 9:** the two builds' outcomes are compared with `run_id` fixed and `seconds` set aside, and the two sites file by file (the brief's `_snapshot` keyed on full paths and times). The "before the flag" day rewrites both the prices and the items tables of all five chains. tests/test_shop_build.py's stand-in for `verdict` takes `weighed`. CI: 48325222413 (with the re-pin).
- **Task 10:** Task 9's comparison sets `weighed` and `stopped` aside and asserts the old-layout build's counts all none, the other's all 0, and no alert; it also checks the day's items tables still lack the column. test_history's `_table` leaves the report's count out for an old layout. tests/test_basket_handler.py:698's whole summary gains `weighed`. docs/operations.md gives the tables' `weighed`, the summary's `weighed` and the `weighed:` alert. CI 48328446599.
- **Task 11:** the brief's golden test read the chart's end and its label from `_section`, which strips every SVG; `_drawn` keeps them. Exactly the 93 expected names moved. Two planted bugs carried from Task 10's review: "a report written before the count taken for none marked (q81 alert)" and "the store types out of the site's order (q81 alert)"; handler.py's docstring says "with a record and a count". The golden planted bugs took 219.0 and 218.7 s. CI 48339310119.
- **Task 12:** step 1: dbt's unit tests do not read a source's columns from its files (30 passed with no `data/`). The check compares only the chain-days both tables have, as the listed-price test does: the Mac's sync brings every day's items tables but only the named day's prices (33 items days against 21 prices days at each of the three chains on 9 December), so a weighed item on a day without prices would fail on correct tables; a right bad row (Osher Ad's G6 on 29 April) and "a day with no prices table compared (q81 dbt)" hold it. Osher Ad's two-codes row uses 2000000000480, not G2 (G2 would move the basket's double-coding count). Planted bugs added: "the items' mark never read by the staging view (q81 dbt)" and the prices side's typed relation and `union_by_name`. "Exactly half the stores enough" trips four rows (two stores a chain make every such row an exact half); "the sources read by place" fails on "schema mismatch in glob". CI 48346664034, 48353318282.
- **Task 13 (3 December 2026):** the scratch folders copy `forecasts` and `scores` (3 December's forecasts file included) rather than link them; nothing under the main checkout's `data/` or `site/` was written. Both builds and checks exited 0, the basket's day unchanged. Only `method.html`, the day's site-day file and 1,707 product pages differ (the design's 1,707); all 25,155 changes are one of the five kilogram wordings. 9,852 weighed (store type, product) pairs, not 9,853: Rami Levy's 1 kg kebab pack 7290002453802 is marked at 1 of 37 stores, so W3 leaves it out. The lowest store type's count is Carrefour City's 216; none of the basket's 32 barcodes is weighed. The figures are in docs/operations.md, "Sizing". Shufersal's prices step took 118.4 s on the change against 93.3 s before it (117.3 s at 1 thread), one run each under different loads, not separated from the load; the first mornings' `seconds` settle it (docs/operations.md, "Sizing"). The pass first measured 17 to 26 CPU s slower; a profile found the Mac's clock (Low Power Mode), not the change, which costs about 0.65 s a pass. "a kilogram" at the chart's end runs about 10 pixels past the 64-pixel today column at 320 and 390 pixels, inside the screen: the owner, 9 December 2026, "the chart end is fine". The owner's read of the built day (the weighed product's labels, badges and fold-out, the method page's rule, a unit product unchanged): "Yes it looks right".
- **The whole-branch review** (9 December 2026): ready after fixes, no rule found wrong; the fixes are 748130c. The owner kept W6's alert at a count of none (a store type whose count falls under half the day before's, with most of its stores no longer marking, raises nothing; queued as a later change).
