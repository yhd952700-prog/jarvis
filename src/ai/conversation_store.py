"""会话历史持久化 — 跨进程重启恢复对话上下文。

为什么需要它：memory kernel 是进程内内存态（重启即失），audit kernel 虽 SQLite
落盘但 details 里只存元数据（chars_in/chars_out）不存对话文本。因此"贾维斯重启后
还记得上一段对话"这件事此前不成立。

本模块提供一个最小、诚实的会话存储：把「谁(principal)在第几轮(turn)说了什么
(role/content)」落盘，让 ``JarvisAssistant`` 重启后能恢复多轮上下文。

设计对齐 audit kernel 的 ``AuditStore``：SQLite + WAL + 全局单例 + D 盘默认路径，
不另起一套存储约定。principal 即隔离维度，天然支持后续多用户/session 隔离。
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.common.sqlite_connection import connect_sqlite
from ..common.atomic_write import describe_storage_failure, is_database_busy
from ..common.data_paths import resolve_store_path
from ..common.env_compat import platform_data_dir
from ..common.fulltext_search import (
    FullTextUnavailable,
    ScopedFullTextIndex,
    fingerprint_of,
)
from ..common.search_tokens import expand_run as _expand_token_run
from ..common.search_tokens import segment_text as _segment_text
from ..common.search_tokens import token_runs as _token_runs
from ..common.pagination import clamp_limit, clamp_offset
from ..common.search_value import (
    known_principals_clean, search_identity_or_none, search_limit,
    search_offset, search_query_or_none)
from ..common.chat_value import (
    chat_attachments_or_none, chat_client_request_id_or_none,
    chat_content_or_none, chat_keep_or_none, chat_label_or_none,
    chat_limit_or_none, chat_principal_or_none, chat_role_or_none,
    chat_snippet_width, chat_status_or_none, chat_turn_or_none,
    shared_include_unassigned, shared_owner_or_none,
    shared_bot_name_or_none, shared_participants_or_empty,
    shared_thread_id_or_none, shared_visible_principals,
    stored_attachments, stored_content,
    stored_epoch, stored_flag, stored_shared_active_bot,
    stored_shared_message, stored_shared_owner, stored_shared_title,
    stored_label, stored_role, stored_seq, stored_status,
    stored_summary, stored_turn)
from ..common.principal_names import (
    HUMAN_ID_PREFIX, normalize_principal, principal_or_none)
from ..common.session_value import (
    chat_session_id_or_none, session_epoch_or_none,
    session_id_or_none, session_label_or_none,
    session_token_set_clean)
from ..common.sqlite_no_mmap import apply_no_mmap
from .observability import observe
from .audit import audited
from .context_budget import SUMMARY_MAX_CHARS, deterministic_summary
from ..integrations.hermes.session_lifecycle import (
    auto_title_allowed,
    clean_activity_label,
    clean_end_reason,
    next_title_in_lineage,
    validate_auto_title_source,
    validate_title_source,
)

logger = logging.getLogger(__name__)


class ConversationStoreError(RuntimeError):
    """会话历史读写失败（磁盘满 / 只读 / 权限 / 被占用）的中文可行动错误。

    不继承 ``sqlite3.Error``：调用方（对话入口）只需捕获这一个类型，就能把
    "历史没保存"翻译成 503 中文提示，而不是把英文 ``sqlite3.OperationalError``
    直接抛给用户。
    """


class ChatSessionSpaceMismatch(ConversationStoreError):
    """Session already bound to another Space; cross-Space lifecycle
    operations fail closed (gateway maps this to a neutral 404)."""


class ChatSessionEnded(ConversationStoreError):
    """Lifecycle operation on an ended session (terminal state)."""


# 默认落在项目根目录，而不是写死某一台机器的绝对路径：保留"数据不入库内"
# 的约定，同时保证在任何机器上 checkout 后都能直接运行（写死路径会在 CI 的
# 工作区里造出名为 "D:" 的目录，upload-artifact 因路径含冒号而失败）。
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

# 断电级持久化：见 memory/store.py 的说明。会话追加同样低频，默认 FULL，
# 保证已经返回成功的轮次在断电后仍可恢复；可用环境变量降级。
_SYNC_LEVELS = {"OFF", "NORMAL", "FULL", "EXTRA"}
_CONVERSATION_SYNCHRONOUS = (
    os.environ.get("JARVIS_CONVERSATION_SYNCHRONOUS") or "FULL"
).strip().upper()
if _CONVERSATION_SYNCHRONOUS not in _SYNC_LEVELS:
    _CONVERSATION_SYNCHRONOUS = "FULL"
_LEGACY_DB_PATH = os.path.join(_PROJECT_ROOT, "conversation_store.db")

# 并发写入：读-改-写冲突是「数据库正忙」的瞬时状态，必须显式等待而不是
# 依赖 sqlite3 connect 的隐式 5s；再叠加有界重试覆盖备份/导入等长写者。
_CONVERSATION_BUSY_TIMEOUT_MS = int(
    os.environ.get("JARVIS_CONVERSATION_BUSY_TIMEOUT_MS") or "15000"
)
_CONVERSATION_LOCK_RETRY_ATTEMPTS = 3
_CONVERSATION_LOCK_RETRY_BASE_SECONDS = 1.5


def _default_db_path() -> str:
    """会话库落盘路径：``CONVERSATION_DB_PATH`` > ``JARVIS_DATA_DIR`` > 用户数据目录。

    P0-8：仓库根不再是默认落盘位置。未显式设置时落到平台用户数据目录
    （``platform_data_dir()/conversation_store.db``，与身份密钥、其余
    存储同一套口径）；仓库根旧库由 ``_adopt_legacy_db`` 一次性领养。

    必须按调用时求值：测试/隔离脚本常常在模块导入之后才设置环境变量，若在
    导入期算成常量，再设 ``JARVIS_DATA_DIR`` 也回不到数据目录。
    """
    return resolve_store_path(
        "conversation_store.db",
        platform_data_dir() / "conversation_store.db",
        env_var="CONVERSATION_DB_PATH",
    )


def _adopt_legacy_db(new_path: str) -> None:
    """仓库根旧库一次性领养（P0-8 迁移保留原有数据）。

    只有新位置无库、仓库根有旧库时才复制（copy2，保留时间戳）；新位置
    已有库时不碰，旧文件留作备份不删除。复制失败只记日志、不阻断启动
    （新库空建，旧数据仍在原处可手工取回）。
    """
    if os.path.exists(new_path):
        return
    legacy = _LEGACY_DB_PATH
    if os.path.abspath(new_path) == os.path.abspath(legacy):
        return
    if not os.path.isfile(legacy):
        return
    try:
        os.makedirs(os.path.dirname(os.path.abspath(new_path)), exist_ok=True)
        shutil.copy2(legacy, new_path)
        logger.info(
            "conversation store migrated from legacy repo-root DB: %s -> %s",
            legacy,
            new_path,
        )
    except OSError:
        logger.warning(
            "conversation store legacy adoption failed; starting fresh at %s",
            new_path,
            exc_info=True,
        )


DEFAULT_DB_PATH = _default_db_path()

# ─── 全文搜索（FTS5）────────────────────────────────────────────
#
# 为什么不是逐行 LIKE：50 万行时全表 LIKE 实测 613ms，且随行数线性增长。
# 为什么不是 trigram：实测 trigram 对 2 字中文（"合同"）召回为 0（它要求查询
# 至少 3 个字符），而 2 字关键词是中文最常用的检索单位。
#
# 采用 **CJK 双字（bigram）+ 拉丁词** 的索引文本，FTS5 用 unicode61 分词：
# * 中文 run "签合同预算" → token "签合 合同 同预 预算"，查询 "合同" 是一个
#   精确 token，"预算客户" 变成相邻 bigram 短语，可命中任意长度的中文子串；
# * 拉丁词原样保留（"budget" 仍是一个 token，符合英文检索直觉）；
# * 单字中文（"钱"）在 bigram 索引里没有对应 token，明确回退逐行扫描并提示
#   "搜索变慢"，而不是静默返回空结果。
# * 索引表用 ``content=''`` + ``contentless_delete=1``：只存倒排表不存原文，
#   50k 行实测索引 22MB（存原文的版本是 36MB+），且支持按 rowid 删除。
# 分词唯一权威：src/common/search_tokens.py（regex Unicode 脚本判定，
# 全球扩展第二十三批分片 A 删手写 _CJK_CHAR_RE/_FTS_TOKEN_RE）。

#: 建索引按块推进：单次请求/单次后台循环最多处理这么多行，
#: 让首次搜索能明确汇报进度而不是"卡住不动"。
SEARCH_INDEX_CHUNK = 20000
#: 搜索降级（FTS5 不可用 / 单字查询）时的固定提示，界面必须原样展示。
SCAN_DEGRADED_NOTICE = (
    "当前环境不支持全文索引，搜索改为逐行扫描，数据量大时会明显变慢。"
)
SHORT_QUERY_NOTICE = "单字查询用不了索引，改为逐行扫描，会明显变慢。"


def _fts_index_text(text: str) -> str:
    """把原文转成 FTS5 索引文本（无空格脚本双字 + 其余原词，小写化）。

    分词依赖缺失时降级为原文小写（索引仍可重建），绝不崩写面。
    """
    try:
        return _segment_text(text or "")
    except Exception:  # noqa: BLE001 - tokenizer unavailable: degrade
        return (text or "").lower()


def _fts_query(text: str) -> Optional[str]:
    """把用户查询转成 FTS5 MATCH 表达式；``None`` 表示必须走逐行扫描。"""
    try:
        return _fts_query_terms(text)
    except Exception:  # noqa: BLE001 - tokenizer unavailable: scan
        return None


def _fts_query_terms(text: str) -> Optional[str]:
    terms: List[str] = []
    for token in (text or "").split():
        pieces: List[str] = []
        for run in _token_runs(token):
            if run.bigram and len(run.text) == 1:
                # bigram 索引里没有单字 token，硬查只会得到空结果。
                return None
            pieces.extend(_expand_token_run(run))
        if pieces:
            terms.append('"' + " ".join(pieces) + '"')
    return " AND ".join(terms) if terms else None


def _scan_match(text: str) -> Tuple[str, str]:
    """逐行扫描谓词 + 参数，与旧 ``instr(lower(content), lower(?))``
    逐行等价（database-bf299929edce 单字降级 p95 余量）。

    SQLite ``lower()`` 只折 ASCII A-Z。查询不含 ASCII 字母时，
    折叠既造不出也毁不掉查询串（单字 CJK 即此形），可省掉
    500k 行逐行 ``lower(content)`` 分配；含 ASCII 字母时参数
    预先只折 ASCII（Python ``str.lower`` 是 Unicode 折叠，
    会把 Ä 折成 ä，与 SQLite 口径不等价，绝不能用），
    正文侧仍走 ``lower()``。等价性由
    tests/test_session_search_scan_p95_hardening_guard.py 对
    真实 SQLite 逐例钉住（含 blob/数字型存量行）。
    """
    if not any("a" <= ch <= "z" or "A" <= ch <= "Z" for ch in text):
        return "instr(t.content, ?) > 0", text
    folded = "".join(
        chr(ord(ch) + 32) if "A" <= ch <= "Z" else ch for ch in text)
    return "instr(lower(t.content), ?) > 0", folded


def _query_terms(text: str) -> List[str]:
    """摘要用的查询词（保留中文、英文、数字，忽略其它标点）。

    分词依赖缺失时降级为空格切分，摘要不崩。
    """
    try:
        return [run.text for run in _token_runs(text or "")]
    except Exception:  # noqa: BLE001 - tokenizer unavailable: degrade
        return [t for t in (text or "").split() if t]


def _snippet(content: str, query: str, width: int = 60) -> str:
    """从正文里截一段带上下文的摘要；找不到时就给开头一段。"""
    raw = stored_content(content)
    width = chat_snippet_width(width)
    lowered = raw.lower()
    hit = -1
    hit_len = 0
    for term in _query_terms(query):
        index = lowered.find(term.lower())
        if index >= 0 and (hit < 0 or index < hit):
            hit, hit_len = index, len(term)
    if hit < 0:
        head = raw[: width * 2].replace("\n", " ")
        return head + ("…" if len(raw) > width * 2 else "")
    start = max(0, hit - width)
    end = min(len(raw), hit + hit_len + width)
    fragment = raw[start:end].replace("\n", " ")
    return ("…" if start > 0 else "") + fragment + ("…" if end < len(raw) else "")


def _session_id_from_key(principal_id: str, principal: Optional[str]) -> str:
    """把持久化键还原成会话名（新键 jarvis-{principal}-{session}，旧键 jarvis-{session}）。"""
    raw = str(principal_id or "")
    canonical = normalize_principal(principal)
    if canonical:
        for spelling in (canonical, f"{HUMAN_ID_PREFIX}{canonical}"):
            prefix = f"jarvis-{spelling}-"
            if raw.startswith(prefix):
                return raw[len(prefix):]
    if raw.startswith("jarvis-"):
        return raw[len("jarvis-"):]
    return raw


def _bare_session_from_key(
    principal_id: str, owner_principal: str = ""
) -> str:
    """持久化键 → 裸 session_id（chat_sessions 的 agent 解析用）。

    新键 ``jarvis-{owner}-{session}`` 在 owner 已知时精确剥前缀；
    旧键 ``jarvis-{session}`` 剥 ``jarvis-``；其余原样返回。
    """
    raw = str(principal_id or "")
    owner = normalize_principal(owner_principal)
    if owner:
        for spelling in (owner, f"{HUMAN_ID_PREFIX}{owner}"):
            prefix = f"jarvis-{spelling}-"
            if raw.startswith(prefix):
                return raw[len(prefix):]
    if raw.startswith("jarvis-"):
        return raw[len("jarvis-"):]
    return raw


def agent_id_from_session_key(
    session_key: str, owner_principal: str = ""
) -> str:
    """会话键 → agent_id：``workbench-{bot_id}`` 会话归该 Bot，
    其余（default / 普通会话）归贾维斯本人 ``jarvis``。

    接受裸 session_id（``workbench-bot-1``）与持久化键
    （``jarvis-{owner}-workbench-bot-1`` / 旧键
    ``jarvis-workbench-bot-1``）；owner 未知时按 ``-workbench-``
    段定位（回填老标题行时 owner 可能缺失）。
    """
    bare = _bare_session_from_key(session_key, owner_principal)
    if bare.startswith("workbench-"):
        bot_id = bare[len("workbench-"):].strip()
        return bot_id or "jarvis"
    marker = "-workbench-"
    if marker in bare:
        bot_id = bare.split(marker, 1)[1].strip()
        if bot_id:
            return bot_id
    return "jarvis"


_CHAT_SESSION_COLS = (
    "session_id, agent_id, owner_principal, title, archived, space_id,"
    " created_at, updated_at, title_source, lifecycle_status, end_reason,"
    " ended_at, activity_label, activity_at, parent_session_id, source"
)


def _judged_lifecycle(value: Any) -> str:
    # Stored variants ("ENDED", "ended ") previously read as
    # not-ended, resurrecting terminal sessions on touch;
    # garbage reads active, never a fabricated ended state.
    if type(value) is str and value.strip().lower() == "ended":
        return "ended"
    return "active"


def _chat_session_dict(row: Sequence[Any]) -> Dict[str, Any]:
    # Stored-row cleaning (chat check 2026-12-27): container/blob
    # fields never repr-ride, garbage epochs read 0, archived
    # "false" never reads True.
    session_id, agent_id, owner, title, archived = row[:5]
    space_id, created, updated = row[5], row[6], row[7]
    extra = list(row[8:16]) + [None] * max(0, 16 - len(row))
    (title_source, lifecycle, end_reason, ended_at, activity_label,
     activity_at, parent_session_id, source) = extra[:8]
    clean_session = stored_label(session_id, 512)
    clean_owner = normalize_principal(owner)
    return {
        "session_id": clean_session,
        "bare_session_id": _bare_session_from_key(
            clean_session, clean_owner
        ),
        "agent_id": session_id_or_none(agent_id) or "jarvis",
        "owner_principal": clean_owner,
        "title": stored_label(title, 4096),
        "archived": stored_flag(archived),
        "space_id": session_id_or_none(space_id),
        "created_at": stored_epoch(created),
        "updated_at": stored_epoch(updated),
        # Hermes lifecycle model (core fusion batch3 D): title provenance,
        # terminal ended state, bounded activity label, lineage parent.
        "title_source": session_id_or_none(title_source, 64),
        "lifecycle_status": _judged_lifecycle(lifecycle),
        "end_reason": stored_label(end_reason, 512),
        "ended_at": stored_epoch(ended_at),
        "activity_label": stored_label(activity_label, 512),
        "activity_at": stored_epoch(activity_at),
        "parent_session_id": chat_session_id_or_none(
            parent_session_id) or "",
        "source": session_id_or_none(source, 64) or "",
    }


def _attachments_json(
    attachments: Optional[Sequence[Dict[str, Any]]],
) -> str:
    """附件列表 → 库内 JSON 文本；判定不过抛错，绝不 str() 化/骑行。"""
    judged = chat_attachments_or_none(attachments)
    if judged is None:
        raise ConversationStoreError("聊天附件不合规，未保存。")
    return json.dumps(judged, ensure_ascii=False)


def _judged_attachments(attachments):
    judged = chat_attachments_or_none(attachments)
    if judged is None:
        raise ConversationStoreError("聊天附件不合规，未保存。")
    return judged


def _parse_attachments(raw: Any) -> List[Dict[str, Any]]:
    """库内附件 JSON → 清洗列表；坏行/密钥键不回吐，不阻断读取。"""
    return stored_attachments(raw)


def _judged_message(principal_id, turn, role, content, status):
    """Chat-check write judgement; refuse, never str()-ify."""
    principal = chat_principal_or_none(principal_id)
    judged_turn = chat_turn_or_none(turn)
    judged_role = chat_role_or_none(role)
    judged_content = chat_content_or_none(content)
    judged_status = chat_status_or_none(status)
    if (principal is None or judged_turn is None or judged_role is None
            or judged_content is None or judged_status is None):
        raise ConversationStoreError(
            "聊天消息不合规（角色/轮次/正文/状态），未保存。")
    return principal, judged_turn, judged_role, judged_content, judged_status


def _turn_row(turn, role, content, created_at, status, attachments):
    return {
        "turn": stored_turn(turn),
        "role": stored_role(role),
        "content": stored_content(content),
        "created_at": stored_epoch(created_at),
        "status": stored_status(status),
        "attachments": _parse_attachments(attachments),
    }


class ConversationStore:
    """持久化多轮对话历史（按 principal 隔离）。

    每条记录一行（自增 ``seq`` 保证插入顺序即恢复顺序），同一条消息只追加
    不改写，历史不可变、可完整重放。
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        explicit = db_path is not None
        self._db_path = db_path or _default_db_path()
        self._lock = threading.RLock()
        # Tantivy ensure single-flight (database-be18809b773f):
        # cold rebuild/incremental sync serialises here, not on
        # the store lock, so a minutes-long rebuild snapshot
        # never blocks session list/append (first screen).
        self._tantivy_ensure_lock = threading.Lock()
        self._tantivy_warm_thread: Optional[threading.Thread] = None
        self._conn: Optional[sqlite3.Connection] = None
        # FTS5 能力探测结果：不可用时搜索降级为逐行扫描，并在响应里注明。
        self._fts_available = False
        self._fts_mode = "unavailable"
        self._fts_error = ""
        self.space_migration_backup = ""
        self.space_backfill_count = 0
        # P0-8：默认路径首次建库时领养仓库根旧库（显式传路径的不动）。
        if not explicit:
            _adopt_legacy_db(self._db_path)
        self._init_db()

    @property
    def db_path(self) -> str:
        """实际落盘的库路径（账号备份按此路径取一致快照）。"""
        return self._db_path

    # ------------------------------------------------------------------ #
    # ChatSession 持久化实体（UI/UX 2.0 补充决议）
    # ------------------------------------------------------------------ #

    def _backup_before_chat_sessions(self) -> None:
        """老库首次加 chat_sessions 表前留整库备份（只备一次）。

        条件：库里已有历史表且有行、chat_sessions 还不存在、备份
        文件还不存在。备份失败只记日志不阻断启动——加表回填本身
        是只加不删，备份是双保险不是前置门。
        """
        assert self._conn is not None
        try:
            tables = {
                row[0]
                for row in self._conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            if "chat_sessions" in tables:
                return
            has_history = False
            for table in ("conversation_turns", "conversation_session_titles"):
                if table in tables:
                    row = self._conn.execute(
                        f"SELECT 1 FROM {table} LIMIT 1"
                    ).fetchone()
                    if row is not None:
                        has_history = True
                        break
            if not has_history:
                return
            backup_path = f"{self._db_path}.pre-chat-sessions.bak"
            if os.path.exists(backup_path):
                return
            dest = connect_sqlite(str(backup_path), timeout=5.0)
            try:
                self._conn.backup(dest)
            finally:
                dest.close()
            logger.info(
                "conversation store backed up before chat_sessions: %s",
                backup_path,
            )
        except (sqlite3.Error, OSError):
            logger.warning(
                "conversation store pre-chat-sessions backup failed",
                exc_info=True,
            )

    def _backfill_chat_sessions(self) -> int:
        """从消息表 + 标题表回填 chat_sessions，返回新插入行数。

        幂等：``INSERT OR IGNORE``，已登记会话（可能已归档/改名）
        不覆盖；历史行只读不删。owner 取消息行 owner_principal
        （多值时取非空最大值仅作确定性选择，正常同会话同 owner）；
        agent_id 由会话键解析（workbench-{bot_id} → bot_id，
        其余 jarvis）；created/updated 取消息时间范围，纯标题行
        取标题 updated_at。
        """
        assert self._conn is not None
        with self._lock:
            # Missing-only (database-93f7294584b1): construction
            # runs this on every restart, and the old shape paid
            # a GROUP BY over all 500k turns even when every
            # entity already existed -- that scan landed on the
            # first list request (cold list_warmup 2291.2ms run
            # 53298313188, steady p95 105.4ms). Distinct keys via
            # recursive skip-scan (one index seek per session,
            # same as list_session_ids), anti-join against the
            # existing entities, aggregates only for the missing
            # keys. Row semantics unchanged: MAX(owner),
            # MIN/MAX(created_at), title-table fallback times.
            existing = {
                row[0] for row in self._conn.execute(
                    "SELECT session_id FROM chat_sessions")
                if type(row[0]) is str
            }
            keys = [
                row[0] for row in self._conn.execute(
                    "WITH RECURSIVE ids(x) AS ("
                    " SELECT MIN(principal_id)"
                    " FROM conversation_turns"
                    " UNION ALL"
                    " SELECT (SELECT MIN(principal_id)"
                    " FROM conversation_turns"
                    " WHERE principal_id > x)"
                    " FROM ids WHERE x IS NOT NULL)"
                    " SELECT x FROM ids WHERE x IS NOT NULL")
                if type(row[0]) is str and row[0]
            ]
            keys.extend(
                row[0] for row in self._conn.execute(
                    "SELECT principal_id"
                    " FROM conversation_session_titles")
                if type(row[0]) is str and row[0]
            )
            missing = sorted(set(keys) - existing)
            if not missing:
                return 0
            aggregates: Dict[str, Tuple[Any, Any, Any]] = {}
            titles: Dict[str, Tuple[Any, Any]] = {}
            for start in range(0, len(missing), 400):
                chunk = missing[start:start + 400]
                marks = ",".join("?" for _ in chunk)
                for pid, owner, first_at, last_at in \
                        self._conn.execute(
                            "SELECT principal_id,"
                            " MAX(owner_principal),"
                            " MIN(created_at), MAX(created_at)"
                            " FROM conversation_turns"
                            f" WHERE principal_id IN ({marks})"
                            " GROUP BY principal_id", chunk):
                    aggregates[pid] = (owner, first_at, last_at)
                for pid, title, updated_at in self._conn.execute(
                        "SELECT principal_id, title, updated_at"
                        " FROM conversation_session_titles"
                        f" WHERE principal_id IN ({marks})", chunk):
                    titles[pid] = (title, updated_at)
            now = time.time()
            rows = []
            for principal_id in missing:
                owner, first_at, last_at = aggregates.get(
                    principal_id, (None, None, None))
                title, title_updated = titles.get(
                    principal_id, (None, None))
                rows.append((
                    principal_id,
                    owner or "",
                    title or "",
                    first_at if first_at is not None else (
                        title_updated
                        if title_updated is not None else now),
                    last_at if last_at is not None else (
                        title_updated
                        if title_updated is not None else now),
                ))
            # One executemany, not one execute per missing
            # session (database-8f41da3e0bf1): a library whose
            # entities are all missing (restored/seeded turns
            # without chat_sessions) backfills 1000 rows inside
            # store construction on the cold chat step
            # (chat_step 1847.3ms run 53303764871); per-row
            # execute paid Python/SQLite call overhead per
            # session for identical INSERT OR IGNORE semantics.
            params = []
            for principal_id, owner, title, created, updated in rows:
                key = str(principal_id or "")
                if not key:
                    continue
                owner_text = normalize_principal(owner)
                params.append((
                    key,
                    agent_id_from_session_key(key, owner_text),
                    owner_text,
                    str(title or ""),
                    float(created or 0),
                    float(updated or 0),
                    # Legacy titles table held manual renames only.
                    "user" if str(title or "").strip() else "",
                ))
            before = self._conn.total_changes
            self._conn.executemany(
                "INSERT OR IGNORE INTO chat_sessions "
                "(session_id, agent_id, owner_principal, title,"
                " archived, created_at, updated_at, title_source) "
                "VALUES (?, ?, ?, ?, 0, ?, ?, ?)",
                params,
            )
            inserted = self._conn.total_changes - before
            self._conn.commit()
            return inserted

    def backfill_chat_session_space_ids(self) -> int:
        """存量会话 space_id 回填：agent_id 员工 -> 其 Space，只填
        NULL（幂等）；jarvis/未绑定留 NULL。返回本次回填行数。"""
        # Cold chat-step margin (database-8f41da3e0bf1): this
        # runs inside every store construction, and importing
        # company_space.store (1615 lines + deps) to discover
        # an empty/irrelevant mapping taxed the cold step even
        # when every NULL-space session belongs to jarvis
        # itself (which stays NULL by the contract above).
        # Only a non-jarvis agent row can ever be filled, so
        # skip the import when none exists.
        assert self._conn is not None
        with self._lock:
            _fillable = self._conn.execute(
                "SELECT 1 FROM chat_sessions"
                " WHERE space_id IS NULL"
                " AND agent_id NOT IN ('', 'jarvis') LIMIT 1"
            ).fetchone()
        if _fillable is None:
            return 0
        try:
            from src.company_space import bot_space_map_if_exists
            mapping = bot_space_map_if_exists()
        except Exception:
            mapping = {}
        if not mapping:
            return 0
        filled = 0
        with self._lock:
            for bot_id, space_id in mapping.items():
                cur = self._conn.execute(
                    "UPDATE chat_sessions SET space_id=? "
                    "WHERE space_id IS NULL AND agent_id=?",
                    (space_id, bot_id),
                )
                filled += int(cur.rowcount or 0)
            self._conn.commit()
        self.space_backfill_count = getattr(self, "space_backfill_count", 0) + filled
        return filled

    def _canonicalize_owner_columns(self) -> None:
        """存量影子 owner 归一 (principal sweep3): human:alice/空白拼写
        的 owner 列值改规范主体, 会话键本身不动 (影子键仍可达).
        幂等, 按 distinct 值批量更新; 失败只记日志不阻断启动."""
        assert self._conn is not None
        try:
            with self._lock:
                changed = False
                for table, column in (
                    ("conversation_turns", "owner_principal"),
                    ("chat_sessions", "owner_principal"),
                    ("shared_threads", "owner"),
                ):
                    # Thread check b: bounded distinct; garbage
                    # overlong/non-text owners are read-judged, not
                    # rewritten here. Skip-scan (database-
                    # 93f7294584b1): plain DISTINCT walked all
                    # 500k owner-index entries on every store
                    # construction; recursive MIN-seek returns
                    # the identical bounded set in one index seek
                    # per distinct owner.
                    values = [r[0] for r in self._conn.execute(
                        "WITH RECURSIVE ids(x) AS ("
                        f" SELECT MIN({column}) FROM {table}"
                        f" WHERE typeof({column}) = 'text'"
                        f" AND {column} != ''"
                        f" AND length({column}) <= 512"
                        " UNION ALL"
                        f" SELECT (SELECT MIN({column}) FROM {table}"
                        f" WHERE {column} > x"
                        f" AND typeof({column}) = 'text'"
                        f" AND {column} != ''"
                        f" AND length({column}) <= 512)"
                        " FROM ids WHERE x IS NOT NULL)"
                        " SELECT x FROM ids WHERE x IS NOT NULL"
                        " LIMIT 10000")]
                    for value in values:
                        canonical = shared_owner_or_none(value)
                        if canonical and canonical != value:
                            self._conn.execute(
                                f"UPDATE {table} SET {column} = ?"
                                f" WHERE {column} = ?",
                                (canonical, value))
                            changed = True
                if changed:
                    self._conn.commit()
        except sqlite3.Error:
            logger.warning(
                "conversation owner canonicalize failed", exc_info=True)

    def backfill_chat_sessions(self) -> int:
        """公开回填口（幂等）：返回本次新补的会话行数。"""
        return self._backfill_chat_sessions()

    @staticmethod
    def _chat_session_key(session_id: str, owner_principal: str = "") -> str:
        """裸 session_id / 持久化键 → chat_sessions.session_id（PK）。

        已是 ``jarvis-`` 开头的持久化键原样用；裸 id 有 owner 时
        拼新键 ``jarvis-{owner}-{session}``，无 owner 拼旧键
        ``jarvis-{session}``，与消息表 principal_id 口径一致。
        """
        raw = str(session_id or "").strip()
        if raw.startswith("jarvis-"):
            return raw
        owner = normalize_principal(owner_principal)
        return f"jarvis-{owner}-{raw}" if owner else f"jarvis-{raw}"

    def _upsert_chat_session_conn(
        self,
        session_id: str,
        owner_principal: str = "",
        agent_id: Optional[str] = None,
        title: Optional[str] = None,
        space_id: Optional[str] = None,
        source: str = "",
        parent_session_id: str = "",
        title_source: str = "",
        skip_noop: bool = False,
    ) -> str:
        """登记/刷新一行 chat_sessions（调用方持锁、负责 commit）。

        已存在时：created_at 与 archived 不动（登记不取消归档）；
        owner 只在原值为空时补；agent_id 显式给或解析出 Bot 时
        更新、解析为 jarvis 时不冲掉已登记的 Bot；title 显式给
        （含空串）才改。返回 PK。
        """
        assert self._conn is not None
        # Session identity/shape judgement delegates to
        # session_value (session-check-b续): a list session id
        # previously registered the repr key "jarvis-['s1']",
        # blank ids "jarvis-", list agent/space/title reprs.
        raw_session = chat_session_id_or_none(session_id)
        if raw_session is None:
            raise ConversationStoreError("invalid chat session id")
        if owner_principal is None or owner_principal == "":
            owner = ""
        else:
            owner = principal_or_none(owner_principal) or ""
            if not owner:
                raise ConversationStoreError("invalid session owner")
        key = self._chat_session_key(raw_session, owner)
        if agent_id is None or agent_id == "":
            resolved_agent = agent_id_from_session_key(key, owner)
            if session_id_or_none(resolved_agent) is None:
                resolved_agent = "jarvis"
        else:
            resolved_agent = session_id_or_none(agent_id) or ""
            if not resolved_agent:
                raise ConversationStoreError("invalid session agent")
        if title is not None and \
                session_label_or_none(title, 500) is None:
            raise ConversationStoreError("invalid session title")
        clean_title = None if title is None else \
            session_label_or_none(title, 500)
        if source is None or source == "":
            clean_source = ""
        else:
            clean_source = session_id_or_none(source, 64) or ""
            if not clean_source:
                raise ConversationStoreError("invalid session source")
        if title_source is None or title_source == "":
            clean_title_source = ""
        else:
            clean_title_source = \
                session_id_or_none(title_source, 64) or ""
            if not clean_title_source:
                raise ConversationStoreError(
                    "invalid session title source")
        if parent_session_id is None or parent_session_id == "":
            clean_parent = ""
        else:
            clean_parent = \
                chat_session_id_or_none(parent_session_id) or ""
            if not clean_parent:
                raise ConversationStoreError(
                    "invalid parent session id")
        # realfix2-B：space_id 按归属员工绑定写入；显式给优先，
        # 解析不到（jarvis 本人/未绑定）留 NULL，不进任何 Space。
        if space_id is None or space_id == "":
            explicit_space = None
        else:
            explicit_space = session_id_or_none(space_id)
            if explicit_space is None:
                raise ConversationStoreError("invalid session space")
        # Space binding is write-once: an explicit Space that differs
        # from the bound Space is a cross-Space operation, fail closed.
        # (Bot-derived space only fills a NULL binding, never rebinds.)
        existing = self._conn.execute(
            "SELECT agent_id, owner_principal, title, space_id,"
            " title_source, source, parent_session_id"
            " FROM chat_sessions WHERE session_id = ?",
            (key,),
        ).fetchone()
        if (existing is not None and existing[3] and explicit_space
                and str(existing[3]) != explicit_space):
            raise ChatSessionSpaceMismatch(
                "chat session is bound to another Space")
        resolved_space = explicit_space
        if (resolved_space is None and resolved_agent != "jarvis"
                and (existing is None or existing[3] is None)):
            # Mount warmup second pass (database-4414b21df1d4,
            # mount_warmup 1167.4ms run 53311418224, highest
            # disclosed cold cost; chat/list double-low must
            # stay): bot-space resolution ran before the
            # existing-row read on every register/append, yet
            # it can only fill a NULL binding -- for the jarvis
            # agent it is None by definition (resolve_bot_space
            # documents jarvis = all spaces, no single space),
            # and for an already-bound row the ON CONFLICT
            # rules keep the bound space. Both cases paid the
            # bot-id judgement chain (~1ms/read locally, x20
            # first mount reads under the store lock) for a
            # value that could not be used. Resolve only when
            # a fill is actually possible; explicit-space and
            # mismatch semantics above are unchanged.
            try:
                from src.company_space import resolve_bot_space
                resolved_space = session_id_or_none(
                    resolve_bot_space(resolved_agent))
            except Exception:
                resolved_space = None
        if existing is not None and skip_noop:
            # Cold mount margin (database-3ad5ed52bcf7,
            # mount_warmup 1717.6ms run 53301511118 vs steady
            # mount p95 1233.7ms): the first history read of
            # each of 20 mount sessions re-registered an entity
            # backfill had already created, paying a dirty-page
            # upsert + FULL commit per session under the store
            # lock for an updated_at bump alone (the gateway
            # memo already makes repeat reads skip it, so the
            # bump was never a read-path guarantee). A
            # re-register that would change no field under the
            # ON CONFLICT rules below is a true no-op: no
            # INSERT, no commit fsync, row returned as-is.
            # Append paths keep skip_noop=False, so message
            # writes still bump updated_at exactly as before;
            # any fill (owner/source/parent/space), explicit
            # title/title_source, or non-jarvis agent change
            # still writes, and the Space-mismatch refusal
            # above still fires first.
            (ex_agent, ex_owner, ex_title, ex_space,
             ex_title_source, ex_source, ex_parent) = existing
            would_change = (
                (resolved_agent != "jarvis"
                 and resolved_agent != ex_agent)
                or (ex_owner == "" and owner != "")
                or (clean_title is not None
                    and (clean_title or "") != ex_title)
                or (clean_title is not None
                    and clean_title_source != ""
                    and clean_title_source != ex_title_source)
                or (ex_space is None and resolved_space is not None)
                or (ex_source == "" and clean_source != "")
                or (ex_parent == "" and clean_parent != ""))
            if not would_change:
                return key
        now = time.time()
        self._conn.execute(
            "INSERT INTO chat_sessions "
            "(session_id, agent_id, owner_principal, title, archived,"
            " space_id, created_at, updated_at, title_source, source,"
            " parent_session_id) VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(session_id) DO UPDATE SET "
            "agent_id = CASE WHEN excluded.agent_id != 'jarvis'"
            " THEN excluded.agent_id ELSE chat_sessions.agent_id END, "
            "owner_principal = CASE"
            " WHEN chat_sessions.owner_principal = ''"
            " THEN excluded.owner_principal"
            " ELSE chat_sessions.owner_principal END, "
            "title = CASE WHEN ? IS NOT NULL THEN excluded.title"
            " ELSE chat_sessions.title END, "
            "title_source = CASE WHEN ? IS NOT NULL AND excluded.title_source != ''"
            " THEN excluded.title_source ELSE chat_sessions.title_source END, "
            "space_id = CASE WHEN chat_sessions.space_id IS NULL"
            " THEN excluded.space_id ELSE chat_sessions.space_id END, "
            "source = CASE WHEN chat_sessions.source = ''"
            " THEN excluded.source ELSE chat_sessions.source END, "
            "parent_session_id = CASE WHEN chat_sessions.parent_session_id = ''"
            " THEN excluded.parent_session_id"
            " ELSE chat_sessions.parent_session_id END, "
            "updated_at = excluded.updated_at",
            (key, resolved_agent, owner, clean_title or "",
             resolved_space, now, now, clean_title_source,
             clean_source, clean_parent, clean_title, clean_title),
        )
        return key

    def register_chat_session(
        self,
        session_id: str,
        owner_principal: str = "",
        agent_id: Optional[str] = None,
        title: Optional[str] = None,
        space_id: Optional[str] = None,
        source: str = "",
        parent_session_id: str = "",
    ) -> Dict[str, Any]:
        """登记一个 ChatSession（发送/历史路径调用，幂等）。

        ``session_id`` 可传裸 id（``workbench-{bot_id}`` /
        ``default``）或持久化键；agent_id 缺省由
        ``workbench-{bot_id}`` 解析、其余为 ``jarvis``。
        """
        with self._lock:
            try:
                key = self._upsert_chat_session_conn(
                    session_id, owner_principal, agent_id, title, space_id,
                    source=source, parent_session_id=parent_session_id,
                    title_source="user" if title else "",
                    # Redundant re-register is a true no-op
                    # (database-3ad5ed52bcf7 cold mount).
                    skip_noop=True,
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc
        row = self.get_chat_session(key)
        assert row is not None
        return row

    def register_chat_session_light(
        self,
        session_id: str,
        owner_principal: str = "",
        agent_id: Optional[str] = None,
        title: Optional[str] = None,
        space_id: Optional[str] = None,
        source: str = "",
        parent_session_id: str = "",
    ) -> None:
        """Narrow register face for callers that discard the row.

        Mount warmup second pass (database-4414b21df1d4): the
        gateway history/send register discards the returned
        row, yet register_chat_session paid a full 16-column
        judged get_chat_session re-read per first mount read
        (x20 concurrent) plus a commit even when the upsert
        was a true no-op. Same upsert, same Space-mismatch
        refusal, same fill semantics -- only the discarded
        re-read and the no-change commit are skipped
        (total_changes delta under the store lock decides).
        """
        with self._lock:
            try:
                before = self._conn.total_changes
                self._upsert_chat_session_conn(
                    session_id, owner_principal, agent_id, title, space_id,
                    source=source, parent_session_id=parent_session_id,
                    title_source="user" if title else "",
                    skip_noop=True,
                )
                if self._conn.total_changes != before:
                    self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc

    def create_session(
        self,
        session_id: str,
        source: str,
        *,
        owner_principal: str = "",
        agent_id: Optional[str] = None,
        space_id: Optional[str] = None,
        parent_session_id: str = "",
        display_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Hermes create_session: idempotent registration with lifecycle
        defaults (active, source, lineage parent, display title as a
        user title). Re-creating never resets title/archived/lifecycle;
        a different explicit Space fails closed."""
        return self.register_chat_session(
            session_id, owner_principal, agent_id=agent_id,
            title=display_name, space_id=space_id, source=source,
            parent_session_id=parent_session_id,
        )

    def _lifecycle_row(
        self, session_id: str, space_id: Optional[str] = None
    ) -> Dict[str, Any]:
        row = self.get_chat_session(session_id)
        if row is None:
            raise ConversationStoreError("chat session not found")
        if space_id is None or space_id == "":
            explicit = None
        else:
            explicit = session_id_or_none(space_id)
            if explicit is None:
                raise ChatSessionSpaceMismatch(
                    "chat session is bound to another Space")
        if explicit and row.get("space_id") != explicit:
            raise ChatSessionSpaceMismatch(
                "chat session is bound to another Space")
        return row

    def touch_session_activity(
        self, session_id: str, ts: Optional[float] = None, *,
        description: Optional[str] = None, provenance: Optional[str] = None,
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Hermes touch_session_activity: bounded label + timestamp.
        Ended sessions are terminal: late activity fails closed."""
        row = self._lifecycle_row(session_id, space_id)
        if row["lifecycle_status"] == "ended":
            raise ChatSessionEnded("chat session has ended")
        label = clean_activity_label(description or provenance or "")
        when = time.time() if ts is None else session_epoch_or_none(ts)
        if when is None:
            raise ConversationStoreError("invalid activity timestamp")
        with self._lock:
            self._conn.execute(
                "UPDATE chat_sessions SET activity_label = ?,"
                " activity_at = ? WHERE session_id = ?",
                (label, when, row["session_id"]),
            )
            self._conn.commit()
        return self.get_chat_session(row["session_id"])

    def touch_session_activity_light(
        self, session_id: str, ts: Optional[float] = None, *,
        description: Optional[str] = None, provenance: Optional[str] = None,
        space_id: Optional[str] = None,
    ) -> bool:
        """Narrow touch face for callers that discard the row.

        Mount warmup second pass (database-4414b21df1d4): the
        gateway first-read touch discards the returned row
        and swallows touch failures, yet touch_session_activity
        paid two full judged get_chat_session reads (lifecycle
        pre-check + post-update re-read) around its one
        UPDATE+commit, x20 first mount reads. This face is
        one guarded UPDATE on the exact persisted key:
        ended sessions and Space mismatches update zero rows
        (the same observable gateway outcome as the swallowed
        refusal), label/timestamp judgement is identical, and
        activity is still persisted synchronously before
        return. A key with no exact row falls back to the
        full face, preserving bare-id/suffix resolution and
        its not-found refusal exactly.
        """
        raw = chat_session_id_or_none(session_id)
        if raw is None:
            raise ConversationStoreError("chat session not found")
        if space_id is None or space_id == "":
            explicit = None
        else:
            explicit = session_id_or_none(space_id)
            if explicit is None:
                raise ChatSessionSpaceMismatch(
                    "chat session is bound to another Space")
        label = clean_activity_label(description or provenance or "")
        when = time.time() if ts is None else session_epoch_or_none(ts)
        if when is None:
            raise ConversationStoreError("invalid activity timestamp")
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE chat_sessions SET activity_label = ?,"
                " activity_at = ? WHERE session_id = ?"
                " AND lifecycle_status != 'ended'"
                " AND (? IS NULL OR space_id = ?)",
                (label, when, raw, explicit, explicit),
            )
            if cursor.rowcount:
                self._conn.commit()
                return True
            self._conn.rollback()
            exists = self._conn.execute(
                "SELECT 1 FROM chat_sessions WHERE session_id = ?",
                (raw,),
            ).fetchone()
        if exists is not None:
            return False
        self.touch_session_activity(
            session_id, ts, description=description,
            provenance=provenance, space_id=space_id)
        return True

    def clear_session_activity_labels(
        self, session_id: str, space_id: Optional[str] = None
    ) -> Dict[str, Any]:
        row = self._lifecycle_row(session_id, space_id)
        with self._lock:
            self._conn.execute(
                "UPDATE chat_sessions SET activity_label = ''"
                " WHERE session_id = ?",
                (row["session_id"],),
            )
            self._conn.commit()
        return self.get_chat_session(row["session_id"])

    def end_session(
        self, session_id: str, end_reason: str,
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Hermes end_session: terminal, idempotent (first end wins)."""
        row = self._lifecycle_row(session_id, space_id)
        if row["lifecycle_status"] == "ended":
            return row
        with self._lock:
            self._conn.execute(
                "UPDATE chat_sessions SET lifecycle_status = 'ended',"
                " end_reason = ?, ended_at = ?, updated_at = ?"
                " WHERE session_id = ? AND lifecycle_status != 'ended'",
                (clean_end_reason(end_reason), time.time(), time.time(),
                 row["session_id"]),
            )
            self._conn.commit()
        return self.get_chat_session(row["session_id"])

    def session_lifecycle_statuses(
        self, session_ids: Sequence[str]
    ) -> Dict[str, str]:
        # A bare string is not a list of ids (it previously
        # split into characters); garbage items clean away.
        if type(session_ids) not in (list, tuple):
            return {}
        ids = [token for token in (
            chat_session_id_or_none(item)
            for item in list(session_ids)[:1000]) if token]
        if not ids:
            return {}
        marks = ",".join("?" for _ in ids)
        with self._lock:
            rows = self._conn.execute(
                "SELECT session_id, lifecycle_status FROM chat_sessions"
                f" WHERE session_id IN ({marks})",
                ids,
            ).fetchall()
        return {r[0]: _judged_lifecycle(r[1]) for r in rows
                if type(r[0]) is str}

    def get_next_title_in_lineage(self, base_title: str) -> str:
        with self._lock:
            rows = self._conn.execute(
                "SELECT title FROM chat_sessions WHERE title != ''"
            ).fetchall()
        return next_title_in_lineage(base_title, [r[0] for r in rows])

    def get_chat_session(
        self, session_id: str, owner_principal: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """读一个 ChatSession；裸 id 按 owner 拼键，owner 未知时
        后缀唯一命中才返回（多账号同名会话不猜）。"""
        raw = chat_session_id_or_none(session_id)
        if raw is None:
            return None
        if owner_principal is None or owner_principal == "":
            owner = ""
        else:
            owner = principal_or_none(owner_principal) or ""
            if not owner:
                return None
        candidates = [raw]
        if owner:
            candidates.append(self._chat_session_key(raw, owner))
        candidates.append(self._chat_session_key(raw))
        with self._lock:
            for candidate in dict.fromkeys(candidates):
                row = self._conn.execute(
                    f"SELECT {_CHAT_SESSION_COLS} FROM chat_sessions"
                    " WHERE session_id = ?",
                    (candidate,),
                ).fetchone()
                if row is not None:
                    return _chat_session_dict(row)
            if not owner and not raw.startswith("jarvis-"):
                rows = self._conn.execute(
                    f"SELECT {_CHAT_SESSION_COLS} FROM chat_sessions"
                ).fetchall()
                suffix = f"-{raw}"
                hits = [r for r in rows if str(r[0]).endswith(suffix)]
                if len(hits) == 1:
                    return _chat_session_dict(hits[0])
        return None

    def list_chat_sessions(
        self,
        owner_principal: Optional[str] = None,
        agent_id: Optional[str] = None,
        include_archived: bool = True,
        space_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """列 ChatSession（updated_at 倒序）；可按 owner/agent/space 真列过滤。"""
        clauses: List[str] = []
        params: List[Any] = []
        if owner_principal is not None:
            owner = principal_or_none(owner_principal)
            if owner is None:
                return []
            clauses.append("owner_principal = ?")
            params.append(owner)
        if agent_id is not None:
            agent = session_id_or_none(agent_id)
            if agent is None:
                return []
            clauses.append("agent_id = ?")
            params.append(agent)
        if space_id is not None:
            space = session_id_or_none(space_id)
            if space is None:
                return []
            clauses.append("space_id = ?")
            params.append(space)
        if include_archived is not True:
            clauses.append("archived = 0")
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT {_CHAT_SESSION_COLS} FROM chat_sessions"
                + where
                + " ORDER BY updated_at DESC, session_id ASC",
                params,
            ).fetchall()
        return [_chat_session_dict(row) for row in rows]

    def set_chat_session_archived(
        self,
        session_id: str,
        archived: bool,
        owner_principal: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """归档/取消归档一个 ChatSession；不存在返回 None。

        只翻 archived 字段，不删消息、不删标题（归档是展示态）。
        """
        existing = self.get_chat_session(session_id, owner_principal)
        if existing is None:
            return None
        # Only a real True/1 archives; "false" previously
        # bool()-read as archive.  Garbage changes nothing.
        if archived is True or archived == 1 and not isinstance(
                archived, bool):
            flag = 1
        elif archived is False or archived == 0 and not isinstance(
                archived, bool):
            flag = 0
        else:
            return existing
        with self._lock:
            try:
                self._conn.execute(
                    "UPDATE chat_sessions SET archived = ?,"
                    " updated_at = ? WHERE session_id = ?",
                    (flag, time.time(), existing["session_id"]),
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc
        return self.get_chat_session(existing["session_id"])

    def delete_chat_sessions_for_owner(
        self, owner_principal: str, *, visible_space_ids=None
    ) -> int:
        """删某 owner 的 ChatSession 实体行，返回删除行数。

        账号擦除用：消息已逐会话清掉后，标题-only/归档空会话的
        实体（带标题，属个人数据）不能残留。只删实体行本身，
        消息/标题走各自既有清理路径。``visible_space_ids`` 给定时
        （backend-five24）Space 绑定行只删清单内 Space 的——被移出
        成员擦除不连带销毁甲 Space 会话实体；None 不限域
        （root/legacy/内部调用口径不变）。
        """
        owner = principal_or_none(owner_principal)
        if owner is None:
            return 0
        clause = "owner_principal = ?"
        params = [owner]
        if visible_space_ids is not None:
            visible = sorted(session_token_set_clean(
                visible_space_ids))
            if visible:
                marks = ",".join("?" for _ in visible)
                clause += (
                    " AND (space_id IS NULL OR space_id = ''"
                    f" OR space_id IN ({marks}))"
                )
                params.extend(visible)
            else:
                clause += " AND (space_id IS NULL OR space_id = '')"
        with self._lock:
            cursor = self._conn.execute(
                f"DELETE FROM chat_sessions WHERE {clause}",
                params,
            )
            self._conn.commit()
            return int(cursor.rowcount or 0)

    def delete_chat_sessions_for_agent(
        self, agent_id: str, owner_principal: Optional[str] = None
    ) -> int:
        """删某 agent（Bot）的 ChatSession 实体行，返回删除行数。

        删 Bot 级联用：无消息的登记实体也要随 Bot 一起走。
        """
        agent = session_id_or_none(agent_id)
        if agent is None:
            return 0
        with self._lock:
            if owner_principal is None:
                cursor = self._conn.execute(
                    "DELETE FROM chat_sessions WHERE agent_id = ?",
                    (agent,),
                )
            else:
                owner = principal_or_none(owner_principal)
                if owner is None:
                    return 0
                cursor = self._conn.execute(
                    "DELETE FROM chat_sessions"
                    " WHERE agent_id = ? AND owner_principal = ?",
                    (agent, owner),
                )
            self._conn.commit()
            return int(cursor.rowcount or 0)

    def _init_db(self) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self._db_path)), exist_ok=True)
            self._conn = connect_sqlite(str(self._db_path), check_same_thread=False, timeout=5.0)
            apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
            self._conn.execute(f"PRAGMA synchronous={_CONVERSATION_SYNCHRONOUS}")
            # 显式等待：不要依赖 sqlite3 connect 的隐式 5s，否则备份/导入等
            # 长写者一多就立刻把 "database is locked" 抛给用户。
            self._conn.execute(
                f"PRAGMA busy_timeout={_CONVERSATION_BUSY_TIMEOUT_MS}"
            )
            # 补充决议「先备份式只加表」：老库首次加 chat_sessions
            # 前先留一份整库备份（已有备份不覆盖），回填只读历史、
            # 只写新表，任何一步出问题都能拿备份对照/回退。
            self._backup_before_chat_sessions()
            # realfix2-B：老库 chat_sessions 加 space_id 前整库备份
            # （只备一次 .pre-space-id.bak；回滚=停服后备份覆盖原 DB）。
            _cs_tables = {r[0] for r in self._conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "chat_sessions" in _cs_tables:
                _cs_cols = {r[1] for r in self._conn.execute(
                    "PRAGMA table_info(chat_sessions)")}
                if "space_id" not in _cs_cols:
                    _bak = f"{self._db_path}.pre-space-id.bak"
                    if not os.path.exists(_bak):
                        _dest = connect_sqlite(str(_bak), timeout=5.0)
                        try:
                            self._conn.backup(_dest)
                        finally:
                            _dest.close()
                    self.space_migration_backup = _bak
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversation_turns (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    principal_id TEXT NOT NULL,
                    turn INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at REAL NOT NULL DEFAULT (strftime('%s', 'now')),
                    client_request_id TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_conv_principal
                    ON conversation_turns(principal_id, turn, seq);
                CREATE TABLE IF NOT EXISTS conversation_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conversation_summaries (
                    principal_id TEXT PRIMARY KEY,
                    summary TEXT NOT NULL DEFAULT '',
                    last_seq INTEGER NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
                );
                CREATE TABLE IF NOT EXISTS conversation_session_titles (
                    principal_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '',
                    updated_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
                );
                -- UI/UX 2.0 补充决议：ChatSession 持久化实体。此前会话
                -- 只有消息行 + 标题行，会话本身（归哪个 agent、归谁、
                -- 是否归档）无处落盘，前端只能从 session_id 猜。
                -- session_id 存既有持久化键（jarvis-{owner}-{session}
                -- / 旧键 jarvis-{session}）：它与 conversation_turns /
                -- conversation_session_titles 的 principal_id 一一对应
                -- 且全局唯一（裸 session_id 如 default 跨账号会撞 PK）。
                -- 只加表 + 回填，绝不删/改历史消息与标题行。
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL DEFAULT 'jarvis',
                    owner_principal TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL DEFAULT '',
                    archived INTEGER NOT NULL DEFAULT 0,
                    space_id TEXT,
                    created_at REAL NOT NULL DEFAULT (strftime('%s', 'now')),
                    updated_at REAL NOT NULL DEFAULT (strftime('%s', 'now')),
                    title_source TEXT NOT NULL DEFAULT '',
                    lifecycle_status TEXT NOT NULL DEFAULT 'active',
                    end_reason TEXT NOT NULL DEFAULT '',
                    ended_at REAL NOT NULL DEFAULT 0,
                    activity_label TEXT NOT NULL DEFAULT '',
                    activity_at REAL NOT NULL DEFAULT 0,
                    parent_session_id TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_chat_sessions_owner
                    ON chat_sessions(owner_principal, updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_chat_sessions_agent
                    ON chat_sessions(agent_id, updated_at DESC);
                -- G5 (A10) 共享话题：一个话题可有多个 Bot 参与者（participants
                -- JSON 数组），active_bot 为当前负责发言的 Bot。消息与交接事件
                -- 同存 shared_thread_messages（kind=message/event），交接是
                -- 历史里可见的一行事件，不是静默改写。单 Bot 会话仍走
                -- conversation_turns，本表不碰它，零回归。
                CREATE TABLE IF NOT EXISTS shared_threads (
                    thread_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '',
                    participants TEXT NOT NULL DEFAULT '[]',
                    active_bot TEXT NOT NULL DEFAULT '',
                    owner TEXT NOT NULL DEFAULT '__unassigned__',
                    created_at REAL NOT NULL DEFAULT (strftime('%s', 'now')),
                    updated_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
                );
                CREATE TABLE IF NOT EXISTS shared_thread_messages (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    thread_id TEXT NOT NULL,
                    bot_name TEXT NOT NULL DEFAULT '',
                    role TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'message',
                    content TEXT NOT NULL,
                    created_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))
                );
                CREATE INDEX IF NOT EXISTS idx_shared_thread_msgs
                    ON shared_thread_messages(thread_id, seq);
                """
            )
            # MEM-007：租户边界必须是精确归属列，而不是 principal_id 的前缀包含
            # （``prefix`` 会命中 ``prefix-child``）。老库补列 + 回填由
            # ``_backfill_owner_principals`` 在首次搜索时完成。
            columns = {
                row[1]
                for row in self._conn.execute(
                    "PRAGMA table_info(conversation_turns)"
                ).fetchall()
            }
            if "owner_principal" not in columns:
                self._conn.execute(
                    "ALTER TABLE conversation_turns "
                    "ADD COLUMN owner_principal TEXT NOT NULL DEFAULT ''"
                )
            # P0-2 乐观保存：assistant 行的状态（completed/truncated/
            # interrupted/error）与 user 行的附件（JSON 列表）。老库补列，
            # 与 owner_principal 同 pattern。
            if "status" not in columns:
                self._conn.execute(
                    "ALTER TABLE conversation_turns "
                    "ADD COLUMN status TEXT NOT NULL DEFAULT 'completed'"
                )
            if "attachments" not in columns:
                self._conn.execute(
                    "ALTER TABLE conversation_turns "
                    "ADD COLUMN attachments TEXT NOT NULL DEFAULT '[]'"
                )
            # Wave 3 P1(b)：即时保存的幂等键（客户端请求 id）。老库补列，
            # 与 status/attachments 同 pattern。
            if "client_request_id" not in columns:
                self._conn.execute(
                    "ALTER TABLE conversation_turns "
                    "ADD COLUMN client_request_id TEXT NOT NULL DEFAULT ''"
                )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_conv_owner "
                "ON conversation_turns(owner_principal, turn, seq)"
            )
            # Mount p95 second pass (database-530a717b55e5, run
            # 53287164377 mount p95 1916.4/2000ms): every history
            # page query is principal equality + ORDER BY seq, but
            # idx_conv_principal is (principal_id, turn, seq), so
            # SQLite sorted the session's whole row set in a temp
            # B-tree per read, under the store lock that serialises
            # concurrent mount reads (500k-row local: page select
            # 1.07ms -> 0.52ms, first-row 0.077 -> 0.016ms). The
            # (principal_id, seq) index serves the ordered page
            # directly; turn-keyed faces keep idx_conv_principal.
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_conv_principal_seq "
                "ON conversation_turns(principal_id, seq)"
            )
            # Search deep-pagination p95 margin
            # (database-724eb762db06, run 53290491133 index deep
            # p95 856.6ms + single-char degrade 789.7ms vs the
            # 2000ms gate): every scan-face search is owner
            # equality + ORDER BY seq DESC, but idx_conv_owner is
            # (owner_principal, turn, seq), so the planner walked
            # the owner turn-major (scattered row fetches for
            # content) and sorted the whole hit set in a temp
            # B-tree per request. The (owner_principal, seq)
            # index serves the ordered page directly and lets
            # the partition count in _run_search scan the tail
            # in seq order; turn-keyed faces keep idx_conv_owner.
            # 200k-row local component: deep page 423 -> 87ms,
            # single-char 219 -> 111ms, single-char deep
            # 300 -> 146ms (index build ~137ms one-time).
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_conv_owner_seq "
                "ON conversation_turns(owner_principal, seq)"
            )
            # E11（2026-12-10）：共享话题加归属列。老库补列（与
            # owner_principal 同 pattern）：SQLite 以列默认值回填老行，
            # 老话题统一落入 ``__unassigned__`` 隔离区（与记忆库
            # ``src/gateway/account_memory.py`` 的 ``_UNASSIGNED_OWNER``
            # 同口径），仅根可见处置，绝不猜测归属。
            shared_columns = {
                row[1]
                for row in self._conn.execute(
                    "PRAGMA table_info(shared_threads)"
                ).fetchall()
            }
            if "owner" not in shared_columns:
                self._conn.execute(
                    "ALTER TABLE shared_threads "
                    "ADD COLUMN owner TEXT NOT NULL DEFAULT '__unassigned__'"
                )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_shared_threads_owner "
                "ON shared_threads(owner)"
            )
            _cs_cols2 = {r[1] for r in self._conn.execute(
                "PRAGMA table_info(chat_sessions)")}
            if "space_id" not in _cs_cols2:
                self._conn.execute(
                    "ALTER TABLE chat_sessions ADD COLUMN space_id TEXT"
                )
            # Hermes lifecycle columns (core fusion batch3 D): add-only,
            # old rows default active with no title provenance.
            for _col, _ddl in (
                ("title_source", "TEXT NOT NULL DEFAULT ''"),
                ("lifecycle_status", "TEXT NOT NULL DEFAULT 'active'"),
                ("end_reason", "TEXT NOT NULL DEFAULT ''"),
                ("ended_at", "REAL NOT NULL DEFAULT 0"),
                ("activity_label", "TEXT NOT NULL DEFAULT ''"),
                ("activity_at", "REAL NOT NULL DEFAULT 0"),
                ("parent_session_id", "TEXT NOT NULL DEFAULT ''"),
                ("source", "TEXT NOT NULL DEFAULT ''"),
            ):
                if _col not in _cs_cols2:
                    self._conn.execute(
                        f"ALTER TABLE chat_sessions ADD COLUMN {_col} {_ddl}"
                    )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_sessions_space "
                "ON chat_sessions(space_id, updated_at DESC)"
            )
            self._conn.commit()
            self._canonicalize_owner_columns()
            # chat_sessions 回填（幂等 INSERT OR IGNORE）：从既有
            # 消息表 + 标题表补齐会话实体，已登记行不覆盖
            # （归档/标题等后续编辑不被重启回填冲掉）。
            self._backfill_chat_sessions()
            self.backfill_chat_session_space_ids()
            self._init_search_index()
        except (sqlite3.Error, OSError) as exc:
            if self._conn is not None:
                try:
                    self._conn.close()
                except sqlite3.Error:
                    pass
                self._conn = None
            raise ConversationStoreError(
                "无法打开对话历史库"
                + describe_storage_failure(exc, self._db_path).removeprefix("无法写入")
            ) from exc

    # ------------------------------------------------------------------ #
    # 全文搜索索引
    # ------------------------------------------------------------------ #
    def _init_search_index(self) -> None:
        """探测并创建 FTS5 索引表（三级降级，绝不影响主库可用性）。

        1. ``content='' + contentless_delete=1``：只存倒排表（SQLite 3.43+）；
        2. 普通 FTS5 表（存原文，体积更大，但同样支持按 rowid 删除）；
        3. FTS5 不可用（编译时未启用）：``self._fts_available=False``，
           搜索自动降级为逐行扫描，并在接口里明确提示"搜索变慢"。
        """
        assert self._conn is not None
        candidates = (
            (
                "fts5-bigram-contentless",
                "CREATE VIRTUAL TABLE IF NOT EXISTS conversation_fts USING fts5("
                "body, content='', contentless_delete=1, tokenize='unicode61')",
            ),
            (
                "fts5-bigram-stored",
                "CREATE VIRTUAL TABLE IF NOT EXISTS conversation_fts USING fts5("
                "body, tokenize='unicode61')",
            ),
        )
        for mode, ddl in candidates:
            try:
                self._conn.execute(ddl)
                self._conn.commit()
            except sqlite3.Error as exc:
                self._fts_error = str(exc)
                try:
                    self._conn.rollback()
                except sqlite3.Error:
                    pass
                continue
            self._fts_available = True
            self._fts_mode = mode
            self._fts_error = ""
            return
        self._fts_available = False
        self._fts_mode = "unavailable"

    def _indexed_seq(self) -> int:
        """已经连续建好索引的最大 seq（0 = 还没建过）。"""
        assert self._conn is not None
        try:
            row = self._conn.execute(
                "SELECT value FROM conversation_meta WHERE key = 'fts_indexed_seq'"
            ).fetchone()
        except sqlite3.Error:
            return 0
        try:
            return int(row[0]) if row else 0
        except (TypeError, ValueError):
            return 0

    def _set_indexed_seq(self, seq: int) -> None:
        """记录索引进度（与索引写入同一事务）。"""
        assert self._conn is not None
        self._conn.execute(
            "INSERT INTO conversation_meta (key, value) VALUES ('fts_indexed_seq', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (str(seq),),
        )

    def _index_rows(self, rows: Sequence[Tuple[int, str]]) -> None:
        """把若干 (seq, content) 写进 FTS 表；调用方持锁并已提交主表写入。"""
        if not self._fts_available or not rows:
            return
        assert self._conn is not None
        try:
            marker = self._indexed_seq()
            self._conn.executemany(
                "INSERT INTO conversation_fts (rowid, body) VALUES (?, ?)",
                [(seq, _fts_index_text(text)) for seq, text in rows],
            )
            last = rows[-1][0]
            first = rows[0][0]
            # 只有"接着上一条"才推进进度；否则留给 ensure_search_index 回填，
            # 避免把中间未建索引的旧行误判为已完成。空库首次写入时，
            # 前面没有任何历史行，也可以直接把进度推到本条。
            continuous = marker > 0 and marker == first - 1
            if not continuous and marker == 0:
                prior = self._conn.execute(
                    "SELECT 1 FROM conversation_turns WHERE seq < ? LIMIT 1",
                    (first,),
                ).fetchone()
                continuous = prior is None
            if continuous:
                self._set_indexed_seq(last)
            self._conn.commit()
        except Exception as exc:  # noqa: BLE001 - post-commit index
            # 索引失败不能连累已经提交成功的对话正文：记下原因，
            # 下次 ensure_search_index 会重建这一段。分词依赖缺失
            # （ModuleNotFoundError）同理——正文已提交却报失败会让
            # 调用方重试、重复落行。
            self._fts_error = str(exc)
            try:
                self._conn.rollback()
            except sqlite3.Error:
                pass

    def ensure_search_index(self, limit: int = SEARCH_INDEX_CHUNK) -> Dict[str, Any]:
        """推进索引建设（最多 ``limit`` 行），返回进度；可重复调用。"""
        assert self._conn is not None
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(seq) FROM conversation_turns"
            ).fetchone()
            total = int(row[0]) if row and row[0] is not None else 0
            if not self._fts_available:
                return {
                    "available": False,
                    "mode": "unavailable",
                    "indexed": 0,
                    "index_total": total,
                    "ready": False,
                    "notice": SCAN_DEGRADED_NOTICE,
                }
            marker = self._indexed_seq()
            if total == 0 or marker >= total:
                return {
                    "available": True,
                    "mode": self._fts_mode,
                    "indexed": total,
                    "index_total": total,
                    "ready": True,
                    "notice": "",
                }
            rows = self._conn.execute(
                "SELECT seq, content FROM conversation_turns WHERE seq > ? "
                "ORDER BY seq ASC LIMIT ?",
                (marker, max(1, int(limit))),
            ).fetchall()
            if not rows:
                return {
                    "available": True,
                    "mode": self._fts_mode,
                    "indexed": marker,
                    "index_total": total,
                    "ready": True,
                    "notice": "",
                }
            first, last = int(rows[0][0]), int(rows[-1][0])
            try:
                # 幂等：这一段可能已被实时写入（append）索引过，先删后插。
                self._conn.execute(
                    "DELETE FROM conversation_fts WHERE rowid BETWEEN ? AND ?",
                    (first, last),
                )
                self._conn.executemany(
                    "INSERT INTO conversation_fts (rowid, body) VALUES (?, ?)",
                    [(int(seq), _fts_index_text(text)) for seq, text in rows],
                )
                self._set_indexed_seq(last)
                self._conn.commit()
            except sqlite3.Error as exc:
                self._fts_error = str(exc)
                try:
                    self._conn.rollback()
                except sqlite3.Error:
                    pass
                return {
                    "available": True,
                    "mode": self._fts_mode,
                    "indexed": marker,
                    "index_total": total,
                    "ready": False,
                    "notice": "搜索索引建立失败：" + str(exc),
                }
            return {
                "available": True,
                "mode": self._fts_mode,
                "indexed": last,
                "index_total": total,
                "ready": last >= total,
                "notice": "",
            }

    def build_search_index(self, max_seconds: Optional[float] = None) -> Dict[str, Any]:
        """把索引建到底（后台预热 / 验收脚本用）。"""
        import time as _time

        started = _time.monotonic()
        status = self.ensure_search_index()
        while not status["ready"] and status.get("available"):
            if max_seconds is not None and _time.monotonic() - started >= max_seconds:
                break
            before = status["indexed"]
            status = self.ensure_search_index()
            if status["indexed"] <= before:
                break
        return status

    def search_status(self) -> Dict[str, Any]:
        """搜索能力与索引进度（供界面展示"索引建立中 x%"）。"""
        assert self._conn is not None
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(seq) FROM conversation_turns"
            ).fetchone()
            total = int(row[0]) if row and row[0] is not None else 0
            marker = self._indexed_seq() if self._fts_available else 0
        return {
            "available": self._fts_available,
            "mode": self._fts_mode,
            "indexed": min(marker, total),
            "index_total": total,
            "ready": (not self._fts_available) or marker >= total,
        }

    # ------------------------------------------------------------------ #
    # 写入 / 读取
    # ------------------------------------------------------------------ #
    def _rollback_quietly(self) -> None:
        """失败后必须回滚，否则半条记录会被下一次成功提交连带写进库。"""
        try:
            self._conn.rollback()
        except sqlite3.Error:
            pass

    def _retry_on_busy(self, operation) -> Any:
        """对 ``database is locked/busy`` 做有界重试（3 次，1.5s 起指数退避）。

        只重试瞬时锁冲突；磁盘满、只读、权限错误立即上抛，避免把不可恢复的
        故障拖成三倍延迟。每次失败先回滚，防止重试把已插入的行重复写入。
        """
        delay = _CONVERSATION_LOCK_RETRY_BASE_SECONDS
        for attempt in range(1, _CONVERSATION_LOCK_RETRY_ATTEMPTS + 1):
            try:
                return operation()
            except sqlite3.Error as exc:
                self._rollback_quietly()
                if (
                    not is_database_busy(exc)
                    or attempt >= _CONVERSATION_LOCK_RETRY_ATTEMPTS
                ):
                    raise
                logger.warning(
                    "conversation write busy (attempt %d/%d), retry in %.1fs: %s",
                    attempt,
                    _CONVERSATION_LOCK_RETRY_ATTEMPTS,
                    delay,
                    exc,
                )
                time.sleep(delay)
                delay *= 2

    def _write_failure_message(self, exc: BaseException) -> str:
        if is_database_busy(exc):
            # 锁冲突不是磁盘/权限问题：不给英文原文，也不引导用户去清盘。
            return (
                "本轮对话暂时未能保存：数据库正忙，请稍后重试"
                "（无需清理磁盘或修改目录权限）。已成功写入的历史数据不受影响。"
            )
        detail = describe_storage_failure(exc, self._db_path)
        return "本轮对话未能保存" + detail.removeprefix("无法写入")

    @observe("conversation.append")
    @audited("p5.conversation.append", module="src.ai.conversation_store")
    def append(
        self,
        principal_id: str,
        turn: int,
        role: str,
        content: str,
        owner_principal: str = "",
        status: str = "completed",
        attachments: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> None:
        """追加一条对话消息（user 或 assistant）。

        ``status``：本行轮次状态（completed/truncated/interrupted/error）；
        P0-2 乐观保存：user 行先写（completed），assistant 行后补（中断时
        为 interrupted + 已生成的 partial 文本）。``attachments`` 只用于
        user 行（P1-8 聊天附件）。
        """
        (principal_id, turn, role, content, status) = _judged_message(
            principal_id, turn, role, content, status)
        attachments = _judged_attachments(attachments)
        with self._lock:
            def _write():
                cursor = self._conn.execute(
                    "INSERT INTO conversation_turns "
                    "(principal_id, turn, role, content, owner_principal,"
                    " status, attachments) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        principal_id,
                        turn,
                        role,
                        content,
                        normalize_principal(owner_principal),
                        status,
                        _attachments_json(attachments),
                    ),
                )
                # 发送路径登记 ChatSession（同事务：消息落盘则会话
                # 实体必在，agent 由 workbench-{bot_id} 解析）。
                self._upsert_chat_session_conn(
                    principal_id, normalize_principal(owner_principal)
                )
                self._conn.commit()
                return cursor

            try:
                cursor = self._retry_on_busy(_write)
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(self._write_failure_message(exc)) from exc
            seq = cursor.lastrowid
            if seq is not None:
                self._index_rows([(int(seq), content)])

    @observe("conversation.append_turn")
    @audited("p5.conversation.append", module="src.ai.conversation_store")
    def append_turn(
        self,
        principal_id: str,
        turn: int,
        user_content: str,
        assistant_content: str,
        owner_principal: str = "",
        assistant_status: str = "completed",
        attachments: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> None:
        """一次写入一轮问答（user + assistant 两行）。

        与调用两次 :meth:`append` 相比，这里只有**一次事务提交、一条审计**：
        一轮对话本来就是原子语义（两行要么一起可见、要么都不写），拆成两次
        ``append`` 既多一次 ``FULL`` 同步落盘，也多一条冗余审计事件。

        动作名沿用 ``p5.conversation.append``，审计面看到的仍是"追加了一条会话
        记录"，不引入新的动作类型。

        ``assistant_status``：assistant 行的轮次状态（P0-2 中断恢复）；
        ``attachments``：user 行的附件（P1-8），assistant 行恒为空。
        """
        (principal_id, turn, _r, user_content, _s) = _judged_message(
            principal_id, turn, "user", user_content, "completed")
        (_p, _t, _r, assistant_content, assistant_status) = \
            _judged_message(principal_id, turn, "assistant",
                            assistant_content, assistant_status)
        attachments = _judged_attachments(attachments)
        with self._lock:
            def _write():
                seqs = []
                for role, content, status, attach in (
                    ("user", user_content, "completed", attachments),
                    ("assistant", assistant_content, assistant_status, None),
                ):
                    cursor = self._conn.execute(
                        "INSERT INTO conversation_turns "
                        "(principal_id, turn, role, content, owner_principal,"
                        " status, attachments) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            principal_id,
                            turn,
                            role,
                            content,
                            normalize_principal(owner_principal),
                            status,
                            _attachments_json(attach),
                        ),
                    )
                    seqs.append(int(cursor.lastrowid))
                self._upsert_chat_session_conn(
                    principal_id, normalize_principal(owner_principal)
                )
                self._conn.commit()
                return seqs

            try:
                seqs = self._retry_on_busy(_write)
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(self._write_failure_message(exc)) from exc
            self._index_rows(
                [(seqs[0], user_content), (seqs[1], assistant_content)]
            )

    @observe("conversation.append_bulk")
    @audited("p5.conversation.append", module="src.ai.conversation_store")
    def append_bulk(
        self,
        messages: Sequence[Tuple[str, int, str, str]],
        owner_principal: str = "",
    ) -> int:
        """批量追加多条消息：单事务、一条审计、一次 FTS 索引提交。

        逐条 :meth:`append`/:meth:`append_turn` 每轮都有多次
        ``FULL`` 同步提交（正文 + FTS + 审计），20k 轮播种/导入
        在 CI 上超过 300s（run 53191591048 两项 peak 用例超时
        在播种段，导出本身未测到）。批量导入/恢复本就是原子
        语义：全部行先逐行判定（任一行不合规整批拒绝、零落库），
        再单事务写入，行内容与逐条 append 逐字一致。返回行数。
        """
        judged = [
            _judged_message(principal_id, turn, role, content, "completed")
            for principal_id, turn, role, content in messages
        ]
        if not judged:
            return 0
        owner = normalize_principal(owner_principal)
        with self._lock:
            def _write():
                seqs = []
                sessions = set()
                for principal_id, turn, role, content, status in judged:
                    cursor = self._conn.execute(
                        "INSERT INTO conversation_turns "
                        "(principal_id, turn, role, content, owner_principal,"
                        " status, attachments) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            principal_id,
                            turn,
                            role,
                            content,
                            owner,
                            status,
                            _attachments_json(None),
                        ),
                    )
                    seqs.append(int(cursor.lastrowid))
                    sessions.add(principal_id)
                for principal_id in sessions:
                    self._upsert_chat_session_conn(principal_id, owner)
                self._conn.commit()
                return seqs

            try:
                seqs = self._retry_on_busy(_write)
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)) from exc
            self._index_rows(
                [(seq, row[3]) for seq, row in zip(seqs, judged)]
            )
            return len(seqs)

    # ------------------------------------------------------------------ #
    # Wave 3 P1(b)：发送时即时保存
    # ------------------------------------------------------------------ #

    @observe("conversation.presave_user_turn")
    @audited("p5.conversation.append", module="src.ai.conversation_store")
    def presave_user_turn(
        self,
        principal_id: str,
        content: str,
        *,
        client_request_id: Optional[str] = None,
        owner_principal: str = "",
        attachments: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> int:
        """发送时即时保存 user turn（Hughes 2026-12-09 12:39 验收：
        “用户发送消息后立即保存”）。

        只写 user 行，状态 ``pending``（回复未到）；流式请求随后认领本轮
        （同 ``client_request_id``）并补 assistant 行。幂等：同一
        ``client_request_id`` 再次调用返回已存轮次号，不写重复行——
        presave 遇 503 重试一次时靠它去重。轮次号在锁内取
        ``MAX(turn) + 1``，与 :meth:`get_last_turn` 同口径。
        """
        if client_request_id is not None and not isinstance(
                client_request_id, str):
            raise ConversationStoreError("聊天消息不合规，未保存。")
        # No idempotency key is a documented shape: write every
        # time (key=""), never refuse the message for lacking one.
        # Chat check e: one idempotency-key authority/cap with
        # find/retract; NBSP shadow spelling double-executed.
        key = "" if client_request_id is None or (
            type(client_request_id) is str
            and not client_request_id.strip()) else \
            chat_client_request_id_or_none(client_request_id)
        if key is None:
            raise ConversationStoreError("聊天消息不合规，未保存。")
        (principal_id, _t, _r, content, _s) = _judged_message(
            principal_id, 1, "user", content, "pending")
        attachments = _judged_attachments(attachments)
        with self._lock:
            if key:
                row = self._conn.execute(
                    "SELECT turn FROM conversation_turns "
                    "WHERE principal_id = ? AND role = 'user' "
                    "AND client_request_id = ? "
                    "ORDER BY seq DESC LIMIT 1",
                    (principal_id, key),
                ).fetchone()
                if row is not None:
                    return int(row[0])
            turn = self.get_last_turn(principal_id) + 1

            def _write():
                cursor = self._conn.execute(
                    "INSERT INTO conversation_turns "
                    "(principal_id, turn, role, content, owner_principal,"
                    " status, attachments, client_request_id) "
                    "VALUES (?, ?, 'user', ?, ?, 'pending', ?, ?)",
                    (
                        principal_id,
                        turn,
                        content,
                        normalize_principal(owner_principal),
                        _attachments_json(attachments),
                        key,
                    ),
                )
                self._upsert_chat_session_conn(
                    principal_id, normalize_principal(owner_principal)
                )
                self._conn.commit()
                return cursor

            try:
                cursor = self._retry_on_busy(_write)
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(self._write_failure_message(exc)) from exc
            seq = cursor.lastrowid
            if seq is not None:
                self._index_rows([(int(seq), content)])
            return turn

    def find_presaved_turn(
        self, principal_id: str, client_request_id: str
    ) -> Optional[int]:
        """按幂等键找尚未认领的 presave 轮次号；没有返回 ``None``。

        只认 ``status='pending'`` 的 user 行：已认领（流式请求已补上
        assistant 行、user 行状态已翻成 completed/interrupted）的轮次
        不再被二次认领。
        """
        key = chat_client_request_id_or_none(client_request_id)
        principal_id = chat_principal_or_none(principal_id)
        if not key or principal_id is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT turn FROM conversation_turns "
                "WHERE principal_id = ? AND role = 'user' "
                "AND status = 'pending' AND client_request_id = ? "
                "ORDER BY seq DESC LIMIT 1",
                (principal_id, key),
            ).fetchone()
        return int(row[0]) if row is not None else None

    def retract_presaved_turn(
        self, principal_id: str, client_request_id: str
    ) -> bool:
        """撤回一条尚未认领的 presave（导航指令走通后的清理）。

        只删 ``status='pending'`` 的 user 行：已认领/已完成的轮次绝不
        动。FTS 索引同步清理，避免搜索翻出已撤回的消息。
        """
        key = chat_client_request_id_or_none(client_request_id)
        principal_id = chat_principal_or_none(principal_id)
        if not key or principal_id is None:
            return False
        with self._lock:
            try:
                seqs = [
                    int(r[0])
                    for r in self._conn.execute(
                        "SELECT seq FROM conversation_turns "
                        "WHERE principal_id = ? AND role = 'user' "
                        "AND status = 'pending' AND client_request_id = ?",
                        (principal_id, key),
                    ).fetchall()
                ]
                if not seqs:
                    return False
                if self._fts_available:
                    self._conn.execute(
                        "DELETE FROM conversation_fts WHERE rowid IN (%s)"
                        % ",".join("?" for _ in seqs),
                        seqs,
                    )
                cursor = self._conn.execute(
                    "DELETE FROM conversation_turns "
                    "WHERE principal_id = ? AND role = 'user' "
                    "AND status = 'pending' AND client_request_id = ?",
                    (principal_id, key),
                )
                self._conn.commit()
                return cursor.rowcount > 0
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc

    def mark_user_turn_status(
        self, principal_id: str, turn: int, status: str
    ) -> None:
        """把某轮 user 行的状态从 ``pending`` 翻成轮次终态。

        流式请求认领 presave 后、补 assistant 行时调用：完成 →
        ``completed``、截断 → ``truncated``、中断 → ``interrupted``。
        只改 user 行；找不到行时静默不做（调用方 best-effort，不因
        状态翻转失败而否决已落盘的对话）。
        """
        judged_status = chat_status_or_none(status)
        judged_turn = chat_turn_or_none(turn)
        principal_id = chat_principal_or_none(principal_id)
        if judged_status is None or judged_turn is None \
                or principal_id is None:
            return
        with self._lock:
            try:
                self._conn.execute(
                    "UPDATE conversation_turns SET status = ? "
                    "WHERE principal_id = ? AND turn = ? AND role = 'user'",
                    (judged_status, principal_id, judged_turn),
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                logger.warning(
                    "conversation mark user turn status failed: %s", exc
                )

    @observe("conversation.load")
    def load(self, principal_id: str, limit: Optional[int] = None) -> List[Dict[str, str]]:
        """按插入顺序返回该主体的历史消息 ``[{role, content}, ...]``。

        返回的列表可直接作为多轮上下文的历史片段。``limit`` 为 None 时全量。
        """
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return []
        query = (
            "SELECT role, content FROM conversation_turns "
            "WHERE principal_id = ? ORDER BY seq ASC"
        )
        params: List[Any] = [principal_id]
        if limit is not None:
            judged = chat_limit_or_none(limit)
            if judged is None:
                return []
            query += " LIMIT ?"
            params.append(judged)
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        # Model face: only user/assistant rows may feed context;
        # a stored system/tool row is never promoted.
        return [{"role": chat_role_or_none(role),
                 "content": stored_content(content)}
                for role, content in rows
                if chat_role_or_none(role) is not None]

    def load_turns(self, principal_id: str) -> List[Dict[str, Any]]:
        """按顺序返回带时间戳的完整消息（导出「人可读对话」用）。

        ``load`` 只给 role/content，是为了直接喂给模型；导出需要让人看出
        每句话是什么时候说的，所以单独给一个带 ``turn`` / ``created_at``
        的读取口，不改动既有调用方契约。``status`` / ``attachments`` 随行
        回显（P0-2 中断恢复 / P1-8 附件）。
        """
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return []
        query = (
            "SELECT turn, role, content, created_at, status, attachments "
            "FROM conversation_turns "
            "WHERE principal_id = ? ORDER BY seq ASC"
        )
        with self._lock:
            rows = self._conn.execute(query, (principal_id,)).fetchall()
        return [_turn_row(*row) for row in rows]

    def load_recent(self, principal_id: str, limit: int) -> List[Dict[str, str]]:
        """返回最近 ``limit`` 条历史消息（保持顺序）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return []
        query = (
            "SELECT role, content FROM conversation_turns "
            "WHERE principal_id = ? ORDER BY seq DESC LIMIT ?"
        )
        judged = chat_limit_or_none(limit)
        if judged is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                query, (principal_id, judged)).fetchall()
        # 倒序取回后正序返回，保证时间顺序。
        rows = list(reversed(rows))
        return [{"role": chat_role_or_none(role),
                 "content": stored_content(content)}
                for role, content in rows
                if chat_role_or_none(role) is not None]

    def get_summary(self, principal_id: str) -> str:
        """读取该主体已持久化的「超出窗口」分层摘要（无则空串）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return ""
        with self._lock:
            row = self._conn.execute(
                "SELECT summary FROM conversation_summaries WHERE principal_id = ?",
                (principal_id,),
            ).fetchone()
        # Chat check d: blob/garbage summary never repr-rides
        # into context; exact bounded clean text only.
        return stored_summary(row[0], SUMMARY_MAX_CHARS * 3) \
            if row else ""

    def summarize_overflow(self, principal_id: str, keep_messages: int) -> int:
        """把超过最近 ``keep_messages`` 条的消息增量折进持久化摘要。

        MEM-005：``load_recent`` 只取最近 240 条，更早的消息若不留摘要就会永久
        丢失（实测「预算三百元」在第 1 轮、第 301 轮已检索不到）。这里按
        ``last_seq`` 增量推进，摘要带 ``[#seq]`` 可回溯，且第二句关键约束会进
        「关键事实」层（见 ``deterministic_summary``）。
        """
        keep = chat_keep_or_none(keep_messages)
        principal_id = chat_principal_or_none(principal_id)
        if keep is None or principal_id is None:
            return 0
        max_summary_chars = SUMMARY_MAX_CHARS * 3
        with self._lock:
            try:
                # fe10/buttons: keep 是「条数」不是 seq 差。seq 是全库
                # 自增、跨会话交错，旧写法 cutoff=max_seq-keep 在并发
                # 会话下会把远多于 keep 之外的消息折进摘要（手动压缩
                # keep=12 时尤其明显）。按本主体条数定 cutoff seq。
                count_row = self._conn.execute(
                    "SELECT COUNT(*) FROM conversation_turns "
                    "WHERE principal_id = ?",
                    (principal_id,),
                ).fetchone()
                total = int(count_row[0]) if count_row else 0
                if total <= keep:
                    return 0
                cutoff_row = self._conn.execute(
                    "SELECT seq FROM conversation_turns "
                    "WHERE principal_id = ? ORDER BY seq ASC "
                    "LIMIT 1 OFFSET ?",
                    (principal_id, total - keep - 1),
                ).fetchone()
                if not cutoff_row:
                    return 0
                cutoff = int(cutoff_row[0])
                state = self._conn.execute(
                    "SELECT summary, last_seq FROM conversation_summaries "
                    "WHERE principal_id = ?",
                    (principal_id,),
                ).fetchone()
                previous = stored_summary(
                    state[0], SUMMARY_MAX_CHARS * 3) if state else ""
                last_seq = stored_seq(state[1]) if state else 0
                rows = self._conn.execute(
                    "SELECT seq, role, content FROM conversation_turns "
                    "WHERE principal_id = ? AND seq > ? AND seq <= ? "
                    "ORDER BY seq ASC",
                    (principal_id, last_seq, cutoff),
                ).fetchall()
                if not rows:
                    return 0
                piece = deterministic_summary(
                    [
                        {"seq": stored_seq(seq),
                         "role": stored_role(role),
                         "content": stored_content(content)}
                        for seq, role, content in rows
                    ]
                )
                summary = piece if not previous else f"{previous}；{piece}"
                if len(summary) > max_summary_chars:
                    half = max_summary_chars // 2
                    summary = (
                        summary[:half]
                        + "\n…（中间摘要已折叠，保留最早关键事实与最近进展）…\n"
                        + summary[-half:]
                    )
                self._conn.execute(
                    "INSERT INTO conversation_summaries "
                    "(principal_id, summary, last_seq, updated_at) "
                    "VALUES (?, ?, ?, strftime('%s', 'now')) "
                    "ON CONFLICT(principal_id) DO UPDATE SET "
                    "summary = excluded.summary, last_seq = excluded.last_seq, "
                    "updated_at = excluded.updated_at",
                    (principal_id, summary, stored_seq(rows[-1][0])),
                )
                self._conn.commit()
                return len(rows)
            except (sqlite3.Error, OSError) as exc:
                try:
                    self._conn.rollback()
                except sqlite3.Error:
                    pass
                logger.warning("conversation summarize failed: %s", exc)
                return 0

    def get_last_turn(self, principal_id: str) -> int:
        """返回该主体已进行到的轮数（无记录返回 0）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return 0
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(turn) FROM conversation_turns WHERE principal_id = ?",
                (principal_id,),
            ).fetchone()
        return stored_turn(row[0]) if row else 0

    def message_count(self, principal_id: str) -> int:
        """该主体已落盘消息条数（压缩/撤回响应计数用）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return 0
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM conversation_turns "
                "WHERE principal_id = ?",
                (principal_id,),
            ).fetchone()
        return stored_seq(row[0]) if row else 0

    def delete_last_turn(
        self, principal_id: str
    ) -> Optional[Dict[str, Any]]:
        """撤回最后一轮（fe10/buttons undo-last 的存储权威）。

        删除该主体 ``MAX(turn)`` 的全部行（user+assistant，含中断
        partial），FTS 索引同事务清理；若持久化摘要已折入被删行
        （``last_seq`` 覆盖被删 seq），摘要整行作废后按 240 条窗口
        重建，避免撤回内容经摘要回流上下文。只动对话历史/上下文：
        工具副作用、审计、用量不在撤回范围（路由层明示）。
        无消息返回 None；存储失败抛 ConversationStoreError。
        """
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return None
        with self._lock:
            try:
                row = self._conn.execute(
                    "SELECT MAX(turn) FROM conversation_turns "
                    "WHERE principal_id = ?",
                    (principal_id,),
                ).fetchone()
                principal_id = chat_principal_or_none(principal_id)
                if principal_id is None:
                    return None
                if not row or stored_turn(row[0]) == 0:
                    return None
                turn = stored_turn(row[0])
                seqs = [
                    stored_seq(r[0])
                    for r in self._conn.execute(
                        "SELECT seq FROM conversation_turns "
                        "WHERE principal_id = ? AND turn = ?",
                        (principal_id, turn),
                    ).fetchall()
                ]
                seqs = [seq for seq in seqs if seq > 0]
                if not seqs:
                    return None
                if self._fts_available:
                    self._conn.execute(
                        "DELETE FROM conversation_fts WHERE rowid IN "
                        "(SELECT seq FROM conversation_turns "
                        "WHERE principal_id = ? AND turn = ?)",
                        (principal_id, turn),
                    )
                self._conn.execute(
                    "DELETE FROM conversation_turns "
                    "WHERE principal_id = ? AND turn = ?",
                    (principal_id, turn),
                )
                summary_reset = False
                state = self._conn.execute(
                    "SELECT last_seq FROM conversation_summaries "
                    "WHERE principal_id = ?",
                    (principal_id,),
                ).fetchone()
                if state and stored_seq(state[0]) >= min(seqs):
                    self._conn.execute(
                        "DELETE FROM conversation_summaries "
                        "WHERE principal_id = ?",
                        (principal_id,),
                    )
                    summary_reset = True
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                try:
                    self._conn.rollback()
                except sqlite3.Error:
                    pass
                raise ConversationStoreError(
                    "撤回上一轮失败"
                    + describe_storage_failure(
                        exc, self._db_path
                    ).removeprefix("无法写入")
                ) from exc
            if summary_reset:
                # 摘要已作废：按自动压缩窗口重建（被删行不在库中，
                # 不会再被折入）。失败只降级为无摘要，不否决撤回。
                self.summarize_overflow(principal_id, 240)
            return {
                "turn": turn,
                "removed": len(seqs),
                "remaining": self.message_count(principal_id),
                "summary_reset": summary_reset,
            }

    def clear(self, principal_id: str) -> None:
        """清空该主体的对话历史（对应 ``reset`` 语义）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return
        with self._lock:
            try:
                if self._fts_available:
                    # 索引与正文同一口径清理，避免搜索还能翻出已清空的会话。
                    self._conn.execute(
                        "DELETE FROM conversation_fts WHERE rowid IN "
                        "(SELECT seq FROM conversation_turns WHERE principal_id = ?)",
                        (principal_id,),
                    )
                self._conn.execute(
                    "DELETE FROM conversation_turns WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM conversation_session_titles WHERE principal_id = ?",
                    (principal_id,),
                )
                # 会话实体随历史一起清（删会话不留空壳实体）。
                self._conn.execute(
                    "DELETE FROM chat_sessions WHERE session_id = ?",
                    (principal_id,),
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    "清空对话历史失败"
                    + describe_storage_failure(exc, self._db_path).removeprefix("无法写入")
                ) from exc

    def has_rows(self, principal_id: str) -> bool:
        """该主体是否有任何已落盘的对话消息（用于新旧键择优）。"""
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return False
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM conversation_turns WHERE principal_id = ? LIMIT 1",
                (principal_id,),
            ).fetchone()
        return row is not None

    def has_rows_bulk(self, principal_ids: Any) -> set:
        """Bulk has_rows (database-93f7294584b1): the subset of
        the given keys that have any persisted turn, in chunked
        IN seeks instead of one seek per key (session-list
        title-key resolution paid 50 cold seeks per page).
        Same judgement as has_rows per key; a bare string is
        not a key list."""
        if type(principal_ids) not in (list, tuple):
            return set()
        keys = [k for k in dict.fromkeys(
            chat_principal_or_none(item)
            for item in list(principal_ids)[:2000]) if k]
        found = set()
        if not keys:
            return found
        with self._lock:
            for start in range(0, len(keys), 400):
                chunk = keys[start:start + 400]
                # VALUES+EXISTS, not DISTINCT..IN: the latter
                # scans every turn of each hit session to
                # distinct it (50x500 index entries); EXISTS
                # stops at the first row per key, identical
                # verdict to has_rows LIMIT 1.
                values = ",".join("(?)" for _ in chunk)
                for (pid,) in self._conn.execute(
                        f"SELECT column1 FROM (VALUES {values})"
                        " WHERE EXISTS (SELECT 1"
                        " FROM conversation_turns"
                        " WHERE principal_id = column1)", chunk):
                    if type(pid) is str:
                        found.add(pid)
        return found

    def list_session_ids(
        self,
        principal: Optional[str],
        known_principals: Sequence[str] = (),
        allow_legacy: bool = False,
        *,
        probe_limit: Optional[int] = None,
    ) -> List[str]:
        """从持久库解析出会话名（重启后仍有列表，不再依赖进程内存）。

        键口径兼容两代：

        * 新键 ``jarvis-{principal}-{session}``（当前版本）；
        * 旧键 ``jarvis-{session}``（0.1.0；``session`` 往往自带 ``jarvis-``
          前缀，故旧行形如 ``jarvis-jarvis-session-xxx``）。

        ``allow_legacy`` 只对根主体/全局视图开放：旧键没有主体段，无法区分
        归属；把它开放给普通成员会暴露别人的会话名。``known_principals`` 用于
        排除"其实是别人新键"的行（例如 ``jarvis-alice-chat``）。
        """
        with self._lock:
            # Recursive skip-scan (database-90ba6bd17436): plain
            # DISTINCT walks all 500k idx_conv_principal entries
            # (~1s list p50); MIN-seek per distinct key returns
            # the identical set in one index seek per session.
            # probe_limit (database-8f41da3e0bf1) bounds the
            # warmup probe to one list page of keys: the full
            # probe pre-judged every persisted key (1000
            # judgement-chain calls) inside the background chat
            # step -- probes were 1745.3ms of chat_step
            # 1941.2ms run 53307722604, imports 176.3ms and
            # store 187.2ms -- i.e. warmup cost grew with
            # library size to warm caches for ids the first
            # page never shows. Bounded probe still warms the
            # skip-scan pages, judgement machinery and caches;
            # remaining ids judge once on the first real list
            # and memoise (steady list p95 gate unchanged).
            # Only a positive int bounds; anything else is the
            # full list, exactly as before.
            _probe = probe_limit if (
                type(probe_limit) is int and probe_limit > 0
            ) else None
            _limit_sql = f" LIMIT {_probe}" if _probe else ""
            rows = self._conn.execute(
                "WITH RECURSIVE ids(x) AS ("
                " SELECT MIN(principal_id) FROM conversation_turns"
                " UNION ALL"
                " SELECT (SELECT MIN(principal_id)"
                " FROM conversation_turns WHERE principal_id > x)"
                " FROM ids WHERE x IS NOT NULL)"
                " SELECT x FROM ids WHERE x IS NOT NULL"
                + _limit_sql
            ).fetchall()
        ids: set[str] = set()
        if principal is None:
            canonical = None
        else:
            canonical = principal_or_none(principal)
            if canonical is None:
                return []
        if type(known_principals) is str:
            known_items: List[Any] = [known_principals]
        elif type(known_principals) in (list, tuple):
            known_items = list(known_principals)[:1000]
        else:
            # Garbage known set cannot prove legacy rows are not
            # another member's: legacy stays closed.
            known_items = []
            allow_legacy = False
        known = {item for item in (
            principal_or_none(entry) for entry in known_items)
            if item}
        others = [
            f"{spelling}-" for item in known if item != canonical
            for spelling in (item, f"{HUMAN_ID_PREFIX}{item}")
        ]
        for (raw,) in rows:
            if type(raw) is not str:
                continue
            principal_id = raw
            if not principal_id.startswith("jarvis-"):
                continue
            rest = principal_id[len("jarvis-"):]
            if chat_session_id_or_none(rest) is None:
                continue
            if principal is None:
                ids.add(rest)
                continue
            matched = False
            for spelling in (canonical,
                             f"{HUMAN_ID_PREFIX}{canonical}"):
                composite = f"{spelling}-"
                if rest.startswith(composite):
                    session_id = rest[len(composite):]
                    if session_id:
                        ids.add(session_id)
                    matched = True
                    break
            if matched:
                continue
            if allow_legacy is not True:
                continue
            if any(rest.startswith(prefix) for prefix in others):
                continue
            ids.add(rest)
        return sorted(ids)

    def prejudge_session_ids(
        self, offset: Any = 0, limit: Any = 25,
    ) -> int:
        """Warm the key-judgement memo for one raw-key chunk.

        QG rework (database-8f41da3e0bf1): the bounded warmup
        probe (probe_limit=50) cut chat_step to 314.5ms run
        53309114087 but moved the remaining ~950 cold
        judgements onto the first user list (list_warmup
        2160.3ms, was 541.9ms) -- cost moved to the first
        screen, not removed. The judgement verdict is a pure
        function of the exact rest string and memoised
        (session_value lru_cache), so a background continuation
        can pre-judge the remaining raw keys chunk by chunk
        after the bounded probe, without blocking the chat
        step or changing any list result: this face returns
        only how many raw keys the chunk held, writes
        nothing, and list_session_ids still judges (now from
        memo) and filters exactly as before. Garbage bounds
        judge nothing and return 0.
        """
        if type(offset) is not int or offset < 0 \
                or type(limit) is not int or limit <= 0:
            return 0
        with self._lock:
            rows = self._conn.execute(
                "WITH RECURSIVE ids(x) AS ("
                " SELECT MIN(principal_id) FROM conversation_turns"
                " UNION ALL"
                " SELECT (SELECT MIN(principal_id)"
                " FROM conversation_turns WHERE principal_id > x)"
                " FROM ids WHERE x IS NOT NULL)"
                " SELECT x FROM ids WHERE x IS NOT NULL"
                f" LIMIT {limit} OFFSET {offset}"
            ).fetchall()
        for (raw,) in rows:
            if type(raw) is str and raw.startswith("jarvis-"):
                chat_session_id_or_none(raw[len("jarvis-"):])
        return len(rows)

    def list_sessions_page(
        self,
        principal: Optional[str],
        known_principals: Sequence[str] = (),
        allow_legacy: bool = False,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """会话列表分页（``limit=None`` 保持旧的全量语义）。"""
        ids = self.list_session_ids(principal, known_principals, allow_legacy)
        total = len(ids)
        start = clamp_offset(offset)
        if limit is None:
            page = ids[start:]
        else:
            page = ids[start:start + clamp_limit(limit, max_limit=1000)]
        return {
            "sessions": page,
            "total": total,
            "has_more": start + len(page) < total,
            "limit": limit,
            "offset": start,
        }

    def set_session_title(self, principal_id: str, title: str) -> None:
        """人工重命名（Hermes set_session_title, title_source='user')。

        chat_sessions.title 是标题唯一权威；旧
        conversation_session_titles 表只作 legacy 导入源（init 回填），
        不再双写。没改过名的会话读到空串，调用方派生默认标题。
        """
        judged_title = session_label_or_none(title, 500)
        if not judged_title:
            raise ConversationStoreError("会话标题不能为空")
        title = judged_title
        with self._lock:
            try:
                self._upsert_chat_session_conn(
                    principal_id, "", title=title, title_source="user"
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc

    def set_auto_title(
        self, principal_id: str, title: str, *, source: str
    ) -> str:
        """Hermes set_auto_title: derived/llm only, never overwrites a
        user title. Returns the effective title."""
        validate_auto_title_source(source)
        judged_title = session_label_or_none(title, 500)
        if not judged_title:
            raise ConversationStoreError("会话标题不能为空")
        title = judged_title
        row = self.get_chat_session(principal_id)
        current = row["title"] if row else ""
        current_source = row["title_source"] if row else None
        if not auto_title_allowed(current, current_source):
            return current
        with self._lock:
            self._upsert_chat_session_conn(
                principal_id, "", title=title, title_source=source)
            self._conn.commit()
        return title

    def get_session_title(self, principal_id: str) -> str:
        """读标题（唯一权威 chat_sessions）；无标题返回空串。

        Narrow face (database-530a717b55e5): the mount read path
        paid a full 16-column get_chat_session dict judgement
        per history read just for the title. Same candidate
        order and suffix rule as get_chat_session(owner=None),
        same stored_label verdict -- only the title column is
        fetched and judged.
        """
        raw = chat_session_id_or_none(principal_id)
        if raw is None:
            return ""
        candidates = [raw, self._chat_session_key(raw)]
        with self._lock:
            for candidate in dict.fromkeys(candidates):
                row = self._conn.execute(
                    "SELECT title FROM chat_sessions"
                    " WHERE session_id = ?",
                    (candidate,),
                ).fetchone()
                if row is not None:
                    return stored_label(row[0], 4096)
            if not raw.startswith("jarvis-"):
                rows = self._conn.execute(
                    "SELECT session_id, title FROM chat_sessions"
                ).fetchall()
                suffix = f"-{raw}"
                hits = [r for r in rows
                        if str(r[0]).endswith(suffix)]
                if len(hits) == 1:
                    return stored_label(hits[0][1], 4096)
        return ""

    def first_title_text(self, principal_id: str) -> str:
        """首条消息派生标题（session_title 回落口径的窄面）。

        Exact load(limit=1) semantics without the observed
        model-face load: only the first stored row is read, a
        system/tool first row yields "" (never promoted), and
        the text is stored_content stripped to 16 chars. The
        mount path paid ~0.63ms/read for load(1) judgement
        machinery beside the page it had already fetched.
        """
        principal_id = chat_principal_or_none(principal_id)
        if principal_id is None:
            return ""
        with self._lock:
            row = self._conn.execute(
                "SELECT role, content FROM conversation_turns "
                "WHERE principal_id = ? ORDER BY seq ASC LIMIT 1",
                (principal_id,),
            ).fetchone()
        if row is None or chat_role_or_none(row[0]) is None:
            return ""
        return str(stored_content(row[1]) or "").strip()[:16]

    def session_titles_bulk(
            self, principal_ids: Sequence[str]) -> Dict[str, str]:
        """批量标题（database-90ba6bd17436）：一页会话两次查询。

        语义同逐个 session_title：chat_sessions 人工标题优先，
        否则首条消息前 16 字。旧路径每会话 get_chat_session
        全字段判定 + load(limit=1)，50 会话首屏 p95 2.6s。
        """
        keys = [k for k in dict.fromkeys(
            chat_principal_or_none(item) for item in principal_ids)
            if k]
        if not keys:
            return {}
        marks = ",".join("?" for _ in keys)
        titles: Dict[str, str] = {}
        with self._lock:
            for key, title in self._conn.execute(
                    "SELECT session_id, title FROM chat_sessions"
                    f" WHERE session_id IN ({marks})", keys):
                clean = stored_label(title, 4096)
                if type(key) is str and clean:
                    titles[key] = clean
            missing = [k for k in keys if k not in titles]
            if missing:
                marks = ",".join("?" for _ in missing)
                for key, content in self._conn.execute(
                        "SELECT principal_id, content"
                        " FROM conversation_turns"
                        f" WHERE principal_id IN ({marks})"
                        " AND seq IN (SELECT MIN(seq)"
                        " FROM conversation_turns"
                        f" WHERE principal_id IN ({marks})"
                        " GROUP BY principal_id)",
                        missing + missing):
                    if type(key) is str:
                        titles[key] = str(
                            stored_content(content) or ""
                        ).strip()[:16]
        return {k: titles.get(k, "") for k in keys}

    def get_session_title_source(
        self, principal_id: str
    ) -> Optional[str]:
        row = self.get_chat_session(principal_id)
        if row is None or not row["title"]:
            return None
        return row["title_source"]

    def set_session_title_source(
        self, principal_id: str, source: str
    ) -> None:
        validate_title_source(source)
        row = self._lifecycle_row(principal_id)
        with self._lock:
            self._conn.execute(
                "UPDATE chat_sessions SET title_source = ?"
                " WHERE session_id = ?",
                (source, row["session_id"]),
            )
            self._conn.commit()

    def clear_session_title(self, principal_id: str) -> None:
        """删掉标题（会话删除时调用，标题不残留；legacy 行一并清）。"""
        if chat_session_id_or_none(principal_id) is None:
            return
        with self._lock:
            try:
                self._conn.execute(
                    "DELETE FROM conversation_session_titles WHERE principal_id = ?",
                    (principal_id,),
                )
                self._conn.execute(
                    "UPDATE chat_sessions SET title = '', title_source = ''"
                    " WHERE session_id = ?",
                    (principal_id,),
                )
                self._conn.commit()
            except (sqlite3.Error, OSError):
                pass

    def load_message_page(
        self, principal_id: str, thread_id: str, page_size: int = 50,
        before: Optional[int] = None, around_seq: Optional[int] = None,
        bot_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Rakazo message-pages core over this session's rows.

        SQL pre-limits (page_size+1 probe / around half-window plus
        one older marker row); cursor semantics live in the single
        transplanted core (integrations.rakazo.message_pages).
        principal_id equality is the isolation boundary -- a cursor
        from another session can only page this session's own rows.
        """
        from src.integrations.rakazo.message_pages import (
            MAX_PAGE_SIZE, load_message_page as _core_page)
        size = max(1, min(int(page_size), MAX_PAGE_SIZE))
        cols = "seq, turn, role, content, created_at, status, attachments"
        with self._lock:
            total = int(self._conn.execute(
                "SELECT COUNT(*) FROM conversation_turns "
                "WHERE principal_id = ?", (principal_id,)).fetchone()[0])
            if around_seq is not None:
                half = size // 2
                lo = max(0, int(around_seq) - half)
                hi = int(around_seq) + half
                rows = self._conn.execute(
                    f"SELECT {cols} FROM conversation_turns "
                    "WHERE principal_id = ? AND seq BETWEEN ? AND ? "
                    "ORDER BY seq ASC LIMIT ?",
                    (principal_id, lo, hi, size)).fetchall()
                older = self._conn.execute(
                    f"SELECT {cols} FROM conversation_turns "
                    "WHERE principal_id = ? AND seq < ? "
                    "ORDER BY seq DESC LIMIT 1",
                    (principal_id, rows[0][0] if rows else lo)).fetchall()
                fetched = list(older) + list(rows)
            elif before is not None:
                fetched = self._conn.execute(
                    f"SELECT {cols} FROM conversation_turns "
                    "WHERE principal_id = ? AND seq < ? "
                    "ORDER BY seq DESC LIMIT ?",
                    (principal_id, int(before), size + 1)).fetchall()
            else:
                fetched = self._conn.execute(
                    f"SELECT {cols} FROM conversation_turns "
                    "WHERE principal_id = ? ORDER BY seq DESC LIMIT ?",
                    (principal_id, size + 1)).fetchall()
        dict_rows = [
            dict(_turn_row(turn, role, content, created, status,
                           attachments), seq=stored_turn(seq))
            for seq, turn, role, content, created, status, attachments
            in fetched]
        page = _core_page(dict_rows, thread_id=thread_id, page_size=size,
                          before=before, around_seq=around_seq,
                          bot_id=bot_id)
        by_seq = {r["seq"]: r for r in dict_rows}
        page["history"] = [by_seq[m["seq"]] for m in page["messages"]
                           if m["seq"] in by_seq]
        page["total"] = total
        page["has_more"] = page["olderCursor"] is not None
        return page

    def load_page(
        self, principal_id: str, limit: Optional[int] = None, offset: int = 0
    ) -> Dict[str, Any]:
        """单会话历史分页：``offset`` 从**最近一条**往前数。

        这样默认看到的是最新一轮（聊天界面刷新后落在底部），"加载更早"
        传 ``offset=已加载条数`` 即可，不会因为新消息追加而重复/跳过。

        每条消息带 ``created_at``（epoch 秒，库里真实落盘时间，不编造）
        与 ``turn``，前端据此显示发送时间；只读 ``load`` 的调用方
        （直接喂模型）不受影响。``status`` / ``attachments`` 随行回显
        （P0-2 中断恢复 / P1-8 附件）。
        """
        with self._lock:
            total = int(
                self._conn.execute(
                    "SELECT COUNT(*) FROM conversation_turns WHERE principal_id = ?",
                    (principal_id,),
                ).fetchone()[0]
            )
            start = clamp_offset(offset)
            if limit is None:
                rows = self._conn.execute(
                    "SELECT turn, role, content, created_at, status, attachments "
                    "FROM conversation_turns "
                    "WHERE principal_id = ? ORDER BY seq ASC",
                    (principal_id,),
                ).fetchall()
                page = [_turn_row(*row) for row in rows][start:]
            else:
                rows = self._conn.execute(
                    "SELECT turn, role, content, created_at, status, attachments "
                    "FROM conversation_turns "
                    "WHERE principal_id = ? ORDER BY seq DESC LIMIT ? OFFSET ?",
                    (principal_id, clamp_limit(limit, max_limit=2000), start),
                ).fetchall()
                page = [_turn_row(*row) for row in reversed(rows)]
        return {
            "history": page,
            "total": total,
            "has_more": start + len(page) < total,
            "limit": limit,
            "offset": start,
        }

    def _run_search(
        self,
        join: str,
        where: str,
        params: List[Any],
        limit: int,
        offset: int,
        partition: bool = False,
    ) -> Tuple[int, List[Any]]:
        """执行一次"总数 + 当前页"查询；调用方持锁。

        Window count single pass (database-90ba6bd17436): the old
        COUNT(*) + page pair scanned the 500k-row hit set twice
        (single-char scan p50 1.9s). COUNT(*) OVER() rides the
        page query; only an empty page past the tail falls back
        to the count query to report the true total.

        Deferred wide fetch (database-bf299929edce, single-char
        degrade p95 836.3ms run 53280147207): the window/sort
        used to carry principal_id/turn/role/content/created_at
        for every hit (62.5k rows at scale) through the temp
        B-tree just to keep 20. The CTE windows over seq alone,
        then joins back for the page's wide columns -- one
        statement, same snapshot, same order/total. Local
        200k-row component: wide window 335ms -> deferred
        248ms median; count-only lower() drop 296 -> 194ms.

        Partition count, scan face only
        (database-724eb762db06, run 53290491133 index deep
        p95 856.6ms + single-char 789.7ms): the window still
        materialised and temp-B-tree-sorted every hit before
        LIMIT could bite, so a deep page paid for the whole
        500k hit set. The page query now runs first in
        idx_conv_owner_seq order (early exit once the page is
        filled); a full page proves ``offset`` hits sit above
        it, so the exact total is offset + limit + hits below
        the page's last seq -- page scan and tail count
        partition the owner's rows, each row's instr() runs
        exactly once, no hit-set sort. A short page proves
        exhaustion (total = offset + page); only an empty
        page past the tail falls back to the full count, as
        before. Both statements share one read transaction
        (when the caller is not already in one) so the pair
        keeps the window form's single snapshot. The FTS5
        face keeps the window form: its page query cannot
        early-exit past the MATCH posting scan, so partition
        would scan the hit set twice there.
        """
        assert self._conn is not None
        if partition:
            return self._run_search_partition(
                join, where, params, limit, offset)
        rows = self._conn.execute(
            "WITH hits AS ("
            "SELECT t.seq AS _seq, COUNT(*) OVER() AS _total "
            f"{join} WHERE {where} "
            "ORDER BY t.seq DESC LIMIT ? OFFSET ?) "
            "SELECT h._total, t.seq, t.principal_id, t.turn, "
            "t.role, t.content, t.created_at "
            "FROM hits h JOIN conversation_turns t "
            "ON t.seq = h._seq ORDER BY t.seq DESC",
            params + [limit, offset],
        ).fetchall()
        if rows:
            return int(rows[0][0]), [row[1:] for row in rows]
        if offset == 0:
            return 0, []
        total = int(
            self._conn.execute(
                "SELECT COUNT(*) " + join + " WHERE " + where, params
            ).fetchone()[0]
        )
        return total, []

    def _run_search_partition(
        self,
        join: str,
        where: str,
        params: List[Any],
        limit: int,
        offset: int,
    ) -> Tuple[int, List[Any]]:
        """Scan-face page + tail-count partition; caller holds
        the lock. See _run_search for the accounting proof."""
        assert self._conn is not None
        own_txn = not self._conn.in_transaction
        if own_txn:
            self._conn.execute("BEGIN")
        try:
            rows = self._conn.execute(
                "SELECT t.seq, t.principal_id, t.turn, t.role, "
                "t.content, t.created_at "
                f"{join} WHERE {where} "
                "ORDER BY t.seq DESC LIMIT ? OFFSET ?",
                params + [limit, offset],
            ).fetchall()
            if limit > 0 and len(rows) == limit:
                rest = int(self._conn.execute(
                    "SELECT COUNT(*) " + join + " WHERE " + where
                    + " AND t.seq < ?",
                    params + [rows[-1][0]],
                ).fetchone()[0])
                total = offset + limit + rest
            elif rows or offset == 0:
                total = offset + len(rows)
            else:
                total = int(self._conn.execute(
                    "SELECT COUNT(*) " + join + " WHERE " + where,
                    params,
                ).fetchone()[0])
        except BaseException:
            if own_txn:
                self._rollback_quietly()
            raise
        if own_txn:
            self._conn.execute("COMMIT")
        return total, rows

    def _resolve_owner_principal(
        self, principal_id: str, known_principals: Sequence[str]
    ) -> str:
        """从会话键解析账号归属：按**已知账号最长匹配**，不按前缀猜测。

        ``jarvis-prefix-child-s1`` 同时以 ``jarvis-prefix-`` 开头，但已知账号里
        有更长的 ``prefix-child``，因此归属是 ``prefix-child`` 而不是 ``prefix``。
        """
        pid = str(principal_id or "")
        if not pid.startswith("jarvis-"):
            return pid
        rest = pid[len("jarvis-"):]
        for candidate in sorted(
            {normalize_principal(item) for item in known_principals
             if normalize_principal(item)},
            key=len, reverse=True,
        ):
            for spelling in (candidate,
                             f"{HUMAN_ID_PREFIX}{candidate}"):
                if rest == spelling or rest.startswith(f"{spelling}-"):
                    return candidate
        # 无法解析的历史键保持空归属：宁可不可见，也不按前缀错认给别人。
        return ""

    def _backfill_owner_principals(self, known_principals: Sequence[str]) -> None:
        """一次性回填老库的 owner_principal；之后搜索只做精确等值比较。

        回填失败不影响搜索：未回填的行保持空归属（不会命中任何账号）。
        """
        # 裸字符串是一个账号，绝不逐字拆（search_value）。
        known_principals = known_principals_clean(known_principals)
        if not known_principals:
            return
        assert self._conn is not None
        with self._lock:
            try:
                rows = self._conn.execute(
                    "SELECT DISTINCT principal_id FROM conversation_turns "
                    "WHERE owner_principal = ''"
                ).fetchall()
                updates = []
                for row in rows:
                    owner = self._resolve_owner_principal(
                        row[0], known_principals
                    )
                    if owner:
                        updates.append((owner, row[0]))
                if updates:
                    self._conn.executemany(
                        "UPDATE conversation_turns SET owner_principal = ? "
                        "WHERE principal_id = ? AND owner_principal = ''",
                        updates,
                    )
                    self._conn.commit()
            except sqlite3.Error as exc:
                try:
                    self._conn.rollback()
                except sqlite3.Error:
                    pass
                logger.warning("conversation owner backfill failed: %s", exc)

    def _tantivy_index(self, principal: str) -> ScopedFullTextIndex:
        from pathlib import Path as _Path

        root = _Path(self._db_path).expanduser().resolve().parent \
            / "tantivy_conversations"
        return ScopedFullTextIndex(root, principal)

    def _ensure_tantivy_index(
        self, principal: str
    ) -> Tuple[ScopedFullTextIndex, int]:
        """Bring the owner's tantivy index to the ledger fingerprint.

        Persistence reuse: a matching fingerprint is a no-op
        (index dir + meta survive restarts). Incremental: only
        rows past the watermark are appended when the known
        document count proves nothing was deleted/rewritten.
        Otherwise a full rebuild from a row snapshot.

        The snapshot is taken under the store lock; the rebuild
        itself runs under the ensure single-flight lock only
        (database-be18809b773f), so session list/append -- the
        first screen -- never wait on a cold rebuild. Rows
        appended during a rebuild move count/max_seq past the
        snapshot fingerprint, so the next ensure takes the
        incremental watermark path; a delete during rebuild
        breaks the known+new == count proof and forces a fresh
        rebuild. No ghost hits either way.
        """
        assert self._conn is not None
        index = self._tantivy_index(principal)
        with self._tantivy_ensure_lock:
            with self._lock:
                row = self._conn.execute(
                    "SELECT COUNT(*) AS n, COALESCE(MAX(seq), 0) AS max_seq"
                    " FROM conversation_turns WHERE owner_principal = ?",
                    (principal,),
                ).fetchone()
                count, max_seq = int(row[0]), int(row[1])
                # Fingerprint total_len memo (database-90ba6bd17436):
                # SUM(LENGTH(content)) reads every row body on every
                # search (500k rows -> seconds). Count+max_seq come
                # from idx_conv_owner_seq; total_len is recomputed only
                # when they change. Same-count/max in-place rewrite
                # within one process lifetime is the accepted narrow
                # window (append/clear/delete all move count or max).
                memo = getattr(self, "_tantivy_len_memo", None)
                if memo is None:
                    memo = self._tantivy_len_memo = {}
                cached = memo.get(principal)
                if cached is not None and cached[0] == count \
                        and cached[1] == max_seq:
                    total_len = cached[2]
                else:
                    total_len = int(self._conn.execute(
                        "SELECT COALESCE(SUM(LENGTH(content)), 0)"
                        " FROM conversation_turns"
                        " WHERE owner_principal = ?",
                        (principal,),
                    ).fetchone()[0])
                    memo[principal] = (count, max_seq, total_len)
                fingerprint = fingerprint_of(
                    [principal, count, max_seq, total_len])
                if index.fingerprint == fingerprint:
                    return index, count
                meta = index.meta
                watermark = int(meta.get("watermark_seq") or 0)
                known = int(meta.get("documents") or 0)
                snapshot = None
                incremental_rows = None
                if watermark and 0 < known < count \
                        and watermark < max_seq:
                    new_rows = self._conn.execute(
                        "SELECT seq, content FROM conversation_turns"
                        " WHERE owner_principal = ? AND seq > ?"
                        " ORDER BY seq ASC",
                        (principal, watermark),
                    ).fetchall()
                    if known + len(new_rows) == count:
                        incremental_rows = new_rows
                if incremental_rows is None:
                    snapshot = self._conn.execute(
                        "SELECT seq, content FROM conversation_turns"
                        " WHERE owner_principal = ? ORDER BY seq ASC",
                        (principal,),
                    ).fetchall()
            # Store lock released: judgement/segment/writer work
            # below touches only the snapshot, never the shared
            # connection.
            if incremental_rows is not None:
                index.add_documents(
                    [
                        {"doc_id": str(int(r[0])),
                         "group_id": str(int(r[0])),
                         "title": "", "body": stored_content(r[1])}
                        for r in incremental_rows
                    ],
                    fingerprint,
                    meta_extra={"watermark_seq": max_seq,
                                "documents": count},
                )
            else:
                assert snapshot is not None
                index.rebuild(
                    (
                        {"doc_id": str(int(r[0])),
                         "group_id": str(int(r[0])),
                         "title": "", "body": stored_content(r[1])}
                        for r in snapshot
                    ),
                    fingerprint,
                    meta_extra={"watermark_seq": max_seq},
                )
            return index, count

    def warm_tantivy_indexes(self, max_owners: int = 32) -> bool:
        """Background-build tantivy indexes for known owners.

        Single-flight daemon thread, returns immediately: the
        cold rebuild (tantivy_build_ms=251122 at 500k rows, run
        53314108802) must not land on the first user search nor
        block the first screen. Owners are bounded; a library
        with more owners warms the largest first and the rest
        still ensure lazily on first search, exactly as before.
        Failure is logged, never raised into startup.
        """
        thread = self._tantivy_warm_thread
        if thread is not None and thread.is_alive():
            return False

        def _warm() -> None:
            try:
                assert self._conn is not None
                with self._lock:
                    owners = [
                        str(row[0])
                        for row in self._conn.execute(
                            "SELECT owner_principal FROM "
                            "conversation_turns "
                            "WHERE owner_principal <> '' "
                            "GROUP BY owner_principal "
                            "ORDER BY COUNT(*) DESC LIMIT ?",
                            (max(1, int(max_owners)),),
                        ).fetchall()
                    ]
                for owner in owners:
                    try:
                        self._ensure_tantivy_index(owner)
                    except Exception:  # noqa: BLE001 - warmup only
                        logger.warning(
                            "tantivy warmup failed for owner",
                            exc_info=True)
            except Exception:  # noqa: BLE001 - warmup only
                logger.warning("tantivy warmup failed", exc_info=True)

        thread = threading.Thread(
            target=_warm, name="jarvis-tantivy-warmup", daemon=True)
        self._tantivy_warm_thread = thread
        thread.start()
        return True

    def _tantivy_search(
        self, principal: str, text: str, limit: int, offset: int
    ) -> Optional[Dict[str, Any]]:
        """tantivy 会话检索（按 owner 物理隔离）；不可用返回 None 降级。

        SQLite 唯一账本：索引派生可重建。指纹（行数/最大 seq/
        总长）与账本不一致时——只有新增行走增量追加（水位
        seq 之后），删除/改写走整 owner 重建，不留幽灵命中。
        候选回 SQLite 按 owner 精确等值再过滤，排序保持既有
        seq 降序契约。
        """
        assert self._conn is not None
        try:
            index, count = self._ensure_tantivy_index(principal)
            # 会话搜索是子串口径：词间 AND（同 FTS5 降级面），
            # 不能用知识库的 OR 召回——否则多词查询 total 膨胀
            # 为任一词的命中并集（CI 53233898245 shard13）。
            hits, total = index.search(
                text, limit=offset + limit, require_all_terms=True,
                max_limit=max(1000, offset + limit))
        except FullTextUnavailable as exc:
            logger.warning(
                "conversation tantivy unavailable, FTS5 fallback: %s", exc)
            return None
        seqs = []
        for doc_id, _score in hits:
            try:
                seqs.append(int(doc_id))
            except (TypeError, ValueError):
                continue
        # Deep-offset bound (database-93dee95f89a3): the old
        # fetch pulled wide rows for every candidate up to
        # offset+limit (IN list grows with offset, past the
        # SQLite variable limit at deep pages) then sliced
        # 20. Order is seq DESC, so sort the int seqs first
        # and fetch only the page; ghost/missing rows (index
        # fingerprint should prevent them) backfill from the
        # next chunk so page shape is unchanged.
        seqs.sort(reverse=True)
        page = []
        cursor = offset
        # Page fetch touches the shared connection: store lock
        # for this bounded read only, never for the rebuild
        # above (database-be18809b773f).
        with self._lock:
            while len(page) < limit and cursor < len(seqs):
                chunk = seqs[cursor:cursor + (limit - len(page))]
                cursor += len(chunk)
                placeholders = ", ".join("?" for _ in chunk)
                page.extend(self._conn.execute(
                    "SELECT seq, principal_id, turn, role, content, "
                    "created_at FROM conversation_turns"
                    f" WHERE seq IN ({placeholders})"
                    " AND owner_principal = ? ORDER BY seq DESC",
                    [*chunk, principal],
                ).fetchall())
        page = page[:limit]
        results = [
            {
                "session_id": _session_id_from_key(
                    stored_label(principal_id, 512), principal),
                "turn": stored_turn(turn),
                "role": stored_role(role),
                "snippet": _snippet(content, text),
                "created_at": stored_epoch(created_at),
            }
            for _seq, principal_id, turn, role, content, created_at in page
        ]
        return {
            "results": results,
            "count": len(results),
            "total": int(total),
            "has_more": offset + len(results) < int(total),
            "limit": limit,
            "offset": offset,
            "mode": "tantivy-bigram",
            "degraded": False,
            "ready": True,
            "indexed": count,
            "index_total": count,
            "notice": "",
        }


    def search(
        self,
        principal: Optional[str],
        query: str,
        limit: int = 20,
        offset: int = 0,
        known_principals: Sequence[str] = (),
        _limit_cap: int = 200,
    ) -> Dict[str, Any]:
        """在当前账号的会话里全文搜索消息（tantivy 优先，降级 FTS5/扫描并明说）。

        ``_limit_cap`` is gateway-internal only
        (database-93dee95f89a3): merged-owner search must fetch
        offset+limit candidates per owner in ONE search instead
        of re-scanning per 200-row page; the public page cap
        stays 200 for every caller that does not pass it.
        """
        # search-check-b：入口形状先判定（search_value 唯一权威）。
        # 垃圾 query 读空、垃圾 limit/offset 钳制不崩；垃圾
        # principal 绝不归一成空再放大为全账号搜索（fail-closed
        # 空结果），只有显式 None 才是旧口径全账号。
        text = search_query_or_none(query) or ""
        if type(_limit_cap) is int and _limit_cap > 200:
            cap = min(_limit_cap, 100000)
            limit_i = (max(1, min(cap, limit))
                       if type(limit) is int else 20)
        else:
            limit_i = search_limit(limit, default=20, high=200)
        offset_i = search_offset(offset)
        if principal is not None and search_identity_or_none(
                normalize_principal(principal)) is None:
            text = ""
        status = self.search_status()
        match = _fts_query(text) if text else None
        if not text:
            return {
                "results": [],
                "count": 0,
                "total": 0,
                "has_more": False,
                "limit": limit_i,
                "offset": offset_i,
                "mode": "empty",
                "degraded": False,
                "ready": status["ready"],
                "indexed": status["indexed"],
                "index_total": status["index_total"],
                "notice": "",
            }

        # MEM-007：账号边界 = 精确 owner_principal 等值；绝不再用
        # ``instr(principal_id, prefix)=1``（prefix 会命中 prefix-child）。
        principal = normalize_principal(principal) or None
        if principal:
            self._backfill_owner_principals(known_principals)
            owner_clause = "t.owner_principal = ?"
            owner_params: List[Any] = [principal]
        else:
            owner_clause = "1 = 1"
            owner_params = []

        # Deep pages go straight to scan (database-93dee95f89a3):
        # tantivy score top-(offset+limit) + doc fetch per
        # candidate was p95 4704.6ms at offset 10000/500k rows
        # (run 53283430830) and the FTS5 window-count join over
        # the 500k hit set was p95 11099.2ms (run 53284467847),
        # while scan deep was 704.2/999.8ms in the same runs --
        # one bounded pass, exact seq order, page-only fetch.
        # Past 1000 candidates scan is the fastest honest face;
        # degraded + notice say so, never a fake indexed claim.
        deep_page = limit_i + offset_i > 1000
        if principal and match is not None and not deep_page:
            tantivy_result = self._tantivy_search(
                principal, text, limit_i, offset_i)
            if tantivy_result is not None:
                return tantivy_result
        use_fts = (not deep_page and self._fts_available
                   and match is not None and status["indexed"] > 0)
        if use_fts:
            mode = "fts5-bigram"
            # FTS5 的 MATCH 左侧必须是表名本身（不能是别名），所以索引表不取别名。
            where = f"conversation_fts MATCH ? AND {owner_clause}"
            params: List[Any] = [match, *owner_params]
            notice = ""
            if not status["ready"]:
                percent = (
                    int(status["indexed"] * 100 / status["index_total"])
                    if status["index_total"]
                    else 0
                )
                notice = (
                    f"历史搜索索引正在建立（已完成 {percent}%），"
                    "结果可能不完整，完成后会自动变快。"
                )
        else:
            mode = "scan"
            scan_sql, scan_param = _scan_match(text)
            where = f"{owner_clause} AND {scan_sql}"
            params = [*owner_params, scan_param]
            if deep_page and match is not None:
                notice = "深分页改用逐行扫描定位，会变慢。"
            elif not self._fts_available:
                notice = SCAN_DEGRADED_NOTICE
            elif match is None:
                notice = SHORT_QUERY_NOTICE
            else:
                notice = "搜索索引尚未建立，本次改为逐行扫描，会变慢。"

        join = (
            "FROM conversation_fts JOIN conversation_turns t "
            "ON t.seq = conversation_fts.rowid"
            if use_fts
            else "FROM conversation_turns t"
        )
        with self._lock:
            try:
                total, rows = self._run_search(
                    join, where, params, limit_i, offset_i,
                    partition=not use_fts)
            except sqlite3.Error as exc:
                if not use_fts:
                    raise ConversationStoreError(
                        "搜索对话历史失败"
                        + describe_storage_failure(exc, self._db_path).removeprefix("无法写入")
                    ) from exc
                # 索引查询失败（索引表损坏/被删）：降级扫描，不能给用户 500。
                self._fts_error = str(exc)
                use_fts = False
                mode = "scan"
                notice = "搜索索引查询失败，本次降级为逐行扫描，会明显变慢。"
                join = "FROM conversation_turns t"
                scan_sql, scan_param = _scan_match(text)
                where = f"{owner_clause} AND {scan_sql}"
                params = [*owner_params, scan_param]
                total, rows = self._run_search(
                    join, where, params, limit_i, offset_i,
                    partition=True
                )

        results = [
            {
                "session_id": _session_id_from_key(
                    stored_label(principal_id, 512), principal),
                "turn": stored_turn(turn),
                "role": stored_role(role),
                "snippet": _snippet(content, text),
                "created_at": stored_epoch(created_at),
            }
            for _seq, principal_id, turn, role, content, created_at in rows
        ]
        return {
            "results": results,
            "count": len(results),
            "total": total,
            "has_more": offset_i + len(results) < total,
            "limit": limit_i,
            "offset": offset_i,
            "mode": mode,
            "degraded": mode != "fts5-bigram",
            "ready": status["ready"],
            "indexed": status["indexed"],
            "index_total": status["index_total"],
            "notice": notice,
        }

    # ------------------------------------------------------------------ #
    # G5 (A10) 共享话题：多 Bot 参与者 + 交接事件
    # ------------------------------------------------------------------ #
    #: 共享话题参与者上限与单条发言上限（网关层同样校验，这里是最后一道）。
    SHARED_THREAD_MAX_PARTICIPANTS = 20
    SHARED_THREAD_MAX_MESSAGE_CHARS = 8000

    #: E11（2026-12-10）：无法判定归属的老话题落入的隔离区 owner 值，
    #: 与记忆库 ``src/gateway/account_memory.py`` 的 ``_UNASSIGNED_OWNER``
    #: 同口径——它不是账号、不出现在任何人的 self/subtree 列表里，只
    #: 有根账号能通过 ``include_unassigned=True`` 查看处置。
    SHARED_THREAD_UNASSIGNED_OWNER = "__unassigned__"

    @staticmethod
    def _clean_participants(bot_names: Sequence[Any]) -> List[str]:
        """清洗参与者名单：去空、去重、保序；不合规时抛错（不静默截断）。"""
        seen: set[str] = set()
        cleaned: List[str] = []
        if type(bot_names) not in (list, tuple) or len(bot_names) > 1000:
            raise ConversationStoreError("参与 Bot 的名字不能为空。")
        for raw in bot_names:
            name = shared_bot_name_or_none(raw)
            if not name:
                raise ConversationStoreError("参与 Bot 的名字不能为空。")
            if name in seen:
                continue
            seen.add(name)
            cleaned.append(name)
        if not cleaned:
            raise ConversationStoreError("共享话题至少需要一个参与 Bot。")
        if len(cleaned) > ConversationStore.SHARED_THREAD_MAX_PARTICIPANTS:
            raise ConversationStoreError(
                f"共享话题最多 {ConversationStore.SHARED_THREAD_MAX_PARTICIPANTS} 个参与 Bot。"
            )
        return cleaned

    @staticmethod
    def _shared_thread_view(row: Tuple[Any, ...]) -> Dict[str, Any]:
        thread_id, title, participants_json, active_bot, owner, created_at, updated_at = row
        participants = shared_participants_or_empty(participants_json)
        created = stored_epoch(created_at)
        updated = stored_epoch(updated_at)
        # Thread check c: updated before created presented an
        # inconsistent timeline; never earlier than creation.
        if created and updated < created:
            updated = created
        return {
            "thread_id": shared_thread_id_or_none(thread_id) or "",
            "title": stored_shared_title(title),
            "participants": participants,
            "active_bot": stored_shared_active_bot(active_bot, participants),
            "owner": stored_shared_owner(owner),
            "created_at": created,
            "updated_at": updated,
        }

    @staticmethod
    def _shared_thread_visible(
        owner: str,
        principals: Optional[Sequence[Any]],
        include_unassigned: bool,
    ) -> bool:
        """E11：话题归属可见性——owner 在调用方可见范围（本人 + 子树）
        内，或为仅根可见的 ``__unassigned__`` 隔离区行。``principals``
        为空即无人可见（fail-closed；路由层恒传调用方可见范围）。"""
        owner = stored_shared_owner(owner)
        if owner and owner in shared_visible_principals(principals):
            return True
        return bool(
            shared_include_unassigned(include_unassigned)
            and owner == ConversationStore.SHARED_THREAD_UNASSIGNED_OWNER
        )

    def _shared_thread_row(self, thread_id: str) -> Optional[Tuple[Any, ...]]:
        assert self._conn is not None
        return self._conn.execute(
            "SELECT thread_id, title, participants, active_bot, owner, created_at, "
            "updated_at FROM shared_threads WHERE thread_id = ?",
            (shared_thread_id_or_none(thread_id) or "",),
        ).fetchone()

    def _visible_shared_thread_row(
        self,
        thread_id: str,
        principals: Optional[Sequence[Any]],
        include_unassigned: bool,
    ) -> Optional[Tuple[Any, ...]]:
        """E11：只返回调用方可见的话题行；不存在与不可见一律返回 None
       （调用方按“找不到”处理，与不存在同形）。"""
        row = self._shared_thread_row(thread_id)
        if row is None:
            return None
        if not self._shared_thread_visible(
            self._shared_thread_view(row)["owner"],
            principals,
            include_unassigned,
        ):
            return None
        return row

    def _shared_thread_messages(
            self, thread_id: str,
            participants: Any = None) -> List[Dict[str, Any]]:
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT seq, bot_name, role, kind, content, created_at FROM ("
            "SELECT seq, bot_name, role, kind, content, created_at "
            "FROM shared_thread_messages WHERE thread_id = ? "
            "ORDER BY seq DESC LIMIT 1000) ORDER BY seq ASC",
            (shared_thread_id_or_none(thread_id) or "",),
        ).fetchall()
        return [stored_shared_message(row, participants)
                for row in rows]

    @observe("conversation.shared_thread.create")
    @audited("v10.shared_thread.create", module="src.ai.conversation_store")
    def create_shared_thread(
        self, title: str, bot_names: Sequence[Any], owner: str = ""
    ) -> Dict[str, Any]:
        """新建共享话题：参与者名单落盘，当前负责 Bot 为名单首位。

        E11：归属写死为调用方 principal（路由层传令牌主体）；未传时
        落 ``__unassigned__`` 隔离区，仅根可见处置，绝不猜测归属。
        """
        clean_title = chat_label_or_none(title, 200)
        if clean_title is None:
            raise ConversationStoreError("共享话题标题最多 200 个字符。")
        clean_title = clean_title or "共享话题"
        participants = self._clean_participants(bot_names)
        clean_owner = (
            shared_owner_or_none(owner)
            or self.SHARED_THREAD_UNASSIGNED_OWNER
        )
        thread_id = f"shared-{uuid.uuid4().hex[:16]}"
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO shared_threads "
                    "(thread_id, title, participants, active_bot, owner) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        thread_id,
                        clean_title,
                        json.dumps(participants, ensure_ascii=False),
                        participants[0],
                        clean_owner,
                    ),
                )
                self._conn.commit()
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc
            row = self._shared_thread_row(thread_id)
        assert row is not None
        view = self._shared_thread_view(row)
        view["messages"] = []
        return view

    def get_shared_thread(
        self,
        thread_id: str,
        principals: Optional[Sequence[Any]] = None,
        include_unassigned: bool = False,
    ) -> Dict[str, Any]:
        """读一个共享话题（含全部消息与交接事件）；不存在或调用方不可
        见时抛错（两者同形，路由层一律按 404 回）。"""
        with self._lock:
            row = self._visible_shared_thread_row(
                thread_id, principals, include_unassigned
            )
            if row is None:
                raise ConversationStoreError(
                    f"找不到共享话题「{shared_thread_id_or_none(thread_id) or ''}」。"
                )
            view = self._shared_thread_view(row)
            view["messages"] = self._shared_thread_messages(
                thread_id, view["participants"])
        return view

    def list_shared_threads(
        self,
        principals: Optional[Sequence[Any]] = None,
        include_unassigned: bool = False,
    ) -> List[Dict[str, Any]]:
        """按创建时间倒序列出调用方可见的共享话题（不含消息正文，只含
        条数）。E11：只返回 owner 在调用方可见范围内的行；老话题所在
        的 ``__unassigned__`` 隔离区只在 include_unassigned（仅根）
        时返回，成员列表里绝不出现他人话题。"""
        with self._lock:
            visible = sorted(shared_visible_principals(principals))
            # Thread check b/c: judged-epoch order -- text/blob/
            # future created_at sorted ahead of every real row
            # (SQLite type order) and crowded the LIMIT.  The
            # bound matches stored_epoch (now + clock skew);
            # the old 2100 bound let tomorrow-dated rows crowd
            # real rows out of the fetch though views read 0.
            epoch_bound = time.time() + 300
            order = (
                "ORDER BY CASE WHEN typeof(created_at) IN "
                "('integer','real') AND created_at >= 0 AND "
                "created_at <= ? THEN created_at ELSE 0 "
                "END DESC, thread_id DESC")
            cols = ("SELECT thread_id, title, participants, "
                    "active_bot, owner, created_at, updated_at "
                    "FROM shared_threads WHERE ")
            params: List[Any] = []
            if visible:
                placeholders = ",".join("?" * len(visible))
                where = f"owner IN ({placeholders})"
                params.extend(visible)
            else:
                where = "1=0"
            if shared_include_unassigned(include_unassigned):
                where = f"({where} OR owner = ?)"
                params.append(self.SHARED_THREAD_UNASSIGNED_OWNER)
            rows = list(self._conn.execute(
                f"{cols}{where} {order} LIMIT 1000",
                [*params, epoch_bound]).fetchall())
            if visible:
                # Stored owner variants (human:alice / padded /
                # NBSP / multi-space) are get-visible via
                # judgement but missed the IN list; bounded
                # candidate scan, visibility re-judged.
                # Share-check-c: NFD and the other Zs spellings
                # (em/thin/narrow/ogham/medium spaces) were
                # get-visible yet list-invisible -- the LIKE/
                # instr predicate enumerated only two spaces.
                # Any non-canonical owner row is a candidate;
                # re-judgement below is the only visibility
                # decision, the scan bound is the crowding cap.
                placeholders = ",".join("?" * len(visible))
                rows += self._conn.execute(
                    f"{cols}typeof(owner) = 'text' AND "
                    f"owner NOT IN ({placeholders}) AND "
                    "owner <> ? AND length(owner) <= 4096 "
                    f"{order} LIMIT 10000",
                    [*visible, self.SHARED_THREAD_UNASSIGNED_OWNER,
                     epoch_bound]).fetchall()
            views = []
            seen_ids = set()
            for row in rows:
                view = self._shared_thread_view(row)
                # Phantom rows: a garbage/spaced stored id lists
                # under a cleaned id get can never reach.
                if not view["thread_id"] \
                        or view["thread_id"] != row[0] \
                        or view["thread_id"] in seen_ids:
                    continue
                if not self._shared_thread_visible(
                        view["owner"], principals, include_unassigned):
                    continue
                seen_ids.add(view["thread_id"])
                count = self._conn.execute(
                    "SELECT COUNT(*) FROM shared_thread_messages "
                    "WHERE thread_id = ?",
                    (view["thread_id"],),
                ).fetchone()[0]
                view["message_count"] = int(count) \
                    if type(count) is int and count >= 0 else 0
                views.append(view)
            views.sort(
                key=lambda v: (v["created_at"], v["thread_id"]),
                reverse=True)
        return views[:1000]

    @observe("conversation.shared_thread.append_message")
    @audited("v10.shared_thread.message", module="src.ai.conversation_store")
    def append_shared_message(
        self,
        thread_id: str,
        bot_name: str,
        text: str,
        principals: Optional[Sequence[Any]] = None,
        include_unassigned: bool = False,
    ) -> Dict[str, Any]:
        """参与者 Bot 在共享话题里发言；非参与者一律拒绝（不写库）。

        E11：话题不存在或调用方不可见时一律按“找不到”拒绝，与不存在
        同形；绝不向无权调用方透露话题存在。
        """
        clean_text = chat_content_or_none(text)
        if clean_text is None or not clean_text.strip():
            raise ConversationStoreError("发言内容不能为空。")
        if len(clean_text) > self.SHARED_THREAD_MAX_MESSAGE_CHARS:
            raise ConversationStoreError(
                f"单条发言最多 {self.SHARED_THREAD_MAX_MESSAGE_CHARS} 个字符。"
            )
        clean_bot = shared_bot_name_or_none(bot_name)
        if not clean_bot:
            raise ConversationStoreError("发言 Bot 的名字不能为空。")
        with self._lock:
            try:
                row = self._visible_shared_thread_row(
                    thread_id, principals, include_unassigned
                )
                if row is None:
                    raise ConversationStoreError(
                        f"找不到共享话题「{shared_thread_id_or_none(thread_id) or ''}」。"
                    )
                view = self._shared_thread_view(row)
                if clean_bot not in view["participants"]:
                    raise ConversationStoreError(
                        f"「{clean_bot}」不是本话题的参与 Bot，不能发言。"
                    )
                cursor = self._conn.execute(
                    "INSERT INTO shared_thread_messages "
                    "(thread_id, bot_name, role, kind, content) "
                    "VALUES (?, ?, 'bot', 'message', ?)",
                    (view["thread_id"], clean_bot, clean_text),
                )
                self._conn.execute(
                    "UPDATE shared_threads SET updated_at = "
                    "strftime('%s', 'now') WHERE thread_id = ?",
                    (view["thread_id"],),
                )
                self._conn.commit()
                seq = int(cursor.lastrowid)
            except ConversationStoreError:
                raise
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc
            created = self._conn.execute(
                "SELECT created_at FROM shared_thread_messages WHERE seq = ?",
                (seq,),
            ).fetchone()
        return {
            "seq": seq,
            "bot_name": clean_bot,
            "role": "bot",
            "kind": "message",
            "content": clean_text,
            "created_at": float(created[0]) if created and created[0] else 0,
        }

    @observe("conversation.shared_thread.handoff")
    @audited("v10.shared_thread.handoff", module="src.ai.conversation_store")
    def handoff_shared_thread(
        self,
        thread_id: str,
        to_bot: str,
        principals: Optional[Sequence[Any]] = None,
        include_unassigned: bool = False,
    ) -> Dict[str, Any]:
        """把话题的当前负责 Bot 交接给另一位参与者。

        交接不是静默改写：同一事务里写一行 kind='event' 的交接事件进
        话题历史（服务端生成交接句），再更新 active_bot；读回话题时
        事件与发言在同一时间线里可见。

        E11：话题不存在或调用方不可见时一律按“找不到”拒绝，与不存在
        同形。
        """
        clean_to = shared_bot_name_or_none(to_bot) or ""
        if not clean_to:
            raise ConversationStoreError("交接目标 Bot 的名字不能为空。")
        with self._lock:
            try:
                row = self._visible_shared_thread_row(
                    thread_id, principals, include_unassigned
                )
                if row is None:
                    raise ConversationStoreError(
                        f"找不到共享话题「{shared_thread_id_or_none(thread_id) or ''}」。"
                    )
                view = self._shared_thread_view(row)
                if clean_to not in view["participants"]:
                    raise ConversationStoreError(
                        f"「{clean_to}」不是本话题的参与 Bot，不能接手。"
                    )
                from_bot = view["active_bot"]
                if clean_to == from_bot:
                    raise ConversationStoreError(
                        f"「{clean_to}」已经是当前负责 Bot，无需交接。"
                    )
                # Thread check c: ghost active_bot reads empty;
                # never fabricate a handoff from an empty bot.
                event_text = (
                    f"话题已从「{from_bot}」交接给「{clean_to}」。"
                    if from_bot else
                    f"话题已交接给「{clean_to}」。")
                self._conn.execute(
                    "INSERT INTO shared_thread_messages "
                    "(thread_id, bot_name, role, kind, content) "
                    "VALUES (?, ?, 'event', 'event', ?)",
                    (view["thread_id"], clean_to, event_text),
                )
                self._conn.execute(
                    "UPDATE shared_threads SET active_bot = ?, updated_at = "
                    "strftime('%s', 'now') WHERE thread_id = ?",
                    (clean_to, view["thread_id"]),
                )
                self._conn.commit()
            except ConversationStoreError:
                raise
            except (sqlite3.Error, OSError) as exc:
                raise ConversationStoreError(
                    self._write_failure_message(exc)
                ) from exc
            updated = self.get_shared_thread(
                thread_id, principals, include_unassigned
            )
        updated["handoff"] = {
            "from_bot": from_bot,
            "to_bot": clean_to,
            "event": event_text,
        }
        return updated

    # ------------------------------------------------------------------ #
    # 观测
    # ------------------------------------------------------------------ #
    def stats(self) -> Dict[str, Any]:
        """返回存储统计（含各主体的轮数分布）。"""
        with self._lock:
            total = self._conn.execute("SELECT COUNT(*) FROM conversation_turns").fetchone()[0]
            principals = self._conn.execute(
                "SELECT principal_id, COUNT(DISTINCT turn) FROM conversation_turns "
                "GROUP BY principal_id ORDER BY principal_id LIMIT 10000"
            ).fetchall()
        judged: Dict[str, int] = {}
        for principal_id, turns in principals:
            name = chat_principal_or_none(principal_id)
            if name and type(turns) is int and turns >= 0:
                # Shadow spellings are one principal: sum.
                if name in judged or len(judged) < 1000:
                    judged[name] = judged.get(name, 0) + turns
        return {
            "total_turns": total if type(total) is int and total >= 0 else 0,
            "principals": judged,
        }


