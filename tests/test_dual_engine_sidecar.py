"""Real-process tests for the dual-engine Node sidecar foundation.

No mocks: every test that needs a sidecar spawns the real Node process
through the real supervisor and talks signed IPC to it.  Negative tests
cover the JARVIS-specific seams the five upstreams do not provide
(transport HMAC, replay window, loopback fence); the deny-by-default
method allowlist form is adapted from OpenMausBot's Permission Broker
(Apache-2.0) / OpenClaw tool policy (MIT), see protocol.py provenance.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest

from src.dual_engine import (
    PROTOCOL_VERSION,
    SIDECAR_VERSION,
    ErrorCode,
    SidecarCancelled,
    SidecarClient,
    SidecarConfig,
    SidecarError,
    SidecarSupervisor,
    SidecarTimeout,
    SupervisorState,
)
from src.dual_engine.protocol import (
    build_request,
    parse_node_version,
    require_supported_node,
    verify_response_signature,
)
from src.dual_engine.supervisor import compute_backoff

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Node runtime not installed"
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_ENTRY = REPO_ROOT / "sidecar" / "src" / "server.ts"

FAST_CONFIG = SidecarConfig(
    startup_timeout_s=10.0,
    shutdown_grace_s=3.0,
    request_timeout_s=5.0,
    max_restarts=5,
    restart_window_s=30.0,
    backoff_base_s=0.1,
    backoff_max_s=1.0,
)


@pytest.fixture
def supervisor():
    sup = SidecarSupervisor(FAST_CONFIG)
    sup.start()
    try:
        yield sup
    finally:
        sup.stop()


def wait_until(predicate, timeout_s: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


def raw_rpc(port: int, signed) -> tuple[int, dict]:
    """Send one pre-signed request verbatim; return (status, envelope)."""
    lines = [
        "POST /rpc HTTP/1.1",
        f"Host: 127.0.0.1:{port}",
        "Connection: close",
    ]
    lines.extend(f"{k}: {v}" for k, v in signed.headers.items())
    payload = "\r\n".join(lines).encode() + b"\r\n\r\n" + signed.body
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(payload)
        chunks = []
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
    head, _, body = b"".join(chunks).partition(b"\r\n\r\n")
    status = int(head.split(b" ", 2)[1])
    return status, json.loads(body)


# ---------------------------------------------------------------------------
# Happy path: handshake, health, echo, version lock
# ---------------------------------------------------------------------------


def test_handshake_health_and_echo(supervisor):
    assert supervisor.state is SupervisorState.RUNNING
    handshake = supervisor.handshake()
    assert handshake["protocol"] == PROTOCOL_VERSION
    assert handshake["sidecar_version"] == SIDECAR_VERSION
    assert handshake["pid"] == supervisor.pid
    assert handshake["stateless"] is True
    assert parse_node_version(handshake["node_version"])[0] >= 24
    assert {"handshake", "health", "probe.echo", "shutdown"} <= set(
        handshake["methods"]
    )  # allowlist superset
    health = supervisor.health()
    assert health["status"] == "ok"
    assert health["rss_bytes"] > 0
    echo = supervisor.call("probe.echo", {"message": "dual-engine"})
    assert echo == {"message": "dual-engine", "delay_ms": 0}
    # Reserved Space interface: signed envelope field accepted, not trusted.
    echo = supervisor.call(
        "probe.echo", {"message": "spaced"}, space_id="space-reserved"
    )
    assert echo["message"] == "spaced"


def test_node_version_lock():
    assert require_supported_node("v24.22.1") == (24, 22, 1)
    with pytest.raises(SidecarError) as excinfo:
        require_supported_node("v22.11.0")
    assert excinfo.value.code is ErrorCode.NODE_VERSION_UNSUPPORTED
    with pytest.raises(SidecarError):
        parse_node_version("not-a-version")


def test_backoff_is_bounded():
    delays = [compute_backoff(n, 0.5, 30.0) for n in range(1, 12)]
    assert delays == sorted(delays)
    assert delays[0] == 0.5
    assert delays[-1] == 30.0


# ---------------------------------------------------------------------------
# Authentication seams: signature, replay, timestamp, allowlist, schema
# ---------------------------------------------------------------------------


def test_bad_signature_rejected(supervisor):
    impostor = SidecarClient(
        "127.0.0.1", supervisor.port, "x" * 64, default_timeout_s=5
    )
    with pytest.raises(SidecarError) as excinfo:
        impostor.health()
    # The error response itself is signed with the real token, so the
    # impostor cannot even verify it; either way it is refused.
    assert excinfo.value.code is ErrorCode.AUTH_SIGNATURE_INVALID
    assert supervisor.health()["status"] == "ok"


def test_replayed_request_rejected(supervisor):
    token = supervisor._child.token  # white-box: replay a captured request
    # A decision call: health/handshake are idempotent control
    # reads exempt from the replay cache (25B -- recording them
    # let legitimate decision load saturate the cache and starve
    # the watchdog); every other method keeps full protection.
    signed = build_request("probe.echo", {"message": "once"}, token)
    status, envelope = raw_rpc(supervisor.port, signed)
    assert status == 200
    assert envelope["ok"] is True
    status, envelope = raw_rpc(supervisor.port, signed)
    assert status == 409
    assert envelope["error"]["code"] == "AUTH_REPLAY"


def test_stale_timestamp_rejected(supervisor):
    token = supervisor._child.token
    stale = build_request(
        "health", {}, token, timestamp_ms=int(time.time() * 1000) - 120_000
    )
    status, envelope = raw_rpc(supervisor.port, stale)
    assert status == 401
    assert envelope["error"]["code"] == "AUTH_TIMESTAMP_SKEW"


def test_unknown_method_and_unknown_fields_rejected(supervisor):
    with pytest.raises(SidecarError) as excinfo:
        supervisor.call("admin.exec", {})
    assert excinfo.value.code is ErrorCode.METHOD_UNKNOWN
    with pytest.raises(SidecarError) as excinfo:
        supervisor.call("health", {"surprise": True})
    assert excinfo.value.code is ErrorCode.CONTRACT_INVALID
    with pytest.raises(SidecarError) as excinfo:
        supervisor.call("probe.echo", {"message": "x", "delay_ms": 999_999})
    assert excinfo.value.code is ErrorCode.CONTRACT_INVALID
    # Server-side schema enforcement, bypassing client validation:
    token = supervisor._child.token
    signed = build_request("probe.echo", {"message": "x"}, token)
    tampered_body = signed.body.replace(b'"message":"x"', b'"message":123')
    assert tampered_body != signed.body
    # Re-sign the tampered body so only schema validation can refuse it.
    from src.dual_engine.protocol import sign_request

    envelope = json.loads(tampered_body)
    headers = dict(signed.headers)
    headers["x-jarvis-signature"] = sign_request(
        token, tampered_body, envelope["timestamp_ms"], envelope["nonce"]
    )
    headers["Content-Length"] = str(len(tampered_body))
    forged = type(signed)(
        request_id=signed.request_id, body=tampered_body, headers=headers
    )
    status, envelope = raw_rpc(supervisor.port, forged)
    assert status == 400
    assert envelope["error"]["code"] == "CONTRACT_INVALID"


def test_response_signature_tamper_detected():
    body = b'{"ok":true}'
    from src.dual_engine.protocol import sign_response

    signature = sign_response("t" * 64, "req-1", body)
    assert verify_response_signature("t" * 64, "req-1", body, signature)
    assert not verify_response_signature(
        "t" * 64, "req-1", b'{"ok":false}', signature
    )
    assert not verify_response_signature("t" * 64, "req-2", body, signature)
    assert not verify_response_signature("t" * 64, "req-1", body, None)


# ---------------------------------------------------------------------------
# Loopback fence
# ---------------------------------------------------------------------------


def test_client_refuses_non_loopback_host():
    with pytest.raises(SidecarError) as excinfo:
        SidecarClient("0.0.0.0", 12345, "x" * 64)
    assert excinfo.value.code is ErrorCode.NETWORK_NON_LOOPBACK
    with pytest.raises(SidecarError):
        SidecarClient("localhost", 12345, "x" * 64)  # DNS names refused


def test_server_refuses_non_loopback_bind():
    proc = subprocess.Popen(
        ["node", str(SERVER_ENTRY)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _, stderr = proc.communicate(
            input=json.dumps(
                {"token": "y" * 64, "host": "0.0.0.0", "port": 0}
            )
            + "\n",
            timeout=10,
        )
    finally:
        if proc.poll() is None:
            proc.kill()
    assert proc.returncode == 2
    assert "NETWORK_NON_LOOPBACK" in stderr
    assert "y" * 64 not in stderr


def test_sidecar_listens_on_loopback_only(supervisor):
    # Bind fence, checked at the kernel table: the listening socket for
    # the sidecar port must be bound to 127.0.0.1 and nothing else.
    # (Connecting via an external interface is not a valid probe in
    # sandboxes with a transparent proxy intercepting egress.)
    if os.name != "posix" or not Path("/proc/net/tcp").exists():
        pytest.skip("requires Linux /proc/net/tcp")
    port_hex = f"{supervisor.port:04X}"
    listeners = []
    for line in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        fields = line.split()
        local_address, local_port = fields[1].split(":")
        state = fields[3]
        if local_port == port_hex and state == "0A":  # LISTEN
            listeners.append(local_address)
    assert listeners == ["0100007F"]  # 127.0.0.1, little-endian hex


# ---------------------------------------------------------------------------
# Timeout and cancellation
# ---------------------------------------------------------------------------


def test_request_timeout_and_cancel(supervisor):
    with pytest.raises(SidecarTimeout):
        supervisor.call(
            "probe.echo",
            {"message": "slow", "delay_ms": 5000},
            timeout_s=0.2,
        )
    cancel = threading.Event()
    threading.Timer(0.2, cancel.set).start()
    with pytest.raises(SidecarCancelled):
        supervisor.call(
            "probe.echo",
            {"message": "slow", "delay_ms": 5000},
            timeout_s=10,
            cancel_event=cancel,
        )
    # Aborted requests do not wedge the sidecar.
    assert supervisor.health()["status"] == "ok"


# ---------------------------------------------------------------------------
# Crash recovery and graceful shutdown
# ---------------------------------------------------------------------------


def test_crash_recovery_with_new_pid(supervisor):
    old_pid = supervisor.pid
    os.kill(old_pid, signal.SIGKILL)
    assert wait_until(
        lambda: supervisor.state is SupervisorState.RUNNING
        and supervisor.pid not in (None, old_pid)
    ), f"sidecar did not recover; diagnostics={supervisor.diagnostics()}"
    assert supervisor.health()["status"] == "ok"
    assert supervisor.handshake()["pid"] == supervisor.pid


def test_graceful_shutdown_stops_and_stays_stopped():
    sup = SidecarSupervisor(FAST_CONFIG)
    sup.start()
    pid, port = sup.pid, sup.port
    sup.stop()
    assert sup.state is SupervisorState.STOPPED
    assert sup.pid is None
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection(("127.0.0.1", port), timeout=2)
    if os.name == "posix":
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
    time.sleep(0.5)
    assert sup.state is SupervisorState.STOPPED  # monitor did not restart it
    with pytest.raises(SidecarError) as excinfo:
        sup.health()
    assert excinfo.value.code is ErrorCode.SIDECAR_UNAVAILABLE


def test_parent_pipe_close_shuts_sidecar_down():
    # Orphan fence: if the supervisor dies, stdin EOF stops the sidecar.
    proc = subprocess.Popen(
        ["node", str(SERVER_ENTRY)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        proc.stdin.write(
            json.dumps({"token": "z" * 64, "host": "127.0.0.1", "port": 0})
            + "\n"
        )
        proc.stdin.flush()
        ready = json.loads(proc.stdout.readline())
        assert ready["event"] == "ready"
        proc.stdin.close()
        assert proc.wait(timeout=10) == 0
    finally:
        if proc.poll() is None:
            proc.kill()


# ---------------------------------------------------------------------------
# Secret hygiene and statelessness
# ---------------------------------------------------------------------------


def test_token_never_in_logs_or_repr(supervisor):
    token = supervisor._child.token
    supervisor.call("probe.echo", {"message": "hygiene"})
    assert token not in repr(supervisor)
    assert token not in repr(supervisor._child.client)
    assert all(token not in line for line in supervisor.diagnostics())
    # Token is not in the child's environment or argv either.
    if os.name == "posix" and Path(f"/proc/{supervisor.pid}/environ").exists():
        environ = Path(f"/proc/{supervisor.pid}/environ").read_bytes()
        cmdline = Path(f"/proc/{supervisor.pid}/cmdline").read_bytes()
        assert token.encode() not in environ
        assert token.encode() not in cmdline


def test_sidecar_writes_no_files(supervisor):
    sidecar_dir = REPO_ROOT / "sidecar"
    before = {
        str(p.relative_to(sidecar_dir))
        for p in sidecar_dir.rglob("*")
        if p.is_file()
    }
    for _ in range(5):
        supervisor.call("probe.echo", {"message": "stateless"})
    after = {
        str(p.relative_to(sidecar_dir))
        for p in sidecar_dir.rglob("*")
        if p.is_file()
    }
    assert after == before



def test_job_execute_syntax_check_and_state_write_refused(supervisor):
    """B-15 job contract in the single host (gov takeover D):
    js.syntax_check compiles only, space claim must match the signed
    envelope, unregistered capability and state-write methods are
    refused explicitly."""
    envelope = {
        "bot_id": "bot-1", "task_id": "task-1", "session_id": "sess-1",
        "idempotency_key": "idem-1", "capability": "js.syntax_check",
        "deadline_ms": 5000, "payload": {"source": "const x = 1;"},
    }
    result = supervisor.call("job.execute", dict(envelope))
    assert result["output"] == {"ok": True}
    assert result["state_written"] is False
    bad = supervisor.call(
        "job.execute", {**envelope, "payload": {"source": "const = ;"}})
    assert bad["output"]["ok"] is False
    # Claimed Space without signed envelope Space: fail closed.
    with pytest.raises(SidecarError):
        supervisor.call(
            "job.execute", {**envelope, "space_id": "space-a"})
    spaced = supervisor.call(
        "job.execute", {**envelope, "space_id": "space-a"},
        space_id="space-a")
    assert spaced["output"] == {"ok": True}
    with pytest.raises(SidecarError) as excinfo:
        supervisor.call(
            "job.execute", {**envelope, "capability": "agent.step"})
    assert "capability_not_registered" in str(excinfo.value)
    with pytest.raises(SidecarError) as excinfo:
        supervisor.call("task.create", {})
    assert "state-write method" in str(excinfo.value)
