# Reading past days again, with Airflow (q29)

**Grade:** a tool for one person on a Mac, in a public portfolio repository. Production care goes to one thing: it can never change the archive or the live site.

**Status:** approved on 29 December 2026 and built the same day, each part reviewed; the rehearsal at the end of "What was tried first" went as expected. The first real week, 19 to 25 December, was read on the night of 29 December, as "The first real week" there tells. Agreed with the owner the same night: a rebuild ends in a report and nothing in AWS changes; it runs on the Mac, without Docker, and must be able to move to a Windows laptop.

In short: pick a range of past days, and Airflow fetches each day's files, reads them again on the Mac with the code in this checkout, and shows a grid of days and steps, green or red. A second job writes a report of what came out different from the stored tables. It is a preview: the stored tables stay as they are.

## The problem

The chains' files are kept as published. The tables made from them hold what the code understood on the morning it ran. When the code that reads the files is fixed, the past days stay as the old code read them until they are read again. Past days have been read again three times:

- 18 November 2026: Osher Ad and Carrefour, 18 days each, after a fix.
- 22 November: Rami Levy and Yochananof, whose tables of 1 to 22 November were written again, after a fix.
- 21 December: one day of Rami Levy, after its missing files were collected by hand.

The first was done with a script edited by hand for its chains and dates, which had the morning's own code in AWS read the days again and replace the stored tables. Nothing showed beforehand which prices and deals would change.

This tool is that missing look beforehand. It does not replace the stored tables: when the owner decides to, that is still done by hand in AWS, with the code deployed there. So the report says what a rebuild in AWS would write only when this checkout's `src/` is the deployed commit's.

**Why Airflow, and not a loop in a script.** A loop would do the job. Airflow is used because running the same steps for many past days, seeing which day failed at which step, and running only that one again is what it is made for, and because data engineering jobs ask for it. It is not used for the live mornings: they are timed runs in AWS that work with no computer at home switched on, and an Airflow there would cost from about $28 a month for doing the same.

## What it looks like to use

1. `sh scripts/airflow.sh` starts Airflow and prints an address on this Mac and a password. The job `rebuild_days` shows as paused, and stays so.
2. On the page of `rebuild_days`, press Trigger and choose Backfill (Airflow's word for running past dates). Give a first and a last day, leave Max Active Runs at 1 (one day at a time), choose Drain where the form asks what to do with the paused job, and start. Drain runs the days asked for and nothing else, and pauses the job again when they are done.
3. The grid fills in: a column a day, a row a step. A red square opens its log. A day that failed for a reason outside the code (the network, the disk, a sleeping Mac) is run again by a backfill of the same range with "Missing and Errored Runs": the red days only, every step of them.
4. After a change under `src/`, the days already read belong to the old code and the report leaves them out. Run the range again with "All Runs". "Missing Runs", the form's first choice, does nothing for a day that already has a run.
5. Press Trigger on `rebuild_report`, which has no timetable and so is left switched on. The report is printed in its log and saved as `data/rebuild/report.md`.
6. Ctrl+C stops everything. Nothing runs while it is stopped, and finished days stay finished. At the next start a range that was stopped half way goes on by itself, the step that was cut off run again; to drop the rest of it, press "Cancel backfill" on the job's page.

## The steps

**`rebuild_days`, once for each day:**

| Step | What it does |
|---|---|
| `fetch` | Copies the day's full price and promotion files from the archive into `data/rebuild/raw/`, and, for each chain, its latest store list on or before the day, looking back up to 60 days as the morning's code does. Writes down what it found: for each chain, how many files of each kind and which day's store list. Read-only on AWS, after the same identity check as `scripts/sync.sh`, which gets a new option for this. |
| `read_shufersal`, and one for each other chain | First checks the day's folder against what `fetch` wrote down: a chain with no files that day is skipped; files written down but not there stop the step, red. Then the command that exists today, `python -m shopper.extract`, pointed at `data/rebuild/`. It refuses to start while `src/` has uncommitted changes, and writes down which code it ran. One step at a time on the whole machine. |
| `clear` | Deletes the day's price and promotion files from `data/rebuild/raw/`, and the rebuilt prices and promotions tables of the day, which the report does not read (their reports stay). It runs when no chain failed; a skipped chain does not hold it back (Airflow's `none_failed` rule). The store lists stay: they are small, and a later day may need them. |

**`rebuild_report`, once, for the days read by the code as it stands:**

