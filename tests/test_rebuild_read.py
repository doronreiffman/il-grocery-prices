"""`read`, one chain's tables of a past day made again (`rebuild.read`; docs/rebuild-past-days.md, "The steps" and "What
it must never do", 5 and 6). What is checked, and in which order, is the point: until a read may start, the tables and
the note of an earlier one stand; from then until it has ended well, there is no note."""
import json
import os
import shutil
import subprocess
import sys

import duckdb
import pytest

import shopper_golden as golden
from basket.chains import SLUGS
from rebuild import read
from rebuild.guard import Refused
from rebuild_project import DAY1, DAY2, DAY3, Project, tree
from shopper.extract import extract_chain_day
from shopper.items import items_path

CHAIN = "osherad"
WROTE = "price files 2, promotion files 2, store list 2026-01-01"


@pytest.fixture
def project(tmp_path):
    """The project with day 2 fetched and nothing started since."""
    made = Project(tmp_path, source=True)
    assert made.fetch(DAY2) == 0
    made.calls.clear()
    return made


def _git(project, *words):
    return subprocess.run(["git", *words], cwd=project.root, check=True, capture_output=True, text=True).stdout.strip()


def _rows(path):
    """An items table's rows, with its columns' names and types."""
    with duckdb.connect() as con:
        table = con.read_parquet(str(path))
        return table.columns, table.types, table.fetchall()


def test_a_read_writes_the_three_tables_and_its_note(project, tmp_path):
    for slug in SLUGS:
        assert project.read(slug, DAY2) == 0
        extract_chain_day(project.archive, slug, DAY2, tmp_path / "own")   # the day read where the archive holds it
        kinds = {kind: sorted(path.name for path in project.table(kind, slug, DAY2).iterdir())
                 for kind in ("prices", "promotions", "items")}
        assert kinds == {"prices": ["prices.parquet", "report.json"], "items": ["items.parquet", "report.json"],
                         "promotions": ["promotions.parquet", "report.json", "texts.parquet"]}
        rows = _rows(project.table("items", slug, DAY2) / "items.parquet")
        assert rows == _rows(items_path(tmp_path / "own", slug, DAY2)) and rows[2]
        files = len(golden.STORES[slug])
        assert json.loads(project.note(DAY2, f"read-{slug}").read_text()) == {
            "src": _git(project, "rev-parse", "HEAD:src"), "commit": _git(project, "rev-parse", "HEAD"),
            "found": {"PriceFull": files, "PromoFull": files, "store_list": "2026-01-01"}}
    assert [call for call in project.calls if call[0] != "git"] == [
        [sys.executable, "-m", "shopper.extract", "--data", str(project.home), "--day", "2026-01-02", "--chains", slug]
        for slug in SLUGS]


def test_a_day_not_fetched_whole_is_refused(project, capsys):
    assert project.read(CHAIN, DAY1) == 1
    assert capsys.readouterr().err == "2026-01-01 has not been fetched: run the day from `fetch`\n"
    assert project.fetch(DAY1, free=0) == 1   # written down as asked for, and no more
    capsys.readouterr()
    assert project.read(CHAIN, DAY1) == 1
    assert capsys.readouterr().err == "2026-01-01 has not been fetched: run the day from `fetch`\n"
    assert project.calls == []


def test_a_chain_with_no_files_is_skipped(project, capsys):
    note = json.loads(project.note(DAY2).read_text())
    note["chains"][CHAIN] = {"PriceFull": 0, "PromoFull": 0, "store_list": "2026-01-01"}
    project.note(DAY2).write_text(json.dumps(note))
    assert project.read(CHAIN, DAY2) == 99
    assert capsys.readouterr().out == "osherad has no files on 2026-01-02: skipped\n"
    assert project.calls == [] and project.reading(CHAIN, DAY2) == {"note": None}


