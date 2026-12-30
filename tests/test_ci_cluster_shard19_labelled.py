"""ci-cluster-shard19: labelled-secret judgement must not
fabricate a label/value from prose or a numeric id suffix,
while true labelled values still refuse."""
from src.common.mascot_value import _labelled_bad_text
from src.common.session_value import secret_shaped_text


def test_prose_and_numeric_suffix_keep():
    for good in ("junk-7312", "junk-7316", "junk-7318",
                 "junk-7319", "held-1",
                 "Bank account explained, pin count is 3.",
                 "bank account explained", "pin count is 3",
                 "credit score explained", "password manager",
                 "token count 5"):
        assert _labelled_bad_text(good) is False, good
        assert secret_shaped_text(good) is False, good


def test_labelled_values_still_refuse():
    for bad in ("bank account 123456789",
                "bank account number is 123456",
                "credit score 750", "credit score is 750",
                "pin code 1234", "my pin is 1234",
                "bank_account-123456789",
                "magic_1ink abc123XYZ9", "credit sc0re 750",
                "passw0rd"):
        assert _labelled_bad_text(bad) is True, bad
        assert secret_shaped_text(bad) is True, bad
