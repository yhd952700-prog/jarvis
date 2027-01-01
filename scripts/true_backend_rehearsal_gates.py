#!/usr/bin/env python3
"""True-backend rehearsal gates: one command, no formal switch.

Scheduler task reliability-29536739. Runs the existing cutover
rehearsal tool (scripts/backend_cutover_rehearsal.py, sole gate
authority -- nothing re-judged here) as one evidence list:

  formal-untouched -> preflight -> pin -> backup/restore drill
  -> gate-pre -> isolated boot -> gate-post/verify -> teardown
  -> formal-untouched again

Safety shape, fail-closed:
- Rehearsal port must not be a formal port (8080 workbench /
  19052 resident) and host must be loopback; refusal is exit 2
  before anything starts.
- The isolated gateway boots with a minimal recipe environment
  (ambient shadow env cannot ride in), its own temp data dir and
  instance lock, JARVIS_PORT_AUTO_SWITCH=off so it can never step
  onto another port. It is killed by process group afterwards
  and the rehearsal port must be bindable again.
- Formal ports are only bind-probed (never connected to, never
  signalled): occupied-before must equal occupied-after.
- switch_performed is always False. A red gate is reported red;
  exit 0 only when every gate passes. --no-boot is explicitly
  incomplete (gate-post NOT_VERIFIED), never a pass.

Run with the candidate venv python so preflight imports and the
booted gateway use the same interpreter that would cut over:
  <venv>/bin/python scripts/true_backend_rehearsal_gates.py \
      --repo . --port 19199 --workdir /tmp/rehearsal-29536739
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FORMAL_PORTS = frozenset({8080, 19052})
LOOPBACK_HOSTS = {"127.0.0.1": "127.0.0.1", "::1": "::1",
                  "localhost": "127.0.0.1"}


def _load_rehearsal():
    path = Path(__file__).resolve().parent / \
        "backend_cutover_rehearsal.py"
    spec = importlib.util.spec_from_file_location(
        "backend_cutover_rehearsal", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def refuse_reason(host: str, port: int) -> str | None:
    """None when the rehearsal target is safe to boot."""
    if host not in LOOPBACK_HOSTS:
        return f"host {host!r} is not loopback; rehearsal refused"
    if port in FORMAL_PORTS:
        return (f"port {port} is a formal port "
                f"{sorted(FORMAL_PORTS)}; rehearsal refused, "
                "formal gateway is never the rehearsal target")
    if not 1024 <= port <= 65535:
        return f"port {port} outside 1024..65535; refused"
    return None


def recipe_env(base_env: dict, data_dir: Path, host: str,
               port: int) -> dict:
    """Minimal cutover-recipe environment.

    Only PATH/HOME/LANG/TZ are inherited: ambient shadow env
    (mock/demo/armed switches) cannot ride into the rehearsal
    boot, and preflight judges exactly this shape.
    """
    env = {k: base_env[k] for k in ("PATH", "HOME", "LANG", "TZ")
           if base_env.get(k)}
    env.update({
        "HOST": host,
        "PORT": str(port),
        "JARVIS_LAZY_ROUTES": "true",
        "JARVIS_PORT_AUTO_SWITCH": "off",
        "JARVIS_REMOTE_MODE": "off",
        "JARVIS_TRUSTED_LAUNCH": "1",
        "JARVIS_DATA_DIR": str(data_dir),
        "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
        "JARVIS_EXECUTOR_FENCE": "on",
        "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
        "JARVIS_POSTURE_STRICT": "1",
        # Strict posture refuses to boot when no posture alias
        # is set (PostureUndeterminable, first rehearsal run
        # rc=1 at 8s): the recipe must declare production
        # explicitly, which preflight's alias check allows.
        "JARVIS_ENV": "production",
        "AUDIT_DB_PATH": str(data_dir / "audit_store.db"),
    })
    return env


def port_occupied(host: str, port: int) -> bool:
    """Bind-probe only: never connects to the listener."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    # Same semantics as uvicorn's bind (cutover-next7 lesson):
    # without SO_REUSEADDR a TIME_WAIT socket left by the torn
    # down rehearsal gateway reads as still occupied; a live
    # listener still refuses the bind.
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        if family == socket.AF_INET6:
            sock.bind((host, port, 0, 0))
        else:
            sock.bind((host, port))
        return False
    except OSError:
        return True
    finally:
        sock.close()


def verdict(gates: dict) -> bool:
    """Overall pass only when every gate ran and passed."""
    return bool(gates) and all(
        gate.get("pass") is True for gate in gates.values())


def _gate(reasons: list, **extra) -> dict:
    return {"pass": not reasons, "reasons": list(reasons), **extra}


