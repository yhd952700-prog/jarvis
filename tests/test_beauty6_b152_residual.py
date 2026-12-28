from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULE='/*beauty6-b152 invalid-red*/html body [aria-invalid="true"][aria-invalid="true"]{border-color:var(--red);box-shadow:0 0 0 3px color-mix(in srgb,var(--red) 18%,transparent)}[aria-invalid="true"]:focus-visible{outline:2px solid var(--red);outline-offset:1px}'
def test_b152_invalid_input_red_border():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(RULE)==1, rel
        # the two live invalid sources this styles: create-bot duty + task text
        assert s.count('"aria-invalid"')>=2, rel
        assert '.jf-field-err{color:var(--red)' in s, rel
def test_b152_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        g=s.split('beauty6-b152')[1][:260]
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b152_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B152-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 122 填错格式当场红字' in chk
