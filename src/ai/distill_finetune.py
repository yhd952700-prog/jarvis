"""蒸馏二期（S3-4 DISTILL）：真微调流水线——建到付费前一步。

规格第十节五步流水线的第 2–5 步落地（第 1 步范例库在一期
src/ai/distill.py）：数据集导出 → 微调任务 → 考试门 → 上岗接线。

付费红线（定版既定裁定，写进代码不靠自觉）：
- 训练通道只认开工时厂商**官方文档**核实（见 CHANNEL_VERIFICATIONS，
  核实日期 2026-11-22，证据在 upgrade3-evidence/s3-4-distill/）；
  第三方转售站宣称的 DeepSeek 微调接口不采信。
- DeepSeek 官方 API **不提供**微调；OpenAI 微调官方存在但已对新用户
  关闭且与老师（DeepSeek）条款兼容性未确认。故本期**没有任何已核实
  可用且已配置的真通道**：FineTuneService 对真通道一律拒绝提交并给
  人话原因，流水线停在付费前一步，状态如实标 awaiting_paid_channel。
- 单轮训练费上限 US$50：提交前估算，超限拒绝（即使将来通道就绪）。
- 绝不虚构已训练：离线 StubChannel 的 job id 带 ``stub-`` 前缀、
  产出模型带 ``stub`` 标签，只用于把全流程验通，永不冒充真任务。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Sequence

from src.ai.context_budget import estimate_tokens
from src.common.export_value import (
    judged_heldout_every,
    judged_id_set,
)
from src.common.job_value import (
    _decoded_job_word, _shadow_known_keys, clean_job_row,
    exam_report_or_none,
    job_channel_or_none, job_id_or_none, job_identity_or_none,
    job_snapshot_or_none, job_stub_named, job_text_or_none,
    judged_job_record)
from src.common.distill_value import (
    EXAM_MAX_GAP_TO_TEACHER as PASS_MAX_GAP_TO_TEACHER,
    EXAM_MIN_STUDENT_RATE as PASS_MIN_STUDENT_RATE,
    exam_fold, training_example_or_none,
)
from src.common.poll_value import clean_poll_result
from src.common.sqlite_store import SqliteCloseMixin, open_sqlite_schema
from src.ai.distill import (
    LEVEL_INTERNAL,
    LEVEL_PUBLIC,
    ExampleStore,
    sanitize_text,
)

logger = logging.getLogger(__name__)


def _stub_named(name: Any) -> bool:
    """Stub identity delegates to the job authority (job-check-e:
    any separator spelling, stub/student included)."""
    return job_stub_named(name)


def _safe_attr(obj: Any, name: str) -> Any:
    """Evil property hooks never crash judgement (job-check-c)."""
    try:
        return getattr(obj, name, None)
    except Exception:
        return None


#: 单轮训练费上限（美元，定版裁定；超限才报 Hughes，本期不产生超限费用）。
MAX_TRAINING_COST_USD = 50.0

FINETUNE_ENV_VAR = "JARVIS_DISTILL_FINETUNE_DB"

# ── 通道核实结论（2026-11-22 开工现查官方文档） ─────────────────
#: 每条：official_url / checked_on / finetuning_offered /
#: available_to_us / terms_ok_for_teacher_outputs / note。
#: available_to_us=False 的通道，服务层拒绝提交（见 submit_job）。
CHANNEL_VERIFICATIONS: Dict[str, Dict[str, Any]] = {
    "deepseek": {
        "official_url": "https://platform.deepseek.com/api-docs/function_calling",
        "checked_on": "2026-11-22",
        "finetuning_offered": False,
        "available_to_us": False,
        "terms_ok_for_teacher_outputs": None,
        "note": (
            "DeepSeek 官方 API 文档只列 Chat/FIM/Files/Models 等推理接口，"
            "没有任何微调/训练接口；第三方转售站宣称的 DeepSeek 微调不采信。"
            "老师（DeepSeek v4-pro）自家没有微调通道可用。"
        ),
    },
    "openai": {
        "official_url": "https://platform.openai.com/docs/guides/supervised-fine-tuning",
        "checked_on": "2026-11-22",
        "finetuning_offered": True,
        "available_to_us": False,
        "terms_ok_for_teacher_outputs": False,
        "note": (
            "OpenAI 官方微调存在（SFT 可训 gpt-4.1 / gpt-4.1-mini / "
            "gpt-4.1-nano，训练价 $25 / $5 / $1.50 每百万 token），但官方"
            "已宣布平台收尾、对新用户关闭，本账号从未微调过、无法新建任务；"
            "且学生是 OpenAI 模型、教材是 DeepSeek 老师输出，跨厂商训练"
            "用途的条款兼容性未获确认。按红线③不采用。"
        ),
    },
}

# ── 数据集导出 ───────────────────────────────────────────────────


def _example_line(example: Dict[str, Any]) -> str:
    payload = {
        "messages": [
            {"role": "user", "content": example["question"]},
            {"role": "assistant", "content": example["answer"]},
        ],
        "metadata": {
            "example_id": example["example_id"],
            "category": example["category"],
            "classification": example["classification"],
        },
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _fold_id(value: str) -> str:
    """One example identity: fullwidth/case/encoded spellings
    are the same example, never a second copy across the exam
    wall (training-check-c; fold delegates to exam_fold)."""
    return exam_fold(value)


def _dedup_examples(rows) -> List[Dict[str, Any]]:
    # training-check-c: the same question under a second id
    # sat in train while its twin sat the exam -- duplicate
    # content leaked across the wall dedup-by-id never saw.
    seen_ids = set()
    seen_questions = set()
    seen_answers = set()
    out = []
    for row in rows:
        id_key = _fold_id(row["example_id"])
        q_key = exam_fold(row["question"])
        # training-check-e: the same answer under a second
        # question sat in train while its twin sat the exam;
        # duplicate answer content leaks across the wall too.
        a_key = exam_fold(row["answer"])
        if id_key in seen_ids or q_key in seen_questions \
                or a_key in seen_answers:
            continue
        seen_ids.add(id_key)
        seen_questions.add(q_key)
        seen_answers.add(a_key)
        out.append(row)
    return out


def split_train_heldout(
    store: ExampleStore, *, heldout_every: int = 5
) -> Dict[str, List[Dict[str, Any]]]:
    """确定性切分训练集 / 留出考试集（按 example_id 排序后每 N 条抽 1）。

    考试集与训练集严格隔离：同一条范例只会落在一边；切分只按排序后
    的位置，与内容无关，可复现、可审计。
    """
    examples = _dedup_examples(
        [row for row in
         (training_example_or_none(r)
          for r in store.list_examples(limit=100000))
         if row is not None])
    examples.sort(key=lambda ex: ex["example_id"])
    step = judged_heldout_every(heldout_every)
    train = [ex for i, ex in enumerate(examples) if (i + 1) % step != 0]
    heldout = [ex for i, ex in enumerate(examples) if (i + 1) % step == 0]
    return {"train": train, "heldout": heldout}


def export_dataset(
    store: ExampleStore, *, exclude_ids: Optional[Sequence[str]] = None
) -> Dict[str, Any]:
    """从范例库导出训练 JSONL 快照（带版本号 + 哈希 + 条数，可回溯）。

    红线复核（导出环节不许绕过一期两道关）：只导出公开/内部级；
    每条再跑一遍脱敏扫描，仍有命中（说明库内数据异常）的整条剔除
    并计数，绝不带出库。exclude_ids 用于把考试集排除在训练集之外。
    """
    excluded = {_fold_id(i) for i in
                (judged_id_set(exclude_ids, "exclude_ids") or set())}
    seen_ids = set()
    seen_questions = set()
    seen_answers = set()
    lines: List[str] = []
    skipped_level = 0
    skipped_dirty = 0
    skipped_excluded = 0
    for raw in store.list_examples(limit=100000):
        ex = training_example_or_none(raw)
        if ex is None:
            skipped_level += 1
            continue
        if _fold_id(ex["example_id"]) in excluded:
            skipped_excluded += 1
            continue
        if _fold_id(ex["example_id"]) in seen_ids \
                or exam_fold(ex["question"]) in seen_questions \
                or exam_fold(ex["answer"]) in seen_answers:
            continue
        seen_ids.add(_fold_id(ex["example_id"]))
        seen_questions.add(exam_fold(ex["question"]))
        seen_answers.add(exam_fold(ex["answer"]))
        if ex["classification"] not in (LEVEL_PUBLIC, LEVEL_INTERNAL):
            skipped_level += 1
            continue
        _q, hits_q = sanitize_text(ex["question"])
        _a, hits_a = sanitize_text(ex["answer"])
        if hits_q or hits_a:
            skipped_dirty += 1
            continue
        lines.append(_example_line(ex))
    jsonl = "\n".join(lines) + ("\n" if lines else "")
    digest = hashlib.sha256(jsonl.encode("utf-8")).hexdigest()
    return {
        "version": f"ds-{digest[:12]}",
        "sha256": digest,
        "count": len(lines),
        "jsonl": jsonl,
        "skipped_sensitive_or_unknown_level": skipped_level,
        "skipped_still_dirty_after_rescan": skipped_dirty,
        "skipped_excluded_heldout": skipped_excluded,
        "exported_at": time.time(),
    }


def exam_items_from_heldout(
    heldout: Sequence[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """留出集 → 考题：期望关键词取答案中的确定性要点（前 3 个短语）。

    离线口径：按答案标点切分取要点短语作 expected_keywords，学生/老师
    的回答命中全部要点才算通过该题（DistillEvaluator 的默认评分）。
    """
    items = []
    if type(heldout) not in (list, tuple):
        return items
    from src.common.distill_value import exam_fold, exam_text_or_none

    # exam-check-c: bounded scan, judged collection -- a garbage
    # prefix hid every heldout row, and shadow/secret phrases
    # became keywords the evaluator then refused wholesale.
    seen_ids = set()
    seen_questions = set()
    seen_answers = set()
    # training-check-e: a 100000 garbage prefix hid every
    # heldout row behind the slice, and duplicate rows
    # inflated the exam count; scan bounded by judged items.
    for scanned, raw in enumerate(heldout):
        if len(items) >= 10000 or scanned >= 1000000:
            break
        ex = training_example_or_none(raw)
        if ex is None:
            continue
        if _fold_id(ex["example_id"]) in seen_ids \
                or exam_fold(ex["question"]) in seen_questions \
                or exam_fold(ex["answer"]) in seen_answers:
            continue
        seen_ids.add(_fold_id(ex["example_id"]))
        seen_questions.add(exam_fold(ex["question"]))
        seen_answers.add(exam_fold(ex["answer"]))
        phrases = []
        seen_phrases = set()
        for part in _split_phrases(ex["answer"]):
            phrase = exam_text_or_none(part.strip(), 200)
            if phrase is None or len(phrase) < 2:
                continue
            key = exam_fold(phrase)
            if key in seen_phrases:
                continue
            seen_phrases.add(key)
            phrases.append(phrase)
        if not phrases:
            # exam-check-b: an item with no expected points would
            # pass any answer; it is not an exam item.
            continue
        items.append(
            {
                "question": ex["question"],
                "expected_keywords": phrases[:3],
                "category": ex["category"],
                "source_example_id": ex["example_id"],
            }
        )
    return items


def _split_phrases(text: str) -> List[str]:
    import re

    parts = re.split(r"[。；;：:\n]", str(text or ""))
    out: List[str] = []
    for part in parts:
        part = part.strip(" ，,、")
        if part:
            out.append(part[:24])
    return out


# ── 通道适配（可插拔） ───────────────────────────────────────────


class FineTuneError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class FineTuneChannel:
    """通道适配接口：提交 / 轮询 / 取产出模型。子类即一个厂商通道。"""

    name = "base"
    is_stub = False
    configured = False

    def verification(self) -> Dict[str, Any]:
        # job-check: garbage channel name / verification shape reads
        # unverified; false-string flags never open the paid gate.
        name = job_channel_or_none(_safe_attr(self, "name"))
        if name is None:
            return {}
        v = CHANNEL_VERIFICATIONS.get(name, {})
        # job-check-d: the live dict rode out by reference, so a
        # caller mutating the reply opened the paid gate.
        return dict(v) if type(v) is dict else {}

    def is_available(self) -> tuple[bool, str]:
        name = job_channel_or_none(_safe_attr(self, "name"))
        v = self.verification()
        if name is None or not v:
            return False, "通道未经官方文档核实，不许提交训练任务。"
        checked = job_text_or_none(v.get("checked_on"), max_len=32,
                                   allow_empty=True) or "未记录"
        note = job_text_or_none(v.get("note", ""), max_len=1000,
                                allow_empty=True) or ""
        if v.get("finetuning_offered") is not True:
            return False, f"{name} 官方不提供微调接口（{checked} 核实：{note}）"
        if v.get("available_to_us") is not True:
            return False, f"{name} 微调当前对我们不可用（{checked} 核实：{note}）"
        if v.get("terms_ok_for_teacher_outputs") is not True:
            return False, "老师输出用于训练该通道学生的条款兼容性未确认，按红线不提交。"
        if _safe_attr(self, "configured") is not True:
            return False, f"通道 {name} 尚未配置（没有可用的付费通道凭据），待 Hughes 付费通道。"
        return True, "ok"

    def price_per_1k_tokens(self) -> Optional[float]:
        return None

    def submit(self, snapshot: Dict[str, Any], *, base_model: str, epochs: int) -> str:
        raise NotImplementedError

    def poll(self, job_id: str) -> Dict[str, Any]:
        raise NotImplementedError


class DeepSeekChannel(FineTuneChannel):
    name = "deepseek"

    def submit(self, snapshot, *, base_model, epochs):  # noqa: D102
        raise FineTuneError("channel_unavailable", self.is_available()[1])


class OpenAIChannel(FineTuneChannel):
    name = "openai"

    def price_per_1k_tokens(self) -> Optional[float]:
        # gpt-4.1-mini SFT 官方训练价 $5 / 1M tokens（2026-11-22 核实）。
        return 5.0 / 1000.0

    def submit(self, snapshot, *, base_model, epochs):  # noqa: D102
        raise FineTuneError("channel_unavailable", self.is_available()[1])


class StubChannel(FineTuneChannel):
    """离线桩通道：把导出→提交→轮询→产出全流程验通，不产生任何费用。

    job id 与产出模型名都带 stub 标记，**不是**真训练任务。
    """

    name = "stub"
    is_stub = True
    configured = True

    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}

    def is_available(self) -> tuple[bool, str]:
        return True, "ok (offline stub, no real training, no cost)"

    def price_per_1k_tokens(self) -> Optional[float]:
        return 0.0

    def submit(self, snapshot, *, base_model, epochs):  # noqa: D102
        from src.common.estimate_value import epochs_or_none

        judged = job_snapshot_or_none(snapshot)
        model = job_identity_or_none(base_model, allow_empty=True)
        if judged is None or model is None \
                or type(snapshot) is not dict \
                or type(snapshot.get("jsonl")) is not str \
                or not snapshot.get("jsonl") \
                or epochs_or_none(epochs) is None:
            raise FineTuneError("invalid_snapshot", "数据集快照不合法，未提交。")
        job_id = "stub-job-" + uuid.uuid4().hex[:12]
        self._jobs[job_id] = {
            "job_id": job_id,
            "status": "succeeded",
            "base_model": model,
            "output_model": f"stub-student-{judged['version']}",
            "dataset_version": judged["version"],
        }
        return job_id

    def poll(self, job_id: str) -> Dict[str, Any]:
        judged = job_id_or_none(job_id)
        if type(self._jobs) is not dict:
            self._jobs = {}
        job = self._jobs.get(judged) if judged is not None else None
        if job is None:
            return {"job_id": judged, "status": "unknown",
                    "output_model": None}
        return clean_poll_result(job, judged) or {
            "job_id": judged, "status": "unknown", "output_model": None}


def estimate_training_cost_usd(
    channel: FineTuneChannel, snapshot: Dict[str, Any], *, epochs: int = 3
) -> Optional[float]:
    """提交前估算：训练 token（JSONL 全文估算）× epochs × 通道单价。

    通道未定价返回 None（未知不许当 0：服务层按未核实拒绝）。
    """
    # estimate-check: garbage snapshot/epochs/channel reads
    # unknown (None, service refuses), never crashes and never
    # echoes a channel exception (secret riding) to the caller.
    from src.common.estimate_value import epochs_or_none, snapshot_jsonl_or_none
    from src.common.price_value import token_price_or_none

    jsonl = snapshot_jsonl_or_none(snapshot)
    judged_epochs = epochs_or_none(epochs)
    if jsonl is None or judged_epochs is None:
        return None
    if type(snapshot) is dict and any(
            key in snapshot
            for key in ("version", "sha256", "count")) \
            and job_snapshot_or_none(snapshot) is None:
        # job-check-e: a claimed snapshot whose jsonl is not
        # that dataset estimates unknown, never a tiny price.
        return None
    try:
        raw_price = channel.price_per_1k_tokens()
    except Exception:
        return None
    price = token_price_or_none(raw_price)
    if price is None:
        # job-check-b: the price authority refuses a zero price
        # (unknown never reads free for a real channel), which
        # broke the offline stub whose zero price is its
        # definition; a true stub with an exact zero price
        # estimates a truthful 0.0, real channels stay unknown.
        if _safe_attr(channel, "is_stub") is True \
                and type(raw_price) in (int, float) \
                and raw_price == 0:
            return 0.0
        return None
    tokens = estimate_tokens(jsonl)
    raw = tokens * judged_epochs / 1000.0 * price
    # job-check-d: a real channel's tiny positive estimate rounded
    # to 0.0 and read free; unknown/free stays stub-only.
    return max(round(raw, 4), 0.0001) if raw > 0 else round(raw, 4)


# ── 任务登记（SQLite） ───────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS finetune_jobs (
    job_id TEXT PRIMARY KEY,
    channel TEXT NOT NULL,
    base_model TEXT NOT NULL DEFAULT '',
    dataset_version TEXT NOT NULL DEFAULT '',
    dataset_sha256 TEXT NOT NULL DEFAULT '',
    dataset_count INTEGER NOT NULL DEFAULT 0,
    estimated_cost_usd REAL,
    status TEXT NOT NULL DEFAULT '',
    output_model TEXT NOT NULL DEFAULT '',
    is_stub INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
"""


