"""Beauty6 b13: skill catalog names parity + mobile page placeholders."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
# Public snapshot deliberately excludes the trade skill trio
# (see tests/test_trade_skills.py snapshot skip); catalog keeps them.
SNAPSHOT_EXCLUDED={"trade-social","trade-sourcing","trade-website"}
def test_b13_skill_catalog_names_parity():
    cat=(ROOT/"frontend/src/workbench/skill-catalog.ts").read_text(encoding="utf-8")
    data=json.loads(cat[cat.find('= [')+2:cat.rfind(']')+1])
    names=[d[0] for d in data]
    skills=sorted(p.parent.name for p in (ROOT/'skills').glob('*/SKILL.md'))
    if SNAPSHOT_EXCLUDED.isdisjoint(skills):
        # Snapshot shape: exact parity for present skills, and the
        # catalog extras are exactly the excluded trio, nothing else.
        assert [n for n in names if n not in SNAPSHOT_EXCLUDED]==skills
        assert SNAPSHOT_EXCLUDED <= set(names)
    else:
        assert names==skills
def test_b13_mobile_pages_present():
    for v in ("ph-chat","ph-work","ph-org","ph-models","ph-settings","ph-space","ph-vault","ph-detail","ph-apps","ph-skills","ph-tools","ph-channels"):
        assert f'id="{v}"' in HOST, v
