"""Pin the deploy settings the collector's safety depends on (template.yaml), and keep the operations
doc's commands in step with them and with the basket function's schedules (docs/operations.md).

cfn-lint (run in CI) checks the template is valid CloudFormation and SAM; it cannot know that a
schedule must run in Israel time, that the bucket must keep what it holds, or that the role must
never delete, so those settings are asserted here. The template is read with cfn-lint's decoder,
which understands the CloudFormation tags (!Ref, !Sub, !GetAtt).
"""
import json
import re
import urllib.parse
from collections import Counter
from datetime import date
from pathlib import Path

import pytest
from cfnlint.decode import decode

from basket import handler as basket_handler
from basket.chains import SLUGS as BASKET_SLUGS
from collector import handler, store
from collector.chains import CHAINS
from collector.http import check_user_agent

ROOT = Path(__file__).parent.parent
TEMPLATE = ROOT / "template.yaml"
OPERATIONS = ROOT / "docs" / "operations.md"

ISRAEL = "Asia/Jerusalem"
# EventBridge Scheduler's cron: minutes, hours, day of month, month, day of week, year. Every
# schedule runs once a day, every day.
DAILY = re.compile(r"cron\((?P<minute>[0-9]{1,2}) (?P<hour>[0-9]{1,2}) \* \* \? \*\)")

