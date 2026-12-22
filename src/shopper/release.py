"""A release file's form, and the release the site's build uses (docs/product-names.md sections 4 and 6;
docs/product-names-plan.md Tasks 15 and 17, their calls 11, 12, 24 and 25, and Task 17's rulings R2 to R11 and R15).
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

Where the build reads (a NameSource: `keys(prefix)` and `get(key)`, None for a missing key). On Lambda the archive
(`ArchiveNames` over a `basket.archive` store); on the Mac the sync's mirror of names/ (`FolderNames`: an archive key
names/<rest> is <folder>/<rest>, a listing walked from the folder its prefix names), which holds no raw answers. No
SHA-256 is asked of the source: the build hashes the bytes a read returned, so the hash is of the bytes it parses.

Which release (`choose`). The release files under names/releases/ dated before the build's day, newest first, (date,
N) with N a whole number; a key there that is not "<id>.json" (a .DS_Store) is passed over with a log line. A day
whose site-day file is published takes the release that file names (`pinned_by`: its inputs' names_used) alone, with
no listing, and none when it names none. Each candidate in turn: its release file reads (`read_release`); the names
file it names, and the scorecard when it names one, are there and their bytes' SHA-256 is the release's; the names
file keeps its contract (`shopper.readings.read_names_file` against the build's covered registry, which skips and counts
a line failing a check, or a barcode the registry lacks, within its 1%); the scorecard is a JSON object. The first that
passes is used. The other files a release names (the raw answers among them, which the sync never fetches) are not
read: `names release put` checked them in the archive. A release with names off is used on its release file alone,
neither its names file nor its scorecard read. Each release not used is the cause "release <id> not used: <what
failed>" and an alert, "names: " and the cause; a pinned release that fails is never replaced by an earlier one, which
would change a published day. An error met in what a release's files hold (a line nested deeper than the JSON reader
goes) is its cause too, "could not be read (<error type>)". A listing or a read that fails, whatever the error (`_read`:
S3's, an OSError from the Mac's mirror, one botocore passes on as it came), leaves no release used, with the cause "the
archive's names/ could not be read (<error type>)" and the alert "names: <cause>: published names only": no earlier
release is tried, since it would show a name that the one not read may hold back. So no error in listing, reading or
parsing a release stops a morning. The causes in order, joined by "; ", are the run's cause.

The release tried first and the cause are facts of one run, never the site-day file's (R15, the owner's): the cause
goes to the run's log, each alert a warning as the build's names step ends (`shopper.build`), and, on a run that
finishes, to the site run's alerts and summary, the summary naming the release tried too. B12 freezes a published
site-day file, so a passing read error or a newer release refused would become part of the day for good. A published
day's rerun takes nothing from its file but the pin: its counts are worked out again from the pinned release, the same
with the same release and registry, so the day compares equal; a pinned release that fails now leaves no release used
and no block, and B12 then stops the run unless the day is revised.

The model's names (`extras`, R5), for each product with a reading of a release with names on: the names the word index
files, `shopper.readings.searched_names` (the English name, then the Hebrew names `hebrew_names` keeps against the
product's published names, as the scorer's row C files them); and the English name a page and a search entry show, the
reading's `en` as the model wrote it, nothing added (the owner's decision of 21 December 2026: the check reads `en`
alone), when the release is shown and the product is not held, else "". `english` gives a page's English name, or None.

The site-day file's names block (`block`, R9 and R10 as R15 changed them), written only when a release was used: with
(the covered products with a reading, held ones among them), held, shown (with less held when the release is shown,
else 0), without (the covered less with) and skipped (the names file's). Names off: with, held and shown 0, the others
null. None used, for a cause or none at all: no block. Its alerts, against the latest published site-day file before
the day: "names: products without an English name passed 1,000 (<n> today)" on the morning `without` first passes
UNREAD_LIMIT (the previous file's null, absent or at most the limit); "names: products with an English name fell from
<before> to <now>" when `with` falls, both numbers.
"""
import hashlib
import json
import logging
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Protocol

from shopper.history import Covered
from shopper.readings import SCHEMA_VERSION, BadNamesFile, Reading, read_names_file, searched_names
from shopper.wordindex import Extra

