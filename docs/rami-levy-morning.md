# Rami Levy's morning: the full files only, in more runs

Grade: production. The collector is live, and every file it stores is locked for ten years.

Status: approved by the owner on 2026-12-10 (q84), each call as drafted: call 3's run at 10:33 is taken, and call 8 keeps Osher Ad's and Yochananof's five kinds (their retries took 122 to 416 s of their 780 on 7 to 10 December, each clean, read from their manifests). Built and deployed on 2026-12-11 (main 3733642, deployed at 14:24 Israel time). Its plan, [rami-levy-morning-plan.md](rami-levy-morning-plan.md), approved by the owner on 2026-12-10. It was built before the kilogram change's (q81) first morning was read, on the owner's word; that read comes before the merge and the deploy. Parent design: [collector.md](collector.md). The update files through the day: [update-files.md](update-files.md), whose non-goal "No change to the morning runs" this replaces for Rami Levy. Runbook: [operations.md](operations.md).

## Why

Rami Levy's portal (`url.publishedprices.co.il`, shared with Osher Ad and Yochananof) has been serving files slowly in the morning. On 8, 9 and 10 December 2026 the chain's two morning runs ran out of time before they reached its promotion files and its store list.

The 06:33 run, measured from the write times of the archive's stored files (the copy synced to the Mac for 2 November to 3 December; the archive's listing of 10 December for 5, 7, 8 and 10 December) and the collector's manifests:

| Days | Files and size the 06:33 run stored | Seconds from its first stored file to its last | How it ended |
|---|---|---|---|
| 2 to 10 November (9 days) | 298 to 340 files, 152 to 167 MB | 284 to 322 | clean |
| 16, 18, 23 and 25 November | 334 to 343 files, 163 to 171 MB | 346 to 365 | clean |
| 26 November to 2 December (7 days) | 321 to 370 files, 159 to 172 MB | 360 to 556 | clean |
| 3 December | 156 files, 118 MB | 798 | stopped on time; the retry stored the other 616 files (75 MB) in 402 s |
| 5 and 7 December | 328 and 334 files, 170 and 163 MB | 409 and 513 | clean |
| 8 December | 57 files, 57 MB | 729 | stopped on time |
| 9 December | 86 files, 85 MB | not read | stopped on time |
| 10 December | 80 files, 81 MB | 777 | stopped on time |

On 8 and 10 December the run moved 78 and 104 KB a second, against about 530 in the first days of November.

What the archive holds of those three days:

- **8 December:** 55 full price files, no full promotion file, no store list.
- **9 December:** 172 full price files, no full promotion file, no store list.
- **10 December:** a whole day, only because two runs were started by hand at 10:25 and 10:33 (82 files, 32.3 MB, then 176 files, 47.9 MB; both ended clean).

Nothing re-fetches a past day, so 8 and 9 December stay as they are.

Three things turn a slow morning into lost files.

1. **The order.** A run takes the portal's listing in the portal's order, names from A to Z: every `Price` update file, then every `PriceFull`, every `Promo`, every `PromoFull`, and the store list last.
2. **The retry's time goes to update files.** By 09:33 the listing holds some 280 `Price` update files, and they come first. On 8 December the retry stored 224 files, every one a `Price` update file, and stopped. On 10 December it stored 276 `Price` update files and 14 full price files, and stopped. The polls take those update files from 12:20 anyway.
3. **Two windows.** A run has Lambda's 15 minutes. Rami Levy has two runs a morning.

The site reads only the full files and the store list, at 12:03. The update files are kept for the archive.

This is a slowdown, not a block. No Rami Levy manifest from 1 November to 10 December records a block (147 read), and none records a 401, 403 or 429. The collector's code is the same on every manifest from 23 November (one `code_sha`). The other two chains on the portal slowed on the same mornings: by their manifests' write times, Osher Ad's 08:18 run took 444, 236 and 243 s on 8, 9 and 10 December, where it took 41 to 57 s on most days to 3 December.

## Goals

- On a morning as slow as 8 December's, every full price file, every full promotion file and the store list are stored before the 11:48 check, with no run started by hand.
- On a normal morning the same files are stored as today, for a few seconds more of Lambda, and no email is sent.
- The change is configuration: one line in `src/collector/chains.py` and schedule entries in `template.yaml`. The run loop, the portal's adapter and the check keep their code.

