"""`stored` and `compare` (`rebuild.compare`; docs/rebuild-past-days.md, "The steps" and "The report"): what differs
between a rebuilt items table and the stored one is counted, each kind in its own place, and what is not compared is
named. "The same" said wrongly is the worst this tool can do, so most of these tests give two tables one difference.

The tables are written here, in the layout of `shopper.items.COLUMNS`, each with the report that module writes beside it;
git is a stand-in that answers PRESENT. A comparison of tables the extraction itself made is in test_rebuild_cli.py."""
import json
import os
from dataclasses import asdict
from datetime import date

import duckdb
import pytest

from basket.duck import TEMP_DIRECTORY_VAR
from rebuild import compare as module
from rebuild.compare import compare
from rebuild.guard import Refused
from rebuild.notes import day_folder, write
from rebuild_project import DAY1, DAY2, DAY3, NOW, Project
from shopper.items import COLUMNS, ColumnReport, ItemsReport, items_path
from shopper.promos import PromoReport

PRESENT = {"src": "5c0de", "commit": "c0331"}
FOUND = {"PriceFull": 3, "PromoFull": 3, "store_list": "2026-01-01"}
NO_FILES = {"PriceFull": 0, "PromoFull": 0, "store_list": "2026-01-01"}
NAMES = ("PromoFull-001.gz", "PromoFull-002.gz", "PromoFull-003.gz")
SAME = {"products": 1, "not_in_both": 0, "prices": 0, "sales": 0, "other": 0}
SALE = {"promotion_id": "10", "description": "2 for 10", "start": "2026-01-01", "end": "2026-01-07", "kind": "total",
        "buy": "2.000", "price": "5.00", "price_exact": "5", "per": "unit", "low": None, "high": None, "valid": True,
        "why": None, "restrictions": [], "programmes": ["club"], "min_spend": None, "stores": 3, "wide": True}
D1, D2, D3 = str(DAY1), str(DAY2), str(DAY3)
AT, LATER = "2026-01-03T09:00:07+02:00", "2026-01-03T09:00:20+02:00"   # when the stored tables were copied, and again


def row(code="1", **changed):
    """A product's row, with what a test changes in it."""
    return {"column": "osherad", "code": code, "name": "Milk", "size_amount": "1000", "size_kind": "volume",
            "listed": "6.500", "low": "6.50", "high": "6.90", "listing": 3, "wide": True, "on_promotion": True,
            "next_start": None, "promotions": [SALE], "weighed": False} | changed


def made(rows=(row(),), columns=COLUMNS, types=("osherad",), files=NAMES, error=None, **measures):
    """A chain-day's table: its rows and columns, and what its report says: the store types, `measures` for each (3
    unless given), the promotion files read, and why the promotions were not."""
    reports = {key: ColumnReport(**{"column": key, "included": 3, "with_file": 3, "hole": False, "counted": 3,
                                    "promo_files": 3, "promo_hole": False, "items": 0, "wide": 0, "on_promotion": 0,
                                    "valid_deals": 0, "under_floor": False, "weighed": 0} | measures) for key in types}
    promo = PromoReport(slug="", day="", counted={}, files=list(files), passed_over=[], outside=[], promo_files={},
                        promotions=0, coupons=0, gifts=0, basket_rewards=0, dropped_links=0, expired=0, before_start=0,
                        rows=0, texts=())
    report = ItemsReport(slug="", day="", columns=reports, outside=[], promotions_error=error, texts=0,
                         promotions=None if error else promo.summary())
    return rows, columns, asdict(report)


def chain(slug, **report):
    """A table of a chain with one store type, called as the chain is, and one product in it."""
    return made([row(column=slug)], types=(slug,), **report)


