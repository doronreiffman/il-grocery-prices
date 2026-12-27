"""Releases (docs/product-names-plan.md Task 15; docs/product-names.md section 4): a run's files put once in the
archive, the held list, the complete names file, the release ids, the release file put last, and the seven `names
release` commands.

The runs are made by the batch's own code (`names.batch.run`) against the batch tests' stand-in client, so their
records and readings files are as a paid run writes them. The archive is collector.store's MemoryStore, or an S3Store
over the store tests' FakeS3 where S3's own answers matter (a missing key's 404, the stored checksum, the order of the
calls, the content types). No test reaches AWS: each command is given an archive stand-in, and GROCERY_AWS_ARN is
removed from the environment, so a stand-in forgotten stops with NoArn before any call. Products, names and answers are
synthetic, and every time is fixed."""
import hashlib
import json
import os
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from collector.store import RETENTION_DAYS, MemoryStore, S3Store
from names.__main__ import SNAPSHOT as LIVING_SNAPSHOT
from names.__main__ import main
from names.batch import Refused, run
from names.inputs import NAME, Removal, Seen, Snapshot, write_snapshot
from names.prompt import FROZEN_PROMPT_SHA256, FROZEN_SCHEMA_SHA256
from names.release import (BRANDS, ISRAEL, SHOWN, BadRelease, FileRef, NotLater, ReleaseFile, ReleaseRefused, changed,
                           held, last_readings, local_release, make_release, merge_into, merged, newest, parse_id,
                           previous_names, put_release, put_run, read_release, release_body, release_id, run_of, unheld)
from names.score import run_readings
from names.scorecard import FIELDS
from shopper.readings import SCHEMA_VERSION, NamesFile, Reading, names_file, read_names_file
from test_names_batch import (ANSWER, COMMIT, OPUS, SONNET, FakeClient, Sleeps, code, hold, last, readings_file,
                              released, snap, succeeded)
from test_names_batch import DAY as SEEN_DAY
from test_names_check import a_check, said
from test_store import FakeS3, lock_of

NOW = datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc)       # 01:30 on 2 December in Israel
LATER = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)       # 10:00 on 3 December in Israel
OPUS_BRANDS = {1: "אסם", 2: "אסם", 3: ""}
SONNET_BRANDS = {1: "במבה", 2: "במבה", 3: "אסם"}     # held: 1 and 2, where both name a brand and the two differ
TYPES = {"answers.jsonl.gz": "application/gzip", "readings.jsonl": "application/x-ndjson",
         "record.json": "application/json", "names.jsonl": "application/x-ndjson",
         "snapshot.jsonl.gz": "application/gzip"}
FROZEN = {"prompt": FROZEN_PROMPT_SHA256, "schema": FROZEN_SCHEMA_SHA256}


@pytest.fixture(autouse=True)
def no_arn(monkeypatch):
    """A command whose archive stand-in was forgotten stops with NoArn, never a put."""
    monkeypatch.delenv("GROCERY_AWS_ARN", raising=False)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def a_run(data, role, model=OPUS, brands=None, *, made=NOW, tag="a001", products="all", inputs=None, fake=None,
          numbers=(1, 2, 3), **kwargs) -> Path:
    """A run made by the batch's own code in --data's names/runs/<Israel day>/<id>/, as `names.batch.run_folder` names
    it; each product's answer the batch tests' passing one, with the brand `brands` gives it."""
    answers = {code(n): succeeded({**ANSWER, "brand": brand}, model=model) for n, brand in (brands or {}).items()}
    if fake is None:
        fake = FakeClient(answers)
    else:
        fake.answers = answers
    folder = data / "names" / "runs" / made.astimezone(ISRAEL).date().isoformat() / f"{made:%H%M%S}Z-batch-{tag}"
    run(fake, [code(n) for n in numbers], inputs or snap(numbers), model, role, Decimal("5"), folder, lambda: made,
        commit=COMMIT, clean=True, read_all=True, sleep=Sleeps(), arguments={"products": products, "role": role},
        **kwargs)
    return folder


def setup(tmp_path, inputs=None):
    """--data with the snapshot, and a shown run of Opus and a brands run of Sonnet over it, both sent."""
    data = tmp_path / "data"
    inputs = inputs or snap((1, 2, 3))
    (data / LIVING_SNAPSHOT).parent.mkdir(parents=True)
    (data / LIVING_SNAPSHOT).write_bytes(write_snapshot(inputs))
    shown = a_run(data, "shown", OPUS, OPUS_BRANDS, tag="a001", inputs=inputs)
    brands = a_run(data, "brands", SONNET, SONNET_BRANDS, made=NOW + timedelta(minutes=1), tag="b002", inputs=inputs)
    assert all(json.loads((folder / "record.json").read_text())["ended"] == "sent" for folder in (shown, brands))
    return data, shown, brands


def merged_runs(tmp_path):
    data, shown, brands = setup(tmp_path)
    merge_into(shown, None, data / LIVING_SNAPSHOT)
    return data, shown, brands


def nowhere(environ, local_env):
    raise AssertionError("the archive was asked")


def options(store=None, now=NOW, asked=None):
    def archive(environ, local_env):
        if asked is not None:
            asked.append((environ, local_env))
        return store
    return {"environ": {}, "archive": nowhere if store is None else archive, "now": lambda: now}


def release(data, *argv, **kwargs) -> int:
    return main(["--data", str(data), "release", *map(str, argv)], **options(**kwargs))


def check_of_the_runs(shown, brands) -> Path:
    """A check run of the two merged runs that holds nothing back, made once: none of their names is in doubt, so it
    was sent one that fits."""
    made = list(shown.parent.glob("*-batch-e005"))
    return made[0] if made else a_check(shown, brands, {code(3): said("fits")}, tag="e005")


def a_scorecard(data, name="233000Z-scorecard-ab12", **changes) -> Path:
    """A file of a scorecard's form where `names scorecard make` would write one at NOW."""
    path = data / "names" / "scorecards" / "2026-12-02" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**dict.fromkeys(FIELDS), "id": name, "made": NOW.isoformat(), **changes}) + "\n")
    return path


def make(data, shown, brands, *more, **kwargs) -> int:
    """`names release make` of the two runs, with a check of them as every release is made."""
    return release(data, "make", "--shown-run", shown, "--brands-run", brands, "--check",
                   check_of_the_runs(shown, brands), *more, **kwargs)


def ref(data, path: Path) -> FileRef:
    return FileRef(path.relative_to(data).as_posix(), sha(path.read_bytes()))


def reading(barcode, brand="", en="Peanut snack") -> Reading:
    return Reading(barcode, en, (), brand, None)


def edit_lines(path: Path, change) -> None:
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for line in lines:
        change(line)
    path.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")


