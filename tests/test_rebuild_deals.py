"""`deals` (`rebuild.deals`; docs/rebuild-past-days.md, "The steps"): the dbt models run over the stored tables, and
over the same tables with the rebuilt days in their place, a week at a time; nothing stored is changed by it; and
nothing is counted once the tables are no longer those that were compared.

In most tests dbt is a stand-in (`Counting`); in test_a_change_to_an_early_day_moves_a_later_day_s_deals it is dbt."""
import json
import os
import shutil
from datetime import date, timedelta

import duckdb
import pytest

from rebuild import commands
from rebuild import compare as comparing
from rebuild.deals import compared, deals, mix, weeks
from rebuild.guard import Refused
from rebuild.notes import day_folder
from rebuild.report import report
from rebuild_project import REPO, Project, tree
from shopper.extract import extract_chain_day
from shopper.items import items_path
from shopper_golden import write_day
from test_dbt_golden import SHUFERSAL_DAYS, day_of
from test_rebuild_compare import AT, D1, D2, D3, DAY1, DAY2, DAY3, FOUND, LATER, Days, chain, made, row


def rows(count, slug="osherad"):
    """A chain-day's table of so many products."""
    return made([row(str(code), column=slug) for code in range(count)], types=(slug,))


class Counting(Days):
    """`Days` with a dbt that writes down what it was asked and gives a table's products for its deals, but for the days
    outside the week it is told: those it gives 0, as the model does."""

    def __init__(self, root):
        super().__init__(root)
        self.asked = []

    def run(self, root, args, cwd=None, env={}):
        if args[0] == "git":
            return super().run(root, args, cwd, env)
        assert root == self.root
        self.asked.append((list(args), cwd, dict(env)))
        given = json.loads(args[args.index("--vars") + 1])
        if "first_judged" in given:
            with duckdb.connect(env["GROCERY_DBT_DB"]) as con:
                con.execute("CREATE OR REPLACE TABLE store_type_deals AS SELECT date AS day, \"column\" AS store_type, "
                            "count(*) FILTER (WHERE date BETWEEN ?::DATE AND ?::DATE) AS deals FROM read_parquet(?, "
                            "hive_partitioning = true) GROUP BY date, \"column\"",
                            [given["first_judged"], given["last_judged"], f"{given['tables']}/items/*/*/items.parquet"])
        return ""

    def store(self, day, slug="osherad", count=1):
        self.table(self.home / "stored" / "tables", day, slug, rows(count, slug))

    def deals(self):
        counted = deals(self.root, self.home, self.run)
        assert json.loads((self.home / "deals.json").read_text()) == counted
        return counted


@pytest.fixture
def days(tmp_path):
    return Counting(tmp_path)


def test_weeks_cover_every_day_once():
    first = date(2026, 11, 25)
    found = weeks(first, first + timedelta(days=32))
    assert [(end - start).days + 1 for start, end in found] == [7, 7, 7, 7, 5]
    assert [start + timedelta(days=n) for start, end in found for n in range((end - start).days + 1)] == [
        first + timedelta(days=n) for n in range(33)]
    assert weeks(first, first) == [(first, first)]
    assert weeks(first, first + timedelta(days=6)) == [(first, first + timedelta(days=6))]
    assert weeks(first, first - timedelta(days=1)) == []


def _tables(folder):
    """The bytes of every file under `folder`, by path."""
    return {str(path.relative_to(folder)): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file()}


