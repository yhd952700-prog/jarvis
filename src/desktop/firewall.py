"""防火墙 / 局域网可达性**只读**检测 + 用户自助指引。

边界（硬约束）：
  * 只执行只读 PowerShell 查询（``Get-NetFirewallProfile`` /
    ``Get-NetConnectionProfile`` / ``Get-NetTCPConnection`` /
    ``Get-NetFirewallRule``），**绝不** ``New-NetFirewallRule`` /
    ``Set-NetFirewallProfile`` / ``netsh advfirewall set``。
  * 不请求管理员权限，不操作任何安全软件。
  * 输出里的命令只是**给用户自己复制执行**的参考，工具本身不会运行它。

手机连不上时，按顺序排查：端口是否只听回环 → 当前网络是否为"公用"
（Windows 默认阻断入站）→ 防火墙是否开启且没有放行规则。

判定唯一权威是 TS 核心 ``desktop.firewall``
（sidecar/src/desktop-firewall-judgement.ts，双引擎 287 批 A）：
PowerShell 运行结果选取、JSON 列表解析接受与 dict 项保留选取、
放行规则答复选取、PowerShell 真值与网络类别选取、最终
risk/reasons/errors/guidance 排序全归 TS；本模块只按旧序探针
并提取 typed facts（真值/类型/阶段布尔），名称、地址、端口与
异常原文不进 IPC、本地回填。探针执行（os/subprocess 只读
PowerShell/json）留 Python。核心不可用抛错 fail-closed，
绝不编造判定，也绝不自动修改防火墙。
"""

from __future__ import annotations

import os
import subprocess
from typing import Any

from ..common.atomic_value import strict_json_loads
from ..common.desktop_value import (
    clean_ps_rows, firewall_verdict_or_none, judged_allow_answer,
    judged_desktop_text, judged_listener_rows,
    judged_network_category_text, judged_port, listener_is_loopback)
from ._platform import no_window_flags as _no_window_flags

#: 明确写死的策略：本工具永不自动修改防火墙。
AUTO_MODIFY_FIREWALL = False

_DISCLAIMER = "本工具只读检测，绝不修改防火墙或安全软件设置，也不请求管理员权限。"


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.desktop_firewall_judgement import judge

    verdict = judge(method, "global_legacy", params)
    checked = firewall_verdict_or_none(verdict, method, params)
    if checked is None:
        raise RuntimeError("防火墙判定结果无效，已拒绝采用")
    return checked


def _run_powershell(script: str, timeout: float = 20.0) -> tuple[str | None, str | None]:
    """执行一段只读 PowerShell，返回 ``(stdout, error)``。"""
    if judged_desktop_text(script, 4096) is None:
        raise RuntimeError("防火墙查询脚本无效，已拒绝执行")
    if type(timeout) not in (int, float) or not 0 < timeout <= 120:
        timeout = 20.0
    is_nt = os.name == "nt"
    if not is_nt:
        _judge("run_result", {
            "is_nt": False, "run_outcome": "not_run",
        })
        return None, "非 Windows 平台，无法查询 Netsh/Net 防火墙"
    try:
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
            creationflags=_no_window_flags(),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        _judge("run_result", {
            "is_nt": True, "run_outcome": "error",
        })
        return None, f"PowerShell 查询失败（{type(exc).__name__}）"
    nonzero = bool(completed.returncode != 0)
    stderr_text: str | None = None
    if nonzero:
        stderr_text = (completed.stderr or "").strip()[:300]
    verdict = _judge("run_result", {
        "is_nt": True,
        "run_outcome": "ok",
        "returncode_zero": not nonzero,
        "stderr_truthy": bool(stderr_text) if nonzero else None,
    })
    if verdict["pick"] == "stderr":
        return None, f"powershell 退出码 {completed.returncode}"
    if verdict["pick"] == "exit_code":
        return None, f"powershell 退出码 {completed.returncode}"
    return (completed.stdout or "")[:1_048_576].strip(), None


def _parse_list(text: str | None) -> tuple[list[dict[str, Any]], str | None]:
    if type(text) is not str or len(text) > 1_048_576:
        text = None
    text_truthy = bool(text)
    if not text_truthy:
        _judge("parse_list", {
            "text_truthy": False, "parse_outcome": "not_parsed",
        })
        return [], None
    ok, data = strict_json_loads(text)
    if not ok:
        _judge("parse_list", {
            "text_truthy": True, "parse_outcome": "decode_error",
        })
        return [], "JSON 解析失败"
    is_dict = isinstance(data, dict)
    is_list = isinstance(data, list)
    items: list[Any] | None = None
    if is_dict:
        items = [data]
    elif is_list:
        items = data[:1000]
    verdict = _judge("parse_list", {
        "text_truthy": True,
        "parse_outcome": "value",
        "value_is_dict": is_dict,
        "value_is_list": is_list,
        "item_is_dict": (
            [isinstance(item, dict) for item in items]
            if items is not None else None
        ),
    })
    if verdict["pick"] == "not_list":
        return [], "PowerShell 返回结构不是列表"
    assert items is not None
    return clean_ps_rows(
        [items[index] for index in verdict["keep_indices"]]), None


