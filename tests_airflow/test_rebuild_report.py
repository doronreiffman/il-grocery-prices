"""The report's job, dags/rebuild_report.py, loaded and run by Airflow itself: its four steps are the project's own
commands, one after the other in the design's order (docs/rebuild-past-days.md, "The steps"), a red one stopping those
after it; and it has no timetable and is made switched on, so it runs when somebody presses Trigger and never by
itself."""
from datetime import datetime, timezone

import pytest

STEPS = ["stored", "compare", "deals", "report"]


@pytest.fixture(scope="module")
def job(project):
    from airflow.dag_processing.dagbag import DagBag   # not at the top: conftest.py says why
    bag = DagBag(str(project / "dags"))
    assert bag.import_errors == {}
    return bag.dags["rebuild_report"]


def test_every_step_is_one_of_the_project_s_commands(project, job):
    from airflow.providers.standard.operators.bash import BashOperator
    assert [type(step) for step in job.tasks] == [BashOperator] * 4
    assert {step.task_id: step.bash_command for step in job.tasks} == {
        "stored": "exec .venv/bin/python -m rebuild stored", "compare": "exec .venv/bin/python -m rebuild compare",
        "deals": "exec .venv/bin/python -m rebuild deals", "report": "exec .venv/bin/python -m rebuild report"}
    # From the repository's root, with this process's own settings (the AWS sign-in's among them) and one more.
    assert {step.cwd for step in job.tasks} == {str(project)}
    assert [(step.env, step.append_env) for step in job.tasks] == [({"PYTHONPATH": "src:offline"}, True)] * 4


def test_the_steps_run_one_after_the_other_in_the_design_s_order(job):
    assert {step.task_id: step.downstream_task_ids for step in job.tasks} == {
        "stored": {"compare"}, "compare": {"deals"}, "deals": {"report"}, "report": set()}


@pytest.mark.parametrize("answers, state, ran", [
    ("", "success", 4), ("compare 1\n", "failed", 2), ("deals 1\n", "failed", 3)])
def test_a_red_step_stops_those_after_it(project, job, answers, state, ran):
    (project / "answers").write_text(answers)
    calls = project / "calls"
    calls.unlink(missing_ok=True)
    done = job.test(logical_date=datetime(2026, 12, 29, tzinfo=timezone.utc))
    assert str(done.state) == state
    assert calls.read_text().splitlines() == [f"src:offline -m rebuild {step}" for step in STEPS[:ran]]


def test_it_has_no_timetable_and_is_made_switched_on(job):
    assert job.schedule is None
    assert job.is_paused_upon_creation is False
    assert job.max_active_runs == 1   # its steps write over the same files
    assert {step.retries for step in job.tasks} == {0}


def test_its_page_says_what_it_does(job):
    assert job.doc_md.startswith("Compare the days read again by `rebuild_days` with the stored tables")
