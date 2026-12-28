# Reading past days again, with Airflow (q29)

**Grade:** a tool for one person on a Mac, in a public portfolio repository. Production care goes to one thing: it can never change the archive or the live site.

**Status:** draft of 29 December 2026, for the owner to read. Nothing is built. Agreed the same night: a rebuild ends in a report and nothing in AWS changes; it runs on the Mac, without Docker, and must be able to move to a Windows laptop.

In short: pick a range of past days, and Airflow fetches each day's files, reads them again with today's code, and shows a grid of days and steps, green or red. A second button writes a report of what came out different.

## The problem

The chains' files are kept as published. The tables made from them hold what the code understood on the morning it ran. When the reading is fixed, the past days are still as the old code read them, until they are read again. That has happened three times:

- 18 November 2026: Osher Ad and Carrefour, 18 days each.
- 22 November: Rami Levy and Yochananof, whose tables of 1 to 22 November were written again.
- 21 December: one day of Rami Levy.

Each was a script edited by hand for its chains and dates. Nothing showed beforehand which prices and deals would change.

**Why Airflow, and not a loop in a script.** Running the same steps for many past days, seeing which day failed at which step, and running only that one again is what Airflow is made for. It is not used for the live mornings: they are timed runs in AWS that work with no computer at home switched on, and an Airflow there would cost from about $28 a month for doing the same.

## What it looks like to use

