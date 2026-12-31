from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b138' in s, rel
    return s.split('beauty6-b138')[1][:7000]
def test_b138_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-8) + var(--sp-2) + var(--sp-1)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b138_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-8));height:calc(var(--sp-10)*7 + var(--sp-8))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10)*2 + var(--sp-5));height:calc(var(--sp-10)*2 + var(--sp-5))}' in g, rel
def test_b138_switch_smooth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-switch span{transition:left var(--dur-fast) var(--ease-out),width var(--dur-fast) var(--ease-out)}' in g, rel
        assert '.jc-switch:active span{width:24px}' in g, rel
        assert '.jc-switch.on:active span{left:19px}' in g, rel
        assert '@media(prefers-reduced-motion:reduce){.jc-switch span{transition:none}}' in g, rel
def test_b138_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B138-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 020 开关顺滑' in chk
