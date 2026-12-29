"""`report` (`rebuild.report`): what `compare` and `deals` found, in the words of docs/rebuild-past-days.md, "The
report", whose example is read from there. The owner reads nothing else of a rebuild, so whatever was not read or not
compared must stand in it by name, and no line may say more than the numbers do."""
import errno
import json
import os
from datetime import date, timedelta
from pathlib import Path

import pytest

from rebuild.compare import COUNTS
from rebuild.guard import Refused
from rebuild.notes import write
from rebuild.report import report, text
from rebuild_project import REPO, Project
from shopper.columns import COLUMNS

AT = "2026-12-29T14:02:31+02:00"
TYPES = tuple(column.key for column in COLUMNS)
D1, D2, D3 = "2026-12-01", "2026-12-02", "2026-12-03"


def counts(products=100, not_in_both=0, prices=0, sales=0, other=0):
    return dict(zip(COUNTS, (products, not_in_both, prices, sales, other)))


def found(days=(D1,), no_files=(), changed={}, **more):
    """compare.json for `days`, every store type of each the same, but for the chain-days with no files, the store types
    `changed` ({(day, store type): counts}) and what else a test gives."""
    no_files = [tuple(pair) for pair in no_files]
    read = {day: [slug for slug in ("carrefour", "osherad", "ramilevy", "shufersal", "yochananof")
                  if (day, slug) not in no_files] for day in days}
    changes = {day: {column.key: changed.get((day, column.key), counts()) for column in COLUMNS
                     if column.slug in read[day]} for day in days}
    return {"code": {"src": "5c0de", "commit": "abc1234def5678900000000000000000000000ff"}, "stored_at": AT,
            "days": {day: {"read": read[day], "no_files": [slug for at, slug in no_files if at == day]}
                     for day in days},
            "other_code": {}, "unfinished": {}, "no_stored": [], "changes": changes, "files": {}, "promotion_names": {},
            "one_side": {"rebuilt": {}, "stored": {}}, "promotions_error": {"rebuilt": {}, "stored": {}}} | more


def counted(first=D1, last="2026-12-27", moved={}, missing=()):
    """deals.json over the days from `first` to `last`: 10 deals at every store type in both sets, but for `moved`
    ({(day, store type): (stored, rebuilt)}) and the (day, store type) pairs with no stored table."""
    day, stored, rebuilt = date.fromisoformat(first), {}, {}
    while str(day) <= last:
        pairs = {key: moved.get((str(day), key), (10, 10)) for key in TYPES}
        stored[str(day)] = {key: before for key, (before, _) in pairs.items() if (str(day), key) not in missing}
        rebuilt[str(day)] = {key: after for key, (_, after) in pairs.items()}
        day += timedelta(days=1)
    return {"first": first, "last": last, "stored": stored, "rebuilt": rebuilt}


def lines(compare, deals=None):
    """The report's lines by what stands before their colon; a line with none by itself."""
    said = text(compare, deals or counted(), AT)
    return {line.partition(": ")[0]: line.partition(": ")[2] for line in said.splitlines()}


def test_the_report_is_the_design_s_example():
    design = (REPO / "docs" / "rebuild-past-days.md").read_text().partition("\n## The report\n")[2]
    example = design.split("```")[1].removeprefix("\n")
    changed = {(D2, "osherad"): counts(9590, sales=41), (D3, "ramilevy"): counts(14210, 2, 3)}
    later = {("2026-12-04", "osherad"): (305, 296), ("2026-12-05", "osherad"): (300, 308),
             **{(f"2026-12-{day:02}", "osherad"): (300, 299) for day in (9, 10, 15, 20, 27)}}
    compare = found((D1, D2, D3), no_files=[(D3, "yochananof")], changed=changed,
                    files={D3: {"ramilevy": {"with_file": [98, 97]}}},
                    one_side={"rebuilt": {"weighed": [D1, D2, D3]}, "stored": {}})
    deals = counted(moved=later | {(D2, "osherad"): (312, 298), (D3, "ramilevy"): (1072, 1072)})
    assert text(compare, deals, AT) == example


