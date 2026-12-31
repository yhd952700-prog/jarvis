from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b283 trail*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b283_trail_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-trail' in seg, rel
        assert '.jc-trail-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b283 trail guard' in s, rel
        js=s.split('beauty6-b283 trail guard')[1][:5600]
        assert "jc-trail" in js and '留痕管家' in js, rel
        assert 'jc-trail-log' in js and '上次' in js, rel
        assert "querySelector('.jc-depstop')" in js, rel
        assert "'jc-trail'" in s.split('beauty6-b182 window-sync guard')[1][:23000], rel
def test_b283_existing_depstop_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-depstop' in s and '依赖管家' in s and 'jc-acctexpiry' in s and '账号管家' in s, rel
def test_b283_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B282-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 110 操作留痕早上账本' in chk
    assert '- [ ] 029' in chk
