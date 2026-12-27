"""The check (docs/product-names-second-try.md, "B. Keep the names and hold back the doubtful ones"): the instructions
as the trial sent them, which names are checked, the check as a run of the batch, what it holds back, and the release
that takes it.

The runs are made by the batch's own code against the batch tests' stand-in client, as the release tests' are, the check
through `names batch --role check` itself where its rules are the command's. No test calls the API, the network, the
login keychain or AWS: a command given no client stops the test, and so does one that asks for the archive. Products,
names and answers are synthetic, and every time is fixed."""
import hashlib
import json
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from collector.store import MemoryStore
from names import check as names_check
from names.__main__ import SNAPSHOT as LIVING_SNAPSHOT
from names.__main__ import main
from names.batch import NAMING, BadReadings, Refused, collect, read_readings, request, reserve, run, waiting
from names.check import (CHECK_SCHEMA, CHECK_SYSTEM, CHECKING, EFFORT, FROZEN_CHECK_PROMPT_SHA256,
                         FROZEN_CHECK_SCHEMA_SHA256, JOIN, MAX_TOKENS, check_of, check_turn, checking, fingerprints,
                         held_back, to_check, words)
from names.inputs import MAKER, NAME, Seen, Snapshot, given, read_snapshot, write_snapshot
from names.prompt import FROZEN_PROMPT_SHA256, user_turn
from names.release import ReleaseRefused, held, make_release, merge_into, put_run, read_release, run_of
from shopper.readings import Reading, ReadingInput
from test_names_batch import (ANSWER, COMMIT, COUNTED, DAY, OPUS, SHARED, SONNET, WORKSPACE, FakeClient, Lost, Saves,
                              Sleeps, code, first_collected, lines_of, message, no_key, record_of, snap, succeeded)

NOW = datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc)       # 01:30 on 2 December in Israel
CHECKED = NOW + timedelta(minutes=5)
TRIAL_SYSTEM_SHA256 = "156172d7402239423cc03c7cda33a407d0abcfa6c332b44c9acb920f4b0c2991"
REFUSAL = {"type": "succeeded", "message": message(None, stop="refusal")}
# Each product's English name from the shown run and from the brands run; None for an answer refused, so no reading.
NAMED = {1: ("Peanut snack in a pack", "Peanut snack"),     # the same words
         2: ("Salted peanut snacks", "Peanut snack, salted"),   # the same once a plural is taken off, in another order
         3: ("Colored lollipops", "Colored bowls"), 4: ("Date cookies", None), 5: ("Peanut bar", "Peanut snack"),
         6: (None, "Peanut snack"), 7: ("Frozen yogurt", "Yogurt"), 8: ("Shual rolled oats", "Rolled oats"),
         9: ("Vintage markers", "Vintage bowls")}
HELD = 5                                                     # both runs name a brand of it, and the two differ
IN_DOUBT = [code(n) for n in (3, 4, 7, 8, 9)]
# Products a later pair of runs reads, as NAMED: 10 and 11 in doubt.
ADDED = {10: ("Herbal tea", "Herbal coffee"), 11: ("Rice cakes", "Rice crackers"), 12: ("Olive oil", "Olive oil")}


def said(verdict, note="synthetic", **kwargs) -> dict:
    return succeeded({"note": note, "verdict": verdict}, **kwargs)


# A check's results: one doubtful, one refused, one with a verdict that is none of the two, and two that fit.
RESULTS = {code(3): said("doubtful"), code(4): said("fits"), code(7): REFUSAL, code(8): said("unsure"),
           code(9): said("fits")}
ALL_FIT = {barcode: said("fits") for barcode in IN_DOUBT}


@pytest.fixture(autouse=True)
def no_arn(monkeypatch):
    """A command whose archive stand-in was forgotten stops with NoArn, never a put."""
    monkeypatch.delenv("GROCERY_AWS_ARN", raising=False)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def names_run(data, role, model, made, tag, column, named=NAMED, inputs=None) -> Path:
    """A run of the products of `named` made by the batch's own code, each answer its name there in `column`; `inputs`
    the snapshot it reads, those products' alone when not given."""
    answers = {}
    for n, names in named.items():
        brand = ("אסם", "במבה")[column] if n == HELD else ""
        answers[code(n)] = REFUSAL if names[column] is None else succeeded(
            {**ANSWER, "en": names[column], "brand": brand}, model=model)
    folder = data / "names" / "runs" / "2026-12-02" / f"{made:%H%M%S}Z-batch-{tag}"
    run(FakeClient(answers), sorted(answers), inputs or snap(named), model, role, Decimal("5"), folder, lambda: made,
        commit=COMMIT, clean=True, read_all=True, sleep=Sleeps(), arguments={"products": "all", "role": role})
    return folder


def setup(tmp_path):
    """--data with a shown run, merged, and a brands run over one snapshot, and a living snapshot grown since."""
    data = tmp_path / "data"
    living = data / LIVING_SNAPSHOT
    living.parent.mkdir(parents=True)
    living.write_bytes(write_snapshot(snap(NAMED)))
    shown = names_run(data, "shown", OPUS, NOW, "a001", 0)
    brands = names_run(data, "brands", SONNET, NOW + timedelta(minutes=1), "b002", 1)
    merge_into(shown, None, living)
    later = snap(NAMED).seen
    living.write_bytes(write_snapshot(Snapshot(
        {**later, code(3): tuple(sorted([*later[code(3)], Seen(NAME, "שם מאוחר", DAY, "osherad")]))})))
    return data, shown, brands


