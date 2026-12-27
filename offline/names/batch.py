"""The batch (docs/product-names.md sections 2, 3, 9 and 10; docs/product-names-plan.md Task 13 and its call 32): each
product's reading asked of a model through the Message Batches API, one product a request, under a ceiling on
spending, every answer checked before it counts. A paid step, run by hand on the owner's go.

A request (`request`) holds one product: the barcode as its custom_id, never in the input; the model; max_tokens
MAX_TOKENS; the shared instructions (`names.prompt.SYSTEM`) as one text block cached for an hour; one user turn, the
product's input (`names.prompt.user_turn`); and output_config, effort EFFORT and the answer's JSON schema. Nothing else:
no thinking field (Opus 5.5 always thinks adaptively and refuses "disabled") and no sampling parameter.

The question (`Question`) is all that a role changes in a run: the request's instructions, schema, effort, max_tokens
and user turn, their fingerprints and the frozen ones, how an answer becomes a line of readings.jsonl, the output the
estimate assumes and what more the record holds. NAMING, the default and what this docstring describes, is what the
roles that read names ask; `names.check` holds a check's. Everything else here is one path for both: the refusals, the
reserve, the slices, the stops, the one try at a creation, the lock, the files and --collect. A run given another
role's question is refused, and so is a run taken on with one.

The products. `choose` takes a kind: "tuning" and "held-out", the frozen test's halves; "sample", the 800 test
products and SAMPLE_MORE more of the snapshot's by SAMPLE_SEED's order (`names.searches.ordered`); "all", every
product in the snapshot; "pending", those with no reading of the run's own role in the last readings, those of the
released runs (`names.release.last_readings`), or whose input fingerprint in the latest there differs from the one the
snapshot gives now. Each kind is in barcode order. A product the snapshot lacks, or whose input holds no name (every
name removed), is skipped and counted by reason, never sent.

The refusals before anything is sent (`refuse`): a checkout with uncommitted changes, since the record names the commit
that reproduces the run; no --max-usd for a run that sends; a run of role "shown" or "check" with any model but Opus,
or of role "brands" with any but Sonnet (ROLE_MODEL, the owner, 16 and 21 December 2026), so a slip in typing --model
cannot make a release's names come from another model; a run of role "shown", "brands" or "check" whose prompt or
schema fingerprint is not the frozen one (`names.prompt.FROZEN_PROMPT_SHA256` and FROZEN_SCHEMA_SHA256, a check's its
own), --read-all or not, since a changed prompt means a new full run and a fresh read of 200 names
(docs/product-names.md, section 8); and a run of role "shown" or "brands" whose prompt, schema or model fingerprint
differs from a reading of the same role in the last readings, or that has no such reading, unless --read-all: so no
release mixes two prompts' readings. A check is of one run's names, so it is compared with no last readings. A
"compare" run takes any model, is never compared with the last readings (call 32), nor held to the freeze, so tuning
and comparison runs stay free to try a changed prompt. A dry run is refused as the run would be, but needs no
--max-usd.
A run taken on with --collect sends the requests its start wrote, under its record's role and model, and takes no
--model or --role, so the model's tie is checked only when a run starts.

The workspace. Before each slice, the part every request shares is counted with the free counting endpoint, as the
trial counted it (`_shared`), and its answer's anthropic-workspace-id header names the workspace that pays
(docs/product-names.md, section 9); with no such header the run stops and the slice is not sent.

The ceiling. Before each slice, the input of the next products is counted with the free counting endpoint, and
`next_slice` takes the most of them, in order, whose reserve fits what is left of --max-usd: a product's reserve is
its question's full max_tokens at the output price and its counted input, plus INPUT_MARGIN, at the one-hour
cache-write price (`reserve`), since counting is an estimate and max_tokens is the only bound on a request's cost. The
slice is sent; the next is sent only after this one's results and usage are recorded and its dollars subtracted. When
the next product's reserve passes what is left, the run stops. After a slice that read under MIN_CACHE_SHARE of its
input from the cache (or counted no input at all), the run stops; a run whose last slice is sent ends whatever its
share. The share is kept in the record at the slice's collection, so a run taken on after it stops as the run would
have. A slice holds at most --slice products (SLICE_CAP). The counts, a slice's and a dry run's, are asked COUNTING at
a time (`_counts`) and kept in the products' order; an error in any stops the run, with nothing more sent.

A stopped run gone on with (the owner, 27 December 2026: what it paid for is not lost). `waiting` takes a stopped run
only with a new --max-usd, a ceiling on all the run spends, what it has spent included, so one not above that is
refused. The run then goes on as a waiting one does, and sends the products left and no other. The cache share it
stopped for is behind it, and its next slice is judged anew. Its record keeps the ceiling in force as max_usd and each
stop gone on from in "stops" (how it ended, the ceiling then, the dollars spent then and the cache share), a field no
other run's record has. Nothing is saved until the next slice is being created or the run stops again, so a run whose
going on fails before that (no key, no connection) is stopped as it was.

The wait. A batch is polled every POLL_SECONDS, at most WAIT_MINUTES. A batch not ended by then leaves the run
"waiting" with its files on disk, and the command exits. The record says "running" while a slice is created, from the
save just before the creation (after the slice's counts) to the save right after it, so a run stopped while it creates
a batch is not taken on: a creation whose answer was lost may have made a batch no file holds, and taking the run on
would send those products again. It says "running" too from the start until the first slice is created: until then a
run has spent nothing, and the command run again does the same. At every other moment until the run ends it says
"waiting", so a run whose process has ended while its batch is out or while it counts the next slice (at the limit,
on a Ctrl-C, a lost connection or an API error) can be taken on. `waiting` reads a waiting run, refusing a dirty
checkout, a checkout at another commit than the record's, a run that is not waiting, or one whose two files name
different batches (record.json newer than batches.json: renames stored out of order, or a hand edit), which
`--collect` would take for a slice never sent and send again; `collect` then waits for its batch, records it, and sends
the run's remaining slices under what is left of its own --max-usd, as the run would have.

One process at a time. `run` takes an exclusive flock on the run folder's lock file right after it makes the folder,
and `waiting` before it reads the record (`_lock`); each holds it until the run or the collect ends, and the system
lets it go when the process ends, however it ends. A lock already held is refused (Refused): a `--collect` started
beside the run's own process, which a Mac gone to sleep only pauses, or beside another `--collect`, would count and
send the same slice and pay for it twice. It also keeps two writers off one temporary file (`write_whole`).

The answers. `outcome` reads a result as the SDK gives it: an answer only when the request succeeded and stopped at
end_turn, from its one text block, as JSON; otherwise "refused" (stop reason refusal), "cut off" (any other stop reason,
max_tokens among them), "not JSON" (no text block, more than one, or text that is no JSON), "errored", "expired" or
"canceled". An answer that passes `shopper.readings`' `from_answer` has its Hebrew names judged one by one against the
published names sent (`hebrew_names`): each that breaks a rule of its own is left out and counted by rule, and the rest
of the reading kept (the owner, 15 December 2026, after the first tuning pass). The reading with the names left gives a
reading only when it passes `text_problems`, `input_problems` and `he_problems` against the input sent; a failing one is
dropped whole and each rule it breaks is counted, its left-out names counted all the same, and the answers that lost a
name are counted, each once, those kept apart from those dropped. `cost` prices an answer's four token counts at PRICES.

The run folder, `names/runs/<Israel day>/<run id>/` under --data (`run_folder`): requests.jsonl, every request of the
run, written before the first is sent; batches.json, each batch sent, its products, the workspace the counting endpoint
named before it was sent and the one its creation's answer named (a cross-check, None when that answer names none), the
API version, whether it is collected and its dollars, as the record has them; answers.jsonl.gz, every raw result,
gzipped with mtime 0, a gzip member a slice; readings.jsonl, one reading a line, `{"barcode", "role", "answer",
"fingerprints": {"input", "prompt", "schema", "model"}}`, the answer as the model wrote it but its "he", the names left
(`read_readings` reads it back, for the last readings); and record.json, rewritten after each step: the commit, the
role, the model, the arguments and the seeds, the SHA-256s of offline/requirements.txt, of the snapshot (as
`write_snapshot` writes it), of the prompt and of the schema; every removal in the snapshot with its reason; the
products, those skipped by reason, those sent; the batch ids; the SDK's version and the anthropic-version header it
sent; --max-usd and the dollars spent; each answer's barcode, model, four token counts, dollars, workspace (its batch's,
as the counting endpoint named it) and outcome; the outcomes counted; the answers dropped and the rules they broke; the
Hebrew names left out by rule, and the answers that lost one or more, those kept (he_left_out_kept) apart from those
then dropped whole (he_left_out_dropped); the share of the last collected slice's input read from the cache; and how the
run ended. And lock, an empty file whose flock the process working on the run holds.

The files on disk. Every file but requests.jsonl (written once, before the first record.json) is written whole
(`names.inputs.write_whole`): a process stopped mid-write leaves the file as it was. record.json, written after
batches.json at every save, is the one source of what was spent and of which batches are collected (those whose answers
it holds); batches.json's collected and dollars only mirror it, and batches.json is the source of which batches exist
and which products each holds, which `--collect` reads to send no product twice. So a run stopped between the two
files has a record that has not counted its last batch, and `--collect` collects that batch again and sizes the next
slices from what the record says was spent, never from a figure short by that batch. A batch's answers and readings
are written before that save, each file taking them only when it holds no line of the batch's products yet
(`_add_once`; a product is in one batch of a run), so a batch collected again after a stop adds no line twice. A run
with nothing to send, a check with no name in doubt (q90), ends "sent" with both files holding no line (`_fill`), so
what reads a whole run reads it too.

The dry run counts every product's input (free) and sends nothing, writes nothing, and gives three figures
(`figures`): the estimate at the trial's cache pattern (TRIAL_READ of input read from the cache, TRIAL_WRITE written,
the rest at the input price, and the trial's output a product), the figure with no cache hit (each request writes the
shared part to the one-hour cache and pays the input price for the rest, as docs/product-names.md section 10 and the
trial's estimate price it), and the reserve, the upper bound; and the workspace the counting endpoint's answer names,
the one that would pay, or None, so the owner sees it before a run that sends.

The key (`client`) comes from the Mac's login keychain (`keychain`, service KEY_SERVICE), and every ANTHROPIC_
variable is cleared from the process's environment first, so no variable can point the client at another key, URL,
profile or header. The client retries a failed call, except a batch's creation, which is sent once: a retried
creation whose first answer was lost could make a second paid batch that no file holds and --max-usd never counts.
"""
import fcntl
import getpass
import gzip
import hashlib
import json
import os
import subprocess
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import IO
from zoneinfo import ZoneInfo

