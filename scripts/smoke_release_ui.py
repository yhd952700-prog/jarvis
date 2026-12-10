#!/usr/bin/env python3
"""发布冒烟（护栏 5：守发布物而非源码）。

以仓库 `console/` dist 冷启网关（全新数据目录），用 Playwright 走：
首启建号 → 未来主题工作台 → 经典主题工作台 → 登录页，逐屏截图，
全程收集 pageerror，任一屏有 pageerror 即失败。

用法：
    python scripts/smoke_release_ui.py [--port 8951] [--out DIR]

需要 Playwright（chromium）。退出码 0 = 三屏齐全且零 pageerror。
截图落 --out（默认 /tmp/smoke-release-ui）：01-future.png / 02-classic.png /
03-login.png。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wait_ready(port: int, timeout: float = 90.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/ready", timeout=3) as resp:
                if json.loads(resp.read()).get("status") == "ready":
                    return True
        except Exception:
            time.sleep(1.5)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8951)
    ap.add_argument("--out", default="/tmp/smoke-release-ui")
    ap.add_argument(
        "--gateway-python",
        default=str(Path.home() / "workspace/recovery/venv046/bin/python"),
        help="跑网关的解释器（后端 venv）；截图侧解释器需带 Playwright，两者可不同",
    )
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data_dir = tempfile.mkdtemp(prefix="smoke-data-")
    env = dict(
        os.environ,
        HOST="127.0.0.1",
        PORT=str(args.port),
        JARVIS_DATA_DIR=data_dir,
        JARVIS_CONSOLE_DIST=str(ROOT / "console"),
    )
    gateway_python = args.gateway_python if Path(args.gateway_python).exists() else sys.executable
    proc = subprocess.Popen(
        [gateway_python, "-m", "src.gateway"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        if not wait_ready(args.port):
            print("SMOKE FAIL: gateway did not become ready")
            return 1
        from playwright.sync_api import sync_playwright

        base = f"http://127.0.0.1:{args.port}/"
        errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(f"future/login flow: {e}"))
            pg.goto(base, wait_until="networkidle")
            pg.wait_for_timeout(2000)
            # 首启向导建号（全新数据目录）
            # 注意：当前首启页只有一个密码框（无确认密码框）；旧脚本要求
            # len(pwds) >= 2 才会建号，导致建号被静默跳过、三屏全是首启页。
            # 这里按实际表单填写，并在建号后显式等工作台出现，否则判 FAIL。
            ins = pg.query_selector_all("input")
            texts = [i for i in ins if i.get_attribute("type") in ("text", None)]
            pwds = [i for i in ins if i.get_attribute("type") == "password"]
            if texts and pwds:
                texts[0].fill("smoke")
                pwds[0].fill("smoke-pass-1234")
                if len(pwds) >= 2:
                    pwds[1].fill("smoke-pass-1234")
                create_btn = pg.get_by_role("button", name="创建本机账号")
                if create_btn and create_btn.is_visible():
                    create_btn.click()
                else:
                    pg.evaluate(
                        """() => { const bs = Array.from(document.querySelectorAll('button.os-btn'));
                          const b = bs.find(x => x.offsetParent !== null) || bs[0]; if (b) b.click(); }"""
                    )
                pg.wait_for_timeout(4000)
                # 恢复码页出现需要时间：必须显式等按钮出现再点，不能只睡 800ms
                # 就去查时区 select（查不到会静默跳过整个时区步、随后等工作台超时）。
                try:
                    pg.wait_for_selector("button:has-text('已保存，进入工作台')", timeout=90000)
                except Exception:
                    print("SMOKE FAIL: recovery-code step did not appear after account creation")
                    return 1
                # 注意：text= 选择器会命中正文段落里的同款字句（“choose
                # “Saved — enter the workbench””），必须按 button 角色点。
                saved = pg.get_by_role("button", name="已保存，进入工作台")
                if saved and saved.is_visible():
                    saved.click()
                for label in ("我已保存", "知道了"):
                    btn = pg.query_selector(f"button:text('{label}')")
                    if btn and btn.is_visible():
                        btn.click()
                        pg.wait_for_timeout(800)
                # 时区确认步（首启向导第 3 步）：等时区页出现 → 选时区 → 保存 → 进入工作台。
                try:
                    pg.wait_for_selector("button:has-text('保存时区')", timeout=90000)
                except Exception:
                    print("SMOKE FAIL: timezone step did not appear after recovery-code step")
                    return 1
                tz = pg.query_selector("select")
                if tz:
                    try:
                        tz.select_option("Asia/Shanghai")
                    except Exception:
                        pass
                    save_tz = pg.get_by_role("button", name="保存时区")
                    if save_tz and save_tz.is_visible():
                        save_tz.click()
                    # Done 按钮须等保存完成才可点：高负载下 1 秒固定等待不够，
                    # 按钮不可见/不可用时静默跳过点击、随后等工作台超时。
                    done = None
                    for _try in range(30):
                        cand = pg.get_by_role("button", name="完成，进入工作台")
                        if cand and cand.is_visible() and not cand.is_disabled():
                            done = cand
                            break
                        pg.wait_for_timeout(500)
                    if done:
                        done.click()
                        pg.wait_for_timeout(1500)
                    else:
                        print("SMOKE FAIL: 'Done — enter the workbench' never became clickable after saving timezone")
                        return 1
                else:
                    print("SMOKE FAIL: timezone step has no select")
                    return 1
                # 落地主题是经典（首启后默认经典，有 "Switch to Future look"），
                # 不是未来主题——旧脚本只等“新建 Bot”（仅未来主题有），必然超时。
                # 任一主题的工作台出现即算落地，再按实际落地主题决定截图顺序。
                # 注意：wait_for_selector 里 "text=A, text=B" 不是 OR——Playwright
                # 会把它当成一个整体文本找，永远等不到。两个标记必须分开等。
                # 未来主题下 .wb-new-bot-btn 仍在 DOM 里，但被未来主题 CSS 压成 0×0
                #（不可见），所以“新建 Bot”不能当未来主题的标记；未来主题的可
                # 见签名是 HOLD TO TALK（中文环境为“按住说话”）。
                found = False
                for sel in ("text=切换未来外观", "text=Switch to Future look", "text=HOLD TO TALK", "text=按住说话"):
                    try:
                        pg.wait_for_selector(sel, timeout=15000)
                        found = True
                        break
                    except Exception:
                        continue
                if not found:
                    print("SMOKE FAIL: account created but workbench did not appear (no workbench marker)")
                    try:
                        pg.screenshot(path=str(out / "fail-state.png"))
                        body = pg.evaluate("() => document.body.innerText") or ""
                        print("fail-state body (first 600 chars):", body[:600].replace("\n", " | "))
                    except Exception:
                        pass
                    return 1
                pg.wait_for_timeout(2500)
                landed_classic = (pg.query_selector("text=切换未来外观") is not None or pg.query_selector("text=Switch to Future look") is not None)
                if landed_classic:
                    pg.screenshot(path=str(out / "02-classic.png"))
                    # 切到未来主题
                    sw = pg.get_by_role("button", name="切换未来外观")
                    if not (sw and sw.count()):
                        sw = pg.get_by_role("button", name="Switch to Future look")
                    if sw and sw.is_visible():
                        sw.click()
                    else:
                        pg.evaluate("localStorage.setItem('jarvis.theme.mode.v1', 'future')")
                        pg.reload(wait_until="networkidle")
                    future_found = False
                    for sel in ("text=切换经典外观", "text=Switch to Classic look", "text=HOLD TO TALK", "text=按住说话"):
                        try:
                            pg.wait_for_selector(sel, timeout=30000)
                            future_found = True
                            break
                        except Exception:
                            continue
                    if not future_found:
                        print("SMOKE FAIL: classic workbench ok but future workbench did not appear")
                        return 1
                    pg.wait_for_timeout(2500)
                    pg.screenshot(path=str(out / "01-future.png"))
                else:
                    pg.screenshot(path=str(out / "01-future.png"))
                    # 经典主题
                    pg.evaluate("localStorage.setItem('jarvis.theme.mode.v1', 'classic')")
                    pg.reload(wait_until="networkidle")
                    classic_found = False
                    for sel in ("text=切换未来外观", "text=Switch to Future look"):
                        try:
                            pg.wait_for_selector(sel, timeout=30000)
                            classic_found = True
                            break
                        except Exception:
                            continue
                    if not classic_found:
                        print("SMOKE FAIL: future workbench ok but classic workbench did not appear")
                        return 1
                    pg.wait_for_timeout(2500)
                    pg.screenshot(path=str(out / "02-classic.png"))
            else:
                print("SMOKE FAIL: first-run form not found (no account/password inputs)")
                return 1
            # 登录页（新上下文 = 未登录）
            ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
            pg2 = ctx2.new_page()
            pg2.on("pageerror", lambda e: errors.append(f"login: {e}"))
            pg2.goto(base, wait_until="networkidle")
            pg2.wait_for_timeout(2000)
            if pg2.query_selector("text=首次使用") or pg2.query_selector("text=First run"):
                print("SMOKE FAIL: login page still shows first-run setup (account did not persist)")
                return 1
            pg2.screenshot(path=str(out / "03-login.png"))
            browser.close()
        shots = [out / n for n in ("01-future.png", "02-classic.png", "03-login.png")]
        missing = [str(s) for s in shots if not s.exists() or s.stat().st_size == 0]
        if missing:
            print(f"SMOKE FAIL: screenshots missing: {missing}")
            return 1
        if errors:
            print("SMOKE FAIL: pageerrors:")
            for e in errors:
                print(" ", e)
            return 1
        print(f"SMOKE PASS: 3 screenshots in {out}, zero pageerrors")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
