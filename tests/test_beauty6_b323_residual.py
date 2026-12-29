import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b323_miniexit_hidden_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b323' in s, rel
        assert 'jc-minifocus' in s, rel
        assert '#jcMiniExit{visibility:hidden' in s, rel
        assert 'body.jc-mini #jcMiniExit{visibility:visible' in s, rel
        assert 'body.mobile.jc-mini #jcMiniExit{visibility:hidden' in s, rel

def test_b323_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b323_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B323-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层']:
        assert k in doc, k
