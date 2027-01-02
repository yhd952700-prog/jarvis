"""Load uvicorn's log configuration as **UTF-8**, never the locale default.

Why this module exists
----------------------
``config/logging.yaml`` is a UTF-8 file with Chinese comments. uvicorn's own
loader does ``open(self.log_config)`` with no ``encoding=`` argument, so on a
Chinese Windows (``locale.getpreferredencoding(False) == "cp936"``) the first
launch dies with ``UnicodeDecodeError`` before the app is even imported. The
distribution workaround was to set ``PYTHONUTF8=1`` by hand -- something a
user who double-clicks the executable never does.

Every entry point therefore reads the file here (explicit UTF-8) and hands
uvicorn the resulting **mapping** instead of a path. A dict takes uvicorn's
``logging.config.dictConfig`` branch, which never touches the filesystem.

This module deliberately lives **outside** ``src.gateway``: importing
``src.gateway`` executes its ``__init__``, which builds the FastAPI app. The
desktop child (``src.desktop._runner``) must configure logging *before* that
happens, so it cannot import a helper from inside the gateway package.

Do not "simplify" this back to ``log_config=str(path)``: that reintroduces the
crash, and ``tests/test_gateway_logging_encoding.py`` simulates cp936 to catch
exactly that regression.
"""
from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


from functools import partial
from .common.env_parse import env_int
from .common.atomic_write import (
    atomic_write_text,
    ensure_directory,
    forget_directory,
    exclusive_file_lock,
    read_bounded_bytes,
)
from .common.env_compat import app_data_dir, get_env
from .common.redaction import REDACTION_VERSION, redact_log_text
from .common.journal_value import (
    epoch_or_none, retention_bytes_or_none, retention_days_or_none)
from .common.log_value import (
    MAX_LOG_LINE_CHARS, capped_redact, judged_backup_count_or_none,
    judged_bool_or_none, judged_component_or_none, judged_encoding_or_none,
    judged_event_or_none, judged_formatter_text_or_none, judged_jsonable,
    judged_level_name, judged_level_no, judged_log_path,
    judged_max_bytes_or_none, judged_message_or_none,
    judged_writer_text_or_none, log_tail_parts_or_none)
from .common.stdio import ensure_utf8_streams  # (re-export，旧调用点不变)
__all__ = ["ensure_utf8_streams"]

#: Repo-root ``config/logging.yaml``. The installed build copies it into the
#: user data directory and points ``JARVIS_LOG_CONFIG`` at that copy.
DEFAULT_LOG_CONFIG = Path(__file__).resolve().parents[1] / "config" / "logging.yaml"

#: Lets a launcher point the gateway child at the installed copy without
#: passing a uvicorn ``--log-config`` path (which uvicorn would read as cp936).
LOG_CONFIG_ENV = "JARVIS_LOG_CONFIG"

#: User data root -- the same contract ``scripts/launch_installed.py`` uses.
DATA_DIR_ENV = "JARVIS_DATA_DIR"
LOG_DIR_ENV = "JARVIS_LOG_DIR"

#: stdlib handler the configs used before the multi-process fix; still rewritten
#: at load time because installed data dirs keep their generated copy of the YAML
#: (``scripts/launch_installed.py::_ensure_logging_config`` never overwrites it).
_STDLIB_ROTATING_CLASS = "logging.handlers.RotatingFileHandler"


def load_uvicorn_log_config(path: str | os.PathLike[str] | None) -> dict[str, Any] | None:
    """Read a uvicorn YAML log config as UTF-8 and return its mapping.

    ``None``/missing file keeps uvicorn's built-in defaults (the previous
    behaviour of the gateway entry point). A malformed file raises instead of
    silently falling back: a config that does not load must be visible.

    The returned mapping is normalized for the runtime environment:

    * relative ``filename`` values resolve under the **user data directory**
      (or ``JARVIS_LOG_DIR``), never the repository/CWD -- otherwise every
      process started from the repo root writes ``<repo>/logs/jarvis.log``;
    * ``logging.handlers.RotatingFileHandler`` becomes
      :class:`MultiProcessRotatingFileHandler`, so an *old* installed config
      copy gets the multi-process-safe rotation without needing an upgrade.
    """
    if path is None:
        return None
    config_path = judged_log_path(path)
    if not config_path.is_file():
        return None
    from src.common.yaml_value import parse_yaml_mapping, read_yaml_text_bounded

    text = read_yaml_text_bounded(config_path)
    if text is None:
        raise RuntimeError("日志配置无法按 UTF-8 解析：oversize or unreadable")
    try:
        document = parse_yaml_mapping(text)
    except ValueError as exc:
        raise RuntimeError(f"日志配置无法解析：{exc}") from None
    config = _normalize_runtime_config(document)
    # 旧版本的日志文件里可能还留着明文凭据（见 ``scrub_legacy_log_leaks``）。
    # 入口都从这里读配置，所以一次性清理挂在这里最省事；目录取配置里
    # handler 的实际落点，失败不能拦住启动。
    with contextlib.suppress(Exception):
        handlers = config.get("handlers") or {}
        log_dirs = {
            Path(item["filename"]).parent
            for item in handlers.values()
            if isinstance(item, dict)
            and isinstance(item.get("filename"), str)
            and item["filename"]
        }
        for directory in log_dirs or [resolve_log_file(Path("logs") / "jarvis.log").parent]:
            scrub_legacy_log_leaks(directory)
            # 启动先按「天数 + 总量」清一轮：长期运行由桌面壳的巡检线程兜底。
            prune_log_retention(directory)
    return config


