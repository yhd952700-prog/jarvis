"""Presidio whole-package POC (Actions heavy run).

Installs are done by tools-verify from hashed requirements plus the
pinned spaCy model wheel; this script true-runs analyzer+anonymizer
through the Jarvis single exit and asserts CN/EN entities redact.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.presidio_pii import (  # noqa: E402
    presidio_analyze, presidio_anonymize, presidio_status)

status = presidio_status()
print(status)
assert status["ready"], status

samples = [
    ("联系邮箱 zhang.san@example.com，手机 13812345678，"
     "身份证 110101199003074512，银行卡 4111 1111 1111 1111。",
     ["zhang.san@example.com", "13812345678",
      "110101199003074512", "4111"]),
    ("Please call Mr. John Smith at +1 415 555 0100.", ["John Smith"]),
    ("IBAN DE89370400440532013000 please", ["DE89370400440532013000"]),
]
for text, secrets in samples:
    found = presidio_analyze(text)
    print([(f["entity_type"], f["start"], f["end"]) for f in found])
    assert found, text
    redacted = presidio_anonymize(text)
    print(redacted)
    for secret in secrets:
        assert secret not in redacted, (secret, redacted)
    assert "[REDACTED]" in redacted

# Knowledge shell must ride the same engine when installed.
from src.knowledge.pii import redact_text  # noqa: E402

out = redact_text("手机 13900001111 邮箱 a@b.example.com")
print(out)
assert "13900001111" not in out and "a@b.example.com" not in out
print("PRESIDIO POC PASS")