def test_mix_puts_the_rebuilt_days_in_place_and_leaves_the_stored_alone(days):
    days.chain_day(rows(2), rows(1), day=DAY2)
    days.chain_day(rows(3, "ramilevy"), day=DAY3, slug="ramilevy")   # no stored table of it
    days.store(DAY1)
    days.store(DAY2, "ramilevy")
    stored, rebuilt = days.home / "stored", days.home / "tables"
    before = tree(stored), tree(rebuilt)
    mixed = mix(days.home, [(D2, "osherad"), (D3, "ramilevy")])
    assert mixed == days.home / "mixed" / "tables"
    ours, theirs = _tables(rebuilt), _tables(stored / "tables")
    assert len(ours) == 4 and len(theirs) == 6 and len(theirs.keys() & ours.keys()) == 2
    assert _tables(mixed) == theirs | ours
    assert (tree(stored), tree(rebuilt)) == before
    for name in theirs | ours:   # a link to the file itself: nothing is copied
        assert (mixed / name).samefile((rebuilt if name in ours else stored / "tables") / name)
    mix(days.home, [])   # anew each time: no rebuilt day of an earlier mix is left in it
    assert _tables(mixed) == theirs
    assert (tree(stored), tree(rebuilt)) == before


DBT = [("--select", "+int_day_prices", "stg_store_type_days"), ("--select", "product_deals", "store_type_deals")]


def test_dbt_is_asked_a_week_at_a_time_over_both_sets(days):
    """From the first rebuilt day to the last one stored, whatever came before and between; each week's counts are read
    before the next replaces them, and of its own days alone."""
    for n in range(1, 11):
        day = date(2026, 1, n)
        if n in (2, 5):
            days.chain_day(rows(7), rows(n), day=day)
        else:
            days.store(day, count=n)
    days.compare()
    old = days.home / "dbt" / "stored" / "dbt.duckdb"
    old.parent.mkdir(parents=True)
    old.write_text("of an earlier count\n")
    counted = days.deals()
    expected = []
    for name, tables in (("stored", days.home / "stored" / "tables"), ("rebuilt", days.home / "mixed" / "tables")):
        work = days.home / "dbt" / name
        for select, judged in ((DBT[0], {}), (DBT[1], {"first_judged": "2026-01-02", "last_judged": "2026-01-08"}),
                               (DBT[1], {"first_judged": "2026-01-09", "last_judged": "2026-01-10"})):
            expected.append(([str(days.root / ".venv-dbt" / "bin" / "dbt"), "run", *select,
                              "--target-path", str(work / "target"), "--log-path", str(work / "logs"),
                              "--vars", json.dumps({"tables": str(tables)} | judged)],
                             days.root / "dbt", {"GROCERY_DBT_DB": str(work / "dbt.duckdb")}))
    assert days.asked == expected
    stored = {f"2026-01-{n:02}": {"osherad": n} for n in range(2, 11)}
    assert counted == {"first": D2, "last": "2026-01-10", "stored": stored,
                       "rebuilt": stored | {D2: {"osherad": 7}, "2026-01-05": {"osherad": 7}}}


def test_a_rebuilt_day_with_no_stored_table_is_counted_with_the_rebuilt_alone(days):
    days.chain_day(rows(2), day=DAY1)
    days.store(DAY1, "ramilevy")
    days.store(DAY2)
    days.compare()
    assert days.deals() == {"first": D1, "last": D2, "stored": {D1: {"ramilevy": 1}, D2: {"osherad": 1}},
                            "rebuilt": {D1: {"osherad": 2, "ramilevy": 1}, D2: {"osherad": 1}}}


def test_a_range_rebuilt_after_the_last_stored_day_has_no_day_to_count(days):
    days.store(DAY1)
    days.chain_day(rows(2), day=DAY3)
    days.compare()
    assert days.deals() == {"first": D3, "last": D1, "stored": {}, "rebuilt": {}}


def _note(days):
    return day_folder(days.home, DAY3) / "read-osherad.json"


def _last_changed(path, at):
    """Make `path` last changed at `at`, in nanoseconds; the time it had."""
    had = path.stat().st_mtime_ns
    os.utime(path, ns=(at, at))
    return had


def _gone(days):
    shutil.rmtree(items_path(days.home / "tables", "osherad", DAY3).parent)


def _unread(days):
    _note(days).unlink()


def _other_code(days):
    """The note's time as it was, so its code alone tells."""
    at = _note(days).stat().st_mtime_ns
    days.read(DAY3, src="another")
    _last_changed(_note(days), at)


