"""knowledge-check-e guards: authority registry live-object tamper,
pii/security roster tamper substring bypass, default-policy tamper."""
import pytest

import src.knowledge.pii as pii
from src.knowledge.authority import (
    KNOWLEDGE_STORES, authoritative_store, stores_by_role)
from src.knowledge.pii import (
    KnowledgePiiPolicy, redact_text, set_knowledge_pii_policy)
from src.knowledge.security import KnowledgeSecurityPolicy


@pytest.fixture(autouse=True)
def _reset_default():
    pii._default_policy = None
    yield
    pii._default_policy = None


def test_authority_returns_copies_not_live_registry():
    store = authoritative_store("enterprise_kb")
    store["role"] = "HACKED"
    assert KNOWLEDGE_STORES[0]["role"] == "authoritative"
    rows = stores_by_role("authoritative")
    rows[0]["id"] = "HACKED"
    assert KNOWLEDGE_STORES[0]["id"] == "enterprise_kb"


def test_authority_garbage_id_neutral_no_echo():
    with pytest.raises(KeyError) as exc:
        authoritative_store({"api_key": "SECRET123"})
    assert "SECRET123" not in str(exc.value)
    assert stores_by_role({"api_key": "SECRET123"}) == ()


def test_pii_roster_tamper_no_substring_bypass():
    pol = KnowledgePiiPolicy(allowed_users=["alice"])
    pol.allowed_users = "alice"
    assert pol.check_operation("read", "ali") is False
    assert pol.check_operation("read", "alice") is True
    pol.allowed_operations = "read"
    assert pol.check_operation("rea", "alice") is False
    pol.allowed_users = {"alice": 1}
    assert pol.check_operation("read", "alice") is False


def test_security_roster_tamper_no_substring_bypass():
    sec = KnowledgeSecurityPolicy(allowed_users=["alice"])
    sec.allowed_users = "alice"
    assert sec.validate_retrieval("ali", [])["allowed"] is False
    assert sec.validate_retrieval("alice", [])["allowed"] is True
    sec.allowed_users = {"alice": 1}
    assert sec.validate_retrieval("alice", [])["allowed"] is False


def test_security_evil_user_id_neutral_deny():
    class Evil:
        @property
        def id(self):
            raise RuntimeError("SECRET123")
    out = KnowledgeSecurityPolicy().validate_retrieval(Evil(), [])
    assert out["allowed"] is False
    assert "SECRET123" not in str(out)


def test_tampered_default_policy_rebuilt_not_crash():
    pii._default_policy = object()
    assert "a@b.com" not in redact_text("mail a@b.com")


def test_subclass_fake_redact_refused():
    class Fake(KnowledgePiiPolicy):
        def redact_text(self, text):
            return text
    with pytest.raises(TypeError):
        set_knowledge_pii_policy(Fake())
    assert "a@b.com" not in redact_text("mail a@b.com")