import anthropic

from collector.run import new_run_id
from names.inputs import Snapshot, given, write_snapshot, write_whole
from names.prompt import (EFFORT, FROZEN_PROMPT_SHA256, FROZEN_SCHEMA_SHA256, MAX_TOKENS, SCHEMA, SYSTEM, fingerprints,
                          given_of, input_fingerprint, user_turn)
from names.searches import HELD_OUT, TUNING, ordered
from shopper.readings import ReadingInput, from_answer, he_problems, hebrew_names, input_problems, text_problems

MODELS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
PRICES_READ = "2026-11-23"


@dataclass(frozen=True)
class Price:
    """A model's batch prices, dollars a million tokens: input, output, a cache read and a one-hour cache write."""
    input: Decimal
    output: Decimal
    cache_read: Decimal
    cache_write: Decimal


# Batch prices under default routing, half the standard ones (docs/product-names.md, section 10); Haiku's for prompts
# up to 100,000 tokens.
PRICES: dict[str, Price] = {
    MODELS["opus"]: Price(Decimal("2"), Decimal("10"), Decimal("0.10"), Decimal("4")),
    MODELS["sonnet"]: Price(Decimal("1"), Decimal("5"), Decimal("0.05"), Decimal("2")),
    MODELS["haiku"]: Price(Decimal("0.05"), Decimal("0.25"), Decimal("0.005"), Decimal("0.10")),
}
MILLION = 1_000_000
CACHE_TTL = "1h"                # MAX_TOKENS and EFFORT, which shape the answer, are names.prompt's
INPUT_MARGIN, MIN_CACHE_SHARE = Decimal("1.05"), Decimal("0.5")
KEY_SERVICE = "il-grocery-anthropic"
WAIT_MINUTES, POLL_SECONDS, SLICE_CAP = 120, 60, 5000
POLLS = WAIT_MINUTES * 60 // POLL_SECONDS
COUNTING = 8                    # the free token counts asked at a time
ROLES = ("shown", "brands", "compare")    # call 32: the reader shown, the second brand reader, every other run
COMPARE = "compare"
CHECK = "check"                 # a check of a shown run's names (`names.check`): its lines are no readings
# The one model, by its MODELS name, each released role and the check take.
ROLE_MODEL = {"shown": "opus", "brands": "sonnet", "check": "opus"}
KINDS = ("tuning", "held-out", "sample", "all", "pending")
SAMPLE_SEED, SAMPLE_MORE = "q50-sample", 2200
# The trial's pattern (docs/product-names.md, section 10): the share of input read from the cache and written to it,
# and each model's mean output tokens a product.
TRIAL_READ, TRIAL_WRITE = Decimal("0.94"), Decimal("0.02")
TRIAL_OUTPUT = {MODELS["opus"]: 82, MODELS["sonnet"]: 84, MODELS["haiku"]: 312}
OUTCOMES = ("succeeded", "refused", "cut off", "not JSON", "errored", "expired", "canceled")
TOKENS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
NOT_IN_SNAPSHOT, NO_NAME = "not in the snapshot", "no name left"
WAITING, RUNNING, STOPPED = "waiting", "running", "stopped: "     # how a run stands; a stop's reason follows it
SHARED_TURN = "{}"              # the shared part's product, as the trial counted it: an empty JSON object
WORKSPACE_HEADER = "anthropic-workspace-id"
READING_KEYS = {"barcode", "role", "answer", "fingerprints"}
FINGERPRINT_KEYS = {"input", "prompt", "schema", "model"}
REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"
RUNS = Path("names") / "runs"
REQUESTS, BATCHES, ANSWERS, READINGS, RECORD = ("requests.jsonl", "batches.json", "answers.jsonl.gz",
                                                 "readings.jsonl", "record.json")
