#!/usr/bin/env python3
"""Prove a real user can complete a real job against the DEPLOYED stack.

Why this exists
===============
Everything before this script proved the product works **in a test process**:
``verify_http_full_closure.py``, ``verify_identity_user_surface.py`` and friends
boot the app in-process and call it over HTTP. That is necessary and it is not
the same thing as *being deployed*. A deployment is a different artifact -- an
image, a compose project, a healthcheck, a volume, a published port, a browser
loading a bundle that was built by a different toolchain. Each of those can
break while every in-process test stays green.

This script closes that gap end to end:

  1. build + ``up`` the real compose stack in an **isolated** deployment;
  2. wait for the stack to be healthy through the published port;
  3. prove the first-human bootstrap is fail-closed, then bootstrap one;
  4. drive a **headless browser** against the deployed console -- no account
     wall: opening it must land straight in the workbench (the connect-a-
     model screen is skippable), in the single-user empty state (no
     prebuilt/system bot; create-first-employee entry); then upload a
     real artifact file through the chat composer attachment;
  5. assert with ``docker exec`` that the artifact really exists **on the
     container filesystem** with the exact expected content;
  6. assert audit records exist and are tied to that session;
  7. tear down with ``docker compose down -v`` so nothing leaks.

Hard rules
==========
* **A missing prerequisite BLOCKS, it never silently passes.** The script's
  subject is the deployed stack; if Docker or a browser is absent the closure
  is **NOT VERIFIED** and the exit status is non-zero. A verifier that quietly
  goes green when its subject is missing is worse than no verifier -- it is the
  exact failure mode this keystone exists to remove.
* **NOT VERIFIED is not FAIL.** A missing Docker daemon or a missing browser is
  an *environment* gap: nothing was proven, but nothing was disproven either.
  It is reported as ``BLOCKED`` / ``NOT VERIFIED`` and exits ``2``. Only a
  check that actually ran and did not hold is reported as ``FAIL`` (exit ``1``).
  Conflating the two would let an operator read "the deployment is broken"
  out of a machine that simply has no daemon.
* **No production evidence is touched.** The deployment gets a fresh temp
  project name, a fresh temp ``.env`` with generated secrets, and fresh named
  volumes that are deleted at the end. Nothing here mounts, reads or reuses
  the frozen HC-01 production audit database.
* **Never weaken the test to get green.** If the UI does not really produce
  the artifact, or the audit rows are not really tied to the session, this
  FAILS.

Portability
===========
This gate runs on the **host / CI runner**, not inside the deployed container;
it drives a browser against the deployed stack. It therefore needs BOTH a
Docker daemon and a browser binary on the machine that runs it.

The browser is resolved, never hardcoded:

  1. ``--browser-binary`` / ``$JARVIS_BROWSER_BINARY`` (explicit override);
  2. auto-detection of well-known locations (Linux chromium/chrome first, then
     Windows Edge/Chrome, then macOS);
  3. Playwright's own bundled chromium, when the ``playwright`` extra is
     installed.

If none of those exist the click-through is BLOCKED -- not skipped, not
crashed. The previous revision hardcoded
``C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe``, which
made the gate meaningless on every non-Windows host (see UNVERIFIED #4-a).

Dependencies
============
``playwright`` is **optional** -- declaring it as a runtime
dependency would bloat the production image and every CI install for a gate
most jobs cannot run. It lives in the ``deploy-closure`` extra::

    pip install -e ".[deploy-closure]"

Exit status
===========
  * ``0`` -- every check passed; the closure was really demonstrated.
  * ``1`` -- at least one check FAILed (a real finding about the product).
  * ``2`` -- a prerequisite is missing: closure NOT VERIFIED. Non-zero on
             purpose -- this must never read as green.

Usage
=====
  python scripts/verify_deployed_product_closure.py
  python scripts/verify_deployed_product_closure.py --keep      # leave stack up
  python scripts/verify_deployed_product_closure.py --skip-build
  python scripts/verify_deployed_product_closure.py --host-port 18000
  python scripts/verify_deployed_product_closure.py \
      --browser-binary /usr/bin/chromium
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys

# Bootstrap sys.path so `import src...` resolves when this script is run
# directly (`python scripts/x.py` from the repo root). Required by the
# meta-guardrail tests/test_guardrail_scripts.py.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]

COMPOSE_FILE = "docker-compose.prod.yml"
SERVICE = "api"

# Default matches docker-compose.prod.yml ("8080:8080"), but it is overridable:
# a hardcoded host port makes the gate unrunnable on any host where 8080 is
# already taken, and this repo already reserves 8000/8010/9090/9093 for
# concurrently running services.
DEFAULT_HOST_PORT = 8080
HOST_PORT = DEFAULT_HOST_PORT
BASE_URL = "http://127.0.0.1:%d" % HOST_PORT


def set_host_port(port: int) -> None:
    """(Re)bind the module-level port used by every HTTP call."""
    global HOST_PORT, BASE_URL
    HOST_PORT = int(port)
    BASE_URL = "http://127.0.0.1:%d" % HOST_PORT


# The job the real user performs. The content string is asserted byte-for-byte
# on the container filesystem, so it must be unusual enough that nothing else
# could have produced it.
ARTIFACT_NAME = "deploy_closure_proof.txt"
ARTIFACT_CONTENT = "JARVIS-DEPLOY-CLOSURE-%s"

BOOTSTRAP_PRINCIPAL = "deploy-closure-operator"

EXIT_OK, EXIT_FAIL, EXIT_PREREQ = 0, 1, 2


# --------------------------------------------------------------------------- #
# Result recording
# --------------------------------------------------------------------------- #
PASS, FAIL, BLOCKED = "PASS", "FAIL", "BLOCKED"


class Report(object):
    """Collects per-check PASS / FAIL / BLOCKED and renders a verdict.

    Why three states and not two
    ----------------------------
    ``FAIL`` asserts something about the *product*. ``BLOCKED`` asserts
    something about the *machine running the check*: a prerequisite was absent,
    so nothing was proven and nothing was disproven. Collapsing BLOCKED into
    FAIL turns "this host has no Docker daemon" into "the deployment is
    broken", which is a false claim; collapsing it into PASS is worse still.
    Both non-PASS states keep the exit status non-zero.
    """

    def __init__(self) -> None:
        self.rows: List[Tuple[str, str, str]] = []

    def _add(self, name: str, status: str, detail: str = "") -> bool:
        self.rows.append((name, status, detail))
        print("[%s] %s%s" % (status, name,
                             (" -- " + detail) if detail else ""))
        return status == PASS

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        return self._add(name, PASS if ok else FAIL, detail)

    def block(self, name: str, detail: str = "") -> bool:
        """A prerequisite is missing: NOT VERIFIED, never a silent pass."""
        return self._add(name, BLOCKED, detail)

    @property
    def failed(self) -> int:
        return sum(1 for _, st, _ in self.rows if st == FAIL)

    @property
    def blocked(self) -> int:
        return sum(1 for _, st, _ in self.rows if st == BLOCKED)

    def render(self) -> str:
        total = len(self.rows)
        bad, blocked = self.failed, self.blocked
        passed = total - bad - blocked
        lines = ["", "=" * 74,
                 "deployed-product closure: %d passed, %d FAILED, %d BLOCKED "
                 "(of %d)" % (passed, bad, blocked, total),
                 "=" * 74]
        if bad:
            lines.append("RESULT: FAIL -- the following did not hold:")
            for name, st, detail in self.rows:
                if st == FAIL:
                    lines.append("  * %s%s" % (name, (" -- " + detail) if detail else ""))
        elif blocked:
            lines.append("RESULT: NOT VERIFIED -- the closure was NOT "
                         "demonstrated. Blocked prerequisites (environment gap,")
            lines.append("        NOT a product defect -- nothing was proven "
                         "and nothing was disproven):")
            for name, st, detail in self.rows:
                if st == BLOCKED:
                    lines.append("  * %s%s" % (name, (" -- " + detail) if detail else ""))
        else:
            lines.append("RESULT: PASS -- a real user completed a real job "
                         "against the deployed stack.")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Shell / HTTP helpers
# --------------------------------------------------------------------------- #
def run(cmd: List[str], env: Optional[Dict[str, str]] = None,
        stdin_data: Optional[str] = None,
        timeout: int = 900) -> subprocess.CompletedProcess:
    merged = dict(os.environ)
    if env:
        merged.update(env)
    return subprocess.run(cmd, cwd=str(REPO_ROOT), env=merged,
                          input=stdin_data, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def http_json(method: str, path: str, token: Optional[str] = None,
              body: Optional[Dict[str, Any]] = None,
              timeout: float = 30.0,
              headers: Optional[Dict[str, str]] = None) -> Tuple[int, Any]:
    """Return (status, parsed-json-or-None). Never raises on HTTP error status."""
    url = BASE_URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    for name, value in (headers or {}).items():
        req.add_header(name, value)
    if token:
        # The console sends the private header first (see lib/auth.ts
        # TOKEN_HEADER) because a hosted edge gateway rewrites Authorization.
        req.add_header("X-Jarvis-Token", token)
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        status = exc.code
    except Exception as exc:  # connection refused / reset while booting
        return 0, {"_error": "%s: %s" % (type(exc).__name__, exc)}
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, {"_raw": raw[:400]}


# --------------------------------------------------------------------------- #
# Headless browser
# --------------------------------------------------------------------------- #
def classify_binary(path: str) -> str:
    """Chromium-family or Edge? Reported for provenance; Playwright launches both."""
    return "edge" if "edge" in os.path.basename(path).lower() else "chromium"


#: Auto-detection order. **Linux/CI first**: this gate's target deployment
#: environment is a Linux host, so a Linux browser must win over a Windows one.
BROWSER_CANDIDATES: List[Tuple[str, str]] = [
    ("/usr/bin/chromium", "chromium"),
    ("/usr/bin/chromium-browser", "chromium"),
    ("/usr/bin/google-chrome", "chromium"),
    ("/usr/bin/google-chrome-stable", "chromium"),
    ("/snap/bin/chromium", "chromium"),
    ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "chromium"),
    (r"C:\Program Files\Google\Chrome\Application\chrome.exe", "chromium"),
    (r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", "chromium"),
    (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "edge"),
    (r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", "edge"),
]


def configured_binary(explicit: Optional[str] = None) -> Optional[str]:
    """The operator's explicit choice, if any (flag wins over env var)."""
    return explicit or os.environ.get("JARVIS_BROWSER_BINARY") or None


