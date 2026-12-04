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
EXPLAIN shows an HNSW index scan for the search statement. Then, for each text, in turn:
  - the index: its ten names, by the cosine distance to the text's vector, from the indexed table;
  - the exact ten: the same statement on the unindexed copy (a full scan; like for like);
  - the arms' statement (arms.py's `models`): every name's cosine to the text, all of them ranked and fetched.
Recall at 10 is the share of numpy's ten names among the index's ten; beside it, how many index names outside numpy's
ten have a cosine within 0.000001 of numpy's tenth (a tie, as check 2 allows). Times are perf_counter seconds around
each statement's execute and fetch, the vector passed as a parameter, on this Mac with whatever else is running.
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
SEARCH = "SELECT name, array_cosine_distance(vec, ?::FLOAT[1024]) AS distance FROM {table} ORDER BY distance LIMIT 10"
ARMS = ("SELECT n.name, array_cosine_similarity(n.vec, t.vec) AS score FROM names_indexed n, texts t WHERE t.text = ? "
        "ORDER BY score DESC, n.name")


def _quantile(values: list[float], share: float) -> float:
    """By nearest rank."""
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, round(share * len(ordered)) - 1))]


def _times(values: list[float]) -> dict:
    return {"median_ms": round(statistics.median(values) * 1000, 3), "p95_ms": round(_quantile(values, 0.95) * 1000, 3),
            "max_ms": round(max(values) * 1000, 3), "total_s": round(sum(values), 2)}


def main(data: Path, extensions: Path) -> None:
    out = data / "embed"
    connection = duckdb.connect()
    connection.execute("SET memory_limit = '2GB'")
    connection.execute(f"SET extension_directory = '{extensions}'")
    connection.execute("LOAD vss")
    version = connection.execute("SELECT extension_version, install_path FROM duckdb_extensions() "
                                 "WHERE extension_name = 'vss' AND loaded").fetchone()
    if version is None:
        raise SystemExit("vss is not loaded; stopped")
    connection.execute(f"CREATE TABLE names_indexed AS SELECT name, vector::FLOAT[{DIM}] AS vec "
                       f"FROM read_parquet('{out / 'vectors-large-names.parquet'}')")
    connection.execute("CREATE TABLE names_exact AS SELECT * FROM names_indexed")
    connection.execute(f"CREATE TABLE texts AS SELECT text, vector::FLOAT[{DIM}] AS vec "
                       f"FROM read_parquet('{out / 'vectors-large-texts.parquet'}')")
    names = connection.execute("SELECT count(*) FROM names_indexed").fetchone()[0]
    began = time.perf_counter()
    connection.execute("CREATE INDEX names_hnsw ON names_indexed USING HNSW (vec) WITH (metric = 'cosine')")
    build_s = time.perf_counter() - began
    cursor = connection.execute("SELECT * FROM pragma_hnsw_index_info()")
    info = [dict(zip((column[0] for column in cursor.description), row)) for row in cursor.fetchall()]
    vectors = dict(connection.execute("SELECT text, vec FROM texts").fetchall())
    probe = next(iter(vectors.values()))
    plans = {table: "\n".join(row[1] for row in connection.execute("EXPLAIN " + SEARCH.format(table=table),
                                                                    [probe]).fetchall())
             for table in ("names_indexed", "names_exact")}
    if "HNSW_INDEX_SCAN" not in plans["names_indexed"] or "HNSW_INDEX_SCAN" in plans["names_exact"]:
        raise SystemExit("the search statement's plan does not use the HNSW index (or the copy's does); stopped")
    nearest = json.loads((out / "nearest-large.json").read_text(encoding="utf-8"))
    if set(nearest) != set(vectors):
        raise SystemExit("nearest-large.json's texts are not the stored texts; stopped")
    rows, times = [], {"index": [], "exact_ten": [], "arms_statement": []}
    for text, vector in vectors.items():
        tick = time.perf_counter()
        found = connection.execute(SEARCH.format(table="names_indexed"), [vector]).fetchall()
        times["index"].append(time.perf_counter() - tick)
        tick = time.perf_counter()
        exact = connection.execute(SEARCH.format(table="names_exact"), [vector]).fetchall()
        times["exact_ten"].append(time.perf_counter() - tick)
        tick = time.perf_counter()
        ranked = connection.execute(ARMS, [text]).fetchall()
        times["arms_statement"].append(time.perf_counter() - tick)
        if len(ranked) != names:
            raise SystemExit(f"the arms' statement ranked {len(ranked)} names, not {names}; stopped")
        plain = nearest[text]
        wanted = {name for name, _ in plain}
        tenth = plain[-1][1]
        returned = [name for name, _ in found]
        hits = sum(name in wanted for name in returned)
        ties = sum(name not in wanted and abs((1 - distance) - tenth) < TOLERANCE for name, distance in found)
        rows.append({"text": text, "hits": hits, "ties": ties, "returned": len(returned),
                     "exact_ten_same_names": {name for name, _ in exact} == wanted})
    hits = [row["hits"] for row in rows]
    result = {
        "duckdb": duckdb.__version__, "vss": {"extension_version": version[0]},
        "threads": connection.execute("SELECT current_setting('threads')").fetchone()[0],
        "names": names, "texts": len(rows), "metric": "cosine", "settings": "the extension's defaults; none set",
        "build_s": round(build_s, 2), "index_info": info, "plans": plans,
        "recall_at_10": sum(hits) / (TEN * len(rows)),
        "searches_by_hits": {str(count): number for count, number in sorted(Counter(hits).items(), reverse=True)},
        "ties_beside_misses": sum(row["ties"] for row in rows),
        "searches_with_fewer_than_ten": sum(row["returned"] < TEN for row in rows),
        "exact_ten_same_names_as_numpy": sum(row["exact_ten_same_names"] for row in rows),
        "times": {kind: _times(values) for kind, values in times.items()},
        "per_search": rows,
    }
    (out / "hnsw-large.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, default=str) + "\n",
                                         encoding="utf-8")
    print(f"HNSW over {names} names (vss {version[0]}, metric cosine, defaults): built in {result['build_s']} s; "
          f"recall at 10 {result['recall_at_10']:.4f} over {len(rows)} searches; by hits "
          f"{result['searches_by_hits']}; ties beside misses {result['ties_beside_misses']}; "
          + "; ".join(f"{kind} median {value['median_ms']} ms, p95 {value['p95_ms']} ms"
                      for kind, value in result["times"].items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
