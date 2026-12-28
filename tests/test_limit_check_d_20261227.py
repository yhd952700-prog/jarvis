"""limit-check-d: shadow/invisible identity residual shapes."""
from src.common.limit_value import (
    judged_quota_owner, judged_quota_purpose, judged_rate_key)


class EvilStr(str):
    def strip(self, *a):
        raise AssertionError("evil strip hook ran")


def test_rate_key_one_identity():
    assert judged_rate_key("ａｐｉ") == "api"
    assert judged_rate_key("a b") == "a b"
    assert judged_rate_key("café") == "café"
    assert judged_rate_key("/api/v1") == "/api/v1"
    assert judged_rate_key("user:alice:api") == "user:alice:api"


def test_rate_key_shadow_refused():
    assert judged_rate_key("аpi") is None  # Cyrillic а
    assert judged_rate_key("apiㅤ") is None
    assert judged_rate_key("ㅤ") is None
    assert judged_rate_key("***") is None
    assert judged_rate_key("*") is None
    assert judged_rate_key("sk-|" + "a" * 30) is None
    assert judged_rate_key(EvilStr("api")) is None


def test_quota_owner_one_identity():
    assert judged_quota_owner("ｇlobal") == "global"
    assert judged_quota_owner("café") == "café"
    assert judged_quota_owner("__unassigned__") is None
    assert judged_quota_owner("role:admin") is None
    assert judged_quota_owner("sk-|" + "a" * 30) is None
    assert judged_quota_owner(EvilStr("alice")) is None


def test_quota_purpose_clean():
    assert judged_quota_purpose("monthly allocation") == \
        "monthly allocation"
    assert judged_quota_purpose("sk-|" + "a" * 30) == ""
    assert judged_quota_purpose("allocㅤation") == ""
    assert judged_quota_purpose(EvilStr("alloc")) == ""
