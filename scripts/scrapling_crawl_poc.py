"""Face 7 POC: official Scrapling whole package, local fixture.

Hughes whole-set order: upstream official usage only --
Fetcher.get + css(auto_save=True) then, after the markup
changes, css(adaptive=True) relocation (official adaptive
scraping docs). Serves two local fixture pages on 127.0.0.1;
no external site, no stealth/anti-bot fetcher, no credentials.
Exit 0 only if Scrapling itself relocates the element.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.scrapling_status import PINNED_VERSION  # noqa: E402

V1 = ("<html><body><main><article class='product'>"
      "<h2 id='buy-title'>Jarvis Widget</h2>"
      "<p class='price'>42</p></article></main></body></html>")
V2 = ("<html><body><section><div class='item-card'>"
      "<h2 class='name'>Jarvis Widget</h2>"
      "<span class='cost'>42</span></div></section></body></html>")
PAGES = {"/v1": V1, "/v2": V2}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = PAGES.get(self.path)
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main() -> int:
    from importlib.metadata import version as pkg_version
    if pkg_version("scrapling") != PINNED_VERSION:
        print("FAIL scrapling version", pkg_version("scrapling"))
        return 1
    try:
        from scrapling.fetchers import Fetcher
    except ImportError as exc:
        print("FAIL scrapling not installed:", exc)
        return 1
    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)  # adaptive fingerprint store stays local
            Fetcher.configure(adaptive=True,
                              adaptive_domain="127.0.0.1")
            page = Fetcher.get(f"http://127.0.0.1:{port}/v1",
                               timeout=30, impersonate=None,
                               stealthy_headers=False)
            first = page.css("#buy-title", auto_save=True).first
            if first is None or "Jarvis Widget" not in first.text:
                print("FAIL first select:", first)
                return 1
            page2 = Fetcher.get(f"http://127.0.0.1:{port}/v2",
                                timeout=30, impersonate=None,
                                stealthy_headers=False)
            plain = page2.css("#buy-title").first
            moved = page2.css("#buy-title", adaptive=True).first
            if plain is not None:
                print("FAIL plain selector should miss after change")
                return 1
            if moved is None or "Jarvis Widget" not in moved.text:
                print("FAIL adaptive relocation:", moved)
                return 1
            print(f"scrapling {PINNED_VERSION} plain_after_change="
                  f"{plain is not None} relocated_text={moved.text!r}")
    finally:
        server.shutdown()
    print("PASS scrapling official Fetcher adaptive relocation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