class Days:
    """data/rebuild/ of a project whose stored tables have been copied, a chain-day at a time."""

    def __init__(self, root):
        self.root, self.home = root, root / "data" / "rebuild"
        self.copied(AT)

    def run(self, root, args, cwd=None, env={}):
        assert root == self.root and args[0] == "git"
        return "" if args[1] == "status" else f"{PRESENT['src']}\n{PRESENT['commit']}\n"

    def copied(self, at):
        write(self.home / "stored" / "at.json", {"at": at})

    def fetched(self, day: date, **chains):
        write(day_folder(self.home, day) / "fetched.json", {"day": str(day), "chains": chains})

    def read(self, day: date, slug="osherad", found=FOUND, **code):
        write(day_folder(self.home, day) / f"read-{slug}.json", PRESENT | code | {"found": found})

    def table(self, tables, day: date, slug, table):
        rows, columns, report = table
        path = items_path(tables, slug, day)
        path.parent.mkdir(parents=True)
        with duckdb.connect() as con:
            con.execute(f"CREATE TABLE made ({', '.join(f'\"{name}\" {kind}' for name, kind in columns)})")
            for values in rows:
                con.execute(f"INSERT INTO made VALUES ({', '.join('?' * len(columns))})",
                            [values[name] for name, _ in columns])
            con.execute(f"COPY made TO '{path}' (FORMAT parquet)")
        path.with_name("report.json").write_text(json.dumps(report))

    def chain_day(self, rebuilt=None, stored=None, day=DAY2, slug="osherad"):
        """A chain's day fetched and read by the present source, its rebuilt table and, when given, its stored one."""
        note = day_folder(self.home, day) / "fetched.json"
        known = json.loads(note.read_text())["chains"] if note.exists() else {}
        self.fetched(day, **known | {slug: FOUND})
        self.read(day, slug)
        self.table(self.home / "tables", day, slug, rebuilt or made())
        if stored:
            self.table(self.home / "stored" / "tables", day, slug, stored)

    def compare(self):
        found = compare(self.root, self.home, self.run)
        assert json.loads((self.home / "compare.json").read_text()) == found
        return found


@pytest.fixture
def days(tmp_path):
    return Days(tmp_path)


def _changes(days, rebuilt, stored):
    """What two tables of one chain-day give, for its one store type."""
    days.chain_day(rebuilt, stored)
    return days.compare()["changes"][D2]["osherad"]


def test_each_change_is_counted_in_its_own_column(days):
    dearer = [SALE | {"price": "6.00", "price_exact": "6"}]
    stored = made([row("1"), row("2"), row("3"), row("4"), row("6")])
    rebuilt = made([row("1", low="6.40"), row("2", promotions=dearer), row("3", wide=False), row("5"),
                    row("6", listed="6.600", promotions=dearer)])
    assert _changes(days, rebuilt, stored) == {"products": 6, "not_in_both": 2, "prices": 2, "sales": 2, "other": 1}


@pytest.mark.parametrize("column, value, group", [
    ("listed", "6.501", "prices"), ("low", "6.49", "prices"), ("high", "6.91", "prices"),
    ("promotions", [], "sales"), ("name", "Milk 3%", "other"), ("size_amount", "1000.0", "other"),
    ("size_kind", "weight", "other"), ("listing", 2, "other"), ("wide", False, "other"),
    ("on_promotion", False, "other"), ("next_start", "2026-01-09", "other"), ("weighed", True, "other")])
def test_a_change_in_any_one_column_is_counted(days, column, value, group):
    assert _changes(days, made([row(**{column: value})]), made()) == SAME | {group: 1}


def test_every_column_of_the_layout_has_a_change_above():
    (mark,) = [mark for mark in test_a_change_in_any_one_column_is_counted.pytestmark if mark.name == "parametrize"]
    assert {"column", "code", *(column for column, _, _ in mark.args[1])} == {name for name, _ in COLUMNS}


def test_a_product_changed_twice_over_is_one(days):
    changed = row(listed="7.000", low="7.00", high="7.00", name="Milk 3%", wide=False)
    assert _changes(days, made([changed]), made()) == SAME | {"prices": 1, "other": 1}


