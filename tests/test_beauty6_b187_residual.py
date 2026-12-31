from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b187 task-review*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b187_task_review_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-review' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b187 task-review guard' in s, rel
        js=s.split('beauty6-b187 task-review guard')[1][:5200]
        assert "jc-review" in js and '任务复盘' in js, rel
        # mark summarizes held notices + draft + recorded reviews, click records one
        assert 'jc-quiet-held' in js and 'jarvis-composer-draft' in js, rel
        assert 'jc-review-log' in js and '复盘' in js, rel
        # two-window sync covers the new setting too
        assert "'jc-review'" in s.split('beauty6-b182 window-sync guard')[1][:1800], rel
def test_b187_existing_report_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-report' in s and '日报周报' in s, rel
def test_b187_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B187-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 131 任务复盘总结改进' in chk
