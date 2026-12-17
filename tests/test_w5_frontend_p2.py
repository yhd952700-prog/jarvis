"""Wave 5 B 线 P2(a) 自动刷新 + P2(e)② 未来舞台重叠的守卫测试。

- P2(a) 行为由 tests/w5_auth_refresh.test.mjs 真执行 auth.ts 验证
  （W4M-9 五问：只被动、成功静默失败可见、失败回登录、锁定不刷新、
  两种存储），本文件负责把它接进 pytest 并守静态契约（无定时刷新、
  全站走 authFetch、记住我接线）。
- P2(e)② 守几何契约：舞台左缘在聊天列右缘之外（零交叠的静态
  前提），窄桌面带与藏舞台带在位，主题切换重载契约在位。
  真实像素交叠由 Playwright 运行时探针实测（证据归档），不在此重复。
"""
import pathlib
import re
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "console-src" / "src"
CSS = (ROOT / "console" / "theme" / "jarvis-future-theme.css").read_text(encoding="utf-8")
AUTH = (SRC / "auth.ts").read_text(encoding="utf-8")
API = (SRC / "api.ts").read_text(encoding="utf-8")


def test_node_executes_auth_refresh_behaviour():
    node = shutil.which("node")
    assert node, "node is required for the auth refresh behaviour tests"
    proc = subprocess.run(
        [node, "--experimental-strip-types", "--test",
         str(ROOT / "tests" / "w5_auth_refresh.test.mjs")],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "pass 11" in proc.stdout


def test_no_proactive_refresh_timer():
    """W4M-9① 只被动：auth.ts 不得出现定时刷新。"""
    assert "setInterval" not in AUTH
    assert "setTimeout" not in AUTH


def test_all_authenticated_fetch_sites_use_auth_fetch():
    """带 authHeaders 的直连 fetch 必须走 authFetch（401 被动刷新全站一致）；
    例外：IdleLock 登出（会话即弃）、/v1/ready 无鉴权探针。"""
    offenders = []
    for path in SRC.rglob("*.tsx"):
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r"(?<![\w.])fetch\(", text):
            chunk = text[m.end():m.end() + 400]
            if "authHeaders" in chunk and "auth/logout" not in chunk:
                offenders.append(f"{path.name}:{text[:m.start()].count(chr(10)) + 1}")
    assert offenders == [], f"direct fetch bypassing authFetch: {offenders}"


def test_remember_me_wired_to_storage_choice():
    # 无账号墙：无登录表单/记住我勾选，本机直达静默换会话并持久保存；
    # saveSession 的 remember 存储选择参数保留（解锁/刷新回写仍用）。
    app = (SRC / "App.tsx").read_text(encoding="utf-8")
    assert "login(u.trim(),p,remember)" not in app
    assert "记住我" not in app
    assert '"/v1/auth/local-session"' in AUTH
    assert "saveSession(session, true)" in AUTH
    assert "export function saveSession(s: Session, remember = true)" in AUTH
    # 解锁/刷新回写保持原存储类型，不升级仅本标签页会话
    assert AUTH.count('sessionStorageKind() !== "tab"') >= 1
    assert 'kind !== "tab"' in AUTH


def test_stage_left_edge_clears_chat_column():
    """P2(e)②：舞台 left 658 = 聊天列右缘 644 + 14 间隙（静态零交叠前提）。"""
    m = re.search(r"#jf-stage \{[^}]*left: (\d+)px; right: (\d+)px", CSS, re.S)
    assert m, "stage geometry rule missing"
    assert (int(m.group(1)), int(m.group(2))) == (658, 338)
    main = re.search(r"body\.jf-on \.wb-main \{\s*position: absolute; left: (\d+)px;[^}]*width: (\d+)px", CSS)
    assert main and int(main.group(1)) + int(main.group(2)) + 14 == 658


def test_narrow_desktop_bands_present():
    assert "@media (min-width: 1100px) and (max-width: 1400px)" in CSS
    assert "body.jf-on #jf-stage { left: 586px; }" in CSS
    assert "@media (min-width: 1100px) and (max-width: 1199px)" in CSS
    assert "body.jf-on #jf-stage { display: none; }" in CSS


def test_theme_switch_reloads_and_default_matches_overlay():
    """关联缺陷：classic 重载后切未来必须重载才建舞台/#jf-tabs；
    默认主题与 overlay 一致（future），首载不被写回 classic。"""
    assert 'localStorage.getItem(THEME_KEY)||"future"' in API
    assert "if(prev&&prev!==m)location.reload()" in API
