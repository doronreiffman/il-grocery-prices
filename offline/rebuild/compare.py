"""`stored` and `compare`: the archive's items tables copied beside the rebuilt ones, then each rebuilt chain-day set
beside its stored one, product by product (docs/rebuild-past-days.md, "The steps" and "The report").

Two tables are the same only where this says so of every column both have, so whatever is not compared is named: a day
left out, a chain-day with no stored table, a column one table alone has. A column whose type differs, or a table that
does not read, stops the whole comparison."""
from collections.abc import Mapping
from datetime import date, datetime
from pathlib import Path

import duckdb

from basket.duck import TEMP_DIRECTORY_VAR, connect
from rebuild import commands
from rebuild.guard import ISRAEL, Refused
from rebuild.notes import KINDS, day_folder, read, remove, write
from rebuild.read import code
from shopper.items import items_path

KEYS = ("column", "code")   # a row is a product at a store type, which the items table calls its column
PRICES, SALES = ("listed", "low", "high"), ("promotions",)
COUNTS = ("products", "not_in_both", "prices", "sales", "other")
MEASURES = ("included", "with_file", "promo_files")   # a store type's stores: listed, with a price file, a promotion one
_TABLE = "read_parquet(?, hive_partitioning = false)"


def copy_stored(root: Path, home: Path, now: datetime, run=commands.run) -> str:
    """The step `stored`: copy the archive's items tables, every day of them, and write down when, by Israel's clock; the
    time written. That of an earlier copy goes first, so none stands beside tables copied in part."""
    note = home / "stored" / "at.json"
    remove(home, note)
    run(root, ["sh", "scripts/sync.sh", "--items"])
    at = now.astimezone(ISRAEL).isoformat(timespec="seconds")   # two copies can fall in one minute
    write(note, {"at": at})
    return at


def _with_files(home: Path, day: date) -> dict[str, dict] | None:
    """What `fetch` wrote down of the day's chains; None when it did not end or found no file at all."""
    fetched = read(day_folder(home, day) / "fetched.json")
    chains = fetched and fetched["chains"]
    return chains if chains and any(chain[kind] for chain in chains.values() for kind in KINDS) else None


def _sort_day(home: Path, day: date, src: str, found: dict) -> None:
    """Put the day where it belongs in `found`: under "days" when every chain with files was read from the files
    `fetch` last wrote down, by the source `src`; otherwise under what keeps it out, with the chains it is for."""
    chains = _with_files(home, day)
    if chains is None:
        found["unfinished"][str(day)] = []
        return
    sorted_out = {"read": [], "no_files": [], "unfinished": [], "other_code": []}
    for slug, wrote in chains.items():   # by name, as every note is written
        note = read(day_folder(home, day) / f"read-{slug}.json")
        if not any(wrote[kind] for kind in KINDS):
            where = "no_files"
        elif note is None or note["found"] != wrote:
            where = "unfinished"
        else:
            where = "read" if note["src"] == src else "other_code"
        sorted_out[where].append(slug)
    left_out = {why: sorted_out[why] for why in ("unfinished", "other_code") if sorted_out[why]}
    for why, slugs in left_out.items():
        found[why][str(day)] = slugs
    if not left_out:
        found["days"][str(day)] = {"read": sorted_out["read"], "no_files": sorted_out["no_files"]}


def _report(table: Path) -> dict:
    """The report written beside an items table (`shopper.items.ItemsReport`)."""
    path = table.with_name("report.json")
    report = read(path)
    if report is None:
        raise Refused(f"{path} is not there, so what its table was made from is not known")
    return report


def _differ(columns: list[str]) -> str:
    """The products of both tables that differ in one of the columns, counted. NULL beside NULL is no difference, and
    NULL beside a value is one, which `<>` would not say."""
    tests = " OR ".join(f'rebuilt."{column}" IS DISTINCT FROM stored."{column}"' for column in columns)
    return f"count(*) FILTER (WHERE rebuilt.code = stored.code AND ({tests or 'false'}))"   # none that both tables have


def _types(con: duckdb.DuckDBPyConnection, table: Path) -> dict[str, str]:
    return {name: kind for name, kind, *_ in con.execute(f"DESCRIBE SELECT * FROM {_TABLE}", [str(table)]).fetchall()}


def _changes(con: duckdb.DuckDBPyConnection, rebuilt: Path, stored: Path) -> tuple[dict, dict]:
    """The COUNTS of each store type with a product in either table, and the columns only one of the two has, by table.
    Which columns there are is read from the tables, so one added to them later is compared too."""
    ours, theirs = _types(con, rebuilt), _types(con, stored)
    both = [column for column in ours if column in theirs]
    for column in both:
        if ours[column] != theirs[column]:
            raise Refused(f"the column {column} is {ours[column]} in the rebuilt table and {theirs[column]} in the "
                          "stored one, so they cannot be compared")
    other = [column for column in both if column not in (*KEYS, *PRICES, *SALES)]
    rows = con.execute(f"""
        SELECT "column", count(*), count(*) FILTER (WHERE rebuilt.code IS NULL OR stored.code IS NULL),
               {_differ([column for column in both if column in PRICES])},
               {_differ([column for column in both if column in SALES])}, {_differ(other)}
        FROM {_TABLE} AS rebuilt FULL JOIN {_TABLE} AS stored USING ("column", code) GROUP BY "column"
    """, [str(rebuilt), str(stored)]).fetchall()
    return ({store_type: dict(zip(COUNTS, counts)) for store_type, *counts in rows},
            {"rebuilt": [column for column in ours if column not in theirs],
             "stored": [column for column in theirs if column not in ours]})


