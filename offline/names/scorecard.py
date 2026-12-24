"""The scorecard (docs/product-names.md section 8, "Also on the scorecard"; docs/product-names-plan.md Task 22): the one
held-out scoring, the runs behind it, the reads of 200 names and the release, as one small public record; and the
document of every miss. The README's table is copied from the printed text by hand.

What it is made from. The held-out scoring (`names.score`), whole: rows A, B, C, C2 and C3, the sample's three rows and
its `runs`. The release that scoring names, by its file's SHA-256. The freeze, by its SHA-256. The runs, found by their
ids under --data's names/runs/ and each held to the readings the scoring names (`runs_of`): the shown run (row C), the
two later readings (C2, C3), the release's brands run and the run of the sample alone, the last two among the sample's
rows. The check of the shown and the brands run (`names.check.check_of`). The two draws of the read, marked and tallied
by `names.read`. Anything else is refused (ScorecardRefused, or the refusal of the module that reads it), with nothing
written.

What it holds (`scorecard`), a JSON object:
  - "live": rows A, B and C, each what it is in words and its cells as the scoring holds them; "later_readings": C2 and
    C3 the same way; "sample": the comparison on a sample, its size, then a row a model, the shown run's model first and
    the others by model id: the products of the sample it gave a usable name (the scoring's count: a reading that
    passes the checks, of a product in that day's registry), and how many of its answers were cut off or dropped, of all
    its run was sent, "of" saying whether that is a full run or the sample;
  - "only_one_found": for A and B, B and C, A and C, the searches one of the two found among the first 10 and the other
    did not, each way;
  - "reads": each draw's result, the owner's settled counts and each reader's marks, the names that add a kind apart
    from the faults;
  - "brands": given and left out, for the shown and the brands run, a brand that normalises to nothing being none
    (`names.release.held`'s rule), and of the products both gave one, how many agree and how many differ; "held": the
    release's held list by why: the two brands differ, else the check holds the name back, else by hand;
  - "sizes": `names.tune.size_table` of the shown run against the registry of the run's own day, which holds the
    products it read; one the registry has lost since is left out and counted;
  - "answers": each run's sent, answered, refused, cut off, failed any other way and dropped, with the rules broken,
    from its record.json, since such an answer is not in the readings file;
  - "cost": each run's spent_usd as its record has it, and the sum for the names on the site (the shown run, the brands
    run and the check), "measured"; and the sample's own model over the shown run's products at the sample's rate,
    "projected". Every figure carries its kind, in the JSON and in print. Dollars are Decimals, from strings to strings;
  - "test": the model that wrote source 2's searches, from the freeze; the maker of the three models; how many held-out
    scorings there are (`held_out_scorings`); and of the distinct searches, once normalised, how many stand in both
    halves (the halves are dealt by product, so for different products);
  - "rests_on": the scoring's id, key and SHA-256, the freeze's SHA-256, the registry's day, row A's commit, the
    scorer's commit and the release's id.

The print (`report`) is worked from that object alone, a line a fact; the ids of `only_one_found` stay in the file. A
sample row whose model had CUT_OFF_SHARE of its answers or more cut off says that it partly measures the length limit,
with the other models' counts.

The misses (`misses_doc`): Markdown, a line for every held-out search that row A, B or C missed, in the freeze's order.
A search's text is another's, so every character Markdown or HTML would act on goes in as a character reference, and a
line break as a space (`_cell_text`).

A scorecard is put once (`put_scorecard`), at the key its path under --data mirrors: names/scorecards/<the Israel day it
was made>/<its id>.json, the id `collector.run.new_run_id(made, "scorecard")` (`put_key`).
"""
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from names.batch import COMPARE, READINGS
from names.check import Checked, held_back
from names.read import PASS_WRONG, READERS, Tally
from names.release import BRANDS, ISRAEL, RUNS, SHOWN, Run, _ref, _sha256, held, run_of
from names.score import FIRST, SCORINGS, scoring_key
from names.searches import HELD_OUT, STYLES, Frozen
from names.tune import SIZE_ROWS, size_table
from shopper.history import Covered
from shopper.release import ReleaseFile
from shopper.search import normalize