def test_a_column_this_code_has_never_heard_of_is_compared_too(days):
    columns = (*COLUMNS, ("shelf life", "VARCHAR"))
    assert _changes(days, made([row() | {"shelf life": "a day"}], columns),
                    made([row() | {"shelf life": "a week"}], columns)) == SAME | {"other": 1}


def _times(days, day, slug="osherad"):
    """When the chain-day's note and its two items tables were last changed, None for one that is not there."""
    paths = {"note": day_folder(days.home, day) / f"read-{slug}.json",
             "rebuilt": items_path(days.home / "tables", slug, day),
             "stored": items_path(days.home / "stored" / "tables", slug, day)}
    return {name: path.stat().st_mtime_ns if path.exists() else None for name, path in paths.items()}


def test_the_same_tables_give_no_change(days):
    """NULL beside NULL is the same, in a promotion too; the same code at another store type is another product."""
    empty = row("2", size_amount=None, size_kind=None, on_promotion=None, next_start=None, promotions=None)
    rows = [row("1"), empty, row("1", column="another", listed="9.000", low="9.00", high="9.00")]
    days.chain_day(made(rows, types=("another", "osherad")), made(rows[::-1], types=("another", "osherad")))
    found = days.compare()
    assert found == {
        "code": PRESENT, "stored_at": AT, "days": {D2: {"read": ["osherad"], "no_files": []}}, "other_code": {},
        "unfinished": {}, "no_stored": [], "times": {D2: {"osherad": _times(days, DAY2)}},
        "changes": {D2: {"another": SAME, "osherad": SAME | {"products": 2}}},
        "files": {}, "promotion_names": {}, "one_side": {"rebuilt": {}, "stored": {}},
        "promotions_error": {"rebuilt": {}, "stored": {}}}


@pytest.mark.parametrize("nothing_in", ["rebuilt", "stored"])
def test_nothing_beside_a_value_is_a_change(days, nothing_in):
    nothing = made([row(listed=None, promotions=None, size_kind=None)])
    tables = (nothing, made()) if nothing_in == "rebuilt" else (made(), nothing)
    assert _changes(days, *tables) == SAME | {"prices": 1, "sales": 1, "other": 1}


def test_nothing_inside_a_promotion_beside_a_value_is_a_change(days):
    assert _changes(days, made([row(promotions=[SALE | {"price": None}])]), made()) == SAME | {"sales": 1}


@pytest.mark.parametrize("side", ["rebuilt", "stored"])
def test_a_column_only_one_table_has_is_named_and_not_counted(days, side):
    """Whichever column it is, the one that holds the sales too; each day once, however many of its chains have it."""
    fewer = made(columns=[column for column in COLUMNS if column[0] not in ("high", "promotions", "weighed")])
    for day, slug in ((DAY3, "osherad"), (DAY3, "carrefour"), (DAY2, "osherad"), (DAY2, "carrefour")):
        days.chain_day(*((made(), fewer) if side == "rebuilt" else (fewer, made())), day=day, slug=slug)
    days.chain_day(made(), made(), day=DAY1)
    found = days.compare()
    other = {"rebuilt": "stored", "stored": "rebuilt"}[side]
    assert found["one_side"] == {side: dict.fromkeys(("high", "promotions", "weighed"), [D2, D3]), other: {}}
    assert found["changes"] == {day: {"osherad": SAME} for day in (D1, D2, D3)}


@pytest.mark.parametrize("name, kind", [("listed", "DECIMAL(12,2)"), ("code", "BIGINT")])
def test_a_column_of_another_type_is_red_and_named(days, name, kind):
    others = {column: had for column, had in COLUMNS} | {name: kind}
    days.chain_day(made(), made(columns=list(others.items())))
    with pytest.raises(Refused) as why:
        days.compare()
    assert str(why.value) == (f"osherad on {D2}: the column {name} is {dict(COLUMNS)[name]} in the rebuilt table and "
                              f"{kind} in the stored one, so they cannot be compared")


