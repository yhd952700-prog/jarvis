"""Dual-engine 293rd batch A: intel weekly
report rendering judgement sole authority is
the TS core (intel.report)."""
import pytest

from src.intel.models import (
    AdvisoryRecord,
    Candidate,
    ChangeRecord,
    GapRecord,
    LicenseRecord,
    ProposalRecord,
    ProvenanceRecord,
    ScanBudget,
    IntelSnapshot,
)
from src.intel.report import default_report_path, render_report


def _candidate(url, status="fetched", **kw):
    return Candidate(
        repo_url=url, name=url.rsplit("/", 1)[-1],
        first_seen_at="t0", last_assessed_at="t9",
        last_status=status, **kw)


def _render(**over):
    args = dict(
        candidates=[], snapshots=[], licenses=[],
        advisories=[], gaps=[], proposals=[],
        provenance=[], changes=[],
        budget=ScanBudget(max_repos=10, repos_reserved=2,
                          max_api_calls=60, api_calls_used=3),
        category="tool", repo_urls=["https://x/a"],
        generated_at="2026-12-24T00:00:00+00:00")
    args.update(over)
    return render_report(**args)


def test_counts_labels_and_empty_sections():
    text = _render(candidates=[
        _candidate("https://x/a", "fetched", language="Go",
                   stars=5, last_commit_at="c1"),
        _candidate("https://x/b", "partial",
                   last_error="boom"),
        _candidate("https://x/c", "not_fetched",
                   last_error="nope"),
        _candidate("https://x/d", "weird"),
    ])
    assert "提交 1，完整获取 1，部分获取 1，未获取 1" in text
    assert "| a | Go | 5 | c1 | 已获取 | https://x/a |" in text
    assert "部分未获取（boom）" in text
    assert "| d | - | - | - | weird | https://x/d |" in text
    assert "本轮没有许可证记录。" in text
    assert "本轮没有候选进入建议采用列表。" in text
    assert "- https://x/c · 仓库 · nope" in text


def test_license_advisory_change_gap_proposal_rows():
    text = _render(
        licenses=[LicenseRecord(
            repo_url="https://x/a", license_id="MIT",
            source_url="u", verdict="permissive",
            category="tool", allowed=True,
            captured_at="t", reason="ok")],
        advisories=[
            AdvisoryRecord(
                repo_url="https://x/a", source="osv",
                source_url="u1", fetch_status="fetched",
                fetched_at="t"),
            AdvisoryRecord(
                repo_url="https://x/b", source="osv",
                source_url="u2", fetch_status="partial",
                fetched_at="t", advisory_id="GHSA-1",
                ecosystem="npm", package="pkg",
                severity="high", error_reason="slow"),
        ],
        changes=[ChangeRecord(
            repo_url="https://x/a", source="gh",
            source_url="u", previous_version=None,
            current_version="v2", previous_commit="abc",
            current_commit=None, detected_at="t")],
        gaps=[
            GapRecord(repo_url="https://x/a",
                      capability="cap", status="existing",
                      file_paths=["src/a.py"],
                      assessed_at="t"),
            GapRecord(repo_url="https://x/b",
                      capability="hidden", status="fake",
                      file_paths=[], assessed_at="t",
                      relevant=False),
        ],
        proposals=[
            ProposalRecord(
                repo_url="https://x/a", strategy="采用",
                effort="s", risk="low",
                license_conclusion="MIT", adoptable=True,
                summary="", created_at="t"),
            ProposalRecord(
                repo_url="https://x/b", strategy="改造",
                effort="m", risk="mid",
                license_conclusion="GPL", adoptable=False,
                summary="", created_at="t"),
        ])
    assert "| https://x/a | MIT | permissive | tool | 可 | ok |" \
        in text
    assert "已查询·无公告记录" in text
    assert "| npm/pkg | GHSA-1 | - | high |" in text
    assert "| https://x/a | abc | v2 | t | u |" in text
    assert "🟢 真接线" in text
    assert "hidden" not in text
    adopt = text.split("## 不建议采用")[0]
    assert "https://x/a" in adopt.split("建议采用")[-1]
    assert "https://x/b" in text.split("## 不建议采用")[1]


def test_unfetched_dedup_three_sources():
    text = _render(
        candidates=[_candidate("https://x/a", "not_fetched")],
        snapshots=[IntelSnapshot(
            repo_url="https://x/a", fetched_at="t",
            source_url="u", fetch_status="partial",
            details=[
                {"status": "fetched", "resource": "repo",
                 "url": "https://x/a"},
                {"status": "partial", "resource": "license",
                 "url": "u2", "reason": "",
                 "attempted_at": "t2"},
                {"status": "partial", "resource": "license",
                 "url": "u2", "reason": "dup",
                 "attempted_at": "t3"},
            ])],
        advisories=[AdvisoryRecord(
            repo_url="https://x/a", source="osv",
            source_url="u3", fetch_status="not_fetched",
            fetched_at="t4")])
    section = text.split("## 本轮未获取仓库/资源及原因")[1]
    assert section.count("https://x/a · 仓库") == 1
    assert "license · 未获取 · u2 · t2" in section
    assert "dup" not in section
    assert "OSV 安全公告 · 未获取 · u3 · t4" in section


def test_provenance_history_branches():
    def prov(history):
        return ProvenanceRecord(
            repo_url="https://x/a", source="gh",
            source_url="u", captured_at="t",
            license_id=None, version=None,
            change_history=history)

    assert "| - | - | - | t |" in _render(
        provenance=[prov({})])
    assert "首次抓取" in _render(
        provenance=[prov({"first_capture": True,
                          "changed": True})])
    assert "变更：v1 → abc（t2 发现）" in _render(
        provenance=[prov({
            "changed": True, "previous_version": "v1",
            "current_commit": "abc",
            "detected_at": "t2"})])
    assert "版本未变" in _render(
        provenance=[prov({"changed": False})])


def test_stamp_and_quota_notes():
    path = default_report_path("2026-12-24T01:02:03+00:00")
    assert path.name == "osi-radar-20261224T010203.md"
    text = _render(quota_notes=["cap hit"],
                   capability_map_source="docs/x.md")
    assert "- 配额事件：cap hit" in text
    assert "唯一对照源：`docs/x.md`" in text
    assert "- 配额事件：无" in _render()


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.intel_report_judgement as contract  # noqa: E501

    def down():
        raise contract.IntelReportContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.IntelReportContractError):
        _render()
    with pytest.raises(contract.IntelReportContractError):
        default_report_path("2026-12-24T01:02:03+00:00")
