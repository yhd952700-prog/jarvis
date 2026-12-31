from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b160 bubble-three*/'
def test_b160_bubble_three_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(MARK)==1, rel
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        # 我方气泡:右下小角指方向
        assert '.msg.me .bub{border-bottom-right-radius:var(--rd-8)}' in seg, rel
        # 员工气泡:长行限宽可读
        assert '.msg:not(.me) .bub{max-width:72ch}' in seg, rel
        # 空间气泡:对方左下小角,我方右下小角
        assert '.sp-msg .bub{border-bottom-left-radius:var(--rd-8)}' in seg, rel
        assert '.sp-msg.me .bub{border-bottom-left-radius:var(--rd-12);border-bottom-right-radius:var(--rd-8)}' in seg, rel
def test_b160_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        assert 'min-height' not in seg and 'height:' not in seg, rel
def test_b160_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B160-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 037 气泡三式' in chk
