"""智能20 真缺口薄切片（2026-12-23，cand/intel20）。

一权威存量保留不重造（forecast/scenario_sim/correction_rules/
eval_report/goal_task_graph/opinion_monitor/perception/evidence_chain/
kernels-memory/context_compression/opportunity_radar）；本包只补
确定性决策/闸门/校验层，零新依赖，Space 隔离 fail-closed，
不假装模型/预测/因果/世界模型能力。界面入口排队单一负责人。
"""
from ._common import IntelError
from .causal_world import causal_check, state_sandbox
from .correction import ExperienceLedger, postmortem_check, retry_gate
from .decision import forecast_decision_gate, opportunity_cards, risk_signals, score_options
from .evaluate_plan import clarification_policy, conflict_scan, eval_verdict, plan_validate
from .graph_summary_memory import extractive_summary, graph_path_check, memory_consolidation_plan
from .recommend_intent import emotion_triage, intent_gate, multimodal_manifest, rule_recommend

__all__ = [
    "ExperienceLedger", "IntelError", "causal_check", "clarification_policy",
    "conflict_scan", "emotion_triage", "eval_verdict", "extractive_summary",
    "forecast_decision_gate", "graph_path_check", "intent_gate",
    "memory_consolidation_plan", "multimodal_manifest", "opportunity_cards",
    "plan_validate", "postmortem_check", "retry_gate", "risk_signals",
    "rule_recommend", "score_options", "state_sandbox",
]
