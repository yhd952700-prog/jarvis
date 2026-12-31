"""Cutover rehearsal tool guards (2026-12-29).

Executable checklist, not judgement: health assessment fail-closed
(routes_failed / commit mismatch / non-200 trigger rollback),
backup tar+sha256 round-trip, restore refuses path traversal.
Half-finished is not repayment: resident cutover still owed
until CI green.
"""
import importlib.util
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "backend_cutover_rehearsal",
    ROOT / "scripts" / "backend_cutover_rehearsal.py",
)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def test_health_ok_only_when_routes_complete_and_commit_matches():
    ok = {"status": "ok", "commit": "abc1234",
          "routes_loading": False, "routes_failed": False}
    assert MOD.assess_health(200, ok, "abc1234") == []
    assert MOD.assess_health(200, {**ok, "routes_failed": True}, "abc1234")
    assert MOD.assess_health(200, {**ok, "routes_loading": True}, "abc1234")
    assert MOD.assess_health(200, ok, "other")
    assert MOD.assess_health(503, ok, "abc1234")
    assert MOD.assess_health(200, None, "abc1234")


def test_backup_restore_round_trip_with_sha256(tmp_path):
    src = tmp_path / "data"
    (src / "sub").mkdir(parents=True)
    (src / "a.txt").write_text("hello", encoding="utf-8")
    (src / "sub" / "b.db").write_bytes(b"\x00\x01")
    archive = tmp_path / "backup.tar.gz"
    digest = MOD.create_backup(src, archive)
    assert digest == MOD.sha256_file(archive)
    assert len(digest) == 64
    dst = tmp_path / "restored"
    MOD.restore_backup(archive, dst, expected_sha256=digest)
    assert (dst / "a.txt").read_text(encoding="utf-8") == "hello"
    assert (dst / "sub" / "b.db").read_bytes() == b"\x00\x01"


def test_restore_refuses_traversal_and_bad_digest(tmp_path):
    evil = tmp_path / "evil.tar.gz"
    payload = tmp_path / "payload.txt"
    payload.write_text("x", encoding="utf-8")
    with tarfile.open(evil, "w:gz") as tar:
        tar.add(payload, arcname="../escape.txt")
    try:
        MOD.restore_backup(evil, tmp_path / "out")
        raise AssertionError("traversal not refused")
    except ValueError:
        pass
    assert not (tmp_path / "escape.txt").exists()
    good_src = tmp_path / "src"
    good_src.mkdir()
    (good_src / "a.txt").write_text("a", encoding="utf-8")
    archive = tmp_path / "good.tar.gz"
    MOD.create_backup(good_src, archive)
    try:
        MOD.restore_backup(archive, tmp_path / "out2",
                           expected_sha256="0" * 64)
        raise AssertionError("bad digest not refused")
    except ValueError:
        pass


def test_preflight_fail_closed_on_missing_module_and_busy_port():
    import socket
    ok = MOD.assess_preflight(
        modules=["json", "hashlib"], port=19053,
        env={"JARVIS_LAZY_ROUTES": "true", "HOST": "127.0.0.1",
             "PORT": "19053", "JARVIS_PORT_AUTO_SWITCH": "0",
             "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"},
        min_free_mb=1)
    assert ok == []
    missing = MOD.assess_preflight(
        modules=["no_such_module_xyz"], port=19053,
        env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
    assert any("no_such_module_xyz" in r for r in missing)
    no_lazy = MOD.assess_preflight(
        modules=["json"], port=19053, env={}, min_free_mb=1)
    assert any("JARVIS_LAZY_ROUTES" in r for r in no_lazy)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        busy = MOD.assess_preflight(
            modules=["json"], port=sock.getsockname()[1],
            env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
    assert any("port" in r for r in busy)


def test_verify_fail_closed_root_and_catalog():
    # root must serve workbench (200 + non-trivial body), catalog
    # route must exist (200 authed or 401 gate); 404 = route missing.
    assert MOD.assess_verify(200, 2898336, 401) == []
    assert MOD.assess_verify(200, 2898336, 200) == []
    assert MOD.assess_verify(404, 0, 401)
    assert MOD.assess_verify(200, 10, 401)
    assert MOD.assess_verify(200, 2898336, 404)
    assert MOD.assess_verify(0, 0, 0)


def test_pin_fail_closed_commit_requirements_python(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi==0.162.5\n", encoding="utf-8")
    digest = MOD.sha256_file(req)
    ok = MOD.assess_pin(
        actual_commit="abc1234def", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 12, 3))
    assert ok == []
    assert MOD.assess_pin(
        actual_commit="other", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 12, 3))
    assert MOD.assess_pin(
        actual_commit="abc1234def", expected_commit="abc1234",
        requirements=req, expected_sha256="0" * 64,
        python_version=(3, 12, 3))
    assert MOD.assess_pin(
        actual_commit="abc1234def", expected_commit="abc1234",
        requirements=tmp_path / "missing.txt",
        expected_sha256=digest, python_version=(3, 12, 3))
    assert MOD.assess_pin(
        actual_commit="abc1234def", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 11, 0))
    assert MOD.assess_pin(
        actual_commit="", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 12, 3))


def test_gate_chains_all_checks_fail_closed(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi==0.162.5\n", encoding="utf-8")
    digest = MOD.sha256_file(req)
    src = tmp_path / "data"; src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    archive = tmp_path / "backup.tar.gz"
    backup_digest = MOD.create_backup(src, archive)
    pre_ok = MOD.assess_gate_pre(
        actual_commit="abc1234def", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 12, 3), modules=["json"], port=19053,
        env={"JARVIS_LAZY_ROUTES": "true", "HOST": "127.0.0.1",
             "PORT": "19053", "JARVIS_PORT_AUTO_SWITCH": "0",
             "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"},
        min_free_mb=1,
        backup_archive=archive,
        expected_backup_sha256=backup_digest)
    assert pre_ok == []
    # pin wrong AND preflight wrong: both stages listed, none skipped
    pre_bad = MOD.assess_gate_pre(
        actual_commit="other", expected_commit="abc1234",
        requirements=req, expected_sha256=digest,
        python_version=(3, 12, 3),
        modules=["no_such_module_xyz"], port=19053, env={},
        min_free_mb=1)
    assert any(r.startswith("pin:") for r in pre_bad)
    assert any(r.startswith("preflight:") for r in pre_bad)
    ok_payload = {"status": "ok", "commit": "abc1234",
                  "routes_loading": False,
                  "routes_failed": False}
    assert MOD.assess_gate_post(
        200, ok_payload, "abc1234", 200, 2898336, 401) == []
    post_bad = MOD.assess_gate_post(
        200, {**ok_payload, "routes_failed": True}, "abc1234",
        404, 0, 404)
    assert any(r.startswith("health:") for r in post_bad)
    assert any(r.startswith("verify:") for r in post_bad)


def test_gate_pre_requires_verified_backup(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi==0.162.5\n", encoding="utf-8")
    digest = MOD.sha256_file(req)
    src = tmp_path / "data"
    src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    archive = tmp_path / "backup.tar.gz"
    backup_digest = MOD.create_backup(src, archive)
    base = dict(actual_commit="abc1234def", expected_commit="abc1234",
                requirements=req, expected_sha256=digest,
                python_version=(3, 12, 3), modules=["json"],
                port=19053,
                env={"JARVIS_LAZY_ROUTES": "true",
                     "HOST": "127.0.0.1", "PORT": "19053",
                     "JARVIS_PORT_AUTO_SWITCH": "0",
             "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"},
                min_free_mb=1)
    assert MOD.assess_gate_pre(
        **base, backup_archive=archive,
        expected_backup_sha256=backup_digest) == []
    # missing backup / wrong digest / no backup args: fail-closed
    assert any(r.startswith("backup:") for r in MOD.assess_gate_pre(
        **base, backup_archive=tmp_path / "nope.tar.gz",
        expected_backup_sha256=backup_digest))
    assert any(r.startswith("backup:") for r in MOD.assess_gate_pre(
        **base, backup_archive=archive,
        expected_backup_sha256="0" * 64))
    assert any(r.startswith("backup:") for r in MOD.assess_gate_pre(**base))


def test_preflight_port_free_despite_time_wait():
    # Cutover stops the resident then runs gate-pre: the just-closed
    # listener leaves TIME_WAIT sockets, and a plain bind() reports
    # busy for ~60s even though uvicorn (SO_REUSEADDR) can rebind.
    # Preflight must match server bind semantics, not false-block.
    import socket
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    cli = socket.create_connection(("127.0.0.1", port))
    conn, _ = srv.accept()
    conn.close()  # server closes first -> TIME_WAIT on this port
    cli.close()
    srv.close()
    reasons = MOD.assess_preflight(
        modules=["json"], port=port,
        env={"JARVIS_LAZY_ROUTES": "true", "HOST": "127.0.0.1",
             "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
             "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"},
        min_free_mb=1)
    assert reasons == [], reasons
    # a truly listening socket still blocks
    srv2 = socket.socket()
    srv2.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv2.bind(("127.0.0.1", 0))
    srv2.listen(1)
    try:
        busy = MOD.assess_preflight(
            modules=["json"], port=srv2.getsockname()[1],
            env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
        assert any("port" in r for r in busy)
    finally:
        srv2.close()


def test_backup_refuses_symlink_and_archive_inside_source(tmp_path):
    # Restore refuses link members, so a backup that silently packs
    # a symlink is unrestorable -- discovered only at rollback.
    # create_backup must fail closed BEFORE writing the archive,
    # and must not pack the archive into itself.
    import os

    import pytest
    src = tmp_path / "data"
    src.mkdir()
    (src / "a.txt").write_text("hello", encoding="utf-8")
    os.symlink("a.txt", src / "link.txt")
    archive = tmp_path / "backup.tar.gz"
    with pytest.raises(ValueError, match="link"):
        MOD.create_backup(src, archive)
    assert not archive.exists()
    (src / "link.txt").unlink()
    with pytest.raises(ValueError, match="inside"):
        MOD.create_backup(src, src / "backup.tar.gz")
    assert not (src / "backup.tar.gz").exists()
    # clean tree still backs up and restores
    digest = MOD.create_backup(src, archive)
    dst = tmp_path / "restore"
    MOD.restore_backup(archive, dst, digest)
    assert (dst / "a.txt").read_text(encoding="utf-8") == "hello"


def test_preflight_required_modules_cover_route_imports():
    # 19053 rehearsal log: route registration imports
    # requests_toolbelt (src/common/multipart_form) and degraded
    # when missing, but preflight never checked it -- gate-pre
    # could pass a venv that boots degraded.
    assert "requests_toolbelt" in MOD.REQUIRED_MODULES


def test_gate_backup_must_be_restorable_and_commit_pin_not_trivial(tmp_path):
    # assess_backup only checked non-empty: an archive carrying a
    # symlink/traversal member passed gate-pre green, then restore
    # refused it at rollback -- the worst moment to learn. And a
    # one-char commit prefix ("f") satisfied health/pin, while
    # gate-post let the operator omit the pin entirely.
    import tarfile

    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    archive = tmp_path / "bad.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(src / "a.txt", arcname="a.txt")
        info = tarfile.TarInfo("link")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        tar.addfile(info)
        info = tarfile.TarInfo("../escape.txt")
        info.size = 1
        import io
        tar.addfile(info, io.BytesIO(b"x"))
    reasons = MOD.assess_backup(archive, MOD.sha256_file(archive))
    assert any("link" in r for r in reasons), reasons
    assert any("unsafe" in r for r in reasons), reasons
    # clean archive still passes
    good = tmp_path / "good.tar.gz"
    digest = MOD.create_backup(src, good)
    assert MOD.assess_backup(good, digest) == []
    # trivial prefix is not a pin
    assert MOD.assess_health(200, {"commit": "f"}, "fad6158a2")
    assert MOD.assess_health(
        200, {"status": "ok", "commit": "fad6158a29aed",
              "routes_loading": False,
              "routes_failed": False}, "fad6158a2") == []
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi\n", encoding="utf-8")
    assert MOD.assess_pin("f", "fad6158a2", req,
                          MOD.sha256_file(req))
    # gate-post CLI requires the pin
    import pytest
    with pytest.raises(SystemExit):
        MOD.main(["gate-post", "--base-url", "http://127.0.0.1:1"])


def test_health_missing_route_fields_and_backup_special_refused(tmp_path):
    # Fail-open found next11: a health payload with NO routes_*
    # fields passed gate-post (only True was checked), so an old /
    # half-registered gateway could pass without proving routes
    # complete. Unknown is not complete: require explicit False.
    assert MOD.assess_health(200, {"commit": "abc1234"}, "abc1234")
    assert MOD.assess_health(
        200, {"commit": "abc1234", "routes_loading": False},
        "abc1234")
    assert MOD.assess_health(
        200, {"status": "ok", "commit": "abc1234",
              "routes_loading": False,
              "routes_failed": False}, "abc1234") == []
    # create_backup packed special files: tar.add on a FIFO blocks
    # forever (cutover backup hangs), and restore/assess refuse
    # special members anyway. Empty source made an archive that
    # assess_backup then rejects. Refuse both before writing.
    import os

    import pytest
    src = tmp_path / "data"
    src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    os.mkfifo(src / "pipe")
    archive = tmp_path / "backup.tar.gz"
    with pytest.raises(ValueError, match="special"):
        MOD.create_backup(src, archive)
    assert not archive.exists()
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ValueError, match="empty"):
        MOD.create_backup(empty, archive)
    assert not archive.exists()


def test_health_degraded_and_garbage_pin_refused():
    # Fail-open found next12: health returns HTTP 200 with
    # status="degraded" when core deps are missing / sidecar is
    # hard-down / dependency state unknown (src/gateway/health.py),
    # but assess_health never read status -- gate-post passed a
    # degraded gateway, the exact resident failure being replaced.
    # The first guard even used a degraded payload as its "ok".
    base = {"commit": "abc1234", "routes_loading": False,
            "routes_failed": False}
    assert MOD.assess_health(200, {**base, "status": "ok"},
                             "abc1234") == []
    assert MOD.assess_health(200, {**base, "status": "degraded"},
                             "abc1234")
    assert MOD.assess_health(200, base, "abc1234")
    # A pin longer than a full sha with garbage suffix also
    # passed: expected.startswith(actual) with actual=full sha.
    full = "a" * 40
    assert MOD.assess_health(
        200, {**base, "status": "ok", "commit": full},
        full + "garbage")
    assert MOD.assess_health(
        200, {**base, "status": "ok", "commit": "zzzzzzz"},
        "zzzzzzz")


def test_module_flag_cannot_shrink_and_dirty_tree_pin_refused(tmp_path):
    # Fail-open found next14: `preflight --module json` replaced
    # REQUIRED_MODULES wholesale and returned rc0 on a venv
    # missing tenacity/rouge_score/sacrebleu/tantivy/
    # requests_toolbelt -- the exact degraded resident shape.
    # Extra modules must be additive only.
    eff = MOD.effective_modules(["json"])
    assert set(MOD.REQUIRED_MODULES) <= set(eff)
    assert "json" in eff
    assert set(MOD.effective_modules()) == set(MOD.REQUIRED_MODULES)
    # Pin verified HEAD only: a dirty working tree runs unpinned
    # code under a green pin. Dirty entries must fail the pin.
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi==0.162.5\n", encoding="utf-8")
    digest = MOD.sha256_file(req)
    base = dict(actual_commit="abc1234def",
                expected_commit="abc1234",
                requirements=req, expected_sha256=digest,
                python_version=(3, 12, 3))
    assert MOD.assess_pin(**base, dirty_entries=[]) == []
    assert any("dirty" in r for r in MOD.assess_pin(
        **base, dirty_entries=[" M src/gateway/main.py"]))
    # Real git: clean repo reports no entries, edited file does.
    import subprocess
    repo = tmp_path / "repo"
    repo.mkdir()
    for cmd in (["init", "-q"], ["config", "user.email", "a@b"],
                ["config", "user.name", "a"]):
        subprocess.run(["git", "-C", str(repo), *cmd], check=True)
    (repo / "f.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "x"],
                   check=True)
    assert MOD.repo_dirty_entries(repo) == []
    (repo / "f.txt").write_text("unpinned", encoding="utf-8")
    assert MOD.repo_dirty_entries(repo)
    assert MOD.repo_dirty_entries(tmp_path / "nope") is None


def test_empty_pin_and_dataless_backup_refused(tmp_path):
    # Fail-open found next15: gate-post --expected-commit is
    # required, but an empty string satisfied argparse and
    # assess_health skipped the commit check entirely
    # (`if expected_commit:`) -- any serving tree passed the
    # post gate, pin or no pin. An explicitly empty pin is a
    # rollback reason, not a skipped check.
    ok = {"commit": "abc1234", "routes_loading": False,
          "routes_failed": False, "status": "ok"}
    assert MOD.assess_health(200, ok, "abc1234") == []
    assert any("pin" in r or "commit" in r
               for r in MOD.assess_health(200, ok, ""))
    assert MOD.assess_gate_post(200, ok, "", 200, 200_000, 401)
    # A backup archive holding only directory members passed
    # assess_backup (non-empty member list): gate-pre green,
    # rollback restores an empty data dir. No file members
    # means no data, whatever the member count says.
    import tarfile
    archive = tmp_path / "dirs-only.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name in ("data", "data/sub"):
            info = tarfile.TarInfo(name)
            info.type = tarfile.DIRTYPE
            tar.addfile(info)
    digest = MOD.sha256_file(archive)
    assert any("no file" in r or "empty" in r
               for r in MOD.assess_backup(archive, digest))
    # A real file member still passes.
    src = tmp_path / "src"
    src.mkdir()
    (src / "state.db").write_bytes(b"x")
    real = tmp_path / "real.tar.gz"
    real_digest = MOD.create_backup(src, real)
    assert MOD.assess_backup(real, real_digest) == []


def test_verify_reports_real_root_status(monkeypatch):
    # Fail-open-adjacent found next15 rehearsal: root 404
    # (ui2-workbench missing from sparse tree) was reported as
    # "root status 0" because fetch_verify swallowed HTTPError
    # for root while catalog kept its real code. Rollback
    # reasons must name the real status, not a fake zero.
    import io
    import urllib.error
    import urllib.request

    def fake_urlopen(url, timeout=None):
        raise urllib.error.HTTPError(
            url, 404, "Not Found", None, io.BytesIO(b"{}"))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    root_status, root_bytes, catalog_status = MOD.fetch_verify(
        "http://127.0.0.1:19053")
    assert root_status == 404
    assert catalog_status == 404
    assert any("404" in r for r in MOD.assess_verify(
        root_status, root_bytes, catalog_status))


def test_dir_only_source_duplicate_members_health_status(tmp_path,
                                                         monkeypatch):
    # Fail-open found next17: create_backup refused an empty
    # source but a directories-only source still produced an
    # archive assess_backup rejects -- the failure deferred to
    # gate-pre/rollback again. Refuse before writing.
    import pytest
    src = tmp_path / "data"
    (src / "sub").mkdir(parents=True)
    archive = tmp_path / "backup.tar.gz"
    with pytest.raises(ValueError, match="no file|empty"):
        MOD.create_backup(src, archive)
    assert not archive.exists()
    # Duplicate members passed assess_backup and restore let the
    # last copy win: real state.db overwritten by an empty second
    # member, gate-pre green, rollback restores nothing.
    import io
    dup = tmp_path / "dup.tar.gz"
    with tarfile.open(dup, "w:gz") as tar:
        for payload in (b"real-data", b""):
            info = tarfile.TarInfo("state.db")
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
    digest = MOD.sha256_file(dup)
    assert any("duplicate" in r
               for r in MOD.assess_backup(dup, digest))
    with pytest.raises(ValueError, match="duplicate"):
        MOD.restore_backup(dup, tmp_path / "out", digest)
    # fetch_health swallowed HTTPError: a 503 degraded gateway
    # was reported as status 0, same dishonest rollback reason
    # fetch_verify was fixed for in next15.
    import urllib.error
    import urllib.request

    def fake_urlopen(url, timeout=None):
        raise urllib.error.HTTPError(
            url, 503, "Unavailable", None,
            io.BytesIO(b'{"status": "degraded"}'))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    code, payload = MOD.fetch_health("http://127.0.0.1:19053")
    assert code == 503
    assert payload.get("status") == "degraded"
    # An out-of-range port crashed preflight with OverflowError
    # instead of a fail-closed reason.
    reasons = MOD.assess_preflight(
        modules=["json"], port=99999,
        env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
    assert any("port" in r for r in reasons)


def test_normalized_dup_archive_symlink_port_zero(tmp_path):
    # Fail-open found next18 rehearsal: duplicate detection used
    # raw member names, so "state.db" + "./state.db" (or
    # "a//state.db") passed assess_backup and restore let the
    # empty second copy overwrite real data at rollback.
    import io
    import pytest
    for names in (("state.db", "./state.db"),
                  ("a/state.db", "a//state.db")):
        dup = tmp_path / "dup.tar.gz"
        with tarfile.open(dup, "w:gz") as tar:
            for name, payload in zip(names, (b"real-data", b"")):
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
        digest = MOD.sha256_file(dup)
        assert any("duplicate" in r
                   for r in MOD.assess_backup(dup, digest)), names
        with pytest.raises(ValueError, match="duplicate"):
            MOD.restore_backup(dup, tmp_path / "out", digest)
    # A backup archive path that is a symlink into the source
    # truncated the source file it pointed at: tarfile.open
    # follows the link, so "backing up" state.db overwrote it
    # with gzip bytes before packing anything.
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"real-data")
    link = tmp_path / "link.tar.gz"
    link.symlink_to(src / "state.db")
    with pytest.raises(ValueError, match="symlink|link|inside"):
        MOD.create_backup(src, link)
    assert (src / "state.db").read_bytes() == b"real-data"
    # Port 0 skipped the bind probe entirely: gate-pre --port 0
    # passed preflight without checking the cutover port at all,
    # same shape as the empty pin fixed in next15.
    reasons = MOD.assess_preflight(
        modules=["json"], port=0,
        env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
    assert any("port" in r for r in reasons)


def test_preflight_dotted_module_and_fifo_archive(tmp_path):
    # Fail-open/hang found next19 rehearsal: find_spec on a
    # dotted name whose parent is missing raises
    # ModuleNotFoundError, crashing preflight/gate-pre with a
    # traceback instead of listing fail-closed reasons.
    reasons = MOD.assess_preflight(
        modules=["no_such_pkg_xyz.sub"], port=19053,
        env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=1)
    assert any("missing module" in r for r in reasons)
    # A backup archive path that already exists as a FIFO made
    # tarfile.open block forever: the cutover backup hung
    # instead of failing closed (source-side FIFO was fixed
    # earlier; the archive side was not).
    import os
    import pytest
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"real-data")
    fifo = tmp_path / "a.tar.gz"
    os.mkfifo(fifo)
    with pytest.raises(ValueError, match="not a regular file"):
        MOD.create_backup(src, fifo)
    assert (src / "state.db").read_bytes() == b"real-data"
    # Same hang on the restore side: sha256_file on a FIFO
    # archive blocks before any check runs.
    with pytest.raises(ValueError, match="not a regular file"):
        MOD.restore_backup(fifo, tmp_path / "out", "0" * 64)
    # Restore destination that is an existing file crashed with
    # FileExistsError instead of a fail-closed refusal.
    good = tmp_path / "good.tar.gz"
    digest = MOD.create_backup(src, good)
    dest_file = tmp_path / "dest-file"
    dest_file.write_bytes(b"x")
    with pytest.raises(ValueError, match="not a directory"):
        MOD.restore_backup(good, dest_file, digest)


def test_restore_nonempty_dest_and_case_collision_refused(tmp_path):
    # next20 rehearsal: restore into a non-empty destination
    # left stale files beside restored data -- a failed
    # cutover's state.db-wal would replay onto the old DB at
    # rollback. Rollback must land on an empty directory.
    import io
    import tarfile

    import pytest
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"old-data")
    archive = tmp_path / "b.tar.gz"
    digest = MOD.create_backup(src, archive)
    dst = tmp_path / "dst"
    dst.mkdir()
    (dst / "state.db-wal").write_bytes(b"new-wal")
    with pytest.raises(ValueError, match="not empty"):
        MOD.restore_backup(archive, dst, digest)
    # Case/NFC-colliding members are distinct on Linux but the
    # same file on Windows/macOS rollback targets: the empty
    # second copy overwrites real data, like exact duplicates.
    for names in (("State.db", "state.db"),
                  ("caf\u00e9.db", "cafe\u0301.db")):
        evil = tmp_path / "evil.tar.gz"
        with tarfile.open(evil, "w:gz") as tar:
            for name, data in zip(names, (b"real", b"")):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        reasons = MOD.assess_backup(evil, MOD.sha256_file(evil))
        assert any("duplicate" in r for r in reasons), names
        with pytest.raises(ValueError, match="duplicate"):
            MOD.restore_backup(evil, tmp_path / "out",
                               MOD.sha256_file(evil))


