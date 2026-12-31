"""requests-toolbelt multipart/form-data 唯一权威等价/负测（全球扩展第十六批分片 A）。

旧面五处手拼 multipart（box 上传/新版本、clickup 附件、confluence
附件、wordpress 媒体，及验收脚本 http_upload）：
- boundary 固定常量（wordpress 为秒级时间戳），文件内容含 boundary
  串即截断/注入伪造 part；
- filename 原样插进 Content-Disposition 引号，含引号/CRLF 即
  头注入（探针实测可伪造 X-Evil 头与 part 体）；
- content_type 原样插进 part 头，CRLF 同样注入；
- box/clickup/confluence 文件段头与文件字节之间缺空行
  （join 尾随空串只给一个 CRLF），严格解析器（python-multipart，
  FastAPI/Starlette 同款）实测 MultipartParseError，文件字节被
  当 part 头解析。

新单出口 ``src.common.multipart_form`` 委托 requests-toolbelt
MultipartEncoder（Apache-2.0，锁 1.0.0，随机 boundary，
filename 引号/CRLF 百分号编码），只做 fail-closed 收紧：
空字段集、字段名含引号/CRLF/NUL、content_type 非
token/token(;参数)*、filename 含 NUL、value 非 str/bytes
一律 ValueError，不发半截请求。
"""

from __future__ import annotations

import json
from email.parser import BytesParser
from email.policy import default
from pathlib import Path

import pytest

from src.common.multipart_form import (
    MultipartField,
    content_disposition_header,
    encode_multipart_form,
)

ROOT = Path(__file__).resolve().parents[1]


def _parse(body: bytes, content_type: str):
    raw = (
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode()
        + body
    )
    msg = BytesParser(policy=default).parsebytes(raw)
    parts = []
    for part in msg.iter_parts():
        parts.append((
            part.get_param("name", header="content-disposition"),
            part.get_filename(),
            part.get_content_type(),
            part.get_payload(decode=True),
        ))
    return parts


def test_box_shape_attributes_and_file_roundtrip():
    attributes = json.dumps({"name": "x.txt", "parent": {"id": "0"}})
    body, content_type = encode_multipart_form([
        MultipartField("attributes", attributes, content_type="application/json"),
        MultipartField("file", b"hello-world", filename="x.txt",
                       content_type="application/octet-stream"),
    ])
    assert content_type.startswith("multipart/form-data; boundary=")
    assert _parse(body, content_type) == [
        ("attributes", None, "application/json", attributes.encode()),
        ("file", "x.txt", "application/octet-stream", b"hello-world"),
    ]


def test_text_fields_and_binary_with_boundary_like_content():
    # 文件内容含旧固定 boundary 串与 CRLF：随机 boundary 下原样往返
    payload = b"----JarvisBoxBoundary7MA4YWxkTrZu0gW\r\n--fake\r\n\x00\xff"
    body, content_type = encode_multipart_form([
        MultipartField("file", payload, filename="报告.pdf",
                       content_type="application/pdf"),
        MultipartField("title", "标题 Title"),
        MultipartField("caption", ""),
    ])
    assert _parse(body, content_type) == [
        ("file", "报告.pdf", "application/pdf", payload),
        ("title", None, "text/plain", "标题 Title".encode()),
        ("caption", None, "text/plain", b""),
    ]


def test_boundary_is_random_per_call():
    fields = [MultipartField("file", b"hi", filename="x.txt")]
    _, ct1 = encode_multipart_form(fields)
    _, ct2 = encode_multipart_form(fields)
    assert ct1 != ct2
    assert "Jarvis" not in ct1 and "Jarvis" not in ct2


@pytest.mark.parametrize("filename", [
    'a"b.txt',
    "a\r\nX-Evil: 1.txt",
    'a"\r\n\r\npwned',
])
def test_filename_quote_crlf_cannot_inject_headers(filename):
    body, content_type = encode_multipart_form([
        MultipartField("file", b"hi", filename=filename,
                       content_type="application/octet-stream"),
    ])
    assert b"\r\nX-Evil" not in body and b"\nX-Evil" not in body
    parts = _parse(body, content_type)
    assert len(parts) == 1
    assert parts[0][3] == b"hi"


def test_content_disposition_header_escapes_filename():
    header = content_disposition_header('a"\r\nX-Evil: 1.txt')
    assert "\r" not in header and "\n" not in header
    assert header.count('"') == 2
    assert content_disposition_header("x.txt") == \
        'form-data; filename="x.txt"'


@pytest.mark.parametrize("content_type", [
    "text/plain\r\nX-Evil: 1",
    "text/plain\nX-Evil: 1",
    "not a mime",
    "text/",
    "/plain",
    "",
    "text/plain; charset",
])
def test_content_type_injection_rejected(content_type):
    with pytest.raises(ValueError):
        encode_multipart_form([
            MultipartField("file", b"hi", filename="x.txt",
                           content_type=content_type),
        ])


@pytest.mark.parametrize("content_type", [
    "application/octet-stream",
    "image/png",
    "text/plain; charset=utf-8",
    'application/json; charset="utf-8"',
])
def test_content_type_legit_accepted(content_type):
    body, ct = encode_multipart_form([
        MultipartField("file", b"hi", filename="x.txt",
                       content_type=content_type),
    ])
    assert _parse(body, ct)[0][3] == b"hi"


