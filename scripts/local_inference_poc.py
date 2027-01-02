"""Batch 22 whole-official POC: ollama + llama.cpp local inference.

Division (no second model authority): the shipped Jarvis model
provider layer (src/ai provider normalisation + local_model
fallback) stays the sole model authority; ollama is the local
runner preset (ollama-check status-only) and llama.cpp the
native inference engine preset (llama-cpp-check status-only,
llama-cpp-python optional local-model extra). This POC proves
both whole official binaries really run in GitHub Actions:
ollama v0.40.26 (MIT, Copyright (c) Ollama) serves and
generates with the tiny smollm:135m model (SmolLM-135M,
Apache-2.0, 91.7MB layer -- CI-only download, never bundled,
no large weights ship), then llama.cpp b13895 (MIT, Copyright
(c) 2023-2026 The ggml authors) llama-server loads the very
same GGUF blob ollama pulled (sha256-pinned below) and really
completes. Cross-engine same-weights proof, zero deletion.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

OLLAMA_VERSION = "0.40.26"
LLAMA_BUILD = "b13895"
MODEL = "smollm:135m"
# registry.ollama.ai manifest library/smollm:135m model layer
MODEL_BLOB_SHA256 = (
    "eb2c714d40d4b35ba4b8ee98475a06d51d8080a17d2d2a75a23665985c739b94")
MODEL_BLOB_SIZE = 91727296
PROMPT = "The capital of France is"


def _req(method, url, payload=None, timeout=60):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode())


def _wait(url, proc, deadline_s=120):
    end = time.time() + deadline_s
    last = None
    while time.time() < end:
        if proc.poll() is not None:
            raise AssertionError(
                f"process exited early rc={proc.returncode} for {url}")
        try:
            return _req("GET", url, timeout=5)
        except Exception as exc:  # noqa: BLE001 - poll until ready
            last = exc
            time.sleep(1)
    raise AssertionError(f"not ready in {deadline_s}s: {url} ({last})")


def _stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=15)


def main() -> int:
    ollama_bin = os.environ["OLLAMA_BIN"]
    llama_server_bin = os.environ["LLAMA_SERVER_BIN"]
    assert Path(ollama_bin).is_file(), ollama_bin
    assert Path(llama_server_bin).is_file(), llama_server_bin

    with tempfile.TemporaryDirectory(prefix="jarvis-ollama-") as tmp:
        models_dir = Path(tmp) / "models"
        env = dict(os.environ)
        env["OLLAMA_HOST"] = "127.0.0.1:11499"
        env["OLLAMA_MODELS"] = str(models_dir)
        env["HOME"] = tmp
        base = "http://127.0.0.1:11499"
        serve = subprocess.Popen(
            [ollama_bin, "serve"], env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True)
        try:
            _, version = _wait(base + "/api/version", serve)
            assert version["version"] == OLLAMA_VERSION, version

            _, pulled = _req(
                "POST", base + "/api/pull",
                {"model": MODEL, "stream": False}, timeout=600)
            assert pulled.get("status") == "success", pulled

            _, tags = _req("GET", base + "/api/tags")
            names = [m["name"] for m in tags["models"]]
            assert MODEL in names, names

            _, shown = _req("POST", base + "/api/show",
                            {"model": MODEL})
            family = shown["details"]["family"]
            assert family, shown

            _, gen = _req(
                "POST", base + "/api/generate",
                {"model": MODEL, "prompt": PROMPT, "stream": False,
                 "options": {"temperature": 0, "seed": 42,
                             "num_predict": 16}},
                timeout=300)
            assert gen["done"] is True, gen
            assert gen["response"].strip(), gen
            assert gen["eval_count"] > 0, gen
            ollama_eval = gen["eval_count"]

            # Error path: unknown model must 404, never fabricate.
            try:
                _req("POST", base + "/api/generate",
                     {"model": "jarvis-no-such-model:latest",
                      "prompt": PROMPT, "stream": False})
                raise AssertionError("unknown model did not error")
            except urllib.error.HTTPError as exc:
                assert exc.code == 404, exc.code
        finally:
            _stop(serve)

        blob = models_dir / "blobs" / f"sha256-{MODEL_BLOB_SHA256}"
        assert blob.is_file(), blob
        assert blob.stat().st_size == MODEL_BLOB_SIZE, blob.stat()
        digest = hashlib.sha256()
        with blob.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        assert digest.hexdigest() == MODEL_BLOB_SHA256

        llama_env = dict(os.environ)
        llama_env["LD_LIBRARY_PATH"] = str(
            Path(llama_server_bin).resolve().parent)
        server = subprocess.Popen(
            [llama_server_bin, "-m", str(blob),
             "--host", "127.0.0.1", "--port", "18099",
             "-c", "512"],
            env=llama_env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
        try:
            _wait("http://127.0.0.1:18099/health", server,
                  deadline_s=180)
            _, props = _req("GET", "http://127.0.0.1:18099/props")
            assert props, props
            _, comp = _req(
                "POST", "http://127.0.0.1:18099/completion",
                {"prompt": PROMPT, "n_predict": 16,
                 "temperature": 0, "seed": 42},
                timeout=300)
            assert comp["content"].strip(), comp
            llama_tokens = comp["tokens_predicted"]
            assert llama_tokens > 0, comp
        finally:
            _stop(server)

    print(
        "LOCAL_INFERENCE_POC "
        f"ollama={OLLAMA_VERSION} model={MODEL} family={family} "
        f"ollama_eval_count={ollama_eval} unknown_model=404 "
        f"llama_cpp={LLAMA_BUILD} llama_tokens={llama_tokens} "
        f"blob_sha256=ok blob_size={MODEL_BLOB_SIZE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
