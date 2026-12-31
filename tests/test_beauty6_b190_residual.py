from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b190 meeting-minutes*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b190_meeting_minutes_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-meeting' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b190 meeting-minutes guard' in s, rel
        js=s.split('beauty6-b190 meeting-minutes guard')[1][:5200]
        assert "jc-meeting" in js and '会议纪要' in js, rel
        # mark shows recorded minutes + last date, click records one
        assert 'jc-meeting-log' in js and '纪要' in js and '上次' in js, rel
        # two-window sync covers the new setting too
        assert "'jc-meeting'" in s.split('beauty6-b182 window-sync guard')[1][:2000], rel
def test_b190_existing_follow_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-follow' in s and '客户跟进' in s, rel
def test_b190_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B190-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 134 会议纪要录音转文字提炼分派' in chk
