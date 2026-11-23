"""The one way the Mac reaches the archive bucket (docs/product-names-plan.md, call 33): every put the names package
makes goes through the store this returns, `collector.store.S3Store`, so each is write-once under the ten-year lock.

It checks the caller as `scripts/sync.sh` does: the AWS user must be the one in GROCERY_AWS_ARN, from the environment,
else from the `GROCERY_AWS_ARN=` line of the main checkout's `scripts/local.env` (untracked, so the repo names no
account); with neither, nothing is asked of AWS. STS is asked first, and another caller is refused before any other
call. Then the bucket is the collector stack's `ArchiveBucketName` output, refused unless its name starts
`il-grocery-prices-archivebucket-` and goes on after it. Each of those calls is a read; a command calls this only to
put, on the owner's go.
"""
from collections.abc import Mapping
from pathlib import Path

import boto3

from collector.store import S3Store

PROFILE, REGION, STACK = "flights-sam", "il-central-1", "il-grocery-prices"
BUCKET_PREFIX = "il-grocery-prices-archivebucket-"
ARN_VARIABLE = "GROCERY_AWS_ARN"


class NoArn(Exception):
    """GROCERY_AWS_ARN is set neither in the environment nor in local.env."""


class WrongCaller(Exception):
    """The profile's user is not GROCERY_AWS_ARN's."""


class WrongBucket(Exception):
    """The stack's archive bucket output is not an archive bucket's name."""


def _local_arn(path: Path) -> str:
    """The value of local.env's `GROCERY_AWS_ARN=` line, its quotes dropped; of the last such line, as the shell keeps
    it when sync.sh reads the file."""
    found = ""
    for line in path.read_text().splitlines():
        if line.startswith(f"{ARN_VARIABLE}="):
            found = line.removeprefix(f"{ARN_VARIABLE}=").strip().strip("'\"")
    return found


def expected_arn(environ: Mapping[str, str], local_env: Path | None) -> str:
    """The ARN the caller must have: the environment's, else local.env's; an empty one counts as none."""
    arn = environ.get(ARN_VARIABLE, "")
    if not arn and local_env is not None and local_env.is_file():
        arn = _local_arn(local_env)
    if not arn:
        raise NoArn(f"{ARN_VARIABLE} is not set: put your deploy user's ARN in scripts/local.env (a copy of "
                    "scripts/local.env.example) or in the environment; nothing was asked of AWS")
    return arn


def archive_store(environ: Mapping[str, str], session_factory=boto3.Session, local_env: Path | None = None) -> S3Store:
    """The archive bucket as an S3Store, through the project's profile and region, once the caller and the bucket are
    checked (the module's docstring)."""
    expected = expected_arn(environ, local_env)
    session = session_factory(profile_name=PROFILE, region_name=REGION)
    who = session.client("sts").get_caller_identity()["Arn"]
    if who != expected:
        raise WrongCaller(f"profile {PROFILE} is {who}, not {expected}; nothing was put")
    stacks = session.client("cloudformation").describe_stacks(StackName=STACK)["Stacks"]
    outputs = {output["OutputKey"]: output["OutputValue"] for output in stacks[0].get("Outputs", [])}
    bucket = outputs.get("ArchiveBucketName", "")
    if not bucket.startswith(BUCKET_PREFIX) or bucket == BUCKET_PREFIX:
        raise WrongBucket(f"stack output ArchiveBucketName is '{bucket}', not a {BUCKET_PREFIX}* bucket; nothing was put")
    return S3Store(session.client("s3"), bucket)
