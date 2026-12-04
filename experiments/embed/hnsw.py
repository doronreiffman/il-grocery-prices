"""Throwaway (docs/embedding-search.md, grade: throwaway). The speed-index extra (that design, section 6, step 7, and
the owner's answer to its question 2): an HNSW index from DuckDB's vss extension over L's stored name vectors, and for
each of the 942 tuning texts the share of the exact ten nearest names the index returns. It is used by no arm and
changes no table.

    PYTHONPATH=src:offline .venv/bin/python experiments/embed/hnsw.py <data> <extension folder>

<extension folder> holds vss, installed there beforehand (SET extension_directory to it, then INSTALL vss), after its
file passed the one-month rule; this script only loads it. It reads, under <data>/embed/, vectors-large-names.parquet,
vectors-large-texts.parquet (the 942 tuning texts' vectors, as the model step wrote them; the freeze is not opened) and
nearest-large.json (numpy's exact ten, check 2's), and writes hnsw-large.json.

In an in-memory DuckDB: the name vectors in a FLOAT[1024] table, and an unindexed copy of it; an HNSW index on the
first at the extension's default build and search settings (none is set), with metric 'cosine', so that it answers
the exact search's question (the metric names the question; it is not a tuned setting). The script stops unless
EXPLAIN shows an HNSW index scan for the search statement on the indexed table, and none on the copy.

The search's vector stays inside DuckDB: for each text, SET VARIABLE q to its stored vector, then every timed
statement reads getvariable('q'), so no statement pays for turning a Python list into a parameter (the review's C1:
about 67 ms a vector at 1,024 numbers). Timed, per text, in turn:
  - the index: its ten names, by the cosine distance to q, from the indexed table;
  - the exact ten: the same statement on the unindexed copy (a full scan; like for like);
  - the arms' form: every name's cosine to q, all of them ranked and fetched (arms.py's statement, the vector from q).
Times are perf_counter seconds around each statement's execute and fetch, on this Mac with whatever else is running;
SET VARIABLE is timed apart.

The index is built twice, the second time after DROP INDEX (a build runs on several threads and need not repeat
itself): recall at 10 for each build (the share of numpy's ten names among the index's ten, the headline, since
numpy's ten are check 2's reference), and how many texts' ten names differ between the builds. A tie: an index name
outside numpy's ten whose distance is within 0.000001 of DuckDB's own exact tenth on the unindexed copy, so both sides
come from one engine (the review's N8).
"""
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import duckdb

DIM = 1024
TEN = 10
TOLERANCE = 1e-6
SET = "SET VARIABLE q = (SELECT vec FROM texts WHERE text = ?)"
SEARCH = ("SELECT name, array_cosine_distance(vec, getvariable('q')) AS distance FROM {table} ORDER BY distance "
          "LIMIT 10")
ARMS = ("SELECT name, array_cosine_similarity(vec, getvariable('q')) AS score FROM names_exact "
        "ORDER BY score DESC, name")
BUILD = "CREATE INDEX names_hnsw ON names_indexed USING HNSW (vec) WITH (metric = 'cosine')"


def _quantile(values: list[float], share: float) -> float:
    """By nearest rank."""
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, round(share * len(ordered)) - 1))]


def _times(values: list[float]) -> dict:
    return {"median_ms": round(statistics.median(values) * 1000, 3), "p95_ms": round(_quantile(values, 0.95) * 1000, 3),
            "max_ms": round(max(values) * 1000, 3), "total_s": round(sum(values), 2)}


def _timed(connection, sql: str, params=None) -> tuple[list, float]:
    tick = time.perf_counter()
    rows = connection.execute(sql, params).fetchall() if params else connection.execute(sql).fetchall()
    return rows, time.perf_counter() - tick


def _plan(connection, table: str) -> str:
    return "\n".join(row[1] for row in connection.execute("EXPLAIN " + SEARCH.format(table=table)).fetchall())


def _build(connection) -> dict:
    """One build, timed, with its info, and the plan check; stops unless the index scan is used."""
    began = time.perf_counter()
    connection.execute(BUILD)
    seconds = time.perf_counter() - began
    cursor = connection.execute("SELECT * FROM pragma_hnsw_index_info()")
    info = [dict(zip((column[0] for column in cursor.description), row)) for row in cursor.fetchall()]
    plans = {table: _plan(connection, table) for table in ("names_indexed", "names_exact")}
    if "HNSW_INDEX_SCAN" not in plans["names_indexed"] or "HNSW_INDEX_SCAN" in plans["names_exact"]:
        raise SystemExit("the search statement's plan does not use the HNSW index (or the copy's does); stopped")
    return {"build_s": round(seconds, 2), "index_info": info, "plans": plans}


def _score(found: list, plain: list, exact_tenth: float) -> tuple[int, int]:
    """Hits among numpy's ten, and ties: names outside them within TOLERANCE of DuckDB's exact tenth's distance."""
    wanted = {name for name, _ in plain}
    hits = sum(name in wanted for name, _ in found)
    ties = sum(name not in wanted and abs(distance - exact_tenth) < TOLERANCE for name, distance in found)
    return hits, ties


def _recall(rows: list[dict], key: str) -> dict:
    hits = [row[key]["hits"] for row in rows]
    return {"recall_at_10": sum(hits) / (TEN * len(rows)),
            "searches_by_hits": {str(count): number for count, number in sorted(Counter(hits).items(), reverse=True)},
            "ties_beside_misses": sum(row[key]["ties"] for row in rows),
            "searches_with_fewer_than_ten": sum(row[key]["returned"] < TEN for row in rows)}