1. `sh scripts/airflow.sh` starts Airflow and prints an address on this Mac and a password.
2. On the page of `rebuild_days`, choose Backfill (Airflow's word for running past dates), a first and a last day, and start.
3. The grid fills in: a column a day, a row a step. A red square opens its log. After a fix, a backfill of the same range with "Missing and Errored Runs" runs the red days only.
4. Press Trigger on `rebuild_report`. The report is printed in its log and saved as `data/rebuild/report.md`.
5. Ctrl+C stops everything. Nothing runs while it is stopped, and finished days stay finished.

## The steps

**`rebuild_days`, once for each day:**

| Step | What it does |
|---|---|
| `fetch` | Copies the day's full price and promotion files and the store lists from the archive into `data/rebuild/raw/`. Read-only on AWS, after the same identity check as `scripts/sync.sh`, which gains this form. |
| `read_shufersal`, and one for each other chain | The command that exists today, `python -m shopper.extract`, pointed at `data/rebuild/`. One chain at a time. |
| `clear` | Deletes the day's fetched files from `data/rebuild/raw/`, once every chain is read. |

**`rebuild_report`, once, for the days rebuilt with the code as it stands:**

| Step | What it does |
|---|---|
| `stored` | Brings the archive's current tables to the Mac, as `scripts/sync.sh` does. |
| `compare` | Sets each rebuilt day beside the stored one, product by product. |
| `deals` | Counts each store type's deals twice with the dbt models, from the stored tables and from the same tables with the rebuilt days put in their place. |
| `report` | Writes both down. |

Airflow only starts the project's own commands, each in the project's own environment. No rule about prices lives in the Airflow files.

## The report

One line for each day and store type where something changed, and a count of those where nothing did. The numbers here are invented:

```
Rebuilt 3 days, 1 to 3 November 2026, with the code of commit abc1234.
24 of the 26 store-type days read came out the same.

Day     Store type      Products   Prices changed   Sales changed   Deals before   after
2 Nov   Osher Ad        9,590      0                41              312            298
3 Nov   Rami Levy       14,210     3                0               1,072          1,072

New in today's tables, not counted as a change: weighed (3 days).
No files that day: Yochananof, 3 November.
```

- A column the old tables lack is named once, never counted as a change: old days stay as they were written.
- A deal is judged against the 90 days before it, so days after the range can change too. The report counts the rebuilt days only, and says so.

## What it must never do

1. **Write to AWS.** Its only AWS commands copy from the archive to the Mac. A test reads every command it can run.
2. **Touch the tables already on the Mac.** It writes under `data/rebuild/` and `data/airflow/` alone. `data/tables/`, `data/raw/` and `site/` are only read, but for `stored`, which refreshes `data/tables/items/` as the sync does.
3. **Delete anything but its own copies.** `clear` refuses any path outside `data/rebuild/raw/`, and does not run while a chain of that day is red.
4. **Run a day nobody asked for.** In the trial, switching the job on also started a run for the current day by itself. It found no files, wrote empty tables and turned green. So `fetch` stops any run that is not a backfill, and refuses today and later days. Tried: a run started with Trigger has no day and fails at once. Not yet tried: the guard against the timed run, which is the build's first test.
5. **Call an empty day a good one.** A day with no files at all is red. A chain with none that day (Yochananof on 19 December) has its step skipped, and the report names it.
6. **Mix two versions of the code.** Each rebuilt day records its commit. The report takes only the days of the current one, names the others, and refuses a checkout with uncommitted changes under `src/`.

## Private, and closed to the network

Airflow reports usage to its makers unless told not to, serves its page to the whole network, and opens a second port for its logs. `scripts/airflow.sh` turns the reports off, keeps the page to this Mac (`127.0.0.1`), and starts Airflow's three needed parts itself with the log port off (`--skip-serve-logs`), where the ready-made `airflow standalone` would open it.

## What was tried first

On 29 December 2026, on the 8 GB Mac with other work running:

- **Install:** Airflow 3.4.0 of 6 November, on Python 3.13, with every package at least a month old: 136 packages, 276 MB. The newest, 3.4.1, is under a month old.
- **Airflow's own weight:** ready in 10 seconds, about 260 MB when idle and 510 MB at most while reading. The Mac was short of memory, so the true figures are somewhat higher.
- **A real backfill:** Osher Ad's 25 and 26 November, read again under Airflow, came out equal to the stored tables on every shared column (9,590 and 9,589 products), with `weighed` the one new column. Comparing the two days took 0.1 seconds.
- **Closed to the network:** started as `scripts/airflow.sh` will start it, Airflow listened on one address, the page's on this Mac, and a step's log still opened there.
- **The deals:** the dbt model as it stands did not finish in five minutes over the archive's 57 days, since it judges every day against all those before it. Held to the chosen days it took 3 to 4 seconds, and equalled what the site published for 78 of 79 store-type days. The other, Rami Levy on 21 December, was read again after its page went out.

Not measured: a whole day of all five chains. Shufersal's alone took about 250 seconds on this Mac in November, so a month is a matter of hours. The first real use is one week, timed.

## What changes where

| Where | Change |
|---|---|
| `dags/rebuild_days.py`, `dags/rebuild_report.py` | New: the steps and their order, nothing else |
| `offline/rebuild/` | New: which files to clear, the comparison, the report; under the same coverage floor as the rest |
| `scripts/airflow.sh` | New: starts and stops Airflow with the settings above |
| `scripts/sync.sh` | A form that fetches one day's raw files into a folder it is given; its present use unchanged |
| `dbt/models/marts/product_deals.sql`, `dbt/dbt_project.yml` | Two settings, the first and last day to judge, by default every day |
| `requirements-airflow.txt`, `.venv-airflow` | New: Airflow's own environment, every package pinned, apart from the project's two |
| `.github/workflows/ci.yml` | A job of its own that installs it and tests the two Airflow files |
| `docs/operations.md`, `README.md` | How to run it; a short section with a picture of the grid, and why it is not used for the mornings |

**Tests.** Both files load; the steps run in the order above; the day handed to each command is the day in the grid (Airflow names days in UTC, so a schedule kept in Israel time would hand over the day before); and each of the six rules has a test and a planted bug that the test must catch.

## Cost

$0 a month. A day's files are about 0.5 GB, so every day since 1 November is about 30 GB, and AWS's first 100 GB a month out to the internet are free. The disk holds one day's files at a time.

## On the Windows laptop, later

Airflow runs there inside WSL2, Windows' own Linux. The same files and the same start script are used. It needs the project cloned, an AWS sign-in on that laptop, and one setting raised so that chains are read side by side. It is worth the move only if a week's rebuild on the Mac proves too slow.

## Rejected

- **Docker on the Mac.** Airflow's guide asks for at least 4 GB for Docker, 8 GB ideally. The Mac has 8 GB in all.
- **Airflow for the live mornings.** From about $28 a month on a small server, about $241 managed by AWS, or a Mac that must be awake at 06:30.
- **Writing the rebuilt tables back to the archive.** Left out on the owner's word. It can be added as a last step that waits for a yes.
- **One run for a whole range.** It would write the report by itself, but give up the grid of days and Airflow's own way of running only the failed ones.
- **A second copy of the deal rule for the report.** The dbt models already hold it, checked against the published pages.

## Left as it is

The morning's runs, the site, the archive, the hand rebuild and `data/`'s present files. A day published on the site stays as published, whatever a rebuild finds.
