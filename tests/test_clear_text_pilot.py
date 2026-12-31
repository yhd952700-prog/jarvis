"""CodeQL clear-text pilot: log values are fingerprints, never raw."""
import logging
import pathlib

from src.common.redaction import log_fingerprint


def test_fingerprint_irreversible_and_stable():
    secret = "super-secret-value-123"
    fp = log_fingerprint(secret)
    assert fp.startswith("sha256:") and len(fp) == 19
    assert secret not in fp
    assert log_fingerprint(secret) == fp
    assert log_fingerprint("other") != fp


def test_fingerprint_empty_none():
    assert log_fingerprint(None) == "none"
    assert log_fingerprint("") == "empty"


def test_jwt_handler_no_raw_secret_in_logs():
    src = pathlib.Path("src/security/jwt_handler.py").read_text(encoding="utf-8")
    assert "%s=%r is a placeholder" not in src
    assert "log_fingerprint(secret)" in src
    assert "log_fingerprint(subject)" in src


def test_placeholder_warning_does_not_leak(monkeypatch, caplog):
    from src.security import jwt_handler

    monkeypatch.setenv(jwt_handler.JWT_SECRET_ENV, "changeme")
    with caplog.at_level(logging.WARNING):
        jwt_handler._configured_secret()
    assert "changeme" not in caplog.text
