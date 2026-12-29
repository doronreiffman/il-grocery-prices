"""`fetch`, the first step of reading a past day again (`rebuild.fetch`; docs/rebuild-past-days.md, "The steps"): only
for a day somebody asked for and with room on the disk; the day's files of every chain with the latest store list of 60
days; and what was found written down, a day with nothing at all being red."""
import json
import shutil
from collections import namedtuple
from datetime import date, timedelta

import pytest

import shopper_golden as golden
from basket.chains import SLUGS
from rebuild import commands
from rebuild.fetch import files, found
from rebuild_project import DAY1, DAY2, DAY3, Project

WHOLE = {slug: {"PriceFull": len(stores), "PromoFull": len(stores), "store_list": "2026-01-01"}
         for slug, stores in golden.STORES.items()}


@pytest.fixture
def project(tmp_path):
    return Project(tmp_path)


def _note(project, day):
    return json.loads(project.note(day).read_text())


def test_fetch_is_refused_for_a_run_nobody_asked_for(project, capsys):
    for kind, day, why in (
            ("scheduled", DAY2, "this run is scheduled, not a backfill: nobody asked for 2026-01-02; nothing fetched"),
            ("manual", DAY2, "this run is manual, not a backfill: nobody asked for 2026-01-02; nothing fetched"),
            ("backfill", DAY3, "2026-01-03 is not over: today is 2026-01-03 in Israel; nothing fetched")):
        assert project.step("fetch", "--day", str(day), "--run-type", kind) == 1
        assert capsys.readouterr().err == why + "\n"
        assert project.calls == [] and not project.note(day).exists()
    assert project.fetch(DAY2) == 0
    assert len(project.calls) == 1 and _note(project, DAY2)["chains"] == WHOLE


def test_the_present_time_is_taken_when_none_is_given(project):
    # Every computer's clock is between the two.
    assert project.fetch(date(2999, 1, 1), now=None) == 1
    assert project.calls == []
    assert project.fetch(DAY2, now=None) == 0


def test_fetch_asks_for_the_day_and_the_59_before_it(project):
    assert project.fetch(DAY2) == 0
    (call,) = project.calls
    assert call[:6] == ["sh", "scripts/sync.sh", "--raw", "2026-01-02", "2026-01-01", "2025-12-31"]
    days = [date.fromisoformat(day) for day in call[3:]]
    assert len(days) == 60 and days[-1] == date(2025, 11, 4)
    assert all(later - earlier == timedelta(days=1) for later, earlier in zip(days, days[1:]))


def test_fetch_writes_down_what_it_found(project, capsys):
    first = min((project.archive / "chain=ramilevy" / f"date={DAY2}").glob("PriceFull*"))
    first.with_name(f"{first.name}.0123456789ab").write_bytes(b"another answer under the same name")
    min((project.archive / "chain=osherad" / f"date={DAY2}").glob("PromoFull*")).unlink()
    assert project.fetch(DAY2) == 0
    assert _note(project, DAY2) == {"day": "2026-01-02", "chains": WHOLE | {
        "ramilevy": {"PriceFull": 3, "PromoFull": 2, "store_list": "2026-01-01"},
        "osherad": {"PriceFull": 2, "PromoFull": 1, "store_list": "2026-01-01"}}}
    assert capsys.readouterr().out.splitlines()[:2] == [
        "shufersal: price files 5, promotion files 5, store list 2026-01-01",
        "ramilevy: price files 3, promotion files 2, store list 2026-01-01"]


def test_a_day_s_files_are_its_full_ones_by_name(tmp_path):
    folder = tmp_path / "chain=ramilevy" / "date=2026-01-02"
    folder.mkdir(parents=True)
    counted = ["PriceFull7290058140886-001-002-20260102-080000.gz",
               "PriceFull7290058140886-001-002-20260102-080000.gz.0123456789ab",
               "PromoFull7290058140886-001-001-20260102-080000.gz", "pricefull7290058140886-039-202601020517.gz"]
    for name in (*reversed(counted), "Price7290058140886-001-001-20260102-090000.gz",
                 "Promo7290058140886-001-001-20260102-090000.gz", "PriceFull7290058140886-001-001-20260101-080000.gz",
                 "Stores7290058140886-000-20260102-050500.xml", "notes.txt"):
        (folder / name).write_bytes(b"")
    assert [path.name for path in files(tmp_path, "ramilevy", DAY2)] == counted
    assert files(tmp_path, "ramilevy", DAY3) == files(tmp_path, "osherad", DAY2) == []
    assert {kind: n for kind, n in found(tmp_path, "ramilevy", DAY2).items() if kind != "store_list"} == {
        "PriceFull": 3, "PromoFull": 1}