# Rulings R7 and R30 (the controller's ledger), as amended by the owner on 2026-11-01: Shufersal's
# invocations start 15 minutes apart, Lambda's longest run, so one chain never gets two requests at
# once; the three NCR chains', which share one portal host, start at least 15 minutes apart, so their
# sessions never overlap (R30).
# Shufersal collects its store list and full files only, one kind an invocation, each full kind twice in
# the morning (the second run carries on where the first stopped) and once at the retry. Rami Levy collects its
# store list and full files only too, all three in each of four main runs (06:33, 07:33, 08:48 and 10:33), each
# carrying on where the one before stopped, since a slow morning needs the time (docs/rami-levy-morning.md,
# section 2). A retry run starts three hours after the first main run of its kinds; the check starts 15 minutes
# after the last retry run can have finished (11:18 + 15 + 15 min). The three other chains fetch all five kinds in
# one run.
# Then the update-file polls (docs/update-files.md, section 2): Rami Levy, Yochananof, Osher Ad and Carrefour read
# their update kinds every two hours from 12:20 and once more at 23:20, the three NCR chains 15 minutes apart on
# their shared host and Carrefour after them, none while the basket's extractions run, on a switch of their own
# (PollScheduleState). Shufersal's update kinds are read in passes, three a day for each kind, each pass two runs 15
# minutes apart, the second carrying on where the first stopped (section 3), one kind an invocation: Promo at 10:30,
# 15:10 and 20:10, Price half an hour after it. The first pass starts once Shufersal's last retry run can have ended
# (10:15 + 15 min) and ends before the check; a Shufersal run and one of the other chains' polls can be in flight
# together, never three polls.
SCHEDULES = {
    "MainShufersalStores": ("06:30", {"mode": "main", "chain": "shufersal", "kinds": ["Stores"]}),
    "MainRamiLevy": ("06:33", {"mode": "main", "chain": "ramilevy"}),
    "MainRamiLevyAgain0733": ("07:33", {"mode": "main", "chain": "ramilevy"}),
    "MainRamiLevyAgain0848": ("08:48", {"mode": "main", "chain": "ramilevy"}),
    "MainRamiLevyAgain1033": ("10:33", {"mode": "main", "chain": "ramilevy"}),
    "MainCarrefour": ("06:39", {"mode": "main", "chain": "carrefour"}),
    "MainShufersalPrices": ("06:45", {"mode": "main", "chain": "shufersal", "kinds": ["PriceFull"]}),
    "MainOsherAd": ("08:18", {"mode": "main", "chain": "osherad"}),
    "MainShufersalPricesAgain": ("07:00", {"mode": "main", "chain": "shufersal", "kinds": ["PriceFull"]}),
    "MainYochananof": ("07:03", {"mode": "main", "chain": "yochananof"}),
    "MainShufersalPromos": ("07:15", {"mode": "main", "chain": "shufersal", "kinds": ["PromoFull"]}),
    "MainShufersalPromosAgain": ("07:30", {"mode": "main", "chain": "shufersal", "kinds": ["PromoFull"]}),
    "RetryShufersalStores": ("09:30", {"mode": "retry", "chain": "shufersal", "kinds": ["Stores"]}),
    "RetryRamiLevy": ("09:33", {"mode": "retry", "chain": "ramilevy"}),
    "RetryCarrefour": ("09:39", {"mode": "retry", "chain": "carrefour"}),
    "RetryShufersalPrices": ("09:45", {"mode": "retry", "chain": "shufersal", "kinds": ["PriceFull"]}),
    "RetryOsherAd": ("11:18", {"mode": "retry", "chain": "osherad"}),
    "RetryYochananof": ("10:03", {"mode": "retry", "chain": "yochananof"}),
    "RetryShufersalPromos": ("10:15", {"mode": "retry", "chain": "shufersal", "kinds": ["PromoFull"]}),
    "Check": ("11:48", {"mode": "check"}),
    "PollRamiLevy1220": ("12:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof1235": ("12:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd1250": ("12:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour1305": ("13:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy1420": ("14:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof1435": ("14:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd1450": ("14:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour1505": ("15:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy1620": ("16:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof1635": ("16:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd1650": ("16:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour1705": ("17:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy1820": ("18:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof1835": ("18:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd1850": ("18:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour1905": ("19:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy2020": ("20:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof2035": ("20:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd2050": ("20:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour2105": ("21:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy2220": ("22:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof2235": ("22:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd2250": ("22:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollCarrefour2305": ("23:05", {"mode": "poll", "chain": "carrefour", "kinds": ["Price", "Promo"]}),
    "PollRamiLevy2320": ("23:20", {"mode": "poll", "chain": "ramilevy", "kinds": ["Price", "Promo"]}),
    "PollYochananof2335": ("23:35", {"mode": "poll", "chain": "yochananof", "kinds": ["Price", "Promo"]}),
    "PollOsherAd2350": ("23:50", {"mode": "poll", "chain": "osherad", "kinds": ["Price", "Promo"]}),
    "PollShufersalPromos1030": ("10:30", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPromos1045": ("10:45", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPrices1100": ("11:00", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
    "PollShufersalPrices1115": ("11:15", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
    "PollShufersalPromos1510": ("15:10", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPromos1525": ("15:25", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPrices1540": ("15:40", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
    "PollShufersalPrices1555": ("15:55", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
    "PollShufersalPromos2010": ("20:10", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPromos2025": ("20:25", {"mode": "poll", "chain": "shufersal", "kinds": ["Promo"]}),
    "PollShufersalPrices2040": ("20:40", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
    "PollShufersalPrices2055": ("20:55", {"mode": "poll", "chain": "shufersal", "kinds": ["Price"]}),
}
CHECK_MARGIN = 15  # minutes after the last retry run can have finished
SHUFERSAL_RUNS = {"main": [["Stores"], ["PriceFull"], ["PriceFull"], ["PromoFull"], ["PromoFull"]],
                  "retry": [["Stores"], ["PriceFull"], ["PromoFull"]]}
# Each chain's morning runs by mode, each run as the kinds its event names, None meaning no kinds: the chain's.
MORNING_RUNS = {"main": {"shufersal": SHUFERSAL_RUNS["main"], "ramilevy": [None] * 4,
                         "osherad": [None], "carrefour": [None], "yochananof": [None]},
                "retry": {"shufersal": SHUFERSAL_RUNS["retry"], "ramilevy": [None],
                          "osherad": [None], "carrefour": [None], "yochananof": [None]}}


@pytest.fixture(scope="module")
def template():
    decoded, matches = decode(str(TEMPLATE))
    assert not matches, matches
    return decoded


@pytest.fixture(scope="module")
def resources(template):
    return template["Resources"]


@pytest.fixture(scope="module")
def function(resources):
    return resources["CollectorFunction"]["Properties"]


@pytest.fixture(scope="module")
def statements(function):
    return function["Policies"][0]["Statement"]


def _daily(function) -> dict:
    """Each of the function's schedules: its start, in minutes after Israel midnight, and its event."""
    found = {}
    for name, event in function["Events"].items():
        assert event["Type"] == "ScheduleV2", name
        expression = event["Properties"]["ScheduleExpression"]
        daily = DAILY.fullmatch(expression)
        assert daily, f"{name}: {expression} is not a once-a-day cron"
        found[name] = (int(daily["hour"]) * 60 + int(daily["minute"]), json.loads(event["Properties"]["Input"]))
    return found


@pytest.fixture(scope="module")
def schedules(function):
    """The collector's schedules: each one's start, in minutes after Israel midnight, and its event."""
    return _daily(function)


@pytest.fixture(scope="module")
def basket_schedules(resources):
    """The basket function's schedules, the same way (tests/test_basket_template.py pins them)."""
    return _daily(resources["BasketFunction"]["Properties"])


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def _actions(statement) -> list[str]:
    action = statement["Action"]
    return [action] if isinstance(action, str) else list(action)


def _resources(statement) -> list:
    resource = statement["Resource"]
    return [resource] if not isinstance(resource, list) else list(resource)


def _prefix(key: str) -> dict:
    """The role's resource for every key under `key`'s first path segment."""
    return {"Fn::Sub": "${ArchiveBucket.Arn}/" + key.split("/", 1)[0] + "/*"}


# --- the stack ---


def test_the_stack_holds_only_its_seven_resources(resources):
    """Nothing else in the stack may hold permissions on the bucket (a bucket policy, another role); the basket
    function's role is pinned in tests/test_basket_template.py."""
    assert {name: resource["Type"] for name, resource in resources.items()} == {
        "ArchiveBucket": "AWS::S3::Bucket",
        "CollectorFunction": "AWS::Serverless::Function",
        "CollectorLogs": "AWS::Logs::LogGroup",
        "AlertTopic": "AWS::SNS::Topic",
        "DuckDbLayer": "AWS::Serverless::LayerVersion",
        "BasketLogs": "AWS::Logs::LogGroup",
        "BasketFunction": "AWS::Serverless::Function",
    }


def test_outputs_name_the_bucket_and_the_functions(template):
    """docs/operations.md reads the bucket's and the collector's names from the stack's outputs; the basket
    function's is for its manual runs."""
    assert template["Outputs"] == {
        "ArchiveBucketName": {"Value": {"Ref": "ArchiveBucket"}},
        "CollectorFunctionName": {"Value": {"Ref": "CollectorFunction"}},
        "BasketFunctionName": {"Value": {"Ref": "BasketFunction"}},
    }


# --- the bucket ---


def test_bucket_is_locked_kept_private_and_encrypted(resources):
    bucket = resources["ArchiveBucket"]
    props = bucket["Properties"]
    assert bucket["DeletionPolicy"] == "Retain"
    assert bucket["UpdateReplacePolicy"] == "Retain"
    assert props["ObjectLockEnabled"] is True
    assert props["VersioningConfiguration"] == {"Status": "Enabled"}
    assert props["OwnershipControls"] == {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]}
    assert props["BucketEncryption"] == {
        "ServerSideEncryptionConfiguration": [{"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]}


def test_bucket_blocks_all_four_kinds_of_public_access(resources):
    assert resources["ArchiveBucket"]["Properties"]["PublicAccessBlockConfiguration"] == {
        "BlockPublicAcls": True, "BlockPublicPolicy": True, "IgnorePublicAcls": True, "RestrictPublicBuckets": True}


def test_bucket_has_no_default_retention(resources):
    """Retention is set per object by the code; a bucket default would lock the state files too."""
    assert "ObjectLockConfiguration" not in resources["ArchiveBucket"]["Properties"]


# --- the function ---


def test_function_runs_the_handler_on_python_313_arm64(function):
    assert function["CodeUri"] == "src/"
    assert function["Handler"] == "collector.handler.handler"
    assert callable(handler.handler)
    assert function["Runtime"] == "python3.13"
    assert function["Architectures"] == ["arm64"]


def test_function_has_512_mb_and_lambdas_longest_run(function):
    assert function["MemorySize"] == 512
    assert function["Timeout"] == 900


def test_lambda_never_retries_a_failed_run(function):
    """Scheduler invokes asynchronously, and Lambda would otherwise run a failed invocation twice
    more; the retry run is the real retry."""
    assert function["EventInvokeConfig"] == {"MaximumRetryAttempts": 0}


def test_environment_is_what_the_handler_reads(function, resources):
    """Ruling R5: the names Config.from_env reads, and the ten-year retention the store uses."""
    variables = function["Environment"]["Variables"]
    assert set(variables) == set(handler.REQUIRED) | {"RETENTION_DAYS"}
    assert variables == {
        "BUCKET": {"Ref": "ArchiveBucket"},
        "USER_AGENT": {"Ref": "UserAgent"},
        "ALERT_TOPIC_ARN": {"Ref": "AlertTopic"},
        "HEALTHCHECK_URL": {"Ref": "HealthcheckUrl"},
        "RETENTION_DAYS": "3650",
        "POLL_SCHEDULE_STATE": {"Ref": "PollScheduleState"},
    }
    assert variables["RETENTION_DAYS"] == str(store.RETENTION_DAYS)


def test_logs_go_to_a_group_created_first(function, resources):
    """Created before the function, under its own name, so the first run cannot race CloudFormation
    by creating /aws/lambda/<name> with no retention."""
    assert function["LoggingConfig"] == {"LogGroup": {"Ref": "CollectorLogs"}}
    assert resources["CollectorLogs"]["Properties"] == {
        "LogGroupName": {"Fn::Sub": "/${AWS::StackName}/collector"}, "RetentionInDays": 30}


# --- the role ---


def test_role_is_one_inline_policy(function):
    """No managed policy (AmazonS3FullAccess, a SAM policy template) can widen what the role may do."""
    assert len(function["Policies"]) == 1
    assert set(function["Policies"][0]) == {"Statement"}


def test_role_cannot_delete_bypass_the_lock_or_change_the_bucket(statements):
    actions = [action for statement in statements for action in _actions(statement)]
    assert not [a for a in actions if a.lower().startswith("s3:delete")]
    assert not [a for a in actions if "bypassgovernanceretention" in a.lower()]
    assert not [a for a in actions if a.lower().startswith("s3:putbucket")]
    assert not [a for a in actions if "*" in a]
    assert {statement["Effect"] for statement in statements} == {"Allow"}


def test_role_grants_exactly_what_the_code_does(statements):
    """Locked puts (each sets its retain-until date; S3 requires s3:PutObjectRetention to place a
    retention configuration) under raw/, manifests/ and checks/; reads there too (the check reads manifests and store lists, a
    taken key is compared through head_object, which needs s3:GetObject); plain reads and writes of
    state/; a list of the bucket; the alert email."""
    stored = [{"Fn::Sub": "${ArchiveBucket.Arn}/raw/*"}, {"Fn::Sub": "${ArchiveBucket.Arn}/manifests/*"},
              {"Fn::Sub": "${ArchiveBucket.Arn}/checks/*"}]
    by_sid = {statement["Sid"]: (sorted(_actions(statement)), _resources(statement)) for statement in statements}
    assert by_sid == {
        "WriteOnceLocked": (["s3:PutObject", "s3:PutObjectRetention"], stored),
        "ReadStored": (["s3:GetObject"], stored),
        "ReadWriteState": (["s3:GetObject", "s3:PutObject"], [{"Fn::Sub": "${ArchiveBucket.Arn}/state/*"}]),
        "ListBucketSoMissingKeyIs404": (["s3:ListBucket"], [{"Fn::GetAtt": ["ArchiveBucket", "Arn"]}]),
        "EmailAlerts": (["sns:Publish"], [{"Ref": "AlertTopic"}]),
    }
    assert not [statement for statement in statements if "Condition" in statement]


def test_role_prefixes_are_the_stores_keys(statements):
    """The prefixes the role names are the ones the code writes under."""
    day = date(2026, 11, 1)
    by_sid = {statement["Sid"]: _resources(statement) for statement in statements}
    locked = [store.raw_key("shufersal", day, "x"), store.manifest_key(day, "shufersal", "r"), store.check_key(day, "r")]
    assert by_sid["WriteOnceLocked"] == [_prefix(key) for key in locked]
    assert by_sid["ReadWriteState"] == [_prefix(store.state_key("shufersal"))]


# --- the alerts ---


def test_alerts_go_to_one_email_subscription(resources):
    assert resources["AlertTopic"]["Properties"] == {
        "Subscription": [{"Protocol": "email", "Endpoint": {"Ref": "AlertEmail"}}]}


# --- the parameters ---


def test_parameters_are_the_nine_and_only_the_three_switches_have_defaults(template):
    """The User-Agent, the email, the two ping URLs and the site's bucket and distribution are given at deploy;
    none of them is in the repo."""
    parameters = template["Parameters"]
    assert set(parameters) == {"UserAgent", "AlertEmail", "HealthcheckUrl", "ScheduleState", "PollScheduleState",
                               "SiteBucketName", "SiteDistributionId", "BasketHealthcheckUrl", "BasketScheduleState"}
    assert sorted(name for name, parameter in parameters.items() if "Default" in parameter) == [
        "BasketScheduleState", "PollScheduleState", "ScheduleState"]


def test_schedules_start_switched_off(template):
    parameter = template["Parameters"]["ScheduleState"]
    assert parameter["Default"] == "DISABLED"
    assert sorted(parameter["AllowedValues"]) == ["DISABLED", "ENABLED"]


def test_polls_start_switched_off(template):
    """The polls have a switch of their own (docs/update-files.md, section 7): the morning keeps running while the
    polls are tested, and the owner can pause them alone. Its values are the ones the handler reads."""
    parameter = template["Parameters"]["PollScheduleState"]
    assert parameter["Default"] == "DISABLED"
    assert sorted(parameter["AllowedValues"]) == ["DISABLED", "ENABLED"] == sorted(handler.POLL_STATES)


def test_user_agent_needs_the_project_url_and_an_email(template):
    """CloudFormation matches AllowedPattern against the whole value, as re.fullmatch does."""
    pattern = template["Parameters"]["UserAgent"]["AllowedPattern"]
    good = "il-grocery-prices/0.1.0 (+https://github.com/x/il-grocery-prices; me@example.org)"
    assert re.fullmatch(pattern, good)
    assert check_user_agent(good) == good  # the code takes what the deploy takes
    assert not re.fullmatch(pattern, "il-grocery-prices/0.1.0")  # what a space-split override leaves
    assert not re.fullmatch(pattern, "il-grocery-prices/0.1.0 (me@example.org)")
    assert not re.fullmatch(pattern, "il-grocery-prices/0.1.0 (+http://github.com/x/y; me@example.org)")
    assert not re.fullmatch(pattern, "il-grocery-prices/0.1.0 (+https://github.com/x/y)")


def test_health_check_url_is_a_hidden_healthchecks_ping_url(template):
    parameter = template["Parameters"]["HealthcheckUrl"]
    assert parameter["NoEcho"] is True
    pattern = parameter["AllowedPattern"]
    assert re.fullmatch(pattern, "https://hc-ping.com/0f3e2d1c-5b4a-4c3d-9e8f-7a6b5c4d3e2f")
    assert re.fullmatch(pattern, "https://hc-ping.com/AbCdEfGhIjKlMnOpQrStUv/il-grocery-prices")
    for bad in ("", "https://hc-ping.com/", "http://hc-ping.com/0f3e2d1c", "https://example.org/0f3e2d1c",
                "https://hc-ping.com.example.org/0f3e2d1c", "https://hc-ping.com/0f3e2d1c?x=1", "<url>"):
        assert not re.fullmatch(pattern, bad), bad


# --- the schedules ---


def test_schedules_are_rulings_r7_and_r30(schedules):
    assert schedules == {name: (_minutes(clock), event) for name, (clock, event) in SCHEDULES.items()}


def test_every_schedule_runs_on_time_in_israel_and_follows_the_switch(function):
    """Asia/Jerusalem, so daylight saving moves the runs with the shops; no flexible window, so the
    15-minute spacing holds; no Scheduler retries; on or off with its switch, never on its own: a poll with
    PollScheduleState, so the morning keeps running while the polls are tested and the polls can be paused alone
    (docs/update-files.md, section 7), every other schedule with ScheduleState.
    The property names are pinned too: cfn-lint 1.57 lets a misspelled ScheduleV2 property through
    (and YAML reads an unquoted OFF as false)."""
    switches = set()
    for name, event in function["Events"].items():
        properties = event["Properties"]
        assert set(properties) == {"ScheduleExpression", "ScheduleExpressionTimezone", "Input", "State",
                                   "FlexibleTimeWindow", "RetryPolicy"}, name
        assert properties["ScheduleExpressionTimezone"] == ISRAEL, name
        switch = "PollScheduleState" if json.loads(properties["Input"])["mode"] == "poll" else "ScheduleState"
        assert properties["State"] == {"Ref": switch}, name
        switches.add(switch)
        assert properties["FlexibleTimeWindow"] == {"Mode": "OFF"}, name
        assert properties["RetryPolicy"] == {"MaximumRetryAttempts": 0}, name
    assert switches == {"ScheduleState", "PollScheduleState"}


def test_no_two_schedules_share_a_start_minute(schedules):
    starts = [start for start, _ in schedules.values()]
    assert len(starts) == len(set(starts))


def test_every_event_is_one_the_handler_takes(schedules):
    """A main or retry run asks for some of the kinds its chain collects, or none (the chain's); a poll names its
    kinds, some of the update kinds its chain polls (the handler refuses a poll without them, and the run loop one
    of any other kind)."""
    for name, (_, event) in schedules.items():
        assert event["mode"] in ("main", "retry", "poll", "check"), name
        if event["mode"] == "check":
            assert event == {"mode": "check"}, name
            continue
        assert event["chain"] in CHAINS, name
        if event["mode"] == "poll":
            assert event.get("kinds"), name
            assert set(event["kinds"]) <= set(CHAINS[event["chain"]].polled), name
        else:
            chain = CHAINS[event["chain"]]
            assert set(event.get("kinds", chain.kinds)) <= set(chain.kinds), name


def _runs(runs: list) -> Counter:
    """A chain's runs in any order, each as the kinds its event names (None: none named): counted, not sorted, since
    sorted() cannot order None against None."""
    return Counter(None if kinds is None else tuple(kinds) for kinds in runs)


@pytest.mark.parametrize("mode", ["main", "retry"])
def test_each_chain_has_runs_of_each_mode_over_the_kinds_it_collects(schedules, mode):
    """Ruling R4: the check fails a chain whose retry runs do not together cover the kinds it collects.
    Shufersal runs one kind an invocation, each full kind twice in the morning; Rami Levy runs four times in the
    morning and once at the retry, with no kinds (docs/rami-levy-morning.md, section 2); the others run once each,
    with no kinds. A run with no kinds takes the chain's (the handler's default)."""
    assert set(MORNING_RUNS[mode]) == set(CHAINS)
    groups = {slug: [] for slug in CHAINS}
    for _, event in schedules.values():
        if event["mode"] == mode:
            groups[event["chain"]].append(event.get("kinds"))
    for slug, kinds in groups.items():
        assert _runs(kinds) == _runs(MORNING_RUNS[mode][slug]), slug
        chain = CHAINS[slug].kinds
        assert {kind for group in kinds for kind in (chain if group is None else group)} == set(chain), slug


def test_retry_runs_start_three_hours_after_the_first_main_run_of_their_kinds(schedules):
    mains = {}
    for start, event in sorted(schedules.values(), key=lambda schedule: schedule[0]):
        if event["mode"] == "main":
            mains.setdefault((event["chain"], tuple(event.get("kinds", ()))), start)
    retries = {(event["chain"], tuple(event.get("kinds", ()))): start
               for start, event in schedules.values() if event["mode"] == "retry"}
    assert set(retries) == set(mains)
    assert {key: retries[key] - mains[key] for key in mains} == {key: 180 for key in mains}


def test_one_chain_never_runs_twice_at_once(schedules, function):
    """A chain's invocations start at least Lambda's timeout apart, so one has ended before the next
    starts: one request at a time per chain."""
    longest = function["Timeout"] / 60
    starts = {}
    for start, event in schedules.values():
        if event["mode"] != "check":
            starts.setdefault(event["chain"], []).append(start)
    for slug, times in starts.items():
        times.sort()
        assert all(later - earlier >= longest for earlier, later in zip(times, times[1:])), (slug, times)


def test_one_portal_host_never_serves_two_runs_at_once(schedules, function):
    """Ruling R30: chains on one portal host (the three NCR chains on url.publishedprices.co.il)
    start at least Lambda's timeout apart, whatever their mode, so their sessions never overlap."""
    longest = function["Timeout"] / 60
    hosts = {slug: urllib.parse.urlsplit(chain.base_url).netloc for slug, chain in CHAINS.items()}
    assert len(set(hosts.values())) < len(hosts)  # some chains do share a host
    starts = {}
    for start, event in schedules.values():
        if event["mode"] != "check":
            starts.setdefault(hosts[event["chain"]], []).append(start)
    for host, times in starts.items():
        times.sort()
        assert all(later - earlier >= longest for earlier, later in zip(times, times[1:])), (host, times)


def test_one_check_after_the_last_retry_run_can_have_finished(schedules, function):
    """The check judges the morning from its main and retry runs (docs/update-files.md, section 5), so it waits for
    those alone: the polls run on to 23:50, and the day before's are judged the next morning."""
    checks = [start for start, event in schedules.values() if event["mode"] == "check"]
    runs = [start for start, event in schedules.values() if event["mode"] in ("main", "retry")]
    assert len(checks) == 1
    # 15 minutes more than the last retry run can take, for its manifest write and the schedulers'
    # start-up lag: with none, a slow last retry can still be writing when the check reads (review,
    # 2026-11-01).
    assert checks[0] >= max(runs) + function["Timeout"] / 60 + CHECK_MARGIN
    assert checks[0] < 24 * 60  # the same Israel day as the runs it checks


def test_no_poll_is_in_flight_while_the_extractions_run(schedules, basket_schedules, function, resources):
    """docs/update-files.md, "Anti-goals" and section 6: the basket's five extractions start together at 12:03 and
    can run to 12:18, and no poll is in flight meanwhile: each poll ends before they start or starts once they can
    have ended. The basket run at 12:33 is not held to it: it can overlap Rami Levy's 12:20 poll, which the design
    accepts (section 2), and, with the basket function's 900 s, Yochananof's 12:35 poll: two runs of different
    functions on different hosts each time. The spacing is the design's, written when the account's Lambda quota in
    il-central-1 read 5, and kept as approved though it read 400 on 2026-11-07 (`aws lambda get-account-settings`)."""
    poll_longest = function["Timeout"] / 60
    extract_longest = resources["BasketFunction"]["Properties"]["Timeout"] / 60
    extractions = {start for start, event in basket_schedules.values() if event["mode"] == "extract"}
    polls = [start for start, event in schedules.values() if event["mode"] == "poll"]
    assert extractions and polls
    for extraction in extractions:
        for poll in polls:
            assert poll + poll_longest <= extraction or poll >= extraction + extract_longest, (poll, extraction)


def test_the_chains_that_poll_are_the_chains_with_update_kinds(schedules):
    """The chains the poll schedules name are the chains whose `polled` is set: a chain given `polled` with no polls
    scheduled, or polls of a chain the handler would refuse them for, cannot be deployed. Each polls both update
    kinds (docs/update-files.md, section 1): the four quick chains both in every poll, Shufersal one kind a run, its
    runs together both."""
    polled = {}
    for _, event in schedules.values():
        if event["mode"] == "poll":
            polled.setdefault(event["chain"], set()).update(event["kinds"])
    assert set(polled) == {slug for slug, chain in CHAINS.items() if chain.polled}
    for slug, kinds in polled.items():
        assert CHAINS[slug].polled == ("Price", "Promo"), slug
        assert kinds == {"Price", "Promo"}, slug


def test_at_most_two_polls_are_in_flight_at_once(schedules, function):
    """docs/update-files.md, "Anti-goals" and section 2: at any moment at most two polls are in flight, a Shufersal run
    and one of the other four chains' polls. So for every poll start, at most one other poll started less than a
    run's longest before it; one started exactly that long before has ended (Shufersal's 20:10 run when its 20:25
    run starts, beside Rami Levy's 20:20 poll). Counted round midnight, since Osher Ad's 23:50 poll can run to 00:05.
    The spacing is the design's, written when the account's Lambda quota in il-central-1 read 5, and kept as approved
    though it read 400 on 2026-11-07 (`aws lambda get-account-settings`)."""
    longest = function["Timeout"] / 60
    polls = [start for start, event in schedules.values() if event["mode"] == "poll"]
    assert polls
    for poll in polls:
        in_flight = sorted(other for other in polls if 0 < (poll - other) % (24 * 60) < longest)
        assert len(in_flight) <= 1, (poll, in_flight)


def test_no_shufersal_poll_before_its_last_retry_can_have_finished(schedules, function):
    """docs/update-files.md, "Anti-goals" and call 2: a block met by a poll stops the chain for every later run until
    the owner clears it, so no Shufersal poll starts before the last of its morning's main and retry runs can have
    ended (the PromoFull retry, 10:15, and Lambda's longest run): a poll's block can never cost that morning's full
    files. It also keeps the chain to one request at a time."""
    longest = function["Timeout"] / 60
    shufersal = [(start, event["mode"]) for start, event in schedules.values() if event.get("chain") == "shufersal"]
    morning = [start for start, mode in shufersal if mode in ("main", "retry")]
    polls = [start for start, mode in shufersal if mode == "poll"]
    assert morning and polls
    assert min(polls) >= max(morning) + longest


def test_each_shufersal_poll_names_one_update_kind(schedules):
    """docs/update-files.md, sections 1 and 3: a Shufersal kind's list is some 22 slow pages, read across two runs, so a
    Shufersal poll reads one update kind, as its morning runs read one kind each; a run of both would spend most of
    its time on the first list."""
    polls = [event["kinds"] for _, event in schedules.values()
             if event["mode"] == "poll" and event["chain"] == "shufersal"]
    assert polls
    for kinds in polls:
        assert kinds in (["Price"], ["Promo"]), kinds


def test_no_poll_runs_through_the_check(schedules, function):
    """Shufersal's first passes run before the 11:48 check (docs/update-files.md, section 2): each poll that starts
    before the check can have ended by it. The check reads every chain's stopped state and counts what is stored, so a
    poll still running would be half in its record, and a block it met could be emailed by the poll and by the check
    both."""
    longest = function["Timeout"] / 60
    [check] = [start for start, event in schedules.values() if event["mode"] == "check"]
    polls = [start for start, event in schedules.values() if event["mode"] == "poll"]
    assert [poll for poll in polls if poll < check]  # Shufersal's first passes
    for poll in polls:
        assert poll + longest <= check or poll >= check, poll


# --- the operations doc ---


def _commands(text: str) -> list[str]:
    """The commands in the doc's fenced code blocks, a backslash-continued command as one line."""
    commands = []
    for block in re.findall(r"```(?:bash|sh)?\n(.*?)```", text, re.DOTALL):
        command = ""
        for line in block.splitlines():
            command += line.rstrip("\\").strip() + " "
            if not line.endswith("\\"):
                if command.strip():
                    commands.append(command.strip())
                command = ""
    return commands


@pytest.fixture(scope="module")
def operations():
    return OPERATIONS.read_text()


def test_every_aws_command_in_the_doc_names_the_project_account(operations):
    """A command without --profile flights-sam would run against whatever default profile the
    shell has."""
    commands = [c for c in _commands(operations) if re.search(r"(^|[\s(])(aws|sam deploy)\s", c)]
    assert commands
    for command in commands:
        assert "--profile flights-sam" in command, command
        assert "--region il-central-1" in command, command


def _payloads(text: str) -> list[dict]:
    return [json.loads(p) for p in re.findall(r"--payload '(\{[^']*\})'", text)]


def _basket_event_is_taken(event: dict) -> None:
    """The basket handler's checks (basket.handler.run): the mode's own fields and no other (`FIELDS`), the chain one
    of its five, "collected_by" a time as HH:MM, and "day", when given, a date as YYYY-MM-DD. A field it does not
    read, a misspelled "day" say, would run another day than the doc means, and the handler refuses it."""
    assert set(event) <= set(basket_handler.FIELDS[event["mode"]]), event
    if event["mode"] == "extract":
        assert event["chain"] in BASKET_SLUGS, event
    else:
        assert isinstance(event.get("collected_by"), str), event
        assert basket_handler.CLOCK.fullmatch(event["collected_by"]), event
    if "day" in event:
        assert isinstance(event["day"], str), event
        date.fromisoformat(event["day"])


def test_the_docs_events_are_ones_the_handler_takes(operations):
    """Each payload in the doc by the rules of the handler it goes to: the basket function's for its two modes, the
    collector's for the rest. A poll names its kinds, some its chain polls. A check is the plain one or the one that
    asks for the update day, whose `update_day` the handler takes only as the JSON value true: with the field
    misspelled, or another value, the check would judge no update day while the poll switch is off."""
    payloads = _payloads(operations)
    assert payloads
    for event in payloads:
        if event["mode"] in basket_handler.MODES:
            _basket_event_is_taken(event)
            continue
        assert event["mode"] in ("main", "retry", "poll", "check", "unblock"), event
        if event["mode"] == "check":
            asks = set(event) == {"mode", "update_day"} and event["update_day"] is True
            assert event == {"mode": "check"} or asks, event
            continue
        if "chain" in event:
            assert event["chain"] in CHAINS, event
            if event["mode"] == "poll":
                assert event.get("kinds"), event
                assert set(event["kinds"]) <= set(CHAINS[event["chain"]].polled), event
            else:
                chain = CHAINS[event["chain"]]
                assert set(event.get("kinds", chain.kinds)) <= set(chain.kinds), event
    assert {"mode": "check"} in payloads
    assert {"mode": "check", "update_day": True} in payloads
    assert any(event["mode"] == "poll" for event in payloads)
    assert any(event["mode"] == "unblock" for event in payloads)
    assert any(event["mode"] == "extract" for event in payloads)
    assert any(event["mode"] == "basket" for event in payloads)


def test_the_doc_runs_each_main_invocation_by_hand(operations, schedules):
    """A manual run per chain, the Shufersal ones by kinds group, as the schedule runs them: Shufersal's two runs of
    each full kind both, but Rami Levy's main event once, though the schedule runs it four times
    (docs/rami-levy-morning.md, section 9)."""
    payloads = _payloads(operations)
    by_hand = sorted(json.dumps(event, sort_keys=True) for event in payloads if event["mode"] == "main")
    scheduled = [(event["chain"], json.dumps(event, sort_keys=True)) for _, event in schedules.values()
                 if event["mode"] == "main"]
    others = [payload for chain, payload in scheduled if chain != "ramilevy"]
    rami_levy = {payload for chain, payload in scheduled if chain == "ramilevy"}
    assert by_hand == sorted(others + list(rami_levy))


def test_the_doc_runs_one_poll_per_chain_by_hand(operations, schedules):
    """A manual poll per chain that polls, each the scheduled event, Shufersal's one for each update kind, as its
    schedules run them (docs/update-files.md, section 7, steps 2 and 3)."""
    by_hand = sorted(json.dumps(event, sort_keys=True) for event in _payloads(operations) if event["mode"] == "poll")
    scheduled = sorted({json.dumps(event, sort_keys=True) for _, event in schedules.values()
                        if event["mode"] == "poll"})
    assert by_hand
    assert by_hand == scheduled


def test_the_docs_timetable_is_the_schedules(operations, schedules, basket_schedules):
    """The doc's timetables, "What runs when" with its polls and the basket's: each row with an event shows, at its
    time, a collector's main run, poll or check, or one of the basket function's schedules, and every one of those
    has a row."""
    rows = re.findall(r"^\| ([0-9]{2}:[0-9]{2}) \| [^|]+ \| `(\{[^`]*\})` \|$", operations, re.MULTILINE)
    shown = sorted((_minutes(clock), json.dumps(json.loads(event), sort_keys=True)) for clock, event in rows)
    collector = [(start, event) for start, event in schedules.values() if event["mode"] in ("main", "poll", "check")]
    scheduled = sorted((start, json.dumps(event, sort_keys=True))
                       for start, event in collector + list(basket_schedules.values()))
    assert shown == scheduled


def test_the_doc_runs_each_extraction_by_hand(operations, basket_schedules):
    """One manual extraction per chain, each the scheduled event with the day it is for added."""
    by_hand = sorted(json.dumps({key: value for key, value in event.items() if key != "day"}, sort_keys=True)
                     for event in _payloads(operations) if event["mode"] == "extract")
    scheduled = sorted(json.dumps(event, sort_keys=True) for _, event in basket_schedules.values()
                       if event["mode"] == "extract")
    assert by_hand == scheduled


def test_the_doc_runs_the_basket_by_hand_as_scheduled(operations, basket_schedules):
    """The manual basket run is the scheduled event with a day added, so its "collected by" is the template's
    and a moved schedule cannot leave another time in the doc."""
    by_hand = [{key: value for key, value in event.items() if key != "day"}
               for event in _payloads(operations) if event["mode"] == "basket"]
    scheduled = [event for _, event in basket_schedules.values() if event["mode"] == "basket"]
    assert by_hand == scheduled


def test_the_doc_starts_collecting_runs_asynchronously(operations):
    """A collecting run, a poll included, can take 15 minutes, and an extraction more than a minute (Shufersal's took
    93.9 s on the Mac); the CLI waits 60 s for a synchronous answer, then gives up and sends the invoke again, which
    would start a second run of the same chain."""
    lines = [line for line in operations.splitlines() if "--payload" in line]
    for line in lines:
        event = json.loads(re.search(r"--payload '(\{[^']*\})'", line)[1])
        if event["mode"] in ("main", "retry", "poll", "extract"):
            assert "--invocation-type Event" in line, line


@pytest.mark.parametrize("path", [TEMPLATE, OPERATIONS], ids=lambda p: p.name)
def test_no_contact_values_in_the_repo(path):
    """Only placeholders: no email address but example.org's, no healthchecks.io ping id."""
    text = path.read_text()
    emails = re.findall(r"[A-Za-z0-9._%+-]+@([A-Za-z][A-Za-z0-9.-]*\.[A-Za-z]{2,})", text)
    assert set(emails) <= {"example.org"}, emails
    assert not re.findall(r"hc-ping\.com/(?!<)[A-Za-z0-9]", text)
