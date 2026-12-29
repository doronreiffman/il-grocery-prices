"""`read`: one chain's tables of a past day made again under data/rebuild/tables/, by the extraction the morning runs and
the code of this checkout (docs/rebuild-past-days.md, "The steps", and "What it must never do", 5 and 6)."""
import sys
from datetime import date
from pathlib import Path

from basket.archive import STORE_LIST_LOOKBACK_DAYS
from basket.duck import TEMP_DIRECTORY_VAR
from basket.extract import table_path
from rebuild import commands
from rebuild.fetch import found, words
from rebuild.guard import Refused
from rebuild.notes import KINDS, day_folder, read, remove, write
from shopper.items import items_path
from shopper.promos import promotions_path


def code(root: Path, run=commands.run) -> dict:
    """The code of this checkout: the id git gives the folder src/, and the commit. Refused when src/ holds a change, or
    a new file, that is in no commit."""
    if run(root, ["git", "status", "--porcelain", "--untracked-files=all", "--", "src"]):
        raise Refused("src/ has uncommitted changes: commit them or put them away, then run this again")
    src, commit = run(root, ["git", "rev-parse", "HEAD:src", "HEAD"]).split()
    return {"src": src, "commit": commit}


def read_chain(root: Path, home: Path, slug: str, day: date, run=commands.run) -> bool:
    """Make the chain's tables of the day again and write `read-<chain>.json`; False when the day has no files of the
    chain. The order is the point: until every check has passed, the tables and the note of an earlier reading stay as
    they are; from then until the reading has ended well there is no note, so none stands beside half-made tables. The
    note holds the code as it was before the reading; a commit made meanwhile that leaves src/ as it was changes nothing
    in it."""
    fetched = read(day_folder(home, day) / "fetched.json")
    if fetched is None or fetched["chains"] is None:
        raise Refused(f"{day} has not been fetched: run the day from `fetch`")
    wrote = fetched["chains"][slug]
    if not any(wrote[kind] for kind in KINDS):
        return False
    if wrote["store_list"] is None:   # an older one may be in the folder, and the extraction would take it
        raise Refused(f"{slug} has files on {day} and no store list in the {STORE_LIST_LOOKBACK_DAYS} days up to it: "
                      "its stores are not known")
    there = found(home / "raw", slug, day)
    if there != wrote:   # after `clear`, say: the extraction would make empty tables of an empty folder
        raise Refused(f"{slug} on {day}: `fetch` wrote down {words(wrote)}, and there are now {words(there)}: "
                      "run the day from `fetch`")
    before = code(root, run)
    note = day_folder(home, day) / f"read-{slug}.json"
    remove(home, note)
    tables = home / "tables"
    for path in (table_path(tables, slug, day), promotions_path(tables, slug, day), items_path(tables, slug, day)):
        remove(home, path.parent)
    # What DuckDB cannot hold in memory, by default in .tmp under the project's own folder; a folder for each reading,
    # since two may go on at once.
    spill = home / "tmp" / f"chain={slug}" / f"date={day.isoformat()}"
    remove(home, spill)
    try:
        run(root, [sys.executable, "-m", "shopper.extract", "--data", str(home), "--day", day.isoformat(),
                   "--chains", slug], env={"PYTHONPATH": "src", TEMP_DIRECTORY_VAR: str(spill)})
    finally:
        remove(home, spill)
    if code(root, run)["src"] != before["src"]:
        raise Refused(f"the code changed while {slug} on {day} was read: run it again")
    if not items_path(tables, slug, day).is_file():   # another read of the same day has emptied the folders since
        raise Refused(f"{slug} on {day} was read and its items table is not there: is it being read twice at once? "
                      "Run it again")
    write(note, {**before, "found": there})
    return True
