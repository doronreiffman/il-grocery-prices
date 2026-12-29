"""`report`: what `compare` and `deals` found, in the words of docs/rebuild-past-days.md, "The report".

It is all the owner reads of a rebuild, so no line says more than was looked at: a store-type day that was read and had
no stored table counts among those read and not among those that came out the same, and whatever was left out has a line
of its own, by name."""
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta
from pathlib import Path

from basket.words import CHAIN_NAMES
from rebuild.compare import COUNTS, MEASURES
from rebuild.deals import compared
from rebuild.guard import Refused
from rebuild.notes import read, remove, write_whole
from shopper.columns import BY_KEY, columns_of
from shopper.measures import MIN_FRONT_DAYS

HEADINGS = ("Day", "Store type", "Products", "Not in both", "Prices changed", "Sales changed", "Other", "Deals before",
            "after")
# The first day a deal can be counted on (the dbt model's `checked`): the archive's first stored day is 1 November 2026,
# and a store type needs MIN_FRONT_DAYS (20) days of records before the day.
FIRST_COUNTED = date(2026, 11, 1) + timedelta(days=MIN_FRONT_DAYS)
STORES = dict(zip(MEASURES, ("on the list", "with a file", "with a promotion file")))


def _many(count: int, one: str) -> str:
    return f"{count:,} {one}" if count == 1 else f"{count:,} {one}s"


def _day(day: str) -> str:
    return f"{date.fromisoformat(day):%-d %B}"


def _said(days: Sequence[date], year: bool) -> list[str]:
    """Each day in words, but for the month, and the year, that the next one has too: they are said with that one."""
    said = []
    for day, after in zip(days, [*days[1:], date.min]):
        if (day.year, day.month) == (after.year, after.month):
            said.append(f"{day:%-d}")
        else:
            said.append(f"{day:%-d %B %Y}" if year and day.year != after.year else f"{day:%-d %B}")
    return said


def _span(first: date, last: date, year: bool = True) -> str:
    return " to ".join(_said([first] if first == last else [first, last], year))


def _days(named: Iterable[str]) -> str:
    """The days, given in order: "1 to 3 December 2026" when they are in a row, "1, 3 and 9 December 2026" when not."""
    days = [date.fromisoformat(day) for day in named]
    if (days[-1] - days[0]).days == len(days) - 1:
        return _span(days[0], days[-1])
    *earlier, last = _said(days, True)
    return f"{', '.join(earlier)} and {last}"


def _type(store_type: str) -> str:
    """The store type's name on the site; one that a table has and the code no longer does goes by its key."""
    return BY_KEY[store_type].name if store_type in BY_KEY else store_type


def _line(words: str, items: Iterable[str], between: str = ", ") -> str:
    return f"{words}: {between.join(items) or 'none'}."


def _chains(days: Mapping[str, Collection[str]]) -> list[str]:
    """Each day with its chains in brackets."""
    return [f"{_day(day)} ({', '.join(CHAIN_NAMES[slug] for slug in slugs) or 'nothing read'})"
            for day, slugs in days.items()]


def _deals_on(counts: Mapping, day: str, store_type: str) -> int:
    """The deals one set of tables gives; 0 where it has no such store type that day."""
    return counts.get(day, {}).get(store_type, 0)


