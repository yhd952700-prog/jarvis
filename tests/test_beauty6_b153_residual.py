from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULE='/*beauty6-b153 zoom-safe*/img,video,canvas{max-width:100%}.modal,dialog{max-width:calc(100vw - 24px)}'
def test_b153_zoom_safe_rule():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(RULE)==1, rel
def test_b153_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        g=s.split('beauty6-b153')[1][:160]
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b153_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B153-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 032 125-150%缩放不崩' in chk
