"""scripts/airflow.sh as it is started by hand, with the real Airflow it starts (docs/rebuild-past-days.md): the page
for this computer alone, one step at a time, a range asked for run alone, a run nobody asked for stopped at `fetch`,
Ctrl+C ending everything, with the next start going on from there, and no second Airflow beside the first.

One start serves the tests in the order they stand. The script runs in a stand-in project: a copy of itself and of
dags/, this environment's Airflow, and a Python that writes down each call. Its `fetch` asks the project's real guard,
with the real time; its reads do nothing. Everything Airflow writes stays in that folder."""
import os
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil
import pytest

from basket.chains import SLUGS

ROOT = Path(__file__).resolve().parent.parent
JOB = "/api/v2/dags/rebuild_days"
OVER = {"success", "failed"}   # the states a run ends in
STEPS = {"fetch", *(f"read_{chain}" for chain in SLUGS), "clear"}
STAND_IN = """#!/bin/sh
echo "$*" >> {root}/calls
case "$*" in
  "-m rebuild fetch "*) shift 3; PYTHONPATH={repo}/offline exec {python} -B {root}/fetch.py "$@" ;;
  "-m rebuild read "*) [ ! -e {root}/slow ] || sh {root}/slow ;;
esac
"""
FETCH = """import sys
from datetime import date, datetime, timezone

from rebuild.guard import Refused, may_run

_, day, _, kind = sys.argv[1:]   # --day and --run-type
try:
    may_run(kind, date.fromisoformat(day), datetime.now(timezone.utc))
except Refused as why:
    sys.exit(str(why))
"""
# A read that starts one command after another, as a script does, the first of them in a session of its own. Two hundred
# at most: a test that fails must not fill the computer with them.
BUSY = """import subprocess, sys, time

subprocess.Popen(sys.argv[1:], start_new_session=True)
for _ in range(200):
    subprocess.Popen(sys.argv[1:])
    time.sleep(0.05)
time.sleep(120)
"""


def free_port() -> int:
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        return free.getsockname()[1]


def machine() -> dict[tuple[str, int], int | None]:
    """On Linux, every address and port the whole machine takes connections on, and the number of the process: None for
    one whose open files this account may not read."""
    return {tuple(place.laddr): place.pid for place in psutil.net_connections("inet")
            if place.status == psutil.CONN_LISTEN}


def kill(processes) -> None:
    for process in processes:
        try:
            process.kill()
        except psutil.NoSuchProcess:
            pass


def wait(what: str, seconds: float, look, every: float = 0.5):
    """What `look` answers, once it is something; a failure that names `what` when `seconds` pass first."""
    end = time.monotonic() + seconds
    while not (found := look()):
        assert time.monotonic() < end, f"not in {seconds} s: {what}"
        time.sleep(every)
    return found