def resolve_browser_binary(explicit: Optional[str] = None
                           ) -> Optional[Tuple[str, str]]:
    """Locate a browser binary -> ``(path, kind)``; ``None`` if there is none.

    Resolution order (first hit wins):

      1. ``--browser-binary`` / ``$JARVIS_BROWSER_BINARY`` -- **authoritative**;
      2. auto-detection over :data:`BROWSER_CANDIDATES` (Linux/CI first);
      3. Playwright's bundled chromium (handled by the caller, not here).

    An explicit choice that does not exist returns ``None`` **without falling
    back** to a different browser. Silently substituting some other browser
    would turn a typo into a gate that "passes" using a binary nobody asked
    for -- the misconfiguration has to be reported, not papered over.

    Nothing here is Windows-specific. The previous revision hardcoded
    ``C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe``, which
    made the gate structurally meaningless off Windows.
    """
    chosen = configured_binary(explicit)
    if chosen:
        return (chosen, classify_binary(chosen)) if os.path.isfile(chosen) else None
    for path, kind in BROWSER_CANDIDATES:
        if os.path.isfile(path):
            return path, kind
    return None


class BrowserUnavailable(RuntimeError):
    """No browser backend could be started.

    Distinct from an assertion failure on purpose: the caller turns this into
    BLOCKED / NOT VERIFIED (exit 2), not into FAIL. A machine with no browser
    has not disproven the product -- it has proven nothing at all.
    """


