"""Keycloak audit guard: step-up authentication judgement."""
from src.common.auth_value import judged_step_up, step_up_may_proceed


def _call(**kw):
    base = dict(sensitivity="routine", auth_methods=["local_session"],
                auth_age_seconds=60, space_id="space-a",
                session_space_id="space-a", revoked=False,
                owner_confirmed=False)
    base.update(kw)
    return judged_step_up(**base)


def test_routine_same_space_proceeds():
    assert _call() == "proceed"
    assert step_up_may_proceed(_call()) is True


def test_revoked_and_cross_space_refused():
    assert _call(revoked=True) == "refuse_revoked"
    assert _call(session_space_id="space-b") == "refuse_cross_space"
    assert step_up_may_proceed("refuse_revoked") is False


def test_sensitive_needs_fresh_strong_factor():
    assert _call(sensitivity="sensitive") == "step_up_required"
    assert _call(sensitivity="sensitive",
                 auth_methods=["password", "otp"],
                 auth_age_seconds=301) == "step_up_required"
    assert _call(sensitivity="sensitive",
                 auth_methods=["password", "webauthn"],
                 auth_age_seconds=300) == "proceed"


def test_critical_needs_fresher_strong_and_owner_confirm():
    assert _call(sensitivity="critical",
                 auth_methods=["passkey"], auth_age_seconds=121,
                 owner_confirmed=True) == "step_up_required"
    assert _call(sensitivity="critical",
                 auth_methods=["passkey"], auth_age_seconds=60,
                 owner_confirmed=False) == "refuse_no_owner_confirm"
    assert _call(sensitivity="critical",
                 auth_methods=["hardware_key"], auth_age_seconds=120,
                 owner_confirmed=True) == "proceed"


def test_garbage_reads_none_never_proceeds():
    assert _call(sensitivity="urgent") is None
    assert _call(auth_methods=["magic"]) is None
    assert _call(auth_methods="otp") is None
    assert _call(auth_age_seconds=True) is None
    assert _call(auth_age_seconds=-1) is None
    assert _call(revoked=1) is None
    assert _call(space_id="") is None
    assert step_up_may_proceed(None) is False
    assert step_up_may_proceed("garbage") is False
