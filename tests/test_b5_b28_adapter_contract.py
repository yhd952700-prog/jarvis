"""B28 连接器适配器契约核销 + 账号面等价（B5 分片 B）。

核销口径：27 个 *_adapter.py 文件与 registry 预注册表、包懒加载
导出三方一一对应；每类真继承 Base、抽象方法全实现、写方法全带
中央审批门标记（bypass=0）；默认构造时适配器自声明的 auth_type
必须真生效（IntegrationConfig 默认值不得吞掉子类默认）；服务目录
（适配器 + PROVIDERS 独有服务）逐个登记连接路径，WordPress/Slack
多字段凭据在账号面有等价端点，前端迁账号面后旧路由才可删。
"""
import ast
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.integrations as pkg
from src.integrations.base_adapter import (
    AuthType, BaseIntegrationAdapter, IntegrationConfig,
)
from src.integrations.registry import ADAPTER_CLASS_NAMES
from src.integrations.write_registry import coverage_report

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "src" / "integrations"


def _adapter_files():
    return {p.stem.removesuffix("_adapter"): p
            for p in PKG_DIR.glob("*_adapter.py")
            if p.stem != "base_adapter"}


def _declared_auth(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(
                node.value, ast.Attribute):
            targets = [t.attr for t in node.targets
                       if isinstance(t, ast.Attribute)]
            if "auth_type" in targets and isinstance(
                    node.value.value, ast.Name) and \
                    node.value.value.id == "AuthType":
                return AuthType[node.value.attr]
    return None


def test_adapter_files_registry_lazy_exports_one_to_one():
    files = _adapter_files()
    assert set(files) == set(ADAPTER_CLASS_NAMES), (
        set(files) ^ set(ADAPTER_CLASS_NAMES))
    assert len(files) == 27
    for key, class_name in ADAPTER_CLASS_NAMES.items():
        assert pkg._LAZY_ATTRS[class_name] == f".{key}_adapter"
        assert class_name in pkg.__all__


def test_every_adapter_contract_and_write_gate():
    for key, class_name in sorted(ADAPTER_CLASS_NAMES.items()):
        cls = getattr(pkg, class_name)
        assert issubclass(cls, BaseIntegrationAdapter), key
        assert not cls.__abstractmethods__, (key, cls.__abstractmethods__)
    report = coverage_report()
    assert report["registered_adapters"] == 27
    assert report["bypass_count"] == 0, report["bypassing_unannotated_write_ops"]
    assert report["registered_write_methods"] == sum(
        len(v) for v in report["registered"].values())


def test_default_construction_uses_adapter_declared_auth():
    """默认 IntegrationConfig 不得吞掉适配器自声明 auth（B28 实查缺陷：
    默认 API_KEY 使 27 处 `if auth_type == NONE` 默认赋值全成死代码）。"""
    wrong = {}
    for key, path in sorted(_adapter_files().items()):
        declared = _declared_auth(path)
        assert declared is not None, f"{key} 未声明默认 auth_type"
        cls = getattr(pkg, ADAPTER_CLASS_NAMES[key])
        # A generic example host is refused by adapters that pin
        # their vendor host (figma token only goes to api.figma.com);
        # instance-host adapters (jira) require some base_url.
        base = {"figma": "https://api.figma.com",
                "dropbox": "https://api.dropboxapi.com",
                "trello": "https://api.trello.com",
                "clickup": "https://api.clickup.com",
                "discord": "https://discord.com",
                "medium": "https://api.medium.com",
                "pagerduty": "https://api.pagerduty.com",
                "box": "https://api.box.com"}.get(
                    key, "https://example.invalid")
        inst = cls(IntegrationConfig(name=key, base_url=base))
        if inst.config.auth_type != declared:
            wrong[key] = (str(declared), str(inst.config.auth_type))
    assert not wrong, wrong


def test_catalog_covers_adapters_and_provider_only_services():
    from src.integrations.adapter_contract import adapter_catalog
    from src.integrations.connection_center import PROVIDERS

    catalog = adapter_catalog()
    by_id = {row["service_id"]: row for row in catalog["services"]}
    assert len(by_id) == len(catalog["services"])  # 无重复登记
    for key in ADAPTER_CLASS_NAMES:
        assert key in by_id, key
        assert by_id[key]["adapter_class"] == ADAPTER_CLASS_NAMES[key]
        assert by_id[key]["write_methods"] >= 0
    for service_id, meta in PROVIDERS.items():
        assert service_id in by_id, service_id
        assert by_id[service_id]["display_name"] == meta["display_name"]
        assert by_id[service_id]["default_scopes"] == \
            list(meta.get("default_scopes") or [])
    # 连接路径如实：多字段服务走专用账号端点，单 Key 走 connect-api-key，
    # OAuth 服务走 oauth/start，不冒充。
    assert by_id["wordpress"]["connect_path"] == "connect-wordpress"
    assert by_id["slack"]["connect_path"] == "connect-slack"
    assert by_id["notion"]["connect_path"] == "connect-api-key"
    assert by_id["github"]["connect_path"] == "oauth"
    assert catalog["adapter_count"] == 27
    assert catalog["write_bypass_count"] == 0


@pytest.fixture()
def svc(tmp_path):
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault,
    )
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    return ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda a, s: True,
        upstream_verifier=lambda service_id, key: True)