## Non-goals

- No change to how a file is fetched: one request at a time, the half-second pause, the same User-Agent, the same web form.
- No change to the order inside a run (section "Calls", 9).
- No change to Osher Ad, Yochananof, Carrefour or Shufersal (Calls, 8).
- No change to the polls' times, or to the check's rulings (R4, R35, R36, R37, R39, R40).
- No back-fill of 8 and 9 December.
- No alert for slowness itself (Calls, 10).

## Anti-goals (a failure even if everything else works)

- Anything that gets files faster by pressing the portal harder: two sessions at once, a shorter pause, another route, another address, a browser's User-Agent. A slow portal gets more of the morning, never more pressure.
- A run that starts within 15 minutes of another run on the portal's host (ruling R30).
- Any request after a block. A block still latches the chain, and a latched chain's later runs end before their first request (`src/collector/run.py`, `collect_chain`).
- An email on a morning where nothing was lost.

## 1. The chain's morning kinds

`src/collector/chains.py`: Rami Levy's record gains `kinds=("Stores", "PriceFull", "PromoFull")`, as Shufersal's has had since 2026-11-01. Its `polled` stays `("Price", "Promo")`.

What follows from that one line, with no other code:

- A Rami Levy main or retry event with no `kinds` runs with the three (`src/collector/handler.py`: the chain's kinds are the default).
- A main or retry event that names `Price` or `Promo` for Rami Levy is refused before anything is read (`collect_chain`).
- The check holds Rami Levy's retry to the three kinds (`handler.py` hands the check each chain's `kinds`).
- The portal's adapter still reads the whole listing and gives the run only the kinds asked for, so a morning run goes straight to the full price files.

The comment above `CHAINS` and the `Chain` docstring's words about Shufersal alone are reworded.

## 2. Three more main runs

`template.yaml` gains three events, each a copy of `MainRamiLevy` with another time: the same `Input` (`{"mode": "main", "chain": "ramilevy"}`), `State: !Ref ScheduleState`, no flexible window, no Scheduler retries.

| Israel time | Run on `url.publishedprices.co.il` | |
|---|---|---|
| 06:33 | Rami Levy, main | as today |
| 07:03 | Yochananof, main | as today |
| 07:33 | Rami Levy, main | new |
| 08:18 | Osher Ad, main | as today |
| 08:48 | Rami Levy, main | new |
| 09:33 | Rami Levy, retry | as today |
| 10:03 | Yochananof, retry | as today |
| 10:33 | Rami Levy, main | new (call 3) |
| 11:18 | Osher Ad, retry | as today |

Every start is at least 30 minutes from its neighbours on the host, where ruling R30 asks 15. A later run skips what is stored, so each carries on where the one before stopped.

The counts: this stack's schedules go from 50 to 53, and the morning's from 17 to 20. The account's list (`aws scheduler list-schedules`, deploy step 3) also holds another stack's schedules, and goes from 52 to 55.

The comment above `Events` in `template.yaml` gains two sentences: Rami Levy's morning runs take the store list and the full files, and it has four main runs because a slow morning needs the time.

## 3. What a morning collects

**A rough model.** Fitted to 10 December's two scheduled runs, a file costs about 2.0 s plus 7.8 s for each MB.

- The 06:33 run: 80 files, 81.0 MB, 777 s. The model: 80 × 2.0 + 81.0 × 7.8 = 792 s.
- The retry: 290 files, 26.1 MB, in its whole window of about 780 s. The model: 290 × 2.0 + 26.1 × 7.8 = 784 s.
- The two hand runs of that morning, which the model had not seen: 456 s and 704 s. The model, with 30 s to log in and read the listing: 446 s and 756 s.

8 December fits about 2.7 s a file plus 10 s a MB (57 files, 57.1 MB in 729 s; the model gives 725 s). The first days of November fit about 0.65 s plus 1.0 s a MB.

The model is rough inside a morning. On 8 December Yochananof's 07:03 run took 309 s where the model gives about 560 s, and Osher Ad's 08:18 run took 444 s where it gives about 300 s.

