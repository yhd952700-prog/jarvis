from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b295 conflict*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('/*beauty6-')[0]
def test_b295_conflict_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-conflict' in seg, rel
        assert '.jc-conflict-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b295 conflict guard' in s, rel
        js=s.split('beauty6-b295 conflict guard')[1][:6000]
        assert "jc-conflict" in js and '冲突管家' in js, rel
        assert 'jc-conflict-log' in js and '上次' in js, rel
        assert "querySelector('.jc-resume')" in js, rel
        assert "'jc-conflict'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b295_existing_resume_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-resume' in s and '续填管家' in s and 'jc-dblclick' in s and '连点管家' in s, rel
def test_b295_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B295-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186','七帽','自嘲清单','承诺登记','随机盲抽','管家计数不算功能完成']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 124 同时改文件冲突提醒不覆盖' in chk
    assert '- [ ] 029' in chk