def default_finetune_db() -> str:
    override = os.environ.get(FINETUNE_ENV_VAR)
    if override:
        return override
    from src.ai.distill import default_distill_db

    return os.path.join(os.path.dirname(os.path.abspath(default_distill_db())), "distill_finetune.db")


class FineTuneJobStore(SqliteCloseMixin):
    def __init__(self, db_path: Optional[str] = None) -> None:
        # job-check: garbage/empty path never silently opens cwd db.
        if db_path is None:
            self._db_path = default_finetune_db()
        elif type(db_path) is str and db_path and len(db_path) <= 4096 \
                and "\x00" not in db_path:
            self._db_path = db_path
        else:
            raise ValueError("invalid finetune job db path")
        self._lock, self._conn = open_sqlite_schema(self._db_path, _SCHEMA)

    def record(self, job: Dict[str, Any]) -> Dict[str, Any]:
        judged = judged_job_record(job)
        # job-check-c: INSERT OR REPLACE let a second record
        # silently rewrite a succeeded job (status/stub/output/
        # channel flipped). Identity fields are immutable, a
        # terminal status never downgrades, created_at keeps the
        # first record (no freshness fabrication); poll updates
        # of status/output on a live job still record.
        with self._lock:
            # job-check-d: check-and-write under one lock (two
            # racing records both passed the old unlocked check),
            # estimated cost is ledger identity (49 -> 0 rewrote
            # the bill), and a live status never regresses
            # (running -> submitted resurrected a finished poll).
            row = self._conn.execute(
                "SELECT * FROM finetune_jobs WHERE job_id = ?",
                (judged["job_id"],)).fetchone()
            existing = clean_job_row(dict(row)) if row else None
            if existing is not None:
                identity = ("channel", "base_model", "dataset_version",
                            "dataset_sha256", "dataset_count",
                            "is_stub")
                terminal = ("succeeded", "failed", "cancelled",
                            "canceled")
                rank = {"": 0, "queued": 1, "pending": 1,
                        "submitted": 2, "running": 3, "unknown": 3,
                        "succeeded": 4, "failed": 4,
                        "cancelled": 4, "canceled": 4}
                if any(existing[k] != judged[k] for k in identity) \
                        or (judged["estimated_cost_usd"]
                            != existing["estimated_cost_usd"]) \
                        or (existing["status"] in terminal
                            and judged["status"]
                            != existing["status"]) \
                        or rank.get(judged["status"], 0) \
                        < rank.get(existing["status"], 0) \
                        or (existing["output_model"]
                            and judged["output_model"]
                            != existing["output_model"]):
                    raise ValueError("finetune job record conflict")
                judged = {**judged,
                          "created_at": existing["created_at"]}
            self._conn.execute(
                "INSERT OR REPLACE INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    judged["job_id"], judged["channel"], judged["base_model"],
                    judged["dataset_version"], judged["dataset_sha256"],
                    judged["dataset_count"], judged["estimated_cost_usd"],
                    judged["status"], judged["output_model"],
                    1 if judged["is_stub"] else 0, judged["created_at"],
                ),
            )
            self._conn.commit()
        return judged

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        judged_id = job_id_or_none(job_id)
        if judged_id is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM finetune_jobs WHERE job_id = ?", (judged_id,)
            ).fetchone()
        return clean_job_row(dict(row)) if row is not None else None

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            # job-check-d: 10000 garbage rows hid every real job
            # behind the LIMIT; scan bounded, collect judged cap.
            rows = self._conn.execute(
                "SELECT * FROM finetune_jobs "
                "ORDER BY created_at ASC, job_id ASC LIMIT 100000"
            ).fetchall()
        out = []
        for row in rows:
            item = clean_job_row(dict(row))
            if item is not None:
                out.append(item)
                if len(out) >= 10000:
                    break
        return out