**The work.** On 7 December, the last morning the scheduled runs collected whole, Rami Levy had 349 files of the three kinds by 09:33: 173 full price files (124 MB), 175 full promotion files (47 MB) and the store list (39 KB), 171 MB in all. A store has up to two full files of each kind by 06:33, one stamped just after midnight and, for about 57 of the 99 stores, another at about 06:00. Every one is stored.

**The arithmetic.**

- At 10 December's speed: 349 × 2.0 + 171 × 7.8 = 698 + 1,334 = 2,032 s.
- At 8 December's speed: 349 × 2.7 + 171 × 10 = 942 + 1,710 = 2,652 s.
- A run downloads for about 780 s: its 900 s, less the 90 s stop, less about 30 s of login and listing (on 10 December the 06:33 run's first file was written 34 s after the run began).
- Two runs give 1,560 s, four give 3,120 s, five give 3,900 s. Today's two runs do not spend their 1,560 s on these files: the retry spends its time on update files.

**The simulation.** The project's own run loop and check, driven by a stand-in portal and clock over 7 December's real names and sizes, at each speed. "Stop" means the run ended `stopped: under 90 s left`.

| Speed | 06:33 | 07:33 | 08:48 | 09:33 retry | Stored by 11:48 | The check |
|---|---|---|---|---|---|---|
| November's | 331 files, 386 s | 10 files, 21 s | 6 files, 13 s | 2 files, 10 s | everything | no email |
| 10 December's | 78, stop | 146, stop | 123, 492 s | 2, 38 s | everything | no email |
| 8 December's | 60, stop | 90, stop | 124, stop | 75, 337 s | everything | no email |
| 1.15 times 8 December's | 52, stop | 64, stop | 110, stop | 123, 729 s | everything | no email |
| 1.2 times | 50, stop | 57, stop | 106, stop | 126, stop | every store's prices; promotions from 94 of 99 stores; no store list | one email |
| 1.5 times | 40, stop | 40, stop | 71, stop | 82, stop | every store's prices; promotions from 36 of 99; no store list | one email |
| 2 times | 31, stop | 30, stop | 32, stop | 60, stop | prices from 93 of 99; no promotions; no store list | one email |

Today's schedule in the same simulation: at 10 December's speed, prices from 58 of 99 stores, no promotions and no store list; at 8 December's, prices from 39. As a check of the simulation itself: for today's schedule at 10 December's speed it gives runs of 80 and 293 files, and the real runs stored 80 and 290.

So the design holds to about 1.15 times 8 December's slowness. With call 3's run at 10:33 it holds to about 1.45 times.

## 4. What the 11:48 check does

The check's code does not change. Its rules, on the new runs:

- **A normal morning.** The 06:33 run ends clean. The later runs store the few files published since. No email.
- **A slow morning** (as 8 or 10 December). Two or three main runs stop on time and the retry ends clean. A main run's error is left to the retry (ruling R4), so no email. Each stopped run's manifest carries its error.
- **A very slow morning** (past 1.15 times 8 December's). The retry stops on time too. One `failed` email names the retry and its error, and `no run listed a PromoFull for the day` when no run reached one (ruling R35). Prices are whole; promotions are partial; the store list, listed last, is the first thing lost.
- **Ruling R4** asks that a chain's retry runs together cover the kinds it collects. Rami Levy's one retry covers its three.
- **Ruling R36** excuses a retry that stopped on time when another run of the day read its kinds in full and nothing is missing. With call 3's run at 10:33, a retry that stops on time is excused when that later run ends clean: no email, the retry named under `short_of_time` in the check's record. The simulation shows this from 1.2 to 1.45 times 8 December's slowness.
- **The record.** Rami Levy's `manifests` count goes from 2 to 5.

## 5. The update files

After the change no Rami Levy morning run lists or stores an update file. The polls take all of them, from 12:20.

- **The 12:20 poll grows.** On 7 December it stored 356 files (68.8 MB) in 320 s. Under the design it also takes the 410 the morning's runs took that day: 766 files, 81 MB, about 590 s of its 810 s in the simulation at November's speed.
- **On a slow afternoon it stops on time.** The 12:20 polls of 8 and 9 December ran at about 1.3 to 1.4 times November's speed (526 files, 70.3 MB in 556 s; 385 files, 46.8 MB in 417 s). At 9 December's afternoon speed the simulation's 12:20 poll stops with 7 of its 766 names unreached, the 14:20 poll stores them, and no email is sent (ruling R40).
- **A whole day as slow as the morning** has not been seen: the afternoons of 8 and 9 December were two to three times faster than their mornings. Simulated all the same: at 10 December's morning speed all day, every poll to 20:20 stops on time, the 22:20 poll catches up, and no file is lost. At 8 December's morning speed all day, 137 `Promo` update files are never reached, and the next morning's check sends its `missing` and `failed` emails. Today's schedule on that same day loses no update file and most of the full files.
- **The update day's judgement** (rulings R39 and R40) is unchanged. All of Rami Levy's update files are now judged by the next morning's check; today the morning's are judged the same morning.
- **`other_days`** in Rami Levy's morning manifests no longer counts update files of another day. The polls' manifests still do.

## 6. Politeness and the block rule

- One request at a time for the chain, the half-second pause and the User-Agent are untouched: the run loop does not change.
- The same files are fetched, each once. A stored name is skipped.
- Added each day: three logins and three reads of the listing. The listing is not filtered by kind on the portal's side, so each read is the whole directory.
- A block (a 401, 403 or 429, a captcha or verification page, or HTML where a file belongs) latches the chain at the run that meets it. Every later run of the day reads the latch and ends before its first request. More runs are never more tries at a block.
- If the slowness is a limit the portal sets for this collector, the design does not press against it: it asks for nothing more per minute than today.

## 7. Lambda time and cost

At 512 MB, from the simulation:

- **A normal day:** the 07:33 and 08:48 runs 34 s, the 10:33 run a few seconds more; the retry 294 s shorter (10 s where it took 304 s); the 12:20 poll 278 s longer. About 18 s more a day, 9 GB-seconds, about 270 a month.
- **A day as slow as 10 December's:** about 780 s more (the morning 2,152 s where it used 1,622 s, the 12:20 poll its whole window), about 390 GB-seconds.
- **A day as slow as 8 December's:** about 1,400 s more, about 700 GB-seconds.
- **The ceiling:** two more runs of 900 s every day are 900 GB-seconds a day, 27,000 a month (40,500 with call 3's run).

In money: nothing while the account stays inside Lambda's free tier, and at most about $0.45 a month ($0.68 with call 3's run) for the part beyond it, at the rate [operations.md](operations.md), "Cost", uses ($0.0000166667 a GB-second; the il-central-1 arm64 rate is not checked there). That section puts the account's expected total at the free tier's edge already.

Storage: no more bytes of price files. Two more manifests a day, about 20 KB each on a normal day.

**Monthly cost estimate: $0 on normal mornings; under $0.70 in a month of slow ones.**

## 8. Rollout, each step on the owner's go

1. **Build.** Test-first, the planted bugs of section 9, a fresh review, the docs of section 10 in the same branch.
2. **Deploy**, on its own, finished before 06:30 Israel time or started after the 11:48 check has written its record, better after the day's site run (12:33), and never while a run started by hand is in progress. A deploy during a morning loses no file, but on a slow or failing morning it can send an email where nothing was lost. What holds: the check holds a retry to the kinds of the code the check runs, and a five-kind retry that ended clean covers three. What does not: a five-kind retry that stopped on time is not excused by a three-kind run (ruling R36 asks that every kind the retry covers was read in full, and with the old code's runs stopped on time nothing read `Price` or `Promo` in full), so the check sends one email naming the retry's time stop; and an update file the old code's 06:33 run tried and failed is not asked for again by the three-kind retry, so the 11:48 check emails it as listed and not stored, though the 12:20 poll takes it.
3. **Read the schedules** (deploy step 3 of the runbook): 55 in the account, each in its state, the three new ones `ENABLED`.
4. **The first morning's read:**
   - Each of Rami Levy's five manifests: `kinds` are the three, and no `Price` or `Promo` name is in `listed`.
   - On a normal morning the 06:33 run ends `"error": null` with about 330 files, and the later runs store a handful each. On a slow one, the last run that stored anything ends `"error": null`.
   - Each run's `REPORT` duration.
   - The check's record: no `failed` for Rami Levy, `manifests` 5 (more after a run started by hand), `short_of_time` empty on a normal morning. On a slow one, the retry named under `short_of_time` is the design working (section 4: from 1.2 to 1.45 times 8 December's slowness), not a fault; it is the count behind call 9's trigger.
   - The 12:20 poll: `listed` about 770, its duration (about 10 minutes on a normal day). A stop on time is no loss when the 14:20 poll stores the names it left.
   - The next morning's record, `update_day` for Rami Levy: no `failed`, no `missing`, `not_tried` empty.
   - The site's day: Rami Levy's store types with no hole in prices or promotions.
