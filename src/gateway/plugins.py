"""Apps 产品面 —— 把"插件"真实呈现给人类并允许激活（Top-3 #2 缺口）。

后端插件内核 ``src.kernels/plugin/__init__.py`` 长期只有 ``register/unregister/
discover``，``load_plugin`` 标注 UNIMPLEMENTED，``activate_plugin`` 因找不到
``PluginInterface`` 永远失败。本模块把"已注册插件"与"激活"两个真实动作摊开给人看：
* ``GET /v1/plugins`` 返回真实注册表（id/name/version/status/active）；
* ``POST /v1/plugins/{plugin_id}/activate`` 真正加载插件并标记 ACTIVE。

诚实边界：本模块不发明任何插件，只渲染内核里**真实存在**的注册项；未知 id 返回 404，
激活失败会在响应里带真实 error，绝不假装成功。人类主权闸门（require_human_principal）
与 Projects 面一致。

Dual-engine split (124th A): the list visibility
*judgement* (activatable/active/builtin entries visible in
registry order, historical placeholders hidden,
total/active/hidden counts) lives ONLY in the TS core
``sidecar/src/plugin-list.ts`` (IPC ``plugins.list``,
global_legacy envelope, fail-closed). This module is a thin
adapter: it extracts typed facts (per-plugin
activatable/active/builtin booleans) and refills serialized
plugin dicts locally by index. Plugin ids, names, versions,
capabilities and errors never cross IPC. Core unavailable
raises; no plugin list verdict is fabricated.

Space 绑定（backend-five6）：内核 builtin 是 system global 能力，
激活是进程全局状态，不存在 per-Space 激活——序列化诚实标注
``space_id=""``（global_legacy 口径），绝不伪造 Space 归属。带
``space_id`` 的读/翻译先经 space_guard 验 membership（跨 Space
中性 404）；带 ``space_id`` 激活与 global 绑定不一致 fail-closed
409。真正 per-Space 的插件是外部插件面（external_plugins，记录
真 space_id + 存储命名空间隔离）。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .account_context import AccountContext, require_account_principal
from .policy import admin_claim_ok, require_bearer_payload, require_human_principal
from .space_guard import require_space_context
from src.kernels._crosscutting import bind_request_principal
from src.common.plugin_value import (
    activation_result_ok, capabilities_or_empty, label_or_empty,
    plugin_id_or_none,
    plugin_list_plan_or_none, scope_or_none, text_or_empty,
    translate_result_or_none, true_flag,
)
from src.kernels.plugin import PluginStatus, get_plugin_registry

router = APIRouter(prefix="/v1/plugins", tags=["plugins"])


class TranslateRequest(BaseModel):
    """翻译请求体（R5-16 / R3 翻译 UI 入口）。"""

    # Bounded like the voice surface (translate-check
    # 2026-12-26): unbounded text/tags rode into the plugin.
    text: str = Field(..., min_length=1, max_length=5000,
                      description="待翻译文本")
    target_language: str = Field(..., max_length=50,
                                 description="目标语种，如 zh-CN / en / ja")
    source_language: Optional[str] = Field(
        default=None, max_length=50,
        description="源语种；不填则自动检测"
    )


def _serialize(info: Any) -> Dict[str, Any]:
    """Turn a PluginInfo into an honest, frontend-friendly dict.

    Stored-shape read surface (plugin-check-b): bare capabilities
    never split into characters, a stored "false" never reads
    activatable/builtin, containers never ride to the frontend.
    """
    raw_status = getattr(info, "status", None)
    status = raw_status.value if isinstance(raw_status, PluginStatus) \
        else label_or_empty(raw_status, 64)
    error = text_or_empty(getattr(info, "error", None))
    return {
        "plugin_id": label_or_empty(getattr(info, "plugin_id", None), 200),
        "name": label_or_empty(getattr(info, "name", None)),
        "version": label_or_empty(getattr(info, "version", None)),
        "kernel_type": label_or_empty(getattr(info, "kernel_type", None)),
        "status": status,
        "active": status == PluginStatus.ACTIVE.value,
        "activatable": true_flag(getattr(info, "activatable", False)),
        "builtin": true_flag(getattr(info, "is_builtin", False)),
        "capabilities": capabilities_or_empty(
            getattr(info, "capabilities", None)),
        "scope": scope_or_none(getattr(info, "scope", None)) or "",
        "space_id": "",
        "error": error or None,
    }


@router.get("")
def list_plugins(
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """List every **loadable** registered plugin with its real status.

    Entries without a module entry point are historical placeholders (the old
    V3.0 seed rows such as ``identity-impl`` / ``tenant-A-identity-plugin``).
    They can never be activated, so they are kept out of the enable list
    instead of being rendered as permanently failing buttons.
    """
    if space_id:
        require_space_context(context, space_id)
    registry = get_plugin_registry()
    all_plugins = [_serialize(info) for info in registry.list_plugins()]
    # 内置能力（builtin）没有外部模块入口，但随包提供、已生效，必须出现在列表里；
    # 历史占位行（无入口且非内置）不可激活。直接隐藏会让前端与后端登记数对不上，
    # 因此一并返回被略过的条数，由前端用灰字如实说明。可见性判定唯一权威
    # TS 核（124A）：Python 只抽 typed facts、按 index 本地回填。
    from src.dual_engine.plugin_list import GLOBAL_SPACE, judge

    plan = judge(
        "resolve",
        GLOBAL_SPACE,
        {
            "plugin_facts": [
                {
                    "activatable": bool(p["activatable"]),
                    "active": bool(p["active"]),
                    "builtin": bool(p["builtin"]),
                }
                for p in all_plugins
            ],
        },
    )
    judged_plan = plugin_list_plan_or_none(plan, len(all_plugins))
    if judged_plan is None:
        raise HTTPException(
            status_code=503,
            detail="插件列表判定不可用，本次操作没有完成。请稍后重试。")
    return {
        "total": judged_plan["total"],
        "active": judged_plan["active"],
        "plugins": [all_plugins[i]
                    for i in judged_plan["visible_indices"]],
        "hidden": judged_plan["hidden"],
    }


@router.post("/{plugin_id}/activate")
def activate_plugin(
    plugin_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    payload: Any = Depends(require_bearer_payload),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Activate a registered plugin (real import + instantiate).

    内核插件绑定 space_id=""（system global）：带 space_id 激活先验
    membership，再因绑定不一致 fail-closed 409，绝不假装 per-Space
    激活成功。判定顺序（CI H片B）：space_id 分支先于全局 admin 门
    ——Space 成员带 space_id 激活应拿到 409 绑定不一致（five6 钉测），
    不是被 root 门先挡成 403；无 space_id 的全局激活仍须
    admin_claim_ok（admin 声称 + 活树 root，policy 单权威）。"""
    if space_id:
        require_space_context(context, space_id)
        raise HTTPException(
            status_code=409,
            detail={"code": "space_binding_mismatch",
                    "message": "内核插件是 system global 能力"
                               "（space_id 为空），不能按 Space 激活；"
                               "per-Space 插件请走外部插件面。"})
    if not admin_claim_ok(payload):
        raise HTTPException(
            status_code=403,
            detail=(
                "该操作需要管理员权限，本次操作没有完成。"
                "请用管理员账号执行，或让管理员授予权限后再试。"
            ),
        )
    registry = get_plugin_registry()
    judged_id = plugin_id_or_none(plugin_id)
    info = registry.get_plugin(judged_id) if judged_id else None
    if info is None:
        # activation-check: the raw path id rode unbounded into
        # the 404 detail; judged id or neutral text only.
        raise HTTPException(
            status_code=404,
            detail=(f"没有找到插件「{judged_id}」。请刷新列表后重试。"
                    if judged_id else "没有找到该插件。请刷新列表后重试。"),
        )
    # activation-check: a stored activatable="false" is truthy
    # and passed this gate while _serialize read it inactive.
    if not true_flag(getattr(info, "activatable", False)):
        raise HTTPException(
            status_code=409,
            detail="该条目没有可加载的模块入口，属于历史登记占位，无需激活。",
        )
    # Privilege/lifecycle change initiated by a verified admin: attribute the
    # kernel audit to that human. Authority is still adjudicated exactly as
    # before (binding is attribution only).
    with bind_request_principal(principal, kind="human", source="http-request"):
        result = registry.activate_plugin(judged_id)
    if not activation_result_ok(result, judged_id):
        # activation-check: a None result serialized to an empty
        # dict and read as a successful activation.
        # activation-check-b: FAILED/garbage/other-plugin/evil-eq
        # results also returned 200 success-shaped bodies with
        # raw error riding; only this plugin really ACTIVE is
        # success, failure is a neutral 503.
        raise HTTPException(
            status_code=503,
            detail="插件激活失败，本次操作没有完成。请稍后重试。")
    out = _serialize(result)
    out["error"] = None
    return out


