# Reading past days again, with Airflow (q29) Implementation Plan

> **For agentic workers:** execute with the subagent-driven-development skill (or inline), task by task. Steps use checkboxes (`- [ ]`). Any implementer or reviewer may argue against a rule in this plan, the spec or the project's files: name the rule, why it is wrong here and what to do instead, and keep following it until the owner decides.

**Grade (quoted from the design):** "a tool for one person on a Mac, in a public portfolio repository. Production care goes to one thing: it can never change the archive or the live site."

**Goal:** pick a range of past days on a page on the Mac. Each day's files are fetched and read again with the code of this checkout, and a report says which products, prices, sales and deals came out different from the stored tables.

**Architecture:** two small Airflow files hold the steps and their order. Every step starts one command, `python -m rebuild <step>`, a new package in `offline/rebuild/` run by the project's own Python. That package may start only the sync script, git, the present extraction and dbt. Airflow lives in an environment of its own, with its tests in a folder and a CI job of their own.

**Tech stack:** Apache Airflow 3.4.0 (LocalExecutor, SQLite), Python 3.13, DuckDB, dbt-core 1.12.6 with dbt-duckdb, pytest. New to the repository: Airflow and its packages, 135 pins, in `.venv-airflow` alone.

**Spec:** [rebuild-past-days.md](rebuild-past-days.md). Executors read both.

## Premises checked (29 December 2026)

"The trial" is a throwaway copy of the branch, outside the repository, with drafts of everything below. It ran with a stand-in `aws` that copied from the Mac's own files, so AWS was never asked. Low Power Mode was on and other work was running, so its times are no measure of speed. Its scripts are kept in the project's records.

| Premise | Result | Source |
|---|---|---|
| The page's own Drain choice | Works. The form **opens on "Unpause"**, not Drain. With Drain chosen it sent `drain_dag: true, max_active_runs: 1`. Three days ran, the job paused itself, and no timed run was made | the page driven in a headless Chrome with an empty profile (`scripts/frames/cdp.js`) |
| The form left on "Unpause" | The job is switched on and Airflow makes a run for the current day at once. `fetch` stopped it: "this run is scheduled, not a backfill: nobody asked for 2026-12-29; nothing fetched". Its other steps did not run | the same |
| The run's kind, as a command sees it | `{{ dag_run.run_type }}` gives `DagRunType.BACKFILL`, not `backfill`, so a guard written that way refuses every run. `{{ dag_run.run_type.value }}` gives `backfill`, `scheduled` or `manual` | an earlier trial's log; the trial |
| The days the form sends | It reads its dates in the browser's time zone. In Israel, 25 to 27 November goes out as 24 November 22:00Z to 27 November 21:59:59.999Z, which gives exactly those three days | the trial |
| The two job files on a new Airflow home | Both load; `rebuild_days` paused, `rebuild_report` switched on | the trial |
| `clear` beside a skipped chain, and beside a red one | Runs beside the skipped one; not run (`upstream_failed`) beside the red one | in one process, and in a real Airflow |
| Two whole days of five chains, 25 and 26 November (code of b16ad12) | Read, cleared and reported. All 18 store-type days equal to the stored tables on every shared column. About 5 minutes a day: Shufersal 119 s, Carrefour 66, Rami Levy 61, Yochananof 22 to 29, Osher Ad 10. About 1.4 GB held at most | the trial |
| dbt with the two new settings, over the Mac's 57 days | 4.8 s once, then 2.8 to 3.9 s for each week. Of 144 store-type days compared with the published pages, 4 differ: the three listed known differences of 21 and 22 November, and Rami Levy on 21 December, read again after its page went out | the trial |
| The report's deals step, 25 November to 27 December | 49 s, both sets of tables, 12 dbt commands | the trial |
| A change is seen | One rebuilt table's listed prices raised by a tenth: its day reported (9,590 prices changed), and one later store-type day's deals moved, 533 to 534 | the trial |
| Ctrl+C in the middle of a step | Airflow told once to stop waits for the running step to end. With the script below everything was gone in 3 s, and the next start ran the cut-off step again and finished the range | `airflow/executors/local_executor.py`, `end`; the trial |
| Closed to the network | One address listened: 127.0.0.1 at the page's port | `lsof` during the trial |
| The pins | 133 packages, all but Airflow's own three at the versions Airflow's list of 6 November names, plus pytest 9.1.1 and iniconfig 2.3.1. All 135 have wheels for macOS arm64 and Linux x86_64. The newest are Airflow's own three, uploaded 6 November | each package's page on PyPI |
| The existing tests over the drafts | `test_scripts.py`, `test_dbt_project.py`, `test_mutation_targets.py` and `test_dev_pins.py` pass but one, `test_sync_sh_never_writes_to_aws`, which counts the script's copies; Task 3 widens it | the trial |
| `sync.sh`'s new options against AWS itself | UNVERIFIED: no AWS call was made | Task 9 |
| The install on CI's machine, and its minutes | UNVERIFIED | Task 1 |
| A Mac asleep in the middle | UNVERIFIED. `caffeinate -i` stops the Mac sleeping when idle, not when the lid is closed | Task 9 |

## Owner-run steps

No implementer or reviewer runs these. Prices are the design's.

| Step | Task | Command | Cost | Go point |
|---|---|---|---|---|
| One day fetched for real, 19 December | 9 | `sh scripts/airflow.sh`, then the Backfill form | 0.5 GB of the 100 free a month; about 1,650 requests, under $0.001 | after Task 8's review |
| One week, 19 to 25 December, timed | 9 | the same form | about 3.5 GB and 11,600 requests, about half a cent; about an hour of the Mac | once the one day is green |
| The report | 9 | Trigger on `rebuild_report` | 0.3 GB, about 600 requests | after the week |
| Merge into main, and the push | 9 | the main session | none; nothing deploys | their own go each |

Approving this plan covers one install on the Mac: `.venv-airflow`, 276 MB, every package at least a month old.

## Parallel work

| Wave | Tasks | Why |
|---|---|---|
| 1 | 1, 3 and 4 side by side, each in its own worktree (`../il-grocery-prices-q29`, `-q29-sync`, `-q29-dbt`) | they share only `scripts/mutation_check.py`, each adding its entries in a different place. Each side worktree has a branch of its own (`q29-sync`, `q29-dbt`, `q29-steps`), merged into `q29-rebuild-past-days` by the main session after its review and before the next wave |
| 2 | 2 and 5 side by side (5 in `../il-grocery-prices-q29-steps`) | 2 needs Task 1; 5 needs Tasks 1 and 3. Both touch the two workflows and `mutation_check.py`: Task 2 adds its bugs after `(q29 days)`, Task 5 after `(q29 sync)`; the main session writes the minutes after merging |
| 3 | 6, then 7 | 7 reads 6's file; both add steps to `__main__.py` |
| 4 | 8, then 9 | serial |

The order puts the riskiest first: the guard against a run nobody asked for (1, 2), the drained range (2), the store-list look-back (3), and the read step that refuses to write empty tables (5).

## Global Constraints

- **Branch** `q29-rebuild-past-days`. `PY` is the main checkout's `.venv/bin/python`, `APY` its `.venv-airflow/bin/python`; each worktree links `.venv`, `.venv-dbt` and `.venv-airflow`. `$LOCK` is the lock script the brief names: `$LOCK <limit in seconds> <command>`.
- **AWS is never asked during the build.** `sync.sh` runs only as `tests/test_scripts.py` runs it: a copy in a temporary folder, a stand-in `aws`, an empty environment.
- **Airflow files hold steps and their order, nothing else.** No rule about prices, no command but `python -m rebuild`.
- **Everything is written under `data/rebuild/` and `data/airflow/`.** `data/tables/`, `data/raw/` and `site/` are never written.
- **A step's exit:** 0 done, 1 red with one plain line on standard error saying why, 99 skipped.
- **Each planned test comes first and is seen to fail.** Every clause gets a planted bug, named `"<the rule> (q29 <part>)"`. The lists below are the least, not a limit. Each new one and each older one touched is run and CAUGHT before the commit, its name passed from Python.
- **No clock in test data,** with one exception: a timed run is Airflow's own, made for the day it is, so that test reads the day from the run.
- **A test that starts Airflow** uses a home and a free port of its own, waits with limits, and stops everything it started in a `finally`.
- **Coverage:** `offline/rebuild` joins the 95% floor in Task 5.
- **The full suite** runs on CI, after the main session's push at each task's end. The golden pin does not move.
- **Words:** public docs in plain words, no "we". Subagents never push, never run `gh`, touch no AWS and write no `.md` file.