@pytest.mark.parametrize("missing", ["PriceFull", "PromoFull"])
def test_a_chain_with_one_kind_of_file_is_read(project, missing):
    for folder in (project.archive / f"chain={CHAIN}" / f"date={DAY2}", project.raw(CHAIN, DAY2)):
        for path in folder.glob(f"{missing}*"):
            path.unlink()
    assert project.fetch(DAY2) == 0
    assert project.read(CHAIN, DAY2) == 0


def test_files_without_a_store_list_are_refused(project, capsys):
    """As the morning's code refuses such a chain; an older list left in the folder would be read otherwise."""
    for path in project.archive.glob("*/*/Stores*"):
        path.unlink()
    shutil.rmtree(project.home / "raw")
    old = project.raw(CHAIN, "2025-11-03")   # 60 days before day 2
    old.mkdir(parents=True)
    (old / "Stores7290103152017-000-20251103-050500.xml").write_bytes(golden.store_list(CHAIN)[1])
    assert project.fetch(DAY2) == 0
    project.earlier_reading(CHAIN, DAY2)
    before = project.reading(CHAIN, DAY2)
    project.calls.clear()
    capsys.readouterr()
    for slug in (CHAIN, "ramilevy"):
        assert project.read(slug, DAY2) == 1
        assert capsys.readouterr().err == (
            f"{slug} has files on 2026-01-02 and no store list in the 60 days up to it: its stores are not known\n")
    assert project.calls == [] and project.reading(CHAIN, DAY2) == before


@pytest.mark.parametrize("change, now", [
    ("one gone", "price files 1, promotion files 2, store list 2026-01-01"),
    ("one more", "price files 3, promotion files 2, store list 2026-01-01"),
    ("another store list", "price files 2, promotion files 2, store list 2026-01-02")])
def test_a_file_missing_since_fetch_is_red(project, capsys, change, now):
    project.earlier_reading(CHAIN, DAY2)
    before = project.reading(CHAIN, DAY2)
    first = min(project.raw(CHAIN, DAY2).glob("PriceFull*"))
    if change == "one gone":
        first.unlink()
    elif change == "one more":
        shutil.copy(first, first.with_name(f"{first.name}.0123456789ab"))
    else:
        (first.parent / "Stores7290103152017-000-20260102-050500.xml").write_bytes(golden.store_list(CHAIN)[1])
    assert project.read(CHAIN, DAY2) == 1
    assert capsys.readouterr().err == (f"osherad on 2026-01-02: `fetch` wrote down {WROTE}, and there are now {now}: "
                                       "run the day from `fetch`\n")
    assert project.calls == [] and project.reading(CHAIN, DAY2) == before


def test_a_read_run_again_after_clear_is_red_and_changes_nothing(project, capsys):
    assert project.read(CHAIN, DAY2) == 0
    assert project.clear(DAY2) == 0
    before = project.reading(CHAIN, DAY2)
    assert before["note"] and before["items"]
    project.calls.clear()
    capsys.readouterr()
    assert project.read(CHAIN, DAY2) == 1
    assert "there are now price files 0, promotion files 0, store list 2026-01-01" in capsys.readouterr().err
    assert project.calls == [] and project.reading(CHAIN, DAY2) == before


@pytest.mark.parametrize("kind", ["changed", "staged", "new"])
def test_a_read_refuses_uncommitted_source(project, capsys, kind):
    project.earlier_reading(CHAIN, DAY2)
    before = project.reading(CHAIN, DAY2)
    path = project.root / "src" / "shopper" / ("deals.py" if kind != "new" else "extra/new.py")
    path.parent.mkdir(exist_ok=True)
    with path.open("a") as source:
        source.write("# one more line\n")
    if kind == "staged":
        project.git("add", ".")
    assert project.read(CHAIN, DAY2) == 1
    assert capsys.readouterr().err == "src/ has uncommitted changes: commit them or put them away, then run this again\n"
    assert all(call[0] == "git" for call in project.calls) and project.reading(CHAIN, DAY2) == before


