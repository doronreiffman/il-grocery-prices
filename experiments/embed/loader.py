"""Throwaway (docs/embedding-search.md, grade: throwaway). The loader (that design, section 1; section 6, step 2): the
one place the frozen test searches are opened. It checks the freeze's SHA-256 against the committed one
(`names.searches.FROZEN_SHA256`), keeps the entries whose `half` is tuning, dropping the rest before any text is used,
and stops unless 945 remain. No command takes a half, and nothing here keeps, prints or writes a held-out text.

Run in the project's .venv, from the repository's root:

    PYTHONPATH=src:offline .venv/bin/python experiments/embed/loader.py <data>

It reads <data>/names/searches/freeze.json and the registry of the freeze's day, refused unless the registry's SHA-256
is the one the freeze names, and writes under <data>/embed/:
  names.json        the registry's distinct published names, in code-point order, for the model step (44,878)
  texts.json        the distinct tuning texts, in the freeze's order, for the model step (942)
  first-1000.json   the 1,000 names the first step embeds (section 5): the first 1,000 names ordered by the SHA-256 of
                    FIRST_SEED, a colon and the name, so they spread over the list rather than take its start
"""
import hashlib
import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from names.searches import FROZEN_SHA256, TUNING, Search
from shopper.history import Covered, covered_path, read_covered
from shopper.search import normalize

TUNING_SEARCHES = 945
FIRST_SEED, FIRST_COUNT = "q61-first", 1000
_FIELDS = ("id", "barcode", "source", "style", "band", "text")


class NotTheTuningHalf(Exception):
    """The freeze is not the committed one, or its tuning half is not 945 searches."""


@dataclass(frozen=True)
class Tuning:
    """The tuning half's searches, each product's half (all tuning), the registry the freeze names, and the freeze's
    own SHA-256 (so no other code opens the freeze to hash it)."""
    searches: tuple[Search, ...]
    halves: dict[str, str]
    registry_day: date
    registry_sha256: str
    freeze_sha256: str


def tuning(body: bytes, expected: str | None = FROZEN_SHA256, count: int = TUNING_SEARCHES) -> Tuning:
    """The freeze's tuning entries only: the body's SHA-256 must be `expected`; every entry whose half is not tuning is
    dropped before a Search is made; NotTheTuningHalf unless `count` remain."""
    digest = hashlib.sha256(body).hexdigest()
    if digest != expected:
        raise NotTheTuningHalf(f"a freeze whose SHA-256 is {digest}, not the committed {expected}")
    data = json.loads(body)
    kept = tuple(Search(**{field: entry[field] for field in _FIELDS})
                 for entry in data["searches"] if entry["half"] == TUNING)
    if len(kept) != count:
        raise NotTheTuningHalf(f"{len(kept)} tuning searches, not {count}")
    return Tuning(searches=kept, halves={search.barcode: TUNING for search in kept},
                  registry_day=date.fromisoformat(data["registry_day"]),
                  registry_sha256=data["meta"]["registry_sha256"], freeze_sha256=digest)


def registry(data: Path, half: Tuning) -> dict[str, Covered]:
    """The registry of the freeze's day; NotTheTuningHalf when its SHA-256 is not the freeze's."""
    path = covered_path(data / "tables", half.registry_day)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != half.registry_sha256:
        raise NotTheTuningHalf(f"{path}: SHA-256 {digest}, not the freeze's registry's {half.registry_sha256}")
    return read_covered(path)


def published_names(covered: Mapping[str, Covered]) -> list[str]:
    """Every distinct published name, in code-point order."""
    return sorted({name for item in covered.values() for name in item.names.values()})


def texts(half: Tuning) -> list[str]:
    """The distinct tuning texts, in the freeze's order."""
    return list(dict.fromkeys(search.text for search in half.searches))


def first_names(names: list[str], count: int = FIRST_COUNT) -> list[str]:
    """The first `count` names by the SHA-256 of FIRST_SEED, a colon and the name."""
    return sorted(names, key=lambda name: hashlib.sha256(f"{FIRST_SEED}:{name}".encode()).hexdigest())[:count]


def load(data: Path) -> tuple[Tuning, dict[str, Covered]]:
    half = tuning((data / "names" / "searches" / "freeze.json").read_bytes())
    return half, registry(data, half)


def _write(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


def main(data: Path) -> None:
    half, covered = load(data)
    names = published_names(covered)
    found = texts(half)
    out = data / "embed"
    out.mkdir(parents=True, exist_ok=True)
    _write(out / "names.json", names)
    _write(out / "texts.json", found)
    _write(out / "first-1000.json", first_names(names))
    short = sum(len(normalize(text)) < 2 for text in found)
    print(f"{len(half.searches)} tuning searches, {len(found)} distinct texts ({short} under two characters once "
          f"normalised), {len({search.barcode for search in half.searches})} products; registry "
          f"{half.registry_day}: {len(covered)} products, {len(names)} distinct names, "
          f"{len({normalize(name) for name in names})} once normalised; written under {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
