from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b150' in s, rel
    return s.split('beauty6-b150')[1][:3000]
def test_b150_titlebar_theme_color():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert '<meta name="theme-color" content="#f4f6f8">' in s, rel
        g=seg(rel)
        assert '#0f141b' in g and '#f4f6f8' in g, rel
        assert 'MutationObserver' not in g, rel
    for rel in ['ui2-clean/assets/host-settings.js','ui2-workbench/assets/host-settings.js']:
        h=(ROOT/rel).read_text(encoding='utf-8')
        assert 'beauty6-b150' in h and '#0f141b' in h and '#f4f6f8' in h, rel
        assert '--paper:#f4f6f8' in s and '--paper:#0f141b' in s, rel
def test_b150_manifest_not_beige():
    for rel in ['ui2-clean/manifest.webmanifest','ui2-workbench/manifest.webmanifest']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert '#f4efe4' not in s, rel
        assert '"background_color": "#f4f6f8"' in s, rel
        assert '"theme_color": "#f4f6f8"' in s, rel
def test_b150_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b150_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B150-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 048 标题栏同色' in chk
