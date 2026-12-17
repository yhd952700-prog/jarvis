"""fullaccept 分片1前端回归：voice 轮询令牌 / store 形状守卫 / 治理空编号守卫。

根因（2026-12-17 真浏览器全路由点击实测）：
- 未来主题 /v1/voice/status 轮询不带 X-Jarvis-Token，桌面 32 页共 98 次 401，
  语音四态联动从未生效。经典主题 api() 带令牌，未来主题漏带。
- e4/e5/e6 store read 只防 JSON 解析失败，不防形状错误（对象串数组等），
  损坏 localStorage 可让 .map 类调用方崩溃。
- 治理页 botKey 为空点「查看名单」发 GET .../tool-whitelist/ 得 404。
"""
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
FUTURE = (ROOT / "console" / "theme" / "jarvis-future-theme.js").read_text(encoding="utf-8")
GOV = (ROOT / "console-src" / "src" / "pages" / "GovernancePage.tsx").read_text(encoding="utf-8")


def test_voice_status_poll_carries_session_token():
    idx = FUTURE.index('fetch("/v1/voice/status"')
    window = FUTURE[max(0, idx - 600): idx + 400]
    assert "voiceSessionToken" in window
    assert '"X-Jarvis-Token": "Bearer " + voiceToken' in window
    assert "jarvis.session" in window


def test_governance_empty_botkey_never_requests():
    assert 'if (!botKey.trim()) { setNotice("先填助手编号，再查看名单。"); return; }' in GOV
    assert 'if (!botKey.trim()) { setNotice("先填助手编号，再改名单。"); return; }' in GOV


def test_node_executes_store_shape_guard():
    node = shutil.which("node")
    assert node, "node is required for store shape behaviour tests"
    proc = subprocess.run(
        [node, "--experimental-strip-types", "--test",
         str(ROOT / "tests" / "fullaccept_store_shape.test.mjs")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_employee_item_with_chief_master_avatar_does_not_raise():
    """chief 员工 avatar_id=jarvis-family-00 时 _employee_item 不得抛错。

    实测根因：avatar_asset_url(00) 走 validate_avatar_id 抛 ValueError，
    snapshot/stream 整份 400，前端 13 态 SSE 全断。
    """
    from src.api.avatar_state_api import _employee_item

    item = _employee_item({
        "id": "bot-chief", "name": "总负责人",
        "avatar_id": "jarvis-family-00", "avatar_url": "",
    })
    assert item["avatar_id"] == "jarvis-family-00"
    assert item["avatar_asset_url"] is None
