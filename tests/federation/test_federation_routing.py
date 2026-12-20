"""贾维斯之间协作 + 成本路由质量闭环（V3-V10 下一档 E）。

负测重点：对外发送未批准绝不发出、跨 Space 对端中性不存在、
入站令牌错拒、入站只登记待批不执行、协议非法 fail-closed、
轻档质量可信跌破八成自动停降级、节省未知价不报 0。
"""

from __future__ import annotations

import json

import pytest

from src.ai import routing_quality
from src.federation import core
from src.federation.core import FederationError


@pytest.fixture()
def state(tmp_path, monkeypatch):
    path = tmp_path / "federation.json"
    monkeypatch.setenv("JARVIS_FEDERATION_STATE_FILE", str(path))
    return path


@pytest.fixture()
def approvals(monkeypatch):
    """审批账替身：记录建单，状态可控。"""
    created = []
    statuses = {}

    def fake_create(**kwargs):
        approval_id = f"ap-{len(created) + 1}"
        created.append({**kwargs, "approval_id": approval_id})
        statuses[approval_id] = "pending"
        return {"run_id": "run-1", "approval_id": approval_id, "approval": {}}

    def fake_status(approval_id):
        if approval_id not in statuses:
            return None
        return {"approval_id": approval_id, "status": statuses[approval_id]}

    monkeypatch.setattr(
        "src.gateway.decision_approval.create_decision_approval", fake_create
    )
    monkeypatch.setattr(
        "src.gateway.decision_approval.decision_status", fake_status
    )
    return created, statuses


def _peer_card(url="https://peer.example/a2a"):
    return core.parse_agent_card(
        {
            "name": "Supplier AI",
            "description": "quotes",
            "version": "1.0",
            "supportedInterfaces": [
                {
                    "url": url,
                    "protocolBinding": "JSONRPC",
                    "protocolVersion": "1.0",
                }
            ],
            "capabilities": {"streaming": False},
            "defaultInputModes": ["text/plain"],
            "defaultOutputModes": ["text/plain"],
            "skills": [
                {"id": "quote", "name": "Quote", "description": "q",
                 "tags": ["quote"]}
            ],
        }
    )


def _register(state, space_id="space-a"):
    return core.register_peer(
        "https://peer.example/.well-known/agent-card.json",
        space_id=space_id,
        owner="owner-1",
        fetcher=lambda url: _peer_card(),
    )


# ─── Agent Card / 协议 ────────────────────────────────────────────


def test_own_card_roundtrip_via_sdk():
    card = core.build_agent_card("https://jarvis.example")
    parsed = core.parse_agent_card(card)
    assert parsed["name"] == "Jarvis"
    assert parsed["interface_url"].endswith("/v1/federation/inbound")
    assert parsed["skills"][0]["id"] == "negotiate-task"


def test_bad_card_fail_closed():
    with pytest.raises(FederationError):
        core.parse_agent_card({"name": "X", "bogusField": 1})
    with pytest.raises(FederationError):
        core.parse_agent_card({"supportedInterfaces": []})
    with pytest.raises(FederationError):
        _peer_card("http://evil.example/a2a")  # http 非 loopback 拒


def test_register_peer_token_hash_only(state):
    peer = _register(state)
    assert peer["inbound_token"]
    raw = state.read_text(encoding="utf-8")
    assert peer["inbound_token"] not in raw  # 明文不落盘
    listed = core.list_peers(space_id="space-a")
    assert listed[0]["name"] == "Supplier AI"
    assert "token_sha256" not in listed[0]
    assert core.list_peers(space_id="space-b") == []


# ─── 出站审批门 ───────────────────────────────────────────────────


def test_propose_only_creates_approval(state, approvals):
    created, _ = approvals
    peer = _register(state)
    neg = core.propose_message(
        peer["id"], "请报 1000 件价格",
        space_id="space-a", submitted_by="owner-1", owner="owner-1",
    )
    assert neg["status"] == "pending_approval"
    assert created[0]["operation"] == "federation.external_send"
    assert created[0]["space_id"] == "space-a"