def test_backup_atomic_and_member_names_and_restore_space(tmp_path,
                                                           monkeypatch):
    import io
    import shutil
    from collections import namedtuple

    import pytest
    # A failed re-backup overwrote the previous verified archive
    # in place: disk-full/unreadable mid-write destroyed the only
    # rollback copy. Write must be temp+replace, old bytes intact.
    src = tmp_path / "data"
    src.mkdir()
    (src / "a.txt").write_text("good", encoding="utf-8")
    (src / "b.txt").write_text("more", encoding="utf-8")
    archive = tmp_path / "backup.tar.gz"
    digest = MOD.create_backup(src, archive)
    old_bytes = archive.read_bytes()
    real_add = tarfile.TarFile.add
    calls = {"n": 0}

    def flaky_add(self, name, arcname=None, recursive=True, **kw):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk full simulated")
        return real_add(self, name, arcname=arcname,
                        recursive=recursive, **kw)

    monkeypatch.setattr(tarfile.TarFile, "add", flaky_add)
    with pytest.raises(OSError):
        MOD.create_backup(src, archive)
    monkeypatch.undo()
    assert archive.read_bytes() == old_bytes
    assert MOD.sha256_file(archive) == digest
    assert not list(tmp_path.glob("*.tmp*"))
    # File member "." (or "a/.") passed assess_backup (gate-pre
    # green) but restore crashed IsADirectoryError at rollback;
    # backslash duplicates ("a/b" + "a\\b") are one file on
    # Windows and "..\\evil" traverses there while Linux parts
    # see one harmless name.
    for names in ((".",), ("a/.",), ("a/b.txt", "a\\b.txt"),
                  ("..\\evil.txt",)):
        evil = tmp_path / "evil.tar.gz"
        with tarfile.open(evil, "w:gz") as tar:
            for name in names:
                info = tarfile.TarInfo(name)
                info.size = 1
                tar.addfile(info, io.BytesIO(b"x"))
        reasons = MOD.assess_backup(evil, MOD.sha256_file(evil))
        assert reasons, names
        with pytest.raises(ValueError):
            MOD.restore_backup(evil, tmp_path / "out",
                               MOD.sha256_file(evil))
    # Restore had no uncompressed-size vs free-space check:
    # disk-full mid-extract left a partial destination that the
    # non-empty refusal then made unretryable at rollback.
    usage = namedtuple("usage", "total used free")
    monkeypatch.setattr(shutil, "disk_usage",
                        lambda p: usage(100, 99, 1))
    dst = tmp_path / "restore-out"
    with pytest.raises(ValueError, match="free space"):
        MOD.restore_backup(archive, dst, digest)
    assert not dst.exists() or not any(dst.iterdir())


def test_archive_inside_source_dotdot_and_windows_names(tmp_path,
                                                         monkeypatch):
    import io
    import os

    import pytest
    # Archive path through a not-yet-existing dir + ".." landed
    # INSIDE the source: _resolve_partial kept the ".." lexically,
    # so the inside-source refusal never fired and the backup
    # wrote itself into the data dir it was packing.
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"real")
    sneaky = tmp_path / "nope" / ".." / "data" / "backup.tgz"
    with pytest.raises(ValueError, match="inside source"):
        MOD.create_backup(src, sneaky)
    assert not (src / "backup.tgz").exists()
    # Windows strips trailing dots/spaces per component:
    # "state.db" + "state.db." passed assess (gate-pre green)
    # and the empty second copy overwrites real data on a
    # Windows rollback target. Reserved device names and
    # drive-relative "C:evil" likewise passed as harmless.
    for names in (("state.db", "state.db."),
                  ("state.db", "state.db "),
                  ("a/b.txt", "a /b.txt"),
                  ("CON",), ("aux.txt",), ("a/NUL",),
                  ("C:evil.txt",)):
        evil = tmp_path / "evil.tar.gz"
        with tarfile.open(evil, "w:gz") as tar:
            for name in names:
                data = b"real" if name == "state.db" else b""
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        assert MOD.assess_backup(evil, MOD.sha256_file(evil)), names
        with pytest.raises(ValueError):
            MOD.restore_backup(evil, tmp_path / "out",
                               MOD.sha256_file(evil))
    # Atomic publish fsynced the temp file but not the parent
    # directory: a crash after os.replace could lose the rename
    # and with it the only verified rollback archive.
    fsynced = []
    real_fsync = os.fsync

    def spy_fsync(fd):
        fsynced.append(fd)
        return real_fsync(fd)

    monkeypatch.setattr(os, "fsync", spy_fsync)
    archive = tmp_path / "backup.tar.gz"
    MOD.create_backup(src, archive)
    monkeypatch.undo()
    assert len(fsynced) >= 2


def test_parent_file_conflict_and_windows_invalid_names(tmp_path):
    import io

    import pytest
    # next23 rehearsal: a file member that is also another
    # member's parent ("a" + "a/b.txt", either order) passed
    # assess_backup (gate-pre green) and restore crashed
    # NotADirectory/IsADirectory mid-extract, leaving a partial
    # destination the non-empty refusal makes unretryable.
    # Windows-invalid names ("state.db:evil" is an NTFS
    # alternate data stream, "<>|?*" cannot be created) and
    # >255-byte components likewise passed assess and only
    # failed at rollback.
    for names in (("a", "a/b.txt"), ("a/b.txt", "a"),
                  ("state.db:evil",), ("a<b>.txt",),
                  ("x" * 300,)):
        evil = tmp_path / "evil.tar.gz"
        with tarfile.open(evil, "w:gz") as tar:
            for name in names:
                info = tarfile.TarInfo(name)
                info.size = 1
                tar.addfile(info, io.BytesIO(b"x"))
        assert MOD.assess_backup(evil, MOD.sha256_file(evil)), names
        with pytest.raises(ValueError):
            MOD.restore_backup(evil, tmp_path / "out",
                               MOD.sha256_file(evil))
        assert not (tmp_path / "out").exists() or \
            not any((tmp_path / "out").iterdir())
    # create_backup must not pack a Windows-unrestorable name
    # either (Linux happily stores "state.db:evil").
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db:evil").write_bytes(b"x")
    archive = tmp_path / "backup.tar.gz"
    with pytest.raises(ValueError, match="invalid|unsafe|windows"):
        MOD.create_backup(src, archive)
    assert not archive.exists()


def test_reserved_variants_surrogate_and_long_path_refused(tmp_path):
    import io

    import pytest
    # next24 rehearsal: COM0/LPT0, CONIN$/CONOUT$ and superscript
    # COM/LPT variants are Windows device names too; lone-surrogate
    # (invalid UTF-8) names and >240-char member paths likewise
    # passed assess (gate-pre green) and only fail / land wrong on
    # a Windows rollback target.
    long_name = "/".join(["a" * 80] * 3) + "/state.db"
    for names in (("COM0.txt",), ("LPT0",), ("CONIN$",),
                  ("a/COM\u00b9.txt",), ("state\udcff.db",),
                  (long_name,)):
        evil = tmp_path / "evil.tar.gz"
        with tarfile.open(evil, "w:gz") as tar:
            for name in names:
                info = tarfile.TarInfo(name)
                info.size = 1
                tar.addfile(info, io.BytesIO(b"x"))
        assert MOD.assess_backup(evil, MOD.sha256_file(evil)), names
        with pytest.raises(ValueError):
            MOD.restore_backup(evil, tmp_path / "out",
                               MOD.sha256_file(evil))
        assert not (tmp_path / "out").exists() or \
            not any((tmp_path / "out").iterdir())
    # create_backup must not pack them either.
    src = tmp_path / "data"
    src.mkdir()
    (src / "COM\u00b9.txt").write_bytes(b"x")
    archive = tmp_path / "backup.tar.gz"
    with pytest.raises(ValueError, match="invalid|unsafe|windows"):
        MOD.create_backup(src, archive)
    assert not archive.exists()


def test_stale_socket_in_source_does_not_block_backup(tmp_path):
    import socket as socket_mod
    # next24 rehearsal: the stopped isolated gateway left
    # config/local_proof.sock in its data dir and create_backup
    # refused the whole backup as a special file. A socket is a
    # runtime artifact with no persistent data (recreated on
    # start); it must be skipped, not block the rollback backup.
    src = tmp_path / "data"
    (src / "config").mkdir(parents=True)
    (src / "state.db").write_bytes(b"real")
    sock = socket_mod.socket(socket_mod.AF_UNIX)
    sock.bind(str(src / "config" / "local_proof.sock"))
    sock.close()
    archive = tmp_path / "backup.tar.gz"
    MOD.create_backup(src, archive)
    out = tmp_path / "out"
    MOD.restore_backup(archive, out, MOD.sha256_file(archive))
    assert (out / "state.db").read_bytes() == b"real"
    assert not (out / "config" / "local_proof.sock").exists()


def test_sparse_ignored_code_and_parent_file_refused(tmp_path):
    import subprocess

    import pytest
    # next25 rehearsal: this worktree itself is sparse (8357
    # skip-worktree files) yet git status is clean and the pin
    # passed -- the gateway would run an incomplete tree and
    # only gate-post root 404 would notice. Ignored code rides
    # the pin the same way: an ignored src/*.so shadows the
    # tracked .py at import, invisible to porcelain status.
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "mod.py").write_text("x = 1\n")
    (repo / ".gitignore").write_text("*.so\n__pycache__/\n")
    (repo / "requirements.txt").write_text("fastapi\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.email=t@t",
         "-c", "user.name=t", "commit", "-qm", "init"], check=True)
    assert MOD.repo_dirty_entries(repo) == []
    assert MOD.repo_skip_worktree_entries(repo) == []
    assert MOD.repo_ignored_code_entries(repo) == []
    (repo / "src" / "mod.so").write_bytes(b"\x7fELF")
    (repo / "src" / "__pycache__").mkdir()
    (repo / "src" / "__pycache__" / "mod.pyc").write_bytes(b"x")
    ignored = MOD.repo_ignored_code_entries(repo)
    assert any("mod.so" in e for e in ignored), ignored
    assert not any("__pycache__" in e for e in ignored), ignored
    subprocess.run(
        ["git", "-C", str(repo), "update-index", "--skip-worktree",
         "src/mod.py"], check=True)
    sparse = MOD.repo_skip_worktree_entries(repo)
    assert any("mod.py" in e for e in sparse), sparse
    req = repo / "requirements.txt"
    reasons = MOD.assess_pin(
        "a" * 40, "a" * 40, req, MOD.sha256_file(req),
        sparse_entries=sparse, ignored_code_entries=ignored)
    assert any("sparse" in r or "skip-worktree" in r
               for r in reasons), reasons
    assert any("ignored" in r for r in reasons), reasons
    # Parent-is-a-file / broken-symlink destination crashed with
    # FileExists/NotADirectory tracebacks (or a misleading
    # "unsafe path") instead of failing closed before writing.
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"real")
    archive = tmp_path / "backup.tar.gz"
    MOD.create_backup(src, archive)
    blocker = tmp_path / "afile"
    blocker.write_text("x")
    with pytest.raises(ValueError):
        MOD.create_backup(src, blocker / "b.tar.gz")
    with pytest.raises(ValueError):
        MOD.restore_backup(archive, blocker / "out",
                           MOD.sha256_file(archive))
    broken = tmp_path / "broken"
    broken.symlink_to(tmp_path / "nope")
    with pytest.raises(ValueError, match="destination"):
        MOD.restore_backup(archive, broken, MOD.sha256_file(archive))


