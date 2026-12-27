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
「哪一类数据的哪个文件、命中了哪种凭据形态」，**绝不回显命中原文**。

扫描口径刻意偏严（fail-closed）：宁可让机主把误报的那条数据改掉再
导出，也不让真凭据漏出去。模式只认高特异性形态（厂商 Key 前缀、
PEM 私钥块、JWT、DPAPI 密文标记、带引号的凭据赋值），普通叙述文本
不会命中。
"""
from __future__ import annotations

import re
from typing import Any, List, NamedTuple

from src.common.capability_value import single_line_or_none
from src.common.portable_value import judged_scan_bytes


class CredentialHit(NamedTuple):
    """一次命中：只记形态与位置，不记原文。"""

    pattern: str
    detail: str


class CredentialSentinelError(RuntimeError):
    """导出内容检出凭据材料，导出已中止（fail-closed）。"""

    def __init__(self, category: str, relpath: str, hit: CredentialHit) -> None:
        # category/relpath 只认有界单行文本，容器绝不 repr 进错误信息。
        self.category = single_line_or_none(category) or "未知类别"
        self.relpath = single_line_or_none(relpath) or "未知文件"
        self.hit = hit if isinstance(hit, CredentialHit) else CredentialHit(
            pattern="不可扫描内容", detail="offset=0")
        category, relpath, hit = self.category, self.relpath, self.hit
        super().__init__(
            "导出已中止：在「{category}」类数据的文件 {relpath} 中检出了"
            "疑似凭据材料（{pattern}）。凭据永远不能进入导出包；"
            "请先到对应数据里删除或改写这段内容，再重新导出。".format(
                category=category, relpath=relpath, pattern=hit.pattern
            )
        )


#: 高特异性凭据形态。新增形态时只许加「几乎不可能是普通文本」的模式。
_PATTERNS: List[tuple] = [
    (
        "PEM 私钥块",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
    (
        "OpenAI 风格 API Key（sk-…）",
        re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}"),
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
        re.compile(
            r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"
        ),
    ),
    (
        "本机 DPAPI 密文",
        re.compile(r"JARVIS-DPAPI-1:"),
    ),
    (
        "加密 Key 字段（api_key_enc）",
        re.compile(r"\"api_key_enc\"\s*:\s*\"[^\"]{8,}\""),
    ),
    (
        "凭据赋值（key/secret/password/token = \"…\"）",
        re.compile(
            r"(?i)\b(?:api[_-]?key|client[_-]?secret|access[_-]?token|"
            r"refresh[_-]?token|password|passwd|secret[_-]?key)\b"
            r"\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']"
        ),
    ),
]


def scan_bytes(data: Any) -> List[CredentialHit]:
    """扫描一段字节内容，返回全部命中（空列表 = 干净）。

    二进制内容按 latin-1 解码扫描：凭据形态全是 ASCII，逐字节对应
    不会漏检，也不会因解码失败跳过扫描（fail-closed）。不可扫描
    的垃圾形状（int/None/容器）直接判命中，绝不崩、绝不放行。
    """
    judged = judged_scan_bytes(data)
    if judged is None:
        return [CredentialHit(pattern="不可扫描内容", detail="offset=0")]
    text = judged.decode("latin-1")
    hits: List[CredentialHit] = []
    for name, pattern in _PATTERNS:
        match = pattern.search(text)
        if match is not None:
            hits.append(CredentialHit(pattern=name, detail=f"offset={match.start()}"))
    return hits


def assert_clean(category: str, relpath: str, data: Any) -> None:
    """单文件断言：命中即抛 :class:`CredentialSentinelError`。"""
    hits = scan_bytes(data)
    if hits:
        raise CredentialSentinelError(category, relpath, hits[0])
