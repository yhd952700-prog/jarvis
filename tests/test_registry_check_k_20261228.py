"""registry-check-k guards: identity shape parity with the catalog
label authority, punctuation/encoded split secret, egress IDN
canonical host, encoded disclosed paths, exact personal-data
forms, merge params/verdict cross-field consistency."""
from src.common.registry_value import (
    egress_disclosed_in_or_none, egress_host_or_none,
    egress_is_loopback, egress_personal_data_or_none,
    error_code_or_none, judged_model_registry_params,
    merge_verdict_or_none, registry_name_or_none,
    registry_text_or_none)

TOK = "A" * 24


def test_identity_shape_parity():
    for bad in (".alice", "-alice", "(alice)", "_alice", "a..b",
                "alice//bob", "../alice", "alice/../bob",
                "/alice", "alice/", "c:/alice", "conin$",
                "conout$", "clock$", "alice:ads.txt",
                "&#97;lice", "%61lice", "\\u0061lice",
                "\\x61lice", "(null)", "[agent:alice]",
                "(con)", "..;alice", "alice&amp;bob", "CON",
                "con.txt", "aux", "nul", "alice.", "alice:",
                ":alice", "alice::$DATA"):
        assert registry_name_or_none(bad) is None, bad
        assert error_code_or_none(bad) is None, bad
    for good in ("a/b", "and/or", "llama3:8b", "jarvis.memory.search",
                 "system.status", "café", "中文名", "1.0", "E_AUTH",
                 "docs/guide: intro", "rock & roll",
                 "100% coverage", "console", "read:docs"):
        assert registry_name_or_none(good) == good, good


def test_split_and_encoded_secret():
    for sep in "._()[]{}<>+=~#@!?*&%$\\'\"":
        bad = f"s{sep}k-{TOK}"
        assert registry_name_or_none(bad) is None, bad
        assert registry_text_or_none(bad) is None, bad
    for bad in (f"%73k-{TOK}", f"&#115;k-{TOK}",
                f"ghp.{TOK}", f"s_k-{TOK}"):
        assert registry_name_or_none(bad) is None, bad
        assert registry_text_or_none(bad) is None, bad
    assert registry_text_or_none("docs/guide: intro") is not None
    assert registry_text_or_none("rock & roll") is not None
    assert registry_text_or_none("100% coverage") is not None


def test_egress_idn_and_zone():
    assert egress_host_or_none("münchen.example") == \
        "xn--mnchen-3ya.example"
    assert egress_host_or_none("MÜNCHEN.example.") == \
        "xn--mnchen-3ya.example"
    assert egress_host_or_none("[fe80::1%25eth0]") is None
    assert egress_host_or_none("fe80::1%eth0") is None
    assert egress_is_loopback("[::1]:8080") is True
    assert egress_host_or_none("example.com") == "example.com"


def test_disclosed_encoded_and_device():
    for bad in (["docs/%2e%2e/secret.md"], ["docs/&#97;.md"],
                ["docs/conin$"], ["docs/%61.md"],
                ["docs/a%2fb.md"]):
        assert egress_disclosed_in_or_none(bad) is None, bad
    assert egress_disclosed_in_or_none(["docs/a..b.md"]) == \
        ("docs/a..b.md",)
    assert egress_disclosed_in_or_none([".hidden/a.md"]) == \
        (".hidden/a.md",)
    assert egress_disclosed_in_or_none(["docs/100%.md"]) == \
        ("docs/100%.md",)


def test_personal_data_exact_forms():
    assert egress_personal_data_or_none("否") == "否"
    assert egress_personal_data_or_none("是") == "是"
    assert egress_personal_data_or_none("视配置") == "视配置"
    assert egress_personal_data_or_none(
        "否（关键词已清洗）") == "否(关键词已清洗)"
    assert egress_personal_data_or_none(
        "视配置（查询词可能含地点名）") is not None
    for bad in ("否认", "是的", "视配置而定", "否认（x）",
                "是（x）y", "否（）"):
        assert egress_personal_data_or_none(bad) is None, bad


def test_merge_params_verdict_consistency():
    item = {"provider_token": 1, "provider_truthy": True,
            "status_token": 2, "status_truthy": True,
            "item_error": False}
    entry = {"id_token": 1, "item_index": 0, "included": True}
    # disk_mode none with disk entries is a staged contradiction.
    assert judged_model_registry_params("merge", {
        "disk_mode": "none", "disk": [entry], "deleted": [],
        "memory": [], "items": [item]}) is None
    # item_index past the staged items / duplicated across faces.
    assert judged_model_registry_params("merge", {
        "disk_mode": "list", "disk": [], "deleted": [],
        "memory": [{"id_token": 2, "item_index": 99,
                    "included": True}],
        "items": [item]}) is None
    assert judged_model_registry_params("merge", {
        "disk_mode": "list", "disk": [entry], "deleted": [],
        "memory": [{"id_token": 2, "item_index": 0,
                    "included": True}],
        "items": [item]}) is None
    # Duplicate disk id_token (historical list) still stages.
    ok = judged_model_registry_params("merge", {
        "disk_mode": "list",
        "disk": [entry, {"id_token": 1, "item_index": 1,
                         "included": True}],
        "deleted": [], "memory": [], "items": [item, item]})
    assert ok is not None
    # One id in two groups of the same dimension is fabricated.
    verdict = {"merged": [{"id_token": 1, "item_index": 0},
                          {"id_token": 2, "item_index": 1}],
               "by_provider": [{"token": 10, "ids": [1, 2]}],
               "by_status": [{"token": 11, "ids": [1, 2]},
                             {"token": 12, "ids": [2]}],
               "group_error_item": -1}
    assert merge_verdict_or_none(
        verdict, id_tokens={1, 2}, label_tokens={10, 11, 12},
        item_count=2) is None
    verdict["by_status"] = [{"token": 11, "ids": [1]},
                            {"token": 12, "ids": [2]}]
    assert merge_verdict_or_none(
        verdict, id_tokens={1, 2}, label_tokens={10, 11, 12},
        item_count=2) is not None
