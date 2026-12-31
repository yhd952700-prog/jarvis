from pathlib import Path
import hashlib
ROOT = Path(__file__).resolve().parents[1]

def test_b301_org_symmetry_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b301' in s, rel
        assert 'jc-orgsym' in s, rel
        for k in ['.org-owner{width:min(250px,100%)',
                  '.org-empty-guide{flex:none;width:min(640px,100%)',
                  '.jc-adv-org{width:min(640px,100%)']:
            assert k in s, (rel, k)

def test_b301_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b301_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B301-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家']:
        assert k in doc, k
