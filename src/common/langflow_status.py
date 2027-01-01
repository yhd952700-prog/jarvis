"""Langflow status single exit (逐面换开源 Langflow 面).

上游 langflow-ai/langflow，MIT，曾评估钉版 1.14.1；
[langflow] extra 现为空（不钉装）。整套官方用法 =
`langflow run` 服务 + /health_check + /api/v1/version +
登录/API key + /api/v1/run/{flow_id}；POC 已随传递
orjson Critical 阻断撤下（grype 硬门红 run 53116331354），
无整装真跑证明，不宣称已接线。

边界（如实登记，不假绿）：Langflow 是整套可视化工作流
构建器+运行时，自带第二工作流权威与 464 包传递依赖
（哈希锁实测），与 Jarvis engine-store 唯一权威冲突；
本机 1.5 核不装不跑。本出口只报状态（PATH 探针，
不执行），不安装、不启动、不回显凭据。真接线须先裁定
权威归属（外部服务集成 vs 替换自研工作流面），未裁定前
不销账、不宣称已替换任何自研面（删自研 0 行）。
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["langflow_status"]


def langflow_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'Langflow', 'MIT', ('langflow',), 'runs_langflow',
        'status only; MIT whole official set 1.14.1 evaluated, '
        'NOT installed: transitive orjson 3.13.0 Critical '
        'CVE-2026-120506 no fix, grype gate red run '
        '53116331354; 464-package transitive tree '
        'and second workflow authority vs engine-store, not '
        'installed or run on this host, authority ruling owed '
        'before wiring, zero self-built lines deleted')
