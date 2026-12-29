"""Pin the frame of the tool that reads past days again (docs/rebuild-past-days.md) where no Airflow is needed: the pins
of Airflow's own environment, .venv-airflow, and the one way it is installed; CI's own job for the tests under
tests_airflow/, which this environment cannot run; what the job files may import; and what git ignores.

requirements-airflow.txt is dated twice over: pip refuses a pin uploaded after the cutoff on every install
(--uploaded-prior-to), and a test here holds the cutoff to a month before the day the file names. Nothing here reads the
clock or the network."""
import ast
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

from test_dev_pins import AIRFLOW_PIP, NAME, PIN, RESOLVED, VERSION, WORKFLOWS, _a_month_before, _name, _runs

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements-airflow.txt"
CI, WEEKLY = WORKFLOWS
# Airflow's 133 packages (apache-airflow 3.4.0 on Python 3.13, 2026-12-29), pytest and iniconfig, which pytest needs
PACKAGES = 135
MAKE = "python -m venv .venv-airflow"
TESTS = ".venv-airflow/bin/python -m pytest tests_airflow"
SHARE = "python scripts/mutation_check.py --share ${{ matrix.share }}"
# The header's command that found the pins: its cutoff, the version whose list Airflow publishes, and what it asks for.
RESOLVE = re.compile(rf"{re.escape(AIRFLOW_PIP)} install --only-binary=:all: --uploaded-prior-to=(\S+) -c "
                     rf"https://raw\.githubusercontent\.com/apache/airflow/constraints-({VERSION})/constraints-3\.13\.txt"
                     rf"((?: {NAME}=={VERSION})+)")


def _comments() -> list[str]:
    """The file's comment lines, without the '#' and the spaces around the text."""
    return [line.lstrip("#").strip() for line in REQUIREMENTS.read_text().splitlines() if line.startswith("#")]


def _dates() -> tuple[date, date]:
    """The day the pins were resolved and the cutoff the packages were uploaded before, as the header says once."""
    found = RESOLVED.findall(" ".join(_comments()))
    assert len(found) == 1, "the header says once: Resolved on YYYY-MM-DD from the packages uploaded before YYYY-MM-DD"
    day, cutoff = map(date.fromisoformat, found[0])
    return day, cutoff


def _install() -> str:
    """The one install: the pins alone (--no-deps), each from a wheel (--only-binary=:all:) uploaded before the file's
    own cutoff, midnight UTC, and then checked."""
    return (f"{AIRFLOW_PIP} install --no-deps --only-binary=:all: --uploaded-prior-to={_dates()[1]}T00:00:00Z "
            f"-r requirements-airflow.txt && {AIRFLOW_PIP} check")


def _lines() -> list[str]:
    """The file's lines that are neither blank nor a comment."""
    return [line.strip() for line in REQUIREMENTS.read_text().splitlines() if line.strip() and not line.startswith("#")]


def _commands() -> tuple[re.Match, list[str]]:
    """The header's pip commands: the one that found the pins, read, and those after it."""
    first, *others = [line for line in _comments() if line.startswith(AIRFLOW_PIP)]
    found = RESOLVE.fullmatch(first)
    assert found, "the header's first pip command finds the pins: pip install ... -c <Airflow's own list> <name>==<version>"
    return found, others


def _jobs(workflow: Path) -> dict[str, dict]:
    return yaml.safe_load(workflow.read_text())["jobs"]


def test_every_pin_is_exact_and_there_are_135():
    lines = _lines()
    assert [line for line in lines if not PIN.fullmatch(line)] == []
    names = [_name(PIN.fullmatch(line)[1]) for line in lines]
    assert sorted({name for name in names if names.count(name) > 1}) == []
    assert len(names) == PACKAGES


def test_the_cutoff_is_a_month_before_the_day_the_file_names():
    day, cutoff = _dates()
    assert cutoff <= _a_month_before(day)


def test_the_pins_are_the_versions_the_header_asks_for():
    pins = {_name(found[1]): found[2] for found in map(PIN.fullmatch, _lines()) if found}
    command, _ = _commands()
    asked = {_name(found[1]): found[2] for found in map(PIN.fullmatch, command[3].split())}
    assert asked.keys() == {"apache-airflow", "pytest"}
    assert {name: pins.get(name) for name in asked} == asked
    assert command[2] == pins["apache-airflow"]   # the list is that version's own


def test_every_install_is_the_same():
    # Every other line of the workflows that runs pip is tests/test_dev_pins.py's: it leaves out those with AIRFLOW_PIP.
    for workflow in WORKFLOWS:
        assert [run for run in _runs(workflow) if AIRFLOW_PIP in run] == [_install()], workflow.name
    # The header's commands: the pins found, by the same cutoff, then written down; and the install every machine runs.
    command, others = _commands()
    assert command[1] == f"{_dates()[1]}T00:00:00Z"
    assert others == [f"{AIRFLOW_PIP} freeze", _install()]


def test_ci_runs_the_airflow_tests_whole_in_a_job_of_their_own():
    """The main job never installs Airflow and pytest never collects tests_airflow/ there (pyproject.toml's testpaths),
    so a folder no job runs would be a test skipped in silence. Each step below is its bare command: an `if` or a
    `continue-on-error` beside it, or on its job, would let the job pass with the tests not run, or failing."""
    steps = [{"run": MAKE}, {"run": _install()}, {"run": TESTS}]
    jobs = _jobs(CI)
    airflow = jobs["airflow"]
    assert [step for step in airflow["steps"] if "run" in step] == steps
    assert not {"if", "continue-on-error"} & airflow.keys()
    assert ".venv-airflow" not in yaml.safe_dump(jobs["test"])
    # The weekly run plants bugs these tests must catch, so in every job of it they pass first, on the code as it is.
    (weekly,) = _jobs(WEEKLY).values()
    assert not {"if", "continue-on-error"} & weekly.keys()
    places = [weekly["steps"].index(step) for step in [*steps, {"run": SHARE}]]
    assert places == sorted(places)


def test_the_job_files_import_airflow_and_the_standard_library_alone():
    """Airflow runs these files with its own Python, which has none of the project's packages: a rule about prices has
    no way in."""
    files = sorted((ROOT / "dags").rglob("*.py"))
    assert files != []
    for path in files:
        found = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                found |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add("." * node.level + (node.module or ""))
        assert {name.partition(".")[0] for name in found} - sys.stdlib_module_names == {"airflow"}, (path.name, found)


def test_its_environment_and_folders_are_ignored():
    # The answer names the file whose line ignores the path: a checkout's own .git/info/exclude is not in the repository.
    for path in (".venv-airflow", "data/airflow/x", "data/rebuild/x"):
        told = subprocess.run(["git", "check-ignore", "-v", path], cwd=ROOT, capture_output=True, text=True).stdout
        assert told.partition(":")[0] == ".gitignore", path