def _table(rows: Sequence[Sequence[str]]) -> list[str]:
    """The rows under the HEADINGS, each cell starting under its own."""
    rows = [HEADINGS, *rows]
    widths = [max(map(len, column)) for column in zip(*rows)]
    return ["   ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in rows]


def _others(deals: Mapping, above: Collection[tuple[str, str]]) -> list[str]:
    """The store-type days counted from the stored tables whose deals moved, but for those with a line `above`: how
    many, from when to when, at which store types, and the greatest move."""
    moved = [(day, store_type, before, after) for day, counts in deals["stored"].items()
             for store_type, before in counts.items() if (day, store_type) not in above
             and (after := _deals_on(deals["rebuilt"], day, store_type)) != before]
    if not moved:
        return []
    day, store_type, before, after = max(moved, key=lambda one: abs(one[3] - one[2]))   # the first of equal ones
    most, at = f"{before:,} to {after:,}", ""
    days = _span(date.fromisoformat(moved[0][0]), date.fromisoformat(moved[-1][0]), year=False)
    often = Counter(one[1] for one in moved).most_common()
    if len(moved) == 1:
        where = f"{_type(store_type)}, {most}"
    else:
        where = f"{_type(store_type)} on all {len(moved):,}"
        if len(often) > 1:
            where, at = ", ".join(f"{_type(name)} on {count:,}" for name, count in often), f" at {_type(store_type)}"
        where += f"; the most{at} on {_day(day)}, {most}"
    return [f"{_many(len(moved), 'store-type day')}, {days} ({where})"]


def _other_files(files: Mapping, names: Mapping) -> list[str]:
    """What was not made from the same files or store list: each store type on a day by its stores, each chain by the
    names of its promotion files."""
    said = []
    for day in sorted({*files, *names}):
        for store_type, measures in files.get(day, {}).items():
            differ = [f"{_many(measures[measure][0], 'store')} {words}, {measures[measure][1]:,} in the stored"
                      for measure, words in STORES.items() if measure in measures]
            said.append(f"{_type(store_type)}, {_day(day)} ({'; '.join(differ)})")
        for slug, (ours, theirs) in names.get(day, {}).items():
            said.append(f"{CHAIN_NAMES[slug]}, {_day(day)} ({_many(ours, 'promotion file')} only in the rebuilt, "
                        f"{theirs:,} only in the stored)")
    return said


def _no_files(days: Mapping, stored: Mapping) -> str:
    """The chains with no files on a day read. A stored table is there when its store types were counted."""
    said, kept = [], 0
    for day, chains in days.items():
        for slug in chains["no_files"]:
            there = any(column.key in stored.get(day, {}) for column in columns_of(slug))
            kept += there
            said.append(f"{CHAIN_NAMES[slug]}, {_day(day)}" + ("" if there else " (no stored table either)"))
    stays = ("", " Its stored table stays in place.", " Their stored tables stay in place.")
    return _line("No files that day", said, "; ") + stays[min(kept, 2)]


def _columns(columns: Mapping[str, Sequence[str]]) -> list[str]:
    named = ", ".join(f"{column} ({_many(len(days), 'day')})" for column, days in columns.items())
    return [f"the column{'s' if len(columns) > 1 else ''} {named}"] if named else []


def text(compare: dict, deals: dict, at: str) -> str:
    """The report of compare.json and deals.json, as read (so their days and store types are in order), the stored
    tables being those the archive held at `at`."""
    every = [(day, store_type, counts) for day, types in compare["changes"].items()
             for store_type, counts in types.items()]
    changed = [one for one in every if any(one[2][name] for name in COUNTS if name != "products")]
    no_stored = {}
    for day, slug in compare["no_stored"]:
        no_stored.setdefault(day, []).append(slug)
    was_read = len(every) + sum(len(columns_of(slug)) for _, slug in compare["no_stored"])
    unread, copied = compare["promotions_error"], datetime.fromisoformat(at)
    said = [f"Rebuilt {_many(len(compare['days']), 'day')}, {_days(compare['days'])}, with the code of commit "
            f"{compare['code']['commit'][:7]} (src/ as in that commit).",
            f"Stored tables as the archive held them on {copied:%-d %B %Y} at {copied:%H:%M}."]
    if every:
        said.append(f"{len(every) - len(changed):,} of the {_many(was_read, 'store-type day')} read came out the same: "
                    "the same products, and every column both tables have equal.")
    else:
        said.append("Nothing could be compared: no day read has a stored table.")
    said.append("")
    if changed:
        said += _table([(f"{date.fromisoformat(day):%-d %b}", _type(store_type),
                         *(f"{counts[name]:,}" for name in COUNTS),
                         *(f"{_deals_on(deals[tables], day, store_type):,}" for tables in ("stored", "rebuilt")))
                        for day, store_type, counts in changed])
        if any(date.fromisoformat(day) < FIRST_COUNTED for day, _, _ in changed):
            said.append(f"No deal is counted before {FIRST_COUNTED:%-d %B %Y}, for want of {MIN_FRONT_DAYS} days of "
                        "records, so a change on such a day can show only in later days.")
        said.append("")
    said += [_line("Other days whose deal count moved", _others(deals, {one[:2] for one in changed})),
             _line("Not the same files or store list as the stored table",
                   _other_files(compare["files"], compare["promotion_names"]), "; "),
             _line("Promotions not read", _chains(unread["rebuilt"]))]
    if unread["stored"]:
        said.append(_line("Promotions not read in the stored table", _chains(unread["stored"])))
    said += [_no_files(compare["days"], deals["stored"]),
             _line("Only in today's tables, not counted as a change", _columns(compare["one_side"]["rebuilt"]))]
    if compare["one_side"]["stored"]:
        said.append(_line("Only in the stored tables, not counted as a change",
                          _columns(compare["one_side"]["stored"])))
    said += [_line("Days read by other code, left out", _chains(compare["other_code"])),
             _line("Days begun and not finished, left out", _chains(compare["unfinished"])),
             _line("No stored table to compare with", _chains(no_stored))]
    return "\n".join(said) + "\n"


def report(home: Path) -> str:
    """Write the report to report.md; its text. Whole or not at all, since its last lines are those that name what was
    left out. Refused, with no earlier report.md left, when the tables are no longer those that were compared
    (`compared`), and when the deals were not counted since."""
    out, counted = home / "report.md", home / "deals.json"
    remove(home, out)
    found, deals = compared(home), read(counted)
    if deals is None or counted.stat().st_mtime_ns < (home / "compare.json").stat().st_mtime_ns:
        raise Refused("the deals have not been counted since the comparison: run `deals` first")
    words = text(found, deals, found["stored_at"])
    write_whole(out, words)
    return words
