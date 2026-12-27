"""The names commands (docs/product-names-plan.md, call 10), run by hand on the owner's Mac from a worktree, never in
the site run:

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data searches <command>

    draw --registry <covered.parquet> --exclude <file>      the draw, the six files for Cursor and the prompt
    load --answers <six files> --model-shown <text> --cursor-version <text> --on <YYYY-MM-DD>
                                                            Cursor's answers checked; freeze.json, its SHA-256 printed
    freeze                                                  freeze.json put in the archive, once (the owner's go)
    rate                                                    30 tuning searches into rate.csv, for a yes or no

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data score <options>

    --rows A,B[,C] --half tuning --checkout <path> [--extras <run folder> [--release <release file>]]
                                                            the half scored (`names.score`), the scoring written under
                                                            names/scorings/, the table and the misses printed; row C
                                                            on the model's names in the run's readings.jsonl, the
                                                            English ones shown as the site shows them under the release
    --rows A,B,C --half held_out --checkout <path> --extras <shown run> --release <release file>
        --again <run> --again <run> --sample <run> --sample <run>
                                                            the held-out half, scored once: every row the scorecard
                                                            needs, in one scoring
    --put <scoring file>                                    the scoring put in the archive, once (the owner's go)

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data inputs <command>

    grow --day <YYYY-MM-DD>                                 the day's registry and price files, as synced, into
                                                            names/snapshot.jsonl.gz; what grew printed
    remove <barcode> <text> --reason <text>                 the text taken from the product's inputs for good, dated
                                                            by the Israel day, its reason kept for the run's record

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data batch <options>

    --model opus|sonnet|haiku --products tuning|held-out|sample|all|pending --max-usd <dollars>
        [--role shown|brands|compare] [--slice <n>] [--dry-run] [--read-all]
                                                            the model's readings (`names.batch`), a paid step on the
                                                            owner's go; --dry-run counts the input (free) and prints
                                                            the three figures and the workspace that would pay
    --role check --checks <shown run> --against <brands run> --model opus --max-usd <dollars> [--slice <n>] [--dry-run]
                                                            a check of the shown run's names (`names.check`), a paid
                                                            step too: those whose words are not the brands run's
    --collect <run folder>                                  a waiting run's batch collected, then its remaining slices
                                                            sent under what is left of its --max-usd (the owner's go)
    --collect <run folder> --max-usd <dollars>              a stopped run gone on with: the products left sent under
                                                            a new ceiling, on all the run spends (the owner's go)

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data tune <command>

    report <run folder>                                     a tuning run's report (`names.tune`), printed; it writes
                                                            nothing

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data release <command>

    merge <shown run>                                       the complete names.jsonl and the run's snapshot written
                                                            into its folder
    put-run <run>                                           the run's files put in the archive, once (the owner's go)
    held <shown run> <brands run> [--check <check run>]     the held count, then the barcodes, one a line; before
                                                            them, with a check, what it says of the names it was sent
    make --shown-run <run> --brands-run <run> --check <run> [--shown] [--scorecard <file>] [--unhold <csv>]
        [--hold <barcode>]...                               a draft release, names on, in names/drafts/, the names the
                                                            check held back held too and its counts printed first
    change <release file> [--unhold <csv>] [--hold <barcode>]... [--off] [--scorecard <file>]
                                                            a draft over the same files, in names/drafts/, shown or
                                                            search-only as that release is; --scorecard adds that file
    put <draft>                                             the draft put as a release, its id the upload's (the
                                                            owner's go)
    show <release file>                                     the release's id, names on, shown, held count and files

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data read <command>

    draw <shown run> <brands run>                           the 200 products of the read (`names.read`), in draw.json
        [--draw 2 --check <check run>]                      a second 200 of the same run, once a model has checked its
                                                            names, those it held back left out
    page <shown run> [--draw N]                             read.html, a page to mark the 200 on; marks-owner.csv,
                                                            empty, when there is none
    data <shown run> [--draw N]                             read-data.json, the same content for the two readers, whose
                                                            answers go in marks-<reader>.csv
    list <shown run> --readers <a> <b> [--draw N]           the owner's list: the names either reader calls wrong and
                                                            20 random others, printed; owner-answers.csv with those
                                                            rows, empty, when there is none
    tally <shown run> --readers <a> <b> [--draw N]          the marks by reader, the owner's answers and the result
    put <shown run> --readers <a> <b> [--draw N]            the marks put in the archive, once (the owner's go)

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data review <command>

    page <shown run> <brands run> [--release <file>]        review.html, the held products with both brands
    template <shown run> <brands run> [--release <file>]    review.csv, or review-<release id>.csv, for --unhold

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data scorecard <command>

    make --scoring <held-out scoring> --release <release file> --check <check run> --readers <a> <b> --misses <file.md>
                                                            the public summary of the one held-out scoring
                                                            (`names.scorecard`), in names/scorecards/, then the document
                                                            of misses; the summary printed; nothing remote
    put <scorecard file>                                    the scorecard put in the archive, once (the owner's go)

`--half held_out` is scored once, every row in one record, since looking spends it (docs/product-names.md, section 8).
So the command takes it only whole: rows A, B and C exactly, `--extras` the shown run, `--release`, `--again` twice and
`--sample` twice; with any of them missing it is refused, what is missing named, before anything is read, and before the
other refusals of what goes with what. It is refused too, before the freeze is read, when any file under
names/scorings/ is a held-out scoring already, the file named; the tuning half's there do not count. `--again` and
`--sample` are refused with the tuning half. The rows, by key, in the order printed (`_held_out_rows`):

    A, B, C         as in the tuning half
    C2, C3          the `--again` runs, in the order given: the shown run's model asked again over the held-out
                    products, under its prompt and schema. The names of row C, every held-out product's replaced by
                    that run's; a product the run has no reading of has no name, never the first reading's. The
                    release says which English names are shown, as in row C
    sample <model>  a row a model: the shown run's, then those of the `--sample` runs in the order given, each a
                    comparison run of `names batch --products sample` or a full run of role "brands", under the shown
                    run's prompt and schema, of two other models. The model's names of the sample's products alone
                    (`names.batch.choose`, over the shown run's own snapshot); no English counted as shown

Each run is read through `names.release.run_of`, so one that did not end "sent", or whose readings are not of its
record's role and fingerprints, is refused; one that is not what its option takes is refused with the rule; and nothing
is scored. Each row's names are its own in its lists and in its misses' causes, and each run's counts are printed, each
saying what it is of. A command of this half that stops names no search and no product (`names.score`), so the refusals
of `--release` that name one on the tuning half give the count, or the file, alone. The scoring holds, beside a tuning
scoring's fields, `runs`: for each row with names its run's id, its readings.jsonl's SHA-256 and its model; "names", how
many products the row files names of from that run (row C's own; for C2 and C3, of the held-out products; for a sample
row, of the sample); "failing", how many lines of that whole file fail a check; and for a sample row "products", the
sample's size.

The scoring's file is written whole (`names.inputs.write_whole`) before the table is printed, so neither a stop
mid-write nor a report that fails leaves a part of it or loses it. `--put` takes only a scoring, a JSON object whose
"made" is an ISO time with its zone and whose "id" is of `collector.run.new_run_id`'s form for a scoring (SCORING_ID:
HHMMSSZ-score- and four lower-case hex digits): any other file stops with a plain line, nothing put and the archive not
asked for.

`score` reads the freeze (freeze.json, only at its committed SHA-256) and the registry of its day, refused unless its
SHA-256 is the freeze's; the checkout is row A's, a detached worktree of commit 7ff9faf, refused at any other commit
(compared in full, `names.score.ROW_A_SHA`) or with anything uncommitted (`git status --porcelain` not empty); and the
scorer's own checkout, whose commit the scoring names, is refused with anything uncommitted in offline/ or src/. The
scoring's file mirrors its archive key: names/scorings/<the Israel day it was made>/<its id>.json. `--rows` takes A, B
and C (A and B when not given); row C needs `--extras`, a run's folder whose readings.jsonl gives the model's names
(`names.score.run_readings` and `run_extras`), and `--extras` needs row C, each refused after what the held-out half
needs and before anything is read. A scoring with row C names its run: the folder's name and its readings.jsonl's
SHA-256. `--release`, a release file (`shopper.release.read_release`), says which of those English names the site
shows, since only a shown one may say a product is without a thing (`shopper.looser.fits_without`); with none given,
none is shown. It needs `--extras`, refused in the same place, and the scoring names it too: its id and its file's
SHA-256. It is refused, both files named, when its first readings file, the shown run's, is not the run's
readings.jsonl by SHA-256, when its names are off or not shown, and when its names file (its local copy under --data,
read by `names.release.previous_names`, which holds it to the release's SHA-256) names a product the run's readings do
not, as after a monthly run: row C would not be the site's search.

`inputs` keeps the model's inputs in names/snapshot.jsonl.gz (`names.inputs`): `grow` reads the day's registry, refused
when the day has none, and the day's price files under raw/, and adds what the snapshot lacks; `remove` records the
owner's removal in the snapshot itself. Each writes the snapshot whole (`names.inputs.write_whole`), so a stop
mid-write leaves the last one, its removals with it.

`batch` reads the snapshot, the freeze for "tuning", "held-out" and "sample", and, for a run of role "shown" or "brands"
without --read-all, what the released runs of that role have read (`names.release.last_readings`): "pending" is every
other product, and a run of another prompt than theirs is refused. The run's record names each file read, with its
SHA-256. `--role` is "compare" unless given, and `--slice` SLICE_CAP. It refuses before the key is read: `--collect`
with any other option than a stopped run's new `--max-usd` (a run taken on sends under its own arguments), no `--model`
or `--products`, `--read-all` with products other than "all" (it reads every product again), "pending" for a run of a
role no release names, and every refusal of `names.batch.refuse`, the checkout's status read over its whole tree. Each
run writes under names/runs/ (`names.batch.run_folder`), and its folder is printed before anything is sent, so a run
that ends on an API error or a Ctrl-C, with a traceback and no last line, can still be found. `--role check` reads its
two runs as `release` does and its products' inputs from the shown run's own snapshot copy, refused unless its SHA-256
is the record's, never the living snapshot; it chooses its products itself (`names.check.to_check`), so --products
and --read-all are refused with it, and --checks and --against with any other role.

`tune report` reads the freeze and the registry of its day, refused unless its SHA-256 is the freeze's, and the run's
record.json and readings.jsonl, refused unless it is a whole tuning run (`names.tune.refuse_run`). It is a group of
its own, dispatched before the commands of the other groups, whose last is `rate`.

`release` (`names.release`) reads runs under names/runs/ and the release files under names/releases/, whose newest is
the previous release: `merge` starts from its names file, unless its shown fingerprints are not the run's; `make`
carries its held list over, together with `held` over the two runs and the names a check of them holds back, less the
barcodes the --unhold file unholds (a CSV, `barcode,decision`, "show" unholding). Every release, shown or search-only,
is made with a check of its runs: `--check` is required, and refused unless it is a whole check of these very readings
(`names.check.check_of`). So a name in doubt that `merge` carries over from an earlier release was passed by that
release's check, or is held, or was unheld by hand. `make` prints the check's counts before the draft's line. `--hold`,
on `make` and `change`, holds a barcode by hand, once the --unhold file is applied, and is given once for each. Each
must have a reading in the names file the release names, for `make` the shown run's names.jsonl, for `change` the local
copy at the release's key, held to its SHA-256; one with none, or one the same command's --unhold file unholds, is
refused, and nothing is written. One held already changes nothing. `change` takes no `--shown`: a release file does not
name its check, so a shown release comes from `make --shown` alone, and a change leaves a release shown or search-only
as it was. `--scorecard`, on `make` and `change`, takes a scorecard alone, where `scorecard make` wrote it, since a
release's files are locked with it; `change` adds it to a release that names none, and a release that names another is
refused, since a changed release replaces no file. `make` and `change` write a draft,
names/drafts/<the Israel day it was made>.json, with the id that day would give, and ask nothing of the archive. `put`
alone puts a release file: it reads the draft's run records, each of the role the release gives it and with the prompt,
schema and model its fingerprints give that role, then lists the archive's releases, refuses a draft made over another
than the newest, issues the id anew from the upload's own time, so a draft's id never reaches the archive, puts the file
last and writes the same bytes to names/releases/<id>.json.

`read` and `review` (`names.read`) keep their files in a folder a shown run, names/read/<its id>/, never under site/,
and a second draw's in names/read/<its id>-2/. They read the runs as `release` does, the snapshot from the shown run's
own copy, refused unless its SHA-256 is the record's, and the registry of that snapshot's newest day, refused when it is
not there. `read draw` leaves out the trial's products (names/trial-exclude.txt), both halves of the frozen test's,
those held over the two runs, every other run's draws and the same run's earlier one; it reads the halves alone, and
prints and writes no search. The same draw again is fine, another over it refused. `--draw 2` needs the first draw made
and `--check`, a check run of the two runs, refused as `release make` refuses one, and when it held nothing back; it
leaves out the names held back too, and its draw.json names the check run, its model and how many it held. It reads the
first draw's file as the later `read` commands read theirs (`_draw_of`): refused when it is another run's or another
draw's, or when the run's readings have changed since. No command writes over a CSV that is there: it leaves it and
says so.
`--readers` names two different models of READERS, neither the one that wrote the names nor the one that checked them,
each with its marks file in the draw's folder. `read list`, `read tally` and `read put` each make the owner's list from
those marks again, so answers to another list are refused. `read tally` ends by saying that the notes go in as typed and
stay ten years, while they can still be changed; `read put` checks and tallies the marks, says the same and reaches the
archive last. A read that failed or is void is put too, and an open one is refused: its answers can still change.
`review`'s `--release` narrows the held list to what that release still holds.

`scorecard make` takes the held-out scoring alone, whole, and refuses anything it was not made with: another release or
freeze, by SHA-256, a run whose readings or record have changed since, a check of other runs. It reads the two draws of
the read as `read tally` does, both of them, refuses an open one, and reads the registry of the shown run's day as the
read's pages do. Every refusal comes before the first write: the document of misses at `--misses`, a Markdown file
outside --data, which may be written over, then names/scorecards/<the Israel day>/<its id>.json, which may not.
`scorecard put` puts that file at the key its path mirrors, and refuses a file that is no scorecard, or that is not
where `make` wrote it, before the archive is asked, and one whose scoring the archive does not hold.

`--data` (default `data`) is the main checkout's `data/`, and every file a command writes but the document of misses is
under its `names/`, the test searches' under `names/searches/`. The registry is a `covered.parquet` in its
`date=YYYY-MM-DD` folder, as the build writes it and `scripts/sync.sh` copies it. The trial's list is its 50 barcodes,
one a line, each in the registry (`names.searches.read_exclude`). `freeze`, `score --put`, `release put-run`, `release
put`, `read put` and `scorecard put` reach the archive only through `names.archive.archive_store`, the expected user's
ARN from the environment or from the main checkout's `scripts/local.env`, beside `--data`.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from collector.run import new_run_id
from names.archive import NoArn, WrongBucket, WrongCaller, archive_store
from names.batch import (CHECK, COMPARE, KINDS, MODELS, NAMING, READINGS, RECORD, ROLE_MODEL, ROLES, SLICE_CAP, STOPPED,
                         WAITING, WORKSPACE_HEADER, BadReadings, Refused, choose, client, collect, read_readings,
                         refuse, run, run_folder, waiting)
from names.check import CHECKING, DOUBTFUL, FITS, check_of, checking, held_back, never_sent, to_check
from names.inputs import (EMPTY, BadSnapshot, CannotRemove, grow, makers_of_day, read_snapshot, remove,
                          write_snapshot, write_whole)
from names.read import (ANSWERS_CSV, DRAW, DRAWS, FOLDER, OPEN, OWNER_CSV, READERS, STAYS, AlreadyRead, BadMarks,
                        answers_template, by_pair, draw_body, draw_read, list_report, marks_body, marks_csv,
                        marks_template, owner_list, put_marks, read_answers, read_data, read_marks, read_name,
                        read_page, review_csv, review_page, review_template, tally, tally_report)
from names.release import SNAPSHOT as RUN_SNAPSHOT
from names.release import (BRANDS, NAMES, SHOWN, BadRelease, FileReplaced, NotLater, ReleaseRefused, _israel_day,
                           _marks, _newest_day, changed, check_records, draft_path, held, held_by_hand, last_readings,
                           local_ids, local_release, make_release, merge_into, named, newest, previous_names,
                           put_release, put_run, read_release, release_body, release_id, run_of, stored_ids, unheld)
from names.score import (ROW_A_COMMIT, ROW_A_SHA, AlreadyScored, FirstStepDiffers, HeldOutFailed, RowAFailed,
                         put_scoring, report, run_extras, run_readings, score, scoring_body, scoring_key, weights)
from names.scorecard import (ScorecardRefused, held_out_scorings, misses_doc, put_key, put_scorecard, refuse_misses,
                             refuse_scoring, runs_of, scorecard, scorecard_body, scorecard_key)
from names.scorecard import report as scorecard_report
from names.searches import (GROK_PROMPT, HELD_OUT, RATE, RATE_SEED, TUNING, AlreadyFrozen, BadAnswerFile, BadExclude,
                            NotTheFreeze, ShortDraw, draw, freeze_body, grok_files, halves, load, ordered, put_freeze,
                            read_exclude, read_freeze, source1)
from names.tune import NotATuningRun, refuse_run
from names.tune import report as tune_report
from shopper.history import covered_path, read_covered
from shopper.readings import BadNamesFile
from shopper.release import MARKS, RELEASED, SCORECARD, FileRef

_DAY_FOLDER = re.compile("date=([0-9]{4}-[0-9]{2}-[0-9]{2})")
ROWS = ("A", "B", "C")     # C is scored on a run's readings (--extras)
DEFAULT_ROWS = ("A", "B")
AGAIN_ROWS = ("C2", "C3")  # the held-out half's, of the --again runs in order; a --sample run's is "sample <model>"
AGAIN_TAKES = {"held-out": COMPARE}                      # the role of a run --again takes, by its products
SAMPLE_TAKES = {"sample": COMPARE, "all": BRANDS}        # and of one --sample takes
SCORING_ID = re.compile("[0-9]{6}Z-score-[0-9a-f]{4}")   # collector.run.new_run_id(made, "score")
SCORER = Path(__file__).resolve().parents[2]      # the scorer's own checkout: offline/names/ is two folders down
SCORER_PATHS = ("offline", "src")                 # where its code is
SNAPSHOT = Path("names") / "snapshot.jsonl.gz"     # the model's inputs, under --data
ISRAEL = ZoneInfo("Asia/Jerusalem")
QUESTIONS = {**dict.fromkeys(ROLES, NAMING), CHECK: CHECKING}      # what a waiting run asks, by its record's role
UNREAD_HALVES = (TUNING, HELD_OUT)                 # the frozen test's halves whose products no read draws


class Stop(Exception):
    """A command's inputs refused."""


