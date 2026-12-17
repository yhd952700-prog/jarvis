"""Minimal CDP (Chrome DevTools Protocol) client, stdlib only.

Transport seam: any object with send(dict)->dict (one request/response round-trip).
- WebSocketCDPTransport: minimal RFC6455 client over a raw socket (no third-party deps) -- REAL-MACHINE PENDING
  (no chromium on this Linux VM; protocol framing unit-tested, live Chrome session not verified here).
- FakeCDPTransport: in-process fake CDP server speaking the same message shapes, backed by FakeBrowserBackend;
  verifies the protocol layer (method names, params, id correlation) end-to-end on Linux.
CDPBrowserBackend implements BrowserBackend on top of a transport (Page.navigate / Runtime.evaluate for
click/type/state read-back -- state is *read back*, never assumed).
"""
from __future__ import annotations
import base64, json, os, socket, struct
from typing import Any, Dict
from .fake_backend import FakeBrowserBackend

class CDPError(RuntimeError): pass

class FakeCDPTransport:
    """Fake CDP server: accepts {id, method, params}, returns {id, result|error} like real CDP."""
    def __init__(self, pages=None): self.page = FakeBrowserBackend(pages); self.sent: list = []
    def send(self, msg: Dict[str, Any]) -> Dict[str, Any]:
        self.sent.append(dict(msg)); m, p = msg.get("method"), msg.get("params") or {}
        try:
            if m == "Page.navigate": self.page.navigate(p["url"]); r = {"frameId": "F1"}
            elif m == "Runtime.evaluate":
                expr = p.get("expression", "")
                if expr.startswith("click:"): self.page.click(expr[6:]); r = {"result": {"value": True}}
                elif expr.startswith("type:"):
                    sel, _, txt = expr[5:].partition(":"); self.page.type_text(sel, txt); r = {"result": {"value": True}}
                elif expr == "state": r = {"result": {"value": self.page.state()}}
                else: raise CDPError(f"unsupported expression {expr!r}")
            else: raise CDPError(f"unsupported method {m!r}")
            return {"id": msg.get("id"), "result": r}
        except Exception as e: return {"id": msg.get("id"), "error": {"message": str(e)}}

class WebSocketCDPTransport:
    """Minimal WebSocket client for ws://127.0.0.1:<port>/devtools/page/<id>. REAL-MACHINE PENDING."""
    def __init__(self, host: str, port: int, path: str, timeout: float = 10.0):
        self._s = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self._s.sendall(req.encode()); buf = b""
        while b"\r\n\r\n" not in buf: buf += self._s.recv(4096)
        if b"101" not in buf.split(b"\r\n", 1)[0]: raise CDPError(f"WS upgrade failed: {buf[:120]!r}")
        self._rest = buf.split(b"\r\n\r\n", 1)[1]
    def _send_frame(self, payload: bytes):
        mask = os.urandom(4); n = len(payload)
        hdr = bytearray([0x81]); hdr.append(0x80 | (n if n < 126 else 126))
        if n >= 126: hdr += struct.pack(">H", n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._s.sendall(bytes(hdr) + mask + masked)
    def _recv_exact(self, n):
        data, self._rest = self._rest[:n], self._rest[n:]
        while len(data) < n: data += self._s.recv(n - len(data))
        return data
    def _recv_frame(self) -> bytes:
        h = self._recv_exact(2); n = h[1] & 0x7F
        if n == 126: n = struct.unpack(">H", self._recv_exact(2))[0]
        elif n == 127: n = struct.unpack(">Q", self._recv_exact(8))[0]
        return self._recv_exact(n)
    def send(self, msg):
        self._send_frame(json.dumps(msg).encode())
        while True:
            resp = json.loads(self._recv_frame())
            if resp.get("id") == msg.get("id"): return resp
    def close(self): self._s.close()

class CDPBrowserBackend:
    def __init__(self, transport): self._t = transport; self._id = 0
    def _call(self, method, params=None):
        self._id += 1; resp = self._t.send({"id": self._id, "method": method, "params": params or {}})
        if "error" in resp: raise CDPError(str(resp["error"]))
        return resp.get("result") or {}
    def navigate(self, url): self._call("Page.navigate", {"url": url})
    def click(self, selector): self._call("Runtime.evaluate", {"expression": f"click:{selector}"})
    def type_text(self, selector, text): self._call("Runtime.evaluate", {"expression": f"type:{selector}:{text}"})
    def state(self):
        r = self._call("Runtime.evaluate", {"expression": "state", "returnByValue": True})
        return (r.get("result") or {}).get("value") or {}
