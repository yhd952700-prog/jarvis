from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b140' in s, rel
    return s.split('beauty6-b140')[1][:7000]
def test_b140_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-8) + var(--sp-2) + var(--sp-1) + var(--sp-1) + var(--sp-1)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b140_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2));height:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10)*2 + var(--sp-5) + var(--sp-1) + var(--sp-1));height:calc(var(--sp-10)*2 + var(--sp-5) + var(--sp-1) + var(--sp-1))}' in g, rel
def test_b140_input_focus_autogrow():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8'); g=seg(rel)
        assert 'input:focus,select:focus,textarea:focus{border-color:var(--focus-ring)}' in g, rel
        assert 'beauty6-b140 autogrow' in s, rel
        assert 't.scrollHeight' in s, rel
def test_b140_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B140-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 010 输入框聚焦亮边、自动长高' in chk