# What stops a command with its message and exit code 1.
STOPS = (Stop, AlreadyFrozen, BadAnswerFile, BadExclude, NotTheFreeze, ShortDraw, NoArn, WrongBucket, WrongCaller,
         BadMarks, AlreadyRead, AlreadyScored, FirstStepDiffers, RowAFailed, HeldOutFailed, BadSnapshot,
         CannotRemove, FileNotFoundError, Refused, BadReadings, NotATuningRun, ReleaseRefused, BadRelease, NotLater,
         ScorecardRefused)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _local_env(data: Path) -> Path:
    """The main checkout's scripts/local.env, beside --data."""
    return data.absolute().parent / "scripts" / "local.env"


def _draw(args, folder: Path) -> None:
    day = _DAY_FOLDER.fullmatch(args.registry.parent.name)
    if day is None:
        raise Stop(f"{args.registry}: not in a date=YYYY-MM-DD folder, where the build writes a registry")
    registry, trial = args.registry.read_bytes(), args.exclude.read_bytes()
    covered = read_covered(args.registry)
    exclude = read_exclude(trial, covered)
    removed = len(covered.keys() & exclude)   # the registry's products left out of the draw
    s1, s2 = draw(covered, exclude)
    folder.mkdir(parents=True, exist_ok=True)
    sample = {"registry": str(args.registry.resolve()), "registry_day": date.fromisoformat(day[1]).isoformat(),
              "registry_sha256": _sha256(registry), "exclude_sha256": _sha256(trial), "excluded": removed,
              "source1": s1, "source2": s2}
    (folder / "sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1) + "\n")
    for n, body in enumerate(grok_files(covered, s2), 1):
        (folder / f"grok-{n}.json").write_bytes(body)
    (folder / "prompt.txt").write_text(GROK_PROMPT + "\n")
    print(f"{len(s1)} products for source 1 ({len(source1(covered, s1))} searches), "
          f"{sum(len(codes) for codes in s2.values())} for source 2; the trial's {removed} left out of the registry's "
          f"{len(covered)}; "
          f"the prompt and the six files for Cursor in {folder}")


def _load(args, folder: Path) -> None:
    sample = json.loads((folder / "sample.json").read_text())
    registry = Path(sample["registry"])
    if _sha256(registry.read_bytes()) != sample["registry_sha256"]:
        raise Stop(f"{registry}: changed since the draw (its SHA-256 is not sample.json's); nothing was written")
    covered = read_covered(registry)
    s1, s2 = sample["source1"], sample["source2"]
    searches = source1(covered, s1) + load(args.answers, covered, s2)
    meta = {"model_shown": args.model_shown, "cursor_version": args.cursor_version, "on": args.on.isoformat(),
            "answers_sha256": [_sha256(path.read_bytes()) for path in args.answers],
            "registry_sha256": sample["registry_sha256"]}
    body = freeze_body(date.fromisoformat(sample["registry_day"]), covered, sample["exclude_sha256"], s1, s2, searches,
                       halves(covered, s1, s2), meta)
    (folder / "freeze.json").write_bytes(body)
    print(f"{len(searches)} searches in {folder / 'freeze.json'}; SHA-256 {_sha256(body)}")


def _freeze(args, folder: Path, environ, archive, now) -> None:
    body = (folder / "freeze.json").read_bytes()
    store = archive(environ, local_env=_local_env(args.data))
    key = put_freeze(store, body, now())
    print(f"put {key}, locked; SHA-256 {_sha256(body)}: commit it as names.searches.FROZEN_SHA256")


def _rate(folder: Path) -> None:
    frozen = read_freeze((folder / "freeze.json").read_bytes())
    tuning = {search.id: search for search in frozen.searches
              if search.source == 2 and frozen.halves[search.barcode] == TUNING}
    out = folder / "rate.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:   # the mark: Excel reads it as UTF-8
        writer = csv.writer(f)
        writer.writerow(["id", "product", "search", "would someone type this? (yes or no)"])
        for search in (tuning[found] for found in ordered(tuning, RATE_SEED)[:RATE]):
            writer.writerow([search.id, frozen.products[search.barcode]["title"], search.text, ""])
    print(f"{RATE} tuning searches in {out}: mark each yes or no")


def _git_head(path: Path) -> str:
    """The commit a git checkout is at, in full."""
    done = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True)
    if done.returncode != 0:
        raise Stop(f"{path}: not a git checkout ({done.stderr.strip()})")
    return done.stdout.strip()