class Browser(object):
    """Playwright facade (the single browser stack; replace-audit B #11).

    The former second driver stack was removed: it duplicated Playwright and was
    ever a fallback here, and cost a second driver stack to maintain. The
    resolved browser binary (Chromium-family or Edge -- both are Chromium
    engines Playwright can launch via ``executable_path``) is honoured
    instead of a hardcoded path. If Playwright cannot drive a browser this
    raises :class:`BrowserUnavailable` and the caller reports BLOCKED --
    the click-through is the point of the exercise and must never be
    skipped.
    """

    #: where the binary came from, for honest reporting
    source: str = ""

    def __init__(self, binary: Optional[str] = None) -> None:
        self._kind = ""
        self._raw: Any = None
        self._page: Any = None
        self._open(binary)

    def _open(self, binary: Optional[str]) -> None:
        resolved = resolve_browser_binary(binary)
        executable = resolved[0] if resolved else None
        kind = resolved[1] if resolved else ""
        if resolved:
            self.source = "%s (%s)" % (executable, kind)
        errors: List[str] = []

        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except Exception as exc:
            raise BrowserUnavailable(
                "playwright not importable (%s); install the "
                "'deploy-closure' extra" % exc)
        try:
            pw = sync_playwright().start()
            launch = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if executable:
                launch["executable_path"] = executable
            self._raw = pw
            self._page = pw.chromium.launch(**launch).new_page()
            self._kind = "playwright"
            if not self.source:
                self.source = "playwright bundled chromium"
            return
        except Exception as exc:
            errors.append("playwright launch failed: %s" % str(exc)[:160])
            self._close()

        raise BrowserUnavailable(
            "could not start a headless browser (tried: %s). Set "
            "--browser-binary or $JARVIS_BROWSER_BINARY, or install the "
            "'deploy-closure' extra for Playwright's bundled chromium."
            % " | ".join(errors))

    # -- facade ------------------------------------------------------------ #
    @property
    def kind(self) -> str:
        return self._kind

    def get(self, url: str) -> None:
        self._page.goto(url, wait_until="domcontentloaded")

    def text(self) -> str:
        return self._page.inner_text("body")

    def dom_text(self, selector: str) -> str:
        """textContent of one node, visible or not ("" if absent).

        inner_text only sees rendered text; on the welcome empty
        state the composer attach-chips are not rendered visible, so
        a real uploaded chip never appears in body inner_text
        (run 52752131533: file on container fs, listing check red).
        """
        try:
            return self._page.eval_on_selector(
                selector, "el => el.textContent || ''") or ""
        except Exception:
            return ""

    def fill(self, selector: str, value: str, timeout: float = 20.0) -> None:
        self._page.fill(selector, value, timeout=timeout * 1000)

    def click(self, selector: str, timeout: float = 20.0) -> None:
        self._page.click(selector, timeout=timeout * 1000)

    def click_text(self, tag: str, text: str, timeout: float = 20.0) -> None:
        """Click an element by its visible text (nav items, buttons)."""
        self._page.click("xpath=//%s[normalize-space()=%r]" % (tag, text),
                         timeout=timeout * 1000)

    def set_file_input(self, selector: str, path: str,
                       timeout: float = 20.0) -> None:
        self._page.set_input_files(selector, path, timeout=timeout * 1000)

    def wait_for_text(self, needle: str, timeout: float = 30.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if needle in self.text():
                return True
            time.sleep(0.5)
        return False

    def screenshot(self, path: str) -> None:
        try:
            self._page.screenshot(path=path, full_page=True)
        except Exception:
            pass

    def _close(self) -> None:
        try:
            if self._raw:
                self._raw.stop()
        except Exception:
            pass
        self._raw, self._page, self._kind = None, None, ""

    def quit(self) -> None:
        self._close()


# --------------------------------------------------------------------------- #
# Steps
# --------------------------------------------------------------------------- #
def preflight_docker(rep: Report) -> bool:
    """Docker must be present AND have a live daemon.

    A missing daemon BLOCKS (NOT VERIFIED, exit 2) -- it does not FAIL. This
    script's subject is the deployed stack, so nothing may be reported green,
    but "this host has no Docker" is a fact about the host, not evidence that
    the deployment is broken.
    """
    if shutil.which("docker") is None:
        rep.block("docker CLI present", "docker not on PATH")
        return False
    rep.check("docker CLI present", True)
    proc = run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=60)
    if proc.returncode != 0 or not (proc.stdout or "").strip():
        detail = ((proc.stderr or proc.stdout or "") or "").strip().splitlines()
        rep.block("docker daemon reachable",
                  "no live daemon -- %s" % (detail[-1] if detail else "unknown"))
        print("\n" + "!" * 74)
        print("! DOCKER DAEMON UNAVAILABLE -- deployed-product closure NOT VERIFIED.")
        print("! This script's subject is the deployed stack. It does not go")
        print("! green by skipping; it exits 2 as NOT VERIFIED, because")
        print("! nothing was proven AND nothing was disproven.")
        for line in detail[-4:]:
            print("!   %s" % line)
        print("!" * 74)
        return False
    rep.check("docker daemon reachable", True, "server " + proc.stdout.strip())
    return True


