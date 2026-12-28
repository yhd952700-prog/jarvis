from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b145' in s, rel
    return s.split('beauty6-b145')[1][:7000]
def test_b145_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-8) + var(--sp-2) + var(--sp-1) + var(--sp-1) + var(--sp-1) + var(--sp-1) + var(--sp-1) + var(--sp-1) + var(--sp-1) + var(--sp-1)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b145_mobile_no_taller():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2));height:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2));transform:translateX(calc(var(--sp-6) * -1 - var(--sp-1) - var(--sp-1) / 2))}' in g, rel
def test_b145_typing_dots():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8'); g=seg(rel)
        assert '.jc-typing{' in g, rel
        assert '@keyframes jc-typing-bounce' in g, rel
        assert 'beauty6-b145 typing-dots' in s, rel
        assert '__jcTyping' in s, rel
def test_b145_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B145-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 038 正在输入三点' in chk
