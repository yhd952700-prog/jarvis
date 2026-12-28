from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b135' in s, rel
    return s.split('beauty6-b135')[1][:7000]
def test_b135_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-8)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b135_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-2));height:calc(var(--sp-10)*7 + var(--sp-2))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10)*2 + var(--sp-2));height:calc(var(--sp-10)*2 + var(--sp-2))}' in g, rel
def test_b135_progress_bar():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.bar-fill{transition:width .3s var(--ease-out)}' in g, rel
        assert 'progress{appearance:none' in g, rel
        assert 'progress::-webkit-progress-value{background:var(--amber)' in g, rel
        assert '@media(prefers-reduced-motion:reduce){.bar-fill{transition:none}}' in g, rel
def test_b135_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B135-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 022 进度条' in chk
