#!/bin/sh
# Copy what the hand build of a day and the dbt layer read from the archive into data/, and from the site into site/
# (read-only on AWS):
#   sh scripts/sync.sh 2026-11-02
# The day's full price files, full promotion files and store lists of every chain into data/raw/, the day's manifests
# into data/manifests/, then every day's items tables, covered registries, scoring summaries, frozen forecasts files
# and scores files into data/, the model's names under names/, without the raw answers, into data/names/, and the
# day's prices tables and promotions tables, without the promotion texts, into data/tables/; then, once the site's
# stack exists, the published day files into site/days/, the site-day files into site/site-days/ and the ledger into
# site/forecasts/.
#
# Two options fetch what reading a past day again needs, under data/rebuild/ alone, and nothing of the above:
#   sh scripts/sync.sh --raw 2026-12-22 2026-12-21 2026-12-20
# The named day's full price files, full promotion files and store lists of every chain into data/rebuild/raw/; a
# chain with no store list for that day has its store lists copied from the earlier days, in the order given (the
# caller lists them newest first), until one is there.
#   sh scripts/sync.sh --items
# The stored items tables into data/rebuild/stored/tables/items/.
# Both options' copies take --only-show-errors: their log is read, and a line for each file, some 1,650 a day, would
# bury what matters in it.
set -eu
PROFILE=flights-sam
REGION=il-central-1
STACK=il-grocery-prices
ARCHIVE_PREFIX=il-grocery-prices-archivebucket-

usage() {
  echo "usage: sh scripts/sync.sh YYYY-MM-DD | --raw YYYY-MM-DD [EARLIER-DAY ...] | --items" >&2
  exit 2
}
a_day() { case "$1" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) usage ;; esac; }
part=
case "${1:-}" in --raw | --items) part=$1; shift ;; esac
day=${1:-}
case "$part" in
  --items) [ $# -eq 0 ] || usage ;;
  --raw) a_day "$day"; for listed in "$@"; do a_day "$listed"; done ;;
  *) a_day "$day"; [ $# -eq 1 ] || usage ;;
esac

cd "$(dirname "$0")/.."
# The user the profile must be: GROCERY_AWS_ARN from the environment, else from scripts/local.env (untracked; a copy of
# scripts/local.env.example), so the repo names no account. With neither, nothing is asked of AWS.
# Only GROCERY_AWS_ARN is taken from the file, read in a subshell: a line there setting anything else (the profile,
# the day) never reaches this script.
if [ -z "${GROCERY_AWS_ARN:-}" ] && [ -f scripts/local.env ]; then
  GROCERY_AWS_ARN=$(. ./scripts/local.env && printf %s "${GROCERY_AWS_ARN:-}")
fi
EXPECTED=${GROCERY_AWS_ARN:-}
if [ -z "$EXPECTED" ]; then
  echo "GROCERY_AWS_ARN is not set: put your deploy user's ARN in scripts/local.env (a copy of scripts/local.env.example) or in the environment; nothing synced" >&2
  exit 1
fi
who=$(aws sts get-caller-identity --profile "$PROFILE" --query Arn --output text)
if [ "$who" != "$EXPECTED" ]; then
  echo "profile $PROFILE is $who, not $EXPECTED; nothing synced" >&2
  exit 1
fi
# The archive bucket from the collector stack's outputs (template.yaml), as publish.sh reads the site bucket from the
# site stack's: a read that fails, or a name that is not the stack's archive bucket's, stops the sync.
BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" --profile "$PROFILE" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='ArchiveBucketName'].OutputValue" --output text) || {
  echo "the outputs of stack $STACK could not be read; nothing synced" >&2
  exit 1
}
case "$BUCKET" in
  "$ARCHIVE_PREFIX"?*) ;;
  *) echo "stack output ArchiveBucketName is '$BUCKET', not a $ARCHIVE_PREFIX* bucket; nothing synced" >&2; exit 1 ;;
esac
if [ "$part" = --items ]; then
  aws s3 sync "s3://$BUCKET/tables/items/" data/rebuild/stored/tables/items/ --exact-timestamps --only-show-errors --profile "$PROFILE" --region "$REGION"
  exit 0
fi
if [ "$part" = --raw ]; then
  shift   # the earlier days are left, newest first
  for chain in shufersal ramilevy osherad carrefour yochananof; do
    at="chain=$chain/date=$day"
    aws s3 sync "s3://$BUCKET/raw/$at/" "data/rebuild/raw/$at/" --exclude '*' --include 'PriceFull*' \
      --include 'pricefull*' --include 'PromoFull*' --include 'promofull*' --include 'Stores*' \
      --only-show-errors --profile "$PROFILE" --region "$REGION"
    for listed in "$@"; do
      if ls "data/rebuild/raw/$at" 2>/dev/null | grep -q '^Stores'; then break; fi
      at="chain=$chain/date=$listed"
      aws s3 sync "s3://$BUCKET/raw/$at/" "data/rebuild/raw/$at/" --exclude '*' --include 'Stores*' \
        --only-show-errors --profile "$PROFILE" --region "$REGION"
    done
  done
  exit 0
