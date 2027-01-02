"""CI 53089157813 shard-4 / WCAG / Semgrep regression guards.

Store-generated ids were randomly refused by the identity/secret
judgement battery (~1-2% of UUID/hex draws read secret/PII-shaped):
create_provider died on its own credential_ref and get_office
returned None for a just-created office. Exact generated shapes
are canonical (ci57 twin); no widening for user-supplied names.
"""

from src.common.secret_value import secret_name
from src.common.space_value import space_id_or_none

# Measured refused draws before the fix (5/300 credential_refs,
# 3/300 office ids on the baseline tree).
_BAD_CREDENTIAL_REFS = [
    "model_hub:account:ac10fcf3-fd96-438d-9ca0-e8a890bf2ed0",
    "model_hub:account:85c108ac-5fa9-4004-ae64-2e9496f26064",
    "model_hub:account:6922fc00-dd22-439d-99c1-6167892aa4d5",
]
_BAD_OFFICE_IDS = [
    "of-4738d0b568044310",
    "of-2561fd7318b6488c",
    "of-f59679aab1c647d0",
]


def test_generated_credential_refs_are_canonical():
    for ref in _BAD_CREDENTIAL_REFS:
        assert secret_name(ref) == ref


def test_generated_vault_entry_keys_are_canonical():
    # vault/entry/<uuid4hex> (CI shard19 setup died on random draw).
    import uuid

    for _ in range(50):
        key = f"vault/entry/{uuid.uuid4().hex}"
        assert secret_name(key) == key
    assert secret_name(
        "vault/entry/" + "a" * 32 + ".__ownership__") is None
    assert secret_name("../vault/entry/" + "a" * 32) is None


def test_generated_office_ids_are_canonical():
    for oid in _BAD_OFFICE_IDS:
        assert space_id_or_none(oid) == oid


def test_generated_bot_ids_and_jti_are_canonical():
    # bot-<hex12> refused 6/300, jti uuid ~1/200 (CI 53097609464
    # space_isolation + AUTH_TOKEN_INVALID on fresh creations).
    from src.common.space_value import bot_id_or_none
    from src.common.token_value import jti_or_none

    for bid in ("bot-3164ab59c184", "bot-317aea705d85",
                "bot-62d0b204b2b6", "bot-e1a75f5890b4"):
        assert bot_id_or_none(bid) == bid
    jti = "6a66cc84-0718-4221-ab12-ae935209d0d0"
    assert jti_or_none(jti) == jti
    assert bot_id_or_none("bot-3164ab59c184/evil") is None


def test_minted_uuid_jti_survives_judged_payload():
    # CI 53247282911 shard16: JwtManager verify returned None for
    # a fresh token; auth_value judged_payload was the second
    # face of the ci97609464 uuid-jti refusal (~7/3000 draws,
    # _split_secret reads some UUIDs secret/PII-shaped). The
    # jtis below are measured refused draws before the fix.
    import time

    from src.common.auth_value import judged_payload_or_none

    now = int(time.time())
    base = {"sub": "user123", "type": "access",
            "scopes": ["read", "write"], "iss": "jarvis-ai-os",
            "iat": now, "exp": now + 3600}
    for jti in ("7920973a-f912-4e85-8deb-093965458269",
                "bc31b5e4-a630-4c45-a69e-2aa4927e35fa",
                "bc8f4f32-0b30-4bb7-95ef-092409611025",
                "aa16cef5-0f1c-4d09-aeef-31bcad5f03e1"):
        out = judged_payload_or_none({**base, "jti": jti})
        assert out is not None and out["jti"] == jti
    # Non-uuid jti keeps the strict judgement.
    assert judged_payload_or_none(
        {**base, "jti": "id\u034f"}) is None


def test_generated_shape_exemption_does_not_widen():
    # Garbage shapes still refuse; exemption is exact-shape only.
    assert secret_name(
        "model_hub:account:ac10fcf3-fd96-438d-9ca0-e8a890bf2ed0"
        ".__ownership__") is None
    assert space_id_or_none("../of-4738d0b568044310") is None
    assert space_id_or_none("of-4738d0b568044310/evil") is None


def test_sqlite_judgement_waits_for_sidecar_warmup(monkeypatch):
    """Lifespan's first sqlite connect must not die on lazy-routes
    warmup (WCAG gate): transport waits bounded, never fabricates.
    """
    import src.dual_engine.computer as computer
    import src.dual_engine.sqlite_no_mmap_judgement as judgement

    seen = {}

    def fake_ensure(wait_for_warmup=False):
        seen["wait_for_warmup"] = wait_for_warmup
        return object()

    monkeypatch.setattr(
        computer, "ensure_default_supervisor", fake_ensure)
    monkeypatch.setattr(
        judgement, "sidecar_transport",
        lambda supervisor: lambda request: {"ok": True})
    assert judgement._supervisor_transport({}) == {"ok": True}
    assert seen["wait_for_warmup"] is True
