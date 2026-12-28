from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b163 one-palette*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b163_one_palette_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 原生勾选/单选/滑杆/进度统一品牌琥珀,不各走浏览器默认色
        assert 'input[type=checkbox],input[type=radio],input[type=range],progress{accent-color:var(--amber)}' in seg, rel
        # 输入光标同品牌色,不黑白各行
        assert 'input,textarea{caret-color:var(--amber)}' in seg, rel
        # 点过的链接不跳浏览器紫,同未访蓝一色号
        assert 'a:visited{color:var(--blue)}' in seg, rel
def test_b163_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert seg.count('height:')==0, rel
def test_b163_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B163-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 017 配色各一色号' in chk