def _other_files(days):
    days.fetched(DAY3, ramilevy=FOUND, osherad=FOUND | {"PriceFull": 4})


def _begun(days):
    (day_folder(days.home, DAY3) / "fetched.json").write_text(json.dumps({"day": D3, "chains": None}))


def _never_fetched(days):
    (day_folder(days.home, DAY3) / "fetched.json").unlink()


def _read_whole_from_other_files(days):
    """Fetched and read again to the end by the same code: the notes agree, and only their time tells."""
    at = _note(days).stat().st_mtime_ns
    _other_files(days)
    days.read(DAY3, found=FOUND | {"PriceFull": 4})
    _last_changed(_note(days), at + 1)


def _read_with_the_clock_set_back(days):
    """The same, on a clock an hour behind the comparison's."""
    _last_changed(_note(days), _note(days).stat().st_mtime_ns - 3600 * 10 ** 9)


def _table_replaced(days):
    """And its note not touched."""
    table = items_path(days.home / "tables", "osherad", DAY3)
    _last_changed(table, table.stat().st_mtime_ns - 1)


def _stored_table_replaced(days):
    """By a sync run by hand, say, which writes no time of a copy."""
    table = items_path(days.home / "stored" / "tables", "osherad", DAY3)
    _last_changed(table, table.stat().st_mtime_ns + 1)


def _copied_again(days):
    days.copied(LATER)


def _being_copied(days):
    (days.home / "stored" / "at.json").unlink()


READ_AGAIN = f"{D3} osherad was read again since the comparison: run the report again"
COPIED_AGAIN = "the stored tables were copied again since the comparison: run the report again"


@pytest.mark.parametrize("step", ["deals", "report"])
@pytest.mark.parametrize("since, why", [
    (_gone, READ_AGAIN), (_unread, READ_AGAIN), (_other_code, READ_AGAIN), (_other_files, READ_AGAIN),
    (_begun, READ_AGAIN), (_never_fetched, READ_AGAIN), (_read_whole_from_other_files, READ_AGAIN),
    (_read_with_the_clock_set_back, READ_AGAIN), (_table_replaced, READ_AGAIN), (_stored_table_replaced, COPIED_AGAIN),
    (_copied_again, COPIED_AGAIN), (_being_copied, COPIED_AGAIN)], ids=lambda given: getattr(given, "__name__", ""))
def test_a_table_gone_since_compare_is_red(days, step, since, why):
    """Its last chain-day, so every one is looked at; the counts of an earlier run go, and no other is made."""
    days.chain_day(made(), made(), day=DAY2)
    days.chain_day(chain("ramilevy"), chain("ramilevy"), day=DAY3, slug="ramilevy")
    days.chain_day(made(), made(), day=DAY3)
    days.compare()
    days.deals()
    report(days.home)
    asked = len(days.asked)
    shutil.rmtree(days.home / "mixed")
    since(days)
    with pytest.raises(Refused) as red:
        days.deals() if step == "deals" else report(days.home)
    assert str(red.value) == why
    assert not (days.home / ("deals.json" if step == "deals" else "report.md")).exists()
    assert len(days.asked) == asked and not (days.home / "mixed").exists()


@pytest.mark.parametrize("stored", [True, False])
def test_a_chain_day_read_again_during_the_comparison_is_red(days, monkeypatch, stored):
    """To its end, after its tables were looked at; or not yet, its table being away as the comparison came to it, which
    looks no further at a chain-day with no stored one."""
    days.chain_day(made(), made() if stored else None, day=DAY3)
    days.store(DAY2)
    changes = comparing._changes

    def read_again_after(*tables):
        found = changes(*tables)
        _last_changed(_note(days), _note(days).stat().st_mtime_ns + 1)
        return found

    if stored:
        monkeypatch.setattr(comparing, "_changes", read_again_after)
    else:
        items_path(days.home / "tables", "osherad", DAY3).unlink()
    days.compare()
    with pytest.raises(Refused) as red:
        days.deals()
    assert str(red.value) == READ_AGAIN