def test_the_report_names_what_was_not_read():
    """Each on a day and at a chain of its own, so a name left out is missed."""
    said = lines(found(
        (D1, D2), no_files=[(D1, "yochananof"), (D2, "carrefour")],
        promotions_error={"rebuilt": {D1: {"osherad": "why"}, D2: {"osherad": "why", "ramilevy": "why"}},
                          "stored": {D2: {"shufersal": "why"}}},
        other_code={"2026-12-19": ["osherad", "ramilevy"], "2026-12-20": ["shufersal"]},
        unfinished={"2026-12-21": ["carrefour"], "2026-12-22": []}, no_stored=[[D1, "carrefour"], [D2, "osherad"],
                                                                             [D2, "yochananof"]]))
    assert said["Promotions not read"] == "1 December (Osher Ad), 2 December (Osher Ad, Rami Levy)."
    assert said["Promotions not read in the stored table"] == "2 December (Shufersal)."
    assert said["No files that day"] == ("Yochananof, 1 December; Carrefour, 2 December. Their stored tables stay in "
                                         "place.")
    assert said["Days read by other code, left out"] == "19 December (Osher Ad, Rami Levy), 20 December (Shufersal)."
    assert said["Days begun and not finished, left out"] == "21 December (Carrefour), 22 December (nothing read)."
    assert said["No stored table to compare with"] == "1 December (Carrefour), 2 December (Osher Ad, Yochananof)."


def test_a_chain_with_no_files_and_no_stored_table_is_not_said_to_have_one():
    neither = {(D1, "carrefour-city"), (D1, "carrefour-market")}
    compare = found(no_files=[(D1, "carrefour")])
    assert lines(compare, counted(missing=neither))["No files that day"] == (
        "Carrefour, 1 December (no stored table either).")
    compare = found(no_files=[(D1, "carrefour"), (D1, "osherad")])
    assert lines(compare, counted(missing=neither))["No files that day"] == (
        "Carrefour, 1 December (no stored table either); Osher Ad, 1 December. Its stored table stays in place.")


def test_a_chain_whose_promotions_neither_table_has_is_named():
    """It gives no change, so without its name it would pass as the same."""
    unread = {D1: {"ramilevy": "why"}}
    said = text(found(promotions_error={"rebuilt": unread, "stored": unread}), counted(), AT)
    assert "9 of the 9 store-type days read came out the same" in said
    assert ("\nPromotions not read: 1 December (Rami Levy).\n"
            "Promotions not read in the stored table: 1 December (Rami Levy).\n") in said


NONE = """
Other days whose deal count moved: none.
Not the same files or store list as the stored table: none.
Promotions not read: none.
No files that day: none.
Only in today's tables, not counted as a change: none.
Days read by other code, left out: none.
Days begun and not finished, left out: none.
No stored table to compare with: none.
"""


def test_nothing_changed_says_so_plainly():
    """And no table with a heading and no line."""
    assert text(found(), counted(), AT) == (
        "Rebuilt 1 day, 1 December 2026, with the code of commit abc1234 (src/ as in that commit).\n"
        "Stored tables as the archive held them on 29 December 2026 at 14:02.\n"
        "9 of the 9 store-type days read came out the same: the same products, and every column both tables have "
        "equal.\n") + NONE


def test_with_no_stored_table_for_any_day_nothing_is_said_to_be_the_same():
    every = [[D1, slug] for slug in ("carrefour", "osherad", "ramilevy", "shufersal", "yochananof")]
    said = text(found(no_stored=every, changes={}), counted(), AT)
    assert said.splitlines()[2] == "Nothing could be compared: no day read has a stored table."
    assert "the same:" not in said and "Day " not in said


def test_a_store_type_day_with_no_stored_table_is_read_and_not_the_same():
    """Shufersal's four are among the 18 read, and neither the same nor in the table: their own line names them."""
    compare = found((D1, D2), changed={(D1, "osherad"): counts(prices=1)}, no_stored=[[D2, "shufersal"]])
    compare["changes"][D2] = {key: same for key, same in compare["changes"][D2].items() if "shufersal" not in key}
    said = text(compare, counted(), AT)
    assert "\n13 of the 18 store-type days read came out the same: " in said
    assert "\nNo stored table to compare with: 2 December (Shufersal).\n" in said


@pytest.mark.parametrize("what", COUNTS[1:])
def test_any_one_change_gives_its_day_a_line(what):
    said = text(found(changed={(D1, "osherad"): counts(**{what: 1})}), counted(), AT).splitlines()
    assert said[2].startswith("8 of the 9 store-type days read came out the same: ")
    row = dict(zip(COUNTS, ("100", *("1" if name == what else "0" for name in COUNTS[1:]))))
    assert said[5].split() == ["1", "Dec", "Osher", "Ad", *row.values(), "10", "10"]
    assert said[6] == ""


