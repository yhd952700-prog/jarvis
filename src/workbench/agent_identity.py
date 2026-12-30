"""不可变 Agent ID 解析（身份统一收敛）。

权威口径（JARVIS-2.0-ARCHITECTURE 核心不可变 ID）：名称与显示文字
不得作数据库关联主键；reportsTo = Parent Agent ID。本模块是各写入/
读取路径共用的解析器，把「旧引用」（员工名、旧 reportsTo 值
「贾维斯」）兼容解析成不可变 Agent ID，规则确定性、绝不猜：

1. ``jarvis`` / ``贾维斯`` / ``Jarvis``（大小写不敏感）→ ``jarvis``；
2. 与某个 Bot id 完全相等 → 该 id（id 优先于同名员工）；
3. 规范化同名且**唯一** → 该 Bot id；
4. 同名多个（重名员工）→ 歧义，返回 ``ambiguous=True`` 且 id 为
   None，调用方必须拒绝或 fail-closed，绝不挑一个（防重名串话）；
5. 无匹配 → None。

纯函数：调用方传入 Bot 记录（dict 或对象，含 id/name），本模块不
读库、不写库。存量回填（任务台账 / org / 技能绑定 / employee JSON）
的备份与回滚工具也在本模块，统一「先整文件备份、再改、回滚整文件
恢复」口径。
"""

from __future__ import annotations

import os
import re
import shutil
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.common.identity_value import (
    identity_rows_or_empty,
    identity_text_or_empty,
)

JARVIS_ID = "jarvis"

#: 旧 reportsTo / 旧引用里指贾维斯本人的别名（规范化后比较）。
_JARVIS_ALIASES = {"jarvis", "贾维斯"}


def normalize_name(value: Any) -> str:
    """名字规范化：去首尾空白、内部空白折叠、casefold。

    非字符串（容器/bool/int）读空，绝不 str() 化成 repr 名字
    去匹配真人（identity-check-b）。
    """
    return " ".join(identity_text_or_empty(value).split()).casefold()


def is_jarvis_ref(value: Any) -> bool:
    return normalize_name(value) in _JARVIS_ALIASES


@dataclass(frozen=True)
class AgentResolution:
    """一次解析结果。``agent_id`` 为 None 时看 ``ambiguous`` 区分
    「重名歧义」与「无此人」；``matched_by`` 记录命中规则。"""

    agent_id: Optional[str]
    matched_by: str = ""  # "jarvis" | "id" | "unique_name" | ""
    ambiguous: bool = False
    candidate_ids: Tuple[str, ...] = field(default_factory=tuple)


def _field_text(record: Any, *keys: str) -> str:
    """First valid identity text among candidate fields, else ""."""
    for key in keys:
        # Exact dict only: an evil dict subclass get() hook
        # crashed resolution and threw its secret (identity-e).
        if type(record) is dict:
            raw = dict.get(record, key)
        elif isinstance(record, dict):
            raw = None
        else:
            try:
                raw = getattr(record, key, None)
            except Exception:
                raw = None
        judged = identity_text_or_empty(raw)
        if judged:
            return judged
    return ""


def _bot_id(bot: Any) -> str:
    return _field_text(bot, "id", "bot_id")


def _bot_name(bot: Any) -> str:
    return _field_text(bot, "name")


def resolve_agent_ref(ref: Any, bots: Iterable[Any]) -> AgentResolution:
    """把旧引用（id / 唯一名 / 贾维斯别名）解析为不可变 Agent ID。"""
    text = identity_text_or_empty(ref)
    if not text:
        return AgentResolution(None)
    if is_jarvis_ref(text):
        return AgentResolution(JARVIS_ID, matched_by="jarvis")
    rows = [bot for bot in identity_rows_or_empty(bots) if _bot_id(bot)]
    for bot in rows:
        if _bot_id(bot) == text:
            return AgentResolution(text, matched_by="id")
    wanted = normalize_name(text)
    # Same id repeated is one candidate, not name ambiguity.
    candidates = tuple(dict.fromkeys(
        _bot_id(bot) for bot in rows
        if wanted and normalize_name(_bot_name(bot)) == wanted
    ))
    if len(candidates) == 1:
        return AgentResolution(candidates[0], matched_by="unique_name")
    if len(candidates) > 1:
        return AgentResolution(None, ambiguous=True, candidate_ids=candidates)
    return AgentResolution(None)


