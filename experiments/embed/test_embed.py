"""Throwaway (docs/embedding-search.md, section 8, check 4): three small tests on made-up data, run by hand (the project's
pytest collects only tests/):

    .venv/bin/python -m pytest experiments/embed/test_embed.py
"""
import hashlib
import json
import math

import pytest

from arms import Trigrams, fuse, rank_products, sign_test
from loader import NotTheTuningHalf, tuning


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