def _both_read(rebuilt: Mapping, stored: Mapping) -> bool:
    """Whether the promotions of both tables were read. The report of one whose were not says 0 stores with a promotion
    file and gives no names, though the files were there: that is no difference in the files."""
    return rebuilt["promotions"] is not None and stored["promotions"] is not None


def _files(rebuilt: Mapping, stored: Mapping) -> dict[str, dict]:
    """Each store type's MEASURES that differ between the two reports, [rebuilt, stored]; a store type that one report
    does not have has no stores there."""
    measures = [measure for measure in MEASURES if measure != "promo_files" or _both_read(rebuilt, stored)]
    none = dict.fromkeys(MEASURES, 0)
    pairs = {store_type: (rebuilt["columns"].get(store_type, none), stored["columns"].get(store_type, none))
             for store_type in (*rebuilt["columns"], *stored["columns"])}
    differ = {store_type: {measure: [ours[measure], theirs[measure]] for measure in measures
                           if ours[measure] != theirs[measure]} for store_type, (ours, theirs) in pairs.items()}
    return {store_type: named for store_type, named in differ.items() if named}


def _names(rebuilt: Mapping, stored: Mapping) -> list[int]:
    """How many promotion files only the rebuilt table was made from, and only the stored one."""
    if not _both_read(rebuilt, stored):
        return [0, 0]
    ours, theirs = set(rebuilt["promotions"]["files"]), set(stored["promotions"]["files"])
    return [len(ours - theirs), len(theirs - ours)]


def _unread(found: dict, side: str, day: str, slug: str, report: Mapping) -> None:
    """Name the chain-day under the table's side when the table's promotions were not read, with why."""
    if report["promotions_error"] is not None:
        found["promotions_error"][side].setdefault(day, {})[slug] = report["promotions_error"]


def file_times(home: Path, day: str, slug: str) -> dict[str, int | None]:
    """When the chain-day's reading note and its two items tables were last changed, in nanoseconds; None for one that
    is not there. The same files have equal ones; "newer" would not tell, since a clock can be set back."""
    of_day = date.fromisoformat(day)
    paths = {"note": day_folder(home, of_day) / f"read-{slug}.json",
             "rebuilt": items_path(home / "tables", slug, of_day),
             "stored": items_path(home / "stored" / "tables", slug, of_day)}
    return {name: path.stat().st_mtime_ns if path.is_file() else None for name, path in paths.items()}


def _beside(con: duckdb.DuckDBPyConnection, home: Path, day: str, slug: str, found: dict) -> None:
    """Set the chain's rebuilt table of the day beside the stored one, into `found`; the times of the files first, so
    that one changed meanwhile is not the one named."""
    found["times"].setdefault(day, {})[slug] = file_times(home, day, slug)
    rebuilt, stored = (items_path(tables, slug, date.fromisoformat(day))
                       for tables in (home / "tables", home / "stored" / "tables"))
    ours = _report(rebuilt)
    _unread(found, "rebuilt", day, slug, ours)
    if not stored.is_file():
        found["no_stored"].append([day, slug])
        return
    theirs = _report(stored)
    _unread(found, "stored", day, slug, theirs)
    try:
        changes, one_side = _changes(con, rebuilt, stored)
    except (Refused, duckdb.Error) as why:   # DuckDB's own words can run over several lines
        raise Refused(f"{slug} on {day}: {str(why).splitlines()[0]}") from why
    nothing = {store_type: dict.fromkeys(COUNTS, 0) for store_type in (*ours["columns"], *theirs["columns"])}
    found["changes"].setdefault(day, {}).update(nothing | changes)
    if files := _files(ours, theirs):
        found["files"].setdefault(day, {}).update(files)
    if any(names := _names(ours, theirs)):
        found["promotion_names"].setdefault(day, {})[slug] = names
    for side, columns in one_side.items():
        for column in columns:
            named = found["one_side"][side].setdefault(column, [])
            if day not in named:
                named.append(day)


def compare(root: Path, home: Path, run=commands.run) -> dict:
    """Compare every chain-day read by the source of this checkout with its stored one, and write what was found to
    compare.json, with the time of the copy and of each file it was made from: it says nothing of a later one. Refused,
    with no earlier compare.json left, when the stored tables were not copied to the end, when nothing was read by this
    source, and when another copy was begun meanwhile: none of them may read as "nothing changed"."""
    out, copied = home / "compare.json", home / "stored" / "at.json"
    remove(home, out)
    present = code(root, run)
    copy = read(copied)
    if copy is None:
        raise Refused("the stored tables have not been copied: run `stored` first")
    found = {"code": present, "stored_at": copy["at"], "days": {}, "other_code": {}, "unfinished": {}, "no_stored": [],
             "times": {}, "changes": {}, "files": {}, "promotion_names": {}, "one_side": {"rebuilt": {}, "stored": {}},
             "promotions_error": {"rebuilt": {}, "stored": {}}}
    for folder in sorted((home / "notes").glob("date=*")):
        _sort_day(home, date.fromisoformat(folder.name.removeprefix("date=")), present["src"], found)
    if not found["days"]:
        raise Refused(f"no day has been read with src/ as in commit {present['commit']}: run `rebuild_days` first")
    spill = home / "tmp" / "compare"   # what DuckDB cannot hold in memory, by default in .tmp in the project's folder
    try:
        with connect({TEMP_DIRECTORY_VAR: str(spill)}) as con:
            for day, chains in found["days"].items():
                for slug in chains["read"]:
                    _beside(con, home, day, slug, found)
    finally:
        remove(home, spill)
    if read(copied) != copy:   # gone while the tables are being copied again, another once they are
        raise Refused("the stored tables were copied again while they were compared: run `stored`, then `compare`")
    write(out, found)
    return found
