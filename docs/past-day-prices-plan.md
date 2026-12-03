# The site run's past days (implementation plan)

Grade, quoted from the approved design (`docs/past-day-prices.md`, line 3): "Grade: production. It changes the code that builds the live site every morning." Production here means: test-first; a planted bug for every rule; coverage of at least 95% on `collector`, `src/basket` and `src/shopper`; the golden 90 days passing with no repin; a fresh review per task and of the whole branch; the proof on the Mac before merge.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the site run's one pass gets each row's day price (S1) from DuckDB, worked out from the row's own promotions on its own day, and gets promotion details only for the build's own day; every page, the site-day file, the forecasts and the scores come out byte for byte as before, and the pass does less work for each past day.

**Architecture:** the history query (`shopper.history._POINTS`) gains a column, the row's S1 price, and sends a row's promotions only from a day its caller gives (NULL before it). `Point` gains a required `day_price`, and its `promotions` is None when not carried. `History.pairs` carries today's promotions by default and every day's on request. The verdict's tracked days read `Point.day_price`, and `verdict.day_price` leaves the code (kept in the tests as the rule as it stood). The forecast's closed days carry values, not whole outcomes, so they read no past promotion. Scoring asks for every day's promotions, for the evidence it publishes. No table, no published file and nothing in the archive changes.

**Tech Stack:** Python 3.13 standard library; `duckdb==1.5.6` (pinned, unchanged); pytest and pytest-cov; `scripts/mutation_check.py`. No new dependency.

