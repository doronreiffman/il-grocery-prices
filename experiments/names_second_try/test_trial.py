"""The throwaway trial's few tests, run by hand (experiments/ is outside CI): the limit, the counting rules, the one
change to the shipped instructions. `PYTHONPATH=src:offline .venv/bin/python -m pytest experiments/names_second_try`"""
import json
from decimal import Decimal

import pytest

from names.prompt import SYSTEM
from trial import (ARMS, CHECK_SYSTEM, FABLE, OPUS, WRITE_SYSTEM, WRONG, Stop, changed_once, committed, cost, held,
                   may_send, request, reserve, rewritten, tally, turn_of)

GIVEN = json.dumps({"names": ["חטיף שוקולד 40 גר"]}, ensure_ascii=False)
ANSWER = {"brand": "", "en": "Chocolate bar", "he": [], "size": {"amount": "40", "unit": "g"}}


def test_a_reserve_is_the_full_output_and_the_counted_input_at_the_write_price():
    # Fable: 1,024 x $20 + 1,000 x 1.05 x $8 a million; Opus: 1,024 x $10 + 1,000 x 1.05 x $4
    assert reserve(ARMS["b-fable"], [1000]) == Decimal("0.02888")
    assert reserve(ARMS["b-opus"], [1000, 1000]) == Decimal("0.02888")


def test_an_arm_is_sent_only_when_everything_out_and_its_own_reserve_fit_the_limit():
    states = {"b-opus": {"status": "collected", "spent": "0.50", "reserve": "3"},
              "b-fable": {"status": "sent", "spent": None, "reserve": "5.50"}}
    assert committed(list(states.values())) == Decimal("6.00")
    may_send("a-low", Decimal("2.00"), states)
    with pytest.raises(Stop, match="nothing was sent"):
        may_send("a-low", Decimal("2.01"), states)


@pytest.mark.parametrize("status", ["creating", "sent", "collected"])
def test_an_arm_is_never_sent_twice(status):
    with pytest.raises(Stop, match="already"):
        may_send("a-low", Decimal("0"), {"a-low": {"status": status, "spent": "0", "reserve": "0"}})


def test_the_cost_is_the_four_counts_at_the_batch_prices():
    used = {"input_tokens": 1_000_000, "output_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
            "cache_creation_input_tokens": 1_000_000}
    assert (cost(used, FABLE), cost(used, OPUS)) == (Decimal("32.10"), Decimal("16.10"))


def test_only_a_finished_fits_clears_a_name():
    assert not held({"note": "", "verdict": "fits"}, "succeeded")
    assert held({"note": "", "verdict": "doubtful"}, "succeeded")
    assert held(None, "refused") and held(None, "cut off") and held({"verdict": "fits"}, "errored")
    assert held(["fits"], "succeeded")


def test_a_rewritten_name_is_none_when_empty_unanswered_or_failing_a_check():
    assert rewritten("1", ANSWER, "succeeded", GIVEN) == ("Chocolate bar", "")
    assert rewritten("1", {**ANSWER, "en": ""}, "succeeded", GIVEN) == ("", "left empty")
    assert rewritten("1", None, "cut off", GIVEN) == ("", "cut off")
    name, why = rewritten("1", {**ANSWER, "en": "Chocolate bar 40 g"}, "succeeded", GIVEN)
    assert name == "" and "weight" in why


def test_the_tally_keeps_the_six_wrong_apart():
    marked = [False] * 200
    for n in (1, 27, 142, 200):
        marked[n - 1] = True
    assert tally(marked) == ([27, 142], [1, 200])
    assert len(WRONG) == 6


def test_the_shipped_instructions_change_in_one_place():
    added = 'is an empty string: a missing name is better than a guessed one. Otherwise '
    assert added in WRITE_SYSTEM and added not in SYSTEM
    before, after = WRITE_SYSTEM.split("When a Hebrew word or abbreviation in the names is one you do not know")
    assert before + after.split("Otherwise ", 1)[1] == SYSTEM
    with pytest.raises(ValueError):
        changed_once("a a", "a", "b")


def test_the_check_sees_the_name_and_the_rewrite_does_not():
    assert json.loads(turn_of(ARMS["b-opus"], GIVEN, "Chocolate bar")) == {**json.loads(GIVEN), "en": "Chocolate bar"}
    assert turn_of(ARMS["a-low"], GIVEN, "Chocolate bar") == GIVEN
    made = request(ARMS["b-fable"], "1", "{}")
    assert made["custom_id"] == "1" and made["params"]["system"][0]["text"] == CHECK_SYSTEM
    assert made["params"]["output_config"]["effort"] == "medium" and "thinking" not in made["params"]