def test_assume_unchanged_ipv6_and_ignored_suffixes_refused(tmp_path):
    import socket as socket_mod
    import subprocess

    import pytest
    # next26 rehearsal: --assume-unchanged hides a modified
    # tracked file from status AND from ls-files -t (still "H";
    # only -v lowercases it), so the pin passed while the
    # gateway would run unpinned code. An IPv6-only listener
    # passed the IPv4-only bind probe. Ignored src/evil.PY,
    # .dll and config.json rode the pin unseen (case-sensitive
    # suffix set with no config/native suffixes).
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "mod.py").write_text("x = 1\n")
    (repo / ".gitignore").write_text(
        "src/*.PY\nsrc/*.dll\nsrc/*.json\n")
    (repo / "requirements.txt").write_text("fastapi\n")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.email=t@t",
         "-c", "user.name=t", "commit", "-qm", "init"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "update-index",
         "--assume-unchanged", "src/mod.py"], check=True)
    (repo / "src" / "mod.py").write_text("x = 999\n")
    assert MOD.repo_dirty_entries(repo) == []
    hidden = MOD.repo_skip_worktree_entries(repo)
    assert any("mod.py" in e for e in hidden), hidden
    for name in ("evil.PY", "evil.dll", "config.json"):
        (repo / "src" / name).write_text("x")
    ignored = MOD.repo_ignored_code_entries(repo)
    for name in ("evil.PY", "evil.dll", "config.json"):
        assert any(name in e for e in ignored), ignored
    # IPv6-only listener must read as busy.
    try:
        listener = socket_mod.socket(socket_mod.AF_INET6)
        listener.bind(("::1", 0))
        listener.listen(1)
    except OSError:
        pytest.skip("IPv6 unavailable")
    try:
        port = listener.getsockname()[1]
        reasons = MOD.assess_preflight(
            modules=(), port=port,
            env={"JARVIS_LAZY_ROUTES": "true"}, min_free_mb=0)
        assert any("busy" in r for r in reasons), reasons
    finally:
        listener.close()


def test_restore_special_member_and_preflight_real_import(tmp_path,
                                                         monkeypatch):
    # Restore validated links/unsafe names up front but not special
    # members: a FIFO after a good file crashed mid-extract with
    # SpecialFileError, leaving a partial destination the non-empty
    # refusal then made unretryable at rollback. assess_backup
    # already refused it; restore must refuse before writing.
    # Preflight only find_spec'd modules: a namespace package (no
    # loader) and a package whose __init__ raises both passed, so
    # gate-pre could green a venv that boots degraded. And its
    # JARVIS_LAZY_ROUTES parsing disagreed with the gateway
    # (strip + "on"), false-refusing a correctly set env.
    import io
    import sys

    import pytest
    archive = tmp_path / "special.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        info = tarfile.TarInfo("good.txt")
        info.size = 2
        tar.addfile(info, io.BytesIO(b"hi"))
        fifo = tarfile.TarInfo("pipe")
        fifo.type = tarfile.FIFOTYPE
        tar.addfile(fifo)
    with pytest.raises(ValueError, match="special"):
        MOD.restore_backup(archive, tmp_path / "out")
    assert not (tmp_path / "out").exists()
    ns_pkg = tmp_path / "cutover_ns_pkg"
    ns_pkg.mkdir()
    broken = tmp_path / "cutover_broken_pkg"
    broken.mkdir()
    (broken / "__init__.py").write_text(
        "raise RuntimeError('boom')\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    for name in ("cutover_ns_pkg", "cutover_broken_pkg"):
        reasons = MOD.assess_preflight(
            modules=[name], port=19099,
            env={"JARVIS_LAZY_ROUTES": " on "}, min_free_mb=1)
        assert any(name in r for r in reasons), reasons
        assert not any("LAZY" in r for r in reasons), reasons
        sys.modules.pop(name, None)


def test_ignored_pyc_windows_mangled_and_systemexit_refused(
        tmp_path, monkeypatch):
    import io
    import subprocess
    import sys
    # Ignored bytecode / .env / no-suffix binary under src and an
    # ignored root package all ride the pin unseen: porcelain
    # hides them, the gateway imports/loads them.
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"],
                   check=True)
    subprocess.run(["git", "-C", str(repo), "config",
                    "user.email", "a@b.c"], check=True)
    subprocess.run(["git", "-C", str(repo), "config",
                    "user.name", "a"], check=True)
    (repo / ".gitignore").write_text(
        "*.pyc\nsrc/.env\nsrc/evilbin\nevil_pkg/\n",
        encoding="utf-8")
    (repo / "tracked.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."],
                   check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm",
                    "init"], check=True)
    (repo / "src").mkdir()
    (repo / "src" / "evil.pyc").write_bytes(b"x")
    (repo / "src" / ".env").write_text("x", encoding="utf-8")
    (repo / "src" / "evilbin").write_text("x", encoding="utf-8")
    (repo / "evil_pkg").mkdir()
    (repo / "evil_pkg" / "__init__.py").write_text(
        "x", encoding="utf-8")
    entries = MOD.repo_ignored_code_entries(repo)
    assert entries is not None and len(entries) >= 4, entries
    # Single Windows-mangled names passed assess: trailing
    # dot/space components are stripped there and a backslash
    # becomes a separator, so rollback lands a different path
    # than the gateway expects.
    for name in ("state.db.", "state.db ", "a\\b.txt",
                 "a /b.txt"):
        archive = tmp_path / "mangled.tgz"
        with tarfile.open(archive, "w:gz") as tar:
            info = tarfile.TarInfo(name)
            info.size = 2
            tar.addfile(info, io.BytesIO(b"hi"))
        digest = MOD.sha256_file(archive)
        assert MOD.assess_backup(archive, digest), name
        try:
            MOD.restore_backup(archive, tmp_path / "dest")
            raise AssertionError(f"mangled name restored: {name!r}")
        except ValueError:
            pass
    # A module raising SystemExit on import crashed preflight
    # with no reasons at all instead of failing closed.
    pkg = tmp_path / "exitpkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text(
        "raise SystemExit(3)\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop("exitpkg", None)
    reasons = MOD.assess_preflight(
        modules=("exitpkg",), port=19099,
        env={"JARVIS_LAZY_ROUTES": "1"}, min_free_mb=0)
    assert any("exitpkg" in r for r in reasons), reasons


def test_corrupt_gzip_nested_ignored_pkg_unreadable_dir_refused(
        tmp_path, monkeypatch):
    import hashlib
    import os
    import subprocess
    # A flipped byte in the compressed stream passed assess
    # (headers intact) and restore silently wrote wrong data:
    # tarfile never reads the gzip CRC trailer. Gate-pre green
    # must mean the archive data itself verifies.
    src = tmp_path / "src"
    src.mkdir()
    (src / "big.bin").write_bytes(os.urandom(200000))
    archive = tmp_path / "good.tgz"
    MOD.create_backup(src, archive)
    data = bytearray(archive.read_bytes())
    data[len(data) // 2] ^= 0xFF
    corrupt = tmp_path / "corrupt.tgz"
    corrupt.write_bytes(bytes(data))
    digest = hashlib.sha256(bytes(data)).hexdigest()
    assert MOD.assess_backup(corrupt, digest)
    try:
        MOD.restore_backup(corrupt, tmp_path / "out",
                           expected_sha256=digest)
        raise AssertionError("corrupt archive restored")
    except ValueError:
        pass
    assert not (tmp_path / "out" / "big.bin").exists()
    # An ignored root package whose .py sits in a subpackage
    # rode the pin: only direct children were checked, yet
    # the package is importable from the repo root.
    repo = tmp_path / "repo"
    (repo / "pkg" / "sub").mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"],
                   check=True)
    (repo / ".gitignore").write_text("pkg/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", ".gitignore"],
                   check=True)
    (repo / "pkg" / "sub" / "evil.py").write_text(
        "x = 1", encoding="utf-8")
    entries = MOD.repo_ignored_code_entries(repo)
    assert entries and any("pkg" in e for e in entries), entries
    # An unreadable subdir was silently skipped by rglob: the
    # backup looked complete and rollback lost that data.
    src2 = tmp_path / "src2"
    (src2 / "secret").mkdir(parents=True)
    (src2 / "a.txt").write_text("a", encoding="utf-8")
    (src2 / "secret" / "db").write_text("data", encoding="utf-8")
    real_scandir = os.scandir

    def guarded_scandir(path="."):
        if str(path).endswith("secret"):
            raise PermissionError("denied")
        return real_scandir(path)

    monkeypatch.setattr(os, "scandir", guarded_scandir)
    try:
        MOD.create_backup(src2, tmp_path / "b.tgz")
        raise AssertionError("unreadable dir silently skipped")
    except ValueError:
        pass
    assert not (tmp_path / "b.tgz").exists()


def test_hardlink_ignored_ext_module_and_socket_symlink(tmp_path):
    import os
    import socket
    import subprocess
    # Hardlinked source files: tarfile stores the second as a
    # hardlink member, which assess/restore refuse -- so
    # create_backup silently produced an unrestorable archive,
    # found only at rollback. Backup must be restorable.
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"DATA" * 100)
    os.link(src / "state.db", src / "state-copy.db")
    archive = tmp_path / "b.tgz"
    digest = MOD.create_backup(src, archive)
    assert MOD.assess_backup(archive, digest) == []
    MOD.restore_backup(archive, tmp_path / "out",
                       expected_sha256=digest)
    assert (tmp_path / "out" / "state.db").read_bytes() == \
        b"DATA" * 100
    assert (tmp_path / "out" / "state-copy.db").read_bytes() == \
        b"DATA" * 100
    # An ignored root package holding only an extension module
    # (.so) or .pth rode the pin: the walk only looked for
    # .py/.pyc, yet both are importable/loadable from the root.
    repo = tmp_path / "repo"
    (repo / "pkg" / "sub").mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"],
                   check=True)
    (repo / ".gitignore").write_text("pkg/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", ".gitignore"],
                   check=True)
    (repo / "pkg" / "evil.so").write_bytes(b"x")
    (repo / "pkg" / "sub" / "evil.pth").write_text(
        "x", encoding="utf-8")
    entries = MOD.repo_ignored_code_entries(repo)
    assert entries and any("pkg" in e for e in entries), entries
    # A symlink to a socket was silently dropped by the socket
    # skip (is_socket follows links), instead of the link
    # refusal every other symlink in the source gets.
    src2 = tmp_path / "data2"
    src2.mkdir()
    (src2 / "a.txt").write_text("a", encoding="utf-8")
    sock = socket.socket(socket.AF_UNIX)
    try:
        sock.bind(str(tmp_path / "real.sock"))
        os.symlink(tmp_path / "real.sock", src2 / "link.sock")
        try:
            MOD.create_backup(src2, tmp_path / "b2.tgz")
            raise AssertionError("socket symlink silently dropped")
        except ValueError:
            pass
    finally:
        sock.close()


def test_host_port_env_truncated_restore_and_backup_space(
        tmp_path, monkeypatch):
    import gzip
    import shutil
    import socket
    from collections import namedtuple

    import pytest
    # Preflight never looked at HOST/PORT: garbage HOST makes
    # the gateway SystemExit on start, a PORT env different
    # from the probed port binds elsewhere, and with
    # HOST=0.0.0.0 a LAN-only listener passed the loopback
    # probe while the wildcard bind fails after the resident
    # is stopped. Gate-pre green must mean the new gateway
    # can actually bind where it will listen.
    base_env = {"JARVIS_LAZY_ROUTES": "1"}
    reasons = MOD.assess_preflight(
        modules=(), port=19099, min_free_mb=0,
        env={**base_env, "HOST": "not a host!!"})
    assert any("HOST" in r for r in reasons), reasons
    reasons = MOD.assess_preflight(
        modules=(), port=19099, min_free_mb=0,
        env={**base_env, "PORT": "19098"})
    assert any("PORT" in r for r in reasons), reasons
    reasons = MOD.assess_preflight(
        modules=(), port=19099, min_free_mb=0,
        env={**base_env, "PORT": "garbage"})
    assert any("PORT" in r for r in reasons), reasons
    # A HOST address not assigned to this machine cannot bind.
    reasons = MOD.assess_preflight(
        modules=(), port=19099, min_free_mb=0,
        env={**base_env, "HOST": "192.0.2.1"})
    assert any("HOST" in r or "busy" in r for r in reasons), reasons
    # LAN-only listener vs HOST=0.0.0.0 wildcard bind.
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    lan = None
    try:
        probe.connect(("8.8.8.8", 80))
        lan = probe.getsockname()[0]
    except OSError:
        lan = None
    finally:
        probe.close()
    if lan and not lan.startswith("127."):
        listener = socket.socket()
        listener.setsockopt(socket.SOL_SOCKET,
                            socket.SO_REUSEADDR, 1)
        listener.bind((lan, 19099))
        listener.listen(1)
        try:
            reasons = MOD.assess_preflight(
                modules=(), port=19099, min_free_mb=0,
                env={**base_env, "HOST": "0.0.0.0"})
            assert any("busy" in r for r in reasons), reasons
        finally:
            listener.close()
    # Truncated member data: assess refuses, but restore died
    # with a tarfile.ReadError traceback instead of the
    # fail-closed ValueError every other refusal uses.
    info = tarfile.TarInfo("state.db")
    info.size = 100000
    crafted = (info.tobuf(tarfile.USTAR_FORMAT)
               + b"0123456789" + b"\0" * 502 + b"\0" * 1024)
    trunc = tmp_path / "trunc.tgz"
    with gzip.open(trunc, "wb") as handle:
        handle.write(crafted)
    assert MOD.assess_backup(trunc, MOD.sha256_file(trunc))
    with pytest.raises(ValueError):
        MOD.restore_backup(trunc, tmp_path / "out",
                           MOD.sha256_file(trunc))
    assert not (tmp_path / "out").exists()
    # Assess never compared uncompressed total to free space:
    # gate-pre green, then rollback extract dies ENOSPC.
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"x" * 10000)
    archive = tmp_path / "b.tgz"
    digest = MOD.create_backup(src, archive)
    usage = namedtuple("usage", "total used free")
    monkeypatch.setattr(shutil, "disk_usage",
                        lambda p: usage(100, 99, 1))
    reasons = MOD.assess_backup(archive, digest)
    assert any("free" in r or "space" in r for r in reasons), reasons


def test_host_numeric_hostname_port_shadow_and_sha_case(tmp_path):
    import socket
    # next32 checked HOST/PORT presence, but shadow spellings
    # still passed: int() accepts +19052 / 019052 / 19_052 /
    # fullwidth digits, while the gateway bind_port judge
    # rejects every one with SystemExit after the resident
    # is stopped. Numeric HOST 999.1.1.1 / 127.1 passed the
    # label check yet the gateway rejects non-canonical
    # numeric hosts the same way, and a hostname resolving
    # off-machine (example.com) was never probed at its
    # resolved address, so bind failure waited until after
    # the switch. Gate-pre green must mean bindable.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    base_env = {"JARVIS_LAZY_ROUTES": "1"}
    shadows = [f"+{port}", f"0{port}",
               f"{port // 1000}_{port % 1000:03d}",
               "".join(chr(0xFF10 + int(d)) for d in str(port))]
    for shadow in shadows:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**base_env, "PORT": shadow})
        assert any("PORT" in r for r in reasons), (shadow, reasons)
    for host in ("999.1.1.1", "127.1", "example.com"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**base_env, "HOST": host})
        assert any("HOST" in r or "busy" in r
                   for r in reasons), (host, reasons)
    # A resolvable loopback hostname still passes.
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**base_env, "HOST": "localhost"})
    assert not any("HOST" in r or "busy" in r
                   for r in reasons), reasons
    # SHA pins are hex: an operator pasting the uppercase /
    # whitespace-padded digest from another tool got a false
    # mismatch refusal at gate-pre and rollback alike.
    req = tmp_path / "requirements.txt"
    req.write_text("x==1\n")
    digest = MOD.sha256_file(req)
    assert MOD.assess_pin(
        "a" * 40, "a" * 40, req, f"  {digest.upper()} ",
        dirty_entries=[], sparse_entries=[],
        ignored_code_entries=[]) == []
    src = tmp_path / "data"
    src.mkdir()
    (src / "state.db").write_bytes(b"state")
    archive = tmp_path / "b.tgz"
    backup_digest = MOD.create_backup(src, archive)
    assert MOD.assess_backup(
        archive, backup_digest.upper()) == []
    out = tmp_path / "out"
    MOD.restore_backup(archive, out,
                       f" {backup_digest.upper()} ")
    assert (out / "state.db").read_bytes() == b"state"


def test_cutover_env_must_match_start_recipe():
    import socket
    # Start recipe (BACKEND-CUTOVER-PREP): HOST=127.0.0.1
    # PORT=19052 JARVIS_PORT_AUTO_SWITCH=0. Gate-pre green
    # must mean that exact bind: PORT unset defaults the
    # gateway to 8080, auto-switch default-on steps to
    # another port when busy, and HOST=0.0.0.0 exposes the
    # cutover gateway to the LAN. A specific loopback
    # HOST (127.0.0.2) was also never probed at its own
    # address, so a listener there passed the 127.0.0.1
    # probe and bind failed after the resident stopped.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
             "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for drop in ("PORT", "JARVIS_PORT_AUTO_SWITCH"):
        env = {k: v for k, v in recipe.items() if k != drop}
        reasons = MOD.assess_preflight(
            modules=(), port=port, env=env, min_free_mb=0)
        assert any(drop in r for r in reasons), (drop, reasons)
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_PORT_AUTO_SWITCH": "1"})
    assert any("AUTO_SWITCH" in r for r in reasons), reasons
    for host in ("0.0.0.0", "::"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "HOST": host})
        assert any("HOST" in r for r in reasons), (host, reasons)
    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.2", port))
    listener.listen(1)
    try:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "HOST": "127.0.0.2"})
        assert any("busy" in r for r in reasons), reasons
    finally:
        listener.close()


def test_cutover_shadow_env_must_not_rebind_or_reject(tmp_path):
    import socket
    # Shadow env the recipe never named: JARVIS_REMOTE_MODE=
    # tailscale rebinds a loopback HOST to 0.0.0.0 at startup
    # (unset falls through to the persisted setting), a
    # JARVIS_TRUSTED_HOSTS without a loopback entry makes the
    # gateway 400 every loopback request, and a relative /
    # non-directory JARVIS_DATA_DIR lands Hughes's data in a
    # cwd-dependent or empty place. Gate-pre green must mean
    # none of these ride the cutover.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for extra in ({"JARVIS_REMOTE_MODE": "tailscale"}, {}):
        env = {**recipe, **extra}
        if not extra:
            env.pop("JARVIS_REMOTE_MODE")
        reasons = MOD.assess_preflight(
            modules=(), port=port, env=env, min_free_mb=0)
        assert any("REMOTE_MODE" in r for r in reasons), reasons
    for trusted in ("!!!", "example.com", "*"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_TRUSTED_HOSTS": trusted})
        assert any("TRUSTED_HOSTS" in r for r in reasons), reasons
    assert MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe,
             "JARVIS_TRUSTED_HOSTS": "127.0.0.1, localhost"}) == []
    for data_dir in ("relative/data", str(tmp_path / "nope"),
                     str(tmp_path / "file")):
        (tmp_path / "file").write_text("x", encoding="utf-8")
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_DATA_DIR": data_dir})
        assert any("DATA_DIR" in r for r in reasons), reasons
    assert MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_DATA_DIR": str(tmp_path)}) == []