# 这里**故意没有** ``POST /v1/plugins/{plugin_id}/execute``（设计决策
# §10.8.3-1：不做 HTTP 远程执行）。插件能力只在进程内调用；HTTP 面只负责把
# 真实注册表摊开（GET）和改变激活状态（activate）。0.1.2 的产品口径是"应用页
# 只有内置示例能力"，旧插件接口返回 404，因此也不存在"传能力名就替你跑"的
# 入口。tests/test_policy_approval_http.py 逐路由钉死这条约束。
#
# 例外只有一个：翻译（R5-16 / R3）。翻译是唯一一个需要“人类在界面上点一下
# 就能用”的插件能力，且它是纯进程内字典翻译（无网络、无副作用、无状态写），
# 因此给它一个**专用单能力端点** ``POST /v1/plugins/translate/translate``——
# 路径里没有 "execute"，不打开通用执行口子；控制台页面可以直接调它作为翻译
# UI 入口。其他插件能力仍无 HTTP 执行入口。


@router.post("/translate/translate")
def translate_text_endpoint(
    body: TranslateRequest,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """翻译（专用单能力端点，R5-16 / R3）。

    走内核注册表加载/激活 translate 插件并在进程内调用
    ``translate_text``。插件未登记 → 404；登记了但加载失败 → 503 并带
    真实原因；不支持的语种 → 400。绝不假装成功。
    """
    if space_id:
        require_space_context(context, space_id)
    # Language input judged before the plugin (language-
    # check-c 2026-12-28): junk/fullwidth/auto target and
    # shadow spellings rode raw into the plugin while only
    # its result was judged. Normalized tags only; source
    # None stays None (auto-detect).
    from src.common.translate_value import (
        translate_source_or_none, translate_target_or_none)

    target_language = translate_target_or_none(body.target_language)
    source_language = (
        None if body.source_language is None
        else translate_source_or_none(body.source_language))
    if target_language is None or (
            body.source_language is not None
            and source_language is None):
        raise HTTPException(
            status_code=400,
            detail="不支持的语种组合，本次翻译没有完成。")
    registry = get_plugin_registry()
    info = registry.get_plugin("translate")
    if info is None:
        raise HTTPException(
            status_code=404,
            detail="没有找到插件「translate」。请确认插件发现已生效后重试。",
        )
    instance = registry.get_loaded_plugin("translate")
    if instance is None or getattr(info, "status", None) is not \
            PluginStatus.ACTIVE:
        # activation-check-b: evil-eq status skipped activation
        # and used a stale instance; exact ACTIVE only.
        # 首次调用时代为激活（与管理员手动激活同一条路径；翻译插件
        # 无副作用，激活只是把实例载入内存）。
        with bind_request_principal(principal, kind="human", source="http-request"):
            registry.activate_plugin("translate")
        instance = registry.get_loaded_plugin("translate")
        if instance is None or getattr(info, "status", None) is not \
                PluginStatus.ACTIVE:
            raise HTTPException(
                status_code=503,
                detail="翻译插件加载失败，本次翻译没有完成。请稍后重试。",
            )
    translate = getattr(instance, "translate_text", None)
    if not callable(translate):
        raise HTTPException(
            status_code=503,
            detail="翻译插件未提供 translate_text 能力。",
        )
    try:
        result = translate(
            body.text,
            target_language,
            source_language=source_language,
        )
    except ValueError:
        # activation-check: raw plugin error text rode to the
        # caller; neutral unsupported-language text only.
        raise HTTPException(
            status_code=400,
            detail="不支持的语种组合，本次翻译没有完成。") from None
    judged = translate_result_or_none(result)
    if judged is None:
        raise HTTPException(
            status_code=503,
            detail="翻译插件返回了无法识别的结果，本次翻译没有完成。")
    return {"plugin_id": "translate", "space_id": "", **judged}
