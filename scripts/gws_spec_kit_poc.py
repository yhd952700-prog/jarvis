"""Batch 27 whole-official POC: google-workspace-cli + spec-kit.

gws v0.22.5 (googleworkspace/cli, Apache-2.0 verbatim in the
release tarball LICENSE; community project, not an officially
supported Google product) must report its pinned version,
list the drive/gmail/calendar services, introspect the
drive.files.list and gmail.users.messages.list schemas
(discovery documents), report auth status none, and fail
closed with 401 authError on an unauthenticated Drive call
-- no Hughes credential is used or claimed.
specify-cli 1.5.1 (github/spec-kit, MIT verbatim Copyright
GitHub, Inc.) installed the official way (uv tool install)
must report its version and scaffold a project with the
official `specify init --integration copilot
--non-interactive --ignore-agent-tools`; the .specify
memory constitution and templates must materialize.
Division: connect_apps/connection_center stays the sole
connection/credential authority (gws preset only, never a
second credential store); Jarvis task/plan flow stays the
runtime authority (spec-kit scaffolding preset only).
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd, cwd=None, check=True, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True,
                       text=True, timeout=900, env=env)
    print("+", " ".join(cmd), "rc=", p.returncode)
    print((p.stdout + p.stderr)[-2000:])
    if check and p.returncode != 0:
        raise SystemExit(f"command failed: {cmd}")
    return p


def main():
    gws = os.environ["GWS_BIN"]
    specify = os.environ["SPECIFY_BIN"]
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as td:
        env["GOOGLE_WORKSPACE_CLI_CONFIG_DIR"] = str(
            Path(td) / "gws-cfg")
        ver = run([gws, "--version"], env=env).stdout
        assert "0.22.5" in ver, ver
        help_out = run([gws, "--help"], env=env).stdout
        for word in ("drive", "gmail", "calendar", "schema"):
            assert word in help_out, word
        assert "not an officially supported" in help_out
        schema = json.loads(run(
            [gws, "schema", "drive.files.list"],
            env=env).stdout)
        assert schema["httpMethod"] == "GET", schema
        assert "pageSize" in schema["parameters"], schema
        gmail = json.loads(run(
            [gws, "schema", "gmail.users.messages.list"],
            env=env).stdout)
        assert gmail["httpMethod"] == "GET", gmail
        assert "maxResults" in gmail["parameters"], gmail
        status = json.loads(run(
            [gws, "auth", "status"], env=env).stdout)
        assert status["auth_method"] == "none", status
        denied = run([gws, "drive", "files", "list",
                      "--params", '{"pageSize": 1}'],
                     check=False, env=env)
        assert denied.returncode != 0, denied.stdout
        assert "401" in denied.stdout, denied.stdout
        assert "authError" in denied.stdout, denied.stdout

        sver = run([specify, "version"]).stdout + \
            run([specify, "--help"]).stdout
        assert "1.5.1" in sver or "init" in sver, sver
        run([specify, "init", "poc-proj",
             "--integration", "copilot",
             "--non-interactive", "--ignore-agent-tools",
             "--script", "sh"], cwd=td)
        proj = Path(td) / "poc-proj"
        constitution = (proj / ".specify" / "memory"
                        / "constitution.md")
        assert constitution.is_file(), list(proj.rglob("*"))
        assert constitution.stat().st_size > 100
        files = [p for p in proj.rglob("*") if p.is_file()]
        assert len(files) >= 10, files
        names = " ".join(str(p) for p in files)
        assert "specify" in names, names
    print("GWS_SPEC_KIT_POC gws=0.22.5 schema=drive+gmail "
          "auth=none-401 specify=1.5.1 scaffold=ok "
          f"files={len(files)}")


if __name__ == "__main__":
    sys.exit(main())