class Start:
    """The start script in the project at `root`, and every process seen under it."""

    def __init__(self, root: Path, port: int, output: Path):
        self.root, self.port, self.output, self.seen = root, port, output, set()
        self.before = machine() if psutil.LINUX else {}
        with output.open("w") as said:
            self.script = subprocess.Popen(
                ["sh", "scripts/airflow.sh"], cwd=root, stdin=subprocess.DEVNULL, stdout=said, stderr=said,
                env={"HOME": str(root / "user"), "PATH": "/usr/bin:/bin", "GROCERY_AIRFLOW_PORT": str(port)},
                # Tests run in the background (`&`) have Ctrl+C ignored in all they start, and a shell cannot trap a
                # signal it was started to ignore.
                start_new_session=True, preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))

    def tree(self) -> set[psutil.Process]:
        """The script and every process under it now."""
        try:
            script = psutil.Process(self.script.pid)
            now = {script, *script.children(recursive=True)}
        except psutil.NoSuchProcess:
            return set()
        self.seen |= now
        return now

    def running(self, *words: str) -> list[psutil.Process]:
        """The processes of the tree whose command line holds `words`, one after the other."""
        found = []
        for process in self.tree():
            try:
                line = process.cmdline()
            except psutil.Error:   # it is ending
                continue
            if any(tuple(line[at:at + len(words)]) == words for at in range(len(line))):
                found.append(process)
        return found

    def listening(self) -> dict[tuple[str, int], int | None]:
        """Every address and port a process of the tree takes connections on, and the number of the process.

        On Linux Airflow lets nobody read what a worker holds open once it has run a step (_make_process_nondumpable in
        its supervisor.py). The machine's own list names every address all the same: one whose process is not told is
        taken for the tree's, unless it was there before the start. macOS shows that list to root alone, but lets an
        account read each of its own processes."""
        if psutil.LINUX:
            places = machine()
            tree = {process.pid for process in self.tree()}
            return {place: number for place, number in places.items()
                    if number in tree or (number is None and place not in self.before)}
        places = {}
        for process in self.tree():
            try:
                places |= {tuple(place.laddr): process.pid for place in process.net_connections("inet")
                           if place.status == psutil.CONN_LISTEN}
            except psutil.NoSuchProcess:   # it ended meanwhile; any other refusal is an error, never passed over
                pass
        return places

    def said(self) -> list[str]:
        return self.output.read_text().splitlines()

    def ready(self) -> "Start":
        """Once it has said its two lines and the job is on its page."""
        def two_lines():
            assert self.script.poll() is None, self.said()
            return len(self.said()) == 2
        wait("the script's two lines", 120, two_lines)
        address, sign_in = self.said()
        assert address == f"Airflow is at http://127.0.0.1:{self.port}, on this computer only."
        user, password = sign_in.removeprefix("User ").removesuffix(". Ctrl+C stops it.").split(", password ")
        self.api = httpx.Client(base_url=f"http://127.0.0.1:{self.port}", timeout=30)
        token = self.ask("POST", "/auth/token", json={"username": user, "password": password})["access_token"]
        self.api.headers["Authorization"] = f"Bearer {token}"
        wait("the job on the page", 60, lambda: self.api.get(JOB).is_success)
        self.tree()
        return self

    def ask(self, method: str, path: str, **words) -> dict:
        answer = self.api.request(method, path, **words)
        assert answer.is_success, answer.text
        return answer.json()

    def paused(self) -> bool:
        return self.ask("GET", JOB)["is_paused"]

    def runs(self, kind: str | None = None) -> list[tuple[str, dict]]:
        """The job's runs, of one kind or of all, each after the day it is for."""
        found = self.ask("GET", f"{JOB}/dagRuns", params={"limit": 100})["dag_runs"]
        return sorted(((run["logical_date"][:10], run) for run in found if kind in (None, run["run_type"])),
                      key=lambda one: one[0])

    def ended(self, *days: str) -> list[str]:
        """How the runs of `days` ended, once all have."""
        def states():
            runs = dict(self.runs())
            found = [runs[day]["state"] for day in days if day in runs]
            return found if len(found) == len(days) and set(found) <= OVER else None
        return wait(f"the end of {' and '.join(days)}", 180, states)

    def steps(self, run: dict) -> dict[str, dict]:
        found = self.ask("GET", f"{JOB}/dagRuns/{run['dag_run_id']}/taskInstances")["task_instances"]
        return {step["task_id"]: step for step in found}

    def ask_for(self, first: str, last: str) -> None:
        """A range, drained, as the page sends it from a browser in Israel in winter: `first` and `last` are the UTC
        times its two days begin and end at. Not before Airflow has written down the end of the range before it, a look
        it takes every 30 seconds: until then it refuses another. Its database, one file, may be locked by another part
        of Airflow just then: it says so, having tried to take back what it had made, and the range is asked for again.
        Any other refusal fails at once, a range it could not take back included."""
        wait("the range before it written down as done", 60, lambda: all(
            range_["completed_at"] for range_ in
            self.ask("GET", "/api/v2/backfills", params={"dag_id": "rebuild_days"})["backfills"]))

        def taken() -> bool:
            answer = self.api.post("/api/v2/backfills", json={
                "dag_id": "rebuild_days", "dag_run_conf": None, "drain_dag": True, "from_date": first, "to_date": last,
                "max_active_runs": 1, "reprocess_behavior": "none", "run_backwards": False,
                "run_on_latest_version": True})
            if answer.status_code == 503 and "Database is locked" in answer.text:
                return False
            assert answer.is_success, answer.text
            return True
        wait("the range taken by a database that is not locked", 30, taken)

    def end(self) -> None:
        """Nothing of it left: asked to stop, then killed, what outlived the script with it."""
        self.tree()
        if self.script.poll() is None:
            self.script.send_signal(signal.SIGINT)
            try:
                self.script.wait(30)
            except subprocess.TimeoutExpired:
                self.tree()
        kill(self.seen)
        self.script.wait(10)


