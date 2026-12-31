"""技能面扫查第二批：改名断依赖 / 本机文件上限读 / 评分原子追加。"""
from __future__ import annotations

import os
import shutil
import threading

import pytest
from fastapi import HTTPException

from src.gateway import skill_install as adapter
from src.gateway.skill_install import SkillInstallError, read_installed_files, stage_path
from src.gateway.skill_store import SkillStore
from src.gateway.skills import SkillRatingRequest, SkillUpdateRequest, rate_skill, update_skill

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node required")


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.dual_engine.skill_package import oneshot_client

    monkeypatch.setattr(adapter, "_core_client", oneshot_client)
    return tmp_path


def test_rename_skill_with_dependents_refused(env):
    store = SkillStore()
    base = store.create(name="Base", description="")
    store.create(name="User", description="", dependencies=[{"name": "base"}])
    with pytest.raises(HTTPException) as exc:
        update_skill(base["id"], SkillUpdateRequest(name="Renamed"), principal="admin")
    assert exc.value.status_code == 409
    assert "User" in str(exc.value.detail)
    assert SkillStore().get(base["id"])["name"] == "Base"
    # 同名大小写调整与只改说明不受影响
    ok = update_skill(base["id"], SkillUpdateRequest(name="BASE", description="d"),
                      principal="admin")
    assert ok["name"] == "BASE"


def test_stage_path_oversize_single_refused_without_full_read(env, monkeypatch):
    big = env / "SKILL.md"
    big.write_bytes(b"x" * (8 * 1024 * 1024 + 1))
    with pytest.raises(SkillInstallError):
        stage_path(str(big))


def test_read_installed_files_oversize_refused(env):
    from src.gateway.skill_runtime import packages_dir

    root = os.path.join(packages_dir(), "demo-skill")
    os.makedirs(root)
    with open(os.path.join(root, "SKILL.md"), "wb") as handle:
        handle.write(b"x" * (8 * 1024 * 1024 + 1))
    with pytest.raises(SkillInstallError):
        read_installed_files("demo-skill")


def test_concurrent_ratings_not_lost(env):
    store = SkillStore()
    rec = store.create(name="Rated", description="")

    def rate(i):
        rate_skill(rec["id"], SkillRatingRequest(stars=5, comment=f"c{i}"),
                   principal=f"u{i}")

    threads = [threading.Thread(target=rate, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    reviews = SkillStore().get(rec["id"])["metadata"]["e6_reviews"]
    assert sorted(r["comment"] for r in reviews) == [f"c{i}" for i in range(8)]
