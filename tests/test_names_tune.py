"""The tuning report (docs/product-names-plan.md Task 14; docs/product-names.md sections 1 and 8): `names tune report
<run>` reads a tuning run's record and readings, the freeze's tuning half alone and the registry of its day, and prints
the answers by outcome, the answers dropped by rule and the Hebrew names left out by rule, the brands given and left
out, the size table against the registry's, and every result of a tuning search found only through a model's Hebrew
name.

The run is made by the batch's own code (`names.batch.run`) against the batch tests' stand-in client, so its record and
readings file are as a paid pass writes them. Products, names, sizes and answers are synthetic."""
import hashlib
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal

import duckdb
import pytest

from basket.extract import copy_sql, write_csv
from names import searches as names_searches
from names.__main__ import main
from names.batch import MODELS, run
from names.inputs import MAKER, NAME, Seen, Snapshot
from names.score import row_c
from names.searches import Frozen, Search, freeze_body
from names.tune import (AGREE, COUNT_WEIGHT, DIFFER, NEITHER, NONE_READ, NONE_REGISTERED, SIZE_ROWS, as_registry,
                        hebrew_only, size_row, size_table, tuning_searches)
from shopper.columns import COLUMNS
from shopper.history import REGISTRY, REGISTRY_NULLABLE, Covered, covered_path, read_covered
from shopper.readings import Reading
from shopper.wordindex import Extra
from test_names_batch import NOW, FakeClient, Sleeps, message, succeeded

DAY = date(2026, 11, 23)                     # the freeze's registry day
OPUS = MODELS["opus"]
STORE_TYPES = [column.key for column in COLUMNS]
GML = "gml"


def _code(n: int) -> str:
    return f"2{n:012d}"


SNACK, CHEESE, TORTILLA, WAFER, CRACKER, CHIPS, MILK = (_code(n) for n in range(1, 8))
NAMES = {                                    # each product's published names, one a store type, and its size
    SNACK: (("חטיף בוטנים 80 גרם", "חטיף בוטנים"), (Decimal(80), GML)),
    CHEESE: (("גבינה לבנה תנובה 5% 250 גרם",), (Decimal(250), GML)),
    TORTILLA: (("לאפה מקמח מלא 6 יח",), (Decimal(390), GML)),      # no word one letter off the model's "טורטייה"
    WAFER: (("ופל שוקולד",), None),
    CRACKER: (("קרקר מלוח",), None),
    CHIPS: (("צ'יפס מלוח 50 גרם",), (Decimal(50), GML)),
    MILK: (("חלב טרי 3% ליטר",), (Decimal(1000), GML)),
}
HELD = (MILK,)                               # the held-out half; every other product is the tuning half's
ANSWERS = {
    # "חטיף בוטנים" is a published name: left out, the reading kept
    SNACK: succeeded({"en": "Peanut snack", "he": ["במבה", "חטיף בוטנים"], "brand": "",
                      "size": {"amount": "80", "unit": "g"}}),
    # "במבה" is no name of a cheese: the kind of Hebrew name the report lists for the next prompt change to fix; the
    # third name is the cheese's published one, left out
    CHEESE: succeeded({"en": "White cheese 5%", "he": ["גבינה רזה", "במבה", "גבינה לבנה תנובה 5% 250 גרם"],
                       "brand": "תנובה", "size": {"amount": "0.25", "unit": "kg"}}),
    TORTILLA: succeeded({"en": "Whole wheat tortillas", "he": ["טורטייה"], "brand": "",
                         "size": {"amount": "6", "unit": "units"}}),
    WAFER: {"type": "succeeded", "message": message(None, stop="refusal")},
    CRACKER: {"type": "succeeded", "message": message('{"en": "Salted cr', stop="max_tokens")},
    # its Hebrew name is its published one, left out, and then the answer is dropped whole for its English name
    CHIPS: succeeded({"en": "Salted chips 50 g", "he": ["צ'יפס מלוח 50 גרם"], "brand": "",
                      "size": {"amount": "50", "unit": "g"}}),
}


def _search(code: str, style: str, text: str) -> Search:
    return Search(f"{code}-{style}", code, 2, style, "1", text)


SEARCHES = (
    _search(SNACK, "everyday", "במבה"),                # found only through Hebrew names: the snack's, and the cheese's
    _search(SNACK, "english", "peanut snack"),         # found through the English name
    _search(CHEESE, "brand_variant", "גבינה לבנה"),    # found through a published name
    _search(TORTILLA, "everyday", "טורטייה"),          # found only through the tortillas' Hebrew name
    _search(MILK, "everyday", "גבינה רזה"),            # held out: it would find the cheese only through a Hebrew name
)
ARGUMENTS = {"model": "opus", "products": "tuning", "max_usd": "8", "role": "compare", "slice": 5000,
             "dry_run": False, "read_all": False, "last_readings": None, "last_readings_sha256": None}


