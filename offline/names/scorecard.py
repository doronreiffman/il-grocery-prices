"""The scorecard (docs/product-names.md section 8, "Also on the scorecard"; docs/product-names-plan.md Task 22): the one
held-out scoring, the runs behind it, the reads of 200 names and the release, as one small public record; and the
document of every miss. The README's table is copied from the printed text by hand.

What it is made from. The held-out scoring (`names.score`), whole: rows A, B, C, C2 and C3, the sample's three rows and
its `runs`. The release that scoring names, by its file's SHA-256. The freeze, by its SHA-256. The runs, found by their
ids under --data's names/runs/ and each held to the readings the scoring names (`runs_of`): the shown run (row C), the
two later readings (C2, C3), the release's brands run and the run of the sample alone, the last two among the sample's
rows; the shown and the brands runs' records, which the counts and the dollars come from, are held to the release's
SHA-256s too (`names.release.check_records`). The check of the shown and the brands run (`names.check.check_of`). The
two draws of the read, marked and tallied by `names.read`, neither of them open: an open read's answers can still
change, and the scorecard cannot. Anything else is refused (ScorecardRefused, or the refusal of the module that reads
it), with nothing written.

What it holds (`scorecard`), a JSON object:
  - "interval": how each cell's low and high were made: the method, the draws the scoring's record counts and the
    percentiles the scorer takes. A cell whose draws all gave one share, as when every search missed, keeps its low and
    high there, equal, and is printed with no range;
  - "live": rows A, B and C, each what it is in words and its cells as the scoring holds them; "later_readings": C2 and
    C3 the same way; "sample": the comparison on a sample, its size, then a row a model, the shown run's model first and
    the others by model id: the products of the sample it gave a usable name (the scoring's count: a reading that
    breaks no written rule, of a product in that day's registry, whether or not the release holds the name back, since
    search files a held name too), and how many of its answers were cut off or dropped, of all its run was sent, "of"
    saying whether that is a full run or the sample;
  - "only_one_found": for A and B, B and C, A and C, the searches one of the two found among the first 10 and the other
    did not, each way, and how many were scored;
  - "reads": each draw's result, the owner's settled counts and each reader's marks, the names that add a kind apart
    from the faults;
  - "brands": given and none given, for the shown and the brands run, a brand that normalises to nothing being none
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

The print (`report`) is worked from that object alone, a line a fact; the ids of `only_one_found` stay in the file. Its
opening says how a range is made and, since a cell with none is not certain, how far off its share could still be: 3
divided by the products (the rule of three, for a 95% bound), for each count of products the live rows hold. The rules a
dropped answer broke are printed in the words of RULES and PAGE_RULES, the JSON keeping the record's. A sample row whose
model had CUT_OFF_SHARE of its answers or more cut off says that it partly measures the length limit, with the other
models' counts.

The misses (`misses_doc`): Markdown. It says which half of the test it covers, how many searches were scored and how
many each of rows A, B and C missed, and what each reason means; then a line for every held-out search one of them
missed, in the freeze's order. A search's text is another's, so every character Markdown or HTML would act on goes in as
a character reference, and a line break as a space (`_cell_text`). A cause is told in the words of REASONS, the scoring
keeping the scorer's.

Public words. REASONS holds every cause `names.score` gives, and RULES with PAGE_RULES every rule an answer can break
(`shopper.readings`, `names.check`): the tests read both from those modules' source. A cause or a rule with no words
here is refused, never printed as the code has it.

A scorecard is put once (`put_scorecard`), at the key its path under --data mirrors: names/scorecards/<the Israel day it
was made>/<its id>.json, the id `collector.run.new_run_id(made, "scorecard")` (`put_key`), and only once the archive
holds the scoring it is made from, at that scoring's key.
"""
import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from names.batch import COMPARE, READINGS
from names.check import Checked, held_back
from names.read import OPEN, PASS_WRONG, READERS, Tally
from names.release import BRANDS, ISRAEL, RUNS, SHOWN, Run, _ref, _sha256, check_records, held, run_of
from names.score import FIRST, PERCENTILES, SCORINGS, scoring_key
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
FIELDS = {"v", "id", "made", "interval", "live", "later_readings", "sample", "only_one_found", "reads", "brands",
          "held", "sizes", "answers", "cost", "test", "rests_on"}