5. **Roll back** (the commit before, deployed) when Rami Levy's update day loses files on two days whose afternoons were not slow, or when the check reports something the manifests do not bear out. Roll back so that the rollback has finished before 09:33 Israel time, or start it after the 11:48 check has written its record: between them, the older check would hold a three-kind retry to five kinds and send one false email, `no retry run covered Price, Promo`. On a slow morning prefer after 11:48: a rollback finished before 09:33 hands the retry back the update files, which come first in the portal's order (Why, 1 and 2). A rollback removes the three schedules.
6. **Closes** after seven mornings with no hand run, and one slow morning, if one comes, collected whole.

## 9. Tests and planted bugs

Test-first; test data never reads the clock. A planted bug for every rule, in `scripts/mutation_check.py`.

**New rules, each with its planted bug:**

| Rule | Test | Planted bug |
|---|---|---|
| Rami Levy's morning kinds are the store list and the two full kinds | `tests/test_chains.py`, the pinned table of every chain's kinds | "Rami Levy collects every kind" (its `kinds` removed); "Rami Levy's morning without its store list" |
| A Rami Levy main event with no kinds runs with its three | `tests/test_handler.py`, a Rami Levy case beside the all-five case | the handler's existing "default kinds all five, not the chain's", now caught by this case too |
| A Rami Levy main or retry run asked for `Price` is refused; its poll for `Price` and `Promo` is taken | `tests/test_run.py` | the run loop's existing "kinds the chain does not collect accepted" |
| Rami Levy's main runs are at 06:33, 07:33, 08:48 and 10:33, each the plain event | `tests/test_template.py`, the `SCHEDULES` table | "Rami Levy's second run moved to 07:10" (7 minutes after Yochananof's, also caught by the host test); "Rami Levy's third run narrowed to one kind"; "Rami Levy's 10:33 run moved to 10:10" |
| Each chain's count of main runs: Rami Levy four, Shufersal as today, the others one; one retry each | `test_each_chain_has_runs_of_each_mode_over_the_kinds_it_collects`, from a table | "Rami Levy's third run a retry" |
| A morning at 8 December's speed is collected whole and the check sends nothing | a replay: the run loop with a fixed clock and a stand-in portal of synthetic names in the portal's order, four runs, then the check | "Rami Levy collects every kind" must fail this test as well |
| The check's rules on the new shape | `tests/test_check.py`: three stopped main runs and a clean retry send nothing; a stopped retry with no later clean run sends `failed`; a stopped retry and a later clean main run is excused and recorded | none new: the check's code does not change, and its existing planted bugs for R4 and R36 stay |

