"""ci-orphan-cluster50: judged params aliases + vendor redact order.

alert/reminder judged_*_params were the last two wrapper copies
delegating to the wide failure_params_or_none (a23 guard red);
they alias the narrow failure_params_judged like the other 52.
Vendor token shapes redact before the generic label-space rule:
"session 00D<org>!<session>" had its org id eaten by label-space
and the session suffix left whole (leak-check-g).
"""
from src.common.alert_value import judged_alert_params
from src.common.failure_value import failure_params_judged
from src.common.redaction import leak_violations, redact_text
from src.common.reminder_value import judged_reminder_params


def test_alert_reminder_params_are_narrow_aliases():
    assert judged_alert_params is failure_params_judged
    assert judged_reminder_params is failure_params_judged
    assert judged_alert_params({"api_key": "x", "a": 1}) == {"a": 1}
    assert judged_reminder_params("bare") is None


def test_salesforce_session_redacts_whole():
    text = "session 00DFakeOrgId12345!FakeSalesforceSession0123456789abcdefghij"
    out = redact_text(text)
    assert "FakeSalesforce" not in out
    assert "00DFakeOrgId12345" not in out
    assert leak_violations(text)
