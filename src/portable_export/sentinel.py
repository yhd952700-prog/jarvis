"""凭据哨兵：导出内容侧的第二道扫描（fail-closed）。

定位
----
备份模块（``src/backup/backup_manager.py``）按**文件名**排除 Key 材料
（``_NEVER_ARCHIVE_BASENAMES``），个人导出（``gateway/data_portability``）
按文件名启发式跳过疑似凭据文件。文件名防线挡不住「内容里夹带凭据」：
一条记忆里粘了 API Key、一份知识库文档里贴了私钥、一份 Bot 配置的
自由文本字段里写了口令——文件名再干净也会随导出包出门。

本模块是内容侧的第二道防线：导出组装完成后、落盘之前，对每一个
待写文件做全文扫描；任一命中即抛 :class:`CredentialSentinelError`
中止整个导出（不写半成品、不降级跳过该文件后继续），错误信息只报
「哪一类数据的哪个文件、命中了哪种凭据形态」，**绝不回显命中原文**
（类别/路径/形态字段本身夹带凭据时同样脱敏）。

扫描口径刻意偏严（fail-closed）：宁可让机主把误报的那条数据改掉再
导出，也不让真凭据漏出去。模式只认高特异性形态（厂商 Key 前缀、
PEM 私钥块、JWT、DPAPI 密文标记、凭据赋值、Authorization 头、
URL 内嵌口令），普通叙述文本与占位示例不会命中。编码绕过
（UTF-16/32 的 NUL 夹字、零宽字符、JSON 转义拼 Key）由判定
权威 ``portable_value.judged_scan_texts`` 的多视图扫描堵住。
"""
from __future__ import annotations

import re
from typing import Any, List, NamedTuple

from src.common.capability_value import single_line_or_none
from src.common.portable_value import judged_scan_texts


class CredentialHit(NamedTuple):
    """一次命中：只记形态与位置，不记原文。"""

    pattern: str
    detail: str


_PLACEHOLDER = (
    r"(?!(?:your[-_ ]|example|changeme|change-me|redacted|placeholder|"
    r"xxx+|todo|none|null|true|false|process\.env|os\.environ|\$\{|<))"
)

#: 高特异性凭据形态。新增形态时只许加「几乎不可能是普通文本」的模式。
_PATTERNS: List[tuple] = [
    (
        "PEM 私钥块",
        re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?"
            r"PRIVATE KEY-----"
        ),
    ),
    (
        "PuTTY 私钥文件",
        re.compile(r"PuTTY-User-Key-File-\d+:"),
    ),
    (
        "age 私钥（AGE-SECRET-KEY-…）",
        re.compile(r"\bAGE-SECRET-KEY-1[QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L]{40,}"),
    ),
    (
        "OpenAI 风格 API Key（sk-…）",
        re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}"),
    ),
    (
        "厂商 API Key（xai-/gsk_/hf_/npm_/pypi-/glpat-/hvs./dp.…）",
        re.compile(
            r"\b(?:xai-[A-Za-z0-9_-]{20,}|gsk_[A-Za-z0-9_-]{20,}|"
            r"hf_[A-Za-z0-9_-]{20,}|npm_[A-Za-z0-9_-]{20,}|"
            r"pypi-[A-Za-z0-9_-]{20,}|glpat-[A-Za-z0-9_-]{16,}|"
            r"hvs\.[A-Za-z0-9_-]{20,}|"
            r"dp\.(?:st|sa|ct|scim|audit)\.(?:[\w-]+\.)?[A-Za-z0-9_-]{16,})"
        ),
    ),
    (
        "Stripe 密钥（sk_live_/whsec_…）",
        re.compile(r"\b(?:[sr]k_(?:live|test)_[A-Za-z0-9]{16,}|whsec_[A-Za-z0-9_-]{20,})"),
    ),
    (
        "SendGrid API Key（SG.…）",
        re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"),
    ),
    (
        "Twilio API Key（SK+32 位十六进制）",
        re.compile(r"\bSK[0-9a-f]{32}\b"),
    ),
    (
        "Telegram Bot Token",
        re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b"),
    ),
    (
        "AWS Access Key（AKIA…）",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "GitHub Token（gh*_… / github_pat_…）",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    ),
    (
        "Google API Key（AIza…）",
        re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ),
    (
        "Slack Token（xox…）",
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    ),
    (
        "JWT 令牌",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    ),
    (
        "本机 DPAPI 密文",
        re.compile(r"JARVIS-DPAPI-1:"),
    ),
    (
        "加密 Key 字段（api_key_enc）",
        re.compile(r"[\"']api_key_enc[\"']\s*:\s*[\"'][^\"']{8,}[\"']"),
    ),
    (
        "Authorization 头（Bearer/Basic …）",
        re.compile(
            r"(?i)\bAuthorization\s*:\s*(?:Bearer\s+"
            + _PLACEHOLDER
            + r"[A-Za-z0-9._~+/=-]{16,}|Basic\s+[A-Za-z0-9+/=]{12,})"
            r"|\bBearer\s+" + _PLACEHOLDER + r"[A-Za-z0-9._~+/=-]{24,}"
        ),
    ),
    (
        "URL 内嵌口令（scheme://user:pass@…）",
        re.compile(
            r"\b[a-z][a-z0-9+.-]*://[^\s/@:]+:"
            r"(?!(?:password|passwd|example|your[-_ ]|changeme|redacted|"
            r"xxx+|<)[^\s/@]*@)"
            r"[^\s/@]{8,}@"
        ),
    ),
    (
        "凭据赋值（key/secret/password/token = …）",
        re.compile(
            r"(?i)\b[\w-]*?(?:api[_-]?key(?:[_-]?enc)?|access[_-]?key|"
            r"account[_-]?key|client[_-]?secret|secret[_-]?key|"
            r"access[_-]?token|refresh[_-]?token|auth[_-]?token|"
            r"session[_-]?token|password|passwd|pwd|secret|token|"
            r"credential)s?[\"']?\s*[:=]\s*(?:[\"'`]"
            + _PLACEHOLDER
            + r"[^\"'`\n]{8,}[\"'`]|"
            + _PLACEHOLDER
            + r"[^\s\"'`,;}\]]{8,})"
        ),
    ),
]

