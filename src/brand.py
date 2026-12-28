"""品牌字面单一来源。

所有对外主名、中文名与品类都从 ``src/brand.json`` 读取（后端）；
前端不再直接引用品牌 JSON（os 世代的 brand.ts 已随 consoleos 线删除）。
禁止在代码或文档里另写一套主名。

工作台名字可改（2026-11-12 用户要求：Hughes 这份叫“贾维斯”，
别人用的时候自己起名字；改完整个界面都显示新名字）：
``src/brand.json`` 只提供**出厂默认值**（Jarvis · 贾维斯），运行时
生效的名字存在数据目录的 ``workspace_settings.json`` 里
（与 ``account_settings.json`` / ``privacy_settings.json`` 同一套
小 JSON 配置机制：临时文件 + ``os.replace`` 原子写，环境变量
``JARVIS_WORKSPACE_SETTINGS_FILE`` 可覆盖路径、供测试隔离）。

读取口径（全站唯一）：
``resolve_brand()`` —— 有用户改名就返回改后的名字，没有就返回
``brand.json`` 的默认值。后端所有要显示产品名的地方（网关标题、
助手 system prompt、桌面关于页）都应走它；模块级常量
``BRAND_NAME_EN`` / ``BRAND_NAME_ZH`` / ``BRAND_LOCKUP`` 只保留
出厂默认值，供构建期门禁与测试钉住默认值使用。

Judgement sole authority (dual-engine 188A): the brand verdicts
(workspace-settings dict-or-empty selection, workspace-name
whitespace collapse + empty/cap validation, custom/default
name-source + customized + lockup-form selection, english-name
choice on rename) live ONLY in the TS core
``sidecar/src/brand-judgement.ts`` (IPC ``brand.judgement``,
global_legacy envelope); the former Python judgement in this
module was deleted. This module is now a thin adapter probing
in the old order and extracting typed facts (per-codepoint
whitespace classes, truthiness/equality probe booleans,
error-kind codes, cap facts); workspace names and factory
defaults never cross IPC and are refilled locally. The
file/JSON probes and the atomic write stay Python data plane.
Core unavailable fails closed -- no brand verdict is
fabricated locally.
"""

from __future__ import annotations

import json
import math
import os
import threading
from pathlib import Path
from typing import Any

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)

_DATA: dict[str, Any] = json.loads(
    Path(__file__).with_name("brand.json").read_text(encoding="utf-8")
)

BRAND_NAME_EN: str = str(_DATA["name_en"])
BRAND_NAME_ZH: str = str(_DATA["name_zh"])
BRAND_LOCKUP: str = f"{BRAND_NAME_EN} · {BRAND_NAME_ZH}"
BRAND_CATEGORY: str = str(_DATA["category"])

#: 工作台名字配置文件的显式覆盖路径；测试用隔离实例时指向临时目录。
WORKSPACE_SETTINGS_ENV = "JARVIS_WORKSPACE_SETTINGS_FILE"
_WORKSPACE_SETTINGS_FILE = "workspace_settings.json"
_NAME_ZH_KEY = "name_zh"
_NAME_EN_KEY = "name_en"

_lock = threading.Lock()


def _judge(phase: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.brand_judgement import judge

    verdict = judge("brand_judgement", {"phase": phase, **params})
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"brand probe {source} failed without a captured error")
    return verdict


def _workspace_settings_path() -> str:
    from src.common.data_paths import data_store_path

    return data_store_path(_WORKSPACE_SETTINGS_FILE, env_var=WORKSPACE_SETTINGS_ENV)


def load_workspace_settings() -> dict[str, Any]:
    """读工作台名字配置文件；不存在/损坏时返回空字典（走默认值）。"""
    errors: dict[str, BaseException] = {}
    raw: Any = None
    error_kind = 0
    try:
        # settings-check-e: bounded judged document + judged
        # name slots only -- duplicate keys flipped the name,
        # a container name rode its repr as the brand, a 100k
        # name rode whole, and unknown secret keys were
        # rewritten forever on each rename.
        path = _workspace_settings_path()
        if os.path.getsize(path) > 1_048_576:
            raw = {}
        else:
            from src.common.settings_value import (
                judged_settings_document, judged_workspace_settings)

            raw = judged_workspace_settings(
                judged_settings_document(read_text_with_retry(path)))
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["load_probe"] = exc
        if isinstance(exc, OSError):
            error_kind = 1
        elif isinstance(exc, ValueError):
            error_kind = 2
        else:
            error_kind = 3
    verdict = _judge(
        "load_settings",
        {"error_kind": error_kind, "is_dict": isinstance(raw, dict)},
        errors,
    )
    return raw if verdict.get("action") == "use" else {}


def _cap_fact(max_len: Any, errors: dict[str, BaseException]) -> dict[str, Any]:
    if isinstance(max_len, bool):
        return {"kind": "bool", "value": int(max_len)}
    if isinstance(max_len, int):
        if max_len > 2**53:
            return {"kind": "pos_inf"}
        if max_len < -(2**53):
            return {"kind": "neg_inf"}
        return {"kind": "int", "value": max_len}
    if isinstance(max_len, float):
        if math.isnan(max_len):
            return {"kind": "nan"}
        if math.isinf(max_len):
            return {"kind": "pos_inf" if max_len > 0 else "neg_inf"}
        return {"kind": "float", "value": max_len}
    try:
        0 > max_len  # noqa: B015, SIM300 - comparison probe, TS selects source
    except BaseException as exc:  # noqa: BLE001
        errors["max_len_probe"] = exc
    return {"kind": "other"}