## The seven rules

Every rule of the design's "What it must never do", the test that holds it, and what makes that test fail.

| Rule | Test | It fails when | Planted bug | Task |
|---|---|---|---|---|
| 1. Write to AWS | `test_every_step_is_one_of_the_project_s_commands` (`tests_airflow/`) | a step runs anything but the listed `python -m rebuild` command | `clear` given an `aws s3 cp` | 1 |
| | `test_the_package_starts_the_listed_commands_and_no_other`, `test_only_one_module_starts_commands` | the package starts a command off its list, or a second module can start one | `aws` put on the list; the list not checked | 5 |
| | `test_sync_sh_never_writes_to_aws`, widened to the three uses | a line of the script that calls `aws s3` is not a `sync` from `s3://` to a folder, or no use runs it | the items copy turned round | 3 |
| 2. Touch the Mac's tables | `test_no_step_writes_outside_data_rebuild` | any byte or time under `data/tables`, `data/raw` or `site` changes over a whole run | the extraction pointed at `data` | 5, 7 |
| | `test_sync_sh_s_new_options_copy_under_data_rebuild_alone` | a copy's target is elsewhere | the raw copy aimed at `data/raw/` | 3 |
| | `test_a_link_under_data_rebuild_stops_every_step` | a link in or at `data/rebuild` leads a step's writing to a folder outside | the check dropped; `data/rebuild` itself not looked at | 5 |
| 3. Delete anything but its own | `test_a_path_that_leads_outside_is_refused_and_nothing_is_deleted` | a link inside `data/rebuild/` leads to a file outside and that file goes | the path checked without following links | 5 |
| | `test_only_one_module_deletes` | a second module of the package can delete | a bare `unlink` in `clear.py` | 5 |
| | `test_a_red_chain_holds_clear` | `clear` runs beside a red chain | the rule `all_done` | 1 |
| 4. Run a day nobody asked for | `test_only_a_backfill_of_a_past_day_may_run` | another kind of run, today or a later day by Israel's date is let through | the kind not checked; UTC's date taken; `>` for `>=` | 1 |
| | `test_fetch_is_refused_for_a_run_nobody_asked_for` | the real `fetch` starts for a timed run, one started by hand, or today | the kind given as `backfill`; the guard asked after the copy | 5 |
| | `test_a_timed_run_stops_at_fetch` (a real Airflow) | a timed run gets past `fetch` | the kind written into the job as `backfill` | 2 |
| | `test_a_drained_range_runs_its_days_alone` (a real Airflow) | the guard refuses the range asked for, or a day more runs | the kind passed without `.value` | 2 |
| 5. Call an empty day good | `test_a_day_with_no_files_at_all_is_red` | such a day's `fetch` is green | the check dropped | 5 |
| | `test_a_read_run_again_after_clear_is_red_and_changes_nothing` | the read runs over the emptied folder, or the good tables or their note change | the count not compared | 5 |
| | `test_the_report_names_what_was_not_read` | a chain with no files, unread promotions or an unfinished day is not named | each name dropped | 7 |
| 6. Mix two versions of the code | `test_a_read_refuses_uncommitted_source`, `test_a_read_whose_source_changed_meanwhile_is_red` | a reading is written down as good under either | each check dropped | 5 |
| | `test_only_days_read_by_the_present_source_are_compared` | another code's day is compared, or not named | the ids not compared | 6 |
| 7. Fill the disk | `test_under_3_gb_free_nothing_is_fetched` | 2,999,999,999 bytes free is let through, or 3,000,000,000 refused | the limit a tenth; the disk's size read for its free space | 1, 5 |

## Review Focus

1. **The page's time zone.** The form's dates are read in the browser's zone. The drained range in Task 2's test is sent as the page in Israel sends it and must give exactly its days. The runbook says to read the form's own line, "3 runs will be triggered." (Tasks 2, 8)
2. **A commit or another branch in the middle of a range.** The rebuild takes hours in a checkout where other work goes on. A read whose `src/` changed under it is red, and a day read before the change is named, never mixed. The runbook gives the rebuild a checkout of its own. (Tasks 5, 6, 8)
3. **A stop in the middle of a read.** No process stays behind, and the next read of that chain and day starts from empty folders: the extraction's temporary folder would otherwise stay on the disk. (Tasks 2, 5)
4. **A stored table that is missing, or whose column has another type.** Missing: the day is named, not counted as the same. Another type: red, naming the column. (Task 6)
5. **The report asked for with nothing to report on,** pressed first or after a change under `src/`: red with one plain line, never "0 of 0 came out the same". (Task 6)

## Files

| File | Responsibility | Task |
|---|---|---|
| `requirements-airflow.txt` | Airflow's environment, 135 exact pins, with the day, the cutoff and the commands that made it | 1 |
| `dags/rebuild_days.py`, `dags/rebuild_report.py` | the steps and their order | 1, 7 |
| `offline/rebuild/guard.py` | whether a day may be fetched; standard library alone | 1 |
| `offline/rebuild/notes.py`, `commands.py` | the notes a step leaves and the one way to delete; the one way to start a command | 5 |
| `offline/rebuild/fetch.py`, `read.py`, `clear.py`, `__main__.py` | the three day steps; the command line | 5 |
| `offline/rebuild/compare.py`, `deals.py`, `report.py` | table beside table; the deals counted twice; the words | 6, 7 |
| `scripts/airflow.sh` | starts and stops Airflow | 2 |
| `scripts/sync.sh` | two new options | 3 |
| `dbt/models/marts/product_deals.sql`, `.yml`, `dbt/dbt_project.yml` | the first and last day to judge | 4 |
| `tests_airflow/` (`conftest.py`, `test_rebuild_days.py`, `test_start.py`, `test_rebuild_report.py`) | the tests that need Airflow, run by `.venv-airflow` | 1, 2, 7 |
| `tests/test_airflow_project.py`, `tests/test_rebuild_*.py` | the tests that do not | 1, 5 to 7 |
| `.github/workflows/ci.yml`, `mutations.yml`, `scripts/mutation_check.py`, `tests/test_dev_pins.py`, `.gitignore` | the job, the weekly run, the interpreter a planted bug's tests need | 1 |
| `docs/operations.md`, `README.md`, `docs/README.md`, `docs/rebuild-past-days.md`, `docs/img/` | how to run it; the short section and its picture | 8, 9 |

## How Airflow stays out of the main environment

- The main job never installs Airflow. `tests_airflow/` is outside pytest's `testpaths`, so the main run never collects it, and nothing there skips: with Airflow missing, its import fails and the run is red.
- A folder nobody runs would be a test skipped in silence. So `tests/test_airflow_project.py`, in the main job, fails unless CI has a job that runs `.venv-airflow/bin/python -m pytest tests_airflow`, whole, with no `if` and no `continue-on-error`, and the weekly run does the same before its share.
- **CI's minutes.** The new job runs on a machine of its own beside the main one, so a push waits no longer. Expected 3 to 5 minutes, an estimate: the install about 1, the in-process tests under 1 (five took 7 s on the Mac), the real Airflow about 2. Each of the four weekly jobs grows by the same, and by the planted bugs aimed at this folder. Task 1 writes the first measured figures into both workflows' comments, Task 2 updates them.

---

### Task 1: Airflow's environment, the days job and the guard (Opus; wave 1; main worktree)

**Files:** create `requirements-airflow.txt`, `dags/rebuild_days.py`, `offline/rebuild/__init__.py`, `offline/rebuild/guard.py`, `tests_airflow/conftest.py`, `tests_airflow/test_rebuild_days.py`, `tests/test_airflow_project.py`, `tests/test_rebuild_guard.py`; modify `.gitignore`, both workflows, `scripts/mutation_check.py` (`_pytest`, `main`), `tests/test_mutation_check.py`, `tests/test_mutation_targets.py`, `tests/test_dev_pins.py` (`_pip`).

**Interfaces:** Produces:

```python
# offline/rebuild/guard.py: the standard library alone, so Airflow's own Python can run it in a test
ISRAEL = ZoneInfo("Asia/Jerusalem")
NEEDED = 3_000_000_000                       # bytes free
class Refused(Exception): ...                # a step that will not go on; its text is the one line printed
def may_run(run_type: str, day: date, now: datetime) -> None      # Refused, or nothing: the kind, then the day
def room(free: int) -> None                                       # Refused under NEEDED
```

`dags/rebuild_days.py`, whole but for its docstring:

```python
from datetime import datetime, timezone
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

ROOT = Path(__file__).resolve().parent.parent
CHAINS = ("shufersal", "ramilevy", "osherad", "carrefour", "yochananof")   # basket.chains.SLUGS


def step(name: str, words: str, **more) -> BashOperator:
    """One of the project's own commands, from the repository's root, by the project's own Python."""
    return BashOperator(task_id=name, bash_command=f"exec .venv/bin/python -m rebuild {words}", cwd=str(ROOT),
                        env={"PYTHONPATH": "src:offline"}, append_env=True, **more)


# A timetable only because Airflow backfills no job without one; the job stays paused and `fetch` refuses a timed run.
# UTC, since Airflow names a day by its UTC date: kept in Israel's time, {{ ds }} would be the day before.
# run_type.value: the plain word "backfill"; without .value the command gets "DagRunType.BACKFILL".
with DAG("rebuild_days", schedule="@daily", start_date=datetime(2026, 11, 1, tzinfo=timezone.utc), catchup=False,
         max_active_runs=1, is_paused_upon_creation=True, default_args={"retries": 0}, doc_md=__doc__) as dag:
    fetch = step("fetch", "fetch --day {{ ds }} --run-type {{ dag_run.run_type.value }}")
    reads = [step(f"read_{chain}", "read --day {{ ds }} --chain " + chain) for chain in CHAINS]
    clear = step("clear", "clear --day {{ ds }}", trigger_rule="none_failed")   # a skipped chain does not hold it
    fetch >> reads >> clear
```

- [ ] **Step 0 (main session): the environment,** in the main checkout, and its freeze handed to the implementer; and `.venv-airflow` in `.git/info/exclude`, which every worktree shares, until Step 1's `.gitignore` arrives:

```bash
python3.13 -m venv .venv-airflow
.venv-airflow/bin/pip install --only-binary=:all: --uploaded-prior-to=<cutoff>T00:00:00Z -c https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.13.txt apache-airflow==3.4.0 pytest==9.1.1
.venv-airflow/bin/pip freeze
```

  The cutoff is a month before the day it is run. Expected: 135 lines, the 133 of the trial with pytest 9.1.1 and iniconfig 2.3.1. Another count stops the task.

- [ ] **Step 1: The pins.** `requirements-airflow.txt` is a comment header, then the freeze. The header says once "Resolved on YYYY-MM-DD from the packages uploaded before YYYY-MM-DD", gives the commands above and the install below, and says how the file is updated: the same commands with a new version and a cutoff a month before that day, the new freeze in place of the old, both test runs, then the Backfill form tried by hand once (its Drain choice). The install, the same everywhere:

```bash
.venv-airflow/bin/pip install --no-deps --only-binary=:all: --uploaded-prior-to=<cutoff>T00:00:00Z -r requirements-airflow.txt && .venv-airflow/bin/pip check
```

  The age is held twice. pip refuses a pin uploaded after the cutoff on every install, and a test holds the cutoff at least a month before the day the file names.