_KNOWN_PATTERNS = {name for name, _ in _PATTERNS} | {"不可扫描内容"}


def _scan_text(text: str) -> List[CredentialHit]:
    hits: List[CredentialHit] = []
    for name, pattern in _PATTERNS:
        match = pattern.search(text)
        if match is not None:
            hits.append(CredentialHit(pattern=name, detail=f"offset={match.start()}"))
    return hits


def _safe_field(value: Any, fallback: str) -> str:
    """错误信息字段：有界单行且本身不夹带凭据，否则读通用名。"""
    text = single_line_or_none(value)
    if text is None or _scan_text(text):
        return fallback
    return text


class CredentialSentinelError(RuntimeError):
    """导出内容检出凭据材料，导出已中止（fail-closed）。"""

    def __init__(self, category: str, relpath: str, hit: CredentialHit) -> None:
        # category/relpath/pattern 只认安全文本，凭据绝不回显进错误信息。
        self.category = _safe_field(category, "未知类别")
        self.relpath = _safe_field(relpath, "未知文件")
        self.hit = hit if (
            isinstance(hit, CredentialHit) and hit.pattern in _KNOWN_PATTERNS
        ) else CredentialHit(pattern="不可扫描内容", detail="offset=0")
        category, relpath, hit = self.category, self.relpath, self.hit
        super().__init__(
            "导出已中止：在「{category}」类数据的文件 {relpath} 中检出了"
            "疑似凭据材料（{pattern}）。凭据永远不能进入导出包；"
            "请先到对应数据里删除或改写这段内容，再重新导出。".format(
                category=category, relpath=relpath, pattern=hit.pattern
            )
        )


def scan_bytes(data: Any) -> List[CredentialHit]:
    """扫描一段字节内容，返回全部命中（空列表 = 干净）。

    二进制内容按 latin-1 解码扫描：凭据形态全是 ASCII，逐字节对应
    不会漏检，也不会因解码失败跳过扫描（fail-closed）；UTF-16/32、
    零宽、转义等编码视图由判定权威一并给出。不可扫描的垃圾形状
    （int/None/容器）直接判命中，绝不崩、绝不放行。
    """
    views = judged_scan_texts(data)
    if not views:
        return [CredentialHit(pattern="不可扫描内容", detail="offset=0")]
    found: dict = {}
    for view in views:
        for hit in _scan_text(view):
            found.setdefault(hit.pattern, hit)
    return [found[name] for name, _ in _PATTERNS if name in found]


def assert_clean(category: str, relpath: str, data: Any) -> None:
    """单文件断言：命中即抛 :class:`CredentialSentinelError`。"""
    hits = scan_bytes(data)
    if hits:
        raise CredentialSentinelError(category, relpath, hits[0])
