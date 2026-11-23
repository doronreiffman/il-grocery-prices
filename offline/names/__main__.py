"""The names commands (docs/product-names-plan.md, call 10), run by hand on the owner's Mac from a worktree, never in
the site run:

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data searches <command>

    draw --registry <covered.parquet> --exclude <file>      the draw, the six files for Cursor and the prompt
    load --answers <six files> --model-shown <text> --cursor-version <text> --on <YYYY-MM-DD>
                                                            Cursor's answers checked; freeze.json, its SHA-256 printed
    freeze                                                  freeze.json put in the archive, once (the owner's go)
    rate                                                    30 tuning searches into rate.csv, for a yes or no

`--data` (default `data`) is the main checkout's `data/`, and every file a command writes is under its `names/`, the
test searches' under `names/searches/`. The registry is a `covered.parquet` in its `date=YYYY-MM-DD` folder, as the
build writes it and `scripts/sync.sh` copies it. The trial's list is its 50 barcodes, one a line, each in the registry
(`names.searches.read_exclude`). `freeze` reaches the archive
only through `names.archive.archive_store`, the expected user's ARN from the environment or from the main checkout's
`scripts/local.env`, beside `--data`.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from names.archive import NoArn, WrongBucket, WrongCaller, archive_store
from names.searches import (GROK_PROMPT, RATE, RATE_SEED, TUNING, AlreadyFrozen, BadAnswerFile, BadExclude,
                            NotTheFreeze, ShortDraw, draw, freeze_body, grok_files, halves, load, ordered, put_freeze,
                            read_exclude, read_freeze, source1)
from shopper.history import read_covered

_DAY_FOLDER = re.compile("date=([0-9]{4}-[0-9]{2}-[0-9]{2})")


class Stop(Exception):
    """A command's inputs refused."""


# What stops a command with its message and exit code 1.
STOPS = (Stop, AlreadyFrozen, BadAnswerFile, BadExclude, NotTheFreeze, ShortDraw, NoArn, WrongBucket, WrongCaller,
         FileNotFoundError)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _draw(args, folder: Path) -> None:
    day = _DAY_FOLDER.fullmatch(args.registry.parent.name)
    if day is None:
        raise Stop(f"{args.registry}: not in a date=YYYY-MM-DD folder, where the build writes a registry")
    registry, trial = args.registry.read_bytes(), args.exclude.read_bytes()
    covered = read_covered(args.registry)
    exclude = read_exclude(trial, covered)
    removed = len(covered.keys() & exclude)   # the registry's products left out of the draw
    s1, s2 = draw(covered, exclude)
    folder.mkdir(parents=True, exist_ok=True)
    sample = {"registry": str(args.registry.resolve()), "registry_day": date.fromisoformat(day[1]).isoformat(),
              "registry_sha256": _sha256(registry), "exclude_sha256": _sha256(trial), "excluded": removed,
              "source1": s1, "source2": s2}
    (folder / "sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1) + "\n")
    for n, body in enumerate(grok_files(covered, s2), 1):
        (folder / f"grok-{n}.json").write_bytes(body)
    (folder / "prompt.txt").write_text(GROK_PROMPT + "\n")
    print(f"{len(s1)} products for source 1 ({len(source1(covered, s1))} searches), "
          f"{sum(len(codes) for codes in s2.values())} for source 2; the trial's {removed} left out of the registry's "
          f"{len(covered)}; "
          f"the prompt and the six files for Cursor in {folder}")


def _load(args, folder: Path) -> None:
    sample = json.loads((folder / "sample.json").read_text())
    registry = Path(sample["registry"])
    if _sha256(registry.read_bytes()) != sample["registry_sha256"]:
        raise Stop(f"{registry}: changed since the draw (its SHA-256 is not sample.json's); nothing was written")
    covered = read_covered(registry)
    s1, s2 = sample["source1"], sample["source2"]
    searches = source1(covered, s1) + load(args.answers, covered, s2)
    meta = {"model_shown": args.model_shown, "cursor_version": args.cursor_version, "on": args.on.isoformat(),
            "answers_sha256": [_sha256(path.read_bytes()) for path in args.answers],
            "registry_sha256": sample["registry_sha256"]}
    body = freeze_body(date.fromisoformat(sample["registry_day"]), covered, sample["exclude_sha256"], s1, s2, searches,
                       halves(covered, s1, s2), meta)
    (folder / "freeze.json").write_bytes(body)
    print(f"{len(searches)} searches in {folder / 'freeze.json'}; SHA-256 {_sha256(body)}")


def _freeze(args, folder: Path, environ, archive, now) -> None:
    body = (folder / "freeze.json").read_bytes()
    store = archive(environ, local_env=args.data.absolute().parent / "scripts" / "local.env")
    key = put_freeze(store, body, now())
    print(f"put {key}, locked; SHA-256 {_sha256(body)}: commit it as names.searches.FROZEN_SHA256")


def _rate(folder: Path) -> None:
    frozen = read_freeze((folder / "freeze.json").read_bytes())
    tuning = {search.id: search for search in frozen.searches
              if search.source == 2 and frozen.halves[search.barcode] == TUNING}
    out = folder / "rate.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:   # the mark: Excel reads it as UTF-8
        writer = csv.writer(f)
        writer.writerow(["id", "product", "search", "would someone type this? (yes or no)"])
        for search in (tuning[found] for found in ordered(tuning, RATE_SEED)[:RATE]):
            writer.writerow([search.id, frozen.products[search.barcode]["title"], search.text, ""])
    print(f"{RATE} tuning searches in {out}: mark each yes or no")


def main(argv: list[str] | None = None, environ=os.environ, archive=archive_store,
         now=lambda: datetime.now(timezone.utc)) -> int:
    parser = argparse.ArgumentParser(prog="names", description="The names work on the Mac, never in the site run.")
    parser.add_argument("--data", type=Path, default=Path("data"),
                        help="the main checkout's data/; every file a command writes is under its names/")
    groups = parser.add_subparsers(dest="group", required=True)
    commands = groups.add_parser("searches", help="the test searches").add_subparsers(dest="command", required=True)
    drawing = commands.add_parser("draw", help="draw the products; write the six files for Cursor and the prompt")
    drawing.add_argument("--registry", type=Path, required=True, help="a covered.parquet in its date=YYYY-MM-DD folder")
    drawing.add_argument("--exclude", type=Path, required=True, help="the trial's barcodes, one a line")
    loading = commands.add_parser("load", help="check Cursor's answers and write freeze.json")
    loading.add_argument("--answers", type=Path, nargs=6, required=True, metavar="FILE",
                         help="the answers to grok-1.json to grok-6.json, in that order")
    loading.add_argument("--model-shown", required=True, help="the model as Cursor shows it")
    loading.add_argument("--cursor-version", required=True)
    loading.add_argument("--on", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD",
                         help="the day of the session in Cursor")
    commands.add_parser("freeze", help="put freeze.json in the archive, once (the owner's go)")
    commands.add_parser("rate", help="30 tuning searches into rate.csv, for the owner's yes or no")
    args = parser.parse_args(argv)
    folder = args.data / "names" / "searches"
    try:
        if args.command == "draw":
            _draw(args, folder)
        elif args.command == "load":
            _load(args, folder)
        elif args.command == "freeze":
            _freeze(args, folder, environ, archive, now)
        else:
            _rate(folder)
    except STOPS as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
