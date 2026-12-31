from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b113' in s, rel
    return s.split('beauty6-b113')[1][:6000]
def test_b113_apps_fold_preview():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-sec-fold{background:var(--panel)' in g, rel
        assert '.jc-sec-preview{margin-left:auto' in g, rel
        assert '!important' not in g, rel
    tsx=(ROOT/'frontend/src/workbench/apps-island.tsx').read_text(encoding='utf-8')
    assert 'jc-sec-preview' in tsx
    asset=(ROOT/'ui2-clean/assets/secondary-islands.js').read_text(encoding='utf-8')
    assert 'jc-sec-preview' in asset
def test_b113_skills_rename():
    tsx=(ROOT/'frontend/src/workbench/skills-island.tsx').read_text(encoding='utf-8')
    assert '}>分类统计</button>' in tsx
    asset=(ROOT/'ui2-clean/assets/secondary-islands.js').read_text(encoding='utf-8')
    assert 'children: "分类统计"' in asset
    endict=(ROOT/'ui2-clean/assets/en-dict.js').read_text(encoding='utf-8')
    assert '分类统计: "Category stats"' in endict
def test_b113_blanks_mobile():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-nav::after' in g, rel
        assert '#phWorkWrap .empty-state{justify-content:space-evenly' in g, rel
        assert '#phOrgWrap .org-empty-guide{justify-content:space-evenly' in g, rel
        assert '[data-set-card="notify-input"]{margin-top:var(--sp-8)}' in g, rel
def test_b113_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b113_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B113-20261227.md').read_text(encoding='utf-8')
    for k in ['折叠空','双入口','快捷键露头','局部空白','回滚','五看']:
        assert k in doc
