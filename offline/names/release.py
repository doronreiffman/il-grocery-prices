"""Releases (docs/product-names.md section 4; docs/product-names-plan.md Task 15 and its calls 11, 12, 13 and 32): a
run's files put once in the archive, the brands held back for review, and the release file, put last, that names every
file the site's build may read.

A run read for a release (`run_of`). Its record must give the role asked for ("shown", the reader whose names the site
shows, or "brands", the second brand reader; never "compare", the role of tuning and comparison runs), end "sent", and
every line of its readings file must carry that role and the record's fingerprints (its prompt, schema and model); the
prompt and the schema must be the frozen ones (`names.prompt.FROZEN_PROMPT_SHA256` and FROZEN_SCHEMA_SHA256), so a
run made before a later change of the prompt is refused. Those refusals are `sent_run`'s, which a check run is read
through too, held to its own freeze (`names.check.check_of`). The readings are read as the scorer reads them
(`names.score.run_readings`): a line failing `from_answer` or `text_problems` is left out and counted. `held`, `make`
and `merge` read their runs through it.

The held list (`held`). A product is held when both runs read it, both name a brand and the two brands differ, each
judged after normalising (`shopper.search.normalize`): a brand that normalises to nothing names none. `make_release`
adds the names a check of the two runs holds back (`names.check.held_back`) and the previous release's list. Every
release is made with a check, so its caller must say what the check holds, and `names release make` requires one, shown
or search-only. That covers the names `merge_into` carries over, which this release's check does not read: one in doubt
was passed by the check of the release it came with, or is in the held list carried over, unless unheld by hand. The
release file does not name the check run: its held list is all the site needs of it. The owner holds more by hand
(`held_by_hand`, the commands' `--hold`): each barcode must have a reading in the names file the release names, since a
mistyped one would hold nothing.

The complete names file (`merge_into`, call 13). A shown run's folder gains names.jsonl, the previous release's names
with this run's readings over them (`merged`), and snapshot.jsonl.gz, a copy of the snapshot the run read, refused
unless its SHA-256 is the record's. The names file's registry day is the newest day of that snapshot's value lines;
a removal's day, the day the owner made it (`names.inputs.Removal`), is not a registry day and is not counted. The
previous release's names file is read whole by `previous_names`: its local copy under
--data at the release's key, refused unless its SHA-256 is the release's, then every line through `read_names_file`
with no registry to filter it, any line failing a check refusing it. When the previous release's shown fingerprints
are not this run's, the merge starts from no previous release, so no release mixes two prompts' readings (design,
section 2). `merge_into` holds the run folder's lock (`names.batch._lock`) and writes each file whole
(`names.inputs.write_whole`).

What the released runs have read (`last_readings`, q90), for a batch of the products left. The names in use come from
the runs of the releases under --data's names/releases/, back to the last one of another prompt, schema or model, after
which a run read every product again (`previous_names` gives a merge nothing of another prompt's). So their readings
files of the role, each once, the oldest release's first, are the last readings. A run no release names is not among
them, since no name it gave is in use. A release that names a names file an earlier one named goes back to that file's
names, or on to them again, so the runs counted then are the last readings, whatever came between. Each file is the
very one its release names, by SHA-256; and a release made over one that is not under --data is refused, since that
one's runs would be paid for again.

A run's files (`put_run`), under names/runs/<Israel day>/<run id>/ (`run_prefix`, the day and the id the record
gives). Put by name, never by the folder's listing: record.json, answers.jsonl.gz and readings.jsonl, and for a shown
run names.jsonl and snapshot.jsonl.gz too (a shown run without them is refused: merge first); requests.jsonl,
batches.json, the lock and any .tmp stay on the Mac. A run is put only when its record says "sent", never a tuning run
(its arguments' products "tuning": tuning runs stay on the Mac), and only while this process holds the run folder's
lock. Put once, file by file: each local file is first compared with any copy at its exact key in the archive (its
stored SHA-256); the same body counts as put, another stops the command with nothing put; then the rest are put, each
through `put_record`, write-once under the ten-year governance Object Lock, with its content type (CONTENT_TYPES). So a
put stopped part-way is taken up again by the same command.

A release id (`release_id`, call 12) is the Israel date of an aware time and N, the number of stored releases of that
date plus one: "YYYY-MM-DD.N", compared as (date, N), N as a whole number. ValueError (NotLater) when that id is not
later than every stored one: a stored release of a later date, or the count meeting a stored id.

The release file's form (`release_body`, `read_release`, `parse_id`, `newest` and their names) is `shopper.release`'s,
imported here: the site's build reads release files on Lambda, whose package holds src/ alone.

`put_release` puts a release file last and once: every file it names must be in the archive at that exact key with that
SHA-256 (the store's `_sha256`, which S3 answers from the checksum stored at the put), or it is refused with nothing
put. `changed` gives a new release over the same files (design, section 4: a longer or shorter held list, or names off):
it may add a file, never replace one. It never changes `shown`: a release file does not name its check, so a shown
release comes from `names release make --shown` alone, which reads the check. A change over a shown release stays shown,
and one over a search-only release stays search-only.
"""
import csv
import hashlib
import io
import json
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from names.batch import (ANSWERS, CHECK, NAMING, READINGS, RECORD, ROLES, LastReading, Question, _lock,
                         read_readings)