fi
aws s3 sync "s3://$BUCKET/raw/" data/raw/ --exclude '*' \
  --include "chain=*/date=$day/PriceFull*" --include "chain=*/date=$day/pricefull*" \
  --include "chain=*/date=$day/PromoFull*" --include "chain=*/date=$day/promofull*" \
  --include "chain=*/date=$day/Stores*" --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/manifests/date=$day/" "data/manifests/date=$day/" --profile "$PROFILE" --region "$REGION"

# What the shopper build reads beyond the day's own files (shopper.build's folders): the items tables, the covered
# registries, the scoring summaries, the frozen forecasts files and the scores files, as the site run in Lambda wrote
# them. Every day of each comes down, though the build reads only the 90 days before its own; the CLI copies only
# what is new or changed. --exact-timestamps on the forecasts: the Mac's build
# takes a synced forecasts file's time from its modification time (shopper.freeze.ReadOnlyFreezer) and stops
# (NotSynced) when it is not the published ledger's; the CLI sets it to the object's time in S3 on every download
# (awscli 2.34.9, customizations/s3/subscribers.py), and with --exact-timestamps a local file of the same size whose
# time is not S3's is downloaded again (syncstrategy/exacttimestamps.py), which the default leaves when it is older.
# The items tables get --exact-timestamps too: a report written again with a count of the same width (2,720 to 2,721)
# keeps its size, so without it the Mac's older copy stays.
aws s3 sync "s3://$BUCKET/tables/items/" data/tables/items/ --exact-timestamps --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/tables/covered/" data/tables/covered/ --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/tables/scored/" data/tables/scored/ --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/forecasts/" data/forecasts/ --exact-timestamps --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/scores/" data/scores/ --profile "$PROFILE" --region "$REGION"

# The model's names (docs/product-names-plan.md, call 11): everything under names/ but the raw answers
# (answers.jsonl.gz), which stay in the archive: the release files, the runs' files, the test searches' freezes, the
# scorings, the scorecards and the reads. The hand build reads the release files, and the names files and scorecards
# they name, from data/names/ (shopper.build's --names); it never reads the raw answers.
aws s3 sync "s3://$BUCKET/names/" data/names/ --exclude '*answers.jsonl.gz' --profile "$PROFILE" --region "$REGION"

# What the dbt layer reads beyond the items tables (docs/dbt-layer.md, section 1): the named day's prices and
# promotions tables, each chain's folder of the day whole, so a table and its report.json come down together. The
# promotion texts beside each promotions table (texts.parquet) are left out: the layer reads none.
# --exact-timestamps: the archive's copy wins unless the local file has its size and S3's exact time. The default skips
# a local file of the same size unless it is newer than the object (aws s3 sync help), so a table a later run of the
# day wrote again at the same size (the tables are overwritable: docs/operations.md, "Where things land") would stay
# as the Mac had it.
aws s3 sync "s3://$BUCKET/tables/prices/" data/tables/prices/ --exclude '*' --include "chain=*/date=$day/*" \
  --exact-timestamps --profile "$PROFILE" --region "$REGION"
aws s3 sync "s3://$BUCKET/tables/promotions/" data/tables/promotions/ --exclude '*' --include "chain=*/date=$day/*" \
  --exclude "chain=*/date=$day/texts.parquet" --exact-timestamps --profile "$PROFILE" --region "$REGION"

# The published day files, the site-day files and the ledger, so a build compares its numbers with what is on the
# site (B12) and the Mac's build finds every record its checks read (shopper.build's NotSynced: the published ledger
# and the site-day files beside the forecasts files above). Only a stack that does not exist yet is skipped; any other
# failure stops. AWS's answer for a missing stack, as seen on 2026-11-02:
# "An error occurred (ValidationError) when calling the DescribeStacks operation: Stack with id
# il-grocery-prices-site does not exist".
SITE_STACK=il-grocery-prices-site
err=$(mktemp)
trap 'rm -f "$err"' EXIT
if site_bucket=$(aws cloudformation describe-stacks --stack-name "$SITE_STACK" --profile "$PROFILE" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='SiteBucketName'].OutputValue" --output text 2>"$err"); then
  # --exact-timestamps: the bucket's copy wins unless the local file has its size and its exact time. Without
  # it a download skips a local file of the same size that is no newer than the object (awscli 2.34.9,
  # customizations/s3/syncstrategy/base.py), so a day file built here before a same-sized published one was
  # uploaded would stay and be compared with.
  aws s3 sync "s3://$site_bucket/days/" site/days/ --exact-timestamps --profile "$PROFILE" --region "$REGION"
  aws s3 sync "s3://$site_bucket/site-days/" site/site-days/ --exact-timestamps --profile "$PROFILE" --region "$REGION"
  aws s3 sync "s3://$site_bucket/forecasts/" site/forecasts/ --exclude '*' --include ledger.csv --exact-timestamps \
    --profile "$PROFILE" --region "$REGION"
elif grep -q "does not exist" "$err"; then
  echo "no stack $SITE_STACK yet, so no published day files, site-day files or ledger to sync"
else
  cat "$err" >&2
  exit 1
fi
