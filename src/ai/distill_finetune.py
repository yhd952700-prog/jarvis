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
    judged_example_row,
    judged_heldout_every,
    judged_id_set,
)
from src.common.poll_value import clean_poll_result, poll_job_id
from src.common.sqlite_store import SqliteCloseMixin, open_sqlite_schema
from src.ai.distill import (
    LEVEL_INTERNAL,
    LEVEL_PUBLIC,
    ExampleStore,
    sanitize_text,
)

logger = logging.getLogger(__name__)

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


def split_train_heldout(
    store: ExampleStore, *, heldout_every: int = 5
) -> Dict[str, List[Dict[str, Any]]]:
    """确定性切分训练集 / 留出考试集（按 example_id 排序后每 N 条抽 1）。

    考试集与训练集严格隔离：同一条范例只会落在一边；切分只按排序后
    的位置，与内容无关，可复现、可审计。
    """
    examples = [row for row in
                (judged_example_row(r)
                 for r in store.list_examples(limit=100000))
                if row is not None]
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
    excluded = judged_id_set(exclude_ids, "exclude_ids") or set()
    lines: List[str] = []
    skipped_level = 0
    skipped_dirty = 0
    skipped_excluded = 0
    for raw in store.list_examples(limit=100000):
        ex = judged_example_row(raw)
        if ex is None:
            skipped_level += 1
            continue
        if ex["example_id"] in excluded:
            skipped_excluded += 1
            continue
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
    if not isinstance(heldout, (list, tuple)):
        return items
    for raw in heldout:
        ex = judged_example_row(raw)
        if ex is None:
            continue
        phrases = [
            p.strip()
            for p in _split_phrases(ex["answer"])
            if len(p.strip()) >= 2
        ]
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
        return CHANNEL_VERIFICATIONS.get(self.name, {})

    def is_available(self) -> tuple[bool, str]:
        v = self.verification()
        if not v:
            return False, f"通道 {self.name} 未经官方文档核实，不许提交训练任务。"
        if not v.get("finetuning_offered"):
            return False, (
                f"{self.name} 官方不提供微调接口（{v.get('checked_on')} 核实："
                f"{v.get('note', '')}）"
            )
        if not v.get("available_to_us"):
            return False, (
                f"{self.name} 微调当前对我们不可用（{v.get('checked_on')} 核实："
                f"{v.get('note', '')}）"
            )
        if v.get("terms_ok_for_teacher_outputs") is not True:
            return False, "老师输出用于训练该通道学生的条款兼容性未确认，按红线不提交。"
        if not self.configured:
            return False, f"通道 {self.name} 尚未配置（没有可用的付费通道凭据），待 Hughes 付费通道。"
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
        job_id = "stub-job-" + uuid.uuid4().hex[:12]
        self._jobs[job_id] = {
            "job_id": job_id,
            "status": "succeeded",
            "base_model": base_model,
            "output_model": f"stub-student-{snapshot['version']}",
            "dataset_version": snapshot["version"],
        }
        return job_id

    def poll(self, job_id: str) -> Dict[str, Any]:
        judged = poll_job_id(job_id)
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
    try:
        raw_price = channel.price_per_1k_tokens()
    except Exception:
        return None
    price = token_price_or_none(raw_price)
    if price is None:
        return None
    tokens = estimate_tokens(jsonl)
    return round(tokens * judged_epochs / 1000.0 * price, 4)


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
        self._db_path = str(db_path or default_finetune_db())
        self._lock, self._conn = open_sqlite_schema(self._db_path, _SCHEMA)

    def record(self, job: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    job["job_id"], job["channel"], job.get("base_model", ""),
                    job.get("dataset_version", ""), job.get("dataset_sha256", ""),
                    int(job.get("dataset_count", 0)), job.get("estimated_cost_usd"),
                    job.get("status", ""), job.get("output_model", ""),
                    1 if job.get("is_stub") else 0, float(job.get("created_at", time.time())),
                ),
            )
            self._conn.commit()
        return job

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM finetune_jobs WHERE job_id = ?", (str(job_id),)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["is_stub"] = bool(item["is_stub"])
        return item

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM finetune_jobs ORDER BY created_at ASC"
            ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["is_stub"] = bool(item["is_stub"])
            out.append(item)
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
        if channel.is_stub and not allow_stub:
            return {
                "submitted": False,
                "status": "refused_stub",
                "reason": "这是离线桩通道，不产生真训练；真训练待 Hughes 付费通道。",
            }
        if not channel.is_stub:
            ok, reason = channel.is_available()
            if not ok:
                return {
                    "submitted": False,
                    "status": "awaiting_paid_channel",
                    "reason": reason,
                }
        estimate = estimate_training_cost_usd(channel, snapshot, epochs=epochs)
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
        job_id = channel.submit(snapshot, base_model=base_model, epochs=epochs)
        job = {
            "job_id": job_id,
            "channel": channel.name,
            "base_model": base_model,
            "dataset_version": snapshot["version"],
            "dataset_sha256": snapshot["sha256"],
            "dataset_count": snapshot["count"],
            "estimated_cost_usd": estimate,
            "status": "submitted",
            "output_model": "",
            "is_stub": channel.is_stub,
            "created_at": time.time(),
        }
        if self._store is not None:
            self._store.record(job)
        return {"submitted": True, "status": "submitted", "job": job}

    def poll_job(self, channel: FineTuneChannel, job_id: str) -> Dict[str, Any]:
        judged = poll_job_id(job_id)
        raw = channel.poll(judged) if judged is not None else None
        # Garbage/container poll results never ride into the store
        # or read as success: whitelist-clean, else unknown.
        result = clean_poll_result(raw, judged) or {
            "job_id": judged, "status": "unknown", "output_model": None}
        if self._store is not None and judged is not None:
            existing = self._store.get(judged)
            if existing is not None:
                existing["status"] = result.get("status", existing["status"])
                existing["output_model"] = result.get("output_model") or ""
                self._store.record(existing)
        return result


