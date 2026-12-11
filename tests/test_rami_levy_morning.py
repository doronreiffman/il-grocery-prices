"""Rami Levy's morning replayed through the real handler, run loop, NCR adapter and check: the store list and the full
files only, in four main runs and one retry (docs/rami-levy-morning.md, sections 3, 4 and 6).

The morning is synthetic, shaped like 7 December 2026's (the design's section 3, "The work"): the portal's one
directory, served in its name order, A to Z, the same at every run, holding 280 `Price` update files (25 MB in all),
130 `Promo` update files (6.5 MB), 173 `PriceFull` (124 MB), 175 `PromoFull` (47 MB) and one store list (39 KB), each
dated 8 December 2026, of 99 stores numbered for this replay, with sizes spread evenly over each kind. The runs are the
schedule's (tests/test_template.py's SCHEDULES), in timetable order, each from 900 s left, then the check of Rami Levy
alone. Time passes only at the portal, at the design's fitted speeds: the login and the listing 30 s, charged on the
listing's request, and each download a price a file plus a price a MB of the size this test gives each name, which its
listing entry carries too, a MB taken as 1,000,000 bytes (November's 0.65 s and 1.0 s a MB; 8 December's 2.7 s and
10 s), Http's half-second pause included. Every count asserted here is what that pace and the 90 s rule give:
expected, not measured.
"""
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from collector import handler
from collector.chains import CHAINS
from collector.check import check_day
from collector.handler import Deps
from collector.http import Http, build_opener
from collector.names import parse_file_name
from collector.run import OUT_OF_TIME, STOPPED_EARLIER
from collector.store import MemoryStore, manifest_key
from test_handler import CFG, SHA, Countdown, Recorder
from test_ncr import (BASE, FILE_PAGE, FIXTURES, LISTING, LOGIN, LOGIN_PAGE, SESSION_ONE, SESSION_TWO, UA, Portal,
                      directory, entry, file_html, login_html, redirect, reply, served)
from test_template import SCHEDULES

DAY = date(2026, 12, 8)
ISRAEL = ZoneInfo("Asia/Jerusalem")
MORNING = sorted((clock, event) for clock, event in SCHEDULES.values()
                 if event.get("chain") == "ramilevy" and event["mode"] in ("main", "retry"))
NOVEMBER, DEC_8 = (0.65, 1.0), (2.7, 10.0)      # seconds a file, seconds a MB (design, section 3)
LOGIN_AND_LISTING = 30.0                         # seconds, charged on the listing's request
THREE_KINDS = ["Stores", "PriceFull", "PromoFull"]

CHAIN_ID = "7290058140886"  # Rami Levy's, as its published names carry it
STORES = range(101, 200)  # 99 stores


def name(kind: str, store: int, stamp: str) -> str:
    """A published name of `kind` for `store`, dated DAY and stamped `stamp` (HHMMSS)."""
    return f"{kind}{CHAIN_ID}-001-{store:03d}-{DAY:%Y%m%d}-{stamp}.gz"


# Each store's full files stamped just after midnight, and for some a second at about 06:00 (design, section 3).
PRICE_FULL = [name("PriceFull", store, "001000") for store in STORES] + [name("PriceFull", store, "060000")
                                                                        for store in STORES[:74]]
PROMO_FULL = [name("PromoFull", store, "001030") for store in STORES] + [name("PromoFull", store, "060030")
                                                                        for store in STORES[:76]]
STORE_LIST = f"Stores{CHAIN_ID}-000-{DAY:%Y%m%d}-050500.xml"
PRICE = [name("Price", store, f"0{hour}0000") for hour in (1, 2, 3) for store in STORES][:280]
PROMO = [name("Promo", store, f"0{hour}0000") for hour in (1, 2) for store in STORES][:130]
MB = ({each: 124 / 173 for each in PRICE_FULL} | {each: 47 / 175 for each in PROMO_FULL} | {STORE_LIST: 0.039}
      | {each: 25 / 280 for each in PRICE} | {each: 6.5 / 130 for each in PROMO})  # the size this test gives each name
NAMES = sorted(MB)
COLLECTED = {*PRICE_FULL, *PROMO_FULL, STORE_LIST}  # the morning's three kinds: 349 names
BLOCKED = sorted(PRICE_FULL)[2]  # the third full price file the portal lists
LIMIT = 5 * (len(NAMES) + 4)  # five runs, each asking for every name once beside its login and listing

