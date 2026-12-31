"""Minimal HTTP server answering 200 to every GET (watchdog sandbox fixture).

Used by tests/test_run_watchdog_script.py to stand in for a gateway:
it listens on 127.0.0.1:<port> and answers /v1/ready with 200.
"""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, *a):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