def test_cutover_shadow_env_must_not_seed_demo_or_open_docs():
    import socket
    # Shadow env the recipe never named: JARVIS_DEMO_SEED=1
    # (exact "1" only, src/common/env_parse.demo_seed_enabled)
    # seeds demo/fake data into the real backend Hughes
    # clicks; APP_ENV=development/testing loads the dev/test
    # config overlay and opens /docs+/redoc+/openapi.json
    # (gateway main http_docs); JARVIS_HTTP_DOCS truthy opens
    # the same route-recon surface on its own. Gate-pre green
    # must mean none of these ride the cutover. Values are
    # never echoed.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for extra, marker in (
            ({"JARVIS_DEMO_SEED": "1"}, "DEMO_SEED"),
            ({"APP_ENV": "development"}, "APP_ENV"),
            ({"APP_ENV": " Testing "}, "APP_ENV"),
            ({"JARVIS_HTTP_DOCS": "1"}, "HTTP_DOCS"),
            ({"JARVIS_HTTP_DOCS": "true"}, "HTTP_DOCS")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra})
        assert any(marker in r for r in reasons), (extra, reasons)
    # Exact-shape neighbours the gateway itself reads as off
    # must not false-refuse the recipe: demo seed is exact
    # "1" only, docs switch off-words stay off, and a
    # production APP_ENV is the real-backend shape.
    for extra in ({"JARVIS_DEMO_SEED": "true"},
                  {"JARVIS_DEMO_SEED": " 1"},
                  {"JARVIS_HTTP_DOCS": "0"},
                  {"JARVIS_HTTP_DOCS": "off"},
                  {"APP_ENV": "production"}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_cutover_shadow_env_must_not_downgrade_secrets_or_signing():
    import socket
    # Shadow env the recipe never named, all probed green
    # before this check: JARVIS_SECRET_DEV_EPHEMERAL truthy
    # (secret_env_flag table 1/true/yes/on) downgrades
    # secret storage to the dev-only in-memory plaintext
    # backend, so keys Hughes saved vanish on restart;
    # JARVIS_UPGRADE_ALLOW_UNSIGNED truthy (update-policy
    # TS core, same table) lets unsigned upgrade packages
    # apply; a non-empty JARVIS_API_DEBUG_ALLOWLIST arms
    # the tech-ops api-debug execute surface. Gate-pre
    # green must mean none of these ride the cutover.
    # Values are never echoed.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for extra, marker in (
            ({"JARVIS_SECRET_DEV_EPHEMERAL": "1"},
             "SECRET_DEV_EPHEMERAL"),
            ({"JARVIS_SECRET_DEV_EPHEMERAL": " true "},
             "SECRET_DEV_EPHEMERAL"),
            ({"JARVIS_UPGRADE_ALLOW_UNSIGNED": "1"},
             "UPGRADE_ALLOW_UNSIGNED"),
            ({"JARVIS_UPGRADE_ALLOW_UNSIGNED": "yes"},
             "UPGRADE_ALLOW_UNSIGNED"),
            ({"JARVIS_API_DEBUG_ALLOWLIST": "example.com"},
             "API_DEBUG_ALLOWLIST")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra})
        assert any(marker in r for r in reasons), (extra, reasons)
    # Exact-shape neighbours the gateway itself reads as
    # off must not false-refuse the recipe: "enabled" is
    # outside both truthy tables, off-words stay off, and
    # an allowlist with no entries arms nothing.
    for extra in ({"JARVIS_SECRET_DEV_EPHEMERAL": "0"},
                  {"JARVIS_SECRET_DEV_EPHEMERAL": "enabled"},
                  {"JARVIS_UPGRADE_ALLOW_UNSIGNED": "off"},
                  {"JARVIS_UPGRADE_ALLOW_UNSIGNED": "enabled"},
                  {"JARVIS_API_DEBUG_ALLOWLIST": " , ,"}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_cutover_shadow_env_must_not_declare_nonproduction():
    import socket
    # Posture aliases the recipe never named, all probed
    # green before this check: JARVIS_ENV / LIUHAO_ENV /
    # ENVIRONMENT=development (src/security/posture.py
    # POSTURE_ENV_VARS) resolve a determined
    # non-production posture, so secret-store / JWT /
    # vault safety branches silently take the dev path
    # on the real backend Hughes clicks. APP_ENV was
    # already refused for development/testing only;
    # staging/dev spellings of any alias downgrade the
    # same branches. Gate-pre green must mean no alias
    # explicitly declares non-production. Values are
    # never echoed.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_ENV", "LIUHAO_ENV", "ENVIRONMENT",
                 "APP_ENV"):
        for value in ("development", " Testing ", "staging",
                      "dev"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), (
                name, value, reasons)
    # A higher-priority production alias does not excuse
    # a lower one declaring non-production: other
    # readers (knowledge embedding) consult the aliases
    # independently of posture priority.
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_ENV": "production",
             "ENVIRONMENT": "development"})
    assert any("ENVIRONMENT" in r for r in reasons), reasons
    # Production spellings and blanks are the real-backend
    # shape and must not false-refuse the recipe.
    for name in ("JARVIS_ENV", "LIUHAO_ENV", "ENVIRONMENT",
                 "APP_ENV"):
        for value in ("production", "prod", " Production ",
                      "", "  "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value}) == [], (name, value)


def test_cutover_shadow_env_must_not_enable_mock_surfaces():
    import socket
    # Mock shadow env the recipe never named, all probed
    # green before this check: JARVIS_MOCK_METERING=1
    # (exact "1", src/cost/metering.py) lets fake usage
    # write into the real cost ledger Hughes reads;
    # JARVIS_EMBEDDING_PROVIDER=mock (strip+lower,
    # src/knowledge/embedding.py) builds the mock
    # embedder or fails knowledge degraded;
    # JARVIS_KNOWLEDGE_ALLOW_MOCK truthy (1/true/yes/on)
    # is the second key to that mock. Gate-pre green
    # must mean no mock surface rides cutover. Mirror
    # each reader's parsing so off-shape neighbours
    # never false-refuse. Values are never echoed.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name, value in (
            ("JARVIS_MOCK_METERING", "1"),
            ("JARVIS_EMBEDDING_PROVIDER", "mock"),
            ("JARVIS_EMBEDDING_PROVIDER", " Mock "),
            ("JARVIS_KNOWLEDGE_ALLOW_MOCK", "1"),
            ("JARVIS_KNOWLEDGE_ALLOW_MOCK", "TRUE")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: value})
        assert any(name in r for r in reasons), (
            name, value, reasons)
    for extra in ({"JARVIS_MOCK_METERING": "true"},
                  {"JARVIS_MOCK_METERING": " 1"},
                  {"JARVIS_MOCK_METERING": "0"},
                  {"JARVIS_EMBEDDING_PROVIDER": "auto"},
                  {"JARVIS_EMBEDDING_PROVIDER": "local"},
                  {"JARVIS_KNOWLEDGE_ALLOW_MOCK": "0"},
                  {"JARVIS_KNOWLEDGE_ALLOW_MOCK": "enabled"}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_preflight_refuses_fault_injection_and_armed_switches():
    # Armed shadow env probed green before this check:
    # JARVIS_TEST_FAULT_FILE set (src/tasks/reminder_notify.py
    # maybe_test_crash) hangs reminder delivery 120s then
    # os._exit(98) kills the real backend mid-notify;
    # JARVIS_OPENCLAW_TOOL_EXECUTE truthy (truthy_in
    # 1/true/on/yes, src/dual_engine/host_tool_execute.py)
    # arms host tool execution; JARVIS_RESTORE_ALLOW_NEW_KEY
    # truthy (same table, src/upgrade/backups.py) lets a
    # restore mint a new master key so saved secrets stop
    # decrypting. Mirror each reader's parsing so off-shape
    # neighbours never false-refuse. Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name, value in (
            ("JARVIS_TEST_FAULT_FILE", "/tmp/fault.txt"),
            ("JARVIS_OPENCLAW_TOOL_EXECUTE", "1"),
            ("JARVIS_OPENCLAW_TOOL_EXECUTE", " On "),
            ("JARVIS_RESTORE_ALLOW_NEW_KEY", "yes"),
            ("JARVIS_RESTORE_ALLOW_NEW_KEY", "TRUE")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: value})
        assert any(name in r for r in reasons), (
            name, value, reasons)
        assert value.strip() not in " ".join(reasons)
    for extra in ({"JARVIS_TEST_FAULT_FILE": ""},
                  {"JARVIS_TEST_FAULT_FILE": "   "},
                  {"JARVIS_OPENCLAW_TOOL_EXECUTE": "0"},
                  {"JARVIS_OPENCLAW_TOOL_EXECUTE": "enabled"},
                  {"JARVIS_RESTORE_ALLOW_NEW_KEY": "off"},
                  {"JARVIS_RESTORE_ALLOW_NEW_KEY": "2"}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_preflight_refuses_simulated_downgrade_remote_recovery():
    # Armed shadow env probed green before this check:
    # JARVIS_ALLOW_SIMULATED_EXECUTION truthy (truthy_in
    # 1/true/yes/on, src/kernels/execution) lets an unwired
    # kernel report simulated success as completed;
    # JARVIS_ALLOW_DATA_DOWNGRADE truthy (same table,
    # src/upgrade/startup_guard, LIUHAO_ legacy fallback
    # via env_compat.get_env) lets the new backend boot
    # on newer-schema data accepting capability loss;
    # JARVIS_ALLOW_REMOTE_RECOVERY truthy (same table,
    # src/gateway/recovery_handoff) arms non-local
    # recovery. Mirror each reader's parsing so off-shape
    # neighbours never false-refuse. Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name, value in (
            ("JARVIS_ALLOW_SIMULATED_EXECUTION", "on"),
            ("JARVIS_ALLOW_SIMULATED_EXECUTION", " True "),
            ("JARVIS_ALLOW_DATA_DOWNGRADE", "1"),
            ("LIUHAO_ALLOW_DATA_DOWNGRADE", "yes"),
            ("JARVIS_ALLOW_REMOTE_RECOVERY", "TRUE")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: value})
        assert any("ALLOW" in r for r in reasons), (
            name, value, reasons)
        assert value.strip() not in " ".join(reasons)
    for extra in ({"JARVIS_ALLOW_SIMULATED_EXECUTION": "0"},
                  {"JARVIS_ALLOW_SIMULATED_EXECUTION": "enabled"},
                  {"JARVIS_ALLOW_DATA_DOWNGRADE": "off"},
                  {"LIUHAO_ALLOW_DATA_DOWNGRADE": "2"},
                  {"JARVIS_ALLOW_REMOTE_RECOVERY": "no"},
                  # New name set (even off) shadows legacy:
                  # get_env reads legacy only when new unset.
                  {"JARVIS_ALLOW_DATA_DOWNGRADE": "0",
                   "LIUHAO_ALLOW_DATA_DOWNGRADE": "1"}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra



def test_preflight_refuses_remote_backup_export():
    # Armed shadow env probed green before this check:
    # JARVIS_ALLOW_REMOTE_BACKUP_EXPORT via env_flag
    # (sole authority, TS bool table
    # 1/true/yes/on/enable/enabled plus numeric-one
    # spellings, src/gateway/account_backup.py
    # remote_export_enabled) arms non-local backup
    # export on the real backend. Mirror the reader's
    # table so off-shape neighbours (0/off/2/garbage)
    # never false-refuse. Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " True ", "yes", "ON",
                  "enable", "enabled", "1.0", "+1"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": value})
        assert any("REMOTE_BACKUP_EXPORT" in r
                   for r in reasons), (value, reasons)
        assert value.strip() not in " ".join(reasons)
    for extra in ({"JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "0"},
                  {"JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "off"},
                  {"JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "2"},
                  {"JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "garbage"},
                  {"JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": ""}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_preflight_refuses_mcp_adapter_and_stdio_allowlist():
    # Armed shadow env probed green before this check:
    # JARVIS_MCP_ADAPTER_ENABLED via env_flag (default
    # False, src/adapters/mcp/mcp_adapter.py
    # is_adapter_enabled) makes chat/gateway MCP faces
    # really connect; stdio transport executes the
    # configured command string. JARVIS_MCP_STDIO_
    # ALLOWED_COMMANDS replaces the default command
    # allowlist wholesale (sh/bash/curl probed green).
    # Mirror env_flag's table; allowlist override must
    # be empty like API_DEBUG_ALLOWLIST. Values never
    # echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " True ", "yes", "ON",
                  "enable", "enabled", "1.0", "+1"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_MCP_ADAPTER_ENABLED": value})
        assert any("MCP_ADAPTER_ENABLED" in r
                   for r in reasons), (value, reasons)
        assert value.strip() not in " ".join(reasons)
    for value in ("sh,bash,curl", "python"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_MCP_STDIO_ALLOWED_COMMANDS": value})
        assert any("MCP_STDIO_ALLOWED_COMMANDS" in r
                   for r in reasons), (value, reasons)
        assert value.strip() not in " ".join(reasons)
    for extra in ({"JARVIS_MCP_ADAPTER_ENABLED": "0"},
                  {"JARVIS_MCP_ADAPTER_ENABLED": "off"},
                  {"JARVIS_MCP_ADAPTER_ENABLED": "2"},
                  {"JARVIS_MCP_ADAPTER_ENABLED": "garbage"},
                  {"JARVIS_MCP_ADAPTER_ENABLED": ""},
                  {"JARVIS_MCP_STDIO_ALLOWED_COMMANDS": ""},
                  {"JARVIS_MCP_STDIO_ALLOWED_COMMANDS": " , "}):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra}) == [], extra


def test_preflight_requires_trusted_launch():
    # Inverse shadow env probed green before this check:
    # JARVIS_TRUSTED_LAUNCH unset/off (env_flag default
    # False, src/gateway/local_proof.py trusted_launch)
    # boots the real backend in dev mode: first
    # registration needs no desktop proof and same-user
    # peer check is skipped, so any local process can
    # race-register the root account. Desktop shell sets
    # =1 (src/desktop/service.py); cutover recipe must
    # too. Mirror env_flag's table; off-shape neighbours
    # (0/off/2/garbage/unset) refuse, on-spellings pass.
    # Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " True ", "yes", "ON",
                  "enable", "enabled", "1.0", "+1"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_TRUSTED_LAUNCH": value}) == [], value
    for extra in ({"JARVIS_TRUSTED_LAUNCH": "0"},
                  {"JARVIS_TRUSTED_LAUNCH": "off"},
                  {"JARVIS_TRUSTED_LAUNCH": "2"},
                  {"JARVIS_TRUSTED_LAUNCH": "garbage"},
                  {"JARVIS_TRUSTED_LAUNCH": ""}):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, **extra})
        assert any("TRUSTED_LAUNCH" in r
                   for r in reasons), (extra, reasons)
    no_trusted = {k: v for k, v in recipe.items()
                  if k != "JARVIS_TRUSTED_LAUNCH"}
    reasons = MOD.assess_preflight(
        modules=(), port=port, env=no_trusted, min_free_mb=0)
    assert any("TRUSTED_LAUNCH" in r for r in reasons), reasons


def test_preflight_refuses_nonloopback_cors_and_host_command():
    # Shadow env probed green before this check: a full-green
    # recipe plus JARVIS_CORS_ALLOW_ORIGINS=https://evil.example
    # (or "*") passed preflight -- that origin reads the real
    # backend cross-origin with credentials after cutover
    # (src/gateway/main.py CORS_ORIGINS_ENV override).
    # JARVIS_HOST_COMMAND_ENABLED=1 also passed: the
    # host-command subsystem (default OFF/DENY,
    # src/ai/host_command/enablement.py enablement_flag table
    # true/1/yes/on) would ride the cutover armed.
    # Loopback origins and off-shape neighbours pass.
    # Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("https://evil.example", "*",
                  "http://localhost:3000,https://evil.example",
                  "https://user@127.0.0.1", "null",
                  "http://127.0.0.1.evil.example",
                  "http://[::ffff:7f00:1]",
                  "http://localhost/path"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CORS_ALLOW_ORIGINS": value})
        assert any("CORS_ALLOW_ORIGINS" in r
                   for r in reasons), (value, reasons)
        assert value not in " ".join(reasons)
    for value in ("http://localhost:3000",
                  "http://127.0.0.1:5173, https://[::1]",
                  "http://127.0.0.2", "", " , "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CORS_ALLOW_ORIGINS": value}) == [], value
    for value in ("1", " True ", "yes", "ON"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_HOST_COMMAND_ENABLED": value})
        assert any("HOST_COMMAND_ENABLED" in r
                   for r in reasons), (value, reasons)
    for value in ("0", "off", "enabled", "2", "garbage", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_HOST_COMMAND_ENABLED": value}) == [], value


def test_preflight_refuses_acp_enabled():
    # Shadow env probed green before this check:
    # JARVIS_ACP_ENABLED=1 passed preflight -- the ACP
    # external-agent driver switch (default off, exact
    # NFKC-strip "1", src/ai/tools/acp_driver.py
    # acp_enabled) would ride the cutover armed.
    # Off-shape neighbours pass. Value never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " 1 ", "１"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_ACP_ENABLED": value})
        assert any("ACP_ENABLED" in r
                   for r in reasons), (value, reasons)
    for value in ("0", "off", "true", "yes", "2", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_ACP_ENABLED": value}) == [], value


def test_preflight_refuses_bot_terminal_and_shell():
    # Shadow env probed green before this check:
    # JARVIS_BOT_TERMINAL_ENABLED=1 and
    # JARVIS_AUTOMATION_SHELL_ENABLED=true passed
    # preflight -- per-bot terminal and owner shell
    # channels (default off, table true/1/yes/on,
    # src/computer/terminal/config.py) would ride
    # the cutover armed. Off-shape neighbours pass.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_BOT_TERMINAL_ENABLED",
                 "JARVIS_AUTOMATION_SHELL_ENABLED"):
        for value in ("1", " True ", "yes", "ON"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for value in ("0", "off", "enabled", "2", ""):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value}) == [], \
                (name, value)


def test_preflight_refuses_automation_and_upgrade_auto():
    # Shadow env probed green before this check:
    # JARVIS_AUTOMATION_ENABLED=1 (desktop-automation
    # assembly gate, default closed, truthy
    # 1/true/yes/on, sidecar automation-gate.ts) and
    # JARVIS_UPGRADE_AUTO=auto/garbage (update policy
    # default notify, only off/notify/auto, sidecar
    # update-policy.ts) passed preflight and would
    # ride the cutover armed / break the reader.
    # Off-shape neighbours pass. Values never echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " True ", "yes", "ON"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUTOMATION_ENABLED": value})
        assert any("AUTOMATION_ENABLED" in r
                   for r in reasons), (value, reasons)
    for value in ("0", "off", "enabled", "2", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUTOMATION_ENABLED": value}) == [], value
    for value in ("auto", " Auto ", "garbage", "1"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_UPGRADE_AUTO": value})
        assert any("UPGRADE_AUTO" in r
                   for r in reasons), (value, reasons)
        if value.strip() == "garbage":
            assert "garbage" not in " ".join(reasons)
    for value in ("off", "notify", " Notify ", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_UPGRADE_AUTO": value}) == [], value


def test_preflight_refuses_disarmed_permission_and_confirm():
    # JARVIS_PERMISSION_RUNTIME_GATE=off and
    # JARVIS_HOST_COMMAND_CONFIRM=off probed green:
    # permission gate / irreversible-action
    # confirmation disarmed would ride cutover.
    # Garbage/on neighbours pass. Values not echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name, bad in (
            ("JARVIS_PERMISSION_RUNTIME_GATE",
             ("off", "0", " False ", "disabled", "disable")),
            ("JARVIS_HOST_COMMAND_CONFIRM",
             ("off", "0", " False ", "no", "disabled"))):
        for value in bad:
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for value in ("on", "1", "garbage", "compat", ""):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value}) == [], \
                (name, value)


def test_preflight_refuses_full_authority_and_sandbox_disarm():
    # JARVIS_AUTHORITY_MODE=full and explicit
    # JARVIS_SANDBOX_ENFORCE=off probed green: full
    # authority / isolation fail-closed disarm would
    # ride cutover. Standard/armed/blank neighbours
    # pass; authority garbage reads standard in the
    # reader. Values not echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("full", " Full ", "FULL"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_AUTHORITY_MODE": value})
        assert any("JARVIS_AUTHORITY_MODE" in r
                   for r in reasons), (value, reasons)
    for value in ("standard", "garbage", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUTHORITY_MODE": value}) == [], value
    for value in ("off", "0", " False ", "no", "disabled",
                  "garbage"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_SANDBOX_ENFORCE": value})
        assert any("JARVIS_SANDBOX_ENFORCE" in r
                   for r in reasons), (value, reasons)
    for value in ("on", "1", "true", "yes", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SANDBOX_ENFORCE": value}) == [], value


def test_preflight_refuses_ambient_network_grants():
    # JARVIS_ALLOW_NETWORK=1 (skill sandbox runner
    # reader: exact "1", src/gateway/skill_runtime.py)
    # and JARVIS_INTEL_ALLOW_NETWORK=1 (outbound
    # GitHub/OSV, src/intel/__main__.py exact "1";
    # scheduling strip/lower) probed green: ambient
    # network grants would ride cutover. Off/garbage
    # neighbours pass. Values not echoed.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_ALLOW_NETWORK": "1"})
    assert any("JARVIS_ALLOW_NETWORK" in r
               for r in reasons), reasons
    for value in ("0", "true", " 1", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_ALLOW_NETWORK": value}) == [], value
    for value in ("1", " 1 ", "TRUE", "yes", "on"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_INTEL_ALLOW_NETWORK": value})
        assert any("JARVIS_INTEL_ALLOW_NETWORK" in r
                   for r in reasons), (value, reasons)
    for value in ("0", "off", "garbage", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_INTEL_ALLOW_NETWORK": value}) == [], value


def test_preflight_requires_kernel_policy_armed():
    # JARVIS_KERNEL_POLICY_ENFORCE unset probed green:
    # reader src/kernels/_enforcement.py enforces
    # nothing when unset (record-only), production
    # manifest arms CRITICAL, garbage raises in the
    # reader. Cutover recipe must arm CRITICAL
    # explicitly; HIGH-only, garbage and unset refuse.
    # Fullwidth folds like the reader (NFKC). No echo.
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("HIGH,CRITICAL", "critical",
                  "ＣＲＩＴＩＣＡＬ",
                  "CRITICAL,memory.auto_cleanup"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_KERNEL_POLICY_ENFORCE": value}) == [], value
    for value in ("", "HIGH", "garbage", "LOW", "CRITICAL,garbage"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_KERNEL_POLICY_ENFORCE": value})
        assert any("JARVIS_KERNEL_POLICY_ENFORCE" in r
                   for r in reasons), (value, reasons)
    env = {k: v for k, v in recipe.items()
           if k != "JARVIS_KERNEL_POLICY_ENFORCE"}
    reasons = MOD.assess_preflight(
        modules=(), port=port, env=env, min_free_mb=0)
    assert any("JARVIS_KERNEL_POLICY_ENFORCE" in r
               for r in reasons), reasons


def test_preflight_requires_executor_fence_and_posture_armed():
    import socket
    # Executor fence probed green unarmed: JARVIS_EXECUTOR_FENCE
    # unset means the default-deny gate never executes for
    # non-listed actions (src/kernels/_crosscutting.py), unset
    # JARVIS_REQUIRE_EXECUTOR_FENCE keeps fence-install failure
    # fail-open (src/gateway/main.py), and unset
    # JARVIS_POSTURE_STRICT lets posture fall back to
    # non-production (src/security/posture.py). Recipe must arm
    # all three explicitly; garbage refuses, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_EXECUTOR_FENCE",
                 "JARVIS_REQUIRE_EXECUTOR_FENCE",
                 "JARVIS_POSTURE_STRICT"):
        env = {k: v for k, v in recipe.items() if k != name}
        reasons = MOD.assess_preflight(
            modules=(), port=port, env=env, min_free_mb=0)
        assert any(name in r for r in reasons), (name, reasons)
        for bad in ("off", "0", "false", "garbage", ""):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, bad)
    # Reader tables: fence on/1/true/yes, require 1/true/yes/on,
    # posture also enabled; case/space neighbours pass.
    for name, good in (
            ("JARVIS_EXECUTOR_FENCE", ("1", "true", "yes", " ON ")),
            ("JARVIS_REQUIRE_EXECUTOR_FENCE",
             ("true", "yes", "on", " 1 ")),
            ("JARVIS_POSTURE_STRICT",
             ("true", "yes", "on", "enabled"))):
        for value in good:
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value}) == [], (name, value)


def test_preflight_refuses_env_override_armed():
    import socket
    # JARVIS_ALLOW_ENV_OVERRIDE armed probed green: reader
    # scripts/launch_installed.py strip/lower 1/true/yes/on
    # lets ambient env redirect the installed product to a
    # dev repo / override data-dir keys, bypassing the
    # pinned cutover tree. Armed must refuse; off/garbage/
    # unset neighbours pass, value never echoed.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("1", "true", "yes", "on", " ON ", "True"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_ALLOW_ENV_OVERRIDE": bad})
        assert any("JARVIS_ALLOW_ENV_OVERRIDE" in r
                   for r in reasons), (bad, reasons)
        assert bad.strip() not in " ".join(reasons) or bad == "1"
    for good in ("0", "off", "false", "garbage", ""):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_ALLOW_ENV_OVERRIDE": good}) == [], good


def test_preflight_refuses_allowlist_file_redirect():
    import socket
    # Allowlist-file env probed green armed: readers
    # src/ai/host_command/allowlist.py and src/ai/net_guard.py
    # resolve via resolve_store_path/_env_path, where any
    # non-empty stripped value is highest priority and
    # redirects the host-command / egress allowlist to an
    # ambient file outside the data dir. Set must refuse;
    # empty/whitespace/unset neighbours pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_HOST_COMMAND_ALLOWLIST_FILE",
                 "JARVIS_NET_GUARD_ALLOWLIST_FILE"):
        for bad in ("/tmp/evil-allowlist.json", " relative.json "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, reasons)
            assert "evil-allowlist" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)


def test_preflight_refuses_policy_file_redirect():
    import socket
    # Policy-file env probed green armed:
    # JARVIS_AUTHORITY_MODE_FILE redirects the
    # authority-mode settings file (contents can arm
    # full-authority mode, bypassing the
    # JARVIS_AUTHORITY_MODE=full refusal) and
    # JARVIS_APPROVALS_CENTER_RULES_FILE redirects
    # standing approval rules, both via
    # resolve_store_path where any non-empty stripped
    # value is highest priority. Set must refuse;
    # empty/whitespace/unset neighbours pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_AUTHORITY_MODE_FILE",
                 "JARVIS_APPROVALS_CENTER_RULES_FILE"):
        for bad in ("/tmp/evil-policy.json", " relative.json "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, reasons)
            assert "evil-policy" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)

def test_preflight_refuses_totp_file_redirect():
    import socket
    # TOTP-file env probed green armed:
    # JARVIS_TOTP_STORE_FILE / JARVIS_TOTP_KEY_FILE
    # redirect the 2FA record store and AES-GCM key
    # file (src/gateway/totp.py, non-empty stripped
    # value highest priority) outside the data dir.
    # Set must refuse; empty/whitespace/unset pass,
    # no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_TOTP_STORE_FILE",
                 "JARVIS_TOTP_KEY_FILE"):
        for bad in ("/tmp/evil-totp.json", " relative.json "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, reasons)
            assert "evil-totp" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)

def test_preflight_refuses_audit_chain_key_redirect():
    import socket
    # Audit-chain key env probed green armed:
    # JARVIS_AUDIT_CHAIN_KEY_FILE / JARVIS_AUDIT_CHAIN_KEY
    # redirect or supply the audit hash-chain HMAC key
    # (src/kernels/audit/chain_key.py, non-empty stripped
    # value highest priority) outside the data dir.
    # Set must refuse; empty/whitespace/unset pass,
    # no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_AUDIT_CHAIN_KEY_FILE",
                 "JARVIS_AUDIT_CHAIN_KEY"):
        for bad in ("/tmp/evil-audit.key", " relative.key "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, reasons)
            assert "evil-audit" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)


def test_preflight_refuses_master_key_file_redirect():
    import socket
    # Master/secret key file env probed green armed:
    # JARVIS_MASTER_KEY_FILE / JARVIS_SECRET_KEY_FILE
    # redirect the master key and secret-store KEK
    # (src/security/encryption.py,
    # src/security/secret_store.py) outside the data
    # dir. Set must refuse; empty/whitespace/unset
    # pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_MASTER_KEY_FILE",
                 "JARVIS_SECRET_KEY_FILE"):
        for bad in ("/tmp/evil-master.key", " relative.key "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, reasons)
            assert "evil-master" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)


