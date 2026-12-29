"""The hand scripts, run against a stand-in `aws` that records each call and answers as the CLI does; neither script
ever reaches AWS here.

The stand-in answers the identity check with the expected user (or `IDENTITY`); the collector stack's output with the
archive bucket (or `ARCHIVE_BUCKET`); the site stack's outputs when `SITE_BUCKET` is set, else AWS's words for a stack
that does not exist yet (as sync.sh quotes them); a recursive `s3 cp` from the bucket by copying that folder of
`FAKE_BUCKET`, a local folder standing in for the bucket; the listing of the `p/` keys with `P_KEYS`, as `--output text`
prints it; and an invalidation with its id. `FAIL_READ` names one read that fails instead, a folder's copy, `p` for the
listing or `il-grocery-prices` for the collector stack's outputs, as the CLI fails one; `FAIL_SYNC` one upload, by its
`--include` pattern, and `FAIL_SOURCE` a copy, by a part of its source's path. `LISTS`, words such as
`osherad=2026-12-21`, says which chains' folders of which days hold a store list: a sync from one makes its target
folder with one `Stores…` file in it. Every other call (each `s3 sync`) is recorded and does nothing. `publish.sh` runs
with a stand-in `python` that records each call too and answers the site check with `CHECK_EXIT` (the check's own tests are
`tests/test_shop_check.py`); every other module, the publish guard, runs for real (`shopper.guard`), over a build made
as `tests/test_shop_guard.py` makes one.

The user the scripts expect, `GROCERY_AWS_ARN`, is a made-up one (`ARN`) given in the environment. Every test runs a
copy of the script, made in its own temporary folder (the tests of `scripts/local.env` beside a `local.env` of their
own), so the repo's own scripts never run here and its `local.env`, which holds the reader's real user, is never read
or written. Each copy runs from an empty environment: HOME a fresh folder in the test's own, PATH of the stand-ins'
folder then /usr/bin and /bin (where no `aws` is), and the stand-ins' own variables; so a command no stand-in answers,
the real `aws` among them, is not found, no `~/.aws` is found, and no AWS profile or key of the environment the tests
run in reaches a script.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import date
from fnmatch import fnmatch
from pathlib import Path

import pytest

from basket.extract import table_path
from basket.site import CACHE_CONTROL, CONTENT_TYPES, day_key
from shopper.build import LEDGER, MARKER
from shopper.freeze import archive_key, scores_archive_key
from shopper.history import covered_path
from shopper.items import items_path, texts_path
from shopper.promos import promotions_path
from shopper.score import summary_path
from shopper.siteday import site_day_path
from test_shop_guard import LATER_PUBLISHED, NEXT_DAY, PAGES, a_bucket, a_site

ROOT = Path(__file__).resolve().parent.parent
ARN = "arn:aws:iam::111111111111:user/example"
OTHER_ARN = "arn:aws:iam::222222222222:user/someone"
# A name of the form CloudFormation gave the archive bucket, which template.yaml does not name.
ARCHIVE_PREFIX = "il-grocery-prices-archivebucket-"
ARCHIVE = f"{ARCHIVE_PREFIX}0123456789ab"
SITE_BUCKET = "il-grocery-prices-site-sitebucket-0123456789ab"
PROFILE = ["--profile", "flights-sam", "--region", "il-central-1"]
# Each call's arguments one a line, then a line "--"; the stand-in python's calls start with a line "python".
FAKE_AWS = f"""#!/bin/sh
for arg in "$@"; do printf '%s\\n' "$arg"; done >> "$AWS_CALLS"
echo -- >> "$AWS_CALLS"
case "$1 $2" in
  "sts get-caller-identity") echo "${{IDENTITY-{ARN}}}" ;;
  "cloudformation describe-stacks")
    if [ "$4" = "${{FAIL_READ:-}}" ]; then
      echo "An error occurred (AccessDenied) when calling the DescribeStacks operation" >&2
      exit 254
    fi
    if [ "$4" = il-grocery-prices ]; then
      case "$*" in *ArchiveBucketName*) echo "${{ARCHIVE_BUCKET-{ARCHIVE}}}" ;; esac
      exit 0
    fi
    if [ -z "${{SITE_BUCKET:-}}" ]; then
      echo "An error occurred (ValidationError) when calling the DescribeStacks operation: Stack with id il-grocery-prices-site does not exist" >&2
      exit 254
    fi
    case "$*" in
      *SiteBucketName*) echo "$SITE_BUCKET" ;;
      *SiteDistributionId*) echo "${{DISTRIBUTION-E1EXAMPLE}}" ;;
      *SiteDomainName*) echo d1example.cloudfront.net ;;
    esac ;;
  "s3 cp")
    folder=${{3#s3://*/}}
    if [ "$folder" = "${{FAIL_READ:-}}/" ]; then echo "fatal error: An error occurred (AccessDenied)" >&2; exit 1; fi
    if [ -d "$FAKE_BUCKET/$folder" ]; then mkdir -p "$4" && cp -R "$FAKE_BUCKET/$folder." "$4"; fi ;;
  "s3api list-objects-v2")
    if [ "${{FAIL_READ:-}}" = p ]; then echo "An error occurred (AccessDenied)" >&2; exit 254; fi
    printf '%s' "$P_KEYS" ;;
  "s3 sync")
    case " $* " in
      *" --include ${{FAIL_SYNC:-}} "*) echo "upload failed: An error occurred (AccessDenied)" >&2; exit 1 ;;
    esac
    if [ -n "${{FAIL_SOURCE:-}}" ]; then
      case "$3" in *"$FAIL_SOURCE"*) echo "fatal error: An error occurred (AccessDenied)" >&2; exit 1 ;; esac
    fi
    for word in ${{LISTS:-}}; do
      case "$3" in */raw/chain="${{word%=*}}"/date="${{word#*=}}"/) mkdir -p "$4" && : > "$4Stores-list" ;; esac
    done ;;
  "cloudfront create-invalidation") echo I1EXAMPLE ;;
esac
"""
FAKE_PYTHON = """#!/bin/sh
{ echo python; for arg in "$@"; do printf '%s\\n' "$arg"; done; echo --; } >> "$AWS_CALLS"
if [ "$2" = shopper.check ]; then exit "${CHECK_EXIT:-0}"; fi
exec "$REAL_PYTHON" "$@"
"""
# The system's folders a script run here may find a command in, besides the stand-ins': no `aws` is in either.
SYSTEM_PATH = os.pathsep.join(("/usr/bin", "/bin"))
# The variables a test may give a script, and no other: what the stand-ins answer by, publish.sh's SITE_DIR and the
# user expected. None says which program runs, or where it finds its modules or its AWS keys.
TESTS_MAY_GIVE = {"SITE_BUCKET", "SITE_DIR", "ARCHIVE_BUCKET", "FAIL_READ", "FAIL_SYNC", "CHECK_EXIT", "P_KEYS",
                  "IDENTITY", "DISTRIBUTION", "GROCERY_AWS_ARN", "LISTS", "FAIL_SOURCE"}


def _stand_ins(tmp_path: Path) -> Path:
    """The folder of the stand-in `aws` and `python`, made in `tmp_path`."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    for name, text in (("aws", FAKE_AWS), ("python", FAKE_PYTHON)):
        (bin_dir / name).write_text(text)
        (bin_dir / name).chmod(0o755)
    return bin_dir


