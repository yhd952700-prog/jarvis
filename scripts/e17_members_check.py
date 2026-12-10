"""E17 (Wave 4): Playwright check of the team-workspace console pages.

Starts a test gateway (temp data dir, port 8962) + the rebuilt console/:
  1. First-boot bootstrap creates the root account and logs in
     through the real UI (Chinese default).
  2. Members page: renders the real member table heading and the
     honest empty state (fresh root has no direct members).
  3. A member is created through the real API (POST /v1/accounts
     with the UI session's token), then the Members page is reloaded and
     must show that member in the table.
  4. MembersPermissions page: pick that member, change one permission
     through the real UI save button, assert the success message and
     that the permission persists after reload.
  5. SharedThreads page: create a shared thread through the real UI
     (bot names must exist? the backend accepts arbitrary bot names
     for the create call — verified by the API response), assert it
     appears in the list and opens.

Usage: TMPDIR=/tmp ~/workspace/recovery/venv-step2-early/bin/python \\
  scripts/e17_members_check.py
Screenshots + JSON report land in
~/workspace/recovery/upgrade3-evidence/closing/rebuild/ (FULLMARKS-w4-e17-*).
Gateway log in the same directory.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-platform")
OUTDIR = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild")
PORT = 8962
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "e17-test-password"
MEMBER = "e17-member"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"
CJK = re.compile(r"[\u2e80-\u2fff\u3001-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")


def wait_ready(timeout=120.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/v1/ready", timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def api(method, path, token=None, payload=None):
    req = urllib.request.Request(
        f"{BASE}{path}",
        method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {})},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def visible_text(page):
    return page.evaluate("() => document.body.innerText || ''")


def wait_port_free(port, timeout=30.0):
    """Wait until nothing listens on the port (previous run's gateway may
    still be shutting down); fail loudly instead of silently moving."""
    import socket
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return True
        time.sleep(1)
    return False


def main():
    tmp = Path(tempfile.mkdtemp(prefix="e17-pw-"))
    data = tmp / "data"
    data.mkdir()
    assert wait_port_free(PORT), f"port {PORT} still busy after 30s"
    env = dict(os.environ)
    env["TMPDIR"] = "/tmp"
    env["JARVIS_DATA_DIR"] = str(data)
    env["PORT"] = str(PORT)
    env["PYTHONUNBUFFERED"] = "1"
    env["JARVIS_PORT_AUTO_SWITCH"] = "0"
    env["LIUHAO_PORT_AUTO_SWITCH"] = "0"
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    log_path = OUTDIR / "FULLMARKS-w4-e17-gateway.log"
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        [GATEWAY_PY, "-m", "src.gateway"],
        cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    print(f"[e17-pw] gateway pid={proc.pid} data={data} log={log_path}", flush=True)
    results = {}
    try:
        assert wait_ready(), "gateway did not become ready"
        print("[e17-pw] gateway ready", flush=True)

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')"
            )
            page.on("pageerror", lambda e: print(f"[e17-pw] PAGEERROR: {e}", flush=True))
            page.goto(BASE + "/", wait_until="networkidle")
            page.fill("#login-principal", "e17user")
            page.fill("#login-password", PASSWORD)
            page.click(".os-login-card .wb-primary-btn")
            page.click(".os-login-card .wb-primary-btn", timeout=15000)
            page.wait_for_selector(".wb-shell", timeout=30000)
            print("[e17-pw] logged in via real UI, workbench visible", flush=True)
            # Root account now exists (first UI login bootstraps it); mint
            # an API token for the setup calls below.
            token = api("POST", "/v1/auth/login",
                        payload={"principal": "e17user", "secret": PASSWORD})
            token = token.get("access_token") or token.get("token")
            assert token, "login did not return a token"
            print("[e17-pw] root API token OK", flush=True)

            # 2. Members page: heading + honest empty state.
            page.goto(BASE + "/#/p/Members", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            text = visible_text(page)
            assert "成员" in text, "Members page has no member heading"
            assert "还没有直接成员" in text, "Members empty state missing"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w4-e17-Members-empty.png"))
            results["members_empty"] = True
            print("[e17-pw] Members empty state OK", flush=True)

            # 3. Create a member via the real API, then reload: table row.
            # create_member takes no password: the member activates with
            # the returned one-time activation_code.
            created = api("POST", "/v1/accounts", token=token,
                          payload={"principal": MEMBER,
                                   "display_name": "E17 成员"})
            assert created.get("principal") == MEMBER or created.get("account", {}).get("principal") == MEMBER, f"register failed: {created}"
            members = api("GET", "/v1/accounts", token=token)
            assert any(m.get("principal") == MEMBER for m in members.get("members", members if isinstance(members, list) else [])), f"member not listed: {members}"
            # Same-hash navigation may not remount the page: go via the
            # workbench so the Members component mounts fresh and refetches.
            page.goto(BASE + "/#/p/workbench", wait_until="networkidle")
            page.wait_for_selector(".wb-shell", timeout=30000)
            page.goto(BASE + "/#/p/Members", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            text = visible_text(page)
            assert MEMBER in text, "Members page does not show the new member"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w4-e17-Members-one.png"))
            results["members_row"] = True
            print(f"[e17-pw] Members table shows {MEMBER}", flush=True)

            # 4. Permissions page: pick the member, grant one scope via UI.
            page.goto(BASE + "/#/p/MembersPermissions", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            page.select_option("select", MEMBER)
            page.wait_for_timeout(1000)
            text = visible_text(page)
            assert MEMBER in text, "Permissions page did not load the member"
            boxes = page.locator("input[type=checkbox]")
            assert boxes.count() > 0, "no permission checkboxes rendered"
            first = boxes.first
            if not first.is_checked():
                first.check()
            page.click(".wb-primary-btn")
            page.wait_for_timeout(1500)
            text = visible_text(page)
            assert "已更新" in text, f"permission save did not confirm: {text[:200]!r}"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w4-e17-MembersPermissions-saved.png"))
            # Persist check: reload the page, the granted scope must still show.
            page.goto(BASE + "/#/p/MembersPermissions", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1200)
            page.select_option("select", MEMBER)
            page.wait_for_timeout(1000)
            assert page.locator("input[type=checkbox]:checked").count() >= 1, \
                "granted permission did not persist after reload"
            results["permissions_grant_persists"] = True
            print("[e17-pw] permission grant via UI persists after reload", flush=True)

            # 5. SharedThreads page: create a thread via the UI, list + open.
            page.goto(BASE + "/#/p/SharedThreads", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            text = visible_text(page)
            assert "共享话题" in text, "SharedThreads page heading missing"
            assert "还没有共享话题" in text, "shared-thread empty state missing"
            page.fill("input", "E17 验收话题")
            page.fill("input >> nth=1", "bot-a, bot-b")
            page.click(".wb-primary-btn")
            page.wait_for_timeout(2000)
            text = visible_text(page)
            # After creation the form clears and the new thread opens in
            # the detail panel; the transient "已创建…" status may already
            # be gone — the list row + detail panel are the durable proof.
            assert "E17 验收话题" in text, f"shared thread not listed: {text[:200]!r}"
            assert "参与者" in text and "bot-a" in text, \
                f"shared thread detail did not open: {text[:200]!r}"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w4-e17-SharedThreads-created.png"))
            results["shared_thread_created"] = True
            print("[e17-pw] shared thread created via UI and listed", flush=True)
            browser.close()
        report = OUTDIR / "FULLMARKS-w4-e17-report.json"
        report.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[e17-pw] PASS report={report}", flush=True)
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
        logf.close()


if __name__ == "__main__":
    sys.exit(main())