METHOD = ("each cell's products drawn again at random, as many as it has, each with all its searches, and within each "
          "group for a weighted share; low and high are the drawn shares at the two percentiles")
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
# Why a version of the search missed a product: the scorer's cause (`names.score.misses`), then its words in the misses'
# table and what they mean. Beside these, "shown at <n>" is told as "place <n>".
OUT = "not among the 50: "
REASONS = {
    f"{OUT}today's search does not find it": ("not found", "A does not find the product by these words."),
    f"{OUT}today's list was full": (
        "A's list was full", "A already showed 50 products, the most a search shows, and this was not one of them. B "
        "and C kept all that A showed here, so they had no room to add it."),
    f"{OUT}a word starts no token of it": (
        "a word it lacks", "one of the words searched for is not in the product's names, as a whole word or as the "
        "start of one."),
    f"{OUT}50 better matches": ("outranked", "a list holds 50 products, and others came ahead of this one."),
    f"{OUT}no word file read holds it": (
        "not reached", "when a word is typed only in part, the search looks at 50 of the products that fit it, and for "
        "a single letter at none. This product was not among them."),
    f'{OUT}dropped: a "without" search it does not fit': (
        "not said to be without", "the search asks for a product without something, such as sugar, and no name "
        "shoppers see says that this product is without it. It is left out on purpose."),
    f"{OUT}nothing added: the search names a second thing": (
        "two things named", "the search asks for a product without something and also names a second thing, which "
        "could be one more to avoid. Only strict matches are shown then, and this product was not one."),
}
SHOWN_AT = re.compile("shown at ([0-9]+)")
# The rules a dropped answer broke, in plain words: by the rule's name in the run's record, or, for the page's own
# rules, whose names quote what they found, by its form.
RULES = {
    "answer: not an object of en, he, brand and size": "an answer not in the form asked for",
    "en: not a string": "an English name that is not text",
    "he: not a list of strings": "Hebrew names not in the form asked for",
    "brand: not a string": "a brand that is not text",
    "size: not an object of amount and unit, both strings": "a size not in the form asked for",
    "size: amount not a plain decimal": "a size that is not a plain number",
    "en: not 3 to 60 characters": "an English name too short or too long",
    "en: a character outside its set": "a character not allowed in the English name",
    "en: no English letter": "an English name with no English letter in it",
    "en: ends on a joining word": "an English name that stops at a joining word, such as \"with\"",
    "en: a web address": "a web address in the English name",
    "en: a weight or a volume after a number": "a weight or a volume in the English name",
    "en: a number not in the input": "a number in the English name that the chains' files do not give",
    "en: markup: < or >": "an angle bracket in the English name",
    "he: more than three names": "more than three Hebrew names",
    "he: a name not 2 to 30 characters": "a Hebrew name too short or too long",
    "he: a character outside its set": "a character not allowed in a Hebrew name",
    "he: a name with no letter": "a Hebrew name with no letter in it",
    "he: two names alike once normalised": "two Hebrew names that are the same",
    "he: a name equal to a published one, once normalised": "a Hebrew name the chains publish already",
    "brand: over 30 characters": "a brand too long",
    "brand: a character outside its set": "a character not allowed in the brand",
    "brand: not in the input": "a brand that is not in the chains' files",
    "size: not above zero": "a size of zero or less",
    "size: past its bounds": "a size with too many digits",
    "size: a unit not in UNITS": "a size in a unit not allowed",
    "a control character": "a character that does not print",
    "markup: < or >": "an angle bracket",
    "answer: not an object of a note and a verdict, fits or doubtful": "a verdict not in the form asked for",
}
PAGE_RULES = ((re.compile("en: a never phrase: .+"), "a phrase the site never uses"),
              (re.compile("en: the word .+"), "an English name that speaks for the site"))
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
    """The held-out scorings under --data's names/scorings/, the first file of each by path, whatever its name: files
    of one id are copies of one scoring, and a file with no id is its own. A file that is no scoring counts for
    nothing."""
    found: dict[str, Path] = {}
    for path in sorted(path for path in (data / SCORINGS).rglob("*") if path.is_file()):
        try:
            record = json.loads(path.read_bytes())
        except ValueError:           # not JSON or UTF-8
            continue
        if isinstance(record, dict) and record.get("half") == HELD_OUT:
            found.setdefault(str(record.get("id", path)), path)
    return list(found.values())