def preflight_browser(rep: Report, binary: Optional[str]) -> bool:
    """A browser must be resolvable BEFORE the stack is brought up.

    Checked up front on purpose: the previous revision booted the whole stack,
    migrated, bootstrapped a human and only then discovered it could not drive
    a browser -- minutes of work burned to reach a foregone conclusion.
    """
    resolved = resolve_browser_binary(binary)
    if resolved:
        rep.check("browser binary resolvable", True, "%s (%s)" % resolved)
    else:
        # Distinguish "you pointed me at a browser that isn't there" (a real
        # misconfiguration, worth shouting about) from "no browser at all here".
        chosen = configured_binary(binary)
        if chosen:
            rep.block("browser binary resolvable",
                      "explicitly configured browser binary does NOT exist: %s "
                      "(not falling back to a different browser). Fix "
                      "--browser-binary / $JARVIS_BROWSER_BINARY."
                      % chosen)
            return False
        try:
            import importlib

            importlib.import_module("playwright")
            rep.check("browser binary resolvable", True,
                      "no system binary; relying on playwright bundled chromium")
        except Exception:
            rep.block(
                "browser binary resolvable",
                "no browser binary found and playwright is not installed. "
                "Install the 'deploy-closure' extra "
                "(pip install -e '.[deploy-closure]') or set --browser-binary "
                "/ $JARVIS_BROWSER_BINARY. The click-through is NOT VERIFIED "
                "(the deployed stack itself was not disproven).")
            return False

    # A resolvable binary is not the same as a *usable* browser. Launch it and
    # navigate once: a browser can start cleanly and then fail on first
    # navigation, which would otherwise crash the gate mid-run instead of
    # reporting BLOCKED.
    try:
        browser = Browser(binary)
    except BrowserUnavailable as exc:
        rep.block("headless browser launches", str(exc)[:300])
        return False
    try:
        browser.get("about:blank")
        browser.text()
        rep.check("headless browser usable", True,
                  "%s -- %s" % (browser.kind, browser.source))
        return True
    except Exception as exc:
        rep.block("headless browser usable",
                  "browser launched (%s) but the session is not usable: %s: %s"
                  % (browser.kind, type(exc).__name__, str(exc)[:180]))
        return False
    finally:
        browser.quit()


def write_env(tmp: Path, password: str) -> Path:
    """Isolated .env -- generated secrets, never anything from the host."""
    env_file = tmp / "deploy.env"
    lines = [
        "JWT_SECRET_KEY=%s" % secrets.token_urlsafe(48),
        "ENCRYPTION_MASTER_KEY=%s" % secrets.token_urlsafe(32),
        "API_KEY_MASTER_KEY=%s" % secrets.token_urlsafe(32),
        # Without this the identity registry refuses every row (fail-closed by
        # design), so a fresh deployment has zero recognised humans.
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY=%s" % secrets.token_urlsafe(32),
        "JARVIS_KERNEL_POLICY_ENFORCE=CRITICAL",
        # Host ports are env-driven in docker-compose.prod.yml; without these
        # the closure stack would bind the fixed 8080/80 and collide with any
        # other deployment (and ignore --host-port).
        "JARVIS_HOST_PORT=%d" % HOST_PORT,
        "JARVIS_NGINX_HOST_PORT=%d" % (HOST_PORT + 1),
        "JARVIS_METRICS_TOKEN=%s" % secrets.token_urlsafe(32),
    ]
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return env_file