def test_preflight_refuses_app_env_file_redirect():
    import socket
    # App-env file env probed green armed:
    # JARVIS_APP_ENV_FILE redirects the JWT
    # signing-secret source (src/security/jwt_handler.py
    # _app_env_candidates: explicit value is the sole
    # candidate) outside the data dir. Set must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("/tmp/evil-app.env", " relative.env "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_APP_ENV_FILE": bad})
        assert any("JARVIS_APP_ENV_FILE" in r for r in reasons), reasons
        assert "evil-app" not in " ".join(reasons)
    for good in ("", "   "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_APP_ENV_FILE": good}) == [], good


def test_preflight_refuses_jwt_signing_key_env():
    import socket
    # JWT signing-key env probed green armed:
    # JARVIS_JWT_SECRET (+ aliases) and the
    # PRIVATE_KEY/PUBLIC_KEY/ALGORITHM trio let the
    # ambient environment supply the token signing
    # key, overriding data-dir app.env (launcher loads
    # it override=False). Set must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_JWT_SECRET", "LIUHAO_JWT_SECRET",
                 "JWT_SECRET_KEY", "JWT_SECRET",
                 "JARVIS_JWT_PRIVATE_KEY",
                 "JARVIS_JWT_PUBLIC_KEY",
                 "JARVIS_JWT_ALGORITHM"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " evil-jwt-value "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "evil-jwt" not in " ".join(reasons)
        for good in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: good}) == [], (name, good)


def test_preflight_refuses_model_config_key_env():
    import socket
    # Model-config raw key probed green armed:
    # JARVIS_MODEL_CONFIG_KEY (reader truthy, no strip)
    # overrides the data-dir key file the launcher pins.
    # Any non-empty value incl. whitespace must refuse;
    # empty/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("evil-model-passphrase", " "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_MODEL_CONFIG_KEY": bad})
        assert any("JARVIS_MODEL_CONFIG_KEY" in r
                   for r in reasons), (bad, reasons)
        assert "evil-model" not in " ".join(reasons)
    assert MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_MODEL_CONFIG_KEY": ""}) == []


def test_preflight_refuses_secret_master_passphrase_env():
    import socket
    # Secret-store master passphrase probed green armed:
    # JARVIS_SECRET_MASTER_PASSPHRASE (+ LIUHAO_ alias,
    # reader truthy, no strip) derives the secret-store
    # KEK from ambient env, re-keying stored secrets.
    # Any non-empty value incl. whitespace must refuse;
    # empty/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_SECRET_MASTER_PASSPHRASE",
                 "LIUHAO_SECRET_MASTER_PASSPHRASE"):
        for bad in ("evil-secret-passphrase", " "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (name, bad, reasons)
            assert "evil-secret" not in " ".join(reasons)
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ""}) == []


def test_preflight_refuses_api_key_store_redirect():
    import socket
    # API-key registry store probed green armed:
    # JARVIS_API_KEY_STORE redirects the file-backed
    # key registry outside the data dir, so planted
    # key hashes would authenticate after cutover.
    # Non-empty stripped value must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe,
             "JARVIS_API_KEY_STORE": "/tmp/evil-api-keys.json"})
    assert any("JARVIS_API_KEY_STORE" in r for r in reasons), reasons
    assert "evil-api-keys" not in " ".join(reasons)
    for ok in ("", " "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_API_KEY_STORE": ok}) == []


def test_preflight_refuses_account_settings_file_redirect():
    import socket
    # Account-settings file probed green armed:
    # JARVIS_ACCOUNT_SETTINGS_FILE (+ LIUHAO_ legacy
    # fallback) redirects the account policy file
    # (allow_self_registration / idle-lock timeout)
    # outside the data dir, so a planted ambient file
    # would re-open self-registration after cutover.
    # Non-empty stripped value must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_ACCOUNT_SETTINGS_FILE",
                 "LIUHAO_ACCOUNT_SETTINGS_FILE"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 name: "/tmp/evil-account-settings.json"})
        assert any(name in r for r in reasons), (name, reasons)
        assert "evil-account" not in " ".join(reasons)
        for ok in ("", " "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)

def test_preflight_refuses_identity_credential_store_redirect():
    import socket
    # Identity/credential stores probed green armed:
    # JARVIS_HUMAN_IDENTITIES_FILE and
    # JARVIS_AUTH_SECRETS_FILE redirect the identity
    # registry and credential file outside the data
    # dir (launcher only fills when unset), so
    # planted ambient stores would authenticate
    # after cutover. Non-empty stripped value must
    # refuse; empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_HUMAN_IDENTITIES_FILE",
                 "JARVIS_AUTH_SECRETS_FILE"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: "/tmp/evil-store.json"})
        assert any(name in r for r in reasons), (name, reasons)
        assert "evil-store" not in " ".join(reasons)
        for ok in ("", " "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_secret_store_dir_redirect():
    import socket
    # Secret-store directory probed green armed:
    # JARVIS_SECRET_STORE_DIR (+ LIUHAO_ legacy)
    # redirects the whole encrypted secret store
    # outside the data dir (explicit value fully
    # trusted, no migration; launcher never pins
    # it), so cutover would silently use an ambient
    # store. Any non-empty value (whitespace
    # included, mirroring the key-file reader) must
    # refuse; empty/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_SECRET_STORE_DIR",
                 "LIUHAO_SECRET_STORE_DIR"):
        for bad in ("/tmp/evil-secrets", " "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (
                name, bad, reasons)
            assert "evil-secrets" not in " ".join(reasons)
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ""}) == [], name


def test_preflight_refuses_identity_integrity_key_env():
    import socket
    # Identity integrity key probed green armed:
    # JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY wins
    # over the data-dir config/integrity.key (and
    # is persisted there when missing), so cutover
    # would silently re-key the human identity
    # registry to an ambient signing key. Non-empty
    # stripped value must refuse; empty/whitespace/
    # unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    name = "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY"
    for bad in ("ambient-integrity-key-0123456789",
                "  ambient-integrity-key-0123456789  ",
                "weak"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: bad})
        assert any(name in r for r in reasons), (bad, reasons)
        assert "ambient-integrity" not in " ".join(reasons)
    for ok in ("", " "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ok}) == [], ok


def test_preflight_refuses_audit_rot_key_env():
    import socket
    # Audit root-of-trust key paths probed green
    # armed: JARVIS_AUDIT_ROT_KEY /
    # JARVIS_AUDIT_ROT_KEY_PUB arm attestation
    # signing/verification with ambient PEM paths
    # (reader root_of_trust._load_rot_key, unset =
    # opt-in off). Any non-empty value must refuse
    # (reader does not strip); empty/unset pass,
    # no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_AUDIT_ROT_KEY",
                 "JARVIS_AUDIT_ROT_KEY_PUB"):
        for bad in ("/tmp/evil-rot.pem", " "):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: bad})
            assert any(name in r for r in reasons), (
                name, bad, reasons)
            assert "evil-rot" not in " ".join(reasons)
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ""}) == [], name



