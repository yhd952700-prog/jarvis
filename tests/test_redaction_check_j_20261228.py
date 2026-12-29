"""redaction-check-j: variant/leet/wrapped labels + command forms."""
from src.common.leak_scan import scan_text
from src.common.redaction import REDACTION_VERSION, leak_violations, redact_text

V = "AbCdEfGhIjKlMnOpQrStUvWxYz012345"
P = "S3cretPassw0rdValue"


def _all_faces(text, secret):
    assert secret not in redact_text(text), text
    assert leak_violations(text), text
    assert scan_text(text), text


def test_variant_separator_labels():
    for label in ("magic•link", "magic/link", "magic密link", "invite•code",
                  "invite⁄code", "reset•code", "api•key", "access•token",
                  "client•secret", "verification•code"):
        _all_faces(f"{label}: {V} end", V)
    _all_faces("verification•code: 123456 end", "123456")


def test_leet_and_wrapped_labels():
    for label in ("p@ssword", "p4ssword", "passw0rd", "[password]",
                  "«password»", "(password)", "password•", "password。",
                  "s3cret", "t0ken", "magic_link•"):
        secret = P if "pass" in label or "p@" in label or "p4" in label else V
        _all_faces(f"{label}: {secret} end", secret)


def test_command_forms():
    _all_faces(f"aws configure set aws_secret_access_key {V}abcd end", V)
    _all_faces(f"aws configure set aws_session_token {V} end", V)
    _all_faces(f"az login -u user@example.com -p {P} end", P)
    _all_faces(f"az login --password {P} end", P)
    _all_faces(f"htpasswd -nb user {P} end", P)
    _all_faces(f"htpasswd -bn user {P} end", P)
    _all_faces(f"openssl passwd -apr1 {P} end", P)
    _all_faces(f"openssl passwd -6 {P} end", P)


def test_benign_preserved():
    for text in ("password manager is installed",
                 "token count is 42",
                 "magic link instructions are in the docs",
                 "the password field is required",
                 "api key rotation policy",
                 "az login --help",
                 "aws configure set region us-east-1",
                 "mysql -u appuser -p",
                 "htpasswd -n user",
                 "openssl passwd -help"):
        assert redact_text(text) == text, text
        assert not leak_violations(text), text
        assert not scan_text(text), text


def test_version_bumped():
    assert REDACTION_VERSION == "31"
