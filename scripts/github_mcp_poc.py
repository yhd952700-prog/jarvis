"""Token-free POC for the official GitHub MCP server image.

Runs on the github-mcp-verify Actions runner only (Docker
never on the 1.5-core host). Pulls the digest-pinned official
image, speaks MCP over stdio (initialize + tools/list) with
GITHUB_READ_ONLY=1 and no token: the server answers listing
unauthenticated. Asserts tools exist and no obvious write
tool is exposed under read-only. Real-token reads/writes
NOT_VERIFIED (Hughes connects his own token via vault).
"""
from __future__ import annotations

import json
import subprocess

IMAGE = ("ghcr.io/github/github-mcp-server:2.4.2@sha256:"
         "ee8e77d5aef64020a222d95900fc91064259dfd683b71db315c"
         "79a618d8eec97")
WRITE_HINTS = ("create_", "update_", "delete_", "merge_",
               "push_", "add_", "remove_")


def main() -> int:
    pull = subprocess.run(["docker", "pull", IMAGE],
                          capture_output=True, text=True,
                          timeout=600)
    print(pull.stdout[-500:], pull.stderr[-500:])
    assert pull.returncode == 0, "docker pull pinned image failed"

    proc = subprocess.Popen(
        ["docker", "run", "-i", "--rm",
         "-e", "GITHUB_READ_ONLY=1", IMAGE],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True)

    def send(obj: dict) -> None:
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def read_id(want: int) -> dict:
        for _ in range(50):
            line = proc.stdout.readline(1 << 20)
            if not line:
                break
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == want:
                return msg
        raise AssertionError(f"no MCP response id={want}")

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05",
                         "capabilities": {},
                         "clientInfo": {"name": "jarvis-poc",
                                        "version": "0"}}})
        init = read_id(1)
        server = init["result"]["serverInfo"]
        print("serverInfo:", server)
        send({"jsonrpc": "2.0",
              "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list",
              "params": {}})
        tools = read_id(2)["result"]["tools"]
        names = [t["name"] for t in tools]
        print("tools:", len(names), names[:20])
        assert names, "tools/list empty"
        writes = [n for n in names
                  if n.startswith(WRITE_HINTS)]
        print("write-hint tools under read-only:", writes)
        assert not writes, f"read-only exposed writes: {writes}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()

    print("PASS token-free MCP listing read-only; real-token "
          "reads/writes NOT_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
