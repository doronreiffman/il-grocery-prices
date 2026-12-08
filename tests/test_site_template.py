"""Pin what the public site's stack exposes (site-template.yaml; docs/headline-basket.md, "What a visitor sees"):
the built pages and day files through CloudFront, nothing else; and how long CloudFront keeps them, with which headers.

cfn-lint (run in CI) checks the template is valid CloudFormation; it cannot know that the bucket must stay
private or that only this distribution may read it, so those settings are asserted here. The template is read
with cfn-lint's decoder, as `tests/test_template.py` reads the collector's.
"""
import re
from datetime import date
from pathlib import Path

import pytest
from cfnlint.decode import decode

from basket.site import CACHE_CONTROL, FIXED_PAGES, day_key
from shopper.build import LEDGER
from shopper.freeze import scores_site_key, site_key
from shopper.history import Covered
from shopper.pages import store_path
from shopper.product import page_path
from shopper.search import PIECES, browse_path, pieces
from shopper.siteday import site_day_path
from shopper.wordindex import MANIFEST, node_key

TEMPLATE = Path(__file__).parent.parent / "site-template.yaml"
CACHING_OPTIMIZED = "658327ea-f89d-4fab-a63d-7e88639e58f6"  # aws cloudfront list-cache-policies --type managed
# Managed-CachingOptimized's cache key, as AWS's "Use managed cache policies" gives it (read 8 December 2026): no
# header, cookie or query string; compressed objects cached, in gzip and in Brotli, so the normalized Accept-Encoding is
# in it.
CACHING_OPTIMIZED_KEY = {
    "EnableAcceptEncodingGzip": True,
    "EnableAcceptEncodingBrotli": True,
    "HeadersConfig": {"HeaderBehavior": "none"},
    "CookiesConfig": {"CookieBehavior": "none"},
    "QueryStringsConfig": {"QueryStringBehavior": "none"},
}
# The headers of Managed-SecurityHeadersPolicy (67f7725c-6f97-4210-82d7-5512b31e9d03, the site's until the search files
# had a behaviour of their own), as AWS's "Use managed response headers policies" gives them (read 8 December 2026):
# each value, and whether it overrides the origin's (only X-Content-Type-Options does). HSTS's value there is
# "max-age=31536000", with neither includeSubDomains nor preload; X-XSS-Protection's "1; mode=block".
SECURITY_HEADERS = {
    "ReferrerPolicy": {"ReferrerPolicy": "strict-origin-when-cross-origin", "Override": False},
    "StrictTransportSecurity": {"AccessControlMaxAgeSec": 31536000, "IncludeSubdomains": False, "Preload": False,
                                "Override": False},
    "ContentTypeOptions": {"Override": True},
    "FrameOptions": {"FrameOption": "SAMEORIGIN", "Override": False},
    "XSSProtection": {"Protection": True, "ModeBlock": True, "Override": False},
}
DAY = 86_400


@pytest.fixture(scope="module")
def template():
    body, matches = decode(str(TEMPLATE))
    assert not matches, matches
    return body


@pytest.fixture(scope="module")
def resources(template):
    return template["Resources"]


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def test_only_the_six_expected_resources(resources):
    assert {k: v["Type"] for k, v in resources.items()} == {
        "SiteBucket": "AWS::S3::Bucket",
        "SiteOriginAccessControl": "AWS::CloudFront::OriginAccessControl",
        "SearchCachePolicy": "AWS::CloudFront::CachePolicy",
        "SiteResponseHeadersPolicy": "AWS::CloudFront::ResponseHeadersPolicy",
        "SiteDistribution": "AWS::CloudFront::Distribution",
        "SiteBucketPolicy": "AWS::S3::BucketPolicy",
    }


