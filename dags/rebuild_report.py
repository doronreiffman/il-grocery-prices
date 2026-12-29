"""Compare the days read again by `rebuild_days` with the stored tables: `stored` copies the archive's items tables,
`compare` sets each rebuilt day beside its stored one, `deals` counts each store type's deals from both, and `report`
prints what came out different and saves it as `data/rebuild/report.md`. Everything is written under `data/rebuild/`;
nothing in AWS changes (docs/rebuild-past-days.md).

To run it: Trigger. The report is in the log of the step `report`. Only days read by the code as it now stands are
compared; the others are named.
"""
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

ROOT = Path(__file__).resolve().parent.parent


# The same as in rebuild_days.py, on purpose: a module of the two would be an import of the project's own.
def step(name: str) -> BashOperator:
    """One of the project's own commands, from the repository's root, by the project's own Python."""
    return BashOperator(task_id=name, bash_command=f"exec .venv/bin/python -m rebuild {name}", cwd=str(ROOT),
                        env={"PYTHONPATH": "src:offline"}, append_env=True)


# No timetable, so it runs only when somebody asks, and is made switched on, since Airflow leaves a run of a paused job
# waiting. One run at a time: the steps of two would write over the same files.
with DAG("rebuild_report", schedule=None, max_active_runs=1, is_paused_upon_creation=False, default_args={"retries": 0},
         doc_md=__doc__) as dag:
    step("stored") >> step("compare") >> step("deals") >> step("report")