from names.inputs import read_snapshot, write_whole
from names.score import run_readings
from shopper.readings import SCHEMA_VERSION, BadNamesFile, NamesFile, Reading, names_file, read_names_file
from shopper.release import (BRANDS, LISTS, MARKS, RELEASED, RELEASES, SCORECARD, SHOWN, BadRelease, FileRef,
                             ReleaseFile, newest, parse_id, read_release, release_body)
from shopper.search import normalize

RUNS = "names/runs/"
DRAFTS = Path("names") / "drafts"
NAMES, SNAPSHOT = "names.jsonl", "snapshot.jsonl.gz"
SENT, TUNING = "sent", "tuning"
RUN_FILES = (ANSWERS, READINGS, RECORD)
SHOWN_FILES = (NAMES, SNAPSHOT)     # a shown run's, written by `merge_into`
CONTENT_TYPES = {".json": "application/json", ".jsonl": "application/x-ndjson", ".gz": "application/gzip"}
DECISIONS = {"show": True, "hold": False, "": False}     # --unhold's decisions: unheld or not
HEADER = ["barcode", "decision"]
ISRAEL = ZoneInfo("Asia/Jerusalem")


class ReleaseRefused(Exception):
    """A release step refused; nothing was written or put."""


class NotLater(ValueError):
    """A release id not later than every stored one."""


class FileReplaced(ValueError):
    """A changed release that would replace a file, or leave one out."""


@dataclass(frozen=True)
class Run:
    """A run read by `run_of`: its folder, its record, its readings by barcode, the count of lines left out for
    failing a check, and its fingerprints (the record's prompt, schema and model)."""
    folder: Path
    record: Mapping
    readings: dict[str, Reading]
    failing: int
    marks: dict[str, str]


class _Every:
    """A registry that holds every barcode: a release's names file is read whole, filtered by no registry."""

    def __contains__(self, barcode) -> bool:
        return True


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _record(run_dir: Path) -> dict:
    return json.loads((run_dir / RECORD).read_text(encoding="utf-8"))


def run_prefix(day: date, run_id: str) -> str:
    """A run's prefix in the archive: names/runs/<day>/<run id>/."""
    return f"{RUNS}{day.isoformat()}/{run_id}/"


def _israel_day(made: str) -> date:
    when = datetime.fromisoformat(made)
    if when.utcoffset() is None:
        raise ValueError(f"{made}: a run's time must carry a time zone")
    return when.astimezone(ISRAEL).date()


def _marks(record: Mapping) -> dict[str, str]:
    """A run's fingerprints as its record keeps them."""
    return {"prompt": record["sha256"]["prompt"], "schema": record["sha256"]["schema"], "model": record["model"]}


def sent_run(run_dir: Path, role: str, question: Question = NAMING) -> tuple[dict, bytes, dict[str, str]]:
    """The record, the readings file and the fingerprints of the run in `run_dir`, a whole run of `role` whose
    `question` is as frozen (the module's docstring); ReleaseRefused for one that is not."""
    record = _record(run_dir)
    if record["role"] != role:
        raise ReleaseRefused(f"{run_dir}: a run of role {record['role']}, not {role}: a release is made of a shown "
                             "run, a brands run and a check of the two, never of a comparison run; nothing was written")
    if record["ended"] != SENT:
        raise ReleaseRefused(f"{run_dir}: the run ended {record['ended']!r}, not {SENT!r}; nothing was written")
    body = (run_dir / READINGS).read_bytes()
    marks = _marks(record)
    for number, line in enumerate(read_readings(body, (*ROLES, CHECK)), start=1):
        if line.role != role:
            raise ReleaseRefused(f"{run_dir}: readings line {number} is of role {line.role}, not the record's {role}; "
                                 "nothing was written")
        if {name: line.fingerprints[name] for name in MARKS} != marks:
            raise ReleaseRefused(f"{run_dir}: readings line {number}'s fingerprints are not the record's; nothing was "
                                 "written")
    off = [name for name, frozen in question.frozen.items() if marks[name] != frozen]
    if off:
        raise ReleaseRefused(f"{run_dir}: the run's {' and '.join(off)} fingerprint is not the frozen one: a run made "
                             "before the prompt changed is no release's; nothing was written")
    return record, body, marks


