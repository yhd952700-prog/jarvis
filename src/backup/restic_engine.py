"""增量去重引擎适配：restic 0.20.0（2026-12-20 实测二选一胜出）。

口径（实测结论，见 JOURNAL-backup-recovery-20261220.md）：
- JARVIS 管清单与保留语义，restic 只做增量去重存储；引擎不设
  forget 政策，清单到期才由 JARVIS 显式 forget+prune。
- restic 仓库自带加密，绝不逐文件 age 加密仓库（破坏去重）；
  仓库密码由现有 backup.key 32 字节种子派生，一把钥匙一个权威，
  age 继续管导出归档加密。
- 恢复后必须按清单逐文件 SHA-256 对账才算成功，不只看引擎 rc
  （实测一例高负载恢复缺文件被 rc 淹没）。
- 二进制随包形态：官方单 exe（Windows zip 13.9MB）；未随包时
  status 如实报未安装，绝不假装增量已启用。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

RESTIC_VERSION = "0.20.0"
RESTIC_LICENSE = "BSD-2-Clause"


def restic_binary() -> str | None:
    """随包/系统 restic 路径；找不到返回 None（诚实未安装）。"""
    env = os.environ.get("JARVIS_RESTIC_BIN", "").strip()
    if env and Path(env).exists():
        return env
    return shutil.which("restic")


def incremental_engine_status() -> dict:
    binary = restic_binary()
    return {
        "engine": "restic",
        "version": RESTIC_VERSION,
        "license": RESTIC_LICENSE,
        "selected": True,
        "binary_available": binary is not None,
        "binary_path": binary,
        "note": ("增量去重引擎已选 restic；二进制未随包/未安装时增量备份不启用，"
                 "现有 age 全量归档不受影响。" if binary is None else
                 "restic 二进制可用；清单与保留仍由 JARVIS 管。"),
    }


def _password_from_seed(seed: bytes) -> str:
    if len(seed) != 32:
        raise ValueError("restic 仓库密码种子必须是 32 字节")
    return hashlib.sha256(b"jarvis-restic-v1:" + seed).hexdigest()


def _run(binary: str, repo: Path, seed: bytes, args: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["RESTIC_REPOSITORY"] = str(repo)
    env["RESTIC_PASSWORD"] = _password_from_seed(seed)
    return subprocess.run(
        [binary, *args], env=env, capture_output=True, text=True, timeout=3600)


def restic_backup(repo: Path, seed: bytes, sources: list[Path]) -> dict:
    """增量备份一次，返回 snapshot_id 进 JARVIS 清单。"""
    binary = restic_binary()
    if binary is None:
        raise RuntimeError("restic 二进制未安装，增量备份未启用")
    repo = Path(repo)
    repo.mkdir(parents=True, exist_ok=True)
    if not (repo / "config").exists():
        init = _run(binary, repo, seed, ["init", "--json"])
        if init.returncode != 0:
            raise RuntimeError(f"restic init 失败：{init.stderr.strip()[-300:]}")
    proc = _run(binary, repo, seed,
                ["backup", "--json", *[str(s) for s in sources]])
    if proc.returncode != 0:
        raise RuntimeError(f"restic backup 失败：{proc.stderr.strip()[-300:]}")
    snapshot_id = None
    for line in proc.stdout.splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("message_type") == "summary":
            snapshot_id = obj.get("snapshot_id")
    if not snapshot_id:
        raise RuntimeError("restic backup 未返回 snapshot_id，清单不登记")
    return {"snapshot_id": snapshot_id, "engine": "restic",
            "version": RESTIC_VERSION}


def restic_restore_verify(repo: Path, seed: bytes, snapshot_id: str,
                          target: Path, manifest: dict[str, str]) -> dict:
    """恢复并逐文件 SHA-256 对账；对不上如实 ok=False。"""
    binary = restic_binary()
    if binary is None:
        raise RuntimeError("restic 二进制未安装，无法恢复增量快照")
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    proc = _run(binary, Path(repo), seed,
                ["restore", snapshot_id, "--target", str(target)])
    mismatched: list[str] = []
    missing: list[str] = []
    for rel, expected in manifest.items():
        candidate = target / rel
        if not candidate.exists():
            # restic 恢复保留源绝对路径层级，退到 basename 查找
            hits = list(target.rglob(Path(rel).name))
            candidate = hits[0] if hits else candidate
        if not candidate.exists():
            missing.append(rel)
            continue
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if digest != expected:
            mismatched.append(rel)
    ok = proc.returncode == 0 and not missing and not mismatched
    return {"ok": ok, "snapshot_id": snapshot_id,
            "checked": len(manifest), "missing": missing,
            "mismatched": mismatched,
            "message": ("恢复对账通过：逐文件哈希一致。" if ok else
                        "恢复对账未通过：缺失/哈希不一致文件见清单，不算成功。")}
