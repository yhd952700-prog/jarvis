"""工具输出上下文压缩单一权威（headroom 裁剪式 library 集成，2026-12-20）。

背景与实测（headroom-poc-20261220/REPORT.md，headroom-ai==0.46.0，
Apache-2.0）：headroom 只对两类内容真有效——结构化工具输出 JSON
（agent-lossless 省 66.9% 且可证无损）与日志（default/no-ml 省
99.5%，但带 Retrieve hash 取回标记、原文靠缓存）；散文/代码默认
管线 0% 不压。本模块据此只压这两类，其余原样直通：

* JSON → ``mode="agent"`` 无损模式；``lossless`` 不为 True、膨胀或
  引擎任何失败一律回退原文，绝不把有损版冒充无损。
* 日志 → ``kompress_model="disabled"`` 普通模式（无 ML）；原文由
  JARVIS 自己按 (space_id, token) 存（TTL + 容量上限），压缩文本里
  headroom 的 Retrieve hash 标记一律替换为 JARVIS 自己的取回标记，
  取回按 Space 成员门校验、非成员中立失败（与不存在同形），跨
  Space 绝不串数据。无 Space 上下文时不做有损日志压缩（fail-closed，
  回到调用方原截断兜底）。
* 散文/代码/普通聊天不压；小于阈值直通。

裁剪审（实测 0.46.0）：``import headroom`` 的 compress 管线会连带
import proxy/providers/telemetry 子包（observability.metrics 直接
import proxy.savings_attribution），整包 600 文件含 copilot 凭证面/
dashboard/tray。集成时在 import 前装 stub finder：proxy/providers/
telemetry/dashboard/tray/cli/memory 及任何 copilot 模块只得到空
stub，真代码永不执行（压缩结果与未裁剪逐字一致，见
docs/compliance/headroom-trim-audit-20261220.md）。proxy/wrap/MCP
位否决，不作第二模型网关。

离线写死：import 前强制 HEADROOM_OFFLINE=1、HEADROOM_BEACON=off、
HEADROOM_TELEMETRY=off、DO_NOT_TRACK=1（beacon 默认开，必须写死
关），另 HEADROOM_STATELESS=1 + workspace/config 目录指向 JARVIS
自有隔离目录——headroom 自身 CCR 全局缓存（默认 ~/.headroom/
ccr_store.db，跨 Space 泄漏面）实测在 stateless 下零落盘，原文只
进本模块的 Space 隔离存储。

依赖裁剪：headroom-ai 声明硬依赖 litellm（全量解析 69 包），故不
进默认依赖、也不进 optional extra（extra 声明同样会拉 litellm）；
走显式最小依赖清单锁版：本体 ``--no-deps`` + 9 个最小依赖
（packaging/headroom-minimal-requirements.txt +
scripts/install_context_compression.py）。未装/装坏时 ``available``
诚实为 False、压缩回退原文不抛、不假装压缩。

冷启动实测约 3.7s：懒加载（首次真压缩才 import）+ ``prewarm()``
后台线程预热，不阻塞启动。
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import logging
import os
import re
import sys
import threading
import time
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.atomic_write import read_bounded_text
from src.common.env_parse import env_int
from src.common.expiry import epoch_expired, finite_epoch
from src.common.context_value import (
    MAX_ORIGINAL_CHARS, MAX_ORIGINAL_FILE_BYTES,
    bounded_id, exact_text, judged_principal_id,
    original_entry_times_ok, strict_json_object)
from src.common.telemetry_value import (
    is_forbidden_module, judged_lossless, judged_min_chars,
    judged_reverted, judged_token_count, only_real_true)

logger = logging.getLogger("jarvis.ai.context_compression")

#: 锁版：升级须重跑裁剪审（import 图/依赖面/零外连负测）再改此常量。
HEADROOM_VERSION = "0.46.0"
ENGINE_NAME = "headroom"

#: 小于此字符数直通不压（env 可调）。工具输出上限默认 32000 字符，
#: 阈值取 4096：小结果不值得冷启动/压缩开销，中大结果才压。
DEFAULT_MIN_COMPRESS_CHARS = 4096
#: 日志原文 Space 存储 TTL（秒，默认 24h）与每 Space 容量上限。
DEFAULT_STORE_TTL_SECONDS = 24 * 3600
DEFAULT_STORE_MAX_ENTRIES = 64
DEFAULT_STORE_MAX_BYTES = 32 * 1024 * 1024

KIND_JSON = "json"
KIND_LOG = "log"
KIND_OTHER = "other"

#: JARVIS 自己的取回标记（替换 headroom Retrieve hash 标记）。
RETRIEVE_MARKER_PREFIX = "jarvis-retrieve:"

#: 永不执行真代码的 headroom 子包（裁剪审名单）。
FORBIDDEN_SUBPACKAGES = (
    "headroom.proxy",
    "headroom.providers",
    "headroom.telemetry",
    "headroom.dashboard",
    "headroom.tray",
    "headroom.cli",
    "headroom.memory",
)

#: headroom 日志压缩尾部标记实测形：
#: ``[3000 lines compressed to 7. Retrieve more: hash=e26e...]``
_HEADROOM_RETRIEVE_RE = re.compile(
    r"\[?\s*Retrieve more:\s*hash=[0-9a-fA-F]+\s*\]?", re.IGNORECASE)
_HEADROOM_MARKER_RES = (
    _HEADROOM_RETRIEVE_RE,
    re.compile(r"headroom_retrieve[^\s\]]*", re.IGNORECASE),
    re.compile(r"\[CCR[^\]]*\]", re.IGNORECASE),
)

_LOG_LEVEL_RE = re.compile(
    r"\b(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\b")
_LOG_TIMESTAMP_RE = re.compile(
    r"^\s*\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}")


def min_compress_chars() -> int:
    return env_int("JARVIS_CONTEXT_COMPRESSION_MIN_CHARS",
                   DEFAULT_MIN_COMPRESS_CHARS, minimum=256,
                   maximum=1_000_000, clamp_default=True)


def classify(text: Any) -> str:
    """工具输出分类唯一判定：json / log / other。

    JSON 须整串可解析为 dict/list（结构化工具输出）；日志须多行且
    日志级别/时间戳行占显著比例。散文、代码、聊天一律 other 不压
    ——headroom 默认管线对它们实测 0%，压了只添风险。
    """
    text = exact_text(text)
    if text is None or not text.strip():
        return KIND_OTHER
    stripped = text.lstrip()
    if stripped[:1] in "[{" and len(text) <= MAX_ORIGINAL_FILE_BYTES:
        # Strict parse: duplicate-key JSON classified (and
        # losslessly "compressed") a different document (c).
        from src.common.atomic_value import strict_json_loads
        ok, parsed = strict_json_loads(text)
        if ok and isinstance(parsed, (dict, list)) and parsed:
            return KIND_JSON
    # Bounded sample: splitlines() materialized every line
    # of a huge output before sampling 200 (c).
    lines = text.split("\n", 200)
    if len(lines) >= 20:
        sample = lines[:200]
        hits = sum(
            1 for line in sample
            if _LOG_LEVEL_RE.search(line) or _LOG_TIMESTAMP_RE.search(line))
        if hits >= max(10, len(sample) // 4):
            return KIND_LOG
    return KIND_OTHER


# ---------------------------------------------------------------- 引擎层

@dataclass(frozen=True)
class EngineResult:
    text: str
    lossless: Optional[bool]
    tokens_before: Optional[int]
    tokens_after: Optional[int]
    reverted_messages: int = 0


class _StubModule(types.ModuleType):
    """裁剪 stub：属性访问返回无害 dummy，真代码永不执行。"""

    __jarvis_stub__ = True

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)
        dummy = _StubDummy(name)
        setattr(self, name, dummy)
        return dummy


class _StubDummy:
    def __init__(self, name: str) -> None:
        self._name = name

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        return None

    def __getattr__(self, name: str) -> "_StubDummy":
        return _StubDummy(name)


class _TrimFinder(importlib.abc.MetaPathFinder):
    """禁止子包只给 stub spec，import 图里永不出现真模块。"""

    def find_spec(self, fullname, path=None, target=None):
        # 精确包名也 stub（旧版只 stub 子模块，stub 被逐出后
        # headroom.telemetry 本体落真 loader）；段判定见
        # telemetry_value，不误伤 telemetry_evil/mycopilotx。
        if is_forbidden_module(fullname, FORBIDDEN_SUBPACKAGES):
            return importlib.machinery.ModuleSpec(
                fullname, _TrimLoader(), is_package=True)
        return None


class _TrimLoader(importlib.abc.Loader):
    def create_module(self, spec):
        module = _StubModule(spec.name)
        module.__path__ = []
        return module

    def exec_module(self, module) -> None:
        pass


def _install_trim() -> None:
    for name in FORBIDDEN_SUBPACKAGES:
        if name not in sys.modules:
            stub = _StubModule(name)
            stub.__path__ = []
            sys.modules[name] = stub
    if not any(isinstance(f, _TrimFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _TrimFinder())


def forbidden_real_modules() -> List[str]:
    """已加载的禁止面真模块（stub 不算）；裁剪审/状态面用。"""
    bad = []
    for name, module in list(sys.modules.items()):
        if is_forbidden_module(name, FORBIDDEN_SUBPACKAGES):
            if not getattr(module, "__jarvis_stub__", False):
                bad.append(name)
    return sorted(bad)


def _isolated_state_dir() -> Path:
    env = os.environ.get("JARVIS_CONTEXT_COMPRESSION_DIR")
    if env:
        return Path(env)
    from src.common.data_paths import workspace_store_path
    return (Path(workspace_store_path("context-compression.json")).parent
            / "context-compression" / "headroom-state")


def _force_offline_env() -> None:
    """import headroom 前写死离线/无遥测/无状态（强制覆盖，不 setdefault）。"""
    os.environ["HEADROOM_OFFLINE"] = "1"
    os.environ["HEADROOM_BEACON"] = "off"
    os.environ["HEADROOM_TELEMETRY"] = "off"
    os.environ["DO_NOT_TRACK"] = "1"
    # headroom 自身 CCR 全局缓存隔离/禁用：stateless 实测零落盘，
    # workspace/config 再指向 JARVIS 自有目录双保险，绝不落 ~/.headroom。
    os.environ["HEADROOM_STATELESS"] = "1"
    state = _isolated_state_dir()
    os.environ["HEADROOM_WORKSPACE_DIR"] = str(state)
    os.environ["HEADROOM_CONFIG_DIR"] = str(state / "config")


class HeadroomEngine:
    """headroom compress 管线适配（唯一引擎出口，懒加载）。"""

    def __init__(self) -> None:
        self._compress = None
        self._config_cls = None
        self._load_error: Optional[str] = None
        self._lock = threading.Lock()

    def _load(self) -> bool:
        if self._compress is not None:
            return True
        with self._lock:
            if self._compress is not None:
                return True
            if self._load_error is not None:
                return False
            try:
                _force_offline_env()
                _install_trim()
                # 真禁止模块在 trim 前已加载 = 遥测面已活，拒绝
                # 压缩（fail-closed），不带病运行。
                if forbidden_real_modules():
                    raise RuntimeError("forbidden headroom module loaded")
                import headroom as module  # 受保护导入：未装诚实不可用
                if forbidden_real_modules():
                    raise RuntimeError("forbidden headroom module loaded")
                self._compress = module.compress
                self._config_cls = module.CompressConfig
                return True
            except Exception as exc:  # noqa: BLE001 - 未装/装坏诚实不可用
                # 错误面只留类型名，异常原文（含路径/秘密）不骑行
                # status/日志。
                self._load_error = type(exc).__name__
                logger.warning(
                    "evt=context_compression.engine.unavailable error=%s",
                    self._load_error)
                return False

    def available(self) -> bool:
        if self._compress is not None:
            return True
        if self._load_error is not None:
            return False
        if forbidden_real_modules():
            return False
        try:
            return importlib.util.find_spec("headroom") is not None
        except Exception:  # noqa: BLE001 - 探针坏即不可用
            return False

    def status(self) -> Dict[str, Any]:
        version = None
        try:
            from importlib import metadata
            version = metadata.version("headroom-ai")
        except Exception:  # noqa: BLE001 - 未装即 None
            version = None
        return {
            "engine": ENGINE_NAME,
            "available": self.available(),
            "loaded": self._compress is not None,
            "version": version,
            "pinned_version": HEADROOM_VERSION,
            "load_error": self._load_error,
            "forbidden_real_modules": forbidden_real_modules(),
        }

    def compress_text(self, text: str, kind: str) -> EngineResult:
        if not self._load():
            raise RuntimeError(self._load_error or "headroom unavailable")
        if kind == KIND_JSON:
            config = self._config_cls(mode="agent")
        else:
            config = self._config_cls(kompress_model="disabled")
        messages = [
            {"role": "user", "content": "Summarize the tool result."},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "tool", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": "c1", "content": text},
        ]
        result = self._compress(messages, model="gpt-4o", config=config)
        msgs = getattr(result, "messages", None)
        last = msgs[-1] if isinstance(msgs, (list, tuple)) and msgs \
            else None
        out = last.get("content") if isinstance(last, dict) else None
        if not isinstance(out, str):
            raise RuntimeError("headroom returned non-text tool content")
        return EngineResult(
            text=out,
            lossless=judged_lossless(getattr(result, "lossless", None)),
            tokens_before=judged_token_count(
                getattr(result, "tokens_before", None)),
            tokens_after=judged_token_count(
                getattr(result, "tokens_after", None)),
            reverted_messages=judged_reverted(
                getattr(result, "reverted_messages", 0)),
        )


_engine = HeadroomEngine()
_prewarm_lock = threading.Lock()
_prewarmed = False


def engine_status() -> Dict[str, Any]:
    return _engine.status()


def prewarm() -> None:
    """后台预热冷启动（约 3.7s），不阻塞启动；未装时静默跳过。"""
    global _prewarmed
    with _prewarm_lock:
        if _prewarmed:
            return
    if importlib.util.find_spec("headroom") is None:
        return

    def _run() -> None:
        try:
            _engine._load()
        except Exception:  # noqa: BLE001 - 预热失败不影响主路径
            pass

    # I/J v75: mark prewarmed only after the thread actually
    # starts.  The old order set the flag first, so a failed
    # start (or a not-yet-installed headroom) permanently
    # disabled prewarm and raised into the caller.
    with _prewarm_lock:
        if _prewarmed:
            return
        try:
            threading.Thread(target=_run, name="headroom-prewarm",
                             daemon=True).start()
        except Exception:  # noqa: BLE001 - 预热失败不影响主路径
            return
        _prewarmed = True


# ------------------------------------------------------- Space 隔离原文存储

def _store_base(base: Optional[Path] = None) -> Path:
    if base is not None:
        if isinstance(base, Path):
            return base
        text = exact_text(base, 4096)
        if text is None or not text.strip():
            raise ValueError("invalid store base")
        return Path(text)
    env = os.environ.get("JARVIS_CONTEXT_COMPRESSION_DIR")
    if env:
        return Path(env) / "originals"
    from src.common.data_paths import workspace_store_path
    return (Path(workspace_store_path("context-compression.json")).parent
            / "context-compression" / "originals")


def _space_dir(space_id: str, base: Optional[Path] = None) -> Path:
    judged = bounded_id(space_id)
    if not judged:
        raise ValueError("invalid space id")
    digest = hashlib.sha256(judged.encode()).hexdigest()[:32]
    return _store_base(base) / digest


def retrieve_token(space_id: str, text: str) -> str:
    """(space_id, 原文) 确定性 token：同文异 Space 必异 token。"""
    judged_space = bounded_id(space_id)
    judged_text = exact_text(text, MAX_ORIGINAL_CHARS)
    if not judged_space or judged_text is None:
        raise ValueError("invalid retrieve token input")
    return hashlib.sha256(
        f"{judged_space}\0{judged_text}".encode()).hexdigest()[:32]


class SpaceOriginalStore:
    """日志原文 Space 隔离存储：TTL + 每 Space 条数/字节容量上限。"""

    def __init__(self, base: Optional[Path] = None,
                 ttl_seconds: Optional[int] = None,
                 max_entries: Optional[int] = None,
                 max_bytes: Optional[int] = None) -> None:
        if base is not None:
            _store_base(base)  # garbage base refused at construct
        self._base = base
        from src.common.ttl_value import clamped_ttl
        self._ttl = clamped_ttl(
            ttl_seconds, default=DEFAULT_STORE_TTL_SECONDS,
            low=60, high=30 * 24 * 3600) if ttl_seconds is not None else env_int(
            "JARVIS_CONTEXT_COMPRESSION_TTL_SECONDS",
            DEFAULT_STORE_TTL_SECONDS, minimum=60,
            maximum=30 * 24 * 3600, clamp_default=True)
        # 尺寸判定唯一权威：直传坏值（NaN/负/0/bool）与 env 同
        # 口径钳制，NaN 比较全 False 曾让淘汰永不触发（无界）。
        from src.common.size_value import clamped_size
        self._max_entries = clamped_size(
            max_entries, default=DEFAULT_STORE_MAX_ENTRIES,
            low=1, high=10000) if max_entries is not None else env_int(
            "JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES",
            DEFAULT_STORE_MAX_ENTRIES, minimum=1, maximum=10000,
            clamp_default=True)
        self._max_bytes = clamped_size(
            max_bytes, default=DEFAULT_STORE_MAX_BYTES,
            low=1024, high=1024 * 1024 * 1024,
        ) if max_bytes is not None else env_int(
            "JARVIS_CONTEXT_COMPRESSION_MAX_BYTES",
            DEFAULT_STORE_MAX_BYTES, minimum=1024,
            maximum=1024 * 1024 * 1024, clamp_default=True)
        self._lock = threading.Lock()

    def _path(self, space_id: str, token: str) -> Path:
        judged_space = bounded_id(space_id)
        judged_token = exact_text(token, 32)
        if not judged_space or judged_token is None \
                or not re.fullmatch(r"[0-9a-f]{32}", judged_token):
            raise ValueError("invalid retrieve token")
        return _space_dir(judged_space, self._base) / f"{judged_token}.json"

    def put(self, space_id: str, text: str) -> str:
        judged_space = bounded_id(space_id)
        judged_text = exact_text(text, MAX_ORIGINAL_CHARS)
        if not judged_space or judged_text is None:
            raise ValueError("invalid original entry")
        space_id, text = judged_space, judged_text
        token = retrieve_token(space_id, text)
        now = time.time()
        with self._lock:
            path = self._path(space_id, token)
            # Symlinked space dir wrote originals outside the
            # store (c); refuse before/after creating it.
            if path.parent.is_symlink():
                raise ValueError("invalid store directory")
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.parent.is_symlink():
                raise ValueError("invalid store directory")
            # 原文+取回令牌明文落盘：atomic_write 经 mkstemp（0600）
            # 创建，不留默认 umask 可读窗口。
            from src.common.atomic_write import atomic_write_text

            atomic_write_text(path, json.dumps({
                "space_id": space_id,
                "token": token,
                "created_at": now,
                "expires_at": now + self._ttl,
                "chars": len(text),
                "text": text,
            }, ensure_ascii=False), encoding="utf-8")
            self._evict(space_id)
        return token

    def _evict(self, space_id: str) -> None:
        directory = _space_dir(space_id, self._base)
        if directory.is_symlink():
            return
        entries = []
        total = 0
        now = time.time()
        for path in directory.glob("*.json"):
            try:
                if path.is_symlink() or not path.is_file():
                    path.unlink(missing_ok=True)
                    continue
                size = path.stat().st_size
                if size > MAX_ORIGINAL_FILE_BYTES:
                    path.unlink(missing_ok=True)
                    continue
                data = strict_json_object(
                    read_bounded_text(path, MAX_ORIGINAL_FILE_BYTES))
            except Exception:  # noqa: BLE001 - 坏条目直接清
                path.unlink(missing_ok=True)
                continue
            if data is None or not original_entry_times_ok(data, now):
                path.unlink(missing_ok=True)
                continue
            if epoch_expired(data.get("expires_at") or 0, now=now):
                path.unlink(missing_ok=True)
                continue
            entries.append((finite_epoch(data.get("created_at")) or 0.0,
                            path, size))
            total += size
        entries.sort(key=lambda item: item[0])
        while entries and (len(entries) > self._max_entries
                           or total > self._max_bytes):
            _, path, size = entries.pop(0)
            path.unlink(missing_ok=True)
            total -= size

    def get(self, space_id: str, token: str) -> Optional[str]:
        """只按 (space_id, token) 取；过期/不存在/串 Space 一律 None。"""
        try:
            path = self._path(space_id, token)
        except ValueError:
            return None
        with self._lock:
            if path.parent.is_symlink() or path.is_symlink() \
                    or not path.is_file():
                return None
            try:
                if path.stat().st_size > MAX_ORIGINAL_FILE_BYTES:
                    return None
                data = strict_json_object(
                    read_bounded_text(path, MAX_ORIGINAL_FILE_BYTES))
            except Exception:  # noqa: BLE001 - 坏条目中立失败
                return None
            judged_space = bounded_id(space_id)
            if data is None or data.get("space_id") != judged_space \
                    or not original_entry_times_ok(data):
                return None
            if epoch_expired(data.get("expires_at") or 0):
                path.unlink(missing_ok=True)
                return None
            text = exact_text(data.get("text"), MAX_ORIGINAL_CHARS)
            # Tampered entry under a token returned other text:
            # token/chars/content hash must all reconcile (c).
            if text is None or data.get("token") != token \
                    or type(data.get("chars")) is not int \
                    or data.get("chars") != len(text) \
                    or retrieve_token(judged_space, text) != token:
                return None
            return text


_default_store = SpaceOriginalStore()


def _default_membership_checker(space_id: str, principal_id: str) -> bool:
    try:
        from src.company_space.store import is_space_member
        return only_real_true(is_space_member(space_id, principal_id))
    except Exception:  # noqa: BLE001 - 成员门故障 fail-closed
        return False


def _safe_audit(audit: Any, event: str, details: Dict[str, Any]) -> None:
    """注入审计垃圾/抛错绝不打断主路径（成功不因审计变失败）。"""
    fn = audit if callable(audit) else _default_audit
    try:
        fn(event, details)
    except Exception:  # noqa: BLE001 - 审计故障不阻断
        logger.warning("evt=context_compression.audit.failed event=%s",
                       event)


def _default_audit(event: str, details: Dict[str, Any]) -> None:
    """审计压缩/取回事件（只记元数据，绝不记原文内容）。"""
    try:
        from src.kernels.audit import (
            AuditEventType, AuditScope, log_event)
        log_event(
            AuditEventType.CONTEXT_COMPRESSION,
            judged_principal_id(details.get("principal_id")) or "jarvis",
            AuditScope.L2,
            "allow" if event != "retrieve_denied" else "deny",
            {"event": event, **{
                k: v for k, v in details.items() if k != "principal_id"}},
        )
    except Exception:  # noqa: BLE001 - 审计故障不阻断压缩主路径
        logger.warning("evt=context_compression.audit.failed event=%s",
                       event)


# ------------------------------------------------------------------ 主入口

@dataclass(frozen=True)
class CompressionOutcome:
    text: str
    kind: str
    compressed: bool
    reason: str
    chars_before: int
    chars_after: int
    tokens_before: Optional[int] = None
    tokens_after: Optional[int] = None
    lossless: Optional[bool] = None
    retrieve_token: Optional[str] = None

    @property
    def tokens_saved(self) -> Optional[int]:
        # savings-check: bool/negative/container counts read
        # unknown, never a fabricated or crashing difference.
        from src.common.savings_value import tokens_saved_or_none

        return tokens_saved_or_none(self.tokens_before,
                                    self.tokens_after)


def _strip_headroom_markers(text: str) -> str:
    for pattern in _HEADROOM_MARKER_RES:
        text = pattern.sub("", text)
    return text.rstrip()


def compress_tool_output(
    text: str,
    *,
    space_id: str = "",
    principal_id: str = "",
    tool_name: str = "",
    engine: Any = None,
    store: Optional[SpaceOriginalStore] = None,
    audit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    min_chars: Optional[int] = None,
) -> CompressionOutcome:
    """压缩一条工具输出（唯一入口）。任何失败回退原文，绝不抛。

    ``engine``/``store``/``audit`` 可注入（测试 fake）；生产默认
    headroom 引擎 + Space 隔离存储 + 审计内核。
    """
    judged_text = exact_text(text)
    if judged_text is None:
        return CompressionOutcome("", KIND_OTHER, False,
                                  "non_text", 0, 0)
    text = judged_text
    space_id = bounded_id(space_id)
    principal_id = judged_principal_id(principal_id)
    tool_name = bounded_id(tool_name)
    kind = classify(text)
    threshold = judged_min_chars(min_chars, min_compress_chars()) \
        if min_chars is not None else min_compress_chars()
    if kind == KIND_OTHER:
        return CompressionOutcome(text, kind, False, "not_compressible",
                                  len(text), len(text))
    if len(text) < threshold:
        return CompressionOutcome(text, kind, False, "below_threshold",
                                  len(text), len(text))
    if kind == KIND_LOG and not space_id:
        # 有损日志压缩必须有 Space 归属存原文；无 Space 不压。
        return CompressionOutcome(text, kind, False, "no_space_context",
                                  len(text), len(text))
    engine = engine if engine is not None else _engine
    try:
        if hasattr(engine, "available") \
                and not only_real_true(engine.available()):
            return CompressionOutcome(text, kind, False,
                                      "engine_unavailable",
                                      len(text), len(text))
        result = engine.compress_text(text, kind)
    except Exception as exc:  # noqa: BLE001 - 引擎失败回退原文
        logger.warning(
            "evt=context_compression.failed kind=%s error=%s",
            kind, type(exc).__name__)
        return CompressionOutcome(text, kind, False, "engine_failed",
                                  len(text), len(text))
    # 注入引擎回包同样判定：垃圾字段不崩、不骑行 outcome/审计。
    try:
        r_text = exact_text(getattr(result, "text", None))
        r_lossless = judged_lossless(getattr(result, "lossless", None))
        r_before = judged_token_count(
            getattr(result, "tokens_before", None))
        r_after = judged_token_count(getattr(result, "tokens_after", None))
        r_reverted = judged_reverted(
            getattr(result, "reverted_messages", 0))
    except Exception:  # noqa: BLE001 - evil result 中立失败
        return CompressionOutcome(text, kind, False, "engine_failed",
                                  len(text), len(text))
    if r_text is None:
        return CompressionOutcome(text, kind, False, "engine_failed",
                                  len(text), len(text),
                                  r_before, r_after, r_lossless)
    if kind == KIND_JSON and r_lossless is not True:
        return CompressionOutcome(text, kind, False, "not_lossless",
                                  len(text), len(text),
                                  r_before, r_after, r_lossless)
    if r_reverted:
        return CompressionOutcome(text, kind, False, "engine_reverted",
                                  len(text), len(text),
                                  r_before, r_after, r_lossless)
    compressed = _strip_headroom_markers(r_text)
    if not compressed or len(compressed) >= len(text):
        return CompressionOutcome(text, kind, False, "no_saving",
                                  len(text), len(text),
                                  r_before, r_after, r_lossless)
    token = None
    if kind == KIND_LOG:
        try:
            token = (store or _default_store).put(space_id, text)
        except Exception as exc:  # noqa: BLE001 - 原文存不下就不有损压
            logger.warning(
                "evt=context_compression.store.failed error=%s",
                type(exc).__name__)
            return CompressionOutcome(text, kind, False, "store_failed",
                                      len(text), len(text))
        if not isinstance(token, str) \
                or not re.fullmatch(r"[0-9a-f]{32}", token):
            return CompressionOutcome(text, kind, False, "store_failed",
                                      len(text), len(text))
        compressed = (
            f"{compressed}\n[JARVIS 已压缩日志：原文 {len(text)} 字符已按 "
            f"Space 隔离保存，取回标记 {RETRIEVE_MARKER_PREFIX}{token}]")
        if len(compressed) >= len(text):
            return CompressionOutcome(text, kind, False, "no_saving",
                                      len(text), len(text))
    outcome = CompressionOutcome(
        compressed, kind, True, "compressed", len(text), len(compressed),
        r_before, r_after, r_lossless, token)
    _safe_audit(audit, "compressed", {
        "kind": kind,
        "tool_name": tool_name,
        "space_id": space_id,
        "principal_id": principal_id,
        "chars_before": outcome.chars_before,
        "chars_after": outcome.chars_after,
        "tokens_before": outcome.tokens_before,
        "tokens_after": outcome.tokens_after,
        "lossless": outcome.lossless,
        "retrieve_token": token,
    })
    return outcome


def retrieve_original(
    space_id: str,
    principal_id: str,
    token: str,
    *,
    store: Optional[SpaceOriginalStore] = None,
    membership_checker: Optional[Callable[[str, str], bool]] = None,
    audit: Optional[Callable[[str, Dict[str, Any]], None]] = None,
) -> Optional[str]:
    """按 Space 成员门取回日志原文；非成员/不存在/过期中立失败 None。"""
    checker = membership_checker if callable(membership_checker) \
        else _default_membership_checker
    space_id = bounded_id(space_id)
    principal_id = judged_principal_id(principal_id)
    token = exact_text(token, 32) or ""
    ids_ok = bool(space_id) and bool(principal_id) \
        and re.fullmatch(r"[0-9a-f]{32}", token) is not None
    allowed = False
    if ids_ok:
        try:
            allowed = only_real_true(checker(space_id, principal_id))
        except Exception:  # noqa: BLE001 - 成员门故障 fail-closed
            allowed = False
    details = {
        "space_id": space_id,
        "principal_id": principal_id,
        "retrieve_token": token}
    if not allowed:
        _safe_audit(audit, "retrieve_denied", details)
        return None
    try:
        text = (store or _default_store).get(space_id, token)
    except Exception:  # noqa: BLE001 - 存储故障中立失败
        text = None
    text = exact_text(text, MAX_ORIGINAL_CHARS)
    _safe_audit(audit, "retrieved" if text is not None
                else "retrieve_miss",
                {**details, "chars": len(text) if text else 0})
    return text
