"""The release in the build (`shopper.release`; the product-names plan's Task 17 and its rulings R2 to R11): the newest
release file dated before the build's day, checked again (the names file and the scorecard it names, by SHA-256, the
names file by its contract); the model's names for the word index; the site-day file's names block and the run's
alerts.

The archive is a MemoryArchive read through ArchiveNames, or a folder as scripts/sync.sh mirrors names/ (FolderNames,
the raw answers left in the archive). Release files are written by `release_body`, names files by
`shopper.readings.names_file`. Names and barcodes are synthetic; nothing reads the clock."""
import hashlib
import logging
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from botocore.parsers import ResponseParserError
from urllib3.exceptions import SSLError

from basket.archive import MemoryArchive
from shopper.history import Covered
from shopper.product import _names
from shopper.readings import MODEL_SPAN, Reading, names_file
from shopper.release import (NOT_PINNED, RELEASES, UNREAD_LIMIT, ArchiveNames, FileRef, FolderNames, Names, Release,
                             ReleaseFile, block, choose, english, extras, pinned_by, release_body)
from shopper.wordindex import Extra, entry
from shopper.words import ENGLISH_LABEL

DAY = date(2026, 12, 10)                    # the build's day
REGISTRY_DAY = date(2026, 12, 7)            # the names files' registry
A, B, C = "2000000000015", "2000000000022", "2000000000039"
MARKS = {"prompt": "p" * 64, "schema": "s" * 64, "model": "a-model"}
MADE = "2026-12-08T10:00:00+02:00"


def _covered(code: str, name: str, size=None) -> Covered:
    return Covered(code=code, title=name, names={"ramilevy": name}, size=size, first_covered=REGISTRY_DAY,
                   last_wide={})


# A, a weight; B, a weight whose reading counts six in a pack ("6" in its published name); C, no reading.
REGISTRY = {A: _covered(A, "גבינת קוטג 5% 250 גרם", (Decimal("250"), "gml")),
            B: _covered(B, "טורטיות 6 יח 360 גרם", (Decimal("360"), "gml")),
            C: _covered(C, "שמן זית")}
COTTAGE = Reading(A, "Cottage cheese", ("קוטג",), "", (Decimal("250"), "g"))
TORTILLAS = Reading(B, "Whole wheat tortillas", ("טורטיה",), "", (Decimal("6"), "units"))
NAMES = names_file([COTTAGE, TORTILLAS], REGISTRY_DAY)
CARD = b'{"rows": []}\n'
# Two names files whose reading fails with an error their contract does not name: a schema number longer than int()
# takes, and a line nested deeper than the JSON reader goes.
LONG_NUMBER = b'{"schema": ' + b"1" * 5000 + b', "registry": "2026-12-07", "lines": 0}\n'
DEEP_LINE = b'{"schema": 1, "registry": "2026-12-07", "lines": 1}\n' + b"[" * 200_000 + b"\n"


def _key(rid: str) -> str:
    return f"{RELEASES}{rid}.json"


def _run(rid: str) -> str:
    return f"names/runs/{rid[:10]}/000000Z-live-{rid[-1]}000/"


