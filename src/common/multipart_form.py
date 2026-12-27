"""multipart/form-data 编码唯一权威（requests-toolbelt，全球扩展第十六批分片 A）。

旧面五处手拼 multipart：box 上传/新版本、clickup 附件、confluence
附件、wordpress 媒体、验收脚本 http_upload。探针实测三类真缺陷：
boundary 固定常量（wordpress 秒级时间戳）——文件内容含 boundary
串即截断/注入伪造 part；filename/content_type 原样插进 part 头
引号——含引号/CRLF 即头注入；box/clickup/confluence 文件段头与
文件字节间缺空行，严格解析器（python-multipart）直接
MultipartParseError、文件字节被当 part 头解析。

本模块单出口委托 requests-toolbelt ``MultipartEncoder``
（Apache-2.0，随包锁 1.0.0，此前仅 requests 链传递依赖、
src 零 import）：随机 boundary、filename 引号/CRLF 百分号编码
（urllib3 层）。只做 fail-closed 收紧，不造第二套编码：

1. 空字段集、字段名为空或含引号/CRLF/NUL、filename 含 NUL、
   value 非 str/bytes：一律 ValueError，不发半截请求。
2. content_type 必须为 ``token/token`` 加可选 ``;参数``——
   MultipartEncoder 对 content_type 原样写头（探针实测 CRLF
   可注入伪造头），故在此堵死；合法 MIME 与 charset 参数放行。

校验判定（空集门、逐字段旧序检查、content_type 形状、
顶层 Content-Disposition filename NUL 门）已真移植到 TS 核心
``sidecar/src/multipart-form-judgement.ts``（IPC
``multipart.form``，双引擎 205A），本模块只按旧序分段提取
typed facts（属性访问、真值、旧包含扫描、strip() 探针、
剥离后 content_type 的字符类骨架）并按回码拒绝/放行；
字段名、filename、value 与 content_type 原文绝不进 IPC。
requests-toolbelt 编码与百分号编码留在本地。核心不可用
抛错 fail-closed，绝不本地编造放行、绝不以编造的放行编码。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Optional, Tuple, Union

from requests_toolbelt import MultipartEncoder

#: RFC token 字符集（旧 _TOKEN 类）：骨架里一律 "T"。
_TOKEN_CHARS = frozenset(
    "!#$%&'*+-.^_`|~"
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
)


@dataclass(frozen=True)
class MultipartField:
    """一个 form 字段：filename 非 None 即文件段。"""

    name: str
    value: Union[str, bytes]
    filename: Optional[str] = None
    content_type: Optional[str] = None


def _skeleton(text: str) -> str:
    """剥离后 content_type 的字符类骨架（typed facts，原文不进 IPC）。

    一字一码：RFC token 字符 "T"、标点 / ; = 保留、双引号
    "Q"、CR "R"、LF "N"、其余 Unicode 空白 " "（旧正则
    ``\\s``）、其余 "X"。同码连跑截到 2——形状模式的量词
    全是 + / *，更长的同码连跑不可区分，判定等价由差分
    验证。骨架读底层存储，与旧正则读的同一缓冲。
    """
    plain = str.__getitem__(text, slice(None))
    codes: list[str] = []
    for char in plain:
        if char in _TOKEN_CHARS:
            codes.append("T")
        elif char in "/;=":
            codes.append(char)
        elif char == '"':
            codes.append("Q")
        elif char == "\r":
            codes.append("R")
        elif char == "\n":
            codes.append("N")
        elif char.isspace():
            codes.append(" ")
        else:
            codes.append("X")
    compressed: list[str] = []
    run_code = ""
    run_len = 0
    for code in codes:
        if code == run_code:
            run_len += 1
        else:
            run_code = code
            run_len = 1
        if run_len <= 2:
            compressed.append(code)
    return "".join(compressed)


def _judge(facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.common.upload_value import multipart_verdict_or_none
    from src.dual_engine.multipart_form_judgement import judge

    verdict = multipart_verdict_or_none(
        facts.get("phase"),
        judge("multipart_form_judgement", facts),
        error_sources=set(errors))
    if verdict is None:
        raise ValueError("multipart 校验判定形状异常")
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def _validate(field: MultipartField) -> None:
    """逐字段校验：旧序探针提取 typed facts，判定在 TS 核心。

    探针按旧检查序推进，探针错误捕获为 error_source 后停
    探；核心按旧序裁定——靠前检查的拒绝胜过靠后探针错误，
    探针错误只在靠前检查全过时于原位重抛。拒绝文案用探针
    已得的本地值逐字拼（不经邪恶属性二次读取）。
    """
    facts: dict[str, Any] = {
        "phase": "field_gate",
        "name_empty": None,
        "name_has_bad": None,
        "value_kind": None,
        "filename_present": None,
        "filename_has_nul": None,
        "content_type_present": None,
        "content_type_skeleton": None,
        "error_source": None,
    }
    errors: dict[str, BaseException] = {}
    name = value = filename = content_type = None

    def probe(source: str, fn: Any) -> tuple[bool, Any]:
        try:
            return True, fn()
        except Exception as exc:  # noqa: BLE001 - 探针错误交核心选源
            errors[source] = exc
            facts["error_source"] = source
            return False, None

    ok, name = probe("name_access", lambda: field.name)
    if ok:
        ok, empty = probe("name_truthiness", lambda: not name)
    if ok:
        facts["name_empty"] = empty
        if empty:
            facts["name_has_bad"] = False
        else:
            ok, bad = probe(
                "name_scan",
                lambda: any(c in name for c in '"\r\n\x00'),
            )
            if ok:
                facts["name_has_bad"] = bad
    if ok:
        ok, value = probe("value_access", lambda: field.value)
    if ok:
        facts["value_kind"] = (
            "str" if isinstance(value, str)
            else "bytes" if isinstance(value, bytes)
            else "other"
        )
        ok, filename = probe("filename_access",
                             lambda: field.filename)
    if ok:
        facts["filename_present"] = filename is not None
        if filename is not None:
            ok, has_nul = probe(
                "filename_scan", lambda: "\x00" in filename)
            if ok:
                facts["filename_has_nul"] = has_nul
    if ok:
        ok, content_type = probe("content_type_access",
                                 lambda: field.content_type)
    if ok:
        facts["content_type_present"] = content_type is not None
        if content_type is not None:
            ok, stripped = probe("content_type_strip",
                                 lambda: content_type.strip())
            if ok and not isinstance(stripped, str):
                # 旧面正则对非 str 的 strip() 结果抛 TypeError；
                # 探针错误由核心选源后本地原样重抛。
                errors["content_type_strip"] = TypeError(
                    "cannot use a string pattern on a bytes-like object"
                    if isinstance(stripped, (bytes, bytearray))
                    else "expected string or bytes-like object, "
                    f"got '{type(stripped).__name__}'"
                )
                facts["error_source"] = "content_type_strip"
            elif ok:
                facts["content_type_skeleton"] = _skeleton(stripped)

    verdict = _judge(facts, errors)
    if verdict.get("action") == "ok":
        return
    check = verdict.get("check")
    if check == "name":
        raise ValueError(f"非法 multipart 字段名：{name!r}")
    if check == "value":
        raise ValueError(
            f"multipart 字段 {name!r} 的值必须是 str/bytes，"
            f"收到 {type(value).__name__}"
        )
    if check == "filename":
        raise ValueError(f"非法 multipart filename：{filename!r}")
    if check == "content_type":
        raise ValueError(
            f"非法 multipart content_type：{content_type!r}")
    raise ValueError(f"multipart 校验被拒绝：{check!r}")


def encode_multipart_form(
    fields: Iterable[MultipartField],
) -> Tuple[bytes, str]:
    """编码为 (body, Content-Type 头值)。校验不过 raise ValueError。"""
    field_list = list(fields)
    verdict = _judge(
        {"phase": "form_gate", "field_count": len(field_list)}, {})
    if verdict.get("action") != "ok":
        raise ValueError("multipart 字段集为空")
    encoder_fields = []
    for field in field_list:
        _validate(field)
        if field.filename is not None:
            encoder_fields.append((
                field.name,
                (field.filename, field.value,
                 field.content_type or "application/octet-stream"),
            ))
        elif field.content_type is not None:
            encoder_fields.append((
                field.name, (None, field.value, field.content_type.strip()),
            ))
        else:
            encoder_fields.append((field.name, field.value))
    encoder = MultipartEncoder(fields=encoder_fields)
    return encoder.to_string(), encoder.content_type


def content_disposition_header(filename: str) -> str:
    """顶层 Content-Disposition 头（wordpress 媒体上传契约）。

    filename 的 %/引号/CRLF 百分号编码，与 part 内 filename
    的 urllib3 编码口径一致，堵头注入。NUL 门判定在 TS
    核心（dual205 A）；百分号编码留在本地。
    """
    facts: dict[str, Any] = {
        "phase": "disposition_gate",
        "filename_has_nul": None,
        "error_source": None,
    }
    errors: dict[str, BaseException] = {}
    try:
        facts["filename_has_nul"] = "\x00" in filename
    except Exception as exc:  # noqa: BLE001 - 探针错误交核心选源
        errors["disposition_scan"] = exc
        facts["error_source"] = "disposition_scan"
    verdict = _judge(facts, errors)
    if verdict.get("action") != "ok":
        raise ValueError(f"非法 filename：{filename!r}")
    quoted = (
        filename.replace("%", "%25")
        .replace('"', "%22")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
    )
    return f'form-data; filename="{quoted}"'
