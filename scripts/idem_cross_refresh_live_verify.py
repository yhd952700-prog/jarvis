"""幂等键跨刷新持久化真网关实测：落库响应丢失 -> 刷新 -> 同键回放。

真起后端网关（隔离数据目录、冷门端口）+ Playwright：桌面 1440
建员工请求真到后端落库但响应 abort，前端见网络失败且未确认键
已落 localStorage（只含指纹+键+时间戳，无员工名）；刷新页面后
同内容重试复用同键、后端回放同 ID、API 读回只一份；成功后
存储清除、顺序再提交换新键建第二份。手机 390 同流程一遍。
原型模式（?live=0）哨兵条目零触碰。桌面/手机零 pageerror。

用法（playwright 在 tools-venv，网关用 integration venv）：
  ~/workspace/tools-venv/bin/python scripts/idem_cross_refresh_live_verify.py \
    --gateway-python ~/workspace/recovery/YHD-integration-2.0/.venv/bin/python \
    --out-dir ~/workspace/jarvis-2.0-programme
证据：<out-dir>/idem-cross-refresh-evidence.json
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
STORE_KEY = "jarvis-idem-pending-v1"
CHECKS: list[dict] = []
ERRORS: dict[str, list[str]] = {"desktop": [], "mobile": [], "proto": []}


def check(name: str, cond, detail: str = "") -> bool:
    ok = bool(cond)
    CHECKS.append({"name": name, "ok": ok, "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name +
          (f" :: {detail}" if detail and not ok else ""), flush=True)
    return ok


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


def wait_gateway(base: str, proc: subprocess.Popen,
                 timeout: float = 180) -> bool:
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


def open_live_page(browser, width: int, height: int, tag: str, base: str):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    page.on("pageerror", lambda e: ERRORS[tag].append(str(e)[:300]))
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded",
              timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')"
        "?.textContent.includes('已连接')", timeout=120000)
    check(f"{tag}_live_connected", True)
    return ctx, page


def drop_and_refresh_flow(page, tag: str, emp_name: str) -> dict:
    """首次落库 abort -> 查存储 -> 刷新 -> 同内容重试 -> 再提交。"""
    dropped = {"done": False}
    sent_keys: list[str] = []

    def on_request(req):
        if req.method == "POST" and "/v1/workbench/bots" in req.url:
            try:
                name = (req.post_data_json or {}).get("name", "")
            except Exception:
                name = ""
            if name == emp_name:
                sent_keys.append(
                    req.headers.get("idempotency-key", ""))

    page.on("request", on_request)

    def drop_first(route):
        req = route.request
        name = ""
        try:
            name = (req.post_data_json or {}).get("name", "")
        except Exception:
            pass
        if (req.method == "POST" and name == emp_name
                and not dropped["done"]):
            dropped["done"] = True
            route.fetch()          # 后端真执行落库
            route.abort("failed")  # 响应丢失，前端见网络失败
        else:
            route.continue_()

    page.route("**/v1/workbench/bots", drop_first)
    first = page.evaluate("""async (form) => {
      try { await window.JarvisAdapter.createEmployee(form);
            return { error: null }; }
      catch (e) { return { error: e.code || String(e) }; }
    }""", {"name": emp_name, "desc": "跨刷新验证", "role": "专员"})
    raw = page.evaluate(
        "(k) => localStorage.getItem(k)", STORE_KEY)
    page.reload(wait_until="domcontentloaded", timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')"
        "?.textContent.includes('已连接')", timeout=120000)
    raw_after_reload = page.evaluate(
        "(k) => localStorage.getItem(k)", STORE_KEY)
    retry = page.evaluate("""async (form) => {
      const e = await window.JarvisAdapter.createEmployee(form);
      return { id: e.id };
    }""", {"name": emp_name, "desc": "跨刷新验证", "role": "专员"})
    raw_after_success = page.evaluate(
        "(k) => localStorage.getItem(k)", STORE_KEY)
    again = page.evaluate("""async (form) => {
      const e = await window.JarvisAdapter.createEmployee(form);
      return { id: e.id };
    }""", {"name": emp_name, "desc": "跨刷新验证", "role": "专员"})
    return {"first": first, "raw": raw,
            "raw_after_reload": raw_after_reload,
            "retry_id": retry["id"],
            "raw_after_success": raw_after_success,
            "again_id": again["id"], "sent_keys": sent_keys}


def browser_flow(base: str) -> dict:
    from playwright.sync_api import sync_playwright
    exe = os.environ.get("FRONTEND_IDEM_CHROMIUM") or str(
        Path.home() / ".cache/ms-playwright"
        / "chromium_headless_shell-1248"
        / "chrome-headless-shell-linux64/chrome-headless-shell")
    result: dict = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=exe if Path(exe).exists() else None)
        ctx, page = open_live_page(browser, 1440, 900, "desktop", base)
        result["desktop"] = drop_and_refresh_flow(
            page, "desktop", "跨刷新桌面员工")
        ctx.close()
        ctx, page = open_live_page(browser, 390, 844, "mobile", base)
        result["mobile"] = drop_and_refresh_flow(
            page, "mobile", "跨刷新手机员工")
        ctx.close()
        # 原型模式：哨兵条目零触碰
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror",
                lambda e: ERRORS["proto"].append(str(e)[:300]))
        page.goto(base + "/ui2/?live=0", wait_until="domcontentloaded",
                  timeout=120000)
        page.evaluate(
            "(k) => localStorage.setItem(k, 'sentinel-corrupt')",
            STORE_KEY)
        page.reload(wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(1500)
        result["proto_sentinel"] = page.evaluate(
            "(k) => localStorage.getItem(k)", STORE_KEY)
        ctx.close()
        browser.close()
    return result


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
    data = Path(tempfile.mkdtemp(prefix="idem-cross-refresh-data-"))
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
        "JARVIS_SECRET_MASTER_PASSPHRASE": "idem-cross-refresh-fake",
        "HOME": str(data / "home"),
    })
    (data / "home").mkdir(exist_ok=True)
    log_path = out / "idem-cross-refresh-gateway.log"
    print(f"gateway {base} data={data}", flush=True)
    result: dict = {}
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
                result = browser_flow(base)
            except Exception as exc:
                check("flow_completed_without_exception", False,
                      f"{type(exc).__name__}: {exc}")
            st, sess = http_json("POST",
                                 base + "/v1/auth/local-session", {})
            tok = sess.get("access_token", "")
            check("api_local_session", st == 200 and bool(tok),
                  f"st={st}")
            st, bots = http_json(
                "GET", base + "/v1/workbench/bots?include_archived=true",
                token=tok)
            for tag, name in (("desktop", "跨刷新桌面员工"),
                              ("mobile", "跨刷新手机员工")):
                emp = [b for b in bots.get("bots", [])
                       if b.get("name") == name]
                # 落库一份 + 刷新重试回放同份 + 成功后再提交第二份
                check(f"api_{tag}_refresh_retry_once_then_new",
                      len(emp) == 2, f"count={len(emp)}")
                ids = {b.get("id") for b in emp}
                r = result.get(tag, {})
                check(f"api_{tag}_retry_id_is_landed_id",
                      r.get("retry_id") in ids
                      and r.get("again_id") in ids
                      and r.get("retry_id") != r.get("again_id"),
                      f"retry={r.get('retry_id')} "
                      f"again={r.get('again_id')} ids={ids}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    for tag, name in (("desktop", "跨刷新桌面员工"),
                      ("mobile", "跨刷新手机员工")):
        r = result.get(tag, {})
        keys = r.get("sent_keys", [])
        check(f"{tag}_first_response_lost",
              (r.get("first") or {}).get("error") is not None, str(r))
        raw = r.get("raw") or ""
        check(f"{tag}_pending_persisted_no_body",
              "ui2-" in raw and name not in raw
              and "跨刷新验证" not in raw, raw[:200])
        check(f"{tag}_pending_survives_reload",
              bool(r.get("raw_after_reload"))
              and r.get("raw_after_reload") == r.get("raw"),
              str(r.get("raw_after_reload"))[:200])
        check(f"{tag}_refresh_retry_same_key",
              len(keys) == 3 and keys[0] and keys[0] == keys[1],
              f"keys={keys}")
        check(f"{tag}_success_clears_storage",
              r.get("raw_after_success") is None,
              str(r.get("raw_after_success"))[:200])
        check(f"{tag}_after_success_new_key",
              len(keys) == 3 and keys[2] != keys[0], f"keys={keys}")
    check("proto_storage_untouched",
          result.get("proto_sentinel") == "sentinel-corrupt",
          str(result.get("proto_sentinel")))
    for tag in ("desktop", "mobile", "proto"):
        check(f"{tag}_zero_pageerror", not ERRORS[tag],
              f"errors={ERRORS[tag]}")
    evidence = {
        "base": base, "data_dir": str(data), "result": result,
        "checks": CHECKS,
        "passed": sum(1 for c in CHECKS if c["ok"]),
        "failed": [c for c in CHECKS if not c["ok"]],
        "pageerrors": ERRORS,
    }
    (out / "idem-cross-refresh-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2))
    print(f"RESULT {evidence['passed']}/{len(CHECKS)} passed",
          flush=True)
    if not args.keep_data:
        shutil.rmtree(data, ignore_errors=True)
    return 0 if not evidence["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
