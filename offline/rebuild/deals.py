"""`deals`: each store type's deals of each day counted twice with the dbt models (dbt/models/marts/product_deals.sql),
from the stored tables and from the same tables with the rebuilt days in their place (docs/rebuild-past-days.md, "The
steps" and "The report").

A deal is judged against the 90 days before it, so a rebuilt day moves the counts of later days: every day is counted
from the first rebuilt one to the last one stored. A week at a time, since dbt judging every day at once did not end in
five minutes on the Mac."""
import json
import os
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

import duckdb

from rebuild import commands
from rebuild.compare import file_times
from rebuild.guard import Refused
from rebuild.notes import day_folder, read, remove, write
from shopper.items import items_path


def weeks(first: date, last: date) -> list[tuple[date, date]]:
    """The days from `first` to `last` in sevens, each by its first and its last day; the last one may be shorter."""
    starts = [first + timedelta(days=n) for n in range(0, (last - first).days + 1, 7)]
    return [(start, min(start + timedelta(days=6), last)) for start in starts]


def _read_since(home: Path, found: dict, day: str, slug: str) -> bool:
    """Whether the chain's rebuilt table of the day may be another than the one compared. A day fetched and read again
    to the end by the same code leaves notes that agree with each other: that is told by the files' times."""
    folder = day_folder(home, date.fromisoformat(day))
    note, fetched = folder / f"read-{slug}.json", read(folder / "fetched.json")
    if not (note.is_file() and items_path(home / "tables", slug, date.fromisoformat(day)).is_file()):
        return True
    reading, wrote = read(note), fetched and fetched["chains"]
    now, then = file_times(home, day, slug), found["times"][day][slug]
    return (reading["src"] != found["code"]["src"] or not wrote or reading["found"] != wrote[slug]
            or now["note"] != then["note"] or now["rebuilt"] != then["rebuilt"])


def compared(home: Path) -> dict:
    """compare.json, when the tables it was made from are still those that are there: the same copy of the stored
    ones, and no chain-day read again since. Refused otherwise, or the report would give two sets of tables as one."""
    found = read(home / "compare.json")
    if found is None:
        raise Refused("the stored tables have not been compared: run `compare` first")
    if read(home / "stored" / "at.json") != {"at": found["stored_at"]} or any(
            file_times(home, day, slug)["stored"] != found["times"][day][slug]["stored"]
            for day, slug in _chain_days(found)):
        raise Refused("the stored tables were copied again since the comparison: run the report again")
    for day, slug in _chain_days(found):
        if _read_since(home, found, day, slug):
            raise Refused(f"{day} {slug} was read again since the comparison: run the report again")
    return found


def _chain_days(found: dict) -> list[tuple[str, str]]:
    """Every chain-day read, as compare.json names them."""
    return [(day, slug) for day, chains in found["days"].items() for slug in chains["read"]]


def mix(home: Path, rebuilt: Sequence[tuple[str, str]]) -> Path:
    """Make mixed/tables/ anew, the stored items tables with each `rebuilt` chain-day, (day, chain), in place of its
    own, and return it. Every file in it is a hard link to the one there is: nothing is copied, and a write to it would
    be a write to the stored table, so there is none."""
    stored, ours, mixed = home / "stored" / "tables", home / "tables", home / "mixed" / "tables"
    remove(home, mixed.parent)
    folders = {folder.relative_to(stored): folder for folder in stored.glob("items/chain=*/date=*")}
    for day, slug in rebuilt:
        folder = items_path(ours, slug, date.fromisoformat(day)).parent
        folders[folder.relative_to(ours)] = folder
    for name, folder in folders.items():
        (mixed / name).mkdir(parents=True)
        for path in folder.iterdir():
            os.link(path, mixed / name / path.name)
    return mixed


def _all_counted(name: str, tables: Path, first: date, last: date, counts: dict) -> None:
    """Refused unless there is a count for every store type of every chain-day in `tables` from `first` to `last`, as
    the report beside each items table names them. dbt can end well having counted nothing, and a count missing from
    both sets would read as no deal, before and after."""
    for folder in sorted(tables.glob("items/chain=*/date=*")):
        day, slug = folder.name.removeprefix("date="), folder.parent.name.removeprefix("chain=")
        if str(first) <= day <= str(last):
            report = read(folder / "report.json")   # dbt takes a table with none for no table
            if report is None or report["columns"].keys() - counts.get(day, {}).keys():
                raise Refused(f"dbt gave no count for {slug} on {day}, which the {name} tables hold")


def _count(root: Path, home: Path, name: str, tables: Path, first: date, last: date, run) -> dict[str, dict[str, int]]:
    """The deals of each store type on each day, from the items tables in `tables`. dbt is told where they are, or it
    would read the Mac's own data/tables; its database and its own files are dbt/<name>/'s, under data/rebuild/."""
    work = home / "dbt" / name
    work.mkdir(parents=True)
    database = work / "dbt.duckdb"

    def dbt(*models: str, **judged: str) -> None:
        run(root, [str(root / ".venv-dbt" / "bin" / "dbt"), "run", "--select", *models,
                   "--target-path", str(work / "target"), "--log-path", str(work / "logs"),
                   "--vars", json.dumps({"tables": str(tables)} | judged)],
            cwd=root / "dbt", env={"GROCERY_DBT_DB": str(database)})

    dbt("+int_day_prices", "stg_store_type_days")
    counts = {}
    for start, end in weeks(first, last):
        dbt("product_deals", "store_type_deals", first_judged=str(start), last_judged=str(end))
        try:
            with duckdb.connect(str(database), read_only=True) as con:   # the next week's run replaces them
                rows = con.execute("SELECT day, store_type, deals FROM store_type_deals WHERE day BETWEEN ? AND ? "
                                   "ORDER BY day, store_type", [start, end]).fetchall()   # any other day is given 0
        except duckdb.Error as why:   # its own words can run over several lines
            raise Refused(f"the {name} tables' deals of {start} to {end}: {str(why).splitlines()[0]}") from why
        for day, store_type, deals_that_day in rows:
            counts.setdefault(str(day), {})[store_type] = deals_that_day
    _all_counted(name, tables, first, last, counts)
    return counts


def deals(root: Path, home: Path, run=commands.run) -> dict:
    """Count both sets and write them to deals.json. Refused, with no earlier deals.json left, when the tables are no
    longer those that were compared (`compared`), and when a chain-day was not counted (`_all_counted`)."""
    out = home / "deals.json"
    remove(home, out)
    found = compared(home)
    stored = home / "stored" / "tables"
    days = [folder.name.removeprefix("date=") for folder in stored.glob("items/chain=*/date=*")]
    if not days:
        raise Refused("the copy of the stored tables holds none: run `stored` again")
    first, last = min(found["days"]), max(days)
    sets = {"stored": stored, "rebuilt": mix(home, _chain_days(found))}
    remove(home, home / "dbt")
    body = {"first": first, "last": last} | {
        name: _count(root, home, name, tables, date.fromisoformat(first), date.fromisoformat(last), run)
        for name, tables in sets.items()}
    write(out, body)
    return body