LOCK = "lock"
ISRAEL = ZoneInfo("Asia/Jerusalem")
DIRTY = ("the checkout has uncommitted changes: a run's record names the commit that reproduces it, so commit them "
         "first; nothing was sent")


class Refused(Exception):
    """A run refused before anything was sent."""


class BadReadings(Exception):
    """A readings file with a line that is no reading."""


@dataclass(frozen=True)
class LastReading:
    """A reading of an earlier run, as its readings file holds it: the barcode, the role and the four fingerprints."""
    barcode: str
    role: str
    fingerprints: Mapping[str, str]


@dataclass(frozen=True)
class Figures:
    """The dry run's: the products to read, their input tokens counted, and the three figures in dollars (the module's
    docstring)."""
    products: int
    tokens: int
    estimate: Decimal
    no_cache: Decimal
    reserve: Decimal


@dataclass(frozen=True)
class RunRecord:
    """How a run ended ("sent", "waiting", "stopped: <why>" or "dry run"), its folder (None for a dry run), its
    record as record.json holds it (a dry run's: the products, those skipped and the workspace), and a dry run's
    figures."""
    folder: Path | None
    ended: str
    record: Mapping
    figures: Figures | None = None


@dataclass(frozen=True)
class Question:
    """What a run's role asks of the model, and how its answers are kept (the module's docstring). The roles that ask
    it; the instructions, the answer's schema, the effort and max_tokens; a product's user turn, from its barcode and
    its input, None where a run is only taken on; the prompt's, the schema's and the model's fingerprints, for a model;
    the first two as frozen, and the module that pins them; the readings file's line for an answer, as `_reading` gives
    it; the output tokens a product the estimate assumes, by model; and what its record holds beside every run's."""
    roles: tuple[str, ...]
    system: str
    schema: Mapping
    effort: str
    max_tokens: int
    turn: Callable[[str, ReadingInput], str] | None
    fingerprints: Callable[[str], dict[str, str]]
    frozen: Mapping[str, str]
    pinned: str
    line: Callable[[str, object, dict, str, Mapping[str, str], dict], str | None]
    output: Mapping[str, int]
    facts: Mapping = field(default_factory=dict)


