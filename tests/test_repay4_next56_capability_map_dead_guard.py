from pathlib import Path
DEAD=["src/automation/backends/","src/automation/backends/fake.py","src/ai/agent_factory.py","src/ai/memory/semantic_network.py","src/ai/planner/llm_planner.py","src/feedback/feedback_api.py","src/knowledge/rag_pipeline.py"]
def _doc():
    for p in [Path("docs/capability-map.md"),Path(__file__).parent/"capability-map.md"]:
        if p.exists(): return p.read_text(encoding="utf-8")
    raise AssertionError("capability-map not found")
def test_dead_paths_tombstoned():
    bad=[l for l in _doc().splitlines() if any(d in l for d in DEAD) and "tombstone" not in l and "已真删" not in l]
    assert not bad, bad
def test_live_authorities_named():
    t=_doc(); assert "src/kernels/memory/store.py" in t and "src/automation/gate.py" in t
def test_no_fake_live_claim_for_feedback():
    lines=[l for l in _doc().splitlines() if "feedback_api" in l]
    assert lines and all("已真删" in l or "tombstone" in l for l in lines)