def test_only_days_read_by_the_present_source_are_compared(days):
    """Every chain of a day, or none of it; each day left out says which chains it is for. Every chain has both its
    tables on every day, so only the notes keep one out."""
    def day(n):
        return date(2026, 1, n)

    for n in range(1, 11):
        for slug in ("osherad", "ramilevy", "carrefour", "shufersal"):
            days.chain_day(chain(slug), chain(slug), day=day(n), slug=slug)
    days.read(day(1), commit="another, with the same src/")
    days.fetched(day(1), osherad=FOUND, ramilevy=FOUND, yochananof=NO_FILES, carrefour=NO_FILES)
    days.fetched(day(2), osherad=FOUND, ramilevy=FOUND)
    days.read(day(2), "ramilevy", src="another")
    days.fetched(day(3), osherad=FOUND, ramilevy=FOUND)
    (day_folder(days.home, day(3)) / "read-ramilevy.json").unlink()
    days.fetched(day(4), osherad=NO_FILES, ramilevy=NO_FILES)
    write(day_folder(days.home, day(5)) / "fetched.json", {"day": str(day(5)), "chains": None})
    days.fetched(day(6), osherad=FOUND | {"PromoFull": 4})
    days.fetched(day(7), osherad=FOUND | {"store_list": "2026-01-07"})
    days.fetched(day(8), osherad=FOUND, ramilevy=FOUND, carrefour=FOUND, shufersal=FOUND)
    days.read(day(8), "ramilevy", src="another")
    days.read(day(8), "carrefour", src="another", found=NO_FILES)
    days.read(day(8), "shufersal", src="another")
    (day_folder(days.home, day(9)) / "fetched.json").unlink()
    days.fetched(day(10), osherad=FOUND | {"PriceFull": 4})
    found = days.compare()
    assert found["days"] == {D1: {"read": ["osherad", "ramilevy"], "no_files": ["carrefour", "yochananof"]}}
    assert found["other_code"] == {D2: ["ramilevy"], "2026-01-08": ["ramilevy", "shufersal"]}
    assert found["unfinished"] == {D3: ["ramilevy"], "2026-01-04": [], "2026-01-05": [], "2026-01-06": ["osherad"],
                                   "2026-01-07": ["osherad"], "2026-01-08": ["carrefour"], "2026-01-09": [],
                                   "2026-01-10": ["osherad"]}
    assert found["changes"] == {D1: {"osherad": SAME, "ramilevy": SAME}}


def test_a_chain_with_one_kind_of_file_is_read_and_not_one_with_none(days):
    """Price files alone, or promotion files alone, beside each other and on a day that has no other."""
    prices, promotions = FOUND | {"PromoFull": 0}, FOUND | {"PriceFull": 0}
    for day, found in ((DAY1, {"osherad": prices, "ramilevy": promotions}), (DAY2, {"osherad": promotions}),
                       (DAY3, {"osherad": prices})):
        for slug in found:
            days.chain_day(chain(slug), chain(slug), day=day, slug=slug)
            days.read(day, slug, found=found[slug])
        days.fetched(day, **found, yochananof=NO_FILES)
    found = days.compare()
    assert found["unfinished"] == {}
    assert found["days"] == {D1: {"read": ["osherad", "ramilevy"], "no_files": ["yochananof"]},
                             D2: {"read": ["osherad"], "no_files": ["yochananof"]},
                             D3: {"read": ["osherad"], "no_files": ["yochananof"]}}


def test_a_day_with_no_stored_table_is_named_not_counted(days):
    days.chain_day(made(), made())
    days.chain_day(slug="ramilevy")
    days.chain_day(day=DAY3)
    found = days.compare()
    assert found["no_stored"] == [[D2, "ramilevy"], [D3, "osherad"]]
    assert found["changes"] == {D2: {"osherad": SAME}}
    assert found["days"] == {D2: {"read": ["osherad", "ramilevy"], "no_files": []},
                             D3: {"read": ["osherad"], "no_files": []}}
    assert found["one_side"] == {"rebuilt": {}, "stored": {}} and found["files"] == found["promotion_names"] == {}


