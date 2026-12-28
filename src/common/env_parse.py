"""环境变量解析唯一权威（backend-five11 分片D 收敛）。

此前同一判断散在多处逐字重复：env 数值解析（disk_pressure /
load_shed / memory_watchdog）、默认开的开关判断（disk_pressure /
load_shed / memory_watchdog / kernels.plugin / knowledge.embedding /
integrations 五家端口 enabled）、NO_PROXY 方括号条目清理
（media.providers / voice.stt）。本模块是唯一实现，各处保留原名
委托，语义逐字等价：

* 数值：空/未设/非法一律回落默认值，绝不抛。
* 开关：未设/空串/非法值回落 ``default``（flag-sweep：
  此前其余非空值一律视为开，``disabled``/垃圾值把默认关的
  opt-in 开关误开）；词表唯一权威 bool_value。
  注意 ``src.data_retention._env_flag`` 语义不同（显式空串=关），
  刻意不并入本权威。
* NO_PROXY：方括号/坏端口条目改写保留绕过意图（proxy-check-b），
  垃圾/超限删除；无变化不回写。

本模块只读 ``os.environ`` 本名，不做旧名回退（旧名回退的唯一
权威是 ``src.common.env_compat.get_env``，两件事不混）。
"""
from __future__ import annotations

import logging
import math
import os

#: 显式关闭值（开关判断唯一口径）。
OFF_VALUES = ("0", "false", "no", "off", "disabled")

# bool-check-b: exact name/default/bounds shapes.  Garbage
# defaults were returned verbatim (nan/container/"false" read
# as usable values), evil int/float hooks ran in clamps and
# comparisons, and an evil/container env name crashed lookup.
_MAX_ENV_NAME = 256
_MAX_ENV_RAW = 65536
_MAX_ENV_NUMERIC_RAW = 256


def _judged_name(name) -> str | None:
    if type(name) is not str or not name or len(name) > _MAX_ENV_NAME:
        return None
    if "=" in name or "\x00" in name:
        return None
    return name


def _raw_env(name) -> str | None:
    judged = _judged_name(name)
    if judged is None:
        return None
    value = os.environ.get(judged)
    if value is None or len(value) > _MAX_ENV_RAW:
        return None
    return value


def _numeric_raw(name) -> str:
    value = _raw_env(name)
    if value is None or len(value) > _MAX_ENV_NUMERIC_RAW:
        return ""
    return value.strip()


def _exact_int(value, fallback: int = 0) -> int:
    return value if type(value) is int else fallback


def _exact_bound(value) -> int | None:
    return value if type(value) is int else None


def _exact_float(value, fallback: float = 0.0) -> float:
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            return fallback
        if math.isfinite(number):
            return number
    return fallback


def env_str(name: str, default: str | None = "") -> str | None:
    """env 字符串唯一判定：去空白，空/未设回落 default。"""
    # bool-check-c: a huge default rode out verbatim.
    judged_default = default if default is None or (
        type(default) is str
        and len(default) <= _MAX_ENV_RAW) else ""
    value = (_raw_env(name) or "").strip()
    return value or judged_default


def truthy_in(value, values) -> bool:
    """开关词表唯一判定：str(value or "") 去空白小写后查表。

    词表由调用方绑定（startup_profile 同表；automation gate
    装配闸词表已随判定移入 TS 核 automation-gate、
    tasks.reminders 多 enabled）；sensitive_routing/firewall
    语义不同刻意分离。
    """
    # flag-check: exact shapes only -- str(value) ran evil
    # __str__ hooks and container reprs, an evil values
    # container forged membership, huge words copied whole.
    if type(values) not in (set, frozenset, tuple, list) \
            or len(values) > 64:
        return False
    # bool-check-c: shadow spellings read as themselves,
    # same canonical word as the bool authority.
    from src.common.bool_value import judged_bool_word

    word = judged_bool_word(value)
    if word is None:
        return False
    return any(judged_bool_word(v) == word for v in values)


