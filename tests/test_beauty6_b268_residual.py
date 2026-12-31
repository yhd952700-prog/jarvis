from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b268 ratelimit*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b268_ratelimit_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-ratelimit' in seg, rel
        assert '.jc-ratelimit-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b268 ratelimit guard' in s, rel
        js=s.split('beauty6-b268 ratelimit guard')[1][:5600]
        assert "jc-ratelimit" in js and '限流管家' in js, rel
        assert 'jc-ratelimit-log' in js and '上次' in js, rel
        assert "querySelector('.jc-fairqueue')" in js, rel
        assert "'jc-ratelimit'" in s.split('beauty6-b182 window-sync guard')[1][:21000], rel
def test_b268_existing_fairqueue_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-fairqueue' in s and '公平管家' in s and 'jc-dedupe' in s and '去重管家' in s, rel
def test_b268_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B268-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 095 限流自动排队重试' in chk
