"""Read past days again, one run for each day: `fetch` copies the day's files from the archive, a `read` for each chain
makes its tables again with the code of this checkout, and `clear` deletes the copied files. Everything is written under
`data/rebuild/`; nothing in AWS changes (docs/rebuild-past-days.md).

To read a range: Trigger, then Backfill; a first and a last day; Max Active Runs at 1; and **Drain**, not Unpause. The
job stays paused.
"""
from datetime import datetime, timezone
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

ROOT = Path(__file__).resolve().parent.parent
CHAINS = ("shufersal", "ramilevy", "osherad", "carrefour", "yochananof")   # basket.chains.SLUGS


def step(name: str, words: str, **more) -> BashOperator:
    """One of the project's own commands, from the repository's root, by the project's own Python."""
    return BashOperator(task_id=name, bash_command=f"exec .venv/bin/python -m rebuild {words}", cwd=str(ROOT),
                        env={"PYTHONPATH": "src:offline"}, append_env=True, **more)


# A timetable only because Airflow backfills no job without one; the job stays paused and `fetch` refuses a timed run.
# UTC, since Airflow names a day by its UTC date: kept in Israel's time, {{ ds }} would be the day before.
# run_type.value: the plain word "backfill"; without .value the command gets "DagRunType.BACKFILL".
# max_active_runs holds every other kind of run to one at a time, not a backfill, which goes by the number in its form
# (Max Active Runs): one day at a time rests on leaving that at 1.
with DAG("rebuild_days", schedule="@daily", start_date=datetime(2026, 11, 1, tzinfo=timezone.utc), catchup=False,
         max_active_runs=1, is_paused_upon_creation=True, default_args={"retries": 0}, doc_md=__doc__) as dag:
    fetch = step("fetch", "fetch --day {{ ds }} --run-type {{ dag_run.run_type.value }}")
    reads = [step(f"read_{chain}", "read --day {{ ds }} --chain " + chain) for chain in CHAINS]
    clear = step("clear", "clear --day {{ ds }}", trigger_rule="none_failed")   # a skipped chain does not hold it
    fetch >> reads >> clear