def test_the_bucket_is_private_and_owner_enforced(resources):
    props = resources["SiteBucket"]["Properties"]
    assert props["PublicAccessBlockConfiguration"] == {
        "BlockPublicAcls": True, "BlockPublicPolicy": True, "IgnorePublicAcls": True, "RestrictPublicBuckets": True}
    assert props["OwnershipControls"] == {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]}
    rule = props["BucketEncryption"]["ServerSideEncryptionConfiguration"][0]
    assert rule["ServerSideEncryptionByDefault"] == {"SSEAlgorithm": "AES256"}


def test_the_bucket_keeps_every_version_of_a_published_file(resources):
    # A day file holds its revision reason and its earlier figures (B12): an upload that replaces it must leave
    # the published one recoverable.
    assert resources["SiteBucket"]["Properties"]["VersioningConfiguration"] == {"Status": "Enabled"}


def _rebuilt_prefixes() -> list[str]:
    """What a morning's build writes again under the same key: the product, browse, search and store folders, and the
    fixed pages, each named from the code's own keys."""
    folders = {key.split("/", 1)[0] + "/" for key in (page_path("2000000000046"), browse_path("\u05d0"), *pieces({}),
                                                       store_path("osherad"))}
    return sorted(folders | set(FIXED_PAGES))


def _record_keys() -> list[str]:
    """The files that are written once for a day (or only grow) and kept in every version."""
    day = date(2026, 11, 7)
    return [day_key(day), site_day_path(Path(), day).as_posix(), site_key(day), LEDGER, scores_site_key(day)]


def test_old_versions_of_rebuilt_pages_expire_after_30_days(resources):
    # The bucket keeps every version (B12's second guard), and a morning rebuilds every product, browse, search and
    # store file (store first, q33) and the fixed pages: their older versions would pile up. Only a noncurrent version
    # expires; the current file never does, and nothing moves to another storage class.
    config = resources["SiteBucket"]["Properties"]["LifecycleConfiguration"]
    assert set(config) == {"Rules"}
    rules = config["Rules"]
    assert len(rules) == 9
    assert sorted(rule["Prefix"] for rule in rules) == _rebuilt_prefixes()
    assert "store/" in _rebuilt_prefixes()
    assert len({rule["Id"] for rule in rules}) == 9
    for rule in rules:
        assert set(rule) == {"Id", "Status", "Prefix", "NoncurrentVersionExpiration"}, rule  # no ExpirationInDays, no transition
        assert rule["Status"] == "Enabled", rule
        assert rule["NoncurrentVersionExpiration"] == {"NoncurrentDays": 30}, rule


def test_no_lifecycle_prefix_matches_a_record_key(resources):
    # The day files, the forecasts and their ledger, and the scores are a record: every version of them stays (question H).
    assert _record_keys() == ["days/2026-11-07.json", "site-days/2026-11-07.json", "forecasts/2026-11-07.csv.gz",
                              "forecasts/ledger.csv", "scores/2026-11-07.csv.gz"]
    for rule in resources["SiteBucket"]["Properties"]["LifecycleConfiguration"]["Rules"]:
        assert not [key for key in _record_keys() if key.startswith(rule["Prefix"])], rule["Prefix"]


def test_no_principal_is_anyone(template):
    principals = [n["Principal"] for n in walk(template) if isinstance(n, dict) and "Principal" in n]
    assert principals, "the bucket policy should name a principal"
    assert all(p != "*" and p != {"AWS": "*"} for p in principals)


def test_the_policy_lets_only_this_distribution_read_objects(resources):
    props = resources["SiteBucketPolicy"]["Properties"]
    assert props["Bucket"] == {"Ref": "SiteBucket"}
    [statement] = props["PolicyDocument"]["Statement"]
    assert statement["Effect"] == "Allow"
    assert statement["Principal"] == {"Service": "cloudfront.amazonaws.com"}
    assert statement["Action"] == "s3:GetObject"
    assert statement["Resource"] == {"Fn::Sub": "${SiteBucket.Arn}/*"}
    assert statement["Condition"] == {"StringEquals": {
        "AWS:SourceArn": {"Fn::Sub": "arn:aws:cloudfront::${AWS::AccountId}:distribution/${SiteDistribution}"}}}


