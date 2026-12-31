from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b182 window-sync*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b182_window_sync_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '#jcSyncMark' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b182 window-sync guard' in s, rel
        js=s.split('beauty6-b182 window-sync guard')[1][:9000]  # ci55 sync keys grew past 5200
        assert "addEventListener('storage'" in js, rel
        for k in ['jc-density','jc-fontscale','jc-accent','jc-focusmode','jc-sound','jc-onehand','jc-season','jc-miniwin','jc-multiscreen','jc-gesture','jarvis-theme','jarvis-composer-draft']:
            assert k in js, (rel,k)
        # focused composer is never overwritten by the other window
        assert 'activeElement' in js, rel
        # sound sync must not chime in this window: aria only, no click for jc-sound
        assert 'jc-sound' in js and 'aria-pressed' in js, rel
        assert '已同步另一窗口' in js, rel
def test_b182_existing_employee_space_sync_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jcStorageSync' in s, rel
def test_b182_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B182-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 075 两窗口同步不互相覆盖' in chk
