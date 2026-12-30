"""Grant residual guards (grant-check-c 20261227).

Desktop auto-login consent, HIPAA PHI authorization and GDPR
consent tampered rows: a false-shaped consent never grants,
containers never ride or crash, a bare-string authorized list
never substring-grants, and one tampered consent row never
poisons the whole history.
"""
import pytest

SECRET = {"api_key": "SECRET123"}


def test_desktop_consent_only_true_bool_grants(tmp_path):
    from src.desktop.auto_login import AutoLogin

    store = AutoLogin(tmp_path)
    for garbage in ("false", "true", 1, 0, None, SECRET, ["x"]):
        with pytest.raises(ValueError):
            store.record_consent(garbage)
        assert store.consent() is None
    store.record_consent(False)
    assert store.consent() == "denied"
    store.record_consent(True)
    assert store.consent() == "granted"
    # Garbage after a real decision never flips it.
    with pytest.raises(ValueError):
        store.record_consent("false")
    assert store.consent() == "granted"


def test_gdpr_tampered_rows_never_poison_consent():
    from src.compliance.gdpr import ConsentManager, ConsentRecord

    cm = ConsentManager()
    cm.grant_consent("u1", "marketing")
    cm._consents["u1"].append(SECRET)
    cm._consents["u1"].append("marketing")
    assert cm.has_consent("u1", "marketing") is True
    history = cm.get_consent_history("u1")
    assert len(history) == 1 and isinstance(history[0], ConsentRecord)
    assert len(cm.get_active_consents("u1")) == 1
    assert cm.get_expired_consents() == []
    # Garbage withdrawal reason refuses, consent stays granted.
    assert cm.withdraw_consent("u1", "marketing", reason=SECRET) is None
    assert cm.has_consent("u1", "marketing") is True
    withdrawn = cm.withdraw_consent("u1", "marketing", reason="no longer")
    assert withdrawn is not None
    assert cm.has_consent("u1", "marketing") is False


def test_gdpr_bare_string_history_and_metadata():
    from src.compliance.gdpr import ConsentManager

    cm = ConsentManager()
    cm._consents["u"] = "marketing"
    assert cm.has_consent("u", "marketing") is False
    assert cm.get_consent_history("u") == []
    assert cm.get_active_consents("u") == []
    assert cm.withdraw_consent("u", "marketing") is None
    with pytest.raises(ValueError):
        cm.grant_consent("u", "marketing")
    cm2 = ConsentManager()
    record = cm2.grant_consent("u2", "marketing")
    record.metadata = SECRET
    withdrawn = cm2.withdraw_consent("u2", "marketing", reason="stop")
    assert withdrawn is not None
    assert withdrawn.metadata == {"withdrawal_reason": "stop"}
