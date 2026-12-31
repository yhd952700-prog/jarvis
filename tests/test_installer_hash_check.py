"""安装器哈希校验测试：存在性 + 哈希。

验收四态（任务书）：
  1. 正常安装 → 哈希全过；
  2. 篡改一关键文件一字节 → 自检失败并点名该文件；
  3. 删一关键文件 → 自检失败（旧行为仍保住）；
  4. 清单本身损坏 → 显性失败，不静默跳过校验（清单缺失同理）。

另钉住：清单须覆盖全部 35 项必备文件；打包时缺文件即拒绝生成清单；
``diagnostics._collect_integrity`` 与 ``installation_incomplete`` 结论接入
哈希结果；PS1 的 ``Test-RequiredFileHashes`` 与 NSI 的清单存在性检查静态存在。

PS1 本身无 Linux 执行环境（无 pwsh），只做静态解析测试；NSIS 同理只验
makensis 编译（见 NOTES），哈希逻辑以本模块的 Python 实现 + PS1 逐行对齐为准。
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from src.common.install_manifest import (
    INSTALL_MANIFEST_NAME,
    InstallManifestError,
    build_install_manifest,
    verify_install_hashes,
    write_install_manifest,
)
from src.desktop import diagnostics
from src.desktop.diagnostics import _collect_integrity, create_bundle, verify_bundle

ROOT = Path(__file__).resolve().parent.parent
PS1 = ROOT / "Install-Jarvis.ps1"
NSI = ROOT / "installer" / "jarvis-setup.nsi"

REQUIRED = [rel for rel, _kind in diagnostics._INSTALL_REQUIRED_ENTRIES]

#: 每项写不同内容，避免两文件哈希偶然相同掩盖点名能力。
_FILE_CONTENT = {
    "src/__init__.py": b"src package\n",
    "src/gateway/__init__.py": b"gateway package\n",
    "src/desktop/__init__.py": b"desktop package\n",
    "config/logging.yaml": b"version: 1\n",
    "Jarvis.bat": b"@echo off\r\n",
    "runtime/python.exe": bytes(range(256)) * 4,
    "runtime/pythonw.exe": bytes(range(255, -1, -1)) * 4,
    "scripts/jarvis_desktop.py": b"print('desktop')\n",
    "ui2-workbench/index.html": b"<html><body>ui2 workbench</body></html>\n",
    "START-HERE.txt": "从这里开始\n".encode(),
    "sidecar/src/server.ts": b"// sidecar entry\n",
    "go-engine/bin/jarvis-go-engine.exe": b"MZ" + bytes(1024),
    "runtime-node/node.exe": bytes(range(128)) * 8,
    "runtime-node/LICENSE": b"Node.js is licensed for use as follows:\n",
    "packaging/dual-engine-manifest.json": b'{"schema_version": 1}\n',
    "compliance/DUAL-ENGINE-SBOM.json": b'{"status": "bundled"}\n',
    "runtime-restic/restic.exe": b"MZ" + bytes(range(64)) * 8,
    "runtime-restic/LICENSE": b"BSD 2-Clause License\n",
    "packaging/restic-manifest.json": b'{"name": "restic"}\n',
    "runtime-agent-desktop/agent-desktop.exe": b"MZ" + bytes(range(32)) * 8,
    "runtime-agent-desktop/LICENSE": b"Apache License 2.0\n",
    "packaging/agent-desktop-manifest.json": b'{"name": "agent-desktop"}\n',
    "src/integrations/activepieces/runtime/node_modules/@activepieces/piece-http/package.json": b'{"name": "@activepieces/piece-http", "version": "0.13.8"}\n',
    "src/integrations/activepieces/runtime/runner.cjs": b"// piece runner\n",
    "packaging/activepieces-manifest.json": b'{"name": "@activepieces/piece-http"}\n',
    "assets/jarvis.ico": b"icon-0\n",
    "ui2-workbench/manifest.webmanifest": b"icon-1\n",
    "ui2-workbench/icons/icon-192.png": b"icon-2\n",
    "ui2-workbench/icons/icon-512.png": b"icon-3\n",
    "src/desktop/assets/xiaotie.ico": b"icon-4\n",
    "src/desktop/assets/tray/idle.ico": b"icon-5\n",
    "src/desktop/assets/tray/working.ico": b"icon-6\n",
    "src/desktop/assets/tray/waiting.ico": b"icon-7\n",
    "src/desktop/assets/tray/error.ico": b"icon-8\n",
    "src/desktop/assets/tray/stopped.ico": b"icon-9\n",
}


def _make_installed_root(
    tmp_path: Path,
    *,
    tamper: str | None = None,
    delete: str | None = None,
    manifest: str = "ok",
) -> Path:
    """造一个"安装版"假根：35 项必备文件 + 打包时生成的随包清单。

    manifest: "ok"（正常）/ "missing"（删清单）/ "corrupt"（截断坏 JSON）/
    "partial"（清单合法但少一项）。
    篡改 / 删除在清单生成之后做，与真实"装后被改"一致。
    """
    assert sorted(_FILE_CONTENT) == sorted(REQUIRED)
    root = tmp_path / "app"
    root.mkdir()
    for rel, content in _FILE_CONTENT.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    write_install_manifest(root, REQUIRED, "0.8.0")
    if manifest == "missing":
        (root / INSTALL_MANIFEST_NAME).unlink()
    elif manifest == "corrupt":
        (root / INSTALL_MANIFEST_NAME).write_text('{"schema": "jarvis.ins', encoding="utf-8")
    elif manifest == "partial":
        data = json.loads((root / INSTALL_MANIFEST_NAME).read_text(encoding="utf-8"))
        data["files"] = [entry for entry in data["files"] if entry["path"] != "START-HERE.txt"]
        (root / INSTALL_MANIFEST_NAME).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if tamper is not None:
        target = root / tamper
        data = bytearray(target.read_bytes())
        data[0] ^= 0x01  # 只改一字节
        target.write_bytes(bytes(data))
    if delete is not None:
        (root / delete).unlink()
    return root


def test_normal_install_hashes_all_pass(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path)
    result = verify_install_hashes(root, REQUIRED)
    assert result["manifest"]["status"] == "ok"
    assert result["complete"] is True
    assert result["missing"] == []
    assert result["mismatched"] == []
    assert result["errors"] == []
    # 25 = 基础10 + 双引擎6 + restic三项(B09) + agent-desktop三项
    # + activepieces三项(B15)
    assert len(result["entries"]) == 35
    assert all(entry["status"] == "ok" for entry in result["entries"])
    assert all(entry["sha_ok"] for entry in result["entries"])
    assert all(entry["size_ok"] for entry in result["entries"])


def test_tampered_file_fails_and_names_it(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path, tamper="config/logging.yaml")
    result = verify_install_hashes(root, REQUIRED)
    assert result["complete"] is False
    assert result["missing"] == []
    assert result["mismatched"] == ["config/logging.yaml"]
    entry = next(item for item in result["entries"] if item["path"] == "config/logging.yaml")
    assert entry["status"] == "mismatch"
    assert entry["sha_ok"] is False
    assert entry["expected_sha256"] != entry["actual_sha256"]
    assert entry["expected_sha256"] is not None
    assert len(entry["expected_sha256"]) == 64
    assert entry["actual_sha256"] is not None
    assert len(entry["actual_sha256"]) == 64
    # 其余 34 项不受牵连（35 必备 - 1 篡改）
    assert sum(1 for item in result["entries"] if item["status"] == "ok") == 34


def test_deleted_file_fails_missing_preserved(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path, delete="runtime/pythonw.exe")
    result = verify_install_hashes(root, REQUIRED)
    assert result["complete"] is False
    assert result["missing"] == ["runtime/pythonw.exe"]
    assert result["mismatched"] == []
    entry = next(item for item in result["entries"] if item["path"] == "runtime/pythonw.exe")
    assert entry["status"] == "missing"
    assert entry["exists"] is False


def test_corrupt_manifest_fails_explicitly(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path, manifest="corrupt")
    result = verify_install_hashes(root, REQUIRED)
    assert result["complete"] is False
    assert result["manifest"]["status"] == "corrupt"
    assert "无法解析" in (result["manifest"].get("error") or "")
    # 清单坏了就比不出：已存在的文件记 unverified，不算过，也不静默放行
    assert all(entry["status"] != "ok" for entry in result["entries"])
    assert all(entry["status"] == "unverified" for entry in result["entries"])


def test_missing_manifest_fails_explicitly(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path, manifest="missing")
    result = verify_install_hashes(root, REQUIRED)
    assert result["complete"] is False
    assert result["manifest"]["status"] == "missing"
    assert "缺失" in (result["manifest"].get("error") or "")


def test_manifest_must_cover_all_required(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path, manifest="partial")
    result = verify_install_hashes(root, REQUIRED)
    assert result["complete"] is False
    assert result["manifest"]["status"] == "corrupt"
    assert "START-HERE.txt" in (result["manifest"].get("error") or "")


def test_build_manifest_refuses_missing_file(tmp_path: Path) -> None:
    root = tmp_path / "app"
    root.mkdir()
    (root / "src").mkdir()
    (root / "src" / "__init__.py").write_bytes(b"x\n")
    with pytest.raises(InstallManifestError, match="打包缺必备文件"):
        build_install_manifest(root, REQUIRED, "0.8.0")


def test_collect_integrity_installed_mode(tmp_path: Path) -> None:
    root = _make_installed_root(tmp_path)
    integrity = _collect_integrity(root)
    assert integrity["mode"] == "installed"
    assert integrity["complete"] is True
    assert integrity["missing"] == []
    assert integrity["hash_check"]["complete"] is True

    # _make_installed_root 固定用 tmp_path/app，篡改根用子目录隔离
    sub = tmp_path / "tampered"
    sub.mkdir()
    root2 = _make_installed_root(sub, tamper="scripts/jarvis_desktop.py")
    integrity2 = _collect_integrity(root2)
    assert integrity2["complete"] is False
    assert integrity2["hash_check"]["mismatched"] == ["scripts/jarvis_desktop.py"]


def _bundle_logs_and_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    logs = tmp_path / "logs"
    logs.mkdir()
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setattr(diagnostics, "discover_service", lambda *args, **kwargs: None)
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_DB", str(tmp_path / "no-models.sqlite3"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data_dir))
    return logs, data_dir


def _bundle_payload(bundle: Path, name: str):
    with zipfile.ZipFile(bundle) as archive:
        return json.loads(archive.read(name).decode("utf-8"))


def _bundle_check(bundle: Path, check_id: str) -> dict:
    diagnosis = _bundle_payload(bundle, "diagnosis.json")
    return next(item for item in diagnosis["checks"] if item["id"] == check_id)


def test_bundle_flags_hash_mismatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """篡改版走完整诊断包：installation_incomplete 必须 detected 并点名文件。"""
    root = _make_installed_root(tmp_path, tamper="config/logging.yaml")
    logs, _data_dir = _bundle_logs_and_data(tmp_path, monkeypatch)
    bundle = create_bundle(
        tmp_path / "out", root=root, log_dir=logs, ports=[65530], probe_network=False
    )
    assert verify_bundle(bundle) == []

    installation = _bundle_payload(bundle, "installation.json")
    assert installation["integrity"]["complete"] is False
    assert installation["integrity"]["hash_check"]["mismatched"] == ["config/logging.yaml"]

    check = _bundle_check(bundle, "installation_incomplete")
    assert check["status"] == "detected"
    assert "config/logging.yaml" in check["conclusion"]
    assert check["evidence"][0]["field"] == "integrity.hash_check.mismatched"


def test_bundle_clear_when_hashes_pass(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _make_installed_root(tmp_path)
    logs, _data_dir = _bundle_logs_and_data(tmp_path, monkeypatch)
    bundle = create_bundle(
        tmp_path / "out", root=root, log_dir=logs, ports=[65530], probe_network=False
    )
    assert verify_bundle(bundle) == []

    installation = _bundle_payload(bundle, "installation.json")
    assert installation["integrity"]["complete"] is True
    assert installation["integrity"]["hash_check"]["complete"] is True

    check = _bundle_check(bundle, "installation_incomplete")
    assert check["status"] == "clear"
    assert "哈希" in check["conclusion"]


def test_ps1_hash_check_present() -> None:
    text = PS1.read_text(encoding="utf-8-sig")
    assert "function Test-RequiredFileHashes" in text, "PS1 缺 Test-RequiredFileHashes"
    assert "Get-FileHash" in text
    assert "-Algorithm SHA256" in text
    assert "install-manifest.json" in text
    assert "jarvis.install-manifest/1" in text
    assert "安装哈希清单缺失" in text, "PS1 清单缺失须显性 throw"
    assert "安装哈希清单损坏" in text, "PS1 清单损坏须显性 throw"
    assert "未覆盖必备文件" in text, "PS1 清单覆盖不全须显性 throw"
    assert "清单 $($_.Expected)" in text
    assert "实测 $($_.Actual)" in text
    # 第 4 节：先存在性、后哈希；哈希不符先重拷一次再验
    assert text.index("Test-RequiredFiles $InstallDir") < text.index(
        "Test-RequiredFileHashes $InstallDir"
    )
    assert "哈希不符" in text
    assert "正在从来源目录重拷一次" in text


def test_nsi_manifest_check_present() -> None:
    text = NSI.read_text(encoding="utf-8")
    begin = text.index("; REQUIRED-FILES-CHECK-BEGIN")
    end = text.index("; REQUIRED-FILES-CHECK-END", begin)
    assert "install-manifest.json" in text, "NSI 缺 install-manifest.json 检查"
    manifest_idx = text.index(
        '${FileExists} "$INSTDIR\\install-manifest.json"'
    )
    assert manifest_idx > end, "清单检查须在 35 项核对块之外（不破坏四处一致测试）"
    assert "Test-RequiredFileHashes" in text, "NSI 须注明哈希校验由 PS1 执行"
    assert "NSIS 无原生 SHA256" in text
