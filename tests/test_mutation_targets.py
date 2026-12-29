"""Every planted bug in scripts/mutation_check.py still points at real code and real tests.

The full mutation check runs weekly (.github/workflows/mutations.yml), so a mutation made stale by a change would
otherwise surface days later. Each push runs these two checks with the tests instead: a mutation's original text is
found exactly once in its file (the check's own STALE rule), and every test file and `file::test` id it names exists.
Kept out of tests/test_mutation_check.py on purpose: the check's own mutations name that file, and a staleness test
there would fail under each of them, catching them for the wrong reason. A text that now sits in other code still
counts once and passes here; only the weekly run shows that.

The weekly run is split into jobs side by side, each running one share of the planted bugs (`--share k/N`, q73). The
last tests read that workflow: the shares it lists run every planted bug exactly once, dealt by the script's own
function; each job runs its share and nothing more; one job failing leaves the others running; and each job runs
every push's tests before it plants anything.
"""

import importlib.util
import re
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
# Each weekly job's planted-bug step, word for word: without --share it would run every planted bug and pass its
# limit, and a mistyped flag would be read as a name.
CHECK = "python scripts/mutation_check.py --share ${{ matrix.share }}"


def _check():
    spec = importlib.util.spec_from_file_location("mutation_check", ROOT / "scripts" / "mutation_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mutations():
    return _check().MUTATIONS


def _jobs(workflow: str) -> list[dict]:
    return list(yaml.safe_load((WORKFLOWS / workflow).read_text())["jobs"].values())


def _weekly() -> dict:
    (job,) = _jobs("mutations.yml")
    return job


def _runs(job: dict) -> list[str]:
    return [step["run"].strip() for step in job["steps"] if "run" in step]


def test_every_mutation_finds_its_text_exactly_once():
    stale = [name for name, ((path, _), old, _) in _mutations().items() if (ROOT / path).read_text().count(old) != 1]
    assert stale == []


def test_every_test_a_mutation_names_exists():
    targets = {test for (_, tests), _, _ in _mutations().values() for test in tests}
    missing = [test for test in sorted(targets) if not (ROOT / test.split("::")[0]).is_file()]
    for test in sorted(target for target in targets if "::" in target):
        path, *parts = test.split("::")
        name = re.sub(r"\[.*\]$", "", parts[-1])
        if (ROOT / path).is_file() and not re.search(rf"^\s*def {re.escape(name)}\(", (ROOT / path).read_text(), re.M):
            missing.append(test)
    assert missing == []


def test_no_planted_bug_names_tests_of_both_folders():
    """One run of pytest has one Python: the tests under tests_airflow/ need Airflow's, every other the project's
    (`_pytest`)."""
    folders = {name: {test.partition("/")[0] for test in tests} for name, ((_, tests), _, _) in _mutations().items()}
    assert {name: found for name, found in folders.items() if found not in ({"tests"}, {"tests_airflow"})} == {}


def test_the_weekly_shares_hold_every_planted_bug_exactly_once():
    """Each share the weekly matrix lists is read as the script reads --share and dealt by its own share_of, over the
    real list: together they must be the list, none left out and none twice. Compared name by name, not by count: dealt
    one place late, one name of thousands would go missing. The matrix holds the shares alone: a second list beside it
    would run every share once for each of its values."""
    check = _check()
    matrix = _weekly()["strategy"]["matrix"]
    assert list(matrix) == ["share"]
    names = list(check.MUTATIONS)
    dealt = []
    for share in matrix["share"]:
        _, (k, n) = check.take_share(["--share", share])
        dealt += check.share_of(names, k, n)
    times = Counter(dealt)
    never = [name for name in names if times[name] == 0]
    twice = [name for name in names if times[name] > 1]
    assert (len(never), len(twice)) == (0, 0), (never[:3], twice[:3])
    assert len(dealt) == len(names)


def test_each_weekly_job_runs_its_own_share_and_nothing_more():
    assert [run for run in _runs(_weekly()) if "mutation_check.py" in run] == [CHECK]


def test_one_weekly_job_failing_leaves_the_others_running():
    """A matrix cancels its other jobs when one fails, unless told otherwise; the week's run should give every
    verdict."""
    assert _weekly()["strategy"]["fail-fast"] is False


def test_each_weekly_job_runs_every_push_s_tests_before_its_share():
    """The check counts any failing test as a caught planted bug, so a suite that fails by itself (a new Python patch
    release, an unpinned dependency) would pass every planted bug aimed at it. Each job has a machine of its own, so
    each runs the tests every push runs (ci.yml), word for word, before its share, and a failing suite stops the job:
    both steps are their bare commands, with no `if` (the tests skipped in a job, or its share run after they fail)
    and no `continue-on-error`."""
    (tests,) = [run for job in _jobs("ci.yml") for run in _runs(job) if run.startswith("pytest")]
    steps = _weekly()["steps"]
    assert steps.index({"run": tests}) < steps.index({"run": CHECK})