def run_of(run_dir: Path, role: str) -> Run:
    """The run in `run_dir`, read for a release as a run of `role`, "shown" or "brands" (the module's docstring);
    ReleaseRefused for one that is not."""
    record, body, marks = sent_run(run_dir, role)
    readings, failing = run_readings(body)
    return Run(run_dir, record, readings, failing, marks)


def named(run) -> dict[str, str]:
    """What names a run and the readings it holds: its id and its readings file's SHA-256; `run` anything with a folder
    and a record."""
    return {"run": run.record["run"], "readings_sha256": _sha256((run.folder / READINGS).read_bytes())}


def held(opus: Mapping[str, Reading], sonnet: Mapping[str, Reading]) -> list[str]:
    """The barcodes both runs read whose brands both name one and differ, after normalising; sorted."""
    found = []
    for code in sorted(opus.keys() & sonnet.keys()):
        first, second = normalize(opus[code].brand), normalize(sonnet[code].brand)
        if first and second and first != second:
            found.append(code)
    return found


def merged(previous: NamesFile | None, readings: Mapping[str, Reading], day: date) -> bytes:
    """A complete names file: the previous release's readings, this run's over them, made from the registry of
    `day`."""
    combined = dict(previous.readings) if previous is not None else {}
    combined.update(readings)
    return names_file(combined.values(), day)


def _newest_day(snapshot: bytes) -> date:
    """The registry day of a snapshot file: the newest day of its value lines. A removal's day is the day the owner
    made it (`names.inputs.Removal`), not a day a registry was read, so it is not counted."""
    found = read_snapshot(snapshot)
    return max(value.day for values in found.seen.values() for value in values)


def previous_names(data: Path, release: ReleaseFile | None, marks: Mapping[str, str]) -> NamesFile | None:
    """The names file of the `release` a merge starts from, read whole (the module's docstring); None with no release,
    or when its shown fingerprints are not `marks`, the run's. ReleaseRefused for a copy whose SHA-256 is not the
    release's, or a file that breaks the names file's contract or holds a line failing a check."""
    if release is None or release.fingerprints[SHOWN] != dict(marks):
        return None
    ref = release.files["names"]
    body = (data / ref.key).read_bytes()
    if _sha256(body) != ref.sha256:
        raise ReleaseRefused(f"{data / ref.key}: its SHA-256 is not release {release.id}'s; nothing was written")
    try:
        found = read_names_file(body, _Every())
    except BadNamesFile as error:
        raise ReleaseRefused(f"{data / ref.key}: {error}; nothing was written") from None
    failing = found.skipped["fails a check"]
    if failing:
        raise ReleaseRefused(f"{data / ref.key}: {failing} lines fail a check, and a release's names file is read "
                             "whole; nothing was written")
    return found


def merge_into(run_dir: Path, previous: NamesFile | None, snapshot: Path) -> None:
    """A shown run's folder gains names.jsonl, `merged` over `previous` (from `previous_names`) and the run's readings,
    and snapshot.jsonl.gz, a copy of `snapshot`, under the run's lock (the module's docstring). The names file's
    registry day is the newest day of the snapshot's value lines, never a removal's (`_newest_day`). ReleaseRefused for
    a run not shown or not sent, or a snapshot whose SHA-256 is not the record's."""
    with _lock(run_dir):
        run = run_of(run_dir, SHOWN)
        body = snapshot.read_bytes()
        if _sha256(body) != run.record["sha256"]["snapshot"]:
            raise ReleaseRefused(f"{snapshot}: its SHA-256 is not the snapshot run {run_dir.name} read (grown or "
                                 "removed from since); nothing was written")
        write_whole(run_dir / SNAPSHOT, body)
        write_whole(run_dir / NAMES, merged(previous, run.readings, _newest_day(body)))