# Bodies from the portal's own files (tests/fixtures/ncr/): a full file's gzip for each price or promotion name, the
# store list's XML for the store list, as the portal types them (docs/portals.md, "Rami Levy, through NCR").
PRICE_GZ = (FIXTURES / "PriceFull7290058140886-001-722-20261101-001016.gz").read_bytes()
PROMO_GZ = (FIXTURES / "PromoFull7290058140886-001-731-20261101-001049.gz").read_bytes()
STORES_XML = (FIXTURES / "Stores7290058140886-000-20261031-050500.xml").read_bytes()


def body(each: str):
    """The portal's answer to `each`'s download."""
    kind = parse_file_name(each).kind
    if kind == "Stores":
        return reply(body=STORES_XML, content_type="text/xml")
    return reply(body=PRICE_GZ if kind in ("Price", "PriceFull") else PROMO_GZ, content_type="application/x-gzip")


class PacedPortal(Portal):
    """The portal at a pace: each request takes `cost(method, url)` seconds off the shared Countdown before it is
    answered."""

    def __init__(self, routes, countdown: Countdown, cost: Callable[[str, str], float], limit: int):
        super().__init__(routes, limit=limit)
        self.countdown, self.cost = countdown, cost

    def https_open(self, req):
        self.countdown.left -= self.cost(req.get_method(), req.full_url)
        return super().https_open(req)

    http_open = https_open


def paced(per_file: float, per_mb: float) -> Callable[[str, str], float]:
    """A request's seconds: the listing's 30 s, a download's `per_file + per_mb × MB`, nothing for the rest."""
    def cost(method: str, url: str) -> float:
        if (method, url) == ("POST", LISTING):
            return LOGIN_AND_LISTING
        if method == "GET" and url.startswith(f"{BASE}/file/d/"):
            return per_file + per_mb * MB[url.removeprefix(f"{BASE}/file/d/")]
        return 0.0
    return cost


@dataclass
class Morning:
    store: MemoryStore
    runs: list[dict]          # handler.run's summaries, in timetable order
    requests: list[int]       # the portal's request count after each run
    alerts: list              # check_day's alerts
    record: dict              # check_day's record


def morning(per_file: float, per_mb: float, blocked: str | None = None) -> Morning:
    """Rami Levy's morning runs at `per_file` and `per_mb`, each through a fresh Http on the one portal, then the
    check; `blocked`'s download answers 403."""
    countdown = Countdown()
    listing = [dict(entry(each), size=round(MB[each] * 1_000_000)) for each in sorted(NAMES)]  # each one's bytes
    routes = {("GET", LOGIN_PAGE): served(login_html(), SESSION_ONE),
              ("POST", LOGIN): redirect("/file", SESSION_TWO),
              ("GET", FILE_PAGE): served(file_html(page_size=10000)),
              ("POST", LISTING): directory(listing)}
    routes |= {("GET", f"{BASE}/file/d/{each}"): body(each) for each in NAMES}
    if blocked is not None:
        routes[("GET", f"{BASE}/file/d/{blocked}")] = reply(status=403)
    portal = PacedPortal(routes, countdown, paced(per_file, per_mb), LIMIT)
    store = MemoryStore()
    events = []
    deps = Deps(store=store, http_for=lambda slug: Http(UA, opener=build_opener(portal), sleep=lambda s: None),
                publish=Recorder("publish", events), ping=Recorder("ping", events), time_left=countdown, code_sha=SHA)
    runs, requests = [], []
    for clock, event in MORNING:
        countdown.left = 900.0
        runs.append(handler.run(CFG, event, deps, datetime.combine(DAY, time.fromisoformat(clock), ISRAEL)))
        requests.append(len(portal.requests))
    alerts, record = check_day(store, ["ramilevy"], DAY, kinds={"ramilevy": CHAINS["ramilevy"].kinds})
    return Morning(store, runs, requests, alerts, record)


def manifests(store: MemoryStore) -> list[dict]:
    """Rami Levy's manifests of the day."""
    return [json.loads(record)
            for record in store.read_records(manifest_key(DAY, "ramilevy", "").removesuffix(".json"))]


