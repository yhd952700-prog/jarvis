from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b128' in s, rel
    return s.split('beauty6-b128')[1][:7000]
def test_b128_left_steps_contrast_and_dots_sparser():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'roster-empty-note.roster-empty-note.roster-empty-note::after{color:var(--ink)}' in g, rel
        assert 'background-size:var(--sp-8) var(--sp-8)' in g, rel
        assert '!important' not in g, rel
def test_b128_welcome_and_step_pills_tighter():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-create{min-height:calc(var(--sp-10)*13 + var(--sp-8));gap:var(--sp-5)}' in g, rel
        assert '.empty-steps li{min-height:calc(var(--sp-10) + var(--sp-6))}' in g, rel
def test_b128_org_framed_and_experiment_orphan_full():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#orgWrap{margin-inline:var(--sp-4);margin-bottom:var(--sp-4);border:var(--spx-1) solid var(--line)}' in g, rel
        assert '#experimentsWrap .cards>*:last-child{grid-column:1/-1}' in g, rel
def test_b128_mobile_tighter():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{gap:var(--sp-2)}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10) + var(--sp-6));height:calc(var(--sp-10) + var(--sp-6))}' in g, rel
def test_b128_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B128-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 027 列表行hover' in chk
    s=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert ':hover{background-color:var(--surface-hover)' in s
