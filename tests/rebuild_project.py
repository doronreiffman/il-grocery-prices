"""A small project in a temporary folder, for the tests of `rebuild` (docs/rebuild-past-days.md): the golden's synthetic
files (shopper_golden) of 1 to 3 January 2026 as the archive holds them, day 1 with every chain's store list, and the
items tables a test puts there; a stand-in for the command that copies from the archive, so nothing here asks AWS
anything; and, where a test reads a day, a git repository of its own holding a copy of src/. Git and the extraction are
the real ones, started by `commands.run`."""
import os
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from fnmatch import fnmatchcase
from pathlib import Path

import shopper_golden as golden
from rebuild import commands
from rebuild.__main__ import main

REPO = Path(__file__).resolve().parent.parent
DAY1, DAY2, DAY3 = (golden.day_of(n) for n in (1, 2, 3))
NOW = datetime(2026, 1, 3, 7, 0, tzinfo=timezone.utc)   # nine in the morning of day 3 in Israel: days 1 and 2 are over
FREE = 3_000_000_000                                    # bytes, what a day needs
FULL = ("PriceFull*", "pricefull*", "PromoFull*", "promofull*")


def tree(folder: Path) -> dict[str, tuple[bytes | None, int]]:
    """Every path under `folder`, itself included: a file's bytes (None for a folder) and when it was last changed."""
    return {str(path.relative_to(folder)): (path.read_bytes() if path.is_file() else None, path.stat().st_mtime_ns)
            for path in (folder, *folder.rglob("*"))}


def fill(folder: Path) -> Path:
    """The folder with a file in it and one a folder down."""
    (folder / "deeper").mkdir(parents=True)
    (folder / "a.txt").write_text("not this tool's\n")
    (folder / "deeper" / "b.txt").write_text("nor this\n")
    return folder


class Project:
    """The project at `root`, its archive beside it (the raw files in `archive`, the items tables in `items`, none at
    first), and every command asked for, in order (`calls`), with the settings each was given (`settings`)."""

    def __init__(self, folder: Path, source: bool = False):
        self.root, self.archive, self.items = folder / "project", folder / "archive", folder / "items"
        self.calls, self.settings = [], []
        self.home = self.root / "data" / "rebuild"
        self.root.mkdir()
        for n in (1, 2, 3):
            golden.write_day(self.archive, n)
        if source:   # static/, the pages' files, is not read by the extraction
            shutil.copytree(REPO / "src", self.root / "src", ignore=shutil.ignore_patterns("__pycache__", "static"))
            shutil.copy(REPO / ".gitignore", self.root)
            self.git("init", "-q")
            self.commit()

    def git(self, *words: str) -> None:
        """Git in this repository alone: no setting or hook of this computer's, nor of a git command around the tests."""
        env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *words], cwd=self.root,
                       env=env | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}, check=True)

    def commit(self) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a commit")

    def run(self, root: Path, args: Sequence[str], cwd: Path | None = None, env: Mapping[str, str] = {}) -> str:
        """`commands.run`, but for the sync, which copies from the archive's folder."""
        assert root == self.root
        self.calls.append(list(args))
        self.settings.append(dict(env))
        if args[0] != "sh":
            return commands.run(root, args, cwd, env)
        if list(args) == ["sh", "scripts/sync.sh", "--items"]:
            if self.items.exists():
                shutil.copytree(self.items, self.home / "stored" / "tables" / "items", dirs_exist_ok=True)
            return ""
        assert list(args[:3]) == ["sh", "scripts/sync.sh", "--raw"]
        self.sync(*args[3:])
        return ""

    def sync(self, day: str, *earlier: str) -> None:
        """What `sh scripts/sync.sh --raw` copies: the day's full files and store lists of every chain, then an earlier
        day's store lists, until the last day's folder looked at holds one."""
        for slug in golden.STORES:
            self._copy(slug, day, (*FULL, "Stores*"))
            at = day
            for listed in earlier:
                if any(self.raw(slug, at).glob("Stores*")):
                    break
                self._copy(slug, listed, ("Stores*",))
                at = listed

    def _copy(self, slug: str, day: str, patterns: Sequence[str]) -> None:
        for path in sorted((self.archive / f"chain={slug}" / f"date={day}").glob("*")):
            if any(fnmatchcase(path.name, pattern) for pattern in patterns):
                self.raw(slug, day).mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, self.raw(slug, day))

    def step(self, *argv: str, **given) -> int:
        """One step as Airflow starts it, on day 3 with room on the disk; its exit code."""
        return main(list(argv), **{"root": self.root, "run": self.run, "now": NOW, "free": FREE} | given)

    def fetch(self, day: date, **given) -> int:
        return self.step("fetch", "--day", str(day), "--run-type", "backfill", **given)

    def read(self, slug: str, day: date, **given) -> int:
        return self.step("read", "--day", str(day), "--chain", slug, **given)

    def clear(self, day: date) -> int:
        return self.step("clear", "--day", str(day))

    def raw(self, slug: str, day: date | str) -> Path:
        return self.home / "raw" / f"chain={slug}" / f"date={day}"

    def table(self, kind: str, slug: str, day: date) -> Path:
        return self.home / "tables" / kind / f"chain={slug}" / f"date={day}"

    def spill(self, slug: str, day: date) -> Path:
        """Where the chain's extraction puts what does not fit in memory."""
        return self.home / "tmp" / f"chain={slug}" / f"date={day}"

    def note(self, day: date, name: str = "fetched") -> Path:
        return self.home / "notes" / f"date={day}" / f"{name}.json"

    def earlier_reading(self, slug: str, day: date) -> None:
        """Tables and a note of the chain's day, as an earlier read would have left them."""
        for kind, names in (("prices", ("prices",)), ("promotions", ("promotions", "texts")), ("items", ("items",))):
            folder = self.table(kind, slug, day)
            folder.mkdir(parents=True)
            for name in (*(f"{name}.parquet" for name in names), "report.json"):
                (folder / name).write_text(f"{kind} {name} of an earlier read\n")
        note = self.note(day, f"read-{slug}")
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text('{"src": "of an earlier read"}')

    def reading(self, slug: str, day: date) -> dict:
        """The chain's three tables' folders and its note of the day, byte for byte with their times."""
        note = self.note(day, f"read-{slug}")
        return {"note": (note.read_bytes(), note.stat().st_mtime_ns) if note.exists() else None,
                **{kind: tree(self.table(kind, slug, day)) for kind in ("prices", "promotions", "items")
                   if self.table(kind, slug, day).exists()}}