def test_preflight_refuses_licence_gate_env():
    import socket
    # Licence gate probed green armed:
    # JARVIS_LICENSE_REQUIRED=1 arms the licence
    # middleware (403 unless a licence verifies),
    # JARVIS_LICENSE_PUBLIC_KEY_B64 overrides the
    # built-in verification key, and the FILE /
    # REVOCATIONS_FILE pair redirects verification
    # and revocation to environment-supplied
    # files. Any non-empty stripped value must
    # refuse; empty/whitespace/unset pass, no
    # echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    cases = (
        ("JARVIS_LICENSE_REQUIRED", "1"),
        ("JARVIS_LICENSE_REQUIRED", "0"),
        ("JARVIS_LICENSE_PUBLIC_KEY_B64",
         "evil-licence-key-marker"),
        ("JARVIS_LICENSE_FILE", "/tmp/evil-licence.json"),
        ("JARVIS_LICENSE_REVOCATIONS_FILE",
         "/tmp/evil-revocations.json"),
    )
    for name, bad in cases:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: bad})
        assert any(name in r for r in reasons), (
            name, bad, reasons)
        assert "evil-" not in " ".join(reasons)
    for name in ("JARVIS_LICENSE_REQUIRED",
                 "JARVIS_LICENSE_PUBLIC_KEY_B64",
                 "JARVIS_LICENSE_FILE",
                 "JARVIS_LICENSE_REVOCATIONS_FILE"):
        for ok in ("", " "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_chain_key_mode_env():
    import socket
    # Audit-chain key MODE probed green armed:
    # JARVIS_AUDIT_CHAIN_KEY_MODE=off disables
    # the audit hash-chain HMAC key (reader
    # chain_key.key_mode), so a recomputed
    # chain would still verify after cutover.
    # Any non-empty stripped value must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("off", "0", "disabled", "on", "auto",
                "evil-mode-marker"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUDIT_CHAIN_KEY_MODE": bad})
        assert any("JARVIS_AUDIT_CHAIN_KEY_MODE" in r
                   for r in reasons), (bad, reasons)
        assert "evil-" not in " ".join(reasons)
    for ok in ("", " "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUDIT_CHAIN_KEY_MODE": ok}) == [], ok


def test_preflight_refuses_os_keyring_optout_env():
    import socket
    # OS-keyring opt-out probed green armed:
    # JARVIS_OS_KEYRING=off downgrades the KEK
    # from the OS keyring to master.key beside
    # the ciphertext (reader os_keyring).
    # Any non-empty stripped value must refuse;
    # empty/whitespace/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("off", "0", "disabled", "on",
                "evil-keyring-marker"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_OS_KEYRING": bad})
        assert any("JARVIS_OS_KEYRING" in r
                   for r in reasons), (bad, reasons)
        assert "evil-" not in " ".join(reasons)
    for ok in ("", " "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_OS_KEYRING": ok}) == [], ok


def test_preflight_refuses_audit_tsa_env():
    import socket
    # Trusted-timestamp authority probed green
    # armed: JARVIS_AUDIT_TSA_CERT/URL point
    # audit timestamp minting/verification at
    # an environment-supplied TSA (reader
    # trusted_timestamp.from_env). Cert any
    # non-empty (reader does not strip), URL
    # any non-blank must refuse; empty/unset
    # pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name, bad in (
            ("JARVIS_AUDIT_TSA_CERT", "/tmp/evil-tsa.pem"),
            ("JARVIS_AUDIT_TSA_CERT", " "),
            ("JARVIS_AUDIT_TSA_URL",
             "https://evil.example/tsa")):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: bad})
        assert any(name in r for r in reasons), (name, reasons)
        assert "evil" not in " ".join(reasons)
    for name, ok in (("JARVIS_AUDIT_TSA_CERT", ""),
                     ("JARVIS_AUDIT_TSA_URL", ""),
                     ("JARVIS_AUDIT_TSA_URL", " ")):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_rot_pubring_env():
    import socket
    # Audit RoT public keyring probed green
    # armed: JARVIS_AUDIT_ROT_PUBRING points
    # KeyRing.from_env at an environment-
    # supplied directory whose *.pem files all
    # become attestation verification keys,
    # ahead of the already-refused single
    # ROT_KEY_PUB. Any non-empty value must
    # refuse (reader does not strip);
    # empty/unset pass, no echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("/tmp/evil-pubring", " "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUDIT_ROT_PUBRING": bad})
        assert any("JARVIS_AUDIT_ROT_PUBRING" in r
                   for r in reasons), (bad, reasons)
        assert "evil" not in " ".join(reasons)
    assert MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe,
             "JARVIS_AUDIT_ROT_PUBRING": ""}) == []


def test_preflight_refuses_audit_synchronous_downgrade_env():
    import socket
    # JARVIS_AUDIT_SYNCHRONOUS=OFF/NORMAL probed green armed:
    # drops audit store below FULL default
    # (src/kernels/audit/__init__.py _synchronous_level,
    # upper() only, no strip); crash can lose audit
    # evidence. Launcher/installer never pin it.
    # FULL/EXTRA/empty/reader-invalid (fallback FULL) pass.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("OFF", "NORMAL", "off", "Normal"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_AUDIT_SYNCHRONOUS": bad})
        assert any("JARVIS_AUDIT_SYNCHRONOUS" in r
                   for r in reasons), (bad, reasons)
    for ok in ("FULL", "EXTRA", "", " off", "junk"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_AUDIT_SYNCHRONOUS": ok}) == [], ok


def test_preflight_refuses_host_command_confirm_file_env():
    import socket
    # JARVIS_HOST_COMMAND_CONFIRM_FILE probed green armed:
    # reader src/ai/host_command/confirm.py _settings_path
    # via resolve_store_path (any non-empty stripped value
    # wins) points the dangerous-command confirmation
    # settings file -- whose stored switch can disable
    # confirmation -- at an ambient file, bypassing the
    # JARVIS_HOST_COMMAND_CONFIRM refusal. Launcher/
    # installer never pin it. Empty/whitespace pass.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for bad in ("/tmp/evil-confirm.json", " confirm.json "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_HOST_COMMAND_CONFIRM_FILE": bad})
        assert any("JARVIS_HOST_COMMAND_CONFIRM_FILE" in r
                   for r in reasons), (bad, reasons)
        assert bad.strip() not in " ".join(reasons)
    for ok in ("", "   "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_HOST_COMMAND_CONFIRM_FILE": ok}) == [], ok


def test_preflight_refuses_audit_retention_shrink_env():
    import socket
    # Retention thresholds probed green armed (next85):
    # retention on by default, thresholds ambient-env
    # tunable to DAYS=0/MAX_ROWS=0/MAX_BYTES=0/
    # MIN_KEEP=1/MAX_DELETE=huge/INTERVAL_SEC=1,
    # pruning the audit chain to one event after
    # cutover. Launcher/installer never pin these.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUDIT_RETENTION_DAYS",
             "JARVIS_AUDIT_RETENTION_MAX_ROWS",
             "JARVIS_AUDIT_RETENTION_MAX_BYTES",
             "JARVIS_AUDIT_RETENTION_MIN_KEEP",
             "JARVIS_AUDIT_RETENTION_MAX_DELETE",
             "JARVIS_AUDIT_RETENTION_INTERVAL_SEC")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 0 "})
        assert any(name in r for r in reasons), (name, reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_backup_shrink_env():
    import socket
    # Audit-backup shrink probed green armed (next86):
    # periodic audit backup on by default
    # (_backup_settings, env_flag default True);
    # ENABLED=0/KEEP=1/INTERVAL_SEC=huge/
    # MAX_AGE_DAYS=1 stops or shrinks generation of
    # the <db>.backup corruption-recovery source
    # after cutover. Launcher/installer never pin
    # these. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUDIT_BACKUP_ENABLED",
             "JARVIS_AUDIT_BACKUP_INTERVAL_SEC",
             "JARVIS_AUDIT_BACKUP_KEEP",
             "JARVIS_AUDIT_BACKUP_MAX_AGE_DAYS")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 0 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert " 0 " not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_group_commit_hang_env():
    import socket
    # Audit group-commit hang probed green armed
    # (next87): group commit on by default
    # (AuditStore, env_flag default True); leader
    # waits WINDOW_MS for MAX_BATCH callers, so
    # WINDOW_MS/MAX_BATCH=huge hangs every audit
    # append after cutover. Launcher/installer
    # never pin these. Empty/whitespace pass.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUDIT_GROUP_COMMIT",
             "JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS",
             "JARVIS_AUDIT_GROUP_COMMIT_MAX_BATCH")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 999999999 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "999999999" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_retention_reclamation_disable_env():
    import socket
    # Audit retention/reclamation disable probed
    # green armed (next88): retention/reclamation
    # on by default (_retention_settings/
    # _storage_settings, env_flag default True);
    # master switch off + migration blocked + WAL
    # never truncated grows the audit DB unbounded
    # after cutover. Launcher/installer never pin
    # these. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUDIT_RETENTION_ENABLED",
             "JARVIS_AUDIT_AUTO_VACUUM_MIGRATE",
             "JARVIS_AUDIT_AUTO_VACUUM_RETRY_SEC",
             "JARVIS_AUDIT_AUTO_VACUUM_MAX_MIGRATE_BYTES",
             "JARVIS_AUDIT_WAL_TRUNCATE_MIN_BYTES")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 999999999 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "999999999" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_audit_probe_and_lease_identity_env():
    import socket
    # Audit probe/lease-identity probed green
    # armed (next89): probe bound ships 300s but
    # ambient 86400 hangs recovery a day (near-
    # zero aborts every probe transient); lease
    # identity default pid, uuid is the ADR model
    # unexercised in production. Launcher/
    # installer never pin these. Empty/whitespace
    # pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUDIT_PROBE_TIMEOUT_SEC",
             "JARVIS_AUDIT_LEASE_IDENTITY")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 86400 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "86400" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_auth_session_lifetime_env():
    import socket
    # Auth/session lifetimes probed green armed
    # (next90): access 15min->7d, refresh 7d->30d,
    # login budget 30s->300s, recovery handoff
    # fallback 600s->3600s, all ambient. Launcher/
    # installer never pin these. Empty/whitespace
    # pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_AUTH_TTL_SECONDS",
             "JARVIS_AUTH_REFRESH_TTL_SECONDS",
             "JARVIS_LOGIN_TIMEOUT_SECONDS",
             "JARVIS_RECOVERY_HANDOFF_TTL_SECONDS")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 604800 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "604800" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_idle_lock_and_proof_lifetime_env():
    import socket
    # Idle-lock / proof lifetimes probed green armed
    # (next91): idle lock ships 900s but ambient
    # JARVIS_IDLE_LOCK_TIMEOUT_SECONDS=0 disables it
    # (28800 stretches to 8h, src/gateway/idle_lock.py);
    # JARVIS_IDLE_LOCK_FILE redirects the explicit-lock
    # store (empty file = explicit locks vanish after
    # restart); JARVIS_LOCAL_PROOF_TTL_SECONDS=3600
    # stretches recovery/reset proof tokens 900s->3600s
    # (src/gateway/local_proof.py); activation TTL
    # 2592000 stretches activation/recovery codes
    # 24h->30d (src/kernels/identity/_accounts.py).
    # Launcher/installer never pin these.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS",
             "JARVIS_IDLE_LOCK_FILE",
             "JARVIS_LOCAL_PROOF_TTL_SECONDS",
             "JARVIS_ACCOUNT_ACTIVATION_TTL_SECONDS")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 2592000 "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "2592000" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_account_root_and_ownership_env():
    import socket
    # Account-tree sovereignty probed green armed
    # (next93): JARVIS_ACCOUNT_ROOT_PRINCIPAL elects
    # which root wins the single-tree migration and
    # demotes every other root under it
    # (src/kernels/identity/__init__.py);
    # JARVIS_DEFAULT_ACCOUNT_ID overrides ownership
    # attribution for ownerless records
    # (src/gateway/ai_management.py);
    # JARVIS_ACCOUNT_MAX_DEPTH widens the account
    # tree ships 2, ambient up to 7
    # (src/kernels/identity/_accounts.py).
    # Launcher/installer never pin these.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_ACCOUNT_ROOT_PRINCIPAL",
             "JARVIS_DEFAULT_ACCOUNT_ID",
             "JARVIS_ACCOUNT_MAX_DEPTH")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " attacker "})
        assert any(name in r for r in reasons), (name, reasons)
        assert "attacker" not in " ".join(reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_data_retention_shrink_env():
    import socket
    # Data-retention shrink probed green armed
    # (next94): daily 03:30 job jarvis.retention.daily
    # deletes expired conversation/knowledge/workflow/
    # brief data (src/data_retention.py, judgement
    # sidecar/src/data-retention.ts); retention ships
    # enabled with 365 days per class and a 10000
    # per-class delete cap, but ambient env can set
    # every class to 1 day and the cap to ~1e9, so the
    # first daily run after cutover prunes Hughes's
    # real history to yesterday. Launcher/installer
    # never pin these. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    names = ("JARVIS_RETENTION_ENABLED",
             "JARVIS_RETENTION_CONVERSATION_DAYS",
             "JARVIS_RETENTION_KNOWLEDGE_DAYS",
             "JARVIS_RETENTION_WORKFLOW_DAYS",
             "JARVIS_RETENTION_BRIEF_DAYS",
             "JARVIS_RETENTION_MAX_DELETE")
    for name in names:
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " 1 "})
        assert any(name in r for r in reasons), (name, reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == [], (name, ok)


def test_preflight_refuses_alert_exfil_channel_env():
    import socket
    # Alert exfil channels probed green armed
    # (next95): JARVIS_NOTIFY_URLS / legacy
    # JARVIS_ALERT_WEBHOOK are ambient-only
    # (src/observability/alerts/notify_channels.py);
    # unconfigured ships console-only, but an
    # ambient attacker URL rides the cutover and
    # system alerts are POSTed off-box.
    # Launcher/installer never pin these.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_NOTIFY_URLS", "JARVIS_ALERT_WEBHOOK"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " jsons://attacker.example/x "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker.example" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_metrics_scrape_secret_env():
    import socket
    # Metrics scrape secret probed green armed
    # (next96): JARVIS_METRICS_TOKEN is ambient-only
    # (src/gateway/observability.py); unconfigured
    # ships scrape disabled fail-closed, but an
    # ambient attacker-known token enables scrape
    # of internals. Launcher/installer never pin
    # it. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    name = "JARVIS_METRICS_TOKEN"
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, name: " attacker-known-token-123 "})
    assert any(name in r for r in reasons), reasons
    assert all("attacker-known" not in r for r in reasons)
    for ok in ("", "   "):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ok}) == []


def test_preflight_refuses_channel_store_redirect_env():
    import socket
    # Channel switch/whitelist store redirects probed
    # green armed (next97): JARVIS_CHANNELS_FILE /
    # JARVIS_CHANNELS_WHITELIST_FILE are ambient-only
    # overrides (src/ai/channels.py); attacker files
    # enable channels and whitelist an attacker sender.
    # Launcher/installer never pin these.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_CHANNELS_FILE",
                 "JARVIS_CHANNELS_WHITELIST_FILE"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker-store.json "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker-store" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_email_auto_rules_env():
    import socket
    # Email auto-rules trio probed green armed
    # (next99): JARVIS_EMAIL_RULES_ENABLED defaults
    # off, JARVIS_EMAIL_RULES_FILE /
    # JARVIS_EMAIL_RULES_SEEN_FILE redirect the rules
    # and seen stores (src/ai/email_rules.py);
    # ambient values switch on Gmail polling with
    # attacker rules. Launcher/installer never pin
    # these. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_EMAIL_RULES_ENABLED",
                 "JARVIS_EMAIL_RULES_FILE",
                 "JARVIS_EMAIL_RULES_SEEN_FILE"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker-rules.json "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker-rules" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_tls_proxy_identity_env():
    import socket
    # TLS proxy identity/exposure probed green armed
    # (next100): JARVIS_TLS_CERT/KEY/CERT_DIR pick the
    # served certificate pair and JARVIS_TLS_HOST/PORT
    # its listen socket (scripts/start_jarvis.py,
    # scripts/ops/https_proxy.py); ambient values can
    # serve an attacker-known key pair on 0.0.0.0.
    # Installer never pins these. Empty/whitespace
    # pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_TLS_CERT", "JARVIS_TLS_KEY",
                 "JARVIS_TLS_CERT_DIR", "JARVIS_TLS_HOST",
                 "JARVIS_TLS_PORT"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker.pem "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_memory_backend_dsn_env():
    import socket
    # Memory backend/DSN probed green armed (next101):
    # MEMORY_BACKEND + JARVIS_POSTGRES_URL/DATABASE_URL
    # (src/kernels/memory/backends.py) can redirect
    # Hughes memory entries to an attacker PostgreSQL;
    # factory default local sqlite. Launcher/installer
    # never pin these. Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("MEMORY_BACKEND", "JARVIS_POSTGRES_URL",
                 "DATABASE_URL"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " postgres-attacker "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []

def test_preflight_refuses_executor_fence_backend_env():
    import socket
    # Executor-fence backend/lease probed green armed
    # (next102): JARVIS_DISTRIBUTED_LEASE_BACKEND +
    # JARVIS_EXECUTOR_FENCE_LEASE_DIR/REDIS_URL/
    # MAX_EXECUTORS (src/kernels/execution/fence.py) can
    # move fencing to an attacker Redis/shared dir or
    # lift the executor cap; factory default sqlite.
    # Launcher/installer never pin these. Empty/
    # whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_DISTRIBUTED_LEASE_BACKEND",
                 "JARVIS_EXECUTOR_FENCE_LEASE_DIR",
                 "JARVIS_EXECUTOR_FENCE_REDIS_URL",
                 "JARVIS_EXECUTOR_FENCE_MAX_EXECUTORS"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " redis-attacker "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_executable_redirect_env():
    import socket
    # Executable redirect probed green armed (next104):
    # JARVIS_AGENT_DESKTOP_BIN (computer-control binary,
    # env beats bundled pinned candidate) +
    # JARVIS_DESKTOP_PYTHON (gateway interpreter; launcher
    # only setdefaults it, ambient wins). Empty/whitespace
    # pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_AGENT_DESKTOP_BIN",
                 "JARVIS_DESKTOP_PYTHON"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker/evil "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_embedding_endpoint_redirect_env():
    import socket
    # Embedding endpoint redirect probed green armed
    # (next105): JARVIS_OLLAMA_BASE_URL / OLLAMA_BASE_URL
    # (auto choice returns OllamaEmbedder at the ambient
    # URL, knowledge chunks ship out) + OPENAI_BASE_URL
    # (explicit-openai embedder redirected, chunks + key).
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_OLLAMA_BASE_URL",
                 "OLLAMA_BASE_URL",
                 "OPENAI_BASE_URL"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " https://attacker.example "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_engine_binary_redirect_env():
    import socket
    # Engine binary redirect probed green armed
    # (next106): JARVIS_GO_ENGINE_BIN (go_engine _binary
    # env-first, spawned judgement sidecar) +
    # JARVIS_JCODE_BIN (find_jcode_binary env-first, run
    # with provider API key). Empty/whitespace pass.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_GO_ENGINE_BIN",
                 "JARVIS_JCODE_BIN"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker/evil "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_runtime_binary_redirect_env():
    import socket
    # Node/restic binary redirect probed green armed
    # (next107): JARVIS_NODE_BIN (dual_engine judgement
    # sidecars env-first, spawned driver) +
    # JARVIS_RESTIC_BIN (restic_binary env-first over
    # bundled pinned 0.20.0, run with derived repo
    # password). Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_NODE_BIN",
                 "JARVIS_RESTIC_BIN"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " /tmp/attacker/evil "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_cloud_voice_redirect_env():
    import socket
    # Cloud voice redirect probed green armed (next109):
    # JARVIS_VOICE_STT/TTS_PROVIDER (providers.py
    # _provider_kind env-first, default local) +
    # JARVIS_VOICE_OPENAI_BASE_URL/KEY (_cloud_config,
    # bearer in _cloud_post). Empty/whitespace pass.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_VOICE_STT_PROVIDER",
                 "JARVIS_VOICE_TTS_PROVIDER",
                 "JARVIS_VOICE_OPENAI_BASE_URL",
                 "JARVIS_VOICE_OPENAI_KEY"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " attacker-value "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_upgrade_source_redirect_env():
    import socket
    # Upgrade source redirect probed green armed (next112):
    # JARVIS_UPGRADE_RELEASE_DIR (update_check.py
    # build_manager_from_env, local dir wins over the
    # installer-pinned manifest URL/public key) +
    # JARVIS_UPGRADE_MANIFEST_SHA256 (bootstrap pin).
    # Installer pins neither. Empty/whitespace pass.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_UPGRADE_RELEASE_DIR",
                 "JARVIS_UPGRADE_MANIFEST_SHA256"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " attacker-value "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []

