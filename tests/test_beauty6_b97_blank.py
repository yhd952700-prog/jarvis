from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b97' in s, rel
    return s.split('beauty6-b97')[1][:4000]
def test_b97_panel_evenly():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note.roster-empty-note{display:flex;flex-direction:column;justify-content:space-evenly' in g, rel
        assert 'width:72px;height:72px' in g, rel
def test_b97_home_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-create{min-height:min(560px,calc(100dvh - 240px))' in g, rel
        assert 'justify-content:space-evenly' in g, rel
def test_b97_channel_card_auto():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#channelsWrap .cards,#phChannelsWrap .cards{align-items:start}' in g, rel
        assert '#channelsWrap .app-card,#phChannelsWrap .app-card{height:auto}' in g, rel
def test_b97_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b97_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B97-20261227.md').read_text(encoding='utf-8')
    for k in ['面板','首页','渠道','五看']:
        assert k in doc
