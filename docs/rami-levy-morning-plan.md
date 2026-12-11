# Rami Levy's morning (q84) Implementation Plan

Grade: production. The collector is live, and every file it stores is locked for ten years.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rami Levy's morning runs take only its store list and full files, in four main runs (06:33, 07:33, 08:48, 10:33 Israel time) and the 09:33 retry. On a morning as slow as 8 December 2026's, every full file and the store list are stored before the 11:48 check, with no run started by hand and no email.

**Architecture:** Configuration only. One record in `src/collector/chains.py` gains `kinds=("Stores", "PriceFull", "PromoFull")`, as Shufersal's has had since 2026-11-01. `template.yaml` gains three copies of `MainRamiLevy` at new times. The run loop, the NCR adapter, the HTTP client and the check keep their code. The handler already defaults an event with no kinds to the chain's (`src/collector/handler.py:150`) and hands the check each chain's kinds (`:191`). The run loop already refuses kinds outside them before reading anything (`src/collector/run.py:117-120`). Tests pin the new configuration. A replay drives the real handler, run loop and NCR adapter through a slow morning against a stand-in portal and clock, then runs the check.

**Tech Stack:** Python 3.13 standard library; pytest and pytest-cov; cfn-lint (pinned in `requirements-dev.txt`); `scripts/mutation_check.py`. No new dependency.

**Spec:** docs/rami-levy-morning.md

## How this plan runs

- **Before Task 1** (the controller):
  1. Read the kilogram change's first morning, as the design's status line requires.
  2. On main in the main checkout, commit this plan as `docs/rami-levy-morning-plan.md`, with its line in `docs/README.md`'s list of build plans (`docs/README.md:25`) and the design's status line naming it (`git status`, then `git add docs/rami-levy-morning-plan.md docs/README.md docs/rami-levy-morning.md && git commit -m "Rami Levy's morning (q84), the plan"`).
  3. Run `git worktree add ../il-grocery-prices-q84 -b q84-rami-levy-morning main`, and in the worktree `ln -s ../il-grocery-prices/.venv-dbt .venv-dbt`.
  4. Write the baseline in Deviations: the staleness check (read for this plan at 6528ada: `4326 none stale`) and CI's run on the branch's first push.
- **One worktree, one task at a time.** Every task edits `scripts/mutation_check.py`, so no two tasks run side by side. The plan runs by superpowers:subagent-driven-development: a fresh implementer for each task, a fresh review of each task, and the whole-branch review at the end (Task 7).
- **The full suite never runs on this Mac.** After each task's commit the controller pushes the feature branch (allowed without asking; never main) and reads CI's run on that commit. A task's review closes on that run being green, with its run id in Deviations. Subagents never push, never run `gh` and never touch AWS.
- **Markdown files are the controller's to write**, because the harness refuses a subagent's write to a `.md` file. A step that changes a `.md` file gives the exact edits in the implementer's reply and stops. The controller writes them; the implementer then runs the task's checks and commits.
- **Deviations has one writer,** the controller. A step that says "for Deviations" means: put it in the reply.
- **Merge, the push to main, the deploy and every AWS step** are on the owner's go ("Rollout", below).

## Global Constraints

