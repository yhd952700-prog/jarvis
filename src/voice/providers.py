"""语音引擎提供者抽象（大升级 U3）。

此前 STT/TTS 只有本机引擎、且调用方（gateway/voice.py）直接绑死
``transcribe_audio`` / ``synthesize_speech`` 两个函数：想接云端识别
只能改调用方。本模块把三段（识别 / 合成 / 唤醒后处理）收成可插拔的
provider：

* ``local``（默认）：本机离线引擎（faster-whisper / whisper.cpp、
  Kokoro），录音不出本机——默认行为与升级前逐字一致；
* ``openai``：OpenAI 兼容的 ``/audio/transcriptions`` 与 ``/audio/speech``，
  显式配置才启用（环境变量或语音设置文件），Key 只从环境变量读、
  绝不进日志/状态/响应。

唤醒段：设备端流式唤醒（Vosk/sherpa，见 wake.py）之外，补一个纯文本
后处理 ``extract_wake_command``——识别文字里命中唤醒词后剥出命令本体，
供"整段录音转写再唤醒"的链路复用同一套唤醒词口径。

配置口径（优先级：环境变量 > 语音设置文件 > 默认 local）：
``JARVIS_VOICE_STT_PROVIDER`` / ``JARVIS_VOICE_TTS_PROVIDER``；
云端连接：``JARVIS_VOICE_OPENAI_BASE_URL`` / ``JARVIS_VOICE_OPENAI_KEY`` /
``JARVIS_VOICE_STT_MODEL``（默认 whisper-1）/ ``JARVIS_VOICE_TTS_MODEL``
（默认 tts-1）/ ``JARVIS_VOICE_TTS_VOICE``（默认 alloy）。

云端 TTS 成本上限（Phase 4 stubs 线，英文 TTS 真接通的条件）：
``JARVIS_VOICE_TTS_DAILY_CAP_USD``（默认 1.00）/
``JARVIS_VOICE_TTS_MONTHLY_CAP_USD``（默认 5.00）。每次云端合成前先
按字符算预估成本（价目见 ``TTS_CHAR_PRICES_USD_PER_MILLION``），当日/
当月已花 + 本次预估超任一上限即显性拒绝（``TtsBudgetExceededError``，
调用前拒绝、不发请求、不花钱）；成功后把本次预估成本记进台账
（``<数据目录>/voice/cloud_tts_spend.json``，按 UTC 日/月汇总）。
本机引擎不花钱，成本恒为 0.0，不走台账。

预算判定唯一引擎（core-fusion 第四批 A，语义收编入 integration）：
日/月上限的阈值判定只来自 TS 核心 ``sidecar/src/budget-policy.ts``
（IPC ``budget.policy``），经 Python adapter
``budget_policy.evaluate_usd_budget`` 调用（billed_micro_usd 保
sub-cent 精度）；本模块旧自研比较（已花 + 预估 > 上限）已删除，
只剩价目/台账/上限配置与适配，绝不复活第二判定/双写。TS 核心
不可用时 fail-closed 抛错，绝不回落本地判定、绝不伪造 ok。用户
自设上限的硬执行（调用前拒绝、不发请求）仍归本模块调用方，与
员工上限/a2a cap 同口径；软预算面 ``blocks_work`` 恒 False 不受
影响。未知模型未定价：按最高已知字符价保守估算（绝不按 0），
同时以 unpriced_event_count 进引擎产软警告，不单独硬拦。Space
层：台账 per-Space 拆分 + 账户总额权威，observed 恒为总额防跨
Space 漏拦；gateway speak/status 的 space_id 服务端验 membership，
Bot voice_speak 只认服务端 contextvar。
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.common.engines import EngineUnavailableError, data_dir

from .stt import TranscribeResult, stt_status, transcribe_audio
from .tts import DEFAULT_VOICE, SynthResult, synthesize_speech, tts_status
from .wake import WAKE_WORD, contains_wake_word, wake_status

logger = logging.getLogger("jarvis.voice.providers")

#: TTS 花费台账写事务进程内锁（跨进程靠 json_ledger_write_txn 文件锁）。
_TTS_SPEND_LOCK = threading.RLock()

_CLOUD_HINT = (
    "云端语音还没配好：设置 JARVIS_VOICE_OPENAI_BASE_URL 与 "
    "JARVIS_VOICE_OPENAI_KEY 后重试；或把语音引擎切回本机（local）。"
)


def _settings_file_providers() -> Dict[str, str]:
    """语音设置文件里的 provider 选择（settings.py 只管调参数，这里只读原始键）。"""
    try:
        from .settings import settings_path

        path = settings_path()
        if path.is_file():
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                return {
                    str(key): str(value)
                    for key, value in loaded.items()
                    if key in {"stt_provider", "tts_provider"}
                }
    except Exception:  # noqa: BLE001 - 设置读不到就按默认，不阻断语音
        pass
    return {}


def configured_provider(kind: str) -> str:
    """kind = 'stt' | 'tts' → 'local' | 'openai'（默认 local）。"""
    # Provider-check C: container kind crashed .upper(); unknown
    # kinds fail closed to local (no cloud spend).
    if not isinstance(kind, str) or kind not in {"stt", "tts"}:
        return "local"
    env_name = f"JARVIS_VOICE_{kind.upper()}_PROVIDER"
    raw = (os.environ.get(env_name) or "").strip().lower()
    if raw in {"local", "openai"}:
        return raw
    from_file = _settings_file_providers().get(f"{kind}_provider", "").strip().lower()
    if from_file in {"local", "openai"}:
        return from_file
    return "local"


def _cloud_config() -> Dict[str, str]:
    # Timbre-sweep 2026-12-26: configured cloud voice is
    # judged by the timbre authority here, so status and
    # synthesis show/send the same effective voice; blank
    # or junk env values read as the shipped default.
    from src.common.timbre_value import cloud_voice_or_default

    return {
        "base_url": (os.environ.get("JARVIS_VOICE_OPENAI_BASE_URL") or "").strip(),
        "api_key": (os.environ.get("JARVIS_VOICE_OPENAI_KEY") or "").strip(),
        "stt_model": (os.environ.get("JARVIS_VOICE_STT_MODEL") or "whisper-1").strip(),
        "tts_model": (os.environ.get("JARVIS_VOICE_TTS_MODEL") or "tts-1").strip(),
        "tts_voice": cloud_voice_or_default(
            os.environ.get("JARVIS_VOICE_TTS_VOICE"), None),
    }


def _require_cloud_config() -> Dict[str, str]:
    config = _cloud_config()
    if not config["base_url"] or not config["api_key"]:
        raise EngineUnavailableError("云端语音引擎未配置。", _CLOUD_HINT)
    return config


def _cloud_post(path: str, config: Dict[str, str], **kwargs: Any):
    """云端语音 HTTP 调用：Key 只进请求头；失败只抛中性 RuntimeError。"""
    from src.common.http_client import http_request

    url = config["base_url"].rstrip("/") + path
    try:
        # 旧面 proxies 全 None 直连 → trust_env=False；files/data/json
        # 经单出口透传（STT multipart / TTS json）。
        response = http_request(
            "POST",
            url,
            headers={"Authorization": f"Bearer {config['api_key']}"},
            timeout=60,
            trust_env=False,
            **kwargs,
        )
    except Exception as exc:  # noqa: BLE001 - 连接类失败统一中性化
        raise RuntimeError(f"云端语音服务连接失败（{type(exc).__name__}）") from exc
    if response.status_code >= 400:
        # 不回显上游原文（可能含请求细节），只报状态码这一层事实。
        raise RuntimeError(f"云端语音服务返回 HTTP {response.status_code}")
    return response


# --- 云端 TTS 成本上限 --------------------------------------------------- #
# 价目：OpenAI 官方定价页（2026-12-08 实查，developers.openai.com 模型页）：
# tts-1 $15 / 100 万字符、tts-1-hd $30 / 100 万字符，均按发送字符计
# （含空格标点换行）。注意：OpenAI 废弃页把 tts-1 系标为 2027-01-06 停用，
# 换模型时须重核价目再改这张表，不许凭记忆沿用旧价。
TTS_CHAR_PRICES_USD_PER_MILLION: Dict[str, float] = {
    "tts-1": 15.0,
    "tts-1-hd": 30.0,
}
#: 未知模型（例如 gpt-4o-mini-tts，按 token 计价、本模块不估 token）一律
#: 按已知最高字符价保守估算，并把 price_basis 标为 fallback，不低估账。
TTS_FALLBACK_PRICE_USD_PER_MILLION = 30.0
#: 默认上限（USD）：云端 TTS 默认就是关闭的（provider 默认 local），上限
#: 只在主人显式启用云端后生效；默认值取极低档，日 $1 / 月 $5。
DEFAULT_TTS_DAILY_CAP_USD = 1.0
DEFAULT_TTS_MONTHLY_CAP_USD = 5.0


class TtsBudgetExceededError(RuntimeError):
    """云端 TTS 成本上限拒绝：调用前拦住，不发请求、不花钱。"""

    def __init__(
        self,
        estimated_cost_usd: float,
        chars: int,
        model: str,
        daily_spent_usd: float,
        daily_cap_usd: float,
        monthly_spent_usd: float,
        monthly_cap_usd: float,
        evaluations: Optional[Dict[str, Any]] = None,
    ) -> None:
        # speech-check-b: direct garbage used to crash formatting
        # and echo the model; normalize every field once.
        from src.common.voice_shape_value import (
            chars_or_zero, cost_or_zero, evaluations_or_empty,
            label_or_empty)
        self.estimated_cost_usd = cost_or_zero(estimated_cost_usd)
        self.chars = chars_or_zero(chars)
        self.model = label_or_empty(model) or "unknown"
        self.daily_spent_usd = cost_or_zero(daily_spent_usd)
        self.daily_cap_usd = cost_or_zero(daily_cap_usd)
        self.monthly_spent_usd = cost_or_zero(monthly_spent_usd)
        self.monthly_cap_usd = cost_or_zero(monthly_cap_usd)
        #: 引擎判定视图（daily/monthly evaluation_view），拒绝理由可溯源。
        self.evaluations = evaluations_or_empty(evaluations)
        estimated_cost_usd = self.estimated_cost_usd
        chars = self.chars
        model = self.model
        daily_spent_usd = self.daily_spent_usd
        daily_cap_usd = self.daily_cap_usd
        monthly_spent_usd = self.monthly_spent_usd
        monthly_cap_usd = self.monthly_cap_usd
        super().__init__(
            "云端语音合成已超成本上限，本次未调用、未花钱："
            f"本次预估 ${estimated_cost_usd:.4f}（{chars} 字，{model}）；"
            f"今日已花 ${daily_spent_usd:.4f} / 上限 ${daily_cap_usd:.2f}；"
            f"本月已花 ${monthly_spent_usd:.4f} / 上限 ${monthly_cap_usd:.2f}。"
            "调高 JARVIS_VOICE_TTS_DAILY_CAP_USD / JARVIS_VOICE_TTS_MONTHLY_CAP_USD 后重试，"
            "或把语音引擎切回本机（local）。"
        )


def _cap_from_env(name: str, default: float) -> float:
    """读上限环境变量：非法/负数一律回落到默认值，绝不因配错而放开上限。"""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    from src.common.money_amount import finite_nonnegative
    value = finite_nonnegative(raw)
    return default if value is None else value


def tts_daily_cap_usd() -> float:
    return _cap_from_env("JARVIS_VOICE_TTS_DAILY_CAP_USD", DEFAULT_TTS_DAILY_CAP_USD)


def tts_monthly_cap_usd() -> float:
    return _cap_from_env("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", DEFAULT_TTS_MONTHLY_CAP_USD)


def estimate_tts_cost_usd(model: str, chars: int) -> Dict[str, Any]:
    """云端 TTS 本次预估成本（调用前算，不发请求）。

    已知模型按官方字符价；未知模型按最高已知字符价保守估算，
    ``price_basis`` 标明是官方价还是保守回落价，不谎报精确价。
    """
    # Provider-check C: container model crashed .strip(); garbage
    # reads unknown (conservative fallback price), only an absent
    # model keeps the tts-1 default.
    from src.common.provider_value import model_or_none
    if model is None or (isinstance(model, str) and not model.strip()):
        name = "tts-1"
    else:
        name = model_or_none(model) or "unknown"
    if name in TTS_CHAR_PRICES_USD_PER_MILLION:
        rate = TTS_CHAR_PRICES_USD_PER_MILLION[name]
        basis = "openai-listed"
    else:
        rate = TTS_FALLBACK_PRICE_USD_PER_MILLION
        basis = "fallback-highest-known"
    from src.common.voice_value import char_count_or_zero

    count = char_count_or_zero(chars)
    return {
        "model": name,
        "chars": count,
        "price_per_million_usd": rate,
        "estimated_cost_usd": round(count * rate / 1_000_000, 6),
        "price_basis": basis,
    }


def _tts_spend_path():
    """云端 TTS 台账文件：环境变量可指到别处（测试隔离用），默认数据目录。"""
    override = (os.environ.get("JARVIS_VOICE_TTS_SPEND_FILE") or "").strip()
    if override:
        from pathlib import Path

        return Path(override)
    return data_dir() / "voice" / "cloud_tts_spend.json"


def _normalize_space_id(space_id: str = "") -> str:
    """Space 归一：空/``global`` 都是未绑（不是 id），其余原样去空白。"""
    # Provider-check C: container space rode as repr bucket; garbage
    # must not merge into the global spend ledger either.
    if space_id is None or space_id == "":
        return ""
    if not isinstance(space_id, str) or any(
            ord(ch) < 0x20 or ord(ch) == 0x7F for ch in space_id):
        raise ValueError("space_id must be a string")
    space = space_id.strip()
    return "" if space == "global" else space


def _load_tts_spend() -> Dict[str, Any]:
    """读台账：文件缺失/损坏都按空账处理（不阻断语音），损坏记一条日志。

    格式：``days``/``months`` 账户总额（判定权威，旧格式即此）+
    ``spaces`` per-Space 拆分 ``{space_id: {days, months}}``（后加层，
    旧台账无此键按空拆分读、总额全归未绑）。拆分损坏条目丢弃，
    绝不因此调低总额（防漏拦）。"""
    path = _tts_spend_path()
    empty = {"days": {}, "months": {}, "spaces": {}}
    try:
        if path.stat().st_size > 4 * 1024 * 1024:
            logger.warning("云端 TTS 台账过大，按空账处理：%s", path)
            return empty
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty
    except Exception as exc:  # noqa: BLE001 - 台账损坏不许拖垮语音
        logger.warning("云端 TTS 台账读失败，按空账处理：%s（%s）", path, exc)
        return empty
    if not isinstance(loaded, dict):
        return empty

    def _window(raw, key_len):
        if not isinstance(raw, dict):
            return {}
        from src.common.voice_value import spend_usd_or_zero
        out = {}
        for key, value in list(raw.items())[:10000]:
            if type(key) is str and len(key) == key_len and \
                    all(ch.isdigit() or ch == "-" for ch in key):
                out[key] = spend_usd_or_zero(value)
        return out

    days = _window(loaded.get("days"), 10)
    months = _window(loaded.get("months"), 7)
    spaces: Dict[str, Any] = {}
    raw_spaces = loaded.get("spaces")
    if isinstance(raw_spaces, dict):
        for raw_id, entry in list(raw_spaces.items())[:10000]:
            try:
                space = _normalize_space_id(raw_id)
            except ValueError:
                continue  # bad stock row skipped, never crashes status
            if not space or not isinstance(entry, dict):
                continue
            spaces[space] = {
                "days": _window(entry.get("days"), 10),
                "months": _window(entry.get("months"), 7),
            }
    return {"days": days, "months": months, "spaces": spaces}


def _space_spend(ledger: Dict[str, Any], space: str, day_key: str, month_key: str):
    entry = ledger.get("spaces", {}).get(space) or {}
    from src.common.voice_value import spend_usd_or_zero

    return (
        spend_usd_or_zero((entry.get("days") or {}).get(day_key)),
        spend_usd_or_zero((entry.get("months") or {}).get(month_key)),
    )


def _save_tts_spend(ledger: Dict[str, Any]) -> None:
    """写台账：临时文件 + 原子替换；写失败只记日志（本次已花过，不重算）。"""
    path = _tts_spend_path()
    try:
        from src.common.atomic_write import atomic_write_text

        atomic_write_text(
            path, json.dumps(ledger, ensure_ascii=False, sort_keys=True))
    except Exception as exc:  # noqa: BLE001 - 台账写失败不许拖垮语音
        logger.warning("云端 TTS 台账写失败：%s（%s）", path, exc)


def _today_month_keys(now: Optional[datetime] = None) -> tuple:
    from src.common.voice_shape_value import moment_or_none

    moment = moment_or_none(now) or datetime.now(timezone.utc)
    return moment.strftime("%Y-%m-%d"), moment.strftime("%Y-%m")


def _tts_budget_evaluations(
    *,
    daily_observed_usd: float,
    monthly_observed_usd: float,
    daily_cap_usd: float,
    monthly_cap_usd: float,
    unpriced_event_count: int,
    space_id: str = "",
    now: Optional[datetime] = None,
):
    """日/月两窗判定委托唯一引擎（旧自研阈值比较已删）。

    窗口聚合归台账（UTC 日/月键）；引擎 monthly 用
    calendar_month_utc 与台账月键一致，daily 无上游 calendar-day
    形状，用 lifetime 只判阈值（ai/budget 同先例，不谎报窗口界）。
    上限是用户自设花费上限：hard_stop 语义判定、硬执行归调用方。
    Space 后加层：评估绑 scope（space 给定即 scope=space，"global"
    不是 id 归一为未绑）；observed 恒为账户总额而非 Space 切片，
    任一 Space 都不能靠过滤自身切片越过账户上限（防漏拦）。
    """
    from src.integrations.paperclip.budget_policy import (
        BudgetScopeType,
        BudgetWindowKind,
        evaluate_usd_budget,
        evaluation_view,
    )

    from src.common.voice_shape_value import moment_or_none

    now = moment_or_none(now)
    space = _normalize_space_id(space_id)
    scope_type = BudgetScopeType.SPACE if space else BudgetScopeType.AGENT
    scope_id = space or "voice:cloud-tts"
    daily = evaluate_usd_budget(
        limit_usd=daily_cap_usd,
        observed_usd=daily_observed_usd,
        scope_type=scope_type,
        scope_id=scope_id,
        space_id=space,
        window_kind=BudgetWindowKind.LIFETIME,
        hard_stop_enabled=True,
        unpriced_event_count=unpriced_event_count,
        now=now,
    )
    monthly = evaluate_usd_budget(
        limit_usd=monthly_cap_usd,
        observed_usd=monthly_observed_usd,
        scope_type=scope_type,
        scope_id=scope_id,
        space_id=space,
        window_kind=BudgetWindowKind.CALENDAR_MONTH_UTC,
        hard_stop_enabled=True,
        unpriced_event_count=unpriced_event_count,
        now=now,
    )
    views = {"daily": evaluation_view(daily), "monthly": evaluation_view(monthly)}
    return space, daily, monthly, views


def tts_cloud_budget_status(
    now: Optional[datetime] = None, space_id: str = ""
) -> Dict[str, Any]:
    """云端 TTS 成本现状：上限 / 今日已花 / 本月已花 / 各剩多少。

    判定与剩余只来自唯一引擎 evaluation；未知模型未定价时
    price_basis=fallback-highest-known、unpriced=True、
    cost_complete=False，引擎产软警告（绝不按 0 判 ok）。
    ``blocks_work`` 恒 False：本面只报账，硬拒绝只发生在
    check_tts_budget 的用户自设上限执行点。Space 拆分：带 space_id
    只露自身切片（``space_spent_*``），不露他 Space；未绑（账户
    视图）露全拆分 ``spend_by_space_*`` + ``unbound_spent_*``，
    拆分 + 未绑 = 账户总额。判定 observed 恒总额（防漏拦）。
    """
    ledger = _load_tts_spend()
    day_key, month_key = _today_month_keys(now)
    daily_cap = tts_daily_cap_usd()
    monthly_cap = tts_monthly_cap_usd()
    from src.common.voice_value import spend_usd_or_zero

    spent_today = spend_usd_or_zero(ledger["days"].get(day_key))
    spent_month = spend_usd_or_zero(ledger["months"].get(month_key))
    space_norm = _normalize_space_id(space_id)
    by_space_today = {
        sid: _space_spend(ledger, sid, day_key, month_key)[0]
        for sid in sorted(ledger.get("spaces", {}))
    }
    by_space_month = {
        sid: _space_spend(ledger, sid, day_key, month_key)[1]
        for sid in sorted(ledger.get("spaces", {}))
    }
    # 只报当窗有花费的 Space；未绑 = 总额 - 拆分和（旧台账全归未绑）。
    by_space_today = {k: v for k, v in by_space_today.items() if v}
    by_space_month = {k: v for k, v in by_space_month.items() if v}
    unbound_today = round(spent_today - sum(by_space_today.values()), 6)
    unbound_month = round(spent_month - sum(by_space_month.values()), 6)
    own_today, own_month = (
        _space_spend(ledger, space_norm, day_key, month_key)
        if space_norm
        else (0.0, 0.0)
    )
    model = _cloud_config()["tts_model"]
    priced = model in TTS_CHAR_PRICES_USD_PER_MILLION
    rate = TTS_CHAR_PRICES_USD_PER_MILLION.get(model, TTS_FALLBACK_PRICE_USD_PER_MILLION)
    space, daily, monthly, views = _tts_budget_evaluations(
        daily_observed_usd=spent_today,
        monthly_observed_usd=spent_month,
        daily_cap_usd=daily_cap,
        monthly_cap_usd=monthly_cap,
        unpriced_event_count=0 if priced else 1,
        space_id=space_id,
        now=now,
    )
    result = {
        "model": model,
        "price_per_million_usd": rate,
        "price_basis": "openai-listed" if priced else "fallback-highest-known",
        "unpriced": not priced,
        "cost_complete": priced,
        "blocks_work": False,
        "space_id": space,
        "daily_cap_usd": daily_cap,
        "monthly_cap_usd": monthly_cap,
        "spent_today_usd": spent_today,
        "spent_this_month_usd": spent_month,
        "remaining_today_usd": round(max(0, daily.remaining_amount) / 1_000_000, 6),
        "remaining_this_month_usd": round(max(0, monthly.remaining_amount) / 1_000_000, 6),
        "evaluations": views,
        "ledger_path": str(_tts_spend_path()),
    }
    if space:
        result["space_spent_today_usd"] = own_today
        result["space_spent_this_month_usd"] = own_month
    else:
        result["spend_by_space_today_usd"] = by_space_today
        result["spend_by_space_this_month_usd"] = by_space_month
        result["unbound_spent_today_usd"] = unbound_today
        result["unbound_spent_this_month_usd"] = unbound_month
    return result


def check_tts_budget(
    estimated_cost_usd: float, chars: int, model: str, space_id: str = ""
) -> None:
    """调用前预算检查：任一上限超了就抛 TtsBudgetExceededError（不发请求）。

    判定只来自唯一引擎：observed = 已花 + 本次预估，引擎
    remaining_amount < 0 即超限（恰达上限 remaining=0 放行，与旧
    语义等价；sub-cent 由 billed_micro_usd 保精度）。未定价模型
    以 unpriced_event_count 进引擎产软警告，不单独硬拦——保守
    回落估算仍参与 observed 守上限（绝不按 0）。
    """
    from src.common.voice_shape_value import (
        budget_estimate_or_raise, chars_or_zero, label_or_empty)

    estimated_cost_usd = budget_estimate_or_raise(estimated_cost_usd)
    chars = chars_or_zero(chars)
    model = label_or_empty(model) or "unknown"
    status = tts_cloud_budget_status(space_id=space_id)
    priced = model in TTS_CHAR_PRICES_USD_PER_MILLION
    _space, daily, monthly, views = _tts_budget_evaluations(
        daily_observed_usd=status["spent_today_usd"] + estimated_cost_usd,
        monthly_observed_usd=status["spent_this_month_usd"] + estimated_cost_usd,
        daily_cap_usd=status["daily_cap_usd"],
        monthly_cap_usd=status["monthly_cap_usd"],
        unpriced_event_count=0 if priced else 1,
        space_id=space_id,
    )
    if daily.remaining_amount < 0 or monthly.remaining_amount < 0:
        raise TtsBudgetExceededError(
            estimated_cost_usd=estimated_cost_usd,
            chars=chars,
            model=model,
            daily_spent_usd=status["spent_today_usd"],
            daily_cap_usd=status["daily_cap_usd"],
            monthly_spent_usd=status["spent_this_month_usd"],
            monthly_cap_usd=status["monthly_cap_usd"],
            evaluations=views,
        )


def record_tts_spend(
    cost_usd: float, now: Optional[datetime] = None, space_id: str = ""
) -> None:
    """成功调用后记账：累进当日/当月账户总额（UTC）+ Space 切片。

    总额与切片同写、总额权威；未绑（空/global）只写总额，拆分时
    以未绑余数呈现。失败调用不记账。"""
    from src.common.money_amount import finite_positive
    if type(cost_usd) is bool or finite_positive(cost_usd) is None:
        # NaN <= 0 is False: recording it would poison the
        # spend ledger and every later budget verdict.
        return
    # 读改写整段进跨进程写事务：并发记账后写者覆盖先写者会少记花费、
    # 预算上限被绕过（此前无任何锁）。
    _normalize_space_id(space_id)
    from src.common.atomic_write import json_ledger_write_txn

    with json_ledger_write_txn(
            _tts_spend_path(), lock=_TTS_SPEND_LOCK,
            description="云端 TTS 花费台账"):
        _record_tts_spend_locked(cost_usd, now=now, space_id=space_id)


def _record_tts_spend_locked(
    cost_usd: float, now: Optional[datetime] = None, space_id: str = ""
) -> None:
    ledger = _load_tts_spend()
    day_key, month_key = _today_month_keys(now)
    from src.common.voice_value import spend_usd_or_zero

    ledger["days"][day_key] = round(
        spend_usd_or_zero(ledger["days"].get(day_key)) + cost_usd, 6)
    ledger["months"][month_key] = round(
        spend_usd_or_zero(ledger["months"].get(month_key)) + cost_usd, 6)
    space = _normalize_space_id(space_id)
    if space:
        entry = ledger.setdefault("spaces", {}).setdefault(
            space, {"days": {}, "months": {}}
        )
        entry["days"][day_key] = round(
            spend_usd_or_zero(entry["days"].get(day_key)) + cost_usd, 6
        )
        entry["months"][month_key] = round(
            spend_usd_or_zero(entry["months"].get(month_key)) + cost_usd, 6
        )
    _save_tts_spend(ledger)


class LocalSttProvider:
    name = "local"

    def transcribe(self, data: bytes, filename: str, language: str = "zh") -> TranscribeResult:
        return transcribe_audio(data, filename, language)


class OpenAiSttProvider:
    name = "openai"

    def transcribe(self, data: bytes, filename: str, language: str = "zh") -> TranscribeResult:
        from src.common.voice_shape_value import (
            language_input_or_raise, recording_bytes_or_raise,
            recording_filename_or_default)
        data = recording_bytes_or_raise(data)
        filename = recording_filename_or_default(filename)
        language = language_input_or_raise(language)
        config = _require_cloud_config()
        response = _cloud_post(
            "/audio/transcriptions",
            config,
            files={"file": (filename or "recording.webm", data)},
            data={"model": config["stt_model"], "language": language or "zh"},
        )
        try:
            payload = response.json()
            text = str(payload.get("text") or "")
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("云端语音识别返回了无法解析的结果") from exc
        if not text.strip():
            raise RuntimeError("云端语音识别没有返回文字（录音太短或全是静音？）")
        return TranscribeResult(
            text=text,
            language=language or "zh",
            engine="openai-audio",
            model=config["stt_model"],
        )


class LocalTtsProvider:
    name = "local"

    def synthesize(
        self, text: str, voice: str = "", speed: float = 1.0, space_id: str = ""
    ) -> SynthResult:
        # 本机不花钱，space_id 只为与云端同签名（无记账）。
        # 空音色 = 用默认音色（V1 闭环修正：会话状态机等调用方不带音色时，
        # 此前会把空串直传引擎、被以「没有这个中文声音」拒绝，播报段断链）。
        # 本机不花钱：estimated_cost_usd 恒为 0.0，只填计费字符数供对账。
        # 注意：测试会把 synthesize_speech 换成返回任意值的 fake，replace
        # 只对真正的 SynthResult 做，fake 原样透传（不断言成本字段）。
        from src.common.timbre_value import voice_name_or_default
        from src.common.voice_shape_value import speech_text_or_raise

        text = speech_text_or_raise(text)
        result = synthesize_speech(
            text, voice_name_or_default(voice, DEFAULT_VOICE), speed)
        if isinstance(result, SynthResult):
            from dataclasses import replace

            return replace(result, estimated_cost_usd=0.0, chars=len((text or "").strip()))
        return result


# Timbre-sweep 2026-12-26: known cloud voices and the
# fallback judgement live in src/common/timbre_value.py
# (single authority); the old local table is deleted. A
# blank/junk configured voice no longer reaches the API.


class OpenAiTtsProvider:
    name = "openai"

    def synthesize(
        self, text: str, voice: str = "", speed: float = 1.0, space_id: str = ""
    ) -> SynthResult:
        from src.common.voice_shape_value import (
            speech_text_or_raise, speed_or_raise)
        text = speech_text_or_raise(text)
        speed = speed_or_raise(speed)
        config = _require_cloud_config()
        # 成本上限（调用前）：先算本次预估成本，超日/月上限即显性拒绝，
        # 不发请求、不花钱；拒绝理由里带上限与已花数，不只说“超了”。
        chars = len((text or "").strip())
        estimate = estimate_tts_cost_usd(config["tts_model"], chars)
        check_tts_budget(
            estimate["estimated_cost_usd"], chars, estimate["model"],
            space_id=space_id,
        )
        from src.common.ratio_value import bounded_ratio

        speed_value = bounded_ratio(speed, low=0.5, high=2.0)
        if speed_value is None:
            raise ValueError("语速须是 0.5–2.0 的数字。")
        from src.common.timbre_value import cloud_voice_or_default

        chosen_voice = cloud_voice_or_default(voice, config["tts_voice"])
        response = _cloud_post(
            "/audio/speech",
            config,
            json={
                "model": config["tts_model"],
                "input": text,
                "voice": chosen_voice,
                "response_format": "wav",
                "speed": speed_value,
            },
        )
        from src.common.voice_shape_value import synth_wav_or_raise

        try:
            wav = synth_wav_or_raise(
                getattr(response, "content", None))
        except ValueError as exc:
            raise RuntimeError("云端语音合成返回的音频不对") from exc
        # 成功才记账：本次预估成本累进当日/当月台账（失败调用不记账）。
        record_tts_spend(estimate["estimated_cost_usd"], space_id=space_id)
        return SynthResult(
            wav_bytes=wav,
            sample_rate=24000,
            voice=chosen_voice,
            engine="openai-audio",
            estimated_cost_usd=estimate["estimated_cost_usd"],
            chars=chars,
        )


def get_stt_provider():
    if configured_provider("stt") == "openai":
        return OpenAiSttProvider()
    return LocalSttProvider()


def get_tts_provider():
    if configured_provider("tts") == "openai":
        return OpenAiTtsProvider()
    return LocalTtsProvider()


def extract_wake_command(text: str) -> Optional[str]:
    """识别文字命中唤醒词 → 返回剥掉唤醒词的命令本体；未命中返回 None。

    命中但后面没内容时返回空串（只是喊了声"贾维斯"，等下一句）。
    """
    if not contains_wake_word(text):
        return None
    compact = (text or "").replace(" ", "").replace("　", "")
    index = compact.find(WAKE_WORD)
    command = compact[index + len(WAKE_WORD):] if index >= 0 else ""
    return command.lstrip("，,。！!？?：:、 ")


def voice_pipeline_status(space_id: str = "") -> Dict[str, Any]:
    """语音全链路状态（设置页/聊天共用口径）：引擎、当前 provider、唤醒。"""
    stt = stt_status()
    tts = tts_status()
    stt_provider = configured_provider("stt")
    tts_provider = configured_provider("tts")
    if stt_provider == "openai":
        config = _cloud_config()
        stt = {
            **stt,
            "available": bool(config["base_url"] and config["api_key"]),
            "engine": "openai-audio",
            "model": config["stt_model"],
            "note": "云端识别：录音会发到所配置的云端服务。",
            "install_hint": "" if config["base_url"] and config["api_key"] else _CLOUD_HINT,
        }
    if tts_provider == "openai":
        config = _cloud_config()
        tts = {
            **tts,
            "available": bool(config["base_url"] and config["api_key"]),
            "engine": "openai-audio",
            "voice": config["tts_voice"],
            "note": "云端合成：文字会发到所配置的云端服务。",
            "install_hint": "" if config["base_url"] and config["api_key"] else _CLOUD_HINT,
            # 成本上限现状（日/月上限 + 今日/本月已花 + 各剩多少）：状态里
            # 就报账，不用调一次才知道花了多少。
            "cost": tts_cloud_budget_status(space_id=space_id),
        }
    try:
        from .session import session_status

        session = session_status()
    except Exception:  # noqa: BLE001 - 会话状态读不到不许拖垮语音状态
        session = {"state": "unknown"}
    # 全双工面：打断判定走 session 同一口径（VAD 分档 + 调参），
    # 状态面只读汇总，不立第二判定。
    duplex = session.get("duplex") if isinstance(session, dict) else None
    if not duplex:
        from .vad import vad_status

        duplex = {"barge_in": True, "vad": vad_status(),
                  "echo_cancellation": False}
    return {
        "stt": stt,
        "tts": tts,
        "wake": wake_status(),
        "providers": {"stt": stt_provider, "tts": tts_provider},
        "session": session,
        "duplex": duplex,
        "ready": bool(stt["available"] and tts["available"]),
    }