def env_int(name: str, default: int, *, minimum: int | None = None,
            maximum: int | None = None, clamp_default: bool = False,
            empty_clamps_default: bool = False,
            parse_float: bool = False,
            warn_logger: logging.Logger | None = None,
            warn_message: str | None = None) -> int:
    """env 整数唯一判定（backend-five17 收 jarvis/providers/
    kernels.audit/logging_config 四份）。

    空/非法回落 default；minimum/maximum clamp 已解析值。
    clamp_default：默认也 clamp（jarvis）；empty_clamps_default：
    仅空值走默认时 clamp、非法不 clamp（providers）；
    parse_float：int(float()) 口径（kernels.audit）。
    warn_logger：非法值 warning 一次（auth TTL 两处，
    backend-five22；文案与原 auth 版逐字一致）；warn_message
    绑定文案差（scheduler_host 握手次数中文版，backend-five24，
    %-格式 (name, raw, default)）。
    process_supervisor 的 fail-fast 版刻意分离。
    """
    default = _exact_int(default)
    minimum = _exact_bound(minimum)
    maximum = _exact_bound(maximum)
    raw = _numeric_raw(name)
    if not raw:
        value = default
        return _clamp_env_int(value, minimum, maximum) \
            if (clamp_default or empty_clamps_default) else value
    try:
        value = int(float(raw)) if parse_float else int(raw)
    except (ValueError, OverflowError):
        if isinstance(warn_logger, logging.Logger):
            warn_logger.warning(
                warn_message if type(warn_message) is str
                else "%s=%r is not a number -- using %d",
                _judged_name(name) or "?", raw, default)
        return _clamp_env_int(default, minimum, maximum) \
            if clamp_default else default
    return _clamp_env_int(value, minimum, maximum)


def _clamp_env_int(value: int, minimum: int | None,
                   maximum: int | None) -> int:
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


def env_float(name: str, default: float) -> float:
    default = _exact_float(default)
    try:
        value = float(_numeric_raw(name) or default)
    except ValueError:
        return default
    # nan/inf are not usable durations/factors (duration-sweep):
    # nan comparisons are all False, so clamps downstream would
    # silently pick an endpoint. Treat as illegal -> default.
    return value if math.isfinite(value) else default


def env_positive_float(name: str, default: float, *,
                       logger: logging.Logger | None = None) -> float:
    """env 正数秒数唯一判定（backend-five19）。

    temp_sweep 两处与 tasks._queue_paths 此前逐字复制：空/未设回
    默认（不告警）；非法或非正回默认并 warning 一次。告警 logger
    由调用方绑定（绑模块名），判定只此一处。与 env_float 的静默
    回落口径不同，刻意分离。
    """
    default = _exact_float(default)
    if default < 0:
        default = 1.0
    # default == 0 is a real "disabled" default (boot traceback
    # interval); coercing it to 1.0 turned garbage/empty env
    # into a 1s dump interval instead of off.
    raw = _numeric_raw(name)
    if not raw:
        return default
    log = logger if isinstance(logger, logging.Logger) \
        else logging.getLogger(__name__)
    try:
        value = float(raw)
    except ValueError:
        log.warning("%s=%r 不是合法秒数，使用默认 %.0fs", _judged_name(name) or "?", raw, default)
        return default
    if not math.isfinite(value) or value <= 0:
        log.warning("%s=%r 必须为正数，使用默认 %.0fs", _judged_name(name) or "?", raw, default)
        return default
    return value


def env_interval_seconds(name: str, default: float,
                         minimum: float) -> float:
    """env 间隔秒数 fail-fast 唯一判定（backend-five21）。

    local_handlers 四个 interval 此前逐字复制：未设/空回默认；
    非法或低于 minimum 直接抛 ValueError（配置错误不静默回落，
    与 env_float/env_positive_float 的回落口径刻意分离）。
    """
    if _judged_name(name) is None:
        raise ValueError("env name must be text")
    # bool-check-c: a huge int minimum crashed float()
    # with OverflowError instead of the fail-fast shape.
    minimum = _exact_float(minimum, float("nan"))
    if not math.isfinite(minimum):
        raise ValueError("minimum must be finite")
    default = _exact_float(default)
    raw = _numeric_raw(name)
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum:g}s")
    return value


def env_clamped_float(name: str, default: float, minimum: float, *,
                      logger: logging.Logger | None = None) -> float:
    """env 秒数 warning+下限 clamp 唯一判定（backend-five22）。

    gateway/main 五个调度/预热秒数此前逐字复制：空/未设回默认
    （不告警）；非法回默认并 warning 一次；合法值 clamp 到
    minimum（负数不回落、只钳下限）。与 env_float 静默回落、
    env_positive_float 非正回落、env_interval_seconds fail-fast
    三口径刻意分离。告警 logger 由调用方绑定（绑模块名）。
    """
    minimum = _exact_float(minimum)
    default = _exact_float(default, minimum)
    raw = _numeric_raw(name)
    if raw:
        try:
            value = float(raw)
            if not math.isfinite(value):
                raise ValueError(raw)
            return max(minimum, value)
        except ValueError:
            log = logger if isinstance(logger, logging.Logger) \
                else logging.getLogger(__name__)
            log.warning("%s 不是数字，按默认 %gs",
                        _judged_name(name) or "?", default)
    return default


