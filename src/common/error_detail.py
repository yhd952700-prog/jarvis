"""异常文案出站唯一权威（CodeQL stack-trace 试点，2026-12-26）。

业务异常 message 只在整串匹配安全模式时透传：无换行、无路径分隔符
序列、无 Traceback/File 标记、长度封顶；否则按 code 查常量兜底文案。
异常原文（堆栈/路径/SQL）永不进 HTTP detail。
"""
from __future__ import annotations

import re

_SAFE_MESSAGE_RE = re.compile(
    r"^[\u4e00-\u9fffA-Za-z0-9，。；：、（）《》「」·\-_% ]{1,200}$"
)

_FALLBACK_BY_CODE = {
    "not_found": "文档不存在或无权访问",
    "invalid_request": "请求参数不正确",
    "conflict": "操作冲突，请刷新后重试",
    "storage_full": "磁盘空间不足",
    "storage_unavailable": "存储暂时不可用",
    "file_not_stored": "文件未能保存",
    "unsupported_file_type": "不支持的文件类型",
    "extraction_failed": "文件内容提取失败",
    "low_quality_extraction": "文件内容提取质量不足",
    "knowledge_error": "知识库操作失败",
}


def safe_error_message(exc: BaseException, code: str = "") -> str:
    """返回可出站的异常文案；不安全原文一律换常量兜底。"""
    message = str(exc)
    if _SAFE_MESSAGE_RE.fullmatch(message):
        return message
    return _FALLBACK_BY_CODE.get(code, "服务内部错误")
