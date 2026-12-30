import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b347_settings_controls_height_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b347' in s, rel
        assert 'jc-setctlfit' in s, rel
        assert "#settingsWrap [class*='-seg'] button{min-height:var(--ctl)}" in s, rel
        assert '#settingsWrap .jc-acc-seg button{width:var(--ctl);height:var(--ctl);min-width:var(--ctl);box-sizing:border-box;padding:var(--sp-2);background-clip:content-box}' in s, rel
        assert '#settingsWrap .jc-fontscale input[type=range]{height:var(--ctl)}' in s, rel

def test_b347_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b347_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B347-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家', '真接通', '判定层', '欠账', '满分']:
        assert k in doc, k