def test_other_files_or_another_store_list_are_named(days):
    days.chain_day(made(included=4), made(), day=DAY1)
    days.chain_day(chain("ramilevy", with_file=2), chain("ramilevy"), day=DAY1, slug="ramilevy")
    days.chain_day(made(promo_files=1), made(promo_files=2), day=DAY2)
    days.chain_day(made(files=("PromoFull-001.gz", "PromoFull-004.gz", "PromoFull-005.gz")),
                   made(files=("PromoFull-001.gz", "PromoFull-002.gz", "PromoFull-004.gz")), day=DAY3)
    days.chain_day(made(files=NAMES[:2]), made(), day=DAY3, slug="ramilevy")
    found = days.compare()
    assert found["promotion_names"] == {D3: {"osherad": [1, 1], "ramilevy": [0, 1]}}
    assert found["files"] == {D1: {"osherad": {"included": [4, 3]}, "ramilevy": {"with_file": [2, 3]}},
                              D2: {"osherad": {"promo_files": [1, 2]}}}


def test_a_store_type_s_list_is_named_by_store_type(days):
    """Each store type of the chain by itself; one that only one of the tables knows has no stores in the other."""
    days.chain_day(made(types=("osherad", "new")), made(included=4))
    found = days.compare()
    assert found["files"] == {D2: {"osherad": {"included": [3, 4]},
                                   "new": {"included": [3, 0], "with_file": [3, 0], "promo_files": [3, 0]}}}


def test_nothing_read_by_this_source_is_red(days):
    say = "^no day has been read with src/ as in commit c0331: run `rebuild_days` first$"
    with pytest.raises(Refused, match=say):
        days.compare()
    days.chain_day(made(), made())
    days.read(DAY2, src="another")
    with pytest.raises(Refused, match=say):
        days.compare()


def test_every_store_type_of_a_chain_read_has_its_line(days):
    """One with no product in either table, one that only the rebuilt or only the stored report knows."""
    days.chain_day(made(types=("osherad", "empty", "new")), made(types=("osherad", "empty", "old")))
    nothing = SAME | {"products": 0}
    assert days.compare()["changes"] == {D2: {"osherad": SAME, "empty": nothing, "new": nothing, "old": nothing}}


def unread(text, **report):
    """A table whose promotions were not read, `text` saying why."""
    return made([row(on_promotion=None, promotions=None)], error=text, promo_files=0, **report)


def test_promotions_not_read_are_named(days):
    """By table: the rebuilt one's with a stored table or none, the stored one's where the two were compared, and both
    where neither was read, which gives no change."""
    days.chain_day(unread("why not"), made())
    days.chain_day(unread("why not"), slug="ramilevy")
    days.chain_day(made(), unread("not then"), day=DAY3)
    days.chain_day(unread("why not"), unread("not then"), day=DAY1)
    found = days.compare()
    assert found["promotions_error"] == {
        "rebuilt": {D1: {"osherad": "why not"}, D2: {"osherad": "why not", "ramilevy": "why not"}},
        "stored": {D1: {"osherad": "not then"}, D3: {"osherad": "not then"}}}
    assert found["changes"] == {D1: {"osherad": SAME}, D2: {"osherad": SAME | {"sales": 1, "other": 1}},
                                D3: {"osherad": SAME | {"sales": 1, "other": 1}}}


@pytest.mark.parametrize("side", ["rebuilt", "stored"])
def test_promotion_files_not_read_are_not_said_to_differ(days, side):
    """They were there: the report of a table whose promotions were not read says 0 stores with one, and has no names.
    What it says of the store list and the price files still counts."""
    tables = (unread("why not", included=2), made()) if side == "rebuilt" else (made(), unread("not then", included=4))
    days.chain_day(*tables)
    found = days.compare()
    assert found["files"] == {D2: {"osherad": {"included": [2, 3] if side == "rebuilt" else [3, 4]}}}
    assert found["promotion_names"] == {}


