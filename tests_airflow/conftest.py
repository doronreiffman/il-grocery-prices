"""What the tests that need Airflow get. They run with Airflow's own Python, never with the project's
(docs/rebuild-past-days.md): `.venv-airflow/bin/python -m pytest tests_airflow`.

Airflow reads its settings as it is imported, so the fixture sets them first and no test file imports `airflow` at its
top. Every run is over a stand-in project in a temporary folder: no step here starts one of the project's commands."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def project(tmp_path_factory):
    """The repo's dags/ beside a stand-in .venv/bin/python, which writes down each call and exits as `answers` says
    ("<one word of the call> <exit code>" a line), with Airflow's home and database in the same folder."""
    root = tmp_path_factory.mktemp("project").resolve()
    shutil.copytree(ROOT / "dags", root / "dags", ignore=shutil.ignore_patterns("__pycache__"))
    python = root / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(f'#!/bin/sh\necho "$PYTHONPATH $*" >> "{root}/calls"\nwhile read -r words code; do case "$*" in '
                      f'*"$words"*) exit "$code" ;; esac; done < "{root}/answers"\nexit 0\n')
    python.chmod(0o755)
    os.environ.update({"AIRFLOW_HOME": str(root / "home"), "AIRFLOW__CORE__DAGS_FOLDER": str(root / "dags"),
                       "AIRFLOW__CORE__LOAD_EXAMPLES": "False"})
    subprocess.run([str(Path(sys.executable).parent / "airflow"), "db", "migrate"], check=True, capture_output=True)
    return root
