"""Whether a day may be fetched again (docs/rebuild-past-days.md, "What it must never do", 4 and 7). The standard library
alone, so Airflow's own Python can run it in a test."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

ISRAEL = ZoneInfo("Asia/Jerusalem")
NEEDED = 3_000_000_000   # bytes free on the disk


class Refused(Exception):
    """A step that will not go on; its text is the one line printed."""


def may_run(run_type: str, day: date, now: datetime) -> None:
    """Refused unless the run is a backfill, the one kind somebody asks for by its days, and `day` is over in Israel at
    `now`. A job switched on by mistake gets a run for the present day at once, of the kind `scheduled`. ValueError for
    a `now` with no time zone, which would be read as this machine's: Asia/Jerusalem on the Mac, UTC in CI."""
    if now.utcoffset() is None:
        raise ValueError("now must carry a time zone")
    if run_type != "backfill":
        raise Refused(f"this run is {run_type or 'of no kind'}, not a backfill: nobody asked for {day}; nothing fetched")
    today = now.astimezone(ISRAEL).date()
    if day >= today:
        raise Refused(f"{day} is not over: today is {today} in Israel; nothing fetched")


def room(free: int) -> None:
    """Refused when the disk has fewer than NEEDED bytes free."""
    if free < NEEDED:
        raise Refused(f"the disk has {free // 10**6:,} MB free and a day needs {NEEDED // 10**6:,}; nothing fetched")