def test_cloudfront_signs_every_request_to_the_bucket(resources):
    config = resources["SiteOriginAccessControl"]["Properties"]["OriginAccessControlConfig"]
    assert config["OriginAccessControlOriginType"] == "s3"
    assert config["SigningBehavior"] == "always"
    assert config["SigningProtocol"] == "sigv4"


def test_the_origin_is_the_regional_bucket_through_the_access_control(resources):
    [origin] = resources["SiteDistribution"]["Properties"]["DistributionConfig"]["Origins"]
    # The global bucket.s3.amazonaws.com name returns 400 for buckets in Regions launched after 2019-03-20.
    assert origin["DomainName"] == {"Fn::GetAtt": ["SiteBucket", "RegionalDomainName"]}
    assert origin["S3OriginConfig"] == {"OriginAccessIdentity": ""}
    assert origin["OriginAccessControlId"] == {"Fn::GetAtt": ["SiteOriginAccessControl", "Id"]}


def test_viewers_get_https_read_only_cached_pages_with_security_headers(resources):
    config = resources["SiteDistribution"]["Properties"]["DistributionConfig"]
    assert config["Enabled"] is True
    assert config["DefaultRootObject"] == "index.html"
    assert config["PriceClass"] == "PriceClass_100"
    assert "Aliases" not in config and "Logging" not in config
    behavior = config["DefaultCacheBehavior"]
    assert behavior["ViewerProtocolPolicy"] == "redirect-to-https"
    assert behavior["AllowedMethods"] == ["GET", "HEAD"]
    assert behavior["ResponseHeadersPolicyId"] == {"Ref": "SiteResponseHeadersPolicy"}
    assert behavior["Compress"] is True
    assert behavior["TargetOriginId"] == config["Origins"][0]["Id"]


def _distribution(resources) -> dict:
    return resources["SiteDistribution"]["Properties"]["DistributionConfig"]


def _search_behaviour(resources) -> dict:
    [behaviour] = _distribution(resources)["CacheBehaviors"]
    return behaviour


def _cloudfront_matches(pattern: str, key: str) -> bool:
    """CloudFront's path-pattern match (AWS's "Cache behavior settings", "Path pattern"): `*` any run of characters,
    `/` among them, so a folder's pattern covers its subfolders; `?` exactly one; case-sensitive; a leading /
    implied."""
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern.lstrip("/"))
    return re.fullmatch(regex, key) is not None


def test_search_files_and_only_they_have_a_behaviour_of_their_own(resources):
    # Every file a search fetches, named from the code's own keys: the list of pieces and a piece beside it, the word
    # index's manifest and its word files, a part among them. Nothing else: not search.js, beside the folder at the
    # root.
    pattern = _search_behaviour(resources)["PathPattern"]
    assert pattern == "search/*"
    milk = Covered(code="2000000000046", title="\u05d7\u05dc\u05d1", names={}, size=None,
                   first_covered=date(2026, 11, 7), last_wide={})
    search_files = [*pieces({milk.code: milk}), MANIFEST, node_key("\u05d7\u05dc"), node_key("\u05d7\u05dc", 2)]
    assert PIECES in search_files and len(search_files) == 5
    assert [key for key in search_files if not _cloudfront_matches(pattern, key)] == []
    others = [*FIXED_PAGES, page_path("2000000000046"), browse_path("\u05d0"), store_path("osherad"), *_record_keys()]
    assert "search.js" in others
    assert [key for key in others if _cloudfront_matches(pattern, key)] == []


