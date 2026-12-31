"""pyasn1 ASN.1 DER 唯一权威等价/负测（全球扩展第二十六批分片 A）。

旧面三套手写 DER 编解码并存（kernels/audit/trusted_timestamp、
security/evidence/rfc3161_cms、security/evidence/rfc3161_provider），
探针实测真缺陷：OID 首弧 3 / 次弧 99 照编出伪 OID、cms 版 OID
2.999 直接 ValueError 崩、负整数 OverflowError、bool 当整数 1、
不定长/非最小长度/尾随垃圾照收、越界/截断裸 IndexError 逃逸、
extract_gen_time 对空输入抛 IndexError、provider parse_response
按字节搜 0x18 把签名区字节当 genTime 返回。

新单出口 ``src.common.asn1_der`` 委托 pyasn1（BSD-2-Clause，锁
0.6.5，此前 used:no/src 零 import）：编码全委托 pyasn1 encoder，
解析按 RFC 3161/5652 schema 委托 pyasn1 decoder 并要求规范 DER
重编码逐字节相等（非最小长度/整数、尾随垃圾、不定长一律拒绝），
外壳 fail-closed（OID 弧校验、bool/整数分型、GeneralizedTime
严格 Z 形、大小上限）。缺 pyasn1 时 DerError，不回落手写。
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from src.common.asn1_der import (
    DerError,
    encode_boolean,
    encode_explicit0,
    encode_generalized_time,
    encode_implicit0_set,
    encode_integer,
    encode_null,
    encode_octet_string,
    encode_oid,
    encode_sequence,
    encode_set,
    extract_gen_time,
    extract_token_from_response,
    parse_cms_timestamp_token,
    parse_generalized_time,
    parse_timestamp_request,
    parse_tstinfo,
)


# ---------------------------------------------------------------- 编码等价
def test_encode_primitives_golden_bytes():
    assert encode_integer(0) == bytes.fromhex("020100")
    assert encode_integer(1) == bytes.fromhex("020101")
    assert encode_integer(127) == bytes.fromhex("02017f")
    assert encode_integer(128) == bytes.fromhex("02020080")
    assert encode_integer(255) == bytes.fromhex("020200ff")
    assert encode_integer(256) == bytes.fromhex("02020100")
    # 负整数 fail-closed（旧面 OverflowError 崩；pyasn1 负边界
    # 编码非最小，本面 version/serial/nonce 均为非负）
    with pytest.raises(DerError):
        encode_integer(-1)
    with pytest.raises(DerError):
        encode_integer(-128)
    assert encode_boolean(True) == bytes.fromhex("0101ff")
    assert encode_boolean(False) == bytes.fromhex("010100")
    assert encode_null() == bytes.fromhex("0500")
    assert encode_octet_string(b"abc") == bytes.fromhex("0403616263")
    assert encode_octet_string(b"") == bytes.fromhex("0400")
    # SHA-256 OID 与旧手写编码逐字节一致
    assert encode_oid("2.16.840.1.101.3.4.2.1") == bytes.fromhex(
        "0609608648016503040201")
    assert encode_oid("1.2.840.113549.1.9.16.1.4") == bytes.fromhex(
        "060b2a864886f70d0109100104")
    # 旧 cms 版在此崩 ValueError，tt 版编对；新出口编对
    assert encode_oid("2.999.1") == bytes.fromhex("0603883701")
    assert encode_sequence(encode_integer(1), encode_null()) == bytes.fromhex(
        "30050201010500")
    assert encode_sequence() == bytes.fromhex("3000")
    assert encode_set() == bytes.fromhex("3100")
    # SET OF 按 DER 规范排序（旧手写不排序）
    assert encode_set(
        bytes.fromhex("3100"), encode_integer(1)) == bytes.fromhex(
        "31050201013100")
    assert encode_explicit0(encode_octet_string(b"abc")) == bytes.fromhex(
        "a0050403616263")
    assert encode_implicit0_set(
        encode_sequence(encode_integer(1))) == bytes.fromhex(
        "a0053003020101")
    dt = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    assert encode_generalized_time(dt) == b"\x18\x0f20260101120000Z"
    # naive 按 UTC（旧 tt 契约）；aware 换算 UTC
    assert encode_generalized_time(
        datetime(2026, 1, 1, 12, 0, 0)) == b"\x18\x0f20260101120000Z"
    assert encode_generalized_time(
        datetime(2026, 1, 1, 20, 0, 0,
                 tzinfo=timezone(timedelta(hours=8)))
    ) == b"\x18\x0f20260101120000Z"
    # 长长度（旧 provider 短形上限直接报错）
    big = encode_octet_string(b"x" * 300)
    assert big[:4] == bytes.fromhex("0482012c") and len(big) == 304


@pytest.mark.parametrize("bad", [
    "3.5.1", "1.99.1", "0.40.1", "1", "1.2.", ".1.2", "1.2.-1",
    "01.2.3", "1.02.3", "", "a.b.c", "1.2.3 ", " 1.2.3", "1..2",
])
def test_encode_oid_rejects_malformed(bad):
    with pytest.raises(DerError):
        encode_oid(bad)


def test_encode_type_gates_fail_closed():
    with pytest.raises(DerError):
        encode_integer(True)  # 旧面 bool 当整数 1
    with pytest.raises(DerError):
        encode_integer("1")
    with pytest.raises(DerError):
        encode_integer(1.5)
    with pytest.raises(DerError):
        encode_boolean(1)
    with pytest.raises(DerError):
        encode_octet_string("abc")
    with pytest.raises(DerError):
        encode_generalized_time("20260101120000Z")
    with pytest.raises(DerError):
        encode_sequence(b"\x30\x03\x02\x01")  # 截断的内层 TLV
    with pytest.raises(DerError):
        encode_sequence(b"")  # 空 item
    with pytest.raises(DerError):
        encode_sequence(bytes.fromhex("020101ff"))  # item 带尾随垃圾


def test_parse_generalized_time_strict():
    assert parse_generalized_time("20260101120000Z") == datetime(
        2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    assert parse_generalized_time("20260101120000.5Z") == datetime(
        2026, 1, 1, 12, 0, 0, 500000, tzinfo=timezone.utc)
    for bad in ["20261301120000Z", "20260101120000+0800",
                "20260101120000", " 20260101120000Z",
                "20260101120000.123456789Z", "20260101120060Z", ""]:
        with pytest.raises(DerError):
            parse_generalized_time(bad)


# ---------------------------------------------------------------- CMS 往返
def _make_token(data=b"hello", nonce=12345):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    from src.security.evidence.rfc3161_cms import build_timestamp_token

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test-tsa")])
    cert = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(key.public_key()).serial_number(1)
        .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    cert_der = cert.public_bytes(serialization.Encoding.DER)
    token = build_timestamp_token(data, key, cert_der, nonce=nonce)
    return token, cert_der


def test_cms_token_roundtrip_and_verify():
    from src.security.evidence.rfc3161_cms import verify_timestamp_token

    token, cert_der = _make_token()
    parsed = parse_cms_timestamp_token(token)
    assert parsed.content_type_oid == "1.2.840.113549.1.7.2"
    assert parsed.encap_content_type_oid == "1.2.840.113549.1.9.16.1.4"
    assert parsed.tstinfo.message_imprint_digest == hashlib.sha256(
        b"hello").digest()
    assert parsed.tstinfo.nonce == 12345
    assert parsed.signature_algorithm_oid == "1.2.840.113549.1.1.1"
    assert parsed.embedded_cert_der == cert_der
    assert parsed.signed_attrs_for_signature[:1] == b"\x31"
    assert {oid for oid, _ in parsed.signed_attrs} == {
        "1.2.840.113549.1.9.3",
        "1.2.840.113549.1.9.4",
        "1.2.840.113549.1.9.5",
    }
    digest_hex, gen_time_str, nonce = verify_timestamp_token(
        token, b"hello", anchor_cert_der=cert_der)
    assert digest_hex == hashlib.sha256(b"hello").hexdigest()
    assert nonce == 12345
    assert gen_time_str.endswith("Z")
    gen = extract_gen_time(token)
    assert gen is not None and gen.tzinfo is not None


def test_extract_token_from_response_and_bare():
    token, _ = _make_token()
    status = encode_sequence(encode_integer(0))
    resp = encode_sequence(status, token)
    assert extract_token_from_response(resp) == token
    assert extract_token_from_response(token) == token
    assert extract_token_from_response(b"") is None
    assert extract_token_from_response(b"\x30\x00") is None
    assert extract_token_from_response(bytes.fromhex("3080")) is None


def test_extract_gen_time_garbage_is_none_not_exception():
    # 旧面空输入/截断裸 IndexError 逃逸
    for blob in [b"", b"\x30", bytes.fromhex("3080"),
                 bytes.fromhex("3002ffff"), b"not der at all"]:
        assert extract_gen_time(blob) is None


@pytest.mark.parametrize("blob", [
    b"",
    b"\x30",
    bytes.fromhex("30800201010000"),      # 不定长
    bytes.fromhex("308103020101"),        # 非最小长度形
    bytes.fromhex("3003020101ff"),        # 尾随垃圾
    bytes.fromhex("3010020101"),          # 长度越界
    bytes.fromhex("3002ffff"),            # 内层垃圾
    bytes.fromhex("02020001"),            # 非最小整数（非 CMS 形状）
])
def test_parse_cms_rejects_malformed(blob):
    with pytest.raises(DerError):
        parse_cms_timestamp_token(blob)


def test_parse_cms_rejects_tampered_and_noncanonical():
    token, _ = _make_token()
    with pytest.raises(DerError):
        parse_cms_timestamp_token(token + b"\x00")  # 尾随垃圾
    # 外层 SEQUENCE 改非最小长形：30 82 .. .. -> 插入多余长度字节
    assert token[1] == 0x82
    nonminimal = b"\x30\x83\x00" + token[2:]
    with pytest.raises(DerError):
        parse_cms_timestamp_token(nonminimal)
    with pytest.raises(DerError):
        parse_cms_timestamp_token(token[:-10])  # 截断


def test_parse_tstinfo_rejects_malformed():
    with pytest.raises(DerError):
        parse_tstinfo(b"")
    with pytest.raises(DerError):
        parse_tstinfo(encode_sequence(encode_integer(1)))


# ---------------------------------------------------------------- 请求往返
def test_timestamp_request_roundtrip_both_builders():
    from src.kernels.audit.trusted_timestamp import build_timestamp_query
    from src.security.evidence.rfc3161_provider import (
        Rfc3161TimestampProvider,
    )

    query = build_timestamp_query(b"hello", nonce=999)
    parsed = parse_timestamp_request(query)
    assert parsed.version == 1
    assert parsed.hash_algorithm_oid == "2.16.840.1.101.3.4.2.1"
    assert parsed.hashed_message == hashlib.sha256(b"hello").digest()
    assert parsed.nonce == 999
    assert parsed.cert_req is True

    provider = Rfc3161TimestampProvider.__new__(Rfc3161TimestampProvider)
    req = provider.build_timestamp_request(b"hello")
    parsed2 = parse_timestamp_request(req)
    assert parsed2.hashed_message == hashlib.sha256(b"hello").digest()
    assert provider._extract_message_imprint_digest(req) == (
        hashlib.sha256(b"hello").digest())
    # 旧短形导航对长形/畸形裸 IndexError 或误读；新面 fail-closed
    from src.security.evidence.errors import TimestampVerificationError
    with pytest.raises(TimestampVerificationError):
        provider._extract_message_imprint_digest(b"\x30\x03\x02\x01\x01")
    with pytest.raises(TimestampVerificationError):
        provider._extract_message_imprint_digest(b"")


def test_provider_parse_response_no_byte_search():
    from src.security.evidence.errors import TimestampVerificationError
    from src.security.evidence.rfc3161_provider import (
        Rfc3161TimestampProvider,
    )

    provider = Rfc3161TimestampProvider.__new__(Rfc3161TimestampProvider)
    # 旧面按字节搜 0x18：签名区伪时间 'abc' 被当 genTime 返回
    fake = (bytes([0x30, 0x10, 0x04, 0x05, 0x18, 0x03]) + b"abc"
            + bytes([0x18, 0x0F]) + b"20260101120000Z")
    with pytest.raises(TimestampVerificationError):
        provider.parse_response(fake)
    token, _ = _make_token()
    status = encode_sequence(encode_integer(0))
    resp = encode_sequence(status, token)
    out = provider.parse_response(resp)
    assert out["time_tag"] == "GeneralizedTime"
    assert out["genTime"].endswith("Z")
    assert parse_generalized_time(out["genTime"]) == extract_gen_time(token)


def test_old_hand_der_surfaces_deleted():
    """三处旧手写 DER 编解码不得残留（唯一权威）。"""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in [
        "src/kernels/audit/trusted_timestamp.py",
        "src/security/evidence/rfc3161_cms.py",
        "src/security/evidence/rfc3161_provider.py",
    ]:
        text = (root / rel).read_text(encoding="utf-8")
        for marker in ["def _der_len", "def _read_der_length",
                       "def _parse_der", "def _read_len",
                       "class _Node", "der_bytes.find"]:
            assert marker not in text, f"{rel} 仍残留手写 DER: {marker}"
        assert "asn1_der" in text, f"{rel} 未走单出口"
