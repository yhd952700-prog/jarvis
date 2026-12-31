#!/usr/bin/env python3
"""本地 HTTPS 反向代理：把 8099 的明文 HTTP 控制台包一层 TLS。

目的：让 PWA 在手机端 / 局域网桌面端也能走「安全上下文」，从而弹出
「安装应用 / 添加到主屏幕」提示（PWA 可安装性要求 HTTPS 或 localhost）。

- 监听 <LISTEN_HOST>:<PORT>（默认 127.0.0.1:8443），TLS 终止。
  默认只绑回环，不额外放大暴露面；需要手机/局域网访问时显式设置
  ``JARVIS_TLS_HOST=0.0.0.0``（或指定网卡地址），启动时会打印醒目警告。
- 反向代理到 http://127.0.0.1:<BACKEND_PORT>（默认 8099，即控制台）。
  后端主机只认回环/私网/链路本地（cert_value 判定），公网后端拒绝，
  不做开放中继。
- 证书为自签（SAN 含局域网 IP / 127.0.0.1 / localhost）；
  手机端需先信任该证书（见交付说明），否则会报安全警告且安装提示不出现。
  过期/未生效/与私钥不配对/私钥权限过宽（POSIX）一律拒绝启动。

不会改动 8099 进程；本代理停了，8099 的原生 HTTP 仍可用。

证书路径解析顺序（跨平台，不再硬编码 Windows 路径）
-------------------------------------------------
1. ``JARVIS_TLS_CERT`` / ``JARVIS_TLS_KEY``：直接指定证书与私钥文件，优先级最高；
2. 否则落到 ``<证书目录>/jarvis-local.pem`` 与 ``<证书目录>/jarvis-local.key``，
   其中 ``<证书目录>`` 由 ``JARVIS_TLS_CERT_DIR`` 指定；
3. 否则默认 ``<系统临时目录>/jarvis-ui/certs``（``tempfile.gettempdir()``）。

未配置/配置无效时的行为（fail-closed）
--------------------------------------
证书、私钥或端口/主机配置无效时，``main()`` 打印中性原因并以退出码
**2** 结束，不抛 traceback、**不会**静默降级为明文 HTTP。
判定唯一权威 ``src.common.cert_value``（cert-check 2026-12-27）。
"""
from __future__ import annotations

import http.server
import os
import ssl
import socketserver
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.common.cert_value import (  # noqa: E402
    judged_backend_host,
    judged_content_length,
    judged_forward_headers,
    judged_listen_host,
    judged_port,
    judged_proxy_path,
    tls_pair_reason,
)

#: 默认只监听回环：这个代理会终止 TLS 并把请求转发给控制台，默认对外等于
#: 凭空多开一个局域网入口。对外暴露必须是显式选择（JARVIS_TLS_HOST）。
_DEFAULT_LISTEN_HOST = "127.0.0.1"
_DEFAULT_LISTEN_PORT = 8443
_DEFAULT_BACKEND_HOST = "127.0.0.1"
_DEFAULT_BACKEND_PORT = 8099


class _ProxyServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True
    backend_host = _DEFAULT_BACKEND_HOST
    backend_port = _DEFAULT_BACKEND_PORT


class ProxyHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def _fail(self, status: int, text: str) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _proxy(self) -> None:
        path = judged_proxy_path(self.path)
        lengths = self.headers.get_all("Content-Length") or []
        length = judged_content_length(lengths[0] if len(lengths) == 1 else None)
        if path is None or len(lengths) > 1 or length is None:
            self._fail(400, "bad request")
            return
        body = self.rfile.read(length) if length else None
        if body is not None and len(body) != length:
            self._fail(400, "bad request")
            return
        backend_host = self.server.backend_host
        if ":" in backend_host and not backend_host.startswith("["):
            backend_host = f"[{backend_host}]"
        target = f"http://{backend_host}:{self.server.backend_port}{path}"
        req = urllib.request.Request(target, data=body, method=self.command)
        for name, value in judged_forward_headers(list(self.headers.items())):
            req.add_header(name, value)
        try:
            resp = urllib.request.urlopen(req, timeout=60)
            status = resp.status
        except urllib.error.HTTPError as exc:  # 后端明确错误（4xx/5xx）
            status, resp = exc.code, exc
        except Exception:  # 连不上后端等：中性 502，不回吐异常文案
            self._fail(502, "backend unavailable")
            return
        try:
            self.send_response(status)
            for name, value in judged_forward_headers(list(resp.headers.items())):
                self.send_header(name, value)
            if self.command == "HEAD" or status in (204, 304):
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            # 流式转发（支持 SSE / 未知长度）：chunked 分块写回
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            while True:
                chunk = resp.read(4096)
                if not chunk:
                    break
                self.wfile.write(b"%x\r\n" % len(chunk))
                self.wfile.write(chunk)
                self.wfile.write(b"\r\n")
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        except (OSError, ValueError):
            pass
        finally:
            resp.close()

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = _proxy
    do_OPTIONS = _proxy

    def log_message(self, *args) -> None:  # 静默
        pass


def main() -> int:
    cert_dir = os.environ.get(
        "JARVIS_TLS_CERT_DIR",
        os.path.join(tempfile.gettempdir(), "jarvis-ui", "certs"))
    cert = os.environ.get("JARVIS_TLS_CERT") or os.path.join(cert_dir, "jarvis-local.pem")
    key = os.environ.get("JARVIS_TLS_KEY") or os.path.join(cert_dir, "jarvis-local.key")
    listen_host = judged_listen_host(
        os.environ.get("JARVIS_TLS_HOST") or _DEFAULT_LISTEN_HOST)
    listen_port = judged_port(os.environ.get("JARVIS_TLS_PORT"), _DEFAULT_LISTEN_PORT)
    backend_host = judged_backend_host(
        os.environ.get("JARVIS_PROXY_BACKEND_HOST") or _DEFAULT_BACKEND_HOST)
    backend_port = judged_port(
        os.environ.get("JARVIS_PROXY_BACKEND_PORT"), _DEFAULT_BACKEND_PORT)
    if listen_host is None or listen_port is None \
            or backend_host is None or backend_port is None:
        print("[https_proxy] 配置无效：主机/端口形状不合法，已拒绝启动",
              file=sys.stderr)
        return 2
    reason = tls_pair_reason(cert, key)
    if reason is not None:
        print(f"[https_proxy] 证书不可用（{reason}）：{cert} / {key}",
              file=sys.stderr)
        return 2
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        ctx.load_cert_chain(cert, key)
        httpd = _ProxyServer((listen_host, listen_port), ProxyHandler)
    except (OSError, ssl.SSLError):
        print("[https_proxy] 启动失败：证书载入或端口绑定不成功",
              file=sys.stderr)
        return 2
    httpd.backend_host = backend_host
    httpd.backend_port = backend_port
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    if listen_host not in ("127.0.0.1", "localhost", "::1"):
        print("!" * 62, flush=True)
        print(f"!! 警告：HTTPS 代理已绑定 {listen_host}:{listen_port}，"
              "已对外暴露，局域网可访问。", flush=True)
        print("!" * 62, flush=True)
    print(f"[https_proxy] HTTPS on {listen_host}:{listen_port} -> "
          f"http://{backend_host}:{backend_port} (Ctrl+C 退出)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[https_proxy] 退出", flush=True)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
