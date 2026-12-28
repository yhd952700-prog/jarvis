from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b129' in s, rel
    return s.split('beauty6-b129')[1][:7000]
def test_b129_org_void_soft_center():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'radial-gradient(ellipse at 50% 42%,var(--surface-hover) 0,transparent 62%)' in g, rel
        assert 'background-size:100% 100%,var(--sp-8) var(--sp-8)' in g, rel
        assert '!important' not in g, rel
def test_b129_left_steps_fill_and_welcome_narrower():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{line-height:calc(var(--lh-flat)*3.1);padding:var(--sp-10) var(--sp-6)}' in g, rel
        assert '.empty-create{max-width:calc(var(--sp-10)*22);margin-inline:auto}' in g, rel
        assert '.empty-steps li{font-size:calc(var(--fs-15) + var(--spx-1))}' in g, rel
def test_b129_mobile_centered_softer_mascot():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{gap:var(--sp-3)}' in g, rel
        assert 'border-radius:calc(var(--sp-10) + var(--sp-6))' in g, rel
def test_b129_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B129-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 008 骨架屏加载' in chk
    s=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert '.jc-skeleton-bar{' in s and 'jcSkeletonPulse' in s