@dataclass
class Waiting:
    """A run waiting for its batch, or a stopped one to go on with: its folder, its record, its batches, its requests
    by barcode, and its lock, held (`_lock`) until `collect` ends."""
    folder: Path
    record: dict
    batches: list[dict]
    requests: dict[str, dict]
    lock: IO[str]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _reading(barcode: str, answer, sent: dict, role: str, marks: Mapping[str, str], record: dict) -> str | None:
    """The readings file's line for an answer, its Hebrew names that break a rule of their own left out first and
    counted (the module's docstring), when it then passes every check against the input sent; None for one that fails,
    dropped whole and each rule it breaks counted."""
    given_input = given_of(sent["params"]["messages"][0]["content"])
    reading = from_answer(barcode, answer)
    if isinstance(reading, str):
        problems = [reading]
    else:
        names = hebrew_names(reading, given_input.names)
        reading = replace(reading, he=names.kept)
        problems = [*text_problems(reading), *input_problems(reading, given_input),
                    *he_problems(reading, given_input.names)]
        for _, rule in names.left_out:
            record["he_left_out"][rule] = record["he_left_out"].get(rule, 0) + 1
        if names.left_out:
            record["he_left_out_dropped" if problems else "he_left_out_kept"] += 1
    if problems:
        record["dropped_answers"] += 1
        for problem in problems:
            record["dropped"][problem] = record["dropped"].get(problem, 0) + 1
        return None
    answer = {**answer, "he": list(reading.he)}         # the names left; answers.jsonl.gz keeps the model's
    line = {"barcode": barcode, "role": role, "answer": answer,
            "fingerprints": {"input": input_fingerprint(given_input), **marks}}
    return json.dumps(line, ensure_ascii=False) + "\n"


# What a run of ROLES asks, each the same: a product's names.
NAMING = Question(roles=ROLES, system=SYSTEM, schema=SCHEMA, effort=EFFORT, max_tokens=MAX_TOKENS,
                  turn=lambda barcode, given_input: user_turn(given_input), fingerprints=fingerprints,
                  frozen={"prompt": FROZEN_PROMPT_SHA256, "schema": FROZEN_SCHEMA_SHA256}, pinned="names.prompt",
                  line=_reading, output=TRIAL_OUTPUT)


def request(barcode: str, given_input: ReadingInput, model: str, question: Question = NAMING) -> dict:
    """The request for one product (the module's docstring)."""
    return {"custom_id": barcode, "params": {
        "model": model,
        "max_tokens": question.max_tokens,
        "system": [{"type": "text", "text": question.system,
                    "cache_control": {"type": "ephemeral", "ttl": CACHE_TTL}}],
        "messages": [{"role": "user", "content": question.turn(barcode, given_input)}],
        "output_config": {"effort": question.effort, "format": {"type": "json_schema", "schema": question.schema}},
    }}


def reserve(counted: int, model: str, question: Question = NAMING) -> Decimal:
    """What one request can cost at most: the question's max_tokens at the output price, and its counted input with
    INPUT_MARGIN at the one-hour cache-write price."""
    price = PRICES[model]
    return (question.max_tokens * price.output + counted * INPUT_MARGIN * price.cache_write) / MILLION


def next_slice(pending: Sequence[str], counted: Mapping[str, int], left: Decimal, model: str, cap: int = SLICE_CAP,
               question: Question = NAMING) -> list[str]:
    """The most of `pending`, in order and at most `cap`, whose reserves together fit `left`."""
    chosen, total = [], Decimal(0)
    for barcode in pending[:cap]:
        total += reserve(counted[barcode], model, question)
        if total > left:
            break
        chosen.append(barcode)
    return chosen


def cost(usage: Mapping[str, int], model: str) -> Decimal:
    """An answer's dollars: its four token counts at the model's batch prices."""
    price = PRICES[model]
    return (usage["input_tokens"] * price.input + usage["output_tokens"] * price.output
            + usage["cache_read_input_tokens"] * price.cache_read
            + usage["cache_creation_input_tokens"] * price.cache_write) / MILLION


def _tokens(usage) -> dict[str, int]:
    """The four token counts of an SDK usage, or of none (0 each)."""
    return {name: getattr(usage, name, None) or 0 for name in TOKENS}


def outcome(result) -> tuple[object | None, str]:
    """A batch result's answer, and its outcome (the module's docstring). `result` is the SDK's
    MessageBatchIndividualResponse."""
    kind = result.result.type
    if kind != "succeeded":
        return None, kind
    message = result.result.message
    if message.stop_reason != "end_turn":
        return None, "refused" if message.stop_reason == "refusal" else "cut off"
    texts = [block.text for block in message.content if block.type == "text"]
    if len(texts) != 1:
        return None, "not JSON"
    try:
        return json.loads(texts[0]), "succeeded"
    except ValueError:
        return None, "not JSON"


def keychain(run=subprocess.run, user=getpass.getuser) -> str:
    """The API key in the login keychain under KEY_SERVICE and the user's account; Refused when there is none."""
    account = user()
    done = run(["security", "find-generic-password", "-s", KEY_SERVICE, "-a", account, "-w"], capture_output=True,
               text=True, timeout=120)
    key = done.stdout.strip()
    if done.returncode != 0 or not key:
        raise Refused(f"no key in the login keychain (service {KEY_SERVICE}, account {account}; security exited "
                      f"{done.returncode}); nothing was sent")
    return key


