from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b181 defaults*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b181_defaults_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-def-tag' in seg, rel
        assert 'aria-pressed="true"' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'beauty6-b181 defaults guard' in s, rel
        js=s.split('beauty6-b181 defaults guard')[1][:4200]
        assert 'jc-def-tag' in js and '默认' in js, rel
        for sel in ['jc-density','jc-fontscale','jc-accent','jc-focusmode','jc-sound','jc-onehand','jc-season','jc-miniwin','jc-multiscreen','jc-gesture']:
            assert sel in js, (rel,sel)
        assert 'comfortable' in js and 'amber' in js and '100' in js, rel
        assert "data-default" in js, rel
def test_b181_default_copy_matches_fallbacks():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # actual fallbacks the labels claim: density comfortable, accent amber, toggles off
        assert "==='compact'?'compact':'comfortable'" in s, rel
        assert "V.indexOf(v)>=0?v:'amber'" in s, rel
        assert s.count("==='on'?'on':'off'")>=7, rel
def test_b181_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B181-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 071 默认值跟文案不打架' in chk
