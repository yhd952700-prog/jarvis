"""InvokeAI whole-official-set POC (Actions heavy runner only).

重活预检 (precheck, all verified before install):
- Python 3.12 only (InvokeAI 7.0.1 requires >=3.12,<3.13).
- Official manual install: uv venv --python 3.12, then
  uv pip install invokeai==7.0.1 --torch-backend=cpu
  --force-reinstall (cpu backend avoids multi-GB CUDA
  payload on the GPU-less runner; real generation needs
  GPU, SD1.5 4GB VRAM min, and is NOT_VERIFIED here).
- Fresh empty root (v7 migrates DB one-way; never reuse
  a v6 root). No model weights downloaded (GB-scale,
  per-model licences differ).
- Server: invokeai-web --root <root>, binds 127.0.0.1:9090
  (INVOKEAI_HOST/INVOKEAI_PORT). Assert HTTP responds and
  /docs (official API reference) is served; generation
  queue NOT exercised without a model.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


def _get(url: str, timeout: float = 5.0) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code


def main() -> int:
    assert sys.version_info[:2] == (3, 12), sys.version
    import invokeai

    print("invokeai module:", invokeai.__file__)
    root = Path(tempfile.mkdtemp(prefix="invokeai-root-"))
    env = dict(os.environ)
    env["INVOKEAI_HOST"] = "127.0.0.1"
    env["INVOKEAI_PORT"] = "9090"
    proc = subprocess.Popen(
        [str(Path(sys.executable).parent / "invokeai-web"), "--root", str(root)],
        env=env, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True)
    try:
        deadline = time.time() + 600
        status = None
        while time.time() < deadline:
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                print(out[-4000:])
                raise AssertionError(
                    f"invokeai-web exited rc={proc.returncode}")
            try:
                status = _get("http://127.0.0.1:9090/")
                break
            except OSError:
                time.sleep(5)
        assert status is not None, "server never responded"
        print("root HTTP status:", status)
        docs = _get("http://127.0.0.1:9090/docs", timeout=15)
        print("docs HTTP status:", docs)
        assert docs == 200, docs
        print("PASS invokeai-web whole official set serving; "
              "generation NOT_VERIFIED (no GPU/model)")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