| Step | What it does |
|---|---|
| `stored` | Copies the archive's items tables and their reports, every day of them, into `data/rebuild/stored/`: a copy of its own, so the tables already on the Mac are never touched. |
| `compare` | Sets each rebuilt day's items table beside the stored one, product by product. |
| `deals` | Counts each store type's deals twice with the dbt models, from the stored tables and from the same tables with the rebuilt days put in their place: for every day from the first rebuilt day to the last day stored, a week at a time. |
| `report` | Writes both down. |

Airflow only starts the project's own commands, each in the project's own environment. No rule about prices lives in the Airflow files.

## The report

A store type is one of the site's nine columns (Shufersal Deal, Osher Ad and so on); a store-type day is one of them on one day. One line for each rebuilt store-type day where something changed, and a count of those where nothing did. The numbers here are invented:

```
Rebuilt 3 days, 1 to 3 December 2026, with the code of commit abc1234 (src/ as in that commit).
Stored tables as the archive held them on 29 December 2026 at 14:02.
24 of the 26 store-type days read came out the same: the same products, and every column both tables have equal.

Day     Store type   Products   Not in both   Prices changed   Sales changed   Other   Deals before   after
2 Dec   Osher Ad     9,590      0             0                41              0       312            298
3 Dec   Rami Levy    14,210     2             3                0               0       1,072          1,072

Other days whose deal count moved: 7 store-type days, 4 to 27 December (Osher Ad on all 7; the most on 4 December, 305 to 296).
Not the same files or store list as the stored table: Rami Levy, 3 December (98 stores with a file, 97 in the stored).
Promotions not read: none.
No files that day: Yochananof, 3 December. Its stored table stays in place.
Only in today's tables, not counted as a change: the column weighed (3 days).
Days read by other code, left out: none.
Days begun and not finished, left out: none.
No stored table to compare with: none.
```

- Prices changed: products whose listed, lowest or highest price differs. Sales changed: products whose promotions differ. Other: any other column both tables have. Not in both: products only one of the two tables has.
- A column only one of the tables has is named once, never counted as a change: old days stay as they were written.
- "Deals before" is what today's stored tables give, which is not always what the site showed that day; a published day stays as published.
- A deal is judged against the 90 days before it, and is counted only once a store type has 20 days of records in the last 30. So a change to an early day shows in the deal counts of later days, not its own: no day before 21 November 2026 has any deal counted. That is why the later days are counted too.
- Promotions that could not be read when the stored table was made get a line of their own ("Promotions not read in the stored table: 24 December (Rami Levy)."), printed only when there is such a day: the sales that come back there are not a change of the code.
- When a day in the table is before 21 November 2026, a line under it says: "No deal is counted before 21 November 2026, for want of 20 days of records, so a change on such a day can show only in later days."
- When no day read has a stored table, the third line says "Nothing could be compared: no day read has a stored table."
- "No files that day" names each chain skipped, and says of its stored table that it stays in place, or that there is none ("no stored table either"). The day still counts in "Rebuilt N days"; the chain's store types are not among the store-type days read.
- A line under "Not the same files or store list" means the difference on that day is not the code's alone.

## What it must never do

1. **Write to AWS.** Its only AWS commands copy from the archive to the Mac. A test goes through every command the Airflow files and their scripts can run, and fails on any other.
2. **Touch the tables already on the Mac.** It writes under `data/rebuild/` and `data/airflow/` alone. `data/tables/`, `data/raw/` and `site/` are never written, by any step.
3. **Delete anything but its own copies.** `clear` refuses any path that, with links followed, is outside `data/rebuild/`, and does not run while a chain of that day is red.
4. **Run a day nobody asked for.** The job stays paused and a range is run with Drain, so Airflow makes no timed run. Should the job be switched on by mistake, Airflow starts a run for the current day by itself, as the first trial showed: so `fetch` stops any run that is not a backfill, and refuses today and later days, by Israel's date. A range that was stopped half way goes on at the next start: it was asked for.
5. **Call an empty day a good one.** A day with no files at all is red. A chain with none that day (Yochananof on 19 December) has its step skipped, and the report names it. A read step that finds fewer files than `fetch` wrote down is red, so a step run again after `clear` cannot write empty tables and turn green. A chain whose promotions could not be read is named in the report.
6. **Mix two versions of the code.** A read step refuses a checkout with uncommitted changes under `src/`, and writes down the code it ran: the id git gives the folder `src/`, which changes only when a file in it does. The report takes only the days all of whose chains were read by the `src/` of the current checkout, and names the others. A commit that changes nothing under `src/` leaves a day's reading good.
7. **Fill the disk.** `fetch` refuses to start with less than 3 GB free.

## Private, and closed to the network

