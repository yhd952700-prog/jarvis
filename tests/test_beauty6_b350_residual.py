import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b350_gs_clear_in_input_row_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b350' in s, rel
        assert 'jc-gsclearfit' in s, rel
        assert '.jc-gs-box .jc-search-clear{top:calc(var(--sp-4) + var(--ctl)/2);right:calc(10px + var(--ctl) + var(--sp-2));width:var(--ctl);height:var(--ctl)}' in s, rel
        assert '.jc-gs-box input{padding-right:calc(var(--ctl)*2 + var(--sp-5))}' in s, rel

def test_b350_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b350_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B350-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层', '欠账', '满分']:
        assert k in doc, k