# ── 考试门 → 上岗 ────────────────────────────────────────────────

#: 达标线（成文，见证据 LINE-REPORT）：学生通过率 ≥ 0.80，且不低于
#: 老师通过率 − 0.10，且学生单题成本 < 老师单题成本。三条全过才上岗。
PASS_MIN_STUDENT_RATE = 0.80
PASS_MAX_GAP_TO_TEACHER = 0.10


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
    if exam_report.get("passed") is not True:
        return {
            "registered": False,
            "reason": "考试门未通过（或没有评测报告），学生不许登记上岗。",
            "exam_status": exam_report.get("status"),
        }
    tags = ["distill-student", "route_grade:light"]
    if is_stub:
        tags.append("stub")
    metadata = registry.register_model(
        name=output_model,
        model_type="llm",
        description="蒸馏学生模型（已过考试门，挂 V9 路由轻档；学生失败由 Failover 升级老师）",
        training_data_hash=dataset_snapshot["sha256"],
        tags=tags,
        eval_metrics={
            "student_pass_rate": float(exam_report.get("student_pass_rate", 0.0)),
            "teacher_pass_rate": float(exam_report.get("teacher_pass_rate", 0.0)),
        },
    )
    return {"registered": True, "model_id": metadata.model_id, "tags": tags}


def build_student_first_chain(student_provider: Any, teacher_provider: Any):
    """上岗接线：学生优先、老师兜底的 Failover 链（既有钩子，不新造）。

    学生失败（可重试类）时 FailoverProvider 自动升级到老师，并在
    last_fell_back_from / last_served_model 上留痕。
    """
    from src.ai.providers import FailoverProvider

    return FailoverProvider(
        [student_provider, teacher_provider],
        labels=[
            str(getattr(student_provider, "model", "") or "student"),
            str(getattr(teacher_provider, "model", "") or "teacher"),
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

    light = None
    if type(by_route) in (list, tuple):
        for row in by_route:
            if type(row) is dict \
                    and row.get("route_grade") == "light":
                light = row
                break
    if light is None:
        return {"light_calls": 0, "light_tokens": 0, "saved_usd": None,
                "reason": "账本里还没有 light 档调用"}
    calls = cost_tokens_or_none(light.get("calls", 0))
    tokens_in = cost_tokens_or_none(light.get("tokens_in", 0))
    tokens_out = cost_tokens_or_none(light.get("tokens_out", 0))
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
