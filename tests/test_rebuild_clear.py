"""`clear`, the last step of a day read again (`rebuild.clear`), and the one way the package deletes (`rebuild.notes`;
docs/rebuild-past-days.md, "The steps" and "What it must never do", 3): the day's copied files and the tables the report
does not read, and nothing that is, with links followed, outside data/rebuild/."""
import os

import pytest

import shopper_golden as golden
from basket.chains import SLUGS
from rebuild import notes
from rebuild.clear import clear
from rebuild.fetch import found
from rebuild.guard import Refused
from rebuild_project import DAY1, DAY2, Project, fill, tree

FILES = 2 * sum(len(stores) for stores in golden.STORES.values())   # a price and a promotion file a store
TABLES = 3 * len(SLUGS)                                              # prices, promotions and the promotions' texts


@pytest.fixture
def project(tmp_path):
    """Days 1 and 2 fetched and read, their tables a line of text each."""
    made = Project(tmp_path)
    for day in (DAY1, DAY2):
        assert made.fetch(day) == 0
        for slug in SLUGS:
            made.earlier_reading(slug, day)
    return made


def _paths(project):
    return {str(path.relative_to(project.home)) for path in project.home.rglob("*") if path.is_file()}


def test_clear_keeps_the_store_lists_the_reports_and_the_items(project, capsys):
    before = _paths(project)
    capsys.readouterr()
    assert project.clear(DAY1) == 0
    assert capsys.readouterr().out == f"{FILES + TABLES} files of 2026-01-01 deleted\n"
    gone = before - _paths(project)
    assert len(gone) == FILES + TABLES
    assert all("/date=2026-01-01/" in path for path in gone)
    assert {path.rsplit("/", 1)[-1] for path in gone if path.startswith("tables/")} == {
        "prices.parquet", "promotions.parquet", "texts.parquet"}
    left = {path for path in _paths(project) if "date=2026-01-01/" in path}
    assert {path for path in left if path.startswith("raw/")} == {
        f"raw/chain={slug}/date=2026-01-01/{golden.store_list(slug)[0]}" for slug in SLUGS}
    assert {path for path in left if path.startswith("tables/")} == {
        f"tables/{path.format(slug)}" for slug in SLUGS
        for path in ("prices/chain={}/date=2026-01-01/report.json", "promotions/chain={}/date=2026-01-01/report.json",
                     "items/chain={}/date=2026-01-01/report.json", "items/chain={}/date=2026-01-01/items.parquet")}
    assert {path for path in left if path.startswith("notes/")} == {
        "notes/date=2026-01-01/fetched.json", *(f"notes/date=2026-01-01/read-{slug}.json" for slug in SLUGS)}
    assert project.clear(DAY1) == 0   # nothing left to delete is no error
    assert capsys.readouterr().out == "0 files of 2026-01-01 deleted\n"


def test_clear_takes_what_a_killed_copy_left(project):
    """The AWS tool copies into the file's name, a dot and 8 hex digits, and renames it when it is whole."""
    folder = project.raw("ramilevy", DAY1)
    price, promotion = min(folder.glob("PriceFull*")).name, min(folder.glob("PromoFull*")).name
    gone = [f"{price}.0aB9cDeF", f"{price}.0123456789ab.12345678", f"{promotion}.ABCDEF01"]
    kept = ["notes.txt.12345678", f"{price}.1234567", f"{price}.1234567g", golden.store_list("ramilevy")[0]]
    for name in (*gone, *kept[:-1]):
        (folder / name).write_bytes(b"half a file")
    other = project.raw("ramilevy", DAY2) / f"{min(project.raw('ramilevy', DAY2).glob('PriceFull*')).name}.12345678"
    other.write_bytes(b"half a file")
    before = found(project.home / "raw", "ramilevy", DAY1)
    assert before == {"PriceFull": 2, "PromoFull": 2, "store_list": "2026-01-01"}   # half a file is not counted
    assert clear(project.home, DAY1) == FILES + TABLES + len(gone)
    assert sorted(path.name for path in folder.iterdir()) == sorted(kept)
    assert other.exists()


@pytest.mark.parametrize("linked", ["raw", "tables/promotions"])
def test_a_path_that_leads_outside_is_refused_and_nothing_is_deleted(project, tmp_path, linked):
    """The last chain's folder is a link, so every path before it is good. `main` refuses the link first; this is the
    second lock."""
    folder = project.home / linked / f"chain={SLUGS[-1]}" / f"date={DAY2}"
    outside = folder.rename(tmp_path / "outside")
    folder.symlink_to(outside)
    before = tree(project.home), tree(outside)
    with pytest.raises(Refused, match=f"^{folder}/.* leads out of {project.home}: not deleted$"):
        clear(project.home, DAY2)
    assert (tree(project.home), tree(outside)) == before


def test_nothing_but_a_path_under_data_rebuild_is_deleted(project, tmp_path):
    fill(tmp_path / "outside")
    fill(project.home.with_name("rebuild-old"))   # under data/rebuild by its text alone
    (project.home / "link").symlink_to(tmp_path / "outside")
    before = tree(tmp_path)
    for path in (project.home, project.home.parent, project.home / ".." / "rebuild", project.home / ".." / ".." / "data",
                 project.home.with_name("rebuild-old") / "a.txt", project.home.with_name("rebuild-old") / "deeper",
                 tmp_path / "outside" / "a.txt", project.home / "link", project.home / "link" / "deeper"):
        with pytest.raises(Refused, match="leads out of"):
            notes.remove(project.home, path)
    assert tree(tmp_path) == before


def test_remove_takes_a_file_a_folder_and_what_is_not_there(project):
    file, folder = project.note(DAY1), project.table("items", "osherad", DAY1)
    for path in (file, folder, folder):
        notes.remove(project.home, path)
    assert not file.exists() and not folder.exists() and folder.parent.exists()


def test_a_note_is_written_whole_or_not_at_all(tmp_path, monkeypatch):
    note = notes.day_folder(tmp_path, DAY1) / "read-osherad.json"
    assert note == tmp_path / "notes" / "date=2026-01-01" / "read-osherad.json"
    assert notes.read(note) is None
    notes.write(note, {"src": "one"})
    assert notes.read(note) == {"src": "one"}
    assert [path.name for path in note.parent.iterdir()] == ["read-osherad.json"]

    def cut_off(part, path):
        assert notes.read(part) == {"src": "two"}   # whole before it takes the note's place
        raise OSError("the computer stopped")

    for half in ("", '{"src": "o', "\udcff"):
        note.write_text(half, errors="surrogateescape")
        with pytest.raises(ValueError, match=f"^{note} is not a whole note: "):
            notes.read(note)
    notes.write(note, {"src": "one"})
    monkeypatch.setattr(os, "replace", cut_off)
    with pytest.raises(OSError, match="the computer stopped"):
        notes.write(note, {"src": "two"})
    assert notes.read(note) == {"src": "one"}
