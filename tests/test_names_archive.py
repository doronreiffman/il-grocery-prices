"""The one way the Mac reaches the archive bucket (docs/product-names-plan.md Task 6, call 33): the project's profile
and region, the caller checked against GROCERY_AWS_ARN before any other call, the bucket from the collector stack's
output and refused unless it is the archive's, as scripts/sync.sh does.

Every session here is a stand-in that records what is asked of it: no test reaches AWS."""
import pytest

from collector.store import S3Store
from names.archive import (BUCKET_PREFIX, PROFILE, REGION, STACK, NoArn, WrongBucket, WrongCaller, archive_store)

ARN = "arn:aws:iam::123456789012:user/owner"            # synthetic
OTHER = "arn:aws:iam::123456789012:user/someone-else"
BUCKET = "il-grocery-prices-archivebucket-1a2b3c4d"


def stand_in(caller=ARN, outputs=None):
    """A session factory standing in for boto3.Session, and the list of what was asked of it, in order."""
    calls = []
    if outputs is None:
        outputs = [{"OutputKey": "SiteBucketName", "OutputValue": "il-grocery-prices-sitebucket-1a2b"},
                   {"OutputKey": "ArchiveBucketName", "OutputValue": BUCKET}]

    class Client:
        def __init__(self, service):
            self.service = service

        def get_caller_identity(self):
            calls.append(("sts.get_caller_identity",))
            return {"Account": "123456789012", "Arn": caller, "UserId": "AIDASYNTHETIC"}

        def describe_stacks(self, **kwargs):
            calls.append(("cloudformation.describe_stacks", kwargs))
            return {"Stacks": [{"StackName": kwargs["StackName"], "Outputs": outputs}]}

    class Session:
        def __init__(self, **kwargs):
            calls.append(("Session", kwargs))

        def client(self, service):
            calls.append(("client", service))
            return Client(service)

    return Session, calls


def test_the_profile_and_region_are_the_project_s():
    factory, calls = stand_in()
    store = archive_store({"GROCERY_AWS_ARN": ARN}, factory)
    assert (PROFILE, REGION, STACK) == ("flights-sam", "il-central-1", "il-grocery-prices")
    assert calls == [("Session", {"profile_name": "flights-sam", "region_name": "il-central-1"}),
                     ("client", "sts"), ("sts.get_caller_identity",),
                     ("client", "cloudformation"), ("cloudformation.describe_stacks", {"StackName": "il-grocery-prices"}),
                     ("client", "s3")]   # one session, every client from it
    assert isinstance(store, S3Store)
    assert (store.bucket, store.client.service) == (BUCKET, "s3")


def test_another_caller_is_refused_before_any_other_call():
    factory, calls = stand_in(caller=OTHER)
    with pytest.raises(WrongCaller, match=f"{OTHER}, not {ARN}"):
        archive_store({"GROCERY_AWS_ARN": ARN}, factory)
    assert calls == [("Session", {"profile_name": "flights-sam", "region_name": "il-central-1"}),
                     ("client", "sts"), ("sts.get_caller_identity",)]


def test_the_arn_comes_from_the_environment_else_local_env(tmp_path):
    local_env = tmp_path / "local.env"
    local_env.write_text(f"# the deploy user\nGROCERY_AWS_ARN={ARN}\n")
    quoted = tmp_path / "quoted.env"
    quoted.write_text(f'GROCERY_AWS_ARN="{ARN}"\n')
    for environ, path in (({}, local_env), ({"GROCERY_AWS_ARN": ""}, local_env), ({}, quoted)):
        factory, _ = stand_in()
        assert archive_store(environ, factory, local_env=path).bucket == BUCKET
    # the environment's ARN over local.env's
    other_env = tmp_path / "other.env"
    other_env.write_text(f"GROCERY_AWS_ARN={OTHER}\n")
    factory, _ = stand_in()
    assert archive_store({"GROCERY_AWS_ARN": ARN}, factory, local_env=other_env).bucket == BUCKET
    factory, _ = stand_in(caller=OTHER)
    with pytest.raises(WrongCaller):
        archive_store({"GROCERY_AWS_ARN": ARN}, factory, local_env=other_env)
    # neither: nothing is asked of AWS
    for local in (None, tmp_path / "missing.env", tmp_path / "empty.env"):
        if local is not None and local.name == "empty.env":
            local.write_text("# GROCERY_AWS_ARN=\nAWS_PROFILE=default\n")
        factory, calls = stand_in()
        with pytest.raises(NoArn):
            archive_store({"AWS_PROFILE": "default"}, factory, local_env=local)
        assert calls == []


def test_a_bucket_of_another_name_is_refused():
    assert BUCKET_PREFIX == "il-grocery-prices-archivebucket-"
    for name in ("il-grocery-prices-sitebucket-1a2b", "il-grocery-prices-archivebucket-", "",
                 "x-il-grocery-prices-archivebucket-1a2b", "None"):
        factory, calls = stand_in(outputs=[{"OutputKey": "ArchiveBucketName", "OutputValue": name}])
        with pytest.raises(WrongBucket, match=f"'{name}'"):
            archive_store({"GROCERY_AWS_ARN": ARN}, factory)
        assert ("client", "s3") not in calls
    factory, calls = stand_in(outputs=[{"OutputKey": "SiteBucketName", "OutputValue": BUCKET}])   # no archive output
    with pytest.raises(WrongBucket, match="''"):
        archive_store({"GROCERY_AWS_ARN": ARN}, factory)
    assert ("client", "s3") not in calls
