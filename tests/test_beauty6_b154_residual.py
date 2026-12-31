from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULE='/*beauty6-b154 colorblind-shape*/#toast[data-kind="ok"]::before{content:"\\2713 "}#toast[data-kind="warn"]::before{content:"\\26A0 "}#toast[data-kind="err"]::before{content:"\\2715 "}#toast[data-kind="info"]::before{content:"\\2139 "}'
def test_b154_toast_shape_not_color_only():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(RULE)==1, rel
def test_b154_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        g=s.split('beauty6-b154')[1][:260]
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b154_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B154-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 065 色盲模式形状文字' in chk
