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

from src.common.policy_value import EMPTY_DOT_SEGMENTS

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
    "judged_workflow_export",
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


_SENSITIVE_NORM = {
    item.replace("_", "") for item in _SENSITIVE
} | {
    "authtoken", "bearertoken", "clientsecret", "accesstoken",
    "refreshtoken", "sessionid", "xapikey", "privatekey",
}
_SENSITIVE_SUFFIXES = (
    "apikey", "privatekey", "clientsecret", "accesstoken",
    "refreshtoken", "authtoken", "bearertoken", "password",
    "passwd", "secret", "credential", "credentials",
)


def _sensitive_key(key: Any) -> bool:
    if type(key) is not str:
        return True
    norm = re.sub(r"[^a-z0-9]", "", key.strip().lower())
    return norm in _SENSITIVE_NORM or norm.endswith(_SENSITIVE_SUFFIXES)


def _clean_text(value: str) -> Optional[str]:
    from src.common.redaction import contains_secret

    text = value[:100000]
    text = "".join(
        "\ufffd" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in text
    )
    # 分块扫描：整段长 token 进 contains_secret 是二次方正则，
    # 1000 字窗 + 128 重叠既封顶耗时又不漏跨窗 secret。
    if len(text) >= 8:
        step = 872
        for start in range(0, len(text), step):
            if contains_secret(text[start:start + 1000]):
                return None
            if start + 1000 >= len(text):
                break
    return text


def clean_export_value(value: Any, depth: int = 0) -> Any:
    """JSON 安全清洗：敏感键（含 auth_token/client_secret/
    privateKey 拼写）与 secret 形值剥离、tuple 归 list、非有限
    数与非标量读 None、非文本键丢弃；exact 类型判定，evil
    子类钩子不跑；键/文本封顶、代理字符替换，绝不 repr 骑行
    或写出不可编码 JSON。"""
    if depth > 8:
        return None
    if type(value) is dict:
        out: Dict[str, Any] = {}
        for key, item in list(dict.items(value))[:1000]:
            if type(key) is not str or len(key) > 256 \
                    or _sensitive_key(key):
                continue
            cleaned_key = _clean_text(key)
            if cleaned_key is None:
                continue
            if cleaned_key == "sha256" and type(item) is str \
                    and re.fullmatch(r"[0-9a-f]{64}", item):
                # A manifest digest is not a secret, but some hex
                # digests trip the secret scanner, which nulled
                # entry hashes in the returned manifest while
                # manifest.json kept them (ci32-backup). Only the
                # exact digest shape under its own key is exempt;
                # a sha256 key carrying anything else still goes
                # through the scanner below.
                out[cleaned_key] = item
                continue
            out[cleaned_key] = clean_export_value(item, depth + 1)
        return out
    if type(value) in (list, tuple):
        return [
            clean_export_value(item, depth + 1)
            for item in value[:10000]
        ]
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        return _clean_text(value)
    if type(value) in (int, bool) or value is None:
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
    if type(value) not in (list, tuple) or len(value) > 10000:
        raise ValueError(f"导出数据源形状无效：{what}")
    rows: List[Dict[str, Any]] = []
    for row in value:
        if type(row) is not dict:
            raise ValueError(f"导出数据源形状无效：{what}")
        rows.append(clean_export_value(row) if clean is not False else dict(row))
    return rows


