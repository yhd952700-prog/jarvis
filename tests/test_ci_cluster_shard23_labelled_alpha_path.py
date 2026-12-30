"""ci-cluster-shard23: short alpha labelled values
(invite_code-abcdef / ssh_key-abcdef) rode exam text while
digit/long values already refused; labelled path segments
(身份证号-<digits>.txt / magic.link.<value>.txt) rode
secret_path while the identity faces already refused them.
Bare topic/prose and topic directory names keep."""
from src.common import distill_value as dv
from src.common.mascot_value import _labelled_bad_text
from src.common.secret_value import secret_path


def test_short_alpha_labelled_value_refused():
    for bad in ("invite_code-abcdef alpha?",
                "ssh_key-abcdef alpha?",
                "invite_code-abcdef", "ssh_key-abcdef",
                "reset_code-abcdef", "magic_link-abcdef"):
        assert _labelled_bad_text(bad) is True, bad
        assert dv.exam_text_or_none(bad) is None, bad
    for good in ("invite_code?", "ssh_key explained?",
                 "magic_link?", "credit score explained?",
                 "token count 5?", "password manager notes?"):
        assert _labelled_bad_text(good) is False, good


def test_labelled_path_segment_refused():
    for bad in ("/tmp/身份证号-110101199001011234.txt",
                "/tmp/magic.link.abcdef123456.txt",
                "/tmp/credit.sc0re.750.txt",
                "/tmp/magic_1ink-abcdef123456.txt",
                "/tmp/invite_code-abcdef.txt"):
        assert secret_path(bad) is None, bad
    for good in ("/tmp/notes.txt", "/tmp/password-manager.txt",
                 "/tmp/vault.db", "/tmp/null.txt",
                 "/tmp/mary-ann.txt", "/tmp/account-alice.txt",
                 "/tmp/test_card_short_number_masked0/x.db",
                 "/home/u/.jarvis/vault.db"):
        assert secret_path(good) == good, good