def _needs(folder: Path, names: Iterable[str]) -> None:
    """ReleaseRefused naming the files of `names` missing from the run's folder."""
    missing = [name for name in names if not (folder / name).is_file()]
    if missing:
        merge = (" (a shown run's come from `names release merge`: merge first)" if set(missing) & set(SHOWN_FILES)
                 else "")
        raise ReleaseRefused(f"{folder}: no {', '.join(missing)}{merge}; nothing was written or put")


def put_run(store, run_dir: Path, now: datetime) -> dict[str, FileRef]:
    """The run's files put once in the archive, each under the lock (the module's docstring); each file's key and
    SHA-256 by name. ReleaseRefused, nothing put, for a run not sent, a tuning run, a file missing, or a file whose
    stored copy is another body."""
    with _lock(run_dir):
        record = _record(run_dir)
        if record["ended"] != SENT:
            raise ReleaseRefused(f"{run_dir}: the run ended {record['ended']!r}, not {SENT!r}; nothing was put")
        if record["arguments"].get("products") == TUNING:
            raise ReleaseRefused(f"{run_dir}: a tuning run, which stays on the Mac; nothing was put")
        names = RUN_FILES + (SHOWN_FILES if record["role"] == SHOWN else ())
        _needs(run_dir, names)
        prefix = run_prefix(_israel_day(record["made"]), record["run"])
        bodies = {name: (run_dir / name).read_bytes() for name in names}
        refs = {name: FileRef(prefix + name, _sha256(body)) for name, body in bodies.items()}
        stored = set(store._keys(prefix))
        pending = []
        for name, ref in refs.items():
            if ref.key not in stored:
                pending.append(name)
            elif store._sha256(ref.key) != ref.sha256:
                raise ReleaseRefused(f"{ref.key}: the archive holds another body than {run_dir / name}; nothing was "
                                     "put")
        for name in pending:
            store.put_record(refs[name].key, bodies[name], now, CONTENT_TYPES[Path(name).suffix])
        return refs


def release_id(now: datetime, stored: Iterable[str]) -> str:
    """The id a release made or put at `now` gets (the module's docstring); ValueError for a time with no zone, NotLater
    for an id not later than every stored one."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("a release's time must carry a time zone")
    day = now.astimezone(ISRAEL).date()
    ids = [parse_id(text) for text in stored]
    issued = (day, 1 + sum(1 for on, _ in ids if on == day))
    later = sorted(f"{on.isoformat()}.{number}" for on, number in ids if (on, number) >= issued)
    if later:
        raise NotLater(f"{day.isoformat()}.{issued[1]} is not later than every stored release ({', '.join(later)} "
                       "stored); nothing was written or put")
    return f"{day.isoformat()}.{issued[1]}"


def _refs(files: Mapping[str, FileRef | list[FileRef]]) -> list[FileRef]:
    return [ref for found in files.values() for ref in (found if isinstance(found, list) else [found])]


def put_release(store, release: ReleaseFile, now: datetime) -> str:
    """The release file put last and once, under the lock, at names/releases/<id>.json, once every file it names is in
    the archive with its SHA-256; ReleaseRefused, nothing put, when one is missing or another body."""
    refs = _refs(release.files)
    missing = [ref.key for ref in refs if ref.key not in store._keys(ref.key)]
    if missing:
        card = {ref.key for name, ref in release.files.items() if name == SCORECARD}
        first = [*(["the runs first (names release put-run)"] if set(missing) - card else []),
                 *(["the scorecard first (names scorecard put)"] if card & set(missing) else [])]
        raise ReleaseRefused(f"the archive holds no {', '.join(missing)}: put {' and '.join(first)}; nothing was put")
    changed_files = [ref.key for ref in refs if store._sha256(ref.key) != ref.sha256]
    if changed_files:
        raise ReleaseRefused(f"the archive holds another body at {', '.join(changed_files)} than the release names; "
                             "nothing was put")
    key = f"{RELEASES}{release.id}.json"
    store.put_record(key, release_body(release), now)
    return key


def stored_ids(store) -> list[str]:
    """The ids of the release files the archive holds; BadRelease for a key under names/releases/ of another form."""
    found = []
    for key in store._keys(RELEASES):
        text = key.removeprefix(RELEASES).removesuffix(".json")
        if f"{RELEASES}{text}.json" != key:
            raise BadRelease(f"{key}: not a release file's key, {RELEASES}<id>.json")
        parse_id(text)
        found.append(text)
    return found


def local_ids(data: Path) -> list[str]:
    """The ids of the release files under --data's names/releases/ (`put` writes each there)."""
    folder = data / RELEASES
    return [path.name.removesuffix(".json") for path in folder.glob("*.json")] if folder.is_dir() else []


