"""贾维斯对话 HTTP 端点。

- ``POST /v1/chat``          发送一条消息，返回结构化回复
- ``GET  /v1/chat/stats``    查看会话统计

每个 ``session_id`` 维护独立的多轮历史（不串会话）。默认 session "default"。
provider 由环境变量 AI_PROVIDER_TYPE / AI_PROVIDER_MODEL 控制（默认 ollama）。
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt, field_validator
from sse_starlette.sse import EventSourceResponse

from .knowledge_context import (
    _prompt_lock,
    build_knowledge_context,
    knowledge_prompt,
    public_metadata,
)
from ..ai.distill import fewshot_prompt as _fewshot_prompt
from .policy import require_human_principal
from ..common.interrupt_value import is_interrupted as _is_interrupted
from .account_context import (
    AccountContext,
    audit_key_use,
    deny,
    key_scope_for,
    require_account_principal,
)
from ..kernels.identity import _accounts
from .account_usage import record_usage
from ..ai.conversation_store import ConversationStoreError
from ..common.attachment_value import (
    attachment_display_name, attachment_name_or_none,
    attachment_path_or_none, chat_attachment_paths)
from ..common.limit_value import clamped_limit
from ..common.stream_admission import (
    DeferredLeaseRelease,
    ManagedStream,
    StreamAdmissionBusy,
    acquire_stream_lease,
)
from ..common.query_value import query_offset
from ..common.search_value import (
    search_count,
    search_flag,
    search_hit_row,
    search_limit,
    search_text_or_empty,
)
from ..common.mood_value import mood_for_prompt
from ..common.profile_value import profile_for_prompt
from ..common.principal_names import HUMAN_ID_PREFIX, normalize_principal
from ..ai.context_budget import estimate_tokens
from ..ai.model_config import ModelConfigError
from ..ai.reasoned_reply import structure_reply
from ..ai.usage_meter import UsageMeter, meter_scope, snapshot, use_meter
from ..common.atomic_write import (
    StorageWriteError,
    describe_storage_failure,
    is_storage_failure,
)
from ..common.input_guard import (
    normalize_required_name,
    normalize_required_text,
)
from ..kernels.memory.store import MemoryStoreError

#: 落盘失败（磁盘满 / 只读盘 / 无权限 / 被占用）。这些错误必须变成
#: 中文可行动提示：对话正文可以生成成功，但历史没保存不能静默。
_STORAGE_ERRORS = (ConversationStoreError, MemoryStoreError, StorageWriteError)

#: ``describe_storage_failure`` / ``ConversationStoreError`` 的文案末尾会附上
#: 「（原始错误：…）」。原文只留在日志里，给用户的 503 只保留可行动部分。
_RAW_ERROR_TAIL_RE = re.compile(r"（原始错误：[\s\S]*?）\s*$")
_STORAGE_FALLBACK_MESSAGE = "会话历史没有保存成功。请检查磁盘空间与目录权限后重试。"


def _public_storage_message(exc: BaseException, text: Optional[str] = None) -> str:
    """去掉内部原始错误尾巴，保留「磁盘已满/只读/被占用 + 下一步」可操作文案。"""
    message = _RAW_ERROR_TAIL_RE.sub("", text if text is not None else str(exc)).strip()
    return message or _STORAGE_FALLBACK_MESSAGE


def _storage_http_error(exc: BaseException) -> Optional[HTTPException]:
    """把存储类异常统一映射成 503 中文可行动提示。

    知识检索/个人上下文/工具装配等底层 SQLite 在磁盘满时会抛裸
    ``sqlite3.OperationalError``，类型不在 ``_STORAGE_ERRORS`` 里；若不拦截，
    用户只会看到英文 500。这里只按"存储故障"特征识别，其它异常照常抛出。
    """
    if not is_storage_failure(exc):
        return None
    # 原始异常（可能含路径/驱动原文）只进日志，不进用户响应。
    logger.warning("chat storage failure -> 503: %s", exc)
    return HTTPException(
        status_code=503,
        detail={
            "code": "storage_unavailable",
            "message": _public_storage_message(
                exc, describe_storage_failure(exc, "数据目录")
            ),
        },
    )


def _binding_http_error(exc: BaseException) -> Optional[HTTPException]:
    """Model Hub 绑定失效（供应商缺 Base URL/凭证、模型停用等）是用户
    可修复的配置问题，不是服务端故障：映射 409 + 诚实原因，绝不
    静默换模型，也不再以通用 500「意外问题」甩给聊天面（F1 实点）。"""
    try:
        from ..model_hub.service import BindingInvalidError
    except Exception:
        return None
    if not isinstance(exc, BindingInvalidError):
        return None
    logger.warning("chat model binding invalid -> 409: %s", exc)
    return HTTPException(
        status_code=409,
        detail={
            "code": getattr(exc, "code", None) or "model_binding_invalid",
            "message": str(exc) or "当前模型绑定不可用，请到「连接模型」检查供应商配置",
        },
    )


router = APIRouter(prefix="/v1", tags=["chat"])

logger = logging.getLogger(__name__)


# ─── 流式生成与客户端断开的桥接 ──────────────────────────────
#
# ``EventSourceResponse``（sse-starlette）在 uvicorn（ASGI spec 2.3）下会在收到 ``http.disconnect``
# 时取消消费任务。问题在于：同步生成器默认经 ``iterate_in_threadpool`` 消费，
# anyio 的取消会**等待**线程返回；而线程往往正阻塞在 provider 的读取上，于是
# 「客户端已走、会话锁还被占着」。这里改成生产者线程 + 队列：消费端被取消时
# 只置位 ``TurnCancelToken``，生产端继续把同步生成器跑到收口（写 interrupted
# 审计、释放 ``serialized_turn`` 锁），不会被丢在半路。


class _StreamStepError:
    """生产线程里的异常，原样转交给异步消费端。"""

    __slots__ = ("exc",)

    def __init__(self, exc: BaseException) -> None:
        self.exc = exc


_STREAM_END = object()


def _accepts_kwarg(fn, name: str) -> bool:
    """``fn`` 是否接受关键字 ``name``（兼容测试里的简化替身）。"""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    if name in params:
        return True
    return any(
        param.kind is inspect.Parameter.VAR_KEYWORD for param in params.values()
    )


async def _stream_with_cancel(iterator, cancel_token,
                              on_worker_started=None,
                              on_worker_done=None):
    """把同步生成器搬进异步流；消费端取消时置位令牌并让生产端继续收口。

    ``on_worker_started`` / ``on_worker_done`` bracket the producer
    thread's true lifetime (I/J v48): admission lease release is
    deferred to ``on_worker_done`` so a disconnect cannot free the
    slot while the producer is still pinned closing out.
    """
    loop = asyncio.get_running_loop()
    # 有界队列背压：消费端慢/断开时生产线程不得把整段生成攒进内存。
    queue: "asyncio.Queue[object]" = asyncio.Queue(maxsize=64)

    def deliver(value: object) -> None:
        # 已取消（客户端断开）后帧无人看：直接丢，只让生成器收口释放锁。
        if cancel_token is not None and _is_interrupted(cancel_token):
            return
        try:
            future = asyncio.run_coroutine_threadsafe(queue.put(value), loop)
        except RuntimeError:
            # 事件循环已关闭：请求已经结束，继续把生成器跑完以释放会话锁。
            return
        while True:
            try:
                future.result(timeout=0.1)
                return
            except TimeoutError:
                if _is_interrupted(cancel_token):
                    future.cancel()
                    return
            except Exception:  # noqa: BLE001 - 循环关闭等：丢帧收口
                return

    def pump() -> None:
        try:
            for item in iterator:
                deliver(item)
        except BaseException as exc:  # noqa: BLE001 - 由消费端决定如何收口
            deliver(_StreamStepError(exc))
        finally:
            try:
                deliver(_STREAM_END)
            finally:
                if on_worker_done is not None:
                    on_worker_done()

    if on_worker_started is not None:
        on_worker_started()
    try:
        threading.Thread(
            target=pump, name="jarvis-sse-pump", daemon=True).start()
    except BaseException:
        if on_worker_done is not None:
            on_worker_done()
        raise
    completed = False
    try:
        while True:
            item = await queue.get()
            if item is _STREAM_END:
                completed = True
                return
            if isinstance(item, _StreamStepError):
                raise item.exc
            yield item
    finally:
        if not completed:
            # 客户端断开 / 消费端异常：生成线程在下一个检查点按 interrupted 收口。
            _cancel = getattr(cancel_token, "cancel", None)
            if callable(_cancel):
                try:
                    _cancel()
                except Exception:  # noqa: BLE001 - 取消收口不掩盖原异常
                    pass


def _done_payload(
    req: ChatRequest,
    assistant,
    knowledge,
    *,
    status: str,
    reason: Optional[str] = None,
    error: Optional[str] = None,
    usage_recorded: bool = False,
) -> Dict[str, object]:
    """构造结束帧：状态、原因与中性中文文案都在同一处，前端只认这一帧。"""
    done: Dict[str, object] = {
        "type": "done",
        "status": status,
        "turn": getattr(assistant, "turn", 0),
        "session_id": req.session_id,
        "correlation_id": str(
            getattr(assistant, "last_turn_correlation_id", "") or ""
        ),
        "usage_recorded": usage_recorded,
        "knowledge": public_metadata(knowledge),
    }
    if error:
        done["error"] = str(error)
    if reason:
        done["reason"] = str(reason)
    return done


# ─── 重量级依赖的惰性接缝 ────────────────────────────────────
#
# 为什么**不能**在模块顶层 ``from ..ai.jarvis import JarvisAssistant``：
# ``src.ai.jarvis`` → ``.employee`` → ``..knowledge.memory`` → ``mem0``，而
# mem0 会连带导入 qdrant_client / openai / opentelemetry / grpc / numpy。
# 实测这一步在冷启动里占 **4.4 秒**（本机，空数据目录），但它只在"真的要
# 对话"时才需要，与"登录 / 健康检查 / 模型配置"无关。把它留在启动路径上
# 就是拿用户等待时间换模块整洁。
#
# 保留同名模块级函数而不是在端点内直接 import，是因为测试把
# ``chat_module.JarvisAssistant`` / ``chat_module.get_conversation_store``
# 当作真实接缝替换（monkeypatch）；这些名字必须继续可被替换、可被调用。
def JarvisAssistant(*args, **kwargs):  # noqa: N802 - 保持原类名以兼容测试接缝
    from ..ai.jarvis import JarvisAssistant as _impl

    return _impl(*args, **kwargs)


def provider_for_task(task_type: str, *, model_id=None, key_scope=None, light_first: bool = False, sensitivity=None, metadata=None, bot_card=None):
    from ..ai.model_router import provider_for_task as _impl
    kw = dict(sensitivity=sensitivity, metadata=metadata, bot_card=bot_card)
    if key_scope is None:
        return _impl(task_type, model_id=model_id, light_first=light_first, **kw)
    return _impl(
        task_type,
        model_id=model_id,
        visible_to=list(key_scope.visible_to),
        allow_unowned=key_scope.allow_unowned,
        allow_owners=list(key_scope.allow_owners),
        light_first=light_first,
        **kw,
    )


def get_conversation_store():
    from ..ai.conversation_store import get_conversation_store as _impl

    return _impl()


# Background list-judgement continuation (database-8f41da3e0bf1
# QG rework): bounded probe alone moved cold judgement cost to
# the first user list (list_warmup 2160.3ms run 53309114087 vs
# 541.9ms before, chat_step 314.5ms). After the bounded probe a
# single-flight daemon thread pre-judges the remaining raw keys
# in small chunks with yields, so neither the chat step nor the
# first list pays the full cold judgement; the memoised verdict
# is identical and full list semantics are unchanged. Capped at
# the judgement memo capacity (8192): pre-judging beyond it
# would evict the ids the first page needs. Best-effort: a
# failure is logged and the first list judges cold exactly as
# before the bounded probe existed.
_LIST_CONTINUATION_LOCK = threading.Lock()
_LIST_CONTINUATION_RUNNING = False
_LIST_CONTINUATION_CAP = 8000


def _start_list_continuation(store: Any) -> bool:
    """Spawn the chunked pre-judgement thread; False if one is
    already running or the store has no prejudge face (stubs)."""
    global _LIST_CONTINUATION_RUNNING
    prejudge = getattr(store, "prejudge_session_ids", None)
    if not callable(prejudge):
        return False
    with _LIST_CONTINUATION_LOCK:
        if _LIST_CONTINUATION_RUNNING:
            return False
        _LIST_CONTINUATION_RUNNING = True

    def _continue() -> None:
        global _LIST_CONTINUATION_RUNNING
        started = time.perf_counter()
        judged = 0
        try:
            # Offset 50: the bounded probe already judged the
            # first raw page synchronously.
            offset = 50
            while offset < _LIST_CONTINUATION_CAP:
                raw = prejudge(offset, 25)
                if type(raw) is not int or raw <= 0:
                    break
                judged += raw
                offset += raw
                if raw < 25:
                    break
                # Yield between chunks: foreground requests
                # arriving mid-continuation share the GIL with
                # a background optimisation, never queue behind
                # the whole remaining library.
                time.sleep(0.002)
            logger.info(
                "session list judgement continuation done: "
                "%d raw keys in %.1fms",
                judged, (time.perf_counter() - started) * 1000)
        except Exception:  # noqa: BLE001 - 续判失败回落冷判
            logger.warning(
                "session list judgement continuation failed",
                exc_info=True)
        finally:
            with _LIST_CONTINUATION_LOCK:
                _LIST_CONTINUATION_RUNNING = False

    threading.Thread(
        target=_continue,
        name="jarvis-session-list-continuation",
        daemon=True).start()
    return True


def warmup() -> Dict[str, float]:
    """后台预热对话链的重依赖（不阻塞就绪；失败由调用方如实上报）。

    做导入、会话存储单例构造与历史搜索索引构建，不创建会话实例、不读模型配置 —— 不会因为
    "用户还没配模型"而失败。如果这里失败，第一次真实对话也会以同样的方式
    失败，而且错误会在启动日志与 ``/v1/startup`` 的 background.errors 里
    出现，不会被拖到用户按下发送键才暴露。
    """
    # Cold chat-step margin (database-8f41da3e0bf1, chat_step
    # 1847.3ms run 53303764871, still the highest disclosed
    # cold step vs steady mount p95 1118.3ms): the step ran
    # two independent halves strictly in series -- heavy
    # jarvis/model_router imports, then store construction
    # (schema/canonicalize/backfill) plus the list/mount
    # probes -- so wall time was their sum even though
    # neither half needs the other's result (the store
    # module is already imported by this module's top level;
    # the import lock still serialises any module both sides
    # touch). Imports now run on a side thread while this
    # thread constructs/probes the store; the step joins the
    # import thread before returning and re-raises its
    # failure, so a broken import still fails the background
    # step exactly as before (store may already be warm --
    # that only helps the list/mount faces, which do not
    # need the LLM chain). Sub-step timings are logged so
    # the next cold-margin investigation reads a breakdown
    # instead of guessing from the step total.
    _timings: Dict[str, float] = {}
    _import_errors: List[BaseException] = []

    def _import_chat_chain() -> None:
        _started = time.perf_counter()
        try:
            __import__(
                "src.ai.conversation_store",
                fromlist=["get_conversation_store"])
            __import__("src.ai.jarvis", fromlist=["JarvisAssistant"])
            __import__(
                "src.ai.model_router", fromlist=["provider_for_task"])
        except BaseException as exc:  # noqa: BLE001 - re-raised below
            _import_errors.append(exc)
        finally:
            _timings["imports_ms"] = (
                time.perf_counter() - _started) * 1000

    _import_thread = threading.Thread(
        target=_import_chat_chain,
        name="jarvis-chat-warmup-imports", daemon=True)
    _import_thread.start()
    try:
        _store_started = time.perf_counter()

        # Construct the store singleton here, not on the first
        # user request (database-93f7294584b1): this step is the
        # "session storage" warmup, but construction only happened
        # when the search-index warmup below was on -- with it off
        # (or before it ran) the first session list paid schema
        # checks + canonicalize + entity backfill on a 500k-row
        # library (cold list_warmup 2291.2ms run 53298313188 vs
        # steady p95 105.4ms). Construction failure propagates to
        # the background-step report, same as an import failure:
        # the first real conversation would fail identically, and
        # it must surface in the startup log, not on send.
        from ..ai.conversation_store import (
            get_conversation_store as _get_store,
        )

        store = _get_store()
        _timings["store_ms"] = (
            time.perf_counter() - _store_started) * 1000
        _probe_started = time.perf_counter()

        # Exercise the session-list read path once here
        # (database-93f7294584b1): construction alone leaves the
        # list skip-scan pages and key-judgement caches cold, so
        # the first user-facing list still paid the cold cost
        # (list_warmup 2344.7ms run 53300398624 after the
        # construction fix, steady p95 70.7ms). Best-effort: a
        # probe failure is logged, never fails warmup -- the
        # list endpoint itself degrades to in-memory sessions.
        try:
            store.list_session_ids(
                None, [], True, probe_limit=50)
        except Exception:  # noqa: BLE001 - 预热探针失败不拖垮预热
            logger.warning(
                "session list warmup probe failed", exc_info=True)

        _timings["list_probe_ms"] = (
            time.perf_counter() - _probe_started) * 1000
        # Remaining ids pre-judge in the background (see
        # _start_list_continuation): not joined, so chat_step
        # stays bounded and the first list reads memo hits.
        _timings["list_continuation_started"] = (
            1.0 if _start_list_continuation(store) else 0.0)
        _mount_started = time.perf_counter()

        # Exercise the mount history-page path once here
        # (database-3ad5ed52bcf7): the frontend mount reads
        # page_size pages (load_message_page + rakazo judgement
        # IPC), a different face from the limit/offset history
        # reads, so its first use -- module import plus first
        # judgement call (85.6ms first empty page locally vs
        # 3.6ms warm) -- landed inside the first concurrent
        # mount (mount_warmup 1717.6ms run 53301511118 vs steady
        # mount p95 1233.7ms). An empty-key page_size=1 probe
        # warms import + judgement without reading any real
        # session or writing a row. Best-effort, same as the
        # list probe: failure is logged, never fails warmup.
        try:
            store.load_message_page(
                "jarvis-__warmup__", "__warmup__", page_size=1)
        except Exception:  # noqa: BLE001 - 预热探针失败不拖垮预热
            logger.warning(
                "session mount warmup probe failed", exc_info=True)

        _timings["mount_probe_ms"] = (
            time.perf_counter() - _mount_started) * 1000
        _timings["probes_ms"] = (
            time.perf_counter() - _probe_started) * 1000
        # 历史全文搜索索引：存量库（换机恢复 / 老数据）第一次启动时在后台建，
        # 建完之前搜索接口会如实返回进度，不阻塞首屏。可用
        # JARVIS_SEARCH_INDEX_WARMUP=0 关闭（压测需要干净 CPU 时用）。
        from src.common.env_parse import env_flag
        if env_flag("JARVIS_SEARCH_INDEX_WARMUP"):
            try:
                store.build_search_index()
            except Exception:  # noqa: BLE001 - 预热失败不影响对话/搜索降级
                logger.warning("history search index warmup failed", exc_info=True)
            # Tantivy cold rebuild (database-be18809b773f):
            # FTS warmup above never built the tantivy index, so
            # the minutes-long cold rebuild landed synchronously
            # on the first user search (tantivy_build_ms=251122
            # at 500k rows, run 53314108802). Start the bounded
            # single-flight daemon warmup here; it returns
            # immediately and never blocks the first screen.
            try:
                _timings["tantivy_warm_started"] = (
                    1.0 if store.warm_tantivy_indexes() else 0.0)
            except Exception:  # noqa: BLE001 - 预热失败不影响对话/搜索降级
                logger.warning("tantivy warmup start failed", exc_info=True)
    finally:
        _import_thread.join()
    logger.info(
        "chat warmup breakdown: imports %.1fms store %.1fms "
        "probes %.1fms (imports overlapped store/probes)",
        _timings.get("imports_ms", -1.0),
        _timings.get("store_ms", -1.0),
        _timings.get("probes_ms", -1.0))
    if _import_errors:
        raise _import_errors[0]
    return dict(_timings)


# 进程内会话表：**principal 与 session_id 的复合键** -> 贾维斯实例。
#
# 复合键是冲突隔离的关键：此前直接拿客户端传来的 ``session_id`` 当键，于是
# 另一个已登录用户只要猜中 ``"default"`` 就能读到同一实例的历史与画像。
# 现在键里带上 **令牌主体**（``sub``），两个用户即使都用 ``session_id=default``
# 也是两份互不可见实例。
_SESSION_KEY_SEP = "\x00"
_sessions: Dict[str, JarvisAssistant] = {}
# 复合键 -> 主体（供会话列表如实展示归属；历史隔离不依赖它）。
_session_users: Dict[str, str] = {}
# 会话容量上限：此前 _sessions 无上限，任何一次失败请求/大量 session_id
# 都能让进程里无限累积 assistant 及其 provider 句柄。超限按 LRU 淘汰。
_MAX_SESSIONS_DEFAULT = 128
_session_last_used: Dict[str, float] = {}
_sessions_lock = threading.Lock()
# Register memo (database-90ba6bd17436): read-history re-register
# of the same (key, store, principal, space) in one process is idempotent
# apart from updated_at; skipping repeats removes an upsert+commit
# +full-row judgement per history read (20-concurrent mount).
# Different space still registers (cross-Space mismatch preserved);
# delete_session invalidates.
_registered_sessions: set = set()
_registered_lock = threading.Lock()
# Activity-touch throttle (database-7cc438cf229b): every history
# read used to UPDATE+commit (synchronous=FULL) activity_at
# under the store lock, serialising a 20-session mount behind
# 20 fsyncs for a display timestamp. Gateway activity now has
# 60s resolution per (session, store, principal, space); the
# store's touch_session_activity itself is unchanged for direct
# callers, and a first read after the window still touches.
_TOUCH_THROTTLE_SECONDS = 60.0
_touched_sessions: Dict[tuple, float] = {}
# 冷会话构造锁按会话粒度：``JarvisAssistant(...)``（历史加载 + 工具生命周期）
# 在全局锁**外**执行，不同会话可并发冷启动；同一会话仍严格只构造一次。
# mutex-check-c: entries are [lock, refs] -- removing the entry
# while a waiter held the lock let a third thread mint a second
# build lock and construct the same session concurrently after
# a failed first build.  The entry dies with the last reference.
_session_build_locks: Dict[str, list] = {}


def _max_sessions() -> int:
    raw = (os.environ.get("JARVIS_CHAT_MAX_SESSIONS") or "").strip()
    try:
        value = int(raw) if raw else _MAX_SESSIONS_DEFAULT
    except ValueError:
        value = _MAX_SESSIONS_DEFAULT
    return clamped_limit(value, default=_MAX_SESSIONS_DEFAULT, high=10000)


def _close_provider(provider) -> None:
    """Best-effort close of a single provider instance."""
    closer = getattr(provider, "close", None)
    if callable(closer):
        try:
            closer()
        except Exception:
            pass


def _call_turn_hook(assistant: JarvisAssistant, hook_name: str) -> None:
    """turn hook 唯一判定（backend-five25）：begin/end 此前逐字复制
    getattr+callable 守卫。"""
    fn = getattr(assistant, hook_name, None)
    if callable(fn):
        fn()


def _begin_turn(assistant: JarvisAssistant) -> None:
    _call_turn_hook(assistant, "begin_turn")


def _end_turn(assistant: JarvisAssistant) -> None:
    _call_turn_hook(assistant, "end_turn")


def _session_key(principal: Optional[str], session_id: str) -> str:
    """复合键：有 principal 时与 session_id 绑定，否则退回纯 session_id（兼容纯函数调用）。

    principal 先归一 (principal sweep3): human:alice/空白拼写与 alice
    同一进程内实例, 不分裂两份历史/画像."""
    from src.common.mutex_value import clean_key_part
    judged_session = clean_key_part(session_id)
    if not judged_session:
        raise ValueError("invalid session id")
    if principal is None:
        return judged_session
    if type(principal) is not str:
        raise ValueError("invalid principal")
    normalized = normalize_principal(principal)
    if not normalized:
        # Absent spelling (""/blank/"human:") keeps the bare-key
        # compat path; only a present-but-garbage principal refuses.
        return judged_session
    canonical = clean_key_part(normalized)
    if not canonical:
        # ci-cluster shard36: a present principal that fails judging
        # (NUL/secret/shadow spelling) used to fall back to the bare
        # anonymous key, merging its session into the global one.
        # Fail closed like _history_principal_candidates.
        raise ValueError("invalid principal")
    return f"{canonical}{_SESSION_KEY_SEP}{judged_session}"


def _owner_of(key: str) -> Optional[str]:
    if _SESSION_KEY_SEP in key:
        return key.split(_SESSION_KEY_SEP, 1)[0] or None
    return None


def _bare_session_id(key: str) -> str:
    return key.split(_SESSION_KEY_SEP, 1)[1] if _SESSION_KEY_SEP in key else key


def _root_principal() -> Optional[str]:
    """当前账号树的根主体；没有账号树（纯人类身份）时返回 ``None``。"""
    try:
        from ..kernels.identity import get_identity_manager

        node = get_identity_manager().account_root()
    except Exception:  # noqa: BLE001 - 身份未就绪时按"无根"处理，不阻断对话
        return None
    return normalize_principal(node.principal) if node is not None else None


def _legacy_history_allowed(principal: Optional[str]) -> bool:
    """旧会话键 ``jarvis-{session}`` 没有主体段，只允许根/全局视图读取。

    否则普通成员只要猜中别人的会话名，就能读到根/他人的 0.1.0 历史。
    """
    if principal is None:
        return True
    canonical = normalize_principal(principal)
    return bool(canonical) and _root_principal() == canonical


def _history_principal_candidates(
    principal: Optional[str], session_id: str
) -> List[str]:
    """历史主体候选：规范新键优先，存量影子键次之，根主体再回落旧键。

    principal 归一后拼键 (sweep3); 影子键 jarvis-human:{principal}-*
    是归一前异拼写落盘行, 择优沿用不丢上下文, 新写不再产生.

    shadow-check: shapes judged like _session_key -- garbage session
    minted repr keys (secret riding, evil hooks crashing), and a
    garbage/blank principal fell back to the legacy global key,
    reading root history. Only principal=None is the global view;
    garbage yields no candidates (fail-closed)."""
    from src.common.mutex_value import clean_key_part
    judged_session = clean_key_part(session_id)
    if not judged_session:
        return []
    if principal is None:
        return [f"jarvis-{judged_session}"]
    if type(principal) is not str:
        return []
    canonical = clean_key_part(normalize_principal(principal))
    if not canonical:
        return []
    primary = f"jarvis-{canonical}-{judged_session}"
    shadow = f"jarvis-{HUMAN_ID_PREFIX}{canonical}-{judged_session}"
    candidates = [primary, shadow]
    if not _legacy_history_allowed(canonical):
        return candidates
    legacy = f"jarvis-{judged_session}"
    if legacy not in candidates:
        candidates.append(legacy)
    return candidates


def _resolve_history_principal(principal: Optional[str], session_id: str,
                               store=None) -> str:
    """择优：已有旧数据时继续沿用它，避免升级后"接着聊"丢上下文。"""
    candidates = _history_principal_candidates(principal, session_id)
    if not candidates:
        raise ValueError("invalid session id")
    if store is None:
        store = get_conversation_store()
    for candidate in candidates:
        if store.has_rows(candidate):
            return candidate
    return candidates[0]


def _register_chat_session(
    session_id: Optional[str], principal: Optional[str],
    space_id: Optional[str] = None,
    history_principal: Optional[str] = None,
    store=None,
) -> None:
    """登记 ChatSession 实体（UI/UX 2.0 补充决议，best-effort）。

    发送路径（``_assistant_for``，chat/stream 共用）与历史路径
    （``read_history``）调用：agent_id 由 ``workbench-{bot_id}``
    解析、其余为 ``jarvis``（解析在 conversation_store 内）。
    登记失败只记日志不阻断聊天/读历史——消息落盘路径
    （append/append_turn/presave）同事务还会再登记一次兜底。
    测试桩 store 没有该方法时静默跳过。
    """
    try:
        if store is None:
            store = get_conversation_store()
        # Narrow faces first (database-4414b21df1d4 mount
        # warmup second pass): this caller discards both rows,
        # so the light register/touch skip the judged row
        # re-reads around the same upsert/UPDATE. Stub stores
        # without them keep the old faces exactly.
        register = getattr(store, "register_chat_session_light", None)
        if not callable(register):
            register = getattr(store, "register_chat_session", None)
        if callable(register):
            # Caller may pass its already-resolved principal
            # (read_history, database-7cc438cf229b): resolving
            # again is a has_rows store round-trip per read and
            # cannot pick a different key within one request.
            if history_principal is None:
                history_principal = _resolve_history_principal(
                    principal, session_id or "default"
                )
            # Hermes lifecycle: create/register binds the request Space
            # (write-once) and touches activity; cross-Space fails closed.
            # Memo is per-store: a fresh store (restart/test) must
            # re-register, else known-check 404s own session
            # (CI 53241504142 shard4 cross-test memo pollution).
            # Key by db_path: id(store) can be reused once a test
            # store is freed. history_principal stays item[0] so
            # delete_session invalidation keeps matching.
            _db_path = getattr(store, "db_path", None)
            _memo_key = (history_principal,
                         _db_path if isinstance(_db_path, str)
                         and _db_path else id(store),
                         principal or "", _clean_space_id(space_id))
            with _registered_lock:
                _seen = _memo_key in _registered_sessions
            if not _seen:
                register(history_principal, principal or "",
                         space_id=_clean_space_id(space_id),
                         source="gateway")
                with _registered_lock:
                    if len(_registered_sessions) < 100000:
                        _registered_sessions.add(_memo_key)
            _now = time.monotonic()
            with _registered_lock:
                _last_touch = _touched_sessions.get(_memo_key, 0.0)
                _touch_due = _now - _last_touch >= \
                    _TOUCH_THROTTLE_SECONDS
                if _touch_due:
                    if len(_touched_sessions) >= 100000:
                        _touched_sessions.clear()
                    _touched_sessions[_memo_key] = _now
            if _touch_due:
                from ..integrations.hermes.session_lifecycle import (
                    session_lifecycle_enabled,
                )
                if session_lifecycle_enabled():
                    touch = getattr(
                        store, "touch_session_activity_light", None)
                    if not callable(touch):
                        touch = getattr(
                            store, "touch_session_activity", None)
                    if callable(touch):
                        try:
                            touch(history_principal,
                                  description="chat",
                                  provenance="gateway",
                                  space_id=_clean_space_id(space_id))
                        except Exception:  # noqa: BLE001
                            pass
    except Exception as exc:  # noqa: BLE001 - 登记失败不拖垮聊天主链
        from ..ai.conversation_store import ChatSessionSpaceMismatch
        if isinstance(exc, ChatSessionSpaceMismatch):
            raise _neutral_not_found() from exc
        logger.warning(
            "chat session registration failed (session=%s principal=%s)",
            session_id,
            principal,
            exc_info=True,
        )


def get_assistant(
    session_id: str,
    principal: Optional[str] = None,
    model_id: Optional[str] = None,
    key_scope=None,
    light_first: bool = False,
    sensitivity=None,
    metadata=None,
    bot_card=None,
) -> JarvisAssistant:
    """获取或创建会话实例（线程安全，按主体隔离）。

    ``principal`` 必须来自 **身份令牌**（``require_human_principal``），绝不可取
    客户端请求体里的 ``user_id``。存在时：

    * 会话历史主体为 ``jarvis-{principal}-{session_id}``（跨用户/跨会话均隔离）；
    * 画像主体为 ``user-{principal}`` —— 同一主体的多个会话**共享画像**。

    ``model_id`` 为空时按模型配置中心**当前的默认模型**解析 —— 每次请求都
    重新解析，因此界面上切换默认模型/改密钥后，已存在的会话也会在下一轮
    立即换用新配置（不需要重启后端）。
    """
    principal = normalize_principal(principal) or None
    key = _session_key(principal, session_id)
    history_principal = _resolve_history_principal(principal, session_id)
    profile_principal = f"user-{principal}" if principal else None
    # 先解析 provider，再创建会话：provider 解析失败（如成员没有可用模型，
    # 返回 409）时绝不留下一个空 assistant。此前是先插入 _sessions 再解析，
    # 实测 member 连续 10 次 409 会留下 10 个空会话。
    # 模型失败自动换下一个（A2a 第 10 项）：指定模型解析失败时，按
    # “指定 → 默认 → 其余已配模型”的顺序换下一个，每次失败都记日志；
    # 全部失败才把原始错误抛回，绝不编造一个能用的 provider。
    # W3 Model Hub 运行时桥：工作台员工会话按显式 pk 模型/员工绑定/
    # 全局默认构造真实 provider（用户在连接模型页添加的供应商必须
    # 真的驱动聊天）；绑定失效原样上抛不静默换模型。
    # B-13 去回落：Hub 未配置时诚实未配置（明示去「连接模型」），
    # 绝不回落旧 ai_model_configs 链假装可用——旧链只服务非工作台
    # legacy 会话。Bot 卡 model_id 是上游模型名、旧配置 id 同样不
    # 再驱动工作台聊天；只有 pk:<model_pk> 是 Hub 显式引用。
    provider = None
    _agent_id = _workbench_bot_id(session_id)
    if _agent_id:
        from ..model_hub.runtime import provider_for_agent

        _pk = (model_id[3:] if model_id
               and str(model_id).startswith("pk:") else None)
        provider = (provider_for_agent(_agent_id, model_pk=_pk)
                    if _pk else provider_for_agent(_agent_id))
        if provider is None:
            from ..ai.providers import MockProvider

            provider = MockProvider(
                "jarvis-assistant", "mock-model",
                notice=("还没有连接模型，因此无法生成真实回答。"
                        "请到「连接模型」添加供应商并选择模型，"
                        "然后重新发送这条消息。"))
    try:
        if provider is None:
            provider = provider_for_task("chat", model_id=model_id, key_scope=key_scope, light_first=light_first, sensitivity=sensitivity, metadata=metadata, bot_card=bot_card)
    except Exception as _sens_exc:
        from ..ai.sensitive_routing import SensitiveTaskHeldError as _Held
        if isinstance(_sens_exc, _Held):
            raise

        from .a2a import resolve_provider_with_fallback

        # 必须传本模块的 provider_for_task 作 resolver：它带 Key 归属视角，
        # 也是测试接缝；直连 model_router 会绕过这两点（已踩过一次，见
        # test_p1_9：解析失败必须原样 409、不留空会话）。
        try:
            provider = resolve_provider_with_fallback(
                model_id=model_id, key_scope=key_scope, resolver=provider_for_task
            )
        except Exception as _fallback_exc:
            # R1 P2-3 口径统一：仅「账号无可用 Key/模型」
            # （ACCOUNT_KEY_NOT_CONFIGURED）这一种失败，聊天面与根账号
            # 无 Key 时保持同一语义——落到不持有任何 Key 的未配置引导
            # provider（MockProvider 只回人话引导，绝不调用真实模型、
            # 绝不触碰他人或机器级 Key），不再把 409 原始错误甩到聊天面。
            # 其余解析失败（配置损坏/越权等）仍原样上抛，不放松。
            # 错误码仍保留在 API/审计层：_assistant_for 的审计口径不变，
            # 非聊天调用方也不受影响（get_assistant 仅供聊天链）。
            from ..ai.model_config import ModelConfigError
            from ..ai.providers import MockProvider

            if not (
                isinstance(_fallback_exc, ModelConfigError)
                and _fallback_exc.code == "ACCOUNT_KEY_NOT_CONFIGURED"
                # 显式指定 model_id 时的 409 是防越级口径（指定了别人的
                # 模型还想用），必须原样保留；只有未指定模型、纯粹
                # 「本账号还没配 Key」的普通聊天才落引导。
                and not model_id
            ):
                raise
            logger.info(
                "chat: account %s has no configured model key; "
                "serving the not-configured guidance reply (P2-3)",
                principal,
            )
            provider = MockProvider("jarvis-assistant", "mock-model")

    # 快路径：命中缓存只更新 LRU，不进入构造锁。
    with _sessions_lock:
        assistant = _sessions.get(key)
        if assistant is not None:
            _session_last_used[key] = time.monotonic()
    if assistant is not None:
        # 热加载：显式 model_id 优先；否则按「对话」任务类型在模型管理里
        # 路由，未命中回落默认模型。替换时按活跃轮次安全关闭旧 provider。
        assistant.set_provider(provider)
        assistant.agent_id = _workbench_bot_id(session_id) or "jarvis"
        return assistant

    # 全局锁只用于「查缓存 + 登记按会话的构造锁」；真正的构造在锁外进行。
    with _sessions_lock:
        assistant = _sessions.get(key)
        if assistant is not None:
            _session_last_used[key] = time.monotonic()
            build_lock = None
        else:
            entry = _session_build_locks.get(key)
            if not (type(entry) is list and len(entry) == 2
                    and type(entry[0]) is type(threading.Lock())
                    and type(entry[1]) is int and entry[1] >= 0):
                entry = [threading.Lock(), 0]
                _session_build_locks[key] = entry
            entry[1] += 1
            build_lock = entry[0]
    if assistant is not None:
        assistant.set_provider(provider)
        assistant.agent_id = _workbench_bot_id(session_id) or "jarvis"
        return assistant
    assert build_lock is not None

    built_here = False
    try:
        with build_lock:
            with _sessions_lock:
                assistant = _sessions.get(key)
            if assistant is None:
                try:
                    built = JarvisAssistant(
                        name=history_principal,
                        profile_principal=profile_principal,
                        audit_principal=principal,
                        provider=provider,
                    )
                except Exception:
                    _close_provider(provider)
                    raise
                with _sessions_lock:
                    # 构造期间可能有别的线程已经写入；丢弃自己这份，保证同一
                    # 会话只有一个实例（provider 交给胜者复用，不关闭泄漏句柄）。
                    assistant = _sessions.get(key)
                    if assistant is None:
                        # 容量上限：先淘汰最久未使用的会话，再插入新会话。
                        while _sessions and len(_sessions) >= _max_sessions():
                            if _session_last_used:
                                oldest = min(_session_last_used, key=_session_last_used.get)
                            else:
                                oldest = next(iter(_sessions))
                            evicted = _sessions.pop(oldest, None)
                            _session_users.pop(oldest, None)
                            _session_last_used.pop(oldest, None)
                            if evicted is not None:
                                closer = getattr(evicted, "close", None)
                                if callable(closer):
                                    try:
                                        closer()
                                    except Exception:
                                        pass
                        if principal:
                            _session_users[key] = principal
                        _sessions[key] = built
                        assistant = built
                        built_here = True
                    _session_last_used[key] = time.monotonic()
            else:
                _session_last_used[key] = time.monotonic()
    finally:
        with _sessions_lock:
            entry = _session_build_locks.get(key)
            if type(entry) is list and len(entry) == 2 \
                    and entry[0] is build_lock \
                    and type(entry[1]) is int:
                entry[1] -= 1
                if entry[1] <= 0:
                    _session_build_locks.pop(key, None)

    if not built_here:
        # 等待期间别人已构造完成（或极端重试竞争下自己这份被丢弃）：复用现有
        # 实例，并把本次解析到的 provider 交给它。
        assistant.set_provider(provider)
    assistant.agent_id = _workbench_bot_id(session_id) or "jarvis"
    return assistant


def list_sessions(
    principal: Optional[str] = None,
    known_principals: Optional[List[str]] = None,
    allow_legacy: Optional[bool] = None,
) -> List[str]:
    """返回会话 ID 列表（进程内 + 持久库并集，重启后不会变空）。

    ``principal`` 非空时只返回该主体的会话 —— HTTP 面必须传令牌主体，
    否则一个用户能看到别人的会话名。``None`` 仅用于进程内全局视图
    （如驾驶舱聚合统计）。

    ``known_principals`` 用于排除"旧键其实是别人新键"的行；``allow_legacy``
    默认只对根/全局视图开放旧键（旧键没有主体段，见 ``_legacy_history_allowed``）。
    """
    try:
        persisted = get_conversation_store().list_session_ids(
            principal,
            known_principals or [],
            _legacy_history_allowed(principal) if allow_legacy is None else allow_legacy,
        )
    except Exception:  # noqa: BLE001 - 列表失败不能阻断接口；至少返回进程内会话
        logger.warning("could not list persisted chat sessions", exc_info=True)
        persisted = []
    with _sessions_lock:
        live = [
            _bare_session_id(key)
            for key in _sessions
            if principal is None or _owner_of(key) == normalize_principal(principal)
        ]
    return sorted(set(live) | set(persisted))


def delete_session(session_id: str, principal: Optional[str] = None) -> bool:
    """删除一个会话：清空其持久化历史并移除实例。返回是否成功。

    ``principal`` 非空时只能删自己的会话（复合键命中）；不传则按纯
    ``session_id`` 命中（仅供进程内/测试直接调用）。重启后实例已不在内存，
    此时按同一套新旧键规则清空持久库，保证列表里的会话能删掉。
    """
    key = _session_key(principal, session_id)
    with _registered_lock:
        _candidates = _history_principal_candidates(
            principal, session_id)
        _registered_sessions.difference_update(
            {item for item in _registered_sessions
             if item[0] in _candidates})
        for _key in [k for k in _touched_sessions
                     if k[0] in _candidates]:
            del _touched_sessions[_key]
    with _sessions_lock:
        assistant = _sessions.pop(key, None)
        _session_users.pop(key, None)
        _session_last_used.pop(key, None)
    if assistant is not None:
        # reset 会清空该 principal 的对话历史（conversation store），不影响其它会话。
        assistant.reset()
        closer = getattr(assistant, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
        return True
    # 没有活跃实例：从持久库清空（旧键只在根/全局视图下允许，避免越权删除）。
    store = get_conversation_store()
    cleared = False
    for candidate in _history_principal_candidates(principal, session_id):
        if store.has_rows(candidate):
            store.clear(candidate)
            cleared = True
    return cleared


def session_title(session_id: str, principal: Optional[str] = None,
                  history_principal: Optional[str] = None,
                  store=None) -> str:
    """一个会话的展示标题：人工改过的名优先，否则取首条消息前 16 字。

    没改过名、也没有消息时返回空串（前端如实显示会话 ID，不编标题）。
    ``history_principal`` lets a caller that already resolved the
    key (read_history) skip a duplicate has_rows round-trip.
    """
    if store is None:
        store = get_conversation_store()
    if history_principal is None:
        history_principal = _resolve_history_principal(
            principal, session_id, store=store)
    manual = store.get_session_title(history_principal)
    if manual:
        return manual
    # Narrow first-row face (database-530a717b55e5): same
    # load(limit=1) verdict, no observed model-face load per
    # mount read. Stub stores without it keep the old path.
    narrow = getattr(store, "first_title_text", None)
    if callable(narrow):
        return narrow(history_principal)
    first = store.load(history_principal, limit=1)
    if not first:
        return ""
    return str(first[0].get("content") or "").strip()[:16]


def rename_session(
    session_id: str, title: str, principal: Optional[str] = None
) -> bool:
    """给会话改名：标题只存展示名，不动历史。

    会话不存在（既无活跃实例、持久库也无行）返回 False；改名不创建
    空会话 —— 对着不存在的会话改名不是"新建"，调用方按 404 处理。
    """
    title = normalize_required_text(title, "会话标题", max_chars=64)
    key = _session_key(principal, session_id)
    with _sessions_lock:
        live = key in _sessions
    if not live:
        store = get_conversation_store()
        if not any(
            store.has_rows(candidate)
            for candidate in _history_principal_candidates(principal, session_id)
        ):
            return False
    history_principal = _resolve_history_principal(principal, session_id)
    get_conversation_store().set_session_title(history_principal, title)
    return True


class ChatAttachment(BaseModel):
    """P1-8 聊天附件引用：只认已上传文件的逻辑路径，服务端按磁盘实测回填。"""

    path: str = Field(
        ..., min_length=1, max_length=1024,
        description="已上传文件的逻辑路径（POST /v1/files/upload 返回的 path）",
    )
    name: Optional[str] = Field(None, max_length=255)
    size: Optional[StrictInt] = Field(None, ge=0)

    @field_validator("path")
    @classmethod
    def _check_path(cls, value: str) -> str:
        judged = attachment_path_or_none(value)
        if judged is None:
            raise ValueError("附件路径不合法")
        return judged

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        judged = attachment_name_or_none(value)
        if judged is None:
            raise ValueError("附件名称不合法")
        return judged


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000, description="用户消息")
    session_id: Optional[str] = Field("default", description="会话 ID（多轮独立）")
    model_id: Optional[str] = Field(
        None, description="模型配置 id 或名称；留空则用目标 Bot 的专用模型（若设置），否则当前默认模型"
    )
    sensitivity: Optional[str] = Field(None, description="敏感标记：sensitive=敏感任务只走本机 Ollama；省略=非敏感")
    metadata: Optional[Dict[str, object]] = Field(None, description="请求元数据透传（含 sensitivity 标记）")
    bot_card: Optional[Dict[str, object]] = Field(None, description="Bot 角色卡声明（含 sensitivity 标记）")
    use_knowledge: Optional[bool] = Field(
        None,
        description=(
            "是否检索知识库并注入上下文。null/省略=自动（有文档就开），"
            "false=本次关闭，true=本次启用。"
        ),
    )
    # 客户端幂等键：用户连点两次/网络抖动重发时带上同一个值，
    # 服务端只执行一次并返回同一份回复。也可用 ``Idempotency-Key`` 头。
    client_request_id: Optional[str] = Field(
        None, max_length=128,
        description="客户端请求 id（同一请求重发时保持不变，用于去重）",
    )
    # P1-8 聊天附件：只接受已先经 POST /v1/files/upload 上传的文件
    # （逻辑路径）；网关校验归属与存在性后随 user turn 一起持久化，
    # 刷新后经 /v1/files/read 重新打开。path 以外字段服务端按磁盘实测回填。
    attachments: List[ChatAttachment] = Field(
        default_factory=list, max_length=10,
        description="随本条消息发送的附件（须先经 POST /v1/files/upload 上传）",
    )

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return normalize_required_text(value, "用户消息", max_chars=8000)

    @field_validator("session_id")
    @classmethod
    def _check_session_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        return normalize_required_name(value, "会话 ID", max_chars=128)


class ChatResponse(BaseModel):
    reply: str
    status: str
    turn: int
    correlation_id: str
    agent: str
    #: 始终存在：说明本次是否使用知识库、命中来源；未使用必有原因。
    knowledge: Dict[str, object]
    #: 结构化回答（A3r §2，B 组前端按它渲染）：结论/理由/依据列表；
    #: 没依据时 evidence=["没找到依据"]，不许编来源。
    structured: Optional[Dict[str, object]] = None
    #: 失败时的机器可读原因（quota_exhausted / key_revoked / ...），与 SSE
    #: done 帧的 ``reason`` 同源；成功时为 null。
    reason: Optional[str] = None
    #: 失败时上游返回的原文（只含 message，已脱敏、≤120 字）。前端只能在
    #: 可展开的「技术详情」里展示，不得拼进主文案。
    technical_detail: Optional[str] = None
    #: 中性中文失败说明（status != completed 时给出，含"被长度上限截断"）。
    error: Optional[str] = None
    #: 输出是否被长度上限截断（finish_reason=length/max_tokens）：内容真实
    #: 但没说完，客户端必须提示"继续"，不能当成完整回答。
    truncated: bool = False
    #: 非流式路径的"正在重试"提示（provider 重试回调写入）。
    notice: Optional[str] = None
    #: 本轮发生静默切换时，实际应答模型之前尝试过的模型标签。
    fell_back_from: Optional[List[str]] = None
    #: 第二季 V9：本轮路由分级回写（grade/model/escalated）。前端只在
    #: grade=light 时显示一行脚注小字（省档/升档），其余情况可忽略。
    route: Optional[Dict[str, object]] = None


# 第二季 V9：上一轮是否用过工具（按会话复合键记一笔近似信号）。
# 来源 = 上一轮计量快照的 provider 调用数（>=2 通常意味着工具循环或
# 多步调用）；误判方向是「按硬任务处理」，是安全侧。仅作分级输入，
# 不进账本、不展示。
_session_prev_tool_use: Dict[str, bool] = {}


def _route_decision(req: "ChatRequest", principal: str) -> tuple:
    """第二季 V9 分级决策：返回 (grade, light_first_active)。

    grade 由 src/ai/cost_routing.grade_turn 按 G0–G5 判定（确定性、调用前
    可判）；light_first 只在 grade=light 且账号开关已开时为 True——映射
    是否存在/价格护栏由 model_router 在建链时再核，任一不过逐字回落原链。
    """
    from ..ai.context_budget import estimate_tokens
    from ..ai.cost_routing import grade_turn

    session_id = req.session_id or "default"
    key = _session_key(principal, session_id)
    context_tokens = estimate_tokens(req.message)
    with _sessions_lock:
        cached = _sessions.get(key)
    if cached is not None:
        try:
            history = getattr(cached, "history", []) or []
            context_tokens += sum(
                estimate_tokens(m.get("content", "")) for m in history[-50:]
            )
        except Exception:  # noqa: BLE001 - 历史估算失败只用本轮消息
            pass
    grade = grade_turn(
        explicit_model=bool(req.model_id),
        member_task=session_id.startswith("workbench-"),
        prev_turn_used_tools=bool(_session_prev_tool_use.get(key)),
        message=req.message,
        context_tokens=context_tokens,
    )
    active = False
    if grade == "light":
        try:
            from .a2a import get_account_settings

            # 与聊天工具侧 _account() 同一推导（principal 偶以 user- 前缀
            # 传入时不至于查错账号的设置）。
            account = principal[len("user-"):] if str(principal).startswith("user-") else str(principal)
            active = get_account_settings(account).get(
                "cost_routing_enabled", True) is True
            if active:
                # 成本路由质量闭环（下一档 E）：轻档成功率可信跌破
                # 质量线时自动停降级，质量优先于省钱。
                from ..ai.routing_quality import light_allowed

                active = light_allowed()
        except Exception:  # noqa: BLE001 - 设置读取失败按未开启（故障兜底，非默认口径；默认开见 a2a.get_account_settings）
            active = False
    return grade, active


def _record_routing_outcome(assistant, grade: str, active: bool,
                            success: bool) -> None:
    """成本路由质量账：只记省档生效轮，升档按轻档失败计。"""
    if grade != "light" or not active:
        return
    try:
        from ..ai.routing_quality import record_outcome

        escalated = bool(
            getattr(assistant.provider, "last_fell_back_from", None) or []
        )
        pick = getattr(assistant, "auto_pick", None) or {}
        record_outcome(
            grade,
            success=success,
            escalated=escalated,
            estimated_savings_usd=pick.get("estimated_savings_usd"),
        )
    except Exception:  # noqa: BLE001 - 质量账故障不拖垮聊天
        logger.warning("routing quality record failed", exc_info=True)


def _distill_fewshot_block(
    req: "ChatRequest", principal: str, grade: str, active: bool
) -> Dict[str, object]:
    """S3-3 蒸馏一期 few-shot：仅 V9 轻档（学生）路径组装范例块。

    非轻档 / 路由未生效 / 开关关闭 / 库为空 / 任何异常 → 返回未启用块，
    fewshot_prompt 透传，老师（非轻档）路径 prompt 逐字不变（回归口径）。
    """
    unused: Dict[str, object] = {
        "used": False, "context": "", "example_ids": [], "truncated": False,
    }
    if grade != "light" or not active:
        return unused
    try:
        from ..ai.distill import (
            build_fewshot_block,
            fewshot_enabled_for,
            get_example_store,
        )
        from .a2a import get_account_settings

        account = (
            principal[len("user-"):]
            if str(principal).startswith("user-")
            else str(principal)
        )
        if not fewshot_enabled_for(get_account_settings(account)):
            return unused
        return build_fewshot_block(get_example_store(), req.message)
    except Exception:  # noqa: BLE001 - 范例注入失败绝不拖垮聊天主链
        logger.warning("distill few-shot build failed", exc_info=True)
        return unused


def _bot_row_for_session(
    session_id: Optional[str], principal: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """工作台会话所属的 Bot 行；非工作台会话 / 查不到时 None。

    可见性与 workbench 列表同口径（本人 + 其子树）；读库失败时返回 None
    （回落默认），绝不让一次 Bot 查询失败拖垮整轮聊天。模型 id 本身
    不是秘密，Key 授权仍由调用方 ``key_scope`` 把关。

    E11（2026-12-10）：删除跨账号回退——此前按调用方 subtree 查不到
    时无条件回退到 ``get_bot_owner(bot_id)`` 再取整行，任一已认证成员
    只要知道目标 Bot id 就能读他人 Bot 整行并注入其记忆原文（审计实跑
    复现）。现只认调用方可见范围（本人 + 其子树；未登记主体只认本人），
    查不到即 None，不再回退。``principal=None``（进程内无调用方）时同
    样返回 None，不取任何 Bot 行。
    """
    bot_id = _workbench_bot_id(session_id)
    if not bot_id:
        return None
    try:
        from ..kernels.identity import get_identity_manager
        from ..workbench.store import get_workbench_store

        store = get_workbench_store()
        principals: List[str] = []
        if principal:
            try:
                principals = list(
                    get_identity_manager().subtree_principals(principal)
                )
            except Exception:  # noqa: BLE001 - 身份未就绪时只认本人
                principals = [principal]
            if principal not in principals:
                principals = [principal, *principals]
        bot = store.get_bot(principals, bot_id) if principals else None
        return bot
    except Exception:  # noqa: BLE001 - 查不到就回落默认，不拖垮聊天
        logger.warning("chat: bot lookup failed for %s", bot_id, exc_info=True)
        return None


def _bot_model_for_session(
    session_id: Optional[str], principal: Optional[str] = None
) -> Optional[str]:
    """工作台会话所属 Bot 的专用模型引用；无 Bot 会话 / 未设置时 None。

    B-13/B-17 调用方清零：只认 bots 表 ``model_id`` 的
    ``pk:<model_pk>`` Hub 引用（画像模型选择写入，运行时桥显式
    解析）；旧配置中心 id 与 EmployeeStore 回落（E24）不再驱动
    工作台聊天——员工专用模型唯一权威是 Model Hub 绑定
    （PUT /api/v2/agents/{id}/model-binding）。
    """
    bot = _bot_row_for_session(session_id, principal)
    if bot is not None:
        model_id = str(bot.get("model_id") or "").strip()
        if model_id.startswith("pk:") and model_id[3:].strip():
            return model_id
    return None


@contextmanager
def _bot_prompt(
    assistant: Any,
    bot: Optional[Dict[str, Any]],
    message: Optional[str] = None,
    principal: Optional[str] = None,
):
    """P0-6：把 Bot 角色 prompt + 最近记忆临时注入本轮 system prompt。

    角色 prompt 由 Bot 行拼（名字/职责/性格/心情/想法/方向/独立系统提示词，
    只拼非空字段）；记忆取该 Bot 最近 5 条（含创建时的 brief 条目）。
    无 Bot 会话（``bot`` 为 None）时角色与记忆段跳过，默认 prompt 逐字
    不变（除非命中全局决定，见下）。注入只在本轮内有效，调用前后恢复原值
    （与 ``knowledge_prompt`` 同一模式）。记忆读失败时只丢记忆段，不拖垮聊天。

    E14（606）：``message`` 非空时再匹配决定规则 —— 有 Bot 时匹配全局 +
    该 Bot 的决定，无 Bot 时只匹配全局决定（``principal`` 供此用）。教过
    一次的决定，第二轮同类消息到达即自动注入、模型按规则执行；命中的决定
    计 hits +1（可度量“第二次自动执行”）。匹配/计分失败只丢决定段。
    """
    original = getattr(assistant, "system_prompt", None)
    if not isinstance(original, str):
        yield
        return
    lines: List[str] = []
    owner = str((bot or {}).get("owner") or "") or str(principal or "")
    bot_id = str((bot or {}).get("id") or "")
    if bot:
        name = profile_for_prompt("name", bot.get("name"))
        if name:
            lines.append(f"【当前 Bot：{name}】")
        for label, key in (
            ("职责", "job"),
            ("性格", "personality"),
            ("心情", "mood"),
            ("想法", "idea"),
            ("方向", "direction"),
        ):
            # 档案/心情走提示词面：存量坏行单行化+封顶，
            # 不伪造提示词行、不无界进上下文。
            value = (mood_for_prompt(bot.get(key)) if key == "mood"
                     else profile_for_prompt(key, bot.get(key)))
            if value:
                lines.append(f"{label}：{value}")
        system_prompt = str(bot.get("system_prompt") or "").strip()
        if system_prompt:
            lines.append(system_prompt)
        memory_lines: List[str] = []
        try:
            from .account_memory import list_bot_entries

            # B-11：Bot 会话只注入该 Bot 当前 Space 的记忆，
            # 迁 Space 后旧 Space 条目不进新会话上下文。
            entries = list_bot_entries(
                owner, bot_id,
                space_id=str(bot.get("space_id") or "") or None,
            )
            for entry in entries[-5:]:
                text = str(entry.get("text") or "").strip()
                if text:
                    memory_lines.append(f"- {text}")
        except Exception:  # noqa: BLE001 - 记忆读失败只丢记忆段
            logger.warning("chat: bot memory read failed", exc_info=True)
        if memory_lines:
            lines.append("【Bot 记忆】")
            lines.extend(memory_lines)
        # H2 Memory scope 消费：按其他员工的共享配置（部门/Space/
        # 公司）检索共享记忆注入，越权条目不进上下文；撤销共享
        # 后下一轮即失效。读失败只丢共享段，不拖垮聊天。
        try:
            from .config_consumption import retrieve_shared_memories

            shared = retrieve_shared_memories(
                owner, bot, query=str(message or ""), limit=5)
            shared_lines = [
                f"- （{item['source_bot_name'] or item['source_bot_id']}"
                f"·{item['scope']}共享）{str(item.get('text') or '').strip()}"
                for item in shared if str(item.get("text") or "").strip()
            ]
            if shared_lines:
                lines.append("【共享记忆】")
                lines.extend(shared_lines)
        except Exception:  # noqa: BLE001 - 共享记忆读失败只丢该段
            logger.warning("chat: shared memory read failed", exc_info=True)
    if message and owner:
        try:
            from .account_memory import apply_decision, match_decisions

            rules = match_decisions(owner, bot_id, str(message))
            decision_lines = []
            for rule in rules:
                decision_lines.append(
                    f"- {rule['action']}（已定决定：{rule['trigger']}）"
                )
                try:
                    apply_decision(owner, str(rule["id"]))
                except Exception:  # noqa: BLE001 - 计分失败不影响本轮注入
                    pass
            if decision_lines:
                lines.append("【已定决定：同类请求直接按下面办，不再问】")
                lines.extend(decision_lines)
        except Exception:  # noqa: BLE001 - 决定匹配失败只丢决定段
            logger.warning("chat: decision match failed", exc_info=True)
    if not lines:
        yield
        return
    lock = _prompt_lock(assistant)
    with lock:
        assistant.system_prompt = original + "\n\n" + "\n".join(lines)
        try:
            yield
        finally:
            assistant.system_prompt = original


def _assistant_for(req: "ChatRequest", principal: str,
                   space_id: Optional[str] = None) -> JarvisAssistant:
    """按账号 Key 作用域构造会话；越级/冒用在此转成稳定错误码。

    模型解析优先级（B11）：请求显式 ``model_id`` > 目标 Bot 的专用模型 >
    全局默认模型。Bot 模型只在工作台会话（``workbench-<bot>``）上有意义；
    普通会话没有归属 Bot，直接走全局默认。
    """
    # 发送路径登记 ChatSession 实体（chat/stream 共用此口）。
    _register_chat_session(req.session_id, principal, space_id=space_id)
    scope = key_scope_for(principal=principal)
    effective_model_id = req.model_id or _bot_model_for_session(req.session_id, principal)
    effective_req = (
        req
        if effective_model_id == req.model_id
        else req.model_copy(update={"model_id": effective_model_id})
    )
    _grade, light_first = _route_decision(effective_req, principal)
    # v1.0 302：自动选模型——开关开且用户没显式指定模型、Bot 又无专用模型时，用 pick 选型；
    # 只在 picked 模型是该账号可见的已配模型时才生效，否则原样回落
    # （静态目录模型不在配置中心时不强行指定，避免解析失败）。
    auto_pick_info: Optional[Dict[str, Any]] = None
    # B-13：auto_pick 选的是旧 catalog 模型，工作台会话已去旧链
    # 回落，选型结果对工作台无效且会误报——工作台不跑 auto_pick。
    if not effective_model_id and not _workbench_bot_id(req.session_id):
        try:
            from ..ai.auto_pick import auto_pick_enabled, pick_model
            from ..ai.model_router import catalog_from_store

            if auto_pick_enabled():
                pick = pick_model(req.message)
                picked_id = str(pick.get("model_id") or "")
                visible = catalog_from_store(
                    visible_to=list(scope.visible_to),
                    allow_unowned=scope.allow_unowned,
                    allow_owners=list(scope.allow_owners),
                )
                if picked_id and picked_id in visible:
                    effective_model_id = picked_id
                    auto_pick_info = pick
                else:
                    logger.info(
                        "auto_pick skipped: picked model %s not visible/configured",
                        picked_id or "-",
                    )
        except Exception:  # noqa: BLE001 - 自动选型故障绝不拖垮聊天主链
            logger.warning(
                "auto_pick failed; falling back to default routing", exc_info=True
            )
            auto_pick_info = None
            effective_model_id = req.model_id or _bot_model_for_session(req.session_id, principal)
    try:
        assistant = get_assistant(
            effective_req.session_id, principal, effective_model_id, key_scope=scope,
            light_first=light_first, sensitivity=getattr(effective_req, 'sensitivity', None),
            metadata=getattr(effective_req, 'metadata', None), bot_card=getattr(effective_req, 'bot_card', None),
        )
    except ModelConfigError as exc:
        # 请求级 correlation id：写进 key.use 审计并回给客户端，失败的 HTTP
        # 调用与审计条目因此可以一一对上（而不是只能按时间猜）。
        correlation_id = uuid.uuid4().hex[:16]
        audit_key_use(
            scope,
            None,
            outcome="denied",
            source="explicit",
            extra={"model_config_id": effective_req.model_id, "error_code": exc.code},
            correlation_id=correlation_id,
        )
        detail: object = (
            {"code": exc.code, "message": exc.detail, "correlation_id": correlation_id}
            if exc.code
            else exc.detail
        )
        raise HTTPException(
            status_code=exc.status_code,
            detail=detail,
            headers={"X-Jarvis-Correlation-Id": correlation_id},
        )
    except _STORAGE_ERRORS as exc:
        # 会话历史库都打不开（磁盘满/只读/被占用）：明确 503，而不是英文 500。
        logger.warning("session history store failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail={
                "code": "storage_unavailable",
                "message": _public_storage_message(exc),
            },
        ) from exc
    except Exception as exc:
        # 敏感任务本地未装/未启：暂挂异常自带人话原因与出路（装/启 Ollama），
        # 必须原样译成 503 人话面；任它穿透就是英文 500 + 追踪编号，
        # 用户看不到「任务已暂停、不会改走云端」与下一步（S3-5 DEG 实测缺陷）。
        from ..ai.sensitive_routing import SensitiveTaskHeldError

        if not isinstance(exc, SensitiveTaskHeldError):
            raise
        message = exc.message
        action = exc.ollama_status.action
        if action and action not in message:
            message = f"{message}{action}"
        raise HTTPException(
            status_code=503,
            detail={"code": exc.status, "message": message},
        ) from exc
    # v1.0 302：本轮自动选型结果挂会话上，供响应 route 字段回写；
    # 每轮都写（未生效时写 None），避免缓存会话把上一轮的 pick 带到下一轮。
    assistant.auto_pick = auto_pick_info
    owner = str(getattr(assistant.provider, "owner_principal", "") or "")
    if owner and owner != principal and scope.can_use(owner):
        # Key 不共用（2026-11-14 新规矩）之后，这条分支正常情况下已不可达
        # （scope 里不再有别人的 Key）；留作纵深防御：万一将来某条解析路径
        # 又放进了别人的 Key，这里至少留一条审计痕迹，而不是静默用掉。
        audit_key_use(scope, owner, outcome="allowed", source="authorized_share")
    # P0-6：工作台会话每轮刷新 Bot 上下文——角色行挂会话上供本轮
    # _bot_prompt 注入；工具名单立即生效（PATCH 改名单后下一条消息即用
    # 新名单）。无 Bot 会话时 bot_row 为 None，工具不限制、prompt 不变。
    # 测试替身没有 set_allowed_tools 时跳过（保持旧行为）。
    bot_row = _bot_row_for_session(req.session_id, principal)
    assistant.bot_row = bot_row
    if hasattr(assistant, "set_allowed_tools"):
        assistant.set_allowed_tools(
            bot_row.get("tools") if bot_row is not None else None
        )
    return assistant


def _record_chat_usage(
    assistant: JarvisAssistant,
    principal: str,
    req: "ChatRequest",
    *,
    tokens_in: int,
    tokens_out: int,
    correlation_id: str,
    estimated: bool = False,
    route_grade: str = "",
    reasoning: str = "",
    tokens_cache_read: int = 0,
    tokens_cache_write: int = 0,
) -> bool:
    """记一行用量：账单归 ``key_owner``，用量归真实 actor。

    返回是否真的写入了账本。失败不阻断对话，但调用方必须感知到（流式结束帧
    携带 ``usage_recorded``，readiness 里也有 ``usage_ledger`` 状态）。
    """
    # 跨厂商 failover 后，额度实际消耗在"实际应答"的那家：账本归属必须跟随
    # 真实 provider，不能继续记在主模型名下（否则成本会记到错的模型/错的 Key）。
    owner = str(
        getattr(assistant.provider, "last_served_owner", "")
        or getattr(assistant.provider, "owner_principal", "")
        or ""
    ) or principal
    model = str(
        getattr(assistant.provider, "last_served_model", "")
        or getattr(assistant.provider, "model", "")
        or req.model_id
        or ""
    )
    # 按 Key 归集（S3-3 A1）：实际应答 provider 的配置 id 就是被消耗的
    # 那把 Key；failover 后同样跟随真实 provider，与 owner/model 同口径。
    key_id = str(
        getattr(assistant.provider, "last_served_config_id", "")
        or getattr(assistant.provider, "model_config_id", "")
        or ""
    )
    # 用量归属 Space 随行落盘：工作台会话取 Bot 行 space_id；
    # 无 Bot/Space 上下文如实 legacy，不事后反查、不编造。
    bot_row = getattr(assistant, "bot_row", None) or _bot_row_for_session(
        req.session_id, principal)
    recorded = record_usage(
        actor=principal,
        key_owner=owner,
        model=model,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        session_id=req.session_id,
        correlation_id=correlation_id,
        estimated=estimated,
        route_grade=route_grade,
        reasoning=reasoning,
        key_id=key_id,
        tokens_cache_read=tokens_cache_read,
        tokens_cache_write=tokens_cache_write,
        space_id=str((bot_row or {}).get("space_id") or ""),
    )
    if not recorded:
        logger.error(
            "chat usage was NOT recorded (session=%s actor=%s)", req.session_id, principal
        )
    else:
        # H2 预算主动推送：记账后评估该员工软上限，超阈值主动推
        # 事件+通知（同月去重、软提醒不中断）；失败不拖垮聊天。
        try:
            from .config_consumption import check_budget_alert_for_session

            check_budget_alert_for_session(principal, req.session_id)
        except Exception:  # noqa: BLE001
            logger.warning("chat: budget alert check failed", exc_info=True)
    return recorded


def _is_mock_provider(provider) -> bool:
    """判断这轮应答是否来自 Mock/演示 provider（不能算“真实可用”）。"""
    from ..ai.providers import MockProvider

    if isinstance(provider, MockProvider):
        return True
    # FailoverProvider 内部还包着一层；任何一个候选是 Mock 都保守跳过，
    # 不把“演示应答”写成“真实模型已验证”。
    for inner in getattr(provider, "_providers", ()) or ():
        if isinstance(inner, MockProvider):
            return True
    return False


def _mark_served_model_verified(assistant: JarvisAssistant, principal: str) -> None:
    """真实模型成功应答后回写「已验证」，让模型列表不再显示“未测试”。

    只在单次真实调用成功、且没有切到备用模型时回写：failover 后的主配置
    未必可用，不能冒领；Mock/演示应答也不算真实可用。回写失败不阻断对话。
    """
    provider = getattr(assistant, "provider", None)
    if provider is None or _is_mock_provider(provider):
        return
    if getattr(provider, "last_fell_back_from", None):
        return
    model_id = str(getattr(provider, "model_config_id", "") or "")
    if not model_id:
        return
    try:
        from ..ai.model_config import get_model_config_store
        from ..ai.providers import provider_mode_for

        store = get_model_config_store()
        config = store.resolve(model_id)
        # 诚实性判据：只有 provider 类型是真实服务时才回写。mock/未配置
        # （provider_mode_for 判为 "mock"）即使这一轮"成功"，也不能标成
        # 「已验证」——否则这个字段会被演示应答污染，用户会以为真的连通过。
        provider_type = str((config or {}).get("provider") or "")
        if provider_mode_for(provider_type) != "real":
            logger.debug(
                "skip marking model %s verified: provider mode is not real (%r)",
                model_id,
                provider_type,
            )
            return
        store.mark_verified(model_id, True, actor=principal or "chat")
    except Exception as exc:  # noqa: BLE001 -- 回写失败不影响本轮对话
        logger.warning(
            "could not mark model %s verified after successful chat: %s",
            model_id,
            exc,
        )


# ─── 重复提交去重（幂等）──────────────────────────────────────
#
# 缺陷背景：用户连点两次发送，或网络抖动导致同一请求重发时，后端会真的
# 调用两次模型、写两条历史、记两笔用量。这里在**进入生成之前**做去重：
#
# * 显式幂等键（请求体 ``client_request_id`` 或 ``Idempotency-Key`` 头）：
#  同一主体 + 同一键只执行一次，TTL 内重发直接拿到同一份回复；
# * 无显式键：按「主体 + 会话 + 模型 + 知识开关 + 消息正文」指纹在短时间窗
#  （默认 8 秒，``JARVIS_CHAT_DEDUP_WINDOW_SECONDS`` 可调）内去重；
# * 并发重发：后来者等待首个请求完成并复用结果，**不会**各自调用模型；
# * 失败不缓存：只有 ``completed`` 的结果会被复用，失败后重试仍会真实执行。
#
# 状态是进程内内存（单机桌面产品只有一个后端进程），有容量上限与过期清理。

_DEDUP_WAIT_SECONDS = 300.0
_DEDUP_MAX_ENTRIES = 512
_DEDUP_WINDOW_DEFAULT = 8.0
_DEDUP_IDEMPOTENCY_TTL_DEFAULT = 3600.0
_DEDUP_SEP = "\x00"

_dedup_lock = threading.Lock()
_dedup_entries: Dict[str, "_DedupEntry"] = {}


class _DedupEntry:
    """一次「在途/已完成」请求的状态；``event`` 让并发重发等到结果。"""

    __slots__ = ("key", "ttl", "state", "payload", "event", "created_at", "finished_at")

    def __init__(self, key: str, ttl: float) -> None:
        self.key = key
        self.ttl = ttl
        self.state = "inflight"
        self.payload: Optional[Dict[str, object]] = None
        self.event = threading.Event()
        self.created_at = time.monotonic()
        self.finished_at = 0.0


def _dedup_window() -> float:
    # ttl-check-c: env TTL judgement is ttl_value's; NaN used to
    # silently disable dedupe (max/min endpoint), garbage now
    # falls back to the shipped default, finite values clamp.
    from ..common.ttl_value import env_ttl_seconds

    return env_ttl_seconds(
        "JARVIS_CHAT_DEDUP_WINDOW_SECONDS", _DEDUP_WINDOW_DEFAULT,
        low=0.0, high=300.0)


def _dedup_idempotency_ttl() -> float:
    from ..common.ttl_value import env_ttl_seconds

    return env_ttl_seconds(
        "JARVIS_CHAT_IDEMPOTENCY_TTL_SECONDS",
        _DEDUP_IDEMPOTENCY_TTL_DEFAULT, low=1.0, high=86400.0)


def _dedup_fingerprint(
    principal: str, req: "ChatRequest", space_id: object = None
) -> str:
    """请求执行身份指纹：凡会改变执行结果/落盘形态的字段都进键。

    旧指纹只有主体/会话/模型/知识开关/正文——同会话同正文但换
    Bot 角色卡、敏感标记（只走本机）、metadata、附件或 Space 的
    请求会被误判重复，直接重放上一份回复，本轮附件/角色永不
    执行也不落盘。域分离 JSON 元组防拼接歧义；metadata/bot_card
    按 sort_keys 规范化，键序不同仍是同一请求。
    """
    flag = (
        "true" if req.use_knowledge is True
        else "false" if req.use_knowledge is False
        else "auto"
    )
    attachments = [
        [str(a.path or ""), str(a.name or ""), a.size]
        for a in (req.attachments or [])
    ]
    material = [
        "chat-dedup-v2",
        str(principal or ""),
        str(req.session_id or ""),
        str(req.model_id or ""),
        flag,
        req.message,
        str(req.sensitivity or "").strip(),
        req.metadata or {},
        req.bot_card or {},
        attachments,
        space_id if isinstance(space_id, str) and space_id else "",
    ]
    raw = json.dumps(
        material, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), default=str,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _dedup_token(
    principal: str, req: "ChatRequest", header_key: object,
    space_id: object = None,
) -> "tuple[Optional[str], float]":
    """计算去重键与有效期；返回 ``(None, 0)`` 表示本次不做去重。

    ``header_key`` 只在**真的是字符串**时才算显式键：FastAPI 的
    ``Header(...)`` 在直接函数调用（测试/内部调用）里会把参数默认值原样传进来，
    此时它是一个描述对象而不是 None；若把它 str 成键，所有请求会共用同一个
    idempotency key 并互相串结果。
    """
    header_value = header_key if isinstance(header_key, str) else ""
    explicit = header_value.strip() or str(req.client_request_id or "").strip()
    if explicit:
        # 显式键按主体隔离，并绑定请求指纹：同键异体是另一份
        # 请求，绝不重放上一份回复（同键同体重发仍只执行一次）。
        digest = _dedup_fingerprint(principal, req, space_id)
        return (
            f"idem{_DEDUP_SEP}{principal}{_DEDUP_SEP}{explicit}"
            f"{_DEDUP_SEP}{digest}",
            _dedup_idempotency_ttl(),
        )
    window = _dedup_window()
    if window <= 0:
        return None, 0.0
    digest = _dedup_fingerprint(principal, req, space_id)
    return f"fp{_DEDUP_SEP}{digest}", window


def _prune_dedup(now: float) -> None:
    from ..common.ttl_value import judged_ttl

    for key, entry in list(_dedup_entries.items()):
        if entry.state == "inflight":
            # 在途请求由等待方/超时逻辑处理，不能在这里删掉别人的占位。
            continue
        # ttl-check-c: tampered inf/NaN/container TTL or finish
        # time prunes instead of pinning forever / crashing.
        ttl = judged_ttl(getattr(entry, "ttl", None), high=86400.0)
        finished = getattr(entry, "finished_at", None)
        if ttl is None or isinstance(finished, bool) \
                or not isinstance(finished, (int, float)) \
                or finished != finished \
                or finished in (float("inf"), float("-inf")) \
                or now - finished > ttl:
            _dedup_entries.pop(key, None)


def _dedup_sort_at(value: object) -> float:
    """Monotonic stamp for capacity sorting; garbage sorts first."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    return float(value) if value == value and abs(value) != float("inf") \
        else 0.0