- [ ] **Step 2: Failing tests in the main environment.**
  - `tests/test_rebuild_guard.py`, `test_only_a_backfill_of_a_past_day_may_run`. At 2026-12-02 22:30Z, half past midnight on 3 December in Israel: a backfill of 2 December passes; of 3 and of 4 December it is refused; `scheduled`, `manual`, `DagRunType.BACKFILL` and an empty kind are refused for 1 December, the message naming the kind and the day.
  - `test_under_3_gb_free_nothing_is_fetched`: 3,000,000,000 passes, 2,999,999,999 is refused.
  - `tests/test_airflow_project.py`:
    - `test_every_pin_is_exact_and_there_are_135`
    - `test_the_cutoff_is_a_month_before_the_day_the_file_names`
    - `test_every_install_is_the_same`: both workflows and the file's header, each with the file's own cutoff
    - `test_ci_runs_the_airflow_tests_whole_in_a_job_of_their_own`: the job `airflow`; the job `test` never names `.venv-airflow`; the weekly job runs the command before its share; no `if` and no `continue-on-error` on either
    - `test_the_job_files_import_airflow_and_the_standard_library_alone`
    - `test_its_environment_and_folders_are_ignored`: `.venv-airflow`, `data/airflow/x`, `data/rebuild/x`, by `git check-ignore -v`, the source `.gitignore` each time (Step 0's `.git/info/exclude` would answer for the first; `data/` covers the others already, so those two pass from the start)
  - `tests/test_mutation_check.py`: tests all under `tests_airflow/` run with `.venv-airflow/bin/python`, every other with this Python; with that environment missing and such a bug chosen, one line and exit 2 before anything runs. `tests/test_mutation_targets.py`: no planted bug names tests of both folders.

- [ ] **Step 3: Failing tests in Airflow's.** `tests_airflow/conftest.py` gives every test a stand-in project. Airflow reads its settings as it is imported, so the fixture sets them first and no test file imports `airflow` at its top:

```python
@pytest.fixture(scope="session")
def project(tmp_path_factory):
    """The repo's dags/ beside a stand-in .venv/bin/python, which writes down each call and exits as `answers` says
    ("<one word of the call> <exit code>" a line), with Airflow's home and database in the same folder."""
    root = tmp_path_factory.mktemp("project").resolve()
    shutil.copytree(ROOT / "dags", root / "dags", ignore=shutil.ignore_patterns("__pycache__"))
    python = root / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(f'#!/bin/sh\necho "$PYTHONPATH $*" >> "{root}/calls"\nwhile read -r words code; do case "$*" in '
                      f'*"$words"*) exit "$code" ;; esac; done < "{root}/answers"\nexit 0\n')
    python.chmod(0o755)
    os.environ.update({"AIRFLOW_HOME": str(root / "home"), "AIRFLOW__CORE__DAGS_FOLDER": str(root / "dags"),
                       "AIRFLOW__CORE__LOAD_EXAMPLES": "False"})
    subprocess.run([str(Path(sys.executable).parent / "airflow"), "db", "migrate"], check=True, capture_output=True)
    return root
```

  The jobs come from `airflow.dag_processing.dagbag.DagBag(str(project / "dags"))`, which takes no `include_examples`. `dag.test(logical_date=datetime(2026, 11, 26, tzinfo=timezone.utc))` runs one day in the test's own process.
  - `test_the_file_loads`: `bag.import_errors == {}`.
  - `test_every_step_is_one_of_the_project_s_commands`: every step a `BashOperator`, its command exactly the one written above, the chains `basket.chains.SLUGS`.
  - `test_the_steps_run_in_the_design_s_order`: `fetch`, then every read, then `clear`, by each step's downstream names.
  - `test_the_day_and_the_run_s_kind_reach_the_commands`: the calls hold `fetch --day 2026-11-26 --run-type manual` and each read's `--day 2026-11-26`; every call begins `src:offline`.
  - `test_a_skipped_chain_does_not_hold_clear`: answer `yochananof 99`; the run a success, that read `skipped`, `clear` a success.
  - `test_a_red_chain_holds_clear`: answer `osherad 1`; the run failed, `clear` `upstream_failed`, no `clear` call.
  - `test_a_red_fetch_stops_the_day`: one call alone.
  - `test_it_is_made_paused_daily_in_utc_and_one_day_at_a_time`: `is_paused_upon_creation`, not `catchup`, `max_active_runs == 1`, the zone `UTC`, no retries.

- [ ] **Step 4: Run both and watch them fail,** then implement. In `ci.yml`, a job `airflow` beside `test`: checkout, Python 3.13, `python -m venv .venv-airflow`, the install, `.venv-airflow/bin/python -m pytest tests_airflow`. In `mutations.yml` the same three commands go before the `pytest` step, whose next line stays the share's: an older planted bug holds those two lines together. `test_dev_pins.py`'s `_pip` leaves out `.venv-airflow/` as it does `.venv-dbt/`.
- [ ] **Step 5: Planted bugs,** `(q29 days)`, at the end of `MUTATIONS`: the table's for rules 1, 3, 4 and 7; a schedule in Israel's time; the job made switched on; `catchup` on; two days at once; a retry; a chain missing; `PYTHONPATH` of `src` alone; a `clear` that waits for no one; the cutoff a day short of a month; the weekly run without the Airflow tests; a planted bug's tests run by the wrong Python.
- [ ] **Step 6: Commit.** After the main session's push, the new job is green and the main session writes its minutes into both workflows' comments.

### Task 2: The start script, in a real Airflow (Opus; wave 2; main worktree)

**Files:** create `scripts/airflow.sh`, `tests_airflow/test_start.py`.

**Interfaces:** Consumes Task 1's job and guard. Produces `sh scripts/airflow.sh`; `GROCERY_AIRFLOW_PORT` (8089 by default) names another port.

The script, whole, as tried but for its comments:

```sh
#!/bin/sh
# Start Airflow for reading past days again (docs/rebuild-past-days.md), for this computer alone. Ctrl+C stops it.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd -P)
BIN=$ROOT/.venv-airflow/bin
PORT=${GROCERY_AIRFLOW_PORT:-8089}
ADDRESS=http://127.0.0.1:$PORT
if [ ! -x "$BIN/airflow" ]; then
  echo "no .venv-airflow here: docs/operations.md, \"Reading past days again\", says how to make it" >&2
  exit 1
fi
if curl -s -o /dev/null "$ADDRESS/"; then
  echo "something already answers at $ADDRESS: stop it first" >&2
  exit 1
fi
export AIRFLOW_HOME="$ROOT/data/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$ROOT/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__PARALLELISM=1          # one step at a time on the whole machine
export AIRFLOW__API__HOST=127.0.0.1          # the page for this computer alone
export AIRFLOW__API__PORT="$PORT"
export AIRFLOW__API__WORKERS=1
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL="$ADDRESS/execution/"
export PATH="$BIN:$PATH"
mkdir -p "$AIRFLOW_HOME"
airflow db migrate > "$AIRFLOW_HOME/migrate.txt" 2>&1 || { cat "$AIRFLOW_HOME/migrate.txt" >&2; exit 1; }
# Each part runs in a session of its own, so Ctrl+C reaches this script alone and `stop` ends the parts in its order.
start() {
  "$BIN/python" -c 'import os, sys; os.setsid(); os.execv(sys.argv[1], sys.argv[1:])' "$BIN/airflow" "$@" \
    > "$AIRFLOW_HOME/$1.txt" 2>&1 &
}
below() {   # every process under the one given
  for child in $(pgrep -P "$1" || true); do echo "$child"; below "$child"; done
}
api= scheduler= processor=
stop() {
  trap '' INT TERM HUP
  # The page's server first: with it gone, a step cut off below cannot report itself failed, so the next start runs it
  # again. The scheduler told to stop waits for the running step to end, so everything under it is killed at once.
  if [ -n "$api" ]; then kill "$api" 2>/dev/null || true; wait "$api" 2>/dev/null || true; fi
  if [ -n "$scheduler" ]; then
    steps=$(below "$scheduler")
    kill "$scheduler" 2>/dev/null || true
    [ -z "$steps" ] || kill -KILL $steps 2>/dev/null || true
    wait "$scheduler" 2>/dev/null || true
  fi
  if [ -n "$processor" ]; then kill "$processor" 2>/dev/null || true; wait "$processor" 2>/dev/null || true; fi
}
trap 'stop; exit 0' INT TERM HUP
trap stop EXIT
start api-server; api=$!
start scheduler --skip-serve-logs; scheduler=$!      # without the switch it opens a second port for its logs
start dag-processor; processor=$!
# The Mac kept awake until this script ends; never waited for, since it waits for this script.
if command -v caffeinate > /dev/null; then caffeinate -i -w $$ & fi
alive() { kill -0 "$api" 2>/dev/null && kill -0 "$scheduler" 2>/dev/null && kill -0 "$processor" 2>/dev/null; }
until curl -fs -o /dev/null "$ADDRESS/api/v2/monitor/health"; do
  alive || { echo "Airflow did not start: read the .txt files in $AIRFLOW_HOME" >&2; exit 1; }
  sleep 1
done
echo "Airflow is at $ADDRESS, on this computer only."
"$BIN/python" -c 'import json, sys
for user, password in json.load(open(sys.argv[1])).items(): print(f"User {user}, password {password}. Ctrl+C stops it.")' \
  "$AIRFLOW_HOME/simple_auth_manager_passwords.json.generated"
while alive; do sleep 2; done
echo "a part of Airflow stopped by itself: read the .txt files in $AIRFLOW_HOME" >&2
exit 1
```

- [ ] **Step 1: Failing tests,** in `tests_airflow/test_start.py`. One module fixture builds a stand-in project: a copy of the script and of `dags/`, `.venv-airflow` linked to this environment. Its stand-in Python hands a `fetch` call to the real `guard.may_run`, with the real time, and sleeps on a read while a file `slow` names its seconds. The fixture starts the script from an empty environment, in a session of its own, on a free port, and reads its two lines. Tests ask Airflow through its API, with a token from `/auth/token`. In this order:
  - `test_it_listens_on_this_computer_alone`: over the script's whole process tree (`psutil`, which Airflow brings), the listening addresses are exactly `{("127.0.0.1", port)}`.
  - `test_the_days_job_starts_paused_and_one_step_runs_at_a_time`: the job `is_paused`; the scheduler's environment holds `AIRFLOW__CORE__PARALLELISM=1`.
  - `test_a_drained_range_runs_its_days_alone`: a backfill from `2026-11-24T22:00:00Z` to `2026-11-26T21:59:59.999Z`, `drain_dag` true, `max_active_runs` 1, as the page in Israel sends 25 and 26 November. Both days a success, `fetch` called with `--run-type backfill`, every step of the 25th before the 26th's `fetch`; then the job paused again, with no run of another kind.
  - `test_a_timed_run_stops_at_fetch`: the job switched on by the API. A run of the kind `scheduled` appears, `fetch` failed, every other step `upstream_failed`, no read called for its day. The job is switched off again.
  - `test_ctrl_c_ends_every_process_and_the_next_start_goes_on`: a range of two days, `slow` at 120, SIGINT to the script's group while a read sleeps. The script exits 0 within 30 s and no process of its tree is left, the sleeping one included. Started again with `slow` gone, both days end a success and the cut-off read shows its second try.
  - `test_a_second_start_is_refused`, and `test_without_its_environment_it_says_where_to_read`.
- [ ] **Step 2: Run** `$LOCK 900 $APY -m pytest tests_airflow/test_start.py`. Expected: they fail, there being no script. Implement; they pass.
- [ ] **Step 3: Planted bugs,** `(q29 start)`, after the last `(q29 days)` entry, its targets after Task 1's, each naming the one test that must catch it: the page on `0.0.0.0`; the log port open; two steps at once; the running steps not killed; the scheduler stopped before the page's server; the kind without `.value`; the kind written in as `backfill`; `caffeinate` waited for (the stop hangs, caught by the test's 30 s on a Mac alone, so left out of the list and said so in the script's comment).
- [ ] **Step 4: Commit.** The main session updates the workflows' minutes from CI's run.

### Task 3: The sync script's two options (Sonnet; wave 1; `../il-grocery-prices-q29-sync`)

**Files:** modify `scripts/sync.sh`, `tests/test_scripts.py`.

**Interfaces:** Produces `sh scripts/sync.sh --raw DAY [EARLIER ...]` and `sh scripts/sync.sh --items`. The folders are fixed, `data/rebuild/raw/` and `data/rebuild/stored/tables/items/`: a folder given by the caller would be a way to break rule 2. The caller works out the earlier days, since the Mac's `date` and Linux's take different switches.

In place of the check of `day` at the top:

```sh
usage() {
  echo "usage: sh scripts/sync.sh YYYY-MM-DD | --raw YYYY-MM-DD [EARLIER-DAY ...] | --items" >&2
  exit 2
}
a_day() { case "$1" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) usage ;; esac; }
part=
case "${1:-}" in --raw | --items) part=$1; shift ;; esac
day=${1:-}
case "$part" in
  --items) [ $# -eq 0 ] || usage ;;
  --raw) a_day "$day"; for listed in "$@"; do a_day "$listed"; done ;;
  *) a_day "$day" ;;
esac
```

After the check of the bucket's name, before the first copy:

```sh
if [ "$part" = --items ]; then
  aws s3 sync "s3://$BUCKET/tables/items/" data/rebuild/stored/tables/items/ --exact-timestamps --profile "$PROFILE" --region "$REGION"
  exit 0
fi
if [ "$part" = --raw ]; then
  shift   # the earlier days are left, newest first
  for chain in shufersal ramilevy osherad carrefour yochananof; do
    at="chain=$chain/date=$day"
    aws s3 sync "s3://$BUCKET/raw/$at/" "data/rebuild/raw/$at/" --exclude '*' --include 'PriceFull*' \
      --include 'pricefull*' --include 'PromoFull*' --include 'promofull*' --include 'Stores*' \
      --profile "$PROFILE" --region "$REGION"
    for listed in "$@"; do
      if ls "data/rebuild/raw/$at" 2>/dev/null | grep -q '^Stores'; then break; fi
      at="chain=$chain/date=$listed"
      aws s3 sync "s3://$BUCKET/raw/$at/" "data/rebuild/raw/$at/" --exclude '*' --include 'Stores*' \
        --profile "$PROFILE" --region "$REGION"
    done
  done
  exit 0
fi
```

One folder is asked for at a time: a copy from `raw/` whole, as the present use makes, lists every file of every day.

- [ ] **Step 1: Failing tests.** The stand-in `aws` gains `LISTS`, words such as `osherad=2026-12-21`, added to `TESTS_MAY_GIVE`: a sync whose source is that chain's folder of that day makes its target folder with one `Stores…` file in it.
  - `test_sync_sh_raw_looks_back_for_each_chain_s_latest_store_list`: `--raw 2026-12-22 2026-12-21 2026-12-20`, lists at Shufersal, Carrefour and Yochananof on the 22nd, Osher Ad on the 21st, Rami Levy on none. The days asked for, by chain: one, one, one, two, three. The look-back's only include is `Stores*`.
  - `test_sync_sh_raw_takes_the_files_the_present_use_takes`: its includes are the present copy's, their `chain=*/date=…/` taken off.
  - `test_sync_sh_s_new_options_copy_under_data_rebuild_alone`: each target is `data/rebuild/raw/` and its source's own path, or `data/rebuild/stored/tables/items/`, that one with `--exact-timestamps`.
  - `test_sync_sh_never_writes_to_aws` runs the three uses: the calls are the identity, the stack's output and `s3 sync` alone, each from `s3://` to a folder, and every `aws s3` line of the script is run by one of the uses.
  - `test_a_failed_copy_stops_the_raw_option`: exit 1 and no later chain asked for, on the day's copy and on a look-back copy; for it the stand-in also gains `FAIL_SOURCE`, a part of the source's path, in `TESTS_MAY_GIVE`.
  - The identity and bucket tests run for the two options too. `--raw` alone, `--raw 2026-1-1`, `--raw 2026-12-01 x` and `--items 2026-12-01` exit 2 with no call.
  - The present use's calls are what they were: its own tests, unchanged.
- [ ] **Step 2: Run** `tests/test_scripts.py`: the new ones fail. Implement; it passes.
- [ ] **Step 3: Planted bugs,** `(q29 sync)`, after the last `(q42 identity)` entry: the items copy turned round (to S3); the raw copy aimed at `data/raw/`; the look-back never stopping; stopping one day early; a look-back that brings price files; an include left out; the items copied without S3's time; a day not checked; the identity check skipped for an option.
- [ ] **Step 4: Commit.**

### Task 4: The first and the last day dbt judges (Sonnet; wave 1; `../il-grocery-prices-q29-dbt`)

**Files:** modify `dbt/dbt_project.yml`, `dbt/models/marts/product_deals.sql`, `product_deals.yml`; test in `tests/test_dbt_project.py`, `tests/test_dbt_golden.py`.

**Interfaces:** Produces the vars `first_judged` and `last_judged`, `""` by default, which judges every day. In the CTE `today`, after `where d.tracked and d.sale_price is not null`, whose line stays as it is (three older planted bugs hold it):

```sql
    {%- if var('first_judged') %}
        and d.day >= date '{{ var('first_judged') }}'
    {%- endif %}
    {%- if var('last_judged') %}
        and d.day <= date '{{ var('last_judged') }}'
    {%- endif %}
```

It stands there and nowhere else: put on `days`, it would cut the 90 days each verdict rests on.

- [ ] **Step 1: Failing tests.**
  - The unit test `only_the_days_between_the_two_settings_are_judged`: one product at Shufersal Universe, listed at 5.00 with no sale on 26 April and on sale at 4.00 on 27 to 30 April; `first_judged` "2026-04-28", `last_judged` "2026-04-29"; `judged_from` and `few_judged_from` "2026-05-01" and "2026-05-02". Two rows: the 28th a deal, usual 5.00, saving 1.00, 2 days tracked, 1 on sale; the 29th no deal, usual 4.00, saving 0.00, 3 days tracked, 2 on sale. (Tried: it passes, and fails when the first day also cuts the history.)
  - `tests/test_dbt_golden.py`, `test_a_range_of_days_is_judged_as_the_whole_is`: a run of `product_deals store_type_deals` on a copy of the clean build's database with the settings at 24 and 28 April gives, on those days, the clean build's rows, and none on another.
  - `tests/test_dbt_project.py`: both vars are `""`.
- [ ] **Step 2: Run** `$LOCK 900 $PY -m pytest tests/test_dbt_project.py tests/test_dbt_units.py tests/test_dbt_golden.py`: they fail. Implement, the model's description with it; they pass.
- [ ] **Step 3: Planted bugs,** `(q29 dbt)`, after the last `(q99 dbt)` entry: the first day left out; the last day left out; the history cut at the first day; a default that is not empty. Older, run again: the two of `(q79 no deal)` that drop a row, and "a promotion hole today judged (q28 deals)".
- [ ] **Step 4: Commit.**

### Task 5: Fetch, read and clear (Opus; wave 2; `../il-grocery-prices-q29-steps`)

**Files:** create `offline/rebuild/notes.py`, `commands.py`, `fetch.py`, `read.py`, `clear.py`, `__main__.py`; tests `tests/test_rebuild_fetch.py`, `test_rebuild_read.py`, `test_rebuild_clear.py`, `test_rebuild_cli.py`. Modify both workflows' and the runbook's pytest command (`--cov=offline/rebuild`; the runbook's by the main session), and in `scripts/mutation_check.py` the two `(q73 split)` entries that hold the whole pytest command, brought up to date and run.

**Interfaces:** Consumes `guard`; `sync.sh --raw`. `home` is always `<root>/data/rebuild`. Produces:

```python
# notes.py
KINDS = ("PriceFull", "PromoFull")
def day_folder(home: Path, day: date) -> Path              # home/notes/date=<day>
def write(path: Path, body: dict) -> None                  # whole or not at all: a .part file, then os.replace
def read(path: Path) -> dict | None
def remove(home: Path, path: Path) -> None                 # the one delete: Refused unless path.resolve() is under home
# commands.py
def run(root: Path, args: Sequence[str], cwd: Path | None = None, env: Mapping[str, str] = {}) -> str
    # the one start of a command: Refused off the list, or when it exits other than 0 (the command and its exit code named); output passed on, a git command's returned
# fetch.py
def files(raw: Path, slug: str, day: date) -> list[Path]   # the day's full price and promotion files, by name
def found(raw: Path, slug: str, day: date) -> dict         # {"PriceFull": n, "PromoFull": n, "store_list": "YYYY-MM-DD" | None}
def fetch(root: Path, home: Path, day: date, run_type: str, now: datetime, free: int, run=commands.run) -> dict
# read.py
def code(root: Path, run=commands.run) -> dict             # {"src": git's id of HEAD:src, "commit": HEAD}; Refused when src/ is dirty
def read_chain(root: Path, home: Path, slug: str, day: date, run=commands.run) -> bool    # False: no files that day
# clear.py
def clear(home: Path, day: date) -> int                    # files deleted
# __main__.py
def main(argv, root=ROOT, run=commands.run, now=None, free=None) -> int      # 0, 1 or SKIPPED = 99
```

Notes: `notes/date=<day>/fetched.json` is `{"day", "chains": {slug: found}}`; `chains` null until the copy is whole. `read-<slug>.json` is `{"src", "commit", "found": {…}}`: `code`'s answer and what the read was made from.

- **The list in `commands.py`,** by first words: `sh scripts/sync.sh --raw`, `sh scripts/sync.sh --items`, `git status`, `git rev-parse`, this Python with `-m shopper.extract`, `<root>/.venv-dbt/bin/dbt run`. Every command but the extraction starts without `PYTHONPATH`, which the AWS tool and dbt would otherwise read.
- **No links.** Before any step, `main` refuses while `data/rebuild`, or anything at any depth under it, is a symbolic link, naming it.
- **`fetch`:** `may_run` first. Then the day is written down as asked for: with no note of it yet, `fetched.json` is `{"day", "chains": null}`. Then `room`, with the free space of the disk that holds `home`; then `--raw <day>` with the 59 days before it, newest first (`basket.archive.STORE_LIST_LOOKBACK_DAYS` less one). Then the whole note. Then Refused when no chain has a file. `main` passes the kind, the clock and the space: `now` is the present time and `free` is `shutil.disk_usage(home).free` unless a test gives its own; one test leaves `free` out with `shutil.disk_usage` replaced, so that the disk's size read for its free space is caught. A store list from before that window counts as none, as in the morning's code, though the folder may hold one.
- **`read_chain`,** in this order, which is the point:
  1. No note of the day, or one whose `chains` is null: Refused. No file of either kind written down: False. Files but no store list written down: Refused, as the morning's code refuses it.
  2. `found` now is not what was written down: Refused, both given. The earlier tables and their note stay as they are.
  3. `code`, which refuses a dirty `src/`: it asks `git status --porcelain --untracked-files=all -- src`.
  4. The chain's own note of the day removed, then its folders of the day under `tables/prices`, `promotions` and `items`.
  5. `shopper.extract --data <home> --day <day> --chains <slug>`, with `PYTHONPATH=src`.
  6. `code` again: another answer than before is Refused.
  7. The note written, with `found`.
- **`clear`:** the day's files by `files`, and of its tables `prices.parquet`, `promotions.parquet` and `texts.parquet`. Store lists, every `report.json` and the items tables stay. Every path is checked before the first is deleted.

- [ ] **Step 1: Failing tests,** on the golden's synthetic files (`shopper_golden.write_day`, days 1 to 3, day 1 holding every store list), a stand-in `run` copying from that folder as the sync would, git itself in a small repository the test makes, the extraction real.
  - The tests of the table for all seven rules. `test_a_read_refuses_uncommitted_source` takes a changed, a staged and a new file under `src/`. `test_no_step_writes_outside_data_rebuild` fills `data/tables`, `data/raw` and `site` first and compares every path's bytes and time after `fetch`, five reads and `clear`; Task 7 adds the report's steps.
  - `test_fetch_is_refused_for_a_run_nobody_asked_for`: `main(["fetch", "--day", …, "--run-type", …], now=…)` for `scheduled`, `manual`, and a `backfill` of today: exit 1, nothing started, no note. A `backfill` of yesterday runs.
  - `test_a_link_under_data_rebuild_stops_every_step`: `data/rebuild` itself, `raw`, `tables`, `stored/tables`, `mixed` and `dbt`, each linked to a filled folder outside; every step exits 1, starts nothing and changes no byte there. The steps are read from `__main__`'s own list, so those Tasks 6 and 7 add are covered.
  - `test_a_day_whose_fetch_failed_is_written_down`: a failed copy and a full disk each leave the note with no chains; a refused kind or day leaves none; an earlier whole note stays.
  - `test_files_without_a_store_list_are_refused`: no list within the 60 days, an older one in the folder: red, the tables as they were.
  - `test_fetch_asks_for_the_day_and_the_59_before_it`: the exact arguments.
  - `test_fetch_writes_down_what_it_found`: counts by kind, a conflict copy counted, an update file not; a store list 59 days back named, one 60 days back `None`.
  - `test_a_chain_with_no_files_is_skipped`: exit 99, nothing started.
  - `test_a_file_missing_since_fetch_is_red`, and one more than was written down too.
  - `test_a_read_writes_the_three_tables_and_its_note`: the items table equals `extract_chain_day`'s own.
  - `test_a_read_starts_from_empty_folders`: a left temporary folder and an old table are gone.
  - `test_a_read_that_fails_leaves_no_note`.
  - `test_clear_keeps_the_store_lists_the_reports_and_the_items`, and another day's files.
  - `test_a_refusal_is_one_plain_line_and_exit_1`.
  - `test_only_one_module_starts_commands`, `test_only_one_module_deletes`: read with `ast`; `subprocess`, `os.system` and `os.exec*` in `commands.py` alone, `unlink`, `rmtree`, `rmdir` and `os.remove` in `notes.py` alone, `boto3` nowhere.
- [ ] **Step 2: Run** the four files: they fail. Implement; they pass, `offline/rebuild` at 100%.
- [ ] **Step 3: Planted bugs,** `(q29 steps)`, after the last `(q29 sync)` entry, its targets after the `SYNC_SCRIPT` line: the table's; each of the seven orders above broken once; 60 days asked for; a look-back day too many; an update file counted; the promotions' texts kept; a store list cleared; the paths deleted before all are checked; `PYTHONPATH` passed on; exit 0 for a refusal; 1 for a skip; a new file under `src/` not seen; the day not written down before the copy; an old store list read where none was written down.
- [ ] **Step 4: Commit.**

### Task 6: Table beside table (Opus; wave 3; main worktree)

**Files:** create `offline/rebuild/compare.py`, `tests/test_rebuild_compare.py`; modify `offline/rebuild/__main__.py` (`stored`, `compare`).

**Interfaces:** Consumes Task 5's notes, `code`, `run`; `sync.sh --items`. Produces the step `stored` (the sync, then `stored/at.json`, `{"at": "<Israel time, to the second>"}`) and `compare(root, home, run) -> dict`, written to `compare.json`:

```python
{"code": {"src", "commit"},
 "stored_at": "<at.json's `at`, asked for again just before this is written>",
 "times": {day: {slug: {"note", "rebuilt", "stored"}}},  # file times in nanoseconds, as each was begun on; null: no stored table
 "days": {day: {"read": [slug], "no_files": [slug]}},      # every chain with files read by the present src/, from what fetched.json now says
 "other_code": {day: [slug]}, "unfinished": {day: [slug]}, # left out; an empty list: a day with no files at all, or whose fetch did not end
 "no_stored": [[day, slug]],                               # read, with no stored table to set it beside
 "changes": {day: {store_type: {"products", "not_in_both", "prices", "sales", "other"}}},
 "files": {day: {store_type: {measure: [rebuilt, stored]}}},   # included, with_file, promo_files, where they differ
 "promotion_names": {day: {slug: [n, n]}},              # promotion files only in the rebuilt, only in the stored
 "one_side": {"rebuilt": {column: [day]}, "stored": {column: [day]}},
 "promotions_error": {"rebuilt": {day: {slug: text}}, "stored": {day: {slug: text}}}}   # stored: only where compared
```

One query a chain and day, a full outer join on `"column"` and `code`. "Products" is every product of either table. Prices are `listed`, `low` and `high`; sales are `promotions`; other is every further column both have, the two keys aside. Each is `is distinct from`, joined by `or`, counted over products in both. The columns come from `describe`, never from a list in the code.

- [ ] **Step 1: Failing tests,** on two small tables written by the test in `shopper.items.COLUMNS`' layout:
  - `test_each_change_is_counted_in_its_own_column`: one product's `low`, another's `promotions`, a third's `wide`, one missing, one new, one with both price and sales changed: 6 products, 2 not in both, 2 prices, 2 sales, 1 other.
  - `test_the_same_tables_give_no_change`; NULL beside NULL is the same, NULL beside a value is not.
  - `test_a_column_only_one_table_has_is_named_and_not_counted`, each way.
  - `test_a_column_of_another_type_is_red_and_named`.
  - `test_only_days_read_by_the_present_source_are_compared`: one day by the present id, one with one chain by another, one with a chain unread, one with no files at all, one whose fetch did not end, and one fetched again with another count or store list and not read since.
  - `test_a_day_with_no_stored_table_is_named_not_counted`.
  - `test_other_files_or_another_store_list_are_named`: each of the three measures, and the promotion files' names with the same count.
  - `test_nothing_read_by_this_source_is_red`: the message says to run `rebuild_days` first.
  - `test_every_store_type_of_a_chain_read_has_its_line`, one with no product included.
- [ ] **Step 2: Run,** see them fail, implement, see them pass.
- [ ] **Step 3: Planted bugs,** `(q29 compare)`: one for each column group, each `or`, each side of the join, `<>` for `is distinct from`, `found` not compared, the `src` ids not compared, and each name left out.
- [ ] **Step 4: Commit.**

### Task 7: The deals, the report and its job (Opus; wave 3; main worktree)

**Files:** create `offline/rebuild/deals.py`, `offline/rebuild/report.py`, `dags/rebuild_report.py`, `tests/test_rebuild_deals.py`, `tests/test_rebuild_report.py`, `tests_airflow/test_rebuild_report.py`; modify `__main__.py`.

**Interfaces:** Consumes `compare.json`, `stored/at.json`; Task 4's vars; `notes.remove` for every delete (`mixed/`, the databases: a test allows deletes in `notes.py` alone), `commands.run` for dbt, `guard.Refused`. `report` prints the text as well as saving it. Produces:

```python
# deals.py
def weeks(first: date, last: date) -> list[tuple[date, date]]          # seven days each, the last one shorter
def mix(home: Path, rebuilt: Sequence[tuple[str, str]]) -> Path        # (day, slug) -> home/mixed/tables
def deals(root: Path, home: Path, run=commands.run) -> dict            # deals.json: {"first", "last", "stored", "rebuilt"}
                                                                       # each set {day: {store_type: deals}}
# report.py
def text(compare: dict, deals: dict, at: str) -> str                   # and written to home/report.md
```

`mix` makes `mixed/` anew each time from hard links (`os.link`): the stored chain-days, with each rebuilt one in place of its own. Nothing is copied, and a stored table is never opened for writing.

Before anything is linked, each chain-day of `compare.json` is checked again: its items table is there, and its `read-<slug>.json` names the same `src` and the `found` that `fetched.json` now says. `compare.json`'s `stored_at` must be `stored/at.json`'s `at`, or the report would give the counts of one copy under the time of another: Refused, "the stored tables were copied again since the comparison: run the report again". Otherwise Refused: "<day> <chain> was read again since the comparison: run the report again".

Each set of tables has a database of its own under `home/dbt/`, made anew, and these commands, from `<root>/dbt`, each with `--target-path`, `--log-path` and `GROCERY_DBT_DB` under `home/dbt/`, and with `--vars` as JSON holding `tables`, the absolute path of that set's folder (`home/stored/tables` or `home/mixed/tables`), the weekly ones with `first_judged` and `last_judged` too:

1. `dbt run --select +int_day_prices stg_store_type_days`, once.
2. For each week from the first rebuilt day to the last day stored, `dbt run --select product_deals store_type_deals` with `first_judged` and `last_judged`, then `store_type_deals` read for those days: the next week's run replaces it.

`dags/rebuild_report.py` is `schedule=None`, `is_paused_upon_creation=False`, four steps in a row (`stored`, `compare`, `deals`, `report`) made by a `step` and `ROOT` like Task 1's, written out again on purpose (a shared module would break the rule that the job files import Airflow and the standard library alone), with `doc_md=__doc__` too.

**The words** are the design's example, line for line, with two lines more, so that nothing left out goes unnamed: "Days begun and not finished, left out: none." and "No stored table to compare with: none." Printed only when there is such a day: "Promotions not read in the stored table: 24 December (Rami Levy)." With nothing in `changes`, the line of counts reads "Nothing could be compared: no day read has a stored table." The main session adds both to the example in the design, committed before this task's builder starts (Step 0); the test reads the example from there.
  - A line for each store-type day of `changes` with a count above 0 outside "Products"; the rest are the ones that "came out the same".
  - Cells start under their heading; a column is as wide as its widest cell, with three spaces between.
  - Days in a row read "1 to 3 December 2026", others "1, 3 and 9 December 2026".
  - "Other days whose deal count moved" (another store type of a rebuilt day can move too, since a product counts from its first wide day at any of them) takes every store-type day counted that has no line above and whose deals differ. With one store type: "(Osher Ad on all 7; the most on 4 December, 305 to 296)". With more: "(Osher Ad on 5, Rami Levy on 2; the most at Osher Ad on 4 December, 305 to 296)". That line gives the first and the last day, in a row or not, without the year.
  - Other measures under "Not the same files": "stores on the list", "stores with a promotion file"; for the names: "Rami Levy, 3 December (2 promotion files only in the rebuilt, 1 only in the stored)".
- The lines on other code, unfinished days, no stored table and unread promotions share one form when they are not "none": "19 December (Osher Ad, Rami Levy), 20 December (nothing read)".
  - "Only in the stored tables" is printed only when there is such a column.

- [ ] **Step 1: Failing tests.**
  - `test_the_report_is_the_design_s_example`: a `compare` and a `deals` with the example's numbers give its text, character for character.
  - `test_the_report_names_what_was_not_read`; `test_nothing_changed_says_so_plainly`; the two forms of the later days' line; the two forms of a list of days.
  - `test_weeks_cover_every_day_once`: 33 days give five, the last of five days; one day gives one.
  - `test_mix_puts_the_rebuilt_days_in_place_and_leaves_the_stored_alone`: the stored folder's bytes and times unchanged, and a rebuilt chain-day with no stored one added.
  - `test_a_table_gone_since_compare_is_red`, one read again by other code, one read again from other files, and the stored tables copied again since; the same for `report`, which asks for `stored_at` too.
  - `test_dbt_is_asked_a_week_at_a_time_over_both_sets`: the exact commands and settings, with a recorded `run`; the two sets name different folders.
  - `test_a_change_to_an_early_day_moves_a_later_day_s_deals`, with dbt itself (four commands, about 20 s): the golden's Universe tables of `test_dbt_golden.py`, one early day's usual prices lowered. The counts differ on a later day; with nothing changed they are equal.
  - `test_no_step_writes_outside_data_rebuild` gains the four steps.
  - `tests_airflow/test_rebuild_report.py`: loads, its four commands exactly, their order, no timetable, made switched on.
- [ ] **Step 2: Run** (`$LOCK 900` for the dbt one), see them fail, implement, see them pass.
- [ ] **Step 3: Planted bugs,** `(q29 deals)` and `(q29 report)`: a day between two weeks lost; the rebuilt days left out of the mix; both sets counted from the stored; the days from the last rebuilt one on; a stored table copied over; each line of the report dropped; before and after swapped; the check of `compare.json` before the mix dropped; the job with a timetable; `report` before `deals`.
- [ ] **Step 4: Commit.**

### Task 8: The rehearsal, the docs and the whole-branch review (main session)

- [x] **Step 1: The rehearsal, with no AWS.** From a throwaway copy of the branch with a stand-in `aws` over the Mac's own files, through the page in the frames tool's headless Chrome, under `$LOCK 2100`: 25 and 26 November with Drain, then the report. Expected: both days green; Osher Ad's 2 store-type days the same; the other 16 each with a line, changed under Sales alone (0 not in both, 0 prices, 0 other), because the present code no longer reads the price of a deal that needs a second item ([two-sided-deals.md](two-sided-deals.md)); `weighed` named as only in today's tables, and nothing under the main checkout's `data/` or `site/` changed. Then the form left on "Unpause": one red run of the current day, stopped at `fetch`.
- [x] **Step 2: `docs/operations.md`.** "Develop": the coverage command, and one sentence that `tests_airflow` runs with `.venv-airflow`. A new section, "Reading past days again, with Airflow":
  - The install, the same line as CI's.
  - A checkout of its own, so that other work never changes `src/` in the middle of a range: a second worktree with links to the three environments and its own copy of `scripts/local.env`. Its `data/` starts empty. It stands at the deployed commit when the question is what a rebuild in AWS would write.
  - The form, step by step. **It opens on "Unpause": choose Drain.** Left as it opens, the job is switched on and a red run of today appears; switch the job off. Read the line "N runs will be triggered." before pressing Run Backfill. The dates are in the time zone shown at the foot of the page's left bar.
  - A new range within half a minute of the last one's end is refused ("There is already a running backfill"): wait and press again.
  - The three ways of running again; the report, pressed once the range's last column is finished, since days not begun are unknown to it; Ctrl+C, and that closing the lid still puts the Mac to sleep.
  - Where it writes, and that both folders may be deleted whole.
  - Updating Airflow, as the pinned file's header says.
- [x] **Step 3: The design.** Its status; the fixed folders of `sync.sh`; "Not yet tried" brought up to date.
- [x] **Step 4: `README.md`,** after the dbt section, with no figure not measured, and `docs/README.md`'s line:

  > ## Airflow, for reading past days again
  >
  > When the code that reads the price files is fixed, the days already stored stay as the old code read them. A small [Apache Airflow](https://airflow.apache.org) job ([dags/](dags/), design in [docs/rebuild-past-days.md](docs/rebuild-past-days.md)) reads a range of past days again on a laptop, with the code as it stands, and reports which prices, sales and deals came out different. Nothing in AWS changes.
  >
  > [the grid: a column a day, a row a step; light and dark]
  >
  > **Why the mornings do not use it.** They are a few timed runs in AWS that need no computer at home switched on, and an Airflow there would cost from about $28 a month to do the same. A loop in a script would do this job too. Airflow is here because running the same steps for many days, and only the failed ones again, is what it is made for.

- [ ] **Commit** (main session) after each of Steps 2 to 4. README's sentence on what its coverage figure covers gains the rebuild tool.
- [ ] **Step 5: The whole-branch review** by a fresh reviewer who has not seen the reasoning, on the branch's diff against main. Each finding is checked at its source; fixes, then a second look at the fixes. CI green on the head, the counts in `README.md` and `mutations.yml` set from it.

### Task 9: The first real use (owner)

The owner runs Steps 1 and 2; the main session does Steps 3 to 5. On the branch, before the merge, so that `fetch` is proved against AWS and the README's picture is a real one. The week is 19 to 25 December 2026, which meets the odd cases: Yochananof has no files on the 19th and the 20th, Osher Ad and Rami Levy publish no store list from the 21st, and Rami Levy's 21st was collected by hand.

- [ ] **Step 1 (owner's go): one day.** `sh scripts/airflow.sh`; on `rebuild_days`, Trigger, Backfill, 19 to 19 December, Drain. Expected: `fetch` green, its log naming 0 files at Yochananof; that read skipped; the rest green, `clear` too. A red `fetch` stops here: the new option's first contact with AWS is what this step is for.
- [ ] **Step 2 (owner's go): the week,** 19 to 25 December, "Missing Runs", Drain, the Mac plugged in, the lid open, Low Power Mode off. Expected: six more columns. Then Trigger on `rebuild_report`.
- [ ] **Step 3: What to read,** each into this plan's Deviations with its date:
  - each step's time, from the grid, and the week's from first to last;
  - in the report, how many store-type days came out the same, and the lines on store lists and files. A difference at Rami Levy before 24 December may be real: a kind of promotion was added to the reader that day. Every chain but Osher Ad is expected to show Sales changed, since the present code no longer reads the price of a deal that needs a second item;
  - "Not the same files or store list": expected none. Any line there is looked into before the tool is trusted;
  - the free disk before and after, `data/rebuild/`'s size, and the swap in use;
  - any step marked failed with nothing in its log: the 300-second silence of a Mac that slept.
- [ ] **Step 4: Is the Mac too slow?** The trial's five minutes a day, with downloads on top, puts a week at about an hour and a month at three to five. The Mac is too slow if a day takes over 20 minutes on average (a month is then over 10 hours, more than a night), if a step is marked failed for silence while the Mac was awake, or if the Mac cannot be used for other work meanwhile. Then the Windows laptop, as the design says. If the time is mostly `fetch`, the laptop would not help.
- [ ] **Step 5: The README's picture** from the week's own grid, light and dark, the measured time beside it. Then, each on the owner's go, the merge into main and the push.

## Where the design leaves room, this plan decides

1. The folders of `sync.sh`'s new options are fixed, not given.
2. "Products" counts the products of either table.
3. Two more lines in the report: days not finished, and days with no stored table.
4. The tests that need Airflow live in `tests_airflow/`, with pytest in Airflow's environment (2 of the 135 pins).
5. A read looks at `src/` before and after.
6. The first real use comes before the merge.
7. The rebuild has a checkout of its own: a default of the runbook, since a commit under `src/` in the middle of a range leaves the earlier days out of the report.
8. A column of another type stops the whole report, naming it; `clear` also deletes the promotions' texts.

The plan was reviewed on 29 December 2026 ("ready with changes") and its findings are in this text, but for one: five of Task 2's planted bugs were to leave the weekly list to save some minutes, and they stay, since the project plants a bug for every rule.

## Deviations

- 2026-12-29, before Task 1: the pre-flight scan (nine tasks, the plan edited after its review, the branch moved onto main cc5125d) found sixteen points; each is in the text above. The largest: the rehearsal's "18 of the 18 the same" was true of the old code only, since the reader changed the same day; `deals` was not told where each set of tables is, so both would have come out equal; `fetch` had no way to be given the run's kind, the clock or the free space.
- 2026-12-29, Task 3 (controller ruling, from its review): a day followed by any other word is refused with the usage line. As planned, `sync.sh 2026-12-22 --raw` ran the whole present use in silence.
- 2026-12-29, Task 4 (controller ruling): outside the two settings `store_type_deals` gives rows of 0 counts, not no rows, since it keeps every store-type day; the test asserts that, and Task 7 reads it for the week's days alone.
- 2026-12-29, Task 1 (from its review): `may_run` refuses a `now` with no time zone; `max_active_runs=1` does not limit a backfill, which follows the number in the form's own field, so the job's comment says so and the test is `test_it_is_made_paused_daily_in_utc_and_without_retries`; the planted-bug runner stops before anything runs unless `.venv-airflow`'s Python can import both Airflow and pytest, since with a half-made one every planted bug would have read as caught.
- 2026-12-29, Task 2 (controller rulings, from its review; each was in this plan's own script): the stop finds the running steps by the scheduler's process group, since from a scheduler that has died the walk down finds nothing, and its step ran on beside the next start's; a second start in the same folder is refused whatever its port; the page's server is given 10 seconds to stop, not 120; a step's processes are frozen as they are listed, so none starts another before the kill; `data/airflow` is this account's alone, since it holds the password; the port's check has a time limit.
- 2026-12-29, Task 5 (controller rulings, before and from its review): the second look of a read compares the id of `src/` alone, as the design's rule 6 says; the extraction's overflow goes to a folder of its own under `data/rebuild/tmp`, for each chain and day, removed after it; a program that cannot be started, a full disk, a folder with an odd name and a damaged note each end in one plain line, and `fetch` repairs a damaged note; git gets none of this process's `GIT_` settings; a read whose items table is not there at the end is refused; `clear` also deletes what a killed copy left.
- 2026-12-29, Task 6 (controller ruling): promotions that could not be read in the stored table alone are named in `compare.json` and the report. Rami Levy's stored 24 December is such a table, and its sales would have come back as if the code had changed them.
- 2026-12-29, Task 7 (controller rulings, from its build and review): dbt gets none of this process's `DBT_` settings, and `deals` refuses unless each set has a count for every chain-day it holds (with `DBT_EMPTY=1` dbt counted nothing, ended well, and the report said that no deal moved); `compare` writes down the file times of what it compared, and `deals` and `report` refuse on any other; the report is written whole or not at all; "Later days" became "Other days"; a line says why days before 21 November 2026 show no deals. Four more from the build, kept: the report's job runs one at a time and never again by itself; a chain with no files and no stored table is said to have none; days with no stored table count among those read; and the "Other days" line has a form for one day.

- 2026-12-29, Task 8: the rehearsal came out as Step 1 expects, with two more trials than it asks for (a day with no files, and the changed products looked at one by one: all 2,019 for the one reason). The README's section goes in without its picture, which Task 9 takes from the real week. The report's `deals` took 52 seconds for 33 days, about 10 seconds a week, so a range that starts early in November should take about a minute and a half (an estimate).
- 2026-12-29, Task 8, Step 5 (the whole-branch review: "with fixes", nothing critical): the copies of `sync.sh`'s two options print errors alone, or a line for each file would bury what matters in the log of `fetch` (`--no-progress` came first and left those lines: found on the second look); the job's first day is held by a test; the runbook asks for a commit that holds the tool, which the deployed one does not yet; the weekly planted-bug run has five shares, since four would have come close to 120 minutes each. The reviewer argues against decision 8 (a new field inside the promotions stops every comparison): put to the owner.
- 2026-12-30, Task 9, Steps 1 to 5: the first real day and week went as Step 1 and Step 2 expect but for one stop: the AWS sign-in ran out between the 20th and the 21st, and the five days left failed at `fetch`; after a new sign-in "Missing and Errored Runs" ran them, all green. The runbook had asked only that the sign-in work, not that it last; it now asks for a new one before a range. Minutes a day, 19 to 25 December: 8.6, 4.6, 6.0, 9.1, 10.6, 9.4, 9.8. "Not the same files or store list": none. Not too slow by Step 4's measure (20 minutes a day). Free disk 7.9 GB before, 3.6 at the lowest seen, with 9.7 GB of swap in use, a browser open beside it. The grid showed the new run only after a refresh, and all seven days only in a wider panel: both now in the runbook. Every changed product was looked at, as in the rehearsal: one reason, and Rami Levy's 24 December.

## Questions for the owner

One, and it does not block the build.

1. **The first real week before or after the merge?** Before: the README's picture and time are real from its first day on main, and `fetch`, which has never met AWS, is proved first. After: main gets the tool a day sooner, with the rehearsal's picture. Recommended: before.