def _sha(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def _release(rid: str, names: bytes = NAMES, card: bytes | None = None, **fields) -> ReleaseFile:
    """A release file over `names` (and `card`, when given), its other files named but never put, as the sync's
    mirror holds no raw answers."""
    run = _run(rid)
    other = [FileRef(f"{run}x", "0" * 64), FileRef(f"{run}y", "1" * 64)]
    files = {"names": FileRef(f"{run}names.jsonl", _sha(names)),
             "snapshot": FileRef(f"{run}snapshot.jsonl.gz", "2" * 64),
             "records": other, "answers": other, "readings": other}
    if card is not None:
        files["scorecard"] = FileRef(f"names/scorecards/{rid[:10]}/{rid}.json", _sha(card))
    given = dict(id=rid, schema=1, names_on=True, shown=True, held=(), files=files,
                 fingerprints={"shown": MARKS, "brands": MARKS}, made_at=MADE, base=None)
    return ReleaseFile(**(given | fields))


def _put(store, rid: str, names: bytes = NAMES, *, stored: bytes | None = None, card: bytes | None = None,
         stored_card: bytes | None = None, put_names: bool = True, put_card: bool = True, **fields) -> ReleaseFile:
    """A release put as `names release` puts one: its names file (`stored`, when given, in place of the bytes the
    release names) and scorecard, then its release file."""
    release = _release(rid, names, card, **fields)
    if put_names:
        store._put_plain(release.files["names"].key, names if stored is None else stored, "application/x-ndjson")
    if card is not None and put_card:
        store._put_plain(release.files["scorecard"].key, card if stored_card is None else stored_card,
                         "application/json")
    store._put_plain(_key(rid), release_body(release), "application/json")
    return release


class Recorded:
    """A NameSource over `source` that records each call, raises `fails` on a listing (`at` "list") or on a read of
    the key `at`, and fails the test on a read of a key in `refused`."""

    def __init__(self, source, fails=None, at=None, refused=()):
        self.source, self.fails, self.at, self.refused, self.calls = source, fails, at, set(refused), []

    def keys(self, prefix):
        self.calls.append(("list", prefix))
        if self.at == "list":
            raise self.fails
        return self.source.keys(prefix)

    def get(self, key):
        self.calls.append(("get", key))
        assert key not in self.refused, f"{key} read"
        if self.at == key:
            raise self.fails
        return self.source.get(key)


DENIED = ClientError({"Error": {"Code": "AccessDenied", "Message": "Access Denied"}}, "ListObjectsV2")
GONE = EndpointConnectionError(endpoint_url="https://s3.il-central-1.amazonaws.com")
# Two that botocore does not make its own: a listing's answer that is no XML, and a connection that breaks part-way
# through a file.
GARBLED = ResponseParserError("Unable to parse response (syntax error: line 1, column 0), invalid XML received")
BROKEN = SSLError("decryption failed or bad record mac")


# Each case: what the archive holds (a function of a fresh MemoryArchive and a folder), and the release tried and
# used (by id), the cause and the alerts.
def _newest(store, folder):
    for rid in ("2026-12-08.1", "2026-12-09.9", "2026-12-09.10"):      # N compared as a whole number
        _put(store, rid)
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _same_day(store, folder):
    _put(store, "2026-12-09.1")
    _put(store, "2026-12-10.1")                     # uploaded on the build's own day: counts from the morning after
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _pinned(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1")
    return Recorded(ArchiveNames(store)), _key("2026-12-08.1")


def _none_pinned(store, folder):
    _put(store, "2026-12-09.1")
    return Recorded(ArchiveNames(store)), None


def _hash_differs(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", stored=names_file([COTTAGE], REGISTRY_DAY))
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _names_missing(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", put_names=False)    # a stopped upload
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _answers_missing(store, folder):
    """The sync's mirror: the release files and names files, never the raw answers (nor, here, any other file)."""
    release = _release("2026-12-09.1")
    for key, body in ((_key(release.id), release_body(release)), (release.files["names"].key, NAMES)):
        path = folder / key.removeprefix("names/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return Recorded(FolderNames(folder)), NOT_PINNED


def _contract_broken(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", b'{"schema": 1}\n')
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _unreadable(names, *earlier, pinned=None):
    """A newest release over the names file `names`, behind it a good release for each id in `earlier`; pinned by id."""
    def setup(store, folder):
        for rid in earlier:
            _put(store, rid)
        _put(store, "2026-12-09.1", names)
        return Recorded(ArchiveNames(store)), NOT_PINNED if pinned is None else _key(pinned)
    return setup


def _not_a_release_file(store, folder):
    _put(store, "2026-12-08.1")
    store._put_plain(_key("2026-12-09.1"), b"{}", "application/json")
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _listing_fails(store, folder):
    _put(store, "2026-12-09.1")
    return Recorded(ArchiveNames(store), DENIED, "list"), NOT_PINNED


def _reading_fails(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1")
    return Recorded(ArchiveNames(store), GONE, _key("2026-12-09.1")), NOT_PINNED


def _listing_garbled(store, folder):
    _put(store, "2026-12-09.1")
    return Recorded(ArchiveNames(store), GARBLED, "list"), NOT_PINNED


def _broken_at(key, pinned=None):
    """Two good releases, the connection breaking on the read of `key`; pinned by id."""
    def setup(store, folder):
        _put(store, "2026-12-08.1")
        _put(store, "2026-12-09.1")
        return Recorded(ArchiveNames(store), BROKEN, key), NOT_PINNED if pinned is None else _key(pinned)
    return setup


def _names_off(store, folder):
    _put(store, "2026-12-08.1")
    release = _put(store, "2026-12-09.1", names_on=False, card=CARD)
    refused = (release.files["names"].key, release.files["scorecard"].key)
    return Recorded(ArchiveNames(store), refused=refused), NOT_PINNED


def _pinned_fails(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", put_names=False)
    return Recorded(ArchiveNames(store)), _key("2026-12-09.1")


def _pinned_missing(store, folder):
    _put(store, "2026-12-08.1")
    return Recorded(ArchiveNames(store)), _key("2026-12-09.1")


def _card_used(store, folder):
    _put(store, "2026-12-09.1", card=CARD)
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _card_missing(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", card=CARD, put_card=False)
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _card_differs(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", card=CARD, stored_card=b'{"rows": [1]}\n')
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _card_a_list(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", card=b"[1, 2]\n")
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _card_not_json(store, folder):
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", card=b"rows: none\n")
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _two_fail(store, folder):
    """Two releases fail, newest first, before an earlier one passes: both causes, in order, and an alert each."""
    _put(store, "2026-12-07.1")
    _put(store, "2026-12-08.1", put_names=False)
    _put(store, "2026-12-09.1", stored=names_file([COTTAGE], REGISTRY_DAY))
    return Recorded(ArchiveNames(store)), NOT_PINNED


def _fails_then_unread(store, folder):
    """A release whose hash differs, then a read that fails: its cause and alert, then "published names only"."""
    _put(store, "2026-12-08.1")
    _put(store, "2026-12-09.1", stored=names_file([COTTAGE], REGISTRY_DAY))
    return Recorded(ArchiveNames(store), GONE, _key("2026-12-08.1")), NOT_PINNED


def _mirror(folder, *rids):
    """The sync's mirror holding each release named and its names file."""
    for rid in rids:
        release = _release(rid)
        for key, body in ((_key(release.id), release_body(release)), (release.files["names"].key, NAMES)):
            path = folder / key.removeprefix("names/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)


UNREADABLE = PermissionError(13, "Permission denied")


def _mirror_listing_fails(store, folder):
    _mirror(folder, "2026-12-09.1")
    return Recorded(FolderNames(folder), UNREADABLE, "list"), NOT_PINNED


def _mirror_read_fails(store, folder):
    _mirror(folder, "2026-12-08.1", "2026-12-09.1")
    return Recorded(FolderNames(folder), UNREADABLE, _release("2026-12-09.1").files["names"].key), NOT_PINNED


NOT_USED = "release 2026-12-09.1 not used: "
UNREAD = "the archive's names/ could not be read"
CASES = {
    "the newest dated before the day": (_newest, "2026-12-09.10", "2026-12-09.10", None),
    "one uploaded the same day not used": (_same_day, "2026-12-09.1", "2026-12-09.1", None),
    "pinned": (_pinned, "2026-12-08.1", "2026-12-08.1", None),
    "none pinned": (_none_pinned, None, None, None),
    "a hash that differs, the earlier one used": (_hash_differs, "2026-12-09.1", "2026-12-08.1",
                                                   NOT_USED + "the names file's SHA-256 differs"),
    "the names file missing": (_names_missing, "2026-12-09.1", "2026-12-08.1", NOT_USED + "the names file is missing"),
    "the raw answers missing, as from the sync's mirror": (_answers_missing, "2026-12-09.1", "2026-12-09.1", None),
    "the contract broken": (_contract_broken, "2026-12-09.1", "2026-12-08.1",
                            NOT_USED + 'the names file breaks its contract: line 1 is not {"schema": 1, "registry": '
                                       '"<day>", "lines": <count>}'),
    "a number too long to read, the earlier one used": (
        _unreadable(LONG_NUMBER, "2026-12-08.1"), "2026-12-09.1", "2026-12-08.1",
        NOT_USED + "could not be read (ValueError)"),
    "a number too long to read, none behind it": (
        _unreadable(LONG_NUMBER), "2026-12-09.1", None, NOT_USED + "could not be read (ValueError)"),
    "a line nested too deep, the earlier one used": (
        _unreadable(DEEP_LINE, "2026-12-08.1"), "2026-12-09.1", "2026-12-08.1",
        NOT_USED + "could not be read (RecursionError)"),
    "a line nested too deep, none behind it": (
        _unreadable(DEEP_LINE), "2026-12-09.1", None, NOT_USED + "could not be read (RecursionError)"),
    "a pinned release that cannot be read, not replaced": (
        _unreadable(DEEP_LINE, "2026-12-08.1", pinned="2026-12-09.1"), "2026-12-09.1", None,
        NOT_USED + "could not be read (RecursionError)"),
    "not a release file": (_not_a_release_file, "2026-12-09.1", "2026-12-08.1", NOT_USED + "not a release file"),
    "the listing failing": (_listing_fails, None, None, f"{UNREAD} (ClientError)"),
    "a read failing": (_reading_fails, "2026-12-09.1", None, f"{UNREAD} (EndpointConnectionError)"),
    "the listing's answer garbled": (_listing_garbled, None, None, f"{UNREAD} (ResponseParserError)"),
    "the connection breaking in the release file": (
        _broken_at(_key("2026-12-09.1")), "2026-12-09.1", None, f"{UNREAD} (SSLError)"),
    "the connection breaking in the names file": (
        _broken_at(f"{_run('2026-12-09.1')}names.jsonl"), "2026-12-09.1", None, f"{UNREAD} (SSLError)"),
    "the connection breaking in a pinned release file": (
        _broken_at(_key("2026-12-09.1"), pinned="2026-12-09.1"), "2026-12-09.1", None, f"{UNREAD} (SSLError)"),
    "names off": (_names_off, "2026-12-09.1", "2026-12-09.1", None),
    "a pinned release that fails, not replaced": (_pinned_fails, "2026-12-09.1", None,
                                                   NOT_USED + "the names file is missing"),
    "a pinned release file missing": (_pinned_missing, "2026-12-09.1", None, NOT_USED + "the release file is missing"),
    "the scorecard read": (_card_used, "2026-12-09.1", "2026-12-09.1", None),
    "the scorecard missing": (_card_missing, "2026-12-09.1", "2026-12-08.1", NOT_USED + "the scorecard is missing"),
    "the scorecard's hash differs": (_card_differs, "2026-12-09.1", "2026-12-08.1",
                                     NOT_USED + "the scorecard's SHA-256 differs"),
    "the scorecard a JSON list": (_card_a_list, "2026-12-09.1", "2026-12-08.1",
                                  NOT_USED + "the scorecard is not a JSON object"),
    "the scorecard not JSON": (_card_not_json, "2026-12-09.1", "2026-12-08.1",
                               NOT_USED + "the scorecard is not a JSON object"),
    "two releases failing before an earlier one passes": (
        _two_fail, "2026-12-09.1", "2026-12-07.1",
        NOT_USED + "the names file's SHA-256 differs; release 2026-12-08.1 not used: the names file is missing"),
    "a release failing, then a read failing": (
        _fails_then_unread, "2026-12-09.1", None,
        NOT_USED + f"the names file's SHA-256 differs; {UNREAD} (EndpointConnectionError)"),
    "the mirror's listing failing": (_mirror_listing_fails, None, None, f"{UNREAD} (PermissionError)"),
    "a mirror's file failing to read": (_mirror_read_fails, "2026-12-09.1", None, f"{UNREAD} (PermissionError)"),
}


@pytest.mark.parametrize("case", CASES)
def test_choose(case, tmp_path):
    """Each case once (the module's docstring): the release tried first and the one used, by key; the cause, its parts
    joined by "; " in the order met; an alert for each part: one for each release not used, and one for an archive
    (or the Mac's mirror) that could not be read, "published names only"."""
    setup, tried, used, cause = CASES[case]
    source, pinned = setup(MemoryArchive(), tmp_path)
    found = choose(source, DAY, pinned, REGISTRY)
    assert found.tried == (None if tried is None else _key(tried))
    assert (found.used and (found.used.key, found.used.id)) == (used and (_key(used), used))
    assert found.cause == cause
    parts = [] if cause is None else cause.split("; ")
    assert found.alerts == tuple(f"names: {part}: published names only" if part.startswith(UNREAD) else f"names: {part}"
                                 for part in parts)
    if pinned is not NOT_PINNED:                    # a published day's release alone, never a listing
        assert ("list", RELEASES) not in source.calls
    if pinned is None:
        assert source.calls == []


def test_a_release_used_carries_its_readings_held_list_and_scorecard():
    store = MemoryArchive()
    _put(store, "2026-12-09.1", card=CARD, held=(B,), shown=False)
    found = choose(ArchiveNames(store), DAY, NOT_PINNED, REGISTRY)
    assert found.used == Release(key=_key("2026-12-09.1"), id="2026-12-09.1", names_on=True, shown=False,
                                 held=frozenset({B}), readings={A: COTTAGE, B: TORTILLAS},
                                 skipped={"not in the registry": 0, "fails a check": 0}, scorecard={"rows": []})


def test_names_off_is_the_release_file_alone():
    """A release with names off is used on its release file: no names file or scorecard read, no readings (R11)."""
    store = MemoryArchive()
    _put(store, "2026-12-09.1", names_on=False, put_names=False)
    found = choose(ArchiveNames(store), DAY, NOT_PINNED, REGISTRY)
    assert found.used == Release(key=_key("2026-12-09.1"), id="2026-12-09.1", names_on=False, shown=True,
                                 held=frozenset(), readings={}, skipped={}, scorecard=None)
    assert extras(found, REGISTRY) == {}


def test_a_key_not_of_a_release_is_passed_over(caplog):
    """A key under names/releases/ that is not "<id>.json" (a .DS_Store on the Mac, an id without .json) is passed over
    with a log line, no alert: it never stops a morning (R2)."""
    store = MemoryArchive()
    _put(store, "2026-12-08.1")
    for odd in (".DS_Store", "notes.txt", "2026-12-09.1.json.tmp", "2026-12-09.0.json", "2026-12-09.2"):
        store._put_plain(RELEASES + odd, b"x", "application/octet-stream")
    with caplog.at_level(logging.INFO, logger="shopper"):
        found = choose(ArchiveNames(store), DAY, NOT_PINNED, REGISTRY)
    assert (found.used.id, found.cause, found.alerts) == ("2026-12-08.1", None, ())
    passed = [record.getMessage() for record in caplog.records if "passed over" in record.getMessage()]
    assert len(passed) == 5 and all(message.startswith("names: names/releases/") for message in passed)


def test_no_source_and_no_release_choose_none():
    assert choose(None, DAY, NOT_PINNED, REGISTRY) == Names(None, None, None, ())
    assert choose(ArchiveNames(MemoryArchive()), DAY, NOT_PINNED, REGISTRY) == Names(None, None, None, ())


def test_a_name_the_check_refuses_is_skipped_not_fatal():
    """One line in a hundred failing `text_problems` (exactly 1%, within the names file's bound) is skipped and counted
    by `read_names_file`; the release is used and the morning goes on (R4)."""
    codes = [f"20000001{n:05d}" for n in range(100)]
    registry = {code: _covered(code, f"מוצר {n}") for n, code in enumerate(codes)}
    readings = [Reading(code, "Plain biscuits", ("ביסקוויט",), "", None) for code in codes]
    readings[7] = replace(readings[7], en="Biscuits www.shop")             # a web address
    store = MemoryArchive()
    _put(store, "2026-12-09.1", names_file(readings, REGISTRY_DAY))
    found = choose(ArchiveNames(store), DAY, NOT_PINNED, registry)
    assert (found.used.id, found.cause, found.alerts) == ("2026-12-09.1", None, ())
    assert found.used.skipped == {"not in the registry": 0, "fails a check": 1}
    assert len(found.used.readings) == 99 and codes[7] not in found.used.readings
    names_block, alerts = block(found, registry, None)
    assert (names_block["skipped"], names_block["with"], names_block["without"], alerts) == (
        {"not in the registry": 0, "fails a check": 1}, 99, 1, [])


def _used(**fields) -> Release:
    given = dict(key=_key("2026-12-09.1"), id="2026-12-09.1", names_on=True, shown=True, held=frozenset(),
                 readings={A: COTTAGE, B: TORTILLAS}, skipped={"not in the registry": 0, "fails a check": 0},
                 scorecard=None)
    return Release(**(given | fields))


def _chosen(used: Release | None, cause: str | None = None) -> Names:
    return Names(None if used is None else used.key, used, cause, ())


def test_held_products_are_searched_not_shown():
    """Each product with a reading files its English name and the Hebrew names `hebrew_names` keeps
    (`searched_names`, as the scorer's row C does); a held product, or every one of a search-only release, shows
    none."""
    found = extras(_chosen(_used(held=frozenset({B}))), REGISTRY)
    assert found == {A: Extra("Cottage cheese", ("Cottage cheese", "קוטג")),
                     B: Extra("", ("Whole wheat tortillas", "טורטיה"))}
    shown = extras(_chosen(_used()), REGISTRY)
    assert shown[B] == Extra("Whole wheat tortillas", ("Whole wheat tortillas", "טורטיה"))
    search_only = extras(_chosen(_used(shown=False)), REGISTRY)
    assert {code: extra.shown for code, extra in search_only.items()} == {A: "", B: ""}
    assert {code: extra.names for code, extra in search_only.items()} == {code: extra.names for code, extra in
                                                                         found.items()}
    assert extras(_chosen(None, "a cause"), REGISTRY) == {}


def test_a_page_and_a_search_entry_show_the_model_s_english_name_alone():
    """The English name a product page and its search entry show is the model's `en`, as the model wrote it and the
    check read it: nothing is added to it, not even a count, for the tortillas, sold by weight, whose reading counts
    six and whose published name says 6. The page's own label stands after the name's span, and nothing else does."""
    found = extras(_chosen(_used()), REGISTRY)
    assert english(found, B) == TORTILLAS.en == "Whole wheat tortillas"
    on_page = _names(REGISTRY[B], english(found, B))                    # the product page's list of names
    assert f'{MODEL_SPAN.format("Whole wheat tortillas")} {ENGLISH_LABEL}</li>' in on_page
    assert entry(REGISTRY[B], found[B])[2] == "Whole wheat tortillas"   # the search entry's English name


def test_a_hebrew_name_equal_to_a_published_one_is_not_filed():
    reading = replace(COTTAGE, he=("גבינת קוטג 5% 250 גרם", "קוטג"))
    found = extras(_chosen(_used(readings={A: reading})), REGISTRY)
    assert found[A].names == ("Cottage cheese", "קוטג")


def test_english_is_the_name_as_shown_or_none():
    found = extras(_chosen(_used(held=frozenset({B}))), REGISTRY)
    assert [english(found, code) for code in (A, B, C)] == ["Cottage cheese", None, None]


def test_the_names_block_counts():
    """with: the products with a reading, held ones among them; held; shown, with less held when shown, else 0;
    without, the covered less with; skipped, the names file's; no cause, even beside one (R15).
    Names off: with, held and shown 0, the rest null. No release used, for a cause or none at all: no block, no alert
    (R9 and R10, as R15 changed them)."""
    used = _used(held=frozenset({B}))
    found, alerts = block(Names(used.key, used, "a cause", ()), REGISTRY, None)
    assert found == {"with": 2, "without": 1, "held": 1, "shown": 1,
                     "skipped": {"not in the registry": 0, "fails a check": 0}}
    assert alerts == []
    assert block(_chosen(replace(used, shown=False)), REGISTRY, None)[0]["shown"] == 0
    off = _used(names_on=False, readings={}, skipped={})
    assert block(Names(off.key, off, "a cause", ()), REGISTRY, None)[0] == {
        "with": 0, "without": None, "held": 0, "shown": 0, "skipped": None}
    before = {"names": {"with": 5, "without": 2000}}
    assert block(Names("k", None, "a cause", ()), REGISTRY, before) == (None, [])
    assert block(Names(None, None, None, ()), REGISTRY, before) == (None, [])


def _registry_of(count: int) -> dict[str, Covered]:
    return {code: _covered(code, "מוצר") for code in (f"20000002{n:05d}" for n in range(count))}


def _morning(with_count: int, without: int, previous: dict | None) -> tuple[dict, list[str]]:
    """A morning whose release reads `with_count` products of a registry `without` products larger; its block and
    alerts after the previous site-day file `previous`."""
    registry = _registry_of(with_count + without)
    used = _used(readings={code: replace(COTTAGE, barcode=code) for code in list(registry)[:with_count]})
    return block(_chosen(used), registry, previous)


def test_the_alert_on_the_limit_fires_once():
    """The morning the products without a reading first pass UNREAD_LIMIT, one alert: 999, then 1,001, then 1,050
    give one; a previous file with none, or no names block, or names off (without null), counts as under it."""
    assert UNREAD_LIMIT == 1000
    first, alerts = _morning(3, 999, None)
    assert alerts == []
    second, alerts = _morning(3, 1001, {"names": first})
    assert alerts == ["names: products without an English name passed 1,000 (1,001 today)"]
    assert _morning(3, 1050, {"names": second})[1] == []
    for before in ({}, {"names": None}, {"names": {"with": 0, "without": None}}, {"names": {"without": 1000}}):
        assert _morning(3, 1001, before)[1] == ["names: products without an English name passed 1,000 (1,001 today)"]


def test_the_alert_when_with_falls():
    """One alert whenever the products with a reading fall from the previous site-day file's, both counts numbers
    (names off counts 0): a rise or an equal count, or no count on either side, gives none."""
    previous = {"names": {"with": 24560, "without": 283}}
    off = _used(names_on=False, readings={}, skipped={})
    assert block(_chosen(off), REGISTRY, previous)[1] == ["names: products with an English name fell from 24,560 "
                                                          "to 0"]
    assert _morning(3, 1, {"names": {"with": 2, "without": 2}})[1] == []                  # a rise
    assert _morning(3, 1, {"names": {"with": 3, "without": 1}})[1] == []                  # equal
    assert _morning(2, 1, {"names": {"with": 3, "without": 0}})[1] == ["names: products with an English name fell "
                                                                       "from 3 to 2"]
    assert _morning(2, 1, {"names": {"with": None, "without": None}})[1] == []           # none used before
    assert _morning(2, 1, {})[1] == []                                                   # no names block before
    assert block(Names("k", None, "a cause", ()), REGISTRY, previous)[1] == []          # none used today


def test_the_pin_is_the_published_days_release():
    """`pinned_by`: NOT_PINNED for a day with no published site-day file; else its inputs' names_used, None when it
    names none (a day published before the names, or with none used)."""
    assert pinned_by(None) is NOT_PINNED
    assert pinned_by({"inputs": {"items_tables": [], "registry": None}}) is None
    assert pinned_by({"inputs": {"items_tables": [], "registry": None, "names_used": "u"}}) == "u"


def test_folder_names_read_the_syncs_mirror(tmp_path):
    """FolderNames over the Mac's data/names/: an archive key names/<rest> is <folder>/<rest>; keys lists the files
    under a prefix as archive keys, in order; a missing file is None."""
    (tmp_path / "releases").mkdir()
    (tmp_path / "releases" / "2026-12-09.1.json").write_bytes(b"r")
    (tmp_path / "runs" / "x").mkdir(parents=True)
    (tmp_path / "runs" / "x" / "names.jsonl").write_bytes(b"n")
    source = FolderNames(tmp_path)
    assert source.folder == tmp_path
    assert source.keys(RELEASES) == [_key("2026-12-09.1")]
    assert source.keys("names/") == [_key("2026-12-09.1"), "names/runs/x/names.jsonl"]
    assert (source.get("names/runs/x/names.jsonl"), source.get("names/runs/x/answers.jsonl.gz")) == (b"n", None)
    assert FolderNames(tmp_path / "none").keys(RELEASES) == []


def test_the_mirror_is_walked_only_under_the_prefix(tmp_path, monkeypatch):
    """FolderNames lists from the folder the prefix names, not the whole mirror: the runs' folders, tens of megabytes,
    are not walked for the release files' listing; names/ itself walks the mirror."""
    _mirror(tmp_path, "2026-12-09.1")
    walked, real = [], Path.rglob

    def recorded(self, pattern, **options):
        walked.append(self)
        return real(self, pattern, **options)

    monkeypatch.setattr(Path, "rglob", recorded)
    source = FolderNames(tmp_path)
    assert source.keys(RELEASES) == [_key("2026-12-09.1")] and walked == [tmp_path / "releases"]
    assert source.keys("names/") == [_key("2026-12-09.1"), _release("2026-12-09.1").files["names"].key]
    assert walked[1:] == [tmp_path]


def test_archive_names_read_the_archive_store():
    store = MemoryArchive()
    store._put_plain(_key("2026-12-09.1"), b"r", "application/json")
    store._put_plain("raw/x", b"x", "application/octet-stream")
    source = ArchiveNames(store)
    assert source.keys(RELEASES) == [_key("2026-12-09.1")]
    assert (source.get(_key("2026-12-09.1")), source.get(_key("2026-12-08.1"))) == (b"r", None)
