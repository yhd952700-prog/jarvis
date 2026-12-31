"""In-process asynchronous ingest jobs (progress + cancellation).

The knowledge store is a process-level SQLite singleton, so jobs are intentionally
in-process: no broker dependency, no new requirement. A job id is returned
immediately; progress is observable and cancellation is honoured at the next
**page boundary** (file import) or the next **chunk boundary** (raw text).

Two job shapes share one ledger:

* ``submit(text, ...)`` -- raw text, progress in chunks;
* ``submit_file(source, filename, ...)`` -- a real upload, progress in **pages**.
  The HTTP layer streams the body to a temporary file and passes its **path**
  (raw ``bytes`` stay accepted for in-process callers), so a queued job does
  not hold a 20MB copy. The worker deletes the temp file on success, failure
  and cancellation. Extraction reports one step per parsed PDF page (blank
  pages included) and embedding reports one step per source page, so
  ``progress_percent`` is computed from counted pages, never from a timer.
  DOCX / HTML / TXT have no pages and fall back to chunk progress.

Partial-ingest policy: **all-or-nothing (全回滚)**. Vectors are computed before
anything is written, and the store swap is one transaction, so a cancelled job
leaves zero chunks/vectors/FTS rows/hash rows behind. Cancelling during
*extraction* writes even less: nothing is written at all.

A garbled text layer (``\ufffd`` / tofu blocks above the ratio threshold) fails
the job with ``error_code="low_quality_extraction"`` unless the caller passed
``allow_low_quality=True`` -- the file is never silently stored as bad corpus.

Limitation (stated, not hidden): jobs live in memory. A process restart loses
job records (the ingested data itself is already durable, or absent). Jobs that
already finished are kept for inspection but are never resumed.
"""

from __future__ import annotations

import errno
import logging
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Union

from .documents import (
    IngestCancelled,
    KnowledgeDocumentService,
    KnowledgeScope,
    get_knowledge_service,
    scoped_document_id,
)
from .extractors import ExtractionCancelled, ExtractionError, LowQualityText
from .extractors import extract_document
from src._time import utc_now_iso_aware_seconds as _now
from src.common.pool_bounds import bounded_workers
from src.common.ingest_value import (
    clean_ingest_mapping, clean_ingest_outcome, judged_ingest_count,
    judged_ingest_error_code, judged_ingest_pages, judged_ingest_source,
    judged_ingest_text)
from src.common.queue_value import (
    clean_queue_mapping, judged_queue_cap, judged_queue_count,
    judged_queue_flag, judged_queue_id, judged_queue_text,
    judged_queue_timeout)

logger = logging.getLogger("jarvis.knowledge.ingest_jobs")

_TERMINAL = frozenset({"succeeded", "failed", "cancelled"})
_MAX_RETAINED_JOBS = 200
# 队列上限：`max_workers=2` 但原来 ``ThreadPoolExecutor`` 的待执行队列无界，
# 每个上传（payload 最多 20MB）都被闭包捕获驻留内存，很容易把进程拖垮。
# 达到上限时**明确拒绝**（提交方收到 IngestQueueFull / HTTP 429），而不是继续
# 把任务塞进无界队列。
_MAX_QUEUED_JOBS = 32
_PARTIAL_POLICY = "all-or-nothing（取消后不写入任何分块，不会留下半成品）"


def _judge_ingest(method: str, params: dict[str, Any]) -> dict[str, Any]:
    """One ingest-job verdict from the TS sole authority.

    Dual-engine split (283rd A): the error-code/message,
    progress-percent and queue-limit judgement lives ONLY
    in ``sidecar/src/ingest-job-judgement.ts`` (IPC
    ``ops.ingest_job``, global_legacy envelope). This
    module probes in the old order and refills exception
    code/message text locally; typed facts only cross
    IPC. Core unavailable raises (fail-closed); no
    verdict is fabricated locally.
    """
    from src.dual_engine.ingest_job_judgement import GLOBAL_SPACE, judge

    return judge(method, GLOBAL_SPACE, params)


