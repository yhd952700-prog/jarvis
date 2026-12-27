"""delegate-check-b guards (20261227): residual delegate faces fail-closed."""
import threading
from unittest.mock import MagicMock, patch

import pytest

from src.ai.network_gateway import AgentNetworkGateway, MessageStatus


def _gw(**over):
    gw = AgentNetworkGateway.__new__(AgentNetworkGateway)
    gw._identity = MagicMock(); gw._trust = MagicMock()
    gw._policy = MagicMock(); gw._bus = MagicMock(); gw.registry = MagicMock()
    gw.min_trust_score = over.get("floor", 0.0)
    gw._audit = []; gw._lock = threading.RLock()
    tgt = MagicMock()
    tgt.registered = over.get("registered", True)
    tgt.identity_id = "id1"
    tgt.capabilities = over.get("capabilities", ["read"])
    gw.registry.get.return_value = tgt
    ident = MagicMock(); ident.id = "id1"; ident.scope.value = "s"
    gw._identity.get_identity_by_principal.return_value = ident
    gw._trust.is_revoked.return_value = False
    sc = MagicMock(); sc.score = over.get("score", 1.0)
    gw._trust.get_score.return_value = sc
    dec = MagicMock(); dec.is_allowed = True
    dec.decision = "allow"; dec.traceability = "t"
    gw._policy.evaluate_simple.return_value = dec
    routed = MagicMock(); routed.status = MessageStatus.DELIVERED
    routed.id = "m1"; routed.metadata = {}
    gw._bus.route.return_value = routed
    return gw


def test_gateway_garbage_denied_no_secret_audit():
    gw = _gw(registered="false", capabilities="readwrite",
             score=float("nan"), floor=float("nan"))
    r = gw.delegate("req", "tgt", "read")
    assert r["status"] == "denied"
    gw2 = _gw()
    gw2.registry.get.return_value = None
    r2 = gw2.delegate("req", {"api_key": "SECRET"}, "act")
    assert r2["status"] == "denied"
    assert "SECRET" not in str(r2["audit"])
    gw3 = _gw()
    assert gw3.delegate("req", "tgt", "read", params="bare")["status"] == "denied"
    gw4 = _gw()
    assert gw4.delegate({"x": 1}, "tgt", "read")["status"] == "denied"
    gw5 = _gw()
    assert gw5.delegate("req", "tgt", {"x": 1})["status"] == "denied"
    # legit still allowed
    assert _gw().delegate("req", "tgt", "read", params={"k": 1})["status"] == "allowed"


def test_assert_delegate_container_space_not_same():
    import src.gateway.config_consumption as cc
    bots = {"a": {"space_id": {"api_key": "SECRET"}, "advanced_config": {}},
            "b": {"space_id": {"api_key": "SECRET"}, "advanced_config": {}}}
    with patch.object(cc, "_bot_of", lambda o, b: bots.get(b)), \
         patch("src.workbench.advanced_config.collaboration_allowed",
               lambda cfg, bid, same_space: True):
        with pytest.raises(cc.DelegateNotAllowed):
            cc.assert_delegate_allowed("o", "a", "b")
        with pytest.raises(cc.DelegateNotAllowed):
            cc.assert_delegate_allowed("o", {"x": 1}, "b")
        with pytest.raises(cc.DelegateNotAllowed):
            cc.assert_delegate_allowed({"x": 1}, "a", "b")
    # legit same space still allowed
    bots2 = {"a": {"space_id": "s1", "advanced_config": {}},
             "b": {"space_id": "s1", "advanced_config": {}}}
    with patch.object(cc, "_bot_of", lambda o, b: bots2.get(b)), \
         patch("src.workbench.advanced_config.collaboration_allowed",
               lambda cfg, bid, same_space: True):
        cc.assert_delegate_allowed("o", "a", "b")


def test_team_delegate_request_strict():
    from pydantic import ValidationError
    from src.gateway.ai_management import TeamDelegateRequest
    for kw in (dict(approval_required=1), dict(approval_required="false"),
               dict(step_total=True), dict(timeout=float("inf")),
               dict(timeout=float("nan"))):
        with pytest.raises(ValidationError):
            TeamDelegateRequest(**kw)
    ok = TeamDelegateRequest(role="coder", task="t", approval_required=True,
                             step_total=2, timeout=60)
    assert ok.approval_required is True and ok.step_total == 2
