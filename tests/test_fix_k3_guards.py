"""Fix batch K3 guards (connected 7,8,9,10,15, 2026-12-26).

7 plain words for results empty state; 8 aria-labels on send and
icon buttons; 9 one status vocabulary (roster member with no
event is 待命 like CEO, 离线 reserved for disconnected backend);
10 org page registry wording off owner surface; 15 mobile chat
header truncated to status, details behind 员工资料.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
FILES = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
    encoding="utf-8")
TASK = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(
    encoding="utf-8")
ORG = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
    encoding="utf-8")


def test_k3_results_empty_plain_words():
    assert "后端未返回成果正文" not in FILES
    assert "后端未返回成果正文" not in TASK
    assert "还没有成果" in FILES
    assert "还没有成果" in TASK


def test_k3_send_and_icon_buttons_aria():
    assert 'id="sendDeskBtn" aria-label="发送"' in INDEX
    assert 'id="sendPhBtn" aria-label="发送"' in INDEX
    # no icon-only button without an accessible name in static shell
    shell = "\n".join(INDEX.splitlines()[:3200])
    for attrs, inner in re.findall(
            r"<button\b([^>]*)>(.*?)</button>", shell, re.S):
        text = re.sub(r"<[^>]+>", "", inner).strip()
        if not text:
            assert "aria-label" in attrs, attrs


def test_k3_one_status_vocabulary():
    # roster member present in backend list: no-event reads 待命,
    # same vocabulary as CEO; 离线 is for disconnected backend
    assert 'bot.status === "offline" ? "idle"' in INDEX
    assert 'if(!e)return{n:"离线"' not in INDEX


def test_k3_org_registry_wording_off_owner_surface():
    assert "组织管理（空间 / 节点 / 模板 / 群聊）" not in ORG
    assert "空间、模板与群聊管理" in ORG
    assert "都走后端真调用" not in ORG


def test_k3_mobile_header_status_only():
    # mobile detail header: status only, permission/approval
    # sentences live behind 员工资料, not packed in the header line
    m = re.search(r"stateLabel:.*?\}:null", INDEX)
    assert m, "mobile stateLabel not found"
    assert "permProfile" not in m.group(0)
    assert "approval" not in m.group(0)
    assert "STATES[statusOf(e)].n" in m.group(0)