def _http_status(url: str, timeout: float = 30.0) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            resp.read(1024)
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:
        return 0


def backup_restore_drill(rehearsal, workdir: Path,
                         commit: str) -> dict:
    """Backup+restore mechanics on a synthetic marker.

    Honest scope: this proves archive/restore/hash mechanics,
    not a backup of Hughes's real data (that happens at formal
    cutover against the real data dir, still owed).
    """
    source = workdir / "data"
    source.mkdir(parents=True, exist_ok=True)
    marker = source / "rehearsal-marker.txt"
    marker.write_text(f"rehearsal commit={commit}\n",
                      encoding="utf-8")
    archive = workdir / "rehearsal-backup.tgz"
    restored = workdir / "restored"
    try:
        sha = rehearsal.create_backup(source, archive)
        rehearsal.restore_backup(archive, restored, sha)
        restored_marker = restored / "rehearsal-marker.txt"
        def _digest(path):
            with path.open("rb") as handle:
                return hashlib.file_digest(handle, "sha256").hexdigest()

        match = restored_marker.is_file() and \
            _digest(restored_marker) == _digest(marker)
        reasons = [] if match else ["restored marker hash mismatch"]
        return _gate(reasons, archive_sha256=sha,
                     marker_hash_match=match,
                     scope="synthetic marker; real-data backup "
                           "NOT_VERIFIED, owed at formal cutover")
    except Exception as exc:
        return _gate([f"{type(exc).__name__}: {exc}"],
                     scope="synthetic marker; real-data backup "
                           "NOT_VERIFIED, owed at formal cutover")


def seed_rehearsal_app_env(data_dir: Path) -> dict:
    """Seed the isolated data dir's config/app.env.

    Production posture refuses an ephemeral JWT signing key,
    and preflight refuses an ambient JARVIS_JWT_SECRET (the
    formal recipe must not re-key sessions). The launcher
    resolves data/config/app.env itself; the rehearsal does
    the same with a fresh rehearsal-only secret in its own
    isolated data dir. The value is never logged or put in
    evidence; the recipe env judged by gate-pre stays clean.
    """
    config = data_dir / "config"
    config.mkdir(parents=True, exist_ok=True)
    app_env = config / "app.env"
    value = secrets.token_urlsafe(48)
    fd = os.open(app_env, os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(f"JARVIS_JWT_SECRET={value}\n")
    return {"JARVIS_JWT_SECRET": value}


def boot_and_gate_post(rehearsal, repo: Path, env: dict,
                       host: str, port: int, commit: str,
                       workdir: Path, timeout: float) -> dict:
    base = f"http://{host}:{port}"
    log_path = workdir / "rehearsal-gateway.log"
    started = time.monotonic()
    boot_env = dict(env)
    boot_env.update(seed_rehearsal_app_env(
        Path(env["JARVIS_DATA_DIR"])))
    with log_path.open("wb") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "src.gateway"], cwd=repo,
            env=boot_env, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True)
    health_status, payload = 0, {}
    try:
        deadline = started + timeout
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            health_status, payload = rehearsal.fetch_health(
                base, timeout=10.0)
            if health_status and \
                    payload.get("routes_loading") is False:
                break
            time.sleep(2.0)
        boot_seconds = round(time.monotonic() - started, 1)
        if proc.poll() is not None:
            return _gate(
                [f"isolated gateway exited rc={proc.returncode} "
                 f"before routes settled; see {log_path.name}"],
                boot_seconds=boot_seconds)
        root_status, root_bytes, catalog_status = \
            rehearsal.fetch_verify(base, timeout=60.0)
        reasons = rehearsal.assess_gate_post(
            health_status, payload, commit,
            root_status, root_bytes, catalog_status)
        return _gate(
            reasons, boot_seconds=boot_seconds,
            health_status=health_status,
            health_payload_status=payload.get("status"),
            health_commit=payload.get("commit"),
            routes_loading=payload.get("routes_loading"),
            routes_failed=payload.get("routes_failed"),
            root_status=root_status, root_bytes=root_bytes,
            catalog_status=catalog_status,
            ready_status=_http_status(base + "/v1/ready"),
            startup_status=_http_status(base + "/v1/startup"))
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                proc.terminate()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    proc.kill()
                proc.wait(timeout=30)


