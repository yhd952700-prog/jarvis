"""S3-3 Key 线：一处填 Key 正式化 + Key 级限权/限额 + 零泄露断言。

全链用**假 Key + 本地 stub 厂商**（monkeypatch 掉 provider 构造，
stub 只认哨兵 Key）：接入 → 验活 → 进路由候选 → 限额拦截 → 吊销。
哨兵 Key 走完后，全文检索全部端点响应 + 日志 + 模型库文件 + 备份产物，
断言无哨兵明文片段（任何 8 字符连续窗口都不出现）。
"""
from __future__ import annotations

import json
import logging
import socket as _socket
from unittest import mock

import pytest
from fastapi.testclient import TestClient

SENTINEL = "sk-SENTINEL7f3a9c1e5b8d2046zzKEY"
BAD_KEY = "sk-definitely-wrong-key"
PRICES = {"stub-model": 0.5}  # 每 1K tokens 0.5 → 2000 tokens = 1.0


class StubAuthError(Exception):
    status_code = 401

    def __init__(self):
        super().__init__("invalid api key")


class StubProvider:
    """本地 stub 厂商：只认哨兵 Key，其余一律 401（厂商官方口径的最小验活）。"""

    def __init__(self, cfg):
        self._key = cfg.get("api_key")
        self.model = cfg.get("model")

    def chat_with_retry(self, messages, **kwargs):
        if self._key == SENTINEL:
            return "pong"
        raise StubAuthError()


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    monkeypatch.setenv("JARVIS_KEY_LIMITS_DB", str(tmp_path / "key_limits.sqlite3"))
    monkeypatch.setenv(
        "JARVIS_VENDOR_PRESETS_FILE", str(tmp_path / "vendor_presets_custom.json")
    )
    monkeypatch.setenv("JARVIS_MODEL_PRICING_FILE", str(tmp_path / "pricing.json"))
    (tmp_path / "pricing.json").write_text("{}", encoding="utf-8")

    import src.ai.key_limits as key_limits_module

    key_limits_module.reset_key_limit_store()

    # 价格表打桩：只有 stub-model 有价，其余 unknown（绝不记 0）。
    registry = mock.Mock()
    registry.get_model = lambda name: (
        mock.Mock(estimated_cost_per_1k=PRICES[name]) if name in PRICES else None
    )
    import src.models.registry as registry_module

    monkeypatch.setattr(registry_module, "get_model_registry", lambda: registry)

    # stub 厂商端点 + 关掉探针的真实网络预检（DNS/重定向），验活只走 stub。
    import src.gateway.models as models_module

    monkeypatch.setattr(
        models_module, "provider_from_config", lambda cfg: StubProvider(cfg)
    )
    monkeypatch.setattr(models_module, "_guard_probe_target", lambda cfg: None)

    # base_url 公网校验要解析主机名：把测试用主机钉到公网地址（与既有
    # 网关测试同一处理），其余主机走真实解析。
    real_getaddrinfo = _socket.getaddrinfo
    public_hosts = {"api.deepseek.com", "api.newvendor.example"}

    def _pinned(host, port, family=0, type=0, proto=0, flags=0):
        if isinstance(host, str) and host.lower() in public_hosts:
            return [
                (
                    _socket.AF_INET,
                    type or _socket.SOCK_STREAM,
                    proto or _socket.IPPROTO_TCP,
                    "",
                    ("93.184.216.34", port),
                )
            ]
        return real_getaddrinfo(host, port, family, type, proto, flags)

    monkeypatch.setattr(_socket, "getaddrinfo", _pinned)
    yield tmp_path
    key_limits_module.reset_key_limit_store()


@pytest.fixture
def client(isolated, monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json"))
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


@pytest.fixture
def admin_headers():
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject="model-admin", roles=["admin"], metadata={"kind": "human"}
    )
    return {"Authorization": f"Bearer {token}"}


def _onboard(client, headers, **overrides):
    body = {
        "name": "Stub DeepSeek",
        "preset_id": "deepseek",
        "model": "stub-model",
        "api_key": SENTINEL,
    }
    body.update(overrides)
    return client.post("/api/v2/model-hub/catalog/onboard", json=body, headers=headers)


def _windows(text: str, size: int = 8):
    return {SENTINEL[i : i + size] for i in range(len(SENTINEL) - size + 1)}


def assert_no_sentinel(text: str):
    assert SENTINEL not in text
    for window in _windows(text):
        assert window not in text, f"哨兵片段泄露：{window}"


# --------------------------------------------------------------------------- #
# 1. 接入全链：预设 → 验活 → 加密落盘 → 进路由候选
# --------------------------------------------------------------------------- #


