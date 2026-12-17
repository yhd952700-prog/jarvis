"""连接模型页真网关复测（batch r 线4）。

真起后端网关（隔离数据目录、冷门端口、假 secret 口令）+ loopback 假上游
（OpenAI 形状 /v1/models，假 Key，不打真上游），Playwright headless 走
真后端版页面（/ui2/?live=1）连接模型全流程：订阅胶囊三态、待接入折叠、
自定义订阅折叠、供应商自绘选择器、API Key 高级折叠、获取可用模型、
保存连接并设为默认落真后端并读回。桌面 1440 + 手机 390，零 pageerror。

用法（playwright 在 tools-venv，网关用 integration venv）：
  ~/workspace/tools-venv/bin/python scripts/connect_live_verify.py \
    --gateway-python ~/workspace/recovery/YHD-integration-2.0/.venv/bin/python \
    --out-dir ~/workspace/jarvis-2.0-programme
证据：<out-dir>/connect-live-evidence.json + connect-live-{desktop,mobile}.png
退出码 0=全过，1=有失败项（明细在证据 JSON）。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

FORBIDDEN_PORTS = {9051, 9123, 8991, 8992, 8993, 9041, 9042}
FAKE_KEY = "sk-connect-live-fake-key-0001"  # 假 Key，只进假上游/隔离后端
FAKE_MODELS = ["fake-live-a", "fake-live-b"]

CHECKS: list[dict] = []
ERRORS: dict[str, list[str]] = {"desktop": [], "mobile": []}
CONSOLE_ERRORS: dict[str, list[str]] = {"desktop": [], "mobile": []}


def check(name: str, cond, detail: str = "") -> bool:
    ok = bool(cond)
    CHECKS.append({"name": name, "ok": ok, "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail and not ok else ""), flush=True)
    return ok


class Upstream(BaseHTTPRequestHandler):
    seen: list[dict] = []

    def do_GET(self):  # noqa: N802
        type(self).seen.append({
            "path": self.path,
            "auth_ok": self.headers.get("Authorization") == f"Bearer {FAKE_KEY}",
        })
        if self.path == "/v1/models":
            body = json.dumps({"data": [
                {"id": FAKE_MODELS[0], "context_length": 128000},
                {"id": FAKE_MODELS[1]},
            ]}).encode()
            self.send_response(200)
        else:
            body = json.dumps({"error": {"message": "no such route"}}).encode()
            self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 静默
        pass


def free_port() -> int:
    for _ in range(50):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        if port not in FORBIDDEN_PORTS:
            return port
    raise RuntimeError("no free port")


def http_json(method: str, url: str, body=None, token: str = ""):
    req = urllib.request.Request(
        url, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def wait_gateway(base: str, proc: subprocess.Popen, timeout: float = 180) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(base + "/ui2/", timeout=5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(2)
    return False


def toast_text(page) -> str:
    return page.evaluate("document.querySelector('#toast')?.textContent || ''")


def wait_toast(page, needle: str, timeout: int = 15000) -> bool:
    try:
        page.wait_for_function(
            "n => (document.querySelector('#toast')?.textContent || '').includes(n)",
            arg=needle, timeout=timeout)
        return True
    except Exception:
        return False


def desktop_flow(page, base: str, upstream: str, shot: Path) -> None:
    scope = "#models"
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    check("desktop_live_connected", True)
    # 真导航：菜单 -> 连接模型
    page.locator("#menuBtn").click()
    page.locator("#nav button", has_text="连接模型").first.click()
    page.wait_for_function(
        "document.querySelector('#view-models')?.classList.contains('on')", timeout=30000)
    page.wait_for_function(
        "document.querySelector('#models')?.textContent.includes('订阅连接')", timeout=60000)
    check("desktop_nav_to_models", True)

    # --- 订阅胶囊三态 ---
    supported = page.locator(f"{scope} .sub-grid > .sub-btn:not(.pending)")
    names = [t.strip() for t in supported.all_inner_texts()]
    check("sub_supported_capsules", len(names) == 3, f"names={names}")
    check("sub_no_deepseek_capsule",
          not any("DeepSeek" in n for n in names), f"names={names}")
    # 态1：官方支持但未填 Client ID -> 人话提示，不跳转
    supported.first.click()
    check("sub_supported_no_client_toast",
          wait_toast(page, "应用 ID"), f"toast={toast_text(page)}")
    check("sub_supported_no_navigation", "/ui2/" in page.url, page.url)
    # 待接入折叠：默认关，展开见 5 个 pending
    fold = page.locator(f"{scope} details.sub-pending-fold")
    check("sub_pending_fold_default_closed",
          fold.count() == 1 and not fold.evaluate("e => e.open"))
    fold.locator("summary").click()
    pending = page.locator(f"{scope} .sub-btn.pending")
    pnames = [t.replace("\n", " ").strip() for t in pending.all_inner_texts()]
    check("sub_pending_capsules", pending.count() == 5
          and all("待接入" in n for n in pnames), f"pending={pnames}")
    # 态2：待接入点击 -> 诚实提示走 API Key
    # aria-disabled 置灰但可点说明（设计如此）；Playwright 视 aria-disabled 为不可用，force 真鼠标点
    pending.first.click(force=True)
    check("sub_pending_click_toast",
          wait_toast(page, "还没开放官方授权"), f"toast={toast_text(page)}")
    # 订阅高级折叠（归属/Client ID/Redirect）默认关 -> 展开字段齐
    adv = page.locator(f"{scope} details.mh-adv").first
    check("sub_adv_default_closed", not adv.evaluate("e => e.open"))
    adv.locator("summary").click()
    check("sub_adv_fields",
          page.locator("#d-oauthClient").is_visible()
          and page.locator("#d-oauthRedirect").is_visible())
    # --- 自定义订阅折叠展开 ---
    check("custom_sub_default_hidden",
          not page.locator("#d-customSub").is_visible())
    page.locator(f"{scope} button", has_text="高级：添加自定义订阅").click()
    check("custom_sub_expanded", page.locator("#d-customSub").is_visible()
          and "官方订阅不用填这里" in page.locator("#d-customSub").inner_text())
    for fid in ("csName", "csAuth", "csToken", "csClient", "csScopes",
                "csIssuer", "csBase", "csProto"):
        check(f"custom_sub_field_{fid}", page.locator(f"#d-{fid}").is_visible())
    # 空提交 -> 校验提示，不跳转
    page.locator(f"{scope} button", has_text="添加并走官方授权").click()
    check("custom_sub_empty_validation",
          wait_toast(page, "请填订阅名称"), f"toast={toast_text(page)}")
    page.locator(f"{scope} button", has_text="高级：添加自定义订阅").click()
    check("custom_sub_collapsed_again",
          not page.locator("#d-customSub").is_visible())

    # --- API Key 表单：外层折叠 + 高级折叠 ---
    apifold = page.locator(f"{scope} details.mh-apifold")
    check("apikey_fold_default_closed", not apifold.evaluate("e => e.open"))
    apifold.locator("> summary").click()
    check("apikey_form_visible", page.locator("#d-mhKey").is_visible()
          and page.locator("#d-mhKey").get_attribute("placeholder") == "粘贴你的 API Key")
    mh_adv = page.locator(f"{scope} details.mh-adv").last
    check("apikey_adv_default_closed", not mh_adv.evaluate("e => e.open")
          and not page.locator("#d-mhBase").is_visible())
    mh_adv.locator("summary").click()
    for fid in ("mhName", "mhBase", "mhProto", "mhModel"):
        check(f"apikey_adv_field_{fid}", page.locator(f"#d-{fid}").is_visible())

    # --- 供应商自绘选择器 ---
    page.locator("#d-ppickBtn").click()
    page.wait_for_function(
        "document.querySelector('#d-ppick')?.classList.contains('open')", timeout=10000)
    visible_opts = page.evaluate(
        "[...document.querySelectorAll('#d-ppick .ppick-opt')]"
        ".filter(e => e.offsetParent !== null).map(e => e.dataset.val)")
    check("ppick_main_five", visible_opts == [
        "openai", "anthropic", "gemini", "openrouter", "deepseek"],
        f"visible={visible_opts}")
    # 更多折叠
    page.locator("#d-ppick .ppick-more").click()
    visible_opts = page.evaluate(
        "[...document.querySelectorAll('#d-ppick .ppick-opt')]"
        ".filter(e => e.offsetParent !== null).map(e => e.dataset.val)")
    check("ppick_more_ten", len(visible_opts) == 10
          and "ollama" in visible_opts and "custom" in visible_opts,
        f"visible={visible_opts}")
    # 点外关闭
    page.locator(f"{scope} > .card").first.click(position={"x": 20, "y": 20})
    check("ppick_outside_click_close", not page.evaluate(
        "document.querySelector('#d-ppick').classList.contains('open')"))
    # 键盘：按钮 ArrowDown 打开 -> ArrowDown 移到下一项 -> Enter 选中
    page.locator("#d-ppickBtn").focus()
    page.keyboard.press("ArrowDown")
    page.wait_for_function(
        "document.querySelector('#d-ppick')?.classList.contains('open')", timeout=10000)
    focused = page.evaluate("document.activeElement?.dataset?.val || ''")
    page.keyboard.press("ArrowDown")
    focused2 = page.evaluate("document.activeElement?.dataset?.val || ''")
    check("ppick_keyboard_move", focused == "openai" and focused2 == "anthropic",
        f"focus {focused}->{focused2}")
    page.keyboard.press("Escape")
    check("ppick_keyboard_esc_close", not page.evaluate(
        "document.querySelector('#d-ppick').classList.contains('open')")
        and page.evaluate("document.activeElement?.id") == "d-ppickBtn")
    # 键盘回车选中 Anthropic：值/协议/Base 预置联动
    page.locator("#d-ppickBtn").focus()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    vals = page.evaluate(
        "({t: document.querySelector('#d-mhType').value,"
        " p: document.querySelector('#d-mhProto').value,"
        " b: document.querySelector('#d-mhBase').value,"
        " open: document.querySelector('#d-ppick').classList.contains('open')})")
    check("ppick_keyboard_enter_pick", vals["t"] == "anthropic"
          and vals["p"] == "anthropic"
          and vals["b"] == "https://api.anthropic.com" and not vals["open"],
        f"vals={vals}")
    # 选 DeepSeek：隐藏值/协议/Base 预置
    page.locator("#d-ppickBtn").click()
    page.locator("#d-ppick .ppick-opt[data-val='deepseek']").click()
    vals = page.evaluate(
        "({t: document.querySelector('#d-mhType').value,"
        " p: document.querySelector('#d-mhProto').value,"
        " b: document.querySelector('#d-mhBase').value})")
    check("ppick_deepseek_pick", vals["t"] == "deepseek"
          and vals["p"] == "openai-compatible"
          and vals["b"] == "https://api.deepseek.com", f"vals={vals}")
    # 自填 Base 不被覆盖：改成假上游，再切 OpenAI 再切回 DeepSeek
    page.locator("#d-mhBase").fill(upstream + "/v1")
    page.locator("#d-ppickBtn").click()
    page.locator("#d-ppick .ppick-opt[data-val='openai']").click()
    page.locator("#d-ppickBtn").click()
    page.locator("#d-ppick .ppick-opt[data-val='deepseek']").click()
    check("ppick_custom_base_kept",
          page.locator("#d-mhBase").input_value() == upstream + "/v1",
          page.locator("#d-mhBase").input_value())
    check("ppick_selected_highlight", page.evaluate(
        "document.querySelector(\"#d-ppick .ppick-opt[data-val='deepseek']\")"
        ".getAttribute('aria-selected')") == "true")

    # --- 获取可用模型（假上游）---
    # 无 Key 先点：诚实提示
    page.locator(f"{scope} button", has_text="获取可用模型").click()
    page.wait_for_function(
        "document.querySelector('#d-mhDisc')?.textContent.includes('先填 API Key')",
        timeout=15000)
    check("discover_no_key_hint", True)
    page.locator("#d-mhKey").fill(FAKE_KEY)
    page.locator(f"{scope} button", has_text="获取可用模型").click()
    page.wait_for_function(
        f"document.querySelector('#d-mhDisc')?.textContent.includes('{FAKE_MODELS[0]}')",
        timeout=60000)
    disc = page.locator("#d-mhDisc").inner_text()
    check("discover_fake_models", all(m in disc for m in FAKE_MODELS)
          and "保存连接并设为默认" in disc, disc[:300])
    check("discover_key_not_echoed", FAKE_KEY not in page.content())
    check("discover_upstream_hit", any(
        s["path"] == "/v1/models" and s["auth_ok"] for s in Upstream.seen),
        f"seen={Upstream.seen}")
    # 选默认 fake-live-b、备用 fake-live-a 后保存
    page.locator("#d-pvDefault").select_option(FAKE_MODELS[1])
    page.locator("#d-pvFallback").select_option(FAKE_MODELS[0])
    page.locator(f"{scope} button", has_text="保存连接并设为默认").click()
    # 等真落库后的供应商卡（预览区也有模型名/「尚未设置全局默认」，不能拿它当完成信号）
    page.wait_for_function(
        "document.querySelector('#models [data-provider]')"
        f" && document.querySelector('#models').textContent.includes('当前默认：')"
        f" && document.querySelector('#models').textContent.includes('{FAKE_MODELS[1]}')"
        " && document.querySelector('#models').textContent.includes('全局备用')",
        timeout=60000)
    body = page.locator(scope).inner_text()
    check("save_provider_card", "DeepSeek" in body and "全局默认" in body
          and "全局备用" in body, body[:500])
    check("save_key_cleared_and_not_echoed", FAKE_KEY not in page.content())
    check("save_current_default_line",
          f"当前默认" in body and FAKE_MODELS[1] in body, body[:300])
    banner = page.evaluate(
        "document.querySelector('#liveBannerText')?.textContent || ''")
    check("save_banner_not_stale", "尚未连接模型" not in banner,
          f"banner={banner}")
    page.screenshot(path=str(shot), full_page=False)
    # 刷新页面：真后端读回供应商卡+全局默认，横幅不再提示未连接
    page.reload(wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    banner = page.evaluate(
        "document.querySelector('#liveBannerText')?.textContent || ''")
    check("reload_banner_model_configured", "尚未连接模型" not in banner,
          f"banner={banner}")
    page.locator("#menuBtn").click()
    page.locator("#nav button", has_text="连接模型").first.click()
    page.wait_for_function(
        "document.querySelector('#models [data-provider]')"
        " && document.querySelector('#models').textContent.includes('全局默认')",
        timeout=60000)
    body = page.locator(scope).inner_text()
    check("reload_provider_readback", "DeepSeek" in body
          and FAKE_MODELS[1] in body and "全局备用" in body, body[:400])


def mobile_flow(page, base: str, upstream: str, shot: Path) -> None:
    scope = "#phModels"
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function(
        "document.body.classList.contains('mobile')", timeout=60000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    check("mobile_live_connected", True)
    # 真导航：抽屉菜单 -> 连接模型
    page.locator("#phBrandBtn").wait_for(state="visible", timeout=30000)
    page.locator("#ph-chat .menu-entry").click()
    page.locator("#phNav button", has_text="连接模型").first.click()
    page.wait_for_function(
        "document.querySelector('#ph-models')?.classList.contains('on')", timeout=30000)
    page.wait_for_function(
        "document.querySelector('#phModels')?.textContent.includes('订阅连接')",
        timeout=60000)
    check("mobile_nav_to_models", True)
    body = page.locator(scope).inner_text()
    check("mobile_saved_provider_readback",
          "DeepSeek" in body and FAKE_MODELS[1] in body and "全局默认" in body,
          body[:500])
    check("mobile_no_horizontal_overflow", page.evaluate(
        "document.documentElement.scrollWidth <= window.innerWidth + 1"))
    # 待接入折叠 + 自定义订阅展开（手机）
    fold = page.locator(f"{scope} details.sub-pending-fold")
    check("mobile_pending_fold_closed", not fold.evaluate("e => e.open"))
    fold.locator("summary").click()
    check("mobile_pending_visible",
          page.locator(f"{scope} .sub-btn.pending").count() == 5)
    page.locator(f"{scope} button", has_text="高级：添加自定义订阅").click()
    check("mobile_custom_sub_expanded",
          page.locator("#ph-customSub").is_visible())
    # API Key 折叠 + 选择器触控高度 + 常用五项
    apifold = page.locator(f"{scope} details.mh-apifold")
    apifold.locator("> summary").click()
    page.locator("#ph-ppickBtn").click()
    page.wait_for_function(
        "document.querySelector('#ph-ppick')?.classList.contains('open')", timeout=10000)
    visible_opts = page.evaluate(
        "[...document.querySelectorAll('#ph-ppick .ppick-opt')]"
        ".filter(e => e.offsetParent !== null).map(e => e.dataset.val)")
    check("mobile_ppick_main_five", visible_opts == [
        "openai", "anthropic", "gemini", "openrouter", "deepseek"],
        f"visible={visible_opts}")
    heights = page.evaluate(
        "[...document.querySelectorAll('#ph-ppick .ppick-opt')]"
        ".filter(e => e.offsetParent !== null)"
        ".map(e => Math.round(e.getBoundingClientRect().height))")
    check("mobile_ppick_touch_44", bool(heights) and min(heights) >= 44,
        f"heights={heights}")
    page.locator("#ph-ppick .ppick-opt[data-val='deepseek']").click()
    check("mobile_ppick_deepseek", page.evaluate(
        "document.querySelector('#ph-mhType').value") == "deepseek")
    # 手机完整流程：高级填假上游 Base -> 填假 Key -> 获取模型 -> 保存并设默认
    mh_adv = page.locator(f"{scope} details.mh-adv").last
    mh_adv.locator("summary").click()
    page.locator("#ph-mhBase").fill(upstream + "/v1")
    page.locator("#ph-mhKey").fill(FAKE_KEY)
    page.locator(f"{scope} button", has_text="获取可用模型").click()
    page.wait_for_function(
        f"document.querySelector('#ph-mhDisc')?.textContent.includes('{FAKE_MODELS[0]}')",
        timeout=60000)
    check("mobile_discover_fake_models",
          FAKE_MODELS[1] in page.locator("#ph-mhDisc").inner_text())
    page.locator("#ph-pvDefault").select_option(FAKE_MODELS[0])
    page.locator("#ph-pvFallback").select_option(FAKE_MODELS[1])
    page.locator(f"{scope} button", has_text="保存连接并设为默认").click()
    page.wait_for_function(
        "document.querySelectorAll('#phModels [data-provider]').length === 2"
        " && document.querySelector('#phModels').textContent.includes('全局备用')",
        timeout=60000)
    body = page.locator(scope).inner_text()
    check("mobile_save_second_provider", body.count("DeepSeek") >= 2
          and "全局默认" in body, body[:500])
    check("mobile_key_not_echoed", FAKE_KEY not in page.content())
    page.locator(f"{scope} [data-provider]").last.scroll_into_view_if_needed()
    page.screenshot(path=str(shot), full_page=False)



def run_browser_and_api(base: str, upstream: str, out: Path) -> None:
    from playwright.sync_api import sync_playwright
    exe = os.environ.get("CONNECT_LIVE_CHROMIUM") or (
        str(Path.home() / ".cache/ms-playwright"
            / "chromium_headless_shell-1248"
            / "chrome-headless-shell-linux64/chrome-headless-shell"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=exe if Path(exe).exists() else None)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror",
                lambda e: ERRORS["desktop"].append(str(e)[:300]))
        page.on("console", lambda m: CONSOLE_ERRORS["desktop"].append(
            m.text[:300]) if m.type == "error" else None)
        desktop_flow(page, base, upstream,
                     out / "connect-live-desktop.png")
        ctx.close()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.on("pageerror",
                lambda e: ERRORS["mobile"].append(str(e)[:300]))
        page.on("console", lambda m: CONSOLE_ERRORS["mobile"].append(
            m.text[:300]) if m.type == "error" else None)
        mobile_flow(page, base, upstream, out / "connect-live-mobile.png")
        ctx.close()
        browser.close()
    # API 读回：真后端落库（local-session 同源口径）
    st, sess = http_json("POST", base + "/v1/auth/local-session", {})
    tok = sess.get("access_token", "")
    check("api_local_session", st == 200 and bool(tok), f"st={st}")
    st, provs = http_json(
        "GET", base + "/api/v2/model-hub/providers", token=tok)
    plist = provs.get("providers") or []
    check("api_provider_persisted", st == 200 and len(plist) == 2
          and all(p.get("adapter_type") == "deepseek"
                  and p.get("protocol") == "openai_chat"
                  and p.get("base_url") == upstream + "/v1"
                  and bool((p.get("credential") or {}).get("present"))
                  for p in plist),
          f"st={st} providers={json.dumps(plist)[:400]}")
    check("api_key_not_echoed", FAKE_KEY not in json.dumps(provs))
    st, gd = http_json(
        "GET", base + "/api/v2/model-hub/global-default", token=tok)
    model = gd.get("model") or {}
    fallback = gd.get("fallback_model") or {}
    # 手机保存后默认切换为 fake-live-a、备用 fake-live-b
    check("api_global_default_readback", st == 200
          and model.get("upstream_model_id") == FAKE_MODELS[0]
          and fallback.get("upstream_model_id") == FAKE_MODELS[1],
          f"st={st} gd={json.dumps(gd)[:400]}")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gateway-python", default=sys.executable)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--keep-data", action="store_true")
    args = ap.parse_args()
    out = Path(args.out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    repo = Path(args.repo).expanduser()

    upstream_srv = HTTPServer(("127.0.0.1", 0), Upstream)
    threading.Thread(target=upstream_srv.serve_forever, daemon=True).start()
    upstream = f"http://127.0.0.1:{upstream_srv.server_address[1]}"

    port = free_port()
    assert port not in FORBIDDEN_PORTS
    base = f"http://127.0.0.1:{port}"
    data = Path(tempfile.mkdtemp(prefix="connect-live-data-"))
    (data / "logs").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    for k in ("DEEPSEEK_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
              "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        env.pop(k, None)
    env.update({
        "TMPDIR": "/tmp", "PORT": str(port), "HOST": "127.0.0.1",
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_DATA_DIR": str(data), "LIUHAO_DATA_DIR": str(data),
        "AUDIT_DB_PATH": str(data / "audit_store.db"),
        "JARVIS_LOG_DIR": str(data / "logs"),
        "JARVIS_SECRET_STORE_DIR": str(data / "secret-store"),
        "JARVIS_SECRET_MASTER_PASSPHRASE": "connect-live-fake-passphrase",
        "HOME": str(data / "home"),
    })
    (data / "home").mkdir(exist_ok=True)
    log_path = out / "connect-live-gateway.log"
    print(f"gateway {base} data={data} upstream={upstream}", flush=True)
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(
            [args.gateway_python, "-m", "src.gateway"], cwd=str(repo),
            env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            ok = wait_gateway(base, proc)
            check("gateway_started", ok and proc.poll() is None,
                  f"poll={proc.poll()}")
            if not ok:
                raise SystemExit(1)
            try:
                run_browser_and_api(base, upstream, out)
            except Exception as exc:  # 失败也落证据，不吞
                check('flow_completed_without_exception', False,
                      f'{type(exc).__name__}: {exc}')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
            upstream_srv.shutdown()
    check("desktop_zero_pageerror", not ERRORS["desktop"],
          f"errors={ERRORS['desktop']}")
    check("mobile_zero_pageerror", not ERRORS["mobile"],
          f"errors={ERRORS['mobile']}")
    # 网关日志不含假 Key
    log_text = log_path.read_text(errors="ignore") if log_path.exists() else ""
    check("gateway_log_no_fake_key", FAKE_KEY not in log_text)
    evidence = {
        "base": base, "upstream": upstream, "data_dir": str(data),
        "checks": CHECKS,
        "passed": sum(1 for c in CHECKS if c["ok"]),
        "failed": [c for c in CHECKS if not c["ok"]],
        "pageerrors": ERRORS, "console_errors": CONSOLE_ERRORS,
        "upstream_seen": Upstream.seen,
    }
    (out / "connect-live-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2))
    print(f"RESULT {evidence['passed']}/{len(CHECKS)} passed; "
          f"console_errors desktop={len(CONSOLE_ERRORS['desktop'])} "
          f"mobile={len(CONSOLE_ERRORS['mobile'])}", flush=True)
    if not args.keep_data:
        shutil.rmtree(data, ignore_errors=True)
    return 0 if not evidence["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