Airflow serves its page to the whole network, and opens a second port for its logs. `scripts/airflow.sh` keeps the page to this Mac (`127.0.0.1`), and starts Airflow's three needed parts itself with the log port off (`--skip-serve-logs`), where the ready-made `airflow standalone` would open it. Airflow 3.4.0 has no usage reporting to switch off: the installed package holds no such setting and no such code. Airflow keeps its own records in a SQLite file under `data/airflow/`, which is enough for one person.

## What was tried first

On 29 December 2026, on the 8 GB Mac with other work running:

- **Install:** Airflow 3.4.0 of 6 November, on Python 3.13, every package at the version Airflow's own list of 6 November names, so at least a month old: 133 packages, 276 MB. The newest, 3.4.1, is of 11 December, under a month old.
- **Airflow's own weight:** ready in 10 seconds, about 260 MB when idle and 510 MB at most while reading. The Mac was short of memory, so the true figures are somewhat higher.
- **A real backfill:** Osher Ad's 25 and 26 November, read again under Airflow, came out equal to the stored tables on every shared column (9,590 and 9,589 products), with `weighed` the one new column. Comparing the two days took 0.1 seconds. The read took the Mac's whole folder of raw files, with every earlier store list in it.
- **A day with only its own files:** Osher Ad's 22 December, which has no store list of its own, stopped with "no store list". Hence `fetch` brings the latest list.
- **Closed to the network:** started as `scripts/airflow.sh` will start it, on a new Airflow folder, Airflow listened on one address, the page's on this Mac, and a step's log still opened there.
- **Paused, with Drain:** with a stand-in job of the same shape, five backfills of a paused job ran to the end, the job paused itself after each, and no timed run was made. Asked through Airflow's API; the page's own Drain choice was pressed in the rehearsal, below.
- **One day at a time:** at 1, where the page's form starts, each day was fetched, read and cleared before the next began. At 10, where Airflow's API starts, all four days were fetched before any was read.
- **A skipped chain:** with Airflow's usual rule the day's `clear` was skipped with it; with `none_failed` it ran.
- **Running again:** "Missing Runs" over a finished range ran nothing; "Missing and Errored Runs" ran the one red day again, every step of it.
- **Stopped and started again:** stopped in the middle of a range of three days, Airflow went on with it at the next start with nothing asked, ran the cut-off step again, finished the three days and paused the job.
- **The deals:** the dbt model as it stands did not finish in five minutes over the 57 days stored, since it judges every day against all those before it. Its own query held to a week of days at a time judged all 57 days in 8 seconds, and equalled what the site published for 78 of 79 store-type days. The other, Rami Levy on 21 December, was read again after its page went out.
- **Later days:** with Osher Ad's prices of 1 to 18 November raised by a tenth, a stand-in for a fix, those 18 days' deal counts stayed at none, and the counts of 37 later store-type days moved (21 November: 154 deals of 2,258 checked became 1,376).

**The rehearsal** (29 December 2026, the tool as built, started by `scripts/airflow.sh` in a copy of the project, pressed on Airflow's own page in a headless Chrome, with a stand-in for `aws` that copied from the Mac's own files):

- **25 and 26 November, all five chains, with Drain:** both days green, about five and a quarter minutes each: 6 or 7 seconds of copying, 2 minutes for Shufersal, a little over a minute each for Rami Levy and Carrefour, and under half a minute for each of the others. The job stayed paused and paused itself after the range. Airflow and its steps held 1.2 GB at most, and at the lowest point the disk had 1.7 GB less free than at the start, other work on the Mac included.
- **The report** took a minute, 52 seconds of it the deals of 33 days, counted twice by dbt with its two new settings. Osher Ad's two days came out the same. The other 16 store-type days changed under Sales alone. All 2,019 products behind them changed for one reason: the code no longer reads the price of a deal that needs a second item ([two-sided-deals.md](two-sided-deals.md)), which it still did when those days were stored.
- **The form left as it opens, on "Unpause":** the job was switched on, and a run of the present day appeared by itself and stopped at `fetch`: "this run is scheduled, not a backfill: nobody asked for 2026-12-29; nothing fetched". The page's first request met a locked database (Airflow's SQLite file) and the page sent it again by itself; one run was made.
- **A day the archive has nothing of** (24 November, missing on the Mac): red at `fetch`, "the archive has no full price or promotion file of 2026-11-24 at any chain", and nothing after it ran.
- **Nothing else changed:** the 70,134 files under the main checkout's `data/` and `site/` had the same sizes and times before and after, and Ctrl+C left no part of Airflow running.

