from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/* beauty6-b155 trunc-title: truncated names show full text on hover/focus */'
def test_b155_trunc_title_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(MARK)==1, rel
        seg=s.split(MARK)[1][:900]
        assert 'scrollWidth>el.clientWidth+1' in seg, rel
        assert 'textOverflow' in seg, rel
        assert 'setAttribute("title"' in seg, rel
        assert '"mouseover"' in seg and '"focusin"' in seg, rel
def test_b155_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=s.split(MARK)[1][:900]
        assert 'min-height' not in seg, rel
        assert 'roster-empty-brand' not in seg, rel
def test_b155_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B155-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 116 超长名字截断悬停看全' in chk