- **The grade binds every task:** test-first, a planted bug for every rule, a fresh review of each task and of the whole branch, CI's full suite green on every commit.
- **Configuration only (design, Goals).** At the close, `git diff main -- src/collector/run.py src/collector/sources src/collector/http.py src/collector/check.py src/collector/pages.py` prints nothing.
- **Politeness unchanged (design, section 6):** one request at a time per chain, the half-second pause (`src/collector/http.py:99`, `pause: float = 0.5`), the same User-Agent and web form, and the portal's order inside a run. A slow portal gets more of the morning, never more pressure.
- **Ruling R30.** Every start on `url.publishedprices.co.il` is at least 15 minutes from its neighbours; the design's times keep at least 30.
- **A block still stops the chain.** A latched chain's later runs end before their first request (`src/collector/run.py:122-124`).
- **Commits:** one per task (fix rounds add their own). Each message names q84 and states only measured figures. Before each commit, run `git status` and stage the task's files and every file the message names.
- **`PY`** is `../il-grocery-prices/.venv/bin/python` (the main checkout's). pytest's `pythonpath` (`src`, `tests`) tests the worktree's code. Commands run from the worktree's root.
- **`$LOCK`** stands for the heavy-run lock command written out in full, `python3 <the lock script's path>`, as each brief gives it. Never use a shell variable holding it: zsh does not split one into words. A planted-bug run goes through `$LOCK <limit s> <command...>`, with the limit at most 1,800 s, one at a time across all worktrees. Focused test files need no lock.
- **pytest already runs with `-q`** (pyproject): never add `-q`. Read the exit code (0: all passed) and the summary line.
- **Every datetime is time-zone aware.** Test data never reads the clock: fixed days and times in `ZoneInfo("Asia/Jerusalem")` or UTC, and `gzip.compress(..., mtime=0)` for any body built in a test.
- **Fixtures keep the portal's real structure.** Listing entries are built with `tests/test_ncr.py`'s `entry(name)` (the recorded listing's shape, `tests/test_ncr.py:109-111`). File bodies come from `tests/fixtures/ncr/`. Names, sizes and store numbers are synthetic. No `sig=` values, cookies or tokens.
- **Docs** (this plan included) are in plain words with no "we". Public docs carry no pointer to the owner's private notes, no email address and no site address.
- **Planted bugs:**
  - Each new rule's entry in `scripts/mutation_check.py` is `"<the design's words> (q84 <part>)": (TARGET, old_text, new_text)`, added in the task that adds the rule, at the end of `MUTATIONS`.
  - New targets and shared texts go right before `MUTATIONS = {` (`scripts/mutation_check.py:773`), under `# Rami Levy's morning (q84: docs/rami-levy-morning.md)`.
  - Each break leaves its file importable; only pytest's exit 1 counts as caught.
  - An older entry whose text no longer occurs exactly once keeps its name and its break, is re-pointed, and is named in the commit message.
  - A test a task adds gets a planted bug, or the task names the existing planted bug that breaks it, and runs it.
- **Running planted bugs** (the runner selects every entry whose name contains a given string: `scripts/mutation_check.py:6626`), always from a Python driver, never a shell array:
  - By names: `$LOCK 1800 $PY -I -c "import subprocess, sys; sys.exit(subprocess.run([sys.executable, 'scripts/mutation_check.py', '<name part>', '<name part>']).returncode)"`. No name part may contain a quote mark.
  - By the file a bug breaks: `$LOCK 1800 $PY -I -c "import importlib.util as u, subprocess, sys; s = u.spec_from_file_location('m', 'scripts/mutation_check.py'); m = u.module_from_spec(s); s.loader.exec_module(m); names = [n for n, ((f, _), _, _) in m.MUTATIONS.items() if f in ('<file>',)]; sys.exit(subprocess.run([sys.executable, 'scripts/mutation_check.py', *names]).returncode)"`.
  - Expected: every one CAUGHT, exit 0.
  - The check edits files in place, so nothing else runs from the worktree meanwhile. A run the harness stops leaves its break in the file: `git diff`, and restore before anything else runs.
- **The staleness check** (reads only): `$PY -I -c "import importlib.util as u; s = u.spec_from_file_location('m', 'scripts/mutation_check.py'); m = u.module_from_spec(s); s.loader.exec_module(m); bad = [n for n, ((f, _), old, _) in m.MUTATIONS.items() if (m.ROOT / f).read_text().count(old) != 1]; print(len(m.MUTATIONS), bad or 'none stale', m.duplicate_names(open('scripts/mutation_check.py').read()) or 'no duplicates')"`.
- **Models:** implementers and task reviews on the newest Opus (`opus`). The whole-branch review runs on Fable (`fable`), or on the newest Opus while Fable is at its usage limit, the report naming the swap. A task still open after fix round 3 escalates to Fable.
- **Any rule here may be argued.** An implementer or reviewer who feels strongly that a rule is wrong names it, says why and what it would do instead, and keeps following it until the controller decides.

## Review Focus

1. **Slower than the design holds.** At twice 8 December's slowness the morning falls short. The check must send one email naming the retry's time stop, never stay silent. Test: Task 4, `test_a_morning_twice_as_slow_sends_one_email_naming_the_retrys_time_stop`.
2. **A block in the first run.** The chain is latched at 06:33. The four later runs must make no request at all, and the check must raise the chain's stopped alert. Test: Task 4, `test_a_block_in_the_first_run_ends_the_mornings_requests`.
3. **A deploy during a morning.** A retry run on the old code (five kinds) that ended clean, judged by the new check (three), must send nothing; one that stopped on time is not excused by a three-kind run, and sends one email (the whole-branch review; hence R2's hour). The reverse, a three-kind retry judged by the old check, is the one false email the rollback window avoids. Tests: Task 3, `test_a_five_kind_retry_judged_by_the_three_kind_check_sends_nothing` and `test_a_three_kind_retry_judged_by_the_five_kind_check_names_price_and_promo`; and, from the review, `test_a_stopped_five_kind_retry_is_not_excused_by_a_three_kind_run`.
4. **The morning's update files left to the polls.** The 12:20 poll stops on time with names unreached, and the 14:20 poll stores them. The next morning's check must send nothing. Test: Task 3, `test_the_mornings_update_files_left_to_the_polls_send_nothing_the_next_morning`.
5. **A normal morning.** The 06:33 run ends clean, the four later runs store nothing new, five manifests are written, and no email goes. Test: Task 4, `test_a_normal_morning_is_collected_by_the_0633_run_and_sends_nothing`.

## Where the design leaves room, this plan decides

The owner can overturn any of these. The design's section 11 leaves four things to the builder: the three events' names, the replay's fixtures, the wording of ruling R41 and of the comments, and how the hand-run test counts Rami Levy's repeated event. This plan leaves those four to the implementer within the bounds below.

- **The three events' names** are the builder's, in keeping with Shufersal's (`MainShufersalPricesAgain`, `MainShufersalPromosAgain`). The same three names appear in `tests/test_template.py`'s `SCHEDULES`, the runbook's Deploy step 3 and the commit message.
- **Rami Levy's record**, pinned so every planted bug's text stays unique (checked for this plan in memory against main 6528ada: only the three entries Task 1 and Task 2 re-point go stale):
  ```python
      Chain("ramilevy", "Rami Levy", "ncr", NCR_URL, username="RamiLevi", kinds=("Stores", "PriceFull", "PromoFull"),
            polled=("Price", "Promo")),
  ```
  Its first line is 115 characters. Shufersal's wrapped `\n          kinds=(...)),` text stays the only one of its kind, so "Shufersal collects every kind" and "Shufersal polled before its schedules (q23 template)" need no re-point.
- **Planted-bug names:** the design's words plus `(q84 <part>)`, so `'q84'` selects them all. Nine are new (two chains, four template, one check, two replay); three are re-pointed. The count goes from 4,326 to 4,335 if nothing else lands on main first.
- **One planted bug beyond the design's table:** "a retry held to exactly the chain's kinds (q84 check)". The design says no new check bug, because the check's code does not change. But the test behind section 8's "a five-kind retry that ended clean covers three" (a five-kind retry judged by three) is otherwise broken by no planted bug. This entry plants a break in the check (`src/collector/check.py`) for the mutation run only; the check's code itself stays unchanged.
- **The replay** lives in a new file, `tests/test_rami_levy_morning.py`.
  - It drives `collector.handler.run` for each of Rami Levy's morning events in timetable order. The events are read from `tests/test_template.py`'s `SCHEDULES`, so the replay runs exactly what the schedule pins: five runs, the 10:33 one included (the design's "four runs" was written before call 3 was taken).
  - It then calls `collector.check.check_day(store, ["ramilevy"], DAY, kinds={"ramilevy": CHAINS["ramilevy"].kinds})`, as the handler does (`src/collector/handler.py:191`) but for Rami Levy alone. The handler's own check would judge the four other chains too, and they have no runs here.
- **The replay's clock.** A shared `Countdown` (`tests/test_handler.py:90-97`) is reset to 900 s before each run.
  - The listing's request costs 30 s, for the login and the listing (design, section 3).
  - A download costs `a + b × MB`, where MB is the size the test declares for the name. Speeds: November's 0.65 s and 1.0 s a MB; 8 December's 2.7 s and 10 s a MB (design, section 3).
  - Http's pause costs nothing, since the fitted seconds include it.
- **The replay's directory:** the 7 December shape (design, section 3) served in name order (the portal's A to Z, design "Why", 1):
  - 173 `PriceFull` (124 MB in all), 175 `PromoFull` (47 MB) and one `Stores` (39 KB);
  - about 280 `Price` (about 25 MB) and 130 `Promo` update files, the 410 update files the morning's runs took on 7 December (design, section 5);
  - each file's size, store numbers and times are the builder's.
- **The check's cases (Task 3)** are tests of unchanged code, so they pass on their first run. A failure there means section 4 of the design is wrong: stop and take it to the owner. Each case names the existing planted bug that breaks it.
- **The runbook's shrunk "A slow morning at Rami Levy"** (design, section 10) names the stretches clear of the host after the change, from the timetable after Task 2:
  - 10:48 to 11:03: 15 minutes after the 10:33 run starts, and 15 minutes before Osher Ad's 11:18 retry;
  - 11:33 to 11:48: after that retry and before the 11:48 check, the last stretch whose run ends before the 12:03 extractions;
  - 13:05 to 14:05, for the archive only, as today.
  The section points at Deploy step 6's command; it does not repeat it, so "a manual collecting run started synchronously" still finds its text once.
- **The deploy's hour** (Rollout, R2): finished before 06:30 Israel time, or started after the 11:48 check has written its record, better after the day's site run (12:33); and never while a run started by hand is in progress. The design's first wording, "at any hour" (since replaced), did not meet two things. A hand run started at 10:25, as on 10 December, would share the host with the new 10:33 schedule (ruling R30). And on a slow or failing morning, a deploy between the morning's first run and the check can send an email where nothing was lost (the whole-branch review; R2 says how).

## Words this plan adds

- The runbook's timetable rows (`docs/operations.md`): "Rami Levy, store list and full files" for 06:33, and "Rami Levy, store list and full files, carrying on" for 07:33, 08:48 and 10:33 (Shufersal's rows say "carrying on" the same way, `docs/operations.md:15` and `:18`).

## File Structure

| File | Responsibility |
|---|---|
| `src/collector/chains.py` | Rami Levy's `kinds` (design, section 1); the comment above `CHAINS` |
| `src/collector/handler.py` | its docstring's "Shufersal's three, the others' five" (`:12`) |
| `template.yaml` | three events copying `MainRamiLevy` (`:171-179`) at 07:33, 08:48 and 10:33; the comment above `Events` (`:146-160`) |
| `tests/test_chains.py`, `tests/test_handler.py`, `tests/test_run.py`, `tests/test_template.py`, `tests/test_check.py` | the rules of sections 1, 2 and 4 |
| `tests/test_rami_levy_morning.py` (new) | the replay (sections 3 and 9) |
| `scripts/mutation_check.py` | nine planted bugs, three re-pointed |
| docs (the controller's): `docs/operations.md`, `docs/collector.md`, `docs/update-files.md`, `docs/portals.md`, `docs/collector-plan.md`, `README.md`, `docs/README.md`, `docs/rami-levy-morning.md`'s status, `.github/workflows/mutations.yml`'s estimate comment, this plan's Deviations | section 10 |

---

### Task 1: Rami Levy's morning kinds (design, section 1)

**Files:**
- Modify: `src/collector/chains.py:51` (Rami Levy's record) and `:38-47` (the comment above `CHAINS`, which speaks of Shufersal alone). The `Chain` docstring (`:18-24`) says nothing of Shufersal and stays.
- Modify: `src/collector/handler.py:12`, the docstring, to read "(Shufersal's and Rami Levy's three, the others' five)".
- Modify (tests):
  - `tests/test_chains.py:57-64`;
  - `tests/test_handler.py:175-190` and `:202-205`;
  - `tests/test_run.py`, a new test after `:833-839`;
  - `tests/test_template.py:396-410` (line 410) and `:564-592` (line 586).
- Modify: `scripts/mutation_check.py`: re-point `:880`; two new entries.

**Interfaces:**
- Produces: `CHAINS["ramilevy"].kinds == ("Stores", "PriceFull", "PromoFull")`; `CHAINS["ramilevy"].polled == ("Price", "Promo")`, unchanged. The record's text is pinned under "Where the design leaves room".

- [ ] **Step 1: Write the failing tests.**
  ```python
  # tests/test_chains.py: replaces test_shufersal_collects_its_store_list_and_full_files_and_the_others_every_kind;
  # the docstring adds Rami Levy's reason (docs/rami-levy-morning.md, "Why").
  def test_shufersal_and_rami_levy_collect_their_store_lists_and_full_files_and_the_others_every_kind():
      assert {slug: c.kinds for slug, c in CHAINS.items()} == {
          "shufersal": ("Stores", "PriceFull", "PromoFull"), "ramilevy": ("Stores", "PriceFull", "PromoFull"),
          "osherad": KINDS, "carrefour": KINDS, "yochananof": KINDS}
      assert CHAINS["ramilevy"].polled == ("Price", "Promo")

  # tests/test_handler.py: test_main_runs_the_chain_with_every_kind_by_default moves to Osher Ad, a chain that keeps
  # five kinds: run(CFG, {"mode": "main", "chain": "osherad"}, ...); call["chain"] is CHAINS["osherad"];
  # call["source"].username == "osherad"; call["http"] is deps.https["osherad"][0]; call["kinds"] == KINDS; the rest as it is.
  @pytest.mark.parametrize("chain, mode", [("shufersal", "main"), ("ramilevy", "main"), ("ramilevy", "retry")])
  def test_a_run_without_kinds_takes_the_kinds_its_chain_collects(collect, chain, mode):
      run(CFG, {"mode": mode, "chain": chain}, make_deps(), NOW)
      [call] = collect.calls
      assert call["kinds"] == ("Stores", "PriceFull", "PromoFull")     # a literal, not CHAINS[...].kinds

  # tests/test_run.py: CHAINS["ramilevy"] itself, through the collect helper (tests/test_run.py:174), as
  # test_a_poll_asks_only_for_the_kinds_its_chain_polls does (:1227).
  @pytest.mark.parametrize("mode, kinds, taken", [
      ("main", ("Price",), False), ("retry", ("Promo",), False),
      ("main", ("Stores", "PriceFull", "PromoFull", "Price", "Promo"), False),
      ("main", ("Stores", "PriceFull", "PromoFull"), True), ("retry", ("PriceFull",), True),
      ("poll", ("Price", "Promo"), True), ("poll", ("PriceFull",), False)])
  def test_rami_levy_collects_its_store_list_and_full_files_and_polls_its_update_files(mode, kinds, taken):
      # refused: ValueError matching r"kinds must be some of \('Stores', 'PriceFull', 'PromoFull'\), the kinds ramilevy collects"
      #          (a poll's: r"kinds must be some of \('Price', 'Promo'\), the kinds ramilevy polls");
      #          source.listing_calls == [] and nothing stored
      # taken:   source.listing_calls == [(HTTP, kinds)] and the manifest's kinds == list(kinds)
  ```
  In `tests/test_template.py`, both event tests (`:410` and `:586`) read a main or retry event with no kinds as its chain's kinds, not all five:
  ```python
              chain = CHAINS[event["chain"]]
              assert set(event.get("kinds", chain.kinds)) <= set(chain.kinds), name   # `event` in the docs test
  ```
- [ ] **Step 2: Run them:** `$PY -m pytest -p no:cacheprovider tests/test_chains.py tests/test_handler.py tests/test_run.py tests/test_template.py`. Expected: exit 1. The kinds table fails (`"ramilevy": KINDS`); the Rami Levy handler cases fail (`KINDS != ("Stores", ...)`); the refused run cases fail (DID NOT RAISE). The template edits pass both before and after the change.
- [ ] **Step 3: The change.**
  - Rami Levy's record as pinned under "Where the design leaves room".
  - The comment above `CHAINS` says Rami Levy's morning runs collect its store list and full files too, since its portal slowed in the morning (docs/rami-levy-morning.md), its update files left to its polls. The wording is the builder's.
  - The handler's docstring as listed under Files.
- [ ] **Step 4: Run the same four files.** Expected: exit 0.
- [ ] **Step 5: Planted bugs.**
  ```python
      "Rami Levy collects every kind (q84 chains)": (
          CHAINS, 'username="RamiLevi", kinds=("Stores", "PriceFull", "PromoFull"),', 'username="RamiLevi",'),
      "Rami Levy's morning without its store list (q84 chains)": (
          CHAINS, 'username="RamiLevi", kinds=("Stores", "PriceFull", "PromoFull"),',
          'username="RamiLevi", kinds=("PriceFull", "PromoFull"),'),
  ```
  Re-point "a quick chain that does not poll (q23 chains)" (`scripts/mutation_check.py:880`), keeping the same break, to `'"PromoFull"),\n          polled=("Price", "Promo")),'` → `'"PromoFull")),'`.

  Then run:
  - the staleness check (expected `4328 none stale no duplicates`);
  - by file, every entry on `src/collector/chains.py` (31 at 6528ada, 33 now);
  - by names: `'default kinds'` (`:1524-1525`, which the new handler cases now catch too), `'kinds the chain does not collect accepted'` (`:1152`) and `'a main or retry run held to the polled kinds'` (`:1214`).

  Expected: every one CAUGHT, exit 0.
- [ ] **Step 6: Commit** `src/collector/chains.py src/collector/handler.py tests/test_chains.py tests/test_handler.py tests/test_run.py tests/test_template.py scripts/mutation_check.py`. The message names q84, the rule, the two new planted bugs and the re-pointed one. The controller pushes the branch; CI's run id goes to Deviations.

### Task 2: Three more main runs (design, section 2)

**Files:**
- Modify: `template.yaml`: three events, each a copy of `MainRamiLevy` (`:171-179`) with `"cron(33 7 * * ? *)"`, `"cron(48 8 * * ? *)"` and `"cron(33 10 * * ? *)"`. The same `Input` (`'{"mode": "main", "chain": "ramilevy"}'`), `State: !Ref ScheduleState`, `FlexibleTimeWindow: {Mode: "OFF"}` and `RetryPolicy: {MaximumRetryAttempts: 0}`. The comment above `Events` (`:146-160`) gains the design's two sentences: Rami Levy's morning runs take the store list and the full files, and it has four main runs because a slow morning needs the time. The wording is the builder's.
- Modify (tests): `tests/test_template.py`:
  - `:34-45`, the comment above `SCHEDULES` ("The four other chains fetch all five kinds in one run" becomes Rami Levy's four runs of three kinds, and the other three chains' one run of five);
  - `:46-91`, `SCHEDULES`;
  - `:413-427`, the runs-per-chain test;
  - `:595-600`, the hand-run test.
- Modify (the controller): `docs/operations.md`, the three timetable rows. `test_the_docs_timetable_is_the_schedules` (`tests/test_template.py:612-621`) requires a row for every main event, so they land in this commit.
- Modify: `scripts/mutation_check.py`: re-point `:1702` and `:1719-1720`; four new entries.

**Interfaces:**
- Consumes: Task 1's `CHAINS["ramilevy"].kinds`.
- Produces: `tests/test_template.SCHEDULES` holds five Rami Levy morning events (main at 06:33, 07:33, 08:48 and 10:33; retry at 09:33). Task 4 reads them from there.

- [ ] **Step 1: Write the failing tests.**
  ```python
  # tests/test_template.py, SCHEDULES gains (names the builder's):
      "<the 07:33 event>": ("07:33", {"mode": "main", "chain": "ramilevy"}),
      "<the 08:48 event>": ("08:48", {"mode": "main", "chain": "ramilevy"}),
      "<the 10:33 event>": ("10:33", {"mode": "main", "chain": "ramilevy"}),

  # beside SHUFERSAL_RUNS (:93-94): each chain's morning runs by mode, None meaning "no kinds: the chain's"
  MORNING_RUNS = {"main": {"shufersal": SHUFERSAL_RUNS["main"], "ramilevy": [None] * 4,
                           "osherad": [None], "carrefour": [None], "yochananof": [None]},
                  "retry": {"shufersal": SHUFERSAL_RUNS["retry"], "ramilevy": [None],
                            "osherad": [None], "carrefour": [None], "yochananof": [None]}}

  @pytest.mark.parametrize("mode", ["main", "retry"])
  def test_each_chain_has_runs_of_each_mode_over_the_kinds_it_collects(schedules, mode):
      # per chain, its runs' kinds (event.get("kinds")) are MORNING_RUNS[mode][slug] in any order, and their union,
      # None read as the chain's kinds, is set(CHAINS[slug].kinds). The docstring says Rami Levy runs four times with no kinds.
  ```
  `test_the_doc_runs_each_main_invocation_by_hand` changes so that the runbook may show Rami Levy's main event once while the schedule holds it four times. Shufersal's pairs stay as they are. How it counts is the builder's (design, section 11).
- [ ] **Step 2: Run** `$PY -m pytest -p no:cacheprovider tests/test_template.py`. Expected: exit 1, from `test_schedules_are_rulings_r7_and_r30` (three schedules missing) and the runs-per-chain test (`[None]` against `[None] * 4`).
- [ ] **Step 3: The change** in `template.yaml` as listed under Files. The controller adds three rows to "What runs when" (`docs/operations.md:10-21`), each matching `^\| HH:MM \| <words> \| \`<event>\` \|$`:
  `| 07:33 | Rami Levy, store list and full files, carrying on | \`{"mode": "main", "chain": "ramilevy"}\` |`, and the same for 08:48 and 10:33. The 10:33 row goes after the "09:30 to 11:18" retries row.
- [ ] **Step 4: Run** `tests/test_template.py` (exit 0) and `../il-grocery-prices/.venv/bin/cfn-lint --regions il-central-1 -- template.yaml` (exit 0, as CI runs it).

  Already checked for this plan against the new times:
  - the NCR starts 06:33, 07:03, 07:33, 08:18, 08:48, 09:33, 10:03, 10:33 and 11:18 are each at least 30 minutes apart (`test_one_portal_host_never_serves_two_runs_at_once`, `:454-466`);
  - no start minute is shared (07:30 is Shufersal's, 07:33 Rami Levy's);
  - the latest main or retry start is still Osher Ad's 11:18, so the 11:48 check holds;
  - the retry's first main run of its kinds is still 06:33.
- [ ] **Step 5: Planted bugs.** Before `MUTATIONS = {`:
  ```python
  _RL_0848 = '"cron(48 8 * * ? *)"\n            ScheduleExpressionTimezone: Asia/Jerusalem\n            Input: \'{"mode": "main", "chain": "ramilevy"}\''
  ```
  At the end of `MUTATIONS`:
  ```python
      "Rami Levy's second run moved to 07:10 (q84 template)": (ONE_HOST_AT_A_TIME, '"cron(33 7 * * ? *)"', '"cron(10 7 * * ? *)"'),
      "Rami Levy's 10:33 run moved to 10:10 (q84 template)": (ONE_HOST_AT_A_TIME, '"cron(33 10 * * ? *)"', '"cron(10 10 * * ? *)"'),
      "Rami Levy's third run narrowed to one kind (q84 template)": (
          R7_TABLE, _RL_0848, _RL_0848.replace('"ramilevy"}', '"ramilevy", "kinds": ["PriceFull"]}')),
      "Rami Levy's third run a retry (q84 template)": (ALL_KINDS, _RL_0848, _RL_0848.replace('"mode": "main"', '"mode": "retry"')),
  ```
  Both moved runs land 7 minutes after one of Yochananof's runs (07:03 and its 10:03 retry); the R7 table also catches them.

  Re-point, each with the same break:
  - "another chain narrowed to some kinds" (`:1702`, now Rami Levy's `Input` occurs four times) to Osher Ad's main `Input`: `Input: '{"mode": "main", "chain": "osherad"}'` → `Input: '{"mode": "main", "chain": "osherad", "kinds": ["PriceFull"]}'`;
  - "a morning run on the poll switch (q23 template)" (`:1719-1720`) to Carrefour's main `Input` and its `State: !Ref ScheduleState` line.

  Then run:
  - the staleness check (expected `4332 none stale no duplicates`);
  - by file, every entry on `template.yaml` and `docs/operations.md` (155 and 23 at 6528ada, 159 and 23 now), in two halves of the list, each under its own `$LOCK 1800`.

  Expected: every one CAUGHT, exit 0.
- [ ] **Step 6: Commit** `template.yaml tests/test_template.py docs/operations.md scripts/mutation_check.py`. The message names q84, the three events and their times, the four new planted bugs and the two re-pointed. Push; CI's run id goes to Deviations.

### Task 3: The check on the new shape (design, section 4)

**Files:**
- Modify (tests): `tests/test_check.py`, a new section `# ---- Rami Levy's morning: three kinds, four main runs (q84) ----`, using the file's helpers:
  - `manifest()`, `stored()` and `STOPPED` (`:558`);
  - `ncr()`, `poll_manifest()`, `update_check()`, `ramilevy_section()` and `CHECK_DAY` (`:1270-1300`, `:1452-1465`).
- Modify: `scripts/mutation_check.py`: one new entry.

**Interfaces:**
- Consumes: nothing from Tasks 1 and 2. Every case passes `kinds={"ramilevy": RAMI_LEVY}` with `RAMI_LEVY = ("Stores", "PriceFull", "PromoFull")`, a literal, so a planted bug on `chains.py` never touches these tests.

- [ ] **Step 1: Write the tests.** Run ids are UTC and in timetable order (`043300Z-main-…`, `053300Z-main-…`, `064800Z-main-…`, `073300Z-retry-…`, `083300Z-main-…`). Every name a case lists is stored unless the case says otherwise.
  ```python
  def test_three_stopped_main_runs_and_a_clean_retry_send_nothing():
      # three mains error=STOPPED, the retry and the 10:33 main clean
      assert alerts == [] and (s["manifests"], s["failed"], s["short_of_time"]) == (5, None, [])
  def test_a_stopped_retry_with_no_clean_run_after_it_sends_failed():
      # all five stopped, nothing missing
      assert alerts == [Alert("ramilevy", "failed", f"ramilevy: the day's runs fell short: retry run {RETRY} "
                                                    "(Stores, PriceFull, PromoFull) ended with: stopped: under 90 s left.")]
  def test_a_stopped_retry_made_good_by_the_1033_run_is_excused_and_recorded():
      # the 10:33 main clean and listing every name the retry listed (ruling R36)
      assert alerts == [] and s["short_of_time"] == [f"{RETRY} (Stores, PriceFull, PromoFull)"] and s["failed"] is None
  def test_a_five_kind_retry_judged_by_the_three_kind_check_sends_nothing():
      # a deploy during the morning: the 06:33 main and 09:33 retry with KINDS, the retry clean
      assert alerts == []
  def test_a_three_kind_retry_judged_by_the_five_kind_check_names_price_and_promo():
      # why a rollback waits until 11:48: kinds={"ramilevy": KINDS}
      assert alerts == [Alert("ramilevy", "failed", "ramilevy: the day's runs fell short: no retry run covered Price, Promo.")]
  def test_the_mornings_update_files_left_to_the_polls_send_nothing_the_next_morning():
      # DAY: the five morning manifests list no Price or Promo name; the 12:20 poll (102000Z) stops on time with
      # not_attempted=[N1, N2]; the 14:20 poll (122000Z) stores N1 and N2. update_check(store) on CHECK_DAY:
      assert alerts == [] and ramilevy_section(record)["not_tried"] == {"Price": [], "Promo": []}
      assert ramilevy_section(record)["missing"] == []
  ```
- [ ] **Step 2: Run** `$PY -m pytest -p no:cacheprovider tests/test_check.py`. Expected: exit 0 on the first run, since the check's code is unchanged. A failure means section 4 of the design is wrong: stop and take the case to the owner.
- [ ] **Step 3: Planted bugs.** Each case is broken by an existing entry:

  | Case | Existing planted bug that breaks it |
  |---|---|
  | three stopped mains | "main runs stand in for the retry (R4)" (`:1356`) |
  | a stopped retry with no clean run after it | "retry error not alerted (R4)" (`:1358`) |
  | the excused retry | "an excused retry still a failed run (R36)" and "an excused retry not in the record (R36)" (`:1407-1408`) |
  | the three-kind retry judged by five kinds | "retry manifest not required" (`:1355`) |
  | the update files left to the polls | "a stored name counted as never tried (q26 update day)" (`:1450`) |

  The new entry, for the mid-morning deploy:
  ```python
      "a retry held to exactly the chain's kinds (q84 check)": (
          CHECK, "    uncovered = [kind for kind in kinds if kind not in covered]\n",
          "    uncovered = [kind for kind in kinds if kind not in covered] + sorted(covered - set(kinds))\n"),
  ```
  Then run:
  - the staleness check (expected `4333 none stale no duplicates`);
  - by names: `'q84 check'`, `'main runs stand in for the retry'`, `'retry error not alerted'`, `'an excused retry'`, `'retry manifest not required'`, `'a stored name counted as never tried'`.

  Expected: every one CAUGHT, exit 0.
- [ ] **Step 4: Commit** `tests/test_check.py scripts/mutation_check.py`. Push; CI's run id goes to Deviations.

### Task 4: A morning replayed (design, sections 3 and 9)

**Files:**
- Create: `tests/test_rami_levy_morning.py`. Its module docstring says, as `tests/test_replay.py:1-15` does, that the morning is synthetic, shaped like 7 December's, at the design's fitted speeds, and that every count asserted is expected, not measured.
- Modify: `scripts/mutation_check.py`: two targets, two entries.

**Interfaces:**
- Consumes:
  - `tests.test_template.SCHEDULES` (Task 2);
  - `CHAINS["ramilevy"]` (Task 1);
  - `collector.handler.run`, `collector.handler.Deps` (`src/collector/handler.py:107-117`);
  - `collector.check.check_day`; `collector.run.OUT_OF_TIME`, `STOPPED_EARLIER` (`src/collector/run.py:76-77`);
  - `collector.http.Http`, `build_opener`; `collector.store.MemoryStore`;
  - from `tests/test_ncr.py`: `UA`, `BASE`, `LOGIN_PAGE`, `LOGIN`, `FILE_PAGE`, `LISTING`, `SESSION_ONE`, `SESSION_TWO`, `Portal`, `served`, `redirect`, `login_html`, `file_html`, `directory`, `entry`, `reply` (`:27-162`);
  - from `tests/test_handler.py`: `CFG`, `SHA`, `Countdown`, `Recorder` (`:48-97`).
- Produces (inside the file):
  ```python
  DAY = date(2026, 12, 8)
  ISRAEL = ZoneInfo("Asia/Jerusalem")
  MORNING = sorted((clock, event) for clock, event in SCHEDULES.values()
                   if event.get("chain") == "ramilevy" and event["mode"] in ("main", "retry"))
  NOVEMBER, DEC_8 = (0.65, 1.0), (2.7, 10.0)      # seconds a file, seconds a MB (design, section 3)
  LOGIN_AND_LISTING = 30.0                         # seconds, charged on the listing's request
  class PacedPortal(Portal):                       # charges the shared Countdown before answering each request
      def __init__(self, routes, countdown: Countdown, cost: Callable[[str, str], float], limit: int): ...
  @dataclass
  class Morning:
      store: MemoryStore
      runs: list[dict]          # handler.run's summaries, in timetable order
      requests: list[int]       # the portal's request count after each run
      alerts: list              # check_day's alerts
      record: dict              # check_day's record
  def morning(per_file: float, per_mb: float, blocked: str | None = None) -> Morning: ...
  ```
  `morning()`:
  - serves the directory in name order through `directory([entry(name) for name in sorted(NAMES)])`, with `file_html(page_size=10000)`;
  - routes every name's `GET {BASE}/file/d/<name>` to a body from `tests/fixtures/ncr/` (a full file's `.gz`, the store list's `.xml`), and `blocked`'s to `reply(status=403)`;
  - gives each run a fresh `Http(UA, opener=build_opener(portal), sleep=lambda s: None)` through `Deps.http_for`;
  - resets the Countdown to 900.0 and calls `handler.run(CFG, event, deps, datetime(DAY, clock, ISRAEL))` for each `MORNING` event;
  - then calls `check_day(store, ["ramilevy"], DAY, kinds={"ramilevy": CHAINS["ramilevy"].kinds})`.

  The portal's `limit` is high enough for five runs.

- [ ] **Step 1: Write the tests.**
  ```python
  def test_the_replay_runs_the_schedules_rami_levy_morning():
      assert [(clock, event["mode"]) for clock, event in MORNING] == [
          ("06:33", "main"), ("07:33", "main"), ("08:48", "main"), ("09:33", "retry"), ("10:33", "main")]

  def test_a_morning_as_slow_as_8_december_is_collected_whole_and_sends_nothing():
      m = morning(*DEC_8)
      assert m.runs[0]["error"] == OUT_OF_TIME                      # a slow morning: the 06:33 run stopped on time
      assert every full name and the store list are in m.store.stored_names("ramilevy", DAY)
      assert no manifest of the day lists a Price or Promo name, and each one's kinds == ["Stores", "PriceFull", "PromoFull"]
      assert m.alerts == []
      s = m.record["chains"]["ramilevy"]
      assert (s["manifests"], s["failed"], s["missing"], s["short_of_time"]) == (5, None, [], [])

  def test_a_morning_1_3_times_as_slow_is_made_good_by_the_1033_run():
      # 1.3 x: the 7 December shape's 2,652 s (design, section 3) becomes about 3,448 s: more than four runs' 3,120 s,
      # less than five runs' 3,900 s
      m = morning(DEC_8[0] * 1.3, DEC_8[1] * 1.3)
      assert m.runs[3]["error"] == OUT_OF_TIME and m.runs[4]["error"] is None
      assert m.alerts == [] and m.record["chains"]["ramilevy"]["short_of_time"] == [f"{m.runs[3]['run_id']} (Stores, PriceFull, PromoFull)"]

  def test_a_morning_twice_as_slow_sends_one_email_naming_the_retrys_time_stop():
      m = morning(DEC_8[0] * 2, DEC_8[1] * 2)
      assert any(alert.kind == "failed" and f"retry run {m.runs[3]['run_id']} (Stores, PriceFull, PromoFull) ended with: "
                 "stopped: under 90 s left" in alert.text for alert in m.alerts)    # Alert's fields as collector.check names them

  def test_a_normal_morning_is_collected_by_the_0633_run_and_sends_nothing():
      m = morning(*NOVEMBER)
      assert m.runs[0]["error"] is None and [run["stored"] for run in m.runs[1:]] == [0, 0, 0, 0]
      assert m.alerts == [] and m.record["chains"]["ramilevy"]["manifests"] == 5

  def test_a_block_in_the_first_run_ends_the_mornings_requests():
      m = morning(*DEC_8, blocked=<a PriceFull name early in the list>)
      assert m.requests[1:] == [m.requests[0]] * 4                  # no request after the 06:33 run
      assert [run["blocked"] for run in m.runs[1:]] == [STOPPED_EARLIER] * 4
      assert any(alert.kind == "stopped" and alert.chain == "ramilevy" for alert in m.alerts)
  ```
- [ ] **Step 2: Run** `$PY -m pytest -p no:cacheprovider tests/test_rami_levy_morning.py`. Expected: exit 0, since Tasks 1 and 2 hold the change. Then, for the proof, break Rami Levy's `kinds` by hand (remove it) and run again: expected exit 1 from the 8 December test (update names listed). Then restore the file and confirm with `git diff`.
- [ ] **Step 3: Planted bugs.** Before `MUTATIONS = {`:
  ```python
  RAMI_LEVY_REPLAY = ("src/collector/chains.py", ["tests/test_rami_levy_morning.py"])
  RAMI_LEVY_REPLAY_BLOCK = ("src/collector/run.py",
                            ["tests/test_rami_levy_morning.py::test_a_block_in_the_first_run_ends_the_mornings_requests"])
  ```
  At the end of `MUTATIONS`:
  ```python
      "Rami Levy collects every kind, the morning replayed (q84 replay)": (
          RAMI_LEVY_REPLAY, 'username="RamiLevi", kinds=("Stores", "PriceFull", "PromoFull"),', 'username="RamiLevi",'),
      "a latched chain's later runs collect, the morning replayed (q84 replay)": (
          RAMI_LEVY_REPLAY_BLOCK, '        if store.read_state(chain.slug).get("stopped"):', "        if False:"),
  ```
  The second uses the break of "stopped chain collected" (`scripts/mutation_check.py:1266`). The twice-as-slow test is broken by "retry error not alerted (R4)", which Task 3 runs.

  Then run:
  - the staleness check (expected `4335 none stale no duplicates`);
  - by names: `'q84 replay'`.

  Expected: both CAUGHT, exit 0. Put the replay file's own run time in Deviations.
- [ ] **Step 4: Commit** `tests/test_rami_levy_morning.py scripts/mutation_check.py`. Push; CI's run id goes to Deviations.

### Task 5: The docs (design, section 10; the controller writes them)

- [ ] **Step 1: `docs/operations.md`.**
  - "What runs when": "the morning's 17" becomes 20 (`:7`). Rami Levy's 06:33 row reads "Rami Levy, store list and full files" (`:12`). The paragraph under the table (`:23`) says why Rami Levy has four main runs and leaves its update files to the polls.
  - Deploy, step 3 (`:116-119`): the three new schedules (`CollectorFunction<name>`) among those that must say `ENABLED`.
  - Step 6: a Rami Levy run that stops on time is started again in a slot clear of the host's other runs (the stretches under "Where the design leaves room").
  - The manual polls' paragraph (`:159`) and the poll estimates (`:168`): Rami Levy's 12:20 poll takes the day's update files so far, about 770 files in about 10 minutes (design, section 5), not about 420 in 7 to 10.
  - "Cost" (`:320`):
    - section 7's figures;
    - the ceiling sentence's "43 collecting runs (the morning's 16 and the 27 polls)" becomes 46 (the morning's 19);
    - with the check, 47 runs of 15 minutes at 512 MB are 21,150 GB-seconds a day, about 634,500 a month, about 234,500 over the free tier's 400,000, about $3.90 at the rate the section uses (arithmetic from the section's own figures; the controller checks it).
  - "A slow morning at Rami Levy" (`:232-245`) shrinks to: a scheduled run that stops on time is normal; when the 10:33 run stops too, start the plain main event again in a stretch clear of the host (10:48 to 11:03, or 11:33 to 11:48 for the day's site; 13:05 to 14:05 for the archive), with Deploy step 6's command. The command is not repeated.
  - "The first morning's read" (design, section 8, step 4) is added, as the Rollout below gives it.
  - Kept as they are: the rows `| 06:39 | Carrefour` and `| 12:20 | Rami Levy, update files`, and Rami Levy's hand-run command, once (planted bugs on these texts).
- [ ] **Step 2: `docs/collector.md`:**
  - the Status line (`:3`) names this design;
  - "How a morning runs", step 1 (`:70`): Rami Levy's four main runs;
  - step 3 (`:72`): "(Shufersal: none since 2026-11-01, owner's decision)" gains Rami Levy, since this design;
  - "Cost" (`:111-118`): section 7's figures;
  - "Owner's decisions" (`:120-123`): the owner's approval of 2026-12-10.
- [ ] **Step 3: `docs/update-files.md`:**
  - the non-goal (`:40`) gains "except Rami Levy's, since [rami-levy-morning.md](rami-levy-morning.md)";
  - section 2's 12:20 sentence (`:79`) becomes the morning's update files whole (about 770 files, about 10 minutes);
  - "the morning runs (06:30 to 11:33) and the 11:48 check are unchanged" (`:90`) gains the same exception.
- [ ] **Step 4: `docs/portals.md`, "Rami Levy, through NCR" (`:26-39`):** a "Speed" entry holding:
  - the table of the design's "Why";
  - the portal's order of kinds (names from A to Z: `Price`, `PriceFull`, `Promo`, `PromoFull`, `Stores`);
  - the listing's page size as the collector's log shows it. The NCR adapter logs each answer as "… entries of the N asked for; total T" (`src/collector/sources/ncr.py:139-140`). The controller reads that line from one recent Rami Levy run in `/il-grocery-prices/collector`, read-only, after the identity check, and quotes it with its run id and date.
- [ ] **Step 5: `docs/collector-plan.md`:**
  - Ruling R41 after R40 (`:381`), under "Rulings made during the build" (`:298`). Its substance comes from design section 10: Rami Levy's morning runs collect its store list and full files; it has four main runs; the check reads a main run as any main run, wherever it falls. The wording is the builder's.
  - A Deviations entry (`:252`): `- **2026-12-xx, after go-live, Rami Levy's morning (q84; …):**`.
- [ ] **Step 6: `README.md`:**
  - `:25`: "16 collection runs from 06:30 to 11:18" becomes 19;
  - `:44`: "runs 17 times each morning" becomes 20, and "a main run per chain (Shufersal's split by file type)" gains Rami Levy's four;
  - `:45`: the archive bullet's "those listed by the morning's runs" no longer holds for Rami Levy.
  The test and planted-bug counts wait for Task 6.
- [ ] **Step 7: Run** `$PY -m pytest -p no:cacheprovider tests/test_template.py tests/test_dev_pins.py tests/test_dbt_project.py tests/test_dbt_lineage.py` (exit 0). Then run the staleness check, and by file every entry on `docs/operations.md` (23). Expected: every one CAUGHT, exit 0.
- [ ] **Step 8: Commit** the six docs. The message names q84 and section 10. Push; CI's run id goes to Deviations.

### Task 6: The counts and the close

- [ ] **Step 1:**
  - The staleness check (expected `4335 none stale no duplicates`, the figure to Deviations).
  - `git diff main -- src/collector/run.py src/collector/sources src/collector/http.py src/collector/check.py src/collector/pages.py` prints nothing.
  - `grep -c 'Type: ScheduleV2' template.yaml` prints 53, where it printed 50 at 6528ada.
- [ ] **Step 2: Docs** (the controller):
  - `README.md:31` and `:71`: CI's test count and coverage at the branch's head, and the planted bugs' count;
  - `.github/workflows/mutations.yml`'s estimate comment (`16 + count x 3.6 / 60 / 4` minutes a job: 81 for 4,335);
  - `docs/rami-levy-morning.md`'s status line and `docs/README.md:8` ("built; not yet deployed").
  Commit and push; CI green, its run id to Deviations.

### Task 7: The whole-branch review

- [ ] **Step 1:** A fresh reviewer that has not seen the build's reasoning (Fable, or the newest Opus with the swap named) reads:
  - `git diff main...q84-rami-levy-morning`, the design, this plan and the line on arguing a rule.
  It reports findings by severity against:
  - sections 1, 2, 4, 6 and 9 of the design, the anti-goals, ruling R30 and the block rule;
  - this plan's Review Focus and "Where the design leaves room";
  - each re-pointed planted bug's break (the same as before).
- [ ] **Step 2:** The controller checks each finding against its source. Fixes are test-first, each with its planted bug, then a scoped re-review (Opus). The figures go to Deviations.

## Rollout, each step on the owner's go (design, section 8)

- **R1. Merge and push to main** (the owner's go). `git fetch` first; replay unpushed commits with `git rebase origin/main`, never a force-push. CI green on main.
- **R2. Deploy** (the owner's go), on its own, from main's head, by the runbook's "Deploy" steps.
  - **Hour:** finished before 06:30 Israel time, when the morning's first run starts, or started after the 11:48 check has written its record (the day's `checks/date=YYYY-MM-DD/` holds it: the runbook's Deploy, step 8); better after the day's site run (12:33, up to 15 minutes), since the deploy changes the site's function too (the change set, below), as the 10 December deploy was (12:58 Israel time, after that day's site run). Never while a run started by hand is in progress (Where the design leaves room). From this deploy on, no run is started by hand in the old 10:18 to 11:03 stretch: the 10:33 run sits in it.
  - **A deploy during a morning** (design, section 8, step 2) loses no file, but on a slow or failing morning it can send an email where nothing was lost (the design's fourth anti-goal), which the hour above avoids. What holds: the check holds a retry to the kinds of the code it runs, and a five-kind retry that ended clean covers three (Task 3). What does not: a five-kind retry that stopped on time is not excused by a three-kind run, since ruling R36 excuses a stopped retry only when every kind it covers was read in full that day, and with the old code's runs stopped on time nothing read `Price` or `Promo` in full; the check sends one email naming the retry's time stop (`test_a_stopped_five_kind_retry_is_not_excused_by_a_three_kind_run`). And an update file the old code's 06:33 run tried and failed is not asked for again by a three-kind retry, so the 11:48 check emails it as listed and not stored, though the 12:20 poll takes it.
  - **The change set to expect:**
    - `CollectorFunction` and `BasketFunction` modified, not replaced (both are built from `src/`, `docs/operations.md:111`);
    - three new schedules, each with its own IAM role (SAM adds one per `ScheduleV2` event, `docs/operations.md:111`);
    - the existing schedules modified, not replaced;
    - the DuckDB layer removed and added under a new logical id, as on every build;
    - nothing else. Anything else: cancel the change set and find out why.
  - **After the deploy:** the design's status line (`docs/rami-levy-morning.md:5`, "not yet deployed") and its line in `docs/README.md` ("built, not yet deployed") say when it was deployed, in a docs commit of its own, pushed on the owner's go.
- **R3. Read the schedules** (the owner's go; read-only), as in Deploy step 3: 53 in this stack, beside the other stacks' in the account (the stack's counted from `aws cloudformation list-stack-resources`, which pages; `describe-stack-resources` returns at most 100 of a stack's resources and counted 46 on 11 December; type `AWS::Scheduler::Schedule`: a schedule's name begins with its function's, `CollectorFunction…` or `BasketFunction…`, not the stack's) (the design's 52 and 50 before; 50 is `template.yaml`'s count at 6528ada), each in its state, the three new ones `ENABLED`. With every switch passed as it stands (all three on at the 10 December deploy), every one of this stack's 53 says `ENABLED`, the 27 `CollectorFunctionPoll…` among them. R2's command passes `'PollScheduleState=ENABLED'`: the template's default for that switch is `DISABLED`, and the runbook's first-deploy command carries `'PollScheduleState=DISABLED'` (Deploy, step 3), so a deploy typed from it would stop the polls, and with them every Rami Levy update file, since its morning runs take none, with no email: the check's judgement of the update day goes off with the same switch.
- **R4. The first morning's read** (the owner's go; read-only):
  - each of Rami Levy's five manifests: `kinds` are the three, and no `Price` or `Promo` name in `listed`;
  - on a normal morning the 06:33 run ends `"error": null` with about 330 files and the later runs store a handful each; on a slow one, the last run that stored anything ends `"error": null`;
  - each run's `REPORT` duration;
  - the check's record: no `failed` for Rami Levy, `manifests` 5 (more after a run started by hand), `short_of_time` empty on a normal morning; on a slow one, the retry named there is the design working, not a fault (the runbook's first-morning read);
  - the 12:20 poll: `listed` about 770, its duration (about 10 minutes on a normal day). A stop on time is no loss when the 14:20 poll stores the names it left;
  - the next morning's record, `update_day` for Rami Levy: no `failed`, no `missing`, `not_tried` empty;
  - the site's day: Rami Levy's store types with no hole in prices or promotions.
- **R5. Roll back** (the owner's go) to the commit before the merge, deployed from a build at that commit, never from a main that holds the change.
  - **When:** Rami Levy's update day loses files on two days whose afternoons were not slow, or the check reports something the manifests do not bear out.
  - **Window:** finished before 09:33 Israel time, or started after the 11:48 check has written its record, only. Between them the older check would hold a three-kind retry to five kinds and send one false email, `no retry run covered Price, Promo` (Task 3 pins that sentence). On a slow morning prefer after 11:48: a rollback finished before 09:33 hands the retry back the update files, which it takes before the full files, as on 8 and 10 December (design, "Why", 2).
  - **Effect:** a rollback removes the three schedules, and the runbook's earlier "A slow morning at Rami Levy" applies again.
- **R6. Closes** after seven mornings with no run started by hand, and one slow morning, if one comes, collected whole. Step two of the design (call 9) is triggered by the first `failed` email for Rami Levy from a time stop, or by the retry named under `short_of_time` on two mornings in seven.

## Self-review against the design

- **Sections:**
  - 1 (kinds): Task 1.
  - 2 (three runs and the comment): Task 2.
  - 3 (what a morning collects): Task 4's speeds and shape.
  - 4 (the check): Task 3, and Task 4 end to end.
  - 5 (update files to the polls): Task 3's last case; R4.
  - 6 (politeness and blocks): Global Constraints; Task 4's block test.
  - 7 (cost): Task 5, steps 1 and 2.
  - 8 (rollout): Rollout.
  - 9 (tests and planted bugs): Tasks 1 to 4.
  - 10 (docs): Task 5 and Task 6, step 2.
  - 11 (left to the builder): named under "Where the design leaves room".
- **Section 9's table, row by row:**
  - the kinds table and its two planted bugs: Task 1;
  - the Rami Levy handler case and "default kinds all five, not the chain's": Task 1;
  - the run loop's refusal and "kinds the chain does not collect accepted": Task 1;
  - the four times and their planted bugs: Task 2;
  - the runs per chain and "Rami Levy's third run a retry": Task 2;
  - the replay and "Rami Levy collects every kind" failing it: Task 4;
  - the check's shape: Task 3.
  - Existing tests that change: Tasks 1 and 2. The re-points: Tasks 1 and 2. "Shufersal polled before its schedules (q23 template)" and "a manual collecting run started synchronously" stay pointed (Task 1's pinned line; Task 5 keeps the command once).
- **Types:** `CHAINS["ramilevy"].kinds` is a tuple of three, read by `handler.py:150` and `:191`. `SCHEDULES` events stay dicts with no `kinds`. Every name is used the same in each task.
- **Proportion:** one line of code, three schedule blocks, about 20 tests, nine planted bugs.

## Deviations

- **The build began before the kilogram change's first morning was read** (2026-12-11, on the owner's word): "Before Task 1", step 1 moved to before the merge. That read still comes before the merge and the deploy. Baseline at 9e56af2: 4,326 planted bugs, none stale; CI 48740289125 green.
- **The three events** are `MainRamiLevyAgain0733`, `MainRamiLevyAgain0848` and `MainRamiLevyAgain1033`.
- **Planted bugs: 14 added, not 9; 4,340 in all.** The runner runs each entry's own test files with `-x` (`scripts/mutation_check.py`), so an entry aimed at a whole file proves only the test that fails first, and an older entry aimed at other files proves nothing about a new test. So:
  - Task 4's twice-as-slow, 1.3 times and normal-morning tests each gained an entry aimed at that one test, re-using an older entry's break (R4; R36's excused retry; stored files fetched again). The schedule-order test is a guard on the test's own data and has none.
  - Task 2 gained "the hand-run test needs Shufersal's paired lines" and, from its review, "Rami Levy's hand run shown twice".
  - A new test whose named break is an older entry aimed at other files was proven by applying that break by hand and running only the new test; from Task 4 on, with bytecode writing off (`PYTHONDONTWRITEBYTECODE=1`), since a same-size break restored within one second can leave a stale `.pyc` that `git diff` does not show. The runner already sets it.
  - Per task: Task 1 two (4,328), Task 2 six (4,334), Task 3 one (4,335), Task 4 five (4,340).
- **Renamed:** `test_a_morning_twice_as_slow_sends_one_email_naming_the_retrys_time_stop` (Review Focus 1, Task 4) is `test_a_morning_twice_as_slow_raises_one_alert_naming_the_retrys_time_stop`: it asserts the check's alerts, not an email.
- **Task 2's first run failed three tests, not two:** the docs timetable test too, since the three timetable rows were written first.
- **Task 3** gained a sibling, `test_the_update_files_no_later_poll_reached_are_emailed_the_next_morning`: with no poll after the 12:20 one, the names it left are in `not_tried` and in one `missing` alert. Its five-kind case lists the whole listing in both clean runs (its review).
- **The `Chain` docstring** stays: it names no chain (`src/collector/chains.py`).
- **The docs:**
  - Section 7 of the design says "two more manifests a day"; three runs are added, and the docs say three. The Cost section rounds 234,500 GB-seconds at $0.0000166667 to $3.91, not "about $3.90".
  - Rollout R2's "the old 10:18 to 11:03 stretch" is read with "Where the design leaves room": after the deploy the runbook's stretches are 10:48 to 11:03 and 11:33 to 11:48 (13:05 to 14:05 for the archive).
  - `docs/portals.md`'s Speed table gains 4 and 11 December from their manifests; the listing's page size is quoted from run `043330Z-main-618c` of 2026-12-11.
  - Beyond the brief, lines the change made false were corrected: `docs/operations.md`'s polls paragraph, step 9, `other_days` and "Dropping a chain"; `README.md`'s poll sentence; `docs/collector.md`'s "What it does" and "Goals".
- **Merge and deploy the same day** (the docs' review): once merged, main's runbook describes the 10:33 run. Until the deploy, the runbook of 6528ada ("A slow morning at Rami Levy", its two runs by hand) holds.
- **Task 6:** `git diff main` on `src/collector/run.py`, `sources`, `http.py`, `check.py` and `pages.py` prints nothing; `template.yaml` holds 53 `ScheduleV2`, 50 at 6528ada; 4,340 planted bugs, none stale.
- **CI on the branch**, all green: 48740289125 (9e56af2), 48743887368 (75495b1), 48744777730 (5891c8f), 48746486653 (44a426e), 48747377118 (fb0ee14), 48748349863 (10e4e5e), 48749443856 (a095ae8), 48751332126 (49cda26: 4,135 passed and 1 skipped, 99.89%, 1,048 s), 48752532554 (809c220), 48753399340 (5dcd548), 48754901562 (4314da4), 48755164978 (573e4a9), 48761305437 (48b272b: 4,137 passed and 1 skipped, 99.89%, 1,042 s). The later commits' runs are named in the merge commit.
- **Task 3's two update-file cases** call `update_check(store)`, which passes no kinds, where Interfaces says every case passes the three: a case passes the kinds its scenario needs (the controller's ruling before Task 3). The morning they check is the next day's, whose retries cover all five kinds.
- **Task 4's listing entries** are `entry(name)` with its `size` replaced by the size, in bytes, that the test gives the name (809c220), where Global Constraints says `entry(name)`. The size stays an integer, as in the recorded listing.
- **The docs' later rounds:** the docs were drafted by a subagent as exact edits and applied by script, and Task 5's fix round (4314da4) and Task 6 (573e4a9) had no review of their own before the whole-branch review. It read them word by word and found three things, fixed in the fix wave below: the 11 December row, the hand run's trigger, and the first morning's `manifests` and `short_of_time`.
- **"Until the deploy, the runbook of 6528ada holds"** (Merge and deploy the same day, above): after the merge, main keeps those words in the design's section 10, which quotes "A slow morning at Rami Levy" whole, its two runs by hand among it.
- **The fix wave after the whole-branch review** (2026-12-11):
  - **The deploy's hour:** R2's "any hour but 10:03 to 11:18" is now finished before 06:30, or started after the 11:48 check has written its record, better after the day's site run. A deploy during a morning is no longer called safe (R2 and the design's section 8, step 2): on a slow or failing morning a five-kind retry that stopped on time is not excused by a three-kind run, and an update file the old code's 06:33 run failed is emailed. R5's window: finished before 09:33, and on a slow morning after 11:48 preferred. R3 names the polls' switch.
  - **Three tests, each with a planted bug re-using an older entry's break** (0d96e56): `test_a_stopped_five_kind_retry_is_not_excused_by_a_three_kind_run` ("a deploy after a stopped five-kind retry sends nothing (q84 check)", the break of "retry error not alerted (R4)"); the block test now pins the 06:33 run's 7 requests, its 2 stored files and the alerts `missing` then `stopped` ("a block does not stop the 06:33 run, the morning replayed (q84 replay)", the break of "a block does not stop the run", which makes the 06:33 run raise before the test's assertions: it proves the test fails on a block that does not stop the run, not each pin); `test_a_morning_three_times_as_slow_reaches_no_promofull_and_says_so`: 135 full price files, no `PromoFull` listed, one alert ending `no run listed a PromoFull for the day.` ("no run listed a PromoFull left unsaid, three times as slow (q84 replay)", the break of "a full kind no run listed passes"). The whole-file replay entry's break now fails six of the file's seven tests.
  - **`tests/test_check.py`'s `stored()` and `stores_file()`** build their bodies with `mtime=0`, in a commit of its own (8a67e2d). Fifteen `gzip.compress` calls in four other test files still build theirs without it.
  - **Planted bugs: 4,343 in all,** none stale.
- **The rollout** (2026-12-11, on the owner's go): merged and pushed as main 3733642; deployed from it at 12:23:57Z (14:23 Israel time, after the day's site run), UPDATE_COMPLETE 12:24:42Z. The change set held exactly R2's list. Both functions identical to the build, 83 files each; DuckDbLayer:29. The stack holds 53 schedules, the three new ones `ENABLED`. The account holds 56, not R3's 55: another project's stacks in the same account hold three, one more since 00:12 Israel time that night. R3's count of the stack's schedules now names `list-stack-resources`: `describe-stack-resources` stops at 100 resources and counted 46.
  - **The block test's planted bug** ("a block does not stop the run") makes the run fail before the test's first assertion (`data` is unbound in `src/collector/run.py`), as it did before the pins were added: it proves the test catches a block that does not stop the run, not each new pin on its own. A break that left the run whole and changed only the counts would need a new break, and the controller kept the re-used one.
  - **I1's case (b)**, an update file the old code's 06:33 run failed and a three-kind retry no longer asks for, has words in R2 and the design but no test: R2's hour keeps it from happening.
