from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b162 mobile-nav*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b162_mobile_nav_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 底栏三钮等分放大点区,不再44宽中间死区
        assert 'body.mobile .ph-foot>button{flex:1 1 0;min-width:44px;min-height:52px;border-radius:var(--rd-12)}' in seg, rel
        # 按下同语言反馈,和顶栏钮一致
        assert 'body.mobile .ph-foot>button:active{background:var(--surface-hover)}' in seg, rel
        # 底栏标签同字号同色,不各说各话
        assert 'body.mobile .ph-foot>button::after{font-size:var(--fs-11);color:var(--ink2)}' in seg, rel
def test_b162_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert seg.replace('min-height:','').count('height:')==0, rel
def test_b162_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B162-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 015 手机按钮放大' in chk