def test_search_files_stay_at_the_edge_a_day(resources):
    # Every file goes up with max-age=300. Under the minimum TTL, the edge keeps a file for the minimum (AWS's "Manage
    # how long content stays in the cache"): a day at the edge, emptied by the invalidation with which a completed
    # upload ends. Browsers are still told max-age=300: an edge copy older than that can arrive already past it (a
    # browser counts its age from its Age or Date header, RFC 9111, 4.2.3), so the browser asks the edge again on its
    # next use. No browser reuses a search file past 5 minutes without asking the edge again, and no invalidation
    # reaches a browser's copy. Only the minimum differs from CachingOptimized's (1 s); its default and maximum are
    # these.
    config = resources["SearchCachePolicy"]["Properties"]["CachePolicyConfig"]
    assert (config["MinTTL"], config["DefaultTTL"], config["MaxTTL"]) == (DAY, DAY, 31_536_000)
    assert CACHE_CONTROL == "max-age=300" and 300 < config["MinTTL"]


def test_search_files_are_keyed_as_caching_optimized_keys_every_other_file(resources):
    config = resources["SearchCachePolicy"]["Properties"]["CachePolicyConfig"]
    assert config["ParametersInCacheKeyAndForwardedToOrigin"] == CACHING_OPTIMIZED_KEY


def test_the_search_behaviour_is_the_default_one_but_for_its_cache_policy(resources):
    # Its origin, viewer protocol policy, methods, compression and response headers: written twice in the template, so
    # an edit to one that leaves the other behind fails here.
    default = dict(_distribution(resources)["DefaultCacheBehavior"])
    search = dict(_search_behaviour(resources))
    assert search.pop("PathPattern") == "search/*"
    assert search.pop("CachePolicyId") == {"Ref": "SearchCachePolicy"}
    default.pop("CachePolicyId")
    assert search == default


def test_every_path_gets_the_same_response_headers_policy(resources):
    # One policy on both behaviours, so the security headers cannot drift between the search files and the rest.
    default = _distribution(resources)["DefaultCacheBehavior"]
    assert default["ResponseHeadersPolicyId"] == {"Ref": "SiteResponseHeadersPolicy"}
    assert _search_behaviour(resources)["ResponseHeadersPolicyId"] == default["ResponseHeadersPolicyId"]


def test_the_headers_are_the_managed_security_headers_and_server_timing_nothing_more(resources):
    config = resources["SiteResponseHeadersPolicy"]["Properties"]["ResponseHeadersPolicyConfig"]
    # Nothing beside the security headers and Server-Timing: no CORS, custom or removed header.
    assert set(config) == {"Name", "Comment", "SecurityHeadersConfig", "ServerTimingHeadersConfig"}
    assert config["SecurityHeadersConfig"] == SECURITY_HEADERS


def test_server_timing_only_for_a_request_that_asks(resources):
    # At a sampling rate of 0, CloudFront adds Server-Timing only to a response to a request carrying
    # "Pragma: server-timing" (AWS's "Understand response headers policies", "Server-Timing header").
    config = resources["SiteResponseHeadersPolicy"]["Properties"]["ResponseHeadersPolicyConfig"]
    assert config["ServerTimingHeadersConfig"] == {"Enabled": True, "SamplingRate": 0}


def test_every_other_path_keeps_the_managed_caching_optimized_policy(resources):
    # The pages and the day files stay as before: at the edge for their max-age, 5 minutes.
    assert _distribution(resources)["DefaultCacheBehavior"]["CachePolicyId"] == CACHING_OPTIMIZED


def test_outputs_name_what_publish_sh_and_sync_sh_read(template):
    assert set(template["Outputs"]) == {"SiteBucketName", "SiteDistributionId", "SiteDomainName"}
    assert template["Outputs"]["SiteBucketName"]["Value"] == {"Ref": "SiteBucket"}
    assert template["Outputs"]["SiteDistributionId"]["Value"] == {"Ref": "SiteDistribution"}
    assert template["Outputs"]["SiteDomainName"]["Value"] == {"Fn::GetAtt": ["SiteDistribution", "DomainName"]}