def _run(tmp_path: Path, script: str | Path, *args: str,
         **env: str | None) -> tuple[subprocess.CompletedProcess, list[list[str]]]:
    """Run a copy of `scripts/<script>` made in `tmp_path` (or the copy, or a script of the test's own, at the path
    given, which must lead into `tmp_path`) from an empty environment: HOME a fresh folder, `tmp_path / "home"`, PATH
    of the stand-ins' folder then /usr/bin and /bin, the stand-ins' own variables, and `env` added, a None leaving
    that variable out; a name in `env` outside `TESTS_MAY_GIVE` is refused before anything runs. So a command the test
    did not stand in is not found, the real `aws` among them, no `~/.aws` (a profile, a key) is found, and nothing of
    the environment the tests run in reaches the script. The stand-in python runs the real one, `REAL_PYTHON`, given
    by its path. The run and each call's arguments."""
    refused = sorted(env.keys() - TESTS_MAY_GIVE)
    assert not refused, f"a test may not give {', '.join(refused)}: TESTS_MAY_GIVE holds the names it may"
    assert shutil.which("aws", path=SYSTEM_PATH) is None, f"{SYSTEM_PATH} holds an aws"
    path = script if isinstance(script, Path) else _copy(tmp_path, script, None)
    assert path.resolve().is_relative_to(tmp_path.resolve()), f"{path} is not a copy made in {tmp_path}"
    bin_dir = _stand_ins(tmp_path)
    calls = tmp_path / "calls"
    calls.write_text("")
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {"HOME": str(home), "PATH": f"{bin_dir}{os.pathsep}{SYSTEM_PATH}", "AWS_CALLS": str(calls),
           "TMPDIR": str(tmp_path), "PYTHON": str(bin_dir / "python"), "REAL_PYTHON": sys.executable,
           "FAKE_BUCKET": str(tmp_path / "published"), "P_KEYS": "None\n", "GROCERY_AWS_ARN": ARN} | env
    env = {key: value for key, value in env.items() if value is not None}
    run = subprocess.run(["/bin/sh", str(path), *args], env=env, capture_output=True, text=True)
    return run, [call.strip("\n").split("\n") for call in calls.read_text().split("--\n") if call.strip()]


def _sync(tmp_path: Path, day: str, **env: str) -> list[list[str]]:
    """Run sync.sh for `day`; each AWS call's arguments."""
    run, calls = _run(tmp_path, "sync.sh", day, **env)
    assert run.returncode == 0, run.stderr
    return calls


def _syncs(calls: list[list[str]]) -> list[list[str]]:
    return [call for call in calls if call[:2] == ["s3", "sync"]]


def _filters(call: list[str]) -> list[tuple[str, str]]:
    return [(arg, call[i + 1]) for i, arg in enumerate(call) if arg in ("--exclude", "--include")]


def _passes(path: str, filters: list[tuple[str, str]]) -> bool:
    """Whether the CLI's filters let `path` (relative to the call's source) through: the last filter that matches
    decides, and with none every file goes (awscli's customizations/s3/filters.py)."""
    through = True
    for kind, pattern in filters:
        if fnmatch(path, pattern):
            through = kind == "--include"
    return through


def _code(script: str) -> list[str]:
    """The script's lines that are not comments."""
    return [line for line in (ROOT / "scripts" / script).read_text().splitlines() if not line.lstrip().startswith("#")]


# ---- the runner: a script run here reaches nothing the test did not give it ----

# The variables the runner gives every script, and those a shell sets of itself in the environment it hands on: bash
# (macOS's sh) PWD, SHLVL and _, and after a cd OLDPWD; dash (Ubuntu's sh) PWD, and after a cd OLDPWD.
RUNNER_OWN = {"HOME", "PATH", "AWS_CALLS", "TMPDIR", "PYTHON", "REAL_PYTHON", "FAKE_BUCKET", "P_KEYS",
              "GROCERY_AWS_ARN"}
SHELL_OWN = {"PWD", "OLDPWD", "SHLVL", "_"}


def _probe(tmp_path: Path, text: str) -> Path:
    """A script of the test's own, in `tmp_path`."""
    probe = tmp_path / "probe.sh"
    probe.write_text(text)
    return probe


def test_a_script_run_here_finds_no_command_the_test_did_not_stand_in(tmp_path, monkeypatch):
    """A command on the tests' own PATH, and in none of the folders the runner gives (the stand-ins', /usr/bin and
    /bin), is not found; so neither would the real `aws` be, were its stand-in missing or misnamed."""
    outer = tmp_path / "outer"
    outer.mkdir()
    (outer / "outer-only").write_text(f"#!/bin/sh\n: > '{tmp_path / 'reached'}'\n")
    (outer / "outer-only").chmod(0o755)
    monkeypatch.setenv("PATH", f"{os.environ['PATH']}{os.pathsep}{outer}")
    assert shutil.which("outer-only") == str(outer / "outer-only")  # the tests' own PATH finds it
    run, calls = _run(tmp_path, _probe(tmp_path, "outer-only\n"))
    assert run.returncode == 127 and "outer-only" in run.stderr, run.stderr
    assert not (tmp_path / "reached").exists()


def test_a_script_run_here_sees_only_the_variables_the_runner_gives(tmp_path, monkeypatch):
    """Nothing of the tests' own environment reaches a script, an AWS profile included: it sees a fresh HOME in the
    test's folder (so no `~/.aws` is found), PATH of the stand-ins' folder then /usr/bin and /bin, the stand-ins'
    variables and those the test adds, and what its shell sets."""
    monkeypatch.setenv("AWS_PROFILE", "outer")
    monkeypatch.setenv("OUTER_ONLY", "outer")
    run, calls = _run(tmp_path, _probe(tmp_path, "env -0\n"), SITE_BUCKET=SITE_BUCKET)
    assert run.returncode == 0, run.stderr
    seen = dict(variable.split("=", 1) for variable in run.stdout.split("\0") if variable)
    assert set(seen) - SHELL_OWN == RUNNER_OWN | {"SITE_BUCKET"}
    assert seen["PATH"] == os.pathsep.join((str(tmp_path / "bin"), "/usr/bin", "/bin"))
    assert seen["HOME"] == str(tmp_path / "home") and (tmp_path / "home").is_dir()


def test_a_script_run_here_is_a_copy_beside_the_stand_ins(tmp_path):
    """The runner runs a copy of the script made in the test's folder, never the repo's own: publish.sh with no
    SITE_DIR looks for the site/ folder beside the scripts' folder it runs from, and names it."""
    run, calls = _run(tmp_path, "publish.sh", SITE_DIR=None)
    assert run.returncode == 1
    assert run.stderr == f"no folder at {tmp_path / 'copy' / 'site'}; nothing uploaded\n"
    assert calls == []


def test_the_runner_refuses_a_script_outside_the_test_s_folder(tmp_path):
    """A path given is a copy or a script the test made in its folder; the repo's own script is refused before it
    runs."""
    with pytest.raises(AssertionError, match="is not a copy made in"):
        _run(tmp_path, ROOT / "scripts" / "sync.sh", "2026-11-07")


def test_the_runner_refuses_a_path_that_leaves_the_test_s_folder_through_a_link(tmp_path):
    """A path is checked by where it leads, not by its name: through the copy's src/ link, a path under the test's
    folder can name the repo's own script."""
    _copy(tmp_path, "sync.sh", None)
    through_the_link = tmp_path / "copy" / "src" / ".." / "scripts" / "sync.sh"
    assert os.path.realpath(through_the_link) == str((ROOT / "scripts" / "sync.sh").resolve())
    with pytest.raises(AssertionError, match="is not a copy made in"):
        _run(tmp_path, through_the_link, "2026-11-07")


