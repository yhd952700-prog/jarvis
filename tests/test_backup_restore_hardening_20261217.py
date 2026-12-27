"""备份恢复硬化（2026-12-17 演练分片）：穿越/篡改/错口令/损坏/排除。"""
from __future__ import annotations
import base64, gzip, hashlib, json
from pathlib import Path
import pytest
from src.backup.backup_manager import BackupManager, BackupSource, safe_join
from src.cli.backup_commands import BackupCommandManager as CliBackupManager

def test_safe_join_rejects_traversal(tmp_path):
    for bad in ("../evil.txt", "a/../../evil.txt", "/etc/passwd", "C:/evil", "", ".."):
        with pytest.raises(ValueError):
            safe_join(tmp_path, bad)
    assert safe_join(tmp_path, "a/b.txt") == tmp_path / "a" / "b.txt"

def _cli(tmp_path):
    data = tmp_path / "data"; data.mkdir()
    (data / "config").mkdir(); (data / "config" / "app.json").write_text('{"x":1}')
    (data / "note.txt").write_text("hello-drill")
    (data / "model_config.key").write_text("PLAIN-MODEL-KEY-SENTINEL")
    (data / "backup.key").write_text("BACKUP-KEY-SENTINEL")
    (data / "backups" / "auto").mkdir(parents=True)
    (data / "backups" / "auto" / "old.enc").write_bytes(b"nested-archive")
    vault = data / "vault"; vault.mkdir()
    (vault / "c2VjcmV0.bin").write_bytes(b'{"nonce":"n","ct":"CIPHER-SENTINEL"}')
    (vault / "master.kek").write_text("KEK-SENTINEL")
    return data, CliBackupManager(backup_dir=str(tmp_path / "bk"), data_dir=str(data))

def test_cli_encrypted_backup_excludes_keys_and_nested(tmp_path):
    data, cli = _cli(tmp_path)
    r = cli.create_backup(encrypted=True, password="drill-pass-123")
    blob = Path(r["file_path"]).read_bytes()
    for sentinel in (b"PLAIN-MODEL-KEY", b"BACKUP-KEY", b"KEK-SENTINEL", b"hello-drill", b"CIPHER-SENTINEL"):
        assert sentinel not in blob
    # 恢复到新目录：文件/配置/vault密文在，密钥与嵌套备份不在
    out = tmp_path / "restored"
    cli.restore_backup(r["backup_id"], target=str(out), password="drill-pass-123")
    assert (out / "note.txt").read_text() == "hello-drill"
    assert (out / "config" / "app.json").exists()
    assert (out / "vault" / "c2VjcmV0.bin").exists()
    assert not (out / "model_config.key").exists()
    assert not (out / "backup.key").exists()
    assert not (out / "vault" / "master.kek").exists()
    assert not (out / "backups").exists()

def test_cli_wrong_password_and_corrupt_refused_target_untouched(tmp_path):
    data, cli = _cli(tmp_path)
    r = cli.create_backup(encrypted=True, password="right-pass")
    out = tmp_path / "restored"
    with pytest.raises(ValueError):
        cli.restore_backup(r["backup_id"], target=str(out), password="wrong-pass")
    assert not out.exists() or list(out.iterdir()) == []
    # 损坏：截断归档文件后新 manager 恢复应拒绝且不写目标
    arc = Path(r["file_path"]); raw = arc.read_bytes()
    arc.write_bytes(raw[: len(raw) // 2])
    cli2 = CliBackupManager(backup_dir=str(tmp_path / "bk"), data_dir=str(data))
    out2 = tmp_path / "restored2"
    with pytest.raises(ValueError):
        cli2.restore_backup(r["backup_id"], target=str(out2), password="right-pass")
    assert not out2.exists() or list(out2.iterdir()) == []

def test_base_restore_traversal_and_tamper_refused_no_partial(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "good.txt").write_text("good")
    mgr = BackupManager(backup_dir=tmp_path / "bk",
                        source_paths={BackupSource.USER_DATA: src})
    meta = mgr.create_backup(compress=False)
    payload = json.loads(Path(meta.file_path).read_text())
    files = payload["data"]["user_data"]["files"]
    # 篡改 good.txt 内容但不改 sha256 -> 预检拒绝，目标不写
    files["good.txt"]["content_b64"] = base64.b64encode(b"evil").decode()
    files["good.txt"]["size_bytes"] = 4
    Path(meta.file_path).write_text(json.dumps(payload))
    target = tmp_path / "out"
    res = mgr.restore_backup(meta.backup_id, target_dir=target)
    assert res.success is False
    assert not (target / "user_data" / "good.txt").exists()
    # 路径穿越条目 -> 拒绝且不写到目标外
    payload2 = json.loads(Path(meta.file_path).read_text())
    f2 = payload2["data"]["user_data"]["files"]
    f2["good.txt"]["content_b64"] = base64.b64encode(b"good").decode()
    f2["good.txt"]["sha256"] = hashlib.sha256(b"good").hexdigest()
    f2["../escape.txt"] = {"encoding": "base64",
        "content_b64": base64.b64encode(b"x").decode(), "size_bytes": 1,
        "sha256": hashlib.sha256(b"x").hexdigest(), "sqlite": False}
    Path(meta.file_path).write_text(json.dumps(payload2))
    res2 = mgr.restore_backup(meta.backup_id, target_dir=target)
    assert res2.success is False
    assert not (tmp_path / "escape.txt").exists()
    assert not (target / "user_data" / "good.txt").exists()

def test_cli_plan_skips_incremental_tombstones(tmp_path):
    data, cli = _cli(tmp_path)
    plan, _ = cli._plan_restore(
        {"user_data": {"exists": True, "type": "directory", "path": str(data),
                       "files": {"gone.txt": {"deleted": True},
                                 "kept.txt": {"content_b64": base64.b64encode(b"k").decode(),
                                              "size_bytes": 1}}}},
        ["user_data"], str(tmp_path / "out"))
    assert [p.name for p, _, _ in plan] == ["kept.txt"]
    with pytest.raises(ValueError):
        cli._plan_restore(
            {"user_data": {"exists": True, "type": "directory", "path": str(data),
                           "files": {"../escape.txt": {"content_b64": "eA==", "size_bytes": 1}}}},
            ["user_data"], str(tmp_path / "out"))
