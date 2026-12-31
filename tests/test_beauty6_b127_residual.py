from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b127' in s, rel
    return s.split('beauty6-b127')[1][:7000]
def test_b127_mascot_soft_square_and_steps_contrast():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'border-radius:var(--sp-8);outline:var(--spx-1) solid var(--line)' in g, rel
        assert 'roster-empty-note.roster-empty-note.roster-empty-note::after{color:var(--ink2)}' in g, rel
        assert '!important' not in g, rel
def test_b127_welcome_card_tighter():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-create{min-height:calc(var(--sp-10)*15);gap:var(--sp-6)}' in g, rel
def test_b127_org_not_black_void():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#orgWrap{background-image:radial-gradient(var(--line) var(--spx-1),transparent var(--spx-1));background-size:var(--sp-6) var(--sp-6);border-radius:var(--rd-16)}' in g, rel
def test_b127_experiment_orphan_and_mobile_gap():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#experimentsWrap .cards>*:last-child{grid-column:span 2}' in g, rel
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{gap:var(--sp-3)}' in g, rel
def test_b127_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B127-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 047 光标手型、抓手、禁止' in chk
    s=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert 'cursor:pointer' in s and 'cursor:grab' in s and 'cursor:not-allowed' in s
