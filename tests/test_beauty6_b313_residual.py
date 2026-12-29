import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b313_mobile_badge_text_inset_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b313' in s, rel
        assert 'jc-badgepad' in s, rel
        assert 'body.mobile .ph-head #jcModeBadgeM{padding-left:var(--sp-1,4px)!important;padding-right:var(--sp-1,4px)!important}' in s, rel

def test_b313_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b313_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B313-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层']:
        assert k in doc, k
