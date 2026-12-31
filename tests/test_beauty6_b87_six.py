from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
def test_b87_block_both():
    for s in (A,B):
        assert 'beauty6-b87' in s
        seg=s.split('beauty6-b87')[1][:900]
        assert '.jc-apps-pills{flex-wrap:wrap' in seg
        assert '.set-wrap{justify-content:start' in seg
        assert '#orgWrap' in seg and 'min-height' in seg
def test_settings_menu_btn():
    i=A.find('id="ph-settings"')
    assert 'jc-ph-menu-btn' in A[i:i+220]
def test_work_create_dedupe():
    assert "classList.contains(\"no-emp\")" in A.split('beauty6-b87')[1][:2000] or 'no-emp' in A
    assert 'roster-empty-note' in A.split('beauty6-b87')[1][:900]
def test_tool_plain_language():
    src=(ROOT/'frontend/src/workbench/skills-island.tsx').read_text(encoding='utf-8')
    assert '档</span>' not in src
    assert '本机目录' not in src
    assert 'jc-tool-id' not in src
def test_b87_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B87-20261227.md').read_text(encoding='utf-8')
    for k in ['汉堡','创建员工','组织','工具','chip','设置','五看']:
        assert k in doc
def test_en_dict_parses():
    import subprocess
    for rel in ['ui2-clean/assets/en-dict.js','ui2-workbench/assets/en-dict.js']:
        r=subprocess.run(['node','--check',str(ROOT/rel)],capture_output=True,text=True)
        assert r.returncode==0, r.stderr
        assert '批准后可用' in (ROOT/rel).read_text(encoding='utf-8')
