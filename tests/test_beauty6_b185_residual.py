from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b185 morning-brief*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b185_morning_brief_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-morning' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b185 morning-brief guard' in s, rel
        js=s.split('beauty6-b185 morning-brief guard')[1][:5200]
        assert "jc-morning" in js and '晨报汇总' in js, rel
        # morning window 7-11, summarizes last night held + draft, dismiss per day
        assert '7' in js and '11' in js, rel
        assert '昨夜' in js and 'jc-quiet-held' in js, rel
        assert '草稿' in js and 'jarvis-composer-draft' in js, rel
        assert 'jc-morning-dismissed' in js, rel
        # two-window sync covers the new setting too
        assert "'jc-morning'" in s.split('beauty6-b182 window-sync guard')[1][:1600], rel
def test_b185_existing_birthday_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-birthday' in s and '生日提醒' in s, rel
def test_b185_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B185-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 129 晨报汇总昨夜今天卡住' in chk