def client(key: Callable[[], str] = keychain) -> anthropic.Anthropic:
    """The SDK's client with the keychain's key, every ANTHROPIC_ variable cleared from the environment first."""
    for name in [name for name in os.environ if name.startswith("ANTHROPIC_")]:
        del os.environ[name]
    return anthropic.Anthropic(api_key=key(), max_retries=4)


def choose(kind: str, snapshot: Snapshot, halves: Mapping[str, str] | None = None,
           last: Sequence[LastReading] = (), role: str = COMPARE) -> list[str]:
    """The products of `kind` (the module's docstring); `halves` is the freeze's, each test product's half."""
    if kind in ("tuning", "held-out"):
        half = TUNING if kind == "tuning" else HELD_OUT
        return sorted(code for code, found in halves.items() if found == half)
    if kind == "sample":
        rest = [code for code in snapshot.seen if code not in halves]
        return sorted([*halves, *ordered(rest, SAMPLE_SEED)[:SAMPLE_MORE]])
    if kind == "all":
        return sorted(snapshot.seen)
    if kind != "pending":
        raise ValueError(f"{kind!r}: the kinds are {', '.join(KINDS)}")
    read = {line.barcode: line.fingerprints["input"] for line in last if line.role == role}
    return [code for code in sorted(snapshot.seen) if read.get(code) != input_fingerprint(given(snapshot, code))]


def read_readings(body: bytes, roles: Sequence[str] = ROLES) -> list[LastReading]:
    """A readings file's lines of `roles`, as `run` writes them, the readings' alone when not given; BadReadings names
    the first line that is none."""
    found = []
    for number, line in enumerate(body.decode("utf-8").split("\n"), start=1):
        if not line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        marks = entry.get("fingerprints") if isinstance(entry, dict) else None
        if (not isinstance(entry, dict) or set(entry) != READING_KEYS or not isinstance(entry["barcode"], str)
                or entry["role"] not in roles or not isinstance(marks, dict) or set(marks) != FINGERPRINT_KEYS
                or not all(isinstance(value, str) for value in marks.values())):
            raise BadReadings(f"line {number}: not a reading of a barcode, a role, an answer and four fingerprints")
        found.append(LastReading(entry["barcode"], entry["role"], marks))
    return found


def _mixed(role: str, model: str, last: Sequence[LastReading]) -> str | None:
    """Why a run of `role` would mix two prompts' readings with the last readings of its role, or None."""
    mine = fingerprints(model)
    theirs = [line.fingerprints for line in last if line.role == role]
    if not theirs:
        return (f"no last readings of role {role} (no release under --data: sync first, scripts/sync.sh, unless this "
                "is the first run, which reads every product)")
    differ = [name for name in ("prompt", "schema", "model") if any(marks[name] != mine[name] for marks in theirs)]
    if differ:
        return f"the {', '.join(differ)} fingerprint differs from the last readings' of role {role}"
    return None


def _off_the_freeze(model: str, question: Question) -> str | None:
    """Each of the question's prompt and schema fingerprints that is not the frozen one, with both values, or None."""
    mine = question.fingerprints(model)
    differ = [f"the {name} fingerprint is {mine[name]}, the frozen one {frozen}"
              for name, frozen in question.frozen.items() if mine[name] != frozen]
    return "; ".join(differ) or None


def _asks(role: str, question: Question) -> None:
    """Refused for a role that asks another question: every answer would be paid for and then dropped."""
    if role not in question.roles:
        raise Refused(f"a {role} run does not ask this question (the {', '.join(question.roles)} run's); nothing was "
                      "sent")


def refuse(*, clean: bool, max_usd: Decimal | None, dry_run: bool, role: str, model: str,
           last: Sequence[LastReading], read_all: bool, question: Question = NAMING) -> None:
    """Refused for a run that must not send (the module's docstring); nothing when it may."""
    _asks(role, question)
    if not clean:
        raise Refused(DIRTY)
    if max_usd is None and not dry_run:
        raise Refused("no --max-usd: a run that sends is capped by it; nothing was sent")
    if role in ROLE_MODEL and model != MODELS[ROLE_MODEL[role]]:
        takes = ROLE_MODEL[role]
        raise Refused(f"a {role} run takes only --model {takes} ({MODELS[takes]}), not {model}; nothing was sent")
    if role != COMPARE:
        off = _off_the_freeze(model, question)
        if off:
            raise Refused(f"a {role} run: {off}: the prompt is frozen, and a changed prompt means a new full run "
                          f"and a fresh read of 200 names, with its fingerprints pinned anew in {question.pinned}; "
                          "nothing was sent")
    if role not in (COMPARE, CHECK) and not read_all:
        mixed = _mixed(role, model, last)
        if mixed:
            raise Refused(f"a {role} run: {mixed}; give --read-all to read every product again, so no release mixes "
                          "two prompts' readings; nothing was sent")


def run_folder(data: Path, made: datetime) -> Path:
    """A new run's folder under --data: names/runs/<the Israel day it was made>/<its id>."""
    if made.tzinfo is None or made.utcoffset() is None:
        raise ValueError("the run's time must carry a time zone")
    return data / RUNS / made.astimezone(ISRAEL).date().isoformat() / new_run_id(made, "batch")


