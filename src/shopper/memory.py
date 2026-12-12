"""The site run's memory, read as each of its steps ends (docs/site-run-memory.md).

Lambda reports the site run's memory once a run, as its peak, and that peak has been growing over the days, while the
run's log gave each step's seconds but not its memory, so which step sets the peak, and which step grows, was not
known. Each step's end therefore reads four figures: the process's highest and present resident memory, and the
machine's memory in use and its file cache, since whether Lambda's peak counts the file cache is not known either.

A reading never stops the run: a figure that cannot be read is None, the others are still read, and a reader that
raises gives four Nones (`take`).
"""
import logging
import resource
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

MEMORY_LINE = "memory %s: peak %s, now %s, used %s, cache %s MiB"   # a step's reading in the run's log


@dataclass(frozen=True)
class Reading:
    """One step's four figures, in MiB (Lambda's unit) rounded to whole; None for a figure that could not be read."""
    peak: int | None    # the process's highest resident memory so far (ru_maxrss)
    now: int | None     # its resident memory at the reading (VmRSS in /proc/self/status)
    used: int | None    # the machine's memory in use (MemTotal less MemFree in /proc/meminfo)
    cache: int | None   # the machine's file cache (Cached in /proc/meminfo)


def read(status: Path = Path("/proc/self/status"), meminfo: Path = Path("/proc/meminfo"),
         usage: Callable[[int], Any] = resource.getrusage, platform: str = sys.platform) -> Reading:
    """The four figures as they stand. The defaults are Lambda's (Linux); on the Mac the /proc files are absent, so its
    own build reads the peak alone."""
    # ru_maxrss counts bytes on macOS and kilobytes on Linux
    maxrss_in_a_mib = 1_048_576 if platform == "darwin" else 1024
    return Reading(peak=_mib(lambda: usage(resource.RUSAGE_SELF).ru_maxrss / maxrss_in_a_mib),
                   now=_mib(lambda: _kib(status, "VmRSS") / 1024),
                   used=_mib(lambda: (_kib(meminfo, "MemTotal") - _kib(meminfo, "MemFree")) / 1024),
                   cache=_mib(lambda: _kib(meminfo, "Cached") / 1024))


def _mib(figure: Callable[[], float]) -> int | None:
    """A figure in MiB, rounded to the nearest whole, guarded on its own: None when it cannot be read, whatever the
    error (its file missing or its call failing, OSError; its line missing or its value not a number, ValueError; or
    any other), and the other figures are still read."""
    try:
        return round(figure())
    except Exception:
        return None


def _kib(path: Path, name: str) -> int:
    """Line `name`'s value in a /proc file, which counts kilobytes ("VmRSS:  1572864 kB" gives 1572864)."""
    for line in path.read_text().splitlines():
        key, _, value = line.partition(":")
        if key == name:
            return int(value.strip().removesuffix("kB"))
    raise ValueError(f"no {name} line in {path}")


def take(readings: dict[str, dict[str, int | None]], name: str, reader: Callable[[], Reading],
         log: logging.Logger) -> None:
    """Read memory as step `name` ends: keep the reading in `readings` under the step's name and log its line. Any
    exception from the reader gives a reading of four Nones, so a measurement never stops the run."""
    try:
        reading = reader()
    except Exception:   # any at all: the run goes on (the design's anti-goal)
        reading = Reading(None, None, None, None)
    readings[name] = asdict(reading)
    log.info(MEMORY_LINE, name, reading.peak, reading.now, reading.used, reading.cache)
