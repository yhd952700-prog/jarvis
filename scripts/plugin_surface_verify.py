"""ui2 插件启动状态面真网关实测（batch t3）。

真起后端网关（隔离数据目录、冷门端口、假 secret 口令），Playwright
headless 走真后端页面（/ui2/?live=1）设置·通用折叠卡：默认折叠、
展开读 plugins 真值、计数与直读 /v1/startup 对账、失败明细与后端
一致；另验原型模式（无 ?live=1）明示未连接不摆假计数。
桌面 1440 + 手机 390，零 pageerror。

用法（playwright 在 tools-venv，网关用 integration venv）：
  ~/workspace/tools-venv/bin/python scripts/plugin_surface_verify.py \
    --gateway-python ~/workspace/recovery/YHD-integration-2.0/.venv/bin/python \
    --out-dir ~/workspace/jarvis-2.0-programme
证据：<out-dir>/t3-evidence.json + t3-{desktop,mobile}.png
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
import time
import urllib.error
import urllib.request
from pathlib import Path

FORBIDDEN_PORTS = {9051, 9123, 8991, 8992, 8993, 9041, 9042}
CHECKS: list[dict] = []
ERRORS: dict[str, list[str]] = {"desktop": [], "mobile": []}
CONSOLE_ERRORS: dict[str, list[str]] = {"desktop": [], "mobile": []}


def check(name: str, cond, detail: str = "") -> bool:
    ok = bool(cond)
    CHECKS.append({"name": name, "ok": ok, "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name
          + (f" :: {detail}" if detail and not ok else ""), flush=True)
    return ok


def free_port() -> int:
    for _ in range(50):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        if port not in FORBIDDEN_PORTS:
            return port
    raise RuntimeError("no free port")


def http_json(url: str):
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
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


def wait_plugins_terminal(base: str, timeout: float = 240) -> dict:
    """等插件激活到终态（done/failed/disabled/idle），返回 plugins 真值。"""
    deadline = time.time() + timeout
    plugins: dict = {}
    while time.time() < deadline:
        st, body = http_json(base + "/v1/startup")
        if st == 200:
            plugins = body.get("plugins") or {}
            if plugins.get("status") in ("done", "failed", "disabled", "idle"):
                return plugins
        time.sleep(3)
    return plugins


def plugin_card(page, scope: str):
    return page.locator(f"{scope} details.adv-group",
                        has_text="插件启动状态").first


def flow(page, base: str, scope: str, label: str, shot: Path,
         truth: dict) -> None:
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded",
              timeout=120000)
    if label == "mobile":
        page.wait_for_function(
            "document.body.classList.contains('mobile')", timeout=60000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    check(f"{label}_live_connected", True)
    if label == "desktop":
        page.locator("#menuBtn").click()
        page.locator("#nav button", has_text="设置").first.click()
        page.wait_for_function(
            "document.querySelector('#view-settings')?.classList.contains('on')",
            timeout=30000)
    else:
        page.locator("#ph-chat .menu-entry").click()
        page.locator("#phNav button", has_text="设置").first.click()
        page.wait_for_function(
            "document.querySelector('#ph-settings')?.classList.contains('on')",
            timeout=30000)
    card = plugin_card(page, scope)
    card.wait_for(state="visible", timeout=60000)
    check(f"{label}_card_present", card.count() >= 1)
    check(f"{label}_card_default_closed", not card.evaluate("e => e.open"))
    summary = card.locator("> summary").inner_text()
    check(f"{label}_summary_honest_before_load",
          "展开查看" in summary or "已激活" in summary, summary)
    card.locator("> summary").click()
    page.wait_for_function(
        """scope => {
          const cards = [...document.querySelectorAll(scope + ' details.adv-group')];
          const c = cards.find(e => e.textContent.includes('插件启动状态'));
          return c && c.open && c.textContent.includes('插件总数');
        }""", arg=scope, timeout=60000)
    text = card.inner_text()
    check(f"{label}_counts_match_truth",
          f"插件总数\n{truth.get('total')}" in text
          and f"已激活\n{truth.get('activated')}" in text
          and f"激活失败\n{truth.get('failed')}" in text,
          f"truth={truth} text={text[:400]}")
    failures = truth.get("failures") or []
    if failures:
        check(f"{label}_failures_listed",
              all((f.get("plugin_id") or "") in text for f in failures),
              text[:400])
    else:
        check(f"{label}_no_fake_failures", "失败明细" not in text, text[:400])
    check(f"{label}_summary_counts",
          f"已激活 {truth.get('activated')}/共 {truth.get('total')}"
          in card.locator("> summary").inner_text(),
          card.locator("> summary").inner_text())
    check(f"{label}_no_horizontal_overflow", page.evaluate(
        "document.documentElement.scrollWidth <= window.innerWidth + 1"))
    card.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(shot))
    check(f"{label}_screenshot", shot.exists() and shot.stat().st_size > 0,
          str(shot))


def prototype_flow(page, base: str) -> None:
    page.goto(base + "/ui2/", wait_until="domcontentloaded", timeout=120000)
    page.locator("#menuBtn").click()
    page.locator("#nav button", has_text="设置").first.click()
    card = plugin_card(page, "#settingsWrap")
    card.wait_for(state="visible", timeout=60000)
    summary = card.locator("> summary").inner_text()
    check("prototype_summary_not_connected", "未连接" in summary, summary)
    card.locator("> summary").click()
    text = card.inner_text()
    check("prototype_honest_no_fake_counts",
          "原型模式未连接后端" in text and "插件总数" not in text,
          text[:300])


def failure_flow(page, base: str) -> None:
    """失败态同构实测：拦截启动状态注入 failed 真值形状，验明细+转义。"""
    payload = {"state": "degraded", "core_ready": True, "plugins": {
        "status": "failed", "total": 3, "activated": 1, "failed": 2,
        "pending": 0,
        "failures": [
            {"plugin_id": "demo-broken", "error": "导入失败：缺少依赖 <b>x</b>"},
            {"plugin_id": None, "error": "插件状态读取失败：示例原因"}],
        "started_at": "2026-12-17T00:00:00+00:00", "finished_at": None}}
    page.route("**/v1/startup", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps(payload, ensure_ascii=False)))
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded",
              timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    page.locator("#menuBtn").click()
    page.locator("#nav button", has_text="设置").first.click()
    card = plugin_card(page, "#settingsWrap")
    card.wait_for(state="visible", timeout=60000)
    card.locator("> summary").click()
    page.wait_for_function(
        """() => {
          const cards = [...document.querySelectorAll('#settingsWrap details.adv-group')];
          const c = cards.find(e => e.textContent.includes('插件启动状态'));
          return c && c.textContent.includes('demo-broken');
        }""", timeout=60000)
    text = card.inner_text()
    check("failure_status_and_counts",
          "激活流程失败" in text and "插件总数\n3" in text
          and "激活失败\n2" in text, text[:400])
    check("failure_details_listed",
          "demo-broken" in text and "导入失败：缺少依赖" in text
          and "（未标明插件）" in text, text[:400])
    check("failure_error_escaped",
          card.locator("b", has_text="x").count() == 0
          and "<b>x</b>" in text, text[:400])
    check("failure_summary_shows_failed",
          "失败 2" in card.locator("> summary").inner_text(),
          card.locator("> summary").inner_text())


def run_browser(base: str, out: Path, truth: dict) -> None:
    from playwright.sync_api import sync_playwright
    exe = os.environ.get("PLUGIN_SURFACE_CHROMIUM") or (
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
        flow(page, base, "#settingsWrap", "desktop",
             out / "t3-desktop.png", truth)
        prototype_flow(page, base)
        failure_flow(page, base)
        ctx.close()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.on("pageerror",
                lambda e: ERRORS["mobile"].append(str(e)[:300]))
        page.on("console", lambda m: CONSOLE_ERRORS["mobile"].append(
            m.text[:300]) if m.type == "error" else None)
        flow(page, base, "#phSettings", "mobile",
             out / "t3-mobile.png", truth)
        ctx.close()
        browser.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gateway-python", default=sys.executable)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--repo",
                    default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--keep-data", action="store_true")
    args = ap.parse_args()
    out = Path(args.out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    repo = Path(args.repo).expanduser()

    port = free_port()
    assert port not in FORBIDDEN_PORTS
    base = f"http://127.0.0.1:{port}"
    data = Path(tempfile.mkdtemp(prefix="t3-plugin-data-"))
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
        "JARVIS_SECRET_MASTER_PASSPHRASE": "t3-plugin-fake-passphrase",
        "HOME": str(data / "home"),
    })
    (data / "home").mkdir(exist_ok=True)
    log_path = out / "t3-gateway.log"
    print(f"gateway {base} data={data}", flush=True)
    truth: dict = {}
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
            truth = wait_plugins_terminal(base)
            check("startup_plugins_truth",
                  truth.get("status") in ("done", "failed", "disabled", "idle")
                  and isinstance(truth.get("total"), int),
                  f"truth={truth}")
            print(f"plugins truth: {truth}", flush=True)
            try:
                run_browser(base, out, truth)
            except Exception as exc:  # 失败也落证据，不吞
                check("flow_completed_without_exception", False,
                      f"{type(exc).__name__}: {exc}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    check("desktop_zero_pageerror", not ERRORS["desktop"],
          f"errors={ERRORS['desktop']}")
    check("mobile_zero_pageerror", not ERRORS["mobile"],
          f"errors={ERRORS['mobile']}")
    evidence = {
        "base": base, "data_dir": str(data), "plugins_truth": truth,
        "checks": CHECKS,
        "passed": sum(1 for c in CHECKS if c["ok"]),
        "failed": [c for c in CHECKS if not c["ok"]],
        "pageerrors": ERRORS, "console_errors": CONSOLE_ERRORS,
    }
    (out / "t3-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2))
    print(f"RESULT {evidence['passed']}/{len(CHECKS)} passed; "
          f"console_errors desktop={len(CONSOLE_ERRORS['desktop'])} "
          f"mobile={len(CONSOLE_ERRORS['mobile'])}", flush=True)
    if not args.keep_data:
        shutil.rmtree(data, ignore_errors=True)
    return 0 if not evidence["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
