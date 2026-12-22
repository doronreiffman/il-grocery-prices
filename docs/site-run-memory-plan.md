# Where the site run's memory goes (q85) Implementation Plan

Grade: production quality for a portfolio piece (the design's grade). The site run publishes the live site every morning.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** each step of the site run, as it ends, logs a memory reading (the process's peak and current resident memory, the machine's memory in use and its file cache, in MiB), and the run's summary carries them all, so three to five mornings show which step sets the peak and which grows.

**Architecture:** a new module, `src/shopper/memory.py`, reads the four figures from `resource.getrusage` and two `/proc` files, each figure null when it cannot be read, and `take` puts a step's reading into a dict and the log. The build (`src/shopper/build.py`) takes readings after its own steps, a new `history` step among them, and hands them in its outcome, as it hands its seconds. The handler (`src/basket/handler.py`) takes readings after its steps, merges the build's, and puts them in the summary as `memory`. The reader is passed in (`build_site(memory=...)`, `Deps.memory`), so no test reads the real machine.

**Tech Stack:** Python 3.13 standard library (`resource`, `pathlib`, `dataclasses`, `logging`); pytest and pytest-cov; `scripts/mutation_check.py`. No new dependency.

**Spec:** docs/site-run-memory.md

## How this plan runs

- **Before Task 1** (the controller):
  1. On main in the main checkout, commit this plan as `docs/site-run-memory-plan.md`, with its name in `docs/README.md`'s list of build plans and the design's status line naming it (`git status`, then `git add docs/site-run-memory-plan.md docs/README.md docs/site-run-memory.md && git commit -m "Where the site run's memory goes (q85), the plan"`).
  2. Run `git worktree add ../il-grocery-prices-q85 -b q85-site-run-memory main`, and in the worktree `ln -s ../il-grocery-prices/.venv-dbt .venv-dbt`.
  3. Write the baseline in Deviations: the staleness check (read for this plan at 635c0e9: `4343 none stale no duplicates`) and CI's run on the branch's first push.
- **One worktree, one task at a time.** Every task edits `scripts/mutation_check.py`, and Tasks 2 and 3 both rest on Task 1's module, so no two tasks run side by side. The plan runs by superpowers:subagent-driven-development: a fresh implementer for each task, a fresh review of each task, and the whole-branch review at the end (Task 6).
- **The full suite never runs on this Mac.** After each task's commit the controller pushes the feature branch (allowed without asking; never main) and reads CI's run on that commit. A task's review closes on that run being green, with its run id in Deviations. Subagents never push, never run `gh` and never touch AWS.
- **Markdown files are the controller's to write**, because the harness refuses a subagent's write to a `.md` file. A step that changes a `.md` file gives the exact edits in the implementer's reply and stops.
- **Deviations has one writer,** the controller. A step that says "for Deviations" means: put it in the reply.
- **Merge, the push to main, the deploy and every AWS step** are on the owner's go ("Rollout", below).

## Global Constraints

- **The grade binds every task:** test-first, a planted bug for every rule, a fresh review of each task and of the whole branch, CI's full suite green on every commit.
- **The anti-goal (design):** a measurement never stops, slows or changes the run. A figure that cannot be read is `None` (null in the summary); a reader that raises gives a reading of four `None`s; no reading changes a page, a data file, an upload or an alert.
- **Not in this change (design):** no fix, no change to the extraction runs, no change to the order or the work of any step. At the close, `git diff main -- src/shopper/extract.py src/basket/site.py src/shopper/check.py src/shopper/guard.py template.yaml` prints nothing.
- **Units (design, section 1):** MiB, rounded to the nearest whole (`round`, on kilobytes / 1024, or bytes / 1,048,576 for macOS's `ru_maxrss`).
- **Commits:** one per task (fix rounds add their own). Each message names q85 and states only measured figures. Before each commit, run `git status` and stage the task's files and every file the message names.
- **`PY`** is `../il-grocery-prices/.venv/bin/python` (the main checkout's). pytest's `pythonpath` (`src`, `tests`) tests the worktree's code. Commands run from the worktree's root.
- **`$LOCK`** stands for the heavy-run lock command written out in full, `python3 <the lock script's path>`, as each brief gives it. Never use a shell variable holding it: zsh does not split one into words. A planted-bug run goes through `$LOCK <limit s> <command...>`, with the limit at most 1,800 s.
- **pytest already runs with `-q`** (pyproject): never add `-q`. Read the exit code (0: all passed) and the summary line.
- **Test data never reads the clock or the machine:** every build and run in a test takes a reader passed in (`Counting`, Task 1); no test calls the real `read()`.
- **Docs** (this plan included) are in plain words with no "we". Public docs carry no pointer to the owner's private notes, no email address and no site address.
- **Planted bugs:**
  - Each new rule's entry in `scripts/mutation_check.py` is `"<the rule in plain words> (q85 <part>)": (TARGET, old_text, new_text)`, added in the task that adds the rule, at the end of `MUTATIONS`.
  - New targets go right before `MUTATIONS = {` (`scripts/mutation_check.py:802`), under `# Where the site run's memory goes (q85: docs/site-run-memory.md)`: `SHOP_MEMORY = ("src/shopper/memory.py", ["tests/test_memory.py"])`. The build's and the handler's rules use the existing `SHOP_BUILD` (`:238`), `SHOP_BUILD_FOR_BASKET_HANDLER` (`:577`) and `BASKET_HANDLER` (`:574`).
  - Each break leaves its file importable; only pytest's exit 1 counts as caught.
  - An older entry whose text no longer occurs exactly once keeps its name and its break, is re-pointed, and is named in the commit message.
  - A test a task adds gets a planted bug, or the task names the existing planted bug that breaks it, and runs it.
- **Running planted bugs** (the runner selects every entry whose name contains a given string), always from a Python driver, never a shell array: `$LOCK 1800 $PY -I -c "import subprocess, sys; sys.exit(subprocess.run([sys.executable, 'scripts/mutation_check.py', '(q85 reading)']).returncode)"` (the part names: `(q85 reading)`, `(q85 build)`, `(q85 handler)`; no name part may contain a quote mark). Expected: every one CAUGHT, exit 0. The check edits files in place, so nothing else runs from the worktree meanwhile. A run the harness stops leaves its break in the file: `git diff`, and restore before anything else runs.
- **The staleness check** (reads only): `$PY -I -c "import importlib.util as u; s = u.spec_from_file_location('m', 'scripts/mutation_check.py'); m = u.module_from_spec(s); s.loader.exec_module(m); bad = [n for n, ((f, _), old, _) in m.MUTATIONS.items() if (m.ROOT / f).read_text().count(old) != 1]; print(len(m.MUTATIONS), bad or 'none stale', m.duplicate_names(open('scripts/mutation_check.py').read()) or 'no duplicates')"`.
- **Models:** implementers and task reviews on the newest Opus (`opus`). The whole-branch review runs on Fable (`fable`), or on the newest Opus while Fable is at its usage limit, the report naming the swap. A task still open after fix round 3 escalates to Fable.
- **Any rule here may be argued.** An implementer or reviewer who feels strongly that a rule is wrong names it, says why and what it would do instead, and keeps following it until the controller decides.

## Review Focus

1. **Lambda's `/proc/meminfo` lacks a line or is shaped otherwise** (design, UNVERIFIED). The figures it can give are read, the others are `None`, and the run goes on. Test: Task 1, `test_meminfo_without_memfree_leaves_used_none`.
2. **A reader that raises mid-run.** Every step's reading is four `None`s, every step's line is still logged, and the run publishes as it would have. Test: Task 3, `test_a_reader_that_raises_leaves_none_and_the_run_goes_on`.
3. **A run stopped part-way** (the upload fails, or Lambda stops it). The memory lines of the steps it finished are in the log; the summary is not. Test: Task 3, `test_each_steps_memory_goes_to_the_log_as_the_step_ends`.
4. **The Mac's own build** (`python -m shopper.build`, the real reader on macOS): `ru_maxrss` is bytes there and `/proc` is absent, so the peak is right and the rest `None`. Test: Task 1, `test_peak_is_bytes_on_macos`.
5. **The summary goes out as JSON** (the log and the healthchecks.io ping), with nulls. Test: Task 3, `test_each_step_reads_memory_into_the_summary`.

## Where the design leaves room, this plan decides

- **The module:** `src/shopper/memory.py`, beside the build, which `basket.handler` already imports (`STEP_LINE`).
- **The handover:** `SiteOutcome.memory`, a dict like `seconds`, merged into the summary's `memory` right after the build's step, so the summary's order follows `seconds`'s.
- **The seams:** `build_site(..., memory: Callable[[], Reading] = read)` and `Deps.memory: Callable[[], Reading] = read` (last field; the extract mode never reads it). The test fake is `Counting` in `tests/test_memory.py`.
- **The log line:** `MEMORY_LINE = "memory %s: peak %s, now %s, used %s, cache %s MiB"`; a `None` figure prints as `None`.
- **The `history` step** times `load(tables_dir, day, SLUGS)` alone (`src/shopper/build.py:519`), not the extraction before it (`extract=True` on the Mac), so the Mac's figure and Lambda's mean the same.
- **The handler's six steps** (`fetch`, `build`, `check`, `guard`, `upload`, `total`) are exactly its six `_step` calls (`src/basket/handler.py:489-525`), so `_step` takes the reading after its seconds line. The upload's five calls get no reading.

## Words this plan adds

`memory <step>: peak N, now N, used N, cache N MiB` in the log, and the summary's `memory` (each step's `peak`, `now`, `used`, `cache`). Both are for the runbook's reader, never the site.

## File Structure

- Create `src/shopper/memory.py`: `Reading`, `read`, `take`, `MEMORY_LINE` (Task 1).
- Create `tests/test_memory.py`: the reader's tests and `Counting` (Task 1).
- Modify `src/shopper/build.py`: `SiteOutcome.memory` (`:193-224`), `build_site`'s `memory` (`:512`), the `history` step (`:519`), readings after `history`, `scoring` (`:539-540`), `pass` (`:551-552`) and `words` (`:616-617`) (Task 2).
- Modify `tests/test_shop_build.py`: `_build` (`:121`) and the direct `build_site` calls (`:639`, `:642`, `:1109`) pass `Counting()`; `test_the_words_step_is_timed_and_logged` (`:1124`) (Task 2).
- Modify `src/basket/handler.py`: `Deps.memory` (`:228-234`), `_step` (`:406-409`), `_basket` (`:464-538`) (Task 3).
- Modify `tests/test_basket_handler.py`: `STEPS` and `STEP_LOG` (`:88-92`), `MEMORY_STEPS` and `MEMORY_LOG` beside them, the six `Deps(` calls (`:151`, `:893`, `:907`, `:935`, `:1030`, `:1330`) (Task 3).
- Modify `scripts/mutation_check.py` (Tasks 1 to 3); `docs/operations.md`, `docs/site-run-memory.md`, `docs/README.md` (Task 4); `README.md`, `.github/workflows/mutations.yml` (Task 5).

---

### Task 1: The reading (design, section 1)

**Files:**
- Create: `src/shopper/memory.py`
- Create: `tests/test_memory.py`
- Modify: `scripts/mutation_check.py` (the `SHOP_MEMORY` target, the entries)

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Reading: peak: int | None; now: int | None; used: int | None; cache: int | None` (MiB).
  - `read(status: Path = Path("/proc/self/status"), meminfo: Path = Path("/proc/meminfo"), usage: Callable[[int], Any] = resource.getrusage, platform: str = sys.platform) -> Reading`: `peak` from `usage(resource.RUSAGE_SELF).ru_maxrss` (bytes when `platform == "darwin"`, kilobytes otherwise); `now` from the status file's `VmRSS` line; `used` from `MemTotal` less `MemFree`, and `cache` from `Cached`, in the meminfo file. Each figure is guarded on its own: a missing file, a missing line or a value that does not parse leaves that figure `None`; it never raises.
  - `MEMORY_LINE = "memory %s: peak %s, now %s, used %s, cache %s MiB"`.
  - `take(readings: dict[str, dict[str, int | None]], name: str, reader: Callable[[], Reading], log: logging.Logger) -> None`: calls `reader()` (any exception from it gives `Reading(None, None, None, None)`), sets `readings[name] = asdict(reading)`, then logs `MEMORY_LINE` with `name` and the four figures at INFO.
  - In `tests/test_memory.py`: `class Counting`, a reader for tests whose n-th call (from 1) returns `Reading(peak=n, now=10 * n, used=100 * n, cache=None)`.

- [ ] **Step 1: Write the failing tests** in `tests/test_memory.py`, with `usage(maxrss)` a helper returning `lambda who: SimpleNamespace(ru_maxrss=maxrss)`:
  - `test_the_reader_reads_lambdas_files_by_default`: `inspect.signature(read)`'s defaults are `Path("/proc/self/status")`, `Path("/proc/meminfo")`, `resource.getrusage` and `sys.platform`.
  - `test_peak_is_kilobytes_on_linux`: files absent, `usage(2_097_152)`, `platform="linux"` -> `Reading(peak=2048, now=None, used=None, cache=None)`.
  - `test_peak_is_bytes_on_macos`: files absent, `usage(2_147_483_648)`, `platform="darwin"` -> `Reading(2048, None, None, None)`.
  - `test_now_used_and_cache_from_proc`: status `"Name:\tpython3\nVmHWM:\t 1700000 kB\nVmRSS:\t 1572864 kB\n"`; meminfo `"MemTotal:        3080192 kB\nMemFree:         1032192 kB\nMemAvailable:    2000000 kB\nBuffers:           10240 kB\nCached:           524288 kB\n"`; `usage(1_048_576)`, `"linux"` -> `Reading(peak=1024, now=1536, used=2000, cache=512)`.
  - `test_figures_round_to_the_nearest_mib`: `VmRSS` 1048100 kB (1,023.5 MiB and more) -> `now == 1024`; `usage(1_048_000)` (1,023.4) -> `peak == 1023`.
  - `test_meminfo_without_memfree_leaves_used_none`: meminfo `"MemTotal:        3080192 kB\nCached:           524288 kB\n"` -> `used is None`, `cache == 512`.
  - `test_a_figure_that_cannot_be_read_is_none`: status without a `VmRSS` line, and one whose `VmRSS` value is `abc` -> `now is None`; meminfo `MemTotal: x kB` -> `used is None`; the peak still read in both.
  - `test_a_usage_call_that_fails_leaves_peak_none`: `usage` raising `OSError` -> `peak is None`, the `/proc` figures still read.
  - `test_take_keeps_the_reading_and_logs_it`: `MEMORY_LINE` equals the string above; `take({}, "pass", lambda: Reading(1, 2, 3, None), log)` leaves `{"pass": {"peak": 1, "now": 2, "used": 3, "cache": None}}` and one log message, `"memory pass: peak 1, now 2, used 3, cache None MiB"`.
  - `test_a_reader_that_raises_gives_none_and_take_goes_on`: a reader raising `RuntimeError` -> `{"fetch": {"peak": None, "now": None, "used": None, "cache": None}}` and the line `"memory fetch: peak None, now None, used None, cache None MiB"`; no exception.
- [ ] **Step 2: Run them to see them fail:** `$PY -m pytest tests/test_memory.py`. Expected: collection error, `No module named 'shopper.memory'`.
- [ ] **Step 3: Write `src/shopper/memory.py`** to the Interfaces above. The module's docstring says why the four figures exist (the design's "Why" in two sentences) and that a reading never stops the run.
- [ ] **Step 4: Run them to see them pass:** `$PY -m pytest tests/test_memory.py`. Expected: 10 passed, exit 0.
- [ ] **Step 5: Planted bugs** (`(q85 reading)`), one for each rule: the peak read as kilobytes on macOS; `used` as `MemTotal` alone; `cache` from another line (`Buffers`); a figure cut down (`int`) where it is rounded; a missing file raising; a reader's exception let through `take`; the line not logged; a default path changed. Run them: every one CAUGHT, exit 0. Then the staleness check: `4351 none stale no duplicates` (8 added; the figure to Deviations).
- [ ] **Step 6: Commit:** `git add src/shopper/memory.py tests/test_memory.py scripts/mutation_check.py`; the message names q85 Task 1, the tests' count and the planted bugs'.

### Task 2: The build's steps (design, sections 2 and 3)

**Files:**
- Modify: `src/shopper/build.py`
- Modify: `tests/test_shop_build.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `Reading`, `read`, `take` (Task 1); `Counting` (Task 1, `tests/test_memory.py`).
- Produces: `build_site(..., memory: Callable[[], Reading] = read) -> SiteOutcome`; `SiteOutcome.memory: dict[str, dict[str, int | None]]`, keys `["history", "scoring", "pass", "words"]`; `SiteOutcome.seconds` keys `["history", "scoring", "pass", "words"]`.

- [ ] **Step 1: Write the failing tests** in `tests/test_shop_build.py`:
  - `_build` passes `memory=Counting()` unless the caller gives one; the three direct `build_site` calls pass `memory=Counting()`.
  - `test_the_words_step_is_timed_and_logged` (`:1124`): `list(outcome.seconds)` and the step lines' names are `["history", "scoring", "pass", "words"]`.
  - `test_each_build_step_reads_memory_as_it_ends`: `outcome = _build(data, site, memory=Counting())`; `outcome.memory == {"history": {"peak": 1, "now": 10, "used": 100, "cache": None}, "scoring": {"peak": 2, ...}, "pass": {"peak": 3, ...}, "words": {"peak": 4, ...}}` in that order; the log's step and memory lines, as `(kind, name)` pairs, run `("step", "history"), ("memory", "history"), ("step", "scoring"), ("memory", "scoring"), ("step", "pass"), ("memory", "pass"), ("step", "words"), ("memory", "words")`.
- [ ] **Step 2: Run them to see them fail:** `$PY -m pytest tests/test_shop_build.py -k "words_step or reads_memory"`. Expected: 2 failed (`history` missing; `build_site` has no `memory`).
- [ ] **Step 3: Change `src/shopper/build.py`:** `build_site` gains `memory`; `load` (`:519`) is timed as `seconds["history"]`, with its `STEP_LINE`; the `seconds` dict is made before it, so `scoring` becomes an assignment into it; after each of the four `STEP_LINE` logs, `take(readings, <step>, memory, log)`; `SiteOutcome` gains `memory` after `seconds`, and its docstring names it and the `history` seconds.
- [ ] **Step 4: Run the build's tests:** `$PY -m pytest tests/test_shop_build.py tests/test_memory.py`. Expected: all pass, exit 0.
- [ ] **Step 5: Planted bugs** (`(q85 build)`): the `history` load not timed; its seconds not logged; each of the four readings not taken (four entries); the readings not handed in the outcome. Each existing entry on `src/shopper/build.py` stays fresh (the staleness check); one that does not is re-pointed and named in the commit message. Run them, and the existing entries on the build's step lines (name parts `seconds not logged as the scoring ends` and `seconds not logged as the pass ends`): every one CAUGHT, exit 0. The staleness check: `4358 none stale no duplicates` (7 added).
- [ ] **Step 6: Commit:** `git add src/shopper/build.py tests/test_shop_build.py scripts/mutation_check.py`; the message names q85 Task 2.

### Task 3: The run's steps and the summary (design, sections 2 and 3)

**Files:**
- Modify: `src/basket/handler.py`
- Modify: `tests/test_basket_handler.py`
- Modify: `scripts/mutation_check.py`

**Interfaces:**
- Consumes: `Reading`, `read`, `take` (Task 1); `build_site(memory=...)`, `SiteOutcome.memory` (Task 2); `Counting`.
- Produces: `Deps.memory: Callable[[], Reading] = read`; `_step(seconds, name, started, readings, reader)`; the summary's `memory`, keys in `MEMORY_STEPS` order.

- [ ] **Step 1: Write the failing tests** in `tests/test_basket_handler.py`:
  - `STEPS` gains `"history"` after `"build"`; `STEP_LOG` gains `"history"` after `"fetch"`.
  - `MEMORY_STEPS = ("fetch", "build", "history", "scoring", "pass", "words", "check", "guard", "upload", "total")` (the summary's order) and `MEMORY_LOG = ["fetch", "history", "scoring", "pass", "words", "build", "check", "guard", "upload", "total"]` (the log's).
  - The six `Deps(` calls pass `memory=Counting()`.
  - `test_each_step_reads_memory_into_the_summary` (the `site_morning` fixture): `list(summary["memory"]) == list(MEMORY_STEPS)`; for `i, name in enumerate(MEMORY_LOG, 1)`, `summary["memory"][name] == {"peak": i, "now": 10 * i, "used": 100 * i, "cache": None}`; `json.loads(json.dumps(summary))["memory"] == summary["memory"]`.
  - `test_each_steps_memory_goes_to_the_log_as_the_step_ends`, beside `test_each_steps_seconds_go_to_the_log_as_the_step_ends` (`:1402`) and with its `FailingSite`: the memory lines' names are `MEMORY_LOG`, each line's figures equal the summary's; on the rerun whose upload fails, the names are `MEMORY_LOG[:MEMORY_LOG.index("guard") + 1]`.
  - `test_a_reader_that_raises_leaves_none_and_the_run_goes_on`: `Deps(..., memory=<a reader raising RuntimeError>)`; the run returns its summary with `alerts == []` and `pages_uploaded > 0`; every reading in `summary["memory"]` is four `None`s, under every name of `MEMORY_STEPS`.
- [ ] **Step 2: Run them to see them fail:** `$PY -m pytest tests/test_basket_handler.py -k "memory or seconds_go or reader_that_raises"`. Expected: failures naming `memory` and `history`.
- [ ] **Step 3: Change `src/basket/handler.py`:** `Deps` gains `memory` (default `read`) and its docstring says so; `_step` takes `readings` and `reader` and calls `take` after its `STEP_LINE`; `_basket` keeps `readings`, passes `memory=deps.memory` to `build_site`, merges `outcome.memory` right after the `seconds` merge (`:498`), and the summary gains `"memory": readings` after `"seconds"`. The module's docstring, where it lists the summary and the step lines (`:89`), names the memory lines and `memory`.
- [ ] **Step 4: Run the handler's tests:** `$PY -m pytest tests/test_basket_handler.py tests/test_shop_build.py tests/test_memory.py`. Expected: all pass, exit 0.
- [ ] **Step 5: Planted bugs** (`(q85 handler)`): `_step` taking no reading; the build's readings not merged; the reader not handed to the build; the summary without `memory`. Run them, and the existing entry on `_step`'s line (name part `seconds not logged as it ends (q22 site run)`): every one CAUGHT, exit 0. The staleness check: `4362 none stale no duplicates` (4 added).
- [ ] **Step 6: Commit:** `git add src/basket/handler.py tests/test_basket_handler.py scripts/mutation_check.py`; the message names q85 Task 3.

### Task 4: The docs (the controller writes them)

- [ ] **Step 1:** `docs/operations.md:651`: the site run's `seconds` gains `history` (the load of the 91 days' items tables, before `scoring`); the summary gains `memory`: for each of `fetch`, `build` and within it `history`, `scoring`, `pass` and `words`, then `check`, `guard`, `upload` and `total`, the four figures in MiB as the step ends (`peak`, the process's highest resident memory so far; `now`, its resident memory then; `used`, the machine's memory in use, `MemTotal` less `MemFree`; `cache`, its file cache), null where a figure cannot be read; and each step's memory line, `memory <step>: peak N, now N, used N, cache N MiB`, logged after its seconds line.
- [ ] **Step 2:** `docs/operations.md`, "Sizing": a paragraph, "Reading the memory lines (q85)": the first morning sets `total`'s `peak` and `used` against the `REPORT` line's `Max Memory Used`, to learn which of them Lambda counts; the step whose `peak` rises most is the one that sets it; three to five mornings, then the owner's proposal ([site-run-memory.md](site-run-memory.md)).
- [ ] **Step 3:** The design's status line and `docs/README.md`'s line: built, not yet deployed. Commit and push; CI green, its run id to Deviations.

### Task 5: The counts and the close

- [ ] **Step 1:**
  - The staleness check (expected `4362 none stale no duplicates`, the figure to Deviations).
  - `git diff main -- src/shopper/extract.py src/basket/site.py src/shopper/check.py src/shopper/guard.py template.yaml` prints nothing.
- [ ] **Step 2: Docs** (the controller): `README.md:31` and `:71`: CI's test count and coverage at the branch's head, and the planted bugs' count; `.github/workflows/mutations.yml`'s estimate comment (`16 + count x 3.6 / 60 / 4` minutes a job). Commit and push; CI green, its run id to Deviations.

### Task 6: The whole-branch review

- [ ] **Step 1:** A fresh reviewer that has not seen the build's reasoning (Fable, or the newest Opus with the swap named) reads `git diff main...q85-site-run-memory`, the design, this plan and the line on arguing a rule. It reports findings by severity against the design's anti-goal, sections 1 to 3, this plan's Review Focus and "Where the design leaves room", and each re-pointed planted bug's break (the same as before).
- [ ] **Step 2:** The controller checks each finding against its source. Fixes are test-first, each with its planted bug, then a scoped re-review (Opus). The figures go to Deviations.

## Rollout, each step on the owner's go

- **R1. Merge and push to main** (the owner's go). `git fetch` first; replay unpushed commits with `git rebase origin/main`, never a force-push. CI green on main.
- **R2. Deploy** (the owner's go), on its own, from main's head, by the runbook's "Deploy" steps. Both functions change (both are built from `src/`), so the collector's hour holds: finished before 06:30 Israel time or started after the 11:48 check has written its record, better after the day's site run (12:33, up to 15 minutes). The change set: `CollectorFunction` and `BasketFunction` modified, not replaced; the DuckDB layer removed and added under a new logical id, as on every build; nothing else. The site takes the new code at the next day's run. After the deploy, the design's status line and `docs/README.md` say when, in a docs commit of its own, pushed on the owner's go.
- **R3. The first morning's read** (read-only): ten memory lines in the log, in `MEMORY_LOG`'s order, and the summary's `memory`, with no alert and every page as the day before's run would make them; `total`'s `peak` and `used` against the `REPORT` line's `Max Memory Used`; which figures are null in Lambda. To Deviations and the runbook's "Sizing".
- **R4. Three to five mornings,** then a proposal to the owner: the step that sets the peak, the step that grows, and each fix's monthly cost. Nothing is built before the owner picks.

## Self-review against the design

- **Section 1 (the reading):** Task 1, every figure and its source, MiB, null on failure.
- **Section 2 (the steps):** Tasks 2 and 3; `history` with its seconds, Task 2.
- **Section 3 (where it goes):** the log line, Task 1 (`take`), at each step's end, Tasks 2 and 3; the summary, Task 3.
- **Section 4 (the first morning):** R3 and R4.
- **Cost and the deploy's hour:** R2.
- **Left to the builder:** decided in "Where the design leaves room".
- **The anti-goal:** Global Constraints; Review Focus 1 to 3; Task 5's diff check.

## Deviations

(The controller's, as the build goes.)

- **Planted bugs: 33 added, where the plan counted 19.** The plan expected 4,351, 4,358 and about 4,362 after Tasks 1 to 3; the branch ends at 4,376, from 4,343 (4,374 after Task 3, two from the final review).
  - Task 1 added 15, not 8: a ninth for a figure that cannot be read; three from the task review (the present memory read from `VmRSS`, not `VmHWM`; Linux's peak counted in kilobytes; `take` keeping the reading); one for each figure's guard against any error, with its test (a usage result without `ru_maxrss` gives `peak` None); and two aimed at single tests.
  - Task 2 added 9, not 7: one for the `history` step leaving the extraction out (its timer started before the extraction), with its test, a stand-in clock; and one for the hand command passing its reader by name.
  - Task 3 added 7, not 4: one for each memory line coming after its step's seconds line; Task 1's guard in `take` aimed again at the run's own test of a reader that raises; and, from the task review, one for the deployed run's reader being the machine's (`Deps.memory`'s default, which no test read), with its test.
  - The final review added 2: the `history` step ended before the covered registry; and the scoring's memory read before its seconds line, for the order of the build's own lines.
- **The `history` step ends after the covered registry (the final review).** The design and the plan had `history` time `load(...)` alone, as the one step that reads all 91 days. `load` reads only each table's report; the first read of the tables is the covered registry's (`covered`), which ran after the step's reading and so would have shown under `scoring`. The step now ends after `covered(...)`, and its test pins both ends. The handler imports the memory reader as `read_memory`, since `_basket` names the history's fetched keys `read`.
- **Planted bugs aimed at single tests** (`SHOP_MEMORY_UNREADABLE`, `SHOP_MEMORY_USAGE_FAILS`, `SHOP_BUILD_MEMORY_STEPS`, `BASKET_HANDLER_READER_RAISES`): the mutation check stops at a target's first failing test, so a whole-file target proves only the test that fails first, and a break whose first failure was another rule's test gets a target of its own.
- **`history` in the handler's tests moved to Task 2.** `STEPS` and `STEP_LOG` in `tests/test_basket_handler.py` gained `history` in Task 2, not Task 3, so the handler's tests pass at Task 2's commit (24c0083, on the Mac: 113 passed; it was pushed with its first fix round, fa60f37, and CI ran on fa60f37, the push's last); until Task 3, the handler's tests ran the build with the machine's reader.
- **No test reads the machine, beyond the plan's files.** `tests/test_shop_check.py`'s build, `tests/shopper_golden.py`'s build and the hand command's three tests take a stand-in reader too; `main` passes its reader by name, so a test can swap it. After Task 3, a count of real reads, test by test, over every test file that runs the build or the run found none; the golden's build in a process of its own (`tests/test_golden_90.py`) is outside such a count, and its stand-in reader is read from `tests/shopper_golden.py`.
- **The handler's module docstring** names `history` among the build's seconds too.
- **The rollout (R1, R2):** merged and pushed as main 0536b6c on 12 December 2026 (CI 49024884759 green on main); deployed the same evening, executed 21:09:24 UTC, UPDATE_COMPLETE 21:10:00 UTC, after the day's site run. The change set: as R2 listed it, both functions modified, not replaced, and the DuckDB layer removed and added under a new logical id; beyond R2's list, the 53 schedules and their roles, modified in place, not replaced; nothing else. Both functions identical to the build, 84 files each; DuckDbLayer:30. The first morning on it is 13 December's site run (R3).
- **The first mornings (R3).** 13 December 2026's site run, the first with the readings, logged the ten memory lines in `MEMORY_LOG`'s order and the summary's `memory`, with no alert, `pages_uploaded` up 6 to 22 a morning as before and no store type's hole flag; 14 and 15 December the same. No figure was null in Lambda. `total`'s `peak` and the highest `used` came first at `pass` each morning, both under the `REPORT` line's `Max Memory Used`, which no reading reached; each `REPORT` line carried `Init Duration`. What Lambda counts above the process's peak is not settled by readings taken as steps end: the runbook's "Sizing", "Measured with the memory readings".
- **R4 after three mornings.** The proposal went to the owner on 15 December 2026 after three mornings, the fewest the plan allows, the process's peak within 1,470 to 1,477 MiB over them: more memory for the function, 4,096 MB (about $0.45 a month more, at the runbook's 30-day months); the pass's DuckDB limit at 600 MB ($0, but if Lambda counts the file cache, DuckDB's larger spill to `/tmp` may give part of it back); a reading every second through the run, to settle what Lambda counts ($0, a build of its own); or two more mornings first. The owner picked more memory: `MemorySize` 4096 in `template.yaml`.
- **DuckDB's threads held at 2 (the fresh review of the change, 15 December 2026).** Lambda's processing power follows its memory, and `src/basket/duck.py` set no thread count, so 4,096 MB may have raised DuckDB's threads (UNVERIFIED: the count DuckDB sees in Lambda is not logged) past the 1 and 2 the checks of a Lambda fit hold to under the 1,200 MB limit (the runbook's "Sizing"). Asked, the owner chose to hold them at 2: `DUCKDB_THREADS` "2" in `template.yaml`, read by `duck.connect` with the temp folder and the memory limit; four planted bugs; from the second fresh review, a test that no module but `basket.duck` opens DuckDB itself and one that an unset count leaves DuckDB's own, two more (4,382 in all).
- **CI on every push** (a push of several commits runs on its last): 48995096138 (ea45797), 48995792683 (4b34ae9), 48999027998 (fa60f37), 49000300961 (8083999), 49001873026 (92ca3d9), 49004204017 (de0abe0) and 49005128892 (790fbea), all green; at 790fbea, the branch's last code, 4,155 tests passed and 1 skipped, 99.89% coverage, and the staleness check read `4374 none stale no duplicates`. The later pushes' runs are named in the merge's message.
- **The rollout of R4 (15 December 2026).** Merged as main 7651be8 and pushed (CI on main 49541874616 green; on the branch, 49539121768 at 33ba397: 4,157 tests passed and 1 skipped, 99.89% coverage); deployed the same afternoon, after the day's site run: executed 12:41:25 UTC, UPDATE_COMPLETE 12:42:03 UTC. The change set: the basket function's code, environment, layers and memory size; the collector function's code; the 53 schedules and their roles, modified in place, not replaced; the DuckDB layer removed and added under a new logical id; nothing else. Both functions identical to the build, 84 files each; DuckDbLayer:31; the basket function live at 4,096 MB, with `DUCKDB_THREADS` 2 and `DUCKDB_MEMORY_LIMIT` 1200MB.
- **The first morning at 4,096 MB (16 December 2026).** No alert in the site run, and no DuckDB out-of-memory error in it or in the five extractions; every step ran. `Max Memory Used` 2,078 MB, 77 under 15 December's 2,155 at 3,008 MB; the process's peak 1,480 MiB, set at `pass` as on 13 to 15 December (1,470 to 1,477). The site run took 383.8 s, 76.7 more than 15 December's 307.1: `pass` 138.0 s against 104.2, the scoring 36.1 against 21.5, the check 67.6 against 53.5. 13 December, at 3,008 MB, took 140.2 s for `pass` and 72.3 for the check, so for those two steps one morning cannot tell the change (the memory, the threads or both) from the swing between days; the scoring's 36.1 s has only 14 and 15 December's 21.7 and 21.5 to set against, each scoring a different day. The extractions took 23.8 to 311.8 s (Lambda's `Duration`) and 399 to 1,194 MB.