def test_the_lines_go_by_day_then_store_type_and_their_cells_start_under_their_heading():
    changed = {(D2, "osherad"): counts(1234567, 1, 2, 3, 4), (D1, "yochananof"): counts(5, 5),
               (D1, "shufersal-universe"): counts(sales=1000)}
    deals = counted(moved={(D1, "yochananof"): (0, 12345)})
    assert text(found((D1, D2), changed=changed), deals, AT).split("\n\n")[1].splitlines() == [
        "Day     Store type           Products    Not in both   Prices changed   Sales changed   Other   Deals before   after",
        "1 Dec   Shufersal Universe   100         0             0                1,000           0       10             10",
        "1 Dec   Yochananof           5           5             0                0               0       0              12,345",
        "2 Dec   Osher Ad             1,234,567   1             2                3               4       10             10"]


def test_a_store_type_no_longer_in_the_code_goes_by_its_key():
    compare = found(changed={(D1, "osherad"): counts(prices=1)}, files={D1: {"an-old-one": {"included": [0, 3]}}})
    compare["changes"][D1]["an-old-one"] = counts(3, 3)
    said = text(compare, counted(), AT)
    assert "\n1 Dec   an-old-one   3          3             0                0               0       0              0\n" in said
    assert "an-old-one, 1 December (0 stores on the list, 3 in the stored)" in said


OTHER = "Other days whose deal count moved"


def test_the_other_days_line_with_one_store_type():
    moved = {("2026-12-04", "osherad"): (305, 296), ("2026-12-06", "osherad"): (300, 309),
             ("2026-12-09", "osherad"): (300, 301)}
    assert lines(found(), counted(moved=moved))[OTHER] == (
        "3 store-type days, 4 to 9 December (Osher Ad on all 3; the most on 4 December, 305 to 296).")


def test_the_other_days_line_with_more_store_types():
    """The most often first; the greatest move whichever way it goes."""
    moved = {("2026-11-30", "ramilevy"): (10, 11), ("2026-12-02", "osherad"): (305, 304),
             ("2026-12-04", "osherad"): (296, 1305), ("2026-12-04", "ramilevy"): (1100, 100),
             ("2026-12-05", "osherad"): (1, 0)}
    assert lines(found(("2026-11-29",)), counted("2026-11-29", moved=moved))[OTHER] == (
        "5 store-type days, 30 November to 5 December (Osher Ad on 3, Rami Levy on 2; the most at Osher Ad on "
        "4 December, 296 to 1,305).")


def test_the_other_days_line_with_one_store_type_day():
    assert lines(found(), counted(moved={("2026-12-04", "osherad"): (305, 296)}))[OTHER] == (
        "1 store-type day, 4 December (Osher Ad, 305 to 296).")


def test_a_rebuilt_day_that_came_out_the_same_is_among_the_other_ones():
    """Its table is the same and its deals are not, since a day before it changed, or another store type that day. One
    with a line above has its deals there; one with no stored table has no count to have moved from."""
    compare = found((D1, D2), changed={(D1, "osherad"): counts(prices=1)}, no_stored=[[D2, "ramilevy"]])
    del compare["changes"][D2]["ramilevy"]
    deals = counted(moved={(D1, "osherad"): (3, 4), (D1, "yochananof"): (3, 5), (D2, "osherad"): (5, 6),
                           (D2, "ramilevy"): (0, 9)}, missing={(D2, "ramilevy")})
    assert lines(compare, deals)[OTHER] == (
        "2 store-type days, 1 to 2 December (Yochananof on 1, Osher Ad on 1; the most at Yochananof on 1 December, "
        "3 to 5).")


BEFORE = ("No deal is counted before 21 November 2026, for want of 20 days of records, so a change on such a day can "
          "show only in later days.")


@pytest.mark.parametrize("changed, said", [
    (("2026-11-20", "2026-11-21"), True), (("2026-11-21",), False)])
def test_a_line_under_the_table_says_why_an_early_day_shows_no_deals(changed, said):
    """For a day in the table, not for one that came out the same."""
    compare = found(("2026-11-20", "2026-11-21"), changed={(day, "osherad"): counts(prices=1) for day in changed})
    table, rest = text(compare, counted("2026-11-20"), AT).split("\n\n")[1:]
    assert len(table.splitlines()) == 1 + len(changed) + said
    assert (table.splitlines()[-1] == BEFORE) is said and BEFORE not in rest


