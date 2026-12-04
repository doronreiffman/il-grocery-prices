"""Throwaway (docs/embedding-search.md, grade: throwaway). The model step (that design, sections 4 and 5; section 6,
steps 1 and 5): run in .venv-embed only, importing nothing from the project, offline, on the CPU, on the Mac or on the
owner's Windows laptop (run_windows.py drives it there).

    python model_step.py first <model folder> <input folder> <tag> [<output folder>]
    python model_step.py full <model folder> <input folder> <tag> [<output folder>]

The input folder holds the loader's names.json, texts.json and first-1000.json; the output folder, by default the input
folder, takes what the step writes. `first` embeds first-1000.json's names and writes first-<tag>.json: the seconds to
load the model and to encode, the count, torch's threads. `full` embeds every name of names.json after "passage: " and
every text of texts.json after "query: " (the prefixes the models' card requires), and writes
vectors-<tag>-names.parquet (name, vector), vectors-<tag>-texts.parquet (text, vector), nearest-<tag>.json (each text's
ten nearest names by a plain numpy product of the unit vectors, with their cosines, for check 2, section 8) and
full-<tag>.json, the times. Both records also carry the wall time measured in the script from before its heavy imports,
the weights file's size, and on Windows the process's memory (measure.py), read before and after the model loads and
at the end; on the Mac the step is measured from outside by /usr/bin/time -l, as before.

The model loads from its folder (fetch_models.py), with local_files_only=True, trust_remote_code off and the Hub
offline; no text leaves the machine. Nothing is tuned: the batch is sentence-transformers' default, 32.
"""
import time

STARTED = time.perf_counter()

import json  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

import numpy as np  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

import measure  # noqa: E402

QUERY, PASSAGE = "query: ", "passage: "
BATCH = 32            # sentence-transformers' default
CHUNK = 2048          # texts a progress line
NEAREST = 10


def model(folder: Path) -> SentenceTransformer:
    found = SentenceTransformer(str(folder), device="cpu", local_files_only=True, trust_remote_code=False)
    # The prefixes are added here, by hand: the model must add none of its own.
    if any(found.prompts.values()) or found.default_prompt_name is not None:
        raise SystemExit(f"{folder}: the model carries prompts {found.prompts!r}; stopped")
    return found


def encode(found: SentenceTransformer, texts: list[str], prefix: str, what: str) -> np.ndarray:
    parts = []
    for start in range(0, len(texts), CHUNK):
        parts.append(found.encode([prefix + text for text in texts[start:start + CHUNK]], batch_size=BATCH,
                                  convert_to_numpy=True, show_progress_bar=False).astype(np.float32))
        print(f"{what}: {min(start + CHUNK, len(texts))} of {len(texts)}", file=sys.stderr, flush=True)
    return np.concatenate(parts)


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def nearest(texts: list[str], text_vectors: np.ndarray, names: list[str], name_vectors: np.ndarray) -> dict:
    """Each text's ten nearest names by cosine, best first, ties by name: a plain product of the unit vectors."""
    queries, keys = unit(text_vectors), unit(name_vectors)
    found = {}
    for start in range(0, len(texts), 128):
        scores = queries[start:start + 128] @ keys.T
        for row, text in zip(scores, texts[start:start + 128]):
            top = np.argpartition(-row, NEAREST)[:NEAREST * 3]       # room for ties at the edge
            ranked = sorted(top.tolist(), key=lambda index: (-float(row[index]), names[index]))[:NEAREST]
            found[text] = [[names[index], float(row[index])] for index in ranked]
    return found


def _table(column: str, values: list[str], vectors: np.ndarray) -> pa.Table:
    dim = vectors.shape[1]
    flat = pa.array(vectors.reshape(-1), type=pa.float32())
    return pa.table({column: pa.array(values, type=pa.string()),
                     "vector": pa.FixedSizeListArray.from_arrays(flat, dim)})


def _read(path: Path) -> list[str]:
    return json.loads(path.read_text(encoding="utf-8"))


def _private() -> int | None:
    found = measure.memory()
    return None if found is None else found["private"]


def _loaded(folder: Path) -> tuple[SentenceTransformer, dict]:
    """The model, and what its load cost: the seconds, and on Windows the private bytes before and after."""
    before, began = _private(), time.perf_counter()
    found = model(folder)
    return found, {"load_s": round(time.perf_counter() - began, 2), "private_before_load": before,
                   "private_after_load": _private()}


def _common(folder: Path, tag: str, dim: int) -> dict:
    return {"tag": tag, "model": str(folder), "dim": dim, "threads": torch.get_num_threads(), "torch": torch.__version__,
            "platform": sys.platform, "weights_bytes": (folder / "model.safetensors").stat().st_size}


def _finish(record: dict, out: Path, name: str) -> None:
    record["wall_s"] = round(time.perf_counter() - STARTED, 2)
    record["memory"] = measure.memory()
    (out / name).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(record), flush=True)


def first(folder: Path, data: Path, tag: str, out: Path) -> None:
    names = _read(data / "first-1000.json")
    found, load = _loaded(folder)
    began = time.perf_counter()
    vectors = encode(found, names, PASSAGE, "names")
    record = {**_common(folder, tag, int(vectors.shape[1])), "count": len(names), **load,
              "encode_s": round(time.perf_counter() - began, 2)}
    _finish(record, out, f"first-{tag}.json")


def full(folder: Path, data: Path, tag: str, out: Path) -> None:
    names, texts = _read(data / "names.json"), _read(data / "texts.json")
    found, load = _loaded(folder)
    began = time.perf_counter()
    name_vectors = encode(found, names, PASSAGE, "names")
    named = time.perf_counter()
    text_vectors = encode(found, texts, QUERY, "texts")
    texted = time.perf_counter()
    pq.write_table(_table("name", names, name_vectors), out / f"vectors-{tag}-names.parquet")
    pq.write_table(_table("text", texts, text_vectors), out / f"vectors-{tag}-texts.parquet")
    near = nearest(texts, text_vectors, names, name_vectors)
    (out / f"nearest-{tag}.json").write_text(json.dumps(near, ensure_ascii=False) + "\n", encoding="utf-8")
    record = {**_common(folder, tag, int(name_vectors.shape[1])), "names": len(names), "texts": len(texts), **load,
              "names_s": round(named - began, 2), "texts_s": round(texted - named, 2),
              "write_and_nearest_s": round(time.perf_counter() - texted, 2)}
    _finish(record, out, f"full-{tag}.json")


if __name__ == "__main__":
    mode, model_folder, data_folder, model_tag = sys.argv[1:5]
    output = Path(sys.argv[5]) if len(sys.argv) > 5 else Path(data_folder)
    output.mkdir(parents=True, exist_ok=True)
    {"first": first, "full": full}[mode](Path(model_folder), Path(data_folder), model_tag, output)