def test_the_runner_refuses_a_system_folder_that_holds_an_aws(tmp_path, monkeypatch):
    """The folders after the stand-ins' must hold no `aws`, or a script whose stand-in is missing would reach it: a
    machine whose `aws` came in a system package, in /usr/bin, stops every run here before it starts."""
    system = tmp_path / "system"
    system.mkdir()
    (system / "aws").write_text("#!/bin/sh\nexit 0\n")
    (system / "aws").chmod(0o755)
    monkeypatch.setattr(sys.modules[__name__], "SYSTEM_PATH", os.pathsep.join((str(system), "/usr/bin", "/bin")))
    with pytest.raises(AssertionError, match="holds an aws"):
        _run(tmp_path, _probe(tmp_path, "true\n"))


@pytest.mark.parametrize("name", ["PATH", "HOME"])
def test_the_runner_refuses_a_path_or_home_of_the_test_s_own(tmp_path, name):
    """The runner gives PATH and HOME itself; a test's own (the tests' PATH, say) would undo the rule unseen."""
    with pytest.raises(AssertionError, match=f"a test may not give {name}"):
        _run(tmp_path, _probe(tmp_path, "true\n"), **{name: os.environ[name]})


@pytest.mark.parametrize(("name", "value"), [
    ("REAL_PYTHON", "/nowhere/python"),                  # the interpreter the stand-in python runs, by its path
    ("PYTHON", "/nowhere/python"),                       # the python publish.sh runs, in the stand-in's place
    ("PYTHONHOME", "/nowhere"),                          # where Python finds its own modules
    ("PYTHONUSERBASE", "/nowhere"),                      # the user's own modules, read outside a venv (CI)
    ("AWS_SHARED_CREDENTIALS_FILE", "/nowhere/keys"),    # AWS's keys, wherever HOME is
    ("AWS_CONFIG_FILE", "/nowhere/config"),              # AWS's profiles, wherever HOME is
    ("HOME", None),                                      # left out, ~ would be the real home again
])
def test_the_runner_refuses_a_variable_outside_its_list_before_the_script_runs(tmp_path, name, value):
    """A test's own variables are those of TESTS_MAY_GIVE and no other: any other, a None included, is refused by its
    name, and the script never starts."""
    ran = tmp_path / "ran"
    with pytest.raises(AssertionError, match=f"a test may not give {name}:"):
        _run(tmp_path, _probe(tmp_path, f": > '{ran}'\n"), **{name: value})
    assert not ran.exists()


def test_a_variable_a_test_gives_as_none_is_left_out(tmp_path):
    """None leaves out a variable the runner would give; the script does not see it empty."""
    run, calls = _run(tmp_path, _probe(tmp_path, "env -0\n"), GROCERY_AWS_ARN=None)
    assert run.returncode == 0, run.stderr
    names = {variable.split("=", 1)[0] for variable in run.stdout.split("\0") if variable}
    assert names - SHELL_OWN == RUNNER_OWN - {"GROCERY_AWS_ARN"}


# ---- sync.sh ----

def test_sync_sh_copies_the_days_promotion_files_with_its_price_files_and_store_lists(tmp_path):
    calls = _sync(tmp_path, "2026-11-07")
    [raw] = [call for call in calls if call[:2] == ["s3", "sync"] and call[2].endswith("/raw/")]
    includes = [raw[i + 1] for i, arg in enumerate(raw) if arg == "--include"]
    assert raw[raw.index("--exclude") + 1] == "*"
    assert includes == ["chain=*/date=2026-11-07/PriceFull*", "chain=*/date=2026-11-07/pricefull*",
                        "chain=*/date=2026-11-07/PromoFull*", "chain=*/date=2026-11-07/promofull*",
                        "chain=*/date=2026-11-07/Stores*"]
    assert calls[0][:2] == ["sts", "get-caller-identity"]  # the identity is checked before anything is read


DAY = date(2026, 11, 7)
# What the Mac's hand build reads beyond the day's own files, each by the key its reader names it by: from the archive
# into data/, each chain's items tables (with their reports), the covered registries, the scoring summaries, the frozen
# forecasts files (the read-only freezer) and the scores files; from the site into site/, the basket's and the site's
# day files and the published ledger (B12, and the build's NotSynced checks: the plan's Task 19).
_ITEMS = items_path(Path("tables"), "osherad", DAY)
FROM_THE_ARCHIVE = [str(_ITEMS), str(_ITEMS.with_name("report.json")), str(covered_path(Path("tables"), DAY)),
                    str(summary_path(Path("tables"), DAY)), archive_key(DAY), scores_archive_key(DAY)]
FROM_THE_SITE = [day_key(DAY), str(site_day_path(Path(""), DAY)), LEDGER]


def _brought(calls: list[list[str]], bucket: str, local: str, key: str) -> list[list[str]]:
    """The sync calls that bring the bucket's `key` to `local/key`."""
    found = []
    for call in _syncs(calls):
        source, target = call[2], call[3]
        prefix = source.removeprefix(f"s3://{bucket}/")
        if (source.startswith(f"s3://{bucket}/") and key.startswith(prefix) and target == f"{local}/{prefix}"
                and _passes(key.removeprefix(prefix), _filters(call))):
            found.append(call)
    return found


@pytest.mark.parametrize("key", FROM_THE_ARCHIVE)
def test_sync_sh_reads_what_the_hand_build_needs_from_the_archive(tmp_path, key):
    [call] = _brought(_sync(tmp_path, "2026-11-07", SITE_BUCKET=SITE_BUCKET), ARCHIVE, "data", key)
    assert call[-4:] == PROFILE
    assert _brought(_sync(tmp_path / "no-stack", "2026-11-07"), ARCHIVE, "data", key) == [call]  # stack or none


@pytest.mark.parametrize("key", FROM_THE_SITE)
def test_sync_sh_reads_what_the_hand_build_needs_from_the_site(tmp_path, key):
    [call] = _brought(_sync(tmp_path, "2026-11-07", SITE_BUCKET=SITE_BUCKET), SITE_BUCKET, "site", key)
    assert call[-4:] == PROFILE
    # the bucket's copy wins unless the local file has its size and its exact time (sync.sh's comment)
    assert "--exact-timestamps" in call
    assert not _brought(_sync(tmp_path / "no-stack", "2026-11-07"), SITE_BUCKET, "site", key)  # no stack yet


def test_sync_sh_keeps_s3s_time_on_the_forecasts_files(tmp_path):
    """The Mac's build reads a synced forecasts file's time from its modification time (`ReadOnlyFreezer`), which
    must be the object's time in S3, the time in the published ledger. The CLI sets it so on every download (awscli
    2.34.9, customizations/s3/subscribers.py, `ProvideLastModifiedTimeSubscriber`); --exact-timestamps downloads again
    a local file of the same size whose time is not S3's (syncstrategy/exacttimestamps.py), which the default leaves
    when it is older; and nothing else in the script writes there."""
    calls = _sync(tmp_path, "2026-11-07", SITE_BUCKET=SITE_BUCKET)
    [call] = _brought(calls, ARCHIVE, "data", archive_key(DAY))
    assert call[:4] == ["s3", "sync", f"s3://{ARCHIVE}/forecasts/", "data/forecasts/"]
    assert "--exact-timestamps" in call
    assert [other for other in calls if any(arg.startswith("data/forecasts") for arg in other)] == [call]