def edit_record(folder: Path, change) -> None:
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    change(record)
    (folder / "record.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def a_release(**changes) -> ReleaseFile:
    """A release file's fields, synthetic."""
    fields = dict(id="2026-12-02.1", schema=SCHEMA_VERSION, names_on=True, shown=False, held=(code(1), code(2)),
                  files={"names": FileRef("names/runs/2026-12-02/233000Z-batch-a001/names.jsonl", "a" * 64),
                         "snapshot": FileRef("names/runs/2026-12-02/233000Z-batch-a001/snapshot.jsonl.gz", "b" * 64),
                         "records": [FileRef("names/runs/2026-12-02/233000Z-batch-a001/record.json", "c" * 64),
                                     FileRef("names/runs/2026-12-02/233100Z-batch-b002/record.json", "d" * 64)],
                         "answers": [FileRef("names/runs/2026-12-02/233000Z-batch-a001/answers.jsonl.gz", "e" * 64),
                                     FileRef("names/runs/2026-12-02/233100Z-batch-b002/answers.jsonl.gz", "f" * 64)],
                         "readings": [FileRef("names/runs/2026-12-02/233000Z-batch-a001/readings.jsonl", "0" * 64),
                                      FileRef("names/runs/2026-12-02/233100Z-batch-b002/readings.jsonl", "1" * 64)]},
                  fingerprints={SHOWN: {**FROZEN, "model": OPUS}, BRANDS: {**FROZEN, "model": SONNET}},
                  made_at=NOW.isoformat(), base=None)
    return ReleaseFile(**{**fields, **changes})


def previous_release(data, readings, *, marks=None, held=(), release_id="2026-12-01.1", body=None) -> ReleaseFile:
    """A release put earlier, its copy in --data's names/releases/ and its names file at its key under --data."""
    names = data / "names" / "runs" / "2026-12-01" / "080000Z-batch-0ld1" / "names.jsonl"
    names.parent.mkdir(parents=True, exist_ok=True)
    names.write_bytes(body if body is not None else names_file(readings, date(2026, 11, 2)))
    found = a_release(id=release_id, held=tuple(held), files={**a_release().files, "names": ref(data, names)},
                      fingerprints={SHOWN: marks or {**FROZEN, "model": OPUS}, BRANDS: {**FROZEN, "model": SONNET}})
    (data / "names" / "releases").mkdir(parents=True, exist_ok=True)
    (data / "names" / "releases" / f"{release_id}.json").write_bytes(release_body(found))
    return found


def draft_of(data, day="2026-12-02") -> ReleaseFile:
    return read_release((data / "names" / "drafts" / f"{day}.json").read_bytes())


# the held list

def test_held_when_both_name_a_brand_and_differ():
    opus = {code(9): reading(code(9), "עלית"), code(1): reading(code(1), "MAM"), code(2): reading(code(2), "תנובה"),
            code(3): reading(code(3), "Mam"), code(4): reading(code(4), ""), code(5): reading(code(5), "'"),
            code(6): reading(code(6), "אסם")}
    sonnet = {code(9): reading(code(9), "שטראוס"), code(1): reading(code(1), "מאמ"), code(2): reading(code(2), ""),
              code(3): reading(code(3), "MAM"), code(4): reading(code(4), "אסם"), code(5): reading(code(5), "תנובה"),
              code(7): reading(code(7), "אסם")}
    # 1 and 9: both name a brand and the two differ; 2 and 4: one names none; 3: alike once normalised; 5: a brand of
    # a quote alone normalises to nothing, so names none; 6 and 7: read by one run alone
    assert held(opus, sonnet) == [code(1), code(9)]


# the complete names file

def test_merged_names_are_complete_and_sorted():
    day = date(2026, 11, 29)
    previous = NamesFile(date(2026, 11, 2), {code(5): reading(code(5), "אסם"), code(1): reading(code(1)),
                                             code(3): reading(code(3), en="Old name")}, {})
    readings = {code(4): reading(code(4)), code(3): reading(code(3), en="New name")}
    body = merged(previous, readings, day)
    found = read_names_file(body, dict.fromkeys(code(n) for n in range(1, 6)))
    assert found.day == day
    assert found.readings == {code(1): reading(code(1)), code(3): reading(code(3), en="New name"),
                              code(4): reading(code(4)), code(5): reading(code(5), "אסם")}
    assert [json.loads(line)["barcode"] for line in body.decode().splitlines()[1:]] == [code(1), code(3), code(4),
                                                                                         code(5)]
    assert merged(None, readings, day) == names_file(readings.values(), day)


# what the released runs have read (q90): a batch's "pending" is every other product

def barcodes(data, role) -> list[str]:
    return [line.barcode for line in last_readings(data, role)[0]]


def test_the_last_readings_are_those_of_every_release_s_runs(tmp_path):
    """Oldest release first, by its number and not its text, each run once however many releases name it, and each
    role's own runs."""
    assert last_readings(tmp_path, SHOWN) == ([], [])                                          # no release yet
    runs = {name: readings_file(tmp_path, name, last(role, model, (n,)))
            for name, role, model, n in (("a", SHOWN, OPUS, 1), ("b", BRANDS, SONNET, 1), ("c", SHOWN, OPUS, 2),
                                         ("d", BRANDS, SONNET, 3), ("e", SHOWN, OPUS, 4))}
    released(tmp_path, "2026-11-20.9", runs["e"], runs["b"])
    released(tmp_path, "2026-11-20.10", runs["a"], runs["b"])
    released(tmp_path, "2026-11-20.11", runs["a"], runs["b"])                                  # a name held, say
    released(tmp_path, "2026-12-01.1", runs["c"], runs["d"])
    assert barcodes(tmp_path, SHOWN) == [code(4), code(1), code(2)]
    assert barcodes(tmp_path, BRANDS) == [code(1), code(3)]
    assert last_readings(tmp_path, SHOWN)[1] == [runs["e"], runs["a"], runs["c"]]
    assert {line.role for line in last_readings(tmp_path, BRANDS)[0]} == {BRANDS}


def test_the_last_readings_stop_at_another_prompt(tmp_path):
    """A changed prompt starts with a run of every product (docs/product-names.md, section 8), and its release's names
    are none of the earlier ones (`previous_names`), so nothing read before it counts."""
    old, new, more = (readings_file(tmp_path, name, last(SHOWN, OPUS, (n,), **marks))
                      for name, n, marks in (("a", 1, {"prompt": "0" * 64}), ("c", 2, {}), ("e", 3, {})))
    brands, before = (readings_file(tmp_path, name, last(BRANDS, SONNET, (n,))) for name, n in (("b", 1), ("d", 5)))
    released(tmp_path, "2026-11-19.1", more, before)                 # today's prompt, before the other one's release
    released(tmp_path, "2026-11-20.1", old, brands, prompt="0" * 64)
    assert barcodes(tmp_path, SHOWN) == [code(1)]
    released(tmp_path, "2026-12-01.1", new, brands)
    assert barcodes(tmp_path, SHOWN) == [code(2)]
    assert barcodes(tmp_path, BRANDS) == [code(5), code(1)]          # the brands' prompt and model never changed


@pytest.mark.parametrize("history, counted", [
    ("12", "12"),
    ("1122", "12"),               # each named again, as by a name held
    ("121", "1"),                 # a bad month's run undone: its products are to be read again
    ("1212", "12"),               # and taken after all
    ("12313", "123"),             # back two, then on to the newest
    ("12132", "12"),              # back, a new month over the older names, then the month that was dropped
    ("12p2", "12"),               # another prompt tried, every product read again, and given up
    ("p1", "1"),
])
def test_the_last_readings_are_the_runs_the_names_in_use_come_from(tmp_path, history, counted):
    """A release that names a names file named before goes back, or on, to the names of that file, whatever came
    between: the runs it was merged from are read, oldest first, and no other. `history` gives each release's runs,
    1 to 3 or p, a run of another prompt; each reads one product."""
    number = {"1": 1, "2": 2, "3": 3, "p": 4}
    other = {"p": {"prompt": "0" * 64}}
    runs = {name: (readings_file(tmp_path, f"s{name}", last(SHOWN, OPUS, (number[name],), **other.get(name, {}))),
                   readings_file(tmp_path, f"b{name}", last(BRANDS, SONNET, (number[name],)))) for name in set(history)}
    for place, name in enumerate(history, start=1):
        released(tmp_path, f"2026-12-01.{place}", *runs[name], **other.get(name, {}))
    expected = [code(number[name]) for name in counted]
    assert barcodes(tmp_path, SHOWN) == expected and last_readings(tmp_path, SHOWN)[1] == [runs[n][0] for n in counted]
    if history != "p1":                                              # there the brands' prompt never changed
        assert barcodes(tmp_path, BRANDS) == expected


def test_the_last_readings_want_every_release_since_the_first(tmp_path):
    """A folder that lacks an earlier release would leave its runs' products unread, and paid for again."""
    first, second = ((readings_file(tmp_path, f"s{n}", last(SHOWN, OPUS, (n,))),
                      readings_file(tmp_path, f"b{n}", last(BRANDS, SONNET, (n,)))) for n in (1, 2))
    released(tmp_path, "2026-12-01.1", *second, base="2026-11-20.1")
    with pytest.raises(ReleaseRefused, match=r"release 2026-12-01.1 was made over 2026-11-20.1, which is not under .*: "
                                             r"sync first \(scripts/sync.sh\); nothing was sent"):
        last_readings(tmp_path, SHOWN)
    released(tmp_path, "2026-11-20.1", *first)
    assert barcodes(tmp_path, SHOWN) == [code(1), code(2)]


def test_the_last_readings_are_the_very_files_the_releases_name(tmp_path):
    shown, brands = readings_file(tmp_path, "a", last(SHOWN)), readings_file(tmp_path, "b", last(BRANDS, SONNET))
    released(tmp_path, "2026-11-20.1", shown, brands)
    path = tmp_path / shown.key
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ReleaseRefused, match="readings.jsonl: its SHA-256 is not its release's; nothing was sent"):
        last_readings(tmp_path, SHOWN)
    path.unlink()
    with pytest.raises(ReleaseRefused, match=r"readings.jsonl: a release names it and it is not there: sync first "
                                             r"\(scripts/sync.sh\); nothing was sent"):
        last_readings(tmp_path, SHOWN)
    assert barcodes(tmp_path, BRANDS) == [code(1)]