def a_check(shown, brands, results=None, *, made=CHECKED, tag="e005", fake=None, question=None, max_usd=Decimal("5"),
            **kwargs) -> Path:
    """A check run of the two runs' names, made by the batch's own code beside them: `results` by barcode, RESULTS when
    not given."""
    results = RESULTS if results is None else results
    if fake is None:
        fake = FakeClient(results)
    folder = shown.parent / f"{made:%H%M%S}Z-batch-{tag}"
    run(fake, sorted(results), read_snapshot((shown / "snapshot.jsonl.gz").read_bytes()), OPUS, "check", max_usd,
        folder, lambda: made, commit=COMMIT, clean=True, sleep=Sleeps(), arguments={"role": "check"},
        question=question or checking(run_of(shown, "shown"), run_of(brands, "brands")), **kwargs)
    return folder


def nowhere(environ, local_env):
    raise AssertionError("the archive was asked")


def names(data, *argv, connect=no_key, archive=nowhere, now=CHECKED, head=COMMIT) -> int:
    return main(["--data", str(data), *map(str, argv)], environ={}, archive=archive, now=lambda: now,
                head=lambda path: head, status=lambda path, paths=(): "", connect=connect, sleep=Sleeps())


def check_argv(shown, brands, *more) -> tuple:
    return ("batch", "--role", "check", "--checks", shown, "--against", brands, "--model", "opus", *more)


def newest_run(data) -> Path:
    return sorted((data / "names" / "runs" / "2026-12-02").iterdir())[-1]


def edit_record(folder: Path, change) -> None:
    record = record_of(folder)
    change(record)
    (folder / "record.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def edit_lines(folder: Path, change) -> None:
    lines = lines_of(folder / "readings.jsonl")
    for line in lines:
        change(line)
    (folder / "readings.jsonl").write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines),
                                           encoding="utf-8")


def of(run_dir: Path) -> dict:
    """What a check's record says of a run it reads."""
    return {"run": run_dir.name, "readings_sha256": sha((run_dir / "readings.jsonl").read_bytes())}


# the instructions

def test_the_instructions_are_the_trial_s_and_frozen():
    assert sha(CHECK_SYSTEM.encode()) == TRIAL_SYSTEM_SHA256                # as the trial's record of Opus's arm has it
    assert (EFFORT, MAX_TOKENS) == ("medium", 1024)
    assert CHECK_SCHEMA == {"type": "object", "properties": {
        "note": {"type": "string"}, "verdict": {"type": "string", "enum": ["fits", "doubtful"]}},
        "required": ["note", "verdict"], "additionalProperties": False}
    asked = json.dumps({"effort": "medium", "max_tokens": 1024, "system": CHECK_SYSTEM}, sort_keys=True,
                       ensure_ascii=False)
    assert fingerprints(OPUS) == {"prompt": sha(asked.encode()),
                                  "schema": sha(json.dumps(CHECK_SCHEMA, sort_keys=True).encode()), "model": OPUS}
    assert (FROZEN_CHECK_PROMPT_SHA256, FROZEN_CHECK_SCHEMA_SHA256) == (
        fingerprints(OPUS)["prompt"], fingerprints(OPUS)["schema"]), (
        "CHECK_SYSTEM, EFFORT, MAX_TOKENS or CHECK_SCHEMA changed after the freeze: a changed check means a new check "
        "run and a fresh read of 200 names; pin its fingerprints in names.check only with them")


def test_the_user_turn_is_the_input_with_the_english_name_last():
    both = ReadingInput(("במבה 80 גר", "BAMBA"), ("אסם",))
    assert check_turn(both, "Bamba “peanut” snack") == (
        '{"names": ["במבה 80 גר", "BAMBA"], "manufacturer": ["אסם"], "en": "Bamba “peanut” snack"}')
    alone = ReadingInput(("במבה",), ())
    assert check_turn(alone, "Bamba") == json.dumps({**json.loads(user_turn(alone)), "en": "Bamba"}, ensure_ascii=False)


# which names

def test_the_words_of_a_name():
    assert JOIN == {"with", "and", "of", "the", "in", "a", "for", "pack", "x"}
    assert words("Goat Milk yogurt, with poppy-seeds") == {"goat", "milk", "yogurt", "poppy", "seed"}
    assert words("Berries 3 x 25 pack of the glasses") == {"berr", "glass"}         # one ending each, the longest
    assert words("Packs for a party") == {"pack", "party"}                          # joining words as written alone
    assert words("M&M's 7") == set() == words("")                                   # two letters or more


def reading(barcode, en, brand="") -> Reading:
    return Reading(barcode, en, (), brand, None)


