from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b161 chart-labels*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b161_chart_labels_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 图表游标与柱/条同琥珀色,不再灰色另一套
        assert '.usage-chart .u-cursor-x{border-right-color:var(--amber)}' in seg, rel
        assert '.usage-chart .u-cursor-y{border-bottom-color:var(--amber)}' in seg, rel
        # 条形标注:名截断不换行跳高,值右对齐等宽
        assert '.bar-row>:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink2)}' in seg, rel
        assert '.bar-row>:last-child{text-align:right;font-variant-numeric:tabular-nums}' in seg, rel
        # 读数行预留一行,悬停换读数不跳版
        assert '.usage-note{min-height:1.5em}' in seg, rel
        # 条轨边界清,浅色下看得见轨道
        assert '.bar-track{box-shadow:inset 0 0 0 1px var(--line)}' in seg, rel
def test_b161_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert 'min-height:1.5em' in seg, rel
        assert seg.replace('min-height:','').count('height:')==0, rel
def test_b161_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B161-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 042 图表同色' in chk