# What the dbt layer reads beyond the items tables (docs/dbt-layer.md, section 1): each chain's prices and promotions
# tables of the named day. Each chain's folder of the day comes down, the promotion texts aside, so a table and its
# report.json come down together.
_PRICES = table_path(Path("tables"), "osherad", DAY)
_PROMOTIONS = promotions_path(Path("tables"), "osherad", DAY)
THE_DAYS_TABLES = [str(_PRICES), str(_PRICES.with_name("report.json")), str(_PROMOTIONS),
                   str(_PROMOTIONS.with_name("report.json"))]


@pytest.mark.parametrize("key", THE_DAYS_TABLES)
def test_sync_sh_brings_the_named_day_s_prices_and_promotions_tables(tmp_path, key):
    """One copy brings each, the archive's copy winning unless the local file has its size and S3's exact time."""
    [call] = _brought(_sync(tmp_path, DAY.isoformat()), ARCHIVE, "data", key)
    assert "--exact-timestamps" in call
    assert call[-4:] == PROFILE


def test_sync_sh_leaves_out_the_promotion_texts_and_other_days_tables(tmp_path):
    """The texts beside the day's promotions table, and another day's prices and promotions tables, stay in the
    archive. Each beside a file the same run brings, so the test cannot pass with no copy of the tables at all."""
    calls = _sync(tmp_path, DAY.isoformat())
    before = date(2026, 11, 6)
    for kept, left in ((_PROMOTIONS, texts_path(Path("tables"), "osherad", DAY)),
                       (_PRICES, table_path(Path("tables"), "osherad", before)),
                       (_PROMOTIONS, promotions_path(Path("tables"), "osherad", before))):
        assert _brought(calls, ARCHIVE, "data", str(kept)), kept
        assert not _brought(calls, ARCHIVE, "data", str(left)), left


def test_sync_sh_keeps_s3s_time_on_the_items_tables(tmp_path):
    """A report rewritten with a count of the same width keeps its size, and without --exact-timestamps the CLI leaves
    a local file of the same size that is not newer than the object (`aws s3 sync help`)."""
    calls = _sync(tmp_path, DAY.isoformat())
    for key in (_ITEMS, _ITEMS.with_name("report.json")):
        [call] = _brought(calls, ARCHIVE, "data", str(key))
        assert "--exact-timestamps" in call


def test_sync_sh_never_fetches_raw_answers(tmp_path):
    """The model's names under the archive's names/ come down to data/names/ (docs/product-names-plan.md, call 11), the
    release files, the names files and the scorecards the hand build reads among them, stack or none; a run's raw
    answers (answers.jsonl.gz) stay in the archive."""
    for calls in (_sync(tmp_path, "2026-11-07", SITE_BUCKET=SITE_BUCKET), _sync(tmp_path / "no-stack", "2026-11-07")):
        for key in ("names/releases/2026-12-09.1.json", "names/runs/2026-12-08/000000Z-live-1000/names.jsonl",
                    "names/scorecards/2026-12-08/x.json"):
            [call] = _brought(calls, ARCHIVE, "data", key)
            assert call[-4:] == PROFILE
        assert not _brought(calls, ARCHIVE, "data", "names/runs/2026-12-08/000000Z-live-1000/answers.jsonl.gz")


def _use(tmp_path: Path, *args: str, **env: str) -> list[list[str]]:
    """Run sync.sh with `args`; each AWS call's arguments."""
    run, calls = _run(tmp_path, "sync.sh", *args, **env)
    assert run.returncode == 0, run.stderr
    return calls


def _runs_line(call: list[str], line: str) -> bool:
    """Whether `call` is the command `line` makes, each of the shell's variables standing for any text."""
    words = shlex.split(line)[1:]
    return len(words) == len(call) and all(
        re.fullmatch(".+".join(map(re.escape, re.split(r"\$\w+", word))), arg) for word, arg in zip(words, call))


def test_sync_sh_never_writes_to_aws(tmp_path):
    stack = _sync(tmp_path / "stack", "2026-11-07", SITE_BUCKET=SITE_BUCKET)
    uses = (stack, _sync(tmp_path / "no-stack", "2026-11-07"),
            _use(tmp_path / "raw", "--raw", "2026-12-22", "2026-12-21"), _use(tmp_path / "items", "--items"))
    for calls in uses:
        assert {tuple(call[:2]) for call in calls} == {("sts", "get-caller-identity"),
                                                       ("cloudformation", "describe-stacks"), ("s3", "sync")}
        for call in _syncs(calls):
            assert call[2].startswith("s3://") and not call[3].startswith("s3://")
    # Read from the script's text too, for what no use above runs: every command of the script that runs `aws` is the
    # identity check, a stack's read, or a copy from S3 to a folder written out under data/ or site/.
    code = "\n".join(_code("sync.sh")).replace("\\\n", " ")
    commands = [line[found.start():] for line in code.splitlines()
                for found in re.finditer(r"(?<![\w.-])aws(?![\w.-])", line)]
    assert commands
    for command in commands:
        assert re.match(r'aws (sts get-caller-identity |cloudformation describe-stacks |'
                        r's3 sync "s3://[^"]+" "?(data|site)/)', command), command
        if command.startswith("aws s3 "):   # every copy ran above
            assert any(_runs_line(call, command) for calls in uses for call in _syncs(calls)), command


ARCHIVE_OUTPUT = ["cloudformation", "describe-stacks", "--stack-name", "il-grocery-prices", *PROFILE, "--query",
                  "Stacks[0].Outputs[?OutputKey=='ArchiveBucketName'].OutputValue", "--output", "text"]


def test_sync_sh_reads_the_archive_bucket_from_the_collector_stack(tmp_path):
    """The archive bucket's name is the collector stack's output (template.yaml's `ArchiveBucketName`), read after the
    identity check, and every copy from the archive is from that bucket."""
    other = f"{ARCHIVE_PREFIX}ba9876543210"
    calls = _sync(tmp_path, "2026-11-07", ARCHIVE_BUCKET=other)
    assert calls[0][:2] == ["sts", "get-caller-identity"] and calls[1] == ARCHIVE_OUTPUT
    archive = [call for call in _syncs(calls) if call[3].startswith("data/")]
    assert len(archive) == 10 and all(call[2].startswith(f"s3://{other}/") for call in archive)   # names/ the 10th


@pytest.mark.parametrize(("env", "said"), [
    ({"FAIL_READ": "il-grocery-prices"}, "the outputs of stack il-grocery-prices could not be read"),
    *[({"ARCHIVE_BUCKET": name}, f"stack output ArchiveBucketName is '{name}', not a {ARCHIVE_PREFIX}* bucket")
      for name in ("", "None", SITE_BUCKET, ARCHIVE_PREFIX)],
])
@pytest.mark.parametrize("args", [("2026-11-07",), ("--raw", "2026-11-07"), ("--items",)])
def test_sync_sh_syncs_nothing_without_the_archive_bucket(tmp_path, args, env, said):
    """A read of the collector stack that fails, or an output that does not name its archive bucket, stops the sync
    before any copy, with its own message."""
    run, calls = _run(tmp_path, "sync.sh", *args, **env)
    assert run.returncode == 1 and run.stderr.endswith(f"{said}; nothing synced\n"), run.stderr
    assert calls[-1] == ARCHIVE_OUTPUT and not _syncs(calls)


# ---- sync.sh --raw and --items: a past day's raw files and the stored items tables, under data/rebuild/ ----

CHAINS = ("shufersal", "ramilevy", "osherad", "carrefour", "yochananof")
RAW = ("--raw", "2026-12-22", "2026-12-21", "2026-12-20")
OPTIONS = [RAW, ("--items",)]


