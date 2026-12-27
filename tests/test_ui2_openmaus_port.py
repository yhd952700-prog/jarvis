"""OpenMausBot 前端移植守卫（governance/fe-openmaus-20261219）。

上游 OpenMausBot a6a2b8b（Apache-2.0，enterprise/ 未用）的
picker-placement / menu-keys / bottom-follow / bot-unread 四个纯逻辑
模块移植进 ui2-clean/foundation.inline.js 的 JarvisClean.ui；本测试
用 node 实跑移植函数，断言取自上游对应 *.test.ts 用例，并守卫旧
手搓（无条件 scrollTop=1e6、空间菜单硬编码 268、右键菜单硬编码
宽 230）已删除、接线在位、来源/许可证标注在位。
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FOUNDATION = ROOT / "ui2-clean" / "foundation.inline.js"
INDEX = ROOT / "ui2-clean" / "index.html"
NOTICE = ROOT / "NOTICE.md"

HARNESS = r"""
global.window = globalThis;
global.document = { readyState: "complete", title: "JARVIS 贾维斯工作台",
  body: null, addEventListener() {}, querySelectorAll: () => [] };
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
global.navigator = {};
global.addEventListener = () => {};
require(process.argv[1]);
const ui = window.JarvisClean.ui;
const out = {};
// picker-placement（上游 picker-placement.test.ts）
const vp = { width: 1338, height: 870 };
const chip = (l, t, w = 150, h = 32) => ({ left: l, right: l + w, top: t, bottom: t + h });
const menu = { width: 300, height: 352 };
out.pickRight = ui.pickerPlacement(chip(1100, 10), menu, vp);
out.pickLeft = ui.pickerPlacement(chip(420, 300), menu, vp);
out.pickAbove = ui.pickerPlacement(chip(420, 800), menu, vp);
out.pickCapBelow = ui.pickerPlacement(chip(420, 380), { width: 300, height: 900 }, vp);
out.pickCapAbove = ui.pickerPlacement(chip(420, 450), { width: 300, height: 900 }, vp);
out.pickEdge = ui.pickerPlacement(chip(4, 10, 60), menu, vp).left;
out.pickNarrow = ui.pickerPlacement(chip(10, 10, 40), menu, { width: 280, height: 600 });
out.pickLocked = ui.pickerPlacement(chip(800, 700), { width: 300, height: 600 }, vp, out.pickLeft);
// menu-keys（上游 menu-keys.test.ts）
const rows = ["Sonnet 5", "Fable 5.1", "Fable 5", "Opus 5.5", "Opus 5", "Show all 8 models"];
const t1 = ui.typeaheadText(null, "o", 1000);
const t2 = ui.typeaheadText(t1, "p", 1000 + ui.TYPEAHEAD_RESET_MS - 1);
out.taWord = t2.text;
out.taReset = ui.typeaheadText(t2, "f", t2.at + ui.TYPEAHEAD_RESET_MS).text;
out.taMatch = [ui.typeaheadMatch(rows, 0, "op"), ui.typeaheadMatch(rows, 4, "opus 5.5"),
  ui.typeaheadMatch(rows, 0, "x"), ui.typeaheadMatch(rows, 1, "ff"),
  ui.typeaheadMatch(rows, 2, "fff"), ui.typeaheadMatch(rows, -1, "s")];
const key = (v, m = {}) => ui.isTypeaheadKey({ key: v, ctrlKey: false, metaKey: false, altKey: false, ...m });
out.taKeys = [key("o"), key(" "), key("ArrowDown"), key("k", { metaKey: true })];
// bot-unread（上游 bot-unread.test.ts）
out.unread = [ui.botUnreadCount({ tasks: [{ unread: true }, { unread: true }] }),
  ui.botUnreadCount({ unread: true }),
  ui.botUnreadCount({ tasks: [{ unread: false }] }),
  ui.botUnreadCount({ tasks: [{ unread: true, openAsks: 3 }] }),
  ui.botUnreadCount({ tasks: [{ unread: false, openAsks: 2 }] }),
  ui.botShowsUnread({ tasks: [{ unread: true, routineRunId: "r1" }] }),
  ui.botShowsUnread({ tasks: [{ unread: true, archivedAt: 1 }] })];
out.titles = [ui.titleWithUnread("JARVIS", 3), ui.titleWithUnread("(3) JARVIS", 5),
  ui.titleWithUnread("(5) JARVIS", 0), ui.titleWithUnread("JARVIS", 0)];
ui.showBrowserUnread(2); out.docTitle = document.title;
ui.showBrowserUnread(0); out.docTitleCleared = document.title;
// bottom-follow（上游 bottom-follow.test.ts 核心断言）
const calls = [];
out.followLand = ui.followBottomGrowth(
  { scrollHeight: 1240, scrollTo: (opts) => calls.push(opts) }, true);
out.followCalls = calls;
out.followOff = ui.followBottomGrowth(
  { scrollHeight: 1240, scrollTo: (opts) => calls.push(opts) }, false);
const smoothCalls = [];
ui.followBottomGrowth({ scrollHeight: 1240, scrollTo: (opts) => smoothCalls.push(opts) }, true, true);
out.followSmooth = smoothCalls;
// JARVIS 接线胶水：翻看历史不被拽底、贴底跟随、换员工落底
const sc = { scrollHeight: 2000, clientHeight: 500, scrollTop: 100,
  scrollTo(o) { this.scrollTop = o.top; } };
