"""metric-check-d guards: tenant/CJK namespace label, long-text
labelled/namespace, audit shadow keys, mapping shadow/sensitive
keys, glued-labelled name, groups garbage prefix, confidence."""
from src.common import metrics_value as m

BAD_LABEL = ["tenant:alice", "tenancy:alice", "lessee:alice",
             "org:alice", "workspace:alice", "department:alice",
             "project:alice", "customer:alice", "client:alice",
             "vendor:alice", "supplier:alice", "租户:alice",
             "空间:alice", "公司:alice", "账户:alice",
             "tenant/alice", "tenant.alice", "org/alice",
             "租户/alice", "teacher tenant:alice"]
KEEP_LABEL = ["Alice Smith", "alice@example.com", "read:docs",
              "read/docs", "docs/guide", "llama3:8b",
              "/api/users", "tenant", "租户", "account manager",
              "token count 5", "café", "v1.2.3"]


def test_label_tenant_cjk_namespace_refused():
    for bad in BAD_LABEL:
        assert m.label(bad, default="") == "", bad
    for keep in KEEP_LABEL:
        assert m.label(keep, default="") == keep, keep


def test_long_text_labelled_namespace_refused():
    prefix = "word " * 5000
    assert m.text_or_empty(prefix + "my pin is 1234") == ""
    assert m.text_or_empty(
        prefix + "teacher account:alice") == ""
    assert m.text_or_empty(prefix + "team nu11") == ""
    assert m.presentation_refill_text(
        prefix + "credit score 750", cap=100000) == ""
    clean = prefix + "bank account explained token count 5"
    assert m.text_or_empty(clean) == clean


def test_audit_health_shadow_keys_read_true():
    assert m.audit_health(
        {"【failing】": True,
         "oldest_inflight_age_seconds": 5}) == (5.0, 1.0)
    assert m.audit_health({"f4iling": True}) == (0.0, 1.0)
    assert m.audit_health(
        {"failing": False, "【failing】": True}) == (0.0, 1.0)
    assert m.audit_health(
        {"【oldest_inflight_age_seconds】": 99}) == (99.0, 0.0)
    assert m.audit_health(
        {"failing": False,
         "oldest_inflight_age_seconds": 5}) == (5.0, 0.0)


def test_mapping_shadow_sensitive_dropped():
    cleaned = m.mapping_or_empty(
        {"author": "alice", "4uthor": "bob",
         "bank_account": "123", "pin_code": "1234",
         "token_count": 5, "account:author": "eve",
         "note": "credit score 750",
         "nested": {"ssh_key": "x", "keep": 1}})
    assert cleaned == {"author": "alice", "token_count": 5,
                       "nested": {"keep": 1}}


def test_name_or_glued_labelled_reserved_refused():
    for bad in ("magiclinkabc123xyz", "taxid123456789",
                "bank_account12345678", "credit_score750",
                "my_pin_is_1234", "nu11", "global_legacy",
                "src.magiclinkabc123xyz"):
        assert m.presentation_name_or(bad, "object") == "object", bad
    assert m.presentation_name_or("ValueError", "object") == \
        "ValueError"
    assert m.presentation_name_or(
        "src.common.metrics", "object") == "src.common.metrics"


def test_groups_garbage_prefix_not_hide():
    assert m.groups_or_empty(["alice"] * 1000 + ["bob"]) == \
        ["alice", "bob"]
    assert m.groups_or_empty(
        ["【x%d】" % i for i in range(1000)] + ["bob"]) == ["bob"]


def test_presentation_confidence_range():
    base = {"error": None, "status": "ok", "sample": 4,
            "trend": "stable", "historical_avg": "1",
            "projected": ["1"],
            "interval": [{"step": 1, "projected": "1",
                          "low": "0", "high": "2"}],
            "basis": "4 个时间点最小二乘趋势投影（forecast "
                     "单出口）；区间=投影±1.96×残差σ "
                     "预测区间，下限钳 0"}
    for bad in ("999", "nan", "inf", "-0.1", "1.0001"):
        assert m.presentation_verdict_or_none(
            dict(base, confidence=bad)) is None, bad
    ok = m.presentation_verdict_or_none(
        dict(base, confidence="0.5"))
    assert ok["confidence"] == 0.5
