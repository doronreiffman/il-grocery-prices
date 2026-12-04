"""Throwaway (docs/embedding-search.md, grade: throwaway). The arms, the scoring and the checks (that design, sections 2,
6, 7 and 8), in the project's .venv on its DuckDB 1.5.6, with the scorer's own code: nothing under offline/names/ is
edited, and only the tuning half is read (loader.py).

    PYTHONPATH=src:offline .venv/bin/python experiments/embed/arms.py <data> known <row A source>
    PYTHONPATH=src:offline .venv/bin/python experiments/embed/arms.py <data> trigram
    PYTHONPATH=src:offline .venv/bin/python experiments/embed/arms.py <data> models
    PYTHONPATH=src:offline .venv/bin/python experiments/embed/arms.py <data> report

`known` (step 3): rows A and B through the scorer's own `row_a`, `first_step_differs`, `row_b` and `table`, held to the
recorded tuning-half scoring (RECORDED) in all 34 cells of each row, and in every search's place; any difference stops.
<row A source> holds commit 7ff9faf's src/, unpacked with `git archive 7ff9faf src | tar -x -C <folder>`, so its code
is that commit's as committed (the scorer's command checks a worktree's commit and status; row_a reads only src/).
`trigram` (step 4): T, and check 3. `models` (step 6): S and L, each by exact cosine in DuckDB over the model step's
stored vectors, one statement a search against every name; H from T and L; and check 2 against the model step's numpy
ten. `report` (step 6): the table, the pairs, the misses; results.json, and the report printed.

Every arm's file is arm-<arm>.json under <data>/embed/: for each text, its list (at most 50 products, best first), and
for T, S, L and H each searched product's place among all products, its best-matching name and the first product shown.
"""
import hashlib
import json
import math
import sys
import time
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

import duckdb

from loader import load, texts as tuning_texts
from names.score import (FIRST, _cell, _groups, first_step_differs, misses, row_a, row_b, table, weights)
from names.searches import BANDS, STYLES
from shopper.search import MAX_SHOWN, normalize

RECORDED = "names/scorings/2026-12-04/010926Z-score-81f0.json"
MODEL_ARMS = {"S": "small", "L": "large"}       # the arm, and its vectors' tag (model_step.py)
K = 60                                         # reciprocal rank fusion's constant, the paper's
GAP, ALPHA = 0.08, 0.05                        # a difference: a first-10 gap over 8 points and p under 0.05
TOLERANCE = 1e-6                               # check 2: a swap between cosines closer than this is no difference
DEPTHS = (1, 3)                                # beside the scorer's first 10 and 50
PAIRS = (("L", "T"), ("S", "T"), ("L", "S"), ("H", "T"), ("H", "L"))
SHOPPER = STYLES[1:]                           # everyday, brand_variant, english: the fifteen tests' styles


# The arms' shared rules ------------------------------------------------------------------------------------------

def rank_products(scored: Iterable[tuple[str, float]], codes_of: Mapping[str, Sequence[str]]) -> list[tuple]:
    """Products ranked by their best name's score, ties in barcode order: (code, score, best name). `scored` gives
    (name, score) pairs, best first, ties by name, so a product's first name met is its best."""
    best = {}
    for name, score in scored:
        for code in codes_of[name]:
            if code not in best:
                best[code] = (score, name)
    return sorted(((code, score, name) for code, (score, name) in best.items()), key=lambda row: (-row[1], row[0]))


def fuse(first: Sequence[str], second: Sequence[str]) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: a product scores 1/(K + its place) in each ranking that lists it, an arm that does not
    list it adding nothing; ties in barcode order. The rankings are each arm's full ranking, not its list of 50: T's
    every product sharing a piece, L's every product, so a product T does not rank at all is the one an arm does not
    list, and H ranks every product, past the 50 too (the coordinator's reading of section 2, 2026-12-04, matching
    section 7)."""
    score = defaultdict(float)
    for ranking in (first, second):
        for place, code in enumerate(ranking, 1):
            score[code] += 1 / (K + place)
    return sorted(score.items(), key=lambda row: (-row[1], row[0]))


def sign_test(only_first: int, only_second: int) -> float:
    """The exact two-sided sign test on the searches only one of two arms found."""
    n = only_first + only_second
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(only_first, only_second) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def pieces3(normalised: str) -> set[str]:
    """A normalised text's set of three-character pieces, a space added at each end."""
    padded = f" {normalised} "
    return {padded[i:i + 3] for i in range(len(padded) - 2)}


