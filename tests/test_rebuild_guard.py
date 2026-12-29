"""Whether a day may be fetched again (`rebuild.guard`; docs/rebuild-past-days.md, "What it must never do", 4 and 7):
only for a backfill, only a day that is over by Israel's date, and only with 3 GB free on the disk."""
from datetime import date, datetime, timezone

import pytest

from rebuild.guard import NEEDED, Refused, may_run, room

# Half past midnight on 3 December in Israel, and still 2 December by UTC.
NOW = datetime(2026, 12, 2, 22, 30, tzinfo=timezone.utc)


def test_only_a_backfill_of_a_past_day_may_run():
    assert may_run("backfill", date(2026, 12, 2), NOW) is None
    for day in (date(2026, 12, 3), date(2026, 12, 4)):
        with pytest.raises(Refused, match=f"^{day} is not over: .* 2026-12-03 in Israel; nothing fetched$"):
            may_run("backfill", day, NOW)
    # "DagRunType.BACKFILL" is what the command gets when the job file leaves out `.value`.
    for kind, named in (("scheduled", "scheduled"), ("manual", "manual"), ("DagRunType.BACKFILL", "DagRunType.BACKFILL"),
                        ("", "of no kind")):
        with pytest.raises(Refused) as why:
            may_run(kind, date(2026, 12, 1), NOW)
        assert str(why.value) == f"this run is {named}, not a backfill: nobody asked for 2026-12-01; nothing fetched"


def test_under_3_gb_free_nothing_is_fetched():
    assert NEEDED == 3_000_000_000
    assert room(3_000_000_000) is None
    with pytest.raises(Refused) as why:
        room(2_999_999_999)
    assert str(why.value) == "the disk has 2,999 MB free and a day needs 3,000; nothing fetched"
