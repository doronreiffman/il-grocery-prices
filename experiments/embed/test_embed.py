"""Throwaway (docs/embedding-search.md, section 8, check 4): three small tests on made-up data, and two for the model
step's measures on the owner's Windows laptop (measure.py), run by hand on the Mac (the project's pytest collects only
tests/):

    .venv/bin/python -m pytest experiments/embed/test_embed.py
"""
import ctypes
import hashlib
import json
import math
import sys

import pytest

from arms import Trigrams, fuse, rank_products, sign_test
from loader import NotTheTuningHalf, tuning
from measure import MemoryCounters, MemoryStatus, fit, memory, system_memory


def _freeze(entries):
    return json.dumps({"registry_day": "2026-11-23", "meta": {"registry_sha256": "ab" * 32},
                       "searches": entries}).encode()


def _entry(n, half, text):
    return {"id": f"{n}-everyday", "barcode": str(n), "source": 2, "style": "everyday", "band": "1", "half": half,
            "text": text}


def test_the_loader_drops_a_held_out_entry():
    body = _freeze([_entry(1, "tuning", "milk"), _entry(2, "held_out", "secret"), _entry(3, "tuning", "bread")])
    half = tuning(body, expected=hashlib.sha256(body).hexdigest(), count=2)
    assert [search.text for search in half.searches] == ["milk", "bread"]
    assert half.halves == {"1": "tuning", "3": "tuning"}
    with pytest.raises(NotTheTuningHalf):                     # the held-out entry is not counted in
        tuning(body, expected=hashlib.sha256(body).hexdigest(), count=3)
    with pytest.raises(NotTheTuningHalf):                     # another body than the committed one
        tuning(body, expected="0" * 64, count=2)


def test_trigram_scores_a_worked_example():
    # " abc " -> " ab", "abc", "bc "; " abd " -> " ab", "abd", "bd "; " xyz " -> " xy", "xyz", "yz ". N = 3: " ab" is
    # held by two names, ln(3/2); every other piece by one, ln 3.
    index = Trigrams(["ABC", "abd", "xyz"])                    # normalised: lower case
    scores = dict(index.scores("abc"))
    shared, own = math.log(3 / 2) ** 2, math.log(3) ** 2
    assert scores["abc"] == pytest.approx(1.0)
    assert scores["abd"] == pytest.approx(shared / (shared + 2 * own))   # 0.0638
    assert "xyz" not in scores                                 # shares no piece: not listed
    assert index.scores("qqq") == []                           # no piece any name holds


def test_fusion_and_the_best_name_rule():
    # A product scores as its best name; ties end in barcode order.
    scored = [("n2", 0.9), ("n3", 0.9), ("n1", 0.5)]
    codes_of = {"n1": ["p1"], "n2": ["p1", "p2"], "n3": ["p0"]}
    assert rank_products(scored, codes_of) == [("p0", 0.9, "n3"), ("p1", 0.9, "n2"), ("p2", 0.9, "n2")]
    # 1/(60 + place) in each ranking that lists the product; p3, absent from the first, gets nothing from it.
    fused = fuse(["p2", "p1"], ["p1", "p3", "p2"])
    assert [code for code, _ in fused] == ["p1", "p2", "p3"]
    assert dict(fused) == pytest.approx({"p1": 1 / 62 + 1 / 61, "p2": 1 / 61 + 1 / 63, "p3": 1 / 62})
    assert fuse(["a", "b"], ["b", "a"]) == [("a", 1 / 61 + 1 / 62), ("b", 1 / 62 + 1 / 61)]   # a tie: barcode order
    assert sign_test(0, 0) == 1.0 and sign_test(9, 1) == pytest.approx(22 / 1024)


def test_the_windows_memory_readers_on_made_up_counters():
    # The structures as Windows lays them out on 64-bit: PROCESS_MEMORY_COUNTERS 72 bytes, MEMORYSTATUSEX 64.
    assert ctypes.sizeof(MemoryCounters) == 72 and ctypes.sizeof(MemoryStatus) == 64

    def counters(found):
        assert found.cb == 72                                  # the size is passed in, as the API needs
        found.PeakWorkingSetSize, found.PeakPagefileUsage, found.PagefileUsage = 3_100_000_000, 900_000_000, 850_000_000
        return 1

    def status(found):
        assert found.dwLength == 64
        found.ullTotalPhys, found.ullAvailPhys, found.dwMemoryLoad = 34_000_000_000, 20_000_000_000, 41
        return 1

    assert memory(counters) == {"peak_working_set": 3_100_000_000, "peak_private": 900_000_000,
                                "private": 850_000_000}
    assert system_memory(status) == {"total": 34_000_000_000, "available": 20_000_000_000, "load_percent": 41}
    with pytest.raises(OSError):                               # the call failing is not read as zeros
        memory(lambda found: 0)
    if sys.platform != "win32":
        assert memory() is None and system_memory() is None     # the Mac reads nothing: /usr/bin/time measures it


def test_section_5s_rule_on_windows_figures():
    first = {"wall_s": 60.0, "encode_s": 10.0, "count": 1000, "private_before_load": 100_000_000,
             "private_after_load": 150_000_000, "memory": {"peak_private": 800_000_000}}
    mapped = fit(first, 2_240_000_000, 45_820)                 # the weights stayed mapped: they are added
    assert mapped["projected_s"] == pytest.approx(50 + 10 * 45.82) and mapped["limit_s"] == pytest.approx(762.3)
    assert mapped["memory_counted"] == 3_040_000_000 and mapped["fits"] and not mapped["weights_in_private"]
    copied = fit({**first, "private_after_load": 2_400_000_000, "memory": {"peak_private": 3_200_000_000}},
                 2_240_000_000, 45_820)                        # the weights went into private memory: not twice
    assert copied["weights_in_private"] and copied["memory_counted"] == 3_200_000_000 and copied["fits"]
    slow = fit({**first, "wall_s": 180.0, "encode_s": 120.0}, 2_240_000_000, 45_820)   # 60 + 120 * 45.82 s
    assert not slow["fits"] and slow["why"] == ["projected full run 92.6 min, over 90 min"]
    heavy = fit({**first, "memory": {"peak_private": 1_300_000_000}}, 2_240_000_000, 45_820)
    assert not heavy["fits"] and heavy["why"] == ["memory 3,540 MB, over 3,500 MB"]
    with pytest.raises(ValueError):                            # a Mac record: no reading to apply the rule to
        fit({**first, "memory": None}, 2_240_000_000, 45_820)
