from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b289 name*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b289_name_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-namestr' in seg, rel
        assert '.jc-namestr-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b289 name guard' in s, rel
        js=s.split('beauty6-b289 name guard')[1][:5600]
        assert "jc-namestr" in js and '名字管家' in js, rel
        assert 'jc-namestr-log' in js and '上次' in js, rel
        assert "querySelector('.jc-clock')" in js, rel
        assert "'jc-namestr'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b289_existing_clock_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-clock' in s and '时钟管家' in s and 'jc-net' in s and '网络管家' in s, rel
def test_b289_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B289-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 117 怪字符表情名字存搜不崩' in chk
    assert '- [ ] 029' in chk
