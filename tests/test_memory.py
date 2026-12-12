"""The site run's memory reading (docs/site-run-memory.md, section 1): four figures in MiB, each read on its own, a
figure that cannot be read None, and a reading that never stops the run. No test reads the real machine: the files
are written under tmp_path and the usage call is a stand-in."""
import inspect
import logging
import resource
import sys
from pathlib import Path
from types import SimpleNamespace

from shopper.memory import MEMORY_LINE, Reading, read, take

STATUS = "Name:\tpython3\nVmHWM:\t 1700000 kB\nVmRSS:\t 1572864 kB\n"
MEMINFO = ("MemTotal:        3080192 kB\nMemFree:         1032192 kB\nMemAvailable:    2000000 kB\n"
           "Buffers:           10240 kB\nCached:           524288 kB\n")


class Counting:
    """A reader for tests: its n-th call (from 1) reads Reading(peak=n, now=10 * n, used=100 * n, cache=None)."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> Reading:
        self.calls += 1
        n = self.calls
        return Reading(peak=n, now=10 * n, used=100 * n, cache=None)


def usage(maxrss: int):
    """A stand-in for resource.getrusage whose ru_maxrss is `maxrss`."""
    return lambda who: SimpleNamespace(ru_maxrss=maxrss)


def _file(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def test_the_reader_reads_lambdas_files_by_default():
    defaults = [parameter.default for parameter in inspect.signature(read).parameters.values()]
    assert defaults == [Path("/proc/self/status"), Path("/proc/meminfo"), resource.getrusage, sys.platform]


def test_peak_is_kilobytes_on_linux(tmp_path):
    reading = read(tmp_path / "status", tmp_path / "meminfo", usage(2_097_152), "linux")
    assert reading == Reading(peak=2048, now=None, used=None, cache=None)


def test_peak_is_bytes_on_macos(tmp_path):
    """The Mac's own build: ru_maxrss counts bytes there, and /proc is absent (Review Focus 4)."""
    reading = read(tmp_path / "status", tmp_path / "meminfo", usage(2_147_483_648), "darwin")
    assert reading == Reading(2048, None, None, None)


def test_now_used_and_cache_from_proc(tmp_path):
    reading = read(_file(tmp_path, "status", STATUS), _file(tmp_path, "meminfo", MEMINFO), usage(1_048_576), "linux")
    assert reading == Reading(peak=1024, now=1536, used=2000, cache=512)


def test_figures_round_to_the_nearest_mib(tmp_path):
    """1,048,100 kB is 1,023.5 MiB and more; 1,048,000 kB is 1,023.4 MiB."""
    status = _file(tmp_path, "status", "VmRSS:\t 1048100 kB\n")
    reading = read(status, tmp_path / "meminfo", usage(1_048_000), "linux")
    assert reading.now == 1024
    assert reading.peak == 1023


def test_meminfo_without_memfree_leaves_used_none(tmp_path):
    """Lambda's /proc/meminfo may lack a line (Review Focus 1): the figures it can give are still read."""
    meminfo = _file(tmp_path, "meminfo", "MemTotal:        3080192 kB\nCached:           524288 kB\n")
    reading = read(tmp_path / "status", meminfo, usage(1_048_576), "linux")
    assert reading.used is None
    assert reading.cache == 512


def test_a_figure_that_cannot_be_read_is_none(tmp_path):
    meminfo = _file(tmp_path, "meminfo", "MemTotal:        x kB\nMemFree:         1032192 kB\nCached:  524288 kB\n")
    for text in ("Name:\tpython3\nVmHWM:\t 1700000 kB\n", "Name:\tpython3\nVmRSS:\t abc\n"):
        reading = read(_file(tmp_path, "status", text), meminfo, usage(1_048_576), "linux")
        assert reading.now is None
        assert reading.used is None
        assert reading.peak == 1024
        assert reading.cache == 512


def test_a_usage_call_that_fails_leaves_peak_none(tmp_path):
    def failing(who):
        raise OSError("getrusage failed")

    reading = read(_file(tmp_path, "status", STATUS), _file(tmp_path, "meminfo", MEMINFO), failing, "linux")
    assert reading == Reading(peak=None, now=1536, used=2000, cache=512)


def test_an_unexpected_error_in_one_figure_leaves_only_that_one_none(tmp_path):
    """A usage result with no ru_maxrss raises AttributeError, neither a file's error nor a parse error: read() still
    never raises, and the other figures are still read."""
    def no_maxrss(who):
        return SimpleNamespace()

    reading = read(_file(tmp_path, "status", STATUS), _file(tmp_path, "meminfo", MEMINFO), no_maxrss, "linux")
    assert reading == Reading(peak=None, now=1536, used=2000, cache=512)


def test_take_keeps_the_reading_and_logs_it(caplog):
    assert MEMORY_LINE == "memory %s: peak %s, now %s, used %s, cache %s MiB"
    log = logging.getLogger("test_memory")
    readings = {}
    with caplog.at_level(logging.INFO, logger="test_memory"):
        take(readings, "pass", lambda: Reading(1, 2, 3, None), log)
    assert readings == {"pass": {"peak": 1, "now": 2, "used": 3, "cache": None}}
    assert caplog.messages == ["memory pass: peak 1, now 2, used 3, cache None MiB"]
    assert [record.levelno for record in caplog.records] == [logging.INFO]


def test_a_reader_that_raises_gives_none_and_take_goes_on(caplog):
    def raising():
        raise RuntimeError("the reader failed")

    log = logging.getLogger("test_memory")
    readings = {}
    with caplog.at_level(logging.INFO, logger="test_memory"):
        take(readings, "fetch", raising, log)
    assert readings == {"fetch": {"peak": None, "now": None, "used": None, "cache": None}}
    assert caplog.messages == ["memory fetch: peak None, now None, used None, cache None MiB"]