class Project:
    """A stand-in project in `root`, and the script's starts in it."""

    def __init__(self, root: Path):
        self.root, self.starts, self.port = root, [], free_port()
        self.nap = ["sleep", f"120.{self.port}"]   # told from every other sleep on the machine by its number
        (root / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "airflow.sh", root / "scripts")
        shutil.copytree(ROOT / "dags", root / "dags", ignore=shutil.ignore_patterns("__pycache__"))
        python = root / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text(STAND_IN.format(root=root, repo=ROOT, python=sys.executable))
        python.chmod(0o755)
        (root / "fetch.py").write_text(FETCH)
        (root / "busy.py").write_text(BUSY)
        (root / "user").mkdir()

    def start(self, port: int | None = None) -> Start:
        self.starts.append(Start(self.root, port or self.port, self.root / f"said-{len(self.starts) + 1}"))
        return self.starts[-1]

    def end(self) -> None:
        for start in self.starts:
            start.end()
        kill(self.asleep())

    def asleep(self) -> list[psutil.Process]:
        """The commands a slow read started that still run, wherever they are: one that outlives what started it is no
        longer in the script's tree."""
        return [process for process in psutil.process_iter(["cmdline"]) if process.info["cmdline"] == self.nap]

    def calls(self, *days: str) -> list[str]:
        """The project's commands for `days`, in the order they were called."""
        calls = self.root / "calls"
        lines = calls.read_text().splitlines() if calls.exists() else []
        return [line.removeprefix("-m rebuild ") for line in lines if any(f"--day {day}" in line for day in days)]


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    made = Project(tmp_path_factory.mktemp("project").resolve())
    (made.root / ".venv-airflow").symlink_to(sys.prefix)
    try:
        made.airflow = made.start().ready()
        yield made
    finally:
        made.end()


def whole_day(day: str) -> list[str]:
    """A day's calls, the chains' in the order of their names."""
    return [f"fetch --day {day} --run-type backfill", *sorted(f"read --day {day} --chain {chain}" for chain in SLUGS),
            f"clear --day {day}"]


def by_name(calls: list[str]) -> list[str]:
    """One day's calls with the five reads, which come in Airflow's order, in the order of their names."""
    return [*calls[:1], *sorted(calls[1:-1]), *calls[-1:]]


LOCKED = ("Database is locked. Backfill creation is not supported on SQLite under concurrent access. Please use "
          "PostgreSQL or MySQL.")   # Airflow 3.4.0's own words, in its routes/public/backfills.py


def answering(*refusals: tuple[int, str]) -> tuple[Start, list[str]]:
    """A start whose page refuses a range with each of `refusals` in turn, then takes it; and the ranges asked for."""
    left, asked = list(refusals), []

    def page(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"backfills": []})
        asked.append(request.url.path)
        status, detail = left.pop(0) if left else (200, "")
        return httpx.Response(status, json={"detail": detail})
    start = Start.__new__(Start)   # no script behind it
    start.api = httpx.Client(base_url="http://127.0.0.1", transport=httpx.MockTransport(page))
    return start, asked


def test_a_range_refused_by_a_locked_database_is_asked_for_again():
    start, asked = answering((503, LOCKED), (503, LOCKED))
    start.ask_for("2026-11-24T22:00:00Z", "2026-11-26T21:59:59.999Z")
    assert asked == ["/api/v2/backfills"] * 3


@pytest.mark.parametrize("status, detail", [
    (409, "There is already a running backfill for dag rebuild_days"), (503, "Service Unavailable")])
def test_a_range_refused_for_anything_else_fails_at_once(status, detail):
    start, asked = answering((status, detail))
    with pytest.raises(AssertionError, match=detail):
        start.ask_for("2026-11-24T22:00:00Z", "2026-11-26T21:59:59.999Z")
    assert len(asked) == 1


def test_it_listens_on_this_computer_alone(project):
    # Looked at for five seconds, since a port may be opened a little after the page answers.
    places, end = set(), time.monotonic() + 5
    while time.monotonic() < end:
        places |= project.airflow.listening().keys()
        time.sleep(0.5)
    assert places == {("127.0.0.1", project.port)}


def test_the_password_is_for_this_account_alone(project):
    # Airflow writes it into two files there that every account of the computer could read.
    assert stat.S_IMODE((project.root / "data" / "airflow").stat().st_mode) == 0o700


def test_the_days_job_starts_paused_and_one_step_runs_at_a_time(project):
    assert project.airflow.paused() is True
    # On Linux the workers are forks of the scheduler, under its name until each takes its own.
    schedulers = project.airflow.running("scheduler")
    assert {process.environ()["AIRFLOW__CORE__PARALLELISM"] for process in schedulers} == {"1"}


def test_a_drained_range_runs_its_days_alone(project):
    airflow = project.airflow
    airflow.ask_for("2026-11-24T22:00:00Z", "2026-11-26T21:59:59.999Z")
    assert airflow.ended("2026-11-25", "2026-11-26") == ["success", "success"]
    calls = project.calls("2026-11-25", "2026-11-26")
    assert by_name(calls[:7]) + by_name(calls[7:]) == whole_day("2026-11-25") + whole_day("2026-11-26")
    wait("the job paused again", 60, airflow.paused)
    assert [(day, run["run_type"]) for day, run in airflow.runs()] == [
        ("2026-11-25", "backfill"), ("2026-11-26", "backfill")]


