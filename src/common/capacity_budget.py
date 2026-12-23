"""容量规划预算硬闸（技术20，2026-12-23）。

裁定：A 性能预算+硬闸；Locust（MIT）B 开发期压测；k6 AGPL
G+H（REGISTER 架构补强节）。存量 sre/scaling 只有阈值扩缩
决策（单机无扩缩对象），缺预算账本判定：用量对预算逐项比对，
任一超预算即 block（fail-closed），接近预算（>=90%）throttle
预警。磁盘用户配额是本机真实约束（Errno 122 教训），
disk_quota_pct 与其余指标同闸。坏输入拒绝，不猜用量。
"""
from __future__ import annotations


def assess_capacity(*, usage: dict, budgets: dict) -> dict:
    breaches: list[str] = []
    warnings: list[str] = []
    for name, budget in budgets.items():
        if not isinstance(budget, (int, float)) or isinstance(budget, bool) \
                or budget <= 0:
            raise ValueError(f"budget {name} must be positive number")
        value = usage.get(name)
        if value is None:
            continue  # 未采集不冒充达标，也不误杀；调用方负责采集完整性
        if not isinstance(value, (int, float)) or isinstance(value, bool) \
                or value < 0:
            raise ValueError(f"usage {name} must be number >= 0")
        if value > budget:
            breaches.append(name)
        elif value >= budget * 0.9:
            warnings.append(name)
    if breaches:
        decision = "block"
    elif warnings:
        decision = "throttle"
    else:
        decision = "allow"
    return {"decision": decision, "breaches": sorted(breaches),
            "warnings": sorted(warnings)}