def test_nothing_is_compared_before_the_stored_tables_are_copied(days):
    """Every chain-day would be one with no stored table, and none would differ."""
    days.chain_day(made(), made())
    (days.home / "stored" / "at.json").unlink()
    with pytest.raises(Refused, match="^the stored tables have not been copied: run `stored` first$"):
        days.compare()


def test_a_comparison_says_which_files_it_was_made_from(days, monkeypatch):
    """By the time of each as it began on them: a table changed under it is then another than the one it names."""
    days.chain_day(made(), made())
    days.chain_day(day=DAY3, slug="ramilevy")
    for at, path in enumerate(sorted(days.home.rglob("*osherad*/**/*.parquet"))):
        os.utime(path, ns=(at, at))
    before = {D2: {"osherad": _times(days, DAY2)}, D3: {"ramilevy": _times(days, DAY3, "ramilevy")}}
    assert before[D3]["ramilevy"]["stored"] is None and None not in before[D2]["osherad"].values()
    changes = module._changes

    def read_again_meanwhile(con, rebuilt, stored):
        for path in (rebuilt, stored, day_folder(days.home, DAY2) / "read-osherad.json"):
            os.utime(path, ns=(9, 9))
        return changes(con, rebuilt, stored)

    monkeypatch.setattr(module, "_changes", read_again_meanwhile)
    assert days.compare()["times"] == before


def test_a_comparison_says_which_copy_it_was_made_from(days):
    """The stored tables copied again since, compare.json still names the copy it knows."""
    days.chain_day(made(), made())
    days.compare()
    days.copied(LATER)
    assert json.loads((days.home / "compare.json").read_text())["stored_at"] == AT
    assert days.compare()["stored_at"] == LATER


@pytest.mark.parametrize("ended", [False, True])
def test_a_copy_begun_during_a_comparison_makes_it_red(days, monkeypatch, ended):
    """`stored` takes its note away as it begins, and writes another as it ends: either way, some of the tables compared
    may be of the one copy and some of the other."""
    changes = module._changes

    def copied_meanwhile(*tables):
        (days.home / "stored" / "at.json").unlink()
        if ended:
            days.copied(LATER)
        return changes(*tables)

    monkeypatch.setattr(module, "_changes", copied_meanwhile)
    days.chain_day(made(), made())
    with pytest.raises(Refused, match="^the stored tables were copied again while they were compared: run `stored`, "
                                      "then `compare`$"):
        days.compare()
    assert not (days.home / "compare.json").exists()


@pytest.mark.parametrize("name", ["items.parquet", "report.json"])
def test_a_table_not_whole_is_red_and_named(days, name):
    days.chain_day(made(), made())
    path = items_path(days.home / "stored" / "tables", "osherad", DAY2).with_name(name)
    path.write_bytes(path.read_bytes()[:40])
    with pytest.raises((Refused, ValueError)) as why:
        days.compare()
    assert str(path) in str(why.value) and "\n" not in str(why.value)


def test_what_duckdb_says_is_cut_to_one_line(days, monkeypatch):
    """Out of memory, say: it goes on with what may help."""
    def short(*tables):
        raise duckdb.OutOfMemoryException("Out of Memory Error: failed to allocate data\n\nPossible solutions:\n* fewer")

    monkeypatch.setattr(module, "_changes", short)
    days.chain_day(made(), made())
    with pytest.raises(Refused) as why:
        days.compare()
    assert str(why.value) == f"osherad on {D2}: Out of Memory Error: failed to allocate data"


