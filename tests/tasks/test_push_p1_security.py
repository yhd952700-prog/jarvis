"""P1 推送安全回归（2026-12-18 全代码审计 Runtime N1/N2/N3）。

N1 任意已认证账号可开关全局推送 → 全局开关仅 owner/root，
   普通账号只能管自己订阅。
N2 Push endpoint 任意 https 无 SSRF 校验带 VAPID POST → https +
   443 + 已知推送服务域名白名单 + DNS 解析公网校验，登记与发送
   双拦，不合规不保存不发送。
N3 审批/告警/提醒 account 为空广播全部订阅账号 → account 为空
   fail-closed 不广播（只记日志/台账），有 account 只发该账号。
"""

from __future__ import annotations

import base64
import json
import os
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException

from src.gateway import push as gateway_push
from src.tasks import alert_push, approval_push, webpush
from src.tasks.reminder_notify import WebPushNotifier

FCM = "https://fcm.googleapis.com/fcm/send/abc"


@pytest.fixture(autouse=True)
def _data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    # DNS 解析打桩为公网 IP：不依赖真实 DNS；rebinding 用例单独覆写。
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    alert_push._ATTEMPTED.clear()
    approval_push._ATTEMPTED.clear()
    return tmp_path


def _sub(endpoint=FCM):
    key = ec.generate_private_key(ec.SECP256R1())
    numbers = key.public_key().public_numbers()
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()  # noqa: E731
    return {"endpoint": endpoint,
            "keys": {"p256dh": b64(raw), "auth": b64(os.urandom(16))}}


def _ctx(principal, *, owner):
    return SimpleNamespace(
        principal=principal, viewed_as_by=None,
        is_owner=owner, is_root=owner,
    )


# ── N1：全局开关仅 owner/root ─────────────────────────────────────


def test_n1_member_cannot_toggle_global_push_switch():
    for enabled in (True, False):
        with pytest.raises(HTTPException) as exc:
            gateway_push.push_set_enabled(
                gateway_push.EnabledRequest(enabled=enabled),
                context=_ctx("member1", owner=False),
            )
        assert exc.value.status_code == 403
    assert webpush.push_enabled() is False  # 开关没被动过


def test_n1_owner_can_toggle_and_member_manages_own_subscription():
    result = gateway_push.push_set_enabled(
        gateway_push.EnabledRequest(enabled=True),
        context=_ctx("root", owner=True),
    )
    assert result["enabled"] is True
    # 普通账号登记/注销自己的订阅不受影响。
    member = _ctx("member1", owner=False)
    sub = _sub()
    gateway_push.push_subscribe(
        gateway_push.SubscriptionRequest(
            endpoint=sub["endpoint"], keys=sub["keys"]),
        context=member,
    )
    assert len(webpush.list_subscriptions("member1")) == 1
    gateway_push.push_unsubscribe(
        gateway_push.UnsubscribeRequest(endpoint=sub["endpoint"]),
        context=member,
    )
    assert webpush.list_subscriptions("member1") == []


# ── N2：endpoint SSRF 校验 ────────────────────────────────────────


@pytest.mark.parametrize("endpoint", [
    "http://fcm.googleapis.com/fcm/send/abc",          # 非 https
    "https://127.0.0.1/admin",                          # 回环 IP
    "https://10.0.0.5/internal",                        # 私网 IP
    "https://192.168.1.1/router",                       # 私网 IP
    "https://169.254.169.254/latest/meta-data/",        # metadata
    "https://[::1]/admin",                              # IPv6 回环
    "https://[::ffff:127.0.0.1]/admin",                 # IPv4-mapped 回环
    "https://localhost:443/push",                       # localhost
    "https://evil.example.com/push",                    # 非白名单域名
    "https://fcm.googleapis.com.evil.example.com/x",    # 后缀伪造
    "https://evilfcm.googleapis.com/x",                 # 前缀伪造
    "https://fcm.googleapis.com:8443/fcm/send/abc",     # 非标准端口
    "https://user:pass@fcm.googleapis.com/fcm/send/a",  # userinfo
    "https://fcm.googleapis.com/fcm/send/abc#frag",     # fragment
])
def test_n2_bad_endpoints_rejected_at_subscribe(endpoint):
    webpush.set_push_enabled(True)
    with pytest.raises(ValueError):
        webpush.add_subscription("root", _sub(endpoint))
    assert webpush.list_subscriptions("root") == []  # 不保存


