from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b247 modelcheck*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b247_modelcheck_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-modelcheck' in seg, rel
        assert '.jc-modelcheck-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b247 modelcheck guard' in s, rel
        js=s.split('beauty6-b247 modelcheck guard')[1][:5600]
        assert "jc-modelcheck" in js and '连接管家' in js, rel
        assert 'jc-modelcheck-log' in js and '上次' in js, rel
        assert "querySelector('.jc-install')" in js, rel
        assert "'jc-modelcheck'" in s.split('beauty6-b182 window-sync guard')[1][:12000], rel
def test_b247_existing_install_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-install' in s and '安装管家' in s and 'jc-update' in s and '更新管家' in s, rel
def test_b247_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B247-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 053 连接模型直观打勾' in chk
