from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b115' in s, rel
    return s.split('beauty6-b115')[1][:6000]
def test_b115_desc_and_orphan():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-apps-desc{min-height:0}' in g, rel
        assert '.jc-builtin-descrow p{text-wrap:balance}' in g, rel
        assert '.jc-builtin-cat{display:inline-flex' in g, rel
        assert '!important' not in g, rel
def test_b115_mobile_rows():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'margin-top:calc(var(--sp-8) - var(--sp-3))' in g, rel
        assert '.jc-filter-lab.jc-filter-lab{position:sticky;left:0' in g, rel
        assert 'background:var(--raised);scroll-snap-align:start' in g, rel
        assert '.set-line:last-child{margin-top:var(--sp-2)}' in g, rel
        assert '#phChannelsWrap .app-card button{margin-top:var(--sp-2);margin-left:0;width:100%' in g, rel
def test_b115_scroll_hint_and_empty():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.work-tabs,.set-wrap .set-nav{scroll-snap-type:x proximity' in g, rel
        assert 'mask-image:linear-gradient(90deg,black 86%,transparent)' in g, rel
        assert 'min-height:calc(var(--sp-10)*8)' in g, rel
        assert 'min-height:calc(var(--sp-10)*14)' in g, rel
def test_b115_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b115_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B115-20261227.md').read_text(encoding='utf-8')
    for k in ['回车发送','分类标签','横滑提示','孤字','渠道卡','推荐卡','桌面空态','五看']:
        assert k in doc