class Trigrams:
    """T (section 2): each normalised name's pieces, a piece weighing ln(N / the names holding it), N the distinct
    normalised names; a search scores a name by the cosine of the two weighted sets. A search's piece no name holds
    can match nothing and is left out: it would scale all of that search's scores alike. Sums run in the pieces' sorted
    order, so names of the same pieces score the same to the bit."""

    def __init__(self, names: Iterable[str]):
        self.keys = sorted({normalize(name) for name in names})
        sets = [sorted(pieces3(key)) for key in self.keys]
        held = defaultdict(list)
        for index, found in enumerate(sets):
            for piece in found:
                held[piece].append(index)
        count = len(self.keys)
        if any(len(indexes) == count for indexes in held.values()):
            raise ValueError("a piece every name holds weighs nothing")
        self.weight = {piece: math.log(count / len(indexes)) for piece, indexes in held.items()}
        self.held = dict(held)
        self.norm = [math.sqrt(sum(self.weight[piece] ** 2 for piece in found)) for found in sets]

    def scores(self, text: str) -> list[tuple[str, float]]:
        """(normalised name, cosine) for every name sharing a piece with the search, best first, ties by name."""
        found = sorted(piece for piece in pieces3(normalize(text)) if piece in self.weight)
        if not found:
            return []
        length = math.sqrt(sum(self.weight[piece] ** 2 for piece in found))
        dot = defaultdict(float)
        for piece in found:
            squared = self.weight[piece] ** 2
            for index in self.held[piece]:
                dot[index] += squared
        scored = [(self.keys[index], value / (self.norm[index] * length)) for index, value in dot.items()]
        return sorted(scored, key=lambda row: (-row[1], row[0]))


# Files -----------------------------------------------------------------------------------------------------------

def _out(data: Path) -> Path:
    return data / "embed"


