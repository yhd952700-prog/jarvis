from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b168 draft-autosave*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b168_draft_autosave_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        # 自动保存标记:有草稿时输入框角上小字,不占版面
        assert '.composer[data-jc-draft="1"]::after{content:"草稿已自动保存"' in seg, rel
        assert 'position:absolute' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        # 草稿自动存/刷新恢复/发送清除,双端输入框同稿
        assert 'beauty6-b168 draft guard' in s, rel
        js=s.split('beauty6-b168 draft guard')[1][:1400]
        assert 'jarvis-composer-draft' in js, rel
        assert 'localStorage.setItem' in js and 'localStorage.getItem' in js and 'localStorage.removeItem' in js, rel
        assert "'input'" in js and "'phInput'" in js, rel
        assert 'sendDeskBtn' in js and 'sendPhBtn' in js, rel
        assert "addEventListener('input'" in js, rel
def test_b168_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.mobile' not in seg and 'min-height:' not in seg, rel
def test_b168_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B168-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 074 刷新不丢草稿自动存' in chk