# ---------------------------------------------------------------------- #
# 全局单例（对齐 audit kernel 的 get_audit_store）
# ---------------------------------------------------------------------- #
_conversation_store: Optional[ConversationStore] = None
#: 冷会话构造已并发化，多个线程会同时首次调用这里。不加锁时每个线程都去
#: 打开同一个 sqlite 库（PRAGMA/journal_mode），实测直接撞出
#: ``database is locked``，并留下多个未关闭的连接。
_store_lock = threading.Lock()


# Singleton getter, called several times per history read: an
# INFO EXIT line per call paid a synchronous multi-process
# file-log append (lock file + makedirs + redaction) on the
# mount path (database-a05b79bc5eea stack sample: ~7ms/read).
# DEBUG keeps ENTER/EXIT available, ERROR and the recent-traces
# ring buffer are unchanged.
@observe("conversation.get_conversation_store", level=logging.DEBUG)
def get_conversation_store() -> ConversationStore:
    """获取或创建全局会话存储实例（线程安全，只打开一次）。

    打开失败时先写 ``evt=db.open.failed subsystem=conversation_store``（带路径与
    sqlite 原文）再抛出：否则日志里只有一句 ``file is not a database``，看不出
    是哪个库坏了。
    """
    global _conversation_store
    if _conversation_store is None:
        with _store_lock:
            if _conversation_store is None:
                try:
                    store = ConversationStore()
                except Exception as exc:
                    try:
                        from ..observability import boot_report

                        boot_report.record_db_open_failure(
                            "conversation_store",
                            _default_db_path(),
                            exc,
                            action=(
                                "degraded: 多轮对话历史不可用；修复数据目录写权限、"
                                "隔离/重建损坏库后重启"
                            ),
                        )
                    except Exception:  # noqa: BLE001 - 日志失败不能掩盖原始异常
                        pass
                    raise
                _conversation_store = store
    return _conversation_store