**Existing tests that change:**

- `test_every_event_is_one_the_handler_takes` and `test_the_docs_events_are_ones_the_handler_takes`: an event with no kinds is read as its chain's kinds, not all five.
- `test_main_runs_the_chain_with_every_kind_by_default` (`tests/test_handler.py`): moved to a chain that keeps five kinds.
- `test_the_doc_runs_each_main_invocation_by_hand`: the runbook shows Rami Levy's main event once, though the schedule holds it four times. The test counts a repeated event once for Rami Levy and keeps Shufersal's pairs as they are.
- The `SCHEDULES` table and the comment above it.

**Existing planted bugs to re-point**, because their text will no longer occur exactly once:

- "another chain narrowed to some kinds" and "a morning run on the poll switch (q23 template)": both name Rami Levy's main `Input`, which the template will hold four times. Point them at another chain's.
- "a quick chain that does not poll (q23 chains)": its text is Rami Levy's line in `chains.py`, which changes.
- "Shufersal polled before its schedules (q23 template)": its text is Shufersal's wrapped `kinds=` line; Rami Levy's must not repeat it word for word, or the bug is re-pointed.
- "a manual collecting run started synchronously": stays if the runbook shows Rami Levy's hand-run command once.

Coverage stays at or above 95% on `collector`. The branch runs its own groups' planted bugs before each commit, and CI the full suite.

