"""idna 唯一 IDN 主机名归一权威等价/负测（全球扩展第十一批分片 B）。

旧面：两处 stdlib IDNA2003 编解码器 ``encode("idna")``
（ai/net_guard._normalize_host、tasks/webpush.validate_push_endpoint）。
实测旧编解码器把 faß.de 映射成 fass.de（另一个域名——白名单比对
对象与 httpx/idna 实际建连域名不一致）、ς/σ 同映射 xn--4xa
（两个域名撞同一身份）、ZWJ 静默剥离（a\\u200db.com -> ab.com）、
空格/下划线/连字符首尾/伪 A-label 全放行。

新契约（src/common/idna_host.to_ascii_hostname 单出口，idna UTS46）：
- 已正确的 ASCII / 常规 IDN / A-label 逐字不变；
- ß、词尾 sigma 等按 IDNA2008/UTS46 非过渡映射给出真 A-label；
- 空格、下划线、连字符首尾、空标签、超长、伪 A-label、符号/emoji
  标签 fail-closed 抛 ValueError；
- IP 字面量（v4/v6）直通，不进 IDNA；
- 调用方契约不变：net_guard 非法回落小写原样（后续校验拒绝）、
  webpush 非法抛中文 ValueError。
"""

from __future__ import annotations

import pytest

from src.ai.net_guard import is_trusted_host, normalize_host, validate_allowlist_entry
from src.common.idna_host import to_ascii_hostname
from src.tasks import webpush
from src.tasks.webpush import validate_push_endpoint


# ---------------------------------------------------------------------------
# 等价面：旧编解码器已正确的输入逐字不变
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("example.com", "example.com"),
        ("EXAMPLE.COM", "example.com"),
        ("  example.com.  ", "example.com"),
        ("bücher.de", "xn--bcher-kva.de"),
        ("münchen.de", "xn--mnchen-3ya.de"),
        ("日本.jp", "xn--wgv71a.jp"),
        ("xn--bcher-kva.de", "xn--bcher-kva.de"),
        ("XN--BCHER-KVA.DE", "xn--bcher-kva.de"),
        ("example。com", "example.com"),  # UTS46 全角句点映射
        ("１２３.com", "123.com"),  # 全角数字映射
        ("ﬀ.de", "ff.de"),  # 连字映射
        ("a\u00adb.com", "ab.com"),  # 软连字符 UTS46 忽略（旧面同）
        ("localhost", "localhost"),
        ("my-host.internal", "my-host.internal"),
        ("a" * 63 + ".com", "a" * 63 + ".com"),
    ],
)
def test_equivalent_hosts_unchanged(raw, expected):
    assert to_ascii_hostname(raw) == expected


@pytest.mark.parametrize("raw", ["127.0.0.1", "::1", "fe80::1", "2001:db8::1"])
def test_ip_literals_pass_through(raw):
    assert to_ascii_hostname(raw) == raw


# ---------------------------------------------------------------------------
# 纠正面：旧编解码器映射到错误域名 / 身份碰撞
# ---------------------------------------------------------------------------


def test_sharp_s_maps_to_real_alabel_not_ss_domain():
    # 旧面 faß.de -> fass.de（另一个注册域名）；真 A-label 是 xn--fa-hia.de，
    # 与 httpx/idna 实际建连域名一致，白名单比对不再错位。
    assert to_ascii_hostname("faß.de") == "xn--fa-hia.de"
    assert to_ascii_hostname("faß.de") != to_ascii_hostname("fass.de")


def test_final_sigma_distinct_from_sigma():
    # 旧面 ς/σ 同映射 xn--4xa.gr，两个域名撞同一白名单身份。
    assert to_ascii_hostname("ς.gr") == "xn--3xa.gr"
    assert to_ascii_hostname("σ.gr") == "xn--4xa.gr"


def test_zwj_not_silently_stripped_into_other_domain():
    # 旧面 a<ZWJ>b.com -> ab.com；新面拒绝，绝不冒充 ab.com 身份。
    with pytest.raises(ValueError):
        to_ascii_hostname("a\u200db.com")
    assert normalize_host("a\u200db.com") != "ab.com"


# ---------------------------------------------------------------------------
# 负测：旧面放行的非法主机名 fail-closed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "exa mple.com",
        "exam_ple.com",
        "_dmarc.example.com",
        "-bad.com",
        "bad-.com",
        "a..b.com",
        ".example.com",
        "xn--invalid-.com",  # 伪 A-label
        "☃.net",  # 符号标签非 IDNA2008 合法
        "💩.la",  # emoji 标签非 IDNA2008 合法
        "a" * 64 + ".com",  # 标签超 63
        ".".join(["a" * 63] * 4),  # 总长超 253
        "*.example.com",
    ],
)
def test_invalid_hosts_rejected(raw):
    with pytest.raises(ValueError):
        to_ascii_hostname(raw)


# ---------------------------------------------------------------------------
# 调用方契约不变
# ---------------------------------------------------------------------------


def test_net_guard_fallback_keeps_lowercase_original():
    # 非法主机名回落小写原样，由后续校验拒绝（既有契约）。
    assert normalize_host(" Exam_Ple.COM ") == "exam_ple.com"
    assert normalize_host(None) == ""
    assert normalize_host("FAß.DE") == "xn--fa-hia.de"
    assert normalize_host("::1") == "::1"


def test_allowlist_entry_stores_real_alabel():
    entry, error = validate_allowlist_entry(
        {"host": "faß.de", "label": "x", "reason": "y"}
    )
    assert error is None
    assert entry["host"] == "xn--fa-hia.de"
    # 白名单身份与运行时归一同源：fass.de 不得冒充 faß.de 过信任层。
    assert is_trusted_host("faß.de", extra_hosts=["faß.de"])
    assert not is_trusted_host("fass.de", extra_hosts=["faß.de"])


def test_webpush_contract_unchanged(monkeypatch):
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    ok = "https://fcm.googleapis.com/fcm/send/abc"
    assert validate_push_endpoint(ok) == ok
    # 非法 IDN 主机名：中文 ValueError（既有文案）。
    with pytest.raises(ValueError, match="主机名不合法"):
        validate_push_endpoint("https://exam_ple.com/push")
    # IP 字面量仍走 IP 拒绝文案，不被 IDNA 拒绝文案吞掉。
    with pytest.raises(ValueError, match="不接受 IP 地址"):
        validate_push_endpoint("https://127.0.0.1/push")
    with pytest.raises(ValueError, match="不接受 IP 地址"):
        validate_push_endpoint("https://[::1]/push")


def test_authority_pin_no_stdlib_idna_codec_in_src():
    # 唯一权威钉：src 内不得再出现 stdlib IDNA2003 编解码器调用。
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1] / "src"
    offenders = [
        str(p.relative_to(root))
        for p in root.rglob("*.py")
        if 'encode("idna")' in p.read_text(encoding="utf-8", errors="ignore")
        or "encode('idna')" in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert offenders == []