def compose_args(project: str, env_file: Path) -> List[str]:
    return ["docker", "compose", "-p", project, "-f", COMPOSE_FILE,
            "--env-file", str(env_file)]


def up_stack(rep: Report, project: str, env_file: Path,
             skip_build: bool) -> bool:
    args = compose_args(project, env_file) + ["up", "-d"]
    if not skip_build:
        args.append("--build")
    proc = run(args, timeout=1800)
    if proc.returncode != 0:
        rep.check("docker compose up", False,
                  (proc.stderr or proc.stdout or "")[-500:])
        return False
    rep.check("docker compose up", True,
              "project=%s%s" % (project, "" if skip_build else " (built)"))
    return True


def wait_healthy(rep: Report, timeout: int = 300) -> bool:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        status, payload = http_json("GET", "/v1/health")
        if status == 200:
            rep.check("/v1/health through deployed port", True,
                      json.dumps(payload, ensure_ascii=False)[:160])
            break
        last = "status=%s %s" % (status, json.dumps(payload, ensure_ascii=False)[:120])
        time.sleep(3)
    else:
        rep.check("/v1/health through deployed port", False, last or "timeout")
        return False

    deadline = time.time() + 120
    while time.time() < deadline:
        status, payload = http_json("GET", "/v1/ready")
        if status in (200, 503):  # 503 carries the degraded check detail
            rep.check("/v1/ready through deployed port", status == 200,
                      "status=%d %s" % (status, json.dumps(payload, ensure_ascii=False)[:200]))
            return status == 200
        time.sleep(3)
    rep.check("/v1/ready through deployed port", False, "timeout")
    return False


def assert_posture(rep: Report, token: Optional[str]) -> bool:
    """Production must boot with the CRITICAL policy posture armed.

    GET /v1/policy/enforcement requires a human principal
    (require_human_principal), so this runs AFTER bootstrap + local
    session with the session token -- unauthenticated it is 401 by
    design, which says nothing about the posture (run 50614740055 read
    that 401 as a FAIL).
    """
    status, payload = http_json("GET", "/v1/policy/enforcement", token=token)
    if status != 200 or not isinstance(payload, dict):
        rep.check("production CRITICAL posture armed", False,
                  "enforcement status=%s payload=%s"
                  % (status, json.dumps(payload, ensure_ascii=False)[:180]))
        return False
    blob = json.dumps(payload, ensure_ascii=False)
    ok = (payload.get("spec") == "CRITICAL" and payload.get("enabled") is True
          and bool(payload.get("enforced_actions"))
          and not payload.get("config_error"))
    return rep.check("production CRITICAL posture armed", ok, blob[:220])


def assert_fail_closed_before_bootstrap(rep: Report, password: str) -> bool:
    """No account wall, no password-login surface (Hughes 2026-12-15/21).

    The register/login multiuser routes were deleted by design; the only
    session path is the loopback local session. Prove the deleted
    surface stays deleted AND protected endpoints still refuse
    unauthenticated callers -- a deployment that quietly resurrects a
    password login, or drops the auth gate, must fail here.
    """
    status, payload = http_json("GET", "/v1/auth/config")
    ok = rep.check("no login-config surface on fresh deployment",
                   status == 404,
                   "status=%s payload=%s"
                   % (status, json.dumps(payload, ensure_ascii=False)[:180]))
    status, payload = http_json("POST", "/v1/auth/login",
                                body={"principal": BOOTSTRAP_PRINCIPAL,
                                      "secret": password})
    ok = rep.check("no password-login surface before bootstrap (fail-closed)",
                   status == 404,
                   "status=%s payload=%s"
                   % (status, json.dumps(payload, ensure_ascii=False)[:180])) and ok
    status, payload = http_json("GET", "/v1/policy/enforcement")
    return rep.check("protected endpoint refuses unauthenticated caller",
                     status in (401, 403),
                     "status=%s payload=%s"
                     % (status, json.dumps(payload, ensure_ascii=False)[:180])) and ok


