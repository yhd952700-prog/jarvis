from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b164 undo-countdown*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b164_undo_countdown_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # 撤销/动作提示既有8秒(>=186的5秒),本轮只补可见倒计时
        assert 'q.act?8000:bad?12000:2600' in s, rel
        seg=_seg(rel)
        # 只有带动作钮的提示有倒计时条,普通提示不加噪
        assert '#toast.on:has(>button)::after' in seg, rel
        assert 'animation:jc-undo-count 8s linear forwards' in seg, rel
        assert '@keyframes jc-undo-count{from{transform:scaleX(1)}to{transform:scaleX(0)}}' in seg, rel
        # 减少动效下不动画,条静止满格不假装计时
        assert '@media (prefers-reduced-motion:reduce){#toast.on:has(>button)::after{animation:none}}' in seg, rel
def test_b164_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 倒计时条绝对定位贴底,不占高不推版
        assert 'position:absolute;left:0;bottom:0' in seg, rel
        assert '#toast.inflow{position:relative;overflow:hidden;align-self:start}' in seg, rel
        assert seg.count('min-height:')==0, rel
def test_b164_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B164-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 059 撤销提示5秒' in chk