def sample_rows(scoring: Mapping) -> list[str]:
    """The sample's rows: the shown run's model first, then the others by model id."""
    own = SAMPLE + scoring["runs"]["C"]["model"]
    return sorted((row for row in scoring["rows"] if row.startswith(SAMPLE)), key=lambda row: (row != own, row))


def refuse_misses(data: Path, path: Path) -> None:
    """ScorecardRefused for a document of misses that is not a Markdown file outside --data, links followed: it is
    written over, and --data holds files with no other copy."""
    if path.suffix != ".md":
        raise ScorecardRefused(f"{path}: --misses is not a Markdown file, whose name ends in .md; nothing was written")
    if any(folder.exists() and folder.samefile(data) for folder in path.resolve().parents):
        raise ScorecardRefused(f"{path}: --misses is under --data, whose files are never written over: give it a file "
                               "elsewhere; nothing was written")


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
    check_records(data, release, "written")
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
    """For each of PAIRS, how many searches were scored, and those one row found among the first 10 and the other did
    not, each way."""
    found = {row: {search for search, place in rows[row]["places"].items() if place is not None and place <= FIRST}
             for row in LIVE}
    return [{"rows": [first, second], "scored": len(rows[first]["places"]),
             "only": {row: {"count": len(found[row] - found[other]), "searches": sorted(found[row] - found[other])}
                      for row, other in ((first, second), (second, first))}} for first, second in PAIRS]


def _read(drawn: Mapping, counted: Tally) -> dict:
    """A draw's read: its result, what the owner settled and each reader's marks, the kind added apart. ScorecardRefused
    for an open one (the module's docstring)."""
    draw = drawn.get("draw", 1)
    if counted.result == OPEN:
        raise ScorecardRefused(f"read {draw} is open: its answers can still change, and the scorecard cannot; nothing "
                               "was written")
    readers = [{"reader": name, "model": READERS[name], "faults": {mark: counts[mark] for mark in FAULT_WORDS},
                "brand": counts["brand"], "adds_kind": counts["adds_kind"]} for name, counts in counted.readers.items()]
    return {"draw": draw, "names": len(drawn["codes"]), "checker": drawn.get("checker"),
            "result": counted.result, "wrong": counted.wrong, "passes_at_most": PASS_WRONG,
            "unsettled": counted.unsettled, "called_wrong": counted.flagged, "at_random": counted.spot,
            "wrong_at_random": counted.spot_wrong, "readers": readers}