NAMES = "names/"
RELEASES = "names/releases/"
UNREAD_LIMIT = 1000     # products without an English name: the alert's limit (the plan's call 24)
NOT_PINNED = object()   # `choose`'s pinned for a day with no published site-day file
SHOWN, BRANDS = "shown", "brands"
RELEASED = (SHOWN, BRANDS)          # the roles a release names, in its lists' order
MARKS = ("prompt", "schema", "model")
LISTS = ("records", "answers", "readings")
FIELDS = {"id", "schema", "names_on", "shown", "held", "files", "fingerprints", "made_at", "base"}
FILES = {"names", "snapshot", *LISTS}
SCORECARD = "scorecard"
ID = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})\.([1-9][0-9]*)")
SHA256 = re.compile(r"[0-9a-f]{64}")


log = logging.getLogger(__name__)


class BadRelease(ValueError):
    """A release file or a release id not of its form."""


class Unread(Exception):
    """A listing or a read of names/ that failed; its text is the error's type."""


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


class NameSource(Protocol):
    """Where the build reads names/ (the module's docstring)."""

    def keys(self, prefix: str) -> list[str]: ...

    def get(self, key: str) -> bytes | None: ...


class ArchiveNames:
    """The archive's names/, through a `basket.archive` store (S3Archive or MemoryArchive)."""

    def __init__(self, store):
        self.store = store

    def keys(self, prefix: str) -> list[str]:
        return self.store._keys(prefix)

    def get(self, key: str) -> bytes | None:
        return self.store._get(key)


class FolderNames:
    """The Mac's mirror of names/ (scripts/sync.sh): an archive key names/<rest> is <folder>/<rest>."""

    def __init__(self, folder: Path):
        self.folder = folder

    def keys(self, prefix: str) -> list[str]:
        """The archive keys of the files that start with `prefix`, in order, walked from the folder the prefix names
        (its part up to the last "/"), never the whole mirror for names/releases/."""
        root = self.folder / prefix.removeprefix(NAMES).rpartition("/")[0]
        found = (NAMES + path.relative_to(self.folder).as_posix() for path in root.rglob("*") if path.is_file())
        return sorted(key for key in found if key.startswith(prefix))

    def get(self, key: str) -> bytes | None:
        path = self.folder / key.removeprefix(NAMES)
        return path.read_bytes() if path.is_file() else None


@dataclass(frozen=True)
class Release:
    """A release the build uses: its release file's key and id, its word on names and on showing them, its held
    barcodes, its readings of the covered products, its names file's lines skipped by reason, and its scorecard
    (None when it names none). Names off: no readings, nothing skipped, no scorecard."""
    key: str
    id: str
    names_on: bool
    shown: bool
    held: frozenset[str]
    readings: dict[str, Reading]
    skipped: dict[str, int]
    scorecard: dict | None


@dataclass(frozen=True)
class Names:
    """What `choose` found: the release file's key tried first, the release used, the cause, and the alerts."""
    tried: str | None
    used: Release | None
    cause: str | None
    alerts: tuple[str, ...]


NONE = Names(None, None, None, ())


def _candidates(keys: Iterable[str], day: date) -> list[str]:
    """The release files' keys dated before `day`, newest first; any other key passed over with a log line."""
    found = []
    for key in keys:
        text = key.removeprefix(RELEASES).removesuffix(".json")
        try:
            if f"{RELEASES}{text}.json" != key:
                raise BadRelease(text)
            on = parse_id(text)
        except BadRelease:
            log.info("names: %s passed over: not a release file's key, %s<id>.json", key, RELEASES)
            continue
        if on[0] < day:
            found.append((on, key))
    return [key for _, key in sorted(found, reverse=True)]


def _read(call: Callable):
    """What `call`, a listing or a read of names/, gives; Unread for any error it raises. Any, not a list of types:
    botocore passes some on as they came (its own parser's, or urllib3's when a connection breaks part-way)."""
    try:
        return call()
    except Exception as error:
        raise Unread(type(error).__name__) from error


def _fetched(source: NameSource, ref: FileRef, what: str) -> tuple[bytes | None, str | None]:
    """The bytes of the file `ref` names, or the cause: missing, or a SHA-256 not the release's."""
    body = _read(lambda: source.get(ref.key))
    if body is None:
        return None, f"{what} is missing"
    if hashlib.sha256(body).hexdigest() != ref.sha256:
        return None, f"{what}'s SHA-256 differs"
    return body, None


def _scorecard(body: bytes) -> dict | None:
    """The scorecard's JSON object, or None for anything else."""
    try:
        found = json.loads(body)
    except ValueError:
        return None
    return found if type(found) is dict else None


