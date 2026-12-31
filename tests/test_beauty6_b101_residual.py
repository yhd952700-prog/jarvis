from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b101' in s, rel
    return s.split('beauty6-b101')[1][:3000]
def test_b101_mobile_foot_on_subpages():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # phFoot is a direct child of .phone, after the last ph-view section
        assert s.index('id="ph-models"') < s.index('id="phFoot"') < s.index('id="phMenu"'), rel
        g=seg(rel)
        assert '.phone>.ph-foot{flex:none}' in g, rel
def test_b101_org_3d_neutral_no_black_gap():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'background:var(--amber-strong);color:var(--on-accent)' not in s.split('jcLiving3DBtn')[1][:600], rel
        g=seg(rel)
        assert '#orgWrap,#phOrgWrap{min-height:0}' in g, rel
def test_b101_roster_welcome_work_tighter():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note{min-height:340px}' in g, rel
        assert 'min-height:min(420px'  # b102 home blank in g, rel
        assert '#workWrap .empty-state{flex:none;min-height:400px}' in g, rel
def test_b101_disabled_not_orange_hint_above():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.btn-p:disabled{background:var(--surface-chip);color:var(--ink3);opacity:1;border:1px solid var(--border-strong)}' in g, rel
        assert '.jc-connect-hint{order:1' in g, rel
def test_b101_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b101_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B101-20261227.md').read_text(encoding='utf-8')
    for k in ['底栏','3D','左栏','禁用','五看']:
        assert k in doc
