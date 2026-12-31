from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b114' in s, rel
    return s.split('beauty6-b114')[1][:6000]
def test_b114_back_and_desc():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-crumb-back.jc-crumb-back{min-height:var(--ctl)}' in g, rel
        assert '-webkit-line-clamp:2' in g, rel
        assert '!important' not in g, rel
def test_b114_mobile_preview_capsule():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-sec-fold{flex-wrap:wrap' in g, rel
        assert '.jc-sec-preview{order:3;flex:1 1 100%' in g, rel
        assert 'scroll-snap-type:x proximity' in g, rel
def test_b114_skills_order_calendar_push():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '>.jc-draft-box{order:-3}' in g, rel
        assert '.jc-cal .jc-inline-acts input{max-width:none}' in g, rel
        assert '.jc-push-line.jc-push-line{display:flex;flex-wrap:wrap}' in g, rel
        assert 'margin-top:calc(var(--sp-8) + var(--sp-4))' in g, rel
    tsx=(ROOT/'frontend/src/workbench/cards-island.tsx').read_text(encoding='utf-8')
    assert 'jc-push-line' in tsx
    asset=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert 'jc-push-line' in asset
def test_b114_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b114_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B114-20261227.md').read_text(encoding='utf-8')
    for k in ['预览截断','快捷键余量','返回钮','胶囊','技能顺序','地点框','推送行','五看']:
        assert k in doc