## 10. Docs that change on build

- **[collector.md](collector.md):** the Status line (this design); "How a morning runs", step 1 (Rami Levy's four main runs), step 3 (Rami Levy's update files, like Shufersal's, are not the morning's); "Cost"; "Owner's decisions".
- **[update-files.md](update-files.md):** the non-goal "No change to the morning runs, their times, or rulings R35, R36 and R37 for the full kinds" gains "except Rami Levy's, since [rami-levy-morning.md](rami-levy-morning.md)"; section 2's "The first poll at 12:20 takes what the 09:33 retry did not (about 420 files, 7 to 10 minutes)" becomes the morning's update files whole (about 770 files, about 10 minutes); "the morning runs (06:30 to 11:33) and the 11:48 check are unchanged" gains the same exception.
- **[operations.md](operations.md):**
  - "What runs when": "the morning's 17" becomes 20; Rami Levy's row reads "store list and full files"; three rows are added (07:33, 08:48, 10:33); the paragraph under the table says why.
  - "Deploy", step 3: the three new schedule names among those that must say `ENABLED`.
  - Step 6: a Rami Levy run that stops on time is started again in a slot clear of the other two chains on its host.
  - The manual polls' paragraph: the 12:20 poll's size.
  - "Cost": section 7's figures.
  - The section "A slow morning at Rami Levy" (below, put in ahead of the build), shrunk.
  - The first morning's read (section 8, step 4).
- **[portals.md](portals.md), "Rami Levy, through NCR":** a "Speed" entry with the table of "Why"; the portal's order of kinds; the listing's page size as the collector's log shows it.
- **[collector-plan.md](collector-plan.md):** a ruling, R41, under "Rulings made during the build": Rami Levy's morning runs collect its store list and full files; it has four main runs; a main run is read by the check as any main run, wherever it falls. A Deviations entry.
- **[README.md](../README.md):** "16 collection runs from 06:30 to 11:18" becomes 19; "runs 17 times each morning" becomes 20; "a main run per chain (Shufersal's split by file type)" gains Rami Levy's four; the archive bullet's "those listed by the morning's runs" no longer holds for Rami Levy; the test and planted-bug counts.
- **`template.yaml` and `src/collector/chains.py` comments**, and the `handler.py` docstring's "Shufersal's three, the others' five".

**The runbook's section until this ships** (a docs change of its own, ahead of the build; the two events are given as JSON, started with the command of "Deploy", step 6, so no test changes):

> **A slow morning at Rami Levy.** The sign: the 06:33 run and the 09:33 retry both end `"error": "stopped: under 90 s left"`, and neither lists a `PromoFull` name. The promotion files and the store list are then not collected, and the day's site has a hole.
>
> Start two runs by hand, one at a time, between 10:18 and 11:03 Israel time. That is the one stretch of the morning when no other chain uses the portal's host: Yochananof's retry (10:03) has ended by 10:18, and Osher Ad's (11:18) has not begun. Use the command of "Deploy", step 6, with these events, the second when the first's manifest is written:
>
> 1. `{"mode": "main", "chain": "ramilevy", "kinds": ["PriceFull"]}`
> 2. `{"mode": "main", "chain": "ramilevy", "kinds": ["Stores", "PromoFull"]}`
>
> The kinds are named because a plain main run takes the `Price` update files first and runs out of time on them. A good run ends `"error": null`. One that stops on time is started again while the stretch lasts; a run started by 11:03 has ended by 11:18.
>
> On 10 December 2026 the two runs stored 82 and 176 files and both ended clean. The check still emails that morning, naming the retry that stopped; it no longer says `no run listed a PromoFull`.
>
> A run after 12:03 comes too late for the day's site. From 13:05 to 14:05 the host is free again, and a run then saves the files for the archive.

Once the build ships, the section shrinks to: start the plain main event again in a free slot.

## 11. Left to the builder

The three events' names (in keeping with Shufersal's), the replay test's fixtures, the wording of ruling R41 and of the comments, and how the hand-run test counts Rami Levy's repeated event, within the rules above.