def resolve_employee_ref(
    ref: Any,
    employees: Iterable[Any],
) -> AgentResolution:
    """旧 employee JSON 体系内解析：employee_id 优先、唯一名兼容。

    ``employees`` 为 dict（含 name/employee_id）或对象。返回的
    agent_id 是 employee_id（稳定 id）；老记录 employee_id 为空时
    唯一名命中也返回 None（没有不可变 id 可给，调用方走回填），
    但 matched_by 标 ``unique_name_no_id`` 以便区分无此人。
    """
    text = identity_text_or_empty(ref)
    if not text:
        return AgentResolution(None)
    if is_jarvis_ref(text):
        return AgentResolution(JARVIS_ID, matched_by="jarvis")
    rows: List[Tuple[str, str]] = []
    for record in identity_rows_or_empty(employees):
        name = _field_text(record, "name")
        emp_id = _field_text(record, "employee_id", "id")
        if name or emp_id:
            rows.append((name, emp_id))
    for _name, emp_id in rows:
        if emp_id and emp_id == text:
            return AgentResolution(emp_id, matched_by="id")
    wanted = normalize_name(text)
    candidates = list(dict.fromkeys(
        (n, i) for n, i in rows
        if wanted and normalize_name(n) == wanted))
    if len(candidates) == 1:
        emp_id = candidates[0][1]
        if emp_id:
            return AgentResolution(emp_id, matched_by="unique_name")
        return AgentResolution(None, matched_by="unique_name_no_id")
    if len(candidates) > 1:
        return AgentResolution(
            None,
            ambiguous=True,
            candidate_ids=tuple(i for _n, i in candidates if i),
        )
    return AgentResolution(None)


def canonical_agent_id(
    ref: Any,
    *,
    bots: Iterable[Any] = (),
    employees: Iterable[Any] = (),
) -> AgentResolution:
    """跨三套身份的统一解析：workbench Bot id 为权威，其次 employee
    稳定 id；任一层重名歧义即整体歧义（不跨层猜）。"""
    bot_result = resolve_agent_ref(ref, bots)
    if bot_result.agent_id or bot_result.ambiguous:
        return bot_result
    return resolve_employee_ref(ref, employees)


# --------------------------------------------------------------------------- #
# 存量回填的备份 / 回滚（整文件口径）
# --------------------------------------------------------------------------- #


def backup_file(path: str, *, tag: str = "identity-backfill") -> Optional[str]:
    """回填前整文件备份；源文件不存在返回 None（无存量可备）。

    备份名 ``<path>.bak-<tag>-<epoch>``，同秒冲突自动加序号，绝不
    覆盖已有备份。SQLite 文件调用方须先 checkpoint/关闭连接再备，
    保证备份是完整一致的整库。
    """
    if not path or not os.path.exists(path):
        return None
    stamp = int(time.time())
    candidate = f"{path}.bak-{tag}-{stamp}"
    seq = 1
    while os.path.exists(candidate):
        seq += 1
        candidate = f"{path}.bak-{tag}-{stamp}-{seq}"
    shutil.copy2(path, candidate)
    return candidate


def rollback_file(path: str, backup_path: str) -> None:
    """把备份整文件恢复回原路径（回填回滚）。备份保留不删。"""
    if not backup_path or not os.path.exists(backup_path):
        raise FileNotFoundError(f"回滚备份不存在：{backup_path}")
    # 唯一权威原子写：随机临时名+fsync+目录fsync+Windows共享冲突
    # 重试+孤儿清理；旧手写固定名临时文件会被预埋符号链接跟随
    # 写穿目标，且无 fsync。备份保留不删，既有文件权限保留。
    from src.common.atomic_write import atomic_write_bytes

    with open(backup_path, "rb") as fh:
        atomic_write_bytes(path, fh.read())


#: 回填备份保留策略（n-retention）：整文件备份是回填回滚凭据，
#: 默认保留 90 天（远超回填验证窗）、每 (源文件, tag) 组最多
#: 5 份；最新一份永不删，7 天内新备份永不删（刚回填的回滚
#: 窗，份数超限也不动）。env 覆盖见 identity_startup
#: （JARVIS_BACKFILL_BACKUP_RETENTION*，下限 7 天/1 份）。
# Hughes 裁定（2026-12-17 05:52 PST「1跟2按建议定掉」）：90 天/
# 5 份定版确认，数值不变；env 仍可调，改默认值须再经 Hughes。
DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS = 90.0
DEFAULT_BACKFILL_BACKUP_MAX_COUNT = 5
MIN_BACKFILL_BACKUP_AGE_DAYS = 7.0