def _write(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _targets(half) -> dict[str, list[str]]:
    """Each tuning text's searched products."""
    found = defaultdict(list)
    for search in half.searches:
        if search.barcode not in found[search.text]:
            found[search.text].append(search.barcode)
    return dict(found)


def _record(ranked: list[tuple], targets: Sequence[str]) -> dict:
    """A text's record: the list, and each searched product's place among all products and best name."""
    place = {row[0]: (index, row) for index, row in enumerate(ranked, 1)}
    found = {code: {"place": place[code][0], "name": place[code][1][2], "score": place[code][1][1]}
             if code in place else {"place": None, "name": None, "score": None} for code in targets}
    first = {"code": ranked[0][0], "name": ranked[0][2], "score": ranked[0][1]} if ranked else None
    return {"list": [row[0] for row in ranked[:MAX_SHOWN]], "targets": found, "first": first,
            "top": ranked[0][1] if ranked else None}


# known (step 3) --------------------------------------------------------------------------------------------------

def known(data: Path, source: Path) -> None:
    half, covered = load(data)
    texts = tuning_texts(half)
    recorded = _read(data / RECORDED)
    lists = {"A": row_a(source, covered, texts)}
    differs = first_step_differs(covered, lists["A"])
    if differs:
        raise SystemExit(f"{len(differs)} texts: today_lookup differs from row A; stopped")
    lists["B"] = row_b(covered, texts)
    shares = weights(covered)
    result = {}
    for row in ("A", "B"):
        cells = {key: asdict(cell) for key, cell in table(lists[row], half.searches, half.halves, "tuning",
                                                          shares).items()}
        want = recorded["rows"][row]["cells"]
        places = {search.id: (lists[row][search.text].index(search.barcode) + 1
                              if search.barcode in lists[row][search.text] else None) for search in half.searches}
        wrong = sorted(key for key in want.keys() | cells.keys() if cells.get(key) != want.get(key))
        moved = sorted(key for key in places if places[key] != recorded["rows"][row]["places"].get(key))
        if wrong or moved or len(want) != 34:
            raise SystemExit(f"row {row}: {len(wrong)} cells and {len(moved)} places differ from the recorded "
                             f"scoring (first cell {wrong[:1]}, first place {moved[:1]}); stopped")
        result[row] = {"cells_equal": len(cells), "places_equal": len(places)}
        _write(_out(data) / f"arm-{row}.json", {text: {"list": found} for text, found in lists[row].items()})
    result["first_step_differs"] = 0
    _write(_out(data) / "check-known.json", result)
    print(f"check 1: rows A and B equal the recorded scoring: {result}")


# trigram (step 4) ------------------------------------------------------------------------------------------------

def _trigram_lists(covered) -> tuple[Trigrams, dict[str, list[str]]]:
    """T, and each normalised name's products."""
    codes_of = defaultdict(set)
    for item in covered.values():
        for name in item.names.values():
            codes_of[normalize(name)].add(item.code)
    return Trigrams(name for item in covered.values() for name in item.names.values()), \
        {key: sorted(codes) for key, codes in codes_of.items()}


def trigram(data: Path) -> None:
    half, covered = load(data)
    began = time.perf_counter()
    index, codes_of = _trigram_lists(covered)
    records = {text: _record(rank_products(index.scores(text), codes_of), targets)
               for text, targets in _targets(half).items()}
    _write(_out(data) / "arm-T.json", records)
    # Check 3: every other-chain search is a published name of its own product, so in T that product shares the top
    # score.
    other = [search for search in half.searches if search.source == 1]
    failed = [search.id for search in other
              if records[search.text]["targets"][search.barcode]["score"] != records[search.text]["top"]]
    check = {"other_chain": len(other), "share_the_top": len(other) - len(failed), "failed": failed,
             "names": len(index.keys), "pieces": len(index.weight), "seconds": round(time.perf_counter() - began, 1)}
    _write(_out(data) / "check-trigram.json", check)
    print(f"T: {len(records)} texts in {check['seconds']} s; check 3: {check['share_the_top']} of {len(other)} "
          f"other-chain searches' products share T's top score")


# models (step 6) -------------------------------------------------------------------------------------------------

def _same_ten(duck: Sequence, plain: Sequence) -> bool:
    """Check 2: DuckDB's ten equal numpy's, but for swaps between cosines closer than TOLERANCE."""
    return len(duck) == len(plain) == 10 and all(
        duck_name == plain_name or abs(duck_score - plain_score) < TOLERANCE
        for (duck_name, duck_score), (plain_name, plain_score) in zip(duck, plain))


def models(data: Path) -> None:
    """S and L by exact cosine, H from T and L, and check 2. H fuses products' places, not names' scores, so it has no
    best-matching name of its own: an H record's `name` stays null, and its `halves` give each searched product's place
    and best-matching name in T (normalised) and in L (as published)."""
    half, covered = load(data)
    out = _out(data)
    targets = _targets(half)
    codes_of = defaultdict(list)
    for item in sorted(covered.values(), key=lambda item: item.code):
        for name in sorted(set(item.names.values())):
            codes_of[name].append(item.code)
    index, normalised_codes = _trigram_lists(covered)
    connection = duckdb.connect()
    connection.execute("SET memory_limit = '2GB'")
    statements, checks, records = {}, {}, {arm: {} for arm in ("S", "L", "H")}
    for arm, tag in MODEL_ARMS.items():
        dim = _read(out / f"full-{tag}.json")["dim"]
        for kind, column in (("names", "name"), ("texts", "text")):
            connection.execute(f"CREATE TABLE {kind}_{tag} AS SELECT {column}, vector::FLOAT[{dim}] AS vec "
                               f"FROM read_parquet('{out / f'vectors-{tag}-{kind}.parquet'}')")
        statements[arm] = (f"SELECT n.name, array_cosine_similarity(n.vec, t.vec) AS score FROM names_{tag} n, "
                           f"texts_{tag} t WHERE t.text = ? ORDER BY score DESC, n.name")
        checks[arm] = {"nearest": _read(out / f"nearest-{tag}.json"), "same": 0, "differ": [], "largest_gap": 0.0}
    began = time.perf_counter()
    for text, wanted in targets.items():
        ranked = {}
        for arm in MODEL_ARMS:
            scored = connection.execute(statements[arm], [text]).fetchall()
            if len(scored) != len(codes_of):
                raise SystemExit(f"{arm}: {len(scored)} names scored for one search, not {len(codes_of)}; stopped")
            ranked[arm] = rank_products(scored, codes_of)
            records[arm][text] = _record(ranked[arm], wanted)
            check, plain = checks[arm], checks[arm]["nearest"][text]
            if _same_ten(scored[:10], plain):
                check["same"] += 1
            else:
                check["differ"].append(text)
            by_name = dict(scored)
            check["largest_gap"] = max(check["largest_gap"], *(abs(by_name[name] - score) for name, score in plain))
        trigram_ranked = rank_products(index.scores(text), normalised_codes)
        fused = fuse([row[0] for row in trigram_ranked], [row[0] for row in ranked["L"]])
        places = {arm: {row[0]: {"place": place, "name": row[2]} for place, row in enumerate(rows, 1)}
                  for arm, rows in (("T", trigram_ranked), ("L", ranked["L"]))}
        record = _record([(code, score, None) for code, score in fused], wanted)
        for code in wanted:
            record["targets"][code]["halves"] = {arm: places[arm].get(code, {"place": None, "name": None})
                                                 for arm in ("T", "L")}
        records["H"][text] = record
    for arm in ("S", "L", "H"):
        _write(out / f"arm-{arm}.json", records[arm])
    summary = {arm: {"same": check["same"], "differ": check["differ"], "largest_gap": check["largest_gap"]}
               for arm, check in checks.items()}
    summary["seconds"] = round(time.perf_counter() - began, 1)
    _write(out / "check-models.json", summary)
    print(f"S, L and H: {len(targets)} texts in {summary['seconds']} s; check 2: "
          + "; ".join(f"{arm} {summary[arm]['same']} of {len(targets)} tens equal numpy's, largest cosine gap "
                      f"{summary[arm]['largest_gap']:.2e}" for arm in MODEL_ARMS))


# report (step 6) -------------------------------------------------------------------------------------------------

def cells(lists: Mapping[str, list[str]], half, shares: Mapping[str, float]) -> dict:
    """The scorer's table, and beside it the first 1 and 3 for the styles it gives them not, by its own `_groups` and
    `_cell`, the way `table` builds its cells."""
    found = table(lists, half.searches, half.halves, "tuning", shares)
    source1 = [search for search in half.searches if search.source == 1]
    for depth in DEPTHS:
        found[f"source1/first{depth}"] = _cell([(1.0, _groups(lists, source1, depth))])
    for style in ("everyday", "brand_variant"):
        by_band = {name: [search for search in half.searches if search.source == 2 and search.style == style and
                          search.band == name] for name, _, _ in BANDS}
        for depth in DEPTHS:
            for name, chosen in by_band.items():
                found[f"{style} {name}/first{depth}"] = _cell([(1.0, _groups(lists, chosen, depth))])
            found[f"{style}/first{depth}"] = _cell([(shares[name], _groups(lists, chosen, depth))
                                                    for name, chosen in by_band.items()])
    return found


def _column(style: str) -> str:
    return "source1" if style == "other_chain" else style


def pairs(found10: Mapping[str, Mapping[str, bool]], table_cells: Mapping, half) -> list[dict]:
    """For each pair and style, the searches only one of the two found in the first 10, the first-10 gap and the
    sign test; a difference stated only past both bars, and never for other chains' wording (section 9)."""
    rows = []
    for first, second in PAIRS:
        for style in STYLES:
            chosen = [search for search in half.searches if search.style == style]
            only_first = sum(found10[first][search.id] and not found10[second][search.id] for search in chosen)
            only_second = sum(found10[second][search.id] and not found10[first][search.id] for search in chosen)
            key = f"{_column(style)}/first10"
            gap = table_cells[first][key].share - table_cells[second][key].share
            p = sign_test(only_first, only_second)
            stated = style in SHOPPER and abs(gap) > GAP and p < ALPHA
            rows.append({"pair": f"{first} against {second}", "style": style, "searches": len(chosen),
                         f"only_{first}": only_first, f"only_{second}": only_second, "gap": gap, "p": p,
                         "verdict": ("not tested: the style checks the code" if style not in SHOPPER else
                                     f"{first if gap > 0 else second} ahead" if stated else "no difference shown")})
    return rows


def report(data: Path) -> None:
    half, covered = load(data)
    out = _out(data)
    shares = weights(covered)
    arms = ("A", "B", "T", "S", "L", "H")
    files = {arm: _read(out / f"arm-{arm}.json") for arm in arms}
    lists = {arm: {text: found["list"] for text, found in files[arm].items()} for arm in arms}
    table_cells = {arm: cells(lists[arm], half, shares) for arm in arms}
    found10 = {arm: {search.id: search.barcode in lists[arm][search.text][:FIRST] for search in half.searches}
               for arm in arms}
    title = {code: item.title for code, item in covered.items()}
    missed = {}
    for arm in ("A", "B"):
        missed[arm] = [{"id": miss.search.id, "style": miss.search.style, "text": miss.search.text,
                        "place": miss.place, "cause": miss.cause,
                        "first": (lambda shown: {"code": shown[0], "title": title[shown[0]]} if shown else None)(
                            lists[arm][miss.search.text])}
                       for miss in misses(lists[arm], half.searches, half.halves, "tuning", arm, covered, {})]
    for arm in ("T", "S", "L", "H"):
        missed[arm] = []
        for search in half.searches:
            if found10[arm][search.id]:
                continue
            record = files[arm][search.text]
            target = record["targets"][search.barcode]
            first = record["first"]
            missed[arm].append({"id": search.id, "style": search.style, "text": search.text, **target,
                                "first": None if first is None else {**first, "title": title[first["code"]]}})
    result = {
        "half": "tuning", "searches": len(half.searches), "products": len(covered),
        "freeze_sha256": hashlib.sha256((data / "names" / "searches" / "freeze.json").read_bytes()).hexdigest(),
        "registry_day": half.registry_day.isoformat(), "registry_sha256": half.registry_sha256,
        "weights": shares,
        "cells": {arm: {key: asdict(cell) for key, cell in found.items()} for arm, found in table_cells.items()},
        "pairs": pairs(found10, table_cells, half), "misses": missed,
        "checks": {name: _read(out / f"check-{name}.json") for name in ("known", "trigram", "models")},
        "model_step": {tag: {"first": _read(out / f"first-{tag}.json"), "full": _read(out / f"full-{tag}.json")}
                       for tag in MODEL_ARMS.values()},
    }
    _write(out / "results.json", result)
    print(text_report(result))


def text_report(result: Mapping) -> str:
    """The table a line a column and measure, the pairs, and the misses' counts."""
    lines = ["Share found, the three shopper styles weighted by band; [low to high] resamples products."]
    measures = ("first1", "first3", "first10", "in50")
    columns = ["source1", *SHOPPER]
    for column in columns:
        for measure in measures:
            key = f"{column}/{measure}"
            row = "  ".join(f"{arm} {cell['share']:6.1%} [{cell['low']:.1%} to {cell['high']:.1%}]"
                            for arm, found in result["cells"].items() for cell in [found[key]])
            lines.append(f"{key:24} {row}")
    lines.append("Pairs (first 10): searches only one arm found, the gap, the sign test's p, the verdict")
    for pair in result["pairs"]:
        first, second = pair["pair"].split(" against ")
        lines.append(f"  {pair['pair']:12} {pair['style']:14} only {first} {pair[f'only_{first}']:3}, only {second} "
                     f"{pair[f'only_{second}']:3}; gap {pair['gap'] * 100:+6.1f} points; p {pair['p']:.4f}: "
                     f"{pair['verdict']}")
    for arm, found in result["misses"].items():
        lines.append(f"Row {arm}: {len(found)} searches without their product in the first {FIRST}")
    return "\n".join(lines)


if __name__ == "__main__":
    folder, command = Path(sys.argv[1]), sys.argv[2]
    if command == "known":
        known(folder, Path(sys.argv[3]))
    else:
        {"trigram": trigram, "models": models, "report": report}[command](folder)