def main(data: Path, extensions: Path) -> None:
    out = data / "embed"
    connection = duckdb.connect()
    connection.execute("SET memory_limit = '2GB'")
    connection.execute(f"SET extension_directory = '{extensions}'")
    connection.execute("LOAD vss")
    version = connection.execute("SELECT extension_version FROM duckdb_extensions() "
                                 "WHERE extension_name = 'vss' AND loaded").fetchone()
    if version is None:
        raise SystemExit("vss is not loaded; stopped")
    connection.execute(f"CREATE TABLE names_indexed AS SELECT name, vector::FLOAT[{DIM}] AS vec "
                       f"FROM read_parquet('{out / 'vectors-large-names.parquet'}')")
    connection.execute("CREATE TABLE names_exact AS SELECT * FROM names_indexed")
    connection.execute(f"CREATE TABLE texts AS SELECT text, vector::FLOAT[{DIM}] AS vec "
                       f"FROM read_parquet('{out / 'vectors-large-texts.parquet'}')")
    names = connection.execute("SELECT count(*) FROM names_indexed").fetchone()[0]
    texts = [row[0] for row in connection.execute("SELECT text FROM texts").fetchall()]
    nearest = json.loads((out / "nearest-large.json").read_text(encoding="utf-8"))
    if set(nearest) != set(texts):
        raise SystemExit("nearest-large.json's texts are not the stored texts; stopped")
    connection.execute(SET, [texts[0]])          # a value for q, so the plan check binds a vector
    builds = {"first": _build(connection)}
    rows, times = [], {"set_variable": [], "index": [], "exact_ten": [], "arms_form": []}
    for text in texts:
        _, seconds = _timed(connection, SET, [text])
        times["set_variable"].append(seconds)
        found, seconds = _timed(connection, SEARCH.format(table="names_indexed"))
        times["index"].append(seconds)
        exact, seconds = _timed(connection, SEARCH.format(table="names_exact"))
        times["exact_ten"].append(seconds)
        ranked, seconds = _timed(connection, ARMS)
        times["arms_form"].append(seconds)
        if len(ranked) != names:
            raise SystemExit(f"the arms' form ranked {len(ranked)} names, not {names}; stopped")
        plain = nearest[text]
        hits, ties = _score(found, plain, exact[-1][1])
        rows.append({"text": text, "exact_tenth": exact[-1][1], "first": {"hits": hits, "ties": ties,
                                                                           "returned": len(found),
                                                                           "ten": [name for name, _ in found]},
                     "exact_ten_same_names": {name for name, _ in exact} == {name for name, _ in plain}})
    connection.execute("DROP INDEX names_hnsw")
    builds["second"] = _build(connection)
    second_times = []
    for row in rows:
        connection.execute(SET, [row["text"]])
        found, seconds = _timed(connection, SEARCH.format(table="names_indexed"))
        second_times.append(seconds)
        hits, ties = _score(found, nearest[row["text"]], row["exact_tenth"])
        row["second"] = {"hits": hits, "ties": ties, "returned": len(found), "ten": [name for name, _ in found]}
    for name in ("first", "second"):
        builds[name].update(_recall(rows, name))
    builds["first"]["times"] = {kind: _times(values) for kind, values in times.items()}
    builds["second"]["times"] = {"index": _times(second_times)}
    result = {
        "duckdb": duckdb.__version__, "vss": {"extension_version": version[0]},
        "threads": connection.execute("SELECT current_setting('threads')").fetchone()[0],
        "names": names, "texts": len(rows), "metric": "cosine", "settings": "the extension's defaults; none set",
        "vector": "held in a DuckDB variable (SET VARIABLE q), read by getvariable('q') in every timed statement",
        "builds": builds,
        "tens_differ_between_builds": sum(set(row["first"]["ten"]) != set(row["second"]["ten"]) for row in rows),
        "tens_differ_in_order_between_builds": sum(row["first"]["ten"] != row["second"]["ten"] for row in rows),
        "exact_ten_same_names_as_numpy": sum(row["exact_ten_same_names"] for row in rows),
        "per_search": rows,
    }
    (out / "hnsw-large.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, default=str) + "\n",
                                         encoding="utf-8")
    first, second = builds["first"], builds["second"]
    print(f"HNSW over {names} names (vss {version[0]}, metric cosine, defaults), vector held in DuckDB. "
          f"First build {first['build_s']} s: recall at 10 {first['recall_at_10']:.4f}, by hits "
          f"{first['searches_by_hits']}, ties {first['ties_beside_misses']}. Second build {second['build_s']} s: "
          f"recall at 10 {second['recall_at_10']:.4f}, by hits {second['searches_by_hits']}, ties "
          f"{second['ties_beside_misses']}. Tens differing between builds: {result['tens_differ_between_builds']} "
          f"(in order: {result['tens_differ_in_order_between_builds']}). Times (first build): "
          + "; ".join(f"{kind} median {value['median_ms']} ms, p95 {value['p95_ms']} ms"
                      for kind, value in first["times"].items())
          + f"; second build's index median {second['times']['index']['median_ms']} ms, p95 "
            f"{second['times']['index']['p95_ms']} ms")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
