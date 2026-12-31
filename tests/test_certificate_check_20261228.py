"""Certificate residual guard (certificate-check 2026-12-28).

Probe-proven: an expired / RSA-1024 / 200-duplicate CA bundle still
built a trusting context (judged_ca_context never parsed the certs);
encoded-slash traversal (``/%2e%2e%2fetc``, ``/..%2fetc``,
``/..;/etc``, ``/....//etc``, double-encoded) rode the proxy path;
a code-signing-only EKU cert with no SAN served as the TLS leaf, and
unrelated/duplicate extra certs rode the chain; a link-local zone id
rode the backend host and a C1 control rode a forwarded header value.
"""
from __future__ import annotations

import datetime
import os

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from src.common import cert_value as cv

UTC = datetime.timezone.utc


def _cert(key, *, ca=False, days=365, before=-1, eku=None, san=True,
          ku=None):
    now = datetime.datetime.now(UTC)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    builder = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now + datetime.timedelta(days=before))
        .not_valid_after(now + datetime.timedelta(days=days))
        .add_extension(
            x509.BasicConstraints(ca=ca, path_length=None), True)
    )
    if san:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost")]), False)
    if eku is not None:
        builder = builder.add_extension(x509.ExtendedKeyUsage(eku), False)
    if ku is not None:
        builder = builder.add_extension(ku, True)
    return builder.sign(key, hashes.SHA256())


def _pem(cert):
    return cert.public_bytes(serialization.Encoding.PEM)


@pytest.fixture(scope="module")
def material(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("certificate-check")
    key = ec.generate_private_key(ec.SECP256R1())
    key_path = tmp / "leaf.key"
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    os.chmod(key_path, 0o600)
    return tmp, key, str(key_path)


def _write(tmp, name, data):
    path = tmp / name
    path.write_bytes(data)
    return str(path)


def test_ca_bundle_parsed_and_judged(material):
    tmp, key, _ = material
    good_ca = _cert(key, ca=True, days=3650, san=False)
    assert cv.judged_ca_context(
        _write(tmp, "good-ca.pem", _pem(good_ca))) is not None
    # self-signed leaf pin stays allowed (cert-check-b contract)
    leaf = _cert(key)
    assert cv.judged_ca_context(
        _write(tmp, "leaf-pin.pem", _pem(leaf))) is not None
    expired = _cert(key, ca=True, days=-1, before=-10, san=False)
    assert cv.judged_ca_context(
        _write(tmp, "expired-ca.pem", _pem(expired))) is None
    weak_key = rsa.generate_private_key(65537, 1024)
    weak = _cert(weak_key, ca=True, san=False)
    assert cv.judged_ca_context(
        _write(tmp, "weak-ca.pem", _pem(weak))) is None
    assert cv.judged_ca_context(
        _write(tmp, "dup-ca.pem", _pem(good_ca) * 3)) is None
    assert cv.judged_ca_context(
        _write(tmp, "mixed-ca.pem", _pem(good_ca) + _pem(expired))) is None


def test_proxy_path_encoded_slash_traversal_rejected():
    assert cv.judged_proxy_path("/api/x?y=1") == "/api/x?y=1"
    assert cv.judged_proxy_path("/a%20b") == "/a%20b"
    assert cv.judged_proxy_path("/files/report.pdf") == "/files/report.pdf"
    for bad in ("/%2e%2e%2fetc/passwd", "/..%2fetc", "/..;/etc",
                "/....//etc", "/%252e%252e%252fetc", "/a%2f..%2fb",
                "/a/..%5cetc", "/%2e%2e;/etc"):
        assert cv.judged_proxy_path(bad) is None, bad


def test_leaf_eku_san_keyusage_and_chain_judged(material):
    tmp, key, key_path = material
    good = _cert(key, eku=[ExtendedKeyUsageOID.SERVER_AUTH])
    assert cv.tls_pair_reason(
        _write(tmp, "good.pem", _pem(good)), key_path) is None
    code_signing = _cert(key, eku=[ExtendedKeyUsageOID.CODE_SIGNING])
    assert cv.tls_pair_reason(
        _write(tmp, "eku.pem", _pem(code_signing)), key_path) is not None
    no_san = _cert(key, san=False)
    assert cv.tls_pair_reason(
        _write(tmp, "nosan.pem", _pem(no_san)), key_path) is not None
    bad_ku = _cert(key, ku=x509.KeyUsage(
        digital_signature=False, content_commitment=False,
        key_encipherment=False, data_encipherment=False,
        key_agreement=False, key_cert_sign=False, crl_sign=False,
        encipher_only=False, decipher_only=False))
    assert cv.tls_pair_reason(
        _write(tmp, "ku.pem", _pem(bad_ku)), key_path) is not None
    unrelated = _cert(ec.generate_private_key(ec.SECP256R1()))
    assert cv.tls_pair_reason(
        _write(tmp, "chain.pem", _pem(good) + _pem(unrelated)),
        key_path) is not None
    assert cv.tls_pair_reason(
        _write(tmp, "dup.pem", _pem(good) * 2), key_path) is not None
    intermediate = _cert(
        ec.generate_private_key(ec.SECP256R1()), ca=True, san=False)
    assert cv.tls_pair_reason(
        _write(tmp, "real-chain.pem", _pem(good) + _pem(intermediate)),
        key_path) is None


def test_zone_id_and_c1_header_control_rejected():
    assert cv.judged_backend_host("fe80::1") is not None
    assert cv.judged_backend_host("fe80::1%eth0") is None
    assert cv.judged_listen_host("fe80::1%eth0") is None
    rows = cv.judged_forward_headers([
        ("X-Nel", "a\x85b"), ("X-Ok", "fine"), ("X-Pad", " padded ")])
    names = [n.lower() for n, _ in rows]
    assert "x-nel" not in names
    assert "x-ok" in names
    assert "x-pad" not in names
