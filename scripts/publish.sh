#!/bin/sh
# Upload the built shopper site to its bucket behind CloudFront (docs/operations.md):
#   sh scripts/publish.sh
# This writes to AWS: run it only on the owner's go, given after the owner has checked the "current as of"
# date on Nevo's page against docs/terms.md. Nothing is uploaded unless the site check (shopper.check) and the
# publish guard (shopper.guard) both pass, and nothing in the bucket is ever deleted (the shopper plan's
# question H): a page the build no longer writes stays on the site.
set -eu
PROFILE=flights-sam
REGION=il-central-1
STACK=il-grocery-prices-site
BUCKET_PREFIX=il-grocery-prices-site-sitebucket-
PYTHON=${PYTHON:-.venv/bin/python}

ROOT=$(cd "$(dirname "$0")/.." && pwd)
# SITE_DIR, when given, is read from where the script was run; the default is the repo's site/.
SITE=$(cd "${SITE_DIR:-$ROOT/site}" 2>/dev/null && pwd) || {
  echo "no folder at ${SITE_DIR:-$ROOT/site}; nothing uploaded" >&2
  exit 1
}
cd "$ROOT"
# The user the profile must be: GROCERY_AWS_ARN from the environment, else from scripts/local.env (untracked; a copy of
# scripts/local.env.example), so the repo names no account. With neither, nothing is asked of AWS.
# Only GROCERY_AWS_ARN is taken from the file, read in a subshell: a line there setting anything else (the profile,
# the day) never reaches this script.
if [ -z "${GROCERY_AWS_ARN:-}" ] && [ -f scripts/local.env ]; then
  GROCERY_AWS_ARN=$(. ./scripts/local.env && printf %s "${GROCERY_AWS_ARN:-}")
fi
EXPECTED=${GROCERY_AWS_ARN:-}
if [ -z "$EXPECTED" ]; then
  echo "GROCERY_AWS_ARN is not set: put your deploy user's ARN in scripts/local.env (a copy of scripts/local.env.example) or in the environment; nothing uploaded" >&2
  exit 1
fi
who=$(aws sts get-caller-identity --profile "$PROFILE" --query Arn --output text)
if [ "$who" != "$EXPECTED" ]; then
  echo "profile $PROFILE is $who, not $EXPECTED; nothing uploaded" >&2
  exit 1
fi
if [ ! -f "$SITE/.shopper-site" ]; then
  echo "$SITE has no .shopper-site marker, so it is not a shopper site build; nothing uploaded" >&2
  exit 1
fi
# aws s3 sync matches its filters against the full local path with fnmatch: a [ ] pair in the folder's
# path makes the allowlist below match nothing, and unmatched files are uploaded. ? and * would still
# match themselves; they are refused too, to be safe.
case "$SITE" in
  *'['* | *']'* | *'?'* | *'*'*)
    echo "the site folder's path ($SITE) has [, ], ? or *, which the upload filters would misread; nothing uploaded" >&2
    exit 1 ;;
esac
if ! PYTHONPATH=src "$PYTHON" -m shopper.check "$SITE"; then
  echo "the site check failed; nothing uploaded" >&2
  exit 1
fi

output() {
  aws cloudformation describe-stacks --stack-name "$STACK" --profile "$PROFILE" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
bucket=$(output SiteBucketName)
distribution=$(output SiteDistributionId)
# The uploads below go to this stack's bucket only, never to the archive bucket, whose files are locked records.
case "$bucket" in
  "$BUCKET_PREFIX"?*) ;;
  *) echo "stack output SiteBucketName is '$bucket', not a $BUCKET_PREFIX* bucket; nothing uploaded" >&2; exit 1 ;;
esac
if [ -z "$distribution" ] || [ "$distribution" = None ]; then
  echo "stack output SiteDistributionId is '$distribution'; nothing uploaded" >&2
  exit 1
fi

# The publish guard (shopper.guard; B12 and question H): a published record is replaced only by a revision of it,
# the ledger only gains lines, the pages never go up over a later published day, and a published product page is
# never dropped. The bucket's day files, site-day files, forecasts files with the ledger, and scores files are copied
# (a read) into a temporary folder, its product page keys listed into a file, and both compared with the build's: a
# build into a site/ that sync.sh did not fill, or from a data folder only partly synced, would otherwise write over
# what is published. So each read that fails stops the upload by its own test (exit 2), never by set -e alone: let
# through, it would leave the guard comparing the build with an empty bucket, which passes anything. On an empty
# bucket (the first upload) each copy finds no object and exits 0, and the guard reads an empty folder: the CLI
# creates the destination folder and returns 1 or 2 only for a failed or warned transfer (awscli 2.34.9,
# customizations/s3/subcommands.py), and either stops here. The listing of an empty prefix prints "None" (seen on
# 2026-11-09), which the guard reads as no page: it takes only p/*.html keys.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for folder in days site-days forecasts scores; do
  aws s3 cp "s3://$bucket/$folder/" "$tmp/published/$folder/" --recursive --profile "$PROFILE" --region "$REGION" || {
    echo "the bucket's $folder/ could not be read; nothing uploaded" >&2
    exit 2
  }
