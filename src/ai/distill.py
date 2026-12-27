"""提示蒸馏一期（S3-3 DISTILL 线，第三季规格第十节 + 第七节「蒸馏一期」）。

既定裁定：一期不做真微调——把老师（主脑模型，Claude 优先、无 Key 时
DeepSeek v4-pro 顶上）处理过的优质问答沉淀为**范例库**，V9 轻档调用
学生（DeepSeek flash）时按任务类别检索 Top-K 范例，作为 few-shot
上下文注入 prompt。零训练成本：本模块不调用任何外部训练/老师 API；
范例来源只有既有记录面（会话/任务记录）的沉淀与手工种子。真微调与
考试门在 S3-4，本模块只留评测钩子接口位（DistillEvaluator 空实现）。

入库两道关（顺序写死，红线）：
1. 数据分级过滤：敏感级（sensitive）**永不进库**——ingest 直接拒绝，
   不落任何字段；分级标记缺失的来源按内部级（internal）处理并留痕
   （classification_assumed=True）。
2. 脱敏：凭据/密钥/个人信息模式清洗。口径复用 TEACH2 收口
   （src/tasks/teach.py 的 redact_text）：被清洗的原文不落任何可还原
   片段，只在范例上留 {redacted, length, sha256} 完整性留痕与清洗
   计数；正文中的命中片段替换为占位符。

机主面在 src/gateway/distill.py（Owner-only：列表抽检 / 按 id 真删）。
删除即真删：DELETE 物理删除行，不留影子/墓碑。
"""

from __future__ import annotations

import logging
import os
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.tasks.teach import redact_text
from src.common.pagination import clamp_page
from src.common.prompt_value import prompt_flag, prompt_mapping, prompt_text
from src.common.singleton import LazySingleton
from src.common.sqlite_store import SqliteCloseMixin, open_sqlite_schema

logger = logging.getLogger(__name__)

DISTILL_ENV_VAR = "JARVIS_DISTILL_DB"

# ── 数据分级 ─────────────────────────────────────────────────────
LEVEL_PUBLIC = "public"
LEVEL_INTERNAL = "internal"
LEVEL_SENSITIVE = "sensitive"

_LEVEL_ALIASES = {
    "public": LEVEL_PUBLIC, "公开": LEVEL_PUBLIC, "external": LEVEL_PUBLIC,
    "internal": LEVEL_INTERNAL, "内部": LEVEL_INTERNAL, "内部级": LEVEL_INTERNAL,
    "confidential": LEVEL_INTERNAL,
    "sensitive": LEVEL_SENSITIVE, "敏感": LEVEL_SENSITIVE, "敏感级": LEVEL_SENSITIVE,
    "secret": LEVEL_SENSITIVE, "机密": LEVEL_SENSITIVE,
}


def normalize_level(value: Any) -> Optional[str]:
    """分级标记归一；无法识别/缺失返回 None（调用方按内部级处理并留痕）。"""
    if value is None:
        return None
    return _LEVEL_ALIASES.get(str(value).strip().lower())


# ── 范例分类（可扩展：新增类别只往这里加，旧数据不受影响） ──────
CATEGORY_BRIEFING = "briefing"        # 简报
CATEGORY_EMAIL_DRAFT = "email_draft"  # 邮件草稿
CATEGORY_SUMMARY = "summary"          # 资料摘要
CATEGORY_OTHER = "other"              # 其他

CATEGORY_LABELS = {
    CATEGORY_BRIEFING: "简报",
    CATEGORY_EMAIL_DRAFT: "邮件草稿",
    CATEGORY_SUMMARY: "资料摘要",
    CATEGORY_OTHER: "其他",
}
CATEGORIES = tuple(CATEGORY_LABELS.keys())

_BRIEFING_WORDS = ("简报", "日报", "周报", "晨报", "briefing", "daily brief")
_EMAIL_WORDS = ("邮件", "写信", "回信", "email", "mail", "draft a reply", "回复客户")
_SUMMARY_WORDS = ("摘要", "总结", "概括", "提炼", "归纳", "summarize", "summarise",
                  "summary", "tl;dr", "tldr")


