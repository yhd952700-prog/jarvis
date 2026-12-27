from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
JARGON=['MD5','SHA-','UUID','slug','BSD-','embedding','approval_id','Playwright','LGPL','GPL-','Apache-','MIT','HPND','ODbL','Unlicense','faster-whisper','kokoro','ffmpeg','yt-dlp','Tesseract','ECharts','CalDAV','Argos','Pillow','ffprobe','python-docx','openpyxl','SQLite','zipfile','libnotify','Base64','AST','eval','PNG','wav','CDN','Ken Burns','Pollinations','Hacker News','arXiv','http/https','approval_required']
def test_b88_block_both():
    for s in (A,B):
        assert 'beauty6-b88' in s
        seg=s.split('beauty6-b88')[1][:1200]
        assert 'grid-template-columns:180px minmax(0,1fr)' in seg
        assert '.org-empty-guide' in seg and 'flex:none' in seg
def test_tool_descriptions_plain():
    src=(ROOT/'src/ai/tools/plugin_tools.py').read_text(encoding='utf-8')
    cat=(ROOT/'frontend/src/workbench/tool-catalog.ts').read_text(encoding='utf-8')
    import re
    descs=re.findall(r'"description": "([^"]+)"',src)
    assert len(descs)==42
    for d in descs:
        for j in JARGON:
            assert j not in d,(j,d)
    for j in ['MD5','embedding','approval_id','Playwright','LGPL']:
        assert j not in cat
def test_en_dict_parses():
    import subprocess
    for rel in ['ui2-clean/assets/en-dict.js','ui2-workbench/assets/en-dict.js']:
        r=subprocess.run(['node','--check',str(ROOT/rel)],capture_output=True,text=True)
        assert r.returncode==0,r.stderr
def test_b88_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B88-20261227.md').read_text(encoding='utf-8')
    for k in ['组织','设置','工具','说人话','五看']:
        assert k in doc
