"""运行期依赖缺失探针（健康面诚实降级唯一权威，2026-12-21 审计 P0-2）。

背景：rouge-score / sacrebleu / pycasbin / wcmatch / tantivy 都是
pyproject 核心依赖，但各自只服务一块能力，且都已改成懒加载 /
fail-closed（缺包网关能起、对应能力如实报错或降级）。审计实测的
故障是「带病运行且健康检查仍报 ok」：成员 Space 判定被 casbin
缺失全拒、备份导出因 wcmatch 缺失 500、health 却报 ok。

本模块只回答「装没装」（find_spec 不执行包代码）；健康面
（/v1/health、/v1/ready）据此降级列明缺失组件，绝不报 ok 掩盖。
可选 extra（duckdb / graphifyy / onnxruntime 等）不在清单内：
未装是设计内分档，各自状态面已如实标 unavailable，不算降级。
"""

from __future__ import annotations

import importlib.util
from typing import Any, Dict, List

#: (导入名, 包名, 受影响能力, 是否阻断就绪)
#: 阻断级 = 安全判定面 fail-closed，缺失时核心路径实际断裂；
#: 告警级 = 能力降级但有回落或只影响评估面，不拉网关出轮换。
_PROBED_DEPENDENCIES = (
    ("casbin", "pycasbin", "Space 成员权限判定（缺失时成员访问全拒）", True),
    ("wcmatch", "wcmatch", "受保护路径判定与备份/升级归档", True),
    ("rouge_score", "rouge-score", "ROUGE 文本评估指标", False),
    ("sacrebleu", "sacrebleu", "BLEU 文本评估指标", False),
    ("tantivy", "tantivy", "知识库全文检索（降级为 FTS5）", False),
)


def missing_dependencies() -> List[Dict[str, Any]]:
    """返回缺失的核心依赖清单（全装时为空列表）。"""
    missing: List[Dict[str, Any]] = []
    for module, package, capability, blocking in _PROBED_DEPENDENCIES:
        try:
            present = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError):
            present = False
        if not present:
            missing.append(
                {
                    "module": module,
                    "package": package,
                    "capability": capability,
                    "blocks_readiness": blocking,
                }
            )
    return missing


def dependency_health_check() -> Dict[str, Any]:
    """健康面检查项：全装 healthy，缺失 degraded 并逐项列明。"""
    missing = missing_dependencies()
    if not missing:
        return {
            "status": "healthy",
            "display_status": "运行依赖完整",
            "user_message": "核心运行依赖已全部安装。",
            "missing": [],
        }
    names = "、".join(item["package"] for item in missing)
    return {
        "status": "degraded",
        # 任一阻断级缺失即阻断就绪；只有告警级缺失时不拉出轮换，
        # 但总览与 health 必须看得见（advisories）。
        "blocks_readiness": any(item["blocks_readiness"] for item in missing),
        "display_status": f"缺少运行依赖：{names}",
        "user_message": (
            f"缺少 {len(missing)} 个核心运行依赖（{names}），"
            "对应能力已降级或不可用；请按锁文件补装后重启。"
        ),
        "missing": missing,
    }
