from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
def test_b86_block_both_copies():
    for s in (A,B):
        assert 'beauty6-b86' in s
        assert '#channelsWrap .app-card' in s.split('beauty6-b86')[1][:400]
def test_b86_card_compact_and_3d_left():
    seg=A.split('beauty6-b86')[1][:600]
    assert 'padding:var(--sp-3)' in seg
    assert '#jcLiving3DBtn{margin-left:0' in seg
def test_b86_audit_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B86-20261227.md').read_text(encoding='utf-8')
    for k in ['工作','组织架构','连接模型','设置','连接应用','技能','工具','聊天渠道','五看']:
        assert k in doc
def test_3d_btn_inline_margin_left():
    assert 'cursor:pointer;margin:var(--sp-4) 0' in A
    assert 'cursor:pointer;margin:var(--sp-4) auto' not in A