let cap = ui.captureFollow(sc, "bot-a");          // 首次：跟随
ui.restoreFollow(sc, "bot-a", cap); out.glueFirst = sc.scrollTop;
sc.scrollTop = 100;                                // 读者翻看历史
cap = ui.captureFollow(sc, "bot-a");
sc.scrollHeight = 2600;                            // 新消息到达
ui.restoreFollow(sc, "bot-a", cap); out.glueHistory = sc.scrollTop;
cap = ui.captureFollow(sc, "bot-b");               // 换员工：落底
ui.restoreFollow(sc, "bot-b", cap); out.glueSwitch = sc.scrollTop;
// 隐藏流（clientHeight=0）贴底没落成 -> pending，下次重渲重试而非误判翻历史
const hidden = { scrollHeight: 2000, clientHeight: 0, scrollTop: 0,
  scrollTo(o) { this.scrollTop = Math.min(o.top, this.scrollHeight - this.clientHeight); } };
cap = ui.captureFollow(hidden, "bot-c");
ui.restoreFollow(hidden, "bot-c", cap);
hidden.clientHeight = 500; hidden.scrollTop = 0;   // 流变可见但位置被重置
cap = ui.captureFollow(hidden, "bot-c");
out.gluePendingFollowing = cap.following;
ui.restoreFollow(hidden, "bot-c", cap); out.gluePending = hidden.scrollTop;
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def ui_out(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("node 不可用")
    script = tmp_path_factory.mktemp("omb") / "harness.js"
    script.write_text(HARNESS, encoding="utf-8")
    proc = subprocess.run(
        [node, "-e", HARNESS, str(FOUNDATION)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_picker_placement_upstream_cases(ui_out):
    assert ui_out["pickRight"]["vertical"] == "below"
    assert ui_out["pickRight"]["edge"] == "right"
    assert ui_out["pickRight"]["left"] == 950
    assert ui_out["pickRight"]["top"] == 48
    assert ui_out["pickRight"]["origin"] == "top right"
    assert ui_out["pickLeft"]["left"] == 420
    assert ui_out["pickAbove"]["vertical"] == "above"
    assert ui_out["pickAbove"]["bottom"] == 76
    assert ui_out["pickCapBelow"]["vertical"] == "below"
    assert ui_out["pickCapBelow"]["maxHeight"] == 870 - 412 - 6 - 8
    assert ui_out["pickCapAbove"]["maxHeight"] == 450 - 6 - 8
    assert ui_out["pickEdge"] == 8
    assert ui_out["pickNarrow"]["width"] == 264
    assert ui_out["pickLocked"]["vertical"] == "below"
    assert ui_out["pickLocked"]["edge"] == "left"


def test_menu_keys_upstream_cases(ui_out):
    assert ui_out["taWord"] == "op"
    assert ui_out["taReset"] == "f"
    assert ui_out["taMatch"] == [3, 3, None, 2, 1, 0]
    assert ui_out["taKeys"] == [True, False, False, False]


def test_bot_unread_upstream_cases(ui_out):
    assert ui_out["unread"] == [1, 1, 0, 3, 2, False, False]
    assert ui_out["titles"] == ["(3) JARVIS", "(5) JARVIS", "JARVIS", "JARVIS"]
    assert ui_out["docTitle"] == "(2) JARVIS 贾维斯工作台"
    assert ui_out["docTitleCleared"] == "JARVIS 贾维斯工作台"


def test_bottom_follow_and_glue(ui_out):
    assert ui_out["followLand"] is True
    assert ui_out["followCalls"] == [{"top": 1240, "behavior": "instant"}]
    assert ui_out["followOff"] is False
    assert ui_out["followSmooth"] == [{"top": 1240, "behavior": "smooth"}]
    assert ui_out["glueFirst"] == 2000
    assert ui_out["glueHistory"] == 100
    assert ui_out["glueSwitch"] == 2600
    assert ui_out["gluePendingFollowing"] is True
    assert ui_out["gluePending"] == 1500


def test_wiring_and_old_handrolled_removed():
    html = INDEX.read_text(encoding="utf-8")
    assert "scrollTop=1e6" not in html
    assert "innerWidth-268" not in html
    assert "var w=230" not in html
    for needle in ("JarvisClean.ui.pickerPlacement", "JarvisClean.ui.showBrowserUnread",
                   "JarvisClean.ui.botUnreadCount", "JarvisClean.ui.isTypeaheadKey",
                   "JarvisClean.ui.typeaheadMatch", '"ArrowDown"'):
        assert needle in html, needle
    # bottom-follow 接线已收敛到 island TranscriptFollow 状态机：
    # 宿主只传 follow 状态，island followScroll 只在 following 时落底，
    # 翻看历史不被拽底（旧 capture/restore 胶水退役）。
    assert "isl.followScroll(sc,__follow)" in html
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
        encoding="utf-8")
    assert 'state.follow.mode !== "following"' in islands
    assert "transitionTranscriptFollow" in islands


def test_attribution_and_license():
    foundation = FOUNDATION.read_text(encoding="utf-8")
    assert "OpenMausBot" in foundation
    assert "a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11" in foundation
    assert "Apache" in foundation
    notice = NOTICE.read_text(encoding="utf-8")
    assert "OpenMausBot" in notice and "Apache License 2.0" in notice
