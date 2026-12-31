"""sentinel-check 20261226 guards: credential sentinel residual shapes."""
import pytest

from src.portable_export.sentinel import (
    CredentialHit,
    CredentialSentinelError,
    assert_clean,
    scan_bytes,
)

A = "a" * 30


def test_encoded_views_do_not_evade():
    assert scan_bytes(("key sk-" + A).encode("utf-16-le"))
    assert scan_bytes(("key sk-" + A).encode("utf-16-be"))
    assert scan_bytes(("key sk-" + A).encode("utf-32-le"))
    assert scan_bytes(("sk-\u200b" + A).encode("utf-8"))
    assert scan_bytes(rb'{"note":"\u0073k-' + b"a" * 30 + rb'"}')
    assert scan_bytes(rb'{"note":"\x73k-' + b"a" * 30 + rb'"}')


def test_unquoted_and_header_assignments():
    assert scan_bytes(b"DEEPSEEK_API_KEY=abcd1234efgh5678ijkl")
    assert scan_bytes(b"password: hunter2hunter2")
    assert scan_bytes(b"Server=db;User Id=sa;Password=hunter2hunter2;")
    assert scan_bytes(b'{"token": "abcd1234efgh5678"}')
    assert scan_bytes(b"api_key=`abcd1234efgh5678`")
    assert scan_bytes(b'password = "correct horse battery"')
    assert scan_bytes(
        b"Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789")
    assert scan_bytes(b"Authorization: Basic dXNlcjpodW50ZXIyaHVudGVyMg==")
    assert scan_bytes(b"https://user:hunter2hunter2@example.com/path")
    assert scan_bytes(b"{'api_key_enc': '0123456789abcdef'}")


def test_vendor_and_keyfile_shapes():
    samples = [
        "sk_live_" + "a" * 24,
        "whsec_" + A,
        "xai-" + A,
        "gsk_" + A,
        "hf_" + A,
        "npm_" + A,
        "pypi-" + A,
        "glpat-" + "a" * 20,
        "123456789:AA" + A,
        "AGE-SECRET-KEY-1" + "Q" * 40,
        "-----BEGIN ENCRYPTED PRIVATE KEY-----",
        "PuTTY-User-Key-File-2: ssh-rsa",
        "SG." + "a" * 22 + "." + "b" * 43,
        "SK" + "0123456789abcdef" * 2,
        "hvs." + A,
        "dp.st.heroku." + A,
    ]
    for sample in samples:
        assert scan_bytes(sample.encode()), sample[:12]


def test_error_never_echoes_credential_fields():
    secret = "sk-" + "b" * 30
    with pytest.raises(CredentialSentinelError) as exc:
        assert_clean(secret, f"files/{secret}.txt", ("sk-" + "c" * 30).encode())
    assert secret not in str(exc.value)
    err = CredentialSentinelError(
        "cat", "f.txt", CredentialHit(pattern=secret, detail="offset=0"))
    assert secret not in str(err)
    assert err.hit.pattern == "不可扫描内容"


def test_clean_text_still_clean():
    assert scan_bytes("普通中文叙述，没有任何凭据。".encode("utf-8")) == []
    assert scan_bytes(b"API_KEY=your-key-here-please") == []
    assert scan_bytes(b"password = \"changeme-please\"") == []
    assert scan_bytes(b"Bearer token authentication is supported") == []
    assert scan_bytes(b"https://example.com/path?x=1") == []
    assert scan_bytes(b"https://user:password@example.com/path") == []
    assert scan_bytes(b"sk-short") == []
    assert scan_bytes(b'{"credential_scan": {"performed": true, "hits": 0}}') == []
    assert scan_bytes(b'{"tokens_in": 12345678, "login_tokens": false}') == []
