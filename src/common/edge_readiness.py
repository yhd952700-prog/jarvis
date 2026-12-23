"""边缘计算就绪评估（技术20，2026-12-23）。

裁定：llama.cpp（MIT）E 本地推理 POC（真机验后 B 随包）；
ONNX Runtime（MIT）F 触发（知识库本地向量已用，见
knowledge/local_embedding）；云 Workers 等云服务 H——花费与
数据出境须 Hughes 批准（REGISTER 架构补强节）。本模块只读
评估：模型权重许可白名单（代码许可≠权重许可，NC/专有拒绝）、
设备资源门；云边缘目标只登记 hughes_approval_required，
egress 恒 False，绝不擅自出网或下载权重。
"""
from __future__ import annotations

_ALLOWED_WEIGHT_LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
    "CC-BY-4.0", "CC0-1.0",
}


def assess_edge_readiness(*, model: dict, device: dict,
                          target: str = "local") -> dict:
    reasons: list[str] = []
    if target == "cloud_edge":
        return {"ready": False, "egress": False,
                "hughes_approval_required": True,
                "reasons": ["cloud edge involves spend and data egress"]}
    if target != "local":
        raise ValueError(f"unknown target: {target!r}")
    license_name = str(model.get("license") or "")
    if license_name not in _ALLOWED_WEIGHT_LICENSES:
        reasons.append(f"weight license not allowed: {license_name or 'unknown'}")
    size_mb = model.get("size_mb")
    ram_mb = device.get("ram_mb")
    disk_mb = device.get("disk_free_mb")
    for name, value in (("size_mb", size_mb), ("ram_mb", ram_mb),
                        ("disk_free_mb", disk_mb)):
        if not isinstance(value, (int, float)) or isinstance(value, bool) \
                or value < 0:
            reasons.append(f"{name} missing or invalid")
    if not reasons:
        if size_mb > disk_mb:
            reasons.append("insufficient disk for model weights")
        # 粗门：权重驻留 + KV 缓存余量，RAM 至少 1.5 倍权重体积
        if ram_mb < size_mb * 1.5:
            reasons.append("insufficient RAM headroom for local inference")
    return {"ready": not reasons, "egress": False,
            "hughes_approval_required": False, "reasons": reasons}
