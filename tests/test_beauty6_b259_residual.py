from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b259 sortkeep*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b259_sortkeep_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-sortkeep' in seg, rel
        assert '.jc-sortkeep-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b259 sortkeep guard' in s, rel
        js=s.split('beauty6-b259 sortkeep guard')[1][:5600]
        assert "jc-sortkeep" in js and '排序管家' in js, rel
        assert 'jc-sortkeep-log' in js and '上次' in js, rel
        assert "querySelector('.jc-searchfuzzy')" in js, rel
        assert "'jc-sortkeep'" in s.split('beauty6-b182 window-sync guard')[1][:19000], rel
def test_b259_existing_searchfuzzy_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-searchfuzzy' in s and '搜索管家' in s and 'jc-offline' in s and '离线管家' in s, rel
def test_b259_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B259-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 086 排序筛选记住' in chk
