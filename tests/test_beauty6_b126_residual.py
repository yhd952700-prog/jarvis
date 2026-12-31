from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b126' in s, rel
    return s.split('beauty6-b126')[1][:7000]
def test_b126_roster_gaps_even():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'justify-content:space-evenly' in g, rel
        assert 'line-height:calc(var(--lh-flat)*2.9);padding:var(--sp-8) var(--sp-6)' in g, rel  # ci55 tokenized
        assert '!important' not in g, rel
def test_b126_settings_note_card_and_mobile_usage_pad():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav::after{background:var(--surface-chip);border:var(--spx-1) solid var(--line);border-radius:var(--rd-12)' in g, rel
        assert '.set-wrap{padding-inline:var(--sp-4)}' in g, rel
def test_b126_org_guide_card_and_step_wait_readable():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.org-empty-guide{background:var(--panel);border:var(--spx-1) solid var(--line);border-radius:var(--rd-16);padding:var(--sp-8)' in g, rel
        assert '.empty-step-wait{opacity:var(--op-soft);border-style:solid' in g, rel  # ci55 tokenized
def test_b126_light_brown_dedup():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-steps .empty-step-link b,.empty-steps .empty-step-wait b{background:var(--surface-selected);color:var(--ink)}' in g, rel
def test_b126_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B126-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 016 轻过渡动效' in chk
