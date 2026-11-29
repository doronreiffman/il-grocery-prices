"""What every test gets: run ids that never repeat by chance (q57).

A run id is `<HHMMSS>Z-<mode>-<4 random hex>` (collector.run.new_run_id), and the records named by one are written once,
so two run ids made in one second repeat about once in 65,536 times, and a test that writes both records into one store
then fails (it did on 2026-11-29). So in the tests the four characters count instead: in each test from 0001 up, in
order. A fixture shared by tests (module or session scope) is set up before a test's own fixtures, so its run ids count
from 8001 up over the whole run, and never meet a test's own. Data built inside one test and reused by a later one
carries that test's count, so a record in it named by a run id would meet the later test's own in the same second on
every run: a loud failure, not a flaky one. Only collector.run's name for the `secrets` module is replaced: every other
user of `secrets` keeps the real one. A test that patches `collector.run.secrets.token_hex` itself patches the count,
and wins; a test of new_run_id's own randomness asks for `random_run_ids` and gets the real module.
"""
import itertools
import secrets

import pytest

import collector.run

SHARED_START = 0x8001  # the first count of the run ids that fixtures shared by tests make


class _Count:
    """A stand-in for collector.run's `secrets`: `token_hex(nbytes)` gives the next count, as 2 x nbytes hex digits."""

    def __init__(self, start: int):
        self._counts = itertools.count(start)

    def token_hex(self, nbytes: int) -> str:
        return f"{next(self._counts):0{2 * nbytes}x}"


@pytest.fixture(scope="session", autouse=True)
def _shared_run_ids():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(collector.run, "secrets", _Count(SHARED_START))
        yield


@pytest.fixture(autouse=True)
def _run_ids(monkeypatch):
    monkeypatch.setattr(collector.run, "secrets", _Count(1))


@pytest.fixture
def random_run_ids(monkeypatch):
    """collector.run given the real `secrets` module, for a test of new_run_id's own randomness or format."""
    monkeypatch.setattr(collector.run, "secrets", secrets)
