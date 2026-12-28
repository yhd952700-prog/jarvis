from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b166 error-soft*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b166_error_soft_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # 既有失败文案保留,本轮给它卡片+吉祥物轮廓+人话下一步+真重试
        assert '组件加载失败，请重新打开此页重试。' in s, rel
        seg=_seg(rel)
        assert '[data-secondary-load="failed"]{display:block;text-align:center;padding:var(--sp-5) var(--sp-4);border:1px dashed var(--border-strong);border-radius:var(--rd-16);background:var(--panel);color:var(--ink2);font-size:var(--fs-13);line-height:var(--lh-relaxed);cursor:pointer}' in seg, rel
        # 蛋形吉祥物轮廓(纯CSS,不冒充真图),居中在文案上方
        assert '[data-secondary-load="failed"]::before{content:"";display:block;width:34px;height:42px;margin:0 auto var(--sp-3);border:2px solid var(--amber);border-radius:50% 50% 50% 50%/58% 58% 42% 42%;background:var(--panel-glass)}' in seg, rel
        # 人话下一步:内容没丢+点卡重试
        assert '[data-secondary-load="failed"]::after{content:"别慌，你的内容没丢。点这张卡重新加载，再试一次。";display:block;margin-top:var(--sp-2);color:var(--ink3);font-size:var(--fs-12)}' in seg, rel
        assert 'var(--red)' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        # 真重试:点失败卡重新加载,委托监听不观察DOM
        assert 'beauty6-b166 error retry' in s, rel
        assert 'data-secondary-load="failed"]' in s.split('beauty6-b166 error retry')[1][:400], rel
        assert 'location.reload()' in s.split('beauty6-b166 error retry')[1][:400], rel
def test_b166_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 只作用于失败占位本身,不动三区/左栏/手机尺寸
        assert '#roster' not in seg and '.mobile' not in seg and 'min-height:' not in seg, rel
def test_b166_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B166-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 030 报错页吉祥物、人话、重试' in chk