def test_the_replay_runs_the_schedules_rami_levy_morning():
    assert [(clock, event["mode"]) for clock, event in MORNING] == [
        ("06:33", "main"), ("07:33", "main"), ("08:48", "main"), ("09:33", "retry"), ("10:33", "main")]


def test_a_morning_as_slow_as_8_december_is_collected_whole_and_sends_nothing():
    m = morning(*DEC_8)
    assert m.runs[0]["error"] == OUT_OF_TIME  # a slow morning: the 06:33 run stopped on time
    assert m.store.stored_names("ramilevy", DAY) == COLLECTED  # every full file and the store list, no update file
    day = manifests(m.store)
    assert not [each for manifest in day for each in manifest["listed"]
                if parse_file_name(each).kind in ("Price", "Promo")]
    assert [manifest["kinds"] for manifest in day] == [THREE_KINDS] * 5
    assert m.alerts == []
    s = m.record["chains"]["ramilevy"]
    assert (s["manifests"], s["failed"], s["missing"], s["short_of_time"]) == (5, None, [], [])


def test_a_morning_1_3_times_as_slow_is_made_good_by_the_1033_run():
    # 1.3 x: the 7 December shape's 2,652 s (design, section 3) becomes about 3,448 s: more than four runs' 3,120 s,
    # less than five runs' 3,900 s
    m = morning(DEC_8[0] * 1.3, DEC_8[1] * 1.3)
    assert m.runs[3]["error"] == OUT_OF_TIME and m.runs[4]["error"] is None
    assert m.store.stored_names("ramilevy", DAY) == COLLECTED  # made good: every full file and the store list
    assert m.alerts == [] and m.record["chains"]["ramilevy"]["short_of_time"] == [
        f"{m.runs[3]['run_id']} (Stores, PriceFull, PromoFull)"]


def test_a_morning_twice_as_slow_raises_one_alert_naming_the_retrys_time_stop():
    m = morning(DEC_8[0] * 2, DEC_8[1] * 2)
    assert [alert.kind for alert in m.alerts] == ["failed"]
    assert (f"retry run {m.runs[3]['run_id']} (Stores, PriceFull, PromoFull) ended with: stopped: under 90 s left"
            in m.alerts[0].text)


def test_a_morning_three_times_as_slow_reaches_no_promofull_and_says_so():
    # 3 x: a full price file takes 8.1 s and 30 s a MB, about 29.6 s, so each run's 870 s after its login and listing
    # take 27 before under 90 s are left, five runs 135 of the 173, and no run reaches a PromoFull (ruling R35)
    m = morning(DEC_8[0] * 3, DEC_8[1] * 3)
    assert m.store.stored_names("ramilevy", DAY) == set(sorted(PRICE_FULL)[:135])  # the first 135 the portal lists
    assert not [each for manifest in manifests(m.store) for each in manifest["listed"]
                if parse_file_name(each).kind == "PromoFull"]
    assert [(alert.chain, alert.kind, alert.text) for alert in m.alerts] == [(
        "ramilevy", "failed", f"ramilevy: the day's runs fell short: retry run {m.runs[3]['run_id']} (Stores, "
                              "PriceFull, PromoFull) ended with: stopped: under 90 s left; no run listed a PromoFull "
                              "for the day.")]


def test_a_normal_morning_is_collected_by_the_0633_run_and_sends_nothing():
    m = morning(*NOVEMBER)
    assert m.runs[0]["error"] is None and m.runs[0]["stored"] == len(COLLECTED)
    assert [run["stored"] for run in m.runs[1:]] == [0, 0, 0, 0]
    assert m.alerts == [] and m.record["chains"]["ramilevy"]["manifests"] == 5


def test_a_block_in_the_first_run_ends_the_mornings_requests():
    m = morning(*DEC_8, blocked=BLOCKED)
    # the 06:33 run stops at the 403: four requests through the listing (the login page, the login, the file page and
    # the listing) and three downloads, the refused one the third, so two files stored
    assert (m.requests[0], m.runs[0]["stored"]) == (7, 2)
    assert m.requests[1:] == [m.requests[0]] * 4  # no request after the 06:33 run
    assert [run["blocked"] for run in m.runs[1:]] == [STOPPED_EARLIER] * 4
    assert [(alert.chain, alert.kind) for alert in m.alerts] == [("ramilevy", "missing"), ("ramilevy", "stopped")]