def test_merge_writes_the_names_file_and_the_snapshot_into_the_run(tmp_path):
    data, shown, _ = setup(tmp_path)
    assert not (shown / "names.jsonl").exists() and not (shown / "snapshot.jsonl.gz").exists()
    merge_into(shown, None, data / LIVING_SNAPSHOT)
    assert (shown / "snapshot.jsonl.gz").read_bytes() == (data / LIVING_SNAPSHOT).read_bytes()
    readings, failing = run_readings((shown / "readings.jsonl").read_bytes())
    assert failing == 0 and set(readings) == {code(1), code(2), code(3)}
    assert (shown / "names.jsonl").read_bytes() == names_file(readings.values(), SEEN_DAY)
    # over a previous release's names, this run's reading of a product over the earlier one
    previous = NamesFile(date(2026, 11, 2), {code(1): reading(code(1), en="Old name"), code(7): reading(code(7))}, {})
    merge_into(shown, previous, data / LIVING_SNAPSHOT)
    assert (shown / "names.jsonl").read_bytes() == names_file([*readings.values(), reading(code(7))], SEEN_DAY)


def test_the_names_file_s_registry_day_is_the_newest_value_s_day_never_a_removal_s(tmp_path):
    # a removal's day is the day the owner made it (names.inputs.Removal), not a day a registry was read
    base = snap((1, 2, 3))
    grown = Snapshot({**base.seen, code(1): tuple(sorted([*base.seen[code(1)],
                                                          Seen(NAME, "במבה גדול", date(2026, 11, 29), "ramilevy")]))},
                     (Removal(code(2), "במבה 2", date(2026, 11, 30), "a test's removal"),))
    data, shown, _ = setup(tmp_path, grown)
    merge_into(shown, None, data / LIVING_SNAPSHOT)
    head = json.loads((shown / "names.jsonl").read_text().splitlines()[0])
    assert head["registry"] == "2026-11-29"          # the newest value's day, not the later removal's, 30 November


def test_merge_writes_each_file_whole(tmp_path, monkeypatch):
    data, shown, _ = setup(tmp_path)
    renamed, real = [], os.replace

    def spy(source, target):
        renamed.append((Path(source).name, Path(target).name))
        real(source, target)

    monkeypatch.setattr(os, "replace", spy)
    merge_into(shown, None, data / LIVING_SNAPSHOT)
    assert sorted(renamed) == [("names.jsonl.tmp", "names.jsonl"), ("snapshot.jsonl.gz.tmp", "snapshot.jsonl.gz")]


def test_merge_refuses_a_run_not_shown(tmp_path, capsys):
    data, _, brands = setup(tmp_path)
    compare = a_run(data, "compare", OPUS, OPUS_BRANDS, made=NOW + timedelta(minutes=2), tag="c003",
                    products="held-out")
    for folder, role in ((brands, "brands"), (compare, "compare")):
        with pytest.raises(ReleaseRefused, match=f"a run of role {role}, not shown"):
            merge_into(folder, None, data / LIVING_SNAPSHOT)
        assert release(data, "merge", folder) == 1
        assert f"a run of role {role}, not shown" in capsys.readouterr().err
        assert not (folder / "names.jsonl").exists() and not (folder / "snapshot.jsonl.gz").exists()


def test_merge_refuses_a_snapshot_the_run_did_not_read(tmp_path):
    data, shown, _ = setup(tmp_path)
    (data / LIVING_SNAPSHOT).write_bytes(write_snapshot(snap((1, 2, 3, 4))))      # grown since the run
    with pytest.raises(ReleaseRefused, match="its SHA-256 is not the snapshot run .* read"):
        merge_into(shown, None, data / LIVING_SNAPSHOT)
    assert not (shown / "names.jsonl").exists() and not (shown / "snapshot.jsonl.gz").exists()


def test_the_previous_names_file_is_read_whole(tmp_path):
    data = tmp_path / "data"
    marks = {**FROZEN, "model": OPUS}
    assert previous_names(data, None, marks) is None
    # a barcode no registry holds is kept: the release's names file holds every reading so far
    found = previous_release(data, [reading("1234"), reading(code(1))])
    assert set(previous_names(data, found, marks).readings) == {"1234", code(1)}
    names = data / found.files["names"].key
    names.write_bytes(names_file([reading(code(1))], date(2026, 11, 2)))         # changed since the put
    with pytest.raises(ReleaseRefused, match="its SHA-256 is not release 2026-12-01.1's"):
        previous_names(data, found, marks)
    broken = previous_release(data, [], body=b'{"schema": 2, "registry": "2026-11-02", "lines": 0}\n')
    with pytest.raises(ReleaseRefused, match="line 1 is not"):
        previous_names(data, broken, marks)
    # one line of 101 failing a check: within read_names_file's 1%, which skips it, and refused here
    lines = names_file([reading(f"{n:013d}") for n in range(101)], date(2026, 11, 2)).decode().splitlines()
    lines[1] = lines[1].replace('"en": "Peanut snack"', '"en": ""')
    body = ("\n".join(lines) + "\n").encode()
    assert read_names_file(body, {f"{n:013d}": None for n in range(101)}).skipped["fails a check"] == 1
    failing = previous_release(data, [], body=body)
    with pytest.raises(ReleaseRefused, match="1 lines fail a check"):
        previous_names(data, failing, marks)


def test_a_merge_over_a_release_of_another_prompt_starts_from_none(tmp_path, capsys):
    data, shown, _ = setup(tmp_path)
    marks = {**FROZEN, "model": OPUS}
    other = previous_release(data, [reading(code(7))], marks={**marks, "prompt": "0" * 64})
    assert previous_names(data, other, marks) is None
    assert release(data, "merge", shown) == 0
    assert "release 2026-12-01.1's shown fingerprints are not this run's" in capsys.readouterr().out
    assert set(read_names_file((shown / "names.jsonl").read_bytes(), {code(7): None, **{code(n): None for n in
                                                                                         (1, 2, 3)}}).readings) == {
        code(1), code(2), code(3)}


# a run read for a release

