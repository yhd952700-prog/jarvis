"""Restic whole-official POC (Actions only, heavy).

Downloads the official restic 0.20.0 linux_amd64 archive
from the upstream GitHub release, verifies sha256
against packaging/restic-manifest.json (the same pin the
package stager uses), then runs the official CLI end to
end on synthetic data: init, backup, snapshots, check,
restore, byte-compare. Password generated on the runner,
nothing persisted, no remote/account touched.
"""
import bz2
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads(
    (ROOT / "packaging/restic-manifest.json").read_text())
ARCHIVE = MANIFEST["archives"]["linux_amd64"]
URL = ("https://github.com/restic/restic/releases/download/"
       f"v0.20.0/{ARCHIVE['file']}")


def run(binary, env, *args, timeout=300):
    proc = subprocess.run([str(binary), *args], env=env,
                          capture_output=True, text=True,
                          timeout=timeout)
    assert proc.returncode == 0, (args, proc.stdout, proc.stderr)
    return proc.stdout


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        blob = urllib.request.urlopen(URL, timeout=300).read()
        digest = hashlib.sha256(blob).hexdigest()
        assert digest == ARCHIVE["sha256"], digest
        binary = tmp / "restic"
        binary.write_bytes(bz2.decompress(blob))
        binary.chmod(0o755)
        src = tmp / "src"
        src.mkdir()
        payload = secrets.token_bytes(65536)
        (src / "data.bin").write_bytes(payload)
        (src / "note.txt").write_text("jarvis backup poc\n")
        env = dict(os.environ)
        env["RESTIC_REPOSITORY"] = str(tmp / "repo")
        env["RESTIC_PASSWORD"] = secrets.token_hex(32)
        version = run(binary, env, "version")
        assert "0.20.0" in version, version
        run(binary, env, "init")
        out = run(binary, env, "backup", str(src), "--json")
        summary = json.loads(out.strip().splitlines()[-1])
        assert summary["snapshot_id"], summary
        snaps = json.loads(run(binary, env, "snapshots", "--json"))
        assert len(snaps) == 1, snaps
        run(binary, env, "check")
        restored = tmp / "restored"
        run(binary, env, "restore", "latest",
            "--target", str(restored))
        got = list(restored.rglob("data.bin"))
        assert len(got) == 1 and got[0].read_bytes() == payload
        print(f"RESTIC_POC PASS version=0.20.0 sha256={digest} "
              f"snapshot={summary['snapshot_id'][:12]} "
              f"files={summary.get('total_files_processed')}")


if __name__ == "__main__":
    main()
