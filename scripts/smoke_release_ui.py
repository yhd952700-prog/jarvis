#!/usr/bin/env python3
"""发布冒烟（护栏 5：守发布物而非源码）——零账号口径。

以仓库 `console/` dist 冷启网关（全新数据目录），按 Hughes 2026-12-15
零账号决策的真实流程走：无注册、无登录墙，开即静默换本机会话
（POST /v1/auth/local-session，仅回环）直达 console；唯一关卡是未配
模型时的「连模型」一屏，可跳过。逐屏截图，全程收集 pageerror，
任一屏有 pageerror 或任一断言不过即失败。

旧口径（已删除流程，勿复活）：首启建号 → 恢复码 → 时区向导 →
未来/经典工作台 → 未登录新上下文看登录页。建号/恢复码/时区向导/
登录屏均已随零账号决策删除，旧脚本在全新数据目录上必然死在
「recovery-code step did not appear」。

新口径四屏 + 接口断言（断言只增不减）：
  接口：/v1/auth/config 报 account_wall=false、registration_open=false、
        local_session.available=true；local-session 回环 200 且
        auth_method=local、needs_model_setup=true（全新目录未配模型）；
        非回环 Origin 的 local-session 403（localhost 门保留）；
        无令牌访问 /v1/workbench/bots 被拒（鉴权/审批门保留）；
        带本机令牌能列 Bot 且含预置 Jarvis。
  01-model-gate.png  全新打开：连模型一屏（可跳过），无建号/登录表单
  02-future.png      跳过后直达工作台（未来外观，默认）
  03-classic.png     切经典外观后的工作台
  04-reopen.png      全新上下文重开：仍是连模型一屏/工作台，
                     绝不出现登录页或首启建号（零账号核心断言）

用法：
    python scripts/smoke_release_ui.py [--port 8951] [--out DIR]

需要 Playwright（chromium）。退出码 0 = 四屏齐全、断言全过、零 pageerror。
截图落 --out（默认 /tmp/smoke-release-ui）。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 绝不该再出现的旧账号墙文案（建号/恢复码/时区向导/登录屏）。
ACCOUNT_WALL_MARKERS = (
    "创建本机账号",
    "已保存，进入工作台",
    "保存时区",
    "首次使用",
    "First run",
)


def http(port: int, method: str, path: str, body=None, headers=None):
    """真请求网关，返回 (status, json_or_text)。"""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method
    )
    if data is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw)
            except ValueError:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw


def wait_ready(port: int, timeout: float = 120.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            status, payload = http(port, "GET", "/v1/ready")
            if status == 200 and isinstance(payload, dict) and payload.get("status") == "ready":
                return True
        except Exception:
            pass
        time.sleep(1.5)
    return False


def fail(msg: str) -> int:
    print(f"SMOKE FAIL: {msg}")
    return 1


def assert_no_account_wall(pg, screen: str):
    """当前页正文不得含任何旧账号墙文案；返回命中的标记或 None。"""
    body = pg.evaluate("() => document.body.innerText") or ""
    for marker in ACCOUNT_WALL_MARKERS:
        if marker in body:
            return f"{screen}: account-wall marker still present: {marker!r}"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8951)
    ap.add_argument("--out", default="/tmp/smoke-release-ui")
    ap.add_argument(
        "--gateway-python",
        default=os.environ.get("JARVIS_GATEWAY_PYTHON", ""),
        help="跑网关的解释器（后端 venv）；截图侧解释器需带 Playwright，两者可不同",
    )
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data_dir = tempfile.mkdtemp(prefix="smoke-data-")
    env = dict(os.environ)
    # 全新安装口径：清掉宿主的旧式模型 env，否则 needs_model_setup
    # 被 env 模型短路、连模型一屏不出现，冒烟测的就不是发布首启。
    for key in list(env):
        if key.startswith("AI_PROVIDER_"):
            del env[key]
    # 全新安装口径同样清旧入口 env（console 十查·配置）：宿主残留的
    # 回滚开关/旧包指向不得让冒烟测的不是发布默认入口（ui2）。
    env.pop("JARVIS_CONSOLE_DIST", None)
    env.pop("JARVIS_DEFAULT_ENTRY", None)
    env.update(
        HOST="127.0.0.1",
        PORT=str(args.port),
        JARVIS_DATA_DIR=data_dir,
    )
    candidates = [
        args.gateway_python,
        str(Path.home() / "workspace/recovery/venv046/bin/python"),
        str(ROOT / ".venv/bin/python"),
        sys.executable,
    ]
    gateway_python = next((c for c in candidates if c and Path(c).exists()), sys.executable)
    log_path = out / "gateway.log"
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(
            [gateway_python, "-m", "src.gateway"],
            cwd=ROOT,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            return run_smoke(args, out, proc, log_path)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()


def run_smoke(args, out: Path, proc, log_path: Path) -> int:
    port = args.port
    if not wait_ready(port):
        tail = log_path.read_text(errors="replace")[-2000:] if log_path.exists() else ""
        return fail(f"gateway did not become ready; log tail:\n{tail}")

    # ---- 接口断言（零账号契约 + localhost/鉴权门保留） ----
    status, cfg = http(port, "GET", "/v1/auth/config")
    if status != 200 or not isinstance(cfg, dict):
        return fail(f"GET /v1/auth/config -> {status}")
    if cfg.get("account_wall") is not False or cfg.get("auth_required") is not False:
        return fail(f"auth/config still reports an account wall: "
                    f"account_wall={cfg.get('account_wall')} auth_required={cfg.get('auth_required')}")
    if cfg.get("registration_open") is not False:
        return fail(f"auth/config registration_open={cfg.get('registration_open')}, expected False")
    local = cfg.get("local_session") or {}
    if local.get("available") is not True:
        return fail(f"auth/config local_session.available={local.get('available')}, expected True on loopback")

    status, sess = http(port, "POST", "/v1/auth/local-session", {"client": "web"})
    if status != 200 or not isinstance(sess, dict):
        return fail(f"POST /v1/auth/local-session (loopback) -> {status}")
    if sess.get("auth_method") != "local":
        return fail(f"local-session auth_method={sess.get('auth_method')!r}, expected 'local'")
    if sess.get("needs_model_setup") is not True:
        return fail("fresh data dir: needs_model_setup is not True "
                    f"(model_configured={sess.get('model_configured')})")
    token = sess.get("access_token") or sess.get("token") or ""
    if not token:
        return fail("local-session returned no token")

    # localhost 门保留：非回环 Origin 换本机会话必须 403。
    status, _ = http(
        port, "POST", "/v1/auth/local-session", {"client": "web"},
        headers={"Origin": "http://evil.example.com"},
    )
    if status != 403:
        return fail(f"local-session with non-loopback Origin -> {status}, expected 403")

    # 鉴权门保留：无令牌访问工作台数据必须被拒；带本机令牌可列 Bot。
    status, _ = http(port, "GET", "/v1/workbench/bots")
    if status not in (401, 403):
        return fail(f"GET /v1/workbench/bots without token -> {status}, expected 401/403")
    status, bots_payload = http(
        port, "GET", "/v1/workbench/bots", headers={"X-Jarvis-Token": f"Bearer {token}"}
    )
    if status != 200 or not isinstance(bots_payload, dict):
        return fail(f"GET /v1/workbench/bots with local token -> {status}")
    bots = bots_payload.get("bots") or []
    names = [str(b.get("name") or "") for b in bots if isinstance(b, dict)]
    if not any("Jarvis" in n or "贾维斯" in n for n in names):
        return fail(f"preset Jarvis Bot missing from workbench bots: {names}")
    print("api ok: account_wall=false registration_open=false "
          "local-session=200/local needs_model_setup=true "
          f"non-loopback-origin=403 no-token-rejected bots={len(bots)}")

    # ---- 页面四屏 ----
    from playwright.sync_api import sync_playwright

    base = f"http://127.0.0.1:{port}/"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(f"console flow: {e}"))
        pg.goto(base, wait_until="networkidle")

        # 01 连模型一屏（唯一关卡，可跳过）；无建号/登录表单。
        try:
            pg.wait_for_selector("button:has-text('先跳过，直接进控制台')", timeout=60000)
        except Exception:
            try:
                pg.screenshot(path=str(out / "fail-state.png"))
                body = pg.evaluate("() => document.body.innerText") or ""
                print("fail-state body (first 600 chars):", body[:600].replace("\n", " | "))
            except Exception:
                pass
            return fail("model gate (skippable connect-model screen) did not appear on fresh open")
        bad = assert_no_account_wall(pg, "model gate")
        if bad:
            return fail(bad)
        pg.screenshot(path=str(out / "01-model-gate.png"))

        # 跳过 → 直达工作台（默认未来外观）。
        pg.get_by_role("button", name="先跳过，直接进控制台").click()
        try:
            pg.wait_for_selector("button:has-text('新建 Bot')", timeout=60000)
        except Exception:
            return fail("workbench did not appear after skipping model gate")
        bad = assert_no_account_wall(pg, "workbench(future)")
        if bad:
            return fail(bad)
        pg.wait_for_timeout(2000)
        pg.screenshot(path=str(out / "02-future.png"))

        # 切经典外观（按钮在工作台侧栏；未来外观下文案为「切换经典外观」）。
        sw = pg.get_by_role("button", name="切换经典外观")
        if sw.count() and sw.first.is_visible():
            sw.first.click()
        else:
            pg.evaluate("localStorage.setItem('jarvis.theme.mode.v1', 'classic')")
            pg.reload(wait_until="networkidle")
        try:
            pg.wait_for_selector("button:has-text('切换未来外观')", timeout=60000)
        except Exception:
            return fail("classic workbench did not appear after theme switch")
        pg.wait_for_timeout(2000)
        pg.screenshot(path=str(out / "03-classic.png"))

        # 04 全新上下文重开：零账号核心断言——连模型一屏或工作台，
        # 绝不出现登录页/首启建号。
        ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
        pg2 = ctx2.new_page()
        pg2.on("pageerror", lambda e: errors.append(f"reopen: {e}"))
        pg2.goto(base, wait_until="networkidle")
        reopened = False
        for sel in ("button:has-text('先跳过，直接进控制台')",
                    "button:has-text('新建 Bot')"):
            try:
                pg2.wait_for_selector(sel, timeout=30000)
                reopened = True
                break
            except Exception:
                continue
        if not reopened:
            return fail("fresh-context reopen reached neither model gate nor workbench")
        bad = assert_no_account_wall(pg2, "reopen")
        if bad:
            return fail(bad)
        pg2.wait_for_timeout(1500)
        pg2.screenshot(path=str(out / "04-reopen.png"))
        browser.close()

    shots = [out / n for n in
             ("01-model-gate.png", "02-future.png", "03-classic.png", "04-reopen.png")]
    missing = [str(s) for s in shots if not s.exists() or s.stat().st_size == 0]
    if missing:
        return fail(f"screenshots missing: {missing}")
    if errors:
        print("SMOKE FAIL: pageerrors:")
        for e in errors:
            print(" ", e)
        return 1
    print(f"SMOKE PASS: 4 screenshots in {out}, zero pageerrors, zero-account flow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