@pytest.mark.parametrize("tables", ["tables", "stored/tables"])
def test_a_table_with_no_report_is_red_and_named(days, tables):
    days.chain_day(made(), made())
    path = items_path(days.home / tables, "osherad", DAY2).with_name("report.json")
    path.unlink()
    with pytest.raises(Refused) as why:
        days.compare()
    assert str(why.value) == f"{path} is not there, so what its table was made from is not known"


def test_a_red_comparison_leaves_no_earlier_one(days):
    days.chain_day(made(), made())
    days.compare()
    days.read(DAY2, src="another")
    with pytest.raises(Refused):
        days.compare()
    assert not (days.home / "compare.json").exists()


@pytest.mark.parametrize("whole", [True, False])
def test_what_does_not_fit_in_memory_stays_under_data_rebuild(days, monkeypatch, whole):
    given, connect = [], module.connect

    def connected(env):
        given.append(env)
        return connect(env)

    monkeypatch.setattr(module, "connect", connected)
    days.chain_day(made(), made() if whole else made(columns=[("code", "BIGINT")]))
    try:
        days.compare()
    except Refused:
        assert not whole
    assert given == [{TEMP_DIRECTORY_VAR: str(days.home / "tmp" / "compare")}]
    assert not (days.home / "tmp" / "compare").exists()


def test_stored_copies_the_items_tables_and_says_when(tmp_path, capsys):
    """By Israel's clock, to the second: a copy with nothing new to fetch can follow another within the minute."""
    project = Project(tmp_path)
    kept = project.items / "chain=osherad" / f"date={D2}"
    kept.mkdir(parents=True)
    (kept / "items.parquet").write_text("a table\n")
    assert project.step("stored", now=NOW.replace(second=7, microsecond=900_000)) == 0
    assert project.calls == [["sh", "scripts/sync.sh", "--items"]]
    copied = items_path(project.home / "stored" / "tables", "osherad", DAY2)
    assert copied.read_text() == "a table\n"
    assert json.loads((project.home / "stored" / "at.json").read_text()) == {"at": AT}
    assert capsys.readouterr().out == f"the stored items tables copied, as the archive held them at {AT}\n"


def test_a_copy_cut_off_leaves_no_time_of_an_earlier_one(tmp_path, capsys):
    project = Project(tmp_path)
    assert project.step("stored") == 0

    def cut(root, args, cwd=None, env={}):
        raise Refused("sh scripts/sync.sh --items exited 1")

    assert project.step("stored", run=cut) == 1
    assert capsys.readouterr().err == "sh scripts/sync.sh --items exited 1\n"
    assert not (project.home / "stored" / "at.json").exists()


def test_the_step_says_which_days_it_compared(days, capsys):
    """And how much it did not: a chain-day with no stored table is not compared, though it was read."""
    project = Project.__new__(Project)   # its `step` alone, over the tables made here
    project.root, project.run = days.root, days.run
    assert project.step("compare") == 1
    assert capsys.readouterr().err.startswith("no day has been read")
    days.chain_day(day=DAY1)
    assert project.step("compare") == 0
    assert capsys.readouterr().out == (
        "compared with the stored tables: no day; chain-days with no stored table: 1; days left out: 0\n")
    days.chain_day(made(), made())
    days.chain_day(slug="ramilevy")
    days.chain_day(made(), made(), day=DAY3)
    for day in (4, 5, 6):   # read by other code, not read, and both
        days.fetched(date(2026, 1, day), osherad=FOUND, ramilevy=FOUND)
        for slug in ("osherad", "ramilevy")[:1 if day == 6 else 2]:
            days.read(date(2026, 1, day), slug, src="another")
    (day_folder(days.home, date(2026, 1, 5)) / "read-osherad.json").unlink()
    (day_folder(days.home, date(2026, 1, 5)) / "read-ramilevy.json").unlink()
    assert project.step("compare") == 0
    assert capsys.readouterr().out == (
        f"compared with the stored tables: {D2}, {D3}; chain-days with no stored table: 2; days left out: 3\n")
