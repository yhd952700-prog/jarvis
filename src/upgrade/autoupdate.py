"""自动更新策略入口：查版 →（策略门）→ 下载校验 → 交 supervisor 编排。

全链分工（制度任务书的每一步都有归属，不在这里重复实现）：

* 查版（稳定/测试通道）：``UpgradeManager.check``，通道由配置决定；
* 下载 + SHA256 必验 + 签名校验：``UpgradeManager.download`` /
  ``downloader``。未签名现状如实：本地包无签名时 ``signature_verified``
  为 False 且 note 明示「仅哈希校验，无签名」，绝不冒充已验证；远端包
  无签名/无可信公钥在下载层直接拒绝（fail-closed）；
* 备份、停进程、应用、迁移（新版启动时 startup_migration 门）、启动、
  健康检查、提交、失败恢复回滚、更新器自恢复：独立 supervisor
  ``orchestrator``（从数据目录副本运行，journal 先落盘再动手）。

判定唯一权威是双引擎 TS 核心 ``sidecar/src/update-policy.ts``
（IPC ``update.policy``，global_legacy 桶，第四十六批 A）；本模块
只是适配层，不再保留 Python 判定副本。核心不可用时调用抛错
fail-closed，绝不回落本地判定编造策略；版本串、清单 URL、签名、
路径与凭证不进 IPC，只有 policy/allow-unsigned 原值、check 状态
枚举与两个布尔进，用户文案本地回填。

策略（``JARVIS_UPGRADE_AUTO``，默认 ``notify``，与既有 weekly 检查一致）：

* ``off``：不查版；
* ``notify``：只查版并报告，不下载不安装（用户确认后走既有 apply）；
* ``auto``：查到新版后先下载校验，校验通过才请求 supervisor 编排。
  **未签名包默认不自动安装**：签名未验证时拒绝并明示原因，须显式
  ``JARVIS_UPGRADE_ALLOW_UNSIGNED=1``（或参数 ``allow_unsigned=True``）
  才放行——这是运营者对「当前构建未签名」现状的显式接受，不是默认行为。
  通道发布与签名证书购买是 Hughes 决策，本模块不执行。
"""

from __future__ import annotations

import os
from typing import Any, Callable, Dict, Optional

from src.common.upgrade_value import judged_flag

from .channels import CHANNEL_TEXT, normalize_channel
from .downloader import cleanup_download

POLICY_OFF = "off"
POLICY_NOTIFY = "notify"
POLICY_AUTO = "auto"
POLICIES = (POLICY_OFF, POLICY_NOTIFY, POLICY_AUTO)
DEFAULT_POLICY = POLICY_NOTIFY


def _encode(value: Any) -> dict[str, Any]:
    """Typed-fact extraction only; semantics are the TS core's."""
    if value is None:
        return {"kind": "none"}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, int):
        return {"kind": "int", "text": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "text": repr(value)}
    if isinstance(value, str):
        return {"kind": "str", "value": value}
    return {"kind": "other", "text": str(value), "repr": repr(value)}


def _call(method: str, params: dict[str, Any]) -> Any:
    from src.dual_engine import update_policy as contract

    try:
        return contract.default_client().call(
            method, contract.GLOBAL_SPACE, params)
    except contract.UpdatePolicyRefusalError as exc:
        if exc.reason == "update_policy_invalid":
            raise ValueError(str(exc)) from exc
        raise


def normalize_policy(value: Any) -> str:
    result = _call("normalize", {"value": _encode(value)})
    return str(result["policy"])


def policy_from_env() -> str:
    return normalize_policy(os.environ.get("JARVIS_UPGRADE_AUTO"))


def allow_unsigned_from_env() -> bool:
    result = _call("allow_unsigned", {
        "value": _encode(os.environ.get("JARVIS_UPGRADE_ALLOW_UNSIGNED")),
    })
    return bool(result["allowed"])


def _decide(policy: str, phase: str, **facts: Any) -> str:
    result = _call("decide", {
        "policy": _encode(policy), "phase": phase, **facts,
    })
    return str(result["action"])


def channel_from_env() -> str:
    return normalize_channel(
        os.environ.get("JARVIS_UPGRADE_CHANNEL"), context="JARVIS_UPGRADE_CHANNEL"
    )


