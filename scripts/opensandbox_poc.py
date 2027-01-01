"""OpenSandbox whole-official POC for GitHub Actions (Docker runner).

Official quickstart verbatim flow: opensandbox-server init-config
--example docker, start server (OPENSANDBOX_INSECURE_SERVER=YES,
CI-only no-auth), SDK Sandbox.create("alpine") -> commands.run ->
files write/read -> destroy. Heavy Docker work stays on Actions,
never on the 1.5-core host. Asserts real sandbox output.
"""
import asyncio
import os
import subprocess
import time
import urllib.request


def wait_server(deadline_s=120):
    end = time.time() + deadline_s
    while time.time() < end:
        try:
            with urllib.request.urlopen(
                    "http://localhost:8080/health", timeout=3) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(2)
    raise SystemExit("opensandbox-server did not become healthy")


async def main():
    from opensandbox import Sandbox
    from opensandbox.models import WriteEntry

    sandbox = await Sandbox.create("alpine")
    try:
        execution = await sandbox.commands.run(
            "echo jarvis-sandbox-ok")
        out = "".join(log.text for log in execution.logs.stdout)
        assert "jarvis-sandbox-ok" in out, out
        await sandbox.files.write_files([WriteEntry(
            path="/tmp/hello.sh", data="echo hello-$1", mode=755)])
        content = await sandbox.files.read_file("/tmp/hello.sh")
        assert "hello-$1" in content, content
        execution = await sandbox.commands.run(
            "sh /tmp/hello.sh opensandbox")
        out = "".join(log.text for log in execution.logs.stdout)
        assert "hello-opensandbox" in out, out
    finally:
        await sandbox.destroy()
    print("opensandbox POC PASS: create/run/files/destroy")


if __name__ == "__main__":
    subprocess.run(
        ["opensandbox-server", "init-config",
         os.path.expanduser("~/.sandbox.toml"), "--example", "docker"],
        check=False, timeout=60)
    env = dict(os.environ, OPENSANDBOX_INSECURE_SERVER="YES")
    server = subprocess.Popen(
        ["opensandbox-server"], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        wait_server()
        asyncio.run(main())
    finally:
        server.terminate()
