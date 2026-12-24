"""The scorecard (docs/product-names.md section 8; docs/product-names-plan.md Task 22): the public summary of the one
held-out scoring, line by line; what it is refused on, with nothing written; its print, in plain words, each cost with
its kind; the document of misses, every miss in it once and nothing in a search acting as Markdown or HTML; and its one
put in the archive.

One set of files stands behind most tests (`made`): a made-up freeze, registry and snapshot; the runs and the check, by
the batch's own code against the batch tests' stand-in client; a held-out scoring by the `names score` command itself,
row A from a copy of the current src/, as the scorer's tests run it; and two draws marked by two readers. The figures of
the runs' records are then set by hand, so that a count taken from a readings file, or typed in, shows. A test that
changes a file works on a copy. Nothing here reaches AWS or the API, and every time is fixed."""
import ast
import copy
import hashlib
import inspect
import itertools
import json
import re
import shutil
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from collector.store import MemoryStore, Stored
from names import __main__ as names_main
from names import batch as names_batch
from names import check as names_check
from names import score as names_score
from names import searches as names_searches
from names.__main__ import SNAPSHOT, main
from names.batch import MODELS
from names.check import check_of, to_check
from names.inputs import EMPTY, grow, write_snapshot
from names.read import draw_body, owner_list, read_answers, read_marks, tally
from names.release import FileRef, held, merge_into, release_body, run_of
from names.scorecard import (FIELDS, LIVE, REASONS, RULES, ScorecardRefused, held_out_scorings, misses_doc, put_key,
                             put_scorecard, report, runs_of, scorecard, scorecard_body, scorecard_key)
from names.searches import Frozen, Search, read_freeze
from shopper import readings as shopper_readings
from shopper.history import covered_path, read_covered
from shopper.readings import page_problems
from test_names_check import a_check, said
from test_names_cli import write_registry
from test_names_read import write_answers, write_marks
from test_names_release import edit_lines, edit_record
from test_names_score import (DAY, ROW_A_HEAD, SCORER_HEAD, _catalogue, _code, _heads, _item, _model_run, _release_of,
                              _scoring_data, _scorings, _search, _statuses, checkout)      # checkout: a fixture

NOW = datetime(2026, 12, 24, 22, 30, 5, tzinfo=timezone.utc)      # 00:30:05 on 25 December in Israel
SCORED = datetime(2026, 12, 24, 20, 10, tzinfo=timezone.utc)
RUN_DAY = date(2026, 11, 25)                                      # the registry the runs' snapshot was last grown from
OPUS, SONNET, HAIKU = MODELS["opus"], MODELS["sonnet"], MODELS["haiku"]
FABLE = "claude-fable-5-2"
# Loaf, snack and milk are held out, one a band; tea is in the tuning half; rice, new and gone in neither. New came to
# the registry after the freeze's day, and gone has left it since the runs.
LOAF, SNACK, MILK, TEA, RICE, NEW, GONE = (_code(n) for n in range(801, 808))
CATALOGUE = _catalogue(
    _item(LOAF, "לחם פרוס"), _item(SNACK, "חטיף בוטנים אסם", "במבה בוטנים"),
    _item(MILK, "חלב טרי תנובה", "חלב תנובה 3", "חלב בקרטון", "חלב ישראלי", "משקה חלב"), _item(TEA, "תה ירוק"),
    _item(RICE, "אורז לבן"))
# In the freeze's order, which is no order of the ids or the texts.
SEARCHES = [
    _search(MILK, "fresh milk", "english", 0, "5-9"), _search(LOAF, "sliced bread", "english"),
    _search(SNACK, "peanut puffs", "english", 0, "2-4"), _search(TEA, "Fresh  MILK", "english"),
    _search(LOAF, "לחם", "everyday"), _search(SNACK, "במבה", "everyday", 0, "2-4"),
    _search(MILK, "בקרטון", "everyday", 0, "5-9"), _search(LOAF, "לחם אחיד", "brand_variant"),
    _search(SNACK, "אסם", "brand_variant", 0, "2-4"), _search(MILK, "חלב תנובה", "brand_variant", 0, "5-9"),
    _search(SNACK, "במבה בוטנים", "other_chain", 1, "2-4"), _search(MILK, "משקה חלב", "other_chain", 1, "5-9"),
    _search(TEA, "תה", "everyday")]
BY_OPUS = {LOAF: "Sliced bread", SNACK: "Peanut puffs", MILK: "Fresh milk", TEA: "Green tea", RICE: "White rice",
           NEW: "Orange juice", GONE: "Old cocoa"}
BY_SONNET = {LOAF: "Sliced bread", SNACK: "Bamba", MILK: "Fresh milk drink", TEA: "Green tea leaves",
             RICE: "Long rice", NEW: "Orange juice", GONE: "Old cocoa"}
BY_HAIKU = {LOAF: "Bread", SNACK: "Snack", MILK: "Milk", TEA: None, RICE: "Rice", NEW: "Juice", GONE: "Cocoa"}
# Alike: loaf and milk, the milk once normalised; different: the snack; rice's is a quote, which names no brand.
OPUS_BRANDS = {LOAF: "אחיד", SNACK: "אסם", MILK: "Tnuva", RICE: "'", GONE: "עלית"}
SONNET_BRANDS = {LOAF: "אחיד", SNACK: "במבה", MILK: "TNUVA", TEA: "ויסוצקי", RICE: "סוגת"}
# The check: milk and tea in doubt, rice fits.
CHECKED = {MILK: said("doubtful"), TEA: said("doubtful"), RICE: said("fits")}
HELD = (SNACK, MILK, RICE)                # for its brands, by the check and by hand; tea's name was unheld by hand
RECORDS = {
    "shown": {"sent": 20000, "spent_usd": "30.1234567", "dropped_answers": 40,
              "dropped": {"en: a number not in the input": 30, "brand: not in the input": 15},
              "outcomes": {"succeeded": 19990, "refused": 3, "cut off": 5, "not JSON": 0, "errored": 0, "expired": 2,
                           "canceled": 0}},
    "brands": {"sent": 20000, "spent_usd": "15.50", "dropped_answers": 0, "dropped": {},
               "outcomes": {"succeeded": 19993, "refused": 0, "cut off": 7, "not JSON": 0, "errored": 0, "expired": 0,
                            "canceled": 0}},
    "sample": {"sent": 2000, "spent_usd": "0.3331", "dropped_answers": 30, "dropped": {"size: a unit not in UNITS": 30},
               "outcomes": {"succeeded": 1880, "refused": 0, "cut off": 120, "not JSON": 0, "errored": 0, "expired": 0,
                            "canceled": 0}},
    "check": {"spent_usd": "24.3765433"},
}
CODES = [f"729{n:010d}" for n in range(30)]             # the products of a draw: none of the test's
MARKED = {1: {"fable": {**dict.fromkeys(CODES[:5], {"wrong": "x"}), CODES[8]: {"adds_kind": "x"},
                        CODES[9]: {"adds_kind": "x", "missing": "x", "brand": "left_out"}},
              "sonnet": {**dict.fromkeys(CODES[4:7], {"wrong": "x"}), CODES[8]: {"adds_kind": "x", "style": "x"}}},
          2: {"fable": {CODES[0]: {"wrong": "x", "brand": "invented"}}, "sonnet": {CODES[1]: {"guess": "x"}}}}
ANSWERED = {1: {**dict.fromkeys(CODES[:5], ("wrong", "")), CODES[5]: ("unsettled", "")}, 2: {}}