def test_the_comparison_is_given_back_whole_when_nothing_changed(days):
    """Read by an earlier commit with the same src/, too."""
    days.chain_day(made(), made())
    days.read(DAY2, commit="another, with the same src/")
    found = days.compare()
    assert compared(days.home) == found


def test_nothing_is_counted_before_a_comparison(days):
    days.chain_day(made(), made())
    with pytest.raises(Refused, match="^the stored tables have not been compared: run `compare` first$"):
        days.deals()


def test_no_stored_table_at_all_is_red(days):
    days.chain_day(made())
    days.compare()
    with pytest.raises(Refused, match="^the copy of the stored tables holds none: run `stored` again$"):
        days.deals()
    assert days.asked == []


@pytest.mark.parametrize("name, tables, day, slug", [
    ("stored", "stored/tables", DAY1, "osherad"), ("stored", "stored/tables", DAY3, "ramilevy"),
    ("rebuilt", "mixed/tables", DAY1, "osherad"), ("rebuilt", "mixed/tables", DAY2, "yochananof")])
def test_a_chain_day_dbt_gives_no_count_for_is_red(days, monkeypatch, name, tables, day, slug):
    """At either end, in either set, one with no stored table and one store type of two: with no count it would read as
    no deal, in both sets the same."""
    two = made([row(), row(column="another")], types=("another", "osherad"))
    days.chain_day(two, two, day=DAY1)
    days.chain_day(chain("yochananof"), day=DAY2, slug="yochananof")
    days.store(DAY1, "ramilevy")
    days.store(DAY3, "ramilevy")
    days.compare()
    run = days.run

    def but_one(root, args, cwd=None, env={}):
        run(root, args, cwd, env)
        if args[0] != "git" and "first_judged" in args[-1] and str(days.home / tables) in args[-1]:
            with duckdb.connect(env["GROCERY_DBT_DB"]) as con:
                con.execute("DELETE FROM store_type_deals WHERE day = ? AND store_type = ?", [day, slug])
        return ""

    monkeypatch.setattr(days, "run", but_one)
    with pytest.raises(Refused) as red:
        days.deals()
    assert str(red.value) == f"dbt gave no count for {slug} on {day}, which the {name} tables hold"
    assert not (days.home / "deals.json").exists()


def test_a_stored_day_with_no_report_is_red(days):
    """dbt takes a table with none for no table. One before the first rebuilt day is not counted, so not missed."""
    for day in (DAY1, DAY3):
        days.store(day)
    days.chain_day(made(), made(), day=DAY2)
    days.compare()
    items_path(days.home / "stored" / "tables", "osherad", DAY1).with_name("report.json").unlink()
    assert days.deals()["stored"].keys() == {D2, D3}
    items_path(days.home / "stored" / "tables", "osherad", DAY3).with_name("report.json").unlink()
    with pytest.raises(Refused, match=f"^dbt gave no count for osherad on {D3}, which the stored tables hold$"):
        days.deals()


def test_what_duckdb_says_of_the_counts_is_cut_to_one_line(days, monkeypatch):
    """No table of counts, say: dbt ended well and made none."""
    days.chain_day(made(), made())
    days.compare()

    def none_made(root, args, cwd=None, env={}):
        duckdb.connect(env["GROCERY_DBT_DB"]).close()
        return ""

    monkeypatch.setattr(days, "run", none_made)
    with pytest.raises(Refused) as red:
        days.deals()
    assert str(red.value) == (f"the stored tables' deals of {D2} to {D2}: Catalog Error: Table with name "
                              "store_type_deals does not exist!")


def test_a_count_cut_off_leaves_no_earlier_one(days, monkeypatch):
    days.chain_day(made(), made())
    days.compare()
    days.deals()

    def cut(self, *given, **more):
        raise Refused("dbt run exited 1")

    monkeypatch.setattr(Counting, "run", cut)
    with pytest.raises(Refused, match="^dbt run exited 1$"):
        days.deals()
    assert not (days.home / "deals.json").exists()