def test_propose_cross_space_peer_neutral(state, approvals):
    peer = _register(state, space_id="space-a")
    with pytest.raises(FederationError) as exc:
        core.propose_message(
            peer["id"], "hi", space_id="space-b",
            submitted_by="owner-1", owner="owner-1",
        )
    assert exc.value.code == "peer_not_found"


def test_dispatch_refused_until_approved(state, approvals):
    _, statuses = approvals
    peer = _register(state)
    neg = core.propose_message(
        peer["id"], "hi", space_id="space-a",
        submitted_by="owner-1", owner="owner-1",
    )
    sent = []
    with pytest.raises(FederationError) as exc:
        core.dispatch_approved(
            neg["id"], sender=lambda u, e: sent.append(e) or {}
        )
    assert exc.value.code == "not_approved"
    assert sent == []  # 未批准绝不发出

    statuses[neg["approval_id"]] = "approved"

    def sender(url, envelope):
        sent.append((url, envelope))
        return {"result": {"task": {"id": "task-9"}}}

    done = core.dispatch_approved(neg["id"], sender=sender)
    assert done["status"] == "sent"
    assert done["task_id"] == "task-9"
    url, envelope = sent[0]
    assert url == "https://peer.example/a2a"
    assert envelope["method"] == "message/send"
    assert envelope["params"]["message"]["parts"][0]["text"] == "hi"


# ─── 入站只登记待批 ───────────────────────────────────────────────


def test_inbound_registers_pending_only(state, approvals):
    created, _ = approvals
    peer = _register(state)
    payload = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "message/send",
        "params": {
            "message": {
                "messageId": "m1",
                "role": "ROLE_USER",
                "parts": [{"text": "我们能供货，谈谈价格"}],
            }
        },
    }
    with pytest.raises(FederationError) as exc:
        core.receive_inbound("wrong-token", payload)
    assert exc.value.code == "unauthorized"

    out = core.receive_inbound(peer["inbound_token"], payload)
    assert out["status"] == "pending_approval"
    assert created[-1]["operation"] == "federation.inbound_request"
    rows = core.list_negotiations(space_id="space-a")
    assert rows[-1]["direction"] == "inbound"
    assert rows[-1]["status"] == "inbound_pending_approval"


def test_status_count_only(state, approvals):
    _register(state)
    status = core.federation_status(space_id="space-a")
    assert status["peers"] == 1
    assert status["approval_gated"] is True
    assert "Supplier" not in json.dumps(status)


# ─── 成本路由质量闭环 ─────────────────────────────────────────────


@pytest.fixture()
def quality(tmp_path, monkeypatch):
    path = tmp_path / "quality.json"
    monkeypatch.setenv("JARVIS_ROUTING_QUALITY_FILE", str(path))
    return path


def test_quality_insufficient_does_not_block(quality):
    for _ in range(3):
        routing_quality.record_outcome("light", success=False)
    status = routing_quality.quality_status()
    assert status["judgement"]["verdict"] == "insufficient"
    assert status["light_allowed"] is True
    assert status["estimated_savings_usd"] is None  # 未知价不报 0


def test_quality_regressed_stops_downgrade(quality):
    for _ in range(30):
        routing_quality.record_outcome("light", success=False, escalated=True)
    status = routing_quality.quality_status()
    assert status["judgement"]["verdict"] == "regressed"
    assert status["light_allowed"] is False
    assert routing_quality.light_allowed() is False
    assert status["light"]["escalated"] == 30


def test_quality_healthy_and_savings(quality):
    for _ in range(40):
        routing_quality.record_outcome(
            "light", success=True, estimated_savings_usd=0.001
        )
    status = routing_quality.quality_status()
    assert status["light_allowed"] is True
    assert status["estimated_savings_usd"] == pytest.approx(0.04)