def _covered() -> dict[str, Covered]:
    return {code: Covered(code=code, title=min(names, key=lambda name: (-len(name), name)),
                          names=dict(zip(STORE_TYPES, names)), size=size, first_covered=DAY, last_wide={})
            for code, (names, size) in NAMES.items()}


def _write_registry(path, covered) -> None:
    """The products as the build's registry file holds them, a row per product and store type, sizes included and no
    last wide day."""
    rows = [(code, column, name, None if item.size is None else str(item.size[0]),
             None if item.size is None else item.size[1], DAY.isoformat(), None, DAY.isoformat())
            for code, item in covered.items() for column, name in item.names.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name("rows.csv")
    write_csv(rows, staged, REGISTRY)
    with duckdb.connect() as con:
        con.execute(copy_sql(staged, path, REGISTRY, REGISTRY_NULLABLE))
    staged.unlink()


def _snapshot() -> Snapshot:
    """What the model is given: each product's published names, and one manufacturer string."""
    return Snapshot({code: tuple(sorted([*(Seen(NAME, name, DAY, "shufersal") for name in names),
                                         Seen(MAKER, "תנובה" if code == CHEESE else "יצרן", DAY, "shufersal")]))
                     for code, (names, _) in NAMES.items()})


def _data(tmp_path, monkeypatch):
    """--data with the registry of the freeze's day and freeze.json, committed as FROZEN_SHA256 for the test; and a
    tuning run, made by the batch's own code, in its folder."""
    data = tmp_path / "data"
    path = covered_path(data / "tables", DAY)
    covered = _covered()
    _write_registry(path, covered)
    assert read_covered(path) == covered                # the premise: the file holds the products and their sizes
    halves = {code: "held_out" if code in HELD else "tuning" for code in covered}
    meta = {"model_shown": "Grok 4.7", "cursor_version": "2.1.0", "on": "2026-11-26",
            "answers_sha256": ["ab" * 32] * 6, "registry_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    body = freeze_body(DAY, covered, "ef" * 32, [], {"1": sorted(covered), "2-4": [], "5-9": []}, SEARCHES, halves,
                       meta)
    (data / "names" / "searches").mkdir(parents=True)
    (data / "names" / "searches" / "freeze.json").write_bytes(body)
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", hashlib.sha256(body).hexdigest())
    folder = data / "names" / "runs" / "2026-11-27" / "223000Z-batch-ab12"
    tuning = sorted(code for code, half in halves.items() if half == "tuning")
    made = run(FakeClient(ANSWERS), tuning, _snapshot(), OPUS, "compare", Decimal("8"), folder, lambda: NOW,
               commit="c0ffee" * 6 + "abcd", clean=True, sleep=Sleeps(), arguments=ARGUMENTS)
    assert made.ended == "sent"                         # the premise: a whole tuning pass
    return data, folder


def _files(root) -> dict:
    return {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}


def _report(data, folder, capsys) -> list[str]:
    before = _files(data)
    assert main(["--data", str(data), "tune", "report", str(folder)]) == 0
    assert _files(data) == before                       # it writes nothing: no rate.csv, no scoring, the run untouched
    return capsys.readouterr().out.splitlines()


def test_the_report_of_a_tuning_run(tmp_path, monkeypatch, capsys):
    """The run's answers by outcome, refused and cut off among them, the answers dropped by the rule each broke, and
    the Hebrew names left out by rule with the answers that lost one, kept apart from dropped; its readings; the
    brands given and left out; the size table, every row even at none; and each result of a tuning search found only
    through a model's Hebrew name, the product, its place in row C's list, its title and the model's Hebrew names of
    it, marked when it is the product searched for."""
    data, folder = _data(tmp_path, monkeypatch)
    assert _report(data, folder, capsys) == [
        f"{folder}: the tuning run of {OPUS}, role compare: products 6, sent 6",
        "answers: succeeded 4, refused 1, cut off 1",
        "answers dropped: 1 (en: a weight or a volume after a number: 1)",
        "Hebrew names left out: 3 (he: a name equal to a published one, once normalised: 3); the answers that lost "
        "one or more: 2 kept, 1 dropped whole for another rule",
        "readings: 3; lines of its readings file failing a check, left out: 0",
        "brands: given 1, left out 2",
        "sizes against the registry's: agree 2; no size where the registry has one 0; a size where the registry has "
        "none 0; neither has a size 0; a count against a weight 1; a real difference 0",
        "results of tuning searches found only through a model's Hebrew name, its own or another product's: 3",
        f"  {SNACK}-everyday 'במבה': {CHEESE} at 1, 'גבינה לבנה תנובה 5% 250 גרם', its Hebrew names 'גבינה רזה', "
        "'במבה'",
        f"  {SNACK}-everyday 'במבה': {SNACK} at 2, 'חטיף בוטנים 80 גרם', its Hebrew names 'במבה' (the product "
        "searched for)",
        f"  {TORTILLA}-everyday 'טורטייה': {TORTILLA} at 1, 'לאפה מקמח מלא 6 יח', its Hebrew names 'טורטייה' (the "
        "product searched for)",
    ]


def test_the_report_lists_results_found_only_through_a_model_hebrew_name(tmp_path, monkeypatch, capsys):
    """Row C over the tuning products' names against row C with the Hebrew names taken out: a result in the first
    list and not the second is listed, the product searched for or another one (a wrong Hebrew name the next prompt
    change fixes); a result found through the model's English name or a published name is not."""
    data, folder = _data(tmp_path, monkeypatch)
    found = [line for line in _report(data, folder, capsys) if line.startswith("  ")]
    assert [line.split(":")[0] for line in found] == [f"  {SNACK}-everyday 'במבה'"] * 2 + [
        f"  {TORTILLA}-everyday 'טורטייה'"]
    assert f"{CHEESE} at 1" in found[0] and "(the product searched for)" not in found[0]   # another product
    assert not [line for line in found if "peanut snack" in line or "גבינה לבנה'" in line.split(":")[0]]


def test_a_result_a_close_spelling_finds_is_not_the_hebrew_name_s():
    """The page shows it without the model's name, as the word one letter off, so it is not listed. The same name is
    listed for a product published under another word."""
    search, extras = SEARCHES[3], {TORTILLA: Extra("Whole wheat tortillas", ("Whole wheat tortillas", "טורטייה"))}
    for title, without, listed in (("טורטיה מקמח מלא", [TORTILLA], []), ("לאפה מקמח מלא", [], [(TORTILLA, 1)])):
        covered = {TORTILLA: replace(_covered()[TORTILLA], title=title, names={STORE_TYPES[0]: title})}
        assert row_c(covered, extras, [search.text]) == {search.text: [TORTILLA]}, title
        assert row_c(covered, {}, [search.text]) == {search.text: without}, title
        assert [(result.code, result.place) for result in hebrew_only([search], covered, extras)] == listed, title


def test_the_report_reads_the_tuning_half_alone(tmp_path, monkeypatch, capsys):
    """A held-out search is never read: the milk's search would find the cheese only through its Hebrew name, and
    nothing of it is listed."""
    data, folder = _data(tmp_path, monkeypatch)
    out = "\n".join(_report(data, folder, capsys))
    assert f"{MILK}-everyday" not in out and "'גבינה רזה':" not in out
    assert "found only through a model's Hebrew name, its own or another product's: 3" in out


@pytest.mark.parametrize("read, registered, row", [
    ((Decimal("80"), "g"), (Decimal("80"), GML), AGREE),
    ((Decimal("250"), "ml"), (Decimal("250"), GML), AGREE),
    ((Decimal("0.5"), "kg"), (Decimal("500"), GML), AGREE),             # a kilo is 1,000 grams
    ((Decimal("1.5"), "l"), (Decimal("1500"), GML), AGREE),             # a litre is 1,000 millilitres
    ((Decimal("6"), "units"), (Decimal("6"), "unit"), AGREE),
    ((Decimal("1"), "kg"), (Decimal("1"), GML), DIFFER),
    ((Decimal("2"), "l"), (Decimal("2"), GML), DIFFER),
    ((Decimal("500"), "g"), (Decimal("400"), GML), DIFFER),
    ((Decimal("4"), "units"), (Decimal("6"), "unit"), DIFFER),
    (None, (Decimal("500"), GML), NONE_READ),
    ((Decimal("1"), "units"), (Decimal("500"), GML), NONE_READ),       # one unit is no size, as the registry reads it
    ((Decimal("1.0"), "units"), (Decimal("2"), "unit"), NONE_READ),
    ((Decimal("500"), "g"), None, NONE_REGISTERED),
    (None, None, NEITHER),
    ((Decimal("1"), "units"), None, NEITHER),
    ((Decimal("6"), "units"), (Decimal("390"), GML), COUNT_WEIGHT),     # the trial's tortillas
    ((Decimal("390"), "g"), (Decimal("6"), "unit"), COUNT_WEIGHT),      # and the other way
    ((Decimal("6"), "units"), (Decimal("6"), GML), COUNT_WEIGHT),       # the same number, another kind
])
def test_the_size_table_keeps_a_count_against_a_weight_apart(read, registered, row):
    """A reading's size against the registry's, like with like: kilos and litres times 1,000, grams and millilitres
    against the registry's one kind of the two, a count against its count, one unit as no size; a count against a
    weight or a volume, either way, is a row of its own, never a real difference."""
    assert size_row(read, registered) == row


def test_the_size_table_counts_every_row():
    """The table counts each reading's row, every row given, at none too, in the order printed."""
    assert SIZE_ROWS == (AGREE, NONE_READ, NONE_REGISTERED, NEITHER, COUNT_WEIGHT, DIFFER)
    covered = _covered()
    readings = {code: Reading(code, "Peanut snack", (), "", size)
                for code, size in ((SNACK, (Decimal("80"), "g")), (CHEESE, (Decimal("6"), "units")),
                                   (TORTILLA, None))}
    assert size_table(readings, covered) == {AGREE: 1, NONE_READ: 1, NONE_REGISTERED: 0, NEITHER: 0,
                                             COUNT_WEIGHT: 1, DIFFER: 0}
    assert as_registry((Decimal("0.25"), "kg")) == (Decimal("250"), GML) and as_registry(None) is None


def _rewrite(folder, **fields) -> None:
    path = folder / "record.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**record, **fields}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


@pytest.fixture
def refused(capsys):
    """Runs the report and asserts it refused, wrote nothing and printed no report; gives its one line."""
    def go(data, folder) -> str:
        before = _files(data)
        assert main(["--data", str(data), "tune", "report", str(folder)]) == 1
        captured = capsys.readouterr()
        assert _files(data) == before and captured.out == ""
        return captured.err
    return go


def test_the_report_refuses_a_run_that_is_not_a_tuning_run(tmp_path, monkeypatch, refused):
    data, folder = _data(tmp_path, monkeypatch)
    _rewrite(folder, arguments={**ARGUMENTS, "products": "sample"})
    assert refused(data, folder) == (f"{folder}: not a tuning run (its products: 'sample'): the report reads the tuning "
                                     "half alone; nothing was reported\n")


@pytest.mark.parametrize("ended", ["waiting", "running", "stopped: the next product's reserve passes what is left"])
def test_the_report_refuses_a_run_not_ended_with_every_product_sent(tmp_path, monkeypatch, refused, ended):
    data, folder = _data(tmp_path, monkeypatch)
    _rewrite(folder, ended=ended)
    assert refused(data, folder) == (f"{folder}: the run did not end with every product sent (it ended: {ended!r}); "
                                     "nothing was reported\n")


@pytest.mark.parametrize("code", [MILK, _code(99)])        # held out, and in neither half
def test_the_report_refuses_a_reading_outside_the_tuning_half(tmp_path, monkeypatch, refused, code):
    data, folder = _data(tmp_path, monkeypatch)
    path = folder / "readings.jsonl"
    line = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    path.write_text(path.read_text(encoding="utf-8") + json.dumps({**line, "barcode": code}, ensure_ascii=False)
                    + "\n", encoding="utf-8")
    assert refused(data, folder) == (f"{folder}: a reading of {code}, a product outside the tuning half; nothing was "
                                     "reported\n")


def test_the_report_refuses_a_registry_changed_since_the_freeze(tmp_path, monkeypatch, refused):
    data, folder = _data(tmp_path, monkeypatch)
    path = covered_path(data / "tables", DAY)
    path.unlink()
    _write_registry(path, {code: item for code, item in _covered().items() if code != CHIPS})
    assert refused(data, folder) == f"{path}: its SHA-256 is not the freeze's registry's; nothing was reported\n"


def test_the_report_reads_a_record_from_before_names_were_left_out(tmp_path, monkeypatch, capsys):
    """A run's record from before the batch left out a bad Hebrew name (the first two tuning passes of 15 December
    2026) holds no count of names left out: the report says so on that line, and reads the rest as before."""
    data, folder = _data(tmp_path, monkeypatch)
    path = folder / "record.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    del record["he_left_out"], record["he_left_out_kept"], record["he_left_out_dropped"]
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = _report(data, folder, capsys)
    assert lines[3] == ("Hebrew names left out: not counted (the run is older than the count, and dropped whole any "
                        "answer with a bad Hebrew name)")
    assert lines[2] == "answers dropped: 1 (en: a weight or a volume after a number: 1)"
    assert lines[4] == "readings: 3; lines of its readings file failing a check, left out: 0"


def test_the_tuning_half_alone_in_the_search_list():
    """The searches read are the freeze's tuning half's, in the freeze's order."""
    frozen = Frozen(DAY, (), {}, SEARCHES, {code: "held_out" if code in HELD else "tuning" for code in NAMES}, {}, {})
    assert tuning_searches(frozen) == list(SEARCHES[:4])