def test_a_store_list_is_looked_for_as_far_back_as_the_morning_does(tmp_path):
    for back, listed in ((59, "2025-11-04"), (60, None)):
        raw = tmp_path / str(back)
        of = DAY2 - timedelta(days=back)
        folder = raw / "chain=ramilevy" / f"date={of}"
        folder.mkdir(parents=True)
        (folder / f"Stores7290058140886-000-{of:%Y%m%d}-050500.xml").write_bytes(b"")
        assert found(raw, "ramilevy", DAY2) == {"PriceFull": 0, "PromoFull": 0, "store_list": listed}
    assert found(tmp_path / "nothing", "ramilevy", DAY2)["store_list"] is None


def test_a_day_with_no_files_at_all_is_red(project, capsys):
    shutil.rmtree(project.archive)
    golden.write_day(project.archive, 1)   # store lists to be found, and not a file of day 2
    assert project.fetch(DAY2) == 1
    assert capsys.readouterr().err == "the archive has no full price or promotion file of 2026-01-02 at any chain\n"
    none = {"PriceFull": 0, "PromoFull": 0, "store_list": "2026-01-01"}
    assert _note(project, DAY2) == {"day": "2026-01-02", "chains": dict.fromkeys(SLUGS, none)}


def test_one_kind_of_file_at_one_chain_is_not_an_empty_day(project):
    for path in project.archive.glob(f"*/date={DAY2}/*"):
        if not path.match("chain=yochananof/*/PromoFull*"):
            path.unlink()
    assert project.fetch(DAY2) == 0


def test_a_day_whose_fetch_failed_is_written_down(project, capsys):
    begun = {"day": "2026-01-02", "chains": None}

    def failing(root, args, cwd=None, env={}):
        assert _note(project, DAY2) == begun   # before the copy, so a day cut off in the middle of it is known too
        raise commands.Refused("sh scripts/sync.sh --raw exited 1")

    assert project.fetch(DAY2, run=failing) == 1
    assert capsys.readouterr().err == "sh scripts/sync.sh --raw exited 1\n"
    assert _note(project, DAY2) == begun
    project.note(DAY2).unlink()
    assert project.fetch(DAY2, free=2_999_999_999) == 1
    assert _note(project, DAY2) == begun and project.calls == []
    # A whole note stands when the day is asked for again and that fetch fails.
    assert project.fetch(DAY2) == 0
    whole = project.note(DAY2).read_bytes()
    assert project.fetch(DAY2, free=2_999_999_999) == 1
    assert project.note(DAY2).read_bytes() == whole


def test_a_note_that_cannot_be_read_is_made_again(project):
    """So a day is repaired by fetching it again; a fetch that fails then leaves it as begun."""
    assert project.fetch(DAY2) == 0
    whole = project.note(DAY2).read_bytes()
    for half in (b"", whole[:40], b"\xff"):
        project.note(DAY2).write_bytes(half)
        assert project.fetch(DAY2, free=0) == 1
        assert _note(project, DAY2) == {"day": "2026-01-02", "chains": None}
        project.note(DAY2).write_bytes(half)
        assert project.fetch(DAY2) == 0
        assert project.note(DAY2).read_bytes() == whole


def test_under_3_gb_free_nothing_is_fetched(project, monkeypatch, capsys):
    """The space free on the disk that holds data/rebuild, not the disk's size, when a step is given none."""
    disk = namedtuple("usage", "total used free")
    asked = []

    def usage(path):
        asked.append(path)
        return disk(500_000_000_000, 497_000_000_001, 2_999_999_999)

    monkeypatch.setattr(shutil, "disk_usage", usage)
    assert project.fetch(DAY2, free=None) == 1
    assert capsys.readouterr().err == "the disk has 2,999 MB free and a day needs 3,000; nothing fetched\n"
    assert asked == [project.home] and project.calls == []
    monkeypatch.setattr(shutil, "disk_usage", lambda path: disk(3_000_000_000, 0, 3_000_000_000))
    assert project.fetch(DAY2, free=None) == 0
