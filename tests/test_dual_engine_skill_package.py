"""双引擎第十批分片A：OpenMausBot 技能包安装计划纯核真移植 TS。

钉住：条目路径规范化/后缀白名单/Windows 保留名/条目与字节上限/
重复冲突/单文件与上传分类判定只在 TS 核心
（sidecar/src/skill-package-plan.ts，OpenMausBot Apache-2.0
@a6a2b8b electron/skill-folder-plan.mjs，目录级根 LICENSE +
LICENSING.md enterprise/ 之外 Apache-2.0）；Python skill_install
判定删旧只留适配（zip/目录读取 + 解压 + 流式计数执行 TS 计划
上限）；IPC skill.package 信封与 params Space 不一致拒、payload
跨 Space 认领拒、未绑走 global_legacy 桶；核心不可用 fail-closed
抛 SkillPackageCoreError 503、无回落、绝不伪造计划放行。
"""
from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path

import pytest

from src.dual_engine.skill_package import (
    SkillPackageRefusalError,
    oneshot_client,
)
from src.gateway import skill_install as adapter
from src.gateway.skill_install import (
    SkillInstallError,
    SkillPackageCoreError,
    export_zip,
    package_limits,
    stage_directory,
    stage_path,
    stage_upload,
)

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

ROOT = Path(__file__).resolve().parents[1]
SKILL_MD = "---\nname: demo\ndescription: Demo skill.\n---\nDo it.\n"


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(adapter, "_core_client", oneshot_client)
    return tmp_path


def _zip(entries) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in entries:
            archive.writestr(name, data)
    return buffer.getvalue()


def test_zip_stage_good_package():
    data = _zip([
        ("my-skill/SKILL.md", SKILL_MD),
        ("my-skill/scripts/run.py", "print('hi')\n"),
    ])
    with stage_upload("my-skill.zip", data) as staged:
        assert staged.main_file == "SKILL.md"
        assert staged.hint == "my-skill"
        assert staged.files == ["SKILL.md", "scripts/run.py"]
        assert "name: demo" in staged.read_text()


@pytest.mark.parametrize("entries", [
    [("../evil.md", "x"), ("SKILL.md", SKILL_MD)],
    [("/abs.md", "x"), ("SKILL.md", SKILL_MD)],
    [("C:/evil.md", "x"), ("SKILL.md", SKILL_MD)],
    [("evil.exe", "x"), ("SKILL.md", SKILL_MD)],
    [("data.bin", "x"), ("SKILL.md", SKILL_MD)],
    [("con.md", "x"), ("SKILL.md", SKILL_MD)],
    [("SKILL.md", SKILL_MD), ("skill.md", SKILL_MD)],
    [("a<b.md", "x"), ("SKILL.md", SKILL_MD)],
])
def test_zip_unsafe_entries_refuse_whole(entries):
    with pytest.raises(SkillInstallError):
        stage_upload("pack.zip", _zip(entries))


def test_single_file_and_classification():
    with stage_upload("demo/SKILL.md", SKILL_MD.encode()) as staged:
        assert staged.main_file == "SKILL.md"
        assert staged.hint == "demo"
        assert staged.format == "agent-skill"
    with pytest.raises(SkillInstallError):
        stage_upload("pack.tar", b"x")
    with pytest.raises(SkillInstallError):
        stage_upload("pack.zip", b"not a zip")


def test_directory_stage_and_export(tmp_path):
    source = tmp_path / "src-skill"
    (source / "scripts").mkdir(parents=True)
    (source / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    (source / "scripts" / "run.py").write_text("print(1)\n", encoding="utf-8")
    (source / ".hidden").write_text("skip", encoding="utf-8")
    with stage_directory(str(source)) as staged:
        assert staged.files == ["SKILL.md", "scripts/run.py"]
        staged.commit("demo-skill")
    blob, name = export_zip("demo-skill")
    assert name == "demo-skill.zip"
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        assert sorted(archive.namelist()) == [
            "demo-skill/SKILL.md", "demo-skill/scripts/run.py"]


def test_stage_path_single_and_bad_type(tmp_path):
    single = tmp_path / "SKILL.md"
    single.write_text(SKILL_MD, encoding="utf-8")
    with stage_path(str(single)) as staged:
        assert staged.main_file == "SKILL.md"
    bad = tmp_path / "pack.tar"
    bad.write_bytes(b"x")
    with pytest.raises(SkillInstallError):
        stage_path(str(bad))


def test_limits_from_ts_core():
    limits = package_limits()
    assert limits == {
        "max_entries": 2000,
        "max_file_bytes": 8 * 1024 * 1024,
        "max_total_bytes": 32 * 1024 * 1024,
    }
    ts = (ROOT / "sidecar/src/skill-package-plan.ts").read_text(
        encoding="utf-8")
    assert "export const MAX_ENTRIES = 2000;" in ts
    assert "export const MAX_FILE_BYTES = 8 * 1024 * 1024;" in ts
    assert "export const MAX_TOTAL_BYTES = 32 * 1024 * 1024;" in ts


def test_cross_space_claim_refused():
    client = oneshot_client()
    with pytest.raises(SkillPackageRefusalError) as excinfo:
        client.call("package_limits", "sp1", {"space_id": "sp2"})
    assert excinfo.value.reason == "space_mismatch"
    outcome = client.call("package_limits", "global_legacy", {})
    assert outcome["limits"]["max_entries"] == 2000


def test_core_unavailable_fails_closed_no_fabricated_plan(monkeypatch):
    def _down():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(adapter, "_core_client", _down)
    for call in (
        lambda: package_limits(),
        lambda: stage_upload("SKILL.md", SKILL_MD.encode()),
        lambda: stage_upload("pack.zip", _zip([("SKILL.md", SKILL_MD)])),
    ):
        with pytest.raises(SkillPackageCoreError) as excinfo:
            call()
        assert excinfo.value.status == 503
        assert excinfo.value.code == "skill_package_unavailable"


def test_python_judgement_deleted():
    text = (ROOT / "src/gateway/skill_install.py").read_text(
        encoding="utf-8")
    for marker in ("_ALLOWED_SUFFIX", "_BLOCKED_SUFFIX",
                   "_WINDOWS_RESERVED", "_normalize_relpath",
                   "_check_suffix", "MAX_ENTRIES =",
                   "MAX_FILE_BYTES =", "MAX_TOTAL_BYTES ="):
        assert marker not in text, marker
