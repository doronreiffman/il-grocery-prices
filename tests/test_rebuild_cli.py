"""The command line of `rebuild` and what holds for every step of it (`rebuild.__main__`, `rebuild.commands`;
docs/rebuild-past-days.md, "What it must never do"): the few commands it starts, from one place; nothing written outside
data/rebuild/, by a link in it neither; and one plain line for a refusal."""
import ast
import errno
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from basket.chains import SLUGS
from rebuild import commands
from rebuild.__main__ import STEPS
from rebuild.guard import Refused
from rebuild_project import DAY1, DAY2, REPO, Project, fill, tree

PACKAGE = REPO / "offline" / "rebuild"
GIVEN = {"--day": "2026-01-02", "--run-type": "backfill", "--chain": "osherad"}   # a good value for every option


@pytest.fixture
def stubs(tmp_path_factory, monkeypatch):
    """A project whose every listed program but git prints what it was given. The tests run from an empty folder and with
    no `aws` to be found, so no break of `commands.run` can reach the repository's own scripts or AWS."""
    monkeypatch.chdir(tmp_path_factory.mktemp("elsewhere"))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    root = tmp_path_factory.mktemp("project").resolve()
    says = 'echo "$0 $* PYTHONPATH=${PYTHONPATH-none} EXTRA=${EXTRA-none} in $(pwd -P)"\n'
    for path in ("scripts/sync.sh", ".venv-dbt/bin/dbt"):
        (root / path).parent.mkdir(parents=True)
        (root / path).write_text("#!/bin/sh\n" + says)
        (root / path).chmod(0o755)
    (root / "src" / "shopper").mkdir(parents=True)
    (root / "src" / "shopper" / "extract.py").write_text(
        "import os, sys\nprint('extract', *sys.argv[1:], os.environ.get('PYTHONPATH'))\n")
    (root / "dbt").mkdir()
    return root


def _listed(root):
    return {"sync": ["sh", "scripts/sync.sh", "--raw", "2026-01-02"], "items": ["sh", "scripts/sync.sh", "--items"],
            "extract": [sys.executable, "-m", "shopper.extract", "--day", "2026-01-02"],
            "dbt": [str(root / ".venv-dbt" / "bin" / "dbt"), "run", "--select", "one"]}


def test_the_package_starts_the_listed_commands_and_no_other(stubs, monkeypatch, capfd):
    for args in _listed(stubs).values():
        commands.run(stubs, args, env={"PYTHONPATH": "src"} if args[0] == sys.executable else {})
    said = capfd.readouterr().out.splitlines()
    assert [line.split(" PYTHONPATH")[0] for line in said] == [
        "scripts/sync.sh --raw 2026-01-02", "scripts/sync.sh --items", "extract --day 2026-01-02 src",
        f"{stubs}/.venv-dbt/bin/dbt run --select one"]
    subprocess.run(["git", "init", "-q", str(stubs)], check=True)
    assert commands.run(stubs, ["git", "status", "--porcelain", "--", "dbt"]) == ""
    assert commands.run(stubs, ["git", "rev-parse", "--is-inside-work-tree"]) == "true\n"
    started = []

    def recorded(args, **more):
        started.append(args)
        return subprocess.CompletedProcess(args, 0, "")

    monkeypatch.setattr(commands, "subprocess", SimpleNamespace(run=recorded, PIPE=subprocess.PIPE))
    for args in (["aws", "s3", "ls"], ["sh", "scripts/sync.sh", "2026-01-02"], ["sh", "scripts/sync.sh"],
                 ["sh", "scripts/sync.sh", "--rawx"], ["git", "statusx"], ["git status"],
                 ["sh", "scripts/publish.sh", "--raw"], ["sh", "-c", "aws s3 ls"], ["git", "push"],
                 ["git", "clean", "-fd"], ["git", "-c", "x=y", "status"], [sys.executable, "-m", "shopper.build"],
                 [sys.executable, "-c", "pass"], ["python", "-m", "shopper.extract"], ["dbt", "run"], ["sam", "deploy"],
                 [], [str(stubs / ".venv-dbt" / "bin" / "dbt"), "clean"], ["elsewhere/.venv-dbt/bin/dbt", "run"]):
        with pytest.raises(Refused, match="^this tool does not start "):
            commands.run(stubs, args)
    assert started == []