def _clean_name(value: Any, *, field: str, max_len: int) -> str:
    errors: dict[str, BaseException] = {}
    is_str = isinstance(value, str)
    classes: list[int] = []
    params: dict[str, Any] = {"is_str": is_str}
    if is_str:
        try:
            classes = [1 if ch.isspace() else 0 for ch in value]
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            errors["classes_probe"] = exc
            params["error_source"] = "classes_probe"
    params["classes"] = classes
    params["max_len"] = _cap_fact(max_len, errors)
    verdict = _judge("clean_name", params, errors)
    action = verdict.get("action")
    if action == "not_text":
        raise ValueError(f"{field} 必须是文字")
    if action == "empty":
        raise ValueError(f"{field} 不能为空")
    if action == "too_long":
        raise ValueError(f"{field} 最多 {max_len} 个字")
    text = value if is_str else ""
    return "".join(
        " " if start < 0 else text[start:end]
        for start, end in verdict["segments"]
    )


def _name_probe(settings: dict[str, Any], key: str,
                errors: dict[str, BaseException],
                prefix: str) -> tuple[dict[str, Any], Any]:
    """Probe one custom-name slot in the old order: get,
    truthiness, then str() of a truthy custom value. The
    custom text stays local for refill; only facts cross."""
    facts: dict[str, Any] = {}
    custom_text: Any = None
    try:
        raw = settings.get(key)
        truthy = bool(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        name = f"{prefix}_probe"
        errors[name] = exc
        facts["error"] = name
        return facts, custom_text
    facts["truthy"] = truthy
    if truthy:
        try:
            custom_text = str(raw)
        except BaseException as exc:  # noqa: BLE001
            name = f"{prefix}_str"
            errors[name] = exc
            facts["str_error"] = name
    return facts, custom_text


def resolve_brand() -> dict[str, Any]:
    """当前生效的品牌名：用户改名优先，出厂默认兜底。

    返回 ``name_en`` / ``name_zh`` / ``lockup`` / ``category`` /
    ``customized``。中英文相同时 lockup 只写一遍（例如用户只起了一
    个中文名“阿强”，界面显示“阿强”而不是“阿强 · 阿强”）。
    """
    settings = load_workspace_settings()
    errors: dict[str, BaseException] = {}
    zh_facts, zh_custom = _name_probe(settings, _NAME_ZH_KEY, errors, "zh")
    en_facts, en_custom = _name_probe(settings, _NAME_EN_KEY, errors, "en")
    customized_facts: dict[str, Any] = {}
    try:
        customized_facts["truthy"] = bool(
            settings.get(_NAME_ZH_KEY) or settings.get(_NAME_EN_KEY))
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["customized_probe"] = exc
        customized_facts["error"] = "customized_probe"
    zh_candidate = zh_custom if zh_facts.get("truthy") else BRAND_NAME_ZH
    en_candidate = en_custom if en_facts.get("truthy") else BRAND_NAME_EN
    eq_facts: dict[str, Any] = {}
    try:
        eq_facts["eq"] = bool(en_candidate == zh_candidate)
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["eq_probe"] = exc
        eq_facts["error"] = "eq_probe"
    verdict = _judge(
        "resolve",
        {"zh": zh_facts, "en": en_facts,
         "customized": customized_facts, "eq": eq_facts},
        errors,
    )
    name_zh = zh_custom if verdict.get("zh_custom") else BRAND_NAME_ZH
    name_en = en_custom if verdict.get("en_custom") else BRAND_NAME_EN
    lockup = name_zh if verdict.get("lockup_single") \
        else f"{name_en} · {name_zh}"
    return {
        "name_en": name_en,
        "name_zh": name_zh,
        "lockup": lockup,
        "category": BRAND_CATEGORY,
        "customized": bool(verdict.get("customized")),
    }


def set_workspace_name(name_zh: str, name_en: str | None = None) -> dict[str, Any]:
    """保存用户起的工作台名字，返回保存后 ``resolve_brand()`` 的结果。

    ``name_en`` 不填/留空时与中文名相同（lockup 只显示一遍）。
    校验失败抛 ``ValueError``，不写文件。
    """
    cleaned_zh = _clean_name(name_zh, field="中文名", max_len=40)
    errors: dict[str, BaseException] = {}
    choice: dict[str, Any] = {"is_none": name_en is None}
    if name_en is not None:
        try:
            choice["truthy"] = bool(str(name_en).strip())
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            errors["en_probe"] = exc
            choice["error"] = "en_probe"
    verdict = _judge("set_en_choice", choice, errors)
    cleaned_en = (
        _clean_name(name_en, field="英文名", max_len=80)
        if verdict.get("action") == "clean_en"
        else cleaned_zh
    )
    path = _workspace_settings_path()
    with _lock:
        with exclusive_file_lock(f"{path}.lock", description="工作台名字"):
            settings = load_workspace_settings()
            settings[_NAME_ZH_KEY] = cleaned_zh
            settings[_NAME_EN_KEY] = cleaned_en
            atomic_write_text(
                path,
                json.dumps(settings, ensure_ascii=False, indent=2, sort_keys=True),
            )
    return resolve_brand()