done
aws s3api list-objects-v2 --bucket "$bucket" --prefix p/ --query 'Contents[].Key' --output text \
  --profile "$PROFILE" --region "$REGION" > "$tmp/pages" || {
  echo "the bucket's product pages could not be listed; nothing uploaded" >&2
  exit 2
}
if ! PYTHONPATH=src "$PYTHON" -m shopper.guard "$SITE" "$tmp/published" "$tmp/pages"; then
  echo "the publish guard failed; nothing uploaded" >&2
  exit 1
fi

# One allowlisted sync per kind of file, its content type set rather than guessed (the response headers send
# nosniff), the types basket.site.CONTENT_TYPES gives the site run's uploads. The marker and anything else in the
# folder stay local. Browsers keep a file five minutes, so an upload shows within minutes of the invalidation. No
# sync here removes anything: a published file the build lacks stays (question H).
# The data files go up first and the pages after them, as the site run puts them (basket.site.upload): the forecasts and
# scores files, the ledger, the day and site-day files with the search pieces and the word index's files, search.js, the
# shared files under assets/ (the stylesheet, the fonts and their licences, which every page names, the front page's
# card's picture, and the barcode scanner's files: its script and stylesheet, the library's script, its .wasm reader
# and their licences), then the pages; so a stop part-way never leaves a live page naming a file not yet up, a changed
# stylesheet's new name included. The word index's manifest, search/w/manifest.json, names its word files, whose keys
# are fixed: the JSON upload leaves it out (its exclude after its include: the last filter that matches decides), and it
# goes up last, alone, so it never names a word file not yet up, and a stop before it leaves the bucket's own manifest
# in place. Each upload that fails stops the script by its own test, never by set -e alone, before the next upload and
# the invalidation (the final review's finding 8). A rerun then passes the guard: what went up is the build's own bytes.
# The assets go by size alone (--size-only): sync puts a file whose size or time differs, and every build writes them
# afresh. A stylesheet's, a font's, the card picture's, a script's or the .wasm's name carries the hash of its bytes, so
# a name the bucket holds is the same file, the same size, and is not put again, as the site run puts an asset only when
# the bucket lacks its name; the licences keep plain names and are put once all the same. The JavaScript upload leaves
# assets/ out (its exclude after its include, as the JSON upload's): a filter's * crosses /, so *.js would also take the
# scanner's scripts under assets/ and put them again on every hand upload; they go up with the other assets, by size.
upload() {
  aws s3 sync "$SITE/" "s3://$bucket/" --exclude '*' "$@" --cache-control 'max-age=300' --profile "$PROFILE" --region "$REGION" || {
    echo "the upload of $2 failed: the kinds before it went up, none after it, and nothing was invalidated; run it again" >&2
    exit 1
  }
}
upload --include '*.csv.gz' --content-type 'application/gzip'
upload --include '*.csv' --content-type 'text/csv; charset=utf-8'
upload --include '*.json' --exclude 'search/w/manifest.json' --content-type 'application/json; charset=utf-8'
upload --include '*.js' --exclude 'assets/*' --content-type 'text/javascript; charset=utf-8'
upload --include 'assets/*.css' --content-type 'text/css; charset=utf-8' --size-only
upload --include 'assets/*.woff2' --content-type 'font/woff2' --size-only
upload --include 'assets/*.txt' --content-type 'text/plain; charset=utf-8' --size-only
upload --include 'assets/*.png' --content-type 'image/png' --size-only
upload --include 'assets/*.js' --content-type 'text/javascript; charset=utf-8' --size-only
upload --include 'assets/*.wasm' --content-type 'application/wasm' --size-only
upload --include '*.html' --content-type 'text/html; charset=utf-8'
upload --include 'search/w/manifest.json' --content-type 'application/json; charset=utf-8'
aws cloudfront create-invalidation --distribution-id "$distribution" --paths '/*' \
  --profile "$PROFILE" --query Invalidation.Id --output text
echo "published: https://$(output SiteDomainName)/"