def _release(source: NameSource, key: str, covered: Mapping[str, Covered]) -> tuple[Release | None, str | None]:
    """The release at `key` as the build uses it, or what failed (the module's docstring)."""
    body = _read(lambda: source.get(key))
    if body is None:
        return None, "the release file is missing"
    try:
        found = read_release(body)
    except BadRelease:
        return None, "not a release file"
    held = frozenset(found.held)
    if not found.names_on:          # the release file's word alone (R11)
        return Release(key, found.id, False, found.shown, held, {}, {}, None), None
    names, cause = _fetched(source, found.files["names"], "the names file")
    if cause is not None:
        return None, cause
    try:
        read = read_names_file(names, covered)
    except BadNamesFile as error:
        return None, f"the names file breaks its contract: {error}"
    card = None
    if SCORECARD in found.files:
        card_body, cause = _fetched(source, found.files[SCORECARD], "the scorecard")
        if cause is not None:
            return None, cause
        card = _scorecard(card_body)
        if card is None:
            return None, "the scorecard is not a JSON object"
    return Release(key, found.id, True, found.shown, held, read.readings, read.skipped, card), None


def choose(source: NameSource | None, day: date, pinned, covered: Mapping[str, Covered]) -> Names:
    """The release the build of `day` uses, of the products `covered` holds (the module's docstring): `pinned` is
    NOT_PINNED, or a published day's release file key, or None when that day names none."""
    if source is None or pinned is None:
        return NONE
    tried, causes = None, []
    try:
        keys = _read(lambda: _candidates(source.keys(RELEASES), day)) if pinned is NOT_PINNED else [pinned]
        for key in keys:
            tried = tried or key
            try:
                release, cause = _release(source, key, covered)
            except Unread:
                raise
            except Exception as error:      # whatever its files hold, the morning goes on without them
                release, cause = None, f"could not be read ({type(error).__name__})"
            if release is not None:
                return Names(tried, release, "; ".join(causes) or None, tuple(f"names: {found}" for found in causes))
            causes.append(f"release {key.removeprefix(RELEASES).removesuffix('.json')} not used: {cause}")
    except Unread as error:
        unread = f"the archive's names/ could not be read ({error})"
        alerts = [f"names: {found}" for found in causes] + [f"names: {unread}: published names only"]
        return Names(tried, None, "; ".join([*causes, unread]), tuple(alerts))
    return Names(tried, None, "; ".join(causes) or None, tuple(f"names: {found}" for found in causes))


def pinned_by(published: Mapping | None):
    """`choose`'s pinned for a day whose published site-day file is `published` (None for none): NOT_PINNED, or the
    file's inputs' names_used, None when it names none."""
    return NOT_PINNED if published is None else published["inputs"].get("names_used")


def extras(names: Names, covered: Mapping[str, Covered]) -> dict[str, Extra]:
    """The word index's model names by barcode (the module's docstring, R5)."""
    used = names.used
    if used is None or not used.names_on:
        return {}
    found = {}
    for code, reading in used.readings.items():
        item = covered[code]
        found[code] = Extra(reading.en if used.shown and code not in used.held else "",
                            searched_names(reading, item.names.values()))
    return found


def english(extras: Mapping[str, Extra], code: str) -> str | None:
    """The English name a product's page shows (Task 18), or None: no reading, held, search-only or names off."""
    found = extras.get(code)
    return found.shown or None if found is not None else None


def block(names: Names, covered: Mapping[str, Covered], previous: Mapping | None) -> tuple[dict | None, list[str]]:
    """The site-day file's names block, None when no release was used, and its alerts against the previous published
    site-day file `previous` (the module's docstring, R9, R10 and R15)."""
    used = names.used
    if used is None:
        return None, []
    if not used.names_on:
        found = {"with": 0, "without": None, "held": 0, "shown": 0, "skipped": None}
    else:
        count, held = len(used.readings), len(used.held & used.readings.keys())
        found = {"with": count, "without": len(covered) - count, "held": held,
                 "shown": count - held if used.shown else 0, "skipped": dict(used.skipped)}
    before = (previous or {}).get("names") or {}
    alerts = []
    if found["without"] is not None and found["without"] > UNREAD_LIMIT >= (before.get("without") or 0):
        alerts.append(f"names: products without an English name passed {UNREAD_LIMIT:,} ({found['without']:,} today)")
    if found["with"] is not None and before.get("with") is not None and found["with"] < before["with"]:
        alerts.append(f"names: products with an English name fell from {before['with']:,} to {found['with']:,}")
    return found, alerts
