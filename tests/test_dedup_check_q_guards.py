"""dedup-check-q: last same-name groups, canonical names unique / zero."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("RunBody") == ["src/gateway/golden_api.py"]
    assert defs("SearchRequest") == ["src/api/routes/knowledge.py"]
    assert defs("SpaceIn") == ["src/gateway/space_in.py"]
    assert defs("TranslateRequest") == ["src/gateway/plugins.py"]
    assert defs("_DownloadState") == []
    assert defs("_Facts") == []
    assert defs("_Probe") == []
    assert defs("_Probes") == []
def test_domain_names_exist():
    assert defs("InboxRunBody") == ["src/gateway/inbox_triage.py"]
    assert defs("EnterpriseKnowledgeSearchRequest") == ["src/gateway/knowledge_enterprise.py"]
    assert defs("VoiceTranslateRequest") == ["src/gateway/voice.py"]
    assert defs("_VoiceprintDownloadState") == ["src/voice/voiceprint.py"]
    assert defs("_WakeDownloadState") == ["src/voice/wake.py"]
    assert defs("_SkillDraftFacts") == ["src/gateway/skill_draft_review.py"]
    assert defs("_SkillStoreFacts") == ["src/gateway/skill_store.py"]
    assert defs("_HomeFoldFacts") == ["src/computer/terminal/detection/home_fold.py"]
    assert defs("_ContextBudgetProbe") == ["src/ai/context_budget.py"]
    assert defs("_DecisionProbe") == ["src/intelligence/decision.py"]
    assert defs("_EvaluatePlanProbe") == ["src/intelligence/evaluate_plan.py"]
    assert defs("_RecommendIntentProbe") == ["src/intelligence/recommend_intent.py"]
    assert defs("_EmailRuleProbes") == ["src/ai/email_rules.py"]
    assert defs("_SeoProbes") == ["src/ai/seo_check.py"]