SCORECARDS = "names/scorecards/"
SCORECARD_ID = re.compile("[0-9]{6}Z-scorecard-[0-9a-f]{4}")     # collector.run.new_run_id(made, "scorecard")
LIVE, LATER = ("A", "B", "C"), ("C2", "C3")
SAMPLE = "sample "                              # a sample row's key: this, then the model
SAMPLE_ROWS = 3
PAIRS = (("A", "B"), ("B", "C"), ("A", "C"))
MEASURED, PROJECTED = "measured", "projected"
MAKER = "Anthropic"                             # who makes every model scored (names.batch.MODELS)
CUT_OFF_SHARE = Decimal("0.01")
CENT = Decimal("0.01")
FIELDS = {"v", "id", "made", "live", "later_readings", "sample", "only_one_found", "reads", "brands", "held", "sizes",
          "answers", "cost", "test", "rests_on"}
WHAT = {
    "A": "the site's search before the change",
    "B": "the new search over the names the chains publish",
    "C": "the new search with the AI's English and Hebrew names as well",
    "C2": "as C, with the same model's second reading of the tested products",
    "C3": "as C, with the same model's third reading of the tested products",
}
SAMPLE_LABEL, FULL_RUN = "a comparison on a sample", "a full run"
# What each run is, in the order they are listed.
RUN_WORDS = {"shown": "the names on the site", "brands": "the second reader, for the brands",
             "C2": "the second reading of the tested products", "C3": "the third reading of the tested products",
             "sample": "the sample", "check": "the check of the names"}
ON_THE_SITE = ("shown", "brands", "check")      # what the names on the site cost
COLUMN_WORDS = {"source1": "Another chain's name for the product", "everyday": "Everyday Hebrew",
                "brand_variant": "Hebrew with the brand or the variety", "english": "English"}
BAND_WORDS = {"": "all products", "1": "products in 1 type of store", "2-4": "products in 2 to 4 types of store",
              "5-9": "products in 5 to 9 types of store"}
MEASURE_WORDS = {f"first{FIRST}": f"found in the first {FIRST}", "in50": "found among the 50 shown",
                 "first1": "found in first place", "first3": "found in the first 3"}
FAULT_WORDS = {"wrong": "wrong", "missing": "leaving out something that matters", "guess": "adding a detail not stated",
               "style": "in unnatural English"}
BRAND_SAID = {"right": "right", "common_word": "an ordinary word taken for a brand", "other_brand": "another brand",
              "left_out": "left out", "invented": "invented", "none": "none to give"}
ACTIVE = re.compile(r"[|`*_\[\]<>&\\~$]")       # what Markdown, GitHub's included, or HTML would act on
FOUND = "-"                                     # a row that found the search, in the misses' table


class ScorecardRefused(Exception):
    """A scorecard's input or its put refused; nothing was written or put."""


@dataclass(frozen=True)
class Runs:
    """The runs behind a held-out scoring (`runs_of`); `sample` the one that read the sample alone."""
    shown: Run
    brands: Run
    second: Run
    third: Run
    sample: Run


# what it is made from

def held_out_scorings(data: Path) -> list[Path]:
    """The files under --data's names/scorings/ that are held-out scorings, by path, whatever their names; a file that
    is no scoring counts for nothing."""
    found = []
    for path in sorted(path for path in (data / SCORINGS).rglob("*") if path.is_file()):
        try:
            record = json.loads(path.read_bytes())
        except ValueError:           # not JSON or UTF-8
            continue
        if isinstance(record, dict) and record.get("half") == HELD_OUT:
            found.append(path)
    return found


def sample_rows(scoring: Mapping) -> list[str]:
    """The sample's rows: the shown run's model first, then the others by model id."""
    own = SAMPLE + scoring["runs"]["C"]["model"]
    return sorted((row for row in scoring["rows"] if row.startswith(SAMPLE)), key=lambda row: (row != own, row))