**Spec:** `docs/past-day-prices.md`, approved by the owner on 30 November 2026 with its six calls as written; the 600 MB DuckDB limit stays out (later, on its own); it deploys on its own, apart from the chart's speed-up. Read all of it first. Then `docs/store-first.md` ("The rules": S0, S1, S3) and the code it changes: `src/shopper/history.py`, `verdict.py`, `forecast.py`, `score.py`, `build.py` (its docstring's step 5, `_Watched`, `_Pages`), and the readers it leaves alone: `measures.py`, `deals.py` (`to_agora`, `deal_from_row`), `items.py` (the struct, `_two`), `freeze.py` (`ReadOnlyFreezer`), `product.py` (`running_today`); the tests it names (`tests/test_history.py`, `test_verdict.py`, `test_forecast.py`, `test_score.py`, `test_measures.py`, `test_chart.py`, `test_product.py`, `shopper_random.py`, `test_golden_90.py`); `scripts/mutation_check.py` (`TIME_LIMIT`'s comment, the targets, `MUTATIONS`); `scripts/time_site_run.py`; `docs/operations.md` ("The shopper site, by hand", "Sizing", "Deploying the function").

## How this plan runs

- **Where.** Branch `q59-past-prices`, worktree `../il-grocery-prices-q59-prices`, at main 3f4b106 (which holds the chart's speed-up, 725c728 and 3f4b106) plus the design's two commits (f2a89c6, 19e3f4f). Run by superpowers:subagent-driven-development: a fresh implementer per task, a fresh task review after it, the tasks one after another in this one worktree.
- **The design's order of build** ("Shipping, and going back") maps onto the tasks so: its step 1 (the stream) and step 2 (the verdict, the forecast's closed days and scoring moved onto it) are Tasks 1 to 4; its step 3 (the planted bugs, the full suite, the golden with no repin) is done inside each task, as the project's rules ask, and again for the whole branch in Task 5; its step 4 (on the Mac) is Task 6; its step 5 (the fresh review) is Task 7; its step 6 (the docs' figures) is Task 8. Within step 1, the point's second change (promotions None when not carried) waits for Task 4, after its readers have moved: see "Where the code differs from the design", 1. Merging, pushing and deploying are the owner's, and the merge waits until the chart's speed-up has been deployed and its first morning read ("Merging and deploying").
- **Before Task 1** (the controller):
  - Link the dbt layer's environment, which its tests need: `ln -s ../il-grocery-prices/.venv-dbt .venv-dbt` (`.gitignore` ignores the link).
  - Make the three tools in the session's scratch folder (Global Constraints, "Tools kept outside the repository").
  - The baseline: the full test command, then the staleness check, both written in "Deviations". Expected: 3,449 passed at 99.87% and `3497 none stale` (README's counts as of 30 November 2026; not run on this branch while this plan was written).
  - Commit this plan: `git add docs/past-day-prices-plan.md && git commit -m "The site run's past days: the plan (q59)"`.
- **"Deviations" has one writer,** the controller. A step that says "for Deviations" means: put it in the reply. Deviations reach git with a commit: a task's go into that task's commit when the controller has written them before it (the commit then adds `docs/past-day-prices-plan.md`, and its message says "the plan's Deviations"), else into Task 8's commit, whose `git add` names the plan whatever is left.
- **Markdown files are the controller's to write:** this harness refuses a subagent's write to a `.md` file. A step that changes one (Task 8's docs) has the implementer give the file's full new text, or its exact edits, in its reply and stop; the controller writes it and resumes the implementer, which runs the step's checks and commits.
- **AWS.** No implementer or reviewer runs an AWS command. Task 6 needs the days since 26 November synced on the Mac: the main session syncs them in the main checkout (read-only on AWS) before it dispatches Task 6.
- **The count:** 29 planted bugs new and 4 moved, 3,497 to 3,526: an estimate until Task 5 counts them. By task: Task 1 plants 21, group `(q59 day price)`: 20 in the query (16 new, and the same breaks as the verdict's four on `day_price`) and 1 on the point's required `day_price`; Task 2 plants 2, `(q59 verdict)`, and retires the verdict's four, whose code leaves; Task 3 plants 1, `(q59 forecast)`; Task 4 plants 9, `(q59 stream)` 8 and `(q59 scoring)` 1. The 20 in Task 1's query each run one test (`DAY_PRICE_CLAUSES`), a few seconds each; the other 13 run whole test files. Task 5 measures the time they add to the weekly run.

## Global Constraints

- **The grade** above binds every task.
- **Commits:** one per task (fix rounds add their own), each message naming q59, as the branch's commits do. Before each, `git status`; stage only the task's files, every file the message names. No `gh`, no `git push`, no AWS command; implementers dispatch no subagents.
- **Commands** run from the worktree's root. `PY` is `../il-grocery-prices/.venv/bin/python`, the main checkout's; pytest's `pythonpath` (`src`, `tests`) makes it test the worktree's code. `$SCRATCH` is the session's scratch folder.
- **One heavy run at a time:** this 8 GB Mac runs one full suite, planted-bug run, real-day build or timing at a time across all worktrees, each through the lock script kept outside the repository: `$LOCK_SCRIPT` is its path, given in each brief. Every heavy run below is written out in full, `python3 "$LOCK_SCRIPT" <limit seconds> <command...>`: the shell is zsh, which never splits a variable into words, so a variable holding `python3 <path>` would be run as one command name and fail. Focused test files need no lock.
- **The full test command:** `python3 "$LOCK_SCRIPT" 1400 perl -e 'alarm shift; exec @ARGV' 1400 $PY -m pytest -p no:cacheprovider --cov=collector --cov=src/basket --cov=src/shopper --cov-fail-under=95` (the same three packages as CI's command). pytest already runs with `-q` (`pyproject.toml`): never add `-q`; read the exit code (0: all passed) and the summary line. Coverage stays at or above 95%; every changed line is covered.
- **When the full suite runs:** once per task, before its commit; after a rebase onto main; and in a fix round that touches a shared file (`tests/conftest.py`, `scripts/mutation_check.py`'s shared parts, a page or `search.js`). Otherwise a fix round runs the test files covering its change and its planted bugs.
- **The golden 90 days are never repinned in this plan.** The design's proof is that no byte moves: `tests/test_golden_90.py` passes unchanged in every task's full run. A golden failure is a finding: stop, and report the moved names (`tests/test_golden_90.py`'s message), never `GOLDEN_90_REPIN`.
- **Planted bugs:** a named entry in `scripts/mutation_check.py` for every rule, added in the task that adds the rule: `"<what the break does> (<group>)": ((path, tests), old_text, new_text)`. Each task's entries go at the end of `MUTATIONS`, after the previous task's. Each break leaves its file loadable: a test must fail on the rule, not on a parse error. The texts this plan gives are the breaks; copy each old text from the code as written (its spacing), and keep it unique in its file. A planted bug whose text a task moves is re-pointed with the same break, and named in the commit message; one whose rule leaves the code is retired, named in the commit message and in "Deviations". Each task runs every planted bug whose target file it changed, its new ones included, but not those run against the golden 90 days (Task 5 runs those): `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast <file>...`. Expected: every one CAUGHT. Two exceptions. A change to comments or docstrings alone, touching no planted bug's text and checked by no test, runs none of its file's planted bugs: `src/shopper/build.py`'s docstring (Task 4), the dbt model's comment and description (Task 2), the weekly workflow's comment (Task 8); the staleness check proves each of their texts still occurs once. And a planted bug one of whose test files a task changes while leaving its target file alone runs in Task 5, which passes the changed test files as well as the source files: those of `tests/test_chart.py`, `test_measures.py` and `test_product.py` (Task 1), `test_history.py`'s on `src/basket/rules.py` (Tasks 1 and 4), `test_score.py`'s on `forecast.py` and `freeze.py` (Task 4), and `test_verdict.py`'s and `test_forecast.py`'s, which Tasks 2 and 3 also run. Only pytest's exit 1 counts as caught. The check edits files in place: nothing else runs from the worktree meanwhile. Then the staleness check.
- **The staleness check** reads and edits nothing: `$PY -I -c "import importlib.util as u; s = u.spec_from_file_location('m', 'scripts/mutation_check.py'); m = u.module_from_spec(s); s.loader.exec_module(m); bad = [n for n, ((f, _), old, _) in m.MUTATIONS.items() if (m.ROOT / f).read_text().count(old) != 1]; print(len(m.MUTATIONS), bad or 'none stale')"`.
- **Tools kept outside the repository,** in `$SCRATCH`, made by the controller before Task 1 with these texts:

  `by_file.py`, a planted-bug run by target file or test file, the names passed from Python (the shell is zsh: never a shell array, never an unquoted variable):

  ```python
  """python -I by_file.py fast|all <file>...: run, through the worktree's scripts/mutation_check.py, every planted bug
  whose target file is one of <file>, or one of whose test files is (a test named "file::test" counts as its file);
  "fast" leaves out those whose tests are the golden 90 days. With none selected, nothing runs (the check given no name
  runs them all)."""
  import importlib.util
  import subprocess
  import sys

  mode, *files = sys.argv[1:]
  spec = importlib.util.spec_from_file_location("m", "scripts/mutation_check.py")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  names = [name for name, ((path, tests), _, _) in module.MUTATIONS.items()
           if (path in files or any(test.split("::")[0] in files for test in tests))
           and (mode == "all" or "tests/test_golden_90.py" not in tests)]
  if not names:
      sys.exit("no planted bug selected")
  print(f"{len(names)} planted bugs", flush=True)
  sys.exit(subprocess.call([sys.executable, "scripts/mutation_check.py", *names]))
  ```

  `held.py`, which runs a checkout's own code with DuckDB held to the site run's Lambda settings and says which code ran. `scripts/time_site_run.py` puts its own checkout's `src/` first on `sys.path` (`scripts/time_site_run.py:54`), so a timing runs the script of the checkout being timed, never the main checkout's script with `PYTHONPATH` pointed elsewhere; this wrapper runs `<checkout>/scripts/...` and `<checkout>/src`, and prints the module file it loaded:

  ```python
  """python -I held.py <checkout> <threads> (-m <module> | <script>) [args...]: run a checkout's own code with every DuckDB
  connection held to the site run's Lambda settings (SET threads = <threads>; DUCKDB_MEMORY_LIMIT 1200MB; a temp folder
  beside this file), the log's INFO lines shown (the build's "step" lines), and at the end the file shopper.history was
  loaded from and whether its Point has day_price: which code ran."""
  import logging
  import os
  import runpy
  import sys

  checkout, threads, *rest = sys.argv[1:]
  checkout = os.path.abspath(checkout)
  os.environ["DUCKDB_MEMORY_LIMIT"] = "1200MB"
  os.environ["DUCKDB_TEMP_DIRECTORY"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duckdb-temp")
  sys.path.insert(0, os.path.join(checkout, "src"))
  from basket import duck  # noqa: E402

  opened = duck.connect


  def held(env=None):
      con = opened(env)
      con.execute(f"SET threads = {int(threads)}")
      return con


  duck.connect = held
  logging.basicConfig(level=logging.INFO, format="%(message)s")
  try:
      if rest[0] == "-m":
          sys.argv = [rest[1], *rest[2:]]
          runpy.run_module(rest[1], run_name="__main__", alter_sys=True)
      else:
          sys.argv = [os.path.join(checkout, rest[0]), *rest[1:]]
          runpy.run_path(sys.argv[0], run_name="__main__")
  finally:
      history = sys.modules.get("shopper.history")
      with held() as con:
          settings = con.execute("SELECT current_setting('threads'), current_setting('memory_limit')").fetchone()
      print("code run:", history and history.__file__, history and "day_price" in history.Point.__dataclass_fields__,
            "duckdb:", settings, flush=True)
  ```

  `rows.py`, the forecasts a checkout's code makes for a real day, run through `held.py` (the Mac's build publishes the synced forecasts file, never its own rows: "Where the code differs from the design", 3):

  ```python
  """python rows.py <day> <tables folder>, run through held.py: the forecasts the checkout's code makes for the day from
  the synced tables: their count, and the SHA-256 of the CSV inside the gzip, every row given the same code value."""
  import gzip
  import hashlib
  import sys
  from datetime import date
  from pathlib import Path

  from basket.chains import SLUGS
  from shopper.forecast import forecasts, forecasts_csv
  from shopper.history import load

  day, tables = date.fromisoformat(sys.argv[1]), Path(sys.argv[2])
  rows = forecasts(load(tables, day, SLUGS), day)
  text = gzip.decompress(forecasts_csv(rows, "0" * 12))
  print(f"forecasts: {len(rows):,} rows, SHA-256 {hashlib.sha256(text).hexdigest()}", flush=True)
  ```

- **Test data never reads the clock:** fixed dates; `gzip.compress(..., mtime=0)`; every datetime time-zone aware. Barcodes, names, prices and promotions in tests are synthetic.
- **Nothing in the code deletes, and nothing writes the archive.** No table's columns change; `src/shopper/items.py`, `extract.py`, `src/basket/`, `template.yaml` and the archive's keys are not touched (the design's "Not changed").
- **Docs,** this plan included, in plain words with no "we"; public: no pointer to the owner's private notes, no email address, no session link.
- **Models** (the owner's rule): implementers and task reviews on the newest Opus (`opus`); the whole-branch review on Fable (`fable`), or on the newest Opus while Fable is at its usage limit, the report naming the swap; a task still open after fix round 3 escalates to Fable.
- **Any rule here may be argued:** an implementer or reviewer who feels strongly that a rule is wrong names it, says why and what it would do instead, and keeps following it until the controller decides.

## Review Focus

1. **A reader of a past day's promotions missed.** In Lambda it would stop the run at the first sale in a past window. Every read of `Point.promotions` in `src/` and `scripts/` reads the build's day's point, or reads a pair asked for every day's. Tests: Task 4 `test_a_past_days_promotions_are_not_carried`; the stand-ins `_Read` in `tests/test_forecast.py` (Task 3) and `tests/test_score.py` (Task 4), which stream as the pass will; the golden 90 days.
2. **Today's unread promotions against promotions not carried.** Today's point with its promotions not read is `()`, as now; a past point is None. Test: Task 4 `test_a_past_days_promotions_are_not_carried` (rows unread, read with none, and on promotion).
3. **The figures as shown.** DuckDB's `round` on a DECIMAL is a half away from zero, `basket.record.money` a half up: the same for a price above ₪0. A day price keeps its two places through the stream. Tests: Task 1 `test_the_day_price_clause_by_clause` (4.995, 4.994, every price compared as text), the as-before tests (by `repr`), Task 6's real rows (the archive's listed prices whose third decimal is a 5).
4. **A deal with no two-place price** (₪10,000,000,000 or more): it counts in `len(deals)`, and `least` passes over its NULL. Test: Task 1's two rows for it.
5. **Scoring's evidence.** The scores file's `first_day` and `promotion_id` still come from the promotions of each window's days. Tests: `test_a_frozen_day_scored_through_load`; the golden's scores files, pinned.

---

## Questions for the owner

None open. Each choice this plan makes is listed under "Where the design leaves room, this plan decides".

## Where the design leaves room, this plan decides

- **The query,** as Task 1 and Task 4 write it: a CTE `priced` over the view `items` holding `shown` (`round(listed, 2)`) and `deals` (the design's list), then the stream's columns, the day price last, as text: `CAST(CASE WHEN len(deals) > 0 THEN least(shown, list_min(deals)) WHEN on_promotion THEN NULL ELSE shown END AS VARCHAR)`. Its text goes through `_Decimals` like the other prices, so it keeps its two places.
- **Carrying the promotions:** `CASE WHEN day >= $promotions_from THEN coalesce(promotions, []) END`, a named parameter. `coalesce` keeps today's unread row `()`, as now; the CASE makes a row before the day NULL, read as None. `History.pairs(every_day: bool = False)`: `$promotions_from` is the history's day, or `date.min` with `every_day`. Checked for this plan in DuckDB 1.5.6: `coalesce` of a NULL struct list with `[]` keeps the list's type; a named parameter works inside the list comprehension; `date.min` binds.
- **`Point.day_price` is the last field,** after `promotions`. One place makes a point by position (`History.pairs`); every other maker names its fields.
- **The rule as it stood lives in `tests/shopper_random.py`:** `day_price_before(point, day)`, the old `verdict.day_price` word for word, with its own copy of S3's filter as it stood, and `priced(point)`, which gives a point made by hand its day price by that rule. Every test helper that makes a point by hand goes through `priced`; so S2 to S8's tests stand as they are.
- **The stand-ins stream as the pass will.** `_Read` in `tests/test_forecast.py` (Task 3) and in `tests/test_score.py` (Task 4) give each point before their day its promotions as None, unless asked for every day's. So every forecast and scoring test runs on pairs shaped as the pass gives them.
- **The clause planted bugs run the clause test alone:** a target of its own, `DAY_PRICE_CLAUSES = ("src/shopper/history.py", ["tests/test_history.py::test_the_day_price_clause_by_clause"])`, as the template's tables name the one test that must catch a break by itself. Each break is then proved against the row the design gives it, in seconds.
- **The four planted bugs that move:** Task 1 plants the same four breaks in the query, each keeping its words with the group `(q59 day price)`; Task 2 retires the verdict's four (`(q33 verdict)`) with `day_price`. Each commit has every rule covered.
- **The real-rows check:** the environment variable `GROCERY_REAL_TABLES` names a tables folder (the main checkout's `data/tables`); the test reads every items table under it that has its report, compares every row, and prints its counts (run with `-s`); skipped without the variable.
- **The real day before and after:** "before" is the branch's merge base with main, built from a detached worktree of it, `../il-grocery-prices-past-prices-base`, made by the controller; both builds read the main checkout's synced `data/` and write folders of their own in `$SCRATCH`.
- **Timing** goes through `held.py` (Global Constraints): the real day's builds (their `step pass` lines) and `scripts/time_site_run.py` over 91 days of synthetic tables, each checkout's own script.
- **The verdict's second planted bug,** "a day's price taken from another day's point" in the design, is the latest point's price taken for every tracked day.

## Where the code differs from the design

1. **The order inside the design's step 1.** It names "the point" (both of its changes) in step 1 and the readers in step 2. Sending past rows' promotions as None before the verdict reads `day_price` would fail the build in between (`verdict.py:164` reads every tracked day's promotions), and every task's commit must pass the full suite. So Task 1 adds the day price, and Task 4 stops the past rows' promotions, after the verdict (Task 2) and the forecast (Task 3) have stopped reading them.
2. **The `valid` clause's row** (`docs/past-day-prices.md:182`): "a lower promotion whose price was not read, beside one counting". A deal with no price joins `deals` as NULL when `valid` is not asked, and `list_min` passes over a NULL (`list_min([NULL::DECIMAL(12,2)])` is NULL, and `least(5.00, NULL)` is 5.00, in DuckDB 1.5.6, read for this plan): the break would pass. The row is an invalid deal with a lower price (`valid` false, `price` 3.00, as a deal that fails its checks), beside one counting at 4.50.
3. **The whole real day's `diff -r`** (`docs/past-day-prices.md:165`) cannot see the forecasts rows: the Mac's freezer returns the synced file and never compares or writes the build's own rows (`src/shopper/freeze.py:225-227`). Task 6 compares the rows apart (`rows.py`). And both builds must find the day's published site-day file and basket day file `unchanged`, else each writes its own, with its own run id and code fingerprint.
4. **The design's figures came from a measuring harness outside the repository** (`docs/past-day-prices.md:212`). `scripts/time_site_run.py` times synthetic tables only: it refuses a work folder it did not make and builds 20 November 2026 (`scripts/time_site_run.py:70`, `:340-342`). Task 6 times the real day through the build itself, held to Lambda's settings, and 91 days through `time_site_run.py`; its figures are not the design's and are not compared with them.
5. **The `day read as unknown` row** (`docs/past-day-prices.md:190`) shows its break only on a day on promotion: off promotion, both branches give the listed price. Its rows are on promotion.
6. **The stream's planted bugs** (`docs/past-day-prices.md:195`): "today's not sent" and "sent from the day after" are two breaks that leave today's point uncarried; this plan keeps both and adds five: an unread today sent as not carried, every day's asked for and today's alone sent, the pass given every day's, a point not carried read as none, and a past day's price worked out from the promotions carried, not the row's own (section 1's central rule, which no planted bug in the design's list breaks).
7. **Two existing tests read past promotions through the stream.** `test_the_pairs_stream_as_before` (`tests/test_history.py:394-429`, with `_pairs_before`) compares whole points by `repr`, so with the day price in a point, `_pairs_before` prices its points by the rule as it stood and the test also compares day prices (Task 1), and asks for every day's (Task 4). `test_a_pair_read_back_from_items_tables_has_its_outcomes` (`tests/test_forecast.py:294-320`) calls `outcome()`, whose evidence reads a past day's promotions: from Task 4 it asks for every day's.
8. **The two-place `price` is now read by a rule, while three docstrings call it for the eye.** `shopper.items` writes a deal's `price` "to the agora half up, for the eye only" (`src/shopper/items.py:45`; `_two`'s docstring, `:173`), and `shopper.deals.deal_from_row` says the two-place price "is for the eye" (`src/shopper/deals.py:180`). From Task 1, S1 reads it (the design's call 2), so a later change to `_two` would move verdicts. The design leaves `items.py` alone ("Not changed") and `deals.py` among the readers left alone, so neither docstring is edited here: the coupling is stated in words in the comment above `_POINTS` (Task 1).

## Files

| File | Task | What it holds |
|---|---|---|
| `src/shopper/history.py` | 1, 4 | each row's day price from the query; promotions carried from a day; the module's words on pairs and points |
| `tests/shopper_random.py` | 1 | the rule as it stood (`day_price_before`), `priced`, the generator's fix |
| `tests/test_history.py` | 1, 4 | the clause test, the as-before tests, the real-rows check; the stream's tests |
| `tests/test_verdict.py`, `test_chart.py`, `test_product.py`, `test_measures.py`, `test_forecast.py` | 1 | each hand-made point priced |
| `src/shopper/verdict.py`, `tests/test_verdict.py` | 2 | the tracked days read the day price; `day_price` gone |
| `dbt/models/intermediate/int_day_prices.sql`, `.yml` | 2 | the pointer to where S1 is worked out |
| `src/shopper/forecast.py`, `tests/test_forecast.py` | 3, 4 | closed days by value; the stand-in as the pass; through the tables |
| `src/shopper/score.py`, `tests/test_score.py`, `src/shopper/build.py` (words) | 4 | scoring asks for every day's; the stand-in as the pass |
| `scripts/mutation_check.py` | 1 to 4 | the planted bugs, `DAY_PRICE_CLAUSES`, `TIME_LIMIT`'s comment |
| `README.md`, `.github/workflows/mutations.yml`, `docs/operations.md`, `docs/README.md`, `docs/past-day-prices.md` | 8 | the counts, the weekly estimate, "Sizing", the index, the status line |

---

### Task 1: Each row's day price from the query

**Files:**
- Modify: `src/shopper/history.py` (`_POINTS` and its comment, `Point`, `History.pairs`, the module docstring's "Pairs and points"), `tests/shopper_random.py`, `tests/test_history.py`, `tests/test_verdict.py` (`_point`; the point with no listed price, line 267), `tests/test_chart.py` (`_point`), `tests/test_product.py` (`_pair`; the point at line 651), `tests/test_measures.py` (`_pair`), `tests/test_forecast.py` (`_point`), `scripts/mutation_check.py`

**Interfaces:**
- Produces, in `shopper.history`:

```python
_POINTS = """
    WITH priced AS (
        SELECT *, round(listed, 2) AS shown,
               [p.price FOR p IN promotions
                IF p.wide AND p.valid AND p.kind IS NOT NULL AND p."start" <= day AND day <= p."end"] AS deals
        FROM items)
    SELECT code, "column", day, CAST(listed AS VARCHAR), CAST(low AS VARCHAR), CAST(high AS VARCHAR), listing, wide,
           on_promotion, next_start, promotions,
           CAST(CASE WHEN len(deals) > 0 THEN least(shown, list_min(deals))
                     WHEN on_promotion THEN NULL
                     ELSE shown END AS VARCHAR)
    FROM priced ORDER BY code, "column", day
"""

@dataclass(frozen=True)
class Point:
    ...                                  # as now, then:
    day_price: Decimal | None            # S1, worked out by the query; None on a sale day of unknown price
```

  `History.pairs` unpacks the twelfth column, `day_price`, and makes each point by position with `decimals[day_price]` last. The comment above `_POINTS` states the rule clause by clause, against the Python it replaced (the design's section 1 table), in words only, with no SQL in it: a planted bug's text (`round(listed, 2) AS shown`, `p."start" <= day` and the rest) must occur once in `history.py`, and a copy in a comment would make it twice. The clauses: the listed price to two places (a half away from zero on a DECIMAL, the same as `money`'s half up above ₪0); S3's filter on the row's own day; a deal's two-place `price`, written by `shopper.deals.to_agora` when the table was made; the lower of the two; on promotion with nothing counting, no price; an unread day's NULL `on_promotion` falls to the listed price; a deal with no two-place price counts among the deals and the lower of the two passes over it. It also says that the two-place price, which `shopper.items` and `shopper.deals` describe as for the eye, is read here by S1, so a change to how `shopper.items` writes it would move verdicts ("Where the code differs from the design", 8). The module docstring's "Pairs and points" names the day price and where it is worked out, also in words.

- Produces, in `tests/shopper_random.py` (its docstring says it also keeps the day price's rule as it stood):

```python
def _counts_before(struct: dict, day: date) -> bool:
    """S3's filter as `shopper.verdict.counts_today` stated it before the day price moved into the query."""
    return bool(struct["wide"] and struct["valid"] and struct["kind"] is not None
                and struct["start"] <= day <= struct["end"])


def day_price_before(point: Point, day: date) -> Decimal | None:
    """`shopper.verdict.day_price` as it stood before the history's query worked the day price out (S1): the lower of
    the listed price and the lowest promotion counting on `day`, as shown; None on a sale day of unknown price."""
    listed = Decimal(money(point.listed))
    deals = [to_agora(deal_from_row(found).price) for found in point.promotions if _counts_before(found, day)]
    if deals:
        return min(listed, *deals)
    return None if point.on_promotion else listed


def priced(point: Point) -> Point:
    """The point with the day price `day_price_before` gives it on its own day; None when it has no listed price."""
    return replace(point, day_price=None if point.listed is None else day_price_before(point, point.day))
```

  The generator's fix (`promotion`, line 55): `"price": None if exact is None else to_agora(Fraction(exact))`, the exact price to the agora as `shopper.items` writes it, in place of the fixed 4.49. It draws nothing more from the generator, so every other random history stays the same. `pair` makes each point with `day_price=None` and returns it through `priced`.

- [ ] **Step 1: The rule as it stood,** `priced` and the generator's fix in `tests/shopper_random.py`, as above (imports: `dataclasses.replace`, `fractions.Fraction`, `basket.record.money`, `shopper.deals.deal_from_row` and `to_agora`).
- [ ] **Step 2: Write the failing tests** in `tests/test_history.py`:
  - `test_the_day_price_clause_by_clause`: Rami Levy's items tables of DAY and of `back(5)`, one row a code (`shopper_random.code(n)`), listed 5.00 unless said, each promotion a copy of `PROMOTION` (`tests/test_history.py:31`) changed as said. A promotion's price is changed in both its fields together, `price` and `price_exact` (4.20 and "21/5", 4.50 and "9/2", 5.50 and "11/2", 3.00 and "3", 4.10 and "41/10"): the query reads `price` and `day_price_before` reads `price_exact`, so a copy with one changed and the other left at `PROMOTION`'s 7.90 and "79/10" fails the row's equality check on the test's own data. The day prices from `load(...).pairs()`, compared as text (`str`, so places count) with the expected, and each also equal to `day_price_before(point, point.day)`. The rows (the design's table, with "Where the code differs from the design", 2 and 5):

    | Row | Expects |
    |---|---|
    | listed 4.995 (low 4.99, high 5.00), no promotion | "5.00" |
    | listed 4.994 | "4.99" |
    | two counting, 4.50 and 4.20 | "4.20" |
    | one counting at 5.50 | "5.00" |
    | one at 3.00 not wide, off promotion | "5.00" |
    | one at 3.00 not valid, beside one counting at 4.50 | "4.50" |
    | one at 3.00 with no kind, off promotion | "5.00" |
    | one at 4.20 starting on the row's day | "4.20" |
    | one at 4.20 starting the day after | "5.00" |
    | one at 4.20 ending on the row's day | "4.20" |
    | one at 4.20 that ended the day before | "5.00" |
    | on `back(5)`: one at 4.20 from `back(6)` to `back(3)` (it ran on the row's day and ended before the build's) | "4.20" |
    | on promotion, nothing counting (one not valid) | None |
    | on promotion, one counting at 4.20 | "4.20" |
    | promotions not read (`on_promotion` None, `promotions` None) | "5.00" |
    | on promotion, one counting with no two-place price (`price` None, `price_exact` "10000000000") | "5.00" |
    | the same beside one counting at 4.10 | "4.10" |

  - `test_a_point_made_without_a_day_price_is_an_error` (the design's section 2: `day_price` is a required field, and a point made without one is an error, never "unknown"): a `Point` made by keywords with every field but `day_price` raises `TypeError` (`pytest.raises(TypeError)`).
  - `test_each_points_day_price_is_the_rule_as_it_stood` (the design's "As before"): two chains' random tables of 91 days through `shopper_random.write_tables` (`random.Random(59)`; Shufersal 60 codes, Rami Levy 40, as `test_the_pairs_stream_as_before`), `load`, then a helper `_compare_day_prices(history)` that asserts, for every point, `repr(point.day_price) == repr(day_price_before(point, point.day))`, naming the first three that differ, and returns its counts: points, points with a promotion that counts, sale days of unknown price, days whose promotions were not read, listed prices whose third decimal is a 5. Here: points more than `BATCH`, and each of the next three above 0.
  - `test_every_real_rows_day_price_is_the_rule_as_it_stood`, skipped unless `GROCERY_REAL_TABLES` is set: every `items/chain=*/date=*/items.parquet` under that folder with its `report.json` beside it, each with the day its folder names, read as one `History` (its day the latest, no column-days), through `_compare_day_prices`; it prints one line: the tables, the rows and the four counts.
  - `_pairs_before` gives each point `day_price=None` and returns it through `shopper_random.priced`, so `test_the_pairs_stream_as_before` compares day prices too; `_pair` (the windows) likewise; the two points the stream tests expect (lines 183 and 208) are given their day prices (the listed price to two places; 4.50).
- [ ] **Step 3: Run** `$PY -m pytest -p no:cacheprovider tests/test_history.py`. Expected: exit 1 (a `Point` has no `day_price`).
- [ ] **Step 4: Implement** `src/shopper/history.py` to the interfaces.
- [ ] **Step 5: Every other hand-made point priced:** `tests/test_verdict.py` (`_point`, and the point with no listed price, `day_price=None`), `tests/test_chart.py` (`_point`), `tests/test_product.py` (`_pair`, and the point at line 651), `tests/test_measures.py` (`_pair`), `tests/test_forecast.py` (`_point`): each made with `day_price=None` and returned through `shopper_random.priced`.
- [ ] **Step 6: Run** the seven changed test files, then `$PY -m pytest -p no:cacheprovider tests/test_history.py::test_the_day_price_clause_by_clause` alone (its time by pytest's summary line, for `TIME_LIMIT`'s comment and for Deviations), then the full test command. Expected: exit 0 each; the golden passes with no repin; the real-rows test skipped.
- [ ] **Step 7: Planted bugs.** The target `DAY_PRICE_CLAUSES` (above), after `SHOP_HISTORY`, with a comment: the day price's rule, clause by clause, each break caught by the clause test by itself. `TIME_LIMIT`'s comment gains the clause test's unmutated time. Group `(q59 day price)`, 21: the first 20 on target `DAY_PRICE_CLAUSES`, the last on `SHOP_HISTORY`:
  1. "the listed price not rounded in the day price": `round(listed, 2) AS shown` to `listed AS shown`
  2. "the listed price rounded down in the day price": to `trunc(listed, 2) AS shown`
  3. "the listed price rounded up in the day price": to `CAST(ceil(listed * 100) / 100 AS DECIMAL(13,2)) AS shown`
  4. "the highest counting deal taken for the day price": `least(shown, list_min(deals))` to `least(shown, list_max(deals))`
  5. "the day price the listed price alone" (moved): `THEN least(shown, list_min(deals))` to `THEN shown`
  6. "a deal above the listed price taken for the day price": `least(shown, list_min(deals))` to `list_min(deals)`
  7. "a not-wide deal in the day price" (moved): `IF p.wide AND p.valid` to `IF p.valid`
  8. "an invalid deal in the day price" (moved): `p.wide AND p.valid AND p.kind` to `p.wide AND p.kind`
  9. "a deal with no kind in the day price": `AND p.kind IS NOT NULL AND` to `AND`
  10. "a deal not yet started in the day price": `p."start" <= day AND ` removed
  11. "a deal's first day left out of the day price": `p."start" <= day` to `p."start" < day`
  12. "an ended deal in the day price": `AND day <= p."end"]` to `]`
  13. "a deal's last day left out of the day price": `day <= p."end"` to `day < p."end"`
  14. "a past day's deals judged on the build's day": `p."start" <= day AND day <= p."end"] AS deals` and the CTE's `FROM items)` after it, as one text, to `p."start" <= last AND last <= p."end"] AS deals` and `FROM (SELECT *, max(day) OVER () AS last FROM items))` (the latest day read is the build's day, whose table is required). A subquery is not allowed in a list comprehension (DuckDB 1.5.6: "subqueries in lambda expressions are not supported"), hence the window.
  15. "a sale day of unknown price given the listed price" (moved): the line `WHEN on_promotion THEN NULL` removed
  16. "the day price's branches in the other order": the two `WHEN` lines swapped
  17. "an unread day read as a sale day of unknown price": `WHEN on_promotion THEN NULL` to `WHEN on_promotion IS NOT FALSE THEN NULL`
  18. "a deal with no two-place price read as unknown": `WHEN len(deals) > 0 THEN` to `WHEN list_min(deals) IS NOT NULL THEN` (the dbt model's form)
  19. "the day price streamed as a floating-point number": `ELSE shown END AS VARCHAR)` to `ELSE shown END AS DOUBLE)`
  20. "the listed price streamed as the day price": `decimals[day_price]` to `decimals[listed]`
  21. "a point made without a day price taken as unknown" (target `SHOP_HISTORY`): `day_price: Decimal | None` to `day_price: Decimal | None = None`; caught by `test_a_point_made_without_a_day_price_is_an_error`, since every other maker of a point gives its day price

  Re-point 'the pairs by column, not by code (q22 history)' to `FROM priced ORDER BY code, "column", day`, the same break. Run `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast src/shopper/history.py`, then the staleness check. Expected: every one CAUGHT; `3518 none stale`.
- [ ] **Step 8: Commit:** `git add src/shopper/history.py tests/shopper_random.py tests/test_history.py tests/test_verdict.py tests/test_chart.py tests/test_product.py tests/test_measures.py tests/test_forecast.py scripts/mutation_check.py && git commit -m "The site run's past days (q59): each row's day price (S1) worked out by the history query from the row's own promotions; Point.day_price; the rule as it stood kept in the tests, the as-before tests and the clause test; the random promotion's two-place price to the agora"`. The message's body names the re-pointed planted bug and the clause test's time.

### Task 2: The verdict reads each day's price

**Files:**
- Modify: `src/shopper/verdict.py` (`tracked`, `day_price` removed, the imports, the docstring's S1), `tests/test_verdict.py`, `dbt/models/intermediate/int_day_prices.sql` (line 2's comment), `dbt/models/intermediate/int_day_prices.yml` (line 5's pointer), `scripts/mutation_check.py`

**Interfaces:**
- `tracked` gives `Day(point.day, point.day_price, bool(point.on_promotion))` for each point `promotion_points` reads; `day_price` leaves `verdict.py`, and `Point` leaves its imports if nothing else uses it. `counts_today` stays: today's S3 reads it. The docstring's S1 says the day price is worked out for every row by `shopper.history`'s query (`Point.day_price`), from the row's own promotions on its own day, and the verdict reads it.
- The dbt model's comment and description name where each rule now lives: S1's day price as `src/shopper/history.py`'s query works it out, S3's filter as `src/shopper/verdict.py` states it, S0's tracked day as `src/shopper/measures.py` reads it. A comment only: no model's SQL changes.

- [ ] **Step 1: Write the failing test,** `test_a_tracked_day_takes_its_points_day_price`: points made with their day prices given outright, not through `priced`: `back(2)` listed 5.00, day price 4.20, on promotion, no struct; `back(1)` listed 5.00, day price 3.90, off promotion; `back(3)` listed 5.00, day price None, on promotion; today listed 5.00, day price 6.00. `tracked` gives `(Day(back(3), None, True), Day(back(2), D("4.20"), True), Day(back(1), D("3.90"), False))`: the verdict works nothing out. Remove `test_the_day_price_is_the_lower_of_listed_and_the_lowest_counting_deal` (its clauses are Task 1's clause test), the `day_price` line of `test_a_zero_link_promotion_is_not_a_sale` (Task 1's "no kind" row), and `day_price` from the imports.
- [ ] **Step 2: Run** `$PY -m pytest -p no:cacheprovider tests/test_verdict.py`. Expected: exit 1, the new test alone failing (the old `tracked` works the prices out from the points' promotions, none here, so its prices are None, None and 5.00: the two days on promotion unknown, the day off promotion its listed price).
- [ ] **Step 3: Implement** `verdict.py` and the dbt pointer.
- [ ] **Step 4: Run** `tests/test_verdict.py`, `tests/test_chart.py`, `tests/test_product.py`, `tests/test_shop_words.py`, then the full test command. Expected: exit 0; the golden passes with no repin.
- [ ] **Step 5: Planted bugs,** group `(q59 verdict)`, target `SHOP_VERDICT`, 2: "the listed price taken for a tracked day's price" (`Day(point.day, point.day_price,` to `Day(point.day, Decimal(money(point.listed)),`); "a tracked day's price taken from the latest point" (the same text to `Day(point.day, pair.points[max(pair.points)].day_price,`). Retire the four whose text leaves with `day_price`: 'the day price the listed price alone (q33 verdict)', 'a not-wide deal in the day price (q33 verdict)', 'an invalid deal in the day price (q33 verdict)', 'a sale day of unknown price given the listed price (q33 verdict)'; their breaks live in the query since Task 1. Run `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast src/shopper/verdict.py`, then the staleness check (it covers the dbt planted bugs' texts, which a comment cannot move: the dbt model's planted bugs are not run, Global Constraints' first exception). Expected: every one CAUGHT; `3516 none stale`.
- [ ] **Step 6: Commit:** `git add src/shopper/verdict.py tests/test_verdict.py dbt/models/intermediate/int_day_prices.sql dbt/models/intermediate/int_day_prices.yml scripts/mutation_check.py && git commit -m "The site run's past days (q59): the verdict's tracked days read each point's day price; verdict.day_price leaves the code (kept in the tests); the dbt model names where S1 is now worked out"`. The body names the four retired planted bugs and where their breaks now live.

### Task 3: The forecast's closed days by their values

**Files:**
- Modify: `src/shopper/forecast.py` (`_judged` split, `closed_days`, `forecasts`, the docstring's F3 paragraph), `tests/test_forecast.py`, `scripts/mutation_check.py`

**Interfaces:**

```python
def _value(window: Sequence[tuple[bool, Point | None]]) -> tuple[int | None, int, Point | None]:
    """F1's value over a window's days in day order (1, 0, or None with more than MAX_HOLES holes), its holes, and its
    first day read on a wide promotion (None without a 1): no promotion is read."""

def _judged(window: Sequence[tuple[bool, Point | None]]) -> Outcome:
    """`_value`, then a 1's evidence from its first day's promotions: `outcome`'s, which scoring calls."""

def closed_days(pair: Pair, column_days: Mapping[tuple[str, date], ColumnDay],
                day: date) -> list[tuple[date, int]]:            # each closed day with its outcome's value
```

  `_value` holds the loop as `_judged` has it now (its holes, its first day on a wide promotion, the MAX_HOLES rule); `_judged` returns `Outcome(value, holes, None, None)` for a value other than 1, else the evidence as now. `closed_days` takes each window's value through `_value`; `forecasts()` reads the values (`for seen, value in closed`, `own = [value for _, value in closed]`). The docstring's F3 paragraph says `closed_days` gives each closed day with its outcome's value, and that no closed day reads a promotion: the evidence is `outcome`'s alone.

- [ ] **Step 1: Write the failing tests** in `tests/test_forecast.py`:
  - `_Read.pairs(self, every_day=False)` streams the pairs as the pass will from Task 4: each point before the history's day with its promotions None (`dataclasses.replace`), unless `every_day`.
  - The closed-day tests compare days and values: `test_t_equal_to_d_minus_14_is_closed_and_d_minus_13_is_not` (values `[0, 1, 1]`; the evidence of `ahead(-14)` read from `outcome()`), `test_closed_days_are_the_eligible_ones_with_their_outcomes` (renamed `..._with_their_values`: `[(ahead(-40), 1), (ahead(-20), 0)]`, and `outcome()` for the evidence), `test_a_closed_day_with_more_than_four_holes_is_left_out` (the four holes read from `outcome()`), `test_later_days_change_nothing` (`(ahead(-14), 0)`), `test_a_pair_read_back_from_items_tables_has_its_outcomes` (values from `closed_days`, outcomes from `outcome()`); `test_closed_days_outcomes_and_answers_as_before` compares `closed_days` with `_closed_days_before`'s days and values.
  - `test_the_forecasts_need_no_past_promotions`: over `_hazard_pairs()`, `_b_pairs(EXPRESS)`, `_blend_pairs(SHELI)` and 200 random pairs (`shopper_random.pair`, `random.Random(59)`, on the three columns, the days of `_records`), `forecasts` of the pass's stream (`_Read`) equals `forecasts` of every day's (a `_Read` whose `pairs` always asks for every day's), and so does each random pair's `closed_days`; at least one forecast has a pair of its own share (`a_from == "pair"`), and some closed day's value is 1.
- [ ] **Step 2: Run** `$PY -m pytest -p no:cacheprovider tests/test_forecast.py`. Expected: exit 1 (a TypeError from a past point's None promotions; outcomes where values are expected).
- [ ] **Step 3: Implement** `src/shopper/forecast.py` to the interfaces.
- [ ] **Step 4: Run** `tests/test_forecast.py` and `tests/test_score.py`, then the full test command. Expected: exit 0; the golden passes with no repin.
- [ ] **Step 5: Planted bugs.** Group `(q59 forecast)`, target `SHOP_FORECAST`, 1: "closed days judged with their evidence" (`value = _value(read[at + AHEAD.start:at + AHEAD.stop])[0]` to `value = _judged(read[at + AHEAD.start:at + AHEAD.stop]).value`). Re-point, each with the same break: 'a day after d read (q22 F3)' and 'a day after d read, in the golden (q22 golden)' (the `_value` line, its slice moved one day on); 'a closed day with five holes kept (q22 F3)' (`        if value is not None:\n` to `        if True:\n`); 'A over all days, not closed ones (q22 F5)' (`own = [value for _, value in closed]` to `own = [v for v in (_value([_read(pair, column_days, day - timedelta(days=back) + timedelta(days=ahead)) for ahead in AHEAD])[0] for back in range(1, READ_DAYS + 1)) if v is not None]`: the same break through `_value`, since `outcome()` would now stop on a past point's None promotions and catch it for another reason). Run `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast src/shopper/forecast.py`, then the staleness check. Expected: every one CAUGHT; `3517 none stale`.
- [ ] **Step 6: Commit:** `git add src/shopper/forecast.py tests/test_forecast.py scripts/mutation_check.py && git commit -m "The site run's past days (q59): the forecast's closed days carry their outcomes' values and read no promotion; the evidence stays outcome()'s; the forecast tests stream pairs as the pass will"`. The body names the four re-pointed planted bugs.

### Task 4: Promotions for the history's day alone; scoring asks for every day's

**Files:**
- Modify: `src/shopper/history.py` (`_POINTS`, `History.pairs`, `Point.promotions`, the module docstring's "Pairs and points"), `src/shopper/score.py` (`scores_csv`, the docstring), `src/shopper/build.py` (the docstring's step 5), `tests/test_history.py`, `tests/test_score.py`, `tests/test_forecast.py`, `scripts/mutation_check.py`

**Interfaces:**
- `_POINTS`: its `promotions` column becomes `CASE WHEN day >= $promotions_from THEN coalesce(promotions, []) END`.
- `History.pairs(self, every_day: bool = False) -> Iterator[Pair]`: `since = date.min if every_day else self.day`; `con.execute(_POINTS, {"promotions_from": since})`; each point's promotions `None if promotions is None else tuple(promotions)`. Its docstring: every pair read, by code, then column; each point's promotions carried on the history's day (today's alone), or on every day with `every_day`, and None on a day not carried.
- `Point.promotions: tuple[dict, ...] | None`: a tuple when carried, `()` when there are none or they were not read that day; None when not carried, so code that reads a past day's promotions in the pass fails at once.
- `scores_csv` streams `history.pairs(every_day=True)`. Its docstring says why: an outcome's evidence reads the promotions of the window's days.
- `build.py`'s docstring, step 5: the one pass carries each point's promotions on the day alone; the verdict reads each day's price, the forecasts each day's sale flag; no past day's promotions are read.
- The module docstring's "Pairs and points": promotions are carried from the day `pairs` is given (the history's, or every day's for scoring).

- [ ] **Step 1: Write the failing tests:**
  - `tests/test_history.py`, `test_a_past_days_promotions_are_not_carried`: Rami Levy's tables of `back(3)` and DAY; code A on a promotion counting at 7.90 from `back(5)` to `DAY + 3` on both days; on DAY, code B with its promotions not read (`on_promotion` None, `promotions` None) and code C read with none (`promotions` []). With `pairs()`: A's `back(3)` point has promotions None and day price "7.90"; A's DAY point carries its one struct (`promotion_id` "7"); B's and C's DAY points have `()`.
  - `test_every_days_promotions_on_request`: the same tables, `pairs(every_day=True)`: A's `back(3)` point carries its struct; every point's day price equals the default stream's.
  - `test_the_pairs_stream_as_before`, `test_each_points_day_price_is_the_rule_as_it_stood`, the real-rows test and the clause test's comparison with the rule as it stood read `pairs(every_day=True)`. The clause test's expected texts stay on `pairs()`, the pass's stream, so its `back(5)` row is a past row whose promotions are not carried.
  - `tests/test_score.py`: `_Read.pairs(self, every_day=False)` as `tests/test_forecast.py`'s (Task 3): before its day, promotions None unless every day's is asked.
  - `tests/test_forecast.py`: `test_a_pair_read_back_from_items_tables_has_its_outcomes` reads its pair with `pairs(every_day=True)` for `outcome()`, and its closed days equal those of the default stream's pair. `test_forecasts_through_load_need_no_past_promotions`: random tables of 91 days (`shopper_random.write_tables`, `random.Random(60)`, Shufersal, 40 codes), `forecasts(history, DAY)` (today's promotions alone) equals `forecasts` of a history whose `pairs` asks for every day's, and is not empty.
- [ ] **Step 2: Run** the three test files. Expected: exit 1 (`pairs` takes no `every_day`; past points carry their promotions).
- [ ] **Step 3: Implement** to the interfaces.
- [ ] **Step 4: Run** `tests/test_history.py`, `tests/test_score.py`, `tests/test_forecast.py`, `tests/test_shop_build.py`, then the full test command. Expected: exit 0; the golden passes with no repin (its scores files carry the evidence, so scoring still reads every day's promotions).
- [ ] **Step 5: Planted bugs.** Group `(q59 stream)`, target `SHOP_HISTORY`, 8: "a past day's price worked out from the promotions carried, not the row's own" (in the query's CTE, `[p.price FOR p IN promotions` to `[p.price FOR p IN CASE WHEN day >= $promotions_from THEN promotions END`: the design's central rule; in DuckDB 1.5.6 it turns a past sale day into a day of unknown price, with no TypeError; caught by `test_a_past_days_promotions_are_not_carried`, A's `back(3)` day price "7.90", and by the clause test's `back(5)` row); "every day's promotions sent in the pass" (`CASE WHEN day >= $promotions_from THEN coalesce(promotions, []) END` to `coalesce(promotions, [])`); "today's promotions not sent" (`THEN coalesce(promotions, []) END` to `THEN NULL END`); "promotions sent from the day after the history's" (`day >= $promotions_from` to `day > $promotions_from`); "an unread day's promotions sent as not carried" (`THEN coalesce(promotions, []) END` to `THEN promotions END`); "every day's promotions asked for, today's alone sent" (`since = date.min if every_day else self.day` to `since = self.day`); "the pass given every day's promotions" (the same text to `since = date.min`); "promotions not carried read as none" (`None if promotions is None else tuple(promotions)` to `tuple(promotions or ())`). Group `(q59 scoring)`, target `SHOP_SCORE`, 1: "scoring asking for today's promotions alone" (`history.pairs(every_day=True)` to `history.pairs()`). Run `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast src/shopper/history.py src/shopper/score.py` (`build.py`'s docstring alone changes: Global Constraints' first exception), then the staleness check. Expected: every one CAUGHT; `3526 none stale`.
- [ ] **Step 6: Commit:** `git add src/shopper/history.py src/shopper/score.py src/shopper/build.py tests/test_history.py tests/test_score.py tests/test_forecast.py scripts/mutation_check.py && git commit -m "The site run's past days (q59): the history query sends a row's promotions only from the build's day (None before it, never read as none); scoring asks for every day's, for its evidence; the scoring tests stream pairs as the pass does"`.

### Task 5: The whole branch's checks

From this worktree, with no other heavy run anywhere. Nothing is committed unless a check fails and a fix follows (test-first, with its planted bug, a fix round of its own).

- [ ] **Step 1:** The full test command. Expected: exit 0, coverage at or above 95%. The count, coverage and time for Deviations.
- [ ] **Step 2:** `python3 "$LOCK_SCRIPT" 14400 $PY -I $SCRATCH/by_file.py all src/shopper/history.py src/shopper/verdict.py src/shopper/forecast.py src/shopper/score.py tests/test_history.py tests/test_verdict.py tests/test_forecast.py tests/test_score.py tests/test_chart.py tests/test_measures.py tests/test_product.py`, timed: every planted bug on the four changed source files, and every one whose tests are a test file the branch changed (Global Constraints' second exception: those on `chart.py`, `measures.py`, `product.py`, `shell.py` and `look.css` through `tests/test_chart.py`, `test_measures.py` and `test_product.py`, on `src/basket/rules.py` through `tests/test_history.py`, on `freeze.py` through `tests/test_score.py`); about 345 by the plan's count (316 by this selection on main's list today, less the verdict's 4 retired, plus the 33 added). The five golden planted bugs on these files are included, `FORECAST_FOR_SHOP_GOLDEN`'s three and `VERDICT_FOR_SHOP_GOLDEN`'s two: the golden runs 417 to 552 s alone on the Mac by `TIME_LIMIT`'s comment, so about 35 to 50 minutes for those five. Then the staleness check. Expected: every one CAUGHT; `3526 none stale` (the count as Tasks 1 to 4 left it; if it differs, the true count for Deviations). The counts and the time for Deviations.
- [ ] **Step 3:** Each target set's unmutated time by pytest's summary line, for Deviations and Task 8's weekly estimate: `tests/test_history.py`, `tests/test_history.py::test_the_day_price_clause_by_clause`, `tests/test_verdict.py`, `tests/test_forecast.py`, `tests/test_score.py`.
- [ ] **Step 4:** The design's "Not changed": `git diff --stat $(git merge-base main HEAD) -- src/shopper/items.py src/shopper/extract.py src/basket template.yaml site-template.yaml` prints nothing. Every read of promotions: `grep -n '\.promotions\b' src/shopper/*.py scripts/*.py | grep -v '^scripts/mutation_check.py:'` read line by line (the planted bugs' texts left out; a module path such as `shopper.promotions.KNOWN_FIELDS` still matches and is passed over); each read of `Point.promotions` is of the build's day's point, or of a pair streamed with every day's. The list for Deviations.

### Task 6: On the Mac: every real row, a whole real day before and after, and the timing

**Before it** (the main session, which alone runs AWS): in the main checkout, `sh scripts/sync.sh <day>` (read-only on AWS, after its identity check) for each day from 27 November 2026 to the latest day the site run has published, written `<day>` below; then `ls ../il-grocery-prices/data/tables/items/chain=*/date=<day>/items.parquet` shows the five chains, and `../il-grocery-prices/site/site-days/<day>.json` is there. The controller makes the base worktree: `git worktree add --detach ../il-grocery-prices-past-prices-base $(git merge-base main HEAD)`.

Every run below is heavy: one at a time, through the lock script (`python3 "$LOCK_SCRIPT" <limit> ...`, written out in each command), with nothing else running from this worktree.

- [ ] **Step 1: Every real row.** `env DUCKDB_MEMORY_LIMIT=1200MB DUCKDB_TEMP_DIRECTORY="$SCRATCH/duckdb-temp" GROCERY_REAL_TABLES=../il-grocery-prices/data/tables python3 "$LOCK_SCRIPT" 1400 $PY -m pytest -p no:cacheprovider -s tests/test_history.py -k real_rows`. Expected: exit 0, one passed, and its line of counts (for Deviations). The design read 150 tables, 3,907,595 rows, 983,294 with a promotion that counts, 25,522 sale days of unknown price and 56 listed prices whose third decimal is a 5 over 1 to 30 November; more days give more rows.
- [ ] **Step 2: The whole real day, built at both commits.** For each of `before` and `after`, a site folder with the published copies the build compares with: `for X in before after; do mkdir -p "$SCRATCH/past-day/$X/site/forecasts" && cp -R ../il-grocery-prices/site/days ../il-grocery-prices/site/site-days "$SCRATCH/past-day/$X/site/" && { [ ! -f ../il-grocery-prices/site/forecasts/ledger.csv ] || cp ../il-grocery-prices/site/forecasts/ledger.csv "$SCRATCH/past-day/$X/site/forecasts/"; }; done`. Then, one after the other:
  - `python3 "$LOCK_SCRIPT" 3600 /usr/bin/time -l $PY -I $SCRATCH/held.py ../il-grocery-prices-past-prices-base 2 -m shopper.build --day <day> --collected-by 12:03 --data ../il-grocery-prices/data --site "$SCRATCH/past-day/before/site"`
  - `python3 "$LOCK_SCRIPT" 3600 /usr/bin/time -l $PY -I $SCRATCH/held.py . 2 -m shopper.build --day <day> --collected-by 12:03 --data ../il-grocery-prices/data --site "$SCRATCH/past-day/after/site"`

  Expected of each: exit 0; `basket day: unchanged` and `site day: unchanged` (else stop and report: a build that writes its own site-day file differs by its run id and code fingerprint); a `step pass` line; its last line `code run:` naming `../il-grocery-prices-past-prices-base/src/shopper/history.py` and `False` for `before`, this worktree's `src/shopper/history.py` and `True` for `after`, and `duckdb: (2, '1.1 GiB')` (`current_setting('threads')` is an integer; 1,200 MB shown in GiB). Both builds write the day's covered registry and a basket record each under the main checkout's `data/`, as every Mac build does.
- [ ] **Step 3: The comparison.** `diff -r "$SCRATCH/past-day/before/site" "$SCRATCH/past-day/after/site"` prints nothing (exit 0); `find "$SCRATCH/past-day/after/site" -type f | wc -l`, for Deviations. The forecasts rows, which the folders cannot show: `python3 "$LOCK_SCRIPT" 3600 $PY -I $SCRATCH/held.py ../il-grocery-prices-past-prices-base 2 $SCRATCH/rows.py <day> ../il-grocery-prices/data/tables`, then the same with `.`: the same count and the same SHA-256.
- [ ] **Step 4: The timing at the days the archive holds.** A second pair of builds, `before` then `after`, into two fresh folders made as in Step 2 (`before2`, `after2`). From all four builds, for Deviations: `step pass`, `step scoring` and the build's other `step` lines (wall seconds), `/usr/bin/time -l`'s maximum resident set size, and `uptime`'s load averages before and after each.
- [ ] **Step 5: The timing at 91 days** (synthetic tables at the full scale of 7 November 2026, `scripts/time_site_run.py`, each checkout's own copy through `held.py`): `python3 "$LOCK_SCRIPT" 3600 $PY -I $SCRATCH/held.py ../il-grocery-prices-past-prices-base 2 scripts/time_site_run.py --work "$SCRATCH/past-day-91" --make --days 91 --bare`, then `python3 "$LOCK_SCRIPT" 3600 $PY -I $SCRATCH/held.py . 2 scripts/time_site_run.py --work "$SCRATCH/past-day-91" --bare`, then each once more without `--make`. Expected: each run's `code run:` line as in Step 2; for Deviations, each step's CPU seconds and its estimate had it all run on the performance cores, "the one pass", "a bare pass over the pairs" (the stream alone), the peak resident, and the load averages. Expected direction, not figures: the branch's pass and bare stream below the base's in both pairs.

### Task 7: The whole-branch review

- [ ] **Step 1:** Dispatch a reviewer that has not seen the build, on Fable (`fable`), or on the newest Opus while Fable is at its usage limit, the report naming the swap. Give it `git diff $(git merge-base main HEAD)...q59-past-prices`, `docs/past-day-prices.md`, this plan with its Deviations, and the line on arguing a rule (Global Constraints). Ask for findings by severity against: every reader of a point's promotions in `src/` and `scripts/`, past and present (the design's section 3); the query's rule clause by clause against the rule as it stood and `docs/store-first.md` S1 and S3, DuckDB's NULL and rounding semantics included; today's `()` against None; scoring's evidence; whether each as-before test compares places (`repr`, `str`); the generator's fix; the real-rows test; whether each planted bug is caught on its rule, not on an error; this plan's Review Focus and "Where the design leaves room"; and whether Task 6's figures in Deviations support what Task 8 will write. The reviewer reads only: no commits, no `gh`, no push, no AWS, no network.
- [ ] **Step 2:** Check each finding against its source before acting on it. Fix what holds, test-first, each fix with its planted bug; a scoped re-review of the fixes (Opus); the fixes' test files and planted bugs, and the full test command when a fix touches a shared file. A fix to the query or the stream runs Task 6's Steps 1 to 3 again. Every change for Deviations.

### Task 8: The docs' figures

- [ ] **Step 1: The edits,** each sentence checked against the code at the branch's head and each figure against Deviations, never against this plan; the `.md` edits given in the reply for the controller to write:
  - `docs/operations.md`, "Sizing": a bullet, "Measured for the past days' change", dated: the real day built at both commits (the day, its days of history, `step pass` and the build's steps, the peak resident, the load averages, all four builds), and the 91 synthetic days (the one pass, the stream alone, the peak), both held to 2 threads and 1,200 MB; that every built file and the forecasts rows came out the same; the design's Lambda figures as estimates (Lambda at 1.6 to 1.7 times the Mac, UNVERIFIED for the work that remains); and what each of the first mornings is read for ("Merging and deploying").
  - `README.md`: the "Tests" row and "Tests that are themselves tested" take Task 5's (or Task 7's, if fixes moved them) test and planted-bug counts, the date, the past days' change among what was built while only the changed files' planted bugs ran, and the weekly run's estimate: 3,497's about 4 h 9 min plus the new planted bugs at Task 5's measured times.
  - `.github/workflows/mutations.yml`: its comment's count and estimate, as README's.
  - `docs/README.md`: `past-day-prices-plan.md` among the build plans.
  - `docs/past-day-prices.md`, its status line: built on its branch, not yet merged; this plan's "Deviations" for what changed.
- [ ] **Step 2:** The full test command; then `python3 "$LOCK_SCRIPT" 7200 $PY -I $SCRATCH/by_file.py fast docs/operations.md` (23 planted bugs today: tests read this doc, so Global Constraints' exception for comments does not cover its new prose; the workflow's comment falls under it, and README.md, the docs index and the design are no planted bug's target); then the staleness check. Expected: exit 0; every one CAUGHT; `3526 none stale` (or Task 5's true count).
- [ ] **Step 3:** A scoped review of this commit by a fresh reviewer (Opus): each figure against Deviations, each sentence against the code. Fixes as in Task 7.
- [ ] **Step 4: Commit:** `git add docs/operations.md README.md .github/workflows/mutations.yml docs/README.md docs/past-day-prices.md docs/past-day-prices-plan.md && git commit -m "The site run's past days (q59): the Mac's figures before and after in Sizing; README's counts and the weekly run's estimate; the plan in the index; the design's status line; the plan's Deviations"`. The plan is added whatever earlier commits carried, so every Deviation written up to this commit is in git.

## Merging and deploying (the owner's go; not tasks)

- **The order** (the owner's answer of 30 November 2026: one deploy each): the chart's speed-up, on main since 3f4b106 (its commits 725c728 and 3f4b106), is deployed first, on a day of its own, and its first morning is read. This branch is not merged until then: once merged, main would carry both changes, and a deploy of main would ship them together.
- **The merge, on the owner's go, after the chart's first morning has been read:** first, if main holds any commit beyond the chart's deployed one (anything else landed since), stop and ask the owner: deploying the merged main would ship it too, against one deploy each. Then `git fetch`; if main moved since 3f4b106, `git rebase origin/main` (the branch was never pushed); after a rebase, the full test command and Task 5's planted-bug run again, and nothing claimed until they pass. A rebase that brings another DuckDB version, or that touches the query, runs Task 6's Step 1 again; one that brings changes to `src/shopper/history.py`, `verdict.py`, `forecast.py` or `build.py` runs Task 6's Steps 1, 2 and 3 again, with the base worktree first moved to the new merge base (`git -C ../il-grocery-prices-past-prices-base checkout --detach <the new merge base>`). Before merging, `git rev-parse origin/main` names the commit main stands at, the chart's deployed commit and the target for going back, for Deviations. Merge to main and push by the project's push rules. The design's status line says merged, not deployed, and this plan's Deviations name the going-back commit (a doc commit at the merge). The base worktree is then removed (`git worktree remove ../il-grocery-prices-past-prices-base`).
- **The deploy, on the owner's go, a deploy of its own,** after the merge, on a later day than the chart's deploy and never on the same day as another deploy. After that day's site run has published and before the next morning's extractions, with no run in flight (`docs/operations.md`, "What runs when"). From a clean tree at the merged commit, the steps are the runbook's (`docs/operations.md`, "Deploying the function"): the code fingerprint printed, `sam build`, `sam deploy` as Deploy's step 3 gives it, every parameter as it stands. The change set: `BasketFunction` and `CollectorFunction` modified (both packages are `src/`), the DuckDB layer as on every build, nothing else: no parameter, no template line, no table. The site stack is not deployed. The new code first runs the next morning; the day between is there to go back in.
- **The first morning is read for** (the design's list): the summary: no alert, `promotions_errors` empty, the pages' count a few more than the day before, the forecasts' status `frozen`; `step pass`: a saving of about 55 to 70 s at 30 days of history (the design's estimate, made before the chart's cut), more with each day held, read against the chart's first morning; `step build` and `step total` lower by the same; `Max Memory Used`, read, not predicted; each store page's headline (N of M promotions are deals) against the day before's: a day's drift, no jump; one product page with a sale in its chart: the notch, the "usually" line and the reason, as the day before. Then, on the Mac, that morning's day is synced (the main session) and built at both commits and compared, as Task 6's Steps 2 and 3.
- **Scoring's first morning,** about 14 December 2026 (the first frozen day, 30 November, and 14 days): the first run in Lambda to score at all, under either code. Its scores file's `first_day` and `promotion_id` columns are read that morning.
- **Going back:** deploy the commit main stood at before this merge, the chart's deployed commit (named in Deviations at the merge). Nothing else needs undoing: the change writes nothing new anywhere, and the forecasts frozen under it stay valid records, each row naming its code.
- **After:** `docs/operations.md`'s "Sizing" gains the first mornings' figures, and the design's status line says deployed (doc commits, pushed on the owner's go); the post-merge quiz.
- **Cost:** nothing added: no table, no S3 write, read or storage, no new resource. The design estimates about $0.07 a month less now and about $0.22 less at 91 days of history, at il-central-1's arm64 rate and the function's 3,008 MB. The proof runs on the Mac, at no cost.

## Deviations

(Append here when reality forces a change from this plan: what changed, why, and when.)

- **Before Task 1 (30 November 2026).** The baseline on this branch at 8d8d94e: the full test command, 3,449 passed in 1,208.35 s, coverage 99.87%, exit 0; the staleness check, `3497 none stale`. As expected.
- **`$SCRATCH` is the plan's work folder,** `.superpowers/sdd/past-day-prices-plan/scratch` in this worktree (ignored by git), not a session's scratch folder: the build spans more than one session, and a session's scratch folder ends with it. The three tools are there, with the texts above.
- **"Commit this plan" was already done:** the plan is in git since c0d2904, with its pre-flight review folded in at 8d8d94e.
- **Task 6's preparation was brought forward** (the owner asked for work in parallel where it fits): the base worktree `../il-grocery-prices-past-prices-base` was made at 3f4b106 before Task 1, and the days from 27 to 30 November synced in the main checkout while Tasks 1 to 5 ran. Task 6's own steps are unchanged.
- **The full test command's limit is 1,800 s from Task 1 on** (the owner's pick, 1 December 2026), in both places of the command: `python3 "$LOCK_SCRIPT" 1800 perl -e 'alarm shift; exec @ARGV' 1800 $PY -m pytest ...`. Full runs on this Mac took 980 to 1,360 s, and the runs cut at 1,400 s were cut by a busy Mac, not a stuck test. `scripts/mutation_check.py`'s own `TIME_LIMIT` (1,400 s for each planted bug's tests) is a separate limit and is unchanged. `tests/test_suite_time_limit.py`'s docstring still quotes 1400; Task 8's commit updates it.
- **Task 1 (4851f33):** the planted bugs went into `scripts/mutation_check.py` before the full run, not after it, so the task's one full run also covered that shared file: 3,452 passed and 1 skipped (the real-rows test) in 1,042.04 s, coverage 99.87%; the 47 planted bugs on `src/shopper/history.py` (21 new) all caught; `3518 none stale`. The clause test alone takes 0.31 s.
- **Task 2 (7f73dfd):** four planted bugs retired with `verdict.day_price`: 'the day price the listed price alone', 'a not-wide deal in the day price', 'an invalid deal in the day price' and 'a sale day of unknown price given the listed price', each `(q33 verdict)`; their breaks live in the query since Task 1, group `(q59 day price)`. The full run: 3,452 passed and 1 skipped in 1,162.90 s, coverage 99.87%; the 25 planted bugs on `src/shopper/verdict.py` all caught; `3516 none stale`.
- **Task 3 (a896147):** re-pointed with the same breaks: 'a day after d read (q22 F3)', 'a day after d read, in the golden (q22 golden)', 'a closed day with five holes kept (q22 F3)' and 'A over all days, not closed ones (q22 F5)'. The full run: 3,453 passed and 1 skipped in 1,281.15 s, coverage 99.87%; the 68 planted bugs on `src/shopper/forecast.py` run without the golden all caught; `3517 none stale`. The golden copy of the re-pointed bug runs in Task 5.
- **Task 4, a planted bug's text changed:** "every day's promotions sent in the pass" as Step 5 gives it (the column to `coalesce(promotions, [])`) leaves the query no use of `$promotions_from`, and DuckDB 1.5.6 then refuses every `pairs()` call ("Parameter argument/count mismatch ... excess parameters: promotions_from"): it would be caught by an error, not by the rule. Its new text is `CASE WHEN $promotions_from IS NOT NULL THEN coalesce(promotions, []) END`, which sends every day's promotions and keeps the parameter. Found by the implementer, checked by the controller.
- **Task 4 (ef49f91):** the full run: 3,456 passed and 1 skipped in 1,049.77 s, coverage 99.87%; the 86 planted bugs on `src/shopper/history.py` and `src/shopper/score.py` run without the golden all caught; `3526 none stale`, the plan's count.
- **Task 5, Step 1** is Task 4's full run: the branch's head had not moved since (ef49f91). **Step 3,** each target set unmutated (1 December 2026, 02:20): `tests/test_history.py` 12.69 s (32 passed, 1 skipped), the clause test 0.25 s, `tests/test_verdict.py` 1.13 s, `tests/test_forecast.py` 7.55 s, `tests/test_score.py` 2.47 s. **Step 4:** the design's "Not changed" files show no change. The reads of `Point.promotions` in `src/` and `scripts/`: `build.py:264` (`_Pages._today`) and `product.py:145` (`running_today`), on the day's own point; `verdict.py:213` and `:215`, on the day's own point; `forecast.py:122` (`_running`), reached only through `outcome()`, which scoring calls on pairs streamed with every day's promotions. Every other match is another object's `promotions` (the pass's sets, a store front's count, the reading tallies).
- **Task 7 ran beside Task 5's planted-bug run, before Task 6,** to use the hour that run takes: the reviewer read the code from git's commits, not from the files the run was editing. Its fixes then land before Task 6, so Task 6 measures the final code once. Its last check, whether Task 6's figures support what Task 8 writes, is Task 8's scoped review's.
- **Task 5, Step 2:** every planted bug on the four changed source files and every one whose tests are a test file the branch changed, the golden ones included: 345, the plan's count, all caught, in 1,664 s (27 min 44 s, 1 December 2026, 02:20 to 02:47); `3526 none stale`.
- **Task 7's review (on Fable) and its fixes (22272a6):** no Critical finding. Its one Important finding, two planted bugs caught only by the TypeError a past day's promotions raise when read ("closed days judged with their evidence", "scoring asking for today's promotions alone"), was ruled caught on their rule: the design names that TypeError as the rule's alarm (sections 2 and 4). The fixes, tests and wording only, no behaviour: the two stream tests assert a point is carried before unpacking it; the required day price's test matches its message; the real-rows test asserts it compared as many rows as the tables hold, above 0, and lists the tables it left out for want of a report; S3's two statements in `src/` (`verdict.counts_today` and the query) name each other, and a test holds `counts_today` to `shopper_random.counts_before` (renamed from `_counts_before`); three loose sentences. Left as they are: the two-place price called "for the eye" in `shopper.items` and `shopper.deals` (the design leaves `items.py` unchanged; the query's comment states the link). The fixes' 118 planted bugs on the changed files all caught; a scoped re-review found every finding addressed.
- **Task 6, Step 1, every real row** (1 December 2026, the main checkout's tables of 1 to 30 November): 150 tables, 3,907,595 rows, every one compared and every day price the same as the rule as it stood: 983,294 with a promotion that counts, 25,522 sale days of unknown price, none whose promotions were not read, and 56 listed prices whose third decimal is a 5. The design's counts, row for row. No items table lacked its report. 60.21 s.
- **Task 6, Steps 2 to 4, the whole real day** (30 November 2026, 30 days of tables, built on 1 December 2026 between 02:57 and 03:06, each held to 2 threads and 1,200 MB; the Mac busy with other work, load averages 4.1 to 6.1). Both builds of each pair found the day's basket file and site-day file unchanged, and each ran the code it was meant to. `diff -r` found nothing: all 27,543 files the same. The forecasts the two codes make for the day: 29,720 rows each, the same SHA-256. The four builds:

  | Build | Code | `step pass` | Whole build, wall | CPU, user | Peak resident | Load average, 1 min, before and after |
  |---|---|---|---|---|---|---|
  | before | 3f4b106 | 109.1 s | 121.84 s | 106.38 s | 837,025,792 bytes | 6.12, 5.71 |
  | after | this change | 91.3 s | 106.15 s | 78.51 s | 781,647,872 bytes | 5.71, 4.61 |
  | before2 | 3f4b106 | 120.6 s | 132.90 s | 107.03 s | 878,231,552 bytes | 4.14, 4.48 |
  | after2 | this change | 80.4 s | 131.82 s | 78.71 s | 839,483,392 bytes | 4.48, 5.31 |

  The wall times vary from build to build; the CPU time does not: about 28 s less a build (26%), in both pairs. `step scoring` 0.0 s in all four (the Mac's build never scores: its freezer writes nothing, `if freezer.writes` in `src/shopper/build.py`); `step words` 1.8 to 8.0 s.
- **Task 6, Step 5, 91 days of synthetic tables** (`scripts/time_site_run.py --bare`, each checkout's own copy, 455 tables, 11,924,185 points, held to 2 threads and 1,200 MB; 1 December 2026, 03:06 to 03:47). From about 03:10 a browser tab and a backup loaded the Mac: the first run started at a load average of 5.3, every later one at 11.9 to 14.5, so in the first pair this change ran busier than main. The first run also made the tables, in the same process (timed but not counted; its DuckDB connection not held), so its peak covers that step. Seconds are the script's estimate had all the work run on the performance cores:

  | Run | Code | The one pass | The stream alone | Whole run | Peak resident | Load average, 1 min, before and after |
  |---|---|---|---|---|---|---|
  | base-1 | 3f4b106 | 273.3 s | 82.0 s | 299.4 s | 987 MiB | 5.31, 11.88 |
  | after-1 | this change | 209.2 s | 75.9 s | 245.1 s | 1,178 MiB | 11.88, 14.46 |
  | base-2 | 3f4b106 | 321.6 s | 109.2 s | 356.4 s | 997 MiB | 14.46, 14.01 |
  | after-2 | this change | 233.1 s | 78.0 s | 270.0 s | 920 MiB | 14.01, 10.83 |

  The pass fell 23% and 28%, the stream alone 7% and 29%: the direction the plan expected, in both pairs. The same code's two runs differed by 18% (main) and 11% (this change); every run of this change was below every run of main, for the pass and for the stream. The pass fell less than the design's prototype did at 91 days on its stand-in tables (303.9 to 192.9 s, 37%), on which the design's Lambda estimates rest; why was not measured. On these synthetic tables the stream alone fell less than on the design's stand-in tables (real November rows with their dates moved back: 101.4 to 40 s of CPU); why was not measured. The peak resident rose in one pair and fell in the other.
- **Task 8:** besides the docs the plan names, its commit carries `tests/test_suite_time_limit.py`'s docstring (the full-suite command at 1800) and `scripts/mutation_check.py`'s count of the other target sets in `TIME_LIMIT`'s comment (119; it said 99, already stale before this branch), and fixes the docs index's line for this plan. The full run: 3,457 passed and 1 skipped in 1,103.20 s, coverage 99.87%; the 27 planted bugs on `docs/operations.md` and the time-limit test all caught; `3526 none stale`. A scoped review checked every figure against its raw output (all matched) and asked for the 91-day noise and load, the gap to the design's prototype, and ten smaller wordings; a second pass of the 23 planted bugs on `docs/operations.md` caught all. The weekly run's estimate for 3,526 planted bugs: about 4 h 11 min.
- **The rebase before the merge (1 December 2026):** the chart's speed-up was deployed that day from 4f7f42a: 3f4b106 plus one commit that changes three docs only (`README.md`, `docs/barcode-scanner.md`, `docs/barcode-scanner-plan.md`). The branch was rebased onto 4f7f42a: 10 of 10 commits replayed, no conflict, head f5edf01. The rebase gave each commit a new name; the entries above name the old ones, which were never pushed. Old, then new: f2a89c6 9eb4bf3, 19e3f4f 804684b, c0d2904 d05c498, 8d8d94e 608ef61, 4851f33 e943532, 7f73dfd a819ff3, a896147 540f8f2, ef49f91 f4a91c9, 22272a6 8f8b039, f55cc1f f5edf01. The rebase brought no change to `src/shopper/history.py`, `verdict.py`, `forecast.py`, `build.py`, the query or DuckDB's pin, so Task 6 was not run again ("Merging and deploying"). The full test command: 3,457 passed and 1 skipped in 998.92 s, coverage 99.87%. Task 5 Step 2's planted-bug run: 345 of 345 caught, 1,567 s. `3526 none stale`.
- **The merge (2 December 2026),** on the owner's go, after the chart's speed-up's first morning was read (2 December's site run: no alert). Main stood at 4f7f42a, the chart's deployed commit; to go back, deploy 4f7f42a. Main had not moved since the rebase, so the merge was a fast-forward to f5edf01, pushed the same day, with no second rebase and no rerun. Not yet deployed: the deploy is a day of its own ("The deploy").
- **The base worktree stays at the merge,** against "Merging and deploying", which removes it then: the deploy's first morning is built at both commits and compared, as Task 6's Steps 2 and 3, and that needs it (3f4b106, the same `src` as 4f7f42a). It is removed after that comparison.
- **The deploy (2 December 2026),** on the owner's go, a day of its own, after that morning's site run: from 70dba5a (f5edf01 and a docs commit), at 13:52Z. Nothing else deployed that day.
- **The first morning (3 December 2026),** read by the list in "Merging and deploying": clean, the pass 67.3 s below the day before, inside the design's estimate. Then Task 6's Steps 2 and 3 on that day: 1 to 3 December synced, the day built at 3f4b106 and at this change, all 27,675 files the same and the forecasts the same. The figures: `docs/operations.md`, "Sizing", "Measured for the past days' change". The base worktree was removed after that comparison, on the owner's word.