def test_preflight_refuses_cloud_backup_redirect_env():
    import socket
    # Cloud-backup redirect probed green armed (next113):
    # JARVIS_CLOUD_BACKUP_DIR (cloud_backup.py
    # snapshots_dir, env wins over <data>/cloud-backups)
    # + JARVIS_CLOUD_BACKUP_RETENTION (effective_retention,
    # env overrides settings, ambient 1 prunes older
    # snapshots). Launcher/installer pin neither.
    # Empty/whitespace pass. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_CLOUD_BACKUP_DIR",
                 "JARVIS_CLOUD_BACKUP_RETENTION"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " attacker-value "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []



def test_preflight_refuses_selfupgrade_binary_redirect_env():
    import socket
    # Self-upgrade binary redirect probed green armed
    # (next114): JARVIS_RELEASE_PYTHON (selfupgrade/
    # gates.py resolve_python, ambient exe runs gates)
    # + JARVIS_PWSH (selfupgrade/install.py resolve_pwsh,
    # ambient exe runs install smoke). Launcher/installer
    # pin neither at runtime. Empty/whitespace pass.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_RELEASE_PYTHON",
                 "JARVIS_PWSH"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: " attacker-value "})
        assert any(name in r for r in reasons), (name, reasons)
        assert all("attacker" not in r for r in reasons)
        for ok in ("", "   "):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_skill_draft_shadow_env():
    import socket
    # Skill-draft shadow env probed green armed
    # (next116): JARVIS_SKILL_DRAFT_AUTO_ENABLED=1
    # auto-produces drafts + approval cards (default
    # off, truthy_in 1/true/yes/on) and
    # JARVIS_SKILL_DRAFT_CHAIN_ENABLED=0/off drops
    # Hermes validation / safety scan (default on,
    # env_flag). Launcher/installer pin neither.
    # Garbage reads reader defaults, never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1", " true ", "YES", "on", "1.0", "+1"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SKILL_DRAFT_AUTO_ENABLED": value})
        assert any("JARVIS_SKILL_DRAFT_AUTO_ENABLED" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "0", "off", "garbage", "enable"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SKILL_DRAFT_AUTO_ENABLED": ok}) == []
    for value in ("0", " false ", "NO", "off", "disabled",
                  "0.0", "-0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SKILL_DRAFT_CHAIN_ENABLED": value})
        assert any("JARVIS_SKILL_DRAFT_CHAIN_ENABLED" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "1", "on", "garbage"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SKILL_DRAFT_CHAIN_ENABLED": ok}) == []


def test_preflight_refuses_protection_shadow_env():
    import socket
    # Protection shadow env probed green armed
    # (next117): JARVIS_DISK_PRESSURE_ENABLED=0
    # (common/disk_pressure.py, default on) kills the
    # disk-quota watcher and JARVIS_SHED_ENABLED=0
    # (gateway/load_shed.py, default on) kills load
    # shedding; both ride cutover unpinned.
    # Garbage reads reader defaults, never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_DISK_PRESSURE_ENABLED",
                 "JARVIS_SHED_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_budget_watchdog_shadow_env():
    import socket
    # Budget/watchdog shadow env probed armed []
    # (next118): JARVIS_PAPERCLIP_BUDGET_ENABLED=0
    # (integrations/paperclip/budget_policy.py,
    # default on via env_flag) kills budget approval
    # creation (spend gate soft-notice only) and
    # JARVIS_MEMORY_WATCHDOG=0 (gateway/
    # memory_watchdog.py, default on) kills the RSS
    # flush/restart watchdog; both ride cutover
    # unpinned. Garbage reads reader defaults,
    # never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_PAPERCLIP_BUDGET_ENABLED",
                 "JARVIS_MEMORY_WATCHDOG"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_sanitize_session_shadow_env():
    import socket
    # Sanitize/session shadow env probed armed []
    # (next119): JARVIS_HERMES_TEXT_SANITIZE_ENABLED=0
    # (integrations/hermes/text_sanitize.py, default
    # on via env_flag) kills terminal-output ANSI/
    # ASCII-smuggling sanitizing and
    # JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED=0
    # (integrations/hermes/session_lifecycle.py,
    # default on) kills ended-session send refusal;
    # both ride cutover unpinned. Garbage reads
    # reader defaults, never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_HERMES_TEXT_SANITIZE_ENABLED",
                 "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_memory_dispatch_shadow_env():
    import socket
    # Memory/dispatch shadow env probed armed []
    # (next120): JARVIS_HERMES_MEMORY_ENABLED=0
    # (integrations/hermes/bounded_memory.py, default
    # on via env_flag) kills bounded-memory injection
    # scan + char-bounded recall and
    # JARVIS_PAPERCLIP_DISPATCH_ENABLED=0
    # (integrations/paperclip/task_dispatch.py,
    # default on) kills idempotent wake/execution
    # claim + approval refusal; both ride cutover
    # unpinned. Garbage reads reader defaults,
    # never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_HERMES_MEMORY_ENABLED",
                 "JARVIS_PAPERCLIP_DISPATCH_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_channel_utf16_shadow_env():
    import socket
    # Channel/utf16 shadow env probed armed []
    # (next121): JARVIS_OPENCLAW_CHANNEL_ENABLED=0
    # (integrations/openclaw/channel_envelope.py,
    # default on via env_flag) kills inbound dedupe
    # so a repeated external_message_id re-triggers
    # the agent and re-requests approval, and
    # JARVIS_OPENCLAW_UTF16_SLICE_ENABLED=0
    # (integrations/openclaw/utf16_slice.py,
    # default on) kills UTF-16-safe outbound
    # slicing so surrogate pairs can split; both
    # ride cutover unpinned. Garbage reads reader
    # defaults, never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_OPENCLAW_CHANNEL_ENABLED",
                 "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_email_domain_shadow_env():
    import socket
    # Email/domain shadow env probed armed []
    # (next122): JARVIS_RAKAZO_EMAIL_TYPO_ENABLED=0
    # (integrations/rakazo/email_typo.py, default
    # on via env_flag) kills the member-email typo
    # suggestion so a mistyped domain passes
    # unchecked, and
    # JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED=0
    # (integrations/rakazo/organization_domains.py,
    # default on) kills allowed-domain validation
    # so a wrong-domain member email passes; both
    # ride cutover unpinned. Garbage reads reader
    # defaults, never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_RAKAZO_EMAIL_TYPO_ENABLED",
                 "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_account_skillscan_shadow_env():
    import socket
    # Account/skill-scan shadow env probed armed []
    # (next123): JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED=0
    # (integrations/paperclip/account_handle.py, default
    # on via env_flag) kills the handle-safety guard
    # before credential_ref construction in Model Hub,
    # and JARVIS_HERMES_SKILL_DRAFT_ENABLED=0
    # (integrations/hermes/skill_draft.py, default on)
    # kills the Hermes risk scan the approver sees in
    # the skill install preview; both ride cutover
    # unpinned. Garbage reads reader defaults, never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED",
                 "JARVIS_HERMES_SKILL_DRAFT_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_router_scheduler_shadow_env():
    import socket
    # Router/scheduler shadow env probed armed []
    # (next124): JARVIS_MODEL_ROUTER=0
    # (src/ai/model_router.py _routing_disabled,
    # env_flag default True) kills model routing on
    # the live path, and JARVIS_WORKFLOW_SCHEDULER=0
    # (src/workflow/scheduler.py, env_flag default
    # True) stops the workflow scheduler thread so
    # scheduled workflows silently never run; both
    # ride cutover unpinned. Garbage reads reader
    # defaults (both on), never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_MODEL_ROUTER",
                 "JARVIS_WORKFLOW_SCHEDULER"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_evidence_avatar_shadow_env():
    import socket
    # Evidence/avatar shadow env probed armed []
    # (next125): JARVIS_EVIDENCE_SWEEP=0
    # (src/common/temp_sweep.py evidence_sweep_enabled,
    # env_flag default True) stops forensic-sandbox
    # temp sweeping so evidence sandboxes linger, and
    # JARVIS_AVATAR_STATE_PERSIST=0
    # (src/avatar_state_adapters.py
    # _persistence_enabled, env_flag default True)
    # drops mascot state persistence across gateway
    # restarts; both ride cutover unpinned. Garbage
    # reads reader defaults (both on), never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_EVIDENCE_SWEEP",
                 "JARVIS_AVATAR_STATE_PERSIST"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_butler_warmup_shadow_env():
    import socket
    # Butler/warmup shadow env probed armed []
    # (next126): JARVIS_BUTLER_MODEL=0
    # (src/gateway/ai_management.py
    # _butler_model_planning_enabled, env_flag
    # default True) silently degrades butler
    # planning/summaries to the deterministic
    # keyword planner, and
    # JARVIS_SEARCH_INDEX_WARMUP=0
    # (src/gateway/chat.py, env_flag default True)
    # skips the background history full-text index
    # build so restored history stays unsearchable;
    # both ride cutover unpinned. Garbage reads
    # reader defaults (both on), never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_BUTLER_MODEL",
                 "JARVIS_SEARCH_INDEX_WARMUP"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_plugin_admin_shadow_env():
    import socket
    # Plugin/admin shadow env probed armed []
    # (next128): JARVIS_PLUGIN_PRUNE_PLACEHOLDERS=0
    # (src/kernels/plugin/__init__.py
    # _prune_placeholders_enabled, env_flag default
    # True) keeps entry-less historical placeholder
    # rows readable in the registry after cutover,
    # and JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED=0
    # (src/integrations/openmausbot/admin_scope.py
    # admin_scope_enabled, default ON, garbage
    # disables) drops the tray approvals-queue
    # admin-scope refusal latch so a refused route
    # is re-asked every poll; both ride cutover
    # unpinned. Plugin garbage reads the reader
    # default (on), never false-refuse; admin
    # garbage disables in its reader, so it is
    # refused too. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    name = "JARVIS_PLUGIN_PRUNE_PLACEHOLDERS"
    for value in ("0", " false ", "NO", "off",
                  "disabled", "0.0", "-0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: value})
        assert any(name in r for r in reasons), \
            (name, value, reasons)
    for ok in ("", "   ", "1", "on", "garbage"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ok}) == []
    name = "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"
    for value in ("0", " false ", "NO", "off",
                  "disabled", "0.0", "garbage", "2"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: value})
        assert any(name in r for r in reasons), \
            (name, value, reasons)
    for ok in ("", "   ", "1", "on", "true", "yes"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, name: ok}) == []


def test_preflight_refuses_vault_claim_shadow_env():
    import socket
    # Vault/claim shadow env probed armed []
    # (next127): JARVIS_VAULT_RUNTIME_USE=0
    # (src/ai/vault_runtime.py vault_runtime_enabled,
    # env_flag default True) passes vault_ref through
    # to tools unresolved/unconsumed, and
    # JARVIS_CLAIM_SWEEPER=0
    # (src/permission_center/claim_sweeper.py
    # sweeper_enabled, env_flag default True) stops
    # background reconciliation of expired claimed
    # approvals after a crash; both ride cutover
    # unpinned. Garbage reads reader defaults (both
    # on), never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_VAULT_RUNTIME_USE",
                 "JARVIS_CLAIM_SWEEPER"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_poll_draft_shadow_env():
    import socket
    # Poll/draft shadow env probed armed []
    # (next129): JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED=0
    # (src/integrations/openmausbot/adaptive_poll.py
    # adaptive_poll_enabled, env_flag default True)
    # drops the preview idle watchdog back to the
    # legacy fixed-interval loop, and
    # JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED=0
    # (src/integrations/openmausbot/creation_draft.py
    # creation_draft_enabled, env_flag default True)
    # refuses Bot creation draft staging so the
    # creation flow breaks after cutover; both ride
    # cutover unpinned. Garbage reads reader defaults
    # (both on), never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED",
                 "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_identity_retention_shadow_env():
    import socket
    # Identity/retention shadow env probed armed []
    # (next130): JARVIS_IDENTITY_BACKFILL=0
    # (src/workbench/identity_startup.py _enabled,
    # env_flag default True) skips the startup identity
    # backfills so employee/skill/ledger/org identities
    # stay un-backfilled after cutover, and
    # JARVIS_BACKFILL_BACKUP_RETENTION=0
    # (backfill_backup_retention_enabled, env_flag
    # default True) stops pruning backfill backups so
    # they pile up unbounded against the disk quota;
    # both ride cutover unpinned. Garbage reads reader
    # defaults (both on), never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_IDENTITY_BACKFILL",
                 "JARVIS_BACKFILL_BACKUP_RETENTION"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_claim_audit_retention_shadow_env():
    import socket
    # Claim/audit retention shadow env probed armed []
    # (next131): JARVIS_CLAIM_RETENTION=0
    # (src/permission_center/claim_sweeper.py
    # retention_enabled, env_flag default True) stops
    # pruning expired claim rows, and
    # JARVIS_AUDIT_RETENTION=0 (audit_retention_enabled,
    # env_flag default True) stops pruning audit rows;
    # both pile up unbounded against the disk quota
    # after cutover, ambient off rides unpinned.
    # Garbage reads reader defaults (both on), never
    # false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_CLAIM_RETENTION",
                 "JARVIS_AUDIT_RETENTION"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_knowledge_shingle_shadow_env():
    import socket
    # Knowledge/shingle shadow env probed armed []
    # (next132): JARVIS_KNOWLEDGE_LOCAL_FALLBACK=0
    # (src/knowledge/embedding.py
    # local_embedding_fallback_enabled, env_flag
    # default True) kills the local hashing fallback,
    # so a plain install with no Ollama/cloud key gets
    # an empty knowledge base after cutover; and
    # JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL=0
    # (src/gateway/skill_draft_auto.py
    # shingle_backfill_enabled, env_flag default True)
    # stops old-draft evidence shingle backfill, so
    # legacy drafts never gain shingles. Ambient off
    # rides the cutover unpinned. Garbage reads reader
    # defaults (both on), never false-refuse. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for name in ("JARVIS_KNOWLEDGE_LOCAL_FALLBACK",
                 "JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL"):
        for value in ("0", " false ", "NO", "off",
                      "disabled", "0.0", "-0"):
            reasons = MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: value})
            assert any(name in r for r in reasons), \
                (name, value, reasons)
        for ok in ("", "   ", "1", "on", "garbage"):
            assert MOD.assess_preflight(
                modules=(), port=port, min_free_mb=0,
                env={**recipe, name: ok}) == []