def _max_queued_jobs() -> int:
    raw = (os.environ.get("JARVIS_INGEST_MAX_QUEUED") or "").strip()
    if not raw:
        verdict = _judge_ingest("queue_limit", {"raw_empty": True})
        return int(verdict["limit_text"])
    try:
        value = int(raw)
    except ValueError:
        verdict = _judge_ingest(
            "queue_limit", {"raw_empty": False, "parse_ok": False})
        return int(verdict["limit_text"])
    verdict = _judge_ingest(
        "queue_limit",
        {"raw_empty": False, "parse_ok": True,
         "value_text": str(value)})
    return int(verdict["limit_text"])


class IngestQueueFull(RuntimeError):
    """入队被拒绝：未结束的入库任务已达到上限。"""

    code = "ingest_queue_full"

    def __init__(self, pending: int, limit: int) -> None:
        super().__init__(
            f"知识库入库队列已满（当前未结束任务 {pending} 个，上限 {limit} 个）；"
            "请等待已有任务完成或取消后重试。"
        )
        self.pending = pending
        self.limit = limit


def _cleanup_source(source: Any) -> None:
    """删除上传临时文件；bytes 输入没有文件可删。失败只记日志。"""
    judged = judged_ingest_source(source)
    if judged is None or isinstance(judged, bytes):
        return
    try:
        Path(judged).unlink(missing_ok=True)
    except (OSError, TypeError, ValueError):
        logger.warning("knowledge ingest temp file could not be removed: %s", source)


#: 入库失败对外的中文文案。异常原文（类名、路径、底层报错）只进服务端日志，
#: 绝不出现在 ``job.error``——它是直接上屏的字段。
_INGEST_ERROR_MESSAGES: Dict[str, str] = {
    "unsupported_file_type": (
        "这个文件格式暂不支持，文件没有入库。请转换成 PDF、Word 或纯文本后重试。"
    ),
    "file_too_large": "文件太大，文件没有入库。请拆分或压缩后重试。",
    "too_many_pages": "文件页数太多，文件没有入库。请拆分后重试。",
    "empty_document": "解析失败：文件里没有可用的文字，文件没有入库。请换一个文件后重试。",
    "pdf_no_text_layer": (
        "解析失败：这个 PDF 没有可提取的文字层（可能是扫描件）。"
        "请先做文字识别，或换一个文件后重试。"
    ),
    "pdf_encrypted": "解析失败：这个 PDF 已加密，文件没有入库。请解除密码后重试。",
    "corrupted_document": "解析失败：文件已损坏，文件没有入库。请换一个文件后重试。",
    "pdf_page_timeout": (
        "解析失败：PDF 里有一页内容异常复杂，超过单页解析时限，文件没有入库。"
        "请拆分或压缩该页后重试。"
    ),
    "extraction_failed": "解析失败：无法读取这个文件的内容，文件没有入库。请换一个文件后重试。",
    "low_quality_extraction": (
        "解析失败：提取出的文字太少或质量过低，文件没有入库。"
        "请换一个文件；确认内容可用时，可允许低质量入库后重试。"
    ),
    "extraction_cancelled": "任务已取消，没有写入任何内容。",
    "ingest_queue_full": "当前排队入库的文件太多，暂时无法接收新文件。请稍后重试。",
    "disk_full": "磁盘空间不足，文件没有入库。请清理空间后重试。",
    "service_unavailable": (
        "本地解析或向量服务暂时不可用，文件没有入库。请稍后重试；"
        "如果反复出现，请导出诊断包。"
    ),
    "ingest_failed": (
        "处理失败，本次没有入库。请稍后重试；如果反复出现，请导出诊断包。"
    ),
}