def resolve_data_dir() -> Path:
    """用户数据目录：``JARVIS_DATA_DIR`` 覆盖，否则与安装版一致的默认位置。

    与 ``src/kernels/identity/_persistence.py::default_data_dir`` 同一契约；
    在这里按调用时求值，安装版启动器先设环境变量再导入网关。

    改名兼容：见 :mod:`common.env_compat` —— 新名优先，旧名/旧目录回退。
    """
    raw = (get_env(DATA_DIR_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return app_data_dir()


def resolve_log_file(filename: str) -> Path:
    """把配置里的日志文件名钉到数据目录/实例目录，绝不落仓库根。

    覆盖优先级：``JARVIS_LOG_DIR``（显式实例目录）> ``JARVIS_DATA_DIR``
    （数据根）> 配置里的路径 > 平台默认数据目录。

    关键点：**绝对路径也必须接受覆盖**。安装包里的 logging 配置常把
    ``filename`` 写死成真实数据目录（``%LOCALAPPDATA%/Jarvis/data/logs/...``）
    的绝对路径；隔离实例只设置了 JARVIS_DATA_DIR 时，旧实现看到绝对路径就直接
    返回，于是文件日志继续写进真实数据目录（soak 证据里就是这样污染的）。
    覆盖生效时只保留 basename/相对子路径，目录由覆盖根决定。
    """
    path = judged_log_path(filename).expanduser()
    raw_log_dir = (get_env(LOG_DIR_ENV) or "").strip()
    data_override = (get_env(DATA_DIR_ENV) or "").strip()

    if raw_log_dir:
        # JARVIS_LOG_DIR IS the log directory: place the file directly there,
        # even if the config shipped a "logs/..." prefix for the default root.
        root = Path(raw_log_dir).expanduser().resolve()
        return root / path.name
    if data_override:
        root = resolve_data_dir()
        if not path.is_absolute():
            tail = log_tail_parts_or_none(path.parts)
            if tail is None:
                raise ValueError("invalid log path")
            return root.joinpath(*tail)
        # Rebase an absolute filename while keeping its meaningful tail
        # (``.../logs/jarvis.log`` -> ``<data>/logs/jarvis.log``) so installs
        # that hard-code the real data dir cannot keep writing there under
        # JARVIS_DATA_DIR isolation.
        parts = path.parts
        if "logs" in parts:
            tail = log_tail_parts_or_none(parts[parts.index("logs"):])
            if tail is None:
                raise ValueError("invalid log path")
            return root.joinpath(*tail)
        return root / path.name
    if path.is_absolute():
        return path
    tail = log_tail_parts_or_none(path.parts)
    if tail is None:
        raise ValueError("invalid log path")
    return resolve_data_dir().joinpath(*tail)


def _normalize_runtime_config(config: dict[str, Any]) -> dict[str, Any]:
    handlers = config.get("handlers")
    if handlers is not None and not isinstance(handlers, dict):
        raise ValueError("invalid log config handlers")
    if isinstance(handlers, dict):
        for handler in handlers.values():
            if not isinstance(handler, dict):
                raise ValueError("invalid log config handler")
            if "class" in handler and (
                    type(handler["class"]) is not str
                    or len(handler["class"]) > 512):
                raise ValueError("invalid log config handler class")
            for key, judge in (("maxBytes", judged_max_bytes_or_none),
                               ("backupCount", judged_backup_count_or_none),
                               ("encoding", judged_encoding_or_none)):
                if key in handler and judge(handler[key]) is None:
                    raise ValueError("invalid log config handler value")
            if handler.get("class") == _STDLIB_ROTATING_CLASS:
                handler["class"] = f"{__name__}.MultiProcessRotatingFileHandler"
            filename = handler.get("filename")
            if filename is not None:
                handler["filename"] = str(resolve_log_file(filename))
    # 所有 formatter 套一层脱敏：日志允许保留技术细节（异常、堆栈、文件名），
    # 但不允许带出内部政策编号与本机绝对路径。安装版留下的旧配置副本也走这里，
    # 不需要用户手动升级配置。
    formatters = config.get("formatters")
    if formatters is not None and not isinstance(formatters, dict):
        raise ValueError("invalid log config formatters")
    if isinstance(formatters, dict):
        for formatter in formatters.values():
            if not isinstance(formatter, dict):
                raise ValueError("invalid log config formatter")
            for key in ("format", "datefmt"):
                if key in formatter and \
                        judged_formatter_text_or_none(formatter[key]) is False:
                    raise ValueError("invalid log config formatter value")
            if "style" in formatter and formatter["style"] not in ("%", "{", "$"):
                raise ValueError("invalid log config formatter style")
            if "()" not in formatter and "class" not in formatter:
                formatter["()"] = f"{__name__}.RedactingFormatter"
    # console 可见性（p2）：旧安装版配置副本的 console 仍是生成形态
    # （StreamHandler + level WARNING + 无 filters）时，注入白名单
    # filter 并把 handler level 降到 INFO，让 o 批低频成功行在控制台
    # 可见（判定在 ConsoleVisibilityFilter，WARNING+ 行为不变、其余
    # INFO 仍只进文件）。用户自定的 level/filters 不动。
    if isinstance(handlers, dict):
        console = handlers.get("console")
        if isinstance(console, dict) \
                and console.get("class") == "logging.StreamHandler" \
                and console.get("level") in (None, "WARNING", logging.WARNING) \
                and not console.get("filters"):
            filters = config.setdefault("filters", {})
            if isinstance(filters, dict):
                filters.setdefault(
                    "console_visibility",
                    {"()": f"{__name__}.ConsoleVisibilityFilter"})
                console["level"] = "INFO"
                console["filters"] = ["console_visibility"]
    # correlation 注入（I/J v19）：旧安装版配置副本没有 correlation
    # filter，src.* 记录进结构化通道丢 correlation_id。给每个 handler
    # 追加（已有不重复、用户自定 filters 保留顺序在前）；新配置已声明
    # 时此步无操作。filters 形态异常的 handler 不动，dictConfig 自行报错。
    if isinstance(handlers, dict):
        filters = config.setdefault("filters", {})
        if isinstance(filters, dict):
            filters.setdefault(
                "correlation", {"()": f"{__name__}.CorrelationFilter"})
            for handler in handlers.values():
                if not isinstance(handler, dict):
                    continue
                current = handler.get("filters")
                if current is None:
                    handler["filters"] = ["correlation"]
                elif isinstance(current, list) \
                        and "correlation" not in current:
                    handler["filters"] = [*current, "correlation"]
    return config


#: console 白名单：o 批成功 INFO 行（低频、只含计数/耗时/类别，无内容/
#: id/路径）。按 (logger 名, 消息模板前缀) 精确匹配；新增成功行须先
#: 证明低频（有动作才打/变化才打/启动一次）才可入表，防 console 刷屏
#: 与桌面壳 stdout 追加文件无限增长。
_CONSOLE_INFO_ALLOWLIST = (
    ("src.permission_center.claim_sweeper", "approval claim sweep "),
    ("src.permission_center.claim_sweeper", "approval claim sweeper started"),
    ("src.workbench.identity_startup", "identity backfill: "),
    ("src.workbench.identity_startup", "backfill backup retention purged="),
    ("src.gateway.skill_draft_auto", "skill_draft shingle backfill updated="),
)


class CorrelationFilter(logging.Filter):
    """给每条记录挂 trace_id / correlation_id（生产通道唯一注入点）。

    此前只有 ``jarvis.*`` logger 自带注入 filter，``src.*`` 记录冒泡到
    root 的轮转/结构化通道时没有 correlation，排障无法按一次请求串联。
    本 filter 挂在每个 handler 上（见 config/logging.yaml，旧配置副本由
    ``_normalize_runtime_config`` 注入），覆盖全部 logger。

    显式传入的合法 id（``extra={"correlation_id": ...}`` / log_event 字段）
    优先于上下文，绝不静默覆盖；垃圾 id（CRLF/容器/超长）不入记录，
    回落上下文或 ``-``，防日志伪造。上下文真相在
    ``src.ai.observability.TraceContext``，惰性 import 避免循环与启动成本；
    可观测性不可用时只填 ``-``，绝不打断业务日志。
    """

    def filter(self, record: logging.LogRecord) -> bool:
        ctx_trace = ctx_corr = None
        try:
            from .ai.observability import TraceContext

            ctx = TraceContext.current()
            ctx_trace, ctx_corr = ctx.trace_id, ctx.correlation_id
        except Exception:  # noqa: BLE001 - 可观测性不得打断业务
            pass
        try:
            from .common.tracing_value import trace_id_or_none

            explicit_trace = trace_id_or_none(
                getattr(record, "trace_id", None))
            explicit_corr = trace_id_or_none(
                getattr(record, "correlation_id", None))
        except Exception:  # noqa: BLE001
            explicit_trace = explicit_corr = None
        record.trace_id = explicit_trace or ctx_trace or "-"
        record.correlation_id = explicit_corr or ctx_corr or "-"
        return True


class ConsoleVisibilityFilter(logging.Filter):
    """console 通道判定：WARNING+ 全放行（旧行为）；INFO 只放行
    白名单低频成功行；其余 INFO/DEBUG 只进轮转文件通道。脱敏由
    console formatter 的 RedactingFormatter 承担（_normalize 套层）。"""

    def filter(self, record: logging.LogRecord) -> bool:
        levelno = judged_level_no(getattr(record, "levelno", None))
        if levelno is None:
            return False
        if levelno >= logging.WARNING:
            return True
        if levelno < logging.INFO:
            return False
        msg = record.msg if type(record.msg) is str else ""
        name = record.name if type(record.name) is str else ""
        return any(name == allowed and msg.startswith(prefix)
                   for allowed, prefix in _CONSOLE_INFO_ALLOWLIST)


class RedactingFormatter(logging.Formatter):
    """日志落盘前的脱敏：保留技术细节，去掉内部编号与本机绝对路径。

    ``error.log`` 是排障入口，异常类型、堆栈行号、文件名都要保留；但
    ``D:\\<仓库>\\.venv\\...`` 这类绝对路径和 ``OD-010`` 这类内部编号
    属于"不该离开本机"的信息，统一折叠成占位符。
    """

    def __init__(
        self,
        format: str | None = None,  # noqa: A002 - dictConfig 的键名就是 ``format``
        datefmt: str | None = None,
        style: str = "%",
        **kwargs: Any,
    ) -> None:
        # dictConfig 走自定义工厂时会把 ``format``/``datefmt`` 原样当 kwargs
        # 传进来；``logging.Formatter`` 的参数名是 ``fmt``，这里做一次映射。
        if judged_formatter_text_or_none(format) is False \
                or judged_formatter_text_or_none(datefmt) is False \
                or style not in ("%", "{", "$") or kwargs:
            raise ValueError("invalid log formatter arguments")
        super().__init__(fmt=format, datefmt=datefmt, style=style)

    def format(self, record: logging.LogRecord) -> str:
        return capped_redact(super().format(record), redact_log_text)


#: ``logging.LogRecord`` 的标准属性名：结构化输出时这些不进 ``fields``，
#: 只取调用方经 ``extra=`` 传入的自定义属性。
_STANDARD_RECORD_ATTRS = frozenset(
    {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message", "asctime", "taskName",
    }
)


class StructuredJsonFormatter(logging.Formatter):
    """结构化日志 formatter：每条记录一行 JSON（FULLMARKS Phase 4）。

    字段（冻结）::

        {
          "ts": "2026-12-08T16:00:00+08:00",  # ISO 8601，本地时区
          "level": "INFO",
          "component": "src.gateway.health",  # logger 名，或 extra component
          "event": "approval.decision",       # 结构化事件名；无则 null
          "message": "人读摘要（与文本通道同一句话）",
          ...自定义字段（extra 传入，已脱敏）,
          "error": "异常 traceback 文本（仅 exc_info 时）"
        }

    * ``message`` 是人读摘要字段：文本通道与 JSON 通道同一句话，JSON 行
      不丢可读性；
    * ``event`` 为 null 的行是普通自由文本日志（允许存在）；**关键事件**
      （启动/审批决定/备份/导出/限流/磁盘降级/崩溃前兆）必须经
      :func:`log_event` 带 ``event`` 发出，禁止只写自由文本；
    * 全部字符串值过 ``redact_log_text``（与 RedactingFormatter 同一口径）；
    * 不可 JSON 序列化的 extra 值转 ``str()``，绝不让 formatter 抛错丢日志。
    """

    def format(self, record: logging.LogRecord) -> str:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - 坏的 args 也不能丢这条日志
            message = "<unformattable log record>"
        event = judged_event_or_none(getattr(record, "event", None))
        component = (judged_component_or_none(getattr(record, "component", None))
                     or judged_component_or_none(getattr(record, "name", None))
                     or "unknown")
        epoch = epoch_or_none(getattr(record, "created", None))
        stamp = (datetime.fromtimestamp(epoch).astimezone()
                 if epoch is not None else datetime.now().astimezone())
        payload: dict[str, Any] = {
            "ts": stamp.isoformat(timespec="seconds"),
            "level": judged_level_name(getattr(record, "levelname", None)),
            "component": component,
            "event": event,
            "message": capped_redact(message, redact_log_text),
        }
        extras = {}
        for key, value in list(vars(record).items())[:100]:
            if type(key) is not str or key in _STANDARD_RECORD_ATTRS \
                    or key in ("event", "component") or key.startswith("_"):
                continue
            extras[key] = value
        # correlation/trace 是冻结字段而非自由 extra：显式 extra 优先，
        # 其次上下文（formatter 自兜底，无 filter 的直用场景也不丢），
        # 都没有填 "-"。垃圾 id 不入 JSON，防伪造串联。
        ctx_trace = ctx_corr = None
        try:
            from .ai.observability import TraceContext
            from .common.tracing_value import trace_id_or_none

            ctx = TraceContext.current()
            ctx_trace, ctx_corr = ctx.trace_id, ctx.correlation_id
            explicit_trace = trace_id_or_none(extras.pop("trace_id", None))
            explicit_corr = trace_id_or_none(
                extras.pop("correlation_id", None))
        except Exception:  # noqa: BLE001 - formatter 绝不抛错丢日志
            explicit_trace = explicit_corr = None
            extras.pop("trace_id", None)
            extras.pop("correlation_id", None)
        payload["trace_id"] = explicit_trace or ctx_trace or "-"
        payload["correlation_id"] = explicit_corr or ctx_corr or "-"
        payload.update(judged_jsonable(
            extras, lambda s: capped_redact(s, redact_log_text),
            stringify=True))
        if record.exc_info:
            try:
                payload["error"] = capped_redact(
                    self.formatException(record.exc_info), redact_log_text)
            except Exception:  # noqa: BLE001 - 异常格式化失败也不丢日志
                payload["error"] = "<exception formatting failed>"
        try:
            return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        except Exception:  # noqa: BLE001 - 最后一道防线：退化为最小行
            return json.dumps(
                {
                    "ts": payload["ts"],
                    "level": payload["level"],
                    "component": payload["component"],
                    "event": payload["event"],
                    "message": payload["message"],
                },
                ensure_ascii=False,
            )


def _jsonable(value: Any) -> Any:
    """把 extra 值转成 JSON 安全值（判定归 log_value，绝不抛错）。"""
    return judged_jsonable(value, redact_log_text, stringify=True)


def log_event(
    logger: logging.Logger,
    event: str,
    message: str,
    level: int = logging.INFO,
    component: str | None = None,
    **fields: Any,
) -> None:
    """发一条结构化事件日志（关键事件唯一入口）。

    ``event`` 用点分命名（``approval.decision`` / ``disk.degraded`` …）；
    ``message`` 是人读摘要（进 JSON 的 ``message`` 与文本通道同一句话）；
    ``fields`` 是机器可查的关键字段（id/计数/阈值/原因），值须为 JSON 安全
    类型或可 ``str()`` 化。``extra`` 的保留属性名（``message`` 等）会被
    拒绝——调用方不要用那些名字作字段名。
    """
    if not callable(getattr(logger, "log", None)):
        raise ValueError("invalid log_event logger")
    judged_event = judged_event_or_none(event)
    if judged_event is None or judged_message_or_none(message) is None \
            or judged_level_no(level) is None:
        raise ValueError("invalid log_event arguments")
    extra: dict[str, Any] = {"event": judged_event}
    if component is not None:
        judged_component = judged_component_or_none(component)
        if judged_component is None:
            raise ValueError("invalid log_event component")
        extra["component"] = judged_component
    for key, value in fields.items():
        if key in _STANDARD_RECORD_ATTRS or key in ("event", "component"):
            raise ValueError(f"log_event field name {key!r} collides with LogRecord attribute")
        extra[key] = value
    logger.log(level, message, extra=extra)


def _rollover_needed(base_filename: str, max_bytes: int, incoming: int) -> bool:
    """轮转判定唯一权威（backend-five14）：handler 与启动器写入器共用。"""
    judged = judged_max_bytes_or_none(max_bytes)
    if judged is None or judged <= 0 or type(incoming) is not int:
        return False
    max_bytes = judged
    try:
        size = os.path.getsize(base_filename)
    except OSError:
        return False
    return size > 0 and size + incoming > max_bytes


def _append_log_text(
    directory: str, base_filename: str, encoding: str, text: str
) -> None:
    """追加写唯一权威（backend-five14）：每次 open/append/close。"""
    if judged_encoding_or_none(encoding) is None \
            or type(text) is not str:
        raise ValueError("invalid log append arguments")
    encoding = judged_encoding_or_none(encoding)
    # Ensured-dir memo (database-a05b79bc5eea): makedirs stat
    # chain per emitted record; a deleted directory evicts
    # and recreates on the retry, same outcome as before.
    ensure_directory(directory)
    try:
        with open(base_filename, "a", encoding=encoding,
                  newline="") as handle:
            handle.write(text)
    except OSError:
        forget_directory(directory)
        ensure_directory(directory)
        with open(base_filename, "a", encoding=encoding,
                  newline="") as handle:
            handle.write(text)


class MultiProcessRotatingFileHandler(logging.Handler):
    """Size-rotated file handler that is safe when **several processes** share it.

    stdlib ``RotatingFileHandler`` keeps the file open and renames it during
    ``doRollover``. On Windows a file another process holds open cannot be
    renamed, so concurrent gateways got ``PermissionError [WinError 32]``,
    dropped the record being emitted, left ``--- Logging error ---`` lines on
    stdout, and let the file grow past ``maxBytes`` (实测 314 次 / 单实例).

    Contract implemented here:

    * the file is open only for the duration of one append, so a rename never
      collides with another process's handle;
    * size check + rollover + append happen under an OS-wide lock file,
      so two processes cannot interleave a rollover with a write;
    * a record is never dropped: if rotation fails, the record is still
      appended to the current file (the size bound may be exceeded until the
      next successful rollover -- retaining the record wins);
    * the current file always exists once created, even if the process is
      hard-killed mid-rollover (see :func:`rotate_backups`).
    """

    def __init__(
        self,
        filename: str,
        maxBytes: int = 10 * 1024 * 1024,
        backupCount: int = 5,
        encoding: str = "utf-8",
        delay: bool = False,
    ) -> None:
        judged_max = judged_max_bytes_or_none(maxBytes)
        judged_count = judged_backup_count_or_none(backupCount)
        judged_enc = judged_encoding_or_none(encoding)
        if judged_max is None or judged_count is None or judged_enc is None \
                or judged_bool_or_none(delay) is None:
            raise ValueError("invalid rotating log handler arguments")
        super().__init__()
        self.baseFilename = os.path.abspath(str(judged_log_path(filename)))
        self.maxBytes = judged_max
        self.backupCount = judged_count
        self.encoding = judged_enc
        # 兼容旧配置里的 ``delay``：本实现每次 emit 才打开文件，天然"延迟"。
        self.delay = delay
        self._judged = (self.baseFilename, judged_max, judged_count, judged_enc)
        self._lock_path = self.baseFilename + ".lock"
        self._directory = os.path.dirname(self.baseFilename)
        self._warned_unwritable = False
        self.terminator = "\n"

    def _effective(self):
        # Public attrs are tamperable after construction; the judged
        # constructor values stay authoritative, valid public edits win.
        filename, max_bytes, count, encoding = self._judged
        try:
            filename = os.path.abspath(str(judged_log_path(self.baseFilename)))
        except Exception:
            pass
        max_bytes = judged_max_bytes_or_none(self.maxBytes)
        if max_bytes is None:
            max_bytes = self._judged[1]
        count = judged_backup_count_or_none(self.backupCount)
        if count is None:
            count = self._judged[2]
        encoding = judged_encoding_or_none(self.encoding) or self._judged[3]
        return filename, max_bytes, count, encoding

    def emit(self, record: logging.LogRecord) -> None:
        terminator = self.terminator if type(self.terminator) is str \
            and len(self.terminator) <= 8 else "\n"
        try:
            message = self.format(record)[:50000] + terminator
        except Exception:  # noqa: BLE001 - 格式化失败由 logging 自己上报
            self.handleError(record)
            return
        # One _effective() judgement per emit, threaded through
        # (database-a05b79bc5eea): it re-judged path/max/count/
        # encoding four times per record on the request path.
        effective = self._effective()
        filename = effective[0]
        try:
            with exclusive_file_lock(filename + ".lock", description="日志"):
                self._write_locked(message, effective)
        except Exception:  # noqa: BLE001 - 锁超时/轮转失败：宁可超限也不丢记录
            self._write_unlocked(message, effective)

    def _write_locked(self, message: str, effective=None) -> None:
        if effective is None:
            effective = self._effective()
        incoming = len(message.encode(effective[3]))
        if self._needs_rollover(incoming, effective):
            self._rollover(effective)
        self._append(message, effective)

    def _write_unlocked(self, message: str, effective=None) -> None:
        try:
            self._append(message, effective)
        except Exception:  # noqa: BLE001 - 磁盘满/权限等，记录确实落不下
            # 刻意不调 ``handleError``：stdlib 会打出整段 "--- Logging error ---"
            # traceback 刷屏（实测单实例 314 次）。只提示一次，保留可诊断性。
            if not self._warned_unwritable:
                self._warned_unwritable = True
                sys.stderr.write(
                    f"[log] 无法写入 {self._effective()[0]}（文件锁超时或磁盘/权限问题）\n"
                )

    def _append(self, message: str, effective=None) -> None:
        filename, _, _, encoding = effective or self._effective()
        _append_log_text(os.path.dirname(filename), filename, encoding, message)

    def _needs_rollover(self, incoming: int, effective=None) -> bool:
        filename, max_bytes, _, _ = effective or self._effective()
        return _rollover_needed(filename, max_bytes, incoming)

    def _rollover(self, effective=None) -> None:
        filename, _, count, _ = effective or self._effective()
        rotate_backups(filename, count)


def _rolltmp_path(base_filename: str, kind: str) -> str:
    return f"{base_filename}.rolltmp-{os.getpid()}-{time.time_ns()}-{kind}"


def _replace_with_empty_file(base_filename: str) -> None:
    """原子地把当前文件换成空文件：任一瞬间当前文件都存在。

    先删/先改名再等下一次追加重建，中间存在「当前文件不存在」的窗口，
    进程恰在窗口内被强杀就留下只有备份、没有当前文件的日志目录
    （2026-12-18 CI shard1：轮转改名后、追加重建前被 kill）。
    """
    empty_tmp = _rolltmp_path(base_filename, "new")
    try:
        with open(empty_tmp, "w", encoding="utf-8"):
            pass
        replace_with_retry(empty_tmp, base_filename)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(empty_tmp)
        raise


def _recover_rolltmp_leftovers(base_filename: str) -> None:
    """回收上次轮转被强杀时留下的 rolltmp 中间文件。

    ``-new`` 是还没换上的空文件，直接删。``-old`` 是旧一代内容的硬链接：
    与当前文件同 inode 说明强杀发生在交换前，它只是当前文件的多余链接；
    不同 inode 说明强杀发生在交换后、落到 ``.1`` 前，它是唯一保存旧一代
    内容的文件——``.1`` 缺位时把它补回 ``.1``，否则它已被更新的备份取代。
    调用方持有写锁，不会与另一进程的在途轮转撞车。
    """
    directory = os.path.dirname(base_filename) or "."
    prefix = os.path.basename(base_filename) + ".rolltmp-"
    try:
        entries = os.listdir(directory)
    except OSError:
        return
    old_leftovers: list[str] = []
    for name in entries:
        if not name.startswith(prefix):
            continue
        path = os.path.join(directory, name)
        if name.endswith("-new"):
            with contextlib.suppress(OSError):
                os.remove(path)
        elif name.endswith("-old"):
            old_leftovers.append(path)
    if not old_leftovers:
        return
    # 按 mtime 从旧到新；只有最新的一份可能还没落到 .1。
    old_leftovers.sort(key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0.0)
    newest = old_leftovers[-1]
    for stale in old_leftovers[:-1]:
        with contextlib.suppress(OSError):
            os.remove(stale)
    same_as_current = False
    with contextlib.suppress(OSError):
        same_as_current = os.path.samefile(newest, base_filename)
    if same_as_current or os.path.exists(f"{base_filename}.1"):
        with contextlib.suppress(OSError):
            os.remove(newest)
    else:
        replace_with_retry(newest, f"{base_filename}.1")


def rotate_backups(base_filename: str, backup_count: int) -> None:
    """把 ``base_filename`` 滚成 ``.1``，旧的依次后移并丢弃最老的一份。

    调用方必须已经持有同一路径的 OS 写锁（见
    :class:`MultiProcessRotatingFileHandler` / :class:`RotatingTextWriter`）。

    当前文件恒存在：旧一代先硬链接到 rolltmp，再把空文件原子换上当前
    路径，最后把硬链接落到 ``.1``。任一步被强杀，当前文件要么是旧一代
    全文、要么是新空文件，绝不缺位；旧一代内容也始终至少有一份在盘上
    （``.1`` 或 rolltmp，下次轮转由 ``_recover_rolltmp_leftovers`` 回收）。
    """
    base_filename = os.path.abspath(str(judged_log_path(base_filename)))
    judged_count = judged_backup_count_or_none(backup_count)
    if judged_count is None:
        raise ValueError("invalid log backup count")
    backup_count = judged_count
    _recover_rolltmp_leftovers(base_filename)
    if backup_count <= 0:
        _replace_with_empty_file(base_filename)
        _prune_extra_backups(base_filename, 0)
        return
    if not os.path.exists(base_filename):
        # 没有当前一代可滚（防御路径：正常调用方只在文件超限时轮转）；
        # 补回空当前文件恢复恒存在不变量，不动既有备份序号。
        _replace_with_empty_file(base_filename)
        _prune_extra_backups(base_filename, backup_count)
        return
    for index in range(backup_count - 1, 0, -1):
        source = f"{base_filename}.{index}"
        if os.path.exists(source):
            replace_with_retry(source, f"{base_filename}.{index + 1}")
    old_tmp = _rolltmp_path(base_filename, "old")
    try:
        os.link(base_filename, old_tmp)
    except OSError:
        # 文件系统不支持硬链接（如个别网络盘）：退回改名轮转。语义仍正确，
        # 只是强杀窗口内当前文件可能短暂缺位、下一次追加重建。
        replace_with_retry(base_filename, f"{base_filename}.1")
        _prune_extra_backups(base_filename, backup_count)
        return
    swapped = False
    try:
        _replace_with_empty_file(base_filename)
        swapped = True
        replace_with_retry(old_tmp, f"{base_filename}.1")
    except BaseException:
        if not swapped:
            # 交换未发生：old_tmp 只是当前文件的多余硬链接，删掉不丢数据。
            with contextlib.suppress(OSError):
                os.remove(old_tmp)
        # 交换已发生但 .1 落位失败：old_tmp 是旧一代唯一副本，绝不删，
        # 留给下次轮转的 _recover_rolltmp_leftovers 补回 .1。
        raise
    # 旧版本可能留下比当前 backupCount 更大的序号；不清掉它们，"占用有上限"
    # 就只是一句口号（例如从 backupCount=12 调到 5 后 .6~.12 会永久占用）。
    _prune_extra_backups(base_filename, backup_count)


_BACKUP_INDEX = re.compile(r"^\.(\d+)$")


def _prune_extra_backups(base_filename: str, backup_count: int) -> None:
    if judged_backup_count_or_none(backup_count) is None:
        return
    directory = os.path.dirname(base_filename) or "."
    prefix = os.path.basename(base_filename)
    try:
        entries = os.listdir(directory)
    except OSError:
        return
    for name in entries:
        if not name.startswith(prefix):
            continue
        match = _BACKUP_INDEX.match(name[len(prefix):])
        if match and int(match.group(1)) > backup_count:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(directory, name))


def replace_with_retry(source: str, target: str) -> None:
    """``os.replace`` 短重试：读取方（诊断包等）瞬时占位是瞬态冲突。"""
    for attempt in range(8):
        try:
            os.replace(source, target)
            return
        except OSError:
            if attempt == 7:
                raise
            time.sleep(0.02 * (attempt + 1))


#: 旧版本（≤ 2026-11-08）把子进程 stdout 原样写进 ``desktop-gateway.log``，
#: 应用日志里也留有本机路径。一次性清理完成后在日志目录落这个 marker；
#: 它带上 ``REDACTION_VERSION``，规则再扩展时会自动重新扫描一轮。
LEGACY_SCRUB_MARKER_PREFIX = ".redaction-scrub-v"

#: 清理范围：只认日志文件（含 ``.1`` / ``.2`` 备份），不碰数据库与导出包。
_SCRUB_LOG_NAMES = (
    "jarvis.log",
    "error.log",
    "launcher.log",
    "bootstrap.log",
    "desktop.log",
    "desktop-gateway.log",
)
_SCRUB_BACKUP = re.compile(r"^\.\d+$")

#: 单个文件扫描上限。一次性清理不能把启动拖成磁盘全扫；更大的文件交给
#: 轮转自然滚出即可。
_MAX_SCRUB_BYTES = 64 * 1024 * 1024


def scrub_log_file(path: Path, *, max_bytes: int = _MAX_SCRUB_BYTES) -> bool:
    """就地脱敏一个历史日志文件；返回是否有内容被改写。

    只按 UTF-8 读取（``errors="replace"`` 容忍旧编码残留）。原子改写
    （同目录临时文件 + ``os.replace``）保证中途失败不会留下半份日志。
    """
    try:
        path = judged_log_path(path)
    except ValueError:
        return False
    judged_max = judged_max_bytes_or_none(max_bytes)
    if judged_max is None:
        return False
    max_bytes = judged_max
    try:
        if path.is_symlink() or not path.is_file() \
                or path.stat().st_size > max_bytes:
            return False
    except OSError:
        return False
    try:
        original = read_bounded_bytes(path, max_bytes).decode(
            "utf-8", errors="replace")
    except OSError:
        return False
    cleaned = redact_log_text(original)
    if cleaned == original:
        return False
    try:
        # temp-check: predictable scrub tmp followed planted symlinks.
        atomic_write_text(path, cleaned)
        return True
    except OSError:
        pass
    # Windows 上文件被另一个句柄占用时不允许改名（``WinError 32``）。桌面壳
    # 自己的 ``desktop.log`` 在启动清理时就是这种状态，退回就地改写：写入方
    # 以 append 模式打开，下次写会落到新的文件末尾。
    if path.is_symlink():
        return False
    try:
        with path.open("r+", encoding="utf-8", errors="replace", newline="") as handle:
            handle.seek(0)
            handle.write(cleaned)
            handle.truncate()
    except OSError:
        return False
    return True


def scrub_legacy_log_leaks(log_dir: Path | None = None) -> list[Path]:
    """一次性清理历史日志里的明文；返回被就地改写的文件列表。

    ``log_dir`` 省略时用 ``jarvis.log`` 的落点（即数据目录的日志目录）。
    目录不存在、或当前 ``REDACTION_VERSION`` 的 marker 已存在时直接返回。
    """
    try:
        directory = (
            judged_log_path(log_dir)
            if log_dir is not None
            else resolve_log_file(Path("logs") / "jarvis.log").parent
        )
    except ValueError:
        return []
    if not directory.is_dir():
        return []
    marker = directory / f"{LEGACY_SCRUB_MARKER_PREFIX}{REDACTION_VERSION}"
    if marker.is_symlink():
        # Planted link: neither fake "already scrubbed" nor a
        # write-through to its target.
        with contextlib.suppress(OSError):
            marker.unlink()
    elif marker.is_file():
        return []
    try:
        entries = list(directory.iterdir())
    except OSError:
        return []
    rewritten: list[Path] = []
    for entry in entries:
        try:
            if entry.is_symlink() or not entry.is_file():
                continue
        except OSError:
            continue
        name = entry.name
        for log_name in _SCRUB_LOG_NAMES:
            if name == log_name or (
                name.startswith(log_name) and _SCRUB_BACKUP.match(name[len(log_name):])
            ):
                if scrub_log_file(entry):
                    rewritten.append(entry)
                break
    with contextlib.suppress(OSError, ValueError):
        if not marker.is_symlink():
            atomic_write_text(
                marker, f"redaction_version={REDACTION_VERSION}\n")
    return rewritten


# --------------------------------------------------------------------------- #
# 保留策略：按天 + 按量双上限
# --------------------------------------------------------------------------- #

#: 可用环境变量覆盖；默认保守：14 天、每个日志目录最多 256 MiB。
RETENTION_DAYS_ENV = "JARVIS_LOG_RETENTION_DAYS"
RETENTION_BYTES_ENV = "JARVIS_LOG_RETENTION_BYTES"
DEFAULT_RETENTION_DAYS = 14
DEFAULT_RETENTION_BYTES = 256 * 1024 * 1024

#: 最近一次清理的报告（放日志目录；只含文件名与字节数，可进诊断包）。
RETENTION_REPORT_NAME = "retention.json"

#: 界面上保存的保留偏好；与上面的 env 同时存在时 env 优先（界面会明示）。
RETENTION_SETTINGS_ENV = "JARVIS_LOG_RETENTION_SETTINGS_FILE"
RETENTION_SETTINGS_NAME = "log_retention_settings.json"

_ACTIVE_LOG = re.compile(r".+\.log$")
_BACKUP_LOG = re.compile(r".+\.log\.\d+$")


_env_int = partial(env_int, minimum=0)


def retention_settings_path() -> Path:
    """界面保存的保留偏好文件（安装版落在用户数据目录）。"""
    raw = (os.environ.get(RETENTION_SETTINGS_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return resolve_data_dir() / RETENTION_SETTINGS_NAME


def _read_retention_settings() -> dict[str, Any]:
    # settings-check-d: bounded judged document (duplicate keys
    # rejected, unknown/secret keys dropped, never rewritten).
    from .common.settings_value import (
        judged_retention_settings, judged_settings_document)

    path = retention_settings_path()
    try:
        if path.stat().st_size > 1_048_576:
            return {}
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read(1_048_577)
    except OSError:
        return {}
    return judged_retention_settings(judged_settings_document(text))


def _stored_int(payload: dict[str, Any], key: str, default: int) -> int:
    judge = retention_days_or_none if key == "retention_days" \
        else retention_bytes_or_none
    value = judge(payload.get(key))
    return default if value is None else value


def save_retention_limits(retention_days: int, max_total_bytes: int) -> dict[str, int]:
    """持久化界面上的保留设置；重启后仍生效。非法值按 0（不清理）处理。"""
    days = retention_days_or_none(retention_days)
    cap = retention_bytes_or_none(max_total_bytes)
    if days is None or cap is None:
        raise ValueError("invalid log retention limits")
    payload = _read_retention_settings()
    payload.pop("updated_at", None)
    payload["retention_days"] = days
    payload["max_total_bytes"] = cap
    payload["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    target = retention_settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2))
    return {"retention_days": days, "max_total_bytes": cap}


def retention_env_overrides() -> dict[str, bool]:
    """哪些维度正被环境变量覆盖（界面需要明示「改了也不生效」）。"""
    # settings-check-d: garbage env falls back in retention_limits,
    # so it must not read as an effective override here.
    def _effective(name: str) -> bool:
        raw = (os.environ.get(name) or "").strip()
        if not raw or len(raw) > 32:
            return False
        try:
            int(raw)
        except ValueError:
            return False
        return True

    return {
        "retention_days": _effective(RETENTION_DAYS_ENV),
        "max_total_bytes": _effective(RETENTION_BYTES_ENV),
    }


def retention_limits() -> tuple[int, int]:
    """读取保留策略：``(天数, 总字节上限)``；0 表示该维度不清理。

    优先级：环境变量 > 界面保存的设置 > 默认值。后者让「改完重启仍生效」
    成立，前者给运维保留强制覆盖能力。
    """
    stored = _read_retention_settings()
    return (
        _env_int(
            RETENTION_DAYS_ENV,
            _stored_int(stored, "retention_days", DEFAULT_RETENTION_DAYS),
        ),
        _env_int(
            RETENTION_BYTES_ENV,
            _stored_int(stored, "max_total_bytes", DEFAULT_RETENTION_BYTES),
        ),
    )


def log_usage(log_dir: Path | None = None) -> dict[str, Any]:
    """统计一个日志目录的日志占用（只算 ``*.log`` 与 ``*.log.N``）。"""
    directory = (
        judged_log_path(log_dir)
        if log_dir is not None
        else resolve_log_file(Path("logs") / "jarvis.log").parent
    )
    active_bytes = backup_bytes = 0
    active_count = backup_count = 0
    for entry in _retention_candidates(directory):
        try:
            size = entry.stat().st_size
        except OSError:
            continue
        if _ACTIVE_LOG.match(entry.name):
            active_count += 1
            active_bytes += size
        else:
            backup_count += 1
            backup_bytes += size
    return {
        "log_dir": str(directory),
        "total_bytes": active_bytes + backup_bytes,
        "active_bytes": active_bytes,
        "backup_bytes": backup_bytes,
        "active_count": active_count,
        "backup_count": backup_count,
    }


def _retention_candidates(directory: Path) -> list[Path]:
    try:
        entries = list(directory.iterdir())
    except OSError:
        return []
    result: list[Path] = []
    for entry in entries:
        try:
            if not entry.is_file():
                continue
        except OSError:
            continue
        if _ACTIVE_LOG.match(entry.name) or _BACKUP_LOG.match(entry.name):
            result.append(entry)
    return result


def _remove_with_reason(path: Path) -> str | None:
    """删除一个备份；成功返回 ``None``，失败返回用户可读的原因。"""
    try:
        path.unlink()
    except FileNotFoundError:
        return None
    except PermissionError:
        return "文件被其它程序占用，或当前目录没有删除权限"
    except OSError as exc:
        return f"删除失败：{exc.strerror or exc.__class__.__name__}"
    return None


def _write_retention_report(directory: Path, report: dict[str, Any]) -> bool:
    # settings-check-d: predictable tmp name followed a planted
    # symlink and overwrote outside the log dir; atomic sole
    # authority (mkstemp + replace) never follows it.
    from .common.settings_value import judged_retention_report

    try:
        atomic_write_text(
            directory / RETENTION_REPORT_NAME,
            json.dumps(judged_retention_report(report),
                       ensure_ascii=False, indent=2))
        return True
    except (OSError, ValueError):
        return False


def prune_log_retention(
    log_dir: Path | None = None,
    *,
    retention_days: int | None = None,
    max_total_bytes: int | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """按「天数 + 总字节」双上限清理日志目录，并写 ``retention.json`` 报告。

    规则（保守优先，绝不删正在写入的活动日志）：

    * 只删除轮转备份 ``*.log.N``；``*.log`` 由轮转机制自己控制大小；
    * 先按 mtime 删掉超过 ``retention_days`` 的备份（0 = 不按天清理）；
    * 再按 mtime 从最旧开始删，直到日志总字节不超过 ``max_total_bytes``
      （0 = 不按量清理）；
    * 报告写明保留了什么、删了什么、哪些没删掉及原因，只含文件名与字节数，
      可直接进入诊断包。
    """
    directory = (
        judged_log_path(log_dir)
        if log_dir is not None
        else resolve_log_file(Path("logs") / "jarvis.log").parent
    )
    default_days, default_bytes = retention_limits()
    days = default_days if retention_days is None \
        else retention_days_or_none(retention_days)
    cap = default_bytes if max_total_bytes is None \
        else retention_bytes_or_none(max_total_bytes)
    stamp = time.time() if now is None else epoch_or_none(now)
    if days is None or cap is None or stamp is None:
        raise ValueError("invalid log retention prune arguments")

    report: dict[str, Any] = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "policy": (
            f"只删除轮转备份（*.log.N）：超过 {days} 天或目录内日志总量超过 "
            f"{cap} 字节时从最旧开始清理；活动日志不删除。0 表示该维度不清理。"
        ),
        "retention_days": days,
        "max_total_bytes": cap,
        "env_override": retention_env_overrides(),
        "kept": [],
        "deleted": [],
        "failed": [],
        "total_bytes_before": 0,
        "total_bytes_after": 0,
    }
    if not directory.is_dir():
        report["status"] = "日志目录不存在，未执行"
        report["notice"] = "没有找到日志目录，本次没有执行清理。"
        report["report_written"] = False
        return report

    candidates = _retention_candidates(directory)
    sizes: dict[Path, int] = {}
    mtimes: dict[Path, float] = {}
    for path in candidates:
        try:
            stat = path.stat()
        except OSError:
            continue
        sizes[path] = stat.st_size
        mtimes[path] = stat.st_mtime
    report["total_bytes_before"] = sum(sizes.values())

    deleted: list[Path] = []
    reasons: dict[Path, str] = {}
    failed: dict[Path, str] = {}
    for path in sorted(candidates, key=lambda item: mtimes.get(item, stamp)):
        if not _BACKUP_LOG.match(path.name):
            continue
        age_days = (stamp - mtimes.get(path, stamp)) / 86400.0
        if days > 0 and age_days > days:
            error = _remove_with_reason(path)
            if error is None:
                deleted.append(path)
                reasons[path] = f"超过保留天数（{age_days:.1f} 天 > {days} 天）"
            else:
                failed[path] = error

    remaining = [
        path for path in candidates if path not in deleted and path.exists()
    ]
    total = sum(sizes.get(path, 0) for path in remaining)
    if cap > 0:
        for path in sorted(
            (item for item in remaining if _BACKUP_LOG.match(item.name)),
            key=lambda item: mtimes.get(item, stamp),
        ):
            if total <= cap:
                break
            if path in failed:
                continue
            size = sizes.get(path, 0)
            error = _remove_with_reason(path)
            if error is None:
                total -= size
                deleted.append(path)
                reasons[path] = f"超过总量上限（目录内共 {total + size} 字节 > {cap} 字节）"
            else:
                failed[path] = error

    kept = [path for path in candidates if path.exists() and path not in deleted]
    report["total_bytes_after"] = sum(
        sizes.get(path, 0) for path in kept if path.exists()
    )
    report["deleted"] = [
        {
            "name": path.name,
            "bytes": sizes.get(path, 0),
            "reason": reasons.get(path, "清理"),
        }
        for path in sorted(deleted, key=lambda item: item.name)
    ]
    report["kept"] = [
        {
            "name": path.name,
            "bytes": sizes.get(path, 0),
            "age_days": round((stamp - mtimes.get(path, stamp)) / 86400.0, 2),
            "active": bool(_ACTIVE_LOG.match(path.name)),
        }
        for path in sorted(kept, key=lambda item: item.name)
    ]
    report["failed"] = [
        {
            "name": path.name,
            "bytes": sizes.get(path, 0),
            "reason": failed[path],
        }
        for path in sorted(failed, key=lambda item: item.name)
    ]

    if failed:
        report["status"] = "部分完成"
        report["notice"] = (
            f"{len(failed)} 份日志备份没能删除（可能正被其它程序占用，或目录没有"
            f"删除权限）；其余已按策略处理，正在写入的日志未受影响。"
        )
    elif deleted:
        report["status"] = "ok"
        report["notice"] = (
            f"已清理 {len(deleted)} 份日志备份，正在写入的日志未受影响。"
        )
    else:
        report["status"] = "ok"
        report["notice"] = "没有需要清理的日志备份。"

    report["report_written"] = True
    # Return exactly the judged shape that lands on disk and is
    # read back: judged_retention_report injects row defaults
    # (reason/age_days/active), so an un-normalised return never
    # equalled read_retention_report() for the same prune.
    from .common.settings_value import judged_retention_report

    report = judged_retention_report(report)
    written = _write_retention_report(directory, report)
    report["report_written"] = written
    if not written:
        report["notice"] = (
            f"{report['notice']} 清理报告未能写入（日志目录可能只读），"
            "本次结果仅在本进程内可见。"
        )
    return report


def read_retention_report(log_dir: Path) -> dict[str, Any] | None:
    """读最近一次清理报告；不存在或损坏时返回 ``None``。"""
    from .common.settings_value import (
        judged_retention_report, judged_settings_document)

    try:
        path = judged_log_path(log_dir) / RETENTION_REPORT_NAME
        if path.stat().st_size > 1_048_576:
            return None
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read(1_048_577)
    except (OSError, ValueError):
        return None
    payload = judged_settings_document(text)
    return judged_retention_report(payload) if payload else None


class RotatingTextWriter:
    """启动器日志（``launcher.log``）的有界写入器：与网关日志同一套上限。

    启动器日志是 stdout/stderr 的镜像，不是 ``logging`` 记录，所以不能直接挂
    ``logging.Handler``。契约与 :class:`MultiProcessRotatingFileHandler` 一致：

    * 每次 ``write`` 才打开文件，并在 OS 文件锁内完成「看大小 → 轮转 → 追加」，
      另一个进程/另一个启动器实例不会撞上 Windows 的改名共享冲突；
    * **只在行首轮转**，一条记录不会被拆到两个文件里；
    * 落盘前走 :func:`redact_log_text`：启动器会原样打印 argv、数据目录与
      子进程输出，这些内容里带本机用户名路径与环境变量名，不能留给用户转发。
    """

    def __init__(
        self,
        filename: str,
        maxBytes: int = 10 * 1024 * 1024,
        backupCount: int = 3,
        encoding: str = "utf-8",
        redact: bool = True,
    ) -> None:
        judged_max = judged_max_bytes_or_none(maxBytes)
        judged_count = judged_backup_count_or_none(backupCount)
        judged_enc = judged_encoding_or_none(encoding)
        if judged_max is None or judged_count is None or judged_enc is None \
                or judged_bool_or_none(redact) is None:
            raise ValueError("invalid rotating log writer arguments")
        self.baseFilename = os.path.abspath(str(judged_log_path(filename)))
        self.maxBytes = judged_max
        self.backupCount = judged_count
        self.encoding = judged_enc
        self.redact = redact
        self._judged = (self.baseFilename, judged_max, judged_count,
                        judged_enc, redact)
        self._lock_path = self.baseFilename + ".lock"
        self._directory = os.path.dirname(self.baseFilename)
        self._at_line_start = True

    def _effective(self):
        filename = self._judged[0]
        try:
            filename = os.path.abspath(str(judged_log_path(self.baseFilename)))
        except Exception:
            pass
        max_bytes = judged_max_bytes_or_none(self.maxBytes)
        count = judged_backup_count_or_none(self.backupCount)
        return (filename,
                self._judged[1] if max_bytes is None else max_bytes,
                self._judged[2] if count is None else count,
                judged_encoding_or_none(self.encoding) or self._judged[3],
                # Only an exact False disables redaction; a tampered
                # "false" string must never read as a choice either way.
                self.redact if type(self.redact) is bool else self._judged[4])

    def write(self, data: str) -> int:
        if judged_writer_text_or_none(data) is None:
            raise ValueError("invalid log writer data")
        if not data:
            return 0
        filename, _, count, encoding, redact = self._effective()
        if redact:
            text = "".join(
                capped_redact(line, redact_log_text)
                if len(line) > MAX_LOG_LINE_CHARS
                else redact_log_text(line)
                for line in data.splitlines(keepends=True)) or \
                capped_redact(data, redact_log_text)
        else:
            text = data
        incoming = len(text.encode(encoding))
        try:
            with exclusive_file_lock(filename + ".lock", description="启动器日志"):
                if self._at_line_start and self._needs_rollover(incoming):
                    rotate_backups(filename, count)
                self._append(text)
        except Exception:  # noqa: BLE001 - 日志写不下去也不能打断启动流程
            with contextlib.suppress(OSError):
                self._append(text)
        self._at_line_start = text.endswith(("\n", "\r"))
        return len(data)

    def flush(self) -> None:
        # 每次 write 都是 open/append/close，无需额外 flush。
        return None

    def close(self) -> None:
        return None

    def isatty(self) -> bool:
        return False

    def _needs_rollover(self, incoming: int) -> bool:
        filename, max_bytes, _, _, _ = self._effective()
        return _rollover_needed(filename, max_bytes, incoming)

    def _append(self, text: str) -> None:
        filename, _, _, encoding, _ = self._effective()
        _append_log_text(os.path.dirname(filename), filename, encoding, text)


def resolve_log_config_path(default: Path | None = None) -> Path:
    """Return the configured log-config path (env override wins)."""
    raw = (os.environ.get(LOG_CONFIG_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return default or DEFAULT_LOG_CONFIG
