import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b356_mobile_head_space_selector_fits_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b356' in s, rel
        assert 'jc-phheadfit' in s, rel
        assert '@media(max-width:359px){.ph-head{gap:var(--sp-1);padding-left:12px;padding-right:12px}' in s, rel
        assert '.ph-head .space-sel{padding-inline:6px}' in s, rel

def test_b356_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b356_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B356-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层', '欠账', '满分', '吊死', '开源', 'localStorage', '闭环日期']:
        assert k in doc, k
