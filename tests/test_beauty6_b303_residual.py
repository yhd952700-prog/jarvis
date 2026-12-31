from pathlib import Path
import hashlib
ROOT = Path(__file__).resolve().parents[1]

def test_b303_mobile_route_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b303' in s, rel
        # mobile entries must route via phShow, not desktop #nav click
        assert "document.body.classList.contains('mobile')" in s, rel
        assert 'phShow' in s, rel
        for k in ['组织架构', '连接模型']:
            assert k in s, (rel, k)

def test_b303_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b303_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B303-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家']:
        assert k in doc, k