def _enforce_dedup_capacity() -> None:
    """容量上限：优先淘汰已完成最久的；全是在途时淘汰最早的占位。

    在途占位不能无限累积（客户端拿到流式响应却永不消费时，生成器
    不会启动也不会收口）。超过上限时按下限淘汰，保证内存有界；去重本身是
    尽力而为，宁可少去重也不能拖垮进程。
    """
    if len(_dedup_entries) < _DEDUP_MAX_ENTRIES:
        return
    finished = sorted(
        (_dedup_sort_at(entry.finished_at), key)
        for key, entry in _dedup_entries.items()
        if entry.state != "inflight"
    )
    drain = max(1, len(_dedup_entries) - _DEDUP_MAX_ENTRIES + 1)
    for _, key in finished[:drain]:
        _dedup_entries.pop(key, None)
    if len(_dedup_entries) >= _DEDUP_MAX_ENTRIES:
        inflight = sorted(
            (_dedup_sort_at(entry.created_at), key)
            for key, entry in _dedup_entries.items()
            if entry.state == "inflight"
        )
        for _, key in inflight[:max(1, len(_dedup_entries) - _DEDUP_MAX_ENTRIES + 1)]:
            _dedup_entries.pop(key, None)


def _dedup_claim(
    key: Optional[str], ttl: float
) -> "tuple[Optional[_DedupEntry], Optional[Dict[str, object]]]":
    """占位或取回已有结果。

    返回 ``(entry, cached)``：``cached`` 非空 = 直接复用它；``entry`` 非空 =
    本请求是执行者，必须调用 ``_dedup_complete`` / ``_dedup_fail`` 收口。
    """
    if not key:
        return None, None
    from ..common.ttl_value import judged_ttl

    # ttl-check-c: garbage TTL runs without dedupe, never stores
    # a NaN/inf/container TTL that would pin the entry forever.
    judged = judged_ttl(ttl, high=86400.0)
    if judged is None or judged <= 0:
        return None, None
    ttl = judged
    deadline = time.monotonic() + _DEDUP_WAIT_SECONDS
    while True:
        with _dedup_lock:
            now = time.monotonic()
            _prune_dedup(now)
            entry = _dedup_entries.get(key)
            if entry is None:
                entry = _DedupEntry(key, ttl)
                _dedup_entries[key] = entry
                _enforce_dedup_capacity()
                return entry, None
            if entry.state == "completed":
                return entry, dict(entry.payload or {})
            if entry.state == "failed":
                # 首个请求失败了：本次请求成为新的执行者（真实重试）。
                _dedup_entries.pop(key, None)
                continue
            waiter = entry.event
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            logger.warning(
                "chat dedup wait timed out after %.0fs; running without dedupe",
                _DEDUP_WAIT_SECONDS,
            )
            return None, None
        waiter.wait(timeout=remaining)


