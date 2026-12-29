"""The days job, dags/rebuild_days.py, loaded and run by Airflow itself: its steps are the project's own commands and no
other, in the design's order (docs/rebuild-past-days.md, "The steps"), each handed the day in the grid; a skipped chain
does not hold the day's `clear` and a red one does; and it is made paused, on a daily timetable in UTC.

`dag.test` runs one day in this process, without a scheduler. Its run is of the kind `manual`: that the real `fetch`
refuses one is tests/test_rebuild_guard.py's."""
from datetime import datetime, timezone

import pytest

from basket.chains import SLUGS

DAY = datetime(2026, 11, 26, tzinfo=timezone.utc)
READS = [f"read_{chain}" for chain in SLUGS]


@pytest.fixture(scope="module")
def bag(project):
    from airflow.dag_processing.dagbag import DagBag   # not at the top: conftest.py says why
    return DagBag(str(project / "dags"))


@pytest.fixture
def job(bag):
    return bag.dags["rebuild_days"]


@pytest.fixture
def run(project, job):
    """Run DAY with the stand-in Python's `answers`: the run's state, each step's, and the calls in order."""
    def one(answers: str = "") -> tuple[str, dict[str, str], list[str]]:
        (project / "answers").write_text(answers)
        calls = project / "calls"
        calls.unlink(missing_ok=True)
        done = job.test(logical_date=DAY)
        return (str(done.state), {step.task_id: str(step.state) for step in done.get_task_instances()},
                calls.read_text().splitlines())
    return one


def test_the_file_loads(bag):
    assert bag.import_errors == {}
    assert sorted(bag.dags) == ["rebuild_days", "rebuild_report"]


def test_every_step_is_one_of_the_project_s_commands(project, job):
    from airflow.providers.standard.operators.bash import BashOperator
    assert [type(step) for step in job.tasks] == [BashOperator] * 7
    assert {step.task_id: step.bash_command for step in job.tasks} == {
        "fetch": "exec .venv/bin/python -m rebuild fetch --day {{ ds }} --run-type {{ dag_run.run_type.value }}",
        **{f"read_{chain}": f"exec .venv/bin/python -m rebuild read --day {{{{ ds }}}} --chain {chain}" for chain in SLUGS},
        "clear": "exec .venv/bin/python -m rebuild clear --day {{ ds }}"}
    # From the repository's root, with this process's own settings (the AWS sign-in's among them) and one more.
    assert {step.cwd for step in job.tasks} == {str(project)}
    assert [(step.env, step.append_env) for step in job.tasks] == [({"PYTHONPATH": "src:offline"}, True)] * 7


def test_the_steps_run_in_the_design_s_order(job):
    assert {step.task_id: step.downstream_task_ids for step in job.tasks} == {
        "fetch": set(READS), **{read: {"clear"} for read in READS}, "clear": set()}


def test_the_day_and_the_run_s_kind_reach_the_commands(run):
    state, steps, calls = run()
    assert state == "success" and set(steps.values()) == {"success"}
    assert calls[0] == "src:offline -m rebuild fetch --day 2026-11-26 --run-type manual"
    assert sorted(calls[1:-1]) == sorted(f"src:offline -m rebuild read --day 2026-11-26 --chain {chain}" for chain in SLUGS)
    assert calls[-1] == "src:offline -m rebuild clear --day 2026-11-26"


def test_a_skipped_chain_does_not_hold_clear(run):
    state, steps, calls = run("yochananof 99\n")
    assert state == "success"
    assert steps == {"fetch": "success", **dict.fromkeys(READS, "success"), "read_yochananof": "skipped",
                     "clear": "success"}
    assert calls[-1] == "src:offline -m rebuild clear --day 2026-11-26"


def test_a_red_chain_holds_clear(run):
    state, steps, calls = run("osherad 1\n")
    assert state == "failed"
    assert steps == {"fetch": "success", **dict.fromkeys(READS, "success"), "read_osherad": "failed",
                     "clear": "upstream_failed"}
    assert len(calls) == 6 and not any("clear" in call for call in calls)


def test_a_red_fetch_stops_the_day(run):
    state, steps, calls = run("fetch 1\n")
    assert state == "failed"
    assert steps == {"fetch": "failed", **dict.fromkeys(READS, "upstream_failed"), "clear": "upstream_failed"}
    assert calls == ["src:offline -m rebuild fetch --day 2026-11-26 --run-type manual"]


def test_the_first_day_it_can_run_is_the_archive_s_first(job):
    """A later first day would answer a range before it with "No runs matching selected criteria." on the form."""
    assert job.start_date.isoformat() == "2026-11-01T00:00:00+00:00"


def test_it_is_made_paused_daily_in_utc_and_without_retries(job):
    assert job.is_paused_upon_creation is True
    assert job.catchup is False
    assert job.max_active_runs == 1   # of every other kind of run: a backfill goes by the number in its form
    assert (job.schedule, job.timezone.name) == ("@daily", "UTC")
    assert {step.retries for step in job.tasks} == {0}
