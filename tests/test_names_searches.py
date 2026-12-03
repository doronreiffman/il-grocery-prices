"""The test searches (docs/product-names.md section 7; docs/product-names-plan.md Task 6 and its calls 20 and 31): the
seeded draw of 500 products for other chains' names and 100 a band for shopper-style searches, the trial's products
left out; source 1's searches; the halves, by product; the six files for Cursor and its answers' loader; the freeze,
put once under the lock and read back only at its committed SHA-256.

Every product here is synthetic: barcodes 2 and twelve digits, names "מוצר <n>" and longer forms of it."""
import hashlib
import json
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

from collector.store import MemoryStore, Stored
from names import searches as names_searches
from names.searches import (BANDS, DRAW_SEED, EXCLUDED, FREEZE_PREFIX, GROK_PROMPT, HALF_SEED, SOURCE1, SOURCE2_BAND,
                            STYLES, AlreadyFrozen, BadAnswerFile, BadExclude, Frozen, NotTheFreeze, Search, ShortDraw,
                            band, draw, freeze_body, grok_files, halves, load, ordered, put_freeze, read_exclude,
                            read_freeze, source1)
from shopper.columns import COLUMNS
from shopper.history import Covered
from shopper.search import normalize

DAY = date(2026, 11, 22)                                     # the registry's day
NOW = datetime(2026, 11, 24, 21, 30, tzinfo=timezone.utc)
STORE_TYPES = [column.key for column in COLUMNS]
A, B, C = "2000000000046", "2000000000053", "2000000000060"
META = {"model_shown": "Grok 4.7", "cursor_version": "2.1.0", "on": "2026-11-24", "answers_sha256": ["ab" * 32] * 6,
        "registry_sha256": "cd" * 32}
EXCLUDE_SHA256 = "ef" * 32


def product(code: str, names: list[str]) -> Covered:
    """A covered product listed by as many store types as it has names, a name each; its title by the registry's rule,
    the longest name, a tie to the first in code-point order."""
    listed = dict(zip(STORE_TYPES, names))
    return Covered(code=code, title=min(names, key=lambda name: (-len(name), name)), names=listed, size=None,
                   first_covered=DAY, last_wide=dict.fromkeys(listed, DAY))


def population() -> dict[str, Covered]:
    """1,050 products: 150 listed by one store type; 450 by three, 300 of them under two distinct names; 450 by six,
    300 of them under three. So 600 have two names or more, and each band keeps 100 or more after source 1 takes 500,
    with or without the 50 left out. The other 150 of each of the last two bands have two names as published that are
    one name once normalised (a second space, a quote): one name, as source 1 counts names."""
    found = {}
    for n in range(1050):
        code, base = f"2{n:012d}", f"מוצר {n}"
        if n < 150:
            names = [base]
        elif n < 600:
            names = [f"{base} גדול", base, base] if n < 450 else [f"מוצר  {n}", base, base]
        else:
            names = [f"{base} גדול מאוד", f"{base} גדול", base, base, base, base] if n < 900 else \
                [f'מוצ"ר {n}', base, base, base, base, base]
        found[code] = product(code, names)
    return found


def distinct(item: Covered) -> int:
    """The product's names counted once normalised."""
    return len({normalize(name) for name in item.names.values()})


def answer(code: str) -> dict:
    """A good answer for one product: none of its names, each search with the letters its style needs."""
    n = int(code[1:])
    return {"barcode": code, "everyday": f"משהו יומיומי {n}", "brand_variant": f"מותג וטעם {n}", "english": f"thing {n}"}


def encode(answers) -> bytes:
    return json.dumps(answers, ensure_ascii=False).encode() + b"\n"


def write_answers(folder, covered, source2) -> list:
    """Cursor's six answer files, good, one for each file of products, in order."""
    paths = []
    for n, body in enumerate(grok_files(covered, source2), 1):
        path = folder / f"answer-{n}.json"
        path.write_bytes(encode([answer(entry["barcode"]) for entry in json.loads(body)]))
        paths.append(path)
    return paths


def every(source2) -> list[str]:
    return [code for codes in source2.values() for code in codes]


