"""The DuckDB connection (`basket.duck`): the temp folder and the memory ceiling come from the environment.

In Lambda the working directory is read-only and the function has its own memory size; on the Mac both variables
stay unset and DuckDB's defaults stand (`.tmp` under the working directory, 80% of the machine's RAM).
"""
from datetime import date
from decimal import Decimal

import duckdb

from basket import duck
from basket.duck import MEMORY_LIMIT_VAR, TEMP_DIRECTORY_VAR, connect
from basket.extract import Row, table_path, write_table
from basket.rules import open_day


def test_unset_leaves_duckdbs_defaults():
    con = connect({})
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == ".tmp"


def test_temp_directory_and_memory_limit_are_set_from_the_environment(tmp_path):
    con = connect({TEMP_DIRECTORY_VAR: str(tmp_path / "duck"), MEMORY_LIMIT_VAR: "100MB"})
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == str(tmp_path / "duck")
    assert con.execute("SELECT current_setting('memory_limit')").fetchone()[0] == "95.3 MiB"


def test_a_temp_directory_not_there_yet_is_created(tmp_path):
    """Its parents too; a folder already there is kept as it is."""
    folder = tmp_path / "work" / "duck"
    con = connect({TEMP_DIRECTORY_VAR: str(folder)})
    assert folder.is_dir() and list(folder.iterdir()) == []
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == str(folder)
    (folder / "spill.tmp").write_bytes(b"")
    connect({TEMP_DIRECTORY_VAR: str(folder)})
    assert [path.name for path in folder.iterdir()] == ["spill.tmp"]


def test_a_temp_directory_is_read_without_the_spaces_around_it(monkeypatch, tmp_path):
    """The value counts as unset when only spaces, so it is read without them when set: the folder made and the one
    DuckDB is given are the one the basket handler sweeps (`basket.handler.Config`)."""
    monkeypatch.chdir(tmp_path)  # a path read with its spaces would be relative, and made here
    folder = tmp_path / "duck"
    con = connect({TEMP_DIRECTORY_VAR: f"  {folder}  "})
    assert folder.is_dir()
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == str(folder)
    assert [path.name for path in tmp_path.iterdir()] == ["duck"]


def test_no_argument_reads_the_process_environment(monkeypatch, tmp_path):
    """The Lambda calls connect() bare: the variables it sets in the function's configuration are the process's."""
    monkeypatch.setenv(TEMP_DIRECTORY_VAR, str(tmp_path / "duck"))
    monkeypatch.setenv(MEMORY_LIMIT_VAR, "100MB")
    con = connect()
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == str(tmp_path / "duck")
    assert con.execute("SELECT current_setting('memory_limit')").fetchone()[0] == "95.3 MiB"


def test_blank_values_count_as_unset(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # a blank read as a folder would be made here, not in the repo
    con = connect({TEMP_DIRECTORY_VAR: " ", MEMORY_LIMIT_VAR: ""})
    assert con.execute("SELECT current_setting('temp_directory')").fetchone()[0] == ".tmp"
    assert list(tmp_path.iterdir()) == []


def test_extract_and_rules_connect_through_duck(monkeypatch, tmp_path):
    """Both call sites take their connection from duck.connect, so the Lambda's settings reach both."""
    calls = []
    monkeypatch.setattr(duck, "connect", lambda env=None: calls.append("connect") or duckdb.connect())
    row = Row("1", None, "7290000000001", "7290000000001", True, "x", Decimal("1.00"), "1", "יחידות", "", "", "f.gz", None)
    write_table([row], table_path(tmp_path, "osherad", date(2026, 1, 1)))
    with open_day(tmp_path, date(2026, 1, 1), ["osherad"]) as con:
        assert con.execute("SELECT count(*) FROM prices").fetchone()[0] == 1
    assert calls == ["connect", "connect"]