def run_auto_update(
    manager: Any,
    *,
    policy: Optional[str] = None,
    allow_unsigned: Optional[bool] = None,
    request_apply: Optional[Callable[..., Dict[str, Any]]] = None,
    trigger: str = "autoupdate",
) -> Dict[str, Any]:
    """执行一次自动更新决策；返回可审计的结果 dict（每阶段如实记录）。

    ``request_apply`` 可注入（测试用假 supervisor）；缺省走
    ``orchestrator.request_orchestrated_apply`` 真编排。
    """
    effective_policy = normalize_policy(policy) if policy is not None else policy_from_env()
    effective_allow_unsigned = (
        allow_unsigned_from_env() if allow_unsigned is None
        else bool(_call("allow_unsigned", {
            "value": _encode(allow_unsigned)})["allowed"])
    )
    channel = normalize_channel(getattr(manager.config, "channel", None))
    result: Dict[str, Any] = {
        "policy": effective_policy,
        "channel": channel,
        "channel_text": CHANNEL_TEXT[channel],
        "action": "none",
        "stages": [],
    }
    if _decide(effective_policy, "pre") == "skipped_off":
        result["message"] = "自动更新已关闭（off），未查版"
        result["stages"].append({"stage": "check", "status": "skipped_off"})
        return result

    check = manager.check(trigger=trigger)
    result["check"] = check.to_dict()
    result["stages"].append(
        {"stage": "check", "status": check.status.value, "message": check.message}
    )
    post_check = _decide(
        effective_policy, "post_check",
        check_status=check.status.value,
        has_release=check.release is not None)
    if post_check == "none":
        result["message"] = check.message
        return result

    release = check.release
    result["target_version"] = release.version
    if post_check == "notify":
        result["action"] = "notify"
        result["message"] = (
            f"{CHANNEL_TEXT[channel]}发现新版本 {release.version}"
            f"（当前 {check.current_version}）；策略为 notify，不自动安装"
        )
        return result

    # policy == auto：先下载校验（SHA256 必验；签名状态如实记录）。
    download = manager.download(release)
    try:
        result["download"] = {
            "sha256": download.sha256,
            "size": download.size,
            "signature_verified": judged_flag(download.signature_verified),
            "signature_note": download.signature_note,
        }
        result["stages"].append(
            {
                "stage": "download_verify",
                "status": "ok",
                "sha256": download.sha256,
                "signature_verified": judged_flag(download.signature_verified),
                "signature_note": download.signature_note,
            }
        )
        post_download = _decide(
            effective_policy, "post_download",
            signature_verified=judged_flag(download.signature_verified),
            allow_unsigned=effective_allow_unsigned)
        if post_download == "refused_unsigned":
            result["action"] = "refused_unsigned"
            result["message"] = (
                f"新版本 {release.version} 已下载且 SHA256 校验通过，但签名未验证"
                f"（{download.signature_note}）；自动安装默认拒绝未签名包。"
                "如运营者接受当前未签名现状，显式设置 "
                "JARVIS_UPGRADE_ALLOW_UNSIGNED=1 后重试，或手动确认升级。"
            )
            result["stages"].append(
                {"stage": "policy_gate", "status": "refused_unsigned"}
            )
            return result
        if post_download == "proceed_unsigned_allowed":
            result["stages"].append(
                {
                    "stage": "policy_gate",
                    "status": "unsigned_explicitly_allowed",
                    "signature_note": download.signature_note,
                }
            )
    finally:
        # supervisor 会按同一清单重新下载校验；这里的副本只是策略门证据。
        cleanup_download(download)

    if request_apply is None:
        from .orchestrator import request_orchestrated_apply

        request_apply = request_orchestrated_apply
    orchestration = request_apply(
        data_dir=manager.config.data_dir,
        app_root=manager.config.app_root,
        version=release.version,
    )
    result["action"] = "orchestrated_apply_requested"
    result["orchestration"] = orchestration
    result["stages"].append(
        {"stage": "orchestrate", "status": "requested", "version": release.version}
    )
    result["message"] = (
        f"已请求 supervisor 编排升级到 {release.version}："
        "备份 → 停进程 → 应用 → 迁移 → 启动 → 健康检查 → 提交，"
        "失败自动恢复回滚"
    )
    return result
