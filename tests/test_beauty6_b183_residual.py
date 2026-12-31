from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b183 quiet-hours*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b183_quiet_hours_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-quiet' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b183 quiet-hours guard' in s, rel
        js=s.split('beauty6-b183 quiet-hours guard')[1][:5200]
        assert "jc-quiet" in js and '半夜安静' in js, rel
        assert '23' in js and 'jc-quiet-held' in js, rel
        # urgent error toast and undo-action toast are never held
        assert "err" in js and 'button' in js, rel
        assert '攒' in js and '早上' in js, rel
        # two-window sync covers the new setting too
        assert "'jc-quiet'" in s.split('beauty6-b182 window-sync guard')[1][:1200], rel
def test_b183_existing_toast_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'function toast' in s and 'data-kind' in s, rel
def test_b183_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B183-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 127 半夜安静通知攒早上' in chk