def env_hour(name: str, default: int) -> int:
    """env 整点小时唯一判定（backend-five23）：content_patrol /
    morning_brief / daily_summary 此前各写一份——空/非法/越界
    （不在 0..23）一律回落 default，绝不 clamp 到 23。"""
    if type(default) is not int or not 0 <= default <= 23:
        default = 0
    raw = _numeric_raw(name)
    if raw:
        try:
            value = int(raw)
        except ValueError:
            return default
        if 0 <= value <= 23:
            return value
    return default


def env_failfast_int(name: str, default: int, minimum: int,
                     *, minimum_suffix: str = "",
                     maximum: int | None = None) -> int:
    """env 整数 fail-fast 唯一判定（backend-five23）：local_scheduler
    并发/队列与 system_jobs 恢复间隔此前各写一份——未设/空回默认；
    非法或低于 minimum 直接抛 ValueError（配置错误不静默回落，
    与 env_int 回落口径刻意分离）。minimum_suffix 绑定文案差
    （system_jobs 的 "s, got N"）。"""
    if _judged_name(name) is None or type(minimum) is not int \
            or (maximum is not None and type(maximum) is not int):
        raise ValueError("env bounds must be integers")
    default = _exact_int(default)
    raw = _numeric_raw(name)
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if value < minimum:
        # bool-check-c: str.format ran attribute access
        # ({value.__class__}) and crashed on {0}; only the
        # plain {value} placeholder is honoured.
        suffix = minimum_suffix.replace("{value}", str(value)) \
            if type(minimum_suffix) is str \
            and len(minimum_suffix) <= 64 \
            and "{" not in minimum_suffix.replace(
                "{value}", "") \
            and "}" not in minimum_suffix.replace(
                "{value}", "") else ""
        raise ValueError(f"{name} must be >= {minimum}{suffix}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def env_flag(name: str, default: bool = True) -> bool:
    from src.common.bool_value import parse_bool_or_none
    if _judged_name(name) is None:
        return False
    # bool-check-c: an oversized padded "false" read as
    # unset and landed on a default-on caller; judge the
    # raw value (bounded core) instead of the capped read.
    parsed = parse_bool_or_none(os.environ.get(name))
    # flag-check: garbage default never reads ON verbatim.
    return (default is True) if parsed is None else parsed


def sanitize_no_proxy_env() -> None:
    """删掉 NO_PROXY 里带方括号的 IPv6 条目（如 [fd8b:...::1]）。

    本机沙箱的 NO_PROXY 含这类条目，Python 的代理旁路解析会把它当
    host:port 读，报 ``ValueError: Invalid port: ':1]'``，httpx /
    faster-whisper 出网即炸。用户机器上一般没这类条目；只删含
    ``[`` 的条目，其余原样保留。
    """
    # proxy-check-b: judgement sole authority proxy_value --
    # bracketed/bad-port entries are rewritten keeping the bypass
    # intent instead of deleted; garbage/oversized reads dropped.
    from src.common.proxy_value import judged_no_proxy_env

    for name in ("NO_PROXY", "no_proxy"):
        raw = os.environ.get(name)
        if not raw:
            continue
        cleaned = judged_no_proxy_env(raw)
        if cleaned is None:
            del os.environ[name]
        elif cleaned != raw:
            os.environ[name] = cleaned


def demo_seed_enabled() -> bool:
    """演示种子数据 opt-in 唯一判定：``JARVIS_DEMO_SEED`` 精确等于 "1"。

    此前 cli 的 cost/org/solution 三处各写一份逐字相同判断。
    语义刻意不放宽：``true``/``" 1"``/旧名 ``LIUHAO_DEMO_SEED``
    均不算开（旧名回退是 env_compat 的事，不在此合并），
    演示数据绝不默认混入生产面状态。
    """
    return os.environ.get("JARVIS_DEMO_SEED") == "1"


__all__ = [
    "OFF_VALUES",
    "env_str",
    "truthy_in",
    "demo_seed_enabled",
    "env_flag",
    "env_float",
    "env_int",
    "env_clamped_float",
    "env_interval_seconds",
    "env_hour",
    "env_failfast_int",
    "sanitize_no_proxy_env",
]