def test_account_wordpress_and_slack_connect(svc):
    wp = svc.create_account("wordpress", label="站", owner_principal="h")
    out = svc.connect_wordpress(
        wp["account_id"], site_url="https://example.com",
        username="admin", app_password="app-pw-1", actor="h",
        validator=lambda site, user, pw: True)
    assert out["status"] == "connected"
    stored = json.loads(svc.vault.get(out["credential_ref"]))
    assert stored["site_url"] == "https://example.com"
    assert stored["username"] == "admin"
    assert "app-pw-1" not in json.dumps(out)

    slack = svc.create_account("slack", label="工", owner_principal="h")
    out = svc.connect_slack(
        slack["account_id"], bot_token="xoxb-test",
        signing_secret="sign-1", actor="h",
        validator=lambda token: True)
    assert out["status"] == "connected"
    from src.integrations.connect_apps import slack_account_credentials
    creds = slack_account_credentials(svc.center)
    assert creds == {"bot_token": "xoxb-test", "signing_secret": "sign-1"}
    assert "sign-1" not in json.dumps(out)

    # 校验明确拒绝不保存；错服务账号拒收多字段连接。
    bad = svc.create_account("wordpress", label="坏", owner_principal="h")
    with pytest.raises(ValueError):
        svc.connect_wordpress(
            bad["account_id"], site_url="https://x.example",
            username="a", app_password="pw",
            validator=lambda site, user, pw: False)
    assert svc.get_account(bad["account_id"])["status"] == "not_connected"
    with pytest.raises(ValueError):
        svc.connect_slack(
            wp["account_id"], bot_token="xoxb-x", signing_secret="s",
            validator=lambda token: True)
    with pytest.raises(ValueError):
        svc.connect_slack(
            slack["account_id"], bot_token="not-xoxb",
            signing_secret="s", validator=lambda token: True)


def test_gateway_catalog_and_multifield_endpoints(svc, monkeypatch):
    from src.gateway import connect_apps as gw
    # 账号面连接不走真上游：注入通过校验器（真校验口径由服务层测锁定）。
    monkeypatch.setattr(
        svc, "_wordpress_validator", lambda site, user, pw: True,
        raising=False)
    monkeypatch.setattr(
        svc, "_slack_validator", lambda token: True, raising=False)
    gw.set_service(svc)
    app = FastAPI()
    app.include_router(gw.router)
    root = SimpleNamespace(principal="h", is_root=True, subtree=("h",))
    app.dependency_overrides[gw.require_account_principal] = lambda: root
    app.dependency_overrides[gw.require_write_account_principal] = \
        lambda: root
    client = TestClient(app)
    try:
        r = client.get("/v1/connect-apps/catalog")
        assert r.status_code == 200, r.text
        ids = {row["service_id"] for row in r.json()["services"]}
        assert {"wordpress", "slack", "notion", "github"} <= ids
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "wordpress", "label": "站"})
        aid = r.json()["account_id"]
        r = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-wordpress", json={
                "site_url": "https://example.com", "username": "admin",
                "app_password": "app-pw-2"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "connected"
        assert "app-pw-2" not in r.text
        r = client.post("/v1/connect-apps/accounts", json={
            "service_id": "slack", "label": "工"})
        aid = r.json()["account_id"]
        r = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-slack", json={
                "bot_token": "xoxb-gw", "signing_secret": "sign-2"})
        assert r.status_code == 200, r.text
        assert "sign-2" not in r.text and "xoxb-gw" not in r.text
    finally:
        gw.set_service(None)
