"""A26: single-threaded accept loops must bound accepted-conn I/O.

A client that connects and never sends (or never reads) blocked
``conn.recv``/``conn.sendall`` forever in the local-proof broker and the
egress acceptance proxy: the proof channel died and stop() could not
wake it.  Every accepted connection gets a timeout before first I/O.
"""
import ast
import os
import socket
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _accept_sites():
    sites = []
    for base in ("src", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if "dual_engine" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Assign):
                    continue
                if not (isinstance(node.value, ast.Call)
                        and isinstance(node.value.func, ast.Attribute)
                        and node.value.func.attr == "accept"):
                    continue
                target = node.targets[0]
                if isinstance(target, ast.Tuple) and target.elts:
                    conn = target.elts[0]
                    if isinstance(conn, ast.Name):
                        sites.append((path, conn.id, node.lineno))
    return sites


def test_accepted_connections_get_timeout_before_io():
    sites = _accept_sites()
    assert len(sites) >= 2, sites  # local-proof broker + egress proxy
    bad = []
    for path, conn, lineno in sites:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        window = "\n".join(lines[lineno - 1:lineno + 12])
        if f"{conn}.settimeout(" not in window:
            bad.append(f"{path.relative_to(ROOT)}:{lineno}")
    assert not bad, f"accepted conn without settimeout: {bad}"


@pytest.mark.skipif(os.name == "nt", reason="POSIX unix-socket broker")
def test_silent_client_does_not_block_proof_broker(tmp_path):
    from src.gateway.local_proof import _Broker

    name = str(tmp_path / "proof.sock")
    broker = _Broker(name)
    broker.start()
    try:
        assert broker.wait_until_ready(2.0)
        silent = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        silent.connect(name)  # never sends: must not wedge the loop
        try:
            started = time.monotonic()
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(9.0)
                client.connect(name)
                client.sendall(b"request\n")
                data = client.recv(65536)
            assert data, "second client got no bundle"
            assert time.monotonic() - started < 9.0
        finally:
            silent.close()
    finally:
        broker.stop()
