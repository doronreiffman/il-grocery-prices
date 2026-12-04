"""Throwaway (docs/embedding-search.md, grade: throwaway). The model step on the owner's Windows laptop (the design's
section 6, steps 1 and 5, moved there by the owner on 2026-12-04): one command, from the bundle's folder, in the
bundle's own environment (HOW-TO-RUN.txt):

    .\\.venv-embed\\Scripts\\python.exe -X utf8 run_windows.py

1. Stops unless 6 GB of disk are free (section 5's bar), then fetches both models at their pinned revisions into
   models\\, each file checked against the hash the Hub lists (fetch_models.py).
2. The first step: S, then L, each alone in a fresh process, on the same 1,000 names as the Mac's (first-1000.json),
   stopped at 1,800 s.
3. Section 5's rule on each (measure.fit): S not fitting stops everything; L not fitting stops before its full run.
4. Each model that fits: its full run over names.json and texts.json, in a fresh process, stopped at its projection
   plus half.
5. Everything goes to output\\: each step's files and log, and summary.json; a short summary is printed.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import measure

HERE = Path(__file__).resolve().parent
MODELS, OUT = HERE / "models", HERE / "output"
TAGS = ("small", "large")
FIRST_LIMIT_S = 1800
FREE_BYTES = 6 * 10**9


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(summary: dict) -> None:
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


def step(mode: str, tag: str, limit: float) -> dict:
    """model_step.py in a fresh process, its output in a log; stopped at `limit` seconds."""
    log = OUT / f"{mode}-{tag}.log"
    command = [sys.executable, "-X", "utf8", str(HERE / "model_step.py"), mode, str(MODELS / tag), str(HERE), tag,
               str(OUT)]
    print(f"{_now()} {mode} step, {tag} model: running (at most {limit / 60:.0f} min); its log is {log}", flush=True)
    began = time.perf_counter()
    with log.open("w", encoding="utf-8") as handle:
        try:
            code = subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT, timeout=limit).returncode
        except subprocess.TimeoutExpired:
            code = "stopped at the limit"
    return {"exit": code, "seconds": round(time.perf_counter() - began, 1), "limit_s": round(limit, 1),
            "log": log.name}


def machine() -> dict:
    return {"platform": platform.platform(), "machine": platform.machine(), "processor": platform.processor(),
            "cpus": os.cpu_count(), "python": sys.version, "memory": measure.system_memory()}


def _mb(value: int) -> str:
    return f"{value / 1e6:,.0f} MB"


def report(summary: dict) -> list[str]:
    lines = [f"Machine: {summary['machine']['platform']}, {summary['machine']['cpus']} logical processors"]
    for tag, entry in summary["models"].items():
        first, fit = entry.get("first"), entry["fit"]
        if first:
            memory = first["memory"] or {}
            lines.append(f"{tag}: first step {first['wall_s']} s (encode {first['encode_s']} s for {first['count']} "
                         f"names); peak working set {_mb(memory.get('peak_working_set', 0))}, peak private "
                         f"{_mb(memory.get('peak_private', 0))}, weights {_mb(first['weights_bytes'])}, memory counted "
                         f"{_mb(fit['memory_counted'])}; projected full run {fit['projected_s'] / 60:.1f} min")
        lines.append(f"{tag}: {'fits' if fit['fits'] else 'does not fit: ' + '; '.join(fit['why'])}")
        full = entry.get("full_run")
        if isinstance(full, dict):
            lines.append(f"{tag}: full run exit {full['exit']} after {full['seconds']} s (limit {full['limit_s']} s)")
        elif full:
            lines.append(f"{tag}: full run {full}")
    lines.append(f"Copy back the whole folder {OUT}")
    return lines


def main() -> int:
    OUT.mkdir(exist_ok=True)
    summary = {"started": _now(), "machine": machine(), "disk_free_bytes": shutil.disk_usage(HERE).free, "models": {}}
    _write(summary)
    if summary["disk_free_bytes"] < FREE_BYTES:
        print(f"Stopped: {_mb(summary['disk_free_bytes'])} free on this disk, under 6,000 MB. Free some space and run "
              "again.")
        return 1
    import fetch_models                     # here, so the disk is checked before anything is fetched
    for tag in TAGS:
        print(f"{_now()} fetching the {tag} model (and checking each file)", flush=True)
        fetch_models.fetch(MODELS, tag)
    full_count = len(_read(HERE / "names.json")) + len(_read(HERE / "texts.json"))
    for tag in TAGS:
        run = step("first", tag, FIRST_LIMIT_S)
        entry = {"first_run": run}
        if run["exit"] == 0:
            entry["first"] = _read(OUT / f"first-{tag}.json")
            entry["fit"] = measure.fit(entry["first"], entry["first"]["weights_bytes"], full_count)
        else:
            entry["fit"] = {"fits": False, "why": [f"its first step ended with {run['exit']}"]}
        summary["models"][tag] = entry
        _write(summary)
        if tag == "small" and not entry["fit"]["fits"]:
            summary["stopped"] = "S does not fit: nothing more runs (section 5)"
            break
    for tag, entry in summary["models"].items():
        if "stopped" in summary:
            break
        if not entry["fit"]["fits"]:
            entry["full_run"] = "not run: the model does not fit"
            continue
        entry["full_run"] = step("full", tag, entry["fit"]["limit_s"])
        if entry["full_run"]["exit"] == 0:
            entry["full"] = _read(OUT / f"full-{tag}.json")
        _write(summary)
    summary["ended"] = _now()
    summary["files"] = {path.name: path.stat().st_size for path in sorted(OUT.iterdir())}
    _write(summary)
    print("\n".join(report(summary)))
    failed = "stopped" in summary or any(isinstance(entry.get("full_run"), dict) and entry["full_run"]["exit"] != 0
                                         for entry in summary["models"].values())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
