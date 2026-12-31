"""hubspot-check 20261226 守卫：HubSpot 生产面续查。

crm-check 已覆盖适配器本体；本批覆盖 enterprise_apps 生产面
形状、网关模型界、适配器配置形状与读面深拷贝别名。
登记 docs/HUBSPOT-CHECK-20261226.md。
"""
import json

import pytest

from src.integrations import enterprise_apps as apps
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.hubspot_adapter import HubSpotAdapter


def test_enterprise_shape_garbage_is_config_error_not_crash():
    for fn in (
        lambda: apps.test_connection("hubspot", "", "", ["x"]),
        lambda: apps.test_connection("hubspot", ["x"], "", "tok"),
        lambda: apps.test_connection(["hubspot"], "", "", "tok"),
        lambda: apps.test_connection("hubspot", "", "", "   "),
        lambda: apps.list_items("hubspot", "https://api.hubapi.com/",
                                "", "tok", limit="x"),
        lambda: apps.list_items("hubspot", "https://api.hubapi.com/",
                                "", "tok", limit=True),
        lambda: apps.create_item("hubspot", "https://api.hubapi.com/",
                                 "", "tok", title=["x"],
                                 email="a@b.co"),
        lambda: apps.create_item("hubspot", "https://api.hubapi.com/",
                                 "", "tok", title="A B",
                                 email=["a@b.co"]),
    ):
        with pytest.raises(apps.EnterpriseAppError) as ei:
            fn()
        assert ei.value.kind == "config_error"


def test_allow_private_only_true_true():
    for garbage in ("false", "true", 1, ["x"]):
        with pytest.raises(apps.EnterpriseAppError):
            apps._guard_base_url("http://127.0.0.1:9/", garbage)
    assert apps._guard_base_url(
        "http://127.0.0.1:9", True) == "http://127.0.0.1:9/"


def test_run_maps_value_error_to_config_error():
    def boom():
        raise ValueError("bad email shape")
    with pytest.raises(apps.EnterpriseAppError) as ei:
        apps._run(boom)
    assert ei.value.kind == "config_error"


def test_plain_is_json_safe_and_cycle_safe():
    cycle = {}
    cycle["self"] = cycle
    out = apps._plain({"cycle": cycle, "set": {1, 2}, "bytes": b"x",
                       1: "a", "nan": float("nan"),
                       "deep": {"list": [{"x": 1}]}})
    json.dumps(out)  # 不崩即可序列化
    assert out["cycle"]["self"] is None
    assert out["nan"] is None


def test_adapter_config_garbage_normalized():
    # adapter-check 配套：integration 判定后垃圾 config 构造
    # 即拒绝，不再靠适配器归一（旧断言与新唯一权威冲突）。
    for kw in (dict(name=["hubspot"]), dict(base_url=["x"]),
               dict(access_token=["x"]), dict(base_url="not a url")):
        with pytest.raises(ValueError):
            HubSpotAdapter(IntegrationConfig(
                name=kw.pop("name", "hubspot"),
                base_url=kw.pop("base_url", "https://api.hubapi.com/"),
                **kw))
    ad = HubSpotAdapter(IntegrationConfig(
        name="hubspot", base_url="", timeout=float("nan")))
    assert ad.config.base_url == "https://api.hubapi.com/"
    assert ad.config.timeout == 30
    ad2 = HubSpotAdapter(IntegrationConfig(
        name="hubspot", base_url="", timeout=-5))
    assert 0 < ad2.config.timeout <= 600


def test_parse_deep_copy_no_alias():
    a = object.__new__(HubSpotAdapter)
    data = {"id": 1, "stats": {"opens": 1}, "nested": {"x": 1}}
    email = a._parse_email(data)
    email.extra["nested"]["x"] = 99
    email.stats["opens"] = 99
    assert data["nested"]["x"] == 1
    assert data["stats"]["opens"] == 1
    fdata = {"id": "1",
             "formFieldGroups": [{"fields": [{"name": "a"}]}]}
    form = a._parse_form(fdata)
    form.form_field_groups[0]["fields"][0]["name"] = "HACK"
    assert fdata["formFieldGroups"][0]["fields"][0]["name"] == "a"
    rec = {"id": "1", "properties": {"nested": {"x": 1}}}
    contact = a._parse_contact(rec)
    contact.properties["nested"]["x"] = 99
    contact.extra["properties"]["nested"]["x"] = 98
    assert rec["properties"]["nested"]["x"] == 1


def test_gateway_models_bounded():
    from pydantic import ValidationError

    from src.gateway.enterprise_apps_api import AppCreateIn, AppListIn
    base = dict(space_id="s", service="hubspot", token="t")
    for kw in (dict(limit=True), dict(limit=10 ** 30),
               dict(space_id="s" * 100000), dict(token="   ")):
        with pytest.raises(ValidationError):
            AppListIn(**{**base, **kw})
    with pytest.raises(ValidationError):
        AppCreateIn(**base, title="A", approval_id="x" * 100000)
