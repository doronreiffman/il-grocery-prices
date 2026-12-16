"""A release file's form (docs/product-names.md section 4; docs/product-names-plan.md Task 15 and its calls 11 and 12).
The site's build reads release files on Lambda, whose package holds src/ alone, and the Mac's `names release` commands
(`names.release`) write them: so the form lives here, one reader for both, and nothing under src/ imports the offline
package `names` (tests/test_dependencies.py).

A release id is "YYYY-MM-DD.N", the Israel date of the upload and a number from 1, compared as (date, N), N as a whole
number (`parse_id`); `newest` takes the latest of a list.

The release file (`release_body`): one JSON object, keys sorted, every letter as itself, indented one space, ending in
a line break: "id"; "schema", the names file's (`shopper.readings.SCHEMA_VERSION`); "names_on"; "shown"; "held", the
barcodes held back, sorted, none twice; "files", each a {"key", "sha256"}: "names", "snapshot", and the lists
"records", "answers" and "readings", the shown run's file first and the brands run's second, and "scorecard" only when
one is named; "fingerprints" by role ("shown" and "brands", each the run record's prompt, schema and model); "made_at",
an ISO time with its offset; and "base", the id of the release the file was made over, or null. `read_release` reads
it back and refuses any other form (BadRelease), the bytes included.
"""
import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import date, datetime

from shopper.readings import SCHEMA_VERSION

RELEASES = "names/releases/"
SHOWN, BRANDS = "shown", "brands"
RELEASED = (SHOWN, BRANDS)          # the roles a release names, in its lists' order
MARKS = ("prompt", "schema", "model")
LISTS = ("records", "answers", "readings")
FIELDS = {"id", "schema", "names_on", "shown", "held", "files", "fingerprints", "made_at", "base"}
FILES = {"names", "snapshot", *LISTS}
SCORECARD = "scorecard"
ID = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})\.([1-9][0-9]*)")
SHA256 = re.compile(r"[0-9a-f]{64}")


class BadRelease(ValueError):
    """A release file or a release id not of its form."""


@dataclass(frozen=True)
class FileRef:
    key: str
    sha256: str


@dataclass(frozen=True)
class ReleaseFile:
    """A release file (the module's docstring): `files` by name, a FileRef or, for records, answers and readings, a list
    of two, the shown run's first; `fingerprints` by role."""
    id: str
    schema: int
    names_on: bool
    shown: bool
    held: tuple[str, ...]
    files: dict[str, FileRef | list[FileRef]]
    fingerprints: dict[str, dict[str, str]]
    made_at: str
    base: str | None = None


def parse_id(text: str) -> tuple[date, int]:
    """A release id's date and N; BadRelease for text not of the form YYYY-MM-DD.N."""
    found = ID.fullmatch(text) if isinstance(text, str) else None
    try:
        if found is None:
            raise ValueError
        return date.fromisoformat(found[1]), int(found[2])
    except ValueError:
        raise BadRelease(f"{text!r}: not a release id, YYYY-MM-DD.N") from None


def newest(ids: Iterable[str]) -> str | None:
    """The latest of `ids`, compared as (date, N); None for none."""
    return max(ids, key=parse_id, default=None)


def release_body(release: ReleaseFile) -> bytes:
    """The release file's bytes (the module's docstring)."""
    files = {name: [asdict(ref) for ref in found] if isinstance(found, list) else asdict(found)
             for name, found in release.files.items()}
    record = {"id": release.id, "schema": release.schema, "names_on": release.names_on, "shown": release.shown,
              "held": sorted(set(release.held)), "files": files, "fingerprints": release.fingerprints,
              "made_at": release.made_at, "base": release.base}
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")


def _fileref(value) -> FileRef:
    if type(value) is not dict or set(value) != {"key", "sha256"} or type(value["key"]) is not str:
        raise ValueError
    if type(value["sha256"]) is not str or not SHA256.fullmatch(value["sha256"]):
        raise ValueError
    return FileRef(value["key"], value["sha256"])


def _files(value) -> dict[str, FileRef | list[FileRef]]:
    if type(value) is not dict or set(value) - {SCORECARD} != FILES:
        raise ValueError
    found = {}
    for name, entry in value.items():
        if name in LISTS:
            if type(entry) is not list or len(entry) != len(RELEASED):
                raise ValueError
            found[name] = [_fileref(item) for item in entry]
        else:
            found[name] = _fileref(entry)
    return found


def _fingerprints(value) -> dict[str, dict[str, str]]:
    if type(value) is not dict or set(value) != set(RELEASED):
        raise ValueError
    for marks in value.values():
        if type(marks) is not dict or set(marks) != set(MARKS) or not all(type(mark) is str for mark in marks.values()):
            raise ValueError
    return value


def read_release(body: bytes) -> ReleaseFile:
    """A release file as `release_body` writes it; BadRelease for any other form, its bytes included."""
    try:
        record = json.loads(body)
        if type(record) is not dict or set(record) != FIELDS:
            raise ValueError
        parse_id(record["id"])
        if record["base"] is not None:
            parse_id(record["base"])
        if type(record["schema"]) is not int or record["schema"] != SCHEMA_VERSION:
            raise ValueError
        if type(record["names_on"]) is not bool or type(record["shown"]) is not bool:
            raise ValueError
        if type(record["held"]) is not list or not all(type(code) is str for code in record["held"]):
            raise ValueError
        if datetime.fromisoformat(record["made_at"]).utcoffset() is None:
            raise ValueError
        release = ReleaseFile(id=record["id"], schema=record["schema"], names_on=record["names_on"],
                              shown=record["shown"], held=tuple(record["held"]), files=_files(record["files"]),
                              fingerprints=_fingerprints(record["fingerprints"]), made_at=record["made_at"],
                              base=record["base"])
    except (ValueError, TypeError):      # not JSON or UTF-8, a field missing, more or of another kind
        raise BadRelease("not a release file: one JSON object of id, schema, names_on, shown, held, files, "
                         "fingerprints, made_at and base, each of its form (shopper.release's docstring)") from None
    if release_body(release) != body:
        raise BadRelease("not a release file as written: keys sorted, indented one space, held sorted and none twice, "
                         "one line break at the end")
    return release