def _dedup_complete(entry: Optional[_DedupEntry], payload: Dict[str, object]) -> None:
    if entry is None:
        return
    with _dedup_lock:
        entry.payload = dict(payload)
        entry.state = "completed"
        entry.finished_at = time.monotonic()
        entry.event.set()


def _dedup_fail(entry: Optional[_DedupEntry]) -> None:
    """失败释放占位：后来的重试可以真实执行，且失败结果永不缓存。"""
    if entry is None:
        return
    with _dedup_lock:
        if _dedup_entries.get(entry.key) is entry:
            _dedup_entries.pop(entry.key, None)
        entry.state = "failed"
        entry.event.set()


def _cached_chat_response(cached: Dict[str, object]) -> ChatResponse:
    return ChatResponse(
        reply=str(cached.get("reply") or ""),
        status=str(cached.get("status") or "completed"),
        turn=int(cached.get("turn") or 0),
        correlation_id=str(cached.get("correlation_id") or ""),
        agent=str(cached.get("agent") or ""),
        knowledge=dict(cached.get("knowledge") or {}),
        structured=dict(cached.get("structured") or {}),
    )


def _replay_cached_stream(req: "ChatRequest", cached: Dict[str, object]):
    """把去重命中的结果重放成一份合法的 SSE 事件流（不再次调用模型）。"""
    reply = str(cached.get("reply") or "")

    def replay():
        if reply:
            yield {"data": json.dumps({'type': 'token', 'content': reply}, ensure_ascii=False)}
        done = {
            "type": "done",
            "status": str(cached.get("status") or "completed"),
            "turn": int(cached.get("turn") or 0),
            "session_id": req.session_id,
            "correlation_id": str(cached.get("correlation_id") or ""),
            "usage_recorded": bool(cached.get("usage_recorded")),
            "knowledge": dict(cached.get("knowledge") or {}),
            "structured": dict(cached.get("structured") or {}),
            "deduplicated": True,
        }
        yield {"data": json.dumps(done, ensure_ascii=False)}

    return replay()