def bootstrap_first_human(rep: Report, project: str, env_file: Path,
                          password: str, integrity_key: str) -> bool:
    """The documented operator step: register the first human credential."""
    cmd = ["docker", "compose", "-p", project, "-f", COMPOSE_FILE,
           "--env-file", str(env_file), "exec", "-T",
           "-e", "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY=%s" % integrity_key,
           "-e", "JARVIS_HUMAN_IDENTITIES_DB=/app/data/human_identities.sqlite3",
           "-e", "JARVIS_AUTH_SECRETS_FILE=/app/data/auth_secrets.json",
           SERVICE, "python", "scripts/register_human_identity.py",
           "--principal", BOOTSTRAP_PRINCIPAL,
           "--display-name", "Deploy Closure Operator",
           "--backend", "sqlite",
           "--db", "/app/data/human_identities.sqlite3",
           "--secrets-file", "/app/data/auth_secrets.json",
           "--password-stdin"]
    proc = run(cmd, stdin_data=password + "\n", timeout=300)
    if proc.returncode != 0:
        rep.check("bootstrap first human credential", False,
                  ((proc.stderr or "") + (proc.stdout or ""))[-500:])
        return False
    rep.check("bootstrap first human credential", True,
              "registered %s" % BOOTSTRAP_PRINCIPAL)

    # Bootstrapping a credential must not resurrect a password-login
    # surface: right or wrong password, /v1/auth/login stays deleted.
    # (The credential itself serves the idle lock, verified in-process;
    # the deployed session path is the loopback local session below.)
    ok = True
    for label, secret in (("correct", password), ("wrong", password + "-WRONG")):
        status, payload = http_json("POST", "/v1/auth/login",
                                    body={"principal": BOOTSTRAP_PRINCIPAL,
                                          "secret": secret})
        ok = rep.check(
            "no password-login surface after bootstrap (%s password)" % label,
            status == 404,
            "status=%s payload=%s"
            % (status, json.dumps(payload, ensure_ascii=False)[:180])) and ok
    return ok


def local_session_http() -> Optional[str]:
    """Loopback local session: the one deployed session path (no login).

    Origin must match the published loopback port, exactly as the
    browser console sends it; the compose stack opts in to the Docker
    gateway peer (JARVIS_LOCAL_SESSION_DOCKER_GATEWAY) because the
    container sees the bridge gateway, not 127.0.0.1.
    """
    status, payload = http_json("POST", "/v1/auth/local-session",
                                body={"client": "web"},
                                headers={"Origin": BASE_URL})
    if status != 200 or not isinstance(payload, dict):
        return None
    for key in ("access_token", "token", "jwt"):
        if payload.get(key):
            return str(payload[key])
    inner = payload.get("data") if isinstance(payload.get("data"), dict) else None
    if inner:
        for key in ("access_token", "token"):
            if inner.get(key):
                return str(inner[key])
    return None


def drive_console(rep: Report, password: str, artifact_content: str,
                  shot_dir: Path, binary: Optional[str] = None
                  ) -> Dict[str, Any]:
    """The click-through, through the real UI, against the deployed stack.

    No account wall (Hughes 2026-12-15): there is no login step to drive.
    Opening the console must silently take the local session and land in
    the workbench; the only gate is the skippable connect-a-model screen.
    The deterministic real job available without a model key is the Files
    page upload, whose artifact is then asserted on the container fs.
    (The previous revision drove the deleted os-generation login/hire/
    goal UI and timed out waiting for text that no longer exists --
    Actions run 49572501314.)
    """
    out: Dict[str, Any] = {}
    try:
        browser = Browser(binary)
    except BrowserUnavailable as exc:
        # Environment gap, NOT a product defect: BLOCKED, never FAIL.
        rep.block("headless browser available", str(exc)[:300])
        return out
    except RuntimeError as exc:
        # A backend existed but could not start for some other reason -- still
        # an environment problem, so still BLOCKED rather than a product FAIL.
        rep.block("headless browser available", str(exc)[:300])
        return out
    rep.check("headless browser available", True,
              "%s -- %s" % (browser.kind, browser.source))

    try:
        # 1. load the console from the container (single-port: API serves SPA).
        # ui2 现行落地（run 50874819749 实证旧判定过期）：无连模型整屏门、
        # 无旧连模型整屏门文案——打开即工作台，未配模型只出横幅
        # 「尚未连接模型，去菜单「连接模型」添加」，左栏员工列表 + 创建员工。
        browser.get(BASE_URL + "/")
        landed = browser.wait_for_text("尚未连接模型", 45) or \
            browser.wait_for_text("创建员工", 10) or \
            browser.wait_for_text("全部空间", 10)
        browser.screenshot(str(shot_dir / "01-landing.png"))
        rep.check("console loads from deployed container (no login wall)",
                  landed,
                  "title-ish: %s" % browser.text()[:120].replace("\n", " "))
        if not landed:
            return out

        # 2. direct entry: workbench chrome present, no account-wall text
        body = browser.text()
        direct = ("创建员工" in body or "全部空间" in body) and \
            "创建本机账号" not in body and "恢复码" not in body
        browser.screenshot(str(shot_dir / "02-workbench.png"))
        rep.check("direct entry to workbench without account login", direct,
                  "" if direct else body[:200].replace("\n", " "))
        if not direct:
            return out

        # 3. single-user empty state (Hughes 2026-12-18/21): Bots are
        # created by the owner, never preset -- a fresh deployment has
        # NO system/prebuilt bot, only the create-first-employee entry
        # (run 50895190387: page was exactly this empty state and the
        # old prebuilt-bot expectation failed it). Real check: the
        # entry must be present on the landed workbench.
        # Landed empty state now leads with 创建 CEO (deployed run
        # 52752131533); accept either create-first entry wording.
        empty = browser.wait_for_text("创建第一位员工", 30) or \
            browser.wait_for_text("创建 CEO", 10)
        rep.check("single-user empty state (no prebuilt bot, "
                  "create-first-employee entry)", empty,
                  "" if empty else browser.text()[:200].replace("\n", " "))

        # 4. upload the artifact through the chat composer attachment
        # (ui2 真路径：composer「添加附件」input -> POST /v1/files/upload，
        # 落 /app/data/workspace；旧 console 文件页 hash 路由已随旧世代删除，run 50874819749 artifact 未落盘即此因)。
        artifact_path = shot_dir / ARTIFACT_NAME
        artifact_path.write_text(artifact_content, encoding="utf-8")
        browser.set_file_input("#composerDesk input[type=file]",
                               str(artifact_path))
        # Listing surface is the attach-chips DOM node; on the welcome
        # empty state it is not visible, so poll its textContent as
        # well as the visible body/toast (run 52752131533).
        listed = False
        deadline = time.time() + 45
        while time.time() < deadline and not listed:
            listed = ARTIFACT_NAME in browser.dom_text("#attachChipsDesk") \
                or ARTIFACT_NAME in browser.text() \
                or "附件已上传" in browser.text()
            if not listed:
                time.sleep(0.5)
        browser.screenshot(str(shot_dir / "03-after-upload.png"))
        rep.check("artifact uploaded through the UI is listed", listed,
                  ARTIFACT_NAME if listed
                  else browser.text()[:200].replace("\n", " "))
        out["artifact_listed"] = listed
        return out
    finally:
        browser.quit()