def sha(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def draw_of(data: Path, shown: Path, draw: int) -> None:
    """A draw of the shown run's read, both readers' marks and the owner's answers, as the read's commands keep them."""
    folder = data / "names" / "read" / (shown.name if draw == 1 else f"{shown.name}-2")
    folder.mkdir(parents=True)
    second = {"draw": 2, "checker": OPUS, "held_back": {"run": "x", "readings_sha256": "0" * 64, "count": 2}}
    (folder / "draw.json").write_bytes(draw_body(
        CODES, run_id=shown.name, brands_run="b002", registry_day=RUN_DAY,
        readings_sha256=sha((shown / "readings.jsonl").read_bytes()), second=second if draw == 2 else None))
    marks = [read_marks(CODES, write_marks(folder / f"marks-{name}.csv", CODES, changes))
             for name, changes in MARKED[draw].items()]
    flagged, spot = owner_list(CODES, *marks)
    write_answers(folder / "owner-answers.csv", CODES, [*flagged, *spot], ANSWERED[draw])


def brand(folder: Path, brands: dict) -> None:
    """A run's readings given the brands, and the loaf's a size, which the registry has none of."""
    edit_lines(folder / "readings.jsonl", lambda line: line["answer"].update(
        brand=brands.get(line["barcode"], ""),
        **({"size": {"amount": "500", "unit": "g"}} if line["barcode"] == LOAF else {})))


def command(files, *more, **changes) -> list[str]:
    """`names scorecard make` over the made files, with what `changes` gives in place of one."""
    given = {**vars(files), **changes}
    return ["--data", str(files.data), "scorecard", "make", "--scoring", str(given["scoring"]), "--release",
            str(given["release"]), "--check", str(given["check"]), "--readers", "fable", "sonnet", "--misses",
            str(given["misses"]), *more]


@pytest.fixture(scope="module")
def made(tmp_path_factory, checkout) -> SimpleNamespace:
    """The files (the module's docstring), and the scoring the command made of them."""
    root = tmp_path_factory.mktemp("scorecard")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(names_batch, "SAMPLE_MORE", 3)                     # every product the snapshot holds
        data, _, covered = _scoring_data(root, patch, CATALOGUE, SEARCHES, (LOAF, SNACK, MILK))
        later = {**covered, NEW: _item(NEW, "מיץ תפוזים")}
        write_registry(covered_path(data / "tables", RUN_DAY), later)
        snapshot, _ = grow(EMPTY, {**later, GONE: _item(GONE, "קקאו")}, {}, RUN_DAY)
        (data / SNAPSHOT).write_bytes(write_snapshot(snapshot))
        shown = _model_run(data, "shown", "all", BY_OPUS, "a001")
        brands = _model_run(data, "brands", "all", BY_SONNET, "b002", SONNET)
        brand(shown, OPUS_BRANDS)
        brand(brands, SONNET_BRANDS)
        merge_into(shown, None, data / SNAPSHOT)
        again = [_model_run(data, "compare", "held-out", names, tag) for names, tag in (
            ({LOAF: "Loaf", SNACK: "Peanut puffs", MILK: "Dairy drink"}, "c003"),
            ({LOAF: "Sliced bread", SNACK: "Peanut puffs", MILK: None}, "d004"))]
        sample = _model_run(data, "compare", "sample", BY_HAIKU, "e005", HAIKU)
        check = a_check(shown, brands, CHECKED, tag="f006")
        for folder, name in ((shown, "shown"), (brands, "brands"), (sample, "sample"), (check, "check")):
            edit_record(folder, lambda record: record.update(copy.deepcopy(RECORDS[name])))
        ours = _release_of(data, shown, held=HELD)
        named = {kind: [FileRef(f"names/runs/2026-11-27/{run.name}/{name}", sha((run / name).read_bytes()))
                        for run in (shown, brands)]
                 for kind, name in (("records", "record.json"), ("readings", "readings.jsonl"))}
        release = data / "names" / "releases" / "2026-12-22.1.json"
        release.parent.mkdir(parents=True)
        release.write_bytes(release_body(replace(ours, files={**ours.files, **named})))
        for draw in (1, 2):
            draw_of(data, shown, draw)
        folder = data / "names" / "scorings"
        folder.mkdir()
        (folder / "tuning.json").write_text('{"half": "tuning"}')                      # it does not count (C12)
        assert main(["--data", str(data), "score", "--half", "held_out", "--rows", "A,B,C", "--checkout",
                     str(checkout), "--extras", str(shown), "--release", str(release), "--again", str(again[0]),
                     "--again", str(again[1]), "--sample", str(brands), "--sample", str(sample)],
                    head=_heads(checkout), status=_statuses(checkout), now=lambda: SCORED) == 0
        frozen_sha = names_searches.FROZEN_SHA256
    [scoring] = held_out_scorings(data)
    return SimpleNamespace(root=root, data=data, shown=shown, brands=brands, again=again, sample=sample, check=check,
                           release=release, scoring=scoring, misses=root / "misses.md", frozen_sha=frozen_sha)


@pytest.fixture(autouse=True)
def freeze_and_no_arn(made, monkeypatch):
    """The made-up freeze is the committed one, and a command whose archive stand-in was forgotten stops with NoArn."""
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", made.frozen_sha)
    monkeypatch.delenv("GROCERY_AWS_ARN", raising=False)


@pytest.fixture
def files(made, tmp_path) -> SimpleNamespace:
    """A copy of the made files, for a test that changes or writes one."""
    root = tmp_path / "copy"
    shutil.copytree(made.root, root)
    moved = {name: root / path.relative_to(made.root) for name, path in vars(made).items() if isinstance(path, Path)}
    return SimpleNamespace(**moved, frozen_sha=made.frozen_sha,
                           again=[root / path.relative_to(made.root) for path in made.again])


@pytest.fixture(scope="module")
def parts(made) -> SimpleNamespace:
    """What `scorecard` is given, read as the command reads it."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(names_searches, "FROZEN_SHA256", made.frozen_sha)
        scoring, release = json.loads(made.scoring.read_bytes()), names_main.read_release(made.release.read_bytes())
        runs = runs_of(made.data, scoring, release)
        reads = []
        for draw in (1, 2):
            folder = made.data / "names" / "read" / (made.shown.name if draw == 1 else f"{made.shown.name}-2")
            marks = {name: read_marks(CODES, folder / f"marks-{name}.csv") for name in ("fable", "sonnet")}
            answers = read_answers(CODES, folder / "owner-answers.csv", *owner_list(CODES, *marks.values()))
            reads.append((json.loads((folder / "draw.json").read_bytes()), tally(marks, answers)))
        return SimpleNamespace(
            scoring=scoring, scoring_sha256=sha(made.scoring.read_bytes()), release=release, runs=runs,
            check=check_of(made.check, runs.shown, runs.brands), reads=reads,
            frozen=read_freeze((made.data / "names" / "searches" / "freeze.json").read_bytes()),
            covered=read_covered(covered_path(made.data / "tables", RUN_DAY)), day=RUN_DAY, scorings=1, made=NOW,
            card_id="223005Z-scorecard-ab12")


def card_of(parts, **changes) -> dict:
    return scorecard(**{**vars(parts), **changes})


@pytest.fixture(scope="module")
def card(parts) -> dict:
    return card_of(parts)


def with_record(run, **changes):
    """A run with its record changed."""
    return replace(run, record={**run.record, **changes})


def with_places(scoring, **places) -> dict:
    """The scoring with rows' places in place of its own."""
    rows = {row: {**found, "places": places.get(row, found["places"])} for row, found in scoring["rows"].items()}
    return {**scoring, "rows": rows}


def written(files) -> set[Path]:
    """Every file under the made files' root."""
    return {path for path in files.root.rglob("*") if path.is_file()}


# the command

def test_make_writes_the_scorecard_and_the_misses_and_prints_the_scorecard(files, capsys, parts):
    before = written(files)
    files.misses.write_text("an earlier one")                                          # it may be written over
    assert main(command(files), now=lambda: NOW) == 0
    [path] = written(files) - before - {files.misses}
    assert re.fullmatch(r"names/scorecards/2026-12-25/223005Z-scorecard-[0-9a-f]{4}\.json",
                        path.relative_to(files.data).as_posix())                      # the Israel day it was made
    card = json.loads(path.read_bytes())
    assert card == card_of(parts, card_id=path.stem) and set(card) == FIELDS
    assert path.read_bytes() == scorecard_body(card)
    assert path.read_bytes() == (json.dumps(card, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()
    assert files.misses.read_text(encoding="utf-8") == misses_doc(parts.scoring, parts.frozen)
    assert capsys.readouterr().out == (
        f"{report(card)}\n\nthe misses in {files.misses}; the scorecard in {path}: put it with names scorecard put "
        f"{path}\n")


def test_a_scorecard_there_already_is_never_written_over(files, monkeypatch, capsys):
    """The misses may be written over, the scorecard not: with its file there already nothing is written at all."""
    monkeypatch.setattr(names_main, "new_run_id", lambda made, kind: f"{made:%H%M%S}Z-{kind}-ab12")
    assert main(command(files), now=lambda: NOW) == 0
    path = files.data / "names" / "scorecards" / "2026-12-25" / "223005Z-scorecard-ab12.json"
    path.write_text("kept")
    files.misses.write_text("kept too")
    capsys.readouterr()
    assert main(command(files), now=lambda: NOW) == 1
    assert capsys.readouterr().err == f"{path}: there already; nothing was written\n"
    assert (path.read_text(), files.misses.read_text()) == ("kept", "kept too")


def test_misses_that_cannot_be_written_leave_no_scorecard(files, capsys):
    assert main(command(files, misses=files.root / "none" / "misses.md"), now=lambda: NOW) == 1
    assert "none/misses.md" in capsys.readouterr().err and not (files.data / "names" / "scorecards").exists()


# what it holds

def test_the_live_rows_hold_every_cell_as_the_scoring_does(card, parts):
    assert [row["row"] for row in card["live"]] == ["A", "B", "C"]
    assert [row["what"] for row in card["live"]] == [
        "the site's search before the change", "the new search over the names the chains publish",
        "the new search with the AI's English and Hebrew names as well"]
    for row in card["live"]:
        assert row["cells"] == parts.scoring["rows"][row["row"]]["cells"]
        assert set(row["cells"]["english/first10"]) == {"hits", "searches", "products", "share", "low", "high"}
    hits = [row["cells"]["english/first10"]["hits"] for row in card["live"]]
    assert hits == [0, 0, 3]                                       # the premise: the three rows are not alike


def test_the_scorecard_says_how_its_intervals_were_made(card, parts):
    """One key: the method in words, the draws as the scoring's record counts them, and the percentiles the scorer
    takes. A cell of no range keeps its low and high, as the scoring has them."""
    assert card["interval"] == {
        "method": "each cell's products drawn again at random, as many as it has, each with all its searches, and "
                  "within each group for a weighted share; low and high are the drawn shares at the two percentiles",
        "resamples": 2000, "percentiles": [2.5, 97.5]}
    assert card_of(parts, scoring={**parts.scoring, "resamples": 500})["interval"]["resamples"] == 500
    nothing = card["live"][0]["cells"]["english 1/first10"]
    assert (nothing["hits"], nothing["low"], nothing["high"]) == (0, 0.0, 0.0)


def test_the_later_readings_stand_beside_row_c(card, parts):
    assert [(row["row"], row["what"]) for row in card["later_readings"]] == [
        ("C2", "as C, with the same model's second reading of the tested products"),
        ("C3", "as C, with the same model's third reading of the tested products")]
    assert [row["cells"] for row in card["later_readings"]] == [parts.scoring["rows"][row]["cells"]
                                                                for row in ("C2", "C3")]
    assert [row["cells"]["english/first10"]["hits"] for row in card["later_readings"]] == [1, 2]


def test_the_sample_rows_are_a_comparison_on_a_sample(card, parts):
    """The shown run's model first, then by model id; how many of the sample each named, as the scoring counts them;
    and its cut-off and dropped answers from its record, of all its run was sent."""
    sample = card["sample"]
    assert (sample["label"], sample["products"]) == ("a comparison on a sample", 7)
    assert [row["row"] for row in sample["rows"]] == [f"sample {OPUS}", f"sample {HAIKU}", f"sample {SONNET}"]
    assert [row["model"] for row in sample["rows"]] == [OPUS, HAIKU, SONNET]
    assert [row["names"] for row in sample["rows"]] == [5, 4, 5]   # new and gone are not in the freeze's registry
    assert [row["answers"] for row in sample["rows"]] == [
        {"of": "a full run", "sent": 20000, "cut_off": 5, "dropped": 40},
        {"of": "the sample", "sent": 2000, "cut_off": 120, "dropped": 30},
        {"of": "a full run", "sent": 20000, "cut_off": 7, "dropped": 0}]
    for row in sample["rows"]:
        assert row["cells"] == parts.scoring["rows"][row["row"]]["cells"]


def test_the_searches_only_one_of_two_rows_found(card, parts):
    """Found is among the first 10. Each pair both ways, with the searches, and how many were scored."""
    none = dict.fromkeys(parts.scoring["rows"]["A"]["places"])
    first, second, third, fourth = list(none)[:4]
    scoring = with_places(parts.scoring, A={**none, first: 10, second: 11, third: 1},
                          B={**none, second: 10, third: 2, fourth: 50}, C={**none, fourth: 3, first: 1, second: 4})

    def only(row, other, *searches) -> dict:
        return {row: {"count": len(searches), "searches": sorted(searches)}, other: {"count": 0, "searches": []}}

    assert card_of(parts, scoring=scoring)["only_one_found"] == [
        {"rows": ["A", "B"], "scored": 11,
         "only": {**only("B", "A", second), **{"A": {"count": 1, "searches": [first]}}}},
        {"rows": ["B", "C"], "scored": 11,
         "only": {**only("C", "B", first, fourth), **{"B": {"count": 1, "searches": [third]}}}},
        {"rows": ["A", "C"], "scored": 11,
         "only": {**only("C", "A", second, fourth), **{"A": {"count": 1, "searches": [third]}}}}]
    # and the made scoring's own, against its misses
    missed = {row: {miss["id"] for miss in parts.scoring["rows"][row]["misses"]} for row in LIVE}
    for pair in card["only_one_found"]:
        for row, other in (pair["rows"], pair["rows"][::-1]):
            assert pair["only"][row]["searches"] == sorted(missed[other] - missed[row])
    assert [pair["only"][pair["rows"][1]]["count"] > 0 for pair in card["only_one_found"]] == [True, True, True]


def test_the_two_reads_hold_the_marks_and_the_settled_counts(card):
    """Both draws, the failed one too, as `names.read.tally` counts them; a name that adds a kind counted apart."""
    right = {"right": 30, "common_word": 0, "other_brand": 0, "left_out": 0, "invented": 0, "none": 0}

    def reader(name, model, wrong=0, missing=0, guess=0, style=0, adds_kind=0, **brands) -> dict:
        return {"reader": name, "model": model, "adds_kind": adds_kind, "brand": {**right, **brands},
                "faults": {"wrong": wrong, "missing": missing, "guess": guess, "style": style}}

    assert card["reads"] == [
        {"draw": 1, "names": 30, "checker": None, "result": "failed", "wrong": 5, "passes_at_most": 4, "unsettled": 1,
         "called_wrong": 7, "at_random": 20, "wrong_at_random": 0,
         "readers": [reader("fable", FABLE, wrong=5, missing=1, adds_kind=2, right=29, left_out=1),
                     reader("sonnet", SONNET, wrong=3, style=1, adds_kind=1)]},
        {"draw": 2, "names": 30, "checker": OPUS, "result": "passed", "wrong": 0, "passes_at_most": 4, "unsettled": 0,
         "called_wrong": 1, "at_random": 20, "wrong_at_random": 0,
         "readers": [reader("fable", FABLE, wrong=1, right=29, invented=1), reader("sonnet", SONNET, guess=1)]}]


def test_the_brands_are_counted_as_the_held_list_compares_them(card, parts):
    """Rice's brand from the shown run is a lone quote, which names none; the milk's two are alike once normalised."""
    assert held(parts.runs.shown.readings, parts.runs.brands.readings) == [SNACK]
    assert card["brands"] == {"shown": {"model": OPUS, "given": 4, "none_given": 3},
                              "brands": {"model": SONNET, "given": 5, "none_given": 2},
                              "both": 3, "agree": 2, "differ": 1}


def test_the_held_names_by_why_each_is_held(card, parts):
    """Each held name once: for its two brands, else by the check, else by hand; a name the release does not hold, as
    tea's, unheld by hand, is none of them."""
    assert to_check(parts.runs.shown.readings, parts.runs.brands.readings) == sorted(CHECKED)
    assert card["held"] == {"names": 3, "brands": 1, "check": 1, "by_hand": 1}
    both = replace(parts.check, sent=parts.check.sent | {SNACK})                  # one the check held back too
    assert card_of(parts, check=both)["held"] == card["held"]
    none = replace(parts.release, held=(RICE,))
    assert card_of(parts, release=none)["held"] == {"names": 1, "brands": 0, "check": 0, "by_hand": 1}


def test_the_size_table_is_the_shown_run_s(card):
    """Against the registry of the run's own day, which holds the product new since the freeze's; the one gone since
    is left out, and counted."""
    assert card["sizes"] == {
        "registry_day": "2026-11-25", "products": 6, "left_out": 1,
        "rows": {"agree": 0, "no size where the registry has one": 0, "a size where the registry has none": 1,
                 "neither has a size": 5, "a count against a weight": 0, "a real difference": 0}}


def test_each_run_s_answers_come_from_its_record(card, made):
    names = {"shown": made.shown, "brands": made.brands, "C2": made.again[0], "C3": made.again[1],
             "sample": made.sample, "check": made.check}
    models = {"shown": OPUS, "brands": SONNET, "C2": OPUS, "C3": OPUS, "sample": HAIKU, "check": OPUS}
    figures = {"shown": (20000, 19990, 3, 5, 2, 40), "brands": (20000, 19993, 0, 7, 0, 0), "C2": (3, 3, 0, 0, 0, 0),
               "C3": (3, 2, 0, 1, 0, 0), "sample": (2000, 1880, 0, 120, 0, 30), "check": (3, 3, 0, 0, 0, 0)}
    fields = ("sent", "answered", "refused", "cut_off", "failed", "dropped")
    assert card["answers"] == [
        {"which": which, "run": folder.name, "model": models[which], **dict(zip(fields, figures[which])),
         "dropped_by_rule": RECORDS.get(which, {}).get("dropped", {})} for which, folder in names.items()]


def test_the_costs_are_the_records_and_one_is_projected(card, made):
    """Each run's dollars as its record writes them; the sum exact to the last digit, never a float; and the sample's
    model over the shown run's products, 20,000 against its own 2,000, said to be projected."""
    runs = {"shown": (made.shown, OPUS, "30.1234567"), "brands": (made.brands, SONNET, "15.50"),
            "sample": (made.sample, HAIKU, "0.3331"), "check": (made.check, OPUS, "24.3765433")}
    found = {run.pop("which"): run for run in copy.deepcopy(card["cost"]["runs"])}
    assert list(found) == ["shown", "brands", "C2", "C3", "sample", "check"]
    for which, (folder, model, usd) in runs.items():
        assert found[which] == {"run": folder.name, "model": model, "usd": usd, "kind": "measured"}
    for which, folder in zip(("C2", "C3"), made.again):
        record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
        assert found[which] == {"run": folder.name, "model": OPUS, "usd": record["spent_usd"], "kind": "measured"}
    assert card["cost"]["names_on_the_site"] == {"of": ["shown", "brands", "check"], "usd": "70.0000000",
                                                 "kind": "measured"}
    assert card["cost"]["projected"] == {"model": HAIKU, "products": 20000, "usd": "3.33", "kind": "projected"}


def test_the_facts_of_the_test(card, parts):
    """The writer of the searches is the freeze's own; the held-out scorings are counted, not taken to be one; and a
    search that stands in both halves, once normalised, is counted once."""
    assert card["test"] == {"searches_written_by": "Grok 4.7", "models_made_by": "Anthropic", "held_out_scorings": 1,
                            "distinct_searches": 12, "in_both_halves": 1}
    assert all(model.startswith("claude-") for model in MODELS.values())                 # each one Anthropic's
    other = replace(parts.frozen, meta={**parts.frozen.meta, "model_shown": "Another 1"},
                    searches=(*parts.frozen.searches, _search(MILK, "תה", "everyday", 9), _search(LOAF, "לחם", n=9)))
    assert card_of(parts, frozen=other, scorings=3)["test"] == {
        "searches_written_by": "Another 1", "models_made_by": "Anthropic", "held_out_scorings": 3,
        "distinct_searches": 12, "in_both_halves": 2}


def test_make_counts_the_held_out_scorings_there(files, capsys):
    """Every held-out scoring under names/scorings/ by its id, whatever its file's name, so a copy of one counts for
    nothing more; no tuning scoring and nothing else."""
    folder = files.data / "names" / "scorings"
    shutil.copy(files.scoring, folder / "backup.json")
    (folder / "list.json").write_text('["half", "held_out"]')
    (folder / ".DS_Store").write_bytes(b"\x00\xff")
    assert held_out_scorings(files.data) == [files.scoring]                              # the first of the two, by path
    (folder / "another.txt").write_text('{"half": "held_out", "id": "201500Z-score-cd34"}')
    assert held_out_scorings(files.data) == [files.scoring, folder / "another.txt"]
    assert main(command(files), now=lambda: NOW) == 0
    [path] = (files.data / "names" / "scorecards").rglob("*.json")
    assert json.loads(path.read_bytes())["test"]["held_out_scorings"] == 2
    assert "Times the held-out half has been scored: 2." in capsys.readouterr().out.splitlines()
    # with no id to tell a copy by, each file is a scoring of its own
    unnamed = [folder / "unnamed-1.json", folder / "unnamed-2.json"]
    for path in unnamed:
        path.write_text('{"half": "held_out"}')
    assert held_out_scorings(files.data) == [files.scoring, folder / "another.txt", *unnamed]


def test_what_the_scorecard_rests_on(card, made):
    record = json.loads(made.scoring.read_bytes())
    assert (record["row_a_commit"], record["scored_at"]) == (ROW_A_HEAD, SCORER_HEAD)
    assert card["rests_on"] == {
        "scoring": made.scoring.stem, "scoring_key": made.scoring.relative_to(made.data).as_posix(),
        "scoring_sha256": sha(made.scoring.read_bytes()), "freeze_sha256": made.frozen_sha,
        "registry_day": DAY.isoformat(), "row_a_commit": ROW_A_HEAD, "scorer_commit": SCORER_HEAD,
        "release": "2026-12-22.1"}


# what it is refused on

def refused(files, capsys, **changes) -> str:
    """The command's word on inputs it refuses, with nothing written."""
    before = {path: path.read_bytes() for path in written(files)}
    assert main(command(files, **changes), now=lambda: NOW) == 1
    assert {path: path.read_bytes() for path in written(files)} == before
    out, err = capsys.readouterr()
    assert out == "" and "nothing was written" in err
    return err


def edited(files, change) -> None:
    """The scoring's file, changed."""
    record = json.loads(files.scoring.read_bytes())
    change(record)
    files.scoring.write_text(json.dumps(record), encoding="utf-8")


def test_a_scoring_that_is_not_the_held_out_half_whole_is_refused(files, capsys):
    whole = files.scoring.read_bytes()
    lacks = f"{files.scoring}: not a whole held-out scoring, it lacks {{}}; nothing was written\n"
    runs = ["C", "C2", "C3", f"sample {OPUS}", f"sample {SONNET}", f"sample {HAIKU}"]

    def without_runs(record):
        del record["runs"]
        record["rows"] = dict(sorted(record["rows"].items(), key=lambda row: (len(row[0]), row[0])))

    cases = [(lambda record: record.update(half="tuning"),
              f"{files.scoring}: not a scoring of the held-out half; nothing was written\n"),
             *((lambda record, row=row: record["rows"].pop(row), lacks.format(f"row {row}"))
               for row in ("A", "B", "C", "C2", "C3")),
             (lambda record: record["rows"].pop(f"sample {HAIKU}"), lacks.format("the sample's 3 rows")),
             (lambda record: record["runs"].pop("C3"), lacks.format("the run of row C3"))]
    for change, says in cases:
        edited(files, change)
        assert refused(files, capsys) == says
        files.scoring.write_bytes(whole)
    edited(files, without_runs)
    says = refused(files, capsys)
    assert all(f"the run of row {row}" in says for row in runs)
    files.scoring.write_text('{"half": "held_out"}')
    assert refused(files, capsys).startswith(f"{files.scoring}: not a scoring, which is a JSON object")


def test_a_scoring_of_another_release_or_another_freeze_is_refused(files, capsys):
    whole, release = files.scoring.read_bytes(), files.release.read_bytes()
    files.release.write_bytes(release.replace(b'"held": [', b'"held": [\n  "1",'))
    assert refused(files, capsys) == (f"{files.scoring}: scored under another release than the file given with "
                                      "--release, by SHA-256; nothing was written\n")
    files.release.write_bytes(b"{}")
    assert refused(files, capsys).startswith(f"{files.release}: not a release file")
    files.release.write_bytes(release)
    edited(files, lambda record: record.update(freeze_sha256="0" * 64))
    assert refused(files, capsys) == (f"{files.scoring}: scored on another freeze than the one here, by SHA-256; "
                                      "nothing was written\n")
    files.scoring.write_bytes(whole)
    assert main(command(files), now=lambda: NOW) == 0                         # the premise: whole, they are taken


def test_a_run_with_other_readings_than_the_scoring_names_is_refused(files, capsys):
    for run in (files.shown, files.brands, *files.again, files.sample):
        path = run / "readings.jsonl"
        body = path.read_bytes()
        path.write_bytes(b"".join(body.splitlines(keepends=True)[1:]))                      # a line less
        assert refused(files, capsys) == (f"{path}: not the readings the scoring names, by SHA-256; nothing was "
                                          "written\n")
        path.write_bytes(body)


def test_a_run_not_there_or_there_twice_is_refused(files, capsys):
    runs = files.data / "names" / "runs"
    twice = runs / "2026-11-28" / files.sample.name
    shutil.copytree(files.sample, twice)
    says = "folders of the scoring's run {}, not one; nothing was written\n".format(files.sample.name)
    assert refused(files, capsys) == f"{runs}: 2 {says}"
    for folder in (twice, files.sample):
        shutil.rmtree(folder)
    assert refused(files, capsys) == f"{runs}: 0 {says}"


def test_a_release_whose_brands_run_was_not_scored_is_refused(made, parts):
    readings = parts.release.files["readings"]
    other = replace(parts.release, files={**parts.release.files, "readings": [readings[0], FileRef("x", "0" * 64)]})
    with pytest.raises(ScorecardRefused, match="release 2026-12-22.1's brands run is none of the scoring's runs"):
        runs_of(made.data, parts.scoring, other)
    runs = runs_of(made.data, parts.scoring, parts.release)
    assert [run.folder for run in (runs.shown, runs.brands, runs.second, runs.third, runs.sample)] == [
        made.shown, made.brands, *made.again, made.sample]


def test_a_check_of_other_runs_is_refused(files, capsys):
    edit_record(files.check, lambda record: record["against"].update(run="another"))
    assert f"{files.check}: a check of the names of run {files.shown.name}, against run another" in refused(files,
                                                                                                            capsys)
    assert refused(files, capsys, check=files.sample).startswith(f"{files.sample}: a run of role compare, not check")


def test_the_records_are_held_to_the_release_s_hashes(files, capsys):
    """The counts and the dollars come from the runs' records, so the shown and the brands runs' must be the ones the
    release names."""
    for run in (files.shown, files.brands):
        path = run / "record.json"
        body = path.read_bytes()
        edit_record(run, lambda record: record.update(spent_usd="1.00"))
        assert refused(files, capsys) == f"{path}: its SHA-256 is not the release's; nothing was written\n"
        path.write_bytes(body)


def test_an_open_read_is_refused(files, capsys):
    """An open read's answers can still change, and the scorecard cannot, whichever of the two draws it is."""
    for draw, name in ((1, files.shown.name), (2, f"{files.shown.name}-2")):
        path = files.data / "names" / "read" / name / "owner-answers.csv"
        body = path.read_bytes()
        flagged, spot = owner_list(CODES, *(read_marks(CODES, path.with_name(f"marks-{reader}.csv"))
                                            for reader in ("fable", "sonnet")))
        write_answers(path, CODES, [*flagged, *spot], {spot[0]: ("unsettled", "")})
        assert refused(files, capsys) == (f"read {draw} is open: its answers can still change, and the scorecard "
                                          "cannot; nothing was written\n")
        path.write_bytes(body)


def test_the_misses_are_written_over_no_other_file(files, capsys):
    """--misses may be written over, so it is held to a Markdown file outside --data, where the one copy of the
    scoring is; a link or a way round into --data is no way in."""
    (files.root / "link.md").symlink_to(files.scoring)
    (files.root / "folder").symlink_to(files.data / "names")
    for path in (files.data / "misses.md", files.root / "link.md", files.root / "folder" / "misses.md",
                 files.root / "folder" / ".." / "misses.md", files.root / "x" / ".." / "data" / "misses.md"):
        assert refused(files, capsys, misses=path) == (
            f"{path}: --misses is under --data, whose files are never written over: give it a file elsewhere; nothing "
            "was written\n"), path
    for path in (files.scoring, files.root / "misses", files.root / "misses.json", files.root / "misses.md.txt"):
        assert refused(files, capsys, misses=path) == (
            f"{path}: --misses is not a Markdown file, whose name ends in .md; nothing was written\n"), path


def test_a_read_that_is_not_there_whole_is_refused(files, capsys):
    """Both draws are read, as the read's own commands read them."""
    for name in (files.shown.name, f"{files.shown.name}-2"):
        answers = files.data / "names" / "read" / name / "owner-answers.csv"
        body = answers.read_bytes()
        answers.unlink()
        assert str(answers) in refused(files, capsys)
        answers.write_bytes(body)


# in print

def lines_of(card, start: str) -> list[str]:
    return [line for line in report(card).splitlines() if line.startswith(start)]


def cell(hits, share, low, high, searches=150, products=150) -> dict:
    return {"hits": hits, "searches": searches, "products": products, "share": share, "low": low, "high": high}


def test_the_cells_as_printed(card, parts):
    """A line a cell with every row on it, in words, the columns in the design's order and a style's total before its
    bands; a total says its share is weighted; the later readings beside C, and the sample's rows by model."""
    kinds = {"source1/first10": cell(1200, 0.5, 0.45, 0.55, 2400, 1250), "source1/in50": cell(1, 0.1, 0.0, 0.2),
             "english 1/first3": cell(2, 0.04, 0.0, 0.1, 50, 50), "english/first1": cell(30, 0.215, 0.15, 0.284),
             "english/first10": cell(47, 0.3125, 0.24, 0.3891), "everyday 5-9/first10": cell(3, 0.06, 0.02, 0.12),
             "everyday/first10": cell(4, 0.02, 0.01, 0.03), "brand_variant 2-4/in50": cell(5, 0.1, 0.05, 0.15)}
    rows = {row: {**found, "cells": kinds} for row, found in parts.scoring["rows"].items()}
    text = report(card_of(parts, scoring={**parts.scoring, "rows": rows})).splitlines()
    begin = text.index("C: the new search with the AI's English and Hebrew names as well.") + 1
    assert [line.split(", of ")[0] for line in text[begin:begin + 9]] == [
        "Another chain's name for the product, found in the first 10",
        "Another chain's name for the product, found among the 50 shown",
        "Everyday Hebrew, all products, found in the first 10",
        "Everyday Hebrew, products in 5 to 9 types of store, found in the first 10",
        "Hebrew with the brand or the variety, products in 2 to 4 types of store, found among the 50 shown",
        "English, all products, found in the first 10", "English, all products, found in first place",
        "English, products in 1 type of store, found in the first 3", ""]
    assert text[begin] == ("Another chain's name for the product, found in the first 10, of 2,400 searches for 1,250 "
                           "products: A 1,200, 50.0% (45.0% to 55.0%); B 1,200, 50.0% (45.0% to 55.0%); C 1,200, "
                           "50.0% (45.0% to 55.0%)")
    english = "English, all products, found in the first 10, of 150 searches for 150 products: "
    found = "47, weighted 31.2% (24.0% to 38.9%)"
    assert [line.removeprefix(english) for line in text if line.startswith(english)] == [
        "; ".join(f"{name} {found}" for name in names)
        for names in (("A", "B", "C"), ("C", "C2", "C3"), (OPUS, HAIKU, SONNET))]
    assert text.count("C2: as C, with the same model's second reading of the tested products.") == 1


def test_a_cell_whose_draws_all_gave_one_share_prints_no_range(parts):
    """Every search missed, or every one found: a range of no width would read as certainty. A weighted share alike,
    and any other cell keeps its range, however narrow."""
    kinds = {"english/first10": cell(0, 0.0, 0.0, 0.0), "english/in50": cell(150, 1.0, 1.0, 1.0),
             "english 1/first10": cell(0, 0.0, 0.0, 0.0, 50, 50), "english 1/in50": cell(50, 1.0, 1.0, 1.0, 50, 50),
             "english 2-4/first10": cell(1, 0.02, 0.0, 0.06, 50, 50),
             "english 2-4/in50": cell(49, 0.98, 0.94, 1.0, 50, 50)}
    rows = {row: {**found, "cells": kinds} for row, found in parts.scoring["rows"].items()}
    card = card_of(parts, scoring={**parts.scoring, "rows": rows})
    assert [line.split("; C ")[1] for line in lines_of(card, "English, ") if "; C " in line] == [
        "0, weighted 0.0% (no range)", "150, weighted 100.0% (no range)", "0, 0.0% (no range)",
        "50, 100.0% (no range)", "1, 2.0% (0.0% to 6.0%)", "49, 98.0% (94.0% to 100.0%)"]
    assert "(0.0% to 0.0%)" not in report(card) and "(100.0% to 100.0%)" not in report(card)
    assert card["live"][0]["cells"] == kinds                                # and the JSON has every low and high


def test_the_opening_says_how_a_range_is_made_and_what_none_means(card, parts):
    """Once, before the first figure: the draws from the scoring's record, and how far off a share with no range could
    be, 3 divided by the products, for the counts the live rows hold and no other."""
    def opening(counts, resamples=2000) -> list[str]:
        kinds = {f"english {name}/first10": cell(0, 0.0, 0.0, 0.0, count, count)
                 for name, count in zip(("1", "2-4", "5-9"), counts)}
        rows = {row: {**found, "cells": {**kinds, "english/first10": cell(1, 0.1, 0.0, 0.2)} if row == "C" else kinds}
                for row, found in parts.scoring["rows"].items() if row in LIVE}
        rows = {**parts.scoring["rows"], **rows}
        text = report(card_of(parts, scoring={**parts.scoring, "rows": rows, "resamples": resamples}))
        return text.split("\n\n")[0].splitlines()[3:]

    assert opening((250, 50, 50)) == [
        "The range in brackets is a 95% interval, made by drawing the scored products again at random, 2,000 times.",
        "Where no search found its product, or every one did, each draw gives the same share and there is no range. "
        "The true share could still be off, by up to about 6 points with 50 products, 2 with 150, 1 with 250.",
        "A weighted share counts each group of products by its share of the site's list."]
    first, second, _ = opening((30, 100, 40), 500)                                     # none of them typed in
    assert first.endswith(" at random, 500 times.")
    assert second.endswith(", by up to about 10 points with 30 products, 8 with 40, 3 with 100, 2 with 150.")
    assert report(card).count("95% interval") == report(card).count("there is no range") == 1


def test_the_sample_s_length_limit_is_said_beside_its_row(card, parts):
    """A row whose model had 1 in 100 answers cut off, or more, says that it partly measures the length limit, with the
    others' counts, all worked from the records; a row under that does not."""
    text = report(card).splitlines()
    begin = text.index("A comparison on a sample: the new search again, with one model's names at a time, for the "
                       "same 7 products alone.")
    assert text[begin + 1:begin + 6] == [
        "Compare these rows with one another and not with row C: here only the sample's products carry a model's name.",
        "A name counts as usable when its answer broke none of the written rules and its product was on the site's "
        "list on 2026-11-23. Names held back from the pages count too, here and in row C, since search still finds a "
        "product by them.",
        f"{OPUS}: a usable name for 5 of the 7; of its full run's 20,000 answers, 5 cut off at the length limit and 40 "
        "dropped for breaking a rule.",
        f"{HAIKU}: a usable name for 4 of the 7; of its 2,000 answers, 120 cut off at the length limit and 30 dropped "
        f"for breaking a rule. The other two models had 5 of 20,000 ({OPUS}) and 7 of 20,000 ({SONNET}) cut off, so "
        "this row partly measures that limit.",
        f"{SONNET}: a usable name for 5 of the 7; of its full run's 20,000 answers, 7 cut off at the length limit and "
        "0 dropped for breaking a rule."]
    for cut_off, says in ((19, False), (20, True)):
        outcomes = {**parts.runs.sample.record["outcomes"], "cut off": cut_off}
        runs = replace(parts.runs, sample=with_record(parts.runs.sample, outcomes=outcomes))
        [line] = lines_of(card_of(parts, runs=runs), f"{HAIKU}: ")
        assert line.endswith("so this row partly measures that limit.") == says, cut_off


def test_the_reads_as_printed(card):
    [first, *marks, kinds] = lines_of(card, "Read 1")
    assert first == ("Read 1, of 30 English names: failed. A person judged 27 of them, the 7 an AI reader called wrong "
                     "and 20 others at random: wrong, 5, with 0 of those at random; not settled, 1. A read passes with "
                     "4 wrong at most, and none at random.")
    assert marks == [
        f"Read 1, as {FABLE} marked the names: wrong, 5; leaving out something that matters, 1; adding a detail not "
        "stated, 0; in unnatural English, 0. The brands: right, 29; an ordinary word taken for a brand, 0; another "
        "brand, 0; left out, 1; invented, 0; none to give, 0.",
        f"Read 1, as {SONNET} marked the names: wrong, 3; leaving out something that matters, 0; adding a detail not "
        "stated, 0; in unnatural English, 1. The brands: right, 30; an ordinary word taken for a brand, 0; another "
        "brand, 0; left out, 0; invented, 0; none to give, 0."]
    assert kinds == ("Read 1, names that add what kind of product it is, counted apart since it is no fault: 2 by "
                     f"{FABLE}, 1 by {SONNET}.")
    assert lines_of(card, "Read 2")[0].startswith(
        f"Read 2, of 30 English names, drawn after a check by {OPUS} held the doubtful ones back: passed. ")


def test_the_counts_as_printed(card, made):
    text = report(card).splitlines()
    for line in (
        "Scorecard 223005Z-scorecard-ab12, made 2026-12-25.",
        f"Brands by {OPUS}: given for 4 products, no brand given for 3.",
        f"Brands by {SONNET}: given for 5 products, no brand given for 2.",
        "Both gave a brand for 3 products: the same for 2, different for 1.",
        "English names held back in release 2026-12-22.1: 3. For two different brands, 1; by the check, 1; by hand, 1.",
        "Sizes the model read, against the site's list (the registry) of 2026-11-25, for 6 products: agree, 0; no size "
        "where the registry has one, 0; a size where the registry has none, 1; neither has a size, 5; a count against "
        "a weight, 0; a real difference, 0. Left out, no longer on that list: 1.",
        "Each run's answers, from its own record. An answer that breaks a rule is dropped, and one can break several.",
        f"The names on the site ({OPUS}, run {made.shown.name}): 20,000 sent, 19,990 answered, 3 refused, 5 cut off, 2 "
        "failed another way; 40 answers dropped: a number in the English name that the chains' files do not give, 30; "
        "a brand that is not in the chains' files, 15.",
        f"The second reader, for the brands ({SONNET}, run {made.brands.name}): 20,000 sent, 19,993 answered, 0 "
        "refused, 7 cut off; 0 answers dropped.",
        "The everyday, brand and English searches were written by Grok 4.7.",
        "All three models scored are made by one company, Anthropic.",
        "Times the held-out half has been scored: 1.",
        "Distinct searches in the test: 12; in both of its halves, for different products: 1.",
        f"The scoring: {made.scoring.stem}, at {made.scoring.relative_to(made.data).as_posix()}, SHA-256 "
        f"{sha(made.scoring.read_bytes())}.",
        f"The frozen test: SHA-256 {made.frozen_sha}, scored over the site's list of 2026-11-23.",
        "The names: release 2026-12-22.1.",
        f"The code: row A at commit {ROW_A_HEAD}, the scorer at commit {SCORER_HEAD}."):
        assert text.count(line) == 1, line
    for pair in card["only_one_found"]:
        first, second = pair["rows"]
        assert (f"{first} and {second}, of the 11 searches scored: found in the first 10 by {first} alone, "
                f"{pair['only'][first]['count']}; by {second} alone, {pair['only'][second]['count']}.") in text


def returned(function) -> list[ast.expr]:
    """What each return of a function gives, as its source writes it."""
    return [node.value for node in ast.walk(ast.parse(inspect.getsource(function))) if isinstance(node, ast.Return)]


def appended(function) -> list[ast.expr]:
    """What a function's source appends to its list."""
    return [node.args[0] for node in ast.walk(ast.parse(inspect.getsource(function)))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "append"]


def worded(node: ast.expr, module) -> str:
    """The words of a string a source writes out, or names; a value put in one reads as {}."""
    if isinstance(node, ast.Name):
        return getattr(module, node.id)
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)
    assert isinstance(node, ast.Constant) and isinstance(node.value, str), ast.dump(node)
    return node.value


def test_the_rules_in_print_are_every_rule_an_answer_can_break():
    """Read from the source of the checks (`shopper.readings`, and the check's own): a rule added, dropped or reworded
    there fails here until the table has its plain words."""
    module = shopper_readings
    rules = {worded(node, module) for node in returned(module.from_answer) if not isinstance(node, ast.Call)}
    rules |= {worded(node, module) for function in (module.text_problems, module.input_problems)
              for node in appended(function)}
    rules |= {worded(node.elts[0], module) for node in returned(module.he_problems) if node.elts}
    assert len(rules) == 25                                                                   # the premise
    page = {worded(node, module) for node in ast.walk(ast.parse(inspect.getsource(module.page_problems)))
            if isinstance(node, ast.JoinedStr)}
    assert page == {"a never phrase: {}", "the word {}"}
    assert set(RULES) == rules | {names_check.NOT_A_VERDICT, "en: markup: < or >"}
    plain = list(RULES.values())
    assert len(set(plain)) == len(plain) and all(page_problems(words) == [] for words in plain)
    assert RULES["size: past its bounds"] == "a size with too many digits"        # all that basket.units.bounded limits


def test_a_run_s_dropped_answers_are_told_in_plain_words(files, capsys, parts):
    """The most frequent first; the page's own rules, which quote what they found, told as one each; the JSON keeps the
    record's names; and a rule with no plain words is refused, with nothing written, never printed as it is."""
    dropped = {"size: a unit not in UNITS": 2, "en: a web address": 9, "en: the word 'us'": 1, "en: the word 'our'": 3,
               "en: a never phrase: 'best deal'": 1, "en: a never phrase: 'scam'": 1}
    assert all(f"en: {problem}" in dropped for text in ("us, our scam", "the best deal")
               for problem in page_problems(text))                                            # the premise
    runs = replace(parts.runs, sample=with_record(parts.runs.sample, dropped=dropped, dropped_answers=16))
    card = card_of(parts, runs=runs)
    assert next(run for run in card["answers"] if run["which"] == "sample")["dropped_by_rule"] == dropped
    [line] = lines_of(card, "The sample (")
    assert line.endswith("16 answers dropped: a web address in the English name, 9; an English name that speaks for "
                         "the site, 4; a phrase the site never uses, 2; a size in a unit not allowed, 2.")
    edit_record(files.sample, lambda record: record.update(dropped={"en: another rule": 1}))
    assert refused(files, capsys) == ("no plain words for the rule 'en: another rule': add them to names.scorecard; "
                                      "nothing was written\n")


def test_projected_costs_are_labelled(card, made):
    """Every dollar figure in print stands with its kind; the projected one is never without the word."""
    costs = [line for line in report(card).splitlines() if "$" in line]
    assert costs[0] == f"Cost of the names on the site ({OPUS}): $30.12, measured."
    assert costs[-2:] == ["Cost of the names on the site, with the second reader and the check: $70.00, measured.",
                          f"Cost of {HAIKU} for all 20,000 products, at the sample's rate: $3.33, projected."]
    assert len(costs) == 8 and [line.split(", ")[-1] for line in costs] == ["measured."] * 7 + ["projected."]


def test_the_public_words_are_plain(card, parts):
    """No "we", "our" or "us", no NEVER phrase and no markup, in the print and in the misses' opening."""
    assert page_problems(report(card)) == []
    opening = misses_doc(parts.scoring, parts.frozen).split("| Search |")[0]
    assert page_problems(opening) == [] and "$" not in opening
    assert not re.search(r"\b(?:en|he|size|brand): |UNITS", report(card))        # no rule's name as the code has it


# the misses

def table_of(doc: str) -> list[list[str]]:
    """The document's table, a list of cells a line after its head."""
    lines = doc.splitlines()
    begin = lines.index("| Search | Text | Barcode | A | B | C |")
    assert lines[begin + 1] == "|---|---|---|---|---|---|"
    return [line.removeprefix("| ").removesuffix(" |").split(" | ") for line in lines[begin + 2:]]


FOUND, OUT = "-", "not among the 50: "


def missing(search=SEARCHES[4], **causes) -> dict:
    """Rows A, B and C of a scoring of one search, `causes` why a row missed it; a row not given found it."""
    return {row: {"misses": [{"id": search.id, "cause": causes[row]}] if row in causes else [],
                  "places": {search.id: None if row in causes else 1}} for row in LIVE}


def test_the_misses_doc_lists_every_miss_with_its_reason(parts):
    """A line for every held-out search row A, B or C missed, in the freeze's order, with each row's reason and a dash
    where the row found it; none for a search all three found, or of the tuning half."""
    causes = {row: {miss["id"]: miss["cause"] for miss in parts.scoring["rows"][row]["misses"]} for row in LIVE}
    missed = set().union(*causes.values())
    lines = table_of(misses_doc(parts.scoring, parts.frozen))
    assert [line[0] for line in lines] == [search.id for search in SEARCHES if search.id in missed]
    held_out = [search for search in SEARCHES if search.barcode != TEA]
    assert 0 < len(lines) < len(held_out) and lines[0][0] == SEARCHES[0].id                 # the premise
    texts = {search.id: search for search in SEARCHES}
    cells = {None: FOUND, f"{OUT}today's search does not find it": "not found",
             f"{OUT}a word starts no token of it": "a word it lacks"}
    for search, text, barcode, *found in lines:
        assert (text, barcode) == (texts[search].text, texts[search].barcode)
        assert found == [cells[causes[row].get(search)] for row in LIVE]
    assert {cell for line in lines for cell in line[3:]} == set(cells.values())
    # a line for a search one row alone missed, whichever it is
    for row in LIVE:
        assert table_of(misses_doc({"rows": missing(**{row: "shown at 11"})}, parts.frozen)) == [
            [SEARCHES[4].id, "לחם", LOAF, *("place 11" if name == row else FOUND for name in LIVE)]]


def test_the_misses_doc_opens_in_plain_words(parts):
    """What the page covers, and what it does not; how many searches were scored and how many each version missed; what
    a dash and each reason in the table mean, and no reason the table does not hold."""
    doc = misses_doc(parts.scoring, parts.frozen)
    opening = doc[:doc.index("| Search |")]
    assert opening.startswith("\n".join([
        "# Every miss in the half of the test saved for the end", "",
        "Half of the test's searches were saved for the end, kept apart while the names and the search were tuned. "
        "This page lists every miss among those; the misses in the other half are not here. Each search looks for one "
        "product, and it is a miss when that product is not among the first 10 results.", "",
        "Three versions of the site's search were scored on the same 11 searches:", "",
        "- A, the site's search before the change, missed 9.",
        "- B, the new search over the names the chains publish, missed 4.",
        "- C, the new search with the AI's English and Hebrew names as well, missed 1.", "",
        "The table has a line for each search that at least one version missed. A dash means that version found the "
        "product. The reasons for a miss:", "",
        "- \"not found\": "]))
    listed = [line.split('"')[1] for line in opening.splitlines() if line.startswith('- "')]
    assert listed == ["not found", "a word it lacks"]
    # each reason alone, by whichever version gives it: the page explains that one and no other
    said = {cause: f'- "{cell}": {meaning}' for cause, (cell, meaning) in REASONS.items()}
    said["shown at 23"] = '- "place 14", for example: the product was shown, but in 14th place, past the first 10.'
    for row, (cause, line) in itertools.product(LIVE, said.items()):
        doc = misses_doc({"rows": missing(**{row: cause})}, parts.frozen)
        assert [found for found in doc.splitlines() if found.startswith('- "')] == [line], (row, cause)
        assert not any(word in doc for word in ("token", "word file", "tuning half", "held-out", "today's"))
    assert said[f"{OUT}today's list was full"] == (
        "- \"A's list was full\": A already showed 50 products, the most a search shows, and this was not one of them. B "
        "and C kept all that A showed here, so they had no room to add it.")
    assert all(len(cell) <= 25 for cell, _ in REASONS.values())


def test_the_reasons_are_every_cause_the_scorer_gives():
    """Read from the scorer's own source: a cause added, dropped or reworded there fails here until the table of
    reasons has it."""
    given = {worded(node.value, names_score) for node in ast.walk(ast.parse(inspect.getsource(names_score.misses)))
             if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "cause"}
    inner = {OUT + worded(node, names_score) for node in returned(names_score._cause)}
    made_up = {"shown at {}", f"{OUT}{{}}"}
    assert made_up < given and len(inner) == 6                                                # the premise
    assert set(REASONS) == (given - made_up) | inner
    assert len({cell for cell, _ in REASONS.values()}) == len(REASONS)


def test_a_cause_with_no_plain_words_is_refused(files, capsys, parts):
    """Never printed as the scorer has it, and nothing is written."""
    for cause in ("another cause", f"{OUT}another cause", "50 better matches", "shown at", "shown at 11 or so"):
        with pytest.raises(ScorecardRefused, match=f"^no plain words for the scorer's cause '{cause}': add them"):
            misses_doc({"rows": missing(B=cause)}, parts.frozen)
    edited(files, lambda record: record["rows"]["C"]["misses"][0].update(cause="another cause"))
    assert refused(files, capsys) == ("no plain words for the scorer's cause 'another cause': add them to "
                                      "names.scorecard; nothing was written\n")


def test_nothing_in_a_search_acts_as_markdown_or_html():
    """Each character Markdown, GitHub's included, or HTML would act on is a character reference, and a line break a
    space, so a search's text is one cell and shows as typed; Hebrew, quotes and digits stay as they are."""
    marks = "|`*_[]<>&\\~$"
    text = f"חלב \"3%\" {marks} שלם\n| x |\r\ny\u2028z"
    search = Search("1-everyday", "1", 2, "everyday", "1", text)
    frozen = Frozen(DAY, (), {}, (search,), {"1": "held_out"}, {}, {})
    doc = misses_doc({"rows": missing(search, A="shown at 50", C="shown at 11")}, frozen)
    shown = "".join(f"&#{ord(mark)};" for mark in marks)
    assert table_of(doc) == [["1-everyday", f"חלב \"3%\" {shown} שלם &#124; x &#124; y z", "1", "place 50", FOUND,
                              "place 11"]]
    assert doc.endswith(" |\n") and doc[doc.index("| Search |"):].count("\n") == 3


# its put

ENVIRON = {"GROCERY_AWS_ARN": "arn:aws:iam::123456789012:user/owner"}


def nowhere(environ, local_env):
    raise AssertionError("the archive was asked")


def test_a_scorecard_is_put_only_after_its_scoring(files, card, capsys):
    """A scorecard stays ten years and names its scoring by its key: with nothing at that very key it is refused, and
    nothing is put."""
    key, scoring = scorecard_key(NOW, card["id"]), card["rests_on"]["scoring_key"]
    path = files.data / key
    path.parent.mkdir(parents=True)
    path.write_bytes(scorecard_body(card))
    store = MemoryStore()
    store.put_record(scoring + ".bak", b"{}\n", NOW)            # a longer key beside it: the key itself is missing
    before, put = dict(store.objects), ["--data", str(files.data), "scorecard", "put", str(path)]
    assert main(put, environ=ENVIRON, archive=lambda environ, local_env: store, now=lambda: NOW) == 1
    assert capsys.readouterr() == ("", f"the archive holds no {scoring}, the scoring this scorecard is made from: put "
                                       "the scoring first (names score --put); nothing was put\n")
    assert store.objects == before
    store.put_record(scoring, files.scoring.read_bytes(), NOW)
    assert main(put, environ=ENVIRON, archive=lambda environ, local_env: store, now=lambda: NOW) == 0
    assert set(store.objects) == {*before, scoring, key}


def test_a_scorecard_is_put_once_at_the_key_its_path_mirrors(files, capsys):
    assert main(command(files), now=lambda: NOW) == 0
    [path] = (files.data / "names" / "scorecards").rglob("*.json")
    store, asked, later = MemoryStore(), [], NOW + timedelta(days=2)
    store.put_record(files.scoring.relative_to(files.data).as_posix(), files.scoring.read_bytes(), NOW)
    scored = dict(store.objects)

    def archive(environ, local_env):
        asked.append((environ, local_env))
        return store

    put = ["--data", str(files.data), "scorecard", "put", str(path)]
    capsys.readouterr()
    assert main(put, environ=ENVIRON, archive=archive, now=lambda: later) == 0
    key = path.relative_to(files.data).as_posix()                         # its own day's, not the put's
    assert capsys.readouterr().out == f"put {key}, locked\n"
    assert asked == [(ENVIRON, files.root / "scripts" / "local.env")]
    locked = {**scored, key: Stored(path.read_bytes(), "GOVERNANCE", later + timedelta(days=3650))}
    assert store.objects == locked
    assert main(put, environ=ENVIRON, archive=archive, now=lambda: later + timedelta(hours=1)) == 1
    assert capsys.readouterr().err == (f"the archive holds {key} already: a scorecard is put once; nothing was put\n")
    assert store.objects == locked
    with pytest.raises(ScorecardRefused, match=re.escape(key)):                         # another body too
        put_scorecard(store, key, b"{}", later)


def test_a_file_that_is_no_scorecard_is_not_put(files, card, capsys):
    """Refused before the archive is asked: a file that is not JSON, a scoring, a scorecard with a field missing or one
    more, an id of another form, or a time with no zone."""
    path = files.data / scorecard_key(NOW, card["id"])
    path.parent.mkdir(parents=True)
    bodies = [b"not JSON", b"\xff", b"[]", b"null", files.scoring.read_bytes()]
    bodies += [scorecard_body({name: value for name, value in card.items() if name != "cost"})]
    bodies += [scorecard_body({**card, **more}) for more in (
        {"another": 1}, {"id": "223005Z-score-ab12"}, {"id": "223005Z-scorecard-ab12/../x"}, {"id": 17},
        {"made": "2026-12-24T22:30:05"}, {"made": "yesterday"}, {"made": 17})]
    for body in bodies:
        path.write_bytes(body)
        assert main(["--data", str(files.data), "scorecard", "put", str(path)], archive=nowhere) == 1
        assert capsys.readouterr().err == (f"{path}: not a scorecard, as names scorecard make writes one; nothing was "
                                           "put\n"), body
    path.write_bytes(scorecard_body(card))
    assert put_key(files.data, path, scorecard_body(card)) == "names/scorecards/2026-12-25/223005Z-scorecard-ab12.json"


def test_a_scorecard_moved_from_where_it_was_made_is_not_put(files, card, capsys):
    """Its key is its path under --data, and a release names it by that path: so a copy elsewhere is refused."""
    body = scorecard_body(card)
    key = "names/scorecards/2026-12-25/223005Z-scorecard-ab12.json"
    for path, says in ((files.data / "names" / "scorecards" / "2026-12-24" / f"{card['id']}.json",
                        f"not at {key} under --data, where names scorecard make wrote it; nothing was put\n"),
                       (files.root / "card.json", "not under --data")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        assert main(["--data", str(files.data), "scorecard", "put", str(path)], archive=nowhere) == 1
        assert says in capsys.readouterr().err


def test_the_made_files_are_as_the_tests_take_them(made):
    """The fixture's premises: whole runs of their roles, no line failing a check, and a tuning scoring beside the
    held-out one."""
    assert (run_of(made.shown, "shown").failing, run_of(made.brands, "brands").failing) == (0, 0)
    assert _scorings(made.data) == sorted([made.scoring, made.data / "names" / "scorings" / "tuning.json"])