def local_release(data: Path) -> ReleaseFile | None:
    """The newest release file under --data's names/releases/, or None."""
    found = newest(local_ids(data))
    return None if found is None else read_release((data / RELEASES / f"{found}.json").read_bytes())


def last_readings(data: Path, role: str) -> tuple[list[LastReading], list[FileRef]]:
    """The readings of the runs of `role`, "shown" or "brands", that the releases under --data name (the module's
    docstring), and the files they are in; ReleaseRefused for a file that is not there or not the one named, and for a
    release whose base is not there."""
    refs: list[FileRef] = []
    marks = None
    counted = {}                                    # by names file: the refs and marks when a release first named it
    ids = local_ids(data)
    for text in sorted(ids, key=parse_id):
        release = read_release((data / RELEASES / f"{text}.json").read_bytes())
        if release.base is not None and release.base not in ids:
            raise ReleaseRefused(f"release {release.id} was made over {release.base}, which is not under "
                                 f"{data / RELEASES}: sync first (scripts/sync.sh); nothing was sent")
        names = release.files["names"]
        if names in counted:
            refs, marks = counted[names]
        if release.fingerprints[role] != marks:
            refs, marks = [], release.fingerprints[role]
        ref = release.files["readings"][RELEASED.index(role)]
        if ref not in refs:
            refs = [*refs, ref]                     # a new list: `counted` keeps the old ones
        counted[names] = refs, marks
    found = []
    for ref in refs:
        path = data / ref.key
        if not path.is_file():
            raise ReleaseRefused(f"{path}: a release names it and it is not there: sync first (scripts/sync.sh); "
                                 "nothing was sent")
        body = path.read_bytes()
        if _sha256(body) != ref.sha256:
            raise ReleaseRefused(f"{path}: its SHA-256 is not its release's; nothing was sent")
        found += read_readings(body)
    return found, refs


def unheld(body: bytes, held_list: Iterable[str]) -> set[str]:
    """The barcodes an --unhold file unholds: a CSV of a header row, barcode and decision, then a row a barcode, unheld
    when its decision is "show", held when "hold" or empty. ReleaseRefused for another header, another decision, a row
    not of two fields, a barcode twice, or a barcode not in `held_list`."""
    rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
    if not rows or rows[0] != HEADER:
        raise ReleaseRefused(f"--unhold: the first row is not {','.join(HEADER)}; nothing was written")
    allowed, seen, found = set(held_list), set(), set()
    for number, row in enumerate(rows[1:], start=2):
        if len(row) != len(HEADER):
            raise ReleaseRefused(f"--unhold: row {number} is not a barcode and a decision; nothing was written")
        code, decision = row
        if decision not in DECISIONS:
            raise ReleaseRefused(f"--unhold: row {number}'s decision {decision!r} is not show, hold or empty; nothing "
                                 "was written")
        if code in seen:
            raise ReleaseRefused(f"--unhold: {code} twice; nothing was written")
        if code not in allowed:
            raise ReleaseRefused(f"--unhold: {code} is not held; nothing was written")
        seen.add(code)
        if DECISIONS[decision]:
            found.add(code)
    return found


def held_by_hand(data: Path, release: ReleaseFile, codes: Collection[str], cleared: Collection[str]) -> set[str]:
    """The barcodes `codes` (`--hold`), to be held over the names file `release` names, its local copy under --data read
    as `previous_names` reads it; with no codes, nothing is read. ReleaseRefused for a barcode with no reading there, or
    one of `cleared`, those the same command's --unhold file unholds."""
    if not codes:
        return set()
    readings = previous_names(data, release, release.fingerprints[SHOWN]).readings
    unknown = [code for code in codes if code not in readings]
    if unknown:
        raise ReleaseRefused(f"--hold: no reading of {', '.join(map(repr, unknown))} in {release.files['names'].key}; "
                             "nothing was written")
    both = [code for code in codes if code in cleared]
    if both:
        raise ReleaseRefused(f"--hold and the --unhold file's show both name {', '.join(map(repr, both))}; nothing was "
                             "written")
    return set(codes)