def _classify_ingest_error(exc: Exception) -> dict[str, Any]:
    """Probe in the old order; the TS core decides the code.

    Returns the verdict plus the locally refilled business
    code text (``local_code``, only for the code branch);
    exception/code text never crosses IPC.
    """
    code = judged_ingest_error_code(getattr(exc, "code", None))
    if code:
        local_code = code
        verdict = _judge_ingest(
            "classify",
            {"phase": "code", "code_taken": True,
             "message_known": local_code in _INGEST_ERROR_MESSAGES})
        return {"verdict": verdict, "local_code": local_code}
    if isinstance(exc, OSError) and getattr(exc, "errno", None) == errno.ENOSPC:
        verdict = _judge_ingest(
            "classify",
            {"phase": "enospc", "code_taken": False,
             "enospc_taken": True})
        return {"verdict": verdict, "local_code": None}
    name = type(exc).__name__.lower()
    if any(token in name for token in ("unavailable", "timeout", "connection")):
        verdict = _judge_ingest(
            "classify",
            {"phase": "name_token", "code_taken": False,
             "enospc_taken": False, "name_token_taken": True})
        return {"verdict": verdict, "local_code": None}
    if isinstance(exc, ExtractionError):
        verdict = _judge_ingest(
            "classify",
            {"phase": "extraction", "code_taken": False,
             "enospc_taken": False, "name_token_taken": False,
             "extraction_taken": True})
        return {"verdict": verdict, "local_code": None}
    if isinstance(exc, OSError):
        verdict = _judge_ingest(
            "classify",
            {"phase": "oserror", "code_taken": False,
             "enospc_taken": False, "name_token_taken": False,
             "extraction_taken": False, "oserror_taken": True,
             "errno_is_enospc": bool(
                 getattr(exc, "errno", None) == errno.ENOSPC)})
        return {"verdict": verdict, "local_code": None}
    verdict = _judge_ingest(
        "classify",
        {"phase": "fallback", "code_taken": False,
         "enospc_taken": False, "name_token_taken": False,
         "extraction_taken": False, "oserror_taken": False})
    return {"verdict": verdict, "local_code": None}


def _friendly_ingest_error(exc: Exception) -> dict[str, str]:
    """返回 ``{"code","message"}``：message 是可直接上屏的中文，原文只进日志。

    Code/message branch is the TS core's verdict; the
    business code text and message text are refilled
    locally and never cross IPC.
    """
    classified = _classify_ingest_error(exc)
    verdict = classified["verdict"]
    code = classified["local_code"] \
        if verdict["outcome"] == "code" else verdict["code"]
    if verdict["message"] == "known":
        message = _INGEST_ERROR_MESSAGES[code]
    else:
        message = _INGEST_ERROR_MESSAGES["ingest_failed"]
    return {"code": code, "message": message}


def _safe_quality_summary(quality: Any) -> Optional[Dict[str, Any]]:
    if quality is None:
        return None
    try:
        summary = quality.summary()
    except Exception:  # noqa: BLE001 - 质量摘要坏不拖死入库终态
        return None
    return clean_queue_mapping(summary)


def _safe_extraction_summary(extracted: Any) -> Dict[str, Any]:
    try:
        summary = extracted.summary()
    except Exception:  # noqa: BLE001 - 摘要坏不否决已入库
        return {}
    return clean_ingest_mapping(summary)