def refuse_scoring(path: Path, scoring: Mapping, release_sha256: str, freeze_sha256: str) -> None:
    """ScorecardRefused unless the scoring read from `path` is a whole held-out one, of the release and the freeze with
    these SHA-256s (the module's docstring)."""
    if scoring.get("half") != HELD_OUT:
        raise ScorecardRefused(f"{path}: not a scoring of the held-out half; nothing was written")
    rows, runs = scoring.get("rows", {}), scoring.get("runs", {})
    samples = [row for row in rows if row.startswith(SAMPLE)]
    lacks = [f"row {row}" for row in (*LIVE, *LATER) if row not in rows]
    if len(samples) != SAMPLE_ROWS:
        lacks.append(f"the sample's {SAMPLE_ROWS} rows")
    lacks += [f"the run of row {row}" for row in ("C", *LATER, *samples) if row not in runs]
    if lacks:
        raise ScorecardRefused(f"{path}: not a whole held-out scoring, it lacks {', '.join(lacks)}; nothing was "
                               "written")
    if scoring["row_c_release_sha256"] != release_sha256:
        raise ScorecardRefused(f"{path}: scored under another release than the file given with --release, by SHA-256; "
                               "nothing was written")
    if scoring["freeze_sha256"] != freeze_sha256:
        raise ScorecardRefused(f"{path}: scored on another freeze than the one here, by SHA-256; nothing was written")


def _run(data: Path, entry: Mapping, role: str) -> Run:
    """The run an entry of the scoring's `runs` names, read as `names.release.run_of` reads one of `role`;
    ScorecardRefused when its folder is not there or holds other readings."""
    folders = [folder for folder in sorted((data / RUNS).glob("*/*")) if folder.name == entry["run"]]
    if len(folders) != 1:
        raise ScorecardRefused(f"{data / RUNS}: {len(folders)} folders of the scoring's run {entry['run']}, not one; "
                               "nothing was written")
    [folder] = folders
    if _sha256((folder / READINGS).read_bytes()) != entry["readings_sha256"]:
        raise ScorecardRefused(f"{folder / READINGS}: not the readings the scoring names, by SHA-256; nothing was "
                               "written")
    return run_of(folder, role)


def runs_of(data: Path, scoring: Mapping, release: ReleaseFile) -> Runs:
    """The scoring's runs (the module's docstring), its brands run the one whose readings the release names second."""
    entries = scoring["runs"]
    _, *others = sample_rows(scoring)
    named = release.files["readings"][1].sha256
    others.sort(key=lambda row: entries[row]["readings_sha256"] != named)
    brands, sample = others
    if entries[brands]["readings_sha256"] != named:
        raise ScorecardRefused(f"release {release.id}'s brands run is none of the scoring's runs; nothing was written")
    return Runs(shown=_run(data, entries["C"], SHOWN), brands=_run(data, entries[brands], BRANDS),
                second=_run(data, entries["C2"], COMPARE), third=_run(data, entries["C3"], COMPARE),
                sample=_run(data, entries[sample], COMPARE))


# what it holds

def _answers(record: Mapping) -> dict:
    """A run's answers by how they ended, and those dropped by rule, from its record (the module's docstring)."""
    outcomes = record["outcomes"]
    answered, refused, cut_off = (outcomes[name] for name in ("succeeded", "refused", "cut off"))
    return {"sent": record["sent"], "answered": answered, "refused": refused, "cut_off": cut_off,
            "failed": sum(outcomes.values()) - answered - refused - cut_off, "dropped": record["dropped_answers"],
            "dropped_by_rule": record["dropped"]}


def _sample(scoring: Mapping, runs: Runs) -> dict:
    """The comparison on a sample (the module's docstring)."""
    by_model = {run.marks["model"]: run for run in (runs.shown, runs.brands, runs.sample)}
    rows = []
    for row in sample_rows(scoring):
        entry = scoring["runs"][row]
        record = by_model[entry["model"]].record
        said = _answers(record)
        rows.append({"row": row, "model": entry["model"], "names": entry["names"],
                     "answers": {"of": FULL_RUN if record["arguments"]["products"] == "all" else "the sample",
                                 **{name: said[name] for name in ("sent", "cut_off", "dropped")}},
                     "cells": scoring["rows"][row]["cells"]})
    return {"label": SAMPLE_LABEL, "products": scoring["runs"][rows[0]["row"]]["products"], "rows": rows}


def _only_one_found(rows: Mapping) -> list[dict]:
    """For each of PAIRS, the searches one row found among the first 10 and the other did not, each way."""
    found = {row: {search for search, place in rows[row]["places"].items() if place is not None and place <= FIRST}
             for row in LIVE}
    return [{"rows": [first, second],
             "only": {row: {"count": len(found[row] - found[other]), "searches": sorted(found[row] - found[other])}
                      for row, other in ((first, second), (second, first))}} for first, second in PAIRS]