def test_a_command_that_fails_is_refused_by_its_name_and_exit_code(stubs, capfd):
    (stubs / "scripts" / "sync.sh").write_text("echo the network is down >&2\nexit 7\n")
    with pytest.raises(Refused) as why:
        commands.run(stubs, ["sh", "scripts/sync.sh", "--raw", "2026-01-02", "2026-01-01"])
    assert str(why.value) == "sh scripts/sync.sh --raw exited 7"
    assert capfd.readouterr().err == "the network is down\n"   # the command's own words are passed on
    with pytest.raises(Refused, match="^git rev-parse exited 128$"):
        commands.run(stubs, ["git", "rev-parse", "HEAD"])


def test_a_program_that_cannot_be_started_is_refused_by_name(stubs, monkeypatch):
    dbt = stubs / ".venv-dbt" / "bin" / "dbt"
    dbt.chmod(0o644)
    with pytest.raises(Refused) as why:
        commands.run(stubs, [str(dbt), "run", "--select", "one"])
    assert str(why.value) == f"{dbt} run could not be started: Permission denied ({dbt})"
    dbt.unlink()
    with pytest.raises(Refused) as why:
        commands.run(stubs, [str(dbt), "run", "--select", "one"])
    assert str(why.value) == f"{dbt} run could not be started: No such file or directory ({dbt})"
    monkeypatch.setenv("PATH", str(stubs))
    with pytest.raises(Refused) as why:
        commands.run(stubs, ["git", "status", "--porcelain"])
    assert str(why.value) == "git status could not be started: No such file or directory (git)"


def test_pythonpath_reaches_the_extraction_alone(stubs, monkeypatch, capfd):
    """Airflow starts each step with PYTHONPATH=src:offline, which the AWS tool and dbt, Python programs too, would
    read."""
    monkeypatch.setenv("PYTHONPATH", "src:offline")
    monkeypatch.setenv("EXTRA", "kept")
    listed = _listed(stubs)
    commands.run(stubs, listed["sync"])
    commands.run(stubs, listed["items"], env={"EXTRA": "given"})
    commands.run(stubs, listed["dbt"], cwd=stubs / "dbt")
    commands.run(stubs, listed["extract"], env={"PYTHONPATH": "src"})
    said = capfd.readouterr().out.splitlines()
    assert [line.split("PYTHONPATH=")[-1] for line in said] == [
        f"none EXTRA=kept in {stubs}", f"none EXTRA=given in {stubs}", f"none EXTRA=kept in {stubs}/dbt",
        "extract --day 2026-01-02 src"]


def test_dbt_gets_none_of_its_settings_from_this_process(stubs, monkeypatch, capfd):
    """dbt obeys any option of its own as a DBT_ setting: with DBT_EMPTY it counts nothing and ends well, with
    DBT_PROFILES_DIR it writes its database elsewhere. The sync keeps what it was given: the user it checks is there."""
    mine = {"DBT_EMPTY": "1", "DBT_PROFILES_DIR": "/elsewhere", "GROCERY_DBT_DB": "/elsewhere/dbt.duckdb",
            "GROCERY_AWS_ARN": "arn:example"}
    for name, value in mine.items():
        monkeypatch.setenv(name, value)
    for path in ("scripts/sync.sh", ".venv-dbt/bin/dbt"):
        (stubs / path).write_text("#!/bin/sh\nenv | grep -E '^(DBT_|GROCERY_)' | sort\n")
    listed = _listed(stubs)
    commands.run(stubs, listed["dbt"], env={"GROCERY_DBT_DB": "given"})
    assert capfd.readouterr().out == "GROCERY_DBT_DB=given\n"
    commands.run(stubs, listed["items"])
    assert capfd.readouterr().out.splitlines() == sorted(f"{name}={value}" for name, value in mine.items())


STARTS = re.compile(r"subprocess|create_subprocess_\w+|multiprocessing|ProcessPoolExecutor|pty|system|popen|exec[lv]\w*|"
                    r"spawn[lv]\w*|posix_spawnp?|fork(pty)?")
# A file moved, or another put in its place, is gone from where it was, as a deleted one is.
DELETES = re.compile(r"unlink|rmtree|rmdir|removedirs|os\.remove|move|renames?|os\.replace|Path\.replace")
AWS = re.compile(r"boto3|botocore")