_BACKUP_NAME_RE = re.compile(
    r"^(?P<source>.+)\.bak-(?P<tag>.+)-(?P<epoch>\d+)"
    r"(?:-(?P<seq>\d+))?$")


def prune_backfill_backups(
        source_paths: Iterable[str],
        *,
        retention_days: float = DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS,
        max_count: int = DEFAULT_BACKFILL_BACKUP_MAX_COUNT,
        now: Optional[float] = None,
        dry_run: bool = False) -> Dict[str, Any]:
    """清理过期回填备份，只认本程序命名、绝不碰用户文件。

    候选严格限定：与给定源文件同目录、名
    ``<源名>.bak-<tag>-<epoch>[-seq]`` 且 tag 含 ``backfill``
    的普通文件（symlink/目录跳过）。年龄以文件名 epoch 为准
    ——backup_file 用 copy2，mtime 是源文件时间不是备份时刻。
    每 (源, tag) 组按 (epoch, seq) 排序：最新一份永不删；
    其余年龄 > retention_days（reason=age）或排名超出
    max_count 份（reason=count）才删，且年龄 <= 7 天宽限内
    一律不删。双实例并发：unlink 竞态下 FileNotFound 视为
    已被对方删，不双计、不报错。dry_run 只报数不删。
    """
    # Garbage params fall back to the Hughes-ruled defaults,
    # never crash and never widen deletion (identity-check-b).
    def _finite(value: Any) -> Optional[float]:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        number = float(value)
        return number if number == number and abs(number) != float("inf") else None

    judged_now = _finite(now)
    now = time.time() if judged_now is None else judged_now
    judged_retention = _finite(retention_days)
    retention_days = (
        DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS
        if judged_retention is None else max(0.0, judged_retention))
    judged_count = _finite(max_count)
    max_count = (
        DEFAULT_BACKFILL_BACKUP_MAX_COUNT
        if judged_count is None else max(1, int(judged_count)))
    dry_run = dry_run is True
    groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    scanned = 0
    for source in identity_rows_or_empty(source_paths):
        if not isinstance(source, str) or not source:
            continue
        directory = os.path.dirname(os.path.abspath(source))
        base = os.path.basename(source)
        try:
            names = os.listdir(directory)
        except OSError:
            continue
        for name in names:
            match = _BACKUP_NAME_RE.match(name)
            if not match or match.group("source") != base:
                continue
            if "backfill" not in match.group("tag"):
                continue
            path = os.path.join(directory, name)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            scanned += 1
            groups.setdefault((source, match.group("tag")), []).append({
                "path": path, "name": name, "source": source,
                "tag": match.group("tag"),
                "epoch": int(match.group("epoch")),
                "seq": int(match.group("seq") or 1),
            })
    purged: List[Dict[str, Any]] = []
    errors: List[str] = []
    for entries in groups.values():
        entries.sort(key=lambda e: (e["epoch"], e["seq"]),
                     reverse=True)
        for rank, entry in enumerate(entries):
            if rank == 0:
                continue  # 最新一份永不删
            age_days = (now - entry["epoch"]) / 86400.0
            if age_days <= MIN_BACKFILL_BACKUP_AGE_DAYS:
                continue  # 回滚宽限窗内永不删
            if age_days > retention_days:
                reason = "age"
            elif rank >= max_count:
                reason = "count"
            else:
                continue
            if not dry_run:
                try:
                    os.unlink(entry["path"])
                except FileNotFoundError:
                    continue  # 双实例竞态：对方已删，不双计
                except OSError as exc:
                    errors.append(
                        f"{entry['name']}: {type(exc).__name__}")
                    continue
            purged.append({
                "path": entry["path"], "name": entry["name"],
                "source": entry["source"], "tag": entry["tag"],
                "age_days": round(age_days, 3), "reason": reason})
    return {"scanned": scanned, "purged": purged,
            "kept": scanned - len(purged), "errors": errors,
            "dry_run": dry_run,
            "retention_days": retention_days,
            "max_count": max_count}


__all__ = [
    "JARVIS_ID",
    "AgentResolution",
    "normalize_name",
    "is_jarvis_ref",
    "resolve_agent_ref",
    "resolve_employee_ref",
    "canonical_agent_id",
    "backup_file",
    "rollback_file",
    "prune_backfill_backups",
]