def _ref(data: Path, path: Path) -> FileRef:
    """A local file's key, its path under --data (local files mirror the archive's keys), and its SHA-256."""
    try:
        key = path.absolute().relative_to(data.absolute()).as_posix()
    except ValueError:
        raise ReleaseRefused(f"{path}: not under --data ({data}), whose paths are the archive's keys; nothing was "
                             "written") from None
    return FileRef(key, _sha256(path.read_bytes()))


def make_release(data: Path, shown: Run, brands: Run, previous: ReleaseFile | None, unhold: bytes | None, *,
                 scorecard: Path | None, show: bool, now: datetime, stored: Iterable[str], hold: Collection[str] = (),
                 checked: Iterable[str]) -> ReleaseFile:
    """A release over a shown run and a brands run, names on: held, the previous release's held list together with
    `held` over the two runs and `checked`, the names the check of them holds back (`names.check.held_back`), less the
    barcodes `unhold` (an --unhold file) unholds, and then `hold`, those held by hand (`held_by_hand`); its id the one
    `now` would give against `stored`; files and fingerprints by role (the module's docstring)."""
    _needs(shown.folder, SHOWN_FILES)
    candidates = set(held(shown.readings, brands.readings)) | set(previous.held if previous is not None else ())
    candidates |= set(checked)
    cleared = unheld(unhold, candidates) if unhold is not None else set()
    files: dict[str, FileRef | list[FileRef]] = {"names": _ref(data, shown.folder / NAMES),
                                                 "snapshot": _ref(data, shown.folder / SNAPSHOT)}
    for kind, name in zip(LISTS, (RECORD, ANSWERS, READINGS)):
        files[kind] = [_ref(data, run.folder / name) for run in (shown, brands)]
    if scorecard is not None:
        files[SCORECARD] = _ref(data, scorecard)
    made = ReleaseFile(id=release_id(now, stored), schema=SCHEMA_VERSION, names_on=True, shown=show,
                       held=tuple(sorted(candidates - cleared)), files=files,
                       fingerprints={SHOWN: dict(shown.marks), BRANDS: dict(brands.marks)}, made_at=now.isoformat(),
                       base=None if previous is None else previous.id)
    return replace(made, held=tuple(sorted(set(made.held) | held_by_hand(data, made, hold, cleared))))


def changed(base: ReleaseFile, now: datetime, stored: Iterable[str], **changes) -> ReleaseFile:
    """A new release over `base`'s files (the module's docstring): its held list and names_on as `changes` give them,
    and a file added in `files`; its id the one `now` gives against `stored`, its base `base`'s id. FileReplaced for a
    file replaced or left out, ValueError for a change to anything else, `shown` among them."""
    files = changes.pop("files", base.files)
    replaced = sorted(name for name, found in base.files.items() if files.get(name) != found)
    if replaced:
        raise FileReplaced(f"a changed release replaces no file and leaves none out ({', '.join(replaced)})")
    others = sorted(set(changes) - {"held", "names_on"})
    if others:
        raise ValueError(f"a changed release changes its held list and names_on only, not {', '.join(others)}")
    held_list = tuple(sorted(set(changes.pop("held", base.held))))
    return replace(base, id=release_id(now, stored), made_at=now.isoformat(), base=base.id, files=dict(files),
                   held=held_list, **changes)


def check_records(data: Path, release: ReleaseFile, undone: str = "put") -> None:
    """Each run record a release names, read from its local copy and hashed against its FileRef, is of the role the
    release gives it (its lists' order, RELEASED) and holds the prompt, schema and model the release's fingerprints
    give that role; ReleaseRefused, saying what was not done (`undone`), for one that is not or does not, or whose copy
    is another body."""
    for role, ref in zip(RELEASED, release.files["records"]):
        body = (data / ref.key).read_bytes()
        if _sha256(body) != ref.sha256:
            raise ReleaseRefused(f"{data / ref.key}: its SHA-256 is not the release's; nothing was {undone}")
        record = json.loads(body)
        if record["role"] != role:
            raise ReleaseRefused(f"{ref.key}: a run of role {record['role']}, named as the release's {role} run; "
                                 f"nothing was {undone}")
        if _marks(record) != release.fingerprints[role]:
            raise ReleaseRefused(f"{ref.key}: the release's {role} fingerprints are not this record's prompt, schema "
                                 f"and model; nothing was {undone}")


def draft_path(data: Path, now: datetime) -> Path:
    """A draft's file under --data: names/drafts/<the Israel day it was made>.json."""
    return data / DRAFTS / f"{now.astimezone(ISRAEL).date().isoformat()}.json"