def _judge(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """判定唯一权威是双引擎 TS 核心（IPC
    ai.distill_retrieval，291批 A）；本模块只探针
    提取 typed facts，核心不可用 fail-closed。
    分级/脱敏不在此核内，仍是 Python 安全面。"""
    from src.dual_engine import ai_distill_retrieval_judgement as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def _classify_facts(text: Any) -> Dict[str, Any]:
    lowered = str(text or "").lower()
    return {
        "email": [w in lowered for w in _EMAIL_WORDS],
        "briefing": [w in lowered for w in _BRIEFING_WORDS],
        "summary": [w in lowered for w in _SUMMARY_WORDS],
    }


def classify_text(text: str) -> str:
    """按问题文本粗分任务类别（判定在 TS 核心）。"""
    verdict = _judge("classify", {"classify": _classify_facts(text)})
    return str(verdict["category"])


def normalize_category(value: Any, *, fallback_text: str = "") -> str:
    if value is None:
        verdict = _judge("normalize_category", {
            "value_none": True, "code_index": -1, "label_eq": None,
            "classify": _classify_facts(fallback_text),
        })
        return str(verdict["category"])
    stripped = str(value).strip()
    codes = list(CATEGORY_LABELS)
    code_index = codes.index(stripped) if stripped in CATEGORY_LABELS else -1
    if code_index >= 0:
        str(value).strip()  # old return-value probe, same order
        verdict = _judge("normalize_category", {
            "value_none": False, "code_index": code_index,
            "label_eq": None, "classify": None,
        })
        return str(verdict["category"])
    label_eq: List[bool] = []
    for label in CATEGORY_LABELS.values():
        matched = str(value).strip() == label
        label_eq.append(matched)
        if matched:
            break
    label_eq.extend([False] * (len(codes) - len(label_eq)))
    verdict = _judge("normalize_category", {
        "value_none": False, "code_index": -1, "label_eq": label_eq,
        "classify": None if any(label_eq)
        else _classify_facts(fallback_text),
    })
    return str(verdict["category"])


# ── 脱敏（第二道关） ─────────────────────────────────────────────
REDACTED_PLACEHOLDER = "[已脱敏]"

_SECRET_PATTERNS: Sequence[Tuple[str, "re.Pattern[str]"]] = (
    ("api_key", re.compile(r"\b(?:sk|pk)-[A-Za-z0-9_-]{8,}\b")),
    ("api_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("api_key", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("api_key", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b")),
    ("bearer", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{10,}")),
    ("credential_kv", re.compile(
        r"(?i)(password|passwd|pwd|api[_-]?key|secret|token|密码|密钥|口令)"
        r"\s*[:=：]\s*\S+")),
    # local-part = RFC 5322 atext 全集（花括号形态 {@A.AC 不得漏）；
    # 不加前导 \b：{ 是非词字符，\b 会挡住这类地址。见 redaction v6。
    ("email", re.compile(
        r"[\w!#$%&'*+\-/=?^`{|}~]+"
        r"(?:\.[\w!#$%&'*+\-/=?^`{|}~]+)*"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("id_card", re.compile(r"\b\d{17}[\dXx]\b")),
    ("bank_card", re.compile(r"\b\d{16,19}\b")),
    ("phone", re.compile(r"(?<!\d)(?:\+?86[\s-]?)?1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}(?!\d)")),
    ("phone", re.compile(r"\+852[\s-]?\d{4}[\s-]?\d{4}")),
)


def sanitize_text(text: str) -> Tuple[str, int]:
    """清洗一段文本中的凭据/密钥/个人信息模式。

    返回 (清洗后文本, 命中处数)。命中片段整体替换为占位符，不保留
    首尾字符或任何可还原片段（与 TEACH2 redact 口径一致）。
    """
    cleaned = str(text or "")
    hits = 0
    for _kind, pattern in _SECRET_PATTERNS:
        cleaned, n = pattern.subn(REDACTED_PLACEHOLDER, cleaned)
        hits += n
    return cleaned, hits


# ── 范例库存储 ───────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS distill_examples (
    example_id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    teacher TEXT NOT NULL DEFAULT '',
    source_kind TEXT NOT NULL DEFAULT '',
    source_id TEXT NOT NULL DEFAULT '',
    classification TEXT NOT NULL,
    classification_assumed INTEGER NOT NULL DEFAULT 0,
    redactions INTEGER NOT NULL DEFAULT 0,
    origin_trace TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_distill_category ON distill_examples(category);
"""


def default_distill_db() -> str:
    override = os.environ.get(DISTILL_ENV_VAR)
    if override:
        return override
    from src.tasks.routines import default_routines_db

    base = default_routines_db()
    return os.path.join(os.path.dirname(os.path.abspath(base)), "distill.db")


class DistillError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class ExampleStore(SqliteCloseMixin):
    """范例库（SQLite）。删除是物理 DELETE，不留影子行。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(db_path or default_distill_db())
        self._lock, self._conn = open_sqlite_schema(self._db_path, _SCHEMA)

    @property
    def db_path(self) -> str:
        return self._db_path

    def _insert(self, row: Dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO distill_examples (example_id, category, question,"
                " answer, teacher, source_kind, source_id, classification,"
                " classification_assumed, redactions, origin_trace, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    row["example_id"], row["category"], row["question"],
                    row["answer"], row["teacher"], row["source_kind"],
                    row["source_id"], row["classification"],
                    1 if row["classification_assumed"] else 0,
                    int(row["redactions"]), row["origin_trace"],
                    float(row["created_at"]),
                ),
            )
            self._conn.commit()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        item = dict(row)
        item["classification_assumed"] = bool(item["classification_assumed"])
        item["category_label"] = CATEGORY_LABELS.get(item["category"], item["category"])
        return item

    def get(self, example_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM distill_examples WHERE example_id = ?",
                (str(example_id),),
            ).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def list_examples(
        self, *, category: Optional[str] = None, limit: int = 100, offset: int = 0
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM distill_examples"
        params: List[Any] = []
        if category:
            query += " WHERE category = ?"
            params.append(category)
        query += " ORDER BY created_at ASC, example_id ASC LIMIT ? OFFSET ?"
        params += list(clamp_page(limit, offset, max_limit=100000))
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def count(self, *, category: Optional[str] = None) -> int:
        with self._lock:
            if category:
                row = self._conn.execute(
                    "SELECT COUNT(*) FROM distill_examples WHERE category = ?",
                    (category,),
                ).fetchone()
            else:
                row = self._conn.execute(
                    "SELECT COUNT(*) FROM distill_examples"
                ).fetchone()
        return int(row[0])

    def delete(self, example_id: str) -> bool:
        """真删：物理 DELETE。返回是否确有此行被删。"""
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM distill_examples WHERE example_id = ?",
                (str(example_id),),
            )
            self._conn.commit()
        return cursor.rowcount > 0


_store_singleton: LazySingleton[ExampleStore] = LazySingleton(
    lambda: ExampleStore())


def get_example_store() -> ExampleStore:
    return _store_singleton.get()


# ── 入库（两道关） ───────────────────────────────────────────────


def ingest_example(
    store: ExampleStore,
    *,
    question: str,
    answer: str,
    teacher: str = "",
    source_kind: str = "",
    source_id: str = "",
    classification: Any = None,
    category: Any = None,
    created_at: Optional[float] = None,
) -> Dict[str, Any]:
    """一道关分级、二道关脱敏后入库。敏感级直接拒绝（不落任何字段）。

    返回 {"stored": bool, "reason": str, "example": dict|None}。
    """
    level = normalize_level(classification)
    assumed = level is None
    if assumed:
        level = LEVEL_INTERNAL
    if level == LEVEL_SENSITIVE:
        logger.info(
            "distill ingest rejected: sensitive source (source_kind=%s source_id=%s)",
            source_kind, source_id,
        )
        return {"stored": False, "reason": "sensitive_never_stored", "example": None}

    clean_q, hits_q = sanitize_text(question)
    clean_a, hits_a = sanitize_text(answer)
    if not clean_q.strip() or not clean_a.strip():
        return {"stored": False, "reason": "empty_after_sanitize", "example": None}

    # 原文完整性留痕（TEACH2 redact_text 口径：只留 length+sha256，
    # 原文与被清洗片段都不落库）。
    trace = redact_text(f"{question}\n---\n{answer}")
    row = {
        "example_id": "ex-" + uuid.uuid4().hex[:16],
        "category": normalize_category(category, fallback_text=question),
        "question": clean_q,
        "answer": clean_a,
        "teacher": str(teacher or ""),
        "source_kind": str(source_kind or ""),
        "source_id": str(source_id or ""),
        "classification": level,
        "classification_assumed": assumed,
        "redactions": hits_q + hits_a,
        "origin_trace": (
            f"redacted={trace['redacted']};length={trace['length']};"
            f"sha256={trace['sha256']}"
        ),
        "created_at": float(created_at if created_at is not None else time.time()),
    }
    store._insert(row)
    return {"stored": True, "reason": "", "example": store.get(row["example_id"])}


def harvest_conversation_turns(
    store: ExampleStore,
    turns: Sequence[Dict[str, Any]],
    *,
    teacher: str = "",
    classification: Any = None,
    source_kind: str = "conversation",
    source_id_prefix: str = "",
) -> Dict[str, Any]:
    """既有记录面沉淀：会话记录 [{role, content, turn?}, ...] 按
    user→assistant 相邻配对成范例，逐对过 ingest 两道关。

    会话记录本身没有分级标记时 classification 传 None → 按内部级
    处理并留痕（ingest 口径）。返回统计 {pairs, stored, rejected}。
    """
    pairs = 0
    stored = 0
    rejected: List[str] = []
    pending_user: Optional[Dict[str, Any]] = None
    for turn in turns:
        role = str(turn.get("role") or "")
        if role == "user":
            pending_user = turn
        elif role == "assistant" and pending_user is not None:
            pairs += 1
            turn_no = pending_user.get("turn", pairs)
            result = ingest_example(
                store,
                question=str(pending_user.get("content") or ""),
                answer=str(turn.get("content") or ""),
                teacher=teacher,
                source_kind=source_kind,
                source_id=f"{source_id_prefix}turn-{turn_no}",
                classification=classification,
            )
            if result["stored"]:
                stored += 1
            else:
                rejected.append(result["reason"])
            pending_user = None
    return {"pairs": pairs, "stored": stored, "rejected": rejected}


# ── 手工种子范例（跑通全链用；老师标注为种子来源） ───────────────

SEED_EXAMPLES: Sequence[Dict[str, Any]] = (
    {
        "category": CATEGORY_BRIEFING,
        "question": "给我一份今天的简报：三条要点，先结论后依据。",
        "answer": "今日简报：\n1. 结论：重点询盘集中在东南亚市场。依据：本周新增询盘多来自该区域买家。\n2. 结论：样品单转化快于大货单。依据：样品确认周期短、决策链短。\n3. 结论：物流时效是买家最常问的问题。依据：询盘记录中时效类问题占比最高。",
        "teacher": "seed:teacher-claude",
    },
    {
        "category": CATEGORY_EMAIL_DRAFT,
        "question": "帮我写一封给买家的英文邮件草稿：确认收到询盘，告知 24 小时内给正式报价。",
        "answer": "Subject: Re: Your Inquiry\n\nDear Sir/Madam,\n\nThank you for your inquiry. We have received your request and will send you a formal quotation within 24 hours.\n\nBest regards,\nLIUHAO GLOBAL",
        "teacher": "seed:teacher-claude",
    },
    {
        "category": CATEGORY_SUMMARY,
        "question": "把这份供应商资料做成摘要：一家做护手霜的工厂，起订量 1000 件，交期 15 天，支持贴牌。",
        "answer": "资料摘要：供应商主营护手霜；MOQ 1000 件；交期 15 天；支持贴牌（OEM）。",
        "teacher": "seed:teacher-deepseek-v4-pro",
    },
    {
        "category": CATEGORY_OTHER,
        "question": "把这句中文翻译成英文：我们的报价有效期为七天。",
        "answer": "Our quotation is valid for seven days.",
        "teacher": "seed:teacher-claude",
    },
)


def seed_examples(store: ExampleStore) -> Dict[str, Any]:
    """写入手工种子范例（幂等：同 source_id 已存在则跳过）。"""
    existing = {
        ex["source_id"] for ex in store.list_examples(limit=10000)
        if ex["source_kind"] == "seed"
    }
    stored = 0
    for idx, seed in enumerate(SEED_EXAMPLES):
        source_id = f"seed-{idx}-{seed['category']}"
        if source_id in existing:
            continue
        result = ingest_example(
            store,
            question=seed["question"],
            answer=seed["answer"],
            teacher=seed["teacher"],
            source_kind="seed",
            source_id=source_id,
            classification=LEVEL_INTERNAL,
            category=seed["category"],
        )
        if result["stored"]:
            stored += 1
    return {"stored": stored, "total_seeds": len(SEED_EXAMPLES)}


# ── 检索 + few-shot 组装 ─────────────────────────────────────────

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+|[一-鿿]")


def _tokens(text: str) -> set:
    raw = _TOKEN_RE.findall(str(text or "").lower())
    tokens = set(raw)
    cjk = [t for t in raw if len(t) == 1 and "一" <= t <= "鿿"]
    tokens.update(a + b for a, b in zip(cjk, cjk[1:]))
    return tokens


def _overlap(query_tokens: set, example: Dict[str, Any]) -> int:
    text_tokens = _tokens(example["question"]) | _tokens(example["answer"])
    return len(query_tokens & text_tokens)


def score_example(query_tokens: set, example: Dict[str, Any], query_category: str) -> float:
    overlap = _overlap(query_tokens, example)
    verdict = _judge("score", {
        "overlap": overlap,
        "category_eq": example["category"] == query_category,
    })
    return float(verdict["score"])


def retrieve_examples(
    store: ExampleStore,
    query: str,
    *,
    category: Optional[str] = None,
    k: int = 3,
) -> List[Dict[str, Any]]:
    """按任务类别 + 词重叠检索 Top-K 范例（判定在 TS 核心）。"""
    category_truthy = bool(category)
    classify = None if category_truthy else _classify_facts(query)
    query_tokens = _tokens(query)
    candidates = store.list_examples(limit=10000)
    items: List[Dict[str, Any]] = []
    for example in candidates:
        overlap = _overlap(query_tokens, example)
        if category_truthy:
            items.append({
                "overlap": overlap,
                "category_eq": example["category"] == category,
                "category_matches": None,
            })
        else:
            items.append({
                "overlap": overlap,
                "category_eq": None,
                "category_matches": [
                    example["category"] == code
                    for code in CATEGORY_LABELS
                ],
            })
    verdict = _judge("retrieve_scores", {
        "category_truthy": category_truthy,
        "classify": classify,
        "items": items,
    })
    scores = [float(score) for score in verdict["scores"]]
    positive = [i for i, score in enumerate(scores) if score > 0]
    created = [candidates[i]["created_at"] for i in positive]
    ids = [candidates[i]["example_id"] for i in positive]
    created_ranks = {v: r for r, v in enumerate(sorted(set(created)))}
    id_ranks = {v: r for r, v in enumerate(sorted(set(ids)))}
    entries = [
        {
            "index": i,
            "score": scores[i],
            "created_rank": created_ranks[candidates[i]["created_at"]],
            "id_rank": id_ranks[candidates[i]["example_id"]],
        }
        for i in positive
    ]
    verdict = _judge("retrieve_order", {
        "entries": entries, "k_int": str(int(k)),
    })
    return [candidates[index] for index in verdict["order"]]


#: few-shot 注入默认值：开关默认开、Top-K=3、总长上限 4000 字符。
DEFAULT_FEWSHOT_K = 3
DEFAULT_FEWSHOT_MAX_CHARS = 4000

_FEWSHOT_HEADER = (
    "以下是同类任务的优质范例（由主脑模型处理沉淀），请模仿其格式与口径完成本轮任务："
)


def _max_chars_fact(max_chars: Any) -> Dict[str, Any]:
    if isinstance(max_chars, (bool, int)):
        return {"kind": "finite", "value": float(max_chars),
                "is_int": True}
    if isinstance(max_chars, float):
        if max_chars != max_chars:
            return {"kind": "nan", "value": None, "is_int": False}
        if max_chars == float("inf"):
            return {"kind": "inf", "value": None, "is_int": False}
        if max_chars == float("-inf"):
            return {"kind": "-inf", "value": None, "is_int": False}
        return {"kind": "finite", "value": max_chars, "is_int": False}
    raise TypeError(
        "max_chars must be int/float, got "
        f"{type(max_chars).__name__}")


def build_fewshot_block(
    store: ExampleStore,
    message: str,
    *,
    enabled: bool = True,
    k: int = DEFAULT_FEWSHOT_K,
    max_chars: int = DEFAULT_FEWSHOT_MAX_CHARS,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """组装 few-shot 上下文块（判定在 TS 核心）。

    返回 {used, context, example_ids, truncated, category}。超长时先
    丢整条范例（保持范例完整性），仍超限才对第一条做字符截断；
    两种截断都以 truncated=True 留痕。
    """
    category_truthy = bool(category)
    classify = None if category_truthy else _classify_facts(message)
    enabled_truthy = bool(enabled)
    if not enabled_truthy:
        verdict = _judge("build_fewshot", {
            "category_truthy": category_truthy,
            "classify": classify,
            "enabled_truthy": False,
            "header_len": len(_FEWSHOT_HEADER),
            "part_lens": None,
            "max_chars": None,
        })
        return {
            "used": False, "context": "", "example_ids": [],
            "truncated": bool(verdict["was_cut"]),
            "category": category if category_truthy
            else str(verdict["category"]),
            "reason": str(verdict["reason"]),
        }
    examples = retrieve_examples(store, message, category=category, k=k)
    parts = [
        f"[范例]\n问：{ex['question']}\n答：{ex['answer']}"
        for ex in examples
    ]
    verdict = _judge("build_fewshot", {
        "category_truthy": category_truthy,
        "classify": classify,
        "enabled_truthy": True,
        "header_len": len(_FEWSHOT_HEADER),
        "part_lens": [len(part) for part in parts],
        "max_chars": _max_chars_fact(max_chars) if parts else {
            "kind": "finite", "value": 0, "is_int": True},
    })
    resolved_category = category if category_truthy else str(
        verdict["category"])
    if not verdict["used"]:
        return {
            "used": False, "context": "", "example_ids": [],
            "truncated": bool(verdict["was_cut"]),
            "category": resolved_category,
            "reason": str(verdict["reason"]),
        }
    chosen: List[str] = []
    used_ids: List[str] = []
    for entry in verdict["included"]:
        index = int(entry["index"])
        part = parts[index]
        if entry["slice"] is not None:
            limit = int(entry["slice"]) if entry["slice_is_int"] \
                else float(entry["slice"])
            part = part[:limit]
        chosen.append(part)
        used_ids.append(examples[index]["example_id"])
    return {
        "used": True,
        "context": _FEWSHOT_HEADER + "\n\n" + "\n\n".join(chosen),
        "example_ids": used_ids,
        "truncated": bool(verdict["was_cut"]),
        "category": resolved_category,
        "reason": str(verdict["reason"]),
    }


@contextmanager
def fewshot_prompt(assistant: Any, block: Dict[str, Any]):
    """在调用期间把 few-shot 块临时追加到 assistant 的 system prompt。

    与 knowledge_context.knowledge_prompt 同形态：调用前后恢复原值，
    不污染后续轮次。block 未启用（used=False 或无 context）时原样透传
    ——非轻档路径走的正是这一支，prompt 逐字不变。
    """
    judged = prompt_mapping(block)
    context = prompt_text(judged.get("context"))
    if not prompt_flag(judged.get("used")) or not context:
        yield
        return
    original = getattr(assistant, "system_prompt", None)
    if not isinstance(original, str):
        yield
        return
    assistant.system_prompt = original + "\n\n" + context
    try:
        yield
    finally:
        assistant.system_prompt = original


def fewshot_enabled_for(settings: Optional[Dict[str, Any]]) -> bool:
    """账号设置口径：distill_fewshot_enabled 默认开（判定在 TS 核心）。"""
    settings_truthy = bool(settings)
    value_truthy = None
    if settings_truthy:
        value_truthy = bool(
            settings.get("distill_fewshot_enabled", True))  # type: ignore[union-attr]
    verdict = _judge("fewshot_enabled", {
        "settings_truthy": settings_truthy,
        "value_truthy": value_truthy,
    })
    return bool(verdict["enabled"])


# ── 评测钩子（S3-4 接口位，本期空实现） ─────────────────────────


def _answer_passes(answer: str, expected_keywords: Sequence[str]) -> bool:
    """默认评分：期望要点全部出现在回答里才算通过该题（确定性口径）。"""
    text = str(answer or "")
    if not expected_keywords:
        return bool(text.strip())
    return all(str(kw) in text for kw in expected_keywords)


class DistillEvaluator:
    """考试门（S3-4 实装）：学生与老师同场评测留出未训题集。

    - 不给 exam_items / 双跑者（student_fn、teacher_fn）时保持一期
      口径：如实返回 not_implemented，绝不假装评过。
    - 给齐时逐题让学生与老师独立作答，按期望要点评分，并比较
      通过率与单价。达标线（成文）：学生通过率 ≥ 0.80、不低于老师
      通过率 − 0.10、且学生单题成本 < 老师单题成本；三条全过
      passed=True，否则 passed=False（未达标不许登记上岗，挂载点
      在 distill_finetune.register_student 强制检查）。
    - fn 签名：fn(question: str) -> str（离线用 stub，线上接 provider）。
    """

    MIN_STUDENT_RATE = 0.80
    MAX_GAP_TO_TEACHER = 0.10

    def evaluate(
        self,
        store: Optional[ExampleStore] = None,
        *,
        category: Optional[str] = None,
        limit: int = 20,
        exam_items: Optional[Sequence[Dict[str, Any]]] = None,
        student_fn: Optional[Any] = None,
        teacher_fn: Optional[Any] = None,
        student_cost_per_item: float = 0.0,
        teacher_cost_per_item: float = 0.0,
    ) -> Dict[str, Any]:
        if not exam_items or student_fn is None or teacher_fn is None:
            return {
                "status": "not_implemented",
                "phase": "S3-4",
                "category": category,
                "limit": limit,
                "results": [],
                "passed": False,
            }
        items = list(exam_items)
        if category:
            items = [i for i in items if i.get("category") == category]
        items = items[: max(0, int(limit))] if limit else items
        results: List[Dict[str, Any]] = []
        student_passed = 0
        teacher_passed = 0
        for item in items:
            question = str(item.get("question") or "")
            keywords = list(item.get("expected_keywords") or [])
            student_answer = str(student_fn(question) or "")
            teacher_answer = str(teacher_fn(question) or "")
            s_ok = _answer_passes(student_answer, keywords)
            t_ok = _answer_passes(teacher_answer, keywords)
            student_passed += 1 if s_ok else 0
            teacher_passed += 1 if t_ok else 0
            results.append({
                "question": question,
                "category": item.get("category"),
                "source_example_id": item.get("source_example_id"),
                "student_passed": s_ok,
                "teacher_passed": t_ok,
            })
        total = len(results)
        student_rate = (student_passed / total) if total else 0.0
        teacher_rate = (teacher_passed / total) if total else 0.0
        cheaper = student_cost_per_item < teacher_cost_per_item
        passed = bool(
            total
            and student_rate >= self.MIN_STUDENT_RATE
            and student_rate >= teacher_rate - self.MAX_GAP_TO_TEACHER
            and cheaper
        )
        return {
            "status": "evaluated",
            "phase": "S3-4",
            "category": category,
            "total": total,
            "student_pass_rate": round(student_rate, 4),
            "teacher_pass_rate": round(teacher_rate, 4),
            "student_cost_per_item": student_cost_per_item,
            "teacher_cost_per_item": teacher_cost_per_item,
            "student_cheaper": cheaper,
            "thresholds": {
                "min_student_rate": self.MIN_STUDENT_RATE,
                "max_gap_to_teacher": self.MAX_GAP_TO_TEACHER,
            },
            "passed": passed,
            "results": results,
        }


__all__ = [
    "CATEGORIES",
    "CATEGORY_LABELS",
    "DEFAULT_FEWSHOT_K",
    "DEFAULT_FEWSHOT_MAX_CHARS",
    "DISTILL_ENV_VAR",
    "DistillError",
    "DistillEvaluator",
    "ExampleStore",
    "LEVEL_INTERNAL",
    "LEVEL_PUBLIC",
    "LEVEL_SENSITIVE",
    "SEED_EXAMPLES",
    "build_fewshot_block",
    "classify_text",
    "default_distill_db",
    "fewshot_enabled_for",
    "fewshot_prompt",
    "get_example_store",
    "harvest_conversation_turns",
    "ingest_example",
    "normalize_category",
    "normalize_level",
    "retrieve_examples",
    "sanitize_text",
    "seed_examples",
]
