"""自动选模型（v1.0 302）：按任务难度挑模型，并算出省了多少钱。

流程：``grade_turn`` 分级（light / hard）→ 路由器问「够用的最便宜
一档」→ 返回 ``{model_id, difficulty, reason, estimated_savings_usd}``。

价格诚实口径（与 ``src/ai/budget.py``、``src/gateway/models.py`` 同款）：
* 节省 = 最强/默认模型成本 − 选中模型成本，按估算 token 数算；
* 任一价格未知 → ``estimated_savings_usd`` 为 ``None``，note 写「未知价」，
  绝不报 0（0 元不是「省了 0 元」，是「算不出来」）；
* 候选价源：live 模型配置中心里的模型用模型注册表价；无已配模型时
  退回静态 ``DEFAULT_CATALOG``，其 ``cost_per_1k_tokens`` 是预算代理价
  （见 ``model_router.py`` 的 ModelProfile 说明），来源会标注出来。

聊天接入：开关关时聊天原样走老路；开关开且用户没显式指定模型时，
``chat.py`` 用这里的 pick——但只在 picked 模型是该账号可见的已配模型时
才生效，否则原样回落（见 ``chat._assistant_for``）。
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from typing import Any, Dict, List, Optional

from src.ai.context_budget import estimate_tokens
from src.ai.cost_routing import grade_turn
from src.common.data_paths import resolve_store_path

logger = logging.getLogger(__name__)

_FILENAME = "jarvis_auto_pick_settings.json"
_SETTINGS_LOCK = threading.Lock()

#: 输出 token 估算：回复按 256 token 估（与用量账本的估算口径同量级，
#: 只用于「省多少」的估算，不进账本）。
ASSUMED_OUTPUT_TOKENS = 256


def default_settings_path() -> str:
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    return resolve_store_path(
        _FILENAME,
        os.path.join(repo_root, f".{_FILENAME}"),
        workspace=True,
    )


def get_auto_pick_settings(path: Optional[str] = None) -> Dict[str, Any]:
    """读自动选模型开关；文件不存在/损坏时默认关（不拦聊天老路）。"""
    target = path or default_settings_path()
    try:
        with open(target, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {"enabled": False}
    if not isinstance(raw, dict):
        return {"enabled": False}
    return {"enabled": bool(raw.get("enabled", False))}


def set_auto_pick_settings(enabled: bool, path: Optional[str] = None) -> Dict[str, Any]:
    """写自动选模型开关（原子替换写盘）。"""
    target = path or default_settings_path()
    payload = {"enabled": bool(enabled)}
    directory = os.path.dirname(os.path.abspath(target))
    with _SETTINGS_LOCK:
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".auto-pick-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False, indent=2))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target)
        except OSError:
            try:
                os.unlink(tmp_path)
            except OSError:  # noqa: BLE001 - 清理失败不掩盖原错
                pass
            raise
    return dict(payload)


def auto_pick_enabled(path: Optional[str] = None) -> bool:
    """聊天接入点：开关是否开（读不到按关处理，绝不拖垮聊天）。"""
    try:
        return bool(get_auto_pick_settings(path).get("enabled", False))
    except Exception:  # noqa: BLE001 - 设置故障 = 关
        return False


# ─── 候选发现 ────────────────────────────────────────────────


def _registry_price(model_name: Optional[str]) -> Optional[float]:
    """模型注册表里的每 1K token 估算价（与用量账本同一个价格源）。

    未定价/注册表不可用返回 None——调用方必须按「价格未知」处理，
    绝不拿 0 元当便宜（与 ``model_router._registry_price`` 同口径）。
    """
    if not model_name:
        return None
    try:
        from src.models.registry import get_model_registry

        metadata = get_model_registry().get_model(str(model_name))
        if metadata is None:
            return None
        return float(metadata.estimated_cost_per_1k)
    except Exception:  # noqa: BLE001 - 注册表故障按未定价处理
        return None


def _discover_candidates() -> List[Dict[str, Any]]:
    """候选模型：优先 live 模型配置中心（已启用），空时退回静态目录。

    每项 ``{model_id, model_name, price_per_1k_tokens, price_source}``；
    ``price_source`` 为 ``registry``（注册表价）/``catalog_proxy``（静态目录
    预算代理价）/``unknown``（无价）。
    """
    candidates: List[Dict[str, Any]] = []
    try:
        from src.ai.model_router import catalog_from_store

        profiles = catalog_from_store()
    except Exception:  # noqa: BLE001 - 配置中心故障退回静态目录
        logger.warning("auto_pick: model config store unavailable", exc_info=True)
        profiles = {}
    for profile in (profiles or {}).values():
        price = _registry_price(profile.model_name)
        candidates.append(
            {
                "model_id": str(profile.model_id),
                "model_name": str(profile.model_name),
                "price_per_1k_tokens": price,
                "price_source": "registry" if price is not None else "unknown",
            }
        )
    if candidates:
        return candidates
    # 无已配模型：静态目录（预算代理价，来源标注，不冒充实时价）。
    try:
        from src.ai.model_router import DEFAULT_CATALOG

        for profile in DEFAULT_CATALOG:
            price = _registry_price(profile.model_name)
            if price is None:
                price = float(profile.cost_per_1k_tokens)
                source = "catalog_proxy"
            else:
                source = "registry"
            candidates.append(
                {
                    "model_id": str(profile.model_id),
                    "model_name": str(profile.model_name),
                    "price_per_1k_tokens": price,
                    "price_source": source,
                }
            )
    except Exception:  # noqa: BLE001 - 静态目录也读不到时返回空候选
        logger.warning("auto_pick: static catalog unavailable", exc_info=True)
    return candidates


def _discover_default(candidates: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """默认/最强参照模型：模型配置中心的默认模型；没有时取最贵的一档。

    「最贵」只是「最强」的代理（静态目录里 gpt-5 一档最贵、能力最强）；
    有已配默认模型时一律以它为准，不拿代理价冒充默认。
    """
    try:
        from src.ai.model_config import get_model_config_store

        records = get_model_config_store().list_models()
        default = next((r for r in records if r.get("is_default")), None)
        if default is not None:
            model_id = str(default.get("id") or "")
            model_name = str(default.get("model") or "")
            match = next(
                (c for c in candidates if c["model_id"] == model_id), None
            )
            if match is not None:
                return dict(match)
            return {
                "model_id": model_id,
                "model_name": model_name,
                "price_per_1k_tokens": _registry_price(model_name),
                "price_source": (
                    "registry" if _registry_price(model_name) is not None else "unknown"
                ),
            }
    except Exception:  # noqa: BLE001 - 配置中心故障时退回最贵一档
        logger.warning("auto_pick: default model lookup failed", exc_info=True)
    priced = [c for c in candidates if c.get("price_per_1k_tokens") is not None]
    if priced:
        return dict(max(priced, key=lambda c: float(c["price_per_1k_tokens"])))
    return dict(candidates[0]) if candidates else None


# ─── 主入口 ──────────────────────────────────────────────────


def pick_model(
    task_text: str,
    context: Optional[str] = None,
    *,
    candidates: Optional[List[Dict[str, Any]]] = None,
    default_model: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """按任务难度自动选模型，并估算相对默认/最强模型的节省。

    ``candidates`` / ``default_model`` 为测试接缝（不传时走 live 发现）；
    每项 ``{model_id, model_name, price_per_1k_tokens}``（价格缺失 = 未知）。

    返回 ``{model_id, model_name, difficulty, reason, estimated_savings_usd,
    estimated_tokens, reference_model_id, price_known, note}``；价格未知时
    ``estimated_savings_usd`` 为 None、note 写「未知价」，永不报 0。
    """
    text = str(task_text or "")
    combined = text + ("\n" + str(context) if context else "")
    estimated_tokens = estimate_tokens(combined) + ASSUMED_OUTPUT_TOKENS
    difficulty = grade_turn(message=text, context_tokens=estimate_tokens(combined))
    if difficulty == "pinned":  # grade_turn 显式模型分支；这里从不显式指定
        difficulty = "hard"

    pool = list(candidates) if candidates is not None else _discover_candidates()
    if not pool:
        return {
            "model_id": None,
            "model_name": None,
            "difficulty": difficulty,
            "reason": "没有可用的模型（模型配置中心为空，静态目录也读不到），无法自动选模型。",
            "estimated_savings_usd": None,
            "estimated_tokens": estimated_tokens,
            "reference_model_id": None,
            "price_known": False,
            "note": "未知价：没有可用模型。",
        }
    reference = (
        dict(default_model)
        if default_model is not None
        else _discover_default(pool)
    )
    if reference is None:
        reference = dict(pool[0])

    if difficulty == "light":
        priced = [
            c for c in pool if c.get("price_per_1k_tokens") is not None
        ]
        if priced:
            picked = dict(min(priced, key=lambda c: float(c["price_per_1k_tokens"])))
            reason = (
                "任务较轻（light：短问候/翻译改写/摘要类），"
                f"选用最便宜的可用模型 {picked['model_name']}。"
            )
        else:
            picked = dict(pool[0])
            reason = (
                "任务较轻（light），但全部候选模型都未定价，"
                f"无法按价格挑便宜的，先用第一个可用模型 {picked['model_name']}。"
            )
    else:
        picked = dict(reference)
        reason = (
            "任务较重（hard），用默认/最强模型 "
            f"{picked['model_name']}，不降级。"
        )

    ref_price = reference.get("price_per_1k_tokens")
    picked_price = picked.get("price_per_1k_tokens")
    if ref_price is None or picked_price is None:
        missing = (
            "默认模型" if ref_price is None else "选中模型"
        )
        savings = None
        price_known = False
        note = f"未知价：{missing}暂无价格，节省算不出来（不是 0 元，也不是免费）。"
    else:
        savings = round(
            (float(ref_price) - float(picked_price)) * estimated_tokens / 1000.0, 6
        )
        price_known = True
        note = ""
    return {
        "model_id": picked.get("model_id"),
        "model_name": picked.get("model_name"),
        "difficulty": difficulty,
        "reason": reason,
        "estimated_savings_usd": savings,
        "estimated_tokens": estimated_tokens,
        "reference_model_id": reference.get("model_id"),
        "reference_model_name": reference.get("model_name"),
        "price_known": price_known,
        "note": note,
    }


__all__ = [
    "ASSUMED_OUTPUT_TOKENS",
    "auto_pick_enabled",
    "get_auto_pick_settings",
    "pick_model",
    "set_auto_pick_settings",
]