def _query_list(script: str) -> tuple[list[dict[str, Any]], str | None]:
    """PowerShell 列表查询唯一判定（backend-five23）：profiles/
    networks/listeners 此前逐字复制 run+parse_list 取首元。"""
    out, err = _run_powershell(script)
    rows, parse_err = _parse_list(out)
    # A parse failure is a query failure: never swallow it
    # into an empty, error-free (falsely reassuring) result.
    return rows, err or parse_err


def _query_profiles() -> tuple[list[dict[str, Any]], str | None]:
    return _query_list(
        "@(Get-NetFirewallProfile -ErrorAction SilentlyContinue | "
        "Select-Object Name,Enabled) | ConvertTo-Json -Compress"
    )


def _query_networks() -> tuple[list[dict[str, Any]], str | None]:
    return _query_list(
        "@(Get-NetConnectionProfile -ErrorAction SilentlyContinue | "
        "Select-Object Name,NetworkCategory,InterfaceAlias) | ConvertTo-Json -Compress"
    )


def _query_listeners(port: int) -> tuple[list[dict[str, Any]], str | None]:
    if judged_port(port) is None:
        raise RuntimeError("防火墙检测端口无效，已拒绝查询")
    return _query_list(
        "@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | "
        f"Where-Object {{ $_.LocalPort -eq {int(port)} }} | "
        "Select-Object LocalAddress,LocalPort,OwningProcess) | ConvertTo-Json -Compress"
    )


def _query_allow_rule(port: int) -> tuple[bool | None, str | None]:
    if judged_port(port) is None:
        raise RuntimeError("防火墙检测端口无效，已拒绝查询")
    script = (
        "$found = 'false';"
        "foreach ($r in (Get-NetFirewallRule -Direction Inbound -Action Allow -Enabled True "
        "-ErrorAction SilentlyContinue)) {"
        "  $pf = $r | Get-NetFirewallPortFilter -ErrorAction SilentlyContinue;"
        "  if (-not $pf) { continue };"
        "  if ($pf.Protocol -ne 'TCP') { continue };"
        f"  $lp = @($pf.LocalPort);"
        f"  if (($lp -contains 'Any') -or ($lp -contains '{int(port)}')) {{ $found = 'true'; break }}"
        "}"
        "$found"
    )
    out, err = _run_powershell(script, timeout=30.0)
    answer = judged_allow_answer(out)
    if answer is None and out is not None and err is None:
        # Garbage/multiline answer is unknown, never
        # "no allow rule"; the raw text never echoes.
        err = "入站规则查询结果无效"
    out_is_none = answer is None
    verdict = _judge("allow_rule", {
        "out_is_none": out_is_none,
        "normalized_eq_true": None if out_is_none else answer,
    })
    return verdict["found"], err


def _guidance(port: int | None, pick: str) -> list[str]:
    port_text = str(port) if pick == "port" else "服务实际端口"
    steps = [
        "确认手机和电脑连的是同一个 Wi-Fi（不要一边连公司/学校网络、另一边连手机热点）。",
        "Windows 安全中心 → 防火墙和网络保护 → 专用网络 →「允许应用通过防火墙」→ "
        "勾选 Python（或运行本程序的 pythonw.exe）。",
        "若当前网络被识别为「公用」，切到「专用」：设置 → 网络和 Internet → Wi-Fi → "
        "当前网络的「网络配置文件」改为「专用网络」。",
        "仍不通时，用**你自己**打开的管理员 PowerShell 执行下面这条放行命令"
        "（本工具不会替你执行）：",
        f'  New-NetFirewallRule -DisplayName "Jarvis LAN {port_text}" -Direction Inbound '
        f"-Protocol TCP -LocalPort {port_text} -Action Allow -Profile Private",
        "公司/学校网络可能做了客户端隔离（AP isolation），需联系网管放行同一网段互访。",
    ]
    return steps


def _truthy(value: Any) -> bool:
    """PowerShell 的 ConvertTo-Json 会把布尔值输出为 true/false，也可能给 0/1。

    只认 exact bool / exact int 1 / exact 文本 true|1；容器、浮点、
    evil 钩子一律读假，绝不调用其 __eq__/__str__。"""
    is_true = value is True
    eq_one: bool | None = None
    str_in_set: bool | None = None
    if not is_true:
        eq_one = type(value) is int and value == 1
        if not eq_one:
            str_in_set = type(value) is str and \
                value.strip().lower() in {"true", "1"}
    verdict = _judge("truthy", {
        "is_true": is_true,
        "eq_one_truthy": eq_one,
        "str_in_set": str_in_set,
    })
    return verdict["truthy"]


