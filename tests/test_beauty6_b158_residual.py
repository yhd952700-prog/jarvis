from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b158 search-shrug*/'
def test_b158_search_shrug_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(MARK)==1, rel
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        # 全局搜索空态(无role,区别于正在搜索role=status)摊手+引导
        assert '.jc-gs-empty:not([role])::before' in seg, rel
        assert '.jc-gs-empty:not([role])::after' in seg, rel
        assert '换个关键词' in seg, rel
        # 下拉搜索空态+员工搜索空态同语言
        assert '.jf-search-empty::before' in seg, rel
        assert '.roster-empty-note::after' in seg, rel
        assert '清空搜索' in seg, rel
def test_b158_source配套_and_no_height_growth():
    tsx=(ROOT/'frontend/src/workbench/command-palette-island.tsx').read_text(encoding='utf-8')
    assert 'jc-gs-shrug' in tsx and 'jc-gs-hint' in tsx
    assert '换个关键词，或搜员工名、设置名试试' in tsx
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        assert 'min-height' not in seg, rel
        assert '.jc-gs-shrug' in seg and '.jc-gs-hint' in seg, rel
def test_b158_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B158-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 054 搜索无结果摊手' in chk
