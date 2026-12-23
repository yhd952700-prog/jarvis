"""异地灾备就绪评估（安全组候选，2026-12-23；140cov B39）。

唯一备份权威不变：src.backup（restic BSD-2-Clause + age
BSD-3-Clause 已登记）。本模块只读评估 auto_backup_status 的
状态面：本地备份新鲜度/加密/恢复演练是否过关；异地目标涉及
花费与数据出境，只登记触发（hughes_approval_required），
绝不擅自上云、绝不上传、绝不花钱。Litestream（Apache-2.0）
RPO 明确时才触发评估。
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional


def assess_dr_readiness(status: Any, *, now: Optional[float] = None,
                        max_age_hours: float = 48.0,
                        restore_drill_ok: Optional[bool] = None,
                        offsite_configured: bool = False) -> Dict[str, Any]:
    """只读就绪评估。status 形状同 auto_backup_status 返回。"""
    if not isinstance(status, dict):
        raise ValueError("dr readiness needs a status dict")
    now_ts = float(now if now is not None else time.time())
    findings: List[Dict[str, Any]] = []
    latest = status.get("latest")

    if not latest:
        findings.append({"kind": "no_local_backup", "severity": "high",
                         "detail": "从未完成自动备份，先跑一次本地备份"})
        local_ready = False
    else:
        age_hours = max(0.0, (now_ts - float(latest.get("timestamp") or 0))
                        / 3600.0)
        if age_hours > max_age_hours:
            findings.append({"kind": "stale_backup", "severity": "high",
                             "detail": f"最近备份已 {age_hours:.1f} 小时"
                                       f"（上限 {max_age_hours} 小时）"})
        if not latest.get("encrypted"):
            findings.append({"kind": "unencrypted_backup",
                             "severity": "high",
                             "detail": "最近备份未加密，不可作灾备副本"})
        local_ready = not any(f["severity"] == "high" for f in findings)

    if restore_drill_ok is not True:
        findings.append({"kind": "restore_drill_unverified",
                         "severity": "medium",
                         "detail": "恢复演练未验证（run_temp_restore_drill）"})
        local_ready = False

    if not offsite_configured:
        findings.append({"kind": "offsite_not_configured",
                         "severity": "medium",
                         "detail": "异地副本未配置：涉及花费/数据出境，"
                                   "须 Hughes 批准目标后再接 restic 异地仓"})
    return {
        "local_ready": local_ready,
        # 异地未批/未配之前，完整灾备不冒充就绪。
        "ready": bool(local_ready and offsite_configured),
        "findings": findings,
        "offsite": {
            "configured": bool(offsite_configured),
            "uploaded": False,
            "action": ("none" if offsite_configured
                       else "hughes_approval_required"),
            "trigger": "Hughes 批准异地目标（花费+数据出境）后，"
                       "restic 异地仓 + age 加密 + 恢复演练为验收门",
        },
    }
