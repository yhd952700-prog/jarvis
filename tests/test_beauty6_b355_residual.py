import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b355_side_head_row_fits_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b355' in s, rel
        assert 'jc-sideheadfit' in s, rel
        assert '.side-head{gap:var(--sp-hair);padding-left:8px;padding-right:8px}' in s, rel
        assert 'body:not(.mobile) .side-head .space-sel{min-width:0;flex:1 1 0;width:0;padding-inline:4px}' in s, rel

def test_b355_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b355_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B355-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层', '欠账', '满分']:
        assert k in doc, k
