"""Batch 12 POC: graphiti + hindsight whole official sets.

Memory division: mem0 extraction/recall (face checked earlier),
graphiti temporal fact graph under kernels/memory sole authority,
hindsight retain/recall/reflect client-only default off (server
would be a second memory truth; real server NOT_VERIFIED).

graphiti-core[relate] 1.0.1 (Apache-2.0) runs whole through the
single exit src.common.graphiti_status.run_graphiti_fixture --
the identical path the clickable graphiti-check entry runs --
on an isolated temporary relate graph: store / recall / space
isolation / invalidate, telemetry forced off, no LLM, no network.

hindsight-client 1.4.1 (MIT) runs through the single exit
src.common.hindsight_status.probe_hindsight against a local stub
serving the official /version wire shape, proving the official
client constructs, speaks HTTP and parses VersionResponse. The
stub is wire-format evidence only: a real Hindsight server
(Postgres+pgvector+LLM) with retain/recall/reflect stays
NOT_VERIFIED until the owner runs and approves one.
Exit 0 only if both official packages really run as asserted.
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.graphiti_status import run_graphiti_fixture  # noqa: E402
from src.common.hindsight_status import probe_hindsight  # noqa: E402

VERSION_PAYLOAD = {
    "api_version": "1.4.1",
    "features": {
        "observations": True,
        "mcp": False,
        "worker": True,
        "bank_config_api": True,
        "bank_llm_health": False,
        "file_upload_api": False,
        "document_export_api": False,
        "document_import_api": False,
        "audit_log": False,
        "llm_trace": False,
        "store_document_text": True,
    },
}


class _VersionHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - http.server API
        if self.path != "/version":
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps(VERSION_PAYLOAD).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep POC output clean
        pass


def run_hindsight() -> bool:
    server = HTTPServer(("127.0.0.1", 0), _VersionHandler)
    thread = threading.Thread(target=server.serve_forever,
                              daemon=True)
    thread.start()
    try:
        result = probe_hindsight(
            base_url=f"http://127.0.0.1:{server.server_port}",
            timeout=30.0)
    finally:
        server.shutdown()
    print(f"hindsight api_version={result.get('api_version')} "
          f"features={result.get('features')}")
    ok = (result["passed"]
          and result.get("api_version") == "1.4.1"
          and result.get("features", {}).get("observations")
          is True
          and result.get("memory_operation") is False)
    print("PASS hindsight official client /version wire format "
          "(real server NOT_VERIFIED)"
          if ok else f"FAIL hindsight {result.get('reason')}")
    return ok


def main() -> int:
    result = run_graphiti_fixture()
    print(f"graphiti stored={result.get('stored')} "
          f"recalled={result.get('recalled')} "
          f"other_space={result.get('other_space_recalled')} "
          f"invalidated={result.get('invalidated')} "
          f"after={result.get('recalled_after_invalidate')}")
    ok = result["passed"]
    print("PASS graphiti official package fixture graph"
          if ok else f"FAIL graphiti {result.get('reason')}")
    return 0 if (ok and run_hindsight()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
