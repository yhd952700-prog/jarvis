"""Fix batch E guards (34-item 14,16,17,34, 2026-12-26).

14/34: one empty-state pattern, what is empty + one next-step
button (memory/knowledge/files/routines).
16: reporting chain shown once on org screen.
17: org folds sized to content when closed; 3D entry attached
to its section, not floating detached bottom-right.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
ORG = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
    encoding="utf-8")
CARDS = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
    encoding="utf-8")


def test_14_34_empty_state_next_step_button():
    # wkEmpty carries one optional next-step button
    assert "function wkEmpty(title,text,act,label)" in HTML
    assert 'wkEmpty("暂无记忆"' in HTML
    assert '"mem-focus","记一条记忆"' in HTML
    assert '"rt-focus","创建例行"' in HTML
    assert '"refresh","刷新"' in HTML
    # knowledge empties point at their next step with a button
    assert 'actionLabel="去入库"' in CARDS
    assert 'actionLabel="新建分类"' in CARDS
    assert 'actionLabel="添加企业文档"' in CARDS
    assert 'actionLabel="新增记忆"' in CARDS


def test_16_chain_once_on_org():
    # Hughes card no longer repeats the chain line; empty guide
    # pills are the one textual chain, chart itself shows rest
    assert "汇报链：成员 → 空间负责人 → CEO → Hughes。CEO 管理" not in ORG
    assert ORG.count("org-empty-chain") == 1


def test_17_folds_sized_3d_attached():
    assert "details.jc-adv-org:not([open])" in HTML
    # 3D entry lives in its section, not fixed bottom-right
    assert 'btn.style.cssText="position:fixed;right:16px;bottom:16px' not in HTML
    assert "jcLiving3DBtn" in HTML
    assert "host.appendChild(btn)" in HTML  # ci55 3D btn reattaches to host