def _asked(call: list[str]) -> tuple[str, str]:
    """The chain and the day of the raw folder a copy asks for."""
    found = re.fullmatch(rf"s3://{ARCHIVE}/raw/chain=(\w+)/date=([0-9-]+)/", call[2])
    assert found, call[2]
    return found[1], found[2]


def test_sync_sh_raw_looks_back_for_each_chain_s_latest_store_list(tmp_path):
    """The named day's folder of each chain, then, while the chain has no store list on the Mac, the earlier days as
    given, its store lists alone."""
    lists = "shufersal=2026-12-22 carrefour=2026-12-22 yochananof=2026-12-22 osherad=2026-12-21"
    copies = _syncs(_use(tmp_path, *RAW, LISTS=lists))
    assert [_asked(call) for call in copies] == [
        ("shufersal", "2026-12-22"),
        ("ramilevy", "2026-12-22"), ("ramilevy", "2026-12-21"), ("ramilevy", "2026-12-20"),
        ("osherad", "2026-12-22"), ("osherad", "2026-12-21"),
        ("carrefour", "2026-12-22"),
        ("yochananof", "2026-12-22")]
    for call in copies:
        if _asked(call)[1] != "2026-12-22":
            assert _filters(call) == [("--exclude", "*"), ("--include", "Stores*")]


def test_sync_sh_raw_takes_the_files_the_present_use_takes(tmp_path):
    [present] = [call for call in _syncs(_sync(tmp_path / "day", "2026-12-22")) if call[2].endswith("/raw/")]
    wanted = [(kind, pattern.removeprefix("chain=*/date=2026-12-22/")) for kind, pattern in _filters(present)]
    copies = _syncs(_use(tmp_path / "raw", "--raw", "2026-12-22"))
    assert [_asked(call) for call in copies] == [(chain, "2026-12-22") for chain in CHAINS]
    for call in copies:
        assert _filters(call) == wanted


def test_sync_sh_s_new_options_copy_under_data_rebuild_alone(tmp_path):
    for call in _syncs(_use(tmp_path / "raw", *RAW)):
        chain, day = _asked(call)
        assert call[3] == f"data/rebuild/raw/chain={chain}/date={day}/" and call[-4:] == PROFILE
    assert _syncs(_use(tmp_path / "items", "--items")) == [
        ["s3", "sync", f"s3://{ARCHIVE}/tables/items/", "data/rebuild/stored/tables/items/", "--exact-timestamps",
         "--only-show-errors", *PROFILE]]


def test_sync_sh_s_new_options_copy_without_a_line_for_each_file(tmp_path):
    """The CLI prints a "download: ..." line for each file, which would fill the log of `fetch`: the
    copies of `--raw`, a look-back's included, and of `--items` are given --only-show-errors; the present use's are not."""
    raw = _syncs(_use(tmp_path / "raw", *RAW, LISTS="shufersal=2026-12-22 osherad=2026-12-21"))
    assert {day == "2026-12-22" for _, day in map(_asked, raw)} == {True, False}   # the day's copies and look-backs
    assert [call for call in raw if "--only-show-errors" not in call] == []
    [items] = _syncs(_use(tmp_path / "items", "--items"))
    assert "--only-show-errors" in items
    present = _syncs(_sync(tmp_path / "day", "2026-12-22", SITE_BUCKET=SITE_BUCKET))
    assert present and [call for call in present if "--only-show-errors" in call] == []


@pytest.mark.parametrize("args", OPTIONS)
def test_sync_sh_s_new_options_make_nothing_outside_data_rebuild(tmp_path, args):
    """Whatever the script itself makes, beside what its copies bring: nothing new in its folder but under
    data/rebuild/."""
    copy = _copy(tmp_path, "sync.sh", None).parent.parent
    before = set(copy.rglob("*"))
    _use(tmp_path, *args, LISTS="shufersal=2026-12-22 osherad=2026-12-21")
    made = {path.relative_to(copy).as_posix() for path in set(copy.rglob("*")) - before}
    assert [path for path in sorted(made - {"data", "data/rebuild"}) if not path.startswith("data/rebuild/")] == []
    assert args[0] != "--raw" or "data/rebuild/raw/chain=osherad/date=2026-12-21/Stores-list" in made


@pytest.mark.parametrize("failing", ["2026-12-22", "2026-12-21"])
def test_a_failed_copy_stops_the_raw_option(tmp_path, failing):
    """A copy that fails, the named day's or a look-back's, stops the script: no later chain is asked for."""
    source = f"chain=ramilevy/date={failing}/"
    run, calls = _run(tmp_path, "sync.sh", *RAW, FAIL_SOURCE=source)
    assert run.returncode == 1, run.stderr
    assert calls[-1][2] == f"s3://{ARCHIVE}/raw/{source}"
    assert {_asked(call)[0] for call in _syncs(calls)} == {"shufersal", "ramilevy"}


@pytest.mark.parametrize("args", OPTIONS)
def test_sync_sh_s_new_options_check_the_user_first(tmp_path, args):
    assert _use(tmp_path / "same", *args)[:2] == [IDENTITY_CHECK, ARCHIVE_OUTPUT]
    run, calls = _run(tmp_path / "other", "sync.sh", *args, IDENTITY=OTHER_ARN)
    assert run.returncode == 1 and calls == [IDENTITY_CHECK]
    assert run.stderr == f"profile flights-sam is {OTHER_ARN}, not {ARN}; nothing synced\n"
    run, calls = _run(tmp_path / "none", "sync.sh", *args, GROCERY_AWS_ARN=None)
    assert run.returncode == 1 and calls == []


@pytest.mark.parametrize("args", [(), ("2026-1-1",), ("--raw",), ("--raw", "2026-1-1"), ("--raw", "2026-12-01", "x"),
                                  ("--items", "2026-12-01"), ("2026-12-22", "--raw"), ("2026-12-22", "2026-12-21")])
def test_sync_sh_asks_nothing_of_aws_for_arguments_it_does_not_take(tmp_path, args):
    run, calls = _run(tmp_path, "sync.sh", *args)
    assert run.returncode == 2 and calls == []
    assert run.stderr == ("usage: sh scripts/sync.sh YYYY-MM-DD | --raw YYYY-MM-DD [EARLIER-DAY ...] | "
                          "--items\n")


# ---- publish.sh ----

# The shared files under assets/, one of each kind: the stylesheet, a font, a licence, the card's picture, and the
# barcode scanner's script and its reader (q35).
ASSETS = ("assets/look.0123456789.css", "assets/archivo-text.0123456789.woff2", "assets/OFL-archivo.txt",
          "assets/card.0123456789.png", "assets/scan.0123456789.js", "assets/zxing_reader.0123456789.wasm")
# The word index's files (q50): a node file, a big node's part and the manifest, which goes up last.
WORD_MANIFEST = "search/w/manifest.json"
WORD_FILES = ("search/w/05e9-05d5.json", "search/w/05d7-05dc.0.json", WORD_MANIFEST)


def a_build(tmp_path: Path) -> Path:
    """A shopper build as `tests/test_shop_guard.py` makes one, with the marker and a page or file of every other kind,
    the shared files under assets/ and the word index's files under search/w/ among them, and the bucket
    (`tmp_path / "published"`) as it published that same build."""
    site = a_site(tmp_path)
    for key in ("index.html", "method.html", "basket.html", "browse/index.html", "search/05e9.json", *WORD_FILES):
        (site / key).parent.mkdir(parents=True, exist_ok=True)
        (site / key).write_text("<html></html>")
    (site / "search.js").write_text("")
    for key in ASSETS:
        (site / key).parent.mkdir(parents=True, exist_ok=True)
        (site / key).write_text("")
    (site / MARKER).write_text("")
    a_bucket(tmp_path, site)
    return site