@pytest.mark.parametrize("endpoint", [
    "https://fcm.googleapis.com/fcm/send/abc",
    "https://updates.push.services.mozilla.com/wpush/v2/abc",
    "https://web.push.apple.com/Qabc",
    "https://db5p.notify.windows.com/w/?token=abc",
])
def test_n2_known_push_services_accepted(endpoint):
    webpush.set_push_enabled(True)
    webpush.add_subscription("root", _sub(endpoint))
    assert len(webpush.list_subscriptions("root")) == 1


def test_n2_dns_rebinding_to_private_ip_rejected(monkeypatch):
    webpush.set_push_enabled(True)
    # 白名单域名解析到 metadata/私网（rebinding）→ 登记即拒绝。
    monkeypatch.setattr(
        webpush, "_resolve_host_ips", lambda host: ["169.254.169.254"])
    with pytest.raises(ValueError):
        webpush.add_subscription("root", _sub())
    # 公网+私网混合解析同样拒绝（任一非公网即拒）。
    monkeypatch.setattr(
        webpush, "_resolve_host_ips", lambda host: ["8.8.8.8", "10.0.0.1"])
    with pytest.raises(ValueError):
        webpush.add_subscription("root", _sub())
    # 解析失败 fail-closed。
    def _boom(host):
        raise OSError("nxdomain")
    monkeypatch.setattr(webpush, "_resolve_host_ips", _boom)
    with pytest.raises(ValueError):
        webpush.add_subscription("root", _sub())
    assert webpush.list_subscriptions("root") == []


def test_n2_stored_bad_endpoint_never_sent(_data_dir):
    # 存量/被篡改的订阅库里塞内网 endpoint：发送前复校验拦下，
    # poster（带 VAPID 的 POST）绝不被调用。
    webpush.set_push_enabled(True)
    sub = _sub("https://169.254.169.254/latest/meta-data/")
    store = {"enabled": True, "subscriptions": [
        {"account": "root", "endpoint": sub["endpoint"],
         "keys": sub["keys"], "created_at": 0}]}
    path = webpush._store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(store), encoding="utf-8")
    hits = []
    result = webpush.send_push(
        webpush.TEST_PUSH, account="root",
        poster=lambda u, b, h: hits.append(u) or 201)
    assert hits == []
    assert result["sent"] == 0 and result["failed"] == 1


# ── N3：account 为空不广播 ────────────────────────────────────────


def test_n3_send_push_without_account_fails_closed():
    webpush.set_push_enabled(True)
    webpush.add_subscription("root", _sub())
    webpush.add_subscription(
        "member1", _sub("https://fcm.googleapis.com/fcm/send/xyz"))
    hits = []
    poster = lambda u, b, h: hits.append(u) or 201  # noqa: E731
    for account in (None, "", "   "):
        result = webpush.send_push(webpush.TEST_PUSH, account=account,
                                   poster=poster)
        assert result == {"sent": 0, "failed": 0, "reason": "no_account"}
    assert hits == []  # 全部订阅账号一个都没打
    # 有 account 只发该账号。
    result = webpush.send_push(webpush.TEST_PUSH, account="root",
                               poster=poster)
    assert result["sent"] == 1
    assert hits == [FCM]


def test_n3_approval_and_alert_without_account_only_ledger():
    calls = []
    sender = lambda payload, account=None: calls.append(account) or {"sent": 1}  # noqa: E731
    result = approval_push.notify_workflow_approval_pending(
        {"approval_id": "ap_no_owner", "title": "删备份"}, sender=sender)
    assert result["status"] == "skipped_no_account"
    entry = approval_push.push_ledger()["entries"]["workflow:ap_no_owner"]
    assert entry["status"] == "skipped_no_account"

    result = alert_push.notify_event(
        kind=alert_push.KIND_PATROL, event_id="patrol-no-owner",
        payload=alert_push.patrol_payload("巡检", "拉起失败"), sender=sender)
    assert result["status"] == "skipped_no_account"
    entry = alert_push.alert_ledger()["entries"]["patrol:patrol-no-owner"]
    assert entry["status"] == "skipped_no_account"
    assert calls == []  # 发送函数根本不被调用


def test_n3_reminder_push_without_account_fails_closed(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        webpush, "send_push",
        lambda payload, account=None: seen.update(account=account)
        or {"sent": 0, "failed": 0, "reason": "no_account"})
    results = WebPushNotifier().notify("提醒", "正文")
    assert seen["account"] is None
    assert results[0].ok is False
    assert results[0].detail == "push_not_sent:no_account"