## Calls (each the draft's; the owner can overturn any, and those marked "owner" wait for the owner's answer)

1. **Kinds, not order.** The morning leaves the update files to the polls. No new logic, and Shufersal has run so since 2026-11-01. Rejected: taking the promotions and the store list before the prices in the same two runs. Simulated, it leaves prices from 55 of 99 stores at 10 December's speed and 30 at 8 December's: it moves the loss from promotions to prices.
2. **Two more main runs, at 07:33 and 08:48.** Each is 30 minutes from its neighbours on the host. Spread over the morning, they meet the portal at different moments, and one morning's windows have differed by a factor of about three. Rejected: 06:48 and 07:18, which would finish earlier but sit exactly 15 minutes from Yochananof's run on both sides; the site reads nothing before 12:03.
3. **(Owner: taken, 2026-12-10.) A third added run at 10:33, after the retry.** It raises what the morning survives from about 1.15 to about 1.45 times 8 December's slowness, for one more login and listing on a normal day. The check already excuses a retry that a later clean run made good. If taken: 53 schedules in the stack, 55 in the account, the morning's 20, one more row in each table, one more planted bug. The draft recommends it.
4. **The retry stays at 09:33,** three hours after the first main run, as the fourth window. Ruling R4 is untouched.
5. **Not more runs alone.** Two more runs of all five kinds collect a morning at 10 December's speed, and at 8 December's leave promotions from 20 of 99 stores, because the update files still come first in every run.
6. **Not a run that starts itself again** when it stops on time. It would run on into the next chain's slot on the shared host unless it knew the timetable, and it needs a permission the function does not have. Fixed slots keep ruling R30 by construction, and the template tests pin them.
7. **The polls' times do not change.** The 12:20 poll carries the morning's update files, and a poll that stops on time leaves the rest to the next. A poll at 10:48 would halve it; it waits for a measurement (Risks).
8. **(Owner: kept, 2026-12-10.) Osher Ad and Yochananof** keep their five kinds in this build. Their retries took 122 to 416 s of their 780 on 7 to 10 December, each clean. The same one-line change for each, with no new schedule, about doubles what their mornings survive (section "Risks kept").
9. **Each store's newest file first, and the store list first, is step two,** with a design of its own. It is new logic in the run. Its trigger: the first `failed` email for Rami Levy from a time stop after this ships, or the retry named under `short_of_time` on two mornings in seven.
10. **A slow morning that is collected whole sends no email.** An email means data lost. Each stopped run is in its manifest.
11. **When a whole day is slow, the full files come before the update files.** The site reads the full files; the update files are for the archive.
12. **Until this ships, a slow morning is two runs by hand,** as the runbook's new section gives them.

## Risks kept

- **Slower than the design holds.** Past about 1.45 times 8 December's slowness (1.15 without the 10:33 run) the morning falls short again: first the store list, which the portal lists last, then promotions, then prices. The site uses the latest earlier day's store list. The check emails.
- **The model is rough.** It is fitted to two mornings, and one morning's runs have differed from it by half to one and a half times.
- **The 12:20 poll becomes the day's heaviest run:** about 590 s of its 810 s on a normal day. On a slow afternoon it stops on time and the 14:20 poll finishes its list. On a day slow from morning to night, update files are lost, with an email the next morning.
- **A lost morning update file is reported a day later** than today: by the next morning's check, not the same morning's.
- **The morning's update files reach the archive at 12:20,** not at 06:33 and 09:33. The portal's directory holds the day: the 12:20 poll of 9 December listed 751 update names of that day, the morning's among them.
- **Full files published after the morning's last run are not collected,** as today.
- **Osher Ad and Yochananof are thinner than they look.** Projected from their November mornings with the model: at 1.5 times 8 December's slowness, Osher Ad's retry needs 805 to 893 s of its 780, and Yochananof's main run 793 to 815 s. Read on 10 December: their retries took 122 to 416 s on 7 to 10 December, each clean, and Yochananof's rose each day (167, 297, 350, 416 s).
- **Five sessions a morning on a portal that is struggling,** where there were two. Each is one request at a time.
- **Lambda's free tier** is shared in the account and the expected total sits at its edge; a month of slow mornings adds up to $0.70.
