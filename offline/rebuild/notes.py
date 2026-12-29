"""What a step writes down for the next ones, and the one way anything is deleted (docs/rebuild-past-days.md, "The
steps", and "What it must never do", 3). `home` is always <the project>/data/rebuild."""
import json
import os
import shutil
from datetime import date
from pathlib import Path

from rebuild.guard import Refused

KINDS = ("PriceFull", "PromoFull")   # the files a day is read from, as collector.names names them


def day_folder(home: Path, day: date) -> Path:
    """The day's notes: `fetched.json`, and `read-<chain>.json` for each chain read."""
    return home / "notes" / f"date={day.isoformat()}"


def write_whole(path: Path, words: str) -> None:
    """Write the file whole or not at all: a write cut off half way leaves the file that was there."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(words)
    os.replace(part, path)


def write(path: Path, body: dict) -> None:
    """Write the note, whole or not at all."""
    write_whole(path, json.dumps(body, sort_keys=True, indent=1))


def read(path: Path) -> dict | None:
    """The note; None when there is none. ValueError, naming it, for one that is empty or cut off."""
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text())
    except ValueError as why:
        raise ValueError(f"{path} is not a whole note: {why}") from why


def inside(home: Path, path: Path) -> None:
    """Refused unless `path`, with links followed, is under `home`."""
    if home.resolve() not in path.resolve().parents:
        raise Refused(f"{path} leads out of {home}: not deleted")


def remove(home: Path, path: Path) -> None:
    """Delete a file, or a folder with all that is in it, when it is there; Refused unless it is `inside` home. Every
    delete of this package is this one (tests/test_rebuild_cli.py)."""
    inside(home, path)
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
