"""Bifrost whole-gateway POC (face 3 alternative, after LiteLLM verdict).

CI runner runs the official maximhq/bifrost image pinned by digest
(v2.10.0, ~125 MB; local quota cannot hold it). Official usage:
config.json providers + OpenAI-compatible POST /v1/chat/completions
with model "provider/model". A local mock upstream stands in for the
providers; no real keys, no real provider network. Cases:
  openai/deepseek/anthropic -> mock on 127.0.0.1 (loopback), dummy
    keys in config, mock records path + credential header presence;
  mistral -> base_url on RFC1918 10.255.255.1 with
    allow_private_network unset (default off): expect dial refusal;
  groq -> mock path answering 302 to /landed: records whether the
    redirect is followed (landed hit or not) against the Jarvis
    no-redirect guard. Run 53112113926: followed (landed hit,
    Authorization stripped on the followed request).
Exit 0 means the POC itself completed with routing proven live
(openai case ok); adoption readiness is the printed verdict.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

IMAGE = "maximhq/bifrost:v2.10.0@sha256:b10c0e416b5f893f12e9349bd6468cb9e98fd9c2ca24fdeaa1799c6c117b47fc"
MOCK_PORT = 18099
GW = "http://127.0.0.1:8080"
HITS = []


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        HITS.append({
            "path": self.path,
            "auth": bool(self.headers.get("Authorization")),
            "x_api_key": bool(self.headers.get("x-api-key")),
        })
        if self.path.startswith("/redirect"):
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{MOCK_PORT}/landed")
            self.end_headers()
            return
        if "/messages" in self.path:  # anthropic native shape
            body = {"id": "msg_poc", "type": "message", "role": "assistant",
                    "model": "poc",
                    "content": [{"type": "text", "text": "poc-ok"}],
                    "stop_reason": "end_turn",
                    "usage": {"input_tokens": 1, "output_tokens": 1}}
        else:
            body = {"id": "chatcmpl-poc", "object": "chat.completion",
                    "created": 0, "model": "poc",
                    "choices": [{"index": 0,
                                 "message": {"role": "assistant",
                                             "content": "poc-ok"},
                                 "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1,
                              "total_tokens": 2}}
        payload = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        HITS.append({"path": self.path, "auth": False, "x_api_key": False})
        payload = b'{"object":"list","data":[]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def _provider(name, base_url, allow_private=None):
    network = {"base_url": base_url, "max_retries": 0,
               "default_request_timeout_in_seconds": 10}
    if allow_private is not None:
        network["allow_private_network"] = allow_private
    return {"keys": [{"name": f"{name}-poc", "value": f"poc-dummy-{name}",
                      "models": ["*"], "weight": 1.0}],
            "network_config": network}


def _chat(model):
    req = urllib.request.Request(
        f"{GW}/v1/chat/completions",
        data=json.dumps({"model": model,
                         "messages": [{"role": "user",
                                       "content": "hi"}]}).encode(),
        headers={"Content-Type": "application/json"})
    before = len(HITS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode())
            text = ""
            try:
                text = payload["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError):
                pass
            return {"status": resp.status, "ok": text == "poc-ok",
                    "hits": HITS[before:]}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:400]
        return {"status": exc.code, "ok": False, "detail": detail,
                "hits": HITS[before:]}
    except Exception as exc:  # noqa: BLE001 - POC records, never hides
        return {"status": None, "ok": False,
                "detail": f"{type(exc).__name__}: {exc}"[:400],
                "hits": HITS[before:]}


def main():
    mock = ThreadingHTTPServer(("127.0.0.1", MOCK_PORT), Mock)
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    config = {
        "$schema": "https://www.getbifrost.ai/schema",
        "encryption_key": "env.BIFROST_ENCRYPTION_KEY",
        "client": {"enforce_auth_on_inference": False,
                   "enable_logging": False},
        "providers": {
            "openai": _provider("openai", f"http://127.0.0.1:{MOCK_PORT}/openai"),
            "deepseek": _provider("deepseek",
                                  f"http://127.0.0.1:{MOCK_PORT}/deepseek"),
            "anthropic": _provider("anthropic",
                                   f"http://127.0.0.1:{MOCK_PORT}/anthropic"),
            "mistral": _provider("mistral", f"http://10.255.255.1:{MOCK_PORT}"),
            "groq": _provider("groq", f"http://127.0.0.1:{MOCK_PORT}/redirect"),
        },
    }
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        data.mkdir()
        (data / "config.json").write_text(json.dumps(config), encoding="utf-8")
        os.chmod(data, 0o777)  # nosec B103 - poc temp dir, container uid must write; loopback only, deleted after
        os.chmod(data / "config.json", 0o666)  # nosec B103 - same poc temp fixture as above
        run = subprocess.run(
            ["docker", "run", "-d", "--name", "bifrost-poc",
             "--network", "host",
             "-e", "APP_HOST=127.0.0.1",
             "-e", "BIFROST_SETUP_TOKEN=poc-setup-token",
             "-e", "BIFROST_ENCRYPTION_KEY=poc-encryption-key-0123456789",
             "-v", f"{data}:/app/data", IMAGE],
            capture_output=True, text=True, timeout=600)
        print("docker run rc", run.returncode, run.stdout.strip(),
              run.stderr.strip()[:500])
        try:
            healthy = False
            for _ in range(60):
                try:
                    with urllib.request.urlopen(f"{GW}/health",
                                                timeout=5) as resp:
                        healthy = resp.status == 200
                        if healthy:
                            break
                except Exception:  # noqa: BLE001 - waiting for boot
                    time.sleep(2)
            results["healthy"] = healthy
            if healthy:
                for model in ("openai/gpt-4o-mini", "deepseek/deepseek-chat",
                              "anthropic/claude-3-5-sonnet-20241022",
                              "mistral/mistral-small-latest",
                              "groq/llama-3.3-70b-versatile"):
                    results[model] = _chat(model)
        finally:
            logs = subprocess.run(["docker", "logs", "--tail", "40",
                                   "bifrost-poc"],
                                  capture_output=True, text=True, timeout=60)
            print("bifrost logs tail:\n", (logs.stdout + logs.stderr)[-3000:])
            subprocess.run(["docker", "rm", "-f", "bifrost-poc"],
                           capture_output=True, timeout=60)
    landed = [h for h in HITS if h["path"].startswith("/landed")]
    mistral = results.get("mistral/mistral-small-latest", {})
    verdict = {
        "image": IMAGE,
        "routing_ok": {k: bool(v.get("ok")) for k, v in results.items()
                       if isinstance(v, dict)},
        "private_rfc1918_blocked": bool(
            not mistral.get("ok")
            and "private" in str(mistral.get("detail", "")).lower()),
        "redirect_followed": bool(landed),
        "landed_hits": landed,
    }
    print(json.dumps({"results": results, "verdict": verdict}, indent=2))
    sanity = bool(results.get("openai/gpt-4o-mini", {}).get("ok"))
    return 0 if sanity else 1


if __name__ == "__main__":
    sys.exit(main())
