"""ci-other-cluster-a: recipient prose in approval reason keeps.

Inbox triage request-send builds reason
``向 <recipient> 发送已编辑草稿（类别 inquiry，要点：...）``;
the colon after 要点 plus the recipient email read as labelled
PII, so create_decision_approval raised and request-send 500'd
(archive sweep x2 + cap02 send in CI run 52856532921).
Labelled email itself must still refuse.
"""
from src.common import approval_value as a


def test_recipient_prose_reason_keeps():
    reason = ("向 buyer@acme.com 发送已编辑草稿"
              "（类别 inquiry，要点：500 pcs）")
    assert a.body_or_empty(reason) == reason
    assert a.subject_or_none("contact alice@example.com")


def test_labelled_email_and_secret_still_refuse():
    assert a.subject_or_none("email: alice@example.com") is None
    assert a.body_or_empty("邮箱：alice@example.com") == ""
    assert a.body_or_empty("secret: abc123def456") == ""