def _publish(tmp_path: Path, site: Path, **env: str) -> tuple[subprocess.CompletedProcess, list[list[str]]]:
    return _run(tmp_path, "publish.sh", **({"SITE_DIR": str(site), "SITE_BUCKET": SITE_BUCKET} | env))


def _uploads(calls: list[list[str]]) -> list[list[str]]:
    return [call for call in calls if call[:2] in (["s3", "sync"], ["cloudfront", "create-invalidation"])]


def _index(calls: list[list[str]], test) -> list[int]:
    return [i for i, call in enumerate(calls) if test(call)]


def test_publish_sh_uploads_a_build_the_check_and_the_guard_pass(tmp_path):
    run, calls = _publish(tmp_path, a_build(tmp_path), P_KEYS="\t".join(PAGES) + "\n")
    assert run.returncode == 0, run.stderr
    assert run.stdout.endswith("published: https://d1example.cloudfront.net/\n")
    assert len(_syncs(calls)) == 12
    assert calls[-2][:2] == ["cloudfront", "create-invalidation"] and "/*" in calls[-2]


def test_publish_sh_deletes_nothing(tmp_path):
    run, calls = _publish(tmp_path, a_build(tmp_path))
    assert run.returncode == 0, run.stderr
    for call in calls:
        assert "--delete" not in call
        assert not (call[0] == "s3" and call[1] in ("rm", "mv"))
        assert not (call[0] == "s3api" and call[1].startswith("delete"))
    for line in _code("publish.sh"):
        assert "--delete" not in line and not re.search(r"\baws s3 (rm|mv)\b|delete-object", line), line


def test_publish_sh_runs_the_check_and_the_guard_before_any_upload(tmp_path):
    lines = _code("publish.sh")
    first_sync = next(i for i, line in enumerate(lines) if "aws s3 sync" in line)
    check = [i for i, line in enumerate(lines) if "-m shopper.check" in line]
    guard = [i for i, line in enumerate(lines) if "-m shopper.guard" in line]
    reads = [i for i, line in enumerate(lines) if re.search(r"aws s3 cp|aws s3api", line)]
    assert len(check) == len(guard) == 1 and len(reads) == 2
    assert check[0] < min(reads) and max(reads) < guard[0] < first_sync

    site = a_build(tmp_path / "passes")
    run, calls = _publish(tmp_path / "passes", site)
    assert run.returncode == 0, run.stderr
    [checked] = _index(calls, lambda call: call[:3] == ["python", "-m", "shopper.check"])
    [guarded] = _index(calls, lambda call: call[:3] == ["python", "-m", "shopper.guard"])
    read = _index(calls, lambda call: call[0] in ("s3", "s3api") and call[1] in ("cp", "list-objects-v2"))
    put = _index(calls, lambda call: call in _uploads(calls))
    assert calls[checked][3] == calls[guarded][3] == str(site)
    assert len(read) == 5 and len(put) == 13   # twelve uploads and the invalidation
    assert checked < min(read) and max(read) < guarded < min(put)

    site = a_build(tmp_path / "check")
    run, calls = _publish(tmp_path / "check", site, CHECK_EXIT="1")
    assert run.returncode == 1 and "the site check failed; nothing uploaded" in run.stderr
    assert not _uploads(calls) and not _index(calls, lambda call: call[:3] == ["python", "-m", "shopper.guard"])

    site = a_build(tmp_path / "guard")
    (site / "p/2000000000046.html").unlink()  # a published product page the build lacks
    run, calls = _publish(tmp_path / "guard", site, P_KEYS="\t".join(PAGES) + "\n")
    assert run.returncode == 1 and "the publish guard failed; nothing uploaded" in run.stderr
    assert "1 published product page is not in the build (p/2000000000046.html)" in run.stderr
    assert not _uploads(calls)


@pytest.mark.parametrize("folder", ["days", "site-days", "forecasts", "scores"])
def test_publish_sh_compares_the_build_with_each_published_folder(tmp_path, folder):
    """The bucket's published records are copied into the folder the guard reads them from: a published file in each
    that the build would replace stops the upload."""
    site = a_build(tmp_path)
    published = tmp_path / "published" / folder
    target = sorted(path for path in published.iterdir() if path.name != "ledger.csv")[0]
    target.write_bytes(b'{"other": 1}' if target.suffix == ".json" else b"other bytes")
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 1 and "the publish guard failed; nothing uploaded" in run.stderr
    assert f"{folder}/{target.name}" in run.stderr
    assert not _uploads(calls)
    [copy] = [call for call in calls if call[:3] == ["s3", "cp", f"s3://{SITE_BUCKET}/{folder}/"]]
    assert copy[4:] == ["--recursive", *PROFILE]


def test_publish_sh_compares_the_build_with_the_published_ledger(tmp_path):
    site = a_build(tmp_path)
    (tmp_path / "published" / LEDGER).write_bytes((site / LEDGER).read_bytes() + b"2026-11-21,ab,2026-11-21T10:00:00Z\n")
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 1 and f"{LEDGER} does not begin with the published ledger" in run.stderr
    assert not _uploads(calls)


@pytest.mark.parametrize(("read", "said"), [(folder, f"the bucket's {folder}/ could not be read")
                                           for folder in ("days", "site-days", "forecasts", "scores")]
                         + [("p", "the bucket's product pages could not be listed")])
def test_publish_sh_stops_on_a_failed_read_of_the_bucket(tmp_path, read, said):
    """A read of the bucket that fails stops the upload by its own test, not by `set -e` alone: taken for an empty
    bucket, it would leave the guard comparing the build with nothing, and a published record could be replaced."""
    run, calls = _publish(tmp_path, a_build(tmp_path), FAIL_READ=read)
    assert run.returncode == 2 and f"{said}; nothing uploaded" in run.stderr
    assert not _uploads(calls) and not _index(calls, lambda call: call[:3] == ["python", "-m", "shopper.guard"])


UPLOAD_ORDER = ["*.csv.gz", "*.csv", "*.json", "*.js", "assets/*.css", "assets/*.woff2", "assets/*.txt", "assets/*.png",
                "assets/*.js", "assets/*.wasm", "*.html", WORD_MANIFEST]


def test_publish_sh_uploads_the_data_files_before_the_pages(tmp_path):
    """The final review's finding 8: the records first (the forecasts and scores files), then the ledger, the day and
    site-day files with the search pieces and the word files, `search.js`, the shared files under assets/ (the
    stylesheet, the fonts, their licences, the front page's card's picture, the barcode scanner's scripts and its
    reader), the pages, and the word index's manifest last (q50), as the site run puts them (`basket.site.upload`), so
    a stop part-way never leaves a live page naming a file not yet up, a changed stylesheet's new name included, nor a
    manifest naming a word file not yet up."""
    run, calls = _publish(tmp_path, a_build(tmp_path))
    assert run.returncode == 0, run.stderr
    assert [_filters(call)[1][1] for call in _syncs(calls)] == UPLOAD_ORDER