def _read(drawn: Mapping, counted: Tally) -> dict:
    """A draw's read: its result, what the owner settled and each reader's marks, the kind added apart."""
    readers = [{"reader": name, "model": READERS[name], "faults": {mark: counts[mark] for mark in FAULT_WORDS},
                "brand": counts["brand"], "adds_kind": counts["adds_kind"]} for name, counts in counted.readers.items()]
    return {"draw": drawn.get("draw", 1), "names": len(drawn["codes"]), "checker": drawn.get("checker"),
            "result": counted.result, "wrong": counted.wrong, "passes_at_most": PASS_WRONG,
            "unsettled": counted.unsettled, "called_wrong": counted.flagged, "at_random": counted.spot,
            "wrong_at_random": counted.spot_wrong, "readers": readers}


def _brands(shown: Run, brands: Run) -> dict:
    """Brands given, left out, agreed on and different (the module's docstring)."""
    given = [{code for code, reading in run.readings.items() if normalize(reading.brand)} for run in (shown, brands)]
    both, differ = len(given[0] & given[1]), len(held(shown.readings, brands.readings))
    return {**{name: {"model": run.marks["model"], "given": len(codes), "left_out": len(run.readings) - len(codes)}
               for name, run, codes in zip(("shown", "brands"), (shown, brands), given)},
            "both": both, "agree": both - differ, "differ": differ}


def _held(release: ReleaseFile, shown: Run, brands: Run, check: Checked) -> dict:
    """The release's held list by why each name is held, each counted once (the module's docstring)."""
    listed = set(release.held)
    differ = listed & set(held(shown.readings, brands.readings))
    checked = (listed & held_back(check)) - differ
    return {"names": len(listed), "brands": len(differ), "check": len(checked),
            "by_hand": len(listed) - len(differ) - len(checked)}


def _sizes(shown: Run, covered: Mapping[str, Covered], day: date) -> dict:
    """The size table of the shown run's readings of the products `covered`, the registry of `day`, holds."""
    readings = {code: reading for code, reading in shown.readings.items() if code in covered}
    return {"registry_day": day.isoformat(), "products": len(readings), "left_out": len(shown.readings) - len(readings),
            "rows": size_table(readings, covered)}


def _cost(records: Mapping[str, Mapping]) -> dict:
    """What each run cost, what the names on the site did, and the sample's model over every product, each figure with
    its kind (the module's docstring); `records` by RUN_WORDS' keys."""
    sample, products = records["sample"], records["shown"]["sent"]
    projected = Decimal(sample["spent_usd"]) / sample["sent"] * products
    return {"runs": [{"which": which, "run": record["run"], "model": record["model"], "usd": record["spent_usd"],
                      "kind": MEASURED} for which, record in records.items()],
            "names_on_the_site": {"of": list(ON_THE_SITE), "kind": MEASURED,
                                  "usd": str(sum(Decimal(records[which]["spent_usd"]) for which in ON_THE_SITE))},
            "projected": {"model": sample["model"], "products": products, "usd": str(projected.quantize(CENT)),
                          "kind": PROJECTED}}


def _test(frozen: Frozen, scorings: int) -> dict:
    """The facts of the test itself (the module's docstring)."""
    halves: dict[str, set[str]] = {}
    for search in frozen.searches:
        halves.setdefault(normalize(search.text), set()).add(frozen.halves[search.barcode])
    return {"searches_written_by": frozen.meta["model_shown"], "models_made_by": MAKER, "held_out_scorings": scorings,
            "distinct_searches": len(halves), "in_both_halves": sum(1 for found in halves.values() if len(found) > 1)}