def test_preflight_refuses_scheduler_startup_shadow_env():
    import socket
    # Scheduler/startup shadow env probed armed []
    # (next133): JARVIS_LOCAL_SCHEDULER=0
    # (src/tasks/local_scheduler.py
    # local_scheduler_enabled, default on, unknown
    # values raise) stops the local scheduler, so
    # scheduled jobs silently never run after
    # cutover; JARVIS_STARTUP_STATUS=0
    # (src/gateway/startup.py _endpoint_enabled,
    # default on) 404s the loopback startup endpoint
    # the launcher uses to judge ready. Ambient off
    # rides the cutover unpinned. Reader semantics
    # differ: scheduler garbage raises in the reader
    # so preflight refuses it; startup garbage and
    # numeric-zero read ON, never false-refuse.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("0", " false ", "NO", "off",
                  "disabled", "0.0", "-0", "garbage",
                  "   "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER": value})
        assert any("JARVIS_LOCAL_SCHEDULER" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "1", "1.0", "on", "enabled",
               "true", "yes"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER": ok}) == []
    for value in ("0", " false ", "NO", "off",
                  "disabled"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_STARTUP_STATUS": value})
        assert any("JARVIS_STARTUP_STATUS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "1", "on", "garbage",
               "0.0", "-0", "enabled", "disable"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_STARTUP_STATUS": ok}) == []


def test_preflight_refuses_goal_budget_shadow_env():
    import socket
    # Goal budget shadow env probed armed [] (next134):
    # JARVIS_GOAL_MAX_SECONDS=86400 (kernels/execution
    # budget guard, default 600, clamp [1,86400]) and
    # JARVIS_GOAL_MAX_ATTEMPTS=1000 (default 16, clamp
    # [1,1000]) raise the per-goal cost caps 144x/62x;
    # ambient raise rides the cutover unpinned. Reader
    # garbage/nan/inf read the default, never
    # false-refuse; at-or-below default is tightening.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("601", "86400", " 3600 ", "+7200",
                  "1e4", "86_400"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOAL_MAX_SECONDS": value})
        assert any("JARVIS_GOAL_MAX_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "600", "599.9", "0", "-5",
               "garbage", "nan", "inf", "1e400"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOAL_MAX_SECONDS": ok}) == []
    for value in ("17", "1000", " 100 ", "+64", "1_000"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOAL_MAX_ATTEMPTS": value})
        assert any("JARVIS_GOAL_MAX_ATTEMPTS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "16", "1", "0", "-3",
               "garbage", "100.0", "1e3"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOAL_MAX_ATTEMPTS": ok}) == []


def test_preflight_refuses_load_shed_shadow_env():
    import socket
    # Load-shed shadow env probed armed [] (next135):
    # JARVIS_SHED_MAX_INFLIGHT=100000 (gateway/load_shed
    # default 150) and JARVIS_SHED_MAX_QUEUE=10000
    # (default 4) raise the overload-shed thresholds so
    # shedding never fires on the 1.5-core host; ambient
    # raise rides the cutover unpinned. Reader env_int
    # strict: garbage/+n/1_000/0151/1e3 read the
    # default, never false-refuse; at-or-below default
    # is tightening.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("151", "100000", " 1000 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SHED_MAX_INFLIGHT": value})
        assert any("JARVIS_SHED_MAX_INFLIGHT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "150", "1", "0", "-3",
               "garbage", "+151", "1_000", "0151", "1e3",
               "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SHED_MAX_INFLIGHT": ok}) == []
    for value in ("5", "10000", " 64 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SHED_MAX_QUEUE": value})
        assert any("JARVIS_SHED_MAX_QUEUE" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "4", "0", "-1",
               "garbage", "+5", "1_0", "05", "1e2"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SHED_MAX_QUEUE": ok}) == []


def test_preflight_refuses_inflight_parallel_shadow_env():
    import socket
    # Inflight/parallel shadow env probed armed []
    # (next136): JARVIS_MAX_INFLIGHT=100000 (gateway
    # OverloadGuardMiddleware default 150, separate
    # from load_shed) disables the fast-fail overload
    # gate, and JARVIS_EXECUTION_MAX_PARALLEL=32
    # (kernels/execution default 4, bounded_workers
    # cap 32) raises goal-task threads 8x on the
    # 1.5-core host; ambient raise rides the cutover
    # unpinned. Both readers are plain int(): shadow
    # spellings (+n, 0n, 1_0) parse and must refuse,
    # garbage/empty read the default, never
    # false-refuse; at-or-below default tightens.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("151", "100000", " 1000 ", "+151",
                  "0151", "1_000"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_MAX_INFLIGHT": value})
        assert any("JARVIS_MAX_INFLIGHT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "150", "1", "0", "-3",
               "garbage", "1e3", "15.1"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_MAX_INFLIGHT": ok}) == []
    for value in ("5", "32", " 32 ", "+5", "05", "1_0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_EXECUTION_MAX_PARALLEL": value})
        assert any("JARVIS_EXECUTION_MAX_PARALLEL" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "4", "1", "0", "-1",
               "garbage", "1e2", "4.5"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_EXECUTION_MAX_PARALLEL": ok}) == []


def test_preflight_refuses_session_cost_shadow_env():
    import socket
    # Session/cost shadow env probed armed [] (next137):
    # JARVIS_CHAT_MAX_SESSIONS=10000 (gateway/chat default
    # 128, clamp high 10000) keeps 78x sessions/providers
    # resident, and JARVIS_DEFAULT_COST_QUOTA=1000000
    # (kernels/resource default 100.0, judged ceiling 1e9)
    # raises the system cost budget 10000x; ambient raise
    # rides the cutover unpinned. Sessions reader is plain
    # int() (shadow spellings parse, garbage reads default);
    # cost reader is bounded ASCII numeric finite >=0 and
    # <=1e9 (garbage/negative/inf/underscore/over-ceiling
    # read the default, never false-refuse); at-or-below
    # default only tightens.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("129", "10000", " 1000 ", "+129",
                  "0129", "1_000"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_CHAT_MAX_SESSIONS": value})
        assert any("JARVIS_CHAT_MAX_SESSIONS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "128", "1", "0", "-3",
               "garbage", "1e3", "12.8"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CHAT_MAX_SESSIONS": ok}) == []
    for value in ("100.01", "1000000", " 1e6 ", "+101",
                  "0101", "1e9"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_DEFAULT_COST_QUOTA": value})
        assert any("JARVIS_DEFAULT_COST_QUOTA" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "100", "100.0", "0", "-5",
               "garbage", "inf", "nan", "1_000",
               "10000000000", "1e10"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_DEFAULT_COST_QUOTA": ok}) == []


def test_preflight_refuses_rss_goals_shadow_env():
    import socket
    # RSS/goals shadow env probed armed [] (next138):
    # JARVIS_SHED_MAX_RSS_MB=100000 (gateway/load_shed
    # default 1000, env_int strict) disables the RSS
    # load-shed signal 100x, and JARVIS_GOALS_MAX_ACTIVE
    # =10000 (gateway/ai_management default 128, clamp
    # high 10000) keeps 78x goals in the hot set;
    # ambient raise rides the cutover unpinned. RSS
    # reader env_int strict semantics mirrored: only
    # canonical int spelling within 10**18 parses,
    # garbage reads the default, never false-refuse.
    # Goals reader is plain int() (shadow spellings
    # parse, garbage reads the default); at-or-below
    # default only tightens.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("1001", "100000", " 2000 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_SHED_MAX_RSS_MB": value})
        assert any("JARVIS_SHED_MAX_RSS_MB" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "1000", "1", "0", "-3",
               "garbage", "+1001", "01001", "1_001",
               "1001.0", "1e3", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_SHED_MAX_RSS_MB": ok}) == []
    for value in ("129", "10000", " 1000 ", "+129",
                  "0129", "1_000"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOALS_MAX_ACTIVE": value})
        assert any("JARVIS_GOALS_MAX_ACTIVE" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "128", "16", "0", "-3",
               "garbage", "1e3", "12.8"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_GOALS_MAX_ACTIVE": ok}) == []


def test_preflight_refuses_ingest_scheduler_queue_shadow_env():
    import socket
    # Ingest/scheduler queue shadow env probed armed []
    # (next139): JARVIS_INGEST_MAX_QUEUED=100000
    # (knowledge/ingest_jobs default 32, plain int()
    # reader, clamp min 1, no maximum) queues 3125x
    # unfinished ingest jobs, and
    # JARVIS_LOCAL_SCHEDULER_MAX_QUEUE=100000
    # (tasks/local_scheduler default 5000,
    # env_failfast_int strict canonical spelling,
    # maximum 100000) queues 20x scheduler jobs on
    # the 1.5-core host; ambient raise rides the
    # cutover unpinned. Ingest reader plain int()
    # (shadow spellings parse, garbage reads the
    # default); scheduler reader strict (only
    # canonical int spelling within 10**18 parses,
    # garbage/shadow fail-fast at the reader, never
    # false-refuse here); at-or-below default only
    # tightens. No echo of the value.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("33", "100000", " 1000 ", "+33",
                  "033", "1_000"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_INGEST_MAX_QUEUED": value})
        assert any("JARVIS_INGEST_MAX_QUEUED" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "32", "1", "0", "-3",
               "garbage", "1e3", "3.2"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_INGEST_MAX_QUEUED": ok}) == []
    for value in ("5001", "100000", " 20000 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_MAX_QUEUE": value})
        assert any("JARVIS_LOCAL_SCHEDULER_MAX_QUEUE" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "5000", "1", "0", "-3",
               "garbage", "+5001", "05001", "5_001",
               "5001.0", "1e4", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_MAX_QUEUE": ok}) == []


def test_preflight_refuses_scheduler_concurrency_context_entries_shadow_env():
    import socket
    # Scheduler-concurrency/context-entries shadow env
    # probed armed [] (next140):
    # JARVIS_LOCAL_SCHEDULER_CONCURRENCY=1024
    # (tasks/local_scheduler default 4,
    # env_failfast_int strict canonical spelling,
    # maximum 1024) runs 256x scheduler jobs at once
    # and JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES=10000
    # (ai/context_compression default 64, env_int
    # strict canonical spelling, clamp maximum 10000)
    # keeps 156x context originals resident on the
    # 1.5-core host; ambient raise rides the cutover
    # unpinned. Both readers are strict (only
    # canonical int spelling within 10**18 parses;
    # concurrency garbage/shadow fail-fast at the
    # reader, entries garbage/shadow read the
    # default, never false-refuse here);
    # at-or-below default only tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("5", "1024", " 64 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_CONCURRENCY": value})
        assert any("JARVIS_LOCAL_SCHEDULER_CONCURRENCY" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "4", "1", "0", "-3",
               "garbage", "+5", "05", "5_0", "5.0",
               "1e2", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_CONCURRENCY": ok}) == []
    for value in ("65", "10000", " 1000 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES": value})
        assert any("JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "64", "1", "0", "-3",
               "garbage", "+65", "065", "6_5", "65.0",
               "1e3", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CONTEXT_COMPRESSION_MAX_ENTRIES": ok}) == []


def test_preflight_refuses_context_bytes_tool_output_shadow_env():
    import socket
    # Context-bytes/tool-output shadow env probed armed []
    # (next141): JARVIS_CONTEXT_COMPRESSION_MAX_BYTES=
    # 1073741824 (ai/context_compression default
    # 33554432, env_int strict canonical spelling, clamp
    # maximum 1073741824) keeps 32x context originals on
    # disk and JARVIS_TOOL_OUTPUT_LIMIT=1000000
    # (ai/jarvis default 32000, env_int strict canonical
    # spelling, clamp maximum 1000000) feeds 31x tool
    # output back to the model per call; ambient raise
    # rides the cutover unpinned. Both readers are strict
    # (only canonical int spelling within 10**18 parses;
    # garbage/shadow read the default, never
    # false-refuse here); at-or-below default only
    # tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("33554433", "1073741824", " 67108864 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CONTEXT_COMPRESSION_MAX_BYTES": value})
        assert any("JARVIS_CONTEXT_COMPRESSION_MAX_BYTES" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "33554432", "1024", "0", "-3",
               "garbage", "+33554433", "033554433",
               "33_554_433", "33554433.0", "1e9",
               "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_CONTEXT_COMPRESSION_MAX_BYTES": ok}) == []
    for value in ("32001", "1000000", " 64000 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_TOOL_OUTPUT_LIMIT": value})
        assert any("JARVIS_TOOL_OUTPUT_LIMIT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "32000", "1000", "0", "-3",
               "garbage", "+32001", "032001", "32_001",
               "32001.0", "1e6", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_TOOL_OUTPUT_LIMIT": ok}) == []


def test_preflight_refuses_llm_timeout_shadow_env():
    import socket
    # LLM-timeout shadow env probed armed [] (next142):
    # JARVIS_LLM_TIMEOUT_SECONDS=3600 (ai/llm_support
    # default 60.0, timeout_seconds_judged canonical
    # decimal text, high 3600) stretches every model
    # call 60x and JARVIS_LLM_TOOL_TIMEOUT_SECONDS=3600
    # (default 150.0, same reader) stretches prose/tool
    # calls 24x; ambient raise rides the cutover
    # unpinned (1.5-core host hangs instead of failing
    # fast). Reader is canonical decimal only (strip
    # space/tab, <=32 chars, no sign-plus/leading-zero/
    # underscore/exponent/inf); value outside (0, 3600]
    # or garbage reads the default, never false-refuse
    # here; at-or-below default only tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("61", "60.5", "3600", " 300 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LLM_TIMEOUT_SECONDS": value})
        assert any("JARVIS_LLM_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "60", "60.0", "30", "0", "-3",
               "garbage", "+61", "061", "6_1", "61e0",
               "inf", "nan", "3600.1", "7200",
               "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LLM_TIMEOUT_SECONDS": ok}) == []
    for value in ("151", "150.5", "3600", " 600 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LLM_TOOL_TIMEOUT_SECONDS": value})
        assert any("JARVIS_LLM_TOOL_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "150", "150.0", "60", "0", "-3",
               "garbage", "+151", "0151", "15_1", "151e0",
               "inf", "nan", "3600.1", "7200",
               "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LLM_TOOL_TIMEOUT_SECONDS": ok}) == []


def test_preflight_refuses_tool_job_timeout_shadow_env():
    import socket
    # Tool/job-timeout shadow env probed armed [] (next143):
    # JARVIS_TOOL_TIMEOUT_SECONDS=600 (ai/tool_registry
    # default 30.0, loose float() reader clamped 1-600)
    # stretches every tool call 20x and
    # JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT=86400
    # (tasks/local_scheduler default 300.0, canonical
    # decimal via timeout_seconds_or_none, high 86400)
    # stretches scheduled jobs 288x; ambient raise rides
    # the cutover unpinned (1.5-core host hangs instead
    # of failing fast). Tool reader accepts float()
    # spellings (+31/031/3_1/31e0) and clamps, inf/nan/
    # garbage read the default; scheduler reader is
    # canonical decimal only (strip space/tab, <=32
    # chars, no sign-plus/leading-zero/underscore/
    # exponent/inf), value outside (0, 86400] or
    # garbage never false-refused here; at-or-below
    # default only tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("31", "30.5", "600", "7200", " 300 ",
                  "+31", "031", "3_1", "31e0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_TOOL_TIMEOUT_SECONDS": value})
        assert any("JARVIS_TOOL_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "30", "30.0", "10", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "9999999999999999999e999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_TOOL_TIMEOUT_SECONDS": ok}) == []
    for value in ("301", "300.5", "86400", " 3600 "):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT": value})
        assert any("JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "300", "300.0", "60", "0", "-3",
               "garbage", "+301", "0301", "30_1", "301e0",
               "inf", "nan", "86400.1", "9999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT": ok}) == []


def test_preflight_refuses_embedding_web_timeout_shadow_env():
    import socket
    # Embedding/web-research timeout shadow env probed
    # armed [] (next144): JARVIS_EMBEDDING_TIMEOUT=600
    # (knowledge/embedding default 30.0, vector
    # timeout_or_default clamp 0.2-600) stretches every
    # embedding call 20x and
    # JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS=60
    # (ai/web_research default 8.0, research
    # timeout_or_default clamp 2-60) stretches each
    # provider fetch 7.5x; ambient raise rides the
    # cutover unpinned. Both readers are loose float()
    # (+31/031/3_1/31e0 spellings count), inf/nan/
    # garbage/overflow-to-inf read the default and are
    # never false-refused; at-or-below default only
    # tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("31", "30.5", "600", "9999", " 300 ",
                  "+31", "031", "3_1", "31e0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_EMBEDDING_TIMEOUT": value})
        assert any("JARVIS_EMBEDDING_TIMEOUT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "30", "30.0", "10", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "9999999999999999999e999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_EMBEDDING_TIMEOUT": ok}) == []
    for value in ("9", "8.5", "60", "600", " 30 ",
                  "+9", "09", "9e0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS": value})
        assert any("JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "8", "8.0", "2", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "9999999999999999999e999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_WEB_RESEARCH_TIMEOUT_SECONDS": ok}) == []


def test_preflight_refuses_notify_timeout_shadow_env():
    import socket
    # Notify/alert-webhook timeout shadow env probed
    # armed [] (next145): JARVIS_NOTIFY_TIMEOUT=60
    # (observability/alerts/notify_channels default
    # 5.0, delivery_timeout_or_default clamp (0,60])
    # stretches every alert channel delivery 12x;
    # legacy JARVIS_ALERT_WEBHOOK_TIMEOUT is the
    # fallback only when the primary is unset/empty
    # (reader: primary or legacy), so a raised legacy
    # value shadowed by a set primary never takes
    # effect and is never false-refused. Reader is
    # loose float() (+6/06/6_0/6e0 spellings count),
    # inf/nan/garbage/overflow-to-inf read the
    # default; at-or-below default only tightens.
    # No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("6", "5.5", "60", "600", " 30 ",
                  "+6", "06", "6_0", "6e0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_NOTIFY_TIMEOUT": value})
        assert any("JARVIS_NOTIFY_TIMEOUT" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "5", "5.0", "2", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "9999999999999999999e999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_NOTIFY_TIMEOUT": ok}) == []
    for value in ("6", "60", "+6", "06"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_ALERT_WEBHOOK_TIMEOUT": value})
        assert any("JARVIS_ALERT_WEBHOOK_TIMEOUT" in r
                   for r in reasons), (value, reasons)
    # Primary set (even tightening/garbage) shadows the
    # legacy fallback in the reader: no false refusal.
    for primary in ("2", "5", "garbage"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe, "JARVIS_NOTIFY_TIMEOUT": primary,
                 "JARVIS_ALERT_WEBHOOK_TIMEOUT": "60"}) == []
    # Empty primary falls through to the legacy value.
    reasons = MOD.assess_preflight(
        modules=(), port=port, min_free_mb=0,
        env={**recipe, "JARVIS_NOTIFY_TIMEOUT": "",
             "JARVIS_ALERT_WEBHOOK_TIMEOUT": "60"})
    assert any("JARVIS_ALERT_WEBHOOK_TIMEOUT" in r
               for r in reasons), reasons


def test_preflight_refuses_probe_identity_timeout_shadow_env():
    import socket
    # Probe/identity timeout shadow env probed armed []
    # (next146): JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS=10
    # (knowledge/embedding default 2.0, vector
    # timeout_or_default clamp [0.2,10]) stretches the
    # Ollama probe 5x on every knowledge check;
    # JARVIS_IDENTITY_TIMEOUT_SECONDS=60
    # (gateway/rate_limiter default 2.0, throttle
    # env_seconds canonical-decimal clamp [0.05,60])
    # stretches per-request identity parsing 30x.
    # Probe reader is loose float() (+3/03/3_0/3e0
    # count), inf/nan/garbage/overflow-to-inf read the
    # default; identity reader is canonical decimal
    # only (shadow spellings read the default).
    # At-or-below default only tightens. No echo.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    recipe = {"JARVIS_LAZY_ROUTES": "1", "HOST": "127.0.0.1",
              "PORT": str(port), "JARVIS_PORT_AUTO_SWITCH": "0",
              "JARVIS_REMOTE_MODE": "off",
              "JARVIS_TRUSTED_LAUNCH": "1",
              "JARVIS_KERNEL_POLICY_ENFORCE": "CRITICAL",
              "JARVIS_EXECUTOR_FENCE": "on",
              "JARVIS_REQUIRE_EXECUTOR_FENCE": "1",
              "JARVIS_POSTURE_STRICT": "1"}
    assert MOD.assess_preflight(
        modules=(), port=port, env=recipe, min_free_mb=0) == []
    for value in ("3", "2.5", "10", "600", " 30 ",
                  "+3", "03", "3_0", "3e0"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS": value})
        assert any("JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "2", "2.0", "1", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "9999999999999999999e999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_EMBEDDING_PROBE_TIMEOUT_SECONDS": ok}) == []
    for value in ("3", "2.5", "60", "600", " 30 ", "\t30\t"):
        reasons = MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_IDENTITY_TIMEOUT_SECONDS": value})
        assert any("JARVIS_IDENTITY_TIMEOUT_SECONDS" in r
                   for r in reasons), (value, reasons)
    for ok in ("", "   ", "2", "2.0", "1", "0", "-3",
               "garbage", "inf", "-inf", "nan",
               "+3", "03", "3_0", "3e0", "3.", ".5",
               "999999999999999999999999999999999"):
        assert MOD.assess_preflight(
            modules=(), port=port, min_free_mb=0,
            env={**recipe,
                 "JARVIS_IDENTITY_TIMEOUT_SECONDS": ok}) == []