def test_draw_takes_500_and_100_a_band_and_never_an_excluded_product():
    covered = population()
    order = ordered(covered, DRAW_SEED)
    exclude = set(order[:50])   # the first 50 in the draw's order: each would be drawn but for the rule
    s1, s2 = draw(covered, exclude)
    assert (SOURCE1, SOURCE2_BAND) == (500, 100)
    assert len(s1) == len(set(s1)) == 500
    assert all(distinct(covered[code]) >= 2 for code in s1)
    assert list(s2) == ["1", "2-4", "5-9"]
    assert all(len(covered[code].names) == 1 for code in s2["1"])
    assert all(2 <= len(covered[code].names) <= 4 for code in s2["2-4"])
    assert all(5 <= len(covered[code].names) <= 9 for code in s2["5-9"])
    drawn = [*s1, *every(s2)]
    assert len(drawn) == len(set(drawn)) == 800
    assert not set(drawn) & exclude
    rest = [code for code in order if code not in exclude]
    assert s1 == [code for code in rest if distinct(covered[code]) >= 2][:500]
    assert s2 == {name: [code for code in rest if code not in s1 and low <= len(covered[code].names) <= high][:100]
                  for name, low, high in BANDS}


def test_a_short_draw_is_refused():
    covered = population()
    few_names = {code: item for code, item in covered.items() if distinct(item) == 1 or code < "2000000000200"}
    with pytest.raises(ShortDraw, match="source 1"):
        draw(few_names, set())
    one_band = {code: item for code, item in covered.items() if len(item.names) != 1 or code < "2000000000050"}
    with pytest.raises(ShortDraw, match="band 1"):
        draw(one_band, set())


def test_band_counts_the_store_types_listing_the_product():
    assert BANDS == (("1", 1, 1), ("2-4", 2, 4), ("5-9", 5, 9))
    assert [band(product(A, ["מוצר"] * count)) for count in range(1, 10)] == ["1", "2-4", "2-4", "2-4"] + ["5-9"] * 5
    none = Covered(code=A, title="", names={}, size=None, first_covered=DAY, last_wide={})
    with pytest.raises(ValueError, match="no band"):
        band(none)


def test_source1_searches_each_name_but_the_title_as_published():
    """Names count as distinct once normalised: a name equal to the title once normalised (one space for two) is the
    title's search, and of two names equal once normalised (a quote dropped) only the first in code-point order is
    searched; each search is the name as published."""
    covered = {A: product(A, ["שוקולד מריר 70% עלית", "שוקו מריר עלית", "שוקו מריר עלית", "שוקולד מריר"]),
               B: product(B, ['ביסלי גריל  אסם', 'ביסל"י', "ביסלי גריל אסם", "ביסלי"]),
               C: product(C, ["במבה  אסם", "במבה אסם", "במבה אסם"])}
    assert source1(covered, [B, A, C]) == [
        Search(f"{B}-other_chain-1", B, 1, "other_chain", "2-4", 'ביסל"י'),
        Search(f"{A}-other_chain-1", A, 1, "other_chain", "2-4", "שוקו מריר עלית"),
        Search(f"{A}-other_chain-2", A, 1, "other_chain", "2-4", "שוקולד מריר"),
    ]
    assert STYLES == ("other_chain", "everyday", "brand_variant", "english")
    # C has two names as published, one once normalised: beside 499 products of two names, source 1 is one short
    others = {f"2{n:012d}": product(f"2{n:012d}", [f"מוצר {n} גדול", f"מוצר {n}"]) for n in range(2000, 2499)}
    with pytest.raises(ShortDraw, match="source 1: 499 products"):
        draw({**others, C: covered[C]}, set())


