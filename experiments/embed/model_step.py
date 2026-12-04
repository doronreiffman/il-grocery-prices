"""Throwaway (docs/embedding-search.md, grade: throwaway). The model step (that design, sections 4 and 5; section 6,
steps 1 and 5): run in .venv-embed only, importing nothing from the project, offline, on the CPU.

    .venv-embed/bin/python experiments/embed/model_step.py first <model folder> <data>/embed <tag>
    .venv-embed/bin/python experiments/embed/model_step.py full <model folder> <data>/embed <tag>

`first` embeds first-1000.json's names (the loader's) and writes first-<tag>.json: the seconds to load the model and to
encode, the count, torch's threads. `full` embeds every name of names.json after "passage: " and every text of
texts.json after "query: " (the prefixes the models' card requires), and writes vectors-<tag>-names.parquet (name,
vector), vectors-<tag>-texts.parquet (text, vector), and nearest-<tag>.json: each text's ten nearest names by a plain
numpy product of the unit vectors, with their cosines, for check 2 (section 8), and full-<tag>.json, the times.

The model loads from its folder (fetch_models.py), with local_files_only=True, trust_remote_code off and the Hub
offline; no text leaves the Mac. Nothing is tuned: the batch is sentence-transformers' default, 32.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

import numpy as np  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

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


def first(folder: Path, data: Path, tag: str) -> None:
    names = _read(data / "first-1000.json")
    began = time.perf_counter()
    found = model(folder)
    loaded = time.perf_counter()
    vectors = encode(found, names, PASSAGE, "names")
    done = time.perf_counter()
    record = {"tag": tag, "model": str(folder), "count": len(names), "dim": int(vectors.shape[1]),
              "load_s": round(loaded - began, 2), "encode_s": round(done - loaded, 2),
              "threads": torch.get_num_threads(), "torch": torch.__version__}
    (data / f"first-{tag}.json").write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(record))


def full(folder: Path, data: Path, tag: str) -> None:
    names, texts = _read(data / "names.json"), _read(data / "texts.json")
    began = time.perf_counter()
    found = model(folder)
    loaded = time.perf_counter()
    name_vectors = encode(found, names, PASSAGE, "names")
    named = time.perf_counter()
    text_vectors = encode(found, texts, QUERY, "texts")
    texted = time.perf_counter()
    pq.write_table(_table("name", names, name_vectors), data / f"vectors-{tag}-names.parquet")
    pq.write_table(_table("text", texts, text_vectors), data / f"vectors-{tag}-texts.parquet")
    near = nearest(texts, text_vectors, names, name_vectors)
    (data / f"nearest-{tag}.json").write_text(json.dumps(near, ensure_ascii=False) + "\n", encoding="utf-8")
    ended = time.perf_counter()
    record = {"tag": tag, "model": str(folder), "names": len(names), "texts": len(texts),
              "dim": int(name_vectors.shape[1]), "load_s": round(loaded - began, 2),
              "names_s": round(named - loaded, 2), "texts_s": round(texted - named, 2),
              "write_and_nearest_s": round(ended - texted, 2), "threads": torch.get_num_threads(),
              "torch": torch.__version__}
    (data / f"full-{tag}.json").write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps(record))


if __name__ == "__main__":
    mode, model_folder, data_folder, model_tag = sys.argv[1:5]
    {"first": first, "full": full}[mode](Path(model_folder), Path(data_folder), model_tag)
