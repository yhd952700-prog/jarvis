"""从上游端点拉取可用模型名 —— "填 Key 后不用手打模型字符串"。

判定唯一权威在 TS 核心，本模块只做形状转换与本地回填：请求目标
路径选择、鉴权头名选择、超时钳制、失败 reason/detail 选择、目标
拒绝 B 类特例、HTTP 状态分类、响应形状与条目解析（google
methods 过滤 / models/ 前缀、ollama name|model、通用 id）、去重
保序、空列表分流已真移植到 ``sidecar/src/model-discovery.ts``
（Paperclip MIT validator 判定形式，目录级许可核见
sidecar/NOTICE.md），Python 判定已删除。本模块保留既有函数签名，
经 ``src/dual_engine/model_discovery.py`` 调 TS 核心；base_url、
API Key、HTTP 请求、目标安全校验、provider 归一、上游错误分类与
失败文案仍是 Python 单一真相，只进 typed facts（provider 枚举、
base 后缀匹配布尔、Key 存在性、状态码、条目形状/存在/匹配布尔
与去重分组序号），base_url / 模型名 / Key / 响应原文不进 IPC。
核心不可用时 fail-closed：不发请求，返回 manual 手填失败
（reason=core_unavailable），绝不编造模型列表。

安全约束不变：只发一次只读 GET 不跟随重定向；每次请求前重新
校验目标；错误只按 reason 分类返回；Key 只放在请求头里。
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from ..common.http_client import http_request
from ..dual_engine import model_discovery as _contract
from ..dual_engine.computer import SidecarUnavailableError
from ..model_gateway.provider_normalization import (
    UnknownProviderError,
    normalize_provider_id,
)
from .net_guard import (
    RuntimeTargetRejected,
    assert_safe_runtime_target,
    request_uses_proxy,
)
from ..common.model_value import (
    discovery_event_or_none,
    discovery_failure_or_none,
    discovery_items_or_none,
    discovery_plan_or_none,
    discovery_shape_or_none,
    discovery_status_or_none,
    discovery_timeout_or_none,
)
from ..common.discovery_value import (
    MAX_SCAN, model_id_or_none as model_or_none,
    string_set_or_empty)
from ..common.provider_value import api_key_or_empty, base_url_or_none, timeout_or_none
from .providers import classify_upstream_error

logger = logging.getLogger("jarvis.ai.model_discovery")

#: provider 未填 base_url 时使用的官方端点。
DEFAULT_BASE_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "moonshot": "https://api.moonshot.cn/v1",
    "anthropic": "https://api.anthropic.com",
    "google": "https://generativelanguage.googleapis.com",
    "ollama": "http://127.0.0.1:11434",
}

ANTHROPIC_VERSION = "2023-06-01"

#: 失败原因 → 给用户看的中文、可行动提示。原文（英文/内网地址）不进这里。
FAILURE_MESSAGES: dict[str, str] = {
    "invalid_key": "这个 Key 没通过端点校验（可能输错或已失效）。请核对后重试，也可以直接手填模型名。",
    "key_revoked": "这个 Key 已被停用或吊销，请换一个有效的 Key；也可以先手填模型名。",
    "quota_exhausted": "这个 Key 的额度已用完，充值或换 Key 后才能拉取列表；也可以先手填模型名。",
    "local_model_missing": "本地模型服务正在运行，但还没有安装任何本地模型。请先在本机拉取一个本地模型（例如 ollama pull qwen2.5:3b），再点「拉取可用模型」重新检查；手填的模型名也要先拉取才能用。",
    "rate_limited": "端点正在限流，请稍后重试；也可以先手填模型名。",
    "unreachable": "连不上这个地址，请检查 base_url 和网络；也可以直接手填模型名。",
    "timeout": "端点响应超时，请稍后重试；也可以直接手填模型名。",
    "unsupported": "这个端点没有提供模型列表接口，请直接手填模型名（例如 gpt-4o-mini）。",
    "redirect": "端点返回了重定向，已按安全策略拒绝跟随。",
    "rejected_target": "这个地址被安全策略拒绝（内网/链路本地地址不允许）。请换一个地址，或直接手填模型名。",
    "upstream_error": "端点返回了错误，暂时拿不到模型列表；可以直接手填模型名。",
}


_REJECTED_B_DETAIL = (
    "这个地址解析到了运营商保留段，且域名不在可信名单里；"
    "Owner 可在设置里加白名单，或直接手填模型名。"
)
_EMPTY_MODELS_DETAIL = "端点没有返回可用的模型名，请直接手填模型名。"
_CORE_UNAVAILABLE_DETAIL = (
    "本地判定核心暂时不可用，拿不到模型列表；可以直接手填模型名。"
)


def _call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    return _contract.default_client().call(
        method, _contract.GLOBAL_SPACE, params)


def _render_failure(reason: str, detail_code: str,
                    explicit: str | None = None) -> dict[str, Any]:
    if detail_code == "explicit":
        detail = explicit
    elif detail_code == "rejected_b":
        detail = _REJECTED_B_DETAIL
    elif detail_code == "empty_models":
        detail = _EMPTY_MODELS_DETAIL
    elif detail_code == "message":
        detail = FAILURE_MESSAGES[reason]
    else:
        detail = FAILURE_MESSAGES["upstream_error"]
    return {
        "ok": False,
        "reason": reason,
        "detail": detail,
        "models": [],
        # 永远允许手填：列表只是"帮用户少打错字"，不是必经步骤。
        "manual": True,
    }


def _failure(reason: str, *, detail: str | None = None) -> dict[str, Any]:
    if type(reason) is not str or reason not in FAILURE_MESSAGES:
        reason = "upstream_error"
    verdict = discovery_failure_or_none(_call("failure", {
        "reason": reason, "explicit_detail": bool(detail)}))
    if verdict is None:
        return _render_failure("core_unavailable", "explicit",
                               _CORE_UNAVAILABLE_DETAIL)
    return _render_failure(reason, verdict["detail_code"], detail)


def _event_failure(event: str) -> dict[str, Any]:
    verdict = discovery_event_or_none(_call("event", {"event": event}))
    if verdict is None:
        return _render_failure("core_unavailable", "explicit",
                               _CORE_UNAVAILABLE_DETAIL)
    return _render_failure(verdict["reason"], verdict["detail_code"])


def _join(base: str, path: str) -> str:
    return base.rstrip("/") + path


def _plan(provider: str, base_url: str | None,
          key_present: bool) -> dict[str, Any]:
    given = base_url or ""
    trimmed_given = given.rstrip("/") if given else ""
    default = DEFAULT_BASE_URLS.get(provider, "")
    trimmed_default = default.rstrip("/")
    verdict = discovery_plan_or_none(_call("plan", {
        "provider": provider,
        "base_given": bool(given),
        "given_ends_v1": trimmed_given.endswith("/v1"),
        "given_ends_v1beta": trimmed_given.endswith("/v1beta"),
        "default_present": bool(default),
        "default_ends_v1": trimmed_default.endswith("/v1"),
        "default_ends_v1beta": trimmed_default.endswith("/v1beta"),
        "key_present": key_present,
    }), provider=provider, key_present=key_present,
        base_given=bool(given), default_present=bool(default))
    if verdict is None:
        raise SidecarUnavailableError("model discovery plan verdict refused")
    return verdict


def _request_target(provider: str, base_url: str) -> tuple[str, dict[str, str], bool]:
    """返回 ``(url, headers, is_ollama)``；Key 只走请求头。"""
    verdict = _plan(provider, base_url, False)
    base = base_url or DEFAULT_BASE_URLS.get(provider, "")
    headers: dict[str, str] = {}
    if verdict["anthropic_version"]:
        headers["anthropic-version"] = ANTHROPIC_VERSION
    return _join(base, verdict["path"]), headers, verdict["is_ollama"]


def _auth_headers(provider: str, api_key: str) -> dict[str, str]:
    key = api_key_or_empty(api_key)
    verdict = _plan(provider, None, bool(key))
    name = verdict["auth_header"]
    if name == "none" or not key:
        return {}
    return {name: f"Bearer {key}" if verdict["auth_bearer"] else key}


def _candidate(shape: str, item: Any) -> tuple[str, dict[str, Any]]:
    """Structural extraction: candidate text stays local, facts cross."""
    if type(item) is not dict:
        return "", {"is_dict": False, "candidate_present": False,
                    "candidate_empty": True, "prefix_models": False,
                    "after_prefix_empty": True, "methods_is_list": False,
                    "methods_nonempty": False,
                    "methods_has_generate": False}
    if shape == "google":
        raw = item.get("name")
        text = model_or_none(raw) or ""
        present = bool(text)
        methods = item.get("supportedGenerationMethods")
        prefix = text.startswith("models/")
        # Method judgement delegates to discovery_value (g):
        # case/fullwidth variants and a garbage prefix before
        # generateContent judge the same as the model_hub face.
        judged_methods = string_set_or_empty(methods) \
            if type(methods) is list else set()
        return text, {
            "is_dict": True, "candidate_present": present,
            "candidate_empty": not text, "prefix_models": prefix,
            "after_prefix_empty": not text[len("models/"):] if prefix
            else not text,
            "methods_is_list": type(methods) is list,
            "methods_nonempty": bool(methods) if type(methods) is list
            else False,
            "methods_has_generate": any(
                m.lower() == "generatecontent"
                for m in judged_methods),
        }
    if shape == "ollama":
        # Judged fallback (g): a garbage name must not hide a
        # valid model field, same as the model_hub face.
        text = model_or_none(item.get("name")) \
            or model_or_none(item.get("model")) or ""
    else:
        text = model_or_none(item.get("id")) or ""
    return text, {
        "is_dict": True, "candidate_present": bool(text),
        "candidate_empty": not text, "prefix_models": False,
        "after_prefix_empty": not text, "methods_is_list": False,
        "methods_nonempty": False, "methods_has_generate": False,
    }


def _parse_verdict(provider: str, data: Any):
    """Returns (shape, texts, verdict) or None for unrecognised shape."""
    is_dict = type(data) is dict
    models_is_list = is_dict and type(data.get("models")) is list
    data_is_list = is_dict and type(data.get("data")) is list
    shape_verdict = discovery_shape_or_none(_call("parse_shape", {
        "provider": provider,
        "is_dict": is_dict,
        "models_is_list": models_is_list,
        "data_is_list": data_is_list,
    }), provider=provider, is_dict=is_dict,
        models_is_list=models_is_list, data_is_list=data_is_list)
    if shape_verdict is None:
        raise SidecarUnavailableError(
            "model discovery shape verdict refused")
    shape = shape_verdict["shape"]
    if shape == "none":
        return None
    # Cap before IPC: an upstream returning tens of thousands of
    # entries must not blow the sidecar request limit and crash the
    # parse (discovery-check); 1000 names is far beyond any picker.
    # A garbage prefix must not hide later real models (g): scan
    # bounded, collect the first 1000 candidate-present entries;
    # with none present keep one entry so the empty verdict
    # shape is unchanged.
    scanned = []
    for item in data[shape_verdict["raw_key"]][:MAX_SCAN]:
        text, fact = _candidate(shape, item)
        if fact["candidate_present"]:
            scanned.append((text, fact))
            if len(scanned) >= 1000:
                break
    if not scanned and data[shape_verdict["raw_key"]]:
        scanned.append(_candidate(
            shape, data[shape_verdict["raw_key"]][0]))
    raw_items = scanned
    texts: list[str] = []
    facts: list[dict[str, Any]] = []
    groups: dict[str, int] = {}
    for text, fact in raw_items:
        final = text[len("models/"):] \
            if shape == "google" and text.startswith("models/") else text
        if final not in groups:
            groups[final] = len(groups)
        fact["group"] = groups[final]
        texts.append(text)
        facts.append(fact)
    # ci40: 1000 facts exceed the IPC params node cap and
    # the whole parse refused; chunk the judgement and
    # re-offset kept indices (dedupe groups already global).
    kept = []
    unique = []
    seen_groups = set()
    for start in range(0, len(facts), 250):
        chunk = facts[start:start + 250]
        verdict = discovery_items_or_none(
            _call("parse_items", {"shape": shape, "items": chunk}),
            shape=shape, item_count=len(chunk))
        if verdict is None:
            raise SidecarUnavailableError(
                "model discovery items verdict refused")
        for entry in verdict["kept"]:
            kept.append({**entry, "index": entry["index"] + start})
        # ci41: chunking dropped unique_indices/verdict (KeyError
        # on every discovery); re-offset and dedupe by the
        # global group fact across chunks.
        for index in verdict["unique_indices"]:
            group = facts[start + index]["group"]
            if group in seen_groups:
                continue
            seen_groups.add(group)
            unique.append(start + index)
    if not facts:
        # Empty list: one judgement for the empty verdict.
        verdict = discovery_items_or_none(
            _call("parse_items", {"shape": shape, "items": []}),
            shape=shape, item_count=0)
        if verdict is None:
            raise SidecarUnavailableError(
                "model discovery items verdict refused")
        unique = list(verdict["unique_indices"])
    return shape, texts, {
        "kept": kept,
        "unique_indices": unique,
        "verdict": "ok" if unique else (
            "local_model_missing" if shape == "ollama"
            else "unsupported_empty"),
    }


def _render_name(texts: list[str], entry: dict[str, Any]) -> str:
    text = texts[entry["index"]]
    if entry["strip_prefix"]:
        return text[len("models/"):]
    return text


def _parse_models(provider: str, data: Any) -> list[str] | None:
    """把各家响应收敛成模型名列表；结构不认识时返回 ``None``。"""
    parsed = _parse_verdict(provider, data)
    if parsed is None:
        return None
    _shape, texts, verdict = parsed
    return [_render_name(texts, entry) for entry in verdict["kept"]]


def fetch_model_list(
    provider: str,
    base_url: str | None = None,
    api_key: str | None = None,
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """拉取上游可用模型名。

    返回 ``{"ok": True, "models": [...], "endpoint": "..."}`` 或
    ``{"ok": False, "reason": "...", "detail": "中文提示", "manual": True}``。
    判定核心不可用时 fail-closed 返回 manual 手填失败，不发请求。
    """
    try:
        return _fetch(provider, base_url, api_key, timeout)
    except SidecarUnavailableError:
        return _render_failure("core_unavailable", "explicit",
                               _CORE_UNAVAILABLE_DETAIL)


def _fetch(
    provider: str,
    base_url: str | None,
    api_key: str | None,
    timeout: float,
) -> dict[str, Any]:
    # provider id 经唯一归一核心（gemini/google_gemini -> google）；
    # 未知 id fail-closed 为 unsupported，不再按通用网关猜测发请求。
    try:
        provider = normalize_provider_id(provider)
    except UnknownProviderError:
        return _event_failure("normalize_failed")
    stripped_key = api_key_or_empty(api_key)
    clean_base = base_url_or_none(base_url) or ""
    if base_url is not None and base_url != "" and not clean_base:
        # Garbage/non-string base refuses; it must never fall back
        # to the default official endpoint carrying the key.
        return _event_failure("url_empty")
    verdict = _plan(provider, clean_base, bool(stripped_key))
    base = clean_base or DEFAULT_BASE_URLS.get(provider, "")
    url = _join(base, verdict["path"])
    is_ollama = verdict["is_ollama"]
    if not url:
        return _event_failure("url_empty")
    headers: dict[str, str] = {}
    if verdict["anthropic_version"]:
        headers["anthropic-version"] = ANTHROPIC_VERSION
    if verdict["auth_header"] != "none":
        headers[verdict["auth_header"]] = (
            f"Bearer {stripped_key}" if verdict["auth_bearer"]
            else stripped_key)

    try:
        # httpx 单出口默认读环境代理：proxied 按它真实会用的配置算；
        # 回环/本地目标 request_uses_proxy 本来就返回 False。
        assert_safe_runtime_target(
            url,
            context="模型服务",
            allow_private_service=is_ollama,
            allow_loopback=is_ollama,
            proxied=request_uses_proxy(url),
        )
    except RuntimeTargetRejected as exc:
        # B 类拒绝单独给一句：说清是什么 + 谁能怎么办（设计稿 §5.4）。
        if getattr(exc, "kind", "") == "address_class_b_untrusted":
            return _event_failure("rejected_b")
        return _event_failure("rejected_other")

    staged_timeout = timeout_or_none(timeout) or 10.0
    timeout_verdict = _call("timeout", {
        "timeout": _contract.numeric_fact(staged_timeout)})
    clamped = discovery_timeout_or_none(
        timeout_verdict.get("timeout_clamped")
        if type(timeout_verdict) is dict else None, staged_timeout)
    if clamped is None:
        raise SidecarUnavailableError(
            "model discovery timeout verdict refused")
    try:
        response = http_request(
            "GET",
            url,
            headers=headers,
            timeout=clamped,
            follow_redirects=False,
        )
    except httpx.TimeoutException:
        return _event_failure("timeout")
    except httpx.HTTPError:
        logger.info("model discovery unreachable provider=%s", provider)
        return _event_failure("http_error")
    except Exception:
        logger.info("model discovery unreachable provider=%s", provider)
        return _event_failure("http_error")

    try:
        raw_status = getattr(response, "status_code", 0)
        raw_text_attr = getattr(response, "text", "")
    except Exception:
        return _event_failure("http_error")
    status = raw_status if type(raw_status) is int else 0
    status_verdict = discovery_status_or_none(
        _call("status", {"status": status}), status)
    if status_verdict is None:
        raise SidecarUnavailableError(
            "model discovery status verdict refused")
    if status_verdict["action"] == "classify":
        raw_text = raw_text_attr
        kind = classify_upstream_error(
            status=status,
            text=raw_text if type(raw_text) is str else "")
        logger.info(
            "model discovery upstream failure provider=%s status=%s kind=%s",
            provider,
            status,
            kind,
        )
        return _failure(kind)
    if status_verdict["action"] == "failure":
        return _render_failure(status_verdict["reason"],
                               status_verdict["detail_code"])

    try:
        data = response.json()
    except Exception:
        return _event_failure("json_failed")
    parsed = _parse_verdict(provider, data)
    if parsed is None:
        return _event_failure("models_none")
    _shape, texts, parse_verdict = parsed
    kept_by_index = {e["index"]: e for e in parse_verdict["kept"]}
    unique = [_render_name(texts, kept_by_index[i])
              for i in parse_verdict["unique_indices"]]
    if parse_verdict["verdict"] == "local_model_missing":
        # C-1613：Ollama 在跑但零模型 = 本地模型未装，是显式降级态
        # local_model_missing——绝不能归为 unsupported。
        return _failure("local_model_missing")
    if parse_verdict["verdict"] == "unsupported_empty":
        # 结构对但没有模型：仍然让用户手填，别把"空列表"当成可用结果。
        return _failure("unsupported", detail=_EMPTY_MODELS_DETAIL)
    return {"ok": True, "reason": "", "detail": "", "models": unique,
            "endpoint": url}
