"""The project's own environment, .venv (q55; docs/operations.md, "Develop"): requirements-dev.txt holds every package
its tools need, each at one exact version, resolved on the day the file names from the packages uploaded at least a
month before it; and every install of it, in CI's two workflows, in the runbook and in the file's own header, takes
the file alone (--no-deps) and then runs pip check, so nothing unpinned comes in. The pins it shares with
requirements-dbt.txt are held equal there (tests/test_dbt_project.py).

The tree is read from the packages installed here, so these tests pass only in an environment the pins made: a
package one of them needs and the file lacks shows up as a package needed and not pinned, and a pin installed at
another version as a difference. Nothing here reads the clock or the network: the month is counted back from the day
the file states."""
import re
from datetime import date, timedelta
from importlib import metadata
from pathlib import Path

import yaml
from packaging.requirements import Requirement   # pytest's own requirement, pinned in the file

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements-dev.txt"
LAMBDA = "-r src/requirements.txt"   # the Lambda functions' own requirements, read into the project's environment
WORKFLOWS = (ROOT / ".github" / "workflows" / "ci.yml", ROOT / ".github" / "workflows" / "mutations.yml")
OPERATIONS = ROOT / "docs" / "operations.md"
# pytest, pytest-cov, cfn-lint, boto3, duckdb and PyYAML, and every package they need, on Python 3.13 (2026-11-29)
PACKAGES = 24
NAME, VERSION = r"[A-Za-z0-9][A-Za-z0-9._-]*", r"[0-9][0-9A-Za-z.]*"
PIN = re.compile(rf"({NAME})==({VERSION})")
RESOLVED = re.compile(r"Resolved on (\d{4}-\d{2}-\d{2}) from the packages uploaded before (\d{4}-\d{2}-\d{2})\b")
RESOLVE = re.compile(rf"pip install --uploaded-prior-to=(\S+) -c requirements-dbt\.txt((?: {NAME}=={VERSION})+)")
INSTALL = ["pip install --no-deps -r requirements-dev.txt", "pip check"]
PIP = re.compile(r"\bpip\b")


def _name(name: str) -> str:
    """A package's name as pip compares it: case-blind, with '-', '_' and '.' the same."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _lines() -> list[str]:
    """The file's lines that are neither blank nor a comment, its -r line replaced by the lines of the file it names."""
    found = []
    for line in REQUIREMENTS.read_text().splitlines():
        line = line.strip()
        if line == LAMBDA:
            found += [held.strip() for held in (ROOT / "src" / "requirements.txt").read_text().splitlines()
                      if held.strip() and not held.strip().startswith("#")]
        elif line and not line.startswith("#"):
            found.append(line)
    return found


def _comments() -> list[str]:
    """The file's comment lines, without the '#' and the spaces around the text."""
    return [line.lstrip("#").strip() for line in REQUIREMENTS.read_text().splitlines() if line.startswith("#")]


def _pins() -> dict[str, str]:
    """The file's pins by package name."""
    return {_name(found[1]): found[2] for found in map(PIN.fullmatch, _lines()) if found}


def _resolve() -> re.Match:
    """The header's resolve command, which it gives once."""
    found = [command for command in map(RESOLVE.fullmatch, _comments()) if command]
    assert len(found) == 1, "the header gives its resolve once: pip install --uploaded-prior-to=... -c requirements-dbt.txt"
    return found[0]


def _asked(command: re.Match) -> dict[str, str]:
    """The packages the resolve command asks for, by name to version."""
    return {_name(found[1]): found[2] for found in map(PIN.fullmatch, command[2].split())}