def scorecard(scoring: Mapping, scoring_sha256: str, release: ReleaseFile, runs: Runs, check: Checked,
              reads: Sequence[tuple[Mapping, Tally]], frozen: Frozen, covered: Mapping[str, Covered], day: date,
              scorings: int, made: datetime, card_id: str) -> dict:
    """The scorecard (the module's docstring) of a scoring `refuse_scoring` let through and its `runs_of`: `reads` each
    draw's file and tally, `covered` the registry of `day`, the shown run's, `scorings` how many held-out scorings
    there are."""
    records = {"shown": runs.shown.record, "brands": runs.brands.record, "C2": runs.second.record,
               "C3": runs.third.record, "sample": runs.sample.record, "check": check.record}
    rows = scoring["rows"]
    live, later = ([{"row": row, "what": WHAT[row], "cells": rows[row]["cells"]} for row in group]
                   for group in (LIVE, LATER))
    return {
        "v": 1, "id": card_id, "made": made.astimezone(timezone.utc).isoformat(), "live": live,
        "later_readings": later, "sample": _sample(scoring, runs), "only_one_found": _only_one_found(rows),
        "reads": [_read(drawn, counted) for drawn, counted in reads], "brands": _brands(runs.shown, runs.brands),
        "held": _held(release, runs.shown, runs.brands, check), "sizes": _sizes(runs.shown, covered, day),
        "answers": [{"which": which, "run": record["run"], "model": record["model"], **_answers(record)}
                    for which, record in records.items()],
        "cost": _cost(records), "test": _test(frozen, scorings),
        "rests_on": {"scoring": scoring["id"], "scoring_sha256": scoring_sha256,
                     "scoring_key": scoring_key(datetime.fromisoformat(scoring["made"]), scoring["id"]),
                     "freeze_sha256": scoring["freeze_sha256"], "registry_day": scoring["registry_day"],
                     "row_a_commit": scoring["row_a_commit"], "scorer_commit": scoring["scored_at"],
                     "release": release.id},
    }