def test_halves_split_by_product_within_source_and_band_exactly():
    covered = population()
    s1, s2 = draw(covered, set())
    split = halves(covered, s1, s2)
    assert set(split) == {*s1, *every(s2)}

    def count(codes):
        return Counter(split[code] for code in codes)

    assert count(s1) == {"tuning": 250, "held_out": 250}
    assert count(every(s2)) == {"tuning": 150, "held_out": 150}
    for name, _, _ in BANDS:
        assert count(s2[name]) == {"tuning": 50, "held_out": 50}
        in_band = count([code for code in s1 if band(covered[code]) == name])
        assert abs(in_band["tuning"] - in_band["held_out"]) <= 1
    # band by band, each in the halves' seed order, dealt alternately, tuning first
    for codes in (s1, every(s2)):
        dealt = [code for name, _, _ in BANDS
                 for code in ordered([code for code in codes if band(covered[code]) == name], HALF_SEED)]
        assert [split[code] for code in dealt] == ["tuning", "held_out"] * (len(codes) // 2)


def test_the_draw_is_a_function_of_the_seed_alone():
    covered = population()
    backwards = dict(reversed(covered.items()))
    assert (DRAW_SEED, HALF_SEED) == ("q50-searches", "q50-halves")
    expected = sorted(covered, key=lambda code: hashlib.sha256(f"q50-searches:{code}".encode()).hexdigest())
    assert ordered(covered, DRAW_SEED) == ordered(backwards, DRAW_SEED) == expected
    assert ordered(covered, "another seed") != expected
    assert draw(backwards, set()) == draw(covered, set())
    s1, s2 = draw(covered, set())
    assert halves(backwards, list(reversed(s1)), {name: list(reversed(codes)) for name, codes in s2.items()}) == \
        halves(covered, s1, s2)


def test_grok_files_hold_50_each_in_order():
    covered = population()
    _, s2 = draw(covered, set())
    files = grok_files(covered, s2)
    read = [json.loads(body) for body in files]
    assert [len(products) for products in read] == [50] * 6
    # every product of source 2 once, in the draw's order, whatever its band: a rarer band's first 100 sit deeper in
    # that order, so they fill the last files (the real draw put 97 of band 5-9's 100 in files 5 and 6)
    assert [entry["barcode"] for products in read for entry in products] == ordered(every(s2), DRAW_SEED)
    assert all(entry == {"barcode": entry["barcode"], "names": sorted(set(covered[entry["barcode"]].names.values()))}
               for products in read for entry in products)
    assert all(body.endswith(b"]\n") and "מוצר".encode() in body for body in files)   # Hebrew as itself
    assert GROK_PROMPT.startswith("You are writing test searches for a grocery price site in Israel. The JSON below "
                                  "lists 50 products")
    assert GROK_PROMPT.endswith('{"barcode": "...", "everyday": "...", "brand_variant": "...", "english": "..."}. '
                                "Exactly 50 objects.")


def test_load_takes_six_files_of_three_searches(tmp_path):
    covered = population()
    _, s2 = draw(covered, set())
    paths = write_answers(tmp_path, covered, s2)
    first = json.loads(paths[0].read_bytes())
    code = first[0]["barcode"]
    first[0] |= {"everyday": "חל", "brand_variant": "ב" * 60, "english": "  milk  "}   # the bounds, after trimming
    paths[0].write_bytes(encode(first)[:-1])                                          # no final line break
    found = load(paths, covered, s2)
    assert len(found) == 900
    assert found[:3] == [Search(f"{code}-everyday", code, 2, "everyday", band(covered[code]), "חל"),
                         Search(f"{code}-brand_variant", code, 2, "brand_variant", band(covered[code]), "ב" * 60),
                         Search(f"{code}-english", code, 2, "english", band(covered[code]), "milk")]
    assert [search.barcode for search in found[::3]] == ordered(every(s2), DRAW_SEED)
    with pytest.raises(ValueError, match="six"):
        load(paths[:5], covered, s2)


def _copy(answers, field, value):
    """The answers with the sixth product's `field` set to `value`, or to the result of `value(n)`, n its number."""
    n = int(answers[5]["barcode"][1:])
    return [*answers[:5], {**answers[5], field: value(n) if callable(value) else value}, *answers[6:]]


def _without(answers, field):
    return [*answers[:5], {key: value for key, value in answers[5].items() if key != field}, *answers[6:]]


ARRAY, PRODUCTS, KEYS, LENGTH, LETTER, COPIED = ("one JSON array", "its 50 sampled products", "exactly the keys",
                                                 "2 to 60 characters", "letter", "a listed name")
REFUSALS = {
    "text before": (lambda good, answers: b"Here are the searches:\n" + good, ARRAY),
    "text after": (lambda good, answers: good + b"Hope this helps.\n", ARRAY),
    "a code fence": (lambda good, answers: b"```json\n" + good + b"```\n", ARRAY),
    "a space before": (lambda good, answers: b" " + good, ARRAY),
    "a second line break": (lambda good, answers: good + b"\n", ARRAY),
    "two arrays": (lambda good, answers: good[:-1] + good, ARRAY),
    "an object": (lambda good, answers: encode({"answers": answers}), ARRAY),
    "not UTF-8": (lambda good, answers: good[:-2] + b"\xff]\n", ARRAY),
    "49 products": (lambda good, answers: encode(answers[:-1]), PRODUCTS),
    "51 products": (lambda good, answers: encode([*answers, answers[0]]), PRODUCTS),
    "two swapped": (lambda good, answers: encode([answers[1], answers[0], *answers[2:]]), PRODUCTS),
    "another product": (lambda good, answers: encode(_copy(answers, "barcode", "2999999999999")), PRODUCTS),
    "a key missing": (lambda good, answers: encode(_without(answers, "english")), KEYS),
    "a key more": (lambda good, answers: encode(_copy(answers, "note", "סתם")), KEYS),
    "a search not text": (lambda good, answers: encode(_copy(answers, "english", 7)), KEYS),
    "an item not an object": (lambda good, answers: encode([*answers[:5], "מוצר", *answers[6:]]), KEYS),
    "one character": (lambda good, answers: encode(_copy(answers, "everyday", "  א  ")), LENGTH),
    "61 characters": (lambda good, answers: encode(_copy(answers, "brand_variant", "ב" * 61)), LENGTH),
    "english without a Latin letter": (lambda good, answers: encode(_copy(answers, "english", "חלב 3%")), LETTER),
    "everyday without a Hebrew letter": (lambda good, answers: encode(_copy(answers, "everyday", "milk 3%")), LETTER),
    "brand_variant without a Hebrew letter": (lambda good, answers: encode(_copy(answers, "brand_variant", "Tnuva")),
                                              LETTER),
    "a listed name copied": (lambda good, answers: encode(_copy(answers, "everyday", lambda n: f"מוצר {n}")), COPIED),
    "a listed name copied but for normalising": (
        lambda good, answers: encode(_copy(answers, "brand_variant", lambda n: f'מוצ"ר  {n}')), COPIED),
}


@pytest.mark.parametrize("case", REFUSALS)
def test_load_refuses(tmp_path, case):
    covered = population()
    _, s2 = draw(covered, set())
    paths = write_answers(tmp_path, covered, s2)
    good = paths[2].read_bytes()
    change, rule = REFUSALS[case]
    paths[2].write_bytes(change(good, json.loads(good)))
    with pytest.raises(BadAnswerFile) as refused:
        load(paths, covered, s2)
    assert str(refused.value).startswith(f"{paths[2]}: ")
    assert rule in str(refused.value)


def _parts(tmp_path):
    covered = population()
    exclude = set(ordered(covered, DRAW_SEED)[:50])
    s1, s2 = draw(covered, exclude)
    searches = source1(covered, s1) + load(write_answers(tmp_path, covered, s2), covered, s2)
    return covered, exclude, s1, s2, searches, halves(covered, s1, s2)


def test_the_freeze_records_seeds_hashes_and_meta(tmp_path):
    covered, exclude, s1, s2, searches, split = _parts(tmp_path)
    body = freeze_body(DAY, covered, EXCLUDE_SHA256, s1, s2, searches, split, META)
    assert body == freeze_body(DAY, covered, EXCLUDE_SHA256, s1, s2, searches, split, META)   # the same bytes
    found = json.loads(body)
    assert found["v"] == 1
    assert found["registry_day"] == "2026-11-22"
    assert found["seeds"] == {"draw": "q50-searches", "halves": "q50-halves"}
    assert found["exclude_sha256"] == EXCLUDE_SHA256
    assert found["prompt_sha256"] == hashlib.sha256(GROK_PROMPT.encode()).hexdigest()
    assert found["meta"] == META
    assert (found["source1"], found["source2"]) == (s1, s2)
    assert found["products"] == {code: {"title": covered[code].title, "names": sorted(set(covered[code].names.values()))}
                                 for code in [*s1, *every(s2)]}
    assert len(searches) > 1400 and [entry["id"] for entry in found["searches"]] == [search.id for search in searches]
    first = searches[0]
    assert found["searches"][0] == {"id": first.id, "barcode": first.barcode, "source": 1, "style": "other_chain",
                                    "band": first.band, "half": split[first.barcode], "text": first.text}
    # the split is by product: each search is in its product's half
    assert all(entry["half"] == split[entry["barcode"]] for entry in found["searches"])
    assert not any(code.encode() in body for code in exclude)   # the trial's list is its hash alone


def test_the_freeze_is_put_once_under_the_lock():
    store = MemoryStore()
    body = b'{"v": 1}\n'
    key = put_freeze(store, body, NOW)
    assert FREEZE_PREFIX == "names/tests/"
    assert key == "names/tests/" + hashlib.sha256(body).hexdigest()[:16] + ".json"
    assert store.objects == {key: Stored(body, "GOVERNANCE", NOW + timedelta(days=3650))}
    for again in (body, b'{"v": 2}\n'):   # the same body, and another under a key of its own
        with pytest.raises(AlreadyFrozen, match=key):
            put_freeze(store, again, NOW)
        assert list(store.objects) == [key]


def test_read_freeze_refuses_another_hash(tmp_path, monkeypatch):
    covered, exclude, s1, s2, searches, split = _parts(tmp_path)
    body = freeze_body(DAY, covered, EXCLUDE_SHA256, s1, s2, searches, split, META)
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", hashlib.sha256(body).hexdigest())
    assert read_freeze(body) == Frozen(
        registry_day=DAY, source1=tuple(s1), source2={name: tuple(codes) for name, codes in s2.items()},
        searches=tuple(searches), halves=split, products=json.loads(body)["products"], meta=META)
    held_out = json.loads(body)
    held_out["searches"][0]["half"] = "held_out" if held_out["searches"][0]["half"] == "tuning" else "tuning"
    for other in (body + b"\n", json.dumps(held_out, ensure_ascii=False, sort_keys=True, indent=1).encode() + b"\n"):
        with pytest.raises(NotTheFreeze, match="FROZEN_SHA256 is [0-9a-f]{64}"):
            read_freeze(other)
    monkeypatch.setattr(names_searches, "FROZEN_SHA256", None)
    with pytest.raises(NotTheFreeze, match="FROZEN_SHA256 is not set"):
        read_freeze(body)


def _lines(codes) -> bytes:
    return ("\n".join(codes) + "\n").encode()


def test_the_trial_s_list_is_its_50_barcodes_one_a_line_each_in_the_registry():
    covered = population()
    trial = ordered(covered, DRAW_SEED)[:50]
    assert EXCLUDED == 50
    assert read_exclude(b"\n " + _lines(trial).replace(b"\n", b" \n\n", 3), covered) == set(trial)   # blanks, spaces
    for bad in (b'{"products": []}', b"2000000000046,2000000000053", b"barcode", "٢٠٠".encode()):
        with pytest.raises(BadExclude, match="not a barcode"):
            read_exclude(_lines(trial[:49]) + bad + b"\n", covered)
    # the trial's count, 50 distinct barcodes, and no other
    for codes in (trial[:49], [*trial, ordered(covered, DRAW_SEED)[50]], [*trial[:49], trial[0]], []):
        with pytest.raises(BadExclude, match=f"holds {len(set(codes))} barcodes, not the trial's 50"):
            read_exclude(_lines(codes), covered)
    with pytest.raises(BadExclude, match="holds 0 barcodes"):
        read_exclude(b"\n \n", covered)
    # a barcode the registry lacks, as a spreadsheet makes one when it drops a leading digit
    for lost in ("2999999999999", trial[49][1:]):
        with pytest.raises(BadExclude, match=f"1 of its barcodes not in the registry: {lost}"):
            read_exclude(_lines([*trial[:49], lost]), covered)