@pytest.mark.parametrize("failing", UPLOAD_ORDER)
def test_publish_sh_stops_on_a_failed_upload(tmp_path, failing):
    """The final review's finding 8: an upload that fails stops the script by its own test, not by `set -e` alone,
    with the uploads after it not made and nothing invalidated; the message says what went up. A rerun then passes
    the guard, the files already up being the build's own (the first publish test publishes over a bucket holding
    them)."""
    run, calls = _publish(tmp_path, a_build(tmp_path), FAIL_SYNC=failing)
    assert run.returncode == 1
    assert (f"the upload of {failing} failed: the kinds before it went up, none after it, and nothing was invalidated; "
            "run it again") in run.stderr
    assert [_filters(call)[1][1] for call in _syncs(calls)] == UPLOAD_ORDER[:UPLOAD_ORDER.index(failing) + 1]
    assert not _index(calls, lambda call: call[:2] == ["cloudfront", "create-invalidation"])


def test_publish_sh_refuses_an_earlier_day_over_a_later_published_one(tmp_path):
    """A build whose site/ lacks the later day the bucket holds (a wrong --day, or a folder sync.sh did not fill) is
    refused by the guard before its pages go up over that day's."""
    site = a_build(tmp_path)
    (tmp_path / "published" / NEXT_DAY).write_text((site / sorted((site / "site-days").iterdir())[-1]).read_text())
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 1 and "the publish guard failed; nothing uploaded" in run.stderr
    assert LATER_PUBLISHED in run.stderr
    assert not _uploads(calls)


@pytest.mark.parametrize(("listed", "passes"), [
    ("None\n", True),                                              # an empty prefix, as the CLI prints it
    ("", True),
    ("\t".join(PAGES) + "\n", True),
    ("\t".join(PAGES) + "\tp/2000000000099.html\n", False),        # a published page the build lacks
    ("\t".join(PAGES) + "\nNone\np/2000000000099.html\n", False),  # pages of a listing, a line each
])
def test_publish_sh_gives_the_guard_the_published_product_pages(tmp_path, listed, passes):
    run, calls = _publish(tmp_path, a_build(tmp_path), P_KEYS=listed)
    assert run.returncode == (0 if passes else 1), run.stderr
    assert bool(_uploads(calls)) is passes
    if not passes:
        assert "(p/2000000000099.html)" in run.stderr
    [listing] = [call for call in calls if call[:2] == ["s3api", "list-objects-v2"]]
    assert listing[2:] == ["--bucket", SITE_BUCKET, "--prefix", "p/", "--query", "Contents[].Key", "--output", "text",
                           *PROFILE]


def test_publish_sh_sets_each_content_type_and_cache_control(tmp_path):
    """One allowlisted sync per kind of file, each with its content type as `basket.site.CONTENT_TYPES` gives the site
    run's uploads, and max-age=300; every file the build writes matches one allowlist, its own type's (the stylesheet,
    the fonts, the licences, the card's picture and the barcode scanner's script and reader under assets/ included, the
    scanner's script by assets/*.js alone, and the word index's manifest by its own), and the marker none. The CLI
    matches each filter against the full local path (the source folder put before it), and a filter's * crosses /: so
    the JavaScript upload leaves assets/ out, as the JSON upload leaves the manifest out, each with a third filter."""
    site = a_build(tmp_path)
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 0, run.stderr
    allowlists, kinds = {}, {}
    for call in _syncs(calls):
        assert call[2:4] == [f"{site}/", f"s3://{SITE_BUCKET}/"]
        include = _filters(call)[1][1]
        assert _filters(call)[0] == ("--exclude", "*")
        assert len(_filters(call)) == (3 if include in ("*.json", "*.js") else 2)
        assert call[call.index("--cache-control") + 1] == CACHE_CONTROL
        assert call[-4:] == PROFILE
        allowlists[include] = [(kind, f"{site}/{pattern}") for kind, pattern in _filters(call)]
        kinds[include] = call[call.index("--content-type") + 1]
    assert kinds == {"*.html": CONTENT_TYPES[".html"], "*.json": CONTENT_TYPES[".json"],
                     "*.js": CONTENT_TYPES[".js"], "*.csv": CONTENT_TYPES[".csv"],
                     "*.csv.gz": CONTENT_TYPES[".gz"], "assets/*.css": CONTENT_TYPES[".css"],
                     "assets/*.woff2": CONTENT_TYPES[".woff2"], "assets/*.txt": CONTENT_TYPES[".txt"],
                     "assets/*.png": CONTENT_TYPES[".png"], "assets/*.js": CONTENT_TYPES[".js"],
                     "assets/*.wasm": CONTENT_TYPES[".wasm"], WORD_MANIFEST: CONTENT_TYPES[".json"]}
    files = sorted(path.relative_to(site).as_posix() for path in site.rglob("*") if path.is_file())
    assert {Path(key).suffix for key in files} == set(CONTENT_TYPES) | {""}
    assert set(WORD_FILES) <= set(files)
    for key in files:
        matched = [kinds[include] for include, filters in allowlists.items() if _passes(f"{site}/{key}", filters)]
        assert matched == ([] if key == MARKER else [CONTENT_TYPES[Path(key).suffix]]), key
    for key, include in (("search.js", "*.js"), ("assets/scan.0123456789.js", "assets/*.js")):
        assert [own for own, filters in allowlists.items() if _passes(f"{site}/{key}", filters)] == [include], key


def test_publish_sh_puts_an_asset_only_when_the_bucket_lacks_it(tmp_path):
    """`aws s3 sync` puts a file whose size or time differs, and every build writes the assets afresh; a hashed name
    carries its bytes' hash, so a name the bucket holds is the same file and the same size. So the six asset syncs,
    and no other, go by size alone (`--size-only`): an asset the bucket holds is not put again, and a changed
    stylesheet's new name, which the bucket lacks, goes up. Every other file goes by size and time, as before."""
    run, calls = _publish(tmp_path, a_build(tmp_path))
    assert run.returncode == 0, run.stderr
    sized = [_filters(call)[1][1] for call in _syncs(calls) if "--size-only" in call]
    assert sized == ["assets/*.css", "assets/*.woff2", "assets/*.txt", "assets/*.png", "assets/*.js", "assets/*.wasm"]


def test_publish_sh_puts_the_word_manifest_last(tmp_path):
    """The word index's manifest names its word files, so it goes up last, alone, after the pages, the last upload
    before the invalidation: the JSON upload leaves it out (its include, then its exclude: the last filter that
    matches decides) and puts every other word file, before any page."""
    site = a_build(tmp_path)
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 0, run.stderr
    syncs = _syncs(calls)
    [json_sync] = [call for call in syncs if _filters(call)[1] == ("--include", "*.json")]
    assert _filters(json_sync) == [("--exclude", "*"), ("--include", "*.json"), ("--exclude", WORD_MANIFEST)]
    full = [(kind, f"{site}/{pattern}") for kind, pattern in _filters(json_sync)]
    assert [_passes(f"{site}/{key}", full) for key in WORD_FILES] == [True, True, False]
    *_, pages, manifest = syncs
    assert _filters(pages)[1] == ("--include", "*.html")
    assert _filters(manifest) == [("--exclude", "*"), ("--include", WORD_MANIFEST)]
    assert manifest[manifest.index("--content-type") + 1] == CONTENT_TYPES[".json"]
    uploads = _uploads(calls)
    assert uploads[-2] == manifest and uploads[-1][:2] == ["cloudfront", "create-invalidation"]