def judged_mapping(value: Any, what: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if type(value) is not dict:
        raise ValueError(f"导出数据源形状无效：{what}")
    return clean_export_value(value)


def judged_files_pair(value: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if type(value) not in (list, tuple) or len(value) != 2:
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
    return _clean_text(value) or "" if type(value) is str else ""


def judged_relpath(value: Any) -> str:
    """导出包内相对路径：拒绝绝对路径、盘符、``..``/``.`` 段、
    空段与控制字符，绝不穿越出包。"""
    if type(value) is not str:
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
    if any(part in EMPTY_DOT_SEGMENTS for part in parts):
        raise ValueError("导出路径形状无效")
    return "/".join(parts)


def judged_content(value: Any) -> bytes:
    """文件内容只认 bytes/bytearray/memoryview/str；整数等
    垃圾判 ValueError，绝不 bytes(n) 造假零字节。"""
    if value is None:
        return b""
    if type(value) is str:
        try:
            return value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("导出文件内容形状无效") from None
    if type(value) in (bytes, bytearray, memoryview):
        return bytes(value)
    raise ValueError("导出文件内容形状无效")


def judged_payloads(value: Any) -> Dict[str, bytes]:
    """组装产物：dict 且路径逐件判定、内容逐件判定、
    归一后重复路径判 ValueError 不静默覆盖。"""
    if type(value) is not dict or len(value) > 10000:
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
    raw_subtree = [subtree] if type(subtree) is str else subtree
    clean_subtree: List[str] = []
    if type(raw_subtree) in (list, tuple):
        for entry in raw_subtree[:10000]:
            judged = judged_principal(entry)
            if judged and judged not in clean_subtree:
                clean_subtree.append(judged)
    if accounts is None:
        return clean_subtree, list(clean_subtree)
    raw = [accounts] if type(accounts) is str else accounts
    if type(raw) not in (list, tuple):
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
    if type(value) is not str:
        return ""
    cleaned = "".join(
        ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " "
        for ch in value
    )
    return " ".join(cleaned.split())[:500]


def judged_export_rows_lenient(value: Any) -> List[Dict[str, Any]]:
    """存量行表宽容读：只留 dict 行并清洗，垃圾行跳过
    绝不拖垮整账号有效行；裸串/容器读空绝不逐字拆。"""
    if type(value) not in (list, tuple):
        return []
    return [
        clean_export_value(row)
        for row in value[:10000] if type(row) is dict
    ]


def judged_stamp(value: Any) -> Optional[str]:
    """落盘 stamp：None 由调用方生成；文本只认安全字符且
    不含 ``..``，绝不穿越目标目录。"""
    if value is None:
        return None
    if type(value) is not str or not _STAMP_RE.match(value) or ".." in value:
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
    if type(value) is not dict:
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
    raw = [value] if type(value) is str else value
    if type(raw) not in (list, tuple, set, frozenset):
        raise ValueError(f"导出范围形状无效：{what}")
    # training-check-c: the raw cap let 10000 duplicate/junk
    # entries hide the true heldout id behind them, leaking the
    # exam set into the export. Scan bounded, collect distinct;
    # an oversize scope fails closed, never truncates silently.
    if len(raw) > 100000:
        raise ValueError(f"导出范围形状无效：{what}")
    out = set()
    for entry in list(raw):
        judged = judged_principal(entry)
        if not judged:
            raise ValueError(f"导出范围形状无效：{what}")
        out.add(judged)
        if len(out) > 100000:
            raise ValueError(f"导出范围形状无效：{what}")
    return out


def judged_example_row(row: Any) -> Optional[Dict[str, Any]]:
    """蒸馏范例行：dict 且 id/类别/问/答/分级全真文本才收；
    容器字段绝不 repr 骑行进训练集，垃圾行读 None 跳过
    不拖垮整批导出。"""
    if type(row) is not dict:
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
    from src.common.policy_value import clamped_int
    return clamped_int(value, 5, 2, 100000)


def judged_export_path_or_none(value: Any) -> Optional[str]:
    """导出落盘路径：有界单行 str/PathLike 才收，容器/垃圾
    读 None 绝不 str() repr 成文件名（secret 骑行路径）。
    判定委托 mascot_value.persist_path_or_none，不另立副本。"""
    from src.common.mascot_value import persist_path_or_none

    return persist_path_or_none(value)


def judged_workflow_export(
    value: Any,
) -> Tuple[Dict[str, Any], int]:
    """工作流定义导出判定：非 dict 存量读空定义不崩；owner/
    created_by/space_id 绑定不随导出走；节点 config 里的
    敏感键与 secret 形值经 clean_export_value 剥离；schema
    只认真 int 有界，垃圾读 1。"""
    if type(value) is not dict:
        return {}, 1
    definition = clean_export_value(value)
    if type(definition) is not dict:
        return {}, 1
    for key in ("owner_account_id", "created_by", "space_id"):
        definition.pop(key, None)
    schema = definition.get("schema_version")
    if type(schema) is not int or not 1 <= schema <= 1000:
        schema = 1
        definition["schema_version"] = 1
    return definition, schema
