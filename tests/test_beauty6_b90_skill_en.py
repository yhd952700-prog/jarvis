import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_catalog_en_fields():
    s=(ROOT/'frontend/src/workbench/skill-catalog.ts').read_text(encoding='utf-8')
    data=json.loads(s[s.find('= [')+2:s.rfind(']')+1])
    assert len(data)>=660  # 602 + poteto pstack 58 (2026-12-30)
    for d in data:
        assert d[0] and d[2] and d[3] and d[4], d
def test_source_en_switch():
    s=(ROOT/'frontend/src/workbench/skills-island.tsx').read_text(encoding='utf-8')
    assert 'beauty6-b90' in s
    assert 'skillEnName' in s and 'skillEnDesc' in s
    assert 'jarvis-lang' in s
def test_built_assets_en_switch():
    for rel in ['ui2-clean/assets/secondary-islands.js','ui2-workbench/assets/secondary-islands.js']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # New minifier strips comments: beauty6-b90 marker no longer
        # in bundle; en-switch semantics = jarvis-lang + acronym map.
        assert 'jarvis-lang' in s and 'aws: "AWS"' in s, rel
        r=subprocess.run(['node','--check',str(ROOT/rel)],capture_output=True,text=True)
        assert r.returncode==0, r.stderr
def test_b90_block_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'beauty6-b90' in s, rel
        seg=s.split('beauty6-b90')[1][:600]
        assert '.jc-skill-card' in seg and 'overflow-wrap' in seg
def test_b90_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B90-20261227.md').read_text(encoding='utf-8')
    for k in ['技能','602','英文','五看']:
        assert k in doc
def test_b90_checker_fixes():
    src=(ROOT/'frontend/src/workbench/skills-island.tsx').read_text(encoding='utf-8')
    for k in ['aws: "AWS"','github: "GitHub"','data-no-i18n','[,;:.]']:
        assert k in src,k
    for rel in ['ui2-clean/assets/secondary-islands.js','ui2-workbench/assets/secondary-islands.js']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # Minifier format: space after colon, !0 for true.
        assert 'aws: "AWS"' in s and '"data-no-i18n": !0' in s,rel
    import hashlib
    a=(ROOT/'ui2-clean/assets/secondary-islands.js').read_bytes()
    b=(ROOT/'ui2-workbench/assets/secondary-islands.js').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
