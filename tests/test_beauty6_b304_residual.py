from pathlib import Path
import hashlib
ROOT = Path(__file__).resolve().parents[1]

def test_b304_foldmgr_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b304' in s, rel
        assert 'jc-foldmgr' in s, rel
        # default collapsed, group toggles are real buttons with aria-expanded
        assert 'aria-expanded' in s, rel
        for k in ['界面与操作', '提醒与日程', '干活与协作', '安全与钱', '系统与兜底']:
            assert k in s, (rel, k)
        # both desktop and phone wraps folded
        assert 'settingsWrap' in s and 'phSettingsWrap' in s, rel

def test_b304_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b304_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B304-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家']:
        assert k in doc, k
