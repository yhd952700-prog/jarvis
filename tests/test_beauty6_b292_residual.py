from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b292 timeout*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b292_timeout_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-timeout' in seg, rel
        assert '.jc-timeout-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b292 timeout guard' in s, rel
        js=s.split('beauty6-b292 timeout guard')[1][:5600]
        assert "jc-timeout" in js and '超时管家' in js, rel
        assert 'jc-timeout-log' in js and '上次' in js, rel
        assert "querySelector('.jc-gibberish')" in js, rel
        assert "'jc-timeout'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b292_existing_gibberish_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-gibberish' in s and '乱码管家' in s and 'jc-badfile' in s and '坏文件管家' in s, rel
def test_b292_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B292-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 120 工具超时跳过报告不拖死' in chk
    assert '- [ ] 029' in chk