def figures(counted: Sequence[int], model: str, shared: int, question: Question = NAMING) -> Figures:
    """The dry run's three figures for products of these counted inputs, `shared` the tokens of the part every
    request shares (the module's docstring)."""
    price = PRICES[model]
    output = question.output[model] * price.output
    per_token = (TRIAL_READ * price.cache_read + TRIAL_WRITE * price.cache_write
                 + (1 - TRIAL_READ - TRIAL_WRITE) * price.input)
    written = shared * price.cache_write
    return Figures(products=len(counted), tokens=sum(counted),
                   estimate=sum((n * per_token + output for n in counted), Decimal(0)) / MILLION,
                   no_cache=sum((written + (n - shared) * price.input + output for n in counted), Decimal(0)) / MILLION,
                   reserve=sum((reserve(n, model, question) for n in counted), Decimal(0)))


def _inputs(products: Sequence[str], snapshot: Snapshot) -> tuple[dict[str, ReadingInput], dict[str, int]]:
    """Each product's input, in order, and the products skipped by reason (the module's docstring)."""
    inputs, skipped = {}, dict.fromkeys((NOT_IN_SNAPSHOT, NO_NAME), 0)
    for code in products:
        if code not in snapshot.seen:
            skipped[NOT_IN_SNAPSHOT] += 1
            continue
        found = given(snapshot, code)
        if not found.names:
            skipped[NO_NAME] += 1
            continue
        inputs[code] = found
    return inputs, skipped


def _counting(made: dict) -> dict:
    """A request's params as the counting endpoint takes them: all but max_tokens."""
    return {key: value for key, value in made["params"].items() if key != "max_tokens"}


def _counts(client, asked: Iterable[dict]) -> list[int]:
    """Each request's input tokens, in the requests' order, from the free counting endpoint, COUNTING asked at a time;
    an error in any is raised, those not asked by then left unasked."""
    with ThreadPoolExecutor(COUNTING) as pool:
        return list(pool.map(lambda made: client.messages.count_tokens(**_counting(made)).input_tokens, asked))


def _shared(client, model: str, question: Question) -> tuple[int, str | None]:
    """The input tokens every request shares (the question's instructions, its schema and an empty product, as the
    trial counted them), and the workspace the counting endpoint's answer names in its WORKSPACE_HEADER, or None."""
    made = request("", ReadingInput((), ()), model, replace(question, turn=lambda *_: SHARED_TURN))
    raw = client.messages.with_raw_response.count_tokens(**_counting(made))
    return raw.parse().input_tokens, raw.headers.get(WORKSPACE_HEADER)


def _json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _lock(folder: Path) -> IO[str]:
    """The run folder's lock file, opened and flocked, held while it stays open; Refused when another process holds
    it (the module's docstring)."""
    held = (folder / LOCK).open("a", encoding="utf-8")
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        held.close()
        raise Refused(f"{folder}: another process is working on this run (it holds {LOCK}): the run's own, still "
                      "polling or counting, or another --collect; nothing was sent") from None
    return held


def _save(folder: Path, record: dict, batches: list[dict]) -> None:
    """batches.json, then record.json, each written whole: record.json holds what was spent and which batches are
    collected, batches.json which batches exist and which products each holds (the module's docstring)."""
    write_whole(folder / BATCHES, _json(batches))
    write_whole(folder / RECORD, _json(record))


def _end(folder: Path, record: dict, batches: list[dict], ended: str) -> RunRecord:
    record["ended"] = ended
    _save(folder, record, batches)
    return RunRecord(folder, ended, record)


def _fill(folder: Path) -> None:
    """The answers and the readings file of a run that sent nothing, each holding no line (the module's docstring)."""
    for name, empty in ((ANSWERS, gzip.compress(b"", mtime=0)), (READINGS, b"")):
        if not (folder / name).exists():
            write_whole(folder / name, empty)


def _send(client, chosen: Sequence[str], requests: Mapping[str, dict], record: dict, workspace: str) -> dict:
    """A slice sent as one batch, its creation tried once (the module's docstring); its entry for batches.json, with
    the workspace the counting endpoint named before it and the one its creation's answer names, a cross-check."""
    once = client.with_options(max_retries=0)
    raw = once.messages.batches.with_raw_response.create(requests=[requests[code] for code in chosen])
    batch = raw.parse()
    version = raw.http_request.headers.get("anthropic-version")
    record["batches"].append(batch.id)
    record["sent"] += len(chosen)
    record["sdk"]["anthropic_version"] = record["sdk"]["anthropic_version"] or version
    return {"id": batch.id, "products": list(chosen), "workspace": workspace,
            "creation_workspace": raw.headers.get(WORKSPACE_HEADER), "anthropic_version": version,
            "collected": False, "usd": None}


def _ended(client, batch_id: str, sleep) -> bool:
    """Whether the batch ended, polled every POLL_SECONDS for at most WAIT_MINUTES."""
    for _ in range(POLLS):
        if client.messages.batches.retrieve(batch_id).processing_status == "ended":
            return True
        sleep(POLL_SECONDS)
    return client.messages.batches.retrieve(batch_id).processing_status == "ended"


def _custom_ids(body: bytes) -> set[str]:
    """The products an answers file holds results of."""
    return {json.loads(line)["custom_id"] for line in gzip.decompress(body).decode("utf-8").split("\n") if line}


def _barcodes(body: bytes) -> set[str]:
    """The products a readings file holds readings of."""
    return {json.loads(line)["barcode"] for line in body.decode("utf-8").split("\n") if line}


def _add_once(path: Path, products: set[str], held: Callable[[bytes], set[str]], added: bytes) -> None:
    """A batch's lines, `added`, put at the end of the file at `path`, written whole; nothing when the file already
    holds a line of one of the batch's `products` (`held` reads them), as when a batch is collected again."""
    body = path.read_bytes() if path.exists() else b""
    if products.isdisjoint(held(body)):
        write_whole(path, body + added)


