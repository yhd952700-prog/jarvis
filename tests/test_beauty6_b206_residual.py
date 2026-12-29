from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b206 inquiry*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b206_inquiry_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-inquiry' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b206 inquiry guard' in s, rel
        js=s.split('beauty6-b206 inquiry guard')[1][:5200]
        assert "jc-inquiry" in js and '询盘报价' in js, rel
        assert 'jc-inquiry-log' in js and '上次' in js, rel
        assert "'jc-inquiry'" in s.split('beauty6-b182 window-sync guard')[1][:3800], rel
def test_b206_existing_commentguard_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-commentguard' in s and '评论私信' in s, rel
def test_b206_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B205-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 150 询盘整理匹配起草报价待确认' in chk
