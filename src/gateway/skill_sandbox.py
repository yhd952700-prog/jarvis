"""第三方技能包沙箱执行器（S3-3 外部技能包安全）。

为什么需要这一层
----------------
``skill_runtime`` 的正式执行面是 Windows 专用（低完整性令牌 + Job
Object），非 Windows 直接拒绝。安全口径不能只活在 Windows 上：本模块
是跨平台的**最小沙箱执行器**，复用运行时的同一套 Python 审计钩子
策略（``_PY_RUNNER``），在任何平台上都能强制：

* **默认无网络**：入口声明 ``network: true`` 也不够——必须同时有
  Boss 审批通过的授权记录且该记录本身带 network 标记，审计钩子才
  放行 socket；否则 ``socket.connect`` / ``getaddrinfo`` 直接抛
  PermissionError。第三方包（``source_tier=third_party``）同样适用，
  没有任何「包自己声明了就算数」的路径。
* **无文件写权（运行目录外）**：审计钩子拦截一切对运行目录之外的
  写打开（w/a/x/+ 模式）；脚本只能写自己的运行目录。
* **无文件读权（运行目录/技能包目录/Python 运行时库外）**：审计钩子
  同样拦截读模式 open 与 ``os.open`` 读（R5-3 修复）。脚本只能读自己的
  运行目录、自己所在的技能包目录与 Python 运行时库文件；运行目录外的
  任意文件都读不出来（零泄漏）。符号链接一律按解析后的真实路径判定。
* **运行时重算脚本哈希（R5-4 修复）**：执行前重算脚本文件的 SHA-256 并
  与安装时记录的 ``script_sha256`` 比对，不一致即拒绝运行——审批后改
  脚本不能再用旧审批蒙混过关（与正式路径 ``run_package`` 同口径）。
* **禁原生库加载**：``ctypes.dlopen/dlsym`` 被审计钩子拒绝，防止
  绕过 Python 层策略。
* **首跑必审（fail-closed）**：执行前先查既有审批表
  （``SkillApprovalStore.find_approved``，与正式运行时同一张表、
  同一匹配键：技能 + 入口 + 包哈希 + 脚本哈希）。查不到已批准记录
  → 抛 ``SkillRunRefused``，进程根本不会被拉起。
* **配置消费（R5-10）**：``plugins.sandbox.enabled=false`` 时沙箱执行器
  直接拒绝运行（fail-closed：沙箱是强制安全边界，关闭不等于“裸跑”）；
  ``plugins.sandbox.timeout_seconds`` 作为全局上限与包声明限额取小值。

只支持 python 入口（与 ``_PY_RUNNER`` 策略同范围）；node/powershell
入口明确拒绝并说明，不假装隔离。资源上限沿用包声明的 limits
（超时至少生效），环境变量是最小集（不继承宿主环境）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from typing import Any, Dict, Optional

from src.common.bool_value import parse_bool
from src.common.sandbox_value import (
    dict_or_empty, first_timeout, str_list, true_flag)

from .skill_import import DEFAULT_LIMITS
from .skill_library import resolved_tier
from .skill_runtime import (
    _PY_RUNNER,
    SkillApprovalStore,
    SkillRunRefused,
    _parse_result,
    _sha256_file,
    append_audit,
    runs_dir,
)


def _plugins_sandbox_config() -> Dict[str, Any]:
    """``plugins.sandbox`` 配置（R5-10 消费方）。

    惰性导入 ``load_runtime_config``（避免与 gateway.main 的循环导入）。
    读不到配置时按默认（开启、30 秒）处理，绝不因配置读取失败而放行
    或拒跑；非法值由 ``load_runtime_config`` 归一化并记日志，这里只取
    已归一化的值。
    """
    try:
        from .main import load_runtime_config

        plugins = load_runtime_config().get("plugins") or {}
        sandbox = plugins.get("sandbox") or {}
        return sandbox if isinstance(sandbox, dict) else {}
    except Exception:
        return {}


def effective_network(
    record: Dict[str, Any], entry: Dict[str, Any], approval: Optional[Dict[str, Any]]
) -> bool:
    """本次运行到底能不能联网：声明 ∧ 审批，两者缺一不可。

    第三方包额外一条：审批记录必须明确带 network 标记（审批人当时
    看到的就是带联网标记的申请），包的自报声明永远不单独生效。
    """
    # Only the real True on both sides grants network: a stored
    # "false"/1 declaration or approval never bool()-reads as
    # network allowed (sandbox-check).
    if not isinstance(entry, dict) or not true_flag(entry.get("network")):
        return False
    if not isinstance(approval, dict) \
            or not true_flag(approval.get("network")):
        return False
    return True


def run_entrypoint_sandboxed(
    *,
    record: Dict[str, Any],
    package: Dict[str, Any],
    entrypoint_id: str,
    params: Dict[str, Any],
    requester: str,
) -> Dict[str, Any]:
    """在沙箱里跑一个已批准的入口；未批准直接拒绝（fail-closed）。"""
    record = dict_or_empty(record)
    package = dict_or_empty(package)
    skill_id = str(record.get("id") or "") \
        if isinstance(record.get("id"), str) else ""
    runtime = dict_or_empty(package.get("runtime"))
    raw_entries = runtime.get("entrypoints")
    entry = next(
        (
            item
            for item in (raw_entries if isinstance(raw_entries, list)
                         else [])
            if isinstance(item, dict)
            and isinstance(item.get("id"), str)
            and item.get("id") == entrypoint_id
        ),
        None,
    )
    if entry is None:
        raise SkillRunRefused(f"技能没有名为「{entrypoint_id}」的运行入口。")
    if not parse_bool(record.get("enabled")):
        raise SkillRunRefused("技能未启用，不能运行。请先在技能中心启用。")
    if str(entry.get("interpreter") or "") != "python":
        raise SkillRunRefused(
            "沙箱执行器只支持 python 入口；"
            f"该入口是 {entry.get('interpreter') or '未知'}，请走正式运行时。"
        )

    # R5-10：沙箱是强制安全边界。配置关闭它（plugins.sandbox.enabled=false）
    # 的含义是“沙箱执行服务不可用”，不是“可以裸跑”——直接拒绝，fail-closed。
    sandbox_cfg = _plugins_sandbox_config()
    if sandbox_cfg.get("enabled") is False:
        raise SkillRunRefused(
            "插件沙箱已在配置中关闭（plugins.sandbox.enabled=false），"
            "技能运行被拒绝：沙箱是强制安全边界，关闭后不提供无沙箱执行路径。"
        )

    approvals = SkillApprovalStore()
    approval = approvals.find_approved(
        skill_id,
        entrypoint_id,
        package.get("package_hash")
        if isinstance(package.get("package_hash"), str) else "",
        entry.get("script_sha256")
        if isinstance(entry.get("script_sha256"), str) else "",
    )
    if approval is None:
        # 首跑必审：第三方包尤其如此——没过审，连进程都不拉起。
        raise SkillRunRefused(
            "首次运行必须先经 Boss 审批（fail-closed）："
            "该入口尚无已批准的授权记录，沙箱拒绝执行。"
        )

    install_dir = package.get("install_dir") \
        if isinstance(package.get("install_dir"), str) else ""
    script_rel = entry.get("script") \
        if isinstance(entry.get("script"), str) else ""
    script_path = os.path.abspath(os.path.join(install_dir, script_rel))
    prefix = os.path.abspath(install_dir).rstrip("\\/") + os.sep
    if not script_path.startswith(prefix) or not os.path.isfile(script_path):
        raise SkillRunRefused("技能脚本不在包目录内或已被删除，拒绝运行。")

    # R5-4：运行时重算脚本哈希（与正式路径 run_package 同口径）。审批后
    # 改了脚本文件、安装记录没更新时，旧审批不能再放行改后的脚本。
    expected_sha = entry.get("script_sha256") \
        if isinstance(entry.get("script_sha256"), str) else ""
    actual_sha = _sha256_file(script_path)
    if expected_sha and actual_sha != expected_sha:
        raise SkillRunRefused(
            "技能脚本与安装时记录的哈希不一致（可能被改动），已拒绝运行，请重新安装。"
        )

    tier = resolved_tier(record)
    network = effective_network(record, entry, approval)
    limits = {**DEFAULT_LIMITS, **dict_or_empty(runtime.get("limits"))}
    # Garbage/huge declared timeout never crashes or unbounds the
    # run: import bound is 300s, so clamp there (sandbox-check).
    timeout = first_timeout(limits.get("timeout_seconds"),
                            default=30, high=300)
    # R5-10：配置超时是全局上限，与包声明限额取小值（只收紧，不放宽）。
    cfg_timeout = sandbox_cfg.get("timeout_seconds")
    if cfg_timeout is not None:
        timeout = min(timeout, first_timeout(cfg_timeout, default=30,
                                             high=3600))

    run_id = f"sandbox_{uuid.uuid4().hex[:12]}"
    run_root = os.path.join(runs_dir(), run_id)
    run_dir = os.path.join(run_root, "workspace")
    os.makedirs(run_dir, exist_ok=True)
    input_path = os.path.join(run_root, "input.json")
    with open(input_path, "w", encoding="utf-8") as handle:
        json.dump(dict_or_empty(params), handle, ensure_ascii=False)

    env = {
        "PATH": os.environ.get("PATH", ""),
        "TEMP": run_dir,
        "TMP": run_dir,
        "HOME": run_dir,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "JARVIS_SKILL_ID": skill_id,
        "JARVIS_ENTRYPOINT": entrypoint_id,
        "JARVIS_RUN_DIR": run_dir,
        "JARVIS_ALLOW_NETWORK": "1" if network else "0",
        "JARVIS_SOURCE_TIER": tier,
    }
    argv = [
        sys.executable, "-I", "-X", "utf8", "-c", _PY_RUNNER,
        script_path, run_dir, input_path,
        *str_list(entry.get("args"), max_items=64, max_len=4096),
    ]
    audit_base = {
        "skill_id": skill_id,
        "skill_name": record.get("name"),
        "run_id": run_id,
        "entrypoint_id": entrypoint_id,
        "script": entry.get("script"),
        "script_sha256": actual_sha,
        "requester": requester,
        "via": "sandbox",
        "source_tier": tier,
        "network": network,
    }
    append_audit({"event": "start", **audit_base})
    started = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            argv,
            cwd=run_dir,
            env=env,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
        )
        exit_code: Optional[int] = proc.returncode
        stdout, stderr = proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = None
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
    duration_ms = int((time.monotonic() - started) * 1000)
    summary, payload, _mode = _parse_result(stdout, exit_code or 0)
    status = "timeout" if timed_out else ("ok" if exit_code == 0 else "failed")
    result = {
        "run_id": run_id,
        "skill_id": skill_id,
        "entrypoint_id": entrypoint_id,
        "status": status,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "summary": summary,
        "result": payload,
        "stdout": stdout[-4000:],
        "stderr": stderr[-4000:],
        "isolation": "audit-hook sandbox (network denied unless approved, "
        "reads confined to run dir + skill dir + Python libraries, "
        "writes confined to run dir, ctypes blocked)",
        "network_allowed": network,
        "source_tier": tier,
        "run_dir": run_dir,
    }
    append_audit({"event": "finish", **audit_base, "status": status})
    return result


__all__ = ["effective_network", "run_entrypoint_sandboxed"]
