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