# ── 微调服务（费用护栏在此） ─────────────────────────────────────


class FineTuneService:
    def __init__(self, store: Optional[FineTuneJobStore] = None) -> None:
        self._store = store

    def submit_job(
        self,
        channel: FineTuneChannel,
        snapshot: Dict[str, Any],
        *,
        base_model: str = "",
        epochs: int = 3,
        allow_stub: bool = False,
    ) -> Dict[str, Any]:
        """提交训练任务。护栏顺序写死，任一不过即拒绝并给人话原因：

        1. 桩通道默认拒绝（只有离线验流程显式 allow_stub=True 才放行，
           且产出永远带 stub 标记）；
        2. 通道未核实/官方不提供/对我们不可用/条款未确认/未配置 → 拒绝，
           状态如实标 awaiting_paid_channel；
        3. 费用未知 → 拒绝（不许把未知当免费）；
        4. 估算超 US$50 → 拒绝（超限才报 Hughes，本期不产生此费用）。
        """
        # job-check-d: a stub channel named "openai" submitted and
        # ledgered as the paid channel; stub identity is one name.
        # job-check: channel/snapshot/base judged before any submit,
        # so garbage never crashes after an orphan job was created;
        # allow_stub / is_stub only true True.
        is_stub = _safe_attr(channel, "is_stub")
        channel_name = job_channel_or_none(_safe_attr(channel, "name"))
        judged_snapshot = job_snapshot_or_none(snapshot)
        judged_base = job_identity_or_none(base_model, allow_empty=True)
        if type(is_stub) is not bool or channel_name is None \
                or judged_snapshot is None or judged_base is None \
                or type(snapshot) is not dict \
                or type(snapshot.get("jsonl")) is not str \
                or not snapshot.get("jsonl") \
                or (is_stub and not _stub_named(channel_name)) \
                or (not is_stub and _stub_named(channel_name)) \
                or not callable(_safe_attr(channel, "submit")):
            return {"submitted": False, "status": "refused_invalid",
                    "reason": "通道或数据集快照不合法，未提交。"}
        if is_stub and allow_stub is not True:
            return {
                "submitted": False,
                "status": "refused_stub",
                "reason": "这是离线桩通道，不产生真训练；真训练待 Hughes 付费通道。",
            }
        if not is_stub:
            try:
                verdict = channel.is_available()
            except Exception:
                verdict = None
            ok = type(verdict) in (list, tuple) and len(verdict) == 2 \
                and verdict[0] is True
            reason = job_text_or_none(
                verdict[1], max_len=1000, allow_empty=True) \
                if type(verdict) in (list, tuple) and len(verdict) == 2 \
                else None
            if not ok:
                return {
                    "submitted": False,
                    "status": "awaiting_paid_channel",
                    "reason": reason or "通道当前不可用，未提交。",
                }
        from src.common.estimate_value import epochs_or_none

        judged_epochs = epochs_or_none(epochs)
        if judged_epochs is None:
            return {"submitted": False, "status": "refused_invalid",
                    "reason": "训练轮数不合法，未提交。"}
        estimate = estimate_training_cost_usd(
            channel, snapshot, epochs=judged_epochs)
        if estimate is None:
            return {
                "submitted": False,
                "status": "awaiting_paid_channel",
                "reason": "通道未定价，费用无法估算，按红线不提交（未知不许当免费）。",
            }
        if estimate > MAX_TRAINING_COST_USD:
            return {
                "submitted": False,
                "status": "refused_over_budget",
                "estimated_cost_usd": estimate,
                "reason": (
                    f"估算训练费 ${estimate:.2f} 超过单轮上限 "
                    f"${MAX_TRAINING_COST_USD:.0f}，已拒绝提交；超限须先报 Hughes。"
                ),
            }
        try:
            # job-check-d: the raw snapshot (extra api_key fields
            # included) rode into the channel; only the judged
            # snapshot plus its training jsonl crosses.
            from src.common.estimate_value import (
                snapshot_jsonl_or_none)

            raw_job_id = channel.submit(
                {**judged_snapshot,
                 "jsonl": snapshot_jsonl_or_none(snapshot) or ""},
                base_model=judged_base, epochs=judged_epochs)
        except FineTuneError as exc:
            code = job_text_or_none(_safe_attr(exc, "code"), max_len=64) \
                or "channel_unavailable"
            message = job_text_or_none(
                _safe_attr(exc, "message"), max_len=1000,
                allow_empty=True) or "通道拒绝提交。"
            return {"submitted": False, "status": code, "reason": message}
        except Exception:
            return {"submitted": False, "status": "submit_failed",
                    "reason": "通道提交失败，未登记任务。"}
        job_id = job_id_or_none(raw_job_id)
        if job_id is None:
            return {"submitted": False, "status": "invalid_job_id",
                    "reason": "通道返回的任务编号不合法，未登记任务。"}
        job = {
            "job_id": job_id,
            "channel": channel_name,
            "base_model": judged_base,
            "dataset_version": judged_snapshot["version"],
            "dataset_sha256": judged_snapshot["sha256"],
            "dataset_count": judged_snapshot["count"],
            "estimated_cost_usd": estimate,
            "status": "submitted",
            "output_model": "",
            "is_stub": is_stub,
            "created_at": time.time(),
        }
        if self._store is not None:
            try:
                job = self._store.record(job)
            except Exception:
                # training-check: a replayed/conflicting job id
                # crashed submit after the channel answered; a
                # neutral refusal, never a second registration.
                return {"submitted": False, "status": "record_conflict",
                        "reason": "任务编号与已登记任务冲突，未重复登记。"}
        return {"submitted": True, "status": "submitted", "job": job}

    def poll_job(self, channel: FineTuneChannel, job_id: str) -> Dict[str, Any]:
        judged = job_id_or_none(job_id)
        channel_name = job_channel_or_none(_safe_attr(channel, "name"))
        is_stub = _safe_attr(channel, "is_stub")
        unknown = {"job_id": judged, "status": "unknown",
                   "output_model": None}
        if judged is None or channel_name is None \
                or type(is_stub) is not bool \
                or (is_stub and not _stub_named(channel_name)) \
                or (not is_stub and _stub_named(channel_name)):
            return unknown
        existing = self._store.get(judged) \
            if self._store is not None else None
        if self._store is not None and (
                existing is None
                or existing.get("channel") != channel_name
                or existing.get("is_stub") is not is_stub):
            # training-check-c: an unregistered or cross-channel
            # poll read succeeded with a trained output model
            # the ledger never held; unknown is the only read.
            return unknown
        try:
            raw = channel.poll(judged)
        except Exception:
            # job-check-c: a raising poll crashed the caller and
            # could echo; unknown is the neutral read.
            raw = None
        # Garbage/container poll results never ride into the store
        # or read as success: whitelist-clean, else unknown.
        result = clean_poll_result(raw, judged) or unknown
        if result.get("output_model") and job_stub_named(
                result["output_model"]) is not is_stub:
            # job-check-e / training-check-c: a stub poll naming
            # a real output (or the reverse, store or not) is
            # unknown, never a trained model in the ledger.
            return unknown
        if existing is not None \
                and result.get("status") not in (None, "", "unknown"):
            # job-check-c: an unknown poll never downgrades a
            # stored succeeded job or wipes its output model.
            existing["status"] = result["status"]
            if result.get("output_model"):
                existing["output_model"] = result["output_model"]
            try:
                self._store.record(existing)
            except ValueError:
                pass
        return result