def test_the_step_says_which_days_it_counted(days, capsys):
    project = Project.__new__(Project)   # its `step` alone, over the tables made here
    project.root, project.run = days.root, days.run
    assert project.step("deals") == 1
    assert capsys.readouterr().err == "the stored tables have not been compared: run `compare` first\n"
    days.chain_day(made(), made())
    days.store(DAY3)
    days.compare()
    assert project.step("deals") == 0
    assert capsys.readouterr().out == (
        f"deals counted from {D2} to {D3}, from the stored tables and with the rebuilt days in their place\n")


def test_the_step_says_when_no_stored_day_is_left_to_count(days, capsys):
    project = Project.__new__(Project)
    project.root, project.run = days.root, days.run
    days.store(DAY1)
    days.chain_day(made(), day=DAY3)
    days.compare()
    assert project.step("deals") == 0
    assert capsys.readouterr().out == (
        f"no deals to count: the first day read again is {D3} and the last one stored {D1}\n")


def test_a_change_to_an_early_day_moves_a_later_day_s_deals(tmp_path, monkeypatch):
    """dbt itself, over the golden's Shufersal days (tests/test_dbt_golden.py; tests/shopper_golden.py, "The
    verdicts"). U3 is at 9.90 on days 93 to 105 and on sale at 7.90 from day 106, so on day 120 its 26 tracked days are
    half and half and the higher middle is 9.90: a deal, one of Universe's 6. With day 105 read as 7.90 the middle is
    7.90, on day 120 and, of 25 days, on day 119, and its sale is no deal on either. No table of those two days
    changed. This process has settings of dbt's own, which would have it count nothing."""
    monkeypatch.setenv("DBT_EMPTY", "1")
    raw, days = tmp_path / "raw", Days(tmp_path / "project")
    stored, early, last = days.home / "stored" / "tables", day_of(105), day_of(120)
    write_day(raw, 1)   # the store lists
    for n in SHUFERSAL_DAYS:
        write_day(raw, n)
        extract_chain_day(raw, "shufersal", day_of(n), stored)
    (days.root / ".venv-dbt").symlink_to(REPO / ".venv-dbt")
    (days.root / "dbt").symlink_to(REPO / "dbt")

    def run(root, args, cwd=None, env={}):
        return Days.run(days, root, args) if args[0] == "git" else commands.run(root, args, cwd, env)

    def rebuilt(day):
        """The day fetched and read again, its tables those stored."""
        days.fetched(day, shufersal=FOUND)
        days.read(day, "shufersal")
        source = items_path(stored, "shufersal", day).parent
        return shutil.copytree(source, items_path(days.home / "tables", "shufersal", day).parent) / "items.parquet"

    rebuilt(last)
    days.compare()
    same = deals(days.root, days.home, run)
    assert same["stored"] == same["rebuilt"]
    assert same["stored"].keys() == {str(last)} and same["stored"][str(last)]["shufersal-universe"] == 6
    table = rebuilt(early)
    with duckdb.connect() as con:
        con.execute("CREATE TABLE lowered AS SELECT * REPLACE (if(\"column\" = 'shufersal-universe', 7.9, listed) AS "
                    "listed) FROM read_parquet(?, hive_partitioning = false)", [str(table)])
        con.execute(f"COPY lowered TO '{table}' (FORMAT parquet)")
    assert days.compare()["changes"][str(early)]["shufersal-universe"]["prices"] > 0
    moved = deals(days.root, days.home, run)
    assert (moved["first"], moved["last"], len(moved["stored"])) == (str(early), str(last), 16)
    differ = {(day, store_type): (count, moved["rebuilt"][day][store_type])
              for day, counts in moved["stored"].items() for store_type, count in counts.items()
              if moved["rebuilt"][day][store_type] != count}
    assert differ == {(str(day_of(119)), "shufersal-universe"): (3, 2), (str(last), "shufersal-universe"): (6, 5)}
    assert moved["stored"][str(last)] == same["stored"][str(last)]
