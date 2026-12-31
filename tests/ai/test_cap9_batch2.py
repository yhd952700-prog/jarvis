"""九能力下一批：客服草稿/同传/健康/合同审查（负测在内）。"""
import pytest

from src.ai import contract_review as cr
from src.ai import health_summary as hs
from src.ai import simultaneous as si
from src.ai import support_draft as sd


def test_support_draft_approval_gate(tmp_path):
    p = tmp_path / "d.json"
    d = sd.create_draft(space_id="s1", channel="whatsapp",
                        customer="A", message="价格多少？", path=p)
    assert d["status"] == "pending_approval" and d["tier"] == "template"
    sent = []
    with pytest.raises(sd.SupportDraftError):
        sd.send_draft(d["id"], space_id="s1",
                      sender=lambda *a: sent.append(a), path=p)
    assert sd.list_drafts(space_id="s2", path=p) == []
    with pytest.raises(sd.SupportDraftError):
        sd.approve_draft(d["id"], space_id="s2", path=p)
    sd.approve_draft(d["id"], space_id="s1",
                     edited_text="您好，报价如下。", path=p)
    out = sd.send_draft(d["id"], space_id="s1",
                        sender=lambda *a: sent.append(a), path=p)
    assert out["status"] == "sent" and sent[0][2] == "您好，报价如下。"


def test_simultaneous_partial_never_spoken():
    spoken = []
    interp = si.SentenceInterpreter(
        target_language="en",
        translate=lambda t, lang: type("R", (), {
            "text": "Hello", "tier": "model-gateway"})(),
        speak=spoken.append)
    assert interp.feed_partial("你好世")["committed"] is False
    assert spoken == [] and interp.dual_subtitles() == []
    e = interp.commit_sentence(text="你好世界。", start=0.0, end=1.2)
    assert e["spoken"] is True and spoken == ["Hello"]
    assert interp.stats()["sentences"] == 1
    with pytest.raises(si.SimultaneousError):
        si.SentenceInterpreter(target_language="en", translate=None)


def test_health_import_summary_isolation(tmp_path):
    p = tmp_path / "h.json"
    r = hs.import_csv(
        space_id="s1", path=p,
        csv_text=("metric,value,recorded_at\n"
                  "step_count,8000,2026-12-20\n"
                  "step_count,8000,2026-12-20\n"
                  "bogus,1,2026-12-20\n"
                  "heart_rate,72,2026-12-20\n"))
    assert r == {"added": 2, "duplicates": 1, "rejected": 1,
                 "source": "csv-import"}
    s = hs.daily_summary(space_id="s1", metric="step_count", path=p)
    assert s["days"][0]["total"] == 8000
    assert hs.daily_summary(space_id="s2", metric="step_count",
                            path=p)["days"] == []
    bundle = hs.export_fhir(space_id="s1", path=p)
    assert len(bundle["entry"]) == 2
    assert hs.delete_all(space_id="s1", path=p) == 2
    assert hs.export_fhir(space_id="s1", path=p)["entry"] == []


def test_contract_review_evidence_and_missing():
    text = ("This Agreement is governed by governing law of Hong Kong. "
            "Party B accepts unlimited liability and a non-compete "
            "obligation. 违约金为合同额百分之十。保密义务长期有效。")
    r = cr.review_contract(text=text, title="demo")
    cats = {f["category"] for f in r["findings"]}
    assert {"Governing Law", "Uncapped Liability", "Non-Compete",
            "Liquidated Damages", "Confidentiality"} <= cats
    assert r["high_risk_count"] >= 2
    assert all(f["evidence"]["excerpt"] for f in r["findings"])
    assert "Arbitration" in r["not_found_categories"]
    with pytest.raises(cr.ContractError):
        cr.review_contract(text="太短")
