from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b186 daily-report*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b186_daily_report_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-report' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b186 daily-report guard' in s, rel
        js=s.split('beauty6-b186 daily-report guard')[1][:5200]
        assert "jc-report" in js and '日报周报' in js, rel
        # daily window 18-23, weekly Monday morning, summarizes held + draft, dismiss per period
        assert '18' in js and '23' in js, rel
        assert '日报' in js and '周报' in js and 'jc-quiet-held' in js, rel
        assert '草稿' in js and 'jarvis-composer-draft' in js, rel
        assert 'jc-report-dismissed' in js, rel
        # two-window sync covers the new setting too
        assert "'jc-report'" in s.split('beauty6-b182 window-sync guard')[1][:1800], rel
def test_b186_existing_morning_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-morning' in s and '晨报汇总' in s, rel
def test_b186_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B186-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 130 日报周报员工自动写' in chk