@pytest.mark.parametrize("marker", [None, ".basket-site"])
def test_publish_sh_needs_the_shopper_marker(tmp_path, marker):
    site = a_build(tmp_path)
    (site / MARKER).unlink()
    if marker:
        (site / marker).write_text("")
    run, calls = _publish(tmp_path, site)
    assert run.returncode == 1
    assert run.stderr == f"{site} has no {MARKER} marker, so it is not a shopper site build; nothing uploaded\n"
    assert calls == [["sts", "get-caller-identity", "--profile", "flights-sam", "--query", "Arn", "--output", "text"]]


@pytest.mark.parametrize(("env", "said"), [
    ({"IDENTITY": OTHER_ARN}, f"profile flights-sam is {OTHER_ARN}, not {ARN}; nothing uploaded"),
    ({"SITE_BUCKET": ARCHIVE}, f"stack output SiteBucketName is '{ARCHIVE}'"),
    ({"SITE_BUCKET": "il-grocery-prices-site-sitebucket-"}, "not a il-grocery-prices-site-sitebucket-* bucket"),
    ({"DISTRIBUTION": ""}, "stack output SiteDistributionId is ''"),
    ({"DISTRIBUTION": "None"}, "stack output SiteDistributionId is 'None'"),
])
def test_publish_sh_uploads_nothing_to_another_account_bucket_or_distribution(tmp_path, env, said):
    run, calls = _publish(tmp_path, a_build(tmp_path), **env)
    assert run.returncode == 1 and said in run.stderr and "nothing uploaded" in run.stderr
    assert not [call for call in calls if call[0] in ("s3", "s3api", "cloudfront")]


def test_publish_sh_refuses_a_site_path_its_filters_would_misread(tmp_path):
    odd = a_build(tmp_path).rename(tmp_path / "site[1]")
    run, calls = _publish(tmp_path, odd)
    assert run.returncode == 1 and "has [, ], ? or *" in run.stderr
    assert [call[0] for call in calls] == ["sts"]


# ---- both scripts: the user they expect ----

IDENTITY_CHECK = ["sts", "get-caller-identity", "--profile", "flights-sam", "--query", "Arn", "--output", "text"]
NOTHING = {"sync.sh": "nothing synced", "publish.sh": "nothing uploaded"}


def _copy(tmp_path: Path, script: str, local_env: str | None) -> Path:
    """A copy of `script` in a `scripts/` folder of its own, beside a `local.env` holding `local_env` (none when None):
    the repo's own `scripts/local.env` is never read or written by a test. Beside the `scripts/` folder, `src/` is a
    link to the repo's, the code publish.sh's guard runs (`PYTHONPATH=src`, from the folder above its own)."""
    folder = tmp_path / "copy" / "scripts"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / script).write_text((ROOT / "scripts" / script).read_text())
    if local_env is not None:
        (folder / "local.env").write_text(local_env)
    if not (folder.parent / "src").is_symlink():
        (folder.parent / "src").symlink_to(ROOT / "src", target_is_directory=True)
    return folder / script


def _checked(tmp_path: Path, script: str, local_env: str | None = None,
             **env: str | None) -> tuple[subprocess.CompletedProcess, list[list[str]], bool]:
    """Run a copy of `script` (beside `local_env`) one step past its identity check: sync.sh to its end, the stand-in
    answering every read, and publish.sh to the marker an empty folder lacks. The run, its calls, and whether the
    identity check passed."""
    path = _copy(tmp_path, script, local_env)
    if script == "sync.sh":
        run, calls = _run(tmp_path, path, "2026-11-07", **env)
        return run, calls, run.returncode == 0
    empty = tmp_path / "empty"
    empty.mkdir(exist_ok=True)
    run, calls = _run(tmp_path, path, **({"SITE_DIR": str(empty)} | env))
    marker = f"{empty} has no {MARKER} marker, so it is not a shopper site build; nothing uploaded\n"
    return run, calls, run.stderr == marker


@pytest.mark.parametrize("script", NOTHING)
def test_the_user_expected_is_taken_from_the_environment_first(tmp_path, script):
    run, calls, passed = _checked(tmp_path, script, f"GROCERY_AWS_ARN={OTHER_ARN}\n")
    assert passed, run.stderr
    assert calls[0] == IDENTITY_CHECK


@pytest.mark.parametrize("script", NOTHING)
@pytest.mark.parametrize("given", [None, ""])
def test_the_user_expected_is_read_from_scripts_local_env(tmp_path, script, given):
    """With no `GROCERY_AWS_ARN` in the environment (or an empty one), the script reads it from `scripts/local.env`
    beside it, and compares the identity with that file's value."""
    local = f"# a comment, as the example has\nGROCERY_AWS_ARN={ARN}\n"
    run, calls, passed = _checked(tmp_path / "same", script, local, GROCERY_AWS_ARN=given)
    assert passed, run.stderr
    run, calls, passed = _checked(tmp_path / "other", script, local, GROCERY_AWS_ARN=given, IDENTITY=OTHER_ARN)
    assert not passed and run.returncode == 1
    assert run.stderr == f"profile flights-sam is {OTHER_ARN}, not {ARN}; {NOTHING[script]}\n"


@pytest.mark.parametrize("script", NOTHING)
def test_scripts_local_env_sets_nothing_but_the_user_expected(tmp_path, script):
    """Only `GROCERY_AWS_ARN` is taken from `scripts/local.env`: a line there setting the profile, or sync.sh's day,
    changes nothing the script asks of AWS (a file sourced whole would set them all)."""
    run, calls, passed = _checked(tmp_path, script, f"GROCERY_AWS_ARN={ARN}\nPROFILE=other\nday=2026-01-01\n",
                                  GROCERY_AWS_ARN=None)
    assert passed, run.stderr
    assert calls[0] == IDENTITY_CHECK
    assert not [call for call in calls if "other" in call or any("2026-01-01" in arg for arg in call)]


@pytest.mark.parametrize("script", NOTHING)
@pytest.mark.parametrize(("given", "local_env"), [(None, None), ("", None), (None, "# no value here\n"),
                                                  (None, "GROCERY_AWS_ARN=\n")])
def test_with_no_user_expected_a_script_asks_nothing_of_aws(tmp_path, script, given, local_env):
    run, calls, passed = _checked(tmp_path, script, local_env, GROCERY_AWS_ARN=given)
    assert run.returncode == 1
    assert run.stderr == ("GROCERY_AWS_ARN is not set: put your deploy user's ARN in scripts/local.env (a copy of "
                          f"scripts/local.env.example) or in the environment; {NOTHING[script]}\n")
    assert calls == []


@pytest.mark.parametrize("script", NOTHING)
def test_under_another_user_a_script_stops_after_the_identity_check(tmp_path, script):
    """The refusal names the user found and the one expected, and nothing else: no account the repo would hold."""
    run, calls, passed = _checked(tmp_path, script, IDENTITY=OTHER_ARN)
    assert run.returncode == 1
    assert run.stderr == f"profile flights-sam is {OTHER_ARN}, not {ARN}; {NOTHING[script]}\n"
    assert calls == [IDENTITY_CHECK]


def test_scripts_local_env_is_ignored_and_its_example_holds_no_real_user():
    """`scripts/local.env` holds the reader's own user, so git ignores it; the example committed beside it sets the
    one variable, to a made-up user."""
    ignored = subprocess.run(["git", "check-ignore", "-q", "scripts/local.env"], cwd=ROOT)
    assert ignored.returncode == 0
    lines = (ROOT / "scripts" / "local.env.example").read_text().splitlines()
    assert [line for line in lines if not line.startswith("#")] == [
        "GROCERY_AWS_ARN=arn:aws:iam::123456789012:user/your-user"]