@dataclass
class _Job:
    job_id: str
    document_id: str
    owner_account_id: str = ""
    space_id: str = ""
    source: str = "text"
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    status: str = "queued"
    phase: str = "queued"
    total_chunks: int = 0
    processed_chunks: int = 0
    #: Paged progress. ``total_pages`` is 0 for formats without pages.
    total_pages: int = 0
    extracted_pages: int = 0
    embedded_pages: int = 0
    quality: Optional[Dict[str, Any]] = None
    allow_low_quality: bool = False
    error_code: Optional[str] = None
    cancel_requested: bool = False
    created_at: str = field(default_factory=_now)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    note: Optional[str] = None

    def progress_percent(self) -> float:
        """Determinate progress from counted work, never from elapsed time.

        A paged job has two page-sized phases (extraction, embedding), so each
        counted page is worth 1/(2*total_pages). Until the job really succeeds
        the value is capped at 99.0: 100% means committed, not "almost there".
        """
        if self.status == "succeeded":
            verdict = _judge_ingest(
                "progress",
                {"phase": "succeeded", "status_succeeded": True})
            return float(verdict["percent_text"])
        total_pages = judged_queue_count(self.total_pages)
        if total_pages > 0:
            params = {"phase": "paged", "status_succeeded": False}
            params["extracted_pages"] = judged_queue_count(self.extracted_pages)
            params["embedded_pages"] = judged_queue_count(self.embedded_pages)
            params["total_pages"] = total_pages
            verdict = _judge_ingest("progress", params)
            if verdict.get("zero_division"):
                raise ZeroDivisionError("float division by zero")
            return float(verdict["percent_text"])
        total_chunks = judged_queue_count(self.total_chunks)
        if total_chunks > 0:
            params = {"phase": "chunked",
                      "status_succeeded": False,
                      "total_pages": total_pages}
            params["processed_chunks"] = judged_queue_count(self.processed_chunks)
            params["total_chunks"] = total_chunks
            verdict = _judge_ingest("progress", params)
            if verdict.get("zero_division"):
                raise ZeroDivisionError("float division by zero")
            return float(verdict["percent_text"])
        verdict = _judge_ingest(
            "progress",
            {"phase": "idle", "status_succeeded": False,
             "total_pages": total_pages,
             "total_chunks": total_chunks})
        return float(verdict["percent_text"])

    def snapshot(self) -> Dict[str, Any]:
        # 读面清洗（queue-check）：变异垃圾不骑行，敏感键剥离。
        return {
            "job_id": judged_queue_id(self.job_id),
            "document_id": judged_queue_text(self.document_id, 4096),
            "owner_account_id": judged_queue_text(self.owner_account_id),
            "space_id": judged_queue_text(self.space_id),
            "source": judged_queue_text(self.source) or "text",
            "file_name": judged_queue_text(self.file_name) or None,
            "file_type": judged_queue_text(self.file_type) or None,
            "status": judged_queue_text(self.status) or "queued",
            "phase": judged_queue_text(self.phase) or "queued",
            "total_chunks": judged_queue_count(self.total_chunks),
            "processed_chunks": judged_queue_count(self.processed_chunks),
            "total_pages": judged_queue_count(self.total_pages),
            "extracted_pages": judged_queue_count(self.extracted_pages),
            "embedded_pages": judged_queue_count(self.embedded_pages),
            "processed_pages": judged_queue_count(self.extracted_pages)
            + judged_queue_count(self.embedded_pages),
            "progress_percent": self.progress_percent(),
            "quality": clean_queue_mapping(self.quality),
            "allow_low_quality": judged_queue_flag(self.allow_low_quality),
            "cancel_requested": judged_queue_flag(self.cancel_requested),
            "created_at": judged_ingest_text(self.created_at, 128) or "",
            "started_at": judged_ingest_text(self.started_at, 128),
            "finished_at": judged_ingest_text(self.finished_at, 128),
            "error": judged_ingest_text(self.error, 4096),
            "error_code": judged_ingest_error_code(self.error_code),
            "result": clean_queue_mapping(self.result),
            "note": judged_ingest_text(self.note, 4096),
            "partial_commit_policy": _PARTIAL_POLICY,
        }