def _denial_http_error(result: Dict[str, object]) -> HTTPException:
    """把对话拒绝结果转成 402/403（流式建流前与非流式共用同一口径）。

    402 = 预算/额度不足（`budget_exceeded`），403 = 没有被授权
    （`permission_denied`）。两者都带同一个 `correlation_id`，可直接对上
    审计里的 `ACCESS_DENIED`；响应头也回同一个值，便于用户贴给管理员。
    """
    denial_reason = str(result.get("reason") or "permission_denied")
    status_code = 402 if denial_reason == "budget_exceeded" else 403
    correlation_id = str(result.get("correlation_id") or "")
    return HTTPException(
        status_code=status_code,
        detail={
            "code": denial_reason,
            "message": str(result.get("reply") or ""),
            "correlation_id": correlation_id,
        },
        headers={"X-Jarvis-Correlation-Id": correlation_id},
    )


def _workbench_bot_id(session_id: Optional[str]) -> Optional[str]:
    """工作台会话 ``workbench-<bot_id>`` 里的 Bot id；普通会话返回 None。"""
    raw = str(session_id or "")
    if not raw.startswith("workbench-"):
        return None
    bot_id = raw[len("workbench-"):].strip()
    return bot_id or None


#: P1-8：一次聊天最多挂多少附件（与上传端 10MB/文件配合，防单条消息塞爆历史）。
_MAX_CHAT_ATTACHMENTS = 10


