"""`fetch`: a past day's files copied from the archive into data/rebuild/raw/, and what was found written down
(docs/rebuild-past-days.md, "The steps")."""
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from pathlib import Path

from basket.archive import STORE_LIST_LOOKBACK_DAYS
from basket.chains import SLUGS
from basket.stores import day_store_list
from collector.names import parse_file_name
from collector.store import published_name
from rebuild import commands
from rebuild.guard import Refused, may_run, room
from rebuild.notes import KINDS, day_folder, read, write

# What the AWS tool names a file while it copies it (s3transfer's get_temp_filename): the file's name, a dot and 8 hex
# digits. A copy that is killed leaves it.
_HALF_COPIED = re.compile(r"(?P<name>.+)\.[0-9a-fA-F]{8}")


def _held(raw: Path, slug: str, day: date) -> list[Path]:
    """Everything in the chain's folder of the day, by name."""
    folder = raw / f"chain={slug}" / f"date={day.isoformat()}"
    return sorted(folder.iterdir()) if folder.is_dir() else []


def _full(stored: str, day: date) -> bool:
    """Whether a stored name is a full price or promotion file's of the day, a conflict copy's included."""
    name = parse_file_name(published_name(stored))
    return name is not None and name.kind in KINDS and name.day == day


def files(raw: Path, slug: str, day: date) -> list[Path]:
    """The chain's full price and promotion files of the day, conflict copies included, by name."""
    return [path for path in _held(raw, slug, day) if _full(path.name, day)]


def half_copied(raw: Path, slug: str, day: date) -> list[Path]:
    """What killed copies of such files left, by name. Nothing reads or counts them."""
    return [path for path in _held(raw, slug, day)
            if (left := _HALF_COPIED.fullmatch(path.name)) and _full(left["name"], day)]


def found(raw: Path, slug: str, day: date) -> dict:
    """How many files of each kind the chain has of the day, and the day its store list is from: the latest on or before
    the day, None when that is before the days the morning's code looks through (basket.archive)."""
    kinds = [parse_file_name(published_name(path.name)).kind for path in files(raw, slug, day)]
    latest = day_store_list(raw, slug, day)
    known = latest is not None and latest[1] > day - timedelta(days=STORE_LIST_LOOKBACK_DAYS)
    return {**{kind: kinds.count(kind) for kind in KINDS}, "store_list": latest[1].isoformat() if known else None}


def words(chain: Mapping) -> str:
    """What `found` gave, as it is printed."""
    return (f"price files {chain['PriceFull']:,}, promotion files {chain['PromoFull']:,}, "
            f"store list {chain['store_list'] or 'none'}")


def _asked_for(note: Path) -> bool:
    """Whether the day is written down. A note that cannot be read is none, so a day is repaired by fetching it again."""
    try:
        return read(note) is not None
    except ValueError:
        return False


def fetch(root: Path, home: Path, day: date, run_type: str, now: datetime, free: int, run=commands.run) -> dict:
    """Copy the day's files and write `fetched.json`; each chain's `found`. The day is written down before the copy, with
    no chains, so one whose fetch fails is known as begun. Refused as `rebuild.guard` says, when the copy fails, and when
    no chain has a file of the day."""
    may_run(run_type, day, now)
    note = day_folder(home, day) / "fetched.json"
    if not _asked_for(note):
        write(note, {"day": day.isoformat(), "chains": None})
    room(free)
    days = [day - timedelta(days=back) for back in range(STORE_LIST_LOOKBACK_DAYS)]   # the day, then the 59 before it
    run(root, ["sh", "scripts/sync.sh", "--raw", *(listed.isoformat() for listed in days)])
    chains = {slug: found(home / "raw", slug, day) for slug in SLUGS}
    write(note, {"day": day.isoformat(), "chains": chains})
    if not any(chain[kind] for chain in chains.values() for kind in KINDS):
        raise Refused(f"the archive has no full price or promotion file of {day} at any chain")
    return chains