class IngestJobManager:
    """Submit / inspect / cancel asynchronous ingest jobs."""

    def __init__(
        self,
        service_factory: Optional[Callable[[], KnowledgeDocumentService]] = None,
        max_workers: int = 2,
        max_queued: Optional[int] = None,
    ) -> None:
        self._service_factory = service_factory or get_knowledge_service
        self._lock = threading.RLock()
        self._jobs: Dict[str, _Job] = {}
        self._cancel_events: Dict[str, threading.Event] = {}
        self._done_events: Dict[str, threading.Event] = {}
        self._max_queued = (judged_queue_cap(max_queued, _MAX_QUEUED_JOBS)
                            if max_queued is not None else _max_queued_jobs())
        # 入库是 CPU/IO 重活且 store 单例：worker 钳 [1,8]，配置天文数字不拉爆线程。
        self._max_workers = bounded_workers(max_workers, default=2, cap=8)
        self._executor: Optional[ThreadPoolExecutor] = ThreadPoolExecutor(
            max_workers=self._max_workers, thread_name_prefix="kb-ingest"
        )

    def _ensure_executor_locked(self) -> ThreadPoolExecutor:
        # shutdown 后重开：懒重建 worker 池，绝不把 job 登记成
        # queued 后再在已关 executor 上 submit 抛错留永久挂起。
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self._max_workers, thread_name_prefix="kb-ingest"
            )
        return self._executor

    # -- lifecycle ---------------------------------------------------------
    def submit(
        self,
        text: str,
        doc_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        *,
        owner_account_id: str = "",
        space_id: str = "",
    ) -> Dict[str, Any]:
        return self._submit(
            "text", text, None, doc_id, metadata, False,
            owner_account_id, space_id,
        )

    def submit_file(
        self,
        source: Union[bytes, os.PathLike[str], str],
        filename: str,
        doc_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        allow_low_quality: bool = False,
        *,
        owner_account_id: str = "",
        space_id: str = "",
    ) -> Dict[str, Any]:
        """Queue an ingest job that starts from an upload source.

        ``source`` is preferably a **filesystem path** to the temporary upload:
        extraction runs inside the worker from that path, so the job never holds
        a full 20MB byte copy while queued, and the worker removes the file on
        success / failure / cancellation. Raw ``bytes`` remain accepted for
        in-process callers (tests); the HTTP layer always passes a path.

        Extraction runs inside the worker, so the HTTP request returns at once
        and a 300-page PDF reports real page progress instead of blocking.
        """
        return self._submit(
            "file",
            source,
            filename,
            doc_id,
            metadata,
            allow_low_quality,
            owner_account_id,
            space_id,
        )

    def _submit(
        self,
        source: str,
        payload: Any,
        filename: Optional[str],
        doc_id: Optional[str],
        metadata: Optional[Dict[str, Any]],
        allow_low_quality: bool,
        owner_account_id: str = "",
        space_id: str = "",
    ) -> Dict[str, Any]:
        if source == "text":
            if not isinstance(payload, str):
                raise ValueError("invalid ingest text")
        else:
            payload = judged_ingest_source(payload)
            if payload is None:
                raise ValueError("invalid ingest source")
        owner = judged_queue_text(owner_account_id)
        space = judged_queue_text(space_id)
        filename = judged_queue_text(filename) or None
        doc_id = judged_queue_text(doc_id) or None
        allow_low_quality = judged_queue_flag(allow_low_quality)
        job = _Job(
            job_id=uuid.uuid4().hex,
            document_id=scoped_document_id(
                owner, doc_id or filename, space or None
            ),
            owner_account_id=owner,
            space_id=space,
            source=source,
            file_name=filename,
            allow_low_quality=allow_low_quality,
            phase="queued",
        )
        cancel_event = threading.Event()
        done_event = threading.Event()
        with self._lock:
            self._prune_locked()
            pending = sum(1 for j in self._jobs.values() if j.status not in _TERMINAL)
            if pending >= self._max_queued:
                raise IngestQueueFull(pending, self._max_queued)
            self._jobs[job.job_id] = job
            self._cancel_events[job.job_id] = cancel_event
            self._done_events[job.job_id] = done_event
            runner = self._run if source == "text" else self._run_file
            try:
                # 登记与 submit 同锁：shutdown 不能插进中间把 job
                # 留成永久 queued；shutdown 后此处懒重建池重开。
                self._ensure_executor_locked().submit(
                    runner,
                    job.job_id,
                    payload,
                    filename,
                    clean_queue_mapping(metadata) or {},
                    allow_low_quality,
                    owner,
                    space,
                    cancel_event,
                    done_event,
                )
            except Exception:
                self._jobs.pop(job.job_id, None)
                self._cancel_events.pop(job.job_id, None)
                self._done_events.pop(job.job_id, None)
                raise
        return job.snapshot()

    def get(
        self, job_id: str, scope: Optional[KnowledgeScope] = None
    ) -> Optional[Dict[str, Any]]:
        judged_id = judged_queue_id(job_id)
        if not judged_id:
            return None
        with self._lock:
            job = self._jobs.get(judged_id)
            if job is None:
                return None
            if scope is not None and not scope.covers(
                job.owner_account_id, job.space_id
            ):
                return None
            return job.snapshot()

    def cancel(
        self, job_id: str, scope: Optional[KnowledgeScope] = None
    ) -> Optional[Dict[str, Any]]:
        """Request cancellation; it lands at the next chunk boundary."""
        judged_id = judged_queue_id(job_id)
        if not judged_id:
            return None
        with self._lock:
            job = self._jobs.get(judged_id)
            if job is None:
                return None
            if scope is not None and not scope.may_write(
                job.owner_account_id, job.space_id
            ):
                return None
            if job.status in _TERMINAL:
                return {
                    **job.snapshot(),
                    "cancel_accepted": False,
                    "reason": "任务已结束，取消请求未生效",
                }
            event = self._cancel_events.get(judged_id)
            if event is not None:
                event.set()
            job.cancel_requested = True
            if job.phase == "extracting":
                reason = "取消将在下一个页边界生效；尚未写入任何数据（全回滚）"
            else:
                reason = "取消将在下一个分块边界生效；已入库内容按全回滚处理"
            return {
                **job.snapshot(),
                "cancel_accepted": True,
                "reason": reason,
            }

    def wait(
        self,
        job_id: str,
        timeout: float = 30.0,
        scope: Optional[KnowledgeScope] = None,
    ) -> Optional[Dict[str, Any]]:
        """Block until the job leaves the running state (tests / callers)."""
        judged_id = judged_queue_id(job_id)
        if not judged_id:
            return None
        with self._lock:
            done = self._done_events.get(judged_id)
        if done is not None:
            done.wait(judged_queue_timeout(timeout, 30.0))
        return self.get(judged_id, scope)

    def shutdown(self) -> None:
        from src.common.halt_value import callable_attr_or_none

        with self._lock:
            executor, self._executor = self._executor, None
        halt = callable_attr_or_none(executor, "shutdown")
        if halt is not None:
            halt(wait=False)

    # -- worker ------------------------------------------------------------
    def _run(
        self,
        job_id: str,
        text: str,
        filename: Optional[str],
        metadata: Dict[str, Any],
        allow_low_quality: bool,
        owner_account_id: str,
        space_id: str,
        cancel_event: threading.Event,
        done_event: threading.Event,
    ) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.status = "running"
            job.phase = "embedding"
            job.started_at = _now()

        def on_progress(processed: int, total: int) -> None:
            processed = judged_ingest_count(processed)
            total = judged_ingest_count(total)
            with self._lock:
                job.total_chunks = total
                job.processed_chunks = processed
                job.phase = "embedding" if processed < total else "committing"

        try:
            service = self._service_factory()
            outcome = clean_ingest_outcome(service.ingest(
                text,
                doc_id=job.document_id,
                metadata=metadata,
                on_progress=on_progress,
                cancel_event=cancel_event,
                owner_account_id=owner_account_id,
                space_id=space_id or None,
            ))
        except IngestCancelled as exc:
            with self._lock:
                job.status = "cancelled"
                job.phase = "cancelled"
                job.total_chunks = judged_ingest_count(exc.total)
                job.processed_chunks = judged_ingest_count(exc.processed)
                job.finished_at = _now()
                job.result = {
                    "committed_chunks": 0,
                    "partial_commit_policy": _PARTIAL_POLICY,
                }
                job.note = "已取消；未写入任何分块（全回滚）"
            logger.info(
                "knowledge ingest job %s cancelled at chunk boundary %d/%d",
                job_id,
                judged_ingest_count(exc.processed),
                judged_ingest_count(exc.total),
            )
        except Exception as exc:  # noqa: BLE001 - reported to the caller
            error = _friendly_ingest_error(exc)
            with self._lock:
                job.status = "failed"
                job.phase = "failed"
                job.finished_at = _now()
                job.error = error["message"]
                job.error_code = error["code"]
            logger.error(
                "knowledge ingest job %s failed: %s", job_id, exc, exc_info=True
            )
        else:
            with self._lock:
                job.status = "succeeded"
                job.phase = "done"
                job.finished_at = _now()
                job.result = outcome
                if job.total_chunks:
                    job.processed_chunks = job.total_chunks
                    job.total_chunks = max(
                        job.total_chunks, outcome["chunks"])
                else:
                    job.total_chunks = outcome["chunks"]
                    job.processed_chunks = job.total_chunks
                if job.cancel_requested:
                    job.note = (
                        "取消请求到达时已越过最后一个分块边界，入库已完成；"
                        "如需撤销请调用删除接口"
                    )
            logger.info(
                "knowledge ingest job %s succeeded: document=%s chunks=%s",
                job_id,
                job.document_id,
                outcome.get("chunks"),
            )
        finally:
            done_event.set()

    def _run_file(
        self,
        job_id: str,
        source: Union[bytes, os.PathLike[str], str],
        filename: Optional[str],
        metadata: Dict[str, Any],
        allow_low_quality: bool,
        owner_account_id: str,
        space_id: str,
        cancel_event: threading.Event,
        done_event: threading.Event,
    ) -> None:
        """Worker wrapper: always removes a temp upload and signals completion."""
        try:
            self._process_file(
                job_id,
                source,
                filename,
                metadata,
                allow_low_quality,
                owner_account_id,
                space_id,
                cancel_event,
            )
        finally:
            _cleanup_source(source)
            done_event.set()

    def _process_file(
        self,
        job_id: str,
        source: Union[bytes, os.PathLike[str], str],
        filename: Optional[str],
        metadata: Dict[str, Any],
        allow_low_quality: bool,
        owner_account_id: str,
        space_id: str,
        cancel_event: threading.Event,
    ) -> None:
        """Extract -> embed -> commit, with page-counted progress throughout."""
        name = filename or ""
        with self._lock:
            job = self._jobs[job_id]
        if cancel_event.is_set():
            # 排队期间已请求取消：不解析、不嵌入，直接回滚。
            self._mark_cancelled(job, note="已取消（尚未开始解析；未写入任何数据）")
            logger.info("knowledge file job %s cancelled before extraction", job_id)
            return
        with self._lock:
            job.status = "running"
            job.phase = "extracting"
            job.started_at = _now()

        def on_page(processed: int, total: int) -> None:
            with self._lock:
                job.total_pages = judged_ingest_count(total)
                job.extracted_pages = judged_ingest_count(processed)
                job.phase = "extracting"

        def on_progress(processed: int, total: int) -> None:
            processed = judged_ingest_count(processed)
            total = judged_ingest_count(total)
            with self._lock:
                job.total_chunks = total
                job.processed_chunks = processed
                job.phase = "embedding" if processed < total else "committing"

        def on_page_progress(processed: int, total: int) -> None:
            processed = judged_ingest_count(processed)
            total = judged_ingest_count(total)
            with self._lock:
                job.total_pages = job.total_pages or total
                job.embedded_pages = processed
                job.phase = "embedding" if processed < total else "committing"

        try:
            extracted = extract_document(
                source,
                name,
                allow_low_quality=allow_low_quality,
                on_page=on_page,
                cancel_event=cancel_event,
            )
        except ExtractionCancelled as exc:
            self._mark_cancelled(
                job, processed_pages=exc.processed, total_pages=exc.total,
                note="已取消；尚未写入任何数据（全回滚）",
            )
            logger.info(
                "knowledge file job %s cancelled during extraction at page %d/%d",
                job_id, exc.processed, exc.total,
            )
            return
        except LowQualityText as exc:
            self._mark_failed(
                job, exc, quality=_safe_quality_summary(exc.quality))
            logger.error("knowledge file job %s refused low-quality text", job_id)
            return
        except ExtractionError as exc:
            self._mark_failed(job, exc)
            logger.error("knowledge file job %s extraction failed: %s", job_id, exc)
            return
        except Exception as exc:  # noqa: BLE001 - reported to the caller
            self._mark_failed(job, exc)
            logger.error("knowledge file job %s failed: %s", job_id, exc)
            return

        if not isinstance(getattr(extracted, "text", None), str):
            self._mark_failed(
                job, ExtractionError("extracted text is not text"))
            return
        page_count = judged_ingest_count(
            getattr(extracted, "page_count", 0))
        file_type = judged_ingest_text(
            getattr(extracted, "file_type", None), 128)
        with self._lock:
            job.file_type = file_type
            job.quality = _safe_quality_summary(
                getattr(extracted, "quality", None))
            job.extracted_pages = page_count or job.extracted_pages
            job.total_pages = page_count or job.total_pages
            job.phase = "embedding"

        document_metadata: Dict[str, Any] = {
            "source": name,
            "filename": name,
            "file_type": file_type,
            **clean_ingest_mapping(getattr(extracted, "metadata", None)),
        }
        title = judged_ingest_text(getattr(extracted, "title", None), 512)
        if title:
            document_metadata["title"] = title
        document_metadata.update(clean_ingest_mapping(metadata))

        try:
            service = self._service_factory()
            outcome = clean_ingest_outcome(service.ingest(
                extracted.text,
                doc_id=job.document_id,
                metadata=document_metadata,
                pages=judged_ingest_pages(
                    getattr(extracted, "pages", None)),
                on_progress=on_progress,
                on_page_progress=on_page_progress,
                cancel_event=cancel_event,
                owner_account_id=owner_account_id,
                space_id=space_id or None,
            ))
        except IngestCancelled as exc:
            self._mark_cancelled(
                job,
                processed_chunks=exc.processed,
                total_chunks=exc.total,
                note="已取消；未写入任何分块（全回滚）",
            )
            logger.info(
                "knowledge file job %s cancelled at chunk boundary %d/%d",
                job_id, exc.processed, exc.total,
            )
        except Exception as exc:  # noqa: BLE001 - reported to the caller
            self._mark_failed(job, exc)
            logger.error("knowledge file job %s failed: %s", job_id, exc)
        else:
            with self._lock:
                job.status = "succeeded"
                job.phase = "done"
                job.finished_at = _now()
                job.total_chunks = outcome["chunks"]
                job.processed_chunks = job.total_chunks
                if job.total_pages:
                    job.extracted_pages = job.total_pages
                    job.embedded_pages = job.total_pages
                job.result = {
                    **outcome,
                    "extraction": _safe_extraction_summary(extracted)}
                if job.cancel_requested:
                    job.note = (
                        "取消请求到达时已越过最后一个边界，入库已完成；"
                        "如需撤销请调用删除接口"
                    )
            logger.info(
                "knowledge file job %s succeeded: document=%s chunks=%s pages=%s",
                job_id, job.document_id, outcome.get("chunks"), job.total_pages,
            )

    def _mark_cancelled(
        self,
        job: _Job,
        *,
        processed_pages: int = 0,
        total_pages: int = 0,
        processed_chunks: int = 0,
        total_chunks: int = 0,
        note: str,
    ) -> None:
        with self._lock:
            job.status = "cancelled"
            job.phase = "cancelled"
            job.extracted_pages = (
                judged_ingest_count(processed_pages)
                or job.extracted_pages)
            job.total_pages = (
                judged_ingest_count(total_pages) or job.total_pages)
            job.processed_chunks = judged_ingest_count(processed_chunks)
            job.total_chunks = (
                judged_ingest_count(total_chunks) or job.total_chunks)
            job.finished_at = _now()
            job.result = {
                "committed_chunks": 0,
                "partial_commit_policy": _PARTIAL_POLICY,
            }
            job.note = note

    def _mark_failed(
        self,
        job: _Job,
        exc: Exception,
        quality: Optional[Dict[str, Any]] = None,
    ) -> None:
        error = _friendly_ingest_error(exc)
        with self._lock:
            job.status = "failed"
            job.phase = "failed"
            job.finished_at = _now()
            # 上屏字段只放中文分类原因；异常类名/原文只进日志与诊断包。
            job.error = error["message"]
            job.error_code = error["code"]
            if quality is not None:
                job.quality = clean_ingest_mapping(quality)
                job.note = (
                    "提取质量差，未入库；确认要走这一步请用 allow_low_quality=true 重新提交"
                )

    def _prune_locked(self) -> None:
        """Drop the oldest finished job record when the ledger grows too large."""
        for job_id in list(self._jobs):
            if len(self._jobs) < _MAX_RETAINED_JOBS:
                return
            job = self._jobs[job_id]
            if job.status in _TERMINAL:
                del self._jobs[job_id]
                self._cancel_events.pop(job_id, None)
                self._done_events.pop(job_id, None)


_MANAGER: Optional[IngestJobManager] = None
_MANAGER_LOCK = threading.Lock()


def get_ingest_job_manager() -> IngestJobManager:
    global _MANAGER
    if _MANAGER is not None:
        return _MANAGER
    with _MANAGER_LOCK:
        if _MANAGER is None:
            _MANAGER = IngestJobManager()
    return _MANAGER


def reset_ingest_job_manager() -> None:
    """Test helper: stop the worker pool and forget every job record."""
    global _MANAGER
    with _MANAGER_LOCK:
        if _MANAGER is not None:
            _MANAGER.shutdown()
        _MANAGER = None
