from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_b151_search_hover_shortcut():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'beauty6-b151' in s, rel
        assert s.count('"aria-label":"全局搜索",title:"搜索（Ctrl/⌘ + K）","aria-keyshortcuts":"Control+K Meta+K"')==2, rel
        assert 'title:"搜索"' not in s, rel
def test_b151_modal_close_hover_escape():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count('className:"modal-close","aria-label":"关闭",title:"关闭（Esc）","aria-keyshortcuts":"Escape"')==3, rel
def test_b151_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        g=s.split('beauty6-b151')[1][:2000]
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b151_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B151-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 062 快捷键悬停提示' in chk