def scorecard_body(card: Mapping) -> bytes:
    """The scorecard's bytes: keys sorted, indented one space, a line break at the end."""
    return (json.dumps(card, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")


# in print

def _cell_order(key: str) -> tuple:
    """Where a cell's line stands: by column, the total before its bands, then by measure."""
    column, measure = key.split("/")
    style, _, band = column.partition(" ")
    return list(COLUMN_WORDS).index(style), list(BAND_WORDS).index(band), list(MEASURE_WORDS).index(measure)


def _cell_lines(rows: Sequence[Mapping], label: str) -> list[str]:
    """A line a cell, every row of `rows` on it, each named by its `label`; a style's total says its share is
    weighted."""
    lines = []
    for key in sorted(rows[0]["cells"], key=_cell_order):
        column, measure = key.split("/")
        style, _, band = column.partition(" ")
        where = COLUMN_WORDS[style] + ("" if style == "source1" else f", {BAND_WORDS[band]}")
        weighted = "weighted " if column in STYLES else ""
        cells = [(row[label], row["cells"][key]) for row in rows]
        found = "; ".join(f"{name} {cell['hits']:,}, {weighted}{cell['share']:.1%} ({cell['low']:.1%} to "
                          f"{cell['high']:.1%})" for name, cell in cells)
        _, first = cells[0]
        lines.append(f"{where}, {MEASURE_WORDS[measure]}, of {first['searches']:,} searches for {first['products']:,} "
                     f"products: {found}")
    return lines


def _sample_lines(sample: Mapping, day: str) -> list[str]:
    """The comparison on a sample: what it is, a line a model, then the cells."""
    size, rows = sample["products"], sample["rows"]
    lines = [f"{sample['label'].capitalize()}: the new search again, with one model's names at a time, for the same "
             f"{size:,} products alone.",
             f"A name is usable when it passed every check and its product was on the site's list on {day}."]
    for row in rows:
        said = row["answers"]
        whose = "its full run's" if said["of"] == FULL_RUN else "its"
        line = (f"{row['model']}: a usable name for {row['names']:,} of the {size:,}; of {whose} {said['sent']:,} "
                f"answers, {said['cut_off']:,} cut off at the length limit and {said['dropped']:,} dropped for "
                "breaking a rule.")
        if said["cut_off"] >= CUT_OFF_SHARE * said["sent"]:
            others = " and ".join(f"{other['answers']['cut_off']:,} of {other['answers']['sent']:,} ({other['model']})"
                                  for other in rows if other is not row)
            line += f" The other two models had {others} cut off, so this row partly measures that limit."
        lines.append(line)
    return lines + _cell_lines(rows, "model")


def _listed(counts: Mapping[str, int]) -> str:
    """Counts by what each is of, on one line, in their order."""
    return "; ".join(f"{words}, {count:,}" for words, count in counts.items())


def _read_lines(read: Mapping) -> list[str]:
    """A draw's read: its result, then each reader's marks, then the kind added, apart."""
    name = f"Read {read['draw']}"
    drawn = "" if read["checker"] is None else f", drawn after a check by {read['checker']} held the doubtful ones back"
    judged = read["called_wrong"] + read["at_random"]
    lines = [f"{name}, of {read['names']:,} English names{drawn}: {read['result']}. A person judged {judged:,} of "
             f"them, the {read['called_wrong']:,} an AI reader called wrong and {read['at_random']:,} others at "
             f"random: wrong, {read['wrong']:,}, with {read['wrong_at_random']:,} of those at random; not settled, "
             f"{read['unsettled']:,}. A read passes with {read['passes_at_most']} wrong at most, and none at random."]
    for reader in read["readers"]:
        faults = _listed({words: reader["faults"][mark] for mark, words in FAULT_WORDS.items()})
        brands = _listed({words: reader["brand"][mark] for mark, words in BRAND_SAID.items()})
        lines.append(f"{name}, as {reader['model']} marked the names: {faults}. The brands: {brands}.")
    kinds = ", ".join(f"{reader['adds_kind']:,} by {reader['model']}" for reader in read["readers"])
    return [*lines, f"{name}, names that add what kind of product it is, counted apart since it is no fault: {kinds}."]


def _answer_line(run: Mapping) -> str:
    """A run's answers on one line."""
    rules = _listed(dict(sorted(run["dropped_by_rule"].items())))
    failed = f", {run['failed']:,} failed another way" if run["failed"] else ""
    return (f"{RUN_WORDS[run['which']].capitalize()} ({run['model']}, run {run['run']}): {run['sent']:,} sent, "
            f"{run['answered']:,} answered, {run['refused']:,} refused, {run['cut_off']:,} cut off{failed}; "
            f"{run['dropped']:,} answers dropped{f' for the rules they broke ({rules})' if rules else ''}.")


def _money(cost: Mapping) -> str:
    """A cost and its kind, which never go apart."""
    return f"${Decimal(cost['usd']):,.2f}, {cost['kind']}"


def report(card: Mapping) -> str:
    """The scorecard in plain words, a line a fact, an empty line between two groups (the module's docstring)."""
    brands, kept, sizes, cost, test, rests = (card[name] for name in ("brands", "held", "sizes", "cost", "test",
                                                                      "rests_on"))
    live, later, projected = card["live"], card["later_readings"], cost["projected"]
    made = datetime.fromisoformat(card["made"]).astimezone(ISRAEL).date().isoformat()
    groups = [
        [f"Scorecard {card['id']}, made {made}.",
         f"Each test search looks for one product, and counts as found when that product is among the first {FIRST} "
         "results.",
         "The searches scored are the held-out half of the test, kept apart while the names and the search were tuned.",
         "The range in brackets is a 95% interval. A weighted share counts each group of products by its share of the "
         "site's list."],
        [*(f"{row['row']}: {row['what']}." for row in live), *_cell_lines(live, "row")],
        [*(f"{row['row']}: {row['what']}." for row in later), *_cell_lines([live[-1], *later], "row")],
        _sample_lines(card["sample"], rests["registry_day"]),
        [f"{first} and {second}: searches only {first} found in the first {FIRST}, {pair['only'][first]['count']:,}; "
         f"only {second}, {pair['only'][second]['count']:,}."
         for pair in card["only_one_found"] for first, second in [pair["rows"]]],
        *(_read_lines(read) for read in card["reads"]),
        [*(f"Brands by {brands[name]['model']}: given for {brands[name]['given']:,} products, left out for "
           f"{brands[name]['left_out']:,}." for name in ("shown", "brands")),
         f"Both gave a brand for {brands['both']:,} products: the same for {brands['agree']:,}, different for "
         f"{brands['differ']:,}.",
         f"English names held back in release {rests['release']}: {kept['names']:,}. For two different brands, "
         f"{kept['brands']:,}; by the check, {kept['check']:,}; by hand, {kept['by_hand']:,}.",
         f"Sizes the model read, against the site's list (the registry) of {sizes['registry_day']}, for "
         f"{sizes['products']:,} products: {_listed({row: sizes['rows'][row] for row in SIZE_ROWS})}. Left out, no "
         f"longer on that list: {sizes['left_out']:,}."],
        ["Each run's answers, from its own record. An answer that breaks a rule is dropped, and one can break several.",
         *(_answer_line(run) for run in card["answers"])],
        [*(f"Cost of {RUN_WORDS[run['which']]} ({run['model']}): {_money(run)}." for run in cost["runs"]),
         "Cost of the names on the site, with the second reader and the check: "
         f"{_money(cost['names_on_the_site'])}.",
         f"Cost of {projected['model']} for all {projected['products']:,} products, at the sample's rate: "
         f"{_money(projected)}."],
        [f"The everyday, brand and English searches were written by {test['searches_written_by']}.",
         f"All three models scored are made by one company, {test['models_made_by']}.",
         f"Times the held-out half has been scored: {test['held_out_scorings']:,}.",
         f"Distinct searches in the test: {test['distinct_searches']:,}; in both of its halves, for different "
         f"products: {test['in_both_halves']:,}."],
        [f"The scoring: {rests['scoring']}, at {rests['scoring_key']}, SHA-256 {rests['scoring_sha256']}.",
         f"The frozen test: SHA-256 {rests['freeze_sha256']}, scored over the site's list of {rests['registry_day']}.",
         f"The names: release {rests['release']}.",
         f"The code: row A at commit {rests['row_a_commit']}, the scorer at commit {rests['scorer_commit']}."]]
    return "\n\n".join("\n".join(lines) for lines in groups)


# the misses

def _cell_text(text: str) -> str:
    """Another's text for a Markdown table's cell: a character of ACTIVE as a character reference, a line break as a
    space."""
    return ACTIVE.sub(lambda found: f"&#{ord(found[0])};", " ".join(text.splitlines()))


def misses_doc(scoring: Mapping, frozen: Frozen) -> str:
    """The document of misses (the module's docstring)."""
    causes = {row: {miss["id"]: miss["cause"] for miss in scoring["rows"][row]["misses"]} for row in LIVE}
    lines = [f"| {search.id} | {_cell_text(search.text)} | {search.barcode} | "
             + " | ".join(_cell_text(causes[row].get(search.id, FOUND)) for row in LIVE) + " |"
             for search in frozen.searches if any(search.id in found for found in causes.values())]
    return "\n".join([
        "# Every search that missed", "",
        f"Each search in the test looks for one product, and it is a miss when that product is not among the first "
        f"{FIRST} results. The last three columns are three versions of the site's search: A is {WHAT['A']}, B is "
        f"{WHAT['B']}, and C is {WHAT['C']}. Each says why that version missed, or has a dash where it found the "
        "product; \"today's\" means version A's, and a \"token\" is one word of a product's names.", "",
        "| Search | Text | Barcode | A | B | C |", "|---|---|---|---|---|---|", *lines]) + "\n"


# its place

def scorecard_key(made: datetime, card_id: str) -> str:
    """SCORECARDS, the Israel day the scorecard was made, and its id."""
    return f"{SCORECARDS}{made.astimezone(ISRAEL).date().isoformat()}/{card_id}.json"


def put_key(data: Path, path: Path, body: bytes) -> str:
    """The key the scorecard at `path` is put at, its path under --data; ScorecardRefused when the file is not a
    scorecard, or is not where `names scorecard make` wrote it."""
    try:
        card = json.loads(body)
        if type(card) is not dict or set(card) != FIELDS or not SCORECARD_ID.fullmatch(card["id"]):
            raise ValueError
        made = datetime.fromisoformat(card["made"])
        if made.utcoffset() is None:
            raise ValueError
    except (ValueError, TypeError):      # not JSON or UTF-8, a field missing, more or of another kind
        raise ScorecardRefused(f"{path}: not a scorecard, as names scorecard make writes one; nothing was "
                               "put") from None
    key = _ref(data, path).key
    if key != scorecard_key(made, card["id"]):
        raise ScorecardRefused(f"{path}: not at {scorecard_key(made, card['id'])} under --data, where names scorecard "
                               "make wrote it; nothing was put")
    return key


def put_scorecard(store, key: str, body: bytes, now: datetime) -> str:
    """Put the scorecard once, write-once under the lock, at its key; ScorecardRefused, nothing put, when the key is
    there already, of the same body or another."""
    there = sorted(store._keys(key))
    if there:
        raise ScorecardRefused(f"the archive holds {', '.join(there)} already: a scorecard is put once; nothing was "
                               "put")
    store.put_record(key, body, now)
    return key