def _collect_batch(client, folder: Path, record: dict, batches: list[dict], entry: dict,
                   requests: Mapping[str, dict], question: Question) -> Decimal:
    """An ended batch's results recorded and its dollars subtracted; the share of its input read from the cache (0
    when it counted none)."""
    model = record["model"]
    marks = question.fingerprints(model)
    raws, lines, spent, read, total = [], [], Decimal(0), 0, 0
    for item in client.messages.batches.results(entry["id"]):
        answer, status = outcome(item)
        message = item.result.message if item.result.type == "succeeded" else None
        used = _tokens(message.usage if message is not None else None)
        usd = cost(used, model)
        spent += usd
        read += used["cache_read_input_tokens"]
        total += used["input_tokens"] + used["cache_read_input_tokens"] + used["cache_creation_input_tokens"]
        record["answers"].append({"barcode": item.custom_id, "model": message.model if message is not None else None,
                                  **used, "usd": str(usd), "workspace": entry["workspace"], "outcome": status})
        record["outcomes"][status] += 1
        raws.append(json.dumps(item.to_dict(mode="json"), ensure_ascii=False) + "\n")
        if status == "succeeded":
            line = question.line(item.custom_id, answer, requests[item.custom_id], record["role"], marks, record)
            if line is not None:
                lines.append(line)
    products = set(entry["products"])
    _add_once(folder / ANSWERS, products, _custom_ids, gzip.compress("".join(raws).encode("utf-8"), mtime=0))
    _add_once(folder / READINGS, products, _barcodes, "".join(lines).encode("utf-8"))
    entry["collected"], entry["usd"] = True, str(spent)
    record["spent_usd"] = str(Decimal(record["spent_usd"]) + spent)
    share = Decimal(read) / total if total else Decimal(0)
    record["cache_share"] = str(share)
    _save(folder, record, batches)        # still "waiting": a run stopped while it counts the next slice is taken on
    return share


def _proceed(client, folder: Path, record: dict, batches: list[dict], requests: Mapping[str, dict], sleep,
             question: Question) -> RunRecord:
    """The run from where it stands: a batch still to collect waited for and recorded, then one slice at a time under
    what is left of --max-usd (the module's docstring)."""
    share = None if record["cache_share"] is None else Decimal(record["cache_share"])    # the last slice's, if any
    answered = {answer["barcode"] for answer in record["answers"]}
    for entry in batches:
        if answered.isdisjoint(entry["products"]):        # not counted in the record, the one source: collect it
            if not _ended(client, entry["id"], sleep):
                return _end(folder, record, batches, WAITING)
            share = _collect_batch(client, folder, record, batches, entry, requests, question)
    counted: dict[str, int] = {}
    sent = {code for entry in batches for code in entry["products"]}
    model, cap, ceiling = record["model"], record["cap"], Decimal(record["max_usd"])
    while True:
        remaining = [code for code in requests if code not in sent]
        if not remaining:
            _fill(folder)
            return _end(folder, record, batches, "sent")
        if share is not None and share < MIN_CACHE_SHARE:
            return _end(folder, record, batches, f"{STOPPED}the last slice read {share:.0%} of its input from the "
                                                 f"cache, under half; {len(remaining)} products unsent")
        left = ceiling - Decimal(record["spent_usd"])
        _, workspace = _shared(client, model, question)
        if workspace is None:
            return _end(folder, record, batches, f"{STOPPED}the counting endpoint's answer named no workspace (no "
                                                 f"{WORKSPACE_HEADER} header), so the record could not name the one "
                                                 f"that pays; nothing more was sent, {len(remaining)} products unsent")
        uncounted = [code for code in remaining[:cap] if code not in counted]
        counted.update(zip(uncounted, _counts(client, [requests[code] for code in uncounted])))
        chosen = next_slice(remaining, counted, left, model, cap, question)
        if not chosen:
            return _end(folder, record, batches, f"{STOPPED}the next product's reserve, "
                                                 f"${reserve(counted[remaining[0]], model, question)}, passes the "
                                                 f"${left} left of --max-usd; {len(remaining)} products unsent")
        record["ended"] = RUNNING             # a slice being created: a run stopped from here to the save after it
        _save(folder, record, batches)        # is not taken on, since a lost answer may have made a batch no file holds
        entry = _send(client, chosen, requests, record, workspace)
        batches.append(entry)
        sent.update(chosen)
        record["ended"] = WAITING             # a batch is out: a run stopped from here is taken on by `collect`
        _save(folder, record, batches)
        if not _ended(client, entry["id"], sleep):
            return _end(folder, record, batches, WAITING)
        share = _collect_batch(client, folder, record, batches, entry, requests, question)