# ── 考试门 → 上岗 ────────────────────────────────────────────────

#: 达标线（成文，见证据 LINE-REPORT）：学生通过率 ≥ 0.80，且不低于
#: 老师通过率 − 0.10，且学生单题成本 < 老师单题成本。三条全过才上岗。
def register_student(
    registry: Any,
    *,
    output_model: str,
    exam_report: Dict[str, Any],
    dataset_snapshot: Dict[str, Any],
    is_stub: bool = False,
) -> Dict[str, Any]:
    """产出模型登记进模型注册表——挂载点必须过考试门。

    exam_report 不是 passed=True 一律拒绝登记（不许绕门上岗）。
    登记后标签含 route_grade=light（挂 V9 路由轻档的口径标记）、
    training_data_hash=数据集快照哈希（可回滚/可回溯）。
    """
    # job-check: report/snapshot/model/rates judged; garbage never
    # crashes, never registers, and a garbage registry reply never
    # rides as success.
    report = exam_report if type(exam_report) is dict else {}
    if report.get("passed") is not True:
        return {
            "registered": False,
            "reason": "考试门未通过（或没有评测报告），学生不许登记上岗。",
            "exam_status": job_text_or_none(
                report.get("status"), max_len=64, allow_empty=True),
        }
    model = job_identity_or_none(output_model)
    # training-check-c: a missing version was fabricated as
    # "ds" and an extra api_key rode the snapshot; the exact
    # snapshot shape registers, nothing invented beside it.
    judged_snapshot = job_snapshot_or_none(dataset_snapshot) \
        if type(dataset_snapshot) is dict and all(
            type(key) is str and key in (
                "version", "sha256", "count", "jsonl",
                "skipped_sensitive_or_unknown_level",
                "skipped_still_dirty_after_rescan",
                "skipped_excluded_heldout", "exported_at")
            for key in dataset_snapshot) else None
    evidence = exam_report_or_none(report)
    student_rate = evidence["student_pass_rate"] if evidence else None
    teacher_rate = evidence["teacher_pass_rate"] if evidence else None
    # job-check-b: a fabricated passed=True with rates below the
    # written pass line (student >= 0.80, gap <= 0.10) never
    # registers; the verdict must agree with its own numbers.
    # job-check-d: exact/suffix/dot stub spellings registered
    # without the stub tag beside the prefixed ones.
    stub_named = _stub_named(model)
    if model is None or judged_snapshot is None \
            or judged_snapshot["count"] < 1 or student_rate is None \
            or type(is_stub) is not bool \
            or stub_named is not is_stub \
            or teacher_rate is None \
            or student_rate < PASS_MIN_STUDENT_RATE \
            or student_rate < teacher_rate - PASS_MAX_GAP_TO_TEACHER \
            or not callable(_safe_attr(registry, "register_model")):
        return {"registered": False,
                "reason": "考试报告或产出模型不合法，学生不许登记上岗。",
                "exam_status": job_text_or_none(
                    report.get("status"), max_len=64, allow_empty=True)}
    tags = ["distill-student", "route_grade:light"]
    if is_stub is True:
        tags.append("stub")
    try:
        metadata = registry.register_model(
            name=model,
            model_type="llm",
            description="蒸馏学生模型（已过考试门，挂 V9 路由轻档；学生失败由 Failover 升级老师）",
            training_data_hash=judged_snapshot["sha256"],
            tags=tags,
            eval_metrics={
                "student_pass_rate": student_rate,
                "teacher_pass_rate": teacher_rate,
            },
        )
    except Exception:
        return {"registered": False, "reason": "模型登记失败，未上岗。",
                "exam_status": None}
    model_id = job_identity_or_none(_safe_attr(metadata, "model_id"))
    if model_id is None:
        return {"registered": False,
                "reason": "模型登记回复不合法，未确认上岗。",
                "exam_status": None}
    return {"registered": True, "model_id": model_id, "tags": tags}