def test_held_and_make_refuse_a_comparison_run(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    compare = a_run(data, "compare", OPUS, OPUS_BRANDS, made=NOW + timedelta(minutes=2), tag="c003",
                    products="held-out")
    check = check_of_the_runs(shown, brands)
    for argv, role in ((("held", compare, brands), "shown"), (("held", shown, compare), "brands"),
                       (("make", "--shown-run", compare, "--brands-run", brands, "--check", check), "shown"),
                       (("make", "--shown-run", shown, "--brands-run", compare, "--check", check), "brands")):
        assert release(data, *argv) == 1
        assert f"a run of role compare, not {role}" in capsys.readouterr().err
    assert not (data / "names" / "drafts").exists()


def test_held_refuses_swapped_roles(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    assert release(data, "held", brands, shown) == 1
    assert "a run of role brands, not shown" in capsys.readouterr().err


def test_a_run_is_read_only_once_it_has_ended_sent(tmp_path):
    data, _, _ = setup(tmp_path)
    fake = FakeClient()
    fake.stuck = {"msgbatch_synthetic02"}                 # the first slice collected, the second still out
    waiting = a_run(data, "shown", OPUS, OPUS_BRANDS, made=NOW + timedelta(minutes=3), tag="d004", fake=fake, cap=1)
    assert json.loads((waiting / "record.json").read_text())["ended"] == "waiting"
    assert (waiting / "readings.jsonl").read_text()       # the premise: a partial readings file
    store = MemoryStore()
    for step in (lambda: run_of(waiting, SHOWN), lambda: merge_into(waiting, None, data / LIVING_SNAPSHOT),
                 lambda: put_run(store, waiting, NOW)):
        with pytest.raises(ReleaseRefused, match="the run ended 'waiting', not 'sent'"):
            step()
    assert store.objects == {} and not (waiting / "names.jsonl").exists()


def test_a_run_whose_readings_are_not_its_record_s_is_refused(tmp_path):
    data, shown, _ = setup(tmp_path)
    path = shown / "readings.jsonl"
    body = path.read_bytes()
    edit_lines(path, lambda line: line.update(role="brands") if line["barcode"] == code(2) else None)
    with pytest.raises(ReleaseRefused, match="readings line 2 is of role brands, not the record's shown"):
        run_of(shown, SHOWN)
    path.write_bytes(body)
    edit_lines(path, lambda line: line["fingerprints"].update(model=SONNET) if line["barcode"] == code(3) else None)
    with pytest.raises(ReleaseRefused, match="readings line 3's fingerprints are not the record's"):
        run_of(shown, SHOWN)


@pytest.mark.parametrize("name", ["prompt", "schema"])
def test_a_run_off_the_frozen_prompt_is_refused(tmp_path, name):
    # a run made before a later change of the prompt: its record and its lines agree, and the freeze has moved on
    data, shown, _ = setup(tmp_path)
    edit_record(shown, lambda record: record["sha256"].update({name: "0" * 64}))
    edit_lines(shown / "readings.jsonl", lambda line: line["fingerprints"].update({name: "0" * 64}))
    with pytest.raises(ReleaseRefused, match=f"the run's {name} fingerprint is not the frozen one"):
        run_of(shown, SHOWN)


# a run's files

def test_each_file_is_put_once_under_the_lock(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    fake = FakeS3()
    store = S3Store(fake, "archive-bucket")
    refs = put_run(store, shown, NOW)
    prefix = f"names/runs/2026-12-02/{shown.name}/"         # the Israel day of the run, 23:30 UTC on 1 December
    assert {name: found.key for name, found in refs.items()} == {name: prefix + name for name in TYPES}
    assert sorted(fake.objects) == sorted(prefix + name for name in TYPES)
    for name, found in refs.items():
        body, sent = fake.objects[found.key]
        assert body == (shown / name).read_bytes() and found.sha256 == sha(body)
        assert lock_of(store, found.key) == ("GOVERNANCE", NOW + timedelta(days=RETENTION_DAYS))
        assert sent["IfNoneMatch"] == "*" and sent["ContentType"] == TYPES[name]
    puts = [call[0] for call in fake.calls].count("put_object")
    assert put_run(store, shown, NOW) == refs                 # put again: nothing new
    (shown / "names.jsonl").write_bytes(b"changed\n")
    with pytest.raises(ReleaseRefused, match=f"{prefix}names.jsonl: the archive holds another body"):
        put_run(store, shown, NOW)
    assert [call[0] for call in fake.calls].count("put_object") == puts
    # a first put meeting another body at one key puts nothing, not even the files before it
    other = MemoryStore()
    stored = f"names/runs/2026-12-02/{brands.name}/record.json"
    other.put_record(stored, b"{}\n", NOW)
    with pytest.raises(ReleaseRefused, match="another body"):
        put_run(other, brands, NOW)
    assert list(other.objects) == [stored]
    other.objects.clear()
    assert len(put_run(other, brands, NOW)) == 3 and len(other.objects) == 3


def test_a_run_s_files_are_put_by_name_and_nothing_else(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    for folder in (shown, brands):
        (folder / "readings.jsonl.tmp").write_bytes(b"left by a stop\n")
    assert {"requests.jsonl", "batches.json", "lock"} <= {path.name for path in brands.iterdir()}    # the premise
    (brands / "names.jsonl").write_bytes((shown / "names.jsonl").read_bytes())                        # not a shown run
    store = MemoryStore()
    put_run(store, brands, NOW)
    assert sorted(store.objects) == [f"names/runs/2026-12-02/{brands.name}/{name}"
                                     for name in ("answers.jsonl.gz", "readings.jsonl", "record.json")]


def test_a_shown_run_is_put_only_after_its_merge(tmp_path):
    data, shown, _ = setup(tmp_path)
    store = MemoryStore()
    with pytest.raises(ReleaseRefused, match="no names.jsonl, snapshot.jsonl.gz .*merge first"):
        put_run(store, shown, NOW)
    assert store.objects == {}


def test_a_tuning_run_stays_on_the_mac_and_another_comparison_run_is_put(tmp_path):
    data, _, _ = setup(tmp_path)
    tuning = a_run(data, "compare", OPUS, made=NOW + timedelta(minutes=2), tag="c003", products="tuning")
    held_out = a_run(data, "compare", OPUS, made=NOW + timedelta(minutes=3), tag="c004", products="held-out")
    store = MemoryStore()
    with pytest.raises(ReleaseRefused, match="a tuning run, which stays on the Mac"):
        put_run(store, tuning, NOW)
    assert store.objects == {}
    assert sorted(put_run(store, held_out, NOW)) == ["answers.jsonl.gz", "readings.jsonl", "record.json"]


def test_a_run_another_process_holds_is_neither_put_nor_merged(tmp_path):
    data, shown, _ = setup(tmp_path)
    store = MemoryStore()
    with hold(shown):
        with pytest.raises(Refused, match="another process is working on this run"):
            merge_into(shown, None, data / LIVING_SNAPSHOT)
    assert not (shown / "names.jsonl").exists()
    merge_into(shown, None, data / LIVING_SNAPSHOT)            # free once that process lets it go
    with hold(shown):
        with pytest.raises(Refused, match="another process is working on this run"):
            put_run(store, shown, NOW)
    assert store.objects == {}


def test_a_run_whose_time_has_no_zone_is_refused(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    edit_record(brands, lambda record: record.update(made="2026-12-01T23:31:00"))
    store = MemoryStore()
    with pytest.raises(ValueError, match="must carry a time zone"):
        put_run(store, brands, NOW)
    assert store.objects == {}


# release ids

def test_the_id_is_the_israel_date():
    assert release_id(datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc), []) == "2026-12-02.1"
    assert release_id(datetime(2026, 12, 2, 1, 30, tzinfo=ISRAEL), []) == "2026-12-02.1"      # the same moment
    assert release_id(datetime(2026, 12, 1, 21, 59, tzinfo=timezone.utc), []) == "2026-12-01.1"
    with pytest.raises(ValueError, match="must carry a time zone"):
        release_id(datetime(2026, 12, 1, 23, 30), [])


def test_a_release_id_not_later_is_refused():
    assert release_id(NOW, ["2026-12-01.1", "2026-12-01.2", "2026-12-02.1"]) == "2026-12-02.2"
    with pytest.raises(NotLater, match=r"2026-12-02.1 is not later than every stored release \(2026-12-03.1 stored"):
        release_id(NOW, ["2026-12-01.1", "2026-12-03.1"])
    # the day's count meets a stored id (the archive lacks 2026-12-02.1): never issued twice
    with pytest.raises(NotLater, match=r"2026-12-02.2 is not later than every stored release \(2026-12-02.2 stored"):
        release_id(NOW, ["2026-12-02.2"])
    assert issubclass(NotLater, ValueError)


def test_n_is_a_whole_number(tmp_path):
    assert newest(["2026-12-02.9", "2026-12-02.10", "2026-12-01.11"]) == "2026-12-02.10"
    assert newest([]) is None
    assert release_id(NOW, [f"2026-12-02.{n}" for n in range(1, 10)]) == "2026-12-02.10"
    assert parse_id("2026-12-02.10") == (date(2026, 12, 2), 10)
    for text in ("2026-12-02", "2026-12-02.0", "2026-12-02.01", "2026-13-02.1", "2026-12-02.1.json", "x", 7, None):
        with pytest.raises(BadRelease, match="not a release id"):
            parse_id(text)
    data = tmp_path / "data"
    assert local_release(data) is None
    for number in (9, 10):
        previous_release(data, [], release_id=f"2026-12-02.{number}")
    assert local_release(data).id == "2026-12-02.10"


# the release file

def test_the_release_file_s_form():
    found = a_release(held=(code(2), code(1), code(2)))
    body = release_body(found)
    files = {name: [{"key": item.key, "sha256": item.sha256} for item in entry] if isinstance(entry, list)
             else {"key": entry.key, "sha256": entry.sha256} for name, entry in found.files.items()}
    expected = {"id": "2026-12-02.1", "schema": 1, "names_on": True, "shown": False, "held": [code(1), code(2)],
                "files": files, "fingerprints": found.fingerprints, "made_at": "2026-12-01T23:30:00+00:00",
                "base": None}
    assert body == (json.dumps(expected, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()
    assert body.startswith(b'{\n "base": null,\n "files": {\n  "answers": [\n   {\n') and body.endswith(b"}\n")
    assert SCHEMA_VERSION == 1 and found.schema == SCHEMA_VERSION
    assert read_release(body) == replace(found, held=(code(1), code(2)))
    with_scorecard = replace(found, files={**found.files, "scorecard": FileRef("names/scorecards/x.json", "9" * 64)},
                             base="2026-12-01.3")
    assert read_release(release_body(with_scorecard)) == replace(with_scorecard, held=(code(1), code(2)))


def _canonical(record) -> bytes:
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()


def _record_of(change) -> bytes:
    record = json.loads(release_body(a_release()))
    change(record)
    return _canonical(record)


BAD_FORMS = {
    "not JSON": b"not json\n",
    "a list": b"[]\n",
    "indented two spaces": (json.dumps(json.loads(release_body(a_release())), sort_keys=True, indent=2) +
                            "\n").encode(),
    "no line break at the end": release_body(a_release())[:-1],
    "held unsorted": _record_of(lambda record: record.update(held=[code(2), code(1)])),
    "held twice": _record_of(lambda record: record.update(held=[code(1), code(1)])),
    "held of numbers": _record_of(lambda record: record.update(held=[1])),
    "a field more": _record_of(lambda record: record.update(extra=1)),
    "a field missing": _record_of(lambda record: record.pop("base")),
    "another schema": _record_of(lambda record: record.update(schema=2)),
    "schema true": _record_of(lambda record: record.update(schema=True)),
    "names on as a number": _record_of(lambda record: record.update(names_on=1)),
    "shown as a string": _record_of(lambda record: record.update(shown="false")),
    "an id of another form": _record_of(lambda record: record.update(id="2026-12-02")),
    "a base of another form": _record_of(lambda record: record.update(base="latest")),
    "made_at without a zone": _record_of(lambda record: record.update(made_at="2026-12-01T23:30:00")),
    "made_at not a time": _record_of(lambda record: record.update(made_at=7)),
    "a SHA-256 in capitals": _record_of(lambda record: record["files"]["names"].update(sha256="A" * 64)),
    "a short SHA-256": _record_of(lambda record: record["files"]["names"].update(sha256="a" * 63)),
    "a file of three fields": _record_of(lambda record: record["files"]["snapshot"].update(size=1)),
    "a key not a string": _record_of(lambda record: record["files"]["names"].update(key=1)),
    "three records": _record_of(lambda record: record["files"]["records"].append(record["files"]["records"][0])),
    "the readings not a list": _record_of(lambda record: record["files"].update(readings=record["files"]["names"])),
    "no readings": _record_of(lambda record: record["files"].pop("readings")),
    "a file of another name": _record_of(lambda record: record["files"].update(raw=record["files"]["names"])),
    "fingerprints of a compare run": _record_of(lambda record: record["fingerprints"].update(
        compare=record["fingerprints"].pop("brands"))),
    "fingerprints without the model": _record_of(lambda record: record["fingerprints"]["shown"].pop("model")),
    "a fingerprint not a string": _record_of(lambda record: record["fingerprints"]["shown"].update(model=5)),
}


@pytest.mark.parametrize("name", BAD_FORMS)
def test_read_release_refuses_any_other_form(name):
    with pytest.raises(BadRelease, match="not a release file"):
        read_release(BAD_FORMS[name])


def test_a_changed_release_adds_a_file_and_replaces_none():
    base = a_release()
    scorecard = FileRef("names/scorecards/2026-12-03/x.json", "9" * 64)
    new = changed(base, LATER, ["2026-12-02.1"], files={**base.files, "scorecard": scorecard}, held=[code(3), code(3)],
                  names_on=False)
    assert new == replace(base, id="2026-12-03.1", base="2026-12-02.1", made_at=LATER.isoformat(), held=(code(3),),
                          names_on=False, files={**base.files, "scorecard": scorecard})
    assert changed(base, LATER, ["2026-12-02.1"]).files == base.files
    with pytest.raises(ValueError, match=r"replaces no file and leaves none out \(names\)"):
        changed(base, LATER, ["2026-12-02.1"], files={**base.files, "names": FileRef("names/runs/x/names.jsonl",
                                                                                     "8" * 64)})
    with pytest.raises(ValueError, match=r"replaces no file and leaves none out \(answers\)"):
        changed(base, LATER, ["2026-12-02.1"], files={name: entry for name, entry in base.files.items()
                                                      if name != "answers"})
    with pytest.raises(ValueError, match="not fingerprints"):
        changed(base, LATER, ["2026-12-02.1"], fingerprints={})
    for show in (True, False):
        with pytest.raises(ValueError, match="its held list and names_on only, not shown$"):
            changed(base, LATER, ["2026-12-02.1"], shown=show)


# put last, once

def test_the_release_file_goes_last_and_names_every_file_with_its_hash(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    fake = FakeS3()
    store = S3Store(fake, "archive-bucket")
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    assert make(data, shown, brands) == 0
    fake.calls.clear()
    assert release(data, "put", data / "names" / "drafts" / "2026-12-02.json", store=store, now=LATER) == 0
    key = "names/releases/2026-12-03.1.json"
    assert fake.calls[-1][0] == "put_object" and fake.calls[-1][1]["Key"] == key
    assert [call[0] for call in fake.calls].count("put_object") == 1
    found = read_release(fake.objects[key][0])
    assert found.files == {"names": ref(data, shown / "names.jsonl"),
                           "snapshot": ref(data, shown / "snapshot.jsonl.gz"),
                           **{kind: [ref(data, shown / name), ref(data, brands / name)]
                              for kind, name in (("records", "record.json"), ("answers", "answers.jsonl.gz"),
                                                 ("readings", "readings.jsonl"))}}
    named = [item for entry in found.files.values() for item in (entry if isinstance(entry, list) else [entry])]
    assert all(item.sha256 == sha(fake.objects[item.key][0]) for item in named)
    # each named file's stored checksum read before the one put
    assert {call[1]["Key"] for call in fake.calls if call[0] == "head_object"} == {item.key for item in named}
    assert lock_of(store, key) == ("GOVERNANCE", LATER + timedelta(days=RETENTION_DAYS))


@pytest.mark.parametrize("make_store", [MemoryStore, lambda: S3Store(FakeS3(), "archive-bucket")], ids=["memory", "s3"])
def test_a_release_naming_a_missing_or_changed_file_is_refused(tmp_path, make_store):
    data, shown, brands = merged_runs(tmp_path)
    store = make_store()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    made = make_release(data, run_of(shown, SHOWN), run_of(brands, BRANDS), None, None, scorecard=None, show=False,
                        now=NOW, stored=[], checked=())
    scorecard = FileRef("names/scorecards/2026-12-02/scorecard.json", "9" * 64)
    store.put_record(scorecard.key + ".bak", b"{}\n", NOW)     # a longer key beside it: the key itself is missing
    before = sorted(store._keys(""))
    names, with_scorecard = made.files["names"], replace(made, files={**made.files, "scorecard": scorecard})
    runs, card = "the runs first (names release put-run)", "the scorecard first (names scorecard put)"
    others = [ref.key for entry in made.files.values() for ref in (entry if isinstance(entry, list) else [entry])]
    # what is missing, and the command that puts it: the scorecard, the runs' files, or both
    for there, asked, missing, first in (
            (store, with_scorecard, [scorecard.key], card), (make_store(), made, others, runs),
            (make_store(), with_scorecard, [*others, scorecard.key], f"{runs} and {card}")):
        with pytest.raises(ReleaseRefused) as refusal:
            put_release(there, asked, LATER)
        assert str(refusal.value) == f"the archive holds no {', '.join(missing)}: put {first}; nothing was put"
    with pytest.raises(ReleaseRefused, match=f"another body at {names.key}"):
        put_release(store, replace(made, files={**made.files, "names": FileRef(names.key, "0" * 64)}), LATER)
    assert sorted(store._keys("")) == before                    # nothing put
    assert put_release(store, made, LATER) == "names/releases/2026-12-02.1.json"


# --unhold

def test_unhold_reads_the_review_csv():
    held_list = [code(1), code(2), code(3)]
    body = f"barcode,decision\n{code(1)},show\n{code(2)},hold\n{code(3)},\n".encode()
    assert unheld(body, held_list) == {code(1)}
    assert unheld(b"\xef\xbb\xbf" + body, held_list) == {code(1)}          # Excel's mark
    assert unheld(b"barcode,decision\n", held_list) == set()
    for bad, why in ((b"", "the first row is not barcode,decision"),
                     (f"code,decision\n{code(1)},show\n".encode(), "the first row is not barcode,decision"),
                     (f"barcode,decision\n{code(1)},yes\n".encode(), "row 2's decision 'yes' is not show, hold"),
                     (f"barcode,decision\n{code(1)},Show\n".encode(), "row 2's decision 'Show'"),
                     (f"barcode,decision\n{code(1)},show\n{code(1)},hold\n".encode(), f"{code(1)} twice"),
                     (f"barcode,decision\n{code(4)},show\n".encode(), f"{code(4)} is not held"),
                     (f"barcode,decision\n{code(1)},show,now\n".encode(), "row 2 is not a barcode and a decision"),
                     (f"barcode,decision\n{code(1)}\n".encode(), "row 2 is not a barcode and a decision")):
        with pytest.raises(ReleaseRefused, match=why):
            unheld(bad, held_list)


def test_make_carries_the_held_list_over_less_those_unheld(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    previous_release(data, [], held=[code(1), code(7), code(8)])
    csv_file = tmp_path / "review.csv"
    csv_file.write_text(f"barcode,decision\n{code(1)},show\n{code(7)},show\n{code(8)},hold\n")
    assert make(data, shown, brands, "--unhold", csv_file) == 0
    draft = draft_of(data)
    # the previous list (1, 7, 8) and the runs' (1, 2), less 1 and 7 unheld; 1, held again by the runs, stays unheld
    assert draft.held == (code(2), code(8)) and draft.base == "2026-12-01.1"


def test_make_with_no_previous_release_holds_the_runs_list_less_those_unheld(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    assert make(data, shown, brands) == 0
    assert draft_of(data).held == (code(1), code(2)) and draft_of(data).base is None
    csv_file = tmp_path / "review.csv"
    csv_file.write_text(f"barcode,decision\n{code(1)},show\n")
    assert make(data, shown, brands, "--unhold", csv_file) == 0
    assert draft_of(data).held == (code(2),)


def runs_over_a_release(tmp_path):
    """--data with an earlier release that names products 7, 8 and 9 and holds 8, and the two runs, the shown one merged
    over it: its names.jsonl holds 1, 2, 3, 7, 8 and 9, and a release of the runs holds 1, 2 and 8."""
    data, shown, brands = setup(tmp_path)
    previous_release(data, [reading(code(n)) for n in (7, 8, 9)], held=[code(8)])
    assert release(data, "merge", shown) == 0
    return data, shown, brands


HELD_ALREADY = {"make": (1, 2, 8), "change": (8,)}         # what a draft of `runs_over_a_release` holds with no --hold


def drafted(command, data, shown, brands, *more) -> int:
    """`names release make` of the two runs, or `change` of the earlier release."""
    if command == "make":
        return make(data, shown, brands, *more)
    return release(data, "change", data / "names" / "releases" / "2026-12-01.1.json", *more)


@pytest.mark.parametrize("command", HELD_ALREADY)
def test_hold_is_given_once_for_each_barcode(tmp_path, command):
    """Each barcode given is held, one the shown run did not read but the names file carries over too; one held already
    changes nothing."""
    data, *runs = runs_over_a_release(tmp_path)
    held_already = HELD_ALREADY[command]
    assert drafted(command, data, *runs, "--hold", code(7), "--hold", code(9)) == 0
    assert draft_of(data).held == tuple(code(n) for n in sorted((*held_already, 7, 9)))
    assert drafted(command, data, *runs, "--hold", code(8)) == 0
    assert draft_of(data).held == tuple(code(n) for n in held_already)


@pytest.mark.parametrize("command", HELD_ALREADY)
def test_hold_refuses_a_barcode_with_no_reading_in_the_names_file(tmp_path, capsys, command):
    """A mistyped barcode would hold nothing and say it had."""
    data, *runs = runs_over_a_release(tmp_path)
    capsys.readouterr()
    assert drafted(command, data, *runs, "--hold", code(7), "--hold", code(70)) == 1
    said = capsys.readouterr()
    assert f"--hold: no reading of '{code(70)}' in names/runs/" in said.err
    assert said.out == "" and not (data / "names" / "drafts").exists()


def test_change_hold_reads_the_names_file_the_release_names(tmp_path, capsys):
    """The local copy of the names file is held to the release's SHA-256 before a barcode is looked up in it; a change
    that holds nothing by hand does not read it."""
    data, *runs = runs_over_a_release(tmp_path)
    found = local_release(data)
    names = data / found.files["names"].key
    names.write_bytes(names_file([reading(code(n)) for n in (7, 8)], date(2026, 11, 2)))      # changed since the put
    capsys.readouterr()
    assert drafted("change", data, *runs, "--hold", code(7)) == 1
    assert f"{names}: its SHA-256 is not release 2026-12-01.1's" in capsys.readouterr().err
    assert not (data / "names" / "drafts").exists()
    names.unlink()
    assert drafted("change", data, *runs, "--off") == 0
    assert draft_of(data).held == found.held and not draft_of(data).names_on


@pytest.mark.parametrize("command", HELD_ALREADY)
def test_a_barcode_held_and_shown_by_one_command_is_refused(tmp_path, capsys, command):
    data, *runs = runs_over_a_release(tmp_path)
    csv_file = tmp_path / "review.csv"
    csv_file.write_text(f"barcode,decision\n{code(8)},show\n")
    capsys.readouterr()
    assert drafted(command, data, *runs, "--unhold", csv_file, "--hold", code(7), "--hold", code(8)) == 1
    said = capsys.readouterr()
    assert f"--hold and the --unhold file's show both name '{code(8)}'; nothing was written" in said.err
    assert said.out == "" and not (data / "names" / "drafts").exists()
    csv_file.write_text(f"barcode,decision\n{code(8)},hold\n")                  # the two agree
    assert drafted(command, data, *runs, "--unhold", csv_file, "--hold", code(8)) == 0
    assert draft_of(data).held == tuple(code(n) for n in HELD_ALREADY[command])


def test_make_keeps_the_fingerprints_by_role(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    assert make(data, shown, brands) == 0
    assert draft_of(data).fingerprints == {"shown": {**FROZEN, "model": OPUS}, "brands": {**FROZEN, "model": SONNET}}
    for folder, role in ((shown, "shown"), (brands, "brands")):
        record = json.loads((folder / "record.json").read_text())
        assert draft_of(data).fingerprints[role] == {"prompt": record["sha256"]["prompt"],
                                                     "schema": record["sha256"]["schema"], "model": record["model"]}


def test_make_refuses_a_shown_run_before_its_merge_and_a_file_outside_data(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    check_of_the_runs(shown, brands)                     # made of the snapshot's copy, which the merge writes
    for name in ("names.jsonl", "snapshot.jsonl.gz"):
        (shown / name).unlink()
    assert make(data, shown, brands) == 1
    assert "merge first" in capsys.readouterr().err
    merge_into(shown, None, data / LIVING_SNAPSHOT)
    outside = tmp_path / "scorecard.json"
    outside.write_bytes(a_scorecard(data).read_bytes())
    assert make(data, shown, brands, "--scorecard", outside) == 1
    assert "not under --data" in capsys.readouterr().err
    assert not (data / "names" / "drafts").exists()


@pytest.mark.parametrize("command", ["make", "change"])
def test_a_release_names_a_scorecard_at_its_own_path_alone(tmp_path, capsys, command):
    """A release's scorecard is locked with it, so a file of another form (a scoring, say), or a scorecard that is not
    where it was made, is refused by both commands, with nothing written."""
    data, shown, brands = merged_runs(tmp_path)
    base = data / "names" / "releases" / "2026-12-02.1.json"
    base.parent.mkdir(parents=True)
    base.write_bytes(release_body(a_release()))

    def named(path) -> int:
        if command == "make":
            return make(data, shown, brands, "--scorecard", path, now=LATER)
        return release(data, "change", base, "--scorecard", path, now=LATER)

    scoring = data / "names" / "scorings" / "2026-12-02" / "233000Z-score-ab12.json"
    scoring.parent.mkdir(parents=True)
    scoring.write_text(json.dumps({"id": "233000Z-score-ab12", "made": NOW.isoformat(), "half": "held_out"}))
    good, elsewhere = a_scorecard(data), data / "names" / "scorecards" / "233000Z-scorecard-ab12.json"
    elsewhere.write_bytes(good.read_bytes())
    for path, says in ((scoring, "not a scorecard, as names scorecard make writes one"),
                       (a_scorecard(data, "233100Z-scorecard-cd34", id="233100Z-score-cd34"), "not a scorecard, as"),
                       (elsewhere, f"not at {ref(data, good).key} under --data, where names scorecard make wrote it")):
        capsys.readouterr()
        assert named(path) == 1
        out, err = capsys.readouterr()
        assert err.startswith(f"{path}: {says}") and err.endswith("; nothing was written\n") and out == ""
        assert not (data / "names" / "drafts").exists()
    assert named(good) == 0 and draft_of(data, "2026-12-03").files["scorecard"] == ref(data, good)


# the commands

def test_the_merge_command(tmp_path, capsys):
    data, shown, _ = setup(tmp_path)
    assert release(data, "merge", shown) == 0
    assert (f"{shown / 'names.jsonl'}: 3 readings, this run's 3 over no earlier release; 0 lines failing a check left "
            "out; the snapshot it read copied beside it") in capsys.readouterr().out
    previous_release(data, [reading(code(1), en="Old name"), reading(code(7))])
    assert release(data, "merge", shown) == 0
    out = capsys.readouterr().out
    assert f"{shown / 'names.jsonl'}: 4 readings, this run's 3 over release 2026-12-01.1's 2" in out
    found = read_names_file((shown / "names.jsonl").read_bytes(), dict.fromkeys(code(n) for n in (1, 2, 3, 7)))
    assert set(found.readings) == {code(1), code(2), code(3), code(7)} and found.readings[code(1)].en == "Peanut snack"
    assert (shown / "snapshot.jsonl.gz").read_bytes() == (data / LIVING_SNAPSHOT).read_bytes()


def test_the_put_run_command(tmp_path, capsys):
    data, shown, _ = merged_runs(tmp_path)
    store, asked = MemoryStore(), []
    assert release(data, "put-run", shown, store=store, asked=asked) == 0
    assert asked == [({}, tmp_path / "scripts" / "local.env")]        # the main checkout's, beside --data
    out = capsys.readouterr().out
    assert sorted(store.objects) == sorted(f"names/runs/2026-12-02/{shown.name}/{name}" for name in TYPES)
    assert all(f"{key} {sha(stored.body)}" in out for key, stored in store.objects.items())
    tuning = a_run(data, "compare", OPUS, made=NOW + timedelta(minutes=2), tag="c003", products="tuning")
    assert release(data, "put-run", tuning, store=store) == 1
    assert "a tuning run, which stays on the Mac" in capsys.readouterr().err


def test_the_held_command(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    assert release(data, "held", shown, brands) == 0
    assert capsys.readouterr().out.splitlines() == [
        "2 held: both runs name a brand, and the two differ once normalised", code(1), code(2)]


def test_the_make_command(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    scorecard = a_scorecard(data)
    assert make(data, shown, brands, "--scorecard", scorecard) == 0
    path = data / "names" / "drafts" / "2026-12-02.json"                # the Israel day it was made
    assert f"the draft {path}" in capsys.readouterr().out
    draft = read_release(path.read_bytes())
    assert draft == ReleaseFile(
        id="2026-12-02.1", schema=SCHEMA_VERSION, names_on=True, shown=False, held=(code(1), code(2)),
        files={"names": ref(data, shown / "names.jsonl"), "snapshot": ref(data, shown / "snapshot.jsonl.gz"),
               "records": [ref(data, shown / "record.json"), ref(data, brands / "record.json")],
               "answers": [ref(data, shown / "answers.jsonl.gz"), ref(data, brands / "answers.jsonl.gz")],
               "readings": [ref(data, shown / "readings.jsonl"), ref(data, brands / "readings.jsonl")],
               "scorecard": ref(data, scorecard)},
        fingerprints={"shown": {**FROZEN, "model": OPUS}, "brands": {**FROZEN, "model": SONNET}},
        made_at=NOW.isoformat(), base=None)
    assert make(data, shown, brands) == 0
    assert "scorecard" not in draft_of(data).files


def test_put_gives_the_release_an_id_from_the_upload_s_time_not_the_draft_s(tmp_path):
    data, shown, brands = merged_runs(tmp_path)
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    assert make(data, shown, brands) == 0
    draft = data / "names" / "drafts" / "2026-12-02.json"
    assert read_release(draft.read_bytes()).id == "2026-12-02.1"          # the id the made day would give
    assert release(data, "put", draft, store=store, now=LATER) == 0
    assert sorted(store._keys("names/releases/")) == ["names/releases/2026-12-03.1.json"]
    assert read_release(store.objects["names/releases/2026-12-03.1.json"].body).id == "2026-12-03.1"


def test_the_put_command(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    assert make(data, shown, brands) == 0
    capsys.readouterr()
    assert release(data, "put", data / "names" / "drafts" / "2026-12-02.json", store=store, now=LATER) == 0
    key = "names/releases/2026-12-03.1.json"
    local = data / key
    assert f"put {key}, locked; the draft's id 2026-12-02.1 is not used; its copy in {local}" in capsys.readouterr().out
    assert local.read_bytes() == store.objects[key].body
    assert lock_of(store, key) == ("GOVERNANCE", LATER + timedelta(days=RETENTION_DAYS))
    assert local_release(data).id == "2026-12-03.1"


def test_put_refuses_a_draft_not_made_over_the_newest_release(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    assert make(data, shown, brands) == 0
    first = data / "names" / "drafts" / "2026-12-02.json"
    kept = first.read_bytes()
    assert release(data, "put", first, store=store, now=LATER) == 0
    first.write_bytes(kept)
    assert release(data, "put", first, store=store, now=LATER) == 1          # made over none; 2026-12-03.1 is stored
    assert ("the archive's newest release is 2026-12-03.1, and the draft was made over none"
            in capsys.readouterr().err)
    assert sorted(store._keys("names/releases/")) == ["names/releases/2026-12-03.1.json"]
    assert make(data, shown, brands, now=LATER) == 0
    assert draft_of(data, "2026-12-03").base == "2026-12-03.1"
    assert release(data, "put", data / "names" / "drafts" / "2026-12-03.json", store=store, now=LATER) == 0
    assert sorted(store._keys("names/releases/")) == ["names/releases/2026-12-03.1.json",
                                                      "names/releases/2026-12-03.2.json"]
    store.put_record("names/releases/notes.txt", b"a stray object\n", LATER)
    assert release(data, "put", data / "names" / "drafts" / "2026-12-03.json", store=store, now=LATER) == 1
    assert "names/releases/notes.txt: not a release file's key" in capsys.readouterr().err


def test_put_refuses_a_draft_naming_a_run_in_another_role(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    assert make(data, shown, brands) == 0
    path = data / "names" / "drafts" / "2026-12-02.json"
    draft = read_release(path.read_bytes())
    swapped = replace(draft, files={**draft.files, "records": draft.files["records"][::-1]})     # a hand edit
    path.write_bytes(release_body(swapped))
    assert release(data, "put", path) == 1                     # refused before the archive is asked
    assert (f"{brands.relative_to(data).as_posix()}/record.json: a run of role brands, named as the release's shown "
            "run") in capsys.readouterr().err
    path.write_bytes(release_body(draft))
    (brands / "record.json").write_text((brands / "record.json").read_text() + " ")
    assert release(data, "put", path) == 1
    assert "record.json: its SHA-256 is not the release's" in capsys.readouterr().err


def test_put_refuses_a_draft_whose_fingerprints_are_not_its_records(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    assert make(data, shown, brands) == 0
    path = data / "names" / "drafts" / "2026-12-02.json"
    draft = read_release(path.read_bytes())
    for role, folder, mark in ((SHOWN, shown, "model"), (BRANDS, brands, "prompt"), (SHOWN, shown, "schema")):
        marks = {**draft.fingerprints[role], mark: "0" * 64}                                  # a hand edit
        path.write_bytes(release_body(replace(draft, fingerprints={**draft.fingerprints, role: marks})))
        assert release(data, "put", path) == 1                 # refused before the archive is asked
        assert (f"{folder.relative_to(data).as_posix()}/record.json: the release's {role} fingerprints are not this "
                "record's prompt, schema and model; nothing was put") in capsys.readouterr().err
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    path.write_bytes(release_body(draft))
    assert release(data, "put", path, store=store, now=LATER) == 0      # the draft as made is put


def test_the_change_command(tmp_path, capsys):
    data, shown, brands = merged_runs(tmp_path)
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, NOW)
    assert make(data, shown, brands) == 0
    assert release(data, "put", data / "names" / "drafts" / "2026-12-02.json", store=store, now=LATER) == 0
    base = data / "names" / "releases" / "2026-12-03.1.json"
    csv_file = tmp_path / "review.csv"
    csv_file.write_text(f"barcode,decision\n{code(1)},show\n")
    capsys.readouterr()
    assert release(data, "change", base, "--unhold", csv_file, "--hold", code(3), "--off", now=LATER) == 0
    path = data / "names" / "drafts" / "2026-12-03.json"
    assert f"the draft {path}" in capsys.readouterr().out
    draft = read_release(path.read_bytes())
    assert draft == replace(read_release(base.read_bytes()), id="2026-12-03.2", base="2026-12-03.1",
                            held=(code(2), code(3)), names_on=False, made_at=LATER.isoformat())
    assert release(data, "put", path, store=store, now=LATER) == 0
    put = read_release(store.objects["names/releases/2026-12-03.2.json"].body)
    assert put.files == read_release(base.read_bytes()).files            # over the same names file
    for argv in (("--unhold", csv_file), ("--hold", code(3)), ("--off",)):
        assert release(data, "change", base, *argv, now=LATER) == 0
        changes = {"--unhold": {"held": (code(2),)}, "--hold": {"held": (code(1), code(2), code(3))},
                   "--off": {"names_on": False}}[argv[0]]
        assert draft_of(data, "2026-12-03") == replace(read_release(base.read_bytes()), id="2026-12-03.3",
                                                       base="2026-12-03.1", made_at=LATER.isoformat(), **changes)
    csv_file.write_text(f"barcode,decision\n{code(3)},show\n")
    assert release(data, "change", base, "--unhold", csv_file, now=LATER) == 1
    assert f"{code(3)} is not held" in capsys.readouterr().err


def test_change_adds_a_scorecard_and_changes_nothing_else(tmp_path):
    """The scorecard's key and SHA-256 join the release's files: the same files, held list and flags otherwise, with
    the command's other changes when it makes any."""
    data = tmp_path / "data"
    base = data / "names" / "releases" / "2026-12-02.1.json"
    base.parent.mkdir(parents=True)
    scorecard = a_scorecard(data)
    for shown in (True, False):
        found = a_release(shown=shown)
        base.write_bytes(release_body(found))
        added = replace(found, id="2026-12-03.1", base="2026-12-02.1", made_at=LATER.isoformat(),
                        files={**found.files, "scorecard": ref(data, scorecard)})
        assert release(data, "change", base, "--scorecard", scorecard, now=LATER) == 0
        assert draft_of(data, "2026-12-03") == added
        assert release(data, "change", base, "--scorecard", scorecard, "--off", now=LATER) == 0
        assert draft_of(data, "2026-12-03") == replace(added, names_on=False)


def test_change_refuses_a_scorecard_over_a_release_that_names_another(tmp_path, capsys):
    """`changed`'s own rule, in plain words. Every other refusal keeps its own, a scorecard given or not: an id not
    later than a stored one, and a file in the releases' folder that is no release."""
    data = tmp_path / "data"
    base = data / "names" / "releases" / "2026-12-02.1.json"
    base.parent.mkdir(parents=True)
    first, second = a_scorecard(data), a_scorecard(data, "233100Z-scorecard-cd34")
    base.write_bytes(release_body(a_release(files={**a_release().files, "scorecard": ref(data, first)})))
    assert release(data, "change", base, "--scorecard", second, now=LATER) == 1
    assert capsys.readouterr().err == (f"{base}: it names a scorecard already, and a changed release replaces no file "
                                       "and leaves none out (scorecard); nothing was written\n")
    assert not (data / "names" / "drafts").exists()
    base.write_bytes(release_body(a_release()))
    for name, says in (("2026-12-04.1", "2026-12-03.1 is not later than every stored release (2026-12-04.1 stored); "
                                        "nothing was written or put\n"),
                       ("a copy", "'a copy': not a release id, YYYY-MM-DD.N\n")):
        path = base.parent / f"{name}.json"
        path.write_bytes(b"another file")
        for given in (("--scorecard", second), ("--off",)):
            assert release(data, "change", base, *given, now=LATER) == 1
            assert capsys.readouterr().err == says
        path.unlink()
    assert not (data / "names" / "drafts").exists()


def test_a_change_never_shows_a_release_and_one_over_a_shown_release_stays_shown(tmp_path, capsys):
    """A release file does not say whether a check was made, so only `make`, which reads the check, shows one."""
    data = tmp_path / "data"
    base = data / "names" / "releases" / "2026-12-02.1.json"
    base.parent.mkdir(parents=True)
    base.write_bytes(release_body(a_release()))
    with pytest.raises(SystemExit) as stopped:
        release(data, "change", base, "--shown", now=LATER)
    assert stopped.value.code == 2 and "unrecognized arguments: --shown" in capsys.readouterr().err
    assert not (data / "names" / "drafts").exists()
    for shown in (True, False):
        base.write_bytes(release_body(a_release(shown=shown)))
        assert release(data, "change", base, "--off", now=LATER) == 0
        assert draft_of(data, "2026-12-03") == a_release(id="2026-12-03.1", base="2026-12-02.1", shown=shown,
                                                         names_on=False, made_at=LATER.isoformat())


def test_the_show_command(tmp_path, capsys):
    data = tmp_path / "data"
    found = a_release(base="2026-12-01.1")
    path = tmp_path / "release.json"
    path.write_bytes(release_body(found))
    assert release(data, "show", path) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == ("release 2026-12-02.1: names on, search-only, 2 held; made 2026-12-01T23:30:00+00:00 over "
                        "2026-12-01.1")
    assert lines[1:] == [f"{name}: {item.key} {item.sha256}" for name in sorted(found.files)
                         for item in (found.files[name] if isinstance(found.files[name], list)
                                      else [found.files[name]])]
    path.write_bytes(release_body(replace(found, names_on=False, shown=True, base=None)))
    assert release(data, "show", path) == 0
    assert capsys.readouterr().out.splitlines()[0] == ("release 2026-12-02.1: names off, shown, 2 held; made "
                                                       "2026-12-01T23:30:00+00:00 over no earlier release")
    path.write_bytes(b"{}\n")
    assert release(data, "show", path) == 1
    assert "not a release file" in capsys.readouterr().err
