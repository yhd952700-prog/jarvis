"""数据组候选薄切片（2026-12-23）：报表/告警/竞品/情报/问卷。

一职责一权威：duckdb 用量分析（src/common/analytics_query）、
rss_monitor、opinion_monitor、alert_push 通知、evidence_chain
均为存量权威，本包只补真缺口的后端薄层，零新依赖、Space
隔离 fail-closed、不外发、不抓取。
"""
from src.data_ops import (
    anomaly_rules,
    competitor_watch,
    market_intel,
    report_render,
    survey_analysis,
)
__all__ = ["anomaly_rules", "competitor_watch", "market_intel", "report_render", "survey_analysis"]