def test_onboard_full_chain(client, admin_headers, isolated):
    resp = _onboard(client, admin_headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["ok"] is True and data["saved"] is True
    model = data["model"]
    assert model["api_key_set"] is True
    assert model["verified"] is True
    assert data["key_status"]["key_present"] is True
    assert data["key_status"]["validity"] == "valid"
    assert data["key_status"]["limit_status"] == "none"
    # 未登记价格 → 未定价（unknown），不是 0。
    assert data["pricing"]["priced"] is False
    assert data["pricing"]["price_per_1k_tokens"] is None
    assert_no_sentinel(resp.text)

    config_id = model["id"]
    # 进程内解析能拿到解密后的 Key（唯一允许出现明文的地方）。
    from src.ai.model_config import get_model_config_store

    resolved = get_model_config_store().resolve(config_id)
    assert resolved is not None and resolved["api_key"] == SENTINEL
    # 已进路由候选。
    from src.ai.model_router import catalog_from_store

    catalog = catalog_from_store()
    assert config_id in catalog
    # 明文不落盘：模型库文件全文无哨兵。
    import os

    db_bytes = open(os.environ["JARVIS_MODEL_CONFIG_DB"], "rb").read()
    assert SENTINEL.encode() not in db_bytes


def test_onboard_bad_key_not_saved(client, admin_headers):
    resp = _onboard(client, admin_headers, api_key=BAD_KEY)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["ok"] is False and data["saved"] is False
    assert data["stage"] == "verify"
    # 人话报错：给下一步动作，不甩错误码/上游原文。
    assert "Key" in data["detail"]
    assert "401" not in data["detail"]
    listing = client.get("/api/v2/model-hub/catalog", headers=admin_headers)
    assert listing.json()["count"] == 0


def test_onboard_with_price_registers_pricing(client, admin_headers):
    resp = _onboard(client, admin_headers, price_per_1k_tokens=0.5)
    data = resp.json()
    assert data["ok"] is True
    assert data["pricing"]["priced"] is True
    assert data["pricing"]["price_per_1k_tokens"] == 0.5


# --------------------------------------------------------------------------- #
# 2. 新厂商标准流程：注册预设 → 出现在预设面 → 同一 onboard 路径接入
# --------------------------------------------------------------------------- #


def test_custom_preset_then_onboard(client, admin_headers):
    resp = client.post(
        "/api/v2/model-hub/presets/custom",
        json={
            "id": "newvendor",
            "label": "NewVendor",
            "base_url": "https://api.newvendor.example/v1",
            "model": "stub-model",
            "hint": "测试厂商",
        },
        headers=admin_headers,
    )
    assert resp.status_code == 200, resp.text
    presets = client.get("/api/v2/model-hub/presets", headers=admin_headers).json()["presets"]
    assert any(p["id"] == "newvendor" for p in presets)
    resp = _onboard(
        client, admin_headers, name="NewVendor Key", preset_id="newvendor", model=None
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["ok"] is True


def test_preset_never_carries_key():
    from src.ai.vendor_presets import register_custom_preset

    with pytest.raises(ValueError, match="永不带 Key"):
        register_custom_preset(
            {
                "id": "evilvendor",
                "label": "Evil",
                "base_url": "https://api.evil.example/v1",
                "model": "stub-model",
                "api_key": SENTINEL,
            }
        )


# --------------------------------------------------------------------------- #
# 3. Key 级限权/限额：超范围拦截 → 花费达上限停用+审计 → 吊销
# --------------------------------------------------------------------------- #


def test_limits_scope_cap_revoke(client, admin_headers):
    from src.ai.key_limits import evaluate_key
    from src.ai.model_config import ModelConfigError, get_model_config_store
    from src.gateway import account_usage

    config_id = _onboard(client, admin_headers).json()["model"]["id"]
    store = get_model_config_store()

    # 模型范围：把范围改成不含本模型 → 显式解析 403、目录剔除。
    resp = client.put(
        f"/api/v2/model-hub/catalog/{config_id}/limits",
        json={"allowed_models": ["other-model"]},
        headers=admin_headers,
    )
    assert resp.status_code == 200, resp.text
    with pytest.raises(ModelConfigError) as excinfo:
        store.resolve(config_id)
    assert excinfo.value.code == "KEY_MODEL_OUT_OF_SCOPE"
    from src.ai.model_router import catalog_from_store

    assert config_id not in catalog_from_store()

    # 恢复范围，记一笔已定价用量：2000 tokens × 0.5/1K = 1.0。
    client.put(
        f"/api/v2/model-hub/catalog/{config_id}/limits",
        json={"allowed_models": ["stub-model"]},
        headers=admin_headers,
    )
    assert account_usage.record_usage(
        actor="model-admin",
        key_owner="model-admin",
        model="stub-model",
        tokens_in=1000,
        tokens_out=1000,
        key_id=config_id,
        correlation_id="s3-3-test-1",
    )
    status = client.get(
        f"/api/v2/model-hub/catalog/{config_id}/key-status", headers=admin_headers
    ).json()
    assert status["spend_30d"]["cost"] == pytest.approx(1.0)
    assert status["spend_30d"]["pricing_status"] == "priced"
    assert status["last_used_at"]

    # 花费上限 0.5 < 已花 1.0 → 路由拦截 + 状态落 limit_exceeded。
    client.put(
        f"/api/v2/model-hub/catalog/{config_id}/limits",
        json={"spend_cap": 0.5},
        headers=admin_headers,
    )
    block = evaluate_key(config_id, "stub-model")
    assert block is not None and block["code"] == "KEY_SPEND_LIMIT_EXCEEDED"
    status = client.get(
        f"/api/v2/model-hub/catalog/{config_id}/key-status", headers=admin_headers
    ).json()
    assert status["limit_status"] == "limit_exceeded"
    with pytest.raises(ModelConfigError) as excinfo:
        store.resolve(config_id)
    assert excinfo.value.code == "KEY_SPEND_LIMIT_EXCEEDED"

    # 单独吊销：状态 revoked + 配置禁用，解析直接落空。
    resp = client.post(f"/api/v2/model-hub/catalog/{config_id}/revoke", headers=admin_headers)
    assert resp.status_code == 200, resp.text
    status = client.get(
        f"/api/v2/model-hub/catalog/{config_id}/key-status", headers=admin_headers
    ).json()
    assert status["limit_status"] == "revoked"
    assert status["enabled"] is False
    assert store.resolve(config_id) is None
    assert evaluate_key(config_id, "stub-model")["code"] == "KEY_REVOKED"


def test_unknown_price_spend_is_none_not_zero(client, admin_headers):
    from src.gateway import account_usage

    config_id = _onboard(
        client, admin_headers, name="Mystery", model="mystery-model"
    ).json()["model"]["id"]
    assert account_usage.record_usage(
        actor="model-admin",
        key_owner="model-admin",
        model="mystery-model",
        tokens_in=500,
        tokens_out=500,
        key_id=config_id,
        correlation_id="s3-3-test-unknown",
    )
    status = client.get(
        f"/api/v2/model-hub/catalog/{config_id}/key-status", headers=admin_headers
    ).json()
    assert status["spend_30d"]["cost"] is None
    assert status["spend_30d"]["pricing_status"] == "unknown"
    assert status["spend_30d"]["total_tokens"] == 1000


# --------------------------------------------------------------------------- #
# 4. 零泄露断言：全部端点响应 + 日志 + 备份产物无哨兵片段
# --------------------------------------------------------------------------- #


def test_zero_leak_across_endpoints_logs_and_backup(
    client, admin_headers, isolated, caplog
):
    from src.gateway import account_usage

    with caplog.at_level(logging.DEBUG):
        onboard = _onboard(
            client,
            admin_headers,
            allowed_models=["stub-model"],
            spend_cap=10.0,
        )
        config_id = onboard.json()["model"]["id"]
        responses = [
            onboard,
            client.get("/api/v2/model-hub/catalog", headers=admin_headers),
            client.get(f"/api/v2/model-hub/catalog/{config_id}", headers=admin_headers),
            client.get(f"/api/v2/model-hub/catalog/{config_id}/key-status", headers=admin_headers),
            client.put(
                f"/api/v2/model-hub/catalog/{config_id}/limits",
                json={"spend_cap": 9.0},
                headers=admin_headers,
            ),
            client.post(f"/api/v2/model-hub/catalog/{config_id}/revoke", headers=admin_headers),
            client.get("/api/v2/model-hub/presets", headers=admin_headers),
            client.get("/api/v2/model-hub/catalog/providers", headers=admin_headers),
        ]
        account_usage.record_usage(
            actor="model-admin",
            key_owner="model-admin",
            model="stub-model",
            tokens_in=10,
            tokens_out=10,
            key_id=config_id,
            correlation_id="s3-3-leak",
        )
    for resp in responses:
        assert_no_sentinel(resp.text)
    # 状态面契约：key-status 里连 "api_key" 字样都不出现。
    status_text = responses[3].text
    assert "api_key" not in status_text
    # 日志全文无哨兵片段。
    assert_no_sentinel(caplog.text)

    # 备份产物：源目录里放模型库 + 各类密钥文件，备份后逐一核验排除。
    import os
    import shutil

    source = isolated / "backup_source"
    source.mkdir()
    shutil.copy(os.environ["JARVIS_MODEL_CONFIG_DB"], source / "model_registry.sqlite3")
    (source / "model_config.key").write_bytes(b"fake-master-key-material")
    (source / "master.key").write_bytes(b"fake-kek")
    (source / "master.kek").write_bytes(b"fake-kek-wrapped")
    (source / "normal.txt").write_text("ordinary data", encoding="utf-8")

    from src.backup.backup_manager import (
        BackupManager,
        BackupSource,
        BackupType,
    )

    manager = BackupManager(
        backup_dir=isolated / "backups",
        source_paths={BackupSource.CONFIG: source},
    )
    meta = manager.create_backup(
        backup_type=BackupType.FULL, description="s3-3 leak check", compress=False
    )
    # 备份载荷是 JSON（compress=False 时不压缩）：直接全文核验。
    payload_text = open(meta.file_path, "rb").read().decode("utf-8", "ignore")
    for banned in ("model_registry.sqlite3", "model_config.key", "master.key", "master.kek"):
        assert banned not in payload_text, f"密钥材料进了备份：{banned}"
    assert "normal.txt" in payload_text
    assert SENTINEL not in payload_text
    # 排除计数：4 个密钥文件都被走查跳过（库/主密钥/保管库 KEK×2）。
    assert manager._excluded_key_files == 4