@pytest.mark.parametrize("given", [("GIT_WORK_TREE",), ("GIT_WORK_TREE", "GIT_DIR")])
def test_git_is_asked_about_this_project_whatever_its_settings_say(project, tmp_path, monkeypatch, capsys, given):
    """The settings that point git at another folder, a clean copy of the project here, would pass a changed src/."""
    clean = tmp_path / "clean"
    project.git("clone", "-q", ".", str(clean))
    with (project.root / "src" / "shopper" / "deals.py").open("a") as source:
        source.write("# one more line\n")
    for name in given:
        monkeypatch.setenv(name, str(clean / ".git" if name == "GIT_DIR" else clean))
    assert project.read(CHAIN, DAY2) == 1
    assert "src/ has uncommitted changes" in capsys.readouterr().err
    assert not project.note(DAY2, f"read-{CHAIN}").exists()


def test_asking_git_writes_nothing(project):
    """`git status` writes its list of files again when one has another time than it remembers, unless told not to."""
    path = project.root / "src" / "shopper" / "deals.py"
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime - 3600))
    before = tree(project.root / ".git")
    assert read.code(project.root)["commit"]
    assert tree(project.root / ".git") == before


def test_a_change_outside_src_does_not_stop_a_read(project):
    (project.root / "notes.txt").write_text("not code the tables are made with\n")
    assert read.code(project.root) == {"src": _git(project, "rev-parse", "HEAD:src"),
                                       "commit": _git(project, "rev-parse", "HEAD")}


@pytest.mark.parametrize("committed", [True, False])
def test_a_read_whose_source_changed_meanwhile_is_red(project, capsys, committed):
    project.earlier_reading(CHAIN, DAY2)

    def changing(root, args, cwd=None, env={}):
        said = project.run(root, args, cwd, env)
        if args[0] == sys.executable:
            with (project.root / "src" / "shopper" / "deals.py").open("a") as source:
                source.write("# one more line\n")
            if committed:
                project.commit()
        return said

    assert project.read(CHAIN, DAY2, run=changing) == 1
    assert capsys.readouterr().err == (
        "the code changed while osherad on 2026-01-02 was read: run it again\n" if committed else
        "src/ has uncommitted changes: commit them or put them away, then run this again\n")
    assert project.reading(CHAIN, DAY2)["note"] is None


def test_a_commit_that_leaves_src_alone_does_not_stop_a_read(project):
    """The note then names the commit the reading was started from."""
    first = {"src": _git(project, "rev-parse", "HEAD:src"), "commit": _git(project, "rev-parse", "HEAD")}

    def committing(root, args, cwd=None, env={}):
        said = project.run(root, args, cwd, env)
        if args[0] == sys.executable:
            (project.root / "notes.txt").write_text("not code the tables are made with\n")
            project.commit()
        return said

    assert project.read(CHAIN, DAY2, run=committing) == 0
    assert _git(project, "rev-parse", "HEAD") != first["commit"]
    assert json.loads(project.note(DAY2, f"read-{CHAIN}").read_text()) == first | {
        "found": {"PriceFull": 2, "PromoFull": 2, "store_list": "2026-01-01"}}


def test_a_read_starts_from_empty_folders(project):
    project.earlier_reading(CHAIN, DAY2)
    left = [project.table(kind, CHAIN, DAY2) / "tmpabcd1234" / "rows.csv" for kind in ("prices", "promotions", "items")]
    left.append(project.spill(CHAIN, DAY2) / "duckdb_temp_storage_DEFAULT-0.tmp")
    beside = [project.spill("ramilevy", DAY2) / "in use", project.spill(CHAIN, DAY3) / "in use"]   # by a read going on
    for path in (*left, *beside):   # what a read that was cut off leaves
        path.parent.mkdir(parents=True)
        path.write_text("half a table\n")
    project.earlier_reading("ramilevy", DAY2)
    project.earlier_reading(CHAIN, DAY3)
    others = project.reading("ramilevy", DAY2), project.reading(CHAIN, DAY3)
    seen = []

    def looking(root, args, cwd=None, env={}):
        if args[0] == sys.executable:
            seen.append((project.reading(CHAIN, DAY2), project.spill(CHAIN, DAY2).exists()))
        return project.run(root, args, cwd, env)

    assert project.read(CHAIN, DAY2, run=looking) == 0
    assert seen == [({"note": None}, False)]
    assert not any(path.exists() for path in left) and all(path.exists() for path in beside)
    assert (project.reading("ramilevy", DAY2), project.reading(CHAIN, DAY3)) == others


