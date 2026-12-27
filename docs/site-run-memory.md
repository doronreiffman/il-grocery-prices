# Where the site run's memory goes (q85)

**Grade:** production quality for a portfolio piece: test-first, a planted bug for every rule, a fresh review before anything ships.

**Status:** approved by the owner on 12 December 2026, with the calls in its last section as written; its plan [site-run-memory-plan.md](site-run-memory-plan.md); built and deployed on 12 December 2026 (main 0536b6c); three mornings read, 13 to 15 December (the plan's R3 and R4), and on 15 December the owner picked more memory for the function, 4,096 MB, of the four options, with DuckDB's threads held at 2; deployed the same day (main 7651be8), its first morning read on 16 December (the plan's Deviations). The owner chose on 10 December 2026 to look before picking a fix, and on 12 December to look in Lambda. The calls this document makes are listed in its last section, and the owner can overturn any.

## Why

Lambda reports the site run's memory once a run, as its peak (`Max Memory Used` on the `REPORT` line). That peak rose from 1,816 MB on 3 December 2026 to 2,020 MB on 11 December (1,999 MB on 12 December), about 22 MB a day. At that pace it passes the owner's bar of 2,700 MB (3,500 since 24 December 2026) about 10 to 14 January 2027, and the function's 3,008 MB about 23 to 28 January. The history the run reads stops growing at 91 days, about 30 January, at about 3,100 MB on a straight line.

The run logs each step's seconds but not its memory, so which step grows is not known, and a fix chosen now would be a guess. The 600 MB DuckDB limit for the pass ([past-day-prices.md](past-day-prices.md), question 1) lowers only what DuckDB holds. Lambda's figure has also stood about 900 MB above the same build's peak on the Mac since November: 1,678 MB against 736 MiB on 12 November ([operations.md](operations.md), "Sizing"). What makes up that difference was never measured.

## Goal, non-goals, anti-goal

- **Goal:** each morning's log says, for each step of the site run, how much memory the process and the machine hold as the step ends. Three to five mornings then show which step sets the peak and which step grows.
- **Not in this change:** any fix. A proposal with each option's monthly cost goes to the owner after the readings. The five extraction runs are not measured: each already has a `REPORT` line of its own.
- **Anti-goal:** a measurement that stops, slows or changes the run. A reading that fails is written as null, and the run goes on.

## Approaches

- **In Lambda** (the owner's pick, 12 December): readings at each step's end, in the run's own log. They show the world Lambda's figure is taken in.
- **On the Mac:** rebuilds of real days at several lengths of history. No deploy, but it measures the process's resident memory only, the part that has never matched Lambda's figure.
- **Within Lambda, two ways.** A sampler, a thread reading memory every fraction of a second, would give each step's own peak, even one below an earlier step's. Readings at each step's end are simpler, and enough to say which step sets the peak: the process's highest mark rises in the step that raises it. This design takes the readings at each step's end.

## The design

1. **A reading** at each step's end, four figures in MiB (Lambda's unit), rounded to whole:
   - `peak`: the process's highest resident memory so far (`resource.getrusage`'s `ru_maxrss`, kilobytes on Linux);
   - `now`: its resident memory at that moment (`VmRSS` in `/proc/self/status`);
   - `used`: the machine's memory in use (`MemTotal` less `MemFree` in `/proc/meminfo`);
   - `cache`: the machine's file cache (`Cached` in `/proc/meminfo`).

   The last two are there because what Lambda counts in `Max Memory Used`, file cache or not, is not known (UNVERIFIED), and the run writes about 26,000 pages and 91 days of tables to `/tmp`. Whether Lambda's sandbox shows `/proc/meminfo` as a machine of the function's size is also not known (UNVERIFIED). A figure that cannot be read is null.
2. **The steps:** the run's own (`fetch`, `build`, `check`, `guard`, `upload`, `total`), the build's (`scoring`, `pass`, `words`), and a new one, `history`: the history load (`shopper.history.load`) and the covered registry (`shopper.history.covered`), whose read of the listings is the first read of all 91 days' tables, neither timed nor measured today. It gets its seconds as well. (Corrected at the final review, 12 December 2026: the step was first `load` alone, which reads only each table's report.) Without it, its memory would show under `scoring`, which starts to do work of its own in mid-December.
3. **Where it goes:** a log line as each step ends, beside its seconds line (`memory <step>: peak N, now N, used N, cache N MiB`), so a run Lambda stops for memory still leaves the steps it finished; and the summary line's `memory`, beside `seconds`.
4. **The first morning on it:** the `total` reading's `peak`, and the highest `used` of the ten readings, set against the `REPORT` line's `Max Memory Used`, to learn which of them Lambda counts. (Corrected at the final review, 12 December 2026: `used` is a moment, not a peak, so the highest of the ten, not `total`'s.) Then three to five mornings, read with the rest of the morning; then the proposal.

## Cost

Reading these files takes microseconds a step, and the log gains about eleven short lines a day: about $0 a month. The deploy goes out on the owner's go, finished before 06:30 Israel time or started after the 11:48 check (better after the site run). New code reaches the site with the next day's run.

## Left to the builder

- The module's name and place.
- How the build hands its readings to the handler (in its outcome, as it hands `seconds`).
- The test seams: a reader passed in, so no test reads the real machine.

## Calls this document makes

- Readings at each step's end, not a sampler.
- The new `history` step, with its seconds.
- The machine's `used` and `cache` beside the process's two figures.
- The readings stay after the look: they cost nothing, and the memory is read each morning until the history is full.