def _validated_attachments(
    req: "ChatRequest", principal: str
) -> List[Dict[str, Any]]:
    """校验聊天附件并回填磁盘实测（name/size）：只认已上传的文件。

    * 路径只取工作区相对路径，拒绝 ``..`` / 绝对路径 / 空段；
    * 文件必须真实存在于磁盘（上传接口的原子改名已完成）；
    * 归属：``accounts/<本人>/`` 恒可；``accounts/<他人>/`` 只有根且在
      其子树内才可；工作区公共区（不带 accounts/ 前缀）只对根开放；
      其余一律按“不存在”处理（不区分无权与没有，不给存在性探针）。
    * Space：``spaces/<sid>/shared/...`` 本人 membership 可挂，
      ``spaces/<sid>/accounts/<本人>/...`` 可挂（迁移前回退旧区）；
      跨 Space 猜 ID、同 Space 他人私有区一律 404。角色服务端推导。
    """
    try:
        raw_attachments = getattr(req, "attachments", None)
    except Exception:  # noqa: BLE001 - evil property hook
        raw_attachments = None
        paths = None
    else:
        paths = chat_attachment_paths(raw_attachments)
    if paths is None:
        raise HTTPException(
            status_code=422,
            detail=f"附件不合法，一次最多挂 {_MAX_CHAT_ATTACHMENTS} 个",
        )
    if not paths:
        return []
    from .files import _workspace_root

    root = _workspace_root()
    try:
        from ..kernels.identity import get_identity_manager

        subtree = set(get_identity_manager().subtree_principals(principal))
    except Exception:  # noqa: BLE001 - 身份未就绪时只认本人空间
        subtree = {principal}
    is_root = _root_principal() is not None and principal == _root_principal()
    validated: List[Dict[str, Any]] = []
    for judged_path in paths:
        logical = judged_path.strip().replace("\\", "/")
        logical = "/".join(part for part in logical.strip("/").split("/") if part)
        if not logical or ".." in logical.split("/"):
            raise HTTPException(status_code=400, detail="附件路径越界，拒绝访问")
        parts = logical.split("/")
        from . import file_space

        parsed = file_space.parse_space_rel(logical)
        allowed = None
        inner = logical
        fallback_allowed = None
        if parsed is not None:
            sid, area, owner, inner = parsed
            if area not in ("shared", "private") or not inner:
                raise HTTPException(status_code=404, detail="找不到该附件")
            if file_space.space_role_for(
                    principal, subtree, is_root, sid) is None:
                raise HTTPException(status_code=404, detail="找不到该附件")
            if area == "shared":
                allowed = file_space.shared_dir(root, sid)
            else:
                if owner != principal and not (
                        is_root and owner in subtree):
                    raise HTTPException(status_code=404, detail="找不到该附件")
                allowed, fallback_allowed = file_space.private_root(
                    root, sid, owner)
        elif len(parts) >= 2 and parts[0] == "accounts":
            owner = parts[1]
            if owner != principal and not (is_root and owner in subtree):
                raise HTTPException(status_code=404, detail="找不到该附件")
            if not file_space.legacy_private_allowed(
                    principal, subtree, is_root, owner):
                raise HTTPException(status_code=404, detail="找不到该附件")
            allowed = os.path.join(root, "accounts", owner)
            inner = "/".join(parts[2:])
        elif not is_root:
            raise HTTPException(status_code=404, detail="找不到该附件")
        physical = os.path.join(root, *parts)
        # 符号链接包含校验：自己空间里的链接指向他人/工作区外不得挂载。
        # 包含根按归属收窄（Space 共享/私有区、accounts/<owner> 或公共区）。
        try:
            from ..ai.workspace import resolve_in_workspace

            if allowed is not None:
                physical = resolve_in_workspace(inner, allowed)
                if not os.path.isfile(physical) and fallback_allowed:
                    physical = resolve_in_workspace(inner, fallback_allowed)
            else:
                physical = resolve_in_workspace(logical, root)
                rel_real = os.path.relpath(
                    physical, os.path.realpath(root)
                ).replace(os.sep, "/")
                if rel_real.split("/")[0] in ("accounts", ".data", "spaces"):
                    raise HTTPException(status_code=404, detail="找不到该附件")
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=404, detail="找不到该附件")
        if not os.path.isfile(physical):
            raise HTTPException(status_code=404, detail="找不到该附件")
        validated.append(
            {
                "path": logical,
                "name": attachment_display_name(parts[-1]),
                "size": os.path.getsize(physical),
            }
        )
    return validated


def _enforce_usage_caps(req: "ChatRequest", principal: str) -> None:
    """用量上限门禁（聊天热路径）：到上限就 429 拦截，不调用模型、不记用量。

    调在去重之后、生成之前（``chat`` / ``chat_stream`` 共用）。顺序：
    先 per-Bot 上限（工作台会话的 Bot），再主账号总上限（只对根主体；
    子账号不设任何上限，Hughes 2026-11-14 ~09:26 拍板）。

    判断一律用无副作用的状态函数（``a2a.bot_cap_status`` /
    ``a3s.owner_cap_allows_call``）：会发通知的那两版（``check_monthly_cap`` /
    ``check_owner_monthly_cap``）每通被拦的聊天都会往收件箱再塞一条，
    刷爆；通知只由设置 / 用量页的显式检查发一次。热路径里 429 本身就是
    告诉用户的那句话。80% 预警只记日志，不拦。
    """
    bot_id = _workbench_bot_id(req.session_id)
    if bot_id:
        from .a2a import bot_cap_status

        status = bot_cap_status(bot_id)
        if status.get("capped"):
            raise HTTPException(
                status_code=429,
                detail={
                    "code": "usage_cap_reached",
                    "message": (
                        f"这个 Bot（{bot_id}）本月花费已经到了你设的上限 "
                        f"${status.get('cap_usd')}（本月已花 ${status.get('cost')}），"
                        "先帮它停了。要继续用，去设置 → 我的 Bot 里调高上限。"
                    ),
                },
            )
        if status.get("warning"):
            logger.info(
                "bot %s usage warning: cost=%s cap=%s ratio=%s",
                bot_id, status.get("cost"), status.get("cap_usd"), status.get("usage_ratio"),
            )
    root = _root_principal()
    if root is not None and principal == root:
        from .a3s import owner_cap_allows_call

        gate = owner_cap_allows_call(root)
        if not gate.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "code": "usage_cap_reached",
                    "message": (
                        f"{gate.get('reason') or '主账号本月总花费已到上限，先停了。'}"
                        "要继续用，去设置 → 关于 → 用量里调高上限。"
                    ),
                },
            )
        if gate.get("warning"):
            logger.info("owner monthly cap warning: %s", gate.get("warning"))


def _enforce_takeover_dispatch_block(req: "ChatRequest") -> None:
    """接管/暂停阻断聊天派工：唯一权威 takeover_gate.dispatch_block
    （ops 接管+暂停、permission_center UI 暂停、governance per-Bot
    暂停三面并读，读失败 fail-open）。423 拦下不调用模型。"""
    bot_id = _workbench_bot_id(req.session_id)
    if not bot_id:
        return
    from ..ai.takeover_gate import dispatch_block

    block = dispatch_block(bot_id)
    if block:
        raise HTTPException(
            status_code=423,
            detail={
                "code": "bot_dispatch_blocked",
                "message": block["message"],
                "bot_id": bot_id,
                "taken_over": block["taken_over"],
                "dispatch_blocked": True,
            },
        )


def _clean_space_id(space_id) -> Optional[str]:
    """直调 handler（非 FastAPI 依赖解析）时 space_id 默认值是 Query 对象
    本身；非 str 一律按未传处理，绝不把 Query 对象绑进 SQL。"""
    return space_id if isinstance(space_id, str) and space_id else None


def _assert_chat_space(principal: str, session_id, space_id) -> None:
    """fullaudit-F3：带 Space 上下文的聊天/会话操作，目标会话员工
    不在该 Space（或 Space 不属于调用者）一律中性 404。

    第八批 Space 负测扩面：不带 space_id 时同样复核——工作台会话
    的 Space 由服务端按员工 binding 推导（不靠客户端自报），员工
    已绑 Space 而调用者非该 Space 成员一律中性 404，拒绝发生在
    去重/模型/落盘之前。未绑员工/jarvis 本体/普通会话沿用旧口径
    （账号归属仍是第一道门）；principal 为空是进程内派活面
    （agent_goal/team runner 已由编排 Space 门把关），不重复拦。
    """
    space_id = _clean_space_id(space_id)
    bot_id = _workbench_bot_id(session_id)
    if not space_id and not bot_id:
        return
    if not space_id and not principal:
        return
    from ..company_space import get_company_space_store
    from ..kernels.identity import get_identity_manager
    # space-tighten: 非 root 只认本人 membership/owner, 不得借
    # 下属 membership 进 Space; root/独立根保留子树管理视图。
    try:
        mgr = get_identity_manager()
        node = mgr.get_account(principal)
        is_root = bool(node and node.is_root) or (
            node is None and not mgr.account_nodes())
        owners = (list(mgr.subtree_principals(principal)) or [principal]
                  ) if is_root else [principal]
    except Exception:
        owners = [principal]
    if principal not in owners:
        owners = [principal, *owners]
    store = get_company_space_store()
    if not space_id:
        # 无自报：按员工 binding 推导其 Space 并验调用者 membership；
        # 未绑（global_legacy/jarvis 本体）沿用旧口径放行。
        binding = store.bot_binding(bot_id) if bot_id else None
        if not binding:
            return
        if not store.get_space(binding.get("space_id"), owners):
            raise _neutral_not_found()
        return
    if not store.get_space(space_id, owners):
        raise _neutral_not_found()
    if bot_id:
        binding = store.bot_binding(bot_id)
        if not binding or binding.get("space_id") != space_id:
            raise _neutral_not_found()
        return
    conv = get_conversation_store()
    try:
        conv.backfill_chat_session_space_ids()
    except Exception:
        pass
    row = conv.get_chat_session(str(session_id or "default"), principal)
    if row is None or row.get("space_id") != space_id:
        raise _neutral_not_found()


def _assert_session_active(principal: str, session_id) -> None:
    """Hermes lifecycle: an ended session refuses sends fail-closed,
    before dedup/generation/billing. Flag off = rollback of this wiring.
    Unknown sessions are active-by-default (registration creates them)."""
    from ..integrations.hermes.session_lifecycle import (
        session_lifecycle_enabled,
    )
    if not session_lifecycle_enabled():
        return
    store = get_conversation_store()
    statuses = getattr(store, "session_lifecycle_statuses", None)
    if not callable(statuses):
        return
    history_principal = _resolve_history_principal(
        principal, session_id or "default")
    if statuses([history_principal]).get(history_principal) == "ended":
        raise HTTPException(
            409,
            detail={"code": "session_ended",
                    "message": "这个会话已经结束，请新建会话继续"},
        )


