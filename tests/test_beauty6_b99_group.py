from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b99' in s, rel
    return s.split('beauty6-b99')[1][:3000]
def test_b99_roster_grouped():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'justify-content:center;gap:var(--sp-3)' in g, rel
        assert '.roster-empty-note::before' in g and 'content:none' in g, rel
def test_b99_dom_note_not_pseudo():
    src=(ROOT/'frontend/src/workbench/islands.tsx').read_text(encoding='utf-8')
    assert 'roster-empty-listnote' in src and '员工名单将显示在这里' in src
    task=(ROOT/'frontend/src/workbench/task-island.tsx').read_text(encoding='utf-8')
    assert 'empty-state-note' in task and '创建后，这里显示任务、审批与成果' in task
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'roster-empty-listnote' in s and 'empty-state-note' in s, rel
def test_b99_cards_grouped():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state{justify-content:center' in g, rel
        assert '.empty-create{justify-content:center' in g, rel
        assert '.org-empty-guide{justify-content:center}' in g, rel
def test_b99_mobile_chain_work():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'grid-template-columns:1fr auto 1fr auto 1fr' in g, rel
        assert '#phWorkWrap .empty-state{min-height:calc(100dvh - 300px)' in g, rel
def test_b99_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b99_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B99-20261227.md').read_text(encoding='utf-8')
    for k in ['成组','伪元素','组织链','工作','五看']:
        assert k in doc
