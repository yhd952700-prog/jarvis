"""前端幂等闭环真网关实测：双击只建一份 + 桌面/手机零 pageerror。

真起后端网关（隔离数据目录、冷门端口）+ Playwright headless 打开
/ui2/?live=1，经页面内 JarvisAdapter 并发双发 createCompany /
createEmployee（模拟双击），再用 API 读回断言只落一份；成功后
顺序再提交同内容员工应建第二份（成功换新键、非回放），同名公司
顺序再提交应 409（新键走同名校验、非旧键回放）。桌面 1440 与
手机 390 各走一遍建空间双击，零 pageerror。

用法（playwright 在 tools-venv，网关用 integration venv）：
  ~/workspace/tools-venv/bin/python scripts/frontend_idempotency_live_verify.py \
    --gateway-python ~/workspace/recovery/YHD-integration-2.0/.venv/bin/python \
    --out-dir ~/workspace/jarvis-2.0-programme
证据：<out-dir>/frontend-idempotency-evidence.json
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


def open_live_page(browser, width: int, height: int, tag: str, base: str):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    page.on("pageerror", lambda e: ERRORS[tag].append(str(e)[:300]))
    page.goto(base + "/ui2/?live=1", wait_until="domcontentloaded",
              timeout=120000)
    page.wait_for_function(
        "document.querySelector('#liveBannerText')?.textContent.includes('已连接')",
        timeout=120000)
    check(f"{tag}_live_connected", True)
    return ctx, page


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
        # 桌面 1440：建空间双击 + 建员工双击 + 成功后顺序再提交
        ctx, page = open_live_page(browser, 1440, 900, "desktop", base)
        # 响应丢失模拟：首次建空间请求真到后端落库，但响应被掐断，
        # 前端看到网络失败；同内容重试须复用同键、后端回放原公司。
        dropped = {"done": False}
        def drop_first_company(route):
            req = route.request
            name = ""
            try:
                name = (req.post_data_json or {}).get("name", "")
            except Exception:
                pass
            if (req.method == "POST" and name == "幂等重试空间"
                    and not dropped["done"]):
                dropped["done"] = True
                route.fetch()          # 后端真执行落库
                route.abort("failed")  # 响应丢失，前端见网络失败
            else:
                route.continue_()
        page.route("**/v1/companies", drop_first_company)
        result["desktop"] = page.evaluate("""async () => {
          const A = window.JarvisAdapter;
          const [c1, c2] = await Promise.all([
            A.createCompany("幂等双击空间"), A.createCompany("幂等双击空间")]);
          const form = { name: "幂等双击员工", desc: "验证双击只建一份",
                         role: "专员" };
          const [e1, e2] = await Promise.all([
            A.createEmployee(form), A.createEmployee(form)]);
          // 成功后顺序再提交同内容员工 = 新提交新键，应建第二份
          const e3 = await A.createEmployee(form);
          // 成功后顺序再提交同名公司 = 新键走同名校验，应 409 非回放
          let companyAgain = null;
          try { await A.createCompany("幂等双击空间"); }
          catch (e) { companyAgain = { code: e.code, status: e.status }; }
          let retryFirst = null, retrySecond = null;
          try { await A.createCompany("幂等重试空间"); }
          catch (e) { retryFirst = { code: e.code, status: e.status }; }
          const rc = await A.createCompany("幂等重试空间");
          retrySecond = rc.companyId;
          return { companyIds: [c1.companyId, c2.companyId],
                   employeeIds: [e1.id, e2.id], employeeAgainId: e3.id,
                   companyAgain, retryFirst, retrySecond };
        }""")
        ctx.close()
        # 手机 390：建空间双击（手机定版同 adapter 路径）
        ctx, page = open_live_page(browser, 390, 844, "mobile", base)
        result["mobile"] = page.evaluate("""async () => {
          const A = window.JarvisAdapter;
          const [c1, c2] = await Promise.all([
            A.createCompany("幂等手机空间"), A.createCompany("幂等手机空间")]);
          return { companyIds: [c1.companyId, c2.companyId] };
        }""")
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
    data = Path(tempfile.mkdtemp(prefix="frontend-idem-data-"))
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
        "JARVIS_SECRET_MASTER_PASSPHRASE": "frontend-idem-fake-passphrase",
        "HOME": str(data / "home"),
    })
    (data / "home").mkdir(exist_ok=True)
    log_path = out / "frontend-idempotency-gateway.log"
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
            except Exception as exc:  # 失败也落证据，不吞
                check("flow_completed_without_exception", False,
                      f"{type(exc).__name__}: {exc}")
            # API 读回：双击只落一份
            st, sess = http_json("POST", base + "/v1/auth/local-session", {})
            tok = sess.get("access_token", "")
            check("api_local_session", st == 200 and bool(tok), f"st={st}")
            st, companies = http_json("GET", base + "/v1/companies",
                                      token=tok)
            names = [c.get("name") for c in companies.get("companies", [])]
            check("api_double_click_company_once",
                  names.count("幂等双击空间") == 1, f"names={names}")
            check("api_retry_after_lost_response_company_once",
                  names.count("幂等重试空间") == 1, f"names={names}")
            check("api_mobile_double_click_company_once",
                  names.count("幂等手机空间") == 1, f"names={names}")
            st, bots = http_json(
                "GET", base + "/v1/workbench/bots?include_archived=true",
                token=tok)
            emp = [b for b in bots.get("bots", [])
                   if b.get("name") == "幂等双击员工"]
            # 双击一份 + 成功后顺序再提交一份 = 恰好两份
            check("api_employee_double_once_then_new_submission",
                  len(emp) == 2, f"count={len(emp)}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    desk = result.get("desktop", {})
    mob = result.get("mobile", {})
    check("desktop_double_company_same_id",
          len(desk.get("companyIds", [])) == 2
          and desk["companyIds"][0] == desk["companyIds"][1], str(desk))
    check("desktop_double_employee_same_id",
          len(desk.get("employeeIds", [])) == 2
          and desk["employeeIds"][0] == desk["employeeIds"][1], str(desk))
    check("desktop_success_then_new_key_employee",
          bool(desk.get("employeeAgainId"))
          and desk["employeeAgainId"] not in desk.get("employeeIds", []),
          str(desk))
    check("desktop_success_then_new_key_company_409",
          (desk.get("companyAgain") or {}).get("status") == 409, str(desk))
    check("desktop_retry_after_lost_response_replayed",
          desk.get("retryFirst") is not None
          and bool(desk.get("retrySecond")), str(desk))
    check("mobile_double_company_same_id",
          len(mob.get("companyIds", [])) == 2
          and mob["companyIds"][0] == mob["companyIds"][1], str(mob))
    check("desktop_zero_pageerror", not ERRORS["desktop"],
          f"errors={ERRORS['desktop']}")
    check("mobile_zero_pageerror", not ERRORS["mobile"],
          f"errors={ERRORS['mobile']}")
    evidence = {
        "base": base, "data_dir": str(data), "result": result,
        "checks": CHECKS,
        "passed": sum(1 for c in CHECKS if c["ok"]),
        "failed": [c for c in CHECKS if not c["ok"]],
        "pageerrors": ERRORS,
    }
    (out / "frontend-idempotency-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2))
    print(f"RESULT {evidence['passed']}/{len(CHECKS)} passed", flush=True)
    if not args.keep_data:
        shutil.rmtree(data, ignore_errors=True)
    return 0 if not evidence["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