def _network_category(value: Any) -> str:
    """``NetworkCategory`` 在 JSON 里可能是字符串，也可能是 NLM 枚举整数。

    只认 exact 文本 / exact int 0|1|2；bool、浮点、容器、evil
    一律读 Unknown，绝不 hash/str 垃圾形状。"""
    clean = judged_network_category_text(value)
    is_str = type(value) is str
    str_truthy = bool(value.strip()) if is_str else None
    if is_str and str_truthy:
        _judge("network_category", {
            "value_is_str": True, "str_truthy": True,
        })
        return clean or "Unknown"
    eq = [type(value) is int and value == i for i in range(3)]
    verdict = _judge("network_category", {
        "value_is_str": is_str,
        "str_truthy": str_truthy,
        "eq_0": eq[0],
        "eq_1": eq[1],
        "eq_2": eq[2],
    })
    pick = verdict["pick"]
    if pick == "public":
        return "Public"
    if pick == "private":
        return "Private"
    if pick == "domain":
        return "DomainAuthenticated"
    return "Unknown"


def inspect_firewall(port: int | None = None) -> dict[str, Any]:
    """只读检测防火墙与局域网可达性，返回诊断结论 + 用户自助指引。"""
    if port is not None and judged_port(port) is None:
        raise RuntimeError("防火墙检测端口无效，已拒绝检测")
    profiles, profiles_err = _query_profiles()
    networks, networks_err = _query_networks()

    enabled_profiles: list[str] = []
    for profile in profiles:
        if _truthy(profile.get("Enabled")):
            enabled_profiles.append(
                judged_desktop_text(profile.get("Name")) or "?")
    public_networks: list[str] = []
    for network in networks:
        category = _network_category(network.get("NetworkCategory"))
        if category.lower() == "public":
            public_networks.append(
                judged_desktop_text(network.get("Name"))
                or judged_desktop_text(network.get("InterfaceAlias"))
                or "?")

    listeners: list[dict[str, Any]] = []
    allow_rule: bool | None = None
    listeners_err: str | None = None
    allow_err: str | None = None
    port_truthy = bool(port)
    if port_truthy:
        raw_listeners, listeners_err = _query_listeners(port)  # type: ignore[arg-type]
        listeners, dropped = judged_listener_rows(raw_listeners, port)
        if dropped and listeners_err is None:
            listeners_err = "端口监听结果无效"
        allow_rule, allow_err = _query_allow_rule(port)  # type: ignore[arg-type]

    listeners_any: bool | None = None
    addresses: set[str] | None = None
    subset_loopback: bool | None = None
    allow_state: str | None = None
    if port_truthy:
        listeners_any = bool(listeners)
        if listeners_any:
            addresses = {
                item["LocalAddress"] for item in listeners
            }
            subset_loopback = bool(addresses) and all(
                listener_is_loopback(addr) for addr in addresses)
        allow_state = (
            "true" if allow_rule is True
            else "false" if allow_rule is False
            else "none"
        )

    verdict = _judge("inspect", {
        "is_nt": os.name == "nt",
        "profiles_error": bool(profiles_err),
        "networks_error": bool(networks_err),
        "enabled_any": bool(enabled_profiles),
        "public_any": bool(public_networks),
        "port_truthy": port_truthy,
        "listeners_error": (
            bool(listeners_err) if port_truthy else None),
        "listeners_any": listeners_any,
        "addresses_subset_loopback": subset_loopback,
        "allow_error": bool(allow_err) if port_truthy else None,
        "allow_state": allow_state,
    })

    def error_text(code: str) -> str:
        if code == "profiles":
            return f"防火墙配置查询失败：{profiles_err}"
        if code == "networks":
            return f"网络配置查询失败：{networks_err}"
        if code == "listeners":
            return f"端口监听查询失败：{listeners_err}"
        return f"入站规则查询失败：{allow_err}"

    errors = [error_text(code) for code in verdict["error_codes"]]

    def reason_text(code: str) -> str:
        if code == "no_listener":
            return f"端口 {port} 当前没有监听（服务未启动或绑定失败）"
        if code == "loopback_only":
            return (
                f"端口 {port} 只监听回环地址，手机无法访问"
                "（应以 0.0.0.0 绑定）"
            )
        if code == "listening":
            return (
                f"端口 {port} 正在监听："
                f"{', '.join(sorted(addresses or set()))}"
            )
        if code == "public_network":
            return (
                f"当前网络被识别为「公用」："
                f"{', '.join(public_networks)}，Windows 默认阻断入站"
            )
        if code == "no_allow_rule":
            return (
                f"防火墙已开启（{', '.join(enabled_profiles)}），"
                f"未找到端口 {port} 的入站放行规则"
            )
        return (
            f"防火墙已开启（{', '.join(enabled_profiles)}），"
            f"已找到端口 {port} 的 TCP 入站放行规则"
        )

    reasons = [reason_text(code) for code in verdict["reason_codes"]]

    return {
        "supported": verdict["supported"],
        "port": port,
        "firewall_profiles": profiles,
        "enabled_profiles": enabled_profiles,
        "network_profiles": networks,
        "public_networks": public_networks,
        "listeners": listeners,
        "allow_rule_found": allow_rule,
        "risk": verdict["risk"],
        "reasons": reasons,
        "guidance": _guidance(port, verdict["guidance_pick"]),
        "auto_modify": verdict["auto_modify"],
        "disclaimer": _DISCLAIMER,
        "errors": errors,
    }


__all__ = ["AUTO_MODIFY_FIREWALL", "inspect_firewall"]