def _git_status(path: Path, paths: Sequence[str] = ()) -> str:
    """git's short status (`--porcelain`) of the paths given, relative to the checkout, or of the whole tree when none
    is: empty when nothing there is uncommitted, untracked files included."""
    done = subprocess.run(["git", "-C", str(path), "status", "--porcelain", "--", *paths], capture_output=True,
                          text=True)
    if done.returncode != 0:
        raise Stop(f"{path}: not a git checkout ({done.stderr.strip()})")
    return done.stdout


def _listed(status: str) -> str:
    """A short status's lines on one line."""
    return "; ".join(status.splitlines())


def _counted(count: int, word: str) -> str:
    """A count and its word, plural unless the count is one."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def _rows(text: str) -> list[str]:
    rows = text.split(",")
    if not set(rows) <= set(ROWS):
        raise argparse.ArgumentTypeError(f"{text!r}: the rows are A, B and C, comma-separated (C with --extras <run "
                                         "folder>)")
    return rows


def _scoring(path: Path, body: bytes, undone: str = "put") -> dict:
    """The scoring file's record; Stop, naming the file and what was not done, when it is not a scoring (the module's
    docstring)."""
    try:
        record = json.loads(body)
        made = datetime.fromisoformat(record["made"])
        if made.utcoffset() is None or not isinstance(record["id"], str):
            raise ValueError
        if not SCORING_ID.fullmatch(record["id"]):   # a key of the scoring's own: no "/" and no other form
            raise ValueError
    except (ValueError, TypeError, KeyError):   # not JSON or UTF-8, not an object, a field missing or of another kind
        raise Stop(f'{path}: not a scoring, which is a JSON object whose "made" is an ISO time with its zone and whose '
                   '"id" is a scoring\'s id (HHMMSSZ-score- and four lower-case hex digits); nothing was '
                   f'{undone}') from None
    return record


def _held_out_whole(args) -> None:
    """Stop, naming what is missing, for a held-out command that would not score every row (the module's docstring)."""
    needs = (("--rows A,B,C", args.rows == list(ROWS)), ("--extras <shown run>", args.extras is not None),
             ("--release <release file>", args.release is not None),
             ("--again <run> exactly twice", len(args.again) == len(AGAIN_ROWS)),
             ("--sample <run> exactly twice", len(args.sample) == 2))
    missing = [option for option, given in needs if not given]
    if missing:
        raise Stop("score: the held-out half is scored once, every row in one record (docs/product-names.md, section "
                   f"8: looking spends it): --half held_out needs {', '.join(missing)}; nothing was read")


def _held_out_once(data: Path) -> None:
    """Stop, naming the file, when a file under --data's names/scorings/ is a held-out scoring already."""
    found = held_out_scorings(data)
    if found:
        raise Stop(f"{found[0]}: the held-out half is scored already, and it is scored once (docs/product-names.md, "
                   "section 8: looking spends it); nothing was scored")


def _refuse_other_names(args, release, readings: Mapping, unlike: str) -> None:
    """Stop for a release whose names file names a product the run's `readings` do not (the module's docstring). On the
    held-out half neither this stop nor the names file's reader gives a barcode."""
    held_out, path = args.half == HELD_OUT, args.data / release.files["names"].key
    try:
        found = previous_names(args.data, release, release.fingerprints[SHOWN]).readings
    except ReleaseRefused as error:
        if held_out and isinstance(error.__context__, BadNamesFile):       # its words may give one
            raise Stop(f"{path}: breaks a names file's form; where is left out on the held-out half, where no stop "
                       "names a product; nothing was scored") from None
        raise
    unread = sorted(found.keys() - readings.keys())
    if unread:
        first = "" if held_out else f", {unread[0]} the first"
        raise Stop(f"{args.release}: its names file {path} names {_counted(len(unread), 'product')} that "
                   f"{args.extras / READINGS} does not{first}: {unlike}")


def _english(extras: Mapping, release) -> str:
    """How many of a row's names are shown in English, and by which release."""
    shown = sum(1 for extra in extras.values() if extra.shown)
    by = "" if release is None else f" by release {release.id}"
    return f"{_counted(shown, 'English name')} shown{by}"


def _compared(option: str, run_dir: Path, shown, takes: Mapping[str, str], alike: Sequence[str]):
    """The run `option` names, read as `run_of` reads the shown run's; Stop, the run and the rule named, unless its
    role is the one `takes` gives its products, and its fingerprints named in `alike` are the shown run's."""
    record = json.loads((run_dir / RECORD).read_text(encoding="utf-8"))
    products, role, marks = record["arguments"].get("products"), record["role"], _marks(record)
    if products not in takes or takes[products] != role:
        kinds = ", or of ".join(f"products {kind} and role {of}" for kind, of in takes.items())
        raise Stop(f"{run_dir}: a run of products {products} and role {role}: {option} takes a run of {kinds}; nothing "
                   "was scored")
    unlike = [name for name in alike if marks[name] != shown.marks[name]]
    if unlike:
        raise Stop(f"{run_dir}: its {' and '.join(unlike)} {'is' if len(unlike) == 1 else 'are'} not the shown run's; "
                   "nothing was scored")
    return run_of(run_dir, role)


def _filed(row: str, run, products: Collection[str], which: str, covered, release) -> tuple[dict, dict]:
    """The names a row files of `products` from the run's readings, and the row's entry in `runs`; its counts printed,
    `which` saying what the products are."""
    readings = {code: reading for code, reading in run.readings.items() if code in products}
    extras = run_extras(readings, covered, release)
    print(f"row {row}: of {which}, the model's names of {_counted(len(extras), 'product')} from {run.folder}, "
          f"{_english(extras, release)}, and {_counted(len(readings) - len(extras), 'reading')} of a product the "
          f"registry lacks left out; in that run's whole readings file, {_counted(run.failing, 'line')} failing a "
          "check left out")
    return extras, _run_entry(run, extras)


def _run_entry(run, extras: Mapping) -> dict:
    """A row's entry in `runs`, `extras` the names it files from the run (the module's docstring)."""
    return {**named(run), "model": run.marks["model"], "names": len(extras), "failing": run.failing}


def _held_out_rows(args, halves: Mapping[str, str], covered, first: Mapping, release) -> tuple[dict, dict]:
    """The held-out half's rows after C, each row's names by row, and the scoring's `runs` (the module's docstring);
    `first` is row C's names. Every run is held to its rules before any is filed."""
    shown = run_of(args.extras, SHOWN)
    again = [_compared("--again", folder, shown, AGAIN_TAKES, MARKS) for folder in args.again]
    if again[0].record["run"] == again[1].record["run"]:
        raise Stop(f"{again[0].folder} and {again[1].folder} are one run, {again[0].record['run']}: --again takes two; "
                   "nothing was scored")
    sample = [_compared("--sample", folder, shown, SAMPLE_TAKES, ("prompt", "schema")) for folder in args.sample]
    models = [run.marks["model"] for run in sample]
    if len({shown.marks["model"], *models}) != 1 + len(sample):
        raise Stop(f"--sample: {sample[0].folder} and {sample[1].folder} are of {', '.join(models)}: two different "
                   f"models, neither the shown run's {shown.marks['model']}; nothing was scored")
    try:
        snapshot = read_snapshot(_run_snapshot(shown))
    except BadSnapshot:          # its words are the line, a barcode among them
        raise Stop(f"{shown.folder / RUN_SNAPSHOT}: a line of no kind a snapshot holds; which is left out on the "
                   "held-out half, where no stop names a product; nothing was scored") from None
    held_out, sampled = (set(choose(kind, snapshot, halves)) for kind in ("held-out", "sample"))
    names, runs = {}, {"C": _run_entry(shown, first)}
    for row, run in zip(AGAIN_ROWS, again):
        which = f"the {_counted(len(held_out), 'held-out product')}"
        later, runs[row] = _filed(row, run, held_out, which, covered, release)
        names[row] = {code: extra for code, extra in first.items() if code not in held_out} | later
    for run in (shown, *sample):
        row, which = f"sample {run.marks['model']}", f"the sample's {_counted(len(sampled), 'product')}"
        names[row], entry = _filed(row, run, sampled, which, covered, None)
        runs[row] = entry | {"products": len(sampled)}
    return names, runs


def _score(args, environ, archive, now, head, status) -> None:
    if args.put is not None:
        body = args.put.read_bytes()
        record = _scoring(args.put, body)          # before the archive is asked for
        store = archive(environ, local_env=_local_env(args.data))
        key = put_scoring(store, scoring_key(datetime.fromisoformat(record["made"]), record["id"]), body, now())
        print(f"put {key}, locked")
        return
    if args.half is None or args.checkout is None:
        raise Stop("score: give --half and --checkout, or --put <scoring file>")
    if args.half == HELD_OUT:
        _held_out_whole(args)
    elif args.again or args.sample:
        raise Stop("score: --again and --sample give rows of the held-out half alone: give them with --half held_out; "
                   "nothing was read")
    if "C" in args.rows and args.extras is None:
        raise Stop("score: row C is scored on a run's readings: give --extras <run folder>; nothing was read")
    if args.extras is not None and "C" not in args.rows:
        raise Stop("score: --extras gives row C's names: add C to --rows; nothing was read")
    if args.release is not None and args.extras is None:
        raise Stop("score: --release says which of row C's English names are shown: give it with --extras <run "
                   "folder>; nothing was read")
    if args.half == HELD_OUT:
        _held_out_once(args.data)
    body = (args.data / "names" / "searches" / "freeze.json").read_bytes()
    frozen = read_freeze(body)
    registry = covered_path(args.data / "tables", frozen.registry_day)
    if _sha256(registry.read_bytes()) != frozen.meta["registry_sha256"]:
        raise Stop(f"{registry}: its SHA-256 is not the freeze's registry's; nothing was scored")
    at = head(args.checkout)
    if at != ROW_A_SHA:
        raise Stop(f"{args.checkout} is at {at}, not {ROW_A_SHA}: row A runs that commit's code; nothing was scored")
    edits = status(args.checkout)
    if edits:
        raise Stop(f"{args.checkout} has uncommitted changes ({_listed(edits)}): row A runs {ROW_A_COMMIT}'s code as "
                   "committed; nothing was scored")
    edits = status(SCORER, SCORER_PATHS)
    if edits:
        raise Stop(f"{SCORER} has uncommitted changes in offline/ or src/ ({_listed(edits)}): the scoring names the "
                   "scorer's commit, so commit them first; nothing was scored")
    covered = read_covered(registry)
    names, provenance = {}, {}
    if args.extras is not None:
        filed = (args.extras / READINGS).read_bytes()
        readings, failing = run_readings(filed)
        provenance = {"row_c_run": args.extras.resolve().name, "row_c_readings_sha256": _sha256(filed)}
        release = None
        if args.release is not None:
            released = args.release.read_bytes()
            try:
                release = read_release(released)
            except BadRelease as error:
                raise Stop(f"{args.release}: {error}; nothing was scored") from None
            readings_file, unlike = args.extras / READINGS, "row C would not be the site's search; nothing was scored"
            if release.files["readings"][0].sha256 != _sha256(filed):
                raise Stop(f"{args.release}: its first readings file is not {readings_file}, by SHA-256: {unlike}")
            if not release.names_on or not release.shown:
                hidden = "not shown" if release.names_on else "off"
                raise Stop(f"{args.release}: its names, of {readings_file}, are {hidden}: {unlike}")
            _refuse_other_names(args, release, readings, unlike)
            provenance |= {"row_c_release": release.id, "row_c_release_sha256": _sha256(released)}
        names["C"] = run_extras(readings, covered, release)
        print(f"row C: the model's names of {_counted(len(names['C']), 'product')} from {args.extras}, "
              f"{_english(names['C'], release)}; {_counted(failing, 'line')} failing a check and "
              f"{_counted(len(readings) - len(names['C']), 'reading')} of a product the registry lacks left out")
    if args.half == HELD_OUT:
        more, provenance["runs"] = _held_out_rows(args, frozen.halves, covered, names["C"], release)
        names |= more
    rows = [*args.rows, *(row for row in names if row not in args.rows)]
    scored = score(frozen, covered, args.half, rows, args.checkout, names)
    made = now()
    scoring_id = new_run_id(made, "score")
    provenance = {"freeze_sha256": _sha256(body), "registry_day": frozen.registry_day.isoformat(),
                  "registry_sha256": frozen.meta["registry_sha256"], "row_a_commit": at,
                  "scored_at": head(SCORER), **provenance}
    out = args.data / scoring_key(made, scoring_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    # before the table is made: a report that fails never loses the scoring
    write_whole(out, scoring_body(scored, args.half, made, scoring_id, provenance, weights(covered)))
    print(report(scored))
    print(f"the scoring in {out}: put it with --put {out}")


def _tune(args) -> None:
    """`names tune report <run>` (the module's docstring): it writes nothing."""
    frozen = read_freeze((args.data / "names" / "searches" / "freeze.json").read_bytes())
    registry = covered_path(args.data / "tables", frozen.registry_day)
    if _sha256(registry.read_bytes()) != frozen.meta["registry_sha256"]:
        raise Stop(f"{registry}: its SHA-256 is not the freeze's registry's; nothing was reported")
    record = json.loads((args.run / RECORD).read_text(encoding="utf-8"))
    filed = (args.run / READINGS).read_bytes()
    refuse_run(args.run, record, [line.barcode for line in read_readings(filed)], frozen.halves)
    readings, failing = run_readings(filed)
    print(tune_report(args.run, record, readings, failing, frozen, read_covered(registry)))


def _values(snapshot) -> int:
    return sum(map(len, snapshot.seen.values()))


def _grow(args) -> None:
    registry = covered_path(args.data / "tables", args.day)
    if not registry.is_file():
        raise Stop(f"{registry}: no registry for {args.day.isoformat()} (sync the day first); nothing was written")
    covered = read_covered(registry)
    makers, counts = makers_of_day(args.data / "raw", args.day, set(covered))
    path = args.data / SNAPSHOT
    before = read_snapshot(path.read_bytes()) if path.is_file() else EMPTY
    after, grew = grow(before, covered, makers, args.day)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, write_snapshot(after))
    print(f"{len(grew)} of the registry's {len(covered)} products grew, {_values(after) - _values(before)} values "
          f"added; {counts['files']} price files read ({counts['rows']} rows, {counts['placeholders']} placeholders "
          f"dropped), {counts['unreadable']} unreadable and passed over; the snapshot in {path}")


def _remove(args, now) -> None:
    path = args.data / SNAPSHOT
    snapshot = read_snapshot(path.read_bytes())
    day = now().astimezone(ISRAEL).date()
    write_whole(path, write_snapshot(remove(snapshot, args.barcode, args.text, args.reason, day)))
    print(f"removed {args.text!r} from {args.barcode} on {day.isoformat()} ({args.reason}): given leaves it out and "
          "grow never adds it back; the reason is kept for the run's record")


def _dollars(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except ArithmeticError:
        value = None
    if value is None or not value.is_finite() or value <= 0:
        raise argparse.ArgumentTypeError(f"{text!r}: --max-usd is a number of dollars above zero")
    return value


def _slice(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"{text!r}: --slice is a whole number above zero")
    return int(text)


def _batch_report(made) -> str:
    """What a batch run printed: a dry run's three figures and the workspace that would pay, or what was sent, spent,
    read and dropped."""
    record = made.record
    skipped = "; ".join(f"{count} {why}" for why, count in record["skipped"].items() if count)
    skipped = f" ({skipped} skipped)" if skipped else ""
    if made.figures is not None:
        found, workspace = made.figures, record["workspace"]
        pays = (f"the workspace that pays, as the counting endpoint names it: {workspace}" if workspace is not None
                else f"the counting endpoint's answer names no workspace (no {WORKSPACE_HEADER} header), so a run "
                     "that sends would stop before its first slice")
        return (f"{found.products} products to read{skipped}, {found.tokens:,} input tokens counted: about "
                f"${found.estimate:.2f} at the trial's cache pattern, ${found.no_cache:.2f} with no cache hit; a "
                f"reserve of ${found.reserve:.2f}; {pays}; nothing was sent")
    batches = len(record["batches"])
    outcomes = ", ".join(f"{count} {status}" for status, count in record["outcomes"].items() if count) or "none yet"
    dropped = "; ".join(f"{rule}: {count}" for rule, count in sorted(record["dropped"].items()))
    text = (f"{record['sent']} of {record['products']} products sent in {batches} batch{'' if batches == 1 else 'es'}"
            f"{skipped}; ${Decimal(record['spent_usd']):.2f} of ${Decimal(record['max_usd']):.2f} spent; answers: "
            f"{outcomes}; {record['dropped_answers']} dropped{f' ({dropped})' if dropped else ''}; {made.ended}; the "
            f"run in {made.folder}")
    if made.ended == WAITING:
        text += f"; when its batch ends: names batch --collect {made.folder}"
    elif made.ended.startswith(STOPPED):
        text += (f"; to go on with it: names batch --collect {made.folder} --max-usd <a new ceiling on all it spends, "
                 f"the ${Decimal(record['spent_usd']):.2f} spent included>")
    return text


def _batch(args, now, head, status, connect, sleep) -> None:
    """`names batch` (the module's docstring): the batch's checkout is the scorer's, SCORER, whose commit the record
    names."""
    if args.collect is not None:
        given = (args.model, args.products, args.role, args.slice, args.checks, args.against)
        if any(value is not None for value in given) or args.dry_run or args.read_all:
            raise Stop("--collect takes only the run folder, and a stopped run's new --max-usd: a run taken on sends "
                       "under its own arguments; nothing was sent")
        waited = waiting(args.collect, commit=head(SCORER), clean=not status(SCORER), max_usd=args.max_usd)
        print(_batch_report(collect(connect(), waited, sleep=sleep, question=QUESTIONS[waited.record["role"]])))
        return
    if args.role == CHECK:
        if args.products is not None or args.read_all:
            raise Stop("--role check takes its products from --checks: no --products and no --read-all; nothing was "
                       "sent")
        if args.checks is None or args.against is None or args.model is None:
            raise Stop("--role check needs --checks <shown run>, --against <brands run> and --model; nothing was sent")
    elif args.checks is not None or args.against is not None:
        raise Stop("--checks and --against go with --role check alone; nothing was sent")
    elif args.model is None or args.products is None:
        raise Stop("batch: give --model and --products, or --collect <run folder>; nothing was sent")
    if args.read_all and args.products != "all":
        raise Stop("--read-all reads every product again: give --products all; nothing was sent")
    model, role, cap = MODELS[args.model], args.role or COMPARE, args.slice or SLICE_CAP
    released = role in RELEASED
    if args.products == "pending" and not released:
        raise Stop("--products pending is what no release's run has read: give --role shown or --role brands; nothing "
                   "was sent")
    last, last_files = last_readings(args.data, role) if released and not args.read_all else ([], [])
    if role == CHECK:
        shown, brands = run_of(args.checks, SHOWN), run_of(args.against, BRANDS)
        snapshot, question = read_snapshot(_run_snapshot(shown)), checking(shown, brands)
        products = to_check(shown.readings, brands.readings)
    else:
        snapshot, question, halves = read_snapshot((args.data / SNAPSHOT).read_bytes()), NAMING, {}
        if args.products in ("tuning", "held-out", "sample"):
            halves = read_freeze((args.data / "names" / "searches" / "freeze.json").read_bytes()).halves
        products = choose(args.products, snapshot, halves, last, role)
    commit, clean = head(SCORER), not status(SCORER)
    refuse(clean=clean, max_usd=args.max_usd, dry_run=args.dry_run, role=role, model=model, last=last,
           read_all=args.read_all, question=question)
    made = now()
    arguments = {"model": args.model, "products": args.products,
                 "max_usd": None if args.max_usd is None else str(args.max_usd), "role": role, "slice": cap,
                 "dry_run": args.dry_run, "read_all": args.read_all,
                 "last_readings": [{"key": ref.key, "sha256": ref.sha256} for ref in last_files]}
    if role == CHECK:
        arguments |= {"checks": str(args.checks), "against": str(args.against)}
    folder, connected = run_folder(args.data, made), connect()
    if not args.dry_run:          # before anything is sent: a run that ends in a traceback prints no last line
        print(f"the run's folder: {folder}", flush=True)
    print(_batch_report(run(connected, products, snapshot, model, role, args.max_usd, folder, lambda: made,
                            commit=commit, clean=clean, read_all=args.read_all, dry_run=args.dry_run, last=last,
                            sleep=sleep, cap=cap, arguments=arguments, question=question)))


def _merge(args) -> None:
    """`names release merge <shown run>` (the module's docstring)."""
    found = run_of(args.run, SHOWN)
    release = local_release(args.data)
    previous = previous_names(args.data, release, found.marks)
    merge_into(args.run, previous, args.data / SNAPSHOT)
    if previous is not None:
        start = f"release {release.id}'s {len(previous.readings)}"
    elif release is not None:
        start = (f"no earlier release: release {release.id}'s shown fingerprints are not this run's, and no release "
                 "mixes two prompts' readings")
    else:
        start = "no earlier release"
    total = len(found.readings.keys() | (previous.readings.keys() if previous is not None else set()))
    print(f"{args.run / NAMES}: {total} readings, this run's {len(found.readings)} over {start}; "
          f"{_counted(found.failing, 'line')} failing a check left out; the snapshot it read copied beside it")


def _write_draft(data: Path, draft, made: datetime) -> Path:
    path = draft_path(data, made)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(release_body(draft))
    return path


def _draft_line(path: Path, draft) -> str:
    return (f"the draft {path}: names {'on' if draft.names_on else 'off'}, {'shown' if draft.shown else 'search-only'}"
            f", {len(draft.held)} held, over {draft.base or 'no earlier release'}; put it with names release put "
            f"{path}")


def _scorecard_ref(args) -> FileRef | None:
    """The key and SHA-256 of `--scorecard`, held to be a scorecard at its own path; None when it is not given."""
    if args.scorecard is None:
        return None
    body = args.scorecard.read_bytes()
    return FileRef(put_key(args.data, args.scorecard, body, "written"), _sha256(body))


def _make(args, now) -> None:
    """`names release make` (the module's docstring): a draft, nothing remote."""
    _scorecard_ref(args)                            # refused before anything is made
    shown, brands = run_of(args.shown_run, SHOWN), run_of(args.brands_run, BRANDS)
    check = check_of(args.check, shown, brands)
    unhold = None if args.unhold is None else args.unhold.read_bytes()
    made = now()
    draft = make_release(args.data, shown, brands, local_release(args.data), unhold, scorecard=args.scorecard,
                         show=args.shown, now=made, stored=local_ids(args.data), hold=args.hold,
                         checked=held_back(check))
    print(_check_line(check))
    print(_draft_line(_write_draft(args.data, draft, made), draft))


def _change(args, now) -> None:
    """`names release change` (the module's docstring): a draft over the same files, nothing remote."""
    base = read_release(args.release.read_bytes())
    cleared = set() if args.unhold is None else unheld(args.unhold.read_bytes(), base.held)
    by_hand = held_by_hand(args.data, base, args.hold, cleared)
    changes = {"held": (set(base.held) - cleared) | by_hand}
    if args.off:
        changes["names_on"] = False
    added = _scorecard_ref(args)
    if added is not None:
        changes["files"] = {**base.files, SCORECARD: added}
    made = now()
    try:
        draft = changed(base, made, local_ids(args.data), **changes)
    except FileReplaced as error:        # its own rule, which only a scorecard can break here
        raise Stop(f"{args.release}: it names a scorecard already, and {error}; nothing was written") from None
    print(_draft_line(_write_draft(args.data, draft, made), draft))


def _put(args, environ, archive, now) -> None:
    """`names release put <draft>` (the module's docstring): the one command that puts a release file."""
    draft = read_release(args.draft.read_bytes())
    check_records(args.data, draft)                 # before the archive is asked
    store = archive(environ, local_env=_local_env(args.data))
    ids = stored_ids(store)
    last = newest(ids)
    if last != draft.base:
        raise Stop(f"the archive's newest release is {last or 'none'}, and the draft was made over "
                   f"{draft.base or 'none'}: make the draft again over the newest; nothing was put")
    made = now()
    release = replace(draft, id=release_id(made, ids))
    key = put_release(store, release, made)
    local = args.data / key
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_bytes(release_body(release))
    print(f"put {key}, locked; the draft's id {draft.id} is not used; its copy in {local}")


def _show(args) -> None:
    """`names release show <release file>`: it reads nothing remote."""
    release = read_release(args.release.read_bytes())
    print(f"release {release.id}: names {'on' if release.names_on else 'off'}, "
          f"{'shown' if release.shown else 'search-only'}, {len(release.held)} held; made {release.made_at} over "
          f"{release.base or 'no earlier release'}")
    for name, found in sorted(release.files.items()):
        for ref in found if isinstance(found, list) else [found]:
            print(f"{name}: {ref.key} {ref.sha256}")


def _check_line(check) -> str:
    """What a check says of the names it was sent, each counted once, and how many in doubt it was never sent."""
    said = Counter(check.verdicts.values())
    sent = check.record["sent"]
    return (f"the check {check.record['run']} ({check.record['model']}): {sent} sent, {said[FITS]} {FITS}, "
            f"{said[DOUBTFUL]} {DOUBTFUL}, {sent - said[FITS] - said[DOUBTFUL]} not finished, "
            f"{len(never_sent(check))} never sent")


def _release(args, environ, archive, now) -> None:
    """`names release <command>` (the module's docstring)."""
    if args.command == "merge":
        _merge(args)
    elif args.command == "put-run":
        store = archive(environ, local_env=_local_env(args.data))
        for ref in put_run(store, args.run, now()).values():
            print(f"{ref.key} {ref.sha256}")
        print("each in the archive once, locked for ten years")
    elif args.command == "held":
        shown, brands = run_of(args.shown_run, SHOWN), run_of(args.brands_run, BRANDS)
        if args.check is not None:
            print(_check_line(check_of(args.check, shown, brands)))
        found = held(shown.readings, brands.readings)
        print(f"{len(found)} held: both runs name a brand, and the two differ once normalised")
        for code in found:
            print(code)
    elif args.command == "make":
        _make(args, now)
    elif args.command == "change":
        _change(args, now)
    elif args.command == "put":
        _put(args, environ, archive, now)
    else:
        _show(args)


def _run_snapshot(shown) -> bytes:
    """The shown run's own copy of the snapshot it read; Stop unless its SHA-256 is the record's."""
    path = shown.folder / RUN_SNAPSHOT
    body = path.read_bytes()
    if _sha256(body) != shown.record["sha256"]["snapshot"]:
        raise Stop(f"{path}: its SHA-256 is not the run's record's; nothing was written or sent")
    return body


def _read_sources(data: Path, shown):
    """What the pages and the draw read beside the shown run's readings (the module's docstring): the registry of the
    run's day, that day, and the run's own snapshot."""
    body = _run_snapshot(shown)
    day = _newest_day(body)
    if not (registry := covered_path(data / "tables", day)).is_file():
        raise Stop(f"{registry}: no registry for {day.isoformat()}, the run's day (sync the day first); nothing was "
                   "written")
    return read_covered(registry), day, read_snapshot(body)


def _read_folder(data: Path, shown, draw: int = 1) -> Path:
    return data / FOLDER / read_name(shown.record["run"], draw)


def _written(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_whole(path, text.encode("utf-8"))
    return path


def _csv_once(path: Path, text: str) -> None:
    """A CSV to fill in, with a byte-order mark, only when there is none: one there may hold marks."""
    if path.is_file():
        print(f"{path}: there already, left as it is")
        return
    try:
        _written(path, "\ufeff" + text)
    except OSError as error:
        raise Stop(f"{path}: cannot be written ({error.strerror})") from None
    print(f"{path}: written, empty; to edit it by hand use a text editor, since a spreadsheet may turn the barcodes "
          "into numbers")


def _read_draw(args) -> None:
    """`names read draw` (the module's docstring)."""
    if args.draw == 1 and args.check is not None:
        raise Stop("draw 1 takes no --check: it is the second draw's; nothing was written")
    if args.draw > 1 and args.check is None:
        raise Stop("draw 2 needs --check, the run in which a model checked the names; nothing was written")
    shown, brands = run_of(args.shown_run, SHOWN), run_of(args.brands_run, BRANDS)
    covered, day, _ = _read_sources(args.data, shown)
    if args.draw > 1:
        _draw_of(args.data, shown, 1)          # the first, whose products a second leaves out: the run's own
    folder = _read_folder(args.data, shown, args.draw)
    exclude = read_exclude((args.data / "names" / "trial-exclude.txt").read_bytes(), covered)
    split = read_freeze((args.data / "names" / "searches" / "freeze.json").read_bytes()).halves
    exclude |= {code for code, half in split.items() if half in UNREAD_HALVES}
    not_earlier = [_read_folder(args.data, shown, draw) for draw in DRAWS if draw >= args.draw]   # the run's own
    for path in folder.parent.glob(f"*/{DRAW}"):
        if path.parent not in not_earlier:
            exclude |= set(json.loads(path.read_bytes())["codes"])
    known = set(held(shown.readings, brands.readings))
    second, also = None, ""
    if args.draw > 1:
        check = check_of(args.check, shown, brands)
        doubtful, checker = held_back(check), check.record["model"]
        if not doubtful:
            raise Stop(f"{args.check}: the check held no name back, so a second draw would read the same names; "
                       "nothing was written")
        exclude |= doubtful
        second = {"draw": args.draw, "checker": checker, "held_back": {**named(check), "count": len(doubtful)}}
        also = (f"the {len(doubtful)} the check {check.record['run']} ({checker}) held back ({len(never_sent(check))} "
                "never sent to it), ")
    codes = draw_read(shown.readings, exclude, known)
    body = draw_body(codes, run_id=shown.record["run"], brands_run=brands.record["run"], registry_day=day,
                     readings_sha256=_sha256((shown.folder / READINGS).read_bytes()), second=second)
    path = folder / DRAW
    if path.is_file() and path.read_bytes() != body:
        raise Stop(f"{path}: holds another draw of this run; nothing was written")
    folder.mkdir(parents=True, exist_ok=True)
    write_whole(path, body)
    print(f"{len(codes)} of {len(shown.readings.keys() - exclude - known)} products drawn, in {path}: the trial's, "
          f"the frozen test's, the {len(known)} held, {also}and any earlier read's left out")


def _draw_of(data: Path, shown, draw: int) -> dict:
    """The run's draw of that number, from its file; Stop with none, or one of another run, of another number or made
    from other readings."""
    path = _read_folder(data, shown, draw) / DRAW
    if not path.is_file():
        raise Stop(f"{path}: no draw of this run: names read draw first; nothing was written or put")
    found = json.loads(path.read_bytes())
    holds = found["run"], found.get("draw", 1)
    if holds != (shown.record["run"], draw):
        raise Stop(f"{path}: holds draw {holds[1]} of run {holds[0]}, not draw {draw} of run {shown.record['run']}: a "
                   "file copied from another folder; nothing was written or put")
    if found["readings_sha256"] != _sha256((shown.folder / READINGS).read_bytes()):
        raise Stop(f"{shown.folder / READINGS}: not the readings the draw was made from; nothing was written or put")
    return found


def _drawn(args):
    """The shown run, the folder of the draw asked for and that draw (`_draw_of`)."""
    shown = run_of(args.shown_run, SHOWN)
    return shown, _read_folder(args.data, shown, args.draw), _draw_of(args.data, shown, args.draw)


def _read_pages(args) -> None:
    """`names read page` and `names read data` (the module's docstring)."""
    shown, folder, found = _drawn(args)
    covered, _, snapshot = _read_sources(args.data, shown)
    content = (found["codes"], covered, snapshot, shown.readings)
    if args.command == "data":
        text = json.dumps(read_data(*content), ensure_ascii=False, indent=1) + "\n"
        print(f"the readers' data in {_written(folder / 'read-data.json', text)}")
        return
    page = _written(folder / "read.html", read_page(*content, run_id=shown.record["run"]))
    print(f"the read's page in {page}: open it in a browser, mark every product, then copy its CSV")
    _csv_once(folder / OWNER_CSV, marks_template(found["codes"]))


def _marked(args):
    """What `names read list`, `tally` and `put` start from: the shown run, the draw's folder and the draw, the two
    readers' marks by name and the owner's list. Stop for a reader who may not read (the module's docstring)."""
    shown, folder, found = _drawn(args)
    first, second = args.readers
    if first == second:
        raise Stop(f"--readers: two different models, not {first} twice; nothing was written or put")
    for reader in args.readers:
        for model, did in ((shown.record["model"], "wrote"), (found.get("checker"), "checked")):
            if READERS[reader] == model:
                raise Stop(f"--readers: {reader} ({model}) {did} the names, so it does not read them; nothing was "
                           "written or put")
    codes = found["codes"]
    marks = {reader: read_marks(codes, folder / marks_csv(reader)) for reader in args.readers}
    return shown, folder, found, marks, owner_list(codes, marks[first], marks[second])


def _read_list(args) -> None:
    """`names read list` (the module's docstring)."""
    shown, folder, found, marks, (flagged, spot) = _marked(args)
    covered, _, snapshot = _read_sources(args.data, shown)
    products = read_data(found["codes"], covered, snapshot, shown.readings)["products"]
    print(list_report(products, marks, flagged, spot))
    _csv_once(folder / ANSWERS_CSV, answers_template(found["codes"], [*flagged, *spot]))


def _read_tally(args, environ, archive, now) -> None:
    """`names read tally`, which writes nothing, and `names read put`, which goes on to the archive last (the module's
    docstring)."""
    shown, folder, found, marks, listed = _marked(args)
    answers = read_answers(found["codes"], folder / ANSWERS_CSV, *listed)
    counted = tally(marks, answers)
    if args.draw > 1:
        print(f"draw {args.draw}, of the names left after a check by {found['checker']}")
    print(f"{tally_report(counted, len(found['codes']))}\n{STAYS}", flush=True)
    if args.command == "tally":
        return
    if counted.result == OPEN:
        raise Stop("an open read is not put: its answers can still change, and the record cannot; nothing was put")
    made, run_day = now(), _israel_day(shown.record["made"])
    body = marks_body(found, marks, answers, run_day=run_day, made=made)
    store = archive(environ, local_env=_local_env(args.data))
    print(f"put {put_marks(store, run_day, shown.record['run'], args.draw, body, made)}, locked")


def _read(args, environ, archive, now) -> None:
    """`names read <command>` (the module's docstring)."""
    if args.command == "draw":
        _read_draw(args)
    elif args.command in ("page", "data"):
        _read_pages(args)
    elif args.command == "list":
        _read_list(args)
    else:
        _read_tally(args, environ, archive, now)


def _review(args) -> None:
    """`names review <command>` (the module's docstring)."""
    shown, brands = run_of(args.shown_run, SHOWN), run_of(args.brands_run, BRANDS)
    covered, _, snapshot = _read_sources(args.data, shown)
    codes, release_id = held(shown.readings, brands.readings), None
    if args.release is not None:
        release = read_release(args.release.read_bytes())
        codes, release_id = [code for code in codes if code in release.held], release.id
    folder = _read_folder(args.data, shown)
    if args.command == "page":
        page = _written(folder / "review.html", review_page(codes, covered, snapshot, shown.readings, brands.readings,
                                                            run_id=shown.record["run"], release_id=release_id))
        print(f"the review page in {page}: {_counted(len(codes), 'held product')}; its CSV's text goes in "
              f"{review_csv(release_id)}")
        return
    order = [code for group in by_pair(codes, shown.readings, brands.readings) for code in group]
    _csv_once(folder / review_csv(release_id), review_template(order))


def _reads(args, shown) -> list[tuple[dict, object]]:
    """Each draw of the shown run's read and its tally, loaded and counted as `names read tally` does."""
    found = []
    for draw in DRAWS:
        asked = argparse.Namespace(data=args.data, shown_run=shown.folder, readers=args.readers, draw=draw)
        _, folder, drawn, marks, listed = _marked(asked)
        found.append((drawn, tally(marks, read_answers(drawn["codes"], folder / ANSWERS_CSV, *listed))))
    return found


def _scorecard(args, environ, archive, now) -> None:
    """`names scorecard <command>` (the module's docstring)."""
    if args.command == "put":
        body = args.scorecard.read_bytes()
        key = put_key(args.data, args.scorecard, body)          # before the archive is asked
        store = archive(environ, local_env=_local_env(args.data))
        print(f"put {put_scorecard(store, key, body, now())}, locked")
        return
    refuse_misses(args.data, args.misses)
    body, released = args.scoring.read_bytes(), args.release.read_bytes()
    freeze = (args.data / "names" / "searches" / "freeze.json").read_bytes()
    scoring = _scoring(args.scoring, body, "written")
    try:
        release = read_release(released)
    except BadRelease as error:
        raise Stop(f"{args.release}: {error}; nothing was written") from None
    refuse_scoring(args.scoring, scoring, _sha256(released), _sha256(freeze))
    frozen, runs = read_freeze(freeze), runs_of(args.data, scoring, release)
    check, reads = check_of(args.check, runs.shown, runs.brands), _reads(args, runs.shown)
    covered, day, _ = _read_sources(args.data, runs.shown)
    made = now()
    card_id = new_run_id(made, "scorecard")
    card = scorecard(scoring, _sha256(body), release, runs, check, reads, frozen, covered, day,
                     len(held_out_scorings(args.data)), made, card_id)
    out, text, misses = args.data / scorecard_key(made, card_id), scorecard_report(card), misses_doc(scoring, frozen)
    if out.exists():
        raise Stop(f"{out}: there already; nothing was written")
    write_whole(args.misses, misses.encode("utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    write_whole(out, scorecard_body(card))
    print(f"{text}\n\nthe misses in {args.misses}; the scorecard in {out}: put it with names scorecard put {out}")


def main(argv: list[str] | None = None, environ=os.environ, archive=archive_store,
         now=lambda: datetime.now(timezone.utc), head=_git_head, status=_git_status, connect=client,
         sleep=time.sleep) -> int:
    parser = argparse.ArgumentParser(prog="names", description="The names work on the Mac, never in the site run.")
    parser.add_argument("--data", type=Path, default=Path("data"),
                        help="the main checkout's data/; every file a command writes is under its names/")
    groups = parser.add_subparsers(dest="group", required=True)
    commands = groups.add_parser("searches", help="the test searches").add_subparsers(dest="command", required=True)
    drawing = commands.add_parser("draw", help="draw the products; write the six files for Cursor and the prompt")
    drawing.add_argument("--registry", type=Path, required=True, help="a covered.parquet in its date=YYYY-MM-DD folder")
    drawing.add_argument("--exclude", type=Path, required=True, help="the trial's barcodes, one a line")
    loading = commands.add_parser("load", help="check Cursor's answers and write freeze.json")
    loading.add_argument("--answers", type=Path, nargs=6, required=True, metavar="FILE",
                         help="the answers to grok-1.json to grok-6.json, in that order")
    loading.add_argument("--model-shown", required=True, help="the model as Cursor shows it")
    loading.add_argument("--cursor-version", required=True)
    loading.add_argument("--on", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD",
                         help="the day of the session in Cursor")
    commands.add_parser("freeze", help="put freeze.json in the archive, once (the owner's go)")
    commands.add_parser("rate", help="30 tuning searches into rate.csv, for the owner's yes or no")
    scoring = groups.add_parser("score", help="score a half of the test searches, or put a scoring")
    scoring.add_argument("--rows", type=_rows, default=list(DEFAULT_ROWS),
                         help="A,B (the default), or with C: the rows scored")
    scoring.add_argument("--half", choices=(TUNING, HELD_OUT),
                         help="tuning; or held_out, scored once, every row in one record: with --rows A,B,C, --extras, "
                              "--release, --again twice and --sample twice")
    scoring.add_argument("--checkout", type=Path, help="row A's checkout, a detached worktree of 7ff9faf")
    scoring.add_argument("--extras", type=Path, metavar="RUN_FOLDER",
                         help="row C's names: a run's folder, its readings.jsonl read")
    scoring.add_argument("--release", type=Path, metavar="FILE",
                         help="with --extras: a release file, which says which of row C's English names the site "
                              "shows; none is shown without it")
    scoring.add_argument("--again", type=Path, action="append", default=[], metavar="RUN_FOLDER",
                         help="held_out only, given twice: the shown run's model asked again over the held-out "
                              "products; rows C2 and C3, in the order given")
    scoring.add_argument("--sample", type=Path, action="append", default=[], metavar="RUN_FOLDER",
                         help="held_out only, given twice: another model's run of the sample, or a full brands run; a "
                              "row each, after the shown run's model on the same products")
    scoring.add_argument("--put", type=Path, metavar="FILE", help="put this scoring in the archive (the owner's go)")
    inputs = groups.add_parser("inputs", help="the model's inputs: the snapshot of names and manufacturer strings")
    steps = inputs.add_subparsers(dest="command", required=True)
    growing = steps.add_parser("grow", help="add what the day's registry and price files hold that the snapshot lacks")
    growing.add_argument("--day", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD")
    removing = steps.add_parser("remove", help="take a text from a product's inputs for good (the owner's command)")
    removing.add_argument("barcode")
    removing.add_argument("text", help="the text, compared after normalising, as search compares")
    removing.add_argument("--reason", required=True, help="why; kept beside the removal, for the run's record")
    batching = groups.add_parser("batch", help="the model's readings, one product a request, under --max-usd (a paid "
                                 "step, the owner's go)")
    batching.add_argument("--model", choices=sorted(MODELS))
    batching.add_argument("--products", choices=KINDS)
    batching.add_argument("--max-usd", type=_dollars, metavar="DOLLARS", help="the run's ceiling on spending; "
                          "with --collect, a stopped run's new one, what it has spent included")
    batching.add_argument("--role", choices=(*ROLES, CHECK), help="shown (the names the site shows), brands (the "
                          "second brand reader), check (a second look at a shown run's names) or compare, the default: "
                          "every other run, never compared with a release; "
                          + "".join(f"a {role} run takes only --model {alias}, " for role, alias in ROLE_MODEL.items())
                          + "a compare run any model")
    batching.add_argument("--slice", type=_slice, metavar="N", help=f"products a batch at most ({SLICE_CAP})")
    batching.add_argument("--dry-run", action="store_true", help="count the input (free); send nothing")
    batching.add_argument("--read-all", action="store_true", help="read every product again under a changed prompt, "
                          "schema or model")
    batching.add_argument("--checks", type=Path, metavar="SHOWN_RUN",
                          help="--role check: the run whose names it checks")
    batching.add_argument("--against", type=Path, metavar="BRANDS_RUN",
                          help="--role check: the run whose names those are compared with")
    batching.add_argument("--collect", type=Path, metavar="RUN_FOLDER",
                          help="take on a waiting run, or, with --max-usd, a stopped one")
    tuning = groups.add_parser("tune", help="what a tuning run read, for the next change to the prompt")
    reporting = tuning.add_subparsers(dest="command", required=True).add_parser(
        "report", help="print a tuning run's report; it writes nothing")
    reporting.add_argument("run", type=Path, help="the run's folder, under names/runs/")
    releasing = groups.add_parser("release", help="a release: the run's files, the held list and the release file")
    acts = releasing.add_subparsers(dest="command", required=True)
    merging = acts.add_parser("merge", help="the complete names file and the run's snapshot into a shown run's folder")
    merging.add_argument("run", type=Path, help="a shown run's folder, under names/runs/")
    putting_run = acts.add_parser("put-run", help="a run's files put in the archive, once (the owner's go)")
    putting_run.add_argument("run", type=Path, help="the run's folder, under names/runs/")
    holding = acts.add_parser("held", help="the barcodes held back: both runs name a brand, and the two differ")
    holding.add_argument("shown_run", type=Path, metavar="SHOWN_RUN")
    holding.add_argument("brands_run", type=Path, metavar="BRANDS_RUN")
    holding.add_argument("--check", type=Path, metavar="CHECK_RUN", help="a check of the two runs, counted first")
    making = acts.add_parser("make", help="a draft release over a shown run and a brands run; nothing remote")
    making.add_argument("--shown-run", type=Path, required=True, metavar="RUN_FOLDER")
    making.add_argument("--brands-run", type=Path, required=True, metavar="RUN_FOLDER")
    making.add_argument("--check", type=Path, required=True, metavar="CHECK_RUN",
                        help="a check of the two runs, whose names doubtful, not finished or never sent are held too")
    making.add_argument("--shown", action="store_true", help="the names shown on the pages, not search-only")
    making.add_argument("--scorecard", type=Path, metavar="FILE", help="the scorecard the release names")
    making.add_argument("--unhold", type=Path, metavar="CSV", help="barcode,decision rows; show unholds")
    changing = acts.add_parser("change", help="a draft over a release's files; nothing remote")
    changing.add_argument("release", type=Path, help="a release file, under names/releases/")
    changing.add_argument("--unhold", type=Path, metavar="CSV", help="barcode,decision rows; show unholds")
    changing.add_argument("--off", action="store_true", help="names off")
    changing.add_argument("--scorecard", type=Path, metavar="FILE", help="the scorecard, added to a release that names "
                          "none")
    for act in (making, changing):
        act.add_argument("--hold", action="append", default=[], metavar="BARCODE",
                         help="one more barcode held, given once for each; it must have a reading in the names file")
    putting = acts.add_parser("put", help="a draft put as a release, its id from the upload's time (the owner's go)")
    putting.add_argument("draft", type=Path, help="a draft, under names/drafts/")
    acts.add_parser("show", help="a release file's id, flags, held count and files").add_argument(
        "release", type=Path, help="a release file or a draft")
    reading = groups.add_parser("read", help="the read of 200 English names: two AI readers, the owner on a short list")
    acts = reading.add_subparsers(dest="command", required=True)
    for name, told in (("draw", "draw the 200 products, once a draw"), ("page", "a page to mark the 200 on"),
                       ("data", "the same content for the two readers"),
                       ("list", "the names the owner judges, and the CSV to answer in"),
                       ("tally", "the marks and the answers counted, and the result; it writes nothing"),
                       ("put", "the marks put in the archive, once (the owner's go)")):
        act = acts.add_parser(name, help=told)
        act.add_argument("shown_run", type=Path, metavar="SHOWN_RUN", help="the shown run's folder, under names/runs/")
        act.add_argument("--draw", type=int, choices=DRAWS, default=1,
                         help="the run's first 200 (1, the default) or the second, after a model's check of its names")
        if name == "draw":
            act.add_argument("brands_run", type=Path, metavar="BRANDS_RUN")
            act.add_argument("--check", type=Path, metavar="CHECK_RUN",
                             help="draw 2: the check of the two runs, whose held-back names are left out")
        if name in ("list", "tally", "put"):
            act.add_argument("--readers", nargs=2, choices=READERS, required=True,
                             help="the two models that read, neither the names' writer nor their checker")
    reviewing = groups.add_parser("review", help="the review list: the held products, for the owner's show or hold")
    acts = reviewing.add_subparsers(dest="command", required=True)
    for name, told in (("page", "the held products with both brands"), ("template", "the CSV --unhold takes, empty")):
        act = acts.add_parser(name, help=told)
        act.add_argument("shown_run", type=Path, metavar="SHOWN_RUN")
        act.add_argument("brands_run", type=Path, metavar="BRANDS_RUN")
        act.add_argument("--release", type=Path, metavar="FILE", help="only the products this release still holds")
    carding = groups.add_parser("scorecard", help="the public summary of the one held-out scoring, and its misses")
    acts = carding.add_subparsers(dest="command", required=True)
    summing = acts.add_parser("make", help="the scorecard and the document of misses, written; the scorecard printed")
    summing.add_argument("--scoring", type=Path, required=True, metavar="FILE",
                         help="the held-out scoring, under names/scorings/")
    summing.add_argument("--release", type=Path, required=True, metavar="FILE", help="the release it was scored under")
    summing.add_argument("--check", type=Path, required=True, metavar="CHECK_RUN",
                         help="the check of the shown run and the brands run")
    summing.add_argument("--readers", required=True, nargs=2, choices=READERS,
                         help="the two models that read both draws")
    summing.add_argument("--misses", type=Path, required=True, metavar="FILE.md",
                         help="where the document of misses goes, outside --data; written over when it is there")
    acts.add_parser("put", help="the scorecard put in the archive, once (the owner's go)").add_argument(
        "scorecard", type=Path, metavar="FILE", help="a scorecard, under names/scorecards/")
    args = parser.parse_args(argv)
    folder = args.data / "names" / "searches"
    try:
        if args.group == "score":
            _score(args, environ, archive, now, head, status)
        elif args.group == "batch":
            _batch(args, now, head, status, connect, sleep)
        elif args.group == "tune":
            _tune(args)
        elif args.group == "release":
            _release(args, environ, archive, now)
        elif args.group == "read":
            _read(args, environ, archive, now)
        elif args.group == "review":
            _review(args)
        elif args.group == "scorecard":
            _scorecard(args, environ, archive, now)
        elif args.command == "grow":
            _grow(args)
        elif args.command == "remove":
            _remove(args, now)
        elif args.command == "draw":
            _draw(args, folder)
        elif args.command == "load":
            _load(args, folder)
        elif args.command == "freeze":
            _freeze(args, folder, environ, archive, now)
        else:
            _rate(folder)
    except STOPS as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