def _version(name: str) -> str | None:
    """The version of the package installed here, None when it is not."""
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def _tree(tops) -> dict[str, str | None]:
    """`tops` and every package they need, and theirs, by name to the version installed here: each requirement read from
    the installed package's metadata, its marker evaluated for this Python with the extras asked of the package."""
    extras: dict[str, set[str]] = {}
    todo = [(_name(top), set()) for top in tops]
    while todo:
        name, asked = todo.pop()
        if name in extras and asked <= extras[name]:
            continue
        extras[name] = extras.get(name, set()) | asked
        try:
            requires = metadata.requires(name) or []
        except metadata.PackageNotFoundError:
            continue
        for line in requires:
            requirement = Requirement(line)
            marker = requirement.marker
            if marker is None or any(marker.evaluate({"extra": extra}) for extra in {"", *extras[name]}):
                todo.append((_name(requirement.name), set(requirement.extras)))
    return {name: _version(name) for name in extras}


def _a_month_before(day: date) -> date:
    """The same day of the month before, or that month's last day when it is shorter."""
    last = day.replace(day=1) - timedelta(days=1)
    return last.replace(day=min(day.day, last.day))


def _runs(workflow: Path) -> list[str]:
    """Every `run` command of the workflow's jobs, in order."""
    jobs = yaml.safe_load(workflow.read_text())["jobs"].values()
    return [step["run"].strip() for job in jobs for step in job["steps"] if "run" in step]


def _fenced(path: Path) -> list[str]:
    """The lines inside the file's fenced code blocks, stripped."""
    lines, inside = [], False
    for line in path.read_text().splitlines():
        if line.strip().startswith("```"):
            inside = not inside
        elif inside:
            lines.append(line.strip())
    return lines


def _pip(lines: list[str]) -> list[list[str]]:
    """Each line that runs pip, as its commands, the dbt layer's own environment left out (tests/test_dbt_project.py
    holds its install)."""
    return [[command.strip() for command in line.split("&&")] for line in lines
            if PIP.search(line) and ".venv-dbt/" not in line]


def test_every_line_is_an_exact_pin_or_lambda_s_file():
    lines = _lines()
    assert [line for line in lines if not PIN.fullmatch(line)] == []
    names = [_name(PIN.fullmatch(line)[1]) for line in lines]
    assert sorted({name for name in names if names.count(name) > 1}) == []
    assert len(names) == PACKAGES


def test_the_pins_are_the_resolve_s_tree_as_installed_here():
    # Every package the resolve's packages need is pinned, nothing else is, and each at the version installed here. In
    # an environment the pins did not make this reads another tree: make it again (docs/operations.md, "Develop").
    assert _pins() == _tree(_asked(_resolve()))


def test_the_resolve_took_only_packages_a_month_old():
    found = RESOLVED.findall(" ".join(_comments()))
    assert len(found) == 1, "the header says once: Resolved on YYYY-MM-DD from the packages uploaded before YYYY-MM-DD"
    day, cutoff = (date.fromisoformat(text) for text in found[0])
    assert cutoff <= _a_month_before(day)
    command = _resolve()
    # Midnight UTC: pip reads a time with no zone in the local one, Israel's on the Mac and UTC on CI's runner.
    assert command[1] == f"{cutoff.isoformat()}T00:00:00Z"
    asked = _asked(command)
    assert {name: _pins().get(name) for name in asked} == asked


def test_a_month_before_is_the_same_day_of_the_month_before_or_its_last():
    assert _a_month_before(date(2026, 11, 29)) == date(2026, 10, 29)
    assert _a_month_before(date(2027, 1, 15)) == date(2026, 12, 15)
    assert _a_month_before(date(2027, 3, 31)) == date(2027, 2, 28)
    assert _a_month_before(date(2028, 3, 31)) == date(2028, 2, 29)


def test_ci_installs_the_pins_alone_then_checks_them():
    for workflow in WORKFLOWS:
        assert _pip(_runs(workflow)) == [INSTALL], workflow.name


def test_the_runbook_and_the_file_install_the_pins_as_ci_does():
    assert _pip(_fenced(OPERATIONS)) == [INSTALL]
    assert [line.removeprefix(".venv/bin/") for line in _comments() if line.startswith(".venv/bin/pip")] == INSTALL
