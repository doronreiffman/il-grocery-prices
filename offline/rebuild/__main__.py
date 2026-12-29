"""The steps of reading past days again, one command each, as Airflow starts them (dags/; docs/rebuild-past-days.md):

    PYTHONPATH=src:offline python -m rebuild fetch --day 2026-12-22 --run-type backfill
    PYTHONPATH=src:offline python -m rebuild read --day 2026-12-22 --chain osherad
    PYTHONPATH=src:offline python -m rebuild clear --day 2026-12-22
    PYTHONPATH=src:offline python -m rebuild stored
    PYTHONPATH=src:offline python -m rebuild compare
    PYTHONPATH=src:offline python -m rebuild deals
    PYTHONPATH=src:offline python -m rebuild report

A step exits 0 when it is done, 1 with one line on standard error when it is refused or fails, and 99, which Airflow
shows as skipped, when a chain has no files that day. Everything is written under data/rebuild/, so no step starts while
that folder or anything in it is a link: what is written through one lands somewhere else."""
import argparse
import shutil
import sys
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

from basket.chains import SLUGS
from rebuild import clear, commands, compare, deals, fetch, read, report
from rebuild.guard import ISRAEL, Refused

ROOT = Path(__file__).resolve().parents[2]
SKIPPED = 99   # Airflow's BashOperator's own code for it


def _now(given: argparse.Namespace) -> datetime:
    return given.now or datetime.now(ISRAEL)


def _fetch(given: argparse.Namespace) -> int:
    given.home.mkdir(parents=True, exist_ok=True)   # the disk is asked about by a folder on it
    free = shutil.disk_usage(given.home).free if given.free is None else given.free
    chains = fetch.fetch(given.root, given.home, given.day, given.run_type, _now(given), free, given.run)
    for slug, chain in chains.items():
        print(f"{slug}: {fetch.words(chain)}")
    return 0


def _read(given: argparse.Namespace) -> int:
    if read.read_chain(given.root, given.home, given.chain, given.day, given.run):
        return 0
    print(f"{given.chain} has no files on {given.day}: skipped")
    return SKIPPED


def _clear(given: argparse.Namespace) -> int:
    print(f"{clear.clear(given.home, given.day)} files of {given.day} deleted")
    return 0


def _stored(given: argparse.Namespace) -> int:
    at = compare.copy_stored(given.root, given.home, _now(given), given.run)
    print(f"the stored items tables copied, as the archive held them at {at}")
    return 0


def _compare(given: argparse.Namespace) -> int:
    found = compare.compare(given.root, given.home, given.run)
    left_out = found["unfinished"].keys() | found["other_code"].keys()   # a day may be under both
    print(f"compared with the stored tables: {', '.join(found['changes']) or 'no day'}; chain-days with no stored "
          f"table: {len(found['no_stored'])}; days left out: {len(left_out)}")
    return 0


def _deals(given: argparse.Namespace) -> int:
    counted = deals.deals(given.root, given.home, given.run)
    if counted["first"] > counted["last"]:
        print(f"no deals to count: the first day read again is {counted['first']} and the last one stored "
              f"{counted['last']}")
        return 0
    print(f"deals counted from {counted['first']} to {counted['last']}, from the stored tables and with the rebuilt "
          "days in their place")
    return 0


def _report(given: argparse.Namespace) -> int:
    print(report.report(given.home), end="")
    return 0


class Step(NamedTuple):
    """What a step does, given the options, and the options it takes, every one needed."""
    act: Callable[[argparse.Namespace], int]
    options: tuple[str, ...]


OPTIONS = {"--day": {"type": date.fromisoformat, "metavar": "YYYY-MM-DD"},
           "--run-type": {"metavar": "KIND", "help": "the kind of Airflow's run; only a backfill is fetched"},
           "--chain": {"choices": SLUGS}}
# Every step there is: the tests that hold for each one read this list.
STEPS = {"fetch": Step(_fetch, ("--day", "--run-type")), "read": Step(_read, ("--day", "--chain")),
         "clear": Step(_clear, ("--day",)), "stored": Step(_stored, ()), "compare": Step(_compare, ()),
         "deals": Step(_deals, ()), "report": Step(_report, ())}


def _refuse_links(home: Path) -> None:
    for path in (home, *home.rglob("*")):   # rglob names a link and does not go through it
        if path.is_symlink():
            raise Refused(f"{path} is a link, and what is written there would land elsewhere: nothing done")


def main(argv, root=ROOT, run=commands.run, now=None, free=None) -> int:
    """Run one step; its exit code. A test gives its own project, commands, clock and free space."""
    parser = argparse.ArgumentParser(prog="python -m rebuild", description="Read past days' price files again.")
    steps = parser.add_subparsers(dest="step", required=True)
    for name, step in STEPS.items():
        adding = steps.add_parser(name)
        for option in step.options:
            adding.add_argument(option, required=True, **OPTIONS[option])
    given = parser.parse_args(argv, argparse.Namespace(root=root, home=root / "data" / "rebuild", run=run, now=now,
                                                       free=free))
    try:
        _refuse_links(given.home)
        return STEPS[given.step].act(given)
    except Refused as why:
        print(why, file=sys.stderr)
        return 1
    except (OSError, ValueError) as why:   # a full disk, a folder whose name is no day, a note cut off
        print(f"{given.step} failed: {why}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
