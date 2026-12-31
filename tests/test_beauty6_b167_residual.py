from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b167 press-guard*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b167_press_guard_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        # 忙碌态:按下立刻看得见在执行,期间点不中第二次
        assert 'button[data-jc-press="1"]{opacity:var(--op-dim);cursor:progress;pointer-events:none;transition:opacity .16s var(--ease-out)}' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'GrayText' in seg, rel
        # 防双击:捕获阶段委托,动作钮700ms内第二次点击吞掉
        assert 'beauty6-b167 double guard' in s, rel
        js=s.split('beauty6-b167 double guard')[1][:900]
        assert "addEventListener('click'" in js and ',true)' in js, rel
        assert 'data-jc-press' in js and 'aria-busy' in js, rel
        assert 'preventDefault' in js and 'stopPropagation' in js, rel
        assert '700' in js, rel
        for verb in ['保存','发送','提交','创建','确认','删除','批准','派活']:
            assert verb in js, (rel,verb)
        # 开关/页签不拦:只认动作钮文案,aria-pressed排除
        assert 'aria-pressed' in js, rel
def test_b167_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.mobile' not in seg and 'min-height:' not in seg, rel
def test_b167_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B167-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 072 点了有反应、双击不重复执行' in chk