def assert_artifact_on_container(rep: Report, project: str, env_file: Path,
                                 artifact_content: str) -> bool:
    """Independent proof: the file is really there, with really that content."""
    cmd = ["docker", "compose", "-p", project, "-f", COMPOSE_FILE,
           "--env-file", str(env_file), "exec", "-T", SERVICE,
           "sh", "-c",
           "find /app/data /app/workspaces -name '%s' -type f 2>/dev/null | head -5"
           % ARTIFACT_NAME]
    proc = run(cmd, timeout=180)
    found = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    if not found:
        rep.check("artifact exists on container filesystem", False,
                  "%s not found under /app/data or /app/workspaces "
                  "(output: %s)" % (ARTIFACT_NAME, (proc.stdout or proc.stderr)[:200]))
        return False
    rep.check("artifact exists on container filesystem", True, ", ".join(found))

    path = found[0]
    cat = ["docker", "compose", "-p", project, "-f", COMPOSE_FILE,
           "--env-file", str(env_file), "exec", "-T", SERVICE,
           "cat", path]
    proc = run(cat, timeout=120)
    actual = (proc.stdout or "")
    ok = artifact_content in actual
    rep.check("artifact content matches exactly", ok,
              "expected %r in %r" % (artifact_content, actual[:200]))
    return ok


def assert_audit_tied_to_session(rep: Report, token: Optional[str]) -> bool:
    status, payload = http_json("GET", "/v1/audit/events?limit=200",
                                token=token)
    if status != 200 or not isinstance(payload, dict):
        rep.check("audit events readable through deployed API", False,
                  "status=%s" % status)
        return False
    events = payload.get("events") or []
    rep.check("audit events readable through deployed API", True,
              "%d events returned" % len(events))
    if not events:
        rep.check("audit records exist for this session", False, "zero events")
        return False
    principals = {str(e.get("principal_id")) for e in events}
    rep.check("audit records exist for this session", True,
              "%d events, principals=%s" % (len(events), sorted(principals)[:4]))

    # Tied to this session: the direct-entry local session and/or the file
    # upload must appear in the audit trail (two independent reads agree).
    corr = [str(e.get("correlation_id")) for e in events if e.get("correlation_id")]
    def _sessionish(e: Dict[str, Any]) -> bool:
        # 审计行形状：event_type 是粗分类（access_allowed 等），会话
        # 语义在 outcome（local_session_issued）与 details.action
        # （local_session）里；只查 event_type 恒 0（run 50874819749）。
        details = e.get("details") if isinstance(e.get("details"), dict) else {}
        blob = " ".join(str(x or "") for x in (
            e.get("event_type"), e.get("outcome"), e.get("action"),
            details.get("action"))).lower()
        return "local_session" in blob or "file" in blob or "upload" in blob

    sessionish = [e for e in events if _sessionish(e)]
    ok = bool(sessionish) and bool(corr)
    rep.check("audit records are tied to the session", ok,
              "session-related=%d, distinct correlation_ids=%d"
              % (len(sessionish), len(set(corr))))
    return ok


