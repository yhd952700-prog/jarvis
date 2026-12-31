"""ASN.1 DER 编解码唯一权威（pyasn1，全球扩展第二十六批分片 A）。

旧面三套手写 DER 并存：``kernels/audit/trusted_timestamp``、
``security/evidence/rfc3161_cms``、``security/evidence/rfc3161_provider``
各一份编码器+解析器。探针实测真缺陷：OID 首弧 3 / 次弧 99 照编出
伪 OID、cms 版 OID 2.999 直接 ``ValueError`` 崩、负整数
``OverflowError``、bool 当整数 1、不定长/非最小长度/尾随垃圾照收、
越界/截断裸 ``IndexError`` 逃逸、``extract_gen_time`` 对空输入抛
``IndexError``、provider ``parse_response`` 按字节搜 0x18 把签名区
字节当 genTime 返回、provider 请求导航只认短形长度。

本模块单出口委托 pyasn1（BSD-2-Clause，随包锁 0.6.5
requirements:538/uv.lock 在册，此前仅传递依赖、oss-registry
used:no、src 零 import）：

* 编码全委托 pyasn1 DER encoder（SET OF 按 DER 规范排序，旧手写
  不排序）；外壳只做 fail-closed 收紧——OID 弧校验（首弧 0-2、
  首弧<2 时次弧<40、无前导零）、bool 与整数分型、bytes/datetime
  类型门、内层 item 必须是单个完整 DER 值。
* 解析按 RFC 3161/5652 schema 委托 pyasn1 DER decoder，并要求
  规范 DER 重编码与输入逐字节相等——不定长、非最小长度/整数、
  尾随垃圾、截断、越界一律 ``DerError``，不猜不回落。
* pyasn1 缺失或其内部异常一律 ``DerError``（fail-closed），
  绝不回落手写编解码。

Daily entry landed patrol-entry-wiring4: text-tools ``oid-check``
validates a pasted OID and returns its DER encoding (real-backend
cutover still owed).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Tuple

__all__ = [
    "CmsTimestampToken",
    "DerError",
    "TimestampRequest",
    "TstInfo",
    "encode_boolean",
    "encode_explicit0",
    "encode_generalized_time",
    "encode_implicit0_set",
    "encode_integer",
    "encode_null",
    "encode_octet_string",
    "encode_oid",
    "encode_sequence",
    "encode_set",
    "extract_gen_time",
    "extract_token_from_response",
    "parse_cms_timestamp_token",
    "parse_generalized_time",
    "parse_timestamp_request",
    "parse_tstinfo",
]

#: 解析输入上限：CMS token / TimeStampResp 含证书链也远小于此；
#: 超限 fail-closed，不让解码器啃无界输入。
_MAX_DER_BYTES = 4 * 1024 * 1024

_OID_RE = re.compile(r"^(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*))+$")
_GENERALIZED_TIME_RE = re.compile(
    r"^([0-9]{4})([0-9]{2})([0-9]{2})([0-9]{2})([0-9]{2})([0-9]{2})"
    r"(?:\.([0-9]{1,6}))?Z$"
)


class DerError(ValueError):
    """DER 编解码失败（fail-closed）：畸形、非规范或 pyasn1 缺失。"""


def _pyasn1():
    try:
        from pyasn1.codec.der import decoder, encoder
        from pyasn1.type import namedtype, tag, univ, useful
    except Exception as exc:  # noqa: BLE001 - 缺失即 fail-closed
        raise DerError(f"pyasn1 不可用，DER 编解码 fail-closed: {exc}") from exc
    return univ, namedtype, tag, useful, encoder, decoder


def _encode(obj) -> bytes:
    _, _, _, _, encoder, _ = _pyasn1()
    try:
        return encoder.encode(obj)
    except DerError:
        raise
    except Exception as exc:  # noqa: BLE001 - pyasn1 异常统一收口
        raise DerError(f"DER 编码失败: {exc}") from exc


def _validate_single_der(item: bytes, what: str) -> bytes:
    """item 必须是单个完整 DER 值（定长、长度在界内、无尾随垃圾）。"""
    if not isinstance(item, (bytes, bytearray)) or not item:
        raise DerError(f"{what} 必须是非空 DER bytes")
    data = bytes(item)
    univ, _, _, _, _, decoder = _pyasn1()
    try:
        _, rest = decoder.decode(data, asn1Spec=univ.Any())
    except Exception as exc:  # noqa: BLE001
        raise DerError(f"{what} 不是完整 DER 值: {exc}") from exc
    if rest:
        raise DerError(f"{what} 带尾随垃圾（{len(rest)} 字节）")
    return data


# ------------------------------------------------------------------- 编码
def encode_integer(value: int) -> bytes:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DerError(f"INTEGER 必须是 int（bool 不算），收到 {type(value).__name__}")
    if value < 0:
        # 本面整数均为 version/serial/nonce（非负）；pyasn1 负边界
        # 编码非最小（-128 -> 0202ff80），负数一律 fail-closed。
        raise DerError(f"INTEGER 不接受负数: {value}")
    univ, *_ = _pyasn1()
    return _encode(univ.Integer(value))


def encode_boolean(value: bool) -> bytes:
    if not isinstance(value, bool):
        raise DerError(f"BOOLEAN 必须是 bool，收到 {type(value).__name__}")
    univ, *_ = _pyasn1()
    return _encode(univ.Boolean(value))


def encode_null() -> bytes:
    univ, *_ = _pyasn1()
    return _encode(univ.Null())


def encode_octet_string(data: bytes) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise DerError(f"OCTET STRING 必须是 bytes，收到 {type(data).__name__}")
    univ, *_ = _pyasn1()
    return _encode(univ.OctetString(bytes(data)))


def encode_oid(oid: str) -> bytes:
    if not isinstance(oid, str) or not _OID_RE.match(oid):
        raise DerError(f"非法 OID: {oid!r}")
    arcs = [int(part) for part in oid.split(".")]
    if arcs[0] > 2 or (arcs[0] < 2 and arcs[1] >= 40):
        raise DerError(f"非法 OID 首/次弧: {oid!r}")
    univ, *_ = _pyasn1()
    return _encode(univ.ObjectIdentifier(oid))


def encode_generalized_time(value: datetime) -> bytes:
    if not isinstance(value, datetime):
        raise DerError(
            f"GeneralizedTime 必须是 datetime，收到 {type(value).__name__}")
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    try:
        text = value.astimezone(timezone.utc).strftime(
            "%Y%m%d%H%M%SZ")
    except Exception:
        # Year 9999/0001 with an offset pushing UTC out of the
        # representable range, or a broken tzinfo whose hooks
        # raise/return garbage, is a refusal, not a crash
        # (ci-check-cluster-a26/a27).
        raise DerError(
            "GeneralizedTime out of representable UTC range")
    _, _, _, useful, _, _ = _pyasn1()
    return _encode(useful.GeneralizedTime(text))


def encode_sequence(*items: bytes) -> bytes:
    univ, *_ = _pyasn1()
    seq = univ.Sequence()
    for index, item in enumerate(items):
        seq.setComponentByPosition(
            index, univ.Any(_validate_single_der(item, f"SEQUENCE 第 {index} 项")))
    return _encode(seq)


def encode_set(*items: bytes) -> bytes:
    """SET OF：pyasn1 按 DER 规范对组件编码排序（旧手写不排序）。"""
    univ, *_ = _pyasn1()
    value = univ.SetOf()
    for index, item in enumerate(items):
        value.setComponentByPosition(
            index, univ.Any(_validate_single_der(item, f"SET 第 {index} 项")))
    return _encode(value)


def _context_tag(number: int):
    _, _, tag, _, _, _ = _pyasn1()
    return tag.Tag(tag.tagClassContext, tag.tagFormatConstructed, number)


def encode_explicit0(item: bytes) -> bytes:
    univ, *_ = _pyasn1()
    inner = _validate_single_der(item, "[0] EXPLICIT 内容")
    return _encode(univ.Any(inner).subtype(explicitTag=_context_tag(0)))


def encode_implicit0_set(*items: bytes) -> bytes:
    """[0] IMPLICIT SET OF：组件按 DER 排序后隐式打标。"""
    univ, *_ = _pyasn1()
    value = univ.SetOf()
    for index, item in enumerate(items):
        value.setComponentByPosition(
            index,
            univ.Any(_validate_single_der(item, f"[0] SET 第 {index} 项")))
    # SetOf.subtype(implicitTag) 在 pyasn1 0.6.5 会丢组件，改走
    # Any(已排序 SET 内容) 隐式打标：内容取 encode_set 的组件区。
    set_der = _encode(value)
    _, _, _, _, encoder, decoder = _pyasn1()
    try:
        decoded, rest = decoder.decode(
            set_der, asn1Spec=univ.SetOf(univ.Any()))
        content = b"".join(encoder.encode(item) for item in decoded)
    except Exception as exc:  # noqa: BLE001
        raise DerError(f"[0] IMPLICIT SET 编码失败: {exc}") from exc
    if rest:
        raise DerError("[0] IMPLICIT SET 编码失败: 尾随垃圾")
    return _encode(univ.Any(content).subtype(implicitTag=_context_tag(0)))


def _set_from_content(content: bytes) -> bytes:
    """把 signedAttrs 原始内容重打 SET 标签（RFC 5652 5.4 签名输入）。

    内容逐字节保留（含旧 token 的组件顺序），只换标签——签名验的
    是 token 里实际编码的那份 SET，不重排。
    """
    univ, _, tag, _, _, _ = _pyasn1()
    set_tag = tag.Tag(tag.tagClassUniversal, tag.tagFormatConstructed, 17)
    return _encode(univ.Any(content).subtype(implicitTag=set_tag))


def parse_generalized_time(text: str) -> datetime:
    """严格 GeneralizedTime：``YYYYMMDDHHMMSS[.ffffff]Z``，其余拒绝。"""
    if not isinstance(text, str):
        raise DerError(f"GeneralizedTime 必须是 str，收到 {type(text).__name__}")
    match = _GENERALIZED_TIME_RE.match(text)
    if not match:
        raise DerError(f"非法 GeneralizedTime: {text!r}")
    year, month, day, hour, minute, second = (
        int(match.group(i)) for i in range(1, 7))
    frac = match.group(7)
    micro = int((frac + "000000")[:6]) if frac else 0
    try:
        return datetime(year, month, day, hour, minute, second, micro,
                        tzinfo=timezone.utc)
    except ValueError as exc:
        raise DerError(f"非法 GeneralizedTime: {text!r}: {exc}") from exc


# ------------------------------------------------------------------- schema
_SCHEMAS = None


def _schemas():
    global _SCHEMAS
    if _SCHEMAS is not None:
        return _SCHEMAS
    univ, namedtype, tag, useful, _, _ = _pyasn1()

    def ctx(number: int):
        return tag.Tag(tag.tagClassContext, tag.tagFormatConstructed, number)

    class AlgorithmIdentifier(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("algorithm", univ.ObjectIdentifier()),
            namedtype.OptionalNamedType("parameters", univ.Any()),
        )

    class MessageImprint(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("hashAlgorithm", AlgorithmIdentifier()),
            namedtype.NamedType("hashedMessage", univ.OctetString()),
        )

    class Accuracy(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.OptionalNamedType("seconds", univ.Integer()),
            namedtype.OptionalNamedType(
                "millis",
                univ.Integer().subtype(implicitTag=tag.Tag(
                    tag.tagClassContext, tag.tagFormatSimple, 0))),
            namedtype.OptionalNamedType(
                "micros",
                univ.Integer().subtype(implicitTag=tag.Tag(
                    tag.tagClassContext, tag.tagFormatSimple, 1))),
        )

    class TstInfo(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("version", univ.Integer()),
            namedtype.NamedType("policy", univ.ObjectIdentifier()),
            namedtype.NamedType("messageImprint", MessageImprint()),
            namedtype.NamedType("serialNumber", univ.Integer()),
            namedtype.NamedType("genTime", useful.GeneralizedTime()),
            namedtype.OptionalNamedType("accuracy", Accuracy()),
            namedtype.DefaultedNamedType("ordering", univ.Boolean(False)),
            namedtype.OptionalNamedType("nonce", univ.Integer()),
            namedtype.OptionalNamedType(
                "tsa", univ.Any().subtype(explicitTag=ctx(0))),
            namedtype.OptionalNamedType(
                "extensions",
                univ.SequenceOf(univ.Any()).subtype(implicitTag=ctx(1))),
        )

    class EncapsulatedContentInfo(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("eContentType", univ.ObjectIdentifier()),
            namedtype.OptionalNamedType(
                "eContent",
                univ.OctetString().subtype(explicitTag=ctx(0))),
        )

    class Attribute(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("type", univ.ObjectIdentifier()),
            namedtype.NamedType("values", univ.SetOf(univ.Any())),
        )

    class SignerInfo(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("version", univ.Integer()),
            namedtype.NamedType("sid", univ.Any()),
            namedtype.NamedType("digestAlgorithm", AlgorithmIdentifier()),
            # signedAttrs 原始内容逐字节保留（签名输入），另行校验
            # 其组件确为 Attribute 序列。
            namedtype.OptionalNamedType(
                "signedAttrs", univ.Any().subtype(implicitTag=ctx(0))),
            namedtype.NamedType(
                "signatureAlgorithm", AlgorithmIdentifier()),
            namedtype.NamedType("signature", univ.OctetString()),
            namedtype.OptionalNamedType(
                "unsignedAttrs", univ.Any().subtype(implicitTag=ctx(1))),
        )

    # SET OF 字段用 Any 原始保留：pyasn1 SetOf 重编码会排序，而真实
    # CMS（openssl）证书集/签名者集并不按 DER SET 排序，规范门若按
    # 排序重编码逐字节比对会误拒真 token。组件另行逐个 schema
    # 解码+规范校验（见 _decode_components）。
    set_tag = tag.Tag(tag.tagClassUniversal, tag.tagFormatConstructed, 17)

    class SignedData(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("version", univ.Integer()),
            namedtype.NamedType(
                "digestAlgorithms",
                univ.Any().subtype(implicitTag=set_tag)),
            namedtype.NamedType(
                "encapContentInfo", EncapsulatedContentInfo()),
            namedtype.OptionalNamedType(
                "certificates", univ.Any().subtype(implicitTag=ctx(0))),
            # crls/signerInfos 用 SetOf/SequenceOf(Any)：连续 Any
            # 隐式组件会触发 pyasn1 0.6.5 PostponedError（实测）；
            # signerInfos SequenceOf 隐式 SET 保组件序不排序。
            namedtype.OptionalNamedType(
                "crls",
                univ.SetOf(univ.Any()).subtype(implicitTag=ctx(1))),
            namedtype.NamedType(
                "signerInfos",
                univ.SequenceOf(univ.Any()).subtype(implicitTag=set_tag)),
        )

    class ContentInfo(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("contentType", univ.ObjectIdentifier()),
            namedtype.NamedType(
                "content", SignedData().subtype(explicitTag=ctx(0))),
        )

    class TimestampRequest(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("version", univ.Integer()),
            namedtype.NamedType("messageImprint", MessageImprint()),
            namedtype.OptionalNamedType(
                "reqPolicy", univ.ObjectIdentifier()),
            namedtype.OptionalNamedType("nonce", univ.Integer()),
            namedtype.DefaultedNamedType("certReq", univ.Boolean(False)),
            namedtype.OptionalNamedType(
                "extensions",
                univ.SequenceOf(univ.Any()).subtype(implicitTag=ctx(0))),
        )

    class PkiStatusInfo(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("status", univ.Integer()),
            namedtype.OptionalNamedType(
                "statusString", univ.SequenceOf(univ.Any())),
            namedtype.OptionalNamedType("failInfo", univ.Any()),
        )

    class TimestampResponse(univ.Sequence):
        componentType = namedtype.NamedTypes(
            namedtype.NamedType("status", PkiStatusInfo()),
            namedtype.OptionalNamedType("timeStampToken", ContentInfo()),
        )

    _SCHEMAS = {
        "algorithm_identifier": AlgorithmIdentifier,
        "attribute": Attribute,
        "signer_info": SignerInfo,
        "content_info": ContentInfo,
        "timestamp_request": TimestampRequest,
        "timestamp_response": TimestampResponse,
        "tstinfo": TstInfo,
    }
    return _SCHEMAS


def _decode_canonical(data: bytes, spec, what: str):
    """按 schema 解码并要求规范 DER 重编码逐字节相等。"""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise DerError(f"{what} 必须是非空 DER bytes")
    raw = bytes(data)
    if len(raw) > _MAX_DER_BYTES:
        raise DerError(f"{what} 超过 {_MAX_DER_BYTES} 字节上限")
    _, _, _, _, encoder, decoder = _pyasn1()
    try:
        value, rest = decoder.decode(raw, asn1Spec=spec)
    except Exception as exc:  # noqa: BLE001 - 含 pyasn1 内部异常
        raise DerError(f"{what} DER 解码失败: {exc}") from exc
    if rest:
        raise DerError(f"{what} 带尾随垃圾（{len(rest)} 字节）")
    try:
        reencoded = encoder.encode(value)
    except Exception as exc:  # noqa: BLE001
        raise DerError(f"{what} DER 重编码失败: {exc}") from exc
    if reencoded != raw:
        raise DerError(f"{what} 不是规范 DER（重编码不一致）")
    return value


def _optional_int(component) -> Optional[int]:
    return int(component) if component.isValue else None


# ------------------------------------------------------------------- 解析
@dataclass(frozen=True)
class TstInfo:
    version: int
    policy_oid: str
    hash_algorithm_oid: str
    message_imprint_digest: bytes
    serial_number: int
    gen_time_text: str
    gen_time: datetime
    nonce: Optional[int]


def _tstinfo_from_value(value) -> TstInfo:
    if int(value["version"]) < 0 or int(value["serialNumber"]) < 0:
        raise DerError("TSTInfo version/serialNumber 不得为负")
    nonce = _optional_int(value["nonce"])
    if nonce is not None and nonce < 0:
        raise DerError("TSTInfo nonce 不得为负")
    gen_time_text = str(value["genTime"])
    return TstInfo(
        version=int(value["version"]),
        policy_oid=str(value["policy"]),
        hash_algorithm_oid=str(
            value["messageImprint"]["hashAlgorithm"]["algorithm"]),
        message_imprint_digest=bytes(
            value["messageImprint"]["hashedMessage"].asOctets()),
        serial_number=int(value["serialNumber"]),
        gen_time_text=gen_time_text,
        gen_time=parse_generalized_time(gen_time_text),
        nonce=nonce,
    )


def parse_tstinfo(data: bytes) -> TstInfo:
    value = _decode_canonical(data, _schemas()["tstinfo"](), "TSTInfo")
    return _tstinfo_from_value(value)


@dataclass(frozen=True)
class CmsTimestampToken:
    content_type_oid: str
    encap_content_type_oid: str
    tstinfo_der: bytes
    tstinfo: TstInfo
    signed_attrs: Tuple[Tuple[str, Tuple[bytes, ...]], ...]
    signed_attrs_for_signature: bytes
    digest_algorithm_oid: str
    signature_algorithm_oid: str
    signature: bytes
    embedded_cert_der: Optional[bytes]


def _decode_components(content: bytes, spec, what: str):
    """逐个解码 SET 内容组件并要求每组件规范 DER 重编码相等。"""
    _, _, _, _, encoder, decoder = _pyasn1()
    values = []
    rest = content
    while rest:
        try:
            value, new_rest = decoder.decode(rest, asn1Spec=spec())
        except Exception as exc:  # noqa: BLE001
            raise DerError(f"{what} 组件解码失败: {exc}") from exc
        raw = rest[:len(rest) - len(new_rest)]
        if encoder.encode(value) != raw:
            raise DerError(f"{what} 组件不是规范 DER")
        values.append(value)
        rest = new_rest
    return values


def _parse_signed_attrs(content: bytes):
    """校验 signedAttrs 内容确为 Attribute 序列，返回 (oid, 值 DER 元组)。"""
    _, _, _, _, encoder, _ = _pyasn1()
    attrs = []
    for value in _decode_components(
            content, _schemas()["attribute"], "signedAttrs"):
        values = tuple(encoder.encode(item) for item in value["values"])
        attrs.append((str(value["type"]), values))
    if not attrs:
        raise DerError("signedAttrs 为空")
    return tuple(attrs)


def _first_embedded_cert(content: bytes) -> Optional[bytes]:
    """certificates [0] 内容的首个证书 DER；其余组件只验形状。"""
    if not content:
        return None
    univ, _, _, _, encoder, decoder = _pyasn1()
    first = None
    rest = content
    while rest:
        try:
            value, rest = decoder.decode(rest, asn1Spec=univ.Any())
        except Exception as exc:  # noqa: BLE001
            raise DerError(f"certificates 内容畸形: {exc}") from exc
        if first is None:
            first = encoder.encode(value)
    return first


def parse_cms_timestamp_token(data: bytes) -> CmsTimestampToken:
    """解析 CMS ContentInfo/SignedData 时间戳 token（规范 DER 门）。"""
    value = _decode_canonical(
        data, _schemas()["content_info"](), "TimeStampToken")
    signed_data = value["content"]
    if int(signed_data["version"]) < 0:
        raise DerError("SignedData version 不得为负")
    encap = signed_data["encapContentInfo"]
    if not encap["eContent"].isValue:
        raise DerError("TimeStampToken 缺 eContent (TSTInfo)")
    tstinfo_der = bytes(encap["eContent"].asOctets())
    tstinfo = parse_tstinfo(tstinfo_der)
    _decode_components(
        bytes(signed_data["digestAlgorithms"].asOctets()),
        _schemas()["algorithm_identifier"], "digestAlgorithms")
    _, _, _, _, encoder, _ = _pyasn1()
    signer_infos = [
        _decode_canonical(
            encoder.encode(item), _schemas()["signer_info"](), "SignerInfo")
        for item in signed_data["signerInfos"]
    ]
    if len(signer_infos) != 1:
        raise DerError(
            f"TimeStampToken 须恰好一个 SignerInfo，收到 {len(signer_infos)}")
    signer = signer_infos[0]
    if int(signer["version"]) < 0:
        raise DerError("SignerInfo version 不得为负")
    if not signer["signedAttrs"].isValue:
        raise DerError("TimeStampToken 缺 signedAttrs")
    signed_attrs_content = bytes(signer["signedAttrs"].asOctets())
    embedded = None
    if signed_data["certificates"].isValue:
        embedded = _first_embedded_cert(
            bytes(signed_data["certificates"].asOctets()))
    return CmsTimestampToken(
        content_type_oid=str(value["contentType"]),
        encap_content_type_oid=str(encap["eContentType"]),
        tstinfo_der=tstinfo_der,
        tstinfo=tstinfo,
        signed_attrs=_parse_signed_attrs(signed_attrs_content),
        signed_attrs_for_signature=_set_from_content(signed_attrs_content),
        digest_algorithm_oid=str(signer["digestAlgorithm"]["algorithm"]),
        signature_algorithm_oid=str(
            signer["signatureAlgorithm"]["algorithm"]),
        signature=bytes(signer["signature"].asOctets()),
        embedded_cert_der=embedded,
    )


def extract_gen_time(token_der: bytes) -> Optional[datetime]:
    """从 TimeStampToken 取 TSTInfo genTime；畸形/非 token 返回 None。

    旧面空输入/截断裸 IndexError 逃逸、不定长静默 None；新面统一
    fail-closed 返回 None，绝不编造时间。
    """
    try:
        return parse_cms_timestamp_token(token_der).tstinfo.gen_time
    except DerError:
        return None


def extract_token_from_response(resp_der: bytes) -> Optional[bytes]:
    """从 TimeStampResp 取 TimeStampToken；裸 token 原样返回。

    只认 RFC 3161 结构（Resp{status, token?} 或裸 ContentInfo），
    旧面「任意嵌套位置搜 ContentInfo」收紧为结构门，畸形返回 None。
    """
    schemas = _schemas()
    _, _, _, _, encoder, _ = _pyasn1()
    try:
        value = _decode_canonical(
            resp_der, schemas["timestamp_response"](), "TimeStampResp")
    except DerError:
        try:
            parse_cms_timestamp_token(resp_der)
        except DerError:
            return None
        return bytes(resp_der)
    if not value["timeStampToken"].isValue:
        return None
    return encoder.encode(value["timeStampToken"])


@dataclass(frozen=True)
class TimestampRequest:
    version: int
    hash_algorithm_oid: str
    hashed_message: bytes
    nonce: Optional[int]
    cert_req: bool


def parse_timestamp_request(data: bytes) -> TimestampRequest:
    value = _decode_canonical(
        data, _schemas()["timestamp_request"](), "TimeStampReq")
    nonce = _optional_int(value["nonce"])
    if int(value["version"]) < 0 or (nonce is not None and nonce < 0):
        raise DerError("TimeStampReq version/nonce 不得为负")
    return TimestampRequest(
        version=int(value["version"]),
        hash_algorithm_oid=str(
            value["messageImprint"]["hashAlgorithm"]["algorithm"]),
        hashed_message=bytes(
            value["messageImprint"]["hashedMessage"].asOctets()),
        nonce=nonce,
        cert_req=bool(value["certReq"]),
    )
