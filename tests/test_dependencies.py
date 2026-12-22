"""The Anthropic SDK and every package it pulls (docs/product-names-plan.md, Task 10): pinned in
offline/requirements.txt, each at one exact version uploaded to PyPI at least a month before the day the file was
resolved, and kept out of src/, which deploys to Lambda: src/requirements.txt stays empty, and no module under src/
imports the SDK or a package the file pins, nor the offline package `names` (Task 17).

Nothing here reads the clock or the network: the month is counted back from the day the file states, and the SDK's
requirements are read from the packages installed here (requirements-dev.txt installs the file)."""
import ast
import re
from datetime import date, timedelta
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement   # pytest's own requirement

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OFFLINE = ROOT / "offline" / "requirements.txt"
SDK = "anthropic"
PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][0-9A-Za-z.]*)  # uploaded (\d{4}-\d{2}-\d{2})")
RESOLVED = re.compile(r"# resolved (\d{4}-\d{2}-\d{2})")


def _name(name: str) -> str:
    """A package's name as pip compares it: case-blind, with '-', '_' and '.' the same."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _lines() -> list[str]:
    """The file's lines that are not blank."""
    return [line for line in OFFLINE.read_text().splitlines() if line.strip()]


def _pins() -> dict[str, str]:
    """The file's pinned versions by package name: every line that is not a comment, read as `name==version`."""
    pins = {}
    for line in _lines():
        if not line.startswith("#"):
            name, _, version = line.partition("#")[0].strip().partition("==")
            pins[_name(name)] = version
    return pins


def _a_month_before(day: date) -> date:
    """The same day of the month before, or that month's last day when it is shorter."""
    last = day.replace(day=1) - timedelta(days=1)
    return last.replace(day=min(day.day, last.day))


def _imported(path: Path) -> list[str]:
    """The top-level names the module imports, its relative imports (its own package's) left out."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        if isinstance(node, ast.Import):
            found += [alias.name.partition(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.append(node.module.partition(".")[0])
    return found


def _needed(top: str) -> dict[str, str]:
    """`top` and every package it requires, and theirs, as installed here, by name to installed version: extras left
    out, markers evaluated for this Python."""
    found = {}
    todo = [top]
    while todo:
        installed = metadata.distribution(todo.pop())
        name = _name(installed.metadata["Name"])
        if name in found:
            continue
        found[name] = installed.version
        for line in installed.requires or []:
            requirement = Requirement(line)
            if requirement.marker is None or requirement.marker.evaluate({"extra": ""}):
                todo.append(requirement.name)
    return found


def test_src_imports_no_sdk():
    refused = {_name(SDK)} | set(_pins())
    holders = metadata.packages_distributions()   # a top-level module to the installed packages that hold it
    found = sorted((str(path.relative_to(ROOT)), module) for path in SRC.rglob("*.py") for module in _imported(path)
                   if ({_name(module)} | {_name(held) for held in holders.get(module, [])}) & refused)
    assert found == []
    assert (SRC / "requirements.txt").read_text() == ""


def test_src_imports_no_offline_names_package():
    """Lambda's package holds src/ alone (template.yaml's CodeUri: src/), while pytest's path holds offline/ too: a
    module under src/ importing the offline package `names` would pass every test here and fail on Lambda. The site's
    build reads release files through `shopper.release` (q50 Task 17)."""
    found = sorted(str(path.relative_to(ROOT)) for path in SRC.rglob("*.py") if "names" in _imported(path))
    assert found == []


def test_every_package_the_sdk_needs_is_pinned():
    pins = _pins()
    needed = _needed(SDK)
    assert {name: (version, pins.get(name)) for name, version in needed.items() if pins.get(name) != version} == {}


def test_every_pin_is_exact_and_dated():
    lines = _lines()
    days = [date.fromisoformat(found[1]) for found in map(RESOLVED.fullmatch, lines) if found]
    assert len(days) == 1, "the file gives the day it was resolved, once: # resolved YYYY-MM-DD"
    pins = [line for line in lines if not line.startswith("#")]
    assert [line for line in pins if not PIN.fullmatch(line)] == []
    latest = _a_month_before(days[0])
    assert [line for line in pins if date.fromisoformat(PIN.fullmatch(line)[3]) > latest] == []


def test_a_month_before_is_the_same_day_of_the_month_before_or_its_last():
    assert _a_month_before(date(2026, 11, 27)) == date(2026, 10, 27)
    assert _a_month_before(date(2027, 1, 15)) == date(2026, 12, 15)
    assert _a_month_before(date(2027, 3, 31)) == date(2027, 2, 28)
    assert _a_month_before(date(2028, 3, 31)) == date(2028, 2, 29)