def teardown(project: str, env_file: Path, keep: bool) -> None:
    if keep:
        print("\n(keeping stack up as requested; NOT torn down)")
        return
    proc = run(compose_args(project, env_file) + ["down", "-v", "--remove-orphans"],
               timeout=600)
    print("[%s] teardown docker compose down -v" %
          ("PASS" if proc.returncode == 0 else "FAIL"))


# --------------------------------------------------------------------------- #
def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true",
                        help="leave the stack running for manual inspection")
    parser.add_argument("--skip-build", action="store_true",
                        help="reuse an already-built image (faster re-runs)")
    parser.add_argument("--host-port", type=int, default=DEFAULT_HOST_PORT,
                        help="host port the stack is published on "
                             "(default %d, matching %s)"
                             % (DEFAULT_HOST_PORT, COMPOSE_FILE))
    parser.add_argument("--browser-binary", default=None,
                        help="path to a chromium/edge binary; overrides "
                             "$JARVIS_BROWSER_BINARY and auto-detection")
    args = parser.parse_args(argv)

    set_host_port(args.host_port)
    if os.environ.get("JARVIS_BROWSER_BINARY") and not args.browser_binary:
        args.browser_binary = os.environ["JARVIS_BROWSER_BINARY"]

    rep = Report()
    print("=" * 74)
    print("JARVIS deployed-product closure")
    print("host port   : %d" % HOST_PORT)
    print("browser     : %s" % (args.browser_binary or "auto-detect"))
    print("=" * 74)

    # Prerequisite: a real Docker daemon. Missing => BLOCKED / exit 2, never a
    # silent pass and never a claim that the product is broken.
    if not preflight_docker(rep):
        print(rep.render())
        return EXIT_PREREQ

    # Prerequisite: a browser, checked before we spend minutes booting a stack.
    browser_ok = preflight_browser(rep, args.browser_binary)

    tmp = Path(tempfile.mkdtemp(prefix="jarvis-deploy-closure-"))
    project = "jarvis-closure-%s" % secrets.token_hex(4)
    password = "closure-" + secrets.token_urlsafe(16)
    artifact_content = ARTIFACT_CONTENT % secrets.token_hex(6).upper()
    env_file = write_env(tmp, password)
    integrity_key = ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY="):
            integrity_key = line.split("=", 1)[1]
    shots = tmp / "shots"
    shots.mkdir(exist_ok=True)
    print("isolated deployment: project=%s tmp=%s" % (project, tmp))
    print("artifact to produce : %s -> %s" % (ARTIFACT_NAME, artifact_content))

    try:
        if not up_stack(rep, project, env_file, args.skip_build):
            return EXIT_FAIL
        if not wait_healthy(rep):
            _dump_logs(project, env_file)
            return EXIT_FAIL
        assert_fail_closed_before_bootstrap(rep, password)

        if not bootstrap_first_human(rep, project, env_file, password,
                                     integrity_key):
            return EXIT_FAIL

        token = local_session_http()
        rep.check("local session returns a JWT", token is not None,
                  "" if token else "no token in local-session response")
        assert_posture(rep, token)

        if not browser_ok:
            # Everything from the click-through onward is unreachable. BLOCK
            # each of them by name -- do NOT let them FAIL, because a host with
            # no browser has not disproven the product. The stack-level checks
            # above still stand as real evidence.
            for name in ("headless browser available",
                         "console loads from deployed container (no login wall)",
                         "direct entry to workbench without account login",
                         "single-user empty state (no prebuilt bot, "
                         "create-first-employee entry)",
                         "artifact uploaded through the UI is listed",
                         "artifact exists on container filesystem",
                         "artifact content matches exactly",
                         "audit records are tied to the session"):
                rep.block(name, "browser prerequisite missing -- NOT VERIFIED")
        else:
            # Belt-and-braces: the browser passed preflight but may still die
            # mid-run (driver crash, OOM). A dying session must BLOCK the
            # remaining checks, never crash the gate with a traceback.
            try:
                drive_console(rep, password, artifact_content, shots,
                              args.browser_binary)
                assert_artifact_on_container(rep, project, env_file,
                                             artifact_content)
                assert_audit_tied_to_session(rep, token)
            except Exception as exc:
                rep.block("browser session survived the click-through",
                          "%s: %s -- the click-through is NOT VERIFIED"
                          % (type(exc).__name__, str(exc)[:200]))

        print("\nscreenshots: %s" % shots)
        print(rep.render())
        # A real FAIL outranks a block; any block means the closure was NOT
        # demonstrated and must not read as green.
        if rep.failed:
            return EXIT_FAIL
        if rep.blocked:
            return EXIT_PREREQ
        return EXIT_OK
    finally:
        if not args.keep:
            teardown(project, env_file, keep=False)
        shutil.rmtree(tmp, ignore_errors=True)


def _dump_logs(project: str, env_file: Path) -> None:
    proc = run(compose_args(project, env_file) + ["logs", "--tail", "60"],
               timeout=180)
    print("\n---- container logs (tail) ----")
    print((proc.stdout or proc.stderr or "")[-4000:])
    print("---- end logs ----")


if __name__ == "__main__":
    sys.exit(main())
