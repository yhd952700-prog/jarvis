"""导出形状判定唯一权威（export-check 20261226）。

便携导出残留面：数据源裸串绝不逐字拆、非 dict 行绝不崩
AttributeError、文件路径 ``../`` 绝不穿越出导出包（ZIP 与落盘
同判）、重复路径绝不静默覆盖计数造假、整数 content 绝不
``bytes(5)`` 造假零字节、``include_files="false"`` 绝不真值读
带上文件、容器 principal 绝不 repr 进 manifest、敏感键
（含 cookie/authorization/session）绝不骑行、NaN 绝不写成
非法 JSON、stamp 穿越绝不逃出目标目录、已存在的导出目录
绝不在失败清理时被删。通用旗标/计数/单行文本委托
upgrade_value/capability_value，不另立副本。
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from src.common.capability_value import days_or_none, single_line_or_none
from src.common.upgrade_value import judged_count, judged_flag

__all__ = [
    "clean_export_value",
    "judged_content",
    "judged_export_accounts",
    "judged_export_count",
    "judged_export_days",
    "judged_export_flag",
    "judged_grant_lists",
    "judged_id_set",
    "judged_example_row",
    "judged_heldout_every",
    "judged_export_reason",
    "judged_export_rows_lenient",
    "judged_files_pair",
    "judged_include_files",
    "judged_export_path_or_none",
    "judged_mapping",
    "judged_payloads",
    "judged_principal",
    "judged_relpath",
    "judged_rows",
    "judged_stamp",
    "text_or_empty",
]

_SENSITIVE = {
    "token", "approval_id", "password", "passwd", "secret", "api_key",
    "apikey", "x_api_key", "authorization", "credential", "credentials",
    "private_key", "access_token", "refresh_token", "cookie", "cookies",
    "session", "session_id", "bearer",
}
_STAMP_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def _sensitive_key(key: Any) -> bool:
    return (
        isinstance(key, str)
        and key.strip().lower().replace("-", "_") in _SENSITIVE
    )


def clean_export_value(value: Any, depth: int = 0) -> Any:
    """JSON 安全清洗：敏感键剥离、tuple 归 list、非有限数与
    非标量读 None、非文本键丢弃；绝不 repr 骑行。"""
    if depth > 8:
        return None
    if isinstance(value, dict):
        return {
            k: clean_export_value(v, depth + 1)
            for k, v in value.items()
            if isinstance(k, str) and not _sensitive_key(k)
        }
    if isinstance(value, (list, tuple)):
        return [clean_export_value(v, depth + 1) for v in value[:10000]]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def judged_rows(
    value: Any, what: str, *, clean: bool = True
) -> List[Dict[str, Any]]:
    """数据源行表：None 读空，list/tuple 且每行 dict 才收；
    裸串/容器/非 dict 行判 ValueError（fail-closed）。
    clean=False 时只判形状不清洗（Bot 配置由 strip_secret_fields
    剥离并计数，预清洗会让剥离计数失真）。"""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"导出数据源形状无效：{what}")
    rows: List[Dict[str, Any]] = []
    for row in value:
        if not isinstance(row, dict):
            raise ValueError(f"导出数据源形状无效：{what}")
        rows.append(clean_export_value(row) if clean else dict(row))
    return rows


def judged_mapping(value: Any, what: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"导出数据源形状无效：{what}")
    return clean_export_value(value)


def judged_files_pair(value: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("导出数据源形状无效：files")
    entries, manifest = value
    rows = judged_rows(entries, "files", clean=False)
    cleaned_rows = []
    for row in rows:
        cleaned = clean_export_value(row)
        if "content" in row:
            # content 是 bytes 原文件，JSON 清洗会读 None 丢内容；
            # 形状由 judged_content 在入包时判定。
            cleaned["content"] = row["content"]
        cleaned_rows.append(cleaned)
    return cleaned_rows, judged_mapping(manifest, "files manifest")


def judged_principal(value: Any) -> str:
    """principal 只认有界单行文本，容器/垃圾读空绝不 repr。"""
    return single_line_or_none(value) or ""


def judged_include_files(value: Any) -> bool:
    return judged_flag(value)


def judged_export_count(value: Any) -> int:
    count = judged_count(value)
    return 0 if count is None else count


def text_or_empty(value: Any) -> str:
    return value if isinstance(value, str) else ""


def judged_relpath(value: Any) -> str:
    """导出包内相对路径：拒绝绝对路径、盘符、``..``/``.`` 段、
    空段与控制字符，绝不穿越出包。"""
    if not isinstance(value, str):
        raise ValueError("导出路径形状无效")
    rel = value.replace("\\", "/").strip()
    if (
        not rel
        or rel.startswith("/")
        or _DRIVE_RE.match(rel)
        or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in rel)
    ):
        raise ValueError("导出路径形状无效")
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("导出路径形状无效")
    return "/".join(parts)


def judged_content(value: Any) -> bytes:
    """文件内容只认 bytes/bytearray/memoryview/str；整数等
    垃圾判 ValueError，绝不 bytes(n) 造假零字节。"""
    if value is None:
        return b""
    if isinstance(value, str):
        return value.encode("utf-8")
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    raise ValueError("导出文件内容形状无效")


def judged_payloads(value: Any) -> Dict[str, bytes]:
    """组装产物：dict 且路径逐件判定、内容逐件判定、
    归一后重复路径判 ValueError 不静默覆盖。"""
    if not isinstance(value, dict):
        raise ValueError("导出产物形状无效")
    out: Dict[str, bytes] = {}
    for path, data in value.items():
        rel = judged_relpath(path)
        if rel in out:
            raise ValueError("导出产物路径重复")
        out[rel] = judged_content(data)
    return out


def judged_export_accounts(
    accounts: Any, subtree: Any
) -> Tuple[List[str], List[str]]:
    """组织导出范围：裸串是一个账号绝不逐字拆、重复去重、
    容器账号绝不 repr 成身份；请求含垃圾条目判 ValueError
    绝不静默扩大到子树全部。子树垃圾条目丢弃。"""
    raw_subtree = [subtree] if isinstance(subtree, str) else subtree
    clean_subtree: List[str] = []
    if isinstance(raw_subtree, (list, tuple)):
        for entry in raw_subtree[:10000]:
            judged = judged_principal(entry)
            if judged and judged not in clean_subtree:
                clean_subtree.append(judged)
    if accounts is None:
        return clean_subtree, list(clean_subtree)
    raw = [accounts] if isinstance(accounts, str) else accounts
    if not isinstance(raw, (list, tuple)):
        raise ValueError("导出账号范围形状无效")
    if not raw:
        return clean_subtree, list(clean_subtree)
    targets: List[str] = []
    for entry in raw[:10000]:
        judged = judged_principal(entry)
        if not judged:
            raise ValueError("导出账号范围形状无效")
        if judged not in targets:
            targets.append(judged)
    return clean_subtree, targets


def judged_export_reason(value: Any) -> str:
    """导出理由：只认文本，控制字符折成空格单行有界，
    容器绝不 repr 进 README/manifest/审计。"""
    if not isinstance(value, str):
        return ""
    cleaned = "".join(
        ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " "
        for ch in value
    )
    return " ".join(cleaned.split())[:500]


def judged_export_rows_lenient(value: Any) -> List[Dict[str, Any]]:
    """存量行表宽容读：只留 dict 行并清洗，垃圾行跳过
    绝不拖垮整账号有效行；裸串/容器读空绝不逐字拆。"""
    if not isinstance(value, (list, tuple)):
        return []
    return [
        clean_export_value(row)
        for row in value[:10000] if isinstance(row, dict)
    ]


def judged_stamp(value: Any) -> Optional[str]:
    """落盘 stamp：None 由调用方生成；文本只认安全字符且
    不含 ``..``，绝不穿越目标目录。"""
    if value is None:
        return None
    if not isinstance(value, str) or not _STAMP_RE.match(value) or ".." in value:
        raise ValueError("导出 stamp 形状无效")
    return value


def judged_export_flag(value: Any) -> bool:
    """门/确认/成员判定只认真 True；"false"/1/容器一律 False。"""
    return judged_flag(value)


def judged_export_days(value: Any) -> Optional[int]:
    """授权天数：None 读无期限，真 int 1..3650 才收，余判错。"""
    if value is None:
        return None
    days = days_or_none(value)
    if days is None:
        raise ValueError("导出授权天数形状无效")
    return days


def judged_grant_lists(value: Any) -> Dict[str, List[Dict[str, Any]]]:
    """授权列表读面：非 dict 读空双表，行宽容清洗敏感键剥离。"""
    if not isinstance(value, dict):
        return {"granted": [], "received": []}
    return {
        "granted": judged_export_rows_lenient(value.get("granted")),
        "received": judged_export_rows_lenient(value.get("received")),
    }


def judged_id_set(value: Any, what: str) -> Optional[set]:
    """导出范围 id 集：None 读不限；裸串是一个 id 绝不逐字拆
    （exclude 裸串拆字曾让考试集泄漏进训练集、owners 裸串
    拆字跨账号导出）；list/tuple/set 只认真文本 id，含垃圾
    条目判 ValueError 绝不静默扩大/缩小范围。"""
    if value is None:
        return None
    raw = [value] if isinstance(value, str) else value
    if not isinstance(raw, (list, tuple, set, frozenset)):
        raise ValueError(f"导出范围形状无效：{what}")
    out = set()
    for entry in list(raw)[:10000]:
        judged = judged_principal(entry)
        if not judged:
            raise ValueError(f"导出范围形状无效：{what}")
        out.add(judged)
    return out


def judged_example_row(row: Any) -> Optional[Dict[str, Any]]:
    """蒸馏范例行：dict 且 id/类别/问/答/分级全真文本才收；
    容器字段绝不 repr 骑行进训练集，垃圾行读 None 跳过
    不拖垮整批导出。"""
    if not isinstance(row, dict):
        return None
    example_id = judged_principal(row.get("example_id"))
    category = judged_principal(row.get("category"))
    question = text_or_empty(row.get("question"))
    answer = text_or_empty(row.get("answer"))
    classification = judged_principal(row.get("classification"))
    if not (example_id and category and question and answer
            and classification):
        return None
    return {"example_id": example_id, "category": category,
            "question": question, "answer": answer,
            "classification": classification}


def judged_heldout_every(value: Any) -> int:
    """留出切分步长：只认真 int，钳 [2, 100000]；垃圾
    （"false"/NaN/bool/容器）读默认 5 绝不崩切分。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 5
    return min(100000, max(2, value))


def judged_export_path_or_none(value: Any) -> Optional[str]:
    """导出落盘路径：有界单行 str/PathLike 才收，容器/垃圾
    读 None 绝不 str() repr 成文件名（secret 骑行路径）。
    判定委托 mascot_value.persist_path_or_none，不另立副本。"""
    from src.common.mascot_value import persist_path_or_none

    return persist_path_or_none(value)
