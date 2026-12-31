"""Cert residual guard (cert-check 2026-12-27).

Probe-proven: https_proxy served an expired cert and a world-readable
key, crashed with tracebacks on garbage/out-of-range ports, a
directory cert and a cert/key mismatch, forwarded to an arbitrary
public backend host from env, and built the backend URL by string
concatenation so a request path of ``@evil.example.com/x`` retargeted
the proxy (with the caller's Authorization header) to that host.
Content-Length garbage crashed, negative/huge lengths read unbounded.
start_jarvis probed HTTPS readiness with CERT_NONE, so any TLS server
presenting any cert read as "ready".
"""
from __future__ import annotations

import datetime
import os
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from src.common import cert_value as cv

REPO_ROOT = Path(__file__).resolve().parents[1]
UTC = datetime.timezone.utc


def _pair(tmp_path, name, nb, na, key_mode=0o600):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subj = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    cert = (
        x509.CertificateBuilder().subject_name(subj).issuer_name(subj)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(nb).not_valid_after(na)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost")]), False)
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / f"{name}.pem"
    key_path = tmp_path / f"{name}.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    os.chmod(key_path, key_mode)
    return str(cert_path), str(key_path)


@pytest.fixture(scope="module")
def pairs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("certs")
    now = datetime.datetime.now(UTC)
    return {
        "valid": _pair(tmp, "valid", now - datetime.timedelta(days=1),
                       now + datetime.timedelta(days=30)),
        "expired": _pair(tmp, "expired", datetime.datetime(2020, 1, 1, tzinfo=UTC),
                         datetime.datetime(2021, 1, 1, tzinfo=UTC)),
        "future": _pair(tmp, "future", now + datetime.timedelta(days=2),
                        now + datetime.timedelta(days=30)),
        "loose": _pair(tmp, "loose", now - datetime.timedelta(days=1),
                       now + datetime.timedelta(days=30), key_mode=0o644),
    }


def test_tls_pair_expiry_mismatch_and_shapes(pairs, tmp_path):
    cert, key = pairs["valid"]
    assert cv.judged_tls_pair(cert, key) == (cert, key)
    assert cv.tls_pair_reason(cert, key) is None
    for name in ("expired", "future"):
        c, k = pairs[name]
        assert cv.judged_tls_pair(c, k) is None, name
        assert cv.tls_pair_reason(c, k) in ("expired", "not_yet_valid")
    # mismatch, cert==key, directory, garbage, swapped
    assert cv.judged_tls_pair(pairs["expired"][0], key) is None
    assert cv.judged_tls_pair(key, key) is None
    assert cv.judged_tls_pair(str(tmp_path), key) is None
    assert cv.judged_tls_pair(key, cert) is None
    junk = tmp_path / "junk.pem"
    junk.write_text("not a cert", encoding="utf-8")
    assert cv.judged_tls_pair(str(junk), key) is None
    assert cv.judged_tls_pair(None, key) is None
    assert cv.judged_tls_pair(cert, 123) is None
    assert cv.judged_tls_pair(cert + "\x00", key) is None


def test_tls_pair_key_permissions_and_embedded_key(pairs, tmp_path):
    cert, key = pairs["loose"]
    if os.name == "posix":
        assert cv.judged_tls_pair(cert, key) is None
        assert cv.tls_pair_reason(cert, key) == "key_permissions"
    # a private key riding inside the cert file is refused
    valid_cert, valid_key = pairs["valid"]
    combo = tmp_path / "combo.pem"
    combo.write_bytes(Path(valid_cert).read_bytes()
                      + Path(valid_key).read_bytes())
    assert cv.judged_tls_pair(str(combo), valid_key) is None


def test_env_port_and_host_judging():
    assert cv.judged_port(None, 8443) == 8443
    assert cv.judged_port("8443", 1) == 8443
    for bad in ("banana", "99999", "0", "-1", " 8443", "8443 ", "+8443",
                "0x20", "", 8443, True):
        assert cv.judged_port(bad, 8443) is None, bad
    assert cv.judged_listen_host("127.0.0.1") == "127.0.0.1"
    assert cv.judged_listen_host("0.0.0.0") == "0.0.0.0"
    assert cv.judged_listen_host("localhost") == "localhost"
    for bad in ("evil.example.com", "999.1.1.1", "", "a b", None, 123):
        assert cv.judged_listen_host(bad) is None, bad
    assert cv.judged_backend_host("127.0.0.1") == "127.0.0.1"
    assert cv.judged_backend_host("0.0.0.0") == "127.0.0.1"
    assert cv.judged_backend_host("::") == "127.0.0.1"
    assert cv.judged_backend_host("192.168.1.5") == "192.168.1.5"
    for bad in ("evil.example.com", "8.8.8.8", "", None, "user@127.0.0.1"):
        assert cv.judged_backend_host(bad) is None, bad


def test_proxy_path_content_length_and_headers():
    assert cv.judged_proxy_path("/api/chat?x=1") == "/api/chat?x=1"
    assert cv.judged_proxy_path("/") == "/"
    for bad in ("@evil.example.com/x", "//evil.example.com/x",
                "http://evil.example.com/x", "", "relative",
                "/a b", "/a\r\nInjected: 1", "/a\\b", None, 123):
        assert cv.judged_proxy_path(bad) is None, bad
    assert cv.judged_content_length(None) == 0
    assert cv.judged_content_length("123") == 123
    for bad in ("banana", "-1", "999999999999", "+1", " 1", "", 123):
        assert cv.judged_content_length(bad) is None, bad
    headers = cv.judged_forward_headers([
        ("Authorization", "Bearer x"), ("Host", "evil"),
        ("Connection", "keep-alive, X-Hop"), ("X-Hop", "1"),
        ("Proxy-Authorization", "Basic x"), ("X-Ok", "v"),
        ("X-Bad", "a\r\nInjected: 1"),
    ])
    assert headers == [("Authorization", "Bearer x"), ("X-Ok", "v")]


def test_https_proxy_refuses_expired_and_garbage_port(pairs):
    cert, key = pairs["expired"]
    env = dict(os.environ, JARVIS_TLS_CERT=cert, JARVIS_TLS_KEY=key,
               JARVIS_TLS_HOST="127.0.0.1", JARVIS_TLS_PORT="18443")
    r = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/ops/https_proxy.py")],
        env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
    cert, key = pairs["valid"]
    env.update(JARVIS_TLS_CERT=cert, JARVIS_TLS_KEY=key,
               JARVIS_TLS_PORT="banana")
    r = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/ops/https_proxy.py")],
        env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 2
    assert "Traceback" not in r.stderr


def test_readiness_probe_pins_the_cert(pairs):
    cert, _ = pairs["valid"]
    ctx = cv.judged_tls_client_context(cert)
    assert ctx is not None
    import ssl
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert cv.judged_tls_client_context("/nonexistent.pem") is None
    assert cv.judged_tls_client_context(None) is None
    source = (REPO_ROOT / "scripts/start_jarvis.py").read_text(encoding="utf-8")
    assert "CERT_NONE" not in source
    assert "judged_tls_client_context" in source
    assert "judged_tls_pair" in source