def _names(path):
    """Every name a module imports or uses; one of `os` also with "os." before it, since `remove` is a list's too; and
    "Path.replace" for a `replace` called with one thing, a path's, where a text's is called with two."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            found |= {part for alias in node.names for part in alias.name.split(".")}
        elif isinstance(node, ast.ImportFrom):
            found |= {*(node.module or "").split("."), *(alias.name for alias in node.names),
                      *(f"{node.module}.{alias.name}" for alias in node.names)}
        elif isinstance(node, ast.Attribute):
            found |= {node.attr, f"{ast.unparse(node.value)}.{node.attr}"}
        elif isinstance(node, ast.Name):
            found.add(node.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "replace":
            if len(node.args) == 1 and not node.keywords:
                found.add("Path.replace")
    return found


def _modules_with(pattern):
    return {str(path.relative_to(PACKAGE)) for path in PACKAGE.rglob("*.py")
            if any(pattern.fullmatch(name) for name in _names(path))}


def test_only_one_module_starts_commands():
    assert _modules_with(STARTS) == {"commands.py"}
    assert _modules_with(AWS) == set()


def test_only_one_module_deletes():
    assert _modules_with(DELETES) == {"notes.py"}


def _argv(step):
    return [step, *(word for option in STEPS[step].options for word in (option, GIVEN[option]))]


def test_the_steps_airflow_starts_are_there():
    assert {step: STEPS[step].options for step in STEPS} == {
        "fetch": ("--day", "--run-type"), "read": ("--day", "--chain"), "clear": ("--day",), "stored": (),
        "compare": (), "deals": (), "report": ()}


@pytest.mark.parametrize("step", STEPS)
@pytest.mark.parametrize("linked", ["", "raw", "tables", "stored/tables", "mixed", "dbt"])
def test_a_link_under_data_rebuild_stops_every_step(tmp_path, capsys, step, linked):
    project = Project(tmp_path)
    outside = fill(tmp_path / "outside")
    path = project.home / linked
    path.parent.mkdir(parents=True)
    path.symlink_to(outside)
    before = tree(outside)
    assert project.step(*_argv(step)) == 1
    assert capsys.readouterr().err == f"{path} is a link, and what is written there would land elsewhere: nothing done\n"
    assert project.calls == [] and tree(outside) == before
    assert not (project.home / "notes").exists()


def test_a_link_to_a_file_is_found_too(tmp_path, capsys):
    project = Project(tmp_path)
    assert project.fetch(DAY1) == 0
    link = project.note(DAY1, "read-osherad")
    link.symlink_to(tmp_path / "nothing there")
    capsys.readouterr()
    assert project.clear(DAY1) == 1
    assert capsys.readouterr().err.startswith(f"{link} is a link")


def test_no_step_writes_outside_data_rebuild(tmp_path):
    """The extraction's DuckDB is told where to put what does not fit in memory, by default `.tmp` in the project's own
    folder: the setting is looked at itself, since a day this small never needs it. dbt is the real one, whose own places
    are data/dbt.duckdb, dbt/target and dbt/logs."""
    project = Project(tmp_path, source=True)
    (project.root / ".venv-dbt").symlink_to(REPO / ".venv-dbt")
    shutil.copytree(REPO / "dbt", project.root / "dbt", ignore=shutil.ignore_patterns("target", "logs"))
    for folder in ("tables", "raw"):   # what the hand build of the same day left on the Mac
        fill(project.root / "data" / folder)
    shutil.copytree(project.archive, project.root / "data" / "raw", dirs_exist_ok=True)
    fill(project.root / "site")
    outside = [project.root / "data" / "tables", project.root / "data" / "raw", project.root / "site",
               project.root / "dbt", project.archive]
    before = [tree(folder) for folder in outside]
    assert project.fetch(DAY2) == 0
    assert [project.read(slug, DAY2) for slug in SLUGS] == [0] * 5
    assert project.clear(DAY2) == 0
    shutil.copytree(project.home / "tables" / "items", project.items)   # the archive's: what the same code made
    outside, before = [*outside, project.items], [*before, tree(project.items)]
    assert [project.step(step) for step in ("stored", "compare", "deals", "report")] == [0] * 4
    changes = json.loads((project.home / "compare.json").read_text())["changes"][str(DAY2)]
    assert len(changes) == 9 and sum(counts["products"] for counts in changes.values()) > 0
    assert all(sum(counts.values()) == counts["products"] for counts in changes.values())   # every other count is 0
    assert "9 of the 9 store-type days read came out the same" in (project.home / "report.md").read_text()
    assert [tree(folder) for folder in outside] == before
    assert [given for call, given in zip(project.calls, project.settings) if "shopper.extract" in call] == [
        {"PYTHONPATH": "src", "DUCKDB_TEMP_DIRECTORY": str(project.spill(slug, DAY2))} for slug in SLUGS]
    # The extraction read the setting and made each folder; the day's own is removed after it.
    assert sorted(project.home.glob("tmp/*")) == sorted(project.spill(slug, DAY2).parent for slug in SLUGS)
    assert list(project.home.glob("tmp/*/*")) == []
    assert sorted(path.name for path in (project.root / "data").iterdir()) == ["raw", "rebuild", "tables"]
    assert sorted(path.name for path in project.root.iterdir()) == [
        ".git", ".gitignore", ".venv-dbt", "data", "dbt", "site", "src"]


def test_a_refusal_is_one_plain_line_and_exit_1(tmp_path, capsys):
    project = Project(tmp_path)
    assert project.read("osherad", DAY2) == 1
    assert project.step("fetch", "--day", "2026-01-02", "--run-type", "") == 1
    said = capsys.readouterr()
    assert said.out == ""
    assert said.err.splitlines() == [
        "2026-01-02 has not been fetched: run the day from `fetch`",
        "this run is of no kind, not a backfill: nobody asked for 2026-01-02; nothing fetched"]


def test_an_error_is_one_plain_line_and_exit_1_too(tmp_path, monkeypatch, capsys):
    """A full disk as a note is written, a folder whose name is no day (a copy the Mac's Finder made, say) and a note cut
    off half way: each says what failed, without Python's own pages about it."""
    project = Project(tmp_path)
    part = project.note(DAY2).with_suffix(".part")

    def full(self, text):
        raise OSError(errno.ENOSPC, "No space left on device", str(self))

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", full)
        assert project.fetch(DAY2) == 1
    assert capsys.readouterr().err == f"fetch failed: [Errno 28] No space left on device: '{part}'\n"
    assert project.fetch(DAY2) == 0
    whole = project.note(DAY2).read_text()
    stray = project.raw("osherad", "2026-01-02 2")
    stray.mkdir()
    capsys.readouterr()
    assert project.fetch(DAY2) == project.read("osherad", DAY2) == 1
    assert capsys.readouterr().err == ("fetch failed: Invalid isoformat string: '2026-01-02 2'\n"
                                       "read failed: Invalid isoformat string: '2026-01-02 2'\n")
    stray.rmdir()
    project.note(DAY2).write_text(whole[:40])
    assert project.read("osherad", DAY2) == 1
    said = capsys.readouterr().err
    assert said.startswith(f"read failed: {project.note(DAY2)} is not a whole note: ") and said.count("\n") == 1


def test_the_command_ends_with_the_step_s_exit_code(tmp_path):
    """`python -m rebuild` in a process of its own, as Airflow starts it, over the project it is in."""
    for folder in ("src", "offline/rebuild"):
        shutil.copytree(REPO / folder, tmp_path / folder, ignore=shutil.ignore_patterns("__pycache__", "static"))
    note = tmp_path / "data" / "rebuild" / "notes" / "date=2026-01-02" / "fetched.json"
    note.parent.mkdir(parents=True)
    note.write_text(json.dumps({"day": "2026-01-02", "chains": {
        "osherad": {"PriceFull": 0, "PromoFull": 0, "store_list": None},
        "ramilevy": {"PriceFull": 1, "PromoFull": 0, "store_list": None}}}))

    def read(slug):
        done = subprocess.run([sys.executable, "-m", "rebuild", "read", "--day", "2026-01-02", "--chain", slug],
                              cwd=tmp_path, env=os.environ | {"PYTHONPATH": "src:offline"}, capture_output=True,
                              text=True)
        return done.returncode, done.stdout, done.stderr

    assert read("osherad") == (99, "osherad has no files on 2026-01-02: skipped\n", "")
    code, out, err = read("ramilevy")
    assert (code, out, err.count("\n")) == (1, "", 1) and err.startswith("ramilevy has files on 2026-01-02")


def test_a_step_with_no_name_is_a_usage_error(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["rebuild"])
    monkeypatch.delitem(sys.modules, "rebuild.__main__")
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module("rebuild", run_name="__main__")   # stops at its words, so it never looks at a folder
    assert stopped.value.code == 2 and "usage: " in capsys.readouterr().err
