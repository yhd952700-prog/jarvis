from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b240 plugin*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b240_plugin_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-plugin' in seg, rel
        assert '.jc-plugin-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b240 plugin guard' in s, rel
        js=s.split('beauty6-b240 plugin guard')[1][:5600]
        assert "jc-plugin" in js and '插件管家' in js, rel
        assert 'jc-plugin-log' in js and '上次' in js, rel
        assert "querySelector('.jc-habit')" in js, rel
        assert "'jc-plugin'" in s.split('beauty6-b182 window-sync guard')[1][:11200], rel
def test_b240_existing_habit_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-habit' in s and '习惯管家' in s, rel
def test_b240_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B240-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 184 插件扩展加能力不重做' in chk
