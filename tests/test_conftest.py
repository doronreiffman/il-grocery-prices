"""The fixtures every test gets (tests/conftest.py): run ids that never repeat by chance (q57)."""
import secrets
from datetime import datetime, timezone

import pytest

import collector.run
from collector.run import new_run_id

AT = datetime(2026, 1, 1, 12, 5, tzinfo=timezone.utc)  # one fixed time, so only the last four characters can differ
REAL_TOKEN_HEX = secrets.token_hex  # read when the module is collected, before any fixture runs


@pytest.fixture(scope="module")
def shared() -> tuple[list[str], bool]:
    """Two run ids made by a fixture the module's tests share, at AT, and whether the count was in place then."""
    return [new_run_id(AT, "site"), new_run_id(AT, "basket")], collector.run.secrets is not secrets


def test_run_ids_made_in_a_test_count_from_0001_in_order():
    assert [new_run_id(AT, mode) for mode in ("site", "basket", "basket")] == [
        "120500Z-site-0001", "120500Z-basket-0002", "120500Z-basket-0003"]


def test_a_shared_fixtures_run_ids_never_meet_a_tests_own(shared):
    """A fixture shared by tests is made before a test's own fixtures: its run ids count from 8001, over the whole run,
    and the test's own count still starts at 0001."""
    ids, counted = shared
    first, second = (int(run_id[-4:], 16) for run_id in ids)
    assert counted and first >= 0x8001 and second == first + 1
    assert new_run_id(AT, "basket") == "120500Z-basket-0001"


def test_only_collector_runs_name_for_the_secrets_module_is_replaced():
    assert collector.run.secrets is not secrets
    assert secrets.token_hex is REAL_TOKEN_HEX


@pytest.mark.usefixtures("random_run_ids")
def test_a_test_that_asks_gets_the_real_secrets_module():
    assert collector.run.secrets is secrets