@pytest.mark.parametrize("fails", [False, True])
def test_what_duckdb_left_goes_once_the_extraction_has_ended(project, fails):
    def overflowing(root, args, cwd=None, env={}):
        if args[0] != sys.executable:
            return project.run(root, args, cwd, env)
        project.spill(CHAIN, DAY2).mkdir(parents=True)
        (project.spill(CHAIN, DAY2) / "duckdb_temp_storage_DEFAULT-0.tmp").write_text("not in memory\n")
        if fails:
            raise Refused("the extraction exited 1")
        return project.run(root, args, cwd, env)

    assert project.read(CHAIN, DAY2, run=overflowing) == fails
    assert not project.spill(CHAIN, DAY2).exists()


def test_a_reading_with_no_items_table_is_red(project, capsys):
    """Two reads of a chain's day at once: the second empties the folders the first has just filled."""
    def emptied(root, args, cwd=None, env={}):
        said = project.run(root, args, cwd, env)
        if args[0] == sys.executable:
            (project.table("items", CHAIN, DAY2) / "items.parquet").unlink()
        return said

    assert project.read(CHAIN, DAY2, run=emptied) == 1
    assert capsys.readouterr().err == ("osherad on 2026-01-02 was read and its items table is not there: "
                                       "is it being read twice at once? Run it again\n")
    assert project.reading(CHAIN, DAY2)["note"] is None


def test_a_read_that_fails_leaves_no_note(project, capsys):
    project.earlier_reading(CHAIN, DAY2)
    min(project.raw(CHAIN, DAY2).glob("PriceFull*")).write_bytes(b"not a price file")
    assert project.read(CHAIN, DAY2) == 1
    assert capsys.readouterr().err == f"{sys.executable} -m shopper.extract exited 1\n"
    assert project.reading(CHAIN, DAY2)["note"] is None


def test_the_note_goes_before_the_tables(project, tmp_path):
    """Tables cut off half way through their removal are not a reading: the note that says they are is gone first."""
    project.earlier_reading(CHAIN, DAY2)
    outside = project.table("prices", CHAIN, DAY2).rename(tmp_path / "outside")
    project.table("prices", CHAIN, DAY2).symlink_to(outside)
    with pytest.raises(Refused, match="leads out of"):
        read.read_chain(project.root, project.home, CHAIN, DAY2, project.run)
    assert project.reading(CHAIN, DAY2)["note"] is None
    assert sorted(path.name for path in outside.iterdir()) == ["prices.parquet", "report.json"]


def test_the_checks_come_in_their_order(project, capsys):
    """Everything wrong at once, and put right one by one: the first check that fails is the one told, and nothing of the
    earlier reading is touched before all have passed."""
    project.earlier_reading(CHAIN, DAY2)
    before = project.reading(CHAIN, DAY2)
    fetched = json.loads(project.note(DAY2).read_text())
    first = min(project.raw(CHAIN, DAY2).glob("PriceFull*"))
    body = first.read_bytes()
    first.unlink()
    (project.root / "src" / "new.py").write_text("")

    def refused(chains):
        project.note(DAY2).write_text(json.dumps({"day": "2026-01-02", "chains": chains}))
        assert project.read(CHAIN, DAY2) == 1
        assert project.reading(CHAIN, DAY2) == before
        return capsys.readouterr().err

    assert "has not been fetched" in refused(None)
    assert "no store list" in refused({CHAIN: fetched["chains"][CHAIN] | {"store_list": None}})
    assert "`fetch` wrote down" in refused(fetched["chains"])
    assert project.calls == []
    first.write_bytes(body)
    assert "uncommitted changes" in refused(fetched["chains"])
    (project.root / "src" / "new.py").unlink()
    assert project.read(CHAIN, DAY2) == 0