def test_a_timed_run_stops_at_fetch(project):
    airflow = project.airflow
    airflow.ask("PATCH", JOB, json={"is_paused": False})
    try:
        ended = wait("a timed run's end", 90, lambda: [
            (day, run) for day, run in airflow.runs("scheduled") if run["state"] in OVER])
    finally:
        airflow.ask("PATCH", JOB, json={"is_paused": True})
    day, run = ended[0]
    assert {name: step["state"] for name, step in airflow.steps(run).items()} == {
        **dict.fromkeys(STEPS, "upstream_failed"), "fetch": "failed"}
    # The kind by name: the present day is refused whatever the kind, so the red `fetch` alone would not show it.
    assert project.calls(day) == [f"fetch --day {day} --run-type scheduled"]


def test_ctrl_c_ends_every_process_and_the_next_start_goes_on(project):
    first, slow = project.airflow, project.root / "slow"
    slow.write_text(" ".join(project.nap))
    first.ask_for("2026-11-26T22:00:00Z", "2026-11-28T21:59:59.999Z")
    try:
        (asleep,) = wait("a read asleep", 90, project.asleep)
        cut_off = project.calls("2026-11-27")[-1].rpartition(" ")[2]
        page, running = psutil.Process(first.listening()["127.0.0.1", project.port]), first.tree()
        assert os.getpgid(page.pid) != first.script.pid   # Ctrl+C reaches the script alone, which ends the rest
        # A request still open, as a page left in the browser can hold: the page's server waits for it ten seconds.
        held = f"{JOB}/dagRuns/{dict(first.runs())['2026-11-27']['dag_run_id']}/wait"
        with first.api.stream("GET", held, params={"interval": 1}) as answer:
            assert answer.is_success
            end = time.monotonic() + 30
            os.killpg(first.script.pid, signal.SIGINT)
            wait("the read cut off", 30, lambda: not asleep.is_running(), every=0.01)
            assert not page.is_running()   # it went first, so nobody was there to be told that the read had failed
            assert first.script.wait(end - time.monotonic()) == 0
        assert psutil.wait_procs(running, timeout=5)[1] == []
    finally:
        slow.unlink()
    second = project.airflow = project.start().ready()
    assert second.ended("2026-11-27", "2026-11-28") == ["success", "success"]
    stopped = dict(second.runs())["2026-11-27"]
    assert {name: step["try_number"] for name, step in second.steps(stopped).items()} == {
        **dict.fromkeys(STEPS, 1), f"read_{cut_off}": 2}


def test_a_second_start_is_refused(project):
    def told(port: int) -> list[str]:
        again = project.start(port)
        assert again.script.wait(30) == 1
        return again.said()
    taken = "something already answers at http://127.0.0.1:{}: stop it first"
    assert told(project.port) == [taken.format(project.port)]
    assert told(free_port()) == [f"Airflow already runs from {project.root}: stop it first"]
    with socket.socket() as silent:   # a program that holds the port and never says a word
        silent.bind(("127.0.0.1", 0))
        silent.listen()
        assert told(silent.getsockname()[1]) == [taken.format(silent.getsockname()[1])]
    assert project.airflow.script.poll() is None


def test_a_scheduler_that_dies_takes_its_step_with_it(project):
    airflow, slow = project.airflow, project.root / "slow"
    airflow.ask_for("2026-11-28T22:00:00Z", "2026-11-30T21:59:59.999Z")
    slow.write_text(f"exec {sys.executable} -B {project.root}/busy.py {' '.join(project.nap)}")
    try:
        wait("a read's commands", 90, project.asleep)
        running = airflow.tree()
        (scheduler,) = [part for part in airflow.running("scheduler") if part.ppid() == airflow.script.pid]
        scheduler.kill()
        assert airflow.script.wait(30) == 1
        assert airflow.said()[-1] == ("a part of Airflow stopped by itself: read the .txt files in "
                                      f"{project.root}/data/airflow")
        assert psutil.wait_procs(running, timeout=5)[1] == []
        assert project.asleep() == []
    finally:
        slow.unlink()


def test_without_its_environment_it_says_where_to_read(tmp_path):
    bare = Project(tmp_path)
    start = bare.start()
    try:
        assert start.script.wait(30) == 1
        assert start.said() == [
            'no .venv-airflow here: docs/operations.md, "Reading past days again", says how to make it']
        assert not (tmp_path / "data").exists()
    finally:
        bare.end()