@router.post("/chat", response_model=ChatResponse)
def chat(
    req: ChatRequest,
    principal: str = Depends(require_human_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> ChatResponse:
    _assert_chat_space(principal, req.session_id, space_id)
    _assert_session_active(principal, req.session_id)
    # 去重必须在任何生成/计费之前：连点两次或网络重发只执行一次。
    dedup_key, dedup_ttl = _dedup_token(
        principal, req, idempotency_key,
        space_id=_clean_space_id(space_id))
    dedup_entry, cached = _dedup_claim(dedup_key, dedup_ttl)
    if cached is not None:
        logger.info(
            "chat request deduplicated (session=%s principal=%s)",
            req.session_id, principal,
        )
        return _cached_chat_response(cached)
    try:
        # 用量上限门禁（本轮 item 6）：到上限就 429 拦截，不调用模型、不记用量。
        _enforce_takeover_dispatch_block(req)
        _enforce_usage_caps(req, principal)
        # P1-8：附件先校验（归属/存在性），再进生成。
        validated_attachments = _validated_attachments(req, principal)
        # 第二季 V9：本轮路由分级（与 _assistant_for 内部同口径再算一次，
        # 供记账与响应回写；判定是确定性纯函数，两次结果一致）。
        route_grade, _route_active = _route_decision(req, principal)
        # 主体只来自令牌；请求体里的 user_id（即使传了）一律不采信。
        try:
            assistant = _assistant_for(req, principal,
                                       space_id=_clean_space_id(space_id))
            # S3-3：本轮分级随调用下传，provider 据此决定是否带深度参数。
            assistant.route_grade = route_grade
            # 先检索再生成：空库/不可用/检索失败都静默降级，元信息如实说明。
            knowledge = build_knowledge_context(
                req.message,
                enabled=req.use_knowledge,
                principal=principal,
                space_id=_clean_space_id(space_id),
            )
            fewshot = _distill_fewshot_block(req, principal, route_grade, _route_active)
        except Exception as exc:
            mapped = _storage_http_error(exc) or _binding_http_error(exc)
            if mapped is not None:
                raise mapped from exc
            raise

        # 同一会话串行：两个标签页并发写同一 session 时不能同时改 turn/history。
        with assistant.serialized_turn():
            with knowledge_prompt(assistant, knowledge), _fewshot_prompt(assistant, fewshot), _bot_prompt(assistant, getattr(assistant, "bot_row", None), req.message, principal):
                _begin_turn(assistant)
                try:
                    # 一轮 = 一个 meter：provider 每次真实调用都会累加进来（含工具多轮）。
                    with meter_scope() as meter:
                        try:
                            chat_kwargs: Dict[str, object] = {}
                            if _accepts_kwarg(assistant.chat, "attachments"):
                                chat_kwargs["attachments"] = validated_attachments
                            result = assistant.chat(req.message, **chat_kwargs)
                        except _STORAGE_ERRORS as exc:
                            # 正文可能已生成，但会话/记忆没落盘：如实 503，不静默丢历史。
                            logger.warning("chat turn persist failed: %s", exc)
                            raise HTTPException(
                                status_code=503,
                                detail={
                                    "code": "storage_unavailable",
                                    "message": _public_storage_message(exc),
                                },
                            ) from exc
                        except Exception as exc:
                            # 知识库/个人上下文等底层 SQLite 直接抛磁盘满错误时，
                            # 同样给中文 503，而不是英文 500。
                            mapped = _storage_http_error(exc)
                            if mapped is not None:
                                raise mapped from exc
                            raise

                    usage = snapshot(meter)
                    # V9 分级输入：记下本轮是否多步调用，供下一轮 G2 判定。
                    if len(_session_prev_tool_use) > 512:
                        _session_prev_tool_use.clear()
                    _session_prev_tool_use[
                        _session_key(principal, req.session_id or "default")
                    ] = int(usage.get("calls") or 0) >= 2
                finally:
                    _end_turn(assistant)
            if result.get("status") == "completed":
                if usage["reported"]:
                    tokens_in = int(usage["tokens_in"])
                    tokens_out = int(usage["tokens_out"])
                    estimated = False
                else:
                    # 无 provider usage：用全项目统一的 estimate_tokens 估算，
                    # 与裁剪/配额口径一致；账本标记 estimated=1。
                    tokens_in = max(1, estimate_tokens(req.message))
                    tokens_out = max(1, estimate_tokens(result.get("reply")))
                    estimated = True
                _record_chat_usage(
                    assistant,
                    principal,
                    req,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    correlation_id=str(result.get("correlation_id") or ""),
                    estimated=estimated,
                    route_grade=route_grade,
                    reasoning=str(usage.get("reasoning") or ""),
                    tokens_cache_read=int(usage.get("tokens_cache_read") or 0) if not estimated else 0,
                    tokens_cache_write=int(usage.get("tokens_cache_write") or 0) if not estimated else 0,
                )
                _mark_served_model_verified(assistant, principal)
        _record_routing_outcome(
            assistant, route_grade, _route_active,
            result.get("status") == "completed",
        )
        if result.get("status") == "denied":
            raise _denial_http_error(result)
        response = ChatResponse(
            reply=result["reply"],
            status=result["status"],
            turn=result["turn"],
            correlation_id=result["correlation_id"],
            agent=str(result.get("agent") or assistant.name),
            knowledge=public_metadata(knowledge),
            structured=structure_reply(
                result["reply"], sources=knowledge.get("sources") or []
            ).to_dict(),
            reason=(
                getattr(assistant, "last_turn_reason", None)
                if result["status"] != "completed"
                else None
            ),
            technical_detail=(
                getattr(assistant, "last_turn_technical_detail", None)
                if result["status"] != "completed"
                else None
            ),
            error=(
                getattr(assistant, "last_turn_error", None)
                if result["status"] != "completed"
                else None
            ),
            truncated=bool(result["status"] == "truncated"),
            notice=getattr(assistant, "last_turn_retry_notice", None),
            fell_back_from=(
                list(getattr(assistant.provider, "last_fell_back_from", []) or [])
                or None
            ),
            route={
                "grade": route_grade,
                "model": str(
                    getattr(assistant.provider, "last_served_model", "")
                    or getattr(assistant.provider, "model", "")
                    or ""
                ),
                "escalated": bool(
                    route_grade == "light"
                    and (getattr(assistant.provider, "last_fell_back_from", None) or [])
                ),
                # v1.0 302：本轮自动选型（未启用/未生效时为 null）。
                "auto_pick": getattr(assistant, "auto_pick", None),
            },
        )
    except BaseException:
        # 异常（含客户端取消）不保留占位：重试必须能真实执行。
        _dedup_fail(dedup_entry)
        raise
    if response.status == "completed":
        _dedup_complete(dedup_entry, response.model_dump())
    else:
        _dedup_fail(dedup_entry)
    return response


def _normalize_presave_session_id(value: Optional[str]) -> str:
    """presave 两请求 session_id 判定唯一权威（backend-five18 分片 B）。

    None -> "default"；ChatRequest 的 None 保留语义不同，刻意分离。
    """
    if value is None:
        return "default"
    return normalize_required_name(value, "会话 ID", max_chars=128)


class ChatPresaveRequest(BaseModel):
    """发送时即时保存的请求体（Wave 3 P1(b)）。

    只含落库所需的最小字段：不做用量门禁、不做知识检索、不预热模型栈、
    不调模型——收到即写 user 行（状态 pending），让“用户发送消息后立即
    保存”在 1 秒刷新窗口内也能成立。附件沿用 P1-8 的已上传引用口径。
    """

    message: str = Field(..., min_length=1, max_length=8000, description="用户消息")
    session_id: Optional[str] = Field("default", description="会话 ID（多轮独立）")
    client_request_id: Optional[str] = Field(
        None,
        max_length=128,
        description="客户端请求 id（同一请求重发/重试时保持不变，用于幂等去重与流式认领）",
    )
    attachments: List[ChatAttachment] = Field(
        default_factory=list, max_length=10,
        description="随本条消息发送的附件（须先经 POST /v1/files/upload 上传）",
    )

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return normalize_required_text(value, "用户消息", max_chars=8000)

    @field_validator("session_id")
    @classmethod
    def _check_session_id(cls, value: Optional[str]) -> str:
        return _normalize_presave_session_id(value)


class ChatPresaveRetractRequest(BaseModel):
    """撤回一条尚未认领的 presave（导航指令走通后的清理）。"""

    session_id: Optional[str] = Field("default", description="会话 ID（多轮独立）")
    client_request_id: str = Field(
        ..., min_length=1, max_length=128, description="presave 时用的客户端请求 id"
    )

    @field_validator("session_id")
    @classmethod
    def _check_session_id(cls, value: Optional[str]) -> str:
        return _normalize_presave_session_id(value)


@router.post("/chat/presave")
def chat_presave(
    req: ChatPresaveRequest,
    principal: str = Depends(require_human_principal),
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> Dict[str, object]:
    _assert_chat_space(principal, req.session_id, space_id)
    _assert_session_active(principal, req.session_id)
    """发送时即时保存 user turn（Wave 3 P1(b)，Hughes 2026-12-09 12:39
    第 2 条原文验收：“用户发送消息后立即保存”）。

    Wave 2 的 FAIL：保存挂在 stream 处理器 + 身份校验之后，负载下两者
    都慢，发后 1 秒刷新即中断流式请求，user turn 从未到达后端，重启后
    无从读回。本端点是认证后的最小处理——只认 JWT（``require_human_
    principal``）、只校验附件归属、只写一行库（状态 pending），跳过慢速
    身份校验 lane（见 ``PROBE_EXEMPT_PATHS``）与模型栈预热；流式请求
    随后用同一 ``client_request_id`` 认领本轮、补 assistant 行。

    幂等：同一 ``client_request_id`` 重发返回已存轮次号，不写重复行——
    presave 遇 503 重试一次时靠它去重。写库失败按既有口径映射 503，
    不静默成功（前端重试/流内 P0-2 乐观保存仍是兜底）。
    """
    session_id = req.session_id or "default"
    history_principal = _resolve_history_principal(principal, session_id)
    store = get_conversation_store()
    try:
        validated_attachments = _validated_attachments(req, principal)
        turn_no = store.presave_user_turn(
            history_principal,
            req.message,
            client_request_id=req.client_request_id,
            owner_principal=principal,
            attachments=validated_attachments,
        )
    except ConversationStoreError as exc:
        mapped = _storage_http_error(exc)
        if mapped is not None:
            raise mapped from exc
        raise
    return {
        "session_id": session_id,
        "turn": turn_no,
        "status": "pending",
        "presaved": True,
        "client_request_id": req.client_request_id,
    }


@router.post("/chat/presave/retract")
def chat_presave_retract(
    req: ChatPresaveRetractRequest,
    principal: str = Depends(require_human_principal),
) -> Dict[str, object]:
    """撤回一条尚未认领的 presave。

    前端先 presave、随后导航指令走通（不走流式）时调用：删掉那条孤儿
    pending user 行，历史里不留一条没有回复的消息。只删 pending 行，
    已认领/已完成的轮次绝不动；没有可撤的行时如实返回
    ``retracted: False``，不是错误。
    """
    session_id = req.session_id or "default"
    history_principal = _resolve_history_principal(principal, session_id)
    store = get_conversation_store()
    try:
        retracted = store.retract_presaved_turn(
            history_principal, req.client_request_id
        )
    except ConversationStoreError as exc:
        mapped = _storage_http_error(exc)
        if mapped is not None:
            raise mapped from exc
        raise
    return {
        "session_id": session_id,
        "retracted": bool(retracted),
        "client_request_id": req.client_request_id,
    }


@router.post("/chat/stream")
def chat_stream(
    req: ChatRequest,
    principal: str = Depends(require_human_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> EventSourceResponse:
    _assert_chat_space(principal, req.session_id, space_id)
    _assert_session_active(principal, req.session_id)
    """流式对话（Server-Sent Events）。

    每个事件一行 ``data: {json}``：

    - ``{"type": "token", "content": "..."}``  逐 token
    - ``{"type": "tool", "name": ..., "args": ..., "output": ...}``  工具调用
    - ``{"type": "done", "turn": N, ...}``      结束帧（落盘/审计已完成）

    **预算/权限判定在建流之前完成**：拒绝时直接物理返回 ``402 budget_exceeded``
    / ``403 permission_denied``（JSON + ``X-Jarvis-Correlation-Id``），不会
    建立 ``text/event-stream``。只有建流之后才发生的兜底拒绝（等会话锁期间
    额度被别的会话用光）才用 ``done`` 帧的 ``status=denied`` + ``reason``
    表达 —— 那时 HTTP 状态已发出，改不了。

    重复提交（连点/重发）同样走幂等：后来者不会第二次调用模型，而是等首个
    流结束后重放同一份内容（结束帧带 ``deduplicated: true``）。
    """
    # Bounded stream admission (I/J v48): each chat stream pins a
    # producer thread, a 64-frame queue, the session turn lock and
    # a live model generation, with no concurrency bound.  Acquire
    # after authz asserts but before dedup/model work, so a full
    # pool fails fast 503 retryable without consuming the dedup
    # claim (a later retry can still execute exactly once) and
    # without touching the model.
    try:
        lease = acquire_stream_lease()
    except StreamAdmissionBusy:
        raise HTTPException(
            status_code=503,
            detail={"code": "chat_stream_busy", "retryable": True,
                    "message": "对话流连接已满，请稍后再试。"},
            headers={"Retry-After": "5"}) from None
    try:
        dedup_key, dedup_ttl = _dedup_token(
            principal, req, idempotency_key,
            space_id=_clean_space_id(space_id))
        dedup_entry, cached = _dedup_claim(dedup_key, dedup_ttl)
    except BaseException:
        lease.release()
        raise
    if cached is not None:
        async def _replay():
            for item in _replay_cached_stream(req, cached):
                yield item

        return EventSourceResponse(
            ManagedStream(_replay(), lease.release), sep="\n"
        )
    turn_prepared = False
    try:
        # 用量上限门禁（本轮 item 6）：到上限就 429 拦截，不建流、不调用模型。
        _enforce_takeover_dispatch_block(req)
        _enforce_usage_caps(req, principal)
        # P1-8：附件先校验（归属/存在性），再进生成；失败直接 422/404，不建流。
        validated_attachments = _validated_attachments(req, principal)
        # 第二季 V9：本轮路由分级（与非流式同口径，供记账落盘）。
        route_grade, _route_active = _route_decision(req, principal)
        assistant = _assistant_for(req, principal,
                                   space_id=_clean_space_id(space_id))
        # S3-3：本轮分级随调用下传，provider 据此决定是否带深度参数。
        assistant.route_grade = route_grade
        # 授权闸门必须在 build_knowledge_context / 建流之前：
        # 被拒绝的请求不该先做检索，更不该先拿到 200 + SSE 再被告知拒绝。
        preflight = getattr(assistant, "preflight_chat", None)
        if callable(preflight):
            denial = preflight(req.message)
            if denial is not None:
                raise _denial_http_error(denial)
            # 本轮 turn/correlation 已由 preflight 开好，生成器不能再开一轮。
            turn_prepared = True
        knowledge = build_knowledge_context(
            req.message,
            enabled=req.use_knowledge,
            principal=principal,
            space_id=_clean_space_id(space_id),
        )
        fewshot = _distill_fewshot_block(req, principal, route_grade, _route_active)
        # Wave 3 P1(b)：认领即时保存的 user turn——前端发送时已先调
        # POST /v1/chat/presave 落库（状态 pending）。同一
        # client_request_id 的轮次已在库时不再另开一轮、不再重复写
        # user 行；没有 presave（老客户端/直接调 stream）时走原 P0-2
        # 流内乐观保存。查库失败走既有 storage 映射（503），不静默
        # 认领失败后重复写 user 行。
        client_key = str(req.client_request_id or "").strip()
        if client_key and hasattr(assistant, "adopt_presaved_turn"):
            presaved_turn = get_conversation_store().find_presaved_turn(
                _resolve_history_principal(principal, req.session_id or "default"),
                client_key,
            )
            if presaved_turn is not None:
                assistant.adopt_presaved_turn(int(presaved_turn))
    except Exception as exc:
        _dedup_fail(dedup_entry)
        lease.release()
        mapped = _storage_http_error(exc) or _binding_http_error(exc)
        if mapped is not None:
            raise mapped from exc
        raise
    except BaseException:
        _dedup_fail(dedup_entry)
        lease.release()
        raise

    # 首个请求的最终结果；只有 completed 才会被缓存供重发复用。
    outcome: Dict[str, object] = {"payload": None}

    # 客户端断开时由消费端置位：生成线程据此停止消费、按「用户中断」收口。
    try:
        from ..ai.providers import TurnCancelToken

        cancel_token = TurnCancelToken()
    except BaseException:
        _dedup_fail(dedup_entry)
        lease.release()
        raise

    def event_stream():
        # 提示词注入必须覆盖整个惰性生成周期；生成器关闭时 finally 恢复原值。
        reply_chars = 0
        reply_text = ""
        finished = False
        usage_recorded = False
        storage_error: Optional[Exception] = None
        # 生成器本身没兜住、冒到网关层的异常：也必须补 done 帧，不能静默截断。
        unexpected_error: Optional[Exception] = None
        _begin_turn(assistant)
        meter = UsageMeter()
        try:
            # P0-2 乐观保存唯一权威在 jarvis 单管线 _run_turn（第七批分片A
            # 收敛）：授权后、生成前写 user turn（含 P1-8 附件，已认领
            # presave 轮次不重复写，拒绝轮不写）；写失败经生成器冒到下方
            # _STORAGE_ERRORS 走 storage_error 帧。网关不再直调预存，
            # 免双写面与兜底拒绝后预存标记串轮。
            with knowledge_prompt(assistant, knowledge), _fewshot_prompt(assistant, fewshot), _bot_prompt(assistant, getattr(assistant, "bot_row", None), req.message, principal):
                # 建流前已开轮（turn_prepared）时不能再开一轮；生成器内部仍
                # 会再授权一次，作为"等锁期间额度被用光"的兜底 —— 那次拒绝
                # 只能走 done 帧（SSE 已建立，HTTP 状态改不了）。
                stream_kwargs: Dict[str, object] = {}
                if turn_prepared and _accepts_kwarg(
                    assistant.chat_stream, "turn_prepared"
                ):
                    stream_kwargs["turn_prepared"] = True
                if _accepts_kwarg(assistant.chat_stream, "cancel_token"):
                    stream_kwargs["cancel_token"] = cancel_token
                if _accepts_kwarg(assistant.chat_stream, "attachments"):
                    stream_kwargs["attachments"] = validated_attachments
                stream = assistant.chat_stream(req.message, **stream_kwargs)
                while True:
                    # Starlette 每次 next() 可能在不同 context 执行，因此逐次
                    # 把 meter 挂到当前 context，provider 的 usage 才不会丢。
                    try:
                        with use_meter(meter):
                            item = next(stream)
                    except StopIteration:
                        break
                    if isinstance(item, dict):
                        # 工具调用事件：结构化透传（type/name/args/output）。
                        yield {"data": json.dumps(item, ensure_ascii=False)}
                    else:
                        reply_chars += len(str(item))
                        reply_text += str(item)
                        payload = {"type": "token", "content": item}
                        yield {"data": json.dumps(payload, ensure_ascii=False)}
            finished = True
        except _STORAGE_ERRORS as exc:
            # 落盘失败发生在最后一个 token 之后：若不发错误帧，客户端只会看到
            # 流被截断（静默失败）。这里明确告知"回复已生成但历史没保存"。
            storage_error = exc
        except Exception as exc:
            # 底层 SQLite 裸抛磁盘满/只读错误：同样走 SSE 错误帧，不静默截断。
            if is_storage_failure(exc):
                storage_error = exc
            else:
                # G+：真实异常必须在流里补 done（带中文文案与机器原因），
                # 否则用户只看到半截内容，永远不知道这不是完整回答。
                unexpected_error = exc
                logger.exception("chat stream failed unexpectedly")

        finally:
            _end_turn(assistant)
            # 记账必须放在 finally：客户端断开时生成器被关闭，走不到 finally
            # 之后的代码，但 provider 已经真实消耗了 token（且可能已上报 usage）。
            usage = snapshot(meter)
            # V9 分级输入（与非流式同口径）：记下本轮是否多步调用。
            if len(_session_prev_tool_use) > 512:
                _session_prev_tool_use.clear()
            _session_prev_tool_use[
                _session_key(principal, req.session_id or "default")
            ] = int(usage.get("calls") or 0) >= 2
            turn_status = (
                str(getattr(assistant, "last_turn_status", "") or "completed")
                if finished
                else "interrupted"
            )
            _record_routing_outcome(
                assistant, route_grade, _route_active,
                turn_status == "completed",
            )
            correlation_id = str(
                getattr(assistant, "last_turn_correlation_id", "") or ""
            )
            if turn_status in ("completed", "truncated"):
                # truncated 的 token 是真实消耗（内容也真实产出），照实记账；
                # 失败轮次仍然不记账。
                if usage["reported"]:
                    tokens_in = int(usage["tokens_in"])
                    tokens_out = int(usage["tokens_out"])
                    estimated = False
                else:
                    tokens_in = max(1, estimate_tokens(req.message))
                    tokens_out = max(1, estimate_tokens(reply_text))
                    estimated = True
                usage_recorded = _record_chat_usage(
                    assistant,
                    principal,
                    req,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    correlation_id=correlation_id,
                    estimated=estimated,
                    route_grade=route_grade,
                    reasoning=str(usage.get("reasoning") or ""),
                    tokens_cache_read=int(usage.get("tokens_cache_read") or 0) if not estimated else 0,
                    tokens_cache_write=int(usage.get("tokens_cache_write") or 0) if not estimated else 0,
                )
            elif (
                not finished
                and storage_error is not None
                and (usage["reported"] or reply_chars)
            ):
                # 回复已生成、只是历史没保存：token 是真实成本，照实记账。
                # 真正的生成异常不记账（失败轮次不得产生"已用量"假账）。
                if usage["reported"]:
                    tokens_in = int(usage["tokens_in"])
                    tokens_out = int(usage["tokens_out"])
                    estimated = False
                else:
                    tokens_in = max(1, estimate_tokens(req.message))
                    tokens_out = max(1, estimate_tokens(reply_text))
                    estimated = True
                usage_recorded = _record_chat_usage(
                    assistant,
                    principal,
                    req,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    correlation_id=correlation_id,
                    estimated=estimated,
                    route_grade=route_grade,
                    reasoning=str(usage.get("reasoning") or ""),
                    tokens_cache_read=int(usage.get("tokens_cache_read") or 0) if not estimated else 0,
                    tokens_cache_write=int(usage.get("tokens_cache_write") or 0) if not estimated else 0,
                )
        if _is_interrupted(cancel_token):
            # 客户端已断开：没有人接收，补帧会失败；审计已按 interrupted 落好。
            return
        if storage_error is not None:
            message = (
                str(storage_error)
                if isinstance(storage_error, _STORAGE_ERRORS)
                else describe_storage_failure(storage_error, "数据目录")
            )
            payload = {
                "type": "error",
                "code": "storage_unavailable",
                "message": message,
            }
            yield {"data": json.dumps(payload, ensure_ascii=False)}
            # G+：错误帧之后仍必须补 done，否则前端只看到"流结束了"却没有结论。
            yield {"data": json.dumps(_done_payload(req, assistant, knowledge, status='error', reason='storage_unavailable', error=message, usage_recorded=usage_recorded), ensure_ascii=False)}
            return
        if unexpected_error is not None:
            from ..ai.providers import technical_detail_for, user_facing_failure

            model = getattr(getattr(assistant, "provider", None), "model", None)
            failure_text = user_facing_failure(unexpected_error, model=model)
            reason = getattr(unexpected_error, "upstream_kind", None)
            done = _done_payload(
                req,
                assistant,
                knowledge,
                status="error",
                reason=reason if isinstance(reason, str) and reason else None,
                error=failure_text,
                usage_recorded=usage_recorded,
            )
            detail = technical_detail_for(unexpected_error)
            if detail:
                done["technical_detail"] = detail
            yield {"data": json.dumps(done, ensure_ascii=False)}
            return
        if not finished:
            return
        # 生成器耗尽时 chat_stream 已完成落盘 + 审计，先记用量再发结束帧。
        # 只有真实成功的轮次才记账：失败/拒绝不能产生"已用量"假账。
        turn_status = str(getattr(assistant, "last_turn_status", "") or "completed")
        turn_error = getattr(assistant, "last_turn_error", None)
        correlation_id = str(getattr(assistant, "last_turn_correlation_id", "") or "")
        # 发结束帧：status 让前端能区分成功/失败/拒绝，而不是把 200 + done
        # 当成成功。
        done = {
            "type": "done",
            "status": turn_status,
            "turn": assistant.turn,
            "session_id": req.session_id,
            "correlation_id": correlation_id,
            "usage_recorded": usage_recorded,
            "knowledge": public_metadata(knowledge),
            "structured": structure_reply(
                reply_text, sources=knowledge.get("sources") or []
            ).to_dict(),
        }
        if turn_status == "truncated":
            # 不能只靠 status：老客户端可能只认 done 就收尾，必须显式标出来。
            done["truncated"] = True
        fell_back_from = getattr(assistant.provider, "last_fell_back_from", None)
        if isinstance(fell_back_from, list) and fell_back_from:
            # 跨厂商切换必须可审计：写明"这一轮之前试过谁"。
            done["fell_back_from"] = [str(item) for item in fell_back_from]
        if turn_status != "completed":
            if not turn_error:
                # 技术细节只进日志；事件流里也必须是中性中文说明。
                from ..ai.providers import GENERATION_FAILURE_MESSAGE

                turn_error = GENERATION_FAILURE_MESSAGE
            done["error"] = str(turn_error)
            # 机器可读的失败原因（quota_exhausted / key_revoked / ...）：
            # 文案是中性化的，前端没法从 error 里重新分类；不带它，"去充值"
            # 就会被笼统的"请求失败"盖掉。
            turn_reason = getattr(assistant, "last_turn_reason", None)
            if isinstance(turn_reason, str) and turn_reason:
                done["reason"] = turn_reason
            # 上游原文只进可展开的「技术详情」（已脱敏、≤120 字）。
            turn_detail = getattr(assistant, "last_turn_technical_detail", None)
            if isinstance(turn_detail, str) and turn_detail:
                done["technical_detail"] = turn_detail
        if turn_status == "completed":
            # 真实模型这一轮成功了：把“已验证”回写到模型配置，模型列表
            # 不再显示“未测试”。Mock/failover 由 helper 内部排除。
            _mark_served_model_verified(assistant, principal)
            # 只有成功轮次才把完整内容缓存给重发请求复用。
            outcome["payload"] = {
                "reply": reply_text,
                "status": turn_status,
                "turn": assistant.turn,
                "correlation_id": correlation_id,
                "usage_recorded": usage_recorded,
                "knowledge": public_metadata(knowledge),
            }
        yield {"data": json.dumps(done, ensure_ascii=False)}

    def serialized_stream():
        # 与 /v1/chat 一致：整轮（含 done 帧与记账）占用会话锁，避免两个标签页
        # 并发写同一 session 时轮次号/历史互相覆盖。客户端断开时 yield from
        # 会把 close 透传给内层生成器，finally 中的记账仍会执行。
        try:
            turn_guard = (
                assistant.serialized_turn(cancel_token=cancel_token)
                if _accepts_kwarg(assistant.serialized_turn, "cancel_token")
                else assistant.serialized_turn()
            )
            with turn_guard:
                yield from event_stream()
        finally:
            payload = outcome.get("payload")
            if isinstance(payload, dict):
                _dedup_complete(dedup_entry, payload)
            else:
                _dedup_fail(dedup_entry)

    # 帧层 sse-starlette（BSD-3）：sep="\n" 保旧帧字节形状
    # ``data: {json}\n\n``；断连由其 task group 取消消费端，
    # _stream_with_cancel 的 finally 置位 cancel_token 收口。
    # Admission lease (v48): ManagedStream cleanup fires on
    # disconnect/end/unstarted-close, but DeferredLeaseRelease
    # holds the slot until the producer thread truly ends, so
    # abandoned producers cannot accumulate past the cap; a stream
    # closed before its first frame (producer never started)
    # releases immediately instead of leaking.
    # Never-started close must also fail the dedup claim: the
    # serialized generator's finally will never run, and a
    # duplicate would otherwise wait out the full dedup deadline
    # for a stream that never executed.
    guard = DeferredLeaseRelease(
        lease, on_never_started=lambda: _dedup_fail(dedup_entry))
    try:
        return EventSourceResponse(
            ManagedStream(
                _stream_with_cancel(
                    serialized_stream(), cancel_token,
                    on_worker_started=guard.worker_started,
                    on_worker_done=guard.worker_done),
                guard.cleanup),
            sep="\n",
        )
    except BaseException:
        _dedup_fail(dedup_entry)
        lease.release()
        raise


def _readable_session_owners(context: AccountContext) -> Tuple[str, ...]:
    """本次请求可读的会话归属主体：根覆盖整棵子树，成员只有自己。"""
    return tuple(context.subtree) if context.is_root else (context.principal,)


def _session_owner_candidate_for_read(
    context: AccountContext, session_id: str
) -> Tuple[Optional[str], Optional[str]]:
    """(owner, history_principal candidate) in one has_rows walk.

    The HTTP history face passes the candidate into read_history
    so it does not repeat the same has_rows resolution
    (database-7cc438cf229b); candidate is None when the live
    instance matched (resolution still needed) or no owner.
    """
    owners = _readable_session_owners(context)
    with _sessions_lock:
        live_keys = set(_sessions)
    for owner in owners:
        if _session_key(owner, session_id) in live_keys:
            return owner, None
    store = get_conversation_store()
    for owner in owners:
        for candidate in _history_principal_candidates(owner, session_id):
            if store.has_rows(candidate):
                return owner, candidate
    return None, None


def _session_owner_for_read(
    context: AccountContext, session_id: str
) -> Optional[str]:
    """解析该会话实际归属的**可读**主体；不可读与不存在一律返回 ``None``。

    返回值只用于选择读取的数据，不得据此改变"无权 / 不存在"的响应形状：
    两者必须继续走同一个中性 404（或同一个空历史），否则就成了存在性探针。
    """
    # 先看进程内活跃实例：否则会出现"活跃=404、只落盘=200"的第二种口径
    # (in _session_owner_candidate_for_read, the single walk).
    return _session_owner_candidate_for_read(context, session_id)[0]


def _neutral_not_found() -> HTTPException:
    return deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def _session_space_id(session_id: str, owner: Optional[str],
                      *, backfill: bool = True) -> str:
    """会话的服务端 Space 归属：chat_sessions.space_id 真列优先，
    工作台会话回落员工 binding（不靠客户端自报）。"""
    conv = get_conversation_store()
    if backfill:
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:  # noqa: BLE001 - 回落 binding 判定
            pass
    try:
        row = conv.get_chat_session(str(session_id or "default"), owner)
    except Exception:  # noqa: BLE001
        row = None
    space_id = str((row or {}).get("space_id") or "").strip()
    if space_id:
        return space_id
    bot_id = _workbench_bot_id(session_id)
    if bot_id:
        try:
            from ..company_space import get_company_space_store
            binding = get_company_space_store().bot_binding(bot_id)
            return str((binding or {}).get("space_id") or "").strip()
        except Exception:  # noqa: BLE001 - 判定故障按无归属走账号门
            return ""
    return ""


def _session_space_denied(context: AccountContext, session_id: str,
                          owner: Optional[str], *,
                          backfill: bool = True) -> bool:
    """chat 读面实体成员门（十五批）：space-bound 会话非 root
    调用者须本人是该 Space 成员——owner 本人被移出、省略或自报
    正确 space_id 都不绕门（space_guard.entity_space_member_ok
    单权威）；root/无 Space 会话口径不变。"""
    # Root is unlimited in entity_space_member_ok; short-circuit
    # before _session_space_id so listing/searching at scale does
    # not pay a get_chat_session judgement per session/row for a
    # verdict that cannot deny (database-90ba6bd17436: 1000-row
    # session list p50 10.8s at 1000 sessions/500k rows).
    if context.is_root is True:
        return False
    from .space_guard import entity_space_member_ok
    return not entity_space_member_ok(
        context.principal,
        _session_space_id(session_id, owner, backfill=backfill),
        is_root=context.is_root)


def _empty_history_payload(
    session_id: str, principal: str, limit: Optional[int], offset: int
) -> Dict[str, object]:
    """无权或不存在时的空历史（不读取、不判断对方是否存在）。"""
    return {
        "session_id": session_id,
        "history": [],
        "count": 0,
        "total": 0,
        "has_more": False,
        "limit": limit,
        "offset": max(0, int(offset or 0)),
        "user_id": principal,
        "profile_principal": f"user-{principal}",
    }


@router.get("/chat/stats")
def chat_stats(
    session_id: str = "default",
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    owner = _session_owner_for_read(context, session_id)
    if owner is not None and _session_space_denied(
            context, session_id, owner):
        owner = None
    if owner is None:
        if context.standalone:
            # 单账号老部署没有"别人的会话"，保留旧语义（默认会话可空统计）。
            return get_assistant(
                session_id, context.principal, key_scope=key_scope_for(context)
            ).stats()
        raise _neutral_not_found()
    if owner != context.principal:
        # 根读下级会话时只读统计，不构造下级的 assistant：避免 root 的
        # key_scope 改写下级实例的 provider 绑定（读操作不该有写副作用）。
        history_principal = _resolve_history_principal(owner, session_id)
        store = get_conversation_store()
        return {
            "principal": history_principal,
            "provider": None,
            "model": None,
            "turn": store.get_last_turn(history_principal),
            "history_messages": store.load_page(history_principal)["total"],
        }
    return get_assistant(
        session_id, context.principal, key_scope=key_scope_for(context)
    ).stats()


def _list_sessions_in_scope(
    context: AccountContext, limit: Optional[int], offset: int
) -> Tuple[Dict[str, object], Dict[str, str]]:
    """按可读范围聚合会话列表，并给出 会话 -> 归属主体 映射。

    根账号合并整棵子树（子会话仍用裸 session_id，``users`` 标出归属）；
    成员只列自己。同名会话在多个账号下出现时保留先出现者的归属，列表本身
    仍只有一条，避免分页出现重复项。
    """
    mapping: Dict[str, str] = {}
    for owner in _readable_session_owners(context):
        for session_id in list_sessions(
            owner,
            known_principals=list(context.subtree),
            allow_legacy=context.is_root and owner == context.principal,
        ):
            mapping.setdefault(session_id, owner)
    session_ids = sorted(mapping)
    total = len(session_ids)
    start = max(0, int(offset or 0))
    page_ids = (
        session_ids[start:]
        if limit is None
        else session_ids[start:start + max(0, int(limit))]
    )
    return {
        "sessions": page_ids,
        "total": total,
        "has_more": start + len(page_ids) < total,
        "limit": limit,
        "offset": start,
    }, {session_id: mapping[session_id] for session_id in page_ids}


@router.get("/chat/sessions")
def chat_sessions(
    limit: Optional[int] = Query(
        None,
        ge=1,
        le=1000,
        description="本页会话数；省略=全量（旧客户端兼容）。前端默认 50。",
    ),
    offset: int = Query(0, ge=0, description="跳过多少条（按稳定字母序）"),
    space_id: Optional[str] = Query(default=None, max_length=128, description="realfix2-B：chat_sessions.space_id 真列过滤"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """列出当前主体可读的会话。

    ``users`` 给出 会话→主体 归属：成员恒为自己；根账号会看到子树里的会话
    并在这里标出它实际属于哪个账号。归属是服务端派生事实，不接受客户端声明。
    """
    offset = query_offset(offset)
    space_id = _clean_space_id(space_id)
    if space_id:
        from ..company_space import get_company_space_store
        from .space_guard import space_principals
        owners = space_principals(context)
        store = get_company_space_store()
        if not store.get_space(space_id, owners):
            raise HTTPException(404, detail={"code": "company_or_space_not_found", "message": "找不到该 Space"})
        # realfix2-B 真列过滤：先回填存量 NULL（幂等），再按
        # chat_sessions.space_id 取裸会话 id，与账号可读范围求交
        # （owner 范围仍是第一道门，space 列是第二道）。
        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:
            pass
        in_space = {row["bare_session_id"]
                    for row in conv.list_chat_sessions(space_id=space_id)}
    else:
        in_space = None
        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:
            pass
    # 十五批：列表/标题/计数先过实体成员门再分页——被移出成员
    # owner 本人的 space-bound 会话不进列表（省略 space_id 同样）。
    page, users = _list_sessions_in_scope(context, None, 0)
    keep = [sid for sid in page["sessions"]
            if (in_space is None or sid in in_space)
            and not _session_space_denied(
                context, sid, users.get(sid), backfill=False)]
    total = len(keep)
    sliced = keep[offset: offset + limit] if limit else keep[offset:]
    page = {"sessions": sliced, "total": total,
            "has_more": offset + len(sliced) < total, "offset": offset}
    users = {sid: users[sid] for sid in sliced if sid in users}
    sessions = page["sessions"]
    # Bulk titles (database-90ba6bd17436): one page, two queries,
    # not 50x get_chat_session+load(1) judgements.
    # Bulk key resolution (database-93f7294584b1): resolving
    # each page session paid one has_rows seek per candidate
    # (50 cold seeks on the first list); one bulk probe over
    # every candidate picks the identical key per session.
    # Stub stores without the bulk face keep the per-key path.
    _candidates = {
        session_id: _history_principal_candidates(
            users.get(session_id), session_id)
        for session_id in sessions
    }
    _bulk_probe = getattr(
        get_conversation_store(), "has_rows_bulk", None)
    if callable(_bulk_probe) and all(_candidates.values()):
        _present = _bulk_probe(
            [c for cands in _candidates.values() for c in cands])
        _title_keys = {
            session_id: next(
                (c for c in cands if c in _present), cands[0])
            for session_id, cands in _candidates.items()
        }
    else:
        _title_keys = {
            session_id: _resolve_history_principal(
                users.get(session_id), session_id)
            for session_id in sessions
        }
    try:
        _bulk = get_conversation_store().session_titles_bulk(
            list(_title_keys.values()))
        titles = {
            session_id: _bulk.get(_title_keys[session_id], "")
            for session_id in sessions
        }
    except Exception:  # noqa: BLE001 - 标题批量失败回落逐个
        titles = {
            session_id: session_title(session_id, users.get(session_id))
            for session_id in sessions
        }
    # Hermes lifecycle fields (additive; old clients ignore them).
    # Reuse the titles resolve (database-e86ada291c35): resolving
    # the same page twice was 50 extra has_rows walks per list
    # request and cannot pick a different key within one request.
    lifecycle: Dict[str, str] = {}
    try:
        conv = get_conversation_store()
        by_key = conv.session_lifecycle_statuses(
            list(_title_keys.values()))
        lifecycle = {
            session_id: by_key.get(_title_keys[session_id], "active")
            for session_id in sessions
        }
    except Exception:  # noqa: BLE001 - 生命周期字段不拖垮列表
        lifecycle = {}
    return {
        "sessions": sessions,
        "titles": titles,
        "lifecycle": lifecycle,
        "count": len(sessions),
        "total": page["total"],
        "has_more": page["has_more"],
        "limit": limit,
        "offset": page["offset"],
        "users": users,
    }


def read_history(
    session_id: str = "default",
    principal: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
    page_size: Optional[int] = None,
    before: Optional[int] = None,
    around_seq: Optional[int] = None,
    history_principal: Optional[str] = None,
) -> Dict[str, object]:
    """从持久化 store 读取某会话的历史（按主体+会话复合隔离）。

    新旧键都兼容：优先当前键 ``jarvis-{principal}-{session}``，根主体在
    新键无数据时回落到 0.1.0 的 ``jarvis-{session}``。

    ``offset`` 从**最近一条**往前数：``limit=200&offset=0`` 是最新 200 条，
    "加载更早"传 ``offset=已加载条数``。省略 ``limit`` 时保持旧的全量语义。

    ``profile_principal`` 单独给出该会话读写的画像主体：有主体时恒为
    ``user-{principal}``（跨会话共享）。
    """
    # One store fetch per read (database-7cc438cf229b): each
    # get_conversation_store() is an observed/logged call, and
    # the mount path fetched it four times per history read.
    store = get_conversation_store()
    if history_principal is None:
        history_principal = _resolve_history_principal(
            principal, session_id, store=store)
    profile_principal = f"user-{principal}" if principal else history_principal
    # 历史路径登记 ChatSession 实体（老会话首次读历史即补实体；
    # 已归档会话登记不取消归档，见 store 口径）。
    _register_chat_session(
        session_id, principal, history_principal=history_principal,
        store=store)
    if page_size is not None or before is not None or around_seq is not None:
        # Rakazo message-pages core (upstream ThreadMessagePage);
        # legacy history/total/has_more derive from the same page.
        bot_id = (session_id[len("workbench-"):]
                  if session_id.startswith("workbench-") else None)
        page = store.load_message_page(
            history_principal, session_id,
            page_size=page_size or 50, before=before,
            around_seq=around_seq, bot_id=bot_id)
        return {
            "session_id": session_id,
            "title": session_title(
                session_id, principal,
                history_principal=history_principal, store=store),
            "threadId": page["threadId"],
            "messages": page["messages"],
            "olderCursor": page["olderCursor"],
            **({"coveredThroughSeq": page["coveredThroughSeq"]}
               if "coveredThroughSeq" in page else {}),
            "history": page["history"],
            "count": len(page["history"]),
            "total": page["total"],
            "has_more": page["has_more"],
            "limit": page_size,
            "offset": offset,
            "user_id": principal,
            "profile_principal": profile_principal,
        }
    page = store.load_page(
        history_principal, limit=limit, offset=offset
    )
    return {
        "session_id": session_id,
        "title": session_title(
            session_id, principal,
            history_principal=history_principal, store=store),
        "history": page["history"],
        "count": len(page["history"]),
        "total": page["total"],
        "has_more": page["has_more"],
        "limit": limit,
        "offset": page["offset"],
        "user_id": principal,
        "profile_principal": profile_principal,
    }


@router.get("/chat/history")
def chat_history(
    session_id: str = "default",
    limit: Optional[int] = Query(
        None, ge=1, le=2000,
        description="本页消息数（从最近一条往前）；省略=全量（旧客户端兼容）",
    ),
    offset: int = Query(0, ge=0, description="从最近一条往前跳过多少条消息"),
    page_size: Optional[int] = Query(
        None, ge=1, le=200,
        description="Rakazo message-pages 页大小；给了走上游游标分页"),
    before: Optional[int] = Query(
        None, ge=0, description="上游 olderCursor：只取 seq 更早的消息"),
    around_seq: Optional[int] = Query(
        None, ge=0, description="上游 around：以该 seq 为中心半窗"),
    space_id: Optional[str] = Query(default=None, max_length=128, description="realfix2-B：会话须属该 Space，否则中性 404"),
    context: AccountContext = Depends(require_account_principal),
) -> JSONResponse:
    """返回某会话的历史消息（按可读范围读，跨后端重启有效）。

    无权与不存在必须**完全同形**：账号树里省略 ``limit`` 时一律中性 404；
    显式分页（控制台首屏）则一律返回空历史。两个分支都不依赖"该名字是否
    属于别人"，所以无法据此探测会话是否存在。
    """
    offset = query_offset(offset)
    owner, history_candidate = _session_owner_candidate_for_read(
        context, session_id)
    space_id = _clean_space_id(space_id)
    # 十五批：实体成员门与自报无关——被移出成员 owner 本人省略
    # 或自报正确 space_id 都与不存在同形（404/空历史）。
    if owner is not None and _session_space_denied(
            context, session_id, owner):
        owner = None
        history_candidate = None
    if space_id and owner is not None:
        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:
            pass
        row = conv.get_chat_session(session_id, owner)
        if row is None or row.get("space_id") != space_id:
            raise _neutral_not_found()
    if owner is None:
        if context.standalone or limit is not None or page_size is not None:
            return JSONResponse(content=_empty_history_payload(
                session_id, context.principal, limit, offset
            ))
        raise _neutral_not_found()
    # Direct JSONResponse (database-a05b79bc5eea): the payload
    # is already plain JSON types (judged stored rows + TS
    # message skeletons), so FastAPI's jsonable_encoder walk
    # over 400 row dicts per read (~7ms local, mount x20) was
    # pure re-judgement of values that cannot be anything
    # else. Wire shape/bytes are the encoder's own output.
    return JSONResponse(content=read_history(
        session_id, owner, limit=limit, offset=offset,
        page_size=page_size, before=before,
        around_seq=around_seq,
        history_principal=history_candidate))


def _search_in_scope(
    context: AccountContext, q: str, limit: int, offset: int
) -> Dict[str, object]:
    """在当前可读范围内搜索；根账号合并子树并标出每条结果的归属。"""
    owners = _readable_session_owners(context)
    store = get_conversation_store()
    # Internal window (database-93dee95f89a3): limit here is
    # the gateway fetch window, already bounded by the route
    # (page <=200) or the filtered-fetch cap (100000); clamping
    # it to 200 forced deep pages to re-scan the hit set once
    # per 200 rows and truncated merged search at 200/owner.
    limit = (max(1, min(100000, limit)) if type(limit) is int
             else search_limit(limit, default=20, high=200))
    offset = query_offset(offset)
    if len(owners) == 1:
        extra = {"_limit_cap": limit} if limit > 200 else {}
        return store.search(
            owners[0],
            q,
            limit=limit,
            offset=offset,
            known_principals=context.subtree,
            **extra,
        )
    merged: List[Dict[str, object]] = []
    totals = 0
    ready = True
    degraded = False
    indexed = 0
    index_total = 0
    notices: List[str] = []
    modes: List[str] = []
    # One search per owner per request, window offset+limit:
    # a deep merged page can draw every row from one owner, so
    # the old 200/owner cap both truncated deep pages and (via
    # the gateway page loop) re-ran every owner's scan per
    # 200-row slice (database-93dee95f89a3).
    window = offset + limit
    for owner in owners:
        extra = {"_limit_cap": window} if window > 200 else {}
        result = store.search(
            owner,
            q,
            limit=window,
            offset=0,
            known_principals=context.subtree,
            **extra,
        )
        # search-check-e: store verdict refill judged (search_value);
        # garbage totals crashed int(), "false" read ready/degraded,
        # container notice/mode/rows rode secret reprs out.
        if type(result) is not dict:
            ready = False
            continue
        totals += search_count(result.get("total"))
        ready = ready and search_flag(result.get("ready", True)) \
            if "ready" in result else ready
        degraded = degraded or search_flag(result.get("degraded"))
        indexed += search_count(result.get("indexed"))
        index_total += search_count(result.get("index_total"))
        notice = search_text_or_empty(result.get("notice"))
        if notice:
            notices.append(notice)
        mode = search_text_or_empty(result.get("mode"), 64)
        if mode:
            modes.append(mode)
        rows = result.get("results")
        if type(rows) in (list, tuple):
            for item in list(rows)[:window]:
                judged = search_hit_row(item, owner)
                if judged is not None:
                    merged.append(judged)
    merged.sort(key=lambda item: item["created_at"], reverse=True)
    page = merged[offset:offset + limit]
    return {
        "results": page,
        "count": len(page),
        "total": totals,
        "has_more": offset + len(page) < totals,
        "limit": limit,
        "offset": offset,
        "mode": "+".join(dict.fromkeys(modes)) or "merged",
        "degraded": degraded,
        "ready": ready,
        "indexed": indexed,
        "index_total": index_total,
        "notice": notices[0] if notices else "",
    }


@router.get("/sessions/search")
def search_sessions(
    q: str = Query(..., min_length=1, max_length=200, description="搜索词（中文子串可直接搜）"),
    limit: int = Query(20, ge=1, le=200, description="本页结果数"),
    offset: int = Query(0, ge=0, description="跳过多少条结果"),
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """在当前账号可读的会话历史里全文搜索。

    * 中文按 2 字及以上子串命中（CJK bigram 索引）；
    * 索引建立中会返回 ``ready=false`` 与进度 ``indexed/index_total``，
      结果可能不完整；
    * FTS5 不可用或单字查询时降级为逐行扫描，``degraded=true`` 且
      ``notice`` 会明确写「搜索变慢」——绝不静默变慢。

    根账号合并子树搜索；每条结果的 ``account`` 标出它属于哪个账号。
    """
    offset = query_offset(offset)
    space_id = _clean_space_id(space_id)
    allowed = None
    if space_id:
        # fullaudit-F3：搜索结果只留该 Space 会话（此前参数被忽略，
        # 乙公司对话 snippet 会泄入甲上下文）。
        from .space_guard import space_bot_ids_owned
        bot_ids = space_bot_ids_owned(context, space_id)
        allowed = {f"workbench-{b}" for b in bot_ids}
        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:
            pass
        allowed |= {row["bare_session_id"]
                    for row in conv.list_chat_sessions(space_id=space_id)}
    else:
        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:
            pass
    # 十五批：snippet/total 先过实体成员门再分页——被移出成员
    # owner 本人的 space-bound 会话不进结果与计数（省略同然）。
    # database-90ba6bd17436 有界拉取：旧实现为过门分页拉满整个
    # 命中集（上限 100000 行）再切片，500k 行全命中时单次搜索
    # 要发 500 页 store 查询——会话规模基线（1000 会话/500k 行）
    # 证明这条路必爆。现只拉到本页窗口（offset+limit 条门内
    # 结果）填满或命中集耗尽为止；total 在耗尽时是门内精确数，
    # 未耗尽时 = store 命中总数减已见被门过滤数（无过滤时即
    # 精确总数，被过滤行只会让它偏大、绝不泄漏被过滤内容）。
    # No-filter fast path (database-93dee95f89a3): root caller
    # without space_id can never be filtered (_session_space_
    # denied short-circuits root, allowed is None), so one
    # search at the exact offset/limit replaces the page loop
    # that re-scanned the 500k hit set once per 200 rows on
    # deep pages (offset 10000 = 51 scans; merged = 51 x
    # owners). Filtered callers keep the bounded loop below.
    if allowed is None and context.is_root is True:
        direct = _search_in_scope(context, q, limit, offset)
        if type(direct) is dict:
            rows = direct.get("results")
            direct["results"] = (
                list(rows)[:limit]
                if type(rows) in (list, tuple) else [])
            direct["count"] = len(direct["results"])
            direct["total"] = search_count(direct.get("total"))
            direct["has_more"] = (
                offset + direct["count"] < direct["total"])
            direct["offset"] = offset
            direct["limit"] = limit
            direct["query"] = q
            return direct
    kept: List[Dict[str, object]] = []
    result: Dict[str, object] = {}
    fetched = 0
    filtered_out = 0
    store_total = 0
    exhausted = False
    chunk = 200
    while fetched < 100000 and len(kept) < offset + limit:
        # Filtered deep page: fetch the whole remaining window
        # in one search (growing geometrically if the gate
        # filters most rows) instead of re-scanning per 200.
        needed = offset + limit - len(kept)
        chunk = min(100000 - fetched, max(chunk, needed))
        page = _search_in_scope(context, q, chunk, fetched)
        if type(page) is not dict:
            exhausted = True
            break
        if not result:
            result = page
        store_total = search_count(page.get("total"))
        raw_rows = page.get("results")
        rows = list(raw_rows)[:chunk] if type(raw_rows) in (list, tuple) else []
        for r in rows:
            if type(r) is not dict:
                filtered_out += 1
                continue
            sid = search_text_or_empty(r.get("session_id"))
            if not sid:
                filtered_out += 1
                continue
            if allowed is not None and sid not in allowed:
                filtered_out += 1
                continue
            owner = search_text_or_empty(r.get("account")) \
                or context.principal
            if _session_space_denied(context, sid, owner,
                                     backfill=False):
                filtered_out += 1
                continue
            kept.append(r)
        fetched += len(rows)
        chunk = min(100000, chunk * 2)
        if not rows or fetched >= store_total:
            exhausted = True
            break
    result["results"] = kept[offset:offset + limit]
    result["count"] = len(result["results"])
    result["total"] = (
        len(kept) if exhausted
        else max(len(kept), store_total - filtered_out))
    result["has_more"] = offset + result["count"] < result["total"]
    result["offset"] = offset
    result["limit"] = limit
    if space_id:
        result["space_id"] = space_id
    result["query"] = q
    return result


@router.delete("/chat/sessions/{session_id}")
def chat_delete_session(
    session_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """删除**自己的**会话（清空历史 + 移除实例）；别人的会话按不存在处理（404）。"""
    _assert_chat_space(context.principal, session_id, space_id)
    if not delete_session(session_id, context.principal):
        raise _neutral_not_found()
    return {"session_id": session_id, "deleted": True}


class RenameSessionRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=64, description="新的会话标题")


@router.patch("/chat/sessions/{session_id}")
def chat_rename_session(
    session_id: str,
    body: RenameSessionRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    _assert_chat_space(context.principal, session_id, space_id)
    """给**自己的**会话改名（只改展示标题，不动历史）。

    别人的会话与不存在的会话一律按不存在处理（404），不创建空会话。
    """
    try:
        renamed = rename_session(session_id, body.title, context.principal)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not renamed:
        raise _neutral_not_found()
    return {
        "session_id": session_id,
        "title": session_title(session_id, context.principal),
        "renamed": True,
    }


class EndSessionRequest(BaseModel):
    reason: str = Field(
        default="user_ended", max_length=128,
        description="结束原因（Hermes end_reason，服务端清洗）")


@router.post("/chat/sessions/{session_id}/end")
def chat_end_session(
    session_id: str,
    body: Optional[EndSessionRequest] = None,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """结束**自己的**会话（Hermes lifecycle 终态，幂等）。

    唯一实现是 conversation_store.end_session；本路由只做归属
    解析与中性 404。ended 后发送由 _assert_session_active 409
    拒绝。未知/他人/跨 Space 会话按不存在处理，不创建空会话。
    """
    _assert_chat_space(context.principal, session_id, space_id)
    store = get_conversation_store()
    history_principal = _resolve_history_principal(
        context.principal, session_id)
    known = store.has_rows(history_principal) or (
        store.get_chat_session(history_principal) is not None)
    if not known:
        raise _neutral_not_found()
    _register_chat_session(session_id, context.principal,
                           space_id=_clean_space_id(space_id))
    from ..ai.conversation_store import (
        ChatSessionSpaceMismatch,
        ConversationStoreError,
    )
    try:
        row = store.end_session(
            history_principal,
            (body.reason if body else "") or "user_ended",
            space_id=_clean_space_id(space_id))
    except (ChatSessionSpaceMismatch, ConversationStoreError) as exc:
        raise _neutral_not_found() from exc
    return {
        "session_id": session_id,
        "lifecycle": str(row.get("lifecycle_status") or "ended"),
        "ended": True,
        "end_reason": str(row.get("end_reason") or ""),
        "ended_at": row.get("ended_at") or 0,
    }


# ─── fe10/buttons：会话压缩 / 撤回上一轮（七对象 A 类最小后端补齐）───
# 此前无 compact/undo 路由（第九批登记）。压缩复用既有摘要权威
# summarize_overflow（非破坏：历史行保留供查看/导出/搜索，只把
# 最近 keep_messages 条之外的消息折进持久化摘要，下轮上下文经
# get_summary 注入）；撤回删最后一轮行 + FTS + 摘要污染重建，
# 并驱逐内存 assistant 实例使下轮按新历史重建。两者都只动
# **自己的**会话：账号归属第一道门（复合键命中才算存在），
# 带 space_id 时 _assert_chat_space 第二道门；别人的/不存在的/
# 跨 Space 的一律中性 404 同形，不可探测。


class CompactSessionRequest(BaseModel):
    keep_messages: int = Field(
        12, ge=2, le=240,
        description="保留最近多少条不折叠（默认 12 条≈最近 6 轮，与上下文保留轮数对齐）",
    )


def _own_history_principal(principal: str, session_id: str) -> str:
    """自己的会话才返回历史主体；无落盘行一律中性 404。"""
    store = get_conversation_store()
    for candidate in _history_principal_candidates(principal, session_id):
        if store.has_rows(candidate):
            return candidate
    raise _neutral_not_found()


def _evict_session_instance(session_id: str, principal: str) -> None:
    """驱逐内存 assistant（撤回后下轮按新历史重建）；不动落盘历史。"""
    key = _session_key(principal, session_id)
    with _sessions_lock:
        assistant = _sessions.pop(key, None)
        _session_users.pop(key, None)
        _session_last_used.pop(key, None)
    if assistant is not None:
        closer = getattr(assistant, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:  # noqa: BLE001 - 关闭失败不否决撤回
                pass


@router.post("/chat/sessions/{session_id}/compact")
def chat_compact_session(
    session_id: str,
    body: Optional[CompactSessionRequest] = None,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """压缩**自己的**会话上下文：更早消息折进持久化摘要。

    历史行不删（查看/导出/搜索不变）；folded=0 表示已在保留窗口内、
    无需压缩（如实返回，不冒充已压缩）。
    """
    _assert_chat_space(context.principal, session_id, space_id)
    history_principal = _own_history_principal(context.principal, session_id)
    keep = body.keep_messages if body is not None else 12
    store = get_conversation_store()
    try:
        folded = store.summarize_overflow(history_principal, keep)
    except Exception as exc:  # noqa: BLE001
        mapped = _storage_http_error(exc)
        if mapped is not None:
            raise mapped from exc
        raise
    return {
        "session_id": session_id,
        "compacted": folded > 0,
        "folded": folded,
        "keep_messages": keep,
        "total_messages": store.message_count(history_principal),
        "summary_chars": len(store.get_summary(history_principal)),
    }


@router.post("/chat/sessions/{session_id}/undo-last")
def chat_undo_last_turn(
    session_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, object]:
    """撤回**自己的**会话最后一轮问答（历史+上下文）。

    工具副作用、审计与用量不在撤回范围；响应明示 scope。
    """
    _assert_chat_space(context.principal, session_id, space_id)
    history_principal = _own_history_principal(context.principal, session_id)
    store = get_conversation_store()
    try:
        result = store.delete_last_turn(history_principal)
    except Exception as exc:  # noqa: BLE001
        mapped = _storage_http_error(exc)
        if mapped is not None:
            raise mapped from exc
        raise
    if result is None:
        raise _neutral_not_found()
    _evict_session_instance(session_id, context.principal)
    return {
        "session_id": session_id,
        "undone": True,
        "turn": result["turn"],
        "removed": result["removed"],
        "remaining": result["remaining"],
        "summary_reset": result["summary_reset"],
        "scope": "conversation_history_only",
    }