def _brands(shown: Run, brands: Run) -> dict:
    """Brands given, none given, agreed on and different (the module's docstring)."""
    given = [{code for code, reading in run.readings.items() if normalize(reading.brand)} for run in (shown, brands)]
    both, differ = len(given[0] & given[1]), len(held(shown.readings, brands.readings))
    return {**{name: {"model": run.marks["model"], "given": len(codes), "none_given": len(run.readings) - len(codes)}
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
        "v": 1, "id": card_id, "made": made.astimezone(timezone.utc).isoformat(),
        "interval": {"method": METHOD, "resamples": scoring["resamples"],
                     "percentiles": [per_mille / 10 for per_mille in PERCENTILES]},
        "live": live, "later_readings": later, "sample": _sample(scoring, runs),
        "only_one_found": _only_one_found(rows),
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


def _range(cell: Mapping) -> str:
    """A cell's range, or that it has none, when every draw gave one share: a range of no width reads as certainty."""
    return "no range" if cell["low"] == cell["high"] else f"{cell['low']:.1%} to {cell['high']:.1%}"


def _range_lines(card: Mapping) -> list[str]:
    """How a range is made, and how far off a share with none could be, for the products the live rows' cells hold (the
    module's docstring)."""
    products = sorted({cell["products"] for row in card["live"] for cell in row["cells"].values()})
    first, *others = [(f"{300 / count:.0f}", f"{count:,}") for count in products]
    off = ", ".join([f"up to about {first[0]} points with {first[1]} products", *(f"{far} with {of}" for far, of in others)])
    return ["The range in brackets is a 95% interval, made by drawing the scored products again at random, "
            f"{card['interval']['resamples']:,} times.",
            "Where no search found its product, or every one did, each draw gives the same share and there is no "
            f"range. The true share could still be off, by {off}."]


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
        found = "; ".join(f"{name} {cell['hits']:,}, {weighted}{cell['share']:.1%} ({_range(cell)})"
                          for name, cell in cells)
        _, first = cells[0]
        lines.append(f"{where}, {MEASURE_WORDS[measure]}, of {first['searches']:,} searches for {first['products']:,} "
                     f"products: {found}")
    return lines


def _sample_lines(sample: Mapping, day: str) -> list[str]:
    """The comparison on a sample: what it is, a line a model, then the cells."""
    size, rows = sample["products"], sample["rows"]
    lines = [f"{sample['label'].capitalize()}: the new search again, with one model's names at a time, for the same "
             f"{size:,} products alone.",
             "Compare these rows with one another and not with row C: here only the sample's products carry a model's "
             "name.",
             "A name counts as usable when its answer broke none of the written rules and its product was on the "
             f"site's list on {day}. Names held back from the pages count too, here and in row C, since search still "
             "finds a product by them."]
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


def _plain_rule(rule: str) -> str:
    """A rule an answer broke, in plain words; ScorecardRefused for one with none (the module's docstring)."""
    if rule in RULES:
        return RULES[rule]
    for form, words in PAGE_RULES:
        if form.fullmatch(rule):
            return words
    raise ScorecardRefused(f"no plain words for the rule {rule!r}: add them to names.scorecard; nothing was written")


def _answer_line(run: Mapping) -> str:
    """A run's answers on one line, the rules the dropped ones broke in plain words, the most frequent first."""
    broken = Counter()
    for rule, count in run["dropped_by_rule"].items():
        broken[_plain_rule(rule)] += count
    rules = _listed(dict(sorted(broken.items(), key=lambda told: (-told[1], told[0]))))
    failed = f", {run['failed']:,} failed another way" if run["failed"] else ""
    return (f"{RUN_WORDS[run['which']].capitalize()} ({run['model']}, run {run['run']}): {run['sent']:,} sent, "
            f"{run['answered']:,} answered, {run['refused']:,} refused, {run['cut_off']:,} cut off{failed}; "
            f"{run['dropped']:,} answers dropped{f': {rules}' if rules else ''}.")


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
         *_range_lines(card),
         "A weighted share counts each group of products by its share of the site's list."],
        [*(f"{row['row']}: {row['what']}." for row in live), *_cell_lines(live, "row")],
        [*(f"{row['row']}: {row['what']}." for row in later), *_cell_lines([live[-1], *later], "row")],
        _sample_lines(card["sample"], rests["registry_day"]),
        [f"{first} and {second}, of the {pair['scored']:,} searches scored: found in the first {FIRST} by {first} "
         f"alone, {pair['only'][first]['count']:,}; by {second} alone, {pair['only'][second]['count']:,}."
         for pair in card["only_one_found"] for first, second in [pair["rows"]]],
        *(_read_lines(read) for read in card["reads"]),
        [*(f"Brands by {brands[name]['model']}: given for {brands[name]['given']:,} products, no brand given for "
           f"{brands[name]['none_given']:,}." for name in ("shown", "brands")),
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


def _reason(cause: str) -> str:
    """The scorer's cause of a miss as the table tells it; ScorecardRefused for one with no plain words."""
    place = SHOWN_AT.fullmatch(cause)
    if place:
        return f"place {place[1]}"
    if cause not in REASONS:
        raise ScorecardRefused(f"no plain words for the scorer's cause {cause!r}: add them to names.scorecard; nothing "
                               "was written")
    return REASONS[cause][0]


def misses_doc(scoring: Mapping, frozen: Frozen) -> str:
    """The document of misses (the module's docstring)."""
    rows = scoring["rows"]
    reasons = {row: {miss["id"]: _reason(miss["cause"]) for miss in rows[row]["misses"]} for row in LIVE}
    lines = [f"| {search.id} | {_cell_text(search.text)} | {search.barcode} | "
             + " | ".join(reasons[row].get(search.id, FOUND) for row in LIVE) + " |"
             for search in frozen.searches if any(search.id in found for found in reasons.values())]
    held = {cell for found in reasons.values() for cell in found.values()}
    said = [f'- "{cell}": {meaning}' for cell, meaning in REASONS.values() if cell in held]
    if any(cell.startswith("place ") for cell in held):
        said.insert(0, f'- "place 14", for example: the product was shown, but in 14th place, past the first {FIRST}.')
    return "\n".join([
        "# Every miss in the half of the test saved for the end", "",
        "Half of the test's searches were saved for the end, kept apart while the names and the search were tuned. "
        "This page lists every miss among those; the misses in the other half are not here. Each search looks for one "
        f"product, and it is a miss when that product is not among the first {FIRST} results.", "",
        f"Three versions of the site's search were scored on the same {len(rows['A']['places']):,} searches:", "",
        *(f"- {row}, {WHAT[row]}, missed {len(rows[row]['misses']):,}." for row in LIVE), "",
        "The table has a line for each search that at least one version missed. A dash means that version found the "
        "product. The reasons for a miss:", "", *said, "",
        "| Search | Text | Barcode | A | B | C |", "|---|---|---|---|---|---|", *lines]) + "\n"


# its place

def scorecard_key(made: datetime, card_id: str) -> str:
    """SCORECARDS, the Israel day the scorecard was made, and its id."""
    return f"{SCORECARDS}{made.astimezone(ISRAEL).date().isoformat()}/{card_id}.json"


def put_key(data: Path, path: Path, body: bytes, undone: str = "put") -> str:
    """The key the scorecard at `path` is put at, and a release names it by: its path under --data. ScorecardRefused,
    saying what was not done (`undone`), when the file is not a scorecard, or is not where `names scorecard make` wrote
    it."""
    try:
        card = json.loads(body)
        if type(card) is not dict or set(card) != FIELDS or not SCORECARD_ID.fullmatch(card["id"]):
            raise ValueError
        made = datetime.fromisoformat(card["made"])
        if made.utcoffset() is None:
            raise ValueError
    except (ValueError, TypeError):      # not JSON or UTF-8, a field missing, more or of another kind
        raise ScorecardRefused(f"{path}: not a scorecard, as names scorecard make writes one; nothing was "
                               f"{undone}") from None
    key = _ref(data, path).key
    if key != scorecard_key(made, card["id"]):
        raise ScorecardRefused(f"{path}: not at {scorecard_key(made, card['id'])} under --data, where names scorecard "
                               f"make wrote it; nothing was {undone}")
    return key


def put_scorecard(store, key: str, body: bytes, now: datetime) -> str:
    """Put the scorecard once, write-once under the lock, at its key; ScorecardRefused, nothing put, when the key is
    there already, of the same body or another, or when the archive holds nothing at the key of the scoring it names."""
    there = sorted(store._keys(key))
    if there:
        raise ScorecardRefused(f"the archive holds {', '.join(there)} already: a scorecard is put once; nothing was "
                               "put")
    scoring = json.loads(body)["rests_on"]["scoring_key"]
    if scoring not in store._keys(scoring):
        raise ScorecardRefused(f"the archive holds no {scoring}, the scoring this scorecard is made from: put the "
                               "scoring first (names score --put); nothing was put")
    store.put_record(key, body, now)
    return key
