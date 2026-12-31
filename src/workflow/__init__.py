"""Workflow 执行循环。

唯一权威：``engine.WorkflowRuntime``（Python 主引擎，状态单一真相）；
旧 Phase 3 占位 ``WorkflowEngine``（workflow.py/models/templates/
state_machine，零生产引用、只被自身测试引用）与 LangGraph shadow
循环已于 B-15 删除，不再有第二引擎名。
"""

from .engine import WorkflowRuntime, get_workflow_runtime
from src.kernels.event import EventBus  # # single authority (B-16)
__all__ = ["WorkflowRuntime", "get_workflow_runtime", "EventBus"]
