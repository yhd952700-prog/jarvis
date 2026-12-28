"""Cert residual guard b (cert-check-b 2026-12-28).

Probe-proven: port/Content-Length trailing newline rode the ``$``
anchor and leading-zero shadow spellings were accepted; TEST-NET /
benchmark / reserved / documentation addresses read ``is_private``
and were accepted as proxy backends; ``%2e%2e`` traversal, encoded
controls and fragments rode the proxy path; duplicate Authorization
headers, colon/bidi header names rode forwarding; RSA-1024, EC-192,
CA:TRUE century-validity certs served, an expired cert still built
the pinned probe context, trailing garbage rode cert/key files, and
a garbage ``SSL_CERT_FILE`` crashed context construction uncaught.
"""
from __future__ import annotations

import datetime
import os

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import NameOID

from src.common import cert_value as cv

UTC = datetime.timezone.utc


def _pair(tmp_path, name, key, days=30, ca=False):
    now = datetime.datetime.now(UTC)
    subj = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    builder = (
        x509.CertificateBuilder().subject_name(subj).issuer_name(subj)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=days))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost")]), False)
    )
    if ca:
        builder = builder.add_extension(
            x509.BasicConstraints(ca=True, path_length=None), True)
    cert = builder.sign(key, hashes.SHA256())
    cert_path = tmp_path / f"{name}.pem"
    key_path = tmp_path / f"{name}.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    os.chmod(key_path, 0o600)
    return str(cert_path), str(key_path)


@pytest.fixture(scope="module")
def pairs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("certs-b")
    return {
        "good": _pair(tmp, "good",
                      rsa.generate_private_key(65537, 2048)),
        "rsa1024": _pair(tmp, "rsa1024",
                         rsa.generate_private_key(65537, 1024)),
        "ec192": _pair(tmp, "ec192",
                       ec.generate_private_key(ec.SECP192R1())),
        "ec256": _pair(tmp, "ec256",
                       ec.generate_private_key(ec.SECP256R1())),
        "ca100y": _pair(tmp, "ca100y",
                        rsa.generate_private_key(65537, 2048),
                        days=36500, ca=True),
        "expired": _pair(tmp, "expired",
                         rsa.generate_private_key(65537, 2048), days=0),
    }


def test_port_and_length_canonical_only():
    assert cv.judged_port("443", None) == 443
    assert cv.judged_port(None, 8443) == 8443
    for bad in ("443\n", "443\r\n", "000443", "0443", "443 ", " 443"):
        assert cv.judged_port(bad, None) is None, bad
    assert cv.judged_content_length("0") == 0
    assert cv.judged_content_length("123") == 123
    for bad in ("5\n", "0005", "05", "+5"):
        assert cv.judged_content_length(bad) is None, bad


def test_backend_host_explicit_networks_only():
    for good in ("127.0.0.1", "::1", "192.168.1.5", "10.0.0.5",
                 "172.16.0.5", "169.254.1.5", "fe80::1", "fd00::1",
                 "localhost", "0.0.0.0"):
        assert cv.judged_backend_host(good) is not None, good
    for bad in ("192.0.2.1", "198.51.100.1", "203.0.113.1",
                "198.18.0.1", "240.0.0.1", "2001:db8::1",
                "100.64.0.1", "8.8.8.8", "::ffff:8.8.8.8",
                "192.88.99.1"):
        assert cv.judged_backend_host(bad) is None, bad
    assert cv.judged_backend_host("::ffff:127.0.0.1") == "127.0.0.1"


def test_proxy_path_no_traversal_fragment_or_encoded_controls():
    assert cv.judged_proxy_path("/api/x?y=1") == "/api/x?y=1"
    assert cv.judged_proxy_path("/a%20b") == "/a%20b"
    for bad in ("/%2e%2e/admin", "/a/%2e%2e/b", "/a/../b", "/a/./b",
                "/x#frag", "/%0d%0aInjected:1", "/%00x", "/%5cevil",
                "/a%2fb/../c"):
        assert cv.judged_proxy_path(bad) is None, bad


def test_forward_headers_token_names_and_no_duplicate_ambiguity():
    rows = cv.judged_forward_headers([
        ("Authorization", "a"), ("authorization", "b"),
        ("X: Evil", "v"), ("X-\u202eTest", "v"),
        ("X-Test", "ok"), ("x-test", "ok"),
        ("X-Other", "v\u202e"), ("Accept", "text/html"),
    ])
    names = [n.lower() for n, _ in rows]
    assert "authorization" not in names  # differing duplicates dropped
    assert names.count("x-test") == 1  # identical duplicates deduped
    assert "accept" in names
    assert all(":" not in n and "\u202e" not in n for n, _ in rows)
    assert all("\u202e" not in v for _, v in rows)


def test_weak_ca_longlived_and_garbage_certs_rejected(pairs, tmp_path):
    cert, key = pairs["good"]
    assert cv.tls_pair_reason(cert, key) is None
    assert cv.tls_pair_reason(*pairs["ec256"]) is None
    for name in ("rsa1024", "ec192", "ca100y"):
        assert cv.tls_pair_reason(*pairs[name]) is not None, name
    # expired cert must not build the pinned probe context
    assert cv.judged_tls_client_context(pairs["expired"][0]) is None
    assert cv.judged_tls_client_context(cert) is not None
    assert cv.judged_tls_client_context(pairs["rsa1024"][0]) is None
    # trailing garbage rides neither file
    dirty_cert = tmp_path / "dirty.pem"
    dirty_cert.write_bytes(open(cert, "rb").read() + b"\nGARBAGE\n")
    assert cv.tls_pair_reason(str(dirty_cert), key) is not None
    dirty_key = tmp_path / "dirty.key"
    dirty_key.write_bytes(open(key, "rb").read() + b"\nGARBAGE\n")
    os.chmod(dirty_key, 0o600)
    assert cv.tls_pair_reason(cert, str(dirty_key)) is not None


def test_ca_context_garbage_fails_closed(pairs, tmp_path):
    garbage = tmp_path / "ca.pem"
    garbage.write_bytes(b"not a certificate\n")
    assert cv.judged_ca_context(str(garbage)) is None
    assert cv.judged_ca_context(str(tmp_path)) is None
    assert cv.judged_ca_context(pairs["good"][0]) is not None