def run(client, products: Sequence[str], snapshot: Snapshot, model: str, role: str, max_usd: Decimal | None,
        run_dir: Path, now: Callable[[], datetime], *, commit: str, clean: bool, read_all: bool = False,
        dry_run: bool = False, last: Sequence[LastReading] = (), sleep=time.sleep, cap: int = SLICE_CAP,
        arguments: Mapping | None = None, question: Question = NAMING) -> RunRecord:
    """A run of the products in `products` (the module's docstring): refused before anything is sent, or counted
    only (a dry run), or sent slice by slice into `run_dir`, a new folder; `question` its role's."""
    refuse(clean=clean, max_usd=max_usd, dry_run=dry_run, role=role, model=model, last=last, read_all=read_all,
           question=question)
    inputs, skipped = _inputs(products, snapshot)
    requests = {code: request(code, found, model, question) for code, found in inputs.items()}
    if dry_run:
        counted = _counts(client, requests.values())
        shared, workspace = _shared(client, model, question)
        return RunRecord(None, "dry run", {"products": len(requests), "skipped": skipped, "workspace": workspace},
                         figures(counted, model, shared, question))
    run_dir.mkdir(parents=True)
    with _lock(run_dir):                  # held until the run ends: a --collect beside it is refused
        (run_dir / REQUESTS).write_text("".join(json.dumps(made, ensure_ascii=False) + "\n"
                                                for made in requests.values()), encoding="utf-8")
        marks = question.fingerprints(model)
        record = {
            "run": run_dir.name, "made": now().isoformat(), "commit": commit, "role": role, "model": model,
            "arguments": dict(arguments or {}), "seeds": {"sample": SAMPLE_SEED}, "max_usd": str(max_usd), "cap": cap,
            "sha256": {"requirements": _sha256(REQUIREMENTS.read_bytes()),
                       "snapshot": _sha256(write_snapshot(snapshot)), "prompt": marks["prompt"],
                       "schema": marks["schema"]},
            "sdk": {"version": anthropic.__version__, "anthropic_version": None},
            "removed": [{"barcode": removal.barcode, "text": removal.text, "day": removal.day.isoformat(),
                         "reason": removal.reason} for removal in snapshot.removed],
            "products": len(requests), "skipped": skipped, "sent": 0, "batches": [], "spent_usd": "0",
            "outcomes": dict.fromkeys(OUTCOMES, 0), "dropped_answers": 0, "dropped": {}, "he_left_out": {},
            "he_left_out_kept": 0, "he_left_out_dropped": 0, "answers": [], "cache_share": None, "ended": RUNNING,
            **question.facts,
        }
        _save(run_dir, record, [])
        return _proceed(client, run_dir, record, [], requests, sleep, question)


def waiting(folder: Path, *, commit: str, clean: bool, max_usd: Decimal | None = None) -> Waiting:
    """A waiting run read back for `collect`, or, with a new `max_usd`, a stopped one to go on with (the module's
    docstring), its lock taken first and held (`_lock`); Refused for a run another process holds, a dirty checkout, a
    checkout at another commit than the record's, a run that is not waiting, one given a `max_usd` that did not stop or
    has spent that much, or one whose two files name different batches."""
    held = _lock(folder)
    try:
        return _taken_on(folder, held, commit=commit, clean=clean, max_usd=max_usd)
    except BaseException:
        held.close()
        raise


def _go_on(folder: Path, record: dict, max_usd: Decimal) -> None:
    """A stopped run's record as `_proceed` goes on from it under `max_usd` (the module's docstring)."""
    spent = Decimal(record["spent_usd"])
    if max_usd <= spent:
        raise Refused(f"{folder} has spent ${spent}, which --max-usd counts, so ${max_usd} leaves nothing to go on "
                      "with; nothing was sent")
    stop = {name: record[name] for name in ("ended", "max_usd", "spent_usd", "cache_share")}
    record["stops"] = [*record.get("stops", []), stop]
    record["max_usd"], record["cache_share"], record["ended"] = str(max_usd), None, WAITING


def _taken_on(folder: Path, held: IO[str], *, commit: str, clean: bool, max_usd: Decimal | None) -> Waiting:
    """`waiting`'s reading and refusals, the run's lock (`held`) already taken."""
    record = json.loads((folder / RECORD).read_text(encoding="utf-8"))
    if not clean:
        raise Refused(DIRTY)
    if record["commit"] != commit:
        raise Refused(f"{folder} ran at {record['commit']} and this checkout is at another commit, {commit}: "
                      "--collect sends as the run would have, so check out the run's commit; nothing was sent")
    stopped = record["ended"].startswith(STOPPED)
    if max_usd is not None and not stopped:
        raise Refused(f"{folder}: --max-usd goes with a stopped run, and this one did not stop (it ended: "
                      f"{record['ended']}); nothing was sent")
    if max_usd is None and record["ended"] != WAITING:
        more = ("; to go on with a stopped run, give --max-usd, a new ceiling on all it spends, what it has spent "
                "included" if stopped else "")
        raise Refused(f"{folder} is not waiting for a batch (it ended: {record['ended']}){more}; nothing was sent")
    batches = json.loads((folder / BATCHES).read_text(encoding="utf-8"))
    if record["batches"] != [entry["id"] for entry in batches]:
        raise Refused(f"{folder}: record.json names the batches {record['batches']} and batches.json "
                      f"{[entry['id'] for entry in batches]}: the two files disagree, and --collect could send a slice "
                      "again; nothing was sent")
    if stopped:
        _go_on(folder, record, max_usd)
    lines = [json.loads(line) for line in (folder / REQUESTS).read_text(encoding="utf-8").split("\n") if line]
    return Waiting(folder, record, batches, {made["custom_id"]: made for made in lines}, held)


def collect(client, waited: Waiting, *, sleep=time.sleep, question: Question = NAMING) -> RunRecord:
    """A run from `waiting` taken on: a batch still out waited for and recorded, then its remaining slices sent under
    what is left of its --max-usd, its lock held until it ends; `question` its role's, refused when it is another's."""
    with waited.lock:
        _asks(waited.record["role"], question)
        return _proceed(client, waited.folder, waited.record, waited.batches, waited.requests, sleep, question)