def test_the_names_to_check_are_those_whose_words_differ_or_with_nothing_to_compare():
    shown = {code(n): reading(code(n), en, "אסם" if n == HELD else "") for n, (en, _) in NAMED.items() if en}
    brands = {code(n): reading(code(n), en, "במבה" if n == HELD else "") for n, (_, en) in NAMED.items() if en}
    assert held(shown, brands) == [code(HELD)]
    assert to_check(dict(reversed(shown.items())), brands) == IN_DOUBT              # sorted, whatever the runs' order


# the run

def test_a_check_is_a_run_of_the_batch(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    fake = FakeClient(RESULTS)
    assert names(data, *check_argv(shown, brands, "--max-usd", "5", "--slice", "3"), connect=lambda: fake) == 0
    assert fake.created() == [IN_DOUBT[:3], IN_DOUBT[3:]]
    folder, inputs = newest_run(data), snap(NAMED)                # the shown run's inputs, not the grown snapshot's
    assert f"the run's folder: {folder}\n" in capsys.readouterr().out
    turns = {barcode: json.dumps({**json.loads(user_turn(given(inputs, barcode))), "en": NAMED[int(barcode[-2:])][0]},
                                 ensure_ascii=False) for barcode in IN_DOUBT}
    asked = lines_of(folder / "requests.jsonl")
    assert asked == [{"custom_id": barcode, "params": {
        "model": OPUS, "max_tokens": 1024,
        "system": [{"type": "text", "text": CHECK_SYSTEM, "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
        "messages": [{"role": "user", "content": turns[barcode]}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": CHECK_SCHEMA}}}}
        for barcode in IN_DOUBT]
    assert [made for sent in fake.sent.values() for made in sent] == asked
    # the part every request shares is the check's own
    shared = [call[1] for call in fake.calls if call[0] == "raw count"]
    assert len(shared) == 2 and all(params == {**{key: value for key, value in asked[0]["params"].items()
                                                  if key != "max_tokens"},
                                               "messages": [{"role": "user", "content": "{}"}]} for params in shared)
    # a line an answer of the check's form, the other dropped and counted; a refused one gives none
    marks = fingerprints(OPUS)
    assert lines_of(folder / "readings.jsonl") == [
        {"barcode": barcode, "role": "check", "answer": {"note": "synthetic", "verdict": verdict},
         "fingerprints": {"input": sha(turns[barcode].encode()), **marks}}
        for barcode, verdict in ((code(3), "doubtful"), (code(4), "fits"), (code(9), "fits"))]
    record = record_of(folder)
    assert (record["role"], record["model"], record["ended"], record["sent"]) == ("check", OPUS, "sent", 5)
    assert record["checks"] == of(shown) and record["against"] == of(brands)
    assert record["verdicts"] == {"fits": 2, "doubtful": 1}
    assert record["dropped_answers"] == 1 and list(record["dropped"].values()) == [1]
    assert {outcome: n for outcome, n in record["outcomes"].items() if n} == {"succeeded": 4, "refused": 1}
    assert record["sha256"]["snapshot"] == record_of(shown)["sha256"]["snapshot"] == sha(
        (shown / "snapshot.jsonl.gz").read_bytes())
    assert (record["sha256"]["prompt"], record["sha256"]["schema"]) == (marks["prompt"], marks["schema"])
    assert record["arguments"] == {"model": "opus", "products": None, "max_usd": "5", "role": "check", "slice": 3,
                                   "dry_run": False, "read_all": False, "last_readings": [],
                                   "checks": str(shown), "against": str(brands)}
    assert sorted(path.name for path in folder.iterdir()) == ["answers.jsonl.gz", "batches.json", "lock",
                                                              "readings.jsonl", "record.json", "requests.jsonl"]


BAD_ANSWERS = {"no note": {"verdict": "fits"}, "a field more": {"note": "", "verdict": "fits", "en": "x"},
               "a note that is no string": {"note": None, "verdict": "fits"},
               "another verdict": {"note": "", "verdict": "Fits"},
               "a verdict that is no string": {"note": "", "verdict": ["fits"]}, "a list": ["note", "verdict"],
               "a string": "fits"}


@pytest.mark.parametrize("name", BAD_ANSWERS)
def test_an_answer_of_another_form_is_dropped_counted_and_holds_the_name(tmp_path, name):
    _, shown, brands = setup(tmp_path)
    folder = a_check(shown, brands, {**ALL_FIT, code(3): succeeded(BAD_ANSWERS[name])})
    record = record_of(folder)
    assert [line["barcode"] for line in lines_of(folder / "readings.jsonl")] == IN_DOUBT[1:]
    assert record["dropped_answers"] == 1 and record["verdicts"] == {"fits": 4, "doubtful": 0}
    assert record["dropped"] == {"answer: not an object of a note and a verdict, fits or doubtful": 1}
    assert held_back(check_of(folder, run_of(shown, "shown"), run_of(brands, "brands"))) == {code(3)}


def test_the_dry_run_of_a_check_assumes_the_trial_s_output(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    before = sorted(shown.parent.iterdir())
    fake = FakeClient(count=174_700)
    assert names(data, *check_argv(shown, brands, "--dry-run"), connect=lambda: fake) == 0
    tokens = Decimal(174_700)
    estimate = 5 * (tokens * (Decimal("0.94") * Decimal("0.10") + Decimal("0.02") * 4 + Decimal("0.04") * 2)
                    + 167 * 10) / 1_000_000
    no_cache = 5 * (SHARED * 4 + (tokens - SHARED) * 2 + 167 * 10) / 1_000_000
    assert capsys.readouterr().out == (
        f"5 products to read, 873,500 input tokens counted: about ${estimate:.2f} at the trial's cache pattern, "
        f"${no_cache:.2f} with no cache hit; a reserve of ${5 * reserve(174_700, OPUS):.2f}; the workspace that pays, "
        f"as the counting endpoint names it: {WORKSPACE}; nothing was sent\n")
    assert fake.created() == [] and sorted(shown.parent.iterdir()) == before
    found = run(FakeClient(), IN_DOUBT, snap(NAMED), OPUS, "check", None, tmp_path / "none", lambda: NOW, commit=COMMIT,
                clean=True, dry_run=True, question=checking(run_of(shown, "shown"), run_of(brands, "brands"))).figures
    few = Decimal(COUNTED)
    assert found.estimate == 5 * (few * (Decimal("0.94") * Decimal("0.10") + Decimal("0.02") * 4 + Decimal("0.04") * 2)
                                  + 167 * 10) / 1_000_000


def test_the_reserve_is_the_question_s_own_max_tokens(tmp_path):
    """At today's freeze both questions ask for 1,024, so a longer one shows which is reserved."""
    longer = replace(NAMING, max_tokens=4096)
    one = (4096 * 10 + COUNTED * Decimal("1.05") * 4) / 1_000_000
    assert reserve(COUNTED, OPUS, longer) == one > reserve(COUNTED, OPUS)
    _, shown, brands = setup(tmp_path)
    question = replace(checking(run_of(shown, "shown"), run_of(brands, "brands")), max_tokens=4096)
    fake = FakeClient(RESULTS)
    folder = a_check(shown, brands, fake=fake, question=question, max_usd=2 * one)
    assert [len(products) for products in fake.created()] == [2, 1, 1, 1]              # each slice under what is left
    assert {made["params"]["max_tokens"] for sent in fake.sent.values() for made in sent} == {4096}
    assert record_of(folder)["ended"] == "sent"
    short = a_check(shown, brands, tag="e006", fake=FakeClient(RESULTS), question=question,
                    max_usd=one - Decimal("1e-9"))
    assert record_of(short)["ended"].startswith(f"stopped: the next product's reserve, ${one}")
    dry = run(FakeClient(), IN_DOUBT, snap(NAMED), OPUS, "check", None, tmp_path / "none", lambda: NOW, commit=COMMIT,
              clean=True, dry_run=True, question=question)
    assert dry.figures.reserve == 5 * one


# the refusals before anything is sent: `no_key` fails the test when the key is asked for

def test_a_check_takes_two_runs_and_nothing_of_a_names_run(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    before = sorted(shown.parent.iterdir())
    for more in (["--products", "all"], ["--read-all"]):
        for how in (["--max-usd", "5"], ["--dry-run"]):
            assert names(data, *check_argv(shown, brands, *how, *more)) == 1
            assert ("--role check takes its products from --checks: no --products and no --read-all; nothing was "
                    "sent") in capsys.readouterr().err
    whole = {"--checks": shown, "--against": brands, "--model": "opus"}
    for left_out in whole:
        argv = [part for name, value in whole.items() if name != left_out for part in (name, value)]
        assert names(data, "batch", "--role", "check", "--max-usd", "5", *argv) == 1
        assert ("--role check needs --checks <shown run>, --against <brands run> and --model; nothing was sent"
                in capsys.readouterr().err)
    for role in ("shown", "brands", "compare", None):
        for given_run in (["--checks", shown], ["--against", brands]):
            argv = ["batch", "--model", "opus", "--products", "all", "--max-usd", "5", *given_run,
                    *(["--role", role] if role else [])]
            assert names(data, *argv) == 1
            assert "--checks and --against go with --role check alone; nothing was sent" in capsys.readouterr().err
    for given_run in (["--checks", shown], ["--against", brands]):
        assert names(data, "batch", "--collect", shown, *given_run) == 1
        assert "--collect takes only the run folder" in capsys.readouterr().err
    assert names(data, *check_argv(shown, brands)) == 1
    assert "no --max-usd" in capsys.readouterr().err
    assert sorted(shown.parent.iterdir()) == before


def test_a_check_reads_a_shown_run_and_a_brands_run_as_a_release_does(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    for runs, message_ in (((brands, shown), "a run of role brands, not shown"),
                           ((shown, shown), "a run of role shown, not brands")):
        assert names(data, *check_argv(*runs, "--max-usd", "5")) == 1
        assert message_ in capsys.readouterr().err
    edit_record(brands, lambda record: record.update(ended="waiting"))
    assert names(data, *check_argv(shown, brands, "--max-usd", "5")) == 1
    assert "the run ended 'waiting', not 'sent'" in capsys.readouterr().err


def test_a_check_reads_the_shown_run_s_own_snapshot(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    (shown / "snapshot.jsonl.gz").write_bytes((data / LIVING_SNAPSHOT).read_bytes())
    for how in (["--max-usd", "5"], ["--dry-run"]):
        assert names(data, *check_argv(shown, brands, *how)) == 1
        assert f"{shown / 'snapshot.jsonl.gz'}: its SHA-256 is not the run's record's" in capsys.readouterr().err


def test_a_check_takes_only_opus(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    for model in ("sonnet", "haiku"):
        for how in (["--max-usd", "5"], ["--dry-run"]):
            argv = [*check_argv(shown, brands, *how)]
            argv[argv.index("opus")] = model
            assert names(data, *argv) == 1
            assert f"a check run takes only --model opus ({OPUS})" in capsys.readouterr().err


@pytest.mark.parametrize("name, value, moved", [
    ("CHECK_SYSTEM", CHECK_SYSTEM + " One line more.", "prompt"), ("EFFORT", "low", "prompt"),
    ("MAX_TOKENS", 2048, "prompt"), ("CHECK_SCHEMA", {**CHECK_SCHEMA, "description": "a key more"}, "schema")])
def test_a_check_off_its_freeze_is_refused(tmp_path, monkeypatch, capsys, name, value, moved):
    data, shown, brands = setup(tmp_path)
    monkeypatch.setattr(names_check, name, value)
    for how in (["--max-usd", "5"], ["--dry-run"]):
        assert names(data, *check_argv(shown, brands, *how)) == 1
        err = capsys.readouterr().err
        assert f"a check run: the {moved} fingerprint is {fingerprints(OPUS)[moved]}, the frozen one " in err
        assert "pinned anew in names.check; nothing was sent" in err


def test_a_run_asks_its_own_role_s_question(tmp_path):
    """A check asked as a names run, or taken on as one, would drop every answer it paid for."""
    _, shown, brands = setup(tmp_path)
    question, fake = checking(run_of(shown, "shown"), run_of(brands, "brands")), FakeClient(RESULTS)
    for role, asked in (("check", NAMING), ("shown", question), ("compare", question)):
        with pytest.raises(Refused, match=f"a {role} run does not ask this question .*; nothing was sent"):
            run(fake, IN_DOUBT, snap(NAMED), OPUS, role, Decimal("5"), tmp_path / "run", lambda: NOW, commit=COMMIT,
                clean=True, read_all=True, question=asked)
    assert fake.calls == [] and not (tmp_path / "run").exists()
    fake.polls = 10 ** 6
    folder = a_check(shown, brands, fake=fake)
    before = len(fake.calls)
    with pytest.raises(Refused, match="a check run does not ask this question .*; nothing was sent"):
        collect(fake, waiting(folder, commit=COMMIT, clean=True), sleep=Sleeps())
    assert len(fake.calls) == before
    waiting(folder, commit=COMMIT, clean=True).lock.close()                           # let go, and still waiting


# a month's few products may leave no name in doubt (q90)

def test_a_check_with_no_name_in_doubt_makes_a_release(tmp_path, capsys):
    data, shown, _ = setup(tmp_path)
    alike = names_run(data, "brands", SONNET, NOW + timedelta(minutes=2), "c003", 0)       # the shown run's own words
    fake, store = FakeClient(), MemoryStore()
    assert names(data, *check_argv(shown, alike, "--max-usd", "5"), connect=lambda: fake) == 0
    assert fake.calls == [] and "0 of 0 products sent in 0 batches" in capsys.readouterr().out
    folder = newest_run(data)
    counts = f"the check {folder.name} ({OPUS}): 0 sent, 0 fits, 0 doubtful, 0 not finished, 0 never sent\n"
    assert names(data, "release", "held", shown, alike, "--check", folder) == 0
    assert capsys.readouterr().out.startswith(counts)
    assert names(data, "release", "make", "--shown-run", shown, "--brands-run", alike, "--check", folder,
                 "--shown") == 0
    assert capsys.readouterr().out.startswith(counts) and draft_of(data).held == ()
    assert names(data, "release", "put-run", folder, archive=lambda environ, local_env: store) == 0
    assert sorted(key.rpartition("/")[2] for key in store.objects) == ["answers.jsonl.gz", "readings.jsonl",
                                                                       "record.json"]


# --collect

def test_a_stopped_check_goes_on_and_holds_no_more_than_a_whole_one(tmp_path):
    data, shown, brands = setup(tmp_path)
    fake, five = FakeClient(ALL_FIT), Decimal("5")
    folder = a_check(shown, brands, ALL_FIT, fake=fake, max_usd=Decimal("0.018"))     # one name's reserve
    runs = run_of(shown, "shown"), run_of(brands, "brands")
    assert record_of(folder)["ended"].startswith("stopped: ") and fake.created() == [IN_DOUBT[:1]]
    with pytest.raises(ReleaseRefused, match="the run ended .stopped: "):
        check_of(folder, *runs)
    assert names(data, "batch", "--collect", folder, "--max-usd", five, connect=lambda: fake) == 0
    assert fake.created() == [IN_DOUBT[:1], IN_DOUBT[1:]]
    assert record_of(folder)["verdicts"] == {"fits": 5, "doubtful": 0} and held_back(check_of(folder, *runs)) == set()


def test_collect_takes_a_waiting_check_on(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    fake = FakeClient(RESULTS, polls=10 ** 6)
    assert names(data, *check_argv(shown, brands, "--max-usd", "5", "--slice", "2"), connect=lambda: fake) == 0
    folder = newest_run(data)
    assert f"names batch --collect {folder}" in capsys.readouterr().out and fake.created() == [IN_DOUBT[:2]]
    fake.polls = 0
    assert names(data, "batch", "--collect", folder, connect=lambda: fake) == 0
    assert fake.created() == [IN_DOUBT[:2], IN_DOUBT[2:4], IN_DOUBT[4:]]
    counted = [call[1]["system"][0]["text"] for call in fake.calls if call[0] == "raw count"]
    assert len(counted) == 3 and set(counted) == {CHECK_SYSTEM}
    record = record_of(folder)
    assert record["ended"] == "sent" and record["verdicts"] == {"fits": 2, "doubtful": 1}
    assert {line["role"] for line in lines_of(folder / "readings.jsonl")} == {"check"}
    assert held_back(check_of(folder, run_of(shown, "shown"), run_of(brands, "brands"))) == {code(3), code(7), code(8)}


def test_a_check_s_batch_collected_again_counts_each_verdict_once(tmp_path, monkeypatch):
    data, shown, brands = setup(tmp_path)
    fake = FakeClient(RESULTS)
    with monkeypatch.context() as patch:
        Saves(patch, first_collected, before=True)
        with pytest.raises(Lost):
            a_check(shown, brands, fake=fake)
    folder = newest_run(data)
    assert record_of(folder)["verdicts"] == {"fits": 0, "doubtful": 0} and len(lines_of(folder / "readings.jsonl")) == 3
    assert names(data, "batch", "--collect", folder, connect=lambda: fake) == 0
    assert record_of(folder)["verdicts"] == {"fits": 2, "doubtful": 1} and len(fake.created()) == 1
    assert len(lines_of(folder / "readings.jsonl")) == 3


# what a check holds back

def test_a_check_holds_back_every_name_it_does_not_say_fits(tmp_path):
    _, shown, brands = setup(tmp_path)
    runs = run_of(shown, "shown"), run_of(brands, "brands")
    unfinished = {code(1): said("fits", stop="max_tokens"), code(2): {"type": "expired"}, code(4): said("fits"),
                  code(5): {"type": "errored", "error": {"type": "error", "error": {"type": "api_error",
                                                                                    "message": "synthetic"}}},
                  code(7): {"type": "canceled"}}
    folder = a_check(shown, brands, {**RESULTS, **unfinished})
    assert record_of(folder)["outcomes"]["succeeded"] == 4
    assert held_back(check_of(folder, *runs)) == {code(n) for n in (1, 2, 3, 5, 7, 8)}          # all but 4 and 9
    assert held_back(check_of(a_check(shown, brands, ALL_FIT, tag="e006"), *runs)) == set()


def test_a_name_the_check_never_sent_is_held(tmp_path, monkeypatch, capsys):
    """A check of part of the names clears no more than the part: the names it never sent are held with those it doubts
    or did not finish, and counted apart."""
    data, shown, brands = setup(tmp_path)
    runs = run_of(shown, "shown"), run_of(brands, "brands")
    folder = a_check(shown, brands, {code(3): said("doubtful"), code(4): said("fits"), code(9): REFUSAL})
    assert held_back(check_of(folder, *runs)) == {code(n) for n in (3, 7, 8, 9)}                 # 7 and 8 never sent
    assert names(data, "release", "make", "--shown-run", shown, "--brands-run", brands, "--check", folder) == 0
    assert draft_of(data).held == tuple(code(n) for n in (3, HELD, 7, 8, 9))
    capsys.readouterr()
    assert names(data, "release", "held", shown, brands, "--check", folder) == 0
    assert capsys.readouterr().out.startswith(
        f"the check {folder.name} ({OPUS}): 3 sent, 1 fits, 1 doubtful, 1 not finished, 2 never sent\n")
    # which names are in doubt is asked now, not when the check ran: a rule changed since holds what it adds
    whole = a_check(shown, brands, ALL_FIT, tag="e006")
    assert held_back(check_of(whole, *runs)) == set()
    monkeypatch.setattr(names_check, "JOIN", JOIN - {"pack"})             # "Peanut snack in a pack" now differs
    assert held_back(check_of(whole, *runs)) == {code(1)}


def spoil(folder: Path, name: str) -> None:
    """A check run's files changed as `name` says, each its own reason to refuse it."""
    if name == "a run of another role":
        edit_record(folder, lambda record: record.update(role="compare"))
    elif name == "a run not sent":
        edit_record(folder, lambda record: record.update(ended="waiting"))
    elif name == "off the freeze":
        edit_record(folder, lambda record: record["sha256"].update(prompt=FROZEN_PROMPT_SHA256))
        edit_lines(folder, lambda line: line["fingerprints"].update(prompt=FROZEN_PROMPT_SHA256))
    elif name == "a schema off the freeze":
        edit_record(folder, lambda record: record["sha256"].update(schema="0" * 64))
        edit_lines(folder, lambda line: line["fingerprints"].update(schema="0" * 64))
    elif name == "a line of another model":
        edit_lines(folder, lambda line: line["fingerprints"].update(model=SONNET))
    elif name == "a line of another role":
        edit_lines(folder, lambda line: line.update(role="shown"))
    elif name == "an answer missing":
        edit_record(folder, lambda record: record["answers"].pop())
    elif name == "an answer twice for one missing":
        edit_record(folder, lambda record: record["answers"].__setitem__(0, record["answers"][1]))
    elif name == "of another shown run":
        edit_record(folder, lambda record: record["checks"].update(run="080000Z-batch-0ld1"))
    elif name == "of other shown readings":
        edit_record(folder, lambda record: record["checks"].update(readings_sha256="0" * 64))
    elif name == "of another brands run":
        edit_record(folder, lambda record: record["against"].update(run="080000Z-batch-0ld1"))
    else:
        edit_record(folder, lambda record: record["against"].update(readings_sha256="0" * 64))


SPOILED = {"a run of another role": "a run of role compare, not check",
           "a run not sent": "the run ended 'waiting', not 'sent'",
           "off the freeze": "the run's prompt fingerprint is not the frozen one",
           "a schema off the freeze": "the run's schema fingerprint is not the frozen one",
           "a line of another model": "readings line 1's fingerprints are not the record's",
           "a line of another role": "readings line 1 is of role shown, not the record's check",
           "an answer missing": "its record holds answers of 4 of the 5 products it sent",
           "an answer twice for one missing": "its record holds answers of 4 of the 5 products it sent",
           "of another shown run": "a check of the names of run 080000Z-batch-0ld1",
           "of other shown readings": "not of these two runs with the readings they hold now",
           "of another brands run": "not of these two runs with the readings they hold now",
           "of other brands readings": "not of these two runs with the readings they hold now"}


@pytest.mark.parametrize("name", SPOILED)
def test_a_check_that_is_not_whole_or_not_of_the_two_runs_is_refused(tmp_path, capsys, name):
    """By the one function the release, the held list and the second draw read a check through."""
    data, shown, brands = setup(tmp_path)
    folder = a_check(shown, brands)
    spoil(folder, name)
    with pytest.raises(ReleaseRefused, match=f"^{re.escape(str(folder))}: .*{re.escape(SPOILED[name])}"):
        check_of(folder, run_of(shown, "shown"), run_of(brands, "brands"))
    for argv in (("make", "--shown-run", shown, "--brands-run", brands, "--check", folder),
                 ("held", shown, brands, "--check", folder)):
        assert names(data, "release", *argv) == 1
        captured = capsys.readouterr()
        assert SPOILED[name] in captured.err and captured.out == ""
    assert not (data / "names" / "drafts").exists()


def test_a_check_run_is_no_run_of_names(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    folder = a_check(shown, brands)
    for runs, role in (((folder, brands), "shown"), ((shown, folder), "brands")):
        assert names(data, "release", "held", *runs) == 1
        assert f"a run of role check, not {role}" in capsys.readouterr().err
    with pytest.raises(BadReadings, match="line 1: not a reading"):                    # nor last readings
        read_readings((folder / "readings.jsonl").read_bytes())


# the release

def draft_of(data):
    return read_release((data / "names" / "drafts" / "2026-12-02.json").read_bytes())


def test_make_holds_what_the_check_held(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    folder = a_check(shown, brands)
    make = ("release", "make", "--shown-run", shown, "--brands-run", brands, "--check", folder)
    assert names(data, *make) == 0
    out, draft = capsys.readouterr().out, draft_of(data)
    assert draft.held == tuple(code(n) for n in (3, 5, 7, 8)) and not draft.shown           # 5 for its two brands
    # the check's counts, then the draft's line, and nothing after it
    path = data / "names" / "drafts" / "2026-12-02.json"
    assert out.splitlines() == [
        f"the check {folder.name} ({OPUS}): 5 sent, 2 fits, 1 doubtful, 2 not finished, 0 never sent",
        f"the draft {path}: names on, search-only, 4 held, over no earlier release; put it with names release put "
        f"{path}"]
    # the release file's form is as it was, and does not name the check
    assert folder.name not in path.read_text()
    # the owner can clear a name the check held, as any held one
    review = tmp_path / "review.csv"
    review.write_text(f"barcode,decision\n{code(7)},show\n{code(3)},hold\n")
    assert names(data, *make, "--unhold", review) == 0
    assert draft_of(data).held == tuple(code(n) for n in (3, 5, 8))
    # a make refused once the check is read prints no counts
    review.write_text(f"barcode,decision\n{code(4)},show\n")
    capsys.readouterr()
    assert names(data, *make, "--unhold", review) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and f"{code(4)} is not held" in captured.err


def test_every_release_is_made_with_a_check(tmp_path, capsys):
    """Shown or search-only, `make` with no --check is refused before a run is read: two run folders that are not
    there get the same answer as two that are."""
    data, shown, brands = setup(tmp_path)
    nothing = tmp_path / "no-run"
    for runs in ((nothing, nothing), (shown, brands)):
        for more in ((), ("--shown",)):
            with pytest.raises(SystemExit) as stopped:
                names(data, "release", "make", "--shown-run", runs[0], "--brands-run", runs[1], *more)
            assert stopped.value.code == 2
            assert "the following arguments are required: --check" in capsys.readouterr().err
            assert not (data / "names" / "drafts").exists()


def test_no_caller_makes_a_release_without_the_names_its_check_holds(tmp_path):
    data, shown, brands = setup(tmp_path)
    with pytest.raises(TypeError, match="missing 1 required keyword-only argument: 'checked'"):
        make_release(data, run_of(shown, "shown"), run_of(brands, "brands"), None, None, scorecard=None, show=False,
                     now=NOW, stored=[])


def test_make_shown_is_the_search_only_draft_shown(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    make = ("release", "make", "--shown-run", shown, "--brands-run", brands, "--check", a_check(shown, brands))
    assert names(data, *make) == 0
    search_only = draft_of(data)
    capsys.readouterr()
    assert names(data, *make, "--shown") == 0
    assert draft_of(data) == replace(search_only, shown=True) and not search_only.shown
    assert draft_of(data).held == tuple(code(n) for n in (3, 5, 7, 8))
    assert ": names on, shown, 4 held, " in capsys.readouterr().out


def test_a_shown_release_holds_the_doubtful_names_it_carries_over(tmp_path):
    """The second release's check reads its own two runs alone. Of the names the merge brings in from the first, those
    in doubt were read by the first's check, and the ones it did not say fit are held still."""
    data, shown, brands = setup(tmp_path)
    store = MemoryStore()
    for folder in (shown, brands):
        put_run(store, folder, CHECKED)
    assert names(data, "release", "make", "--shown-run", shown, "--brands-run", brands, "--check",
                 a_check(shown, brands)) == 0
    assert names(data, "release", "put", data / "names" / "drafts" / "2026-12-02.json",
                 archive=lambda environ, local_env: store) == 0
    first = read_release((data / "names" / "releases" / "2026-12-02.1.json").read_bytes())
    assert first.held == tuple(code(n) for n in (3, 5, 7, 8)) and not first.shown
    # new products, read by a second pair of runs
    grown, later = snap([*NAMED, *ADDED]), NOW + timedelta(hours=2)
    (data / LIVING_SNAPSHOT).write_bytes(write_snapshot(grown))
    new = names_run(data, "shown", OPUS, later, "c003", 0, ADDED, grown)
    against = names_run(data, "brands", SONNET, later + timedelta(minutes=1), "d004", 1, ADDED, grown)
    assert names(data, "release", "merge", new) == 0
    check = a_check(new, against, {code(10): said("doubtful"), code(11): said("fits")},
                    made=later + timedelta(minutes=5), tag="f006")
    assert names(data, "release", "make", "--shown-run", new, "--brands-run", against, "--check", check, "--shown") == 0
    second = draft_of(data)
    assert second.shown and second.base == first.id
    assert [line["barcode"] for line in lines_of(new / "names.jsonl")[1:]] == [
        code(n) for n in (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)]                                # 6 has no reading
    assert second.held == tuple(code(n) for n in (3, 5, 7, 8, 10))


def test_the_held_command_counts_the_check_first(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    folder = a_check(shown, brands)
    assert names(data, "release", "held", shown, brands) == 0
    today = capsys.readouterr().out
    assert names(data, "release", "held", shown, brands, "--check", folder) == 0
    assert capsys.readouterr().out == (f"the check {folder.name} ({OPUS}): 5 sent, 2 fits, 1 doubtful, 2 not finished, "
                                       "0 never sent\n"
                                       + today)


def test_a_check_run_s_three_files_are_put_as_a_brands_run_s(tmp_path, capsys):
    data, shown, brands = setup(tmp_path)
    folder, store = a_check(shown, brands), MemoryStore()
    assert names(data, "release", "put-run", folder, archive=lambda environ, local_env: store) == 0
    assert sorted(store.objects) == [f"names/runs/2026-12-02/{folder.name}/{name}"
                                     for name in ("answers.jsonl.gz", "readings.jsonl", "record.json")]
    out = capsys.readouterr().out
    for key, stored in store.objects.items():
        assert stored.body == (data / key).read_bytes() and f"{key} {sha(stored.body)}" in out


def test_a_run_that_reads_names_asks_byte_for_byte_what_it_asked_before_the_check():
    """The two fingerprints were taken from the code as it was at 753fdac, before a role could ask anything else."""
    assert NAMING.roles == ("shown", "brands", "compare") and CHECKING.roles == ("check",)
    both = ReadingInput(("במבה 80 גר", "BAMBA"), ("אסם",))
    assert [sha(json.dumps(request("7290000000001", both, model), ensure_ascii=False).encode())
            for model in (OPUS, SONNET)] == ["823266c2b311cc068e06b550313c3fa6e804c9b41fd519e7523c3b1ef88a2c80",
                                             "88dd909af93964afc98562d8e8bd8782ab6e2f08cd19e8092985d71bddaad2c4"]
