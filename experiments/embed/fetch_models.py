"""Throwaway (docs/embedding-search.md, grade: throwaway). Fetches the models once, at the pinned revisions, only the
files loading needs (section 4): the weights as safetensors, the tokenizer, the configs. Each file is checked against
the hash the Hub lists for it at that revision (read 2026-12-04 from /api/models/<repo>/tree/<revision>): a weight or
tokenizer file by its SHA-256, a small file by git's blob SHA-1. Any mismatch stops with the file named.

Run in .venv-embed, from the repository's root:

    .venv-embed/bin/python experiments/embed/fetch_models.py <data>/embed/models small large

After this, every run loads from the folder with local_files_only=True and HF_HUB_OFFLINE=1.
"""
import hashlib
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

from huggingface_hub import hf_hub_download  # noqa: E402

# (repo, revision, {file: ("sha256" | "git", hex)})
_SMALL_LARGE_SHARED = {
    "modules.json": ("git", "ac2039abdf6ff023b27c919bb9675cfe378cb10f"),
    "sentence_bert_config.json": ("git", "4eca68d85ecd3034cf4174d8a4033a75344ea62d"),
    "sentencepiece.bpe.model": ("sha256", "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865"),
}
MODELS = {
    "small": ("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3", {
        **_SMALL_LARGE_SHARED,
        "1_Pooling/config.json": ("git", "acbd4014202bf4dbc6c03229bcbeef7c4feafb58"),
        "config.json": ("git", "60a2a84020f1d74cc53ea9e8c4e91cf4af6c2b68"),
        "model.safetensors": ("sha256", "1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477"),
        "special_tokens_map.json": ("git", "e0b1d18ecd0ae4ff1d47bd297d910c0cf83e504b"),
        "tokenizer.json": ("sha256", "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
        "tokenizer_config.json": ("git", "059214673d9d6d2ee319411e2ffec8c024b816d5"),
    }),
    "large": ("intfloat/multilingual-e5-large", "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3", {
        **_SMALL_LARGE_SHARED,
        "1_Pooling/config.json": ("git", "63d473457c905564c8f818cff50a22e144b45f7b"),
        "config.json": ("git", "fc68c8c9ccbe4af4c95b6c9f8d4a3b8d6c790768"),
        "model.safetensors": ("sha256", "020afdebf2762b29fcaf286629a96c3b3b65af241f6a08226b1cfee60a21def6"),
        "special_tokens_map.json": ("git", "d5698132694f4f1bcff08fa7d937b1701812598e"),
        "tokenizer.json": ("sha256", "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626"),
        "tokenizer_config.json": ("git", "6de1940d16d38be9877bf7cc228c9377841b311f"),
    }),
}


def digest(path: Path, kind: str) -> str:
    """The file's SHA-256, or git's blob SHA-1 (the SHA-1 of "blob <size>", a zero byte, then the content)."""
    if kind == "sha256":
        found = hashlib.sha256()
    else:
        found = hashlib.sha1()
        found.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            found.update(block)
    return found.hexdigest()


def fetch(root: Path, key: str) -> Path:
    repo, revision, files = MODELS[key]
    folder = root / key
    for name, (kind, expected) in files.items():
        path = Path(hf_hub_download(repo, name, revision=revision, local_dir=folder))
        found = digest(path, kind)
        if found != expected:
            raise SystemExit(f"{repo}@{revision} {name}: {kind} {found}, the Hub lists {expected}; stopped")
        print(f"{key} {name}: {kind} matches", flush=True)
    return folder


if __name__ == "__main__":
    for model in sys.argv[2:]:
        fetch(Path(sys.argv[1]), model)