def build_student_first_chain(student_provider: Any, teacher_provider: Any):
    """上岗接线：学生优先、老师兜底的 Failover 链（既有钩子，不新造）。

    学生失败（可重试类）时 FailoverProvider 自动升级到老师，并在
    last_fell_back_from / last_served_model 上留痕。
    """
    from src.ai.providers import FailoverProvider

    return FailoverProvider(
        [student_provider, teacher_provider],
        labels=[
            str(_safe_attr(student_provider, "model") or "student"),
            str(_safe_attr(teacher_provider, "model") or "teacher"),
        ],
    )


def distill_savings(
    by_route: Sequence[Dict[str, Any]],
    *,
    student_price_per_1k: Optional[float],
    teacher_price_per_1k: Optional[float],
) -> Dict[str, Any]:
    """台账口径验节省：按 route_grade=light 的实际账算实际节省。

    实际节省 = light 档 token 若全走老师价的成本 − light 档实际成本。
    任一价格未知 → saved=None 如实标 unknown（与账本「未定价记
    unknown、不记 0 元」同一口径）。
    """
    # pricing-check: garbage rows/prices read unknown, never
    # crash and never a NaN/negative/inf "ok" saving. Prices
    # judged by the price authority, counts by cost tokens.
    from src.common.cost_value import cost_tokens_or_none
    from src.common.price_value import token_price_or_none

    # job-check-c: case-shadow / duplicate light rows first-wins
    # undercounted savings; every light row sums, garbage in any
    # light row reads unknown.
    from src.common.protocol_value import decoded_identity_text

    light_rows = []
    if type(by_route) in (list, tuple):
        # job-check-d: 10000 non-light rows hid the light ledger
        # behind the slice; scan bounded, collect every light row.
        # job-check-e: encoded light spelling is the same grade,
        # never a hidden ledger row.
        for row in by_route[:100000]:
            if type(row) is dict and type(row.get("route_grade")) is str \
                    and _fold_id(_decoded_job_word(
                        decoded_identity_text(
                            row["route_grade"]))).rstrip(
                                # exam-check-e: exam_fold now folds
                                # variant tail marks to ".", strip
                                # the canonical mark too.
                                ".。｡·・\u2022\u2027") == "light":
                light_rows.append(row)
    if not light_rows:
        return {"light_calls": 0, "light_tokens": 0, "saved_usd": None,
                "reason": "账本里还没有 light 档调用"}
    # job-check-d: missing counts defaulted 0 and read an ok
    # zero saving; absent ledger numbers are unknown.
    if any(_shadow_known_keys(
            r, ("route_grade", "calls", "tokens_in", "tokens_out"))
            for r in light_rows):
        # job-check-e: an encoded/shadow count key beside the
        # exact one is a second ledger row; savings unknown.
        return {"light_calls": 0, "light_tokens": 0,
                "saved_usd": None,
                "reason": "账本 light 档计数不合法，节省记 unknown 不记 0"}
    judged_rows = [(cost_tokens_or_none(r.get("calls")),
                    cost_tokens_or_none(r.get("tokens_in")),
                    cost_tokens_or_none(r.get("tokens_out")))
                   for r in light_rows]
    if any(v is None for row in judged_rows for v in row):
        calls = tokens_in = tokens_out = None
    else:
        calls = sum(r[0] for r in judged_rows)
        tokens_in = sum(r[1] for r in judged_rows)
        tokens_out = sum(r[2] for r in judged_rows)
    student_price = token_price_or_none(student_price_per_1k)
    teacher_price = token_price_or_none(teacher_price_per_1k)
    if calls is None or tokens_in is None or tokens_out is None:
        return {"light_calls": 0, "light_tokens": 0,
                "saved_usd": None,
                "reason": "账本 light 档计数不合法，节省记 unknown 不记 0"}
    tokens = tokens_in + tokens_out
    if student_price is None or teacher_price is None:
        return {"light_calls": calls, "light_tokens": tokens,
                "saved_usd": None, "reason": "有模型未定价，节省记 unknown 不记 0"}
    hypothetical = tokens / 1000.0 * teacher_price
    actual = tokens / 1000.0 * student_price
    return {
        "light_calls": calls,
        "light_tokens": tokens,
        "actual_cost_usd": round(actual, 6),
        "hypothetical_teacher_cost_usd": round(hypothetical, 6),
        "saved_usd": round(hypothetical - actual, 6),
        "reason": "ok",
    }


__all__ = [
    "CHANNEL_VERIFICATIONS",
    "MAX_TRAINING_COST_USD",
    "DeepSeekChannel",
    "FineTuneChannel",
    "FineTuneError",
    "FineTuneJobStore",
    "FineTuneService",
    "OpenAIChannel",
    "PASS_MAX_GAP_TO_TEACHER",
    "PASS_MIN_STUDENT_RATE",
    "StubChannel",
    "build_student_first_chain",
    "distill_savings",
    "estimate_training_cost_usd",
    "exam_items_from_heldout",
    "export_dataset",
    "register_student",
    "split_train_heldout",
]