**The first real week** (19 to 25 December 2026, run by the owner on the night of 29 December, one day and then the other six, from AWS):

- **Time:** 58 minutes for the seven days, 4.6 to 10.6 a day, of which the download took from half a minute to four and a half. The report took a minute.
- **Stopped once:** the AWS sign-in ran out between two days, and the five days left failed at `fetch` within seconds, "ExpiredToken". After a new sign-in, "Missing and Errored Runs" ran those five and nothing else.
- **What came out different:** no product and no price. Of the 61 store-type days read, Osher Ad's seven came out the same, and 53 changed for one reason alone, the deals that need a second item, as in the rehearsal. At Shufersal the products changed went from about 18 a store type to about 320 on 21 December, when a batch of "1+1" sales for its credit card began.
- **What the stored table lacks:** Rami Levy's sales of 24 December, which the code of that morning could not read. Its stored table counts no deal that day; read again, 1,006.
- **The files:** the same stores and store lists as the stored tables on every day. The archive has no files of Yochananof's for the 19th and the 20th, so it was skipped.

Not yet tried: a Mac that sleeps in the middle (by Airflow's settings a step silent for 300 seconds is marked failed).

## What changes where

| Where | Change |
|---|---|
| `dags/rebuild_days.py`, `dags/rebuild_report.py` | New: the steps and their order, nothing else |
| `offline/rebuild/` | New: the check before a read, which files to clear, the comparison, the report; under the same coverage floor as the rest |
| `scripts/airflow.sh` | New: starts and stops Airflow with the settings above, one step at a time (`[core] parallelism = 1`), and keeps the Mac awake while it runs (`caffeinate`) |
| `scripts/sync.sh` | Two new options, each copying one part of the archive into a fixed folder under `data/rebuild/`: `--raw`, a day's raw files with each chain's latest store list, and `--items`, the items tables; its present use unchanged |
| `dbt/models/marts/product_deals.sql`, `dbt/dbt_project.yml` | Two settings, the first and last day to judge, by default every day |
| `requirements-airflow.txt`, `.venv-airflow` | New: Airflow's own environment, every package pinned, apart from the project's two |
| `.github/workflows/ci.yml` | A job of its own that installs it and tests the two Airflow files |
| `docs/operations.md`, `README.md` | How to run it; a short section with a picture of the grid, and why it is not used for the mornings |

**Tests.** Both files load; the steps run in the order above; `clear` runs beside a skipped chain and not beside a red one; the day handed to each command is the day in the grid (Airflow names days in UTC, so a schedule kept in Israel time would hand over the day before); and each of the seven rules has a test and a planted bug that the test must catch. The build's first test is the guard against a timed run.

## Cost

About $0 a month. A day's files are about 0.5 GB in about 1,650 files, so every day since 1 November is about 30 GB, and AWS's first 100 GB a month out to the internet are free: three passes over every day in a month. Each pass also makes about 100,000 requests, about 4 cents at AWS's listed price in Tel Aviv ($0.00044 a thousand).

On the disk: one day's files at a time, 0.5 GB; the stored items tables, 0.3 GB; and 6 MB for each rebuilt day. A red day keeps its files until it is run again. The Mac had 11 GB free on 29 December.

## On the Windows laptop, later

Airflow runs there inside WSL2, Windows' own Linux. The same files and the same start script are used, but for keeping the machine awake, which is the Mac's own command. It needs the project cloned, an AWS sign-in on that laptop, and one setting raised so that chains are read side by side (`[core] parallelism`). It is worth the move only if a week's rebuild on the Mac proves too slow.

## Rejected

- **Docker on the Mac.** Airflow's guide asks for at least 4 GB for Docker, 8 GB ideally. The Mac has 8 GB in all.
- **Airflow for the live mornings.** From about $28 a month on a small server, about $241 managed by AWS, or a Mac that must be awake at 06:30.
- **Writing the rebuilt tables back to the archive.** Left out on the owner's word. It can be added as a last step that waits for a yes.
- **One run for a whole range.** It would write the report by itself, but give up the grid of days and Airflow's own way of running only the failed ones.
- **A second copy of the deal rule for the report.** The dbt models already hold it, checked against the published pages.
- **Counting the deals of the rebuilt days only.** Quicker, but it misses where a rebuild shows: in the days after.
- **Airflow's own switch against runs started by hand** (`allowed_run_types`). It also switches off the page's Trigger button, behind which the Backfill form sits.

## Left as it is

The morning's runs, the site, the archive, the by-hand way of replacing stored tables in AWS, and `data/`'s present files. A day published on the site stays as published, whatever a rebuild finds.
