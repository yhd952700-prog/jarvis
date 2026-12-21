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
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple, Union

from requests_toolbelt import MultipartEncoder

_TOKEN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_CONTENT_TYPE = re.compile(
    rf"^{_TOKEN}/{_TOKEN}(?:\s*;\s*{_TOKEN}=(?:{_TOKEN}|\"[^\r\n\"]*\"))*$"
)


@dataclass(frozen=True)
class MultipartField:
    """一个 form 字段：filename 非 None 即文件段。"""

    name: str
    value: Union[str, bytes]
    filename: Optional[str] = None
    content_type: Optional[str] = None


def _validate(field: MultipartField) -> None:
    if not field.name or any(c in field.name for c in '"\r\n\x00'):
        raise ValueError(f"非法 multipart 字段名：{field.name!r}")
    if not isinstance(field.value, (str, bytes)):
        raise ValueError(
            f"multipart 字段 {field.name!r} 的值必须是 str/bytes，"
            f"收到 {type(field.value).__name__}"
        )
    if field.filename is not None and "\x00" in field.filename:
        raise ValueError(f"非法 multipart filename：{field.filename!r}")
    if field.content_type is not None and not _CONTENT_TYPE.match(
        field.content_type.strip()
    ):
        raise ValueError(f"非法 multipart content_type：{field.content_type!r}")


def encode_multipart_form(
    fields: Iterable[MultipartField],
) -> Tuple[bytes, str]:
    """编码为 (body, Content-Type 头值)。校验不过 raise ValueError。"""
    field_list = list(fields)
    if not field_list:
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
    的 urllib3 编码口径一致，堵头注入。
    """
    if "\x00" in filename:
        raise ValueError(f"非法 filename：{filename!r}")
    quoted = (
        filename.replace("%", "%25")
        .replace('"', "%22")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
    )
    return f'form-data; filename="{quoted}"'