@pytest.mark.parametrize("fields", [
    [],
    [MultipartField("", "v")],
    [MultipartField('a"b', "v")],
    [MultipartField("a\r\nX-Evil: 1", "v")],
    [MultipartField("file", b"hi", filename="a\x00b.txt")],
    [MultipartField("file", 123, filename="x.txt")],
])
def test_fail_closed_validation(fields):
    with pytest.raises(ValueError):
        encode_multipart_form(fields)


def test_no_hand_rolled_multipart_left():
    # 五处旧面全部经单出口；手拼 boundary/Content-Disposition 不得回潮
    for rel in [
        "src/integrations/box_adapter.py",
        "src/integrations/clickup_adapter.py",
        "src/integrations/confluence_adapter.py",
        "src/integrations/wordpress_adapter.py",
        "scripts/acceptance/prune_payload_verify.py",
    ]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "encode_multipart_form" in text, rel
        assert "Boundary7MA4YWxkTrZu0gW" not in text, rel
        assert 'filename="{' not in text, rel
        assert "Content-Disposition: form-data" not in text, rel


def test_adapters_send_parseable_multipart(monkeypatch):
    """四适配器上传接线：捕获真实请求 body，严格回解析字段/文件。"""
    import io

    from src.integrations.approval_gate import (
        WriteApprovalGate,
        approval_context,
    )
    from src.integrations.base_adapter import AuthType, IntegrationConfig
    from src.integrations.box_adapter import BoxAdapter
    from src.integrations.clickup_adapter import ClickUpAdapter
    from src.integrations.confluence_adapter import ConfluenceAdapter
    from src.integrations.wordpress_adapter import WordPressAdapter

    captured = []

    class _Resp(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req, timeout=None):
        captured.append(req)
        url = req.full_url
        if "/files/" in url and url.endswith("/content"):
            payload = {"entries": [{"id": "1", "name": "x.txt"}]}
        elif "wp/v2/media" in url:
            payload = {"id": 7, "title": {"rendered": "T"}}
        elif "child/attachment" in url:
            payload = {"results": [{"id": "9", "title": "x.txt"}]}
        else:
            payload = {"id": "3"}
        return _Resp(json.dumps(payload).encode())

    # 四适配器已迁凭据安全出口 credential_safe_urlopen（重定向
    # 守卫），mock 点同步迁到各适配器模块的导入名；旧
    # urllib.request.urlopen patch 会漏放真请求打外网。
    for module_name in (
            "src.integrations.box_adapter",
            "src.integrations.clickup_adapter",
            "src.integrations.confluence_adapter",
            "src.integrations.wordpress_adapter"):
        monkeypatch.setattr(
            f"{module_name}.credential_safe_urlopen", fake_urlopen)

    def config(name, base_url, auth_type, **kw):
        return IntegrationConfig(name=name, base_url=base_url,
                                 auth_type=auth_type, **kw)

    gate = WriteApprovalGate(
        checker=lambda aid: "approved" if aid == "ok-1" else "pending")
    box = BoxAdapter(config("box", "https://api.box.com",
                            AuthType.BEARER_TOKEN, access_token="t"))
    clickup = ClickUpAdapter(config("cu", "https://api.clickup.com",
                                    AuthType.API_KEY, api_key="k"))
    confluence = ConfluenceAdapter(config(
        "cf", "https://example.atlassian.net", AuthType.BASIC_AUTH,
        username="u", password="p"))
    wordpress = WordPressAdapter(config(
        "wp", "https://example.com/wp-json/", AuthType.BASIC_AUTH,
        username="admin", password="p"))
    for adapter in (box, clickup, confluence, wordpress):
        adapter.set_central_approval_gate(gate)
    with approval_context("ok-1"):
        box.upload_file("0", name='x"\r\nX-Evil: 1.txt', file_data=b"hello")
        box.upload_new_version("1", b"v2", name="x.txt")
        clickup.create_attachment("task1", "x.txt", b"hello", "text/plain")
        confluence.create_attachment("123", "x.txt", b"hello", "text/plain")
        wordpress.upload_media("x.txt", b"hello", title="T", caption="C")

    assert len(captured) == 5
    bodies = []
    for req in captured:
        headers = {k.lower(): v for k, v in req.headers.items()}
        assert b"\r\nX-Evil:" not in req.data and b"\nX-Evil:" not in req.data
        bodies.append(_parse(req.data, headers["content-type"]))
    # box 上传：attributes JSON + file；注入 filename 被编码、单 part 文件
    assert [p[0] for p in bodies[0]] == ["attributes", "file"]
    assert json.loads(bodies[0][0][3])["parent"] == {"id": "0"}
    assert bodies[0][1][3] == b"hello"
    assert [p[0] for p in bodies[1]] == ["attributes", "file"]
    assert bodies[1][1] == ("file", "file", "application/octet-stream", b"v2")
    assert bodies[2] == [("attachment", "x.txt", "text/plain", b"hello")]
    assert bodies[3] == [("file", "x.txt", "text/plain", b"hello")]
    assert [p[0] for p in bodies[4]] == ["file", "title", "caption"]
    assert bodies[4][0][3] == b"hello"
    wp_headers = {k.lower(): v for k, v in captured[4].headers.items()}
    assert wp_headers["content-disposition"] == 'form-data; filename="x.txt"'
