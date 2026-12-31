from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b100' in s, rel
    return s.split('beauty6-b100')[1][:4000]
def test_b100_pseudo_labels_to_dom():
    isl=(ROOT/'frontend/src/workbench/islands.tsx').read_text(encoding='utf-8')
    assert 'roster-empty-welcome' in isl and '欢迎来到贾维斯' in isl
    mob=(ROOT/'frontend/src/workbench/mobile-island.tsx').read_text(encoding='utf-8')
    assert mob.count('foot-lb')>=3 and '>通知<' in mob and '>应用<' in mob
    notif=(ROOT/'frontend/src/workbench/notify-island.tsx').read_text(encoding='utf-8')
    assert 'foot-lb' in notif and '>通知<' in notif
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .roster-empty-note::before{content:none}' in g, rel
        assert '.ph-foot .jc-bell::after' in g and 'content:none' in g, rel
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'roster-empty-welcome' in s, rel
    sec=(ROOT/'ui2-clean/assets/secondary-islands.js').read_text(encoding='utf-8')
    assert 'jc-connect-hint' in sec
def test_b100_uniform_roster_home_org():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'width:72px;height:72px' in g, rel
        assert '.roster-empty-note b' in g and 'display:none' in g, rel
        assert 'min-height:min(440px' in g, rel
        assert '.org-empty-guide{flex:none;min-height:320px}' in g, rel
        assert '#jcLiving3DBtn{width:100%' in g, rel
def test_b100_connect_hint():
    src=(ROOT/'frontend/src/workbench/connect-island.tsx').read_text(encoding='utf-8')
    assert 'jc-connect-hint' in src and '先选供应商' in src
    en=(ROOT/'frontend/src/workbench/locales/en.json').read_text(encoding='utf-8')
    assert '先选供应商，再粘贴 Key，按钮就能点了。' in en
def test_b100_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b100_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B100-20261227.md').read_text(encoding='utf-8')
    for k in ['伪元素','左栏','组织','连接','五看']:
        assert k in doc