@pytest.mark.parametrize("days, said", [
    ((D1,), "1 day, 1 December 2026,"), ((D1, D2), "2 days, 1 to 2 December 2026,"),
    ((D1, D2, D3), "3 days, 1 to 3 December 2026,"), ((D1, D3), "2 days, 1 and 3 December 2026,"),
    ((D1, D3, "2026-12-09"), "3 days, 1, 3 and 9 December 2026,"),
    (("2026-11-29", "2026-11-30", D1), "3 days, 29 November to 1 December 2026,"),
    (("2026-11-28", "2026-11-30", D1, D3), "4 days, 28, 30 November, 1 and 3 December 2026,"),
    (("2026-12-31", "2027-01-01"), "2 days, 31 December 2026 to 1 January 2027,"),
    ((D1, "2026-12-31", "2027-01-02"), "3 days, 1, 31 December 2026 and 2 January 2027,")])
def test_days_in_a_row_are_a_range_and_others_a_list(days, said):
    assert text(found(days), counted(days[0], days[-1]), AT).startswith(f"Rebuilt {said} with the code of commit ")


def test_other_files_and_store_lists_are_named_measure_by_measure():
    said = lines(found(
        (D1, D2, D3),
        files={D1: {"shufersal-deal": {"included": [77, 76], "with_file": [1, 76], "promo_files": [1200, 0]}},
               D2: {"osherad": {"promo_files": [20, 21]}}},
        promotion_names={D1: {"shufersal": [2, 1]}, D3: {"ramilevy": [1, 0]}}))
    assert said["Not the same files or store list as the stored table"] == (
        "Shufersal Deal, 1 December (77 stores on the list, 76 in the stored; 1 store with a file, 76 in the stored; "
        "1,200 stores with a promotion file, 0 in the stored); "
        "Shufersal, 1 December (2 promotion files only in the rebuilt, 1 only in the stored); "
        "Osher Ad, 2 December (20 stores with a promotion file, 21 in the stored); "
        "Rami Levy, 3 December (1 promotion file only in the rebuilt, 0 only in the stored).")


def test_a_column_of_one_table_alone_is_named_by_table():
    said = lines(found((D1, D2), one_side={"rebuilt": {"weighed": [D1, D2]}, "stored": {}}))
    assert said["Only in today's tables, not counted as a change"] == "the column weighed (2 days)."
    assert "Only in the stored tables, not counted as a change" not in said
    said = lines(found((D1, D2), one_side={"rebuilt": {}, "stored": {"high": [D1], "low": [D1, D2]}}))
    assert said["Only in today's tables, not counted as a change"] == "none."
    assert said["Only in the stored tables, not counted as a change"] == "the columns high (1 day), low (2 days)."


@pytest.fixture
def project(tmp_path):
    """A project whose compare.json and deals.json are written, no chain-day being named in them, so none is looked for:
    tests/test_rebuild_deals.py has the reports refused for one."""
    project = Project(tmp_path)
    write(project.home / "stored" / "at.json", {"at": AT})
    write(project.home / "compare.json", found() | {"days": {D1: {"read": [], "no_files": []}}})
    write(project.home / "deals.json", counted())
    return project


def test_the_step_prints_the_report_and_saves_it(project, capsys):
    assert project.step("report") == 0
    said = capsys.readouterr().out
    assert said == text(json.loads((project.home / "compare.json").read_text()), counted(), AT)
    assert (project.home / "report.md").read_text() == said


def test_the_report_is_written_whole_or_not_at_all(project, monkeypatch, capsys):
    """Its last lines are those that name what was left out: half of it would read as a report of nothing left out."""
    write_text = Path.write_text

    def cut_off(self, words):
        write_text(self, words[:len(words) // 2])
        raise OSError(errno.ENOSPC, "No space left on device", str(self))

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", cut_off)
        assert project.step("report") == 1
    said = capsys.readouterr()
    assert said.out == "" and said.err.startswith("report failed: [Errno 28] No space left on device")
    assert not (project.home / "report.md").exists()


def _no_counts(home):
    (home / "deals.json").unlink()


def _compared_again(home):
    """compare.json written just after the deals were counted."""
    before = (home / "compare.json").stat().st_mtime_ns - 1
    os.utime(home / "deals.json", ns=(before, before))


@pytest.mark.parametrize("since", [_no_counts, _compared_again])
def test_the_deals_of_another_comparison_are_not_reported(project, since):
    """And no earlier report is left, to be read as this one."""
    report(project.home)
    since(project.home)
    with pytest.raises(Refused, match="^the deals have not been counted since the comparison: run `deals` first$"):
        report(project.home)
    assert not (project.home / "report.md").exists()


def test_a_report_before_any_comparison_is_red(tmp_path, capsys):
    assert Project(tmp_path).step("report") == 1
    assert capsys.readouterr().err == "the stored tables have not been compared: run `compare` first\n"