def run(args) -> tuple[dict, int]:
    rehearsal = _load_rehearsal()
    repo = Path(args.repo).resolve()
    workdir = Path(args.workdir).resolve()
    host = LOOPBACK_HOSTS.get(args.host, args.host)
    refusal = refuse_reason(args.host, args.port)
    evidence: dict = {
        "task": "reliability-29536739",
        "title": "True-backend rehearsal gates (no formal switch)",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "repo": str(repo), "host": host, "port": args.port,
        "switch_performed": False,
        "python": sys.executable,
    }
    if refusal:
        evidence.update({"refused": refusal, "gates": {},
                         "overall_pass": False})
        return evidence, 2
    workdir.mkdir(parents=True, exist_ok=True)
    data_dir = workdir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    commit = args.expected_commit or rehearsal.git_head(repo)
    requirements = Path(args.requirements) if args.requirements \
        else repo / "requirements.txt"
    req_sha = args.expected_requirements_sha256 or (
        rehearsal.sha256_file(requirements)
        if requirements.is_file() else "")
    env = recipe_env(os.environ, data_dir, host, args.port)
    evidence.update({
        "commit": commit,
        "requirements_sha256": req_sha,
        "requirements_sha_source": "operator pin"
        if args.expected_requirements_sha256 else
        "computed from tree (not an external pin)",
        "recipe_env_keys": sorted(env),
        "jwt_secret_source": "seeded isolated "
        "data/config/app.env, rehearsal-only fresh secret, "
        "value never logged; recipe env stays preflight-clean",
    })
    gates: dict = {}
    formal_before = {str(p): port_occupied("127.0.0.1", p)
                     for p in sorted(FORMAL_PORTS)}
    rehearsal_free = not port_occupied(host, args.port)
    gates["formal_untouched_before"] = _gate(
        [] if rehearsal_free else
        [f"rehearsal port {args.port} already occupied"],
        formal_ports_occupied=formal_before,
        rehearsal_port_free=rehearsal_free)
    gates["preflight"] = _gate(rehearsal.assess_preflight(
        modules=rehearsal.effective_modules(None),
        port=args.port, env=env))
    dirty = rehearsal._dirty_or_sentinel(repo)
    sparse = rehearsal._entries_or_sentinel(
        rehearsal.repo_skip_worktree_entries(repo))
    ignored = rehearsal._entries_or_sentinel(
        rehearsal.repo_ignored_code_entries(repo))
    gates["pin"] = _gate(
        rehearsal.assess_pin(
            actual_commit=rehearsal.git_head(repo),
            expected_commit=commit, requirements=requirements,
            expected_sha256=req_sha, dirty_entries=dirty,
            sparse_entries=sparse, ignored_code_entries=ignored),
        dirty_entries=dirty, sparse_count=len(sparse),
        ignored_code_entries=ignored)
    gates["backup_restore"] = backup_restore_drill(
        rehearsal, workdir, commit)
    gates["gate_pre"] = _gate(rehearsal.assess_gate_pre(
        actual_commit=rehearsal.git_head(repo),
        expected_commit=commit, requirements=requirements,
        expected_sha256=req_sha, port=args.port, env=env,
        backup_archive=workdir / "rehearsal-backup.tgz",
        expected_backup_sha256=gates["backup_restore"].get(
            "archive_sha256"),
        dirty_entries=dirty, sparse_entries=sparse,
        ignored_code_entries=ignored))
    if args.no_boot:
        gates["gate_post"] = _gate(
            ["NOT_VERIFIED: --no-boot, isolated gateway not "
             "booted; rehearsal incomplete"])
    elif not rehearsal_free:
        gates["gate_post"] = _gate(
            ["NOT_VERIFIED: rehearsal port occupied, "
             "isolated gateway not booted"])
    else:
        gates["gate_post"] = boot_and_gate_post(
            rehearsal, repo, env, host, args.port, commit,
            workdir, args.boot_timeout)
    formal_after = {str(p): port_occupied("127.0.0.1", p)
                    for p in sorted(FORMAL_PORTS)}
    rehearsal_free_after = not port_occupied(host, args.port)
    teardown_reasons = []
    if formal_after != formal_before:
        teardown_reasons.append(
            f"formal port occupancy changed "
            f"{formal_before} -> {formal_after}")
    if not rehearsal_free_after:
        teardown_reasons.append(
            "rehearsal port still occupied after teardown")
    gates["formal_untouched_after"] = _gate(
        teardown_reasons, formal_ports_occupied=formal_after,
        rehearsal_port_free=rehearsal_free_after)
    evidence["gates"] = gates
    evidence["overall_pass"] = verdict(gates)
    evidence["finished_at"] = datetime.now(timezone.utc).isoformat()
    return evidence, 0 if evidence["overall_pass"] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=19199)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--expected-commit")
    parser.add_argument("--requirements")
    parser.add_argument("--expected-requirements-sha256")
    parser.add_argument("--boot-timeout", type=float, default=300.0)
    parser.add_argument("--no-boot", action="store_true")
    args = parser.parse_args(argv)
    evidence, code = run(args)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
