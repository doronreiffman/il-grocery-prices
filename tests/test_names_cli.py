"""The `names` commands for the test searches (docs/product-names-plan.md Task 6 and its call 10): draw, load, freeze and
rate, each file under --data's names/, the archive reached only through a stand-in here.

The registry is synthetic (tests/test_names_searches.py's population), written as the build writes one."""
import csv
import hashlib
import json
import runpy
import sys
from datetime import date, datetime, timezone

import duckdb

from basket.extract import copy_sql, write_csv
from collector.store import MemoryStore
from names import searches as names_searches
from names.__main__ import main
from names.searches import (DRAW_SEED, GROK_PROMPT, RATE_SEED, draw, freeze_body, grok_files, halves, load, ordered,
                            source1)
from shopper.history import REGISTRY, REGISTRY_NULLABLE, covered_path, read_covered
from test_names_searches import every, population, write_answers

DAY = date(2026, 11, 22)
NOW = datetime(2026, 11, 24, 21, 30, tzinfo=timezone.utc)
SESSION = ["--model-shown", "Grok 4.7", "--cursor-version", "2.1.0", "--on", "2026-11-24"]


def write_registry(path, covered) -> None:
    """The products as the build's registry file holds them: a row per product and store type."""
    rows = [(code, column, name, None, None, DAY.isoformat(), DAY.isoformat(), DAY.isoformat())
            for code, item in covered.items() for column, name in item.names.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name("rows.csv")
    write_csv(rows, staged, REGISTRY)
    with duckdb.connect() as con:
        con.execute(copy_sql(staged, path, REGISTRY, REGISTRY_NULLABLE))
    staged.unlink()


def setup(tmp_path):
    """--data with the day's registry, and the trial's list: the first 50 products in the draw's order."""
    data = tmp_path / "data"
    registry = covered_path(data / "tables", DAY)
    covered = population()
    write_registry(registry, covered)
    assert read_covered(registry) == covered      # the premise: the file holds the synthetic products
    trial = tmp_path / "trial.txt"
    trial.write_text("\n".join(ordered(covered, DRAW_SEED)[:50]) + "\n")
    return data, registry, covered, trial


def files(root) -> set:
    return {path for path in root.rglob("*") if path.is_file()}


def test_draw_then_load_writes_the_freeze(tmp_path, capsys):
    data, registry, covered, trial = setup(tmp_path)
    inputs = files(tmp_path)
    assert main(["--data", str(data), "searches", "draw", "--registry", str(registry), "--exclude", str(trial)]) == 0
    folder = data / "names" / "searches"
    assert sorted(path.name for path in folder.iterdir()) == [*(f"grok-{n}.json" for n in range(1, 7)), "prompt.txt",
                                                              "sample.json"]
    exclude = set(trial.read_text().split())
    s1, s2 = draw(covered, exclude)
    sample = json.loads((folder / "sample.json").read_text())
    assert sample == {"registry": str(registry.resolve()), "registry_day": "2026-11-22",
                      "registry_sha256": hashlib.sha256(registry.read_bytes()).hexdigest(),
                      "exclude_sha256": hashlib.sha256(trial.read_bytes()).hexdigest(), "excluded": 50,
                      "source1": s1, "source2": s2}
    assert [(folder / f"grok-{n}.json").read_bytes() for n in range(1, 7)] == grok_files(covered, s2)
    assert (folder / "prompt.txt").read_text() == GROK_PROMPT + "\n"
    assert "500 products for source 1" in capsys.readouterr().out
    # Cursor's answers, saved beside the files it was given
    answers = folder / "answers"
    answers.mkdir()
    paths = write_answers(answers, covered, s2)
    assert main(["--data", str(data), "searches", "load", "--answers", *map(str, paths), *SESSION]) == 0
    body = (folder / "freeze.json").read_bytes()
    assert hashlib.sha256(body).hexdigest() in capsys.readouterr().out
    meta = {"model_shown": "Grok 4.7", "cursor_version": "2.1.0", "on": "2026-11-24",
            "answers_sha256": [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths],
            "registry_sha256": sample["registry_sha256"]}
    assert body == freeze_body(DAY, covered, sample["exclude_sha256"], s1, s2,
                               source1(covered, s1) + load(paths, covered, s2), halves(covered, s1, s2), meta)
    # every file a command wrote is under --data's names/
    assert all(path.is_relative_to(data / "names") for path in files(tmp_path) - inputs)


def test_load_refuses_a_bad_file_and_writes_nothing(tmp_path, capsys):
    data, registry, covered, trial = setup(tmp_path)
    assert main(["--data", str(data), "searches", "draw", "--registry", str(registry), "--exclude", str(trial)]) == 0
    folder = data / "names" / "searches"
    paths = write_answers(folder, covered, draw(covered, set(trial.read_text().split()))[1])
    paths[4].write_bytes(b"Sure! " + paths[4].read_bytes())
    assert main(["--data", str(data), "searches", "load", "--answers", *map(str, paths), *SESSION]) == 1
    assert capsys.readouterr().err.startswith(f"{paths[4]}: ")
    assert not (folder / "freeze.json").exists()


def test_load_refuses_a_registry_changed_since_the_draw(tmp_path, capsys):
    data, registry, covered, trial = setup(tmp_path)
    assert main(["--data", str(data), "searches", "draw", "--registry", str(registry), "--exclude", str(trial)]) == 0
    folder = data / "names" / "searches"
    paths = write_answers(folder, covered, draw(covered, set(trial.read_text().split()))[1])
    registry.unlink()
    write_registry(registry, dict(list(covered.items())[:-1]))
    assert main(["--data", str(data), "searches", "load", "--answers", *map(str, paths), *SESSION]) == 1
    assert "changed since the draw" in capsys.readouterr().err
    assert not (folder / "freeze.json").exists()


def test_draw_refuses_a_registry_outside_a_day_folder(tmp_path, capsys):
    """The registry's own folder names its day; one under a day's folder, or under none, is refused."""
    data, registry, covered, trial = setup(tmp_path)
    for moved in (registry.parent / "copy" / "covered.parquet", tmp_path / "covered.parquet"):
        moved.parent.mkdir(exist_ok=True)
        registry.rename(moved)
        assert main(["--data", str(data), "searches", "draw", "--registry", str(moved), "--exclude", str(trial)]) == 1
        assert "date=YYYY-MM-DD" in capsys.readouterr().err
        assert not (data / "names").exists()
        registry = moved


def test_draw_refuses_a_trial_list_the_registry_lacks(tmp_path, capsys):
    """A list whose barcodes lost their first digit in a spreadsheet leaves nothing out: refused, nothing written."""
    data, registry, covered, trial = setup(tmp_path)
    trial.write_text("\n".join(code[1:] for code in trial.read_text().split()) + "\n")
    assert main(["--data", str(data), "searches", "draw", "--registry", str(registry), "--exclude", str(trial)]) == 1
    assert "50 of its barcodes not in the registry" in capsys.readouterr().err
    assert not (data / "names").exists()


def _freeze(tmp_path):
    """--data with a freeze.json written by load, and its body."""
    data, registry, covered, trial = setup(tmp_path)
    assert main(["--data", str(data), "searches", "draw", "--registry", str(registry), "--exclude", str(trial)]) == 0
    folder = data / "names" / "searches"
    paths = write_answers(folder, covered, draw(covered, set(trial.read_text().split()))[1])
    assert main(["--data", str(data), "searches", "load", "--answers", *map(str, paths), *SESSION]) == 0
    return data, (folder / "freeze.json").read_bytes()


def test_freeze_puts_the_file_once_through_the_archive_store(tmp_path, capsys):
    data, body = _freeze(tmp_path)
    store, asked = MemoryStore(), []

    def archive(environ, local_env):
        asked.append((environ, local_env))
        return store

    environ = {"GROCERY_AWS_ARN": "arn:aws:iam::123456789012:user/owner"}
    assert main(["--data", str(data), "searches", "freeze"], environ=environ, archive=archive, now=lambda: NOW) == 0
    key = "names/tests/" + hashlib.sha256(body).hexdigest()[:16] + ".json"
    assert store.objects[key].body == body and list(store.objects) == [key]
    assert asked == [(environ, tmp_path / "scripts" / "local.env")]   # the main checkout's, beside --data
    assert key in capsys.readouterr().out
    assert main(["--data", str(data), "searches", "freeze"], environ=environ, archive=archive, now=lambda: NOW) == 1
    assert "already" in capsys.readouterr().err and list(store.objects) == [key]


def test_rate_writes_30_tuning_searches_by_seed(tmp_path, monkeypatch):
    data, body = _freeze(tmp_path)
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", hashlib.sha256(body).hexdigest())
    assert main(["--data", str(data), "searches", "rate"]) == 0
    with (data / "names" / "searches" / "rate.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    frozen = json.loads(body)
    tuning = {entry["id"]: entry for entry in frozen["searches"] if entry["source"] == 2 and entry["half"] == "tuning"}
    assert rows[0] == ["id", "product", "search", "would someone type this? (yes or no)"]
    assert [row[0] for row in rows[1:]] == ordered(tuning, RATE_SEED)[:30]
    assert all(row[1:] == [frozen["products"][tuning[row[0]]["barcode"]]["title"], tuning[row[0]]["text"], ""]
               for row in rows[1:])


def test_rate_reads_only_the_committed_freeze(tmp_path, capsys):
    data, body = _freeze(tmp_path)
    assert hashlib.sha256(body).hexdigest() != names_searches.FROZEN_SHA256    # a fixture's freeze, not the one put
    assert main(["--data", str(data), "searches", "rate"]) == 1
    assert f"FROZEN_SHA256 is {names_searches.FROZEN_SHA256}" in capsys.readouterr().err
    assert not (data / "names" / "searches" / "rate.csv").exists()


def test_python_m_names_runs_the_commands(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["names", "--data", str(tmp_path), "searches", "rate"])
    monkeypatch.delitem(sys.modules, "names.__main__")
    try:
        runpy.run_module("names", run_name="__main__")
    except SystemExit as stopped:
        assert stopped.code == 1
    else:
        raise AssertionError("python -m names did not exit")
    assert "freeze.json" in capsys.readouterr().err     # nothing loaded yet
