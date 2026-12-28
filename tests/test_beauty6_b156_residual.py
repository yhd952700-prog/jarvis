from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b156 idle-bob scrim-fade*/'
def test_b156_idle_and_fade_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(MARK)==1, rel
        seg=s.split(MARK)[1].split('.jf-field-hint')[0]
        assert 'allow-discrete' in seg, rel
        assert '@starting-style' in seg, rel
        assert 'jc-idle-bob' in seg, rel
        assert 'prefers-reduced-motion' in seg, rel
        assert 'beauty6-b156 idle: 60s' in s, rel
        assert '60000' in s.split('beauty6-b156 idle: 60s')[1][:600], rel
def test_b156_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        assert 'min-height' not in seg, rel
        assert 'roster-empty-note' not in seg, rel
def test_b156_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B156-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 069 闲置小动画' in chk
