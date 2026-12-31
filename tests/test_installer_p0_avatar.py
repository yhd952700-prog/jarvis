"""P0 线8 头像吉祥物：创建即有家族头像，旧 Bot 补头像，永不字母占位。

根因回归：首创 chief 头像 jarvis-family-00 被 adapter 正则 01..14
滤成 null，前端 avatarIMG 回落名字首字母「J」。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from src.workbench.store import MASCOT_AVATAR_IDS, WorkbenchStore, default_avatar_id

ROOT = Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
CHIEF_CFG = {"identity": {"collaboration_role": "chief", "is_chief": True}}


def test_create_without_avatar_gets_family_default(tmp_path):
    store = WorkbenchStore(tmp_path / "wb.db")
    bot = store.create_bot("alice", {"name": "小衡", "job": "市场研究"})
    assert bot["avatar_id"] in MASCOT_AVATAR_IDS
    assert bot["avatar_id"] == default_avatar_id(bot["id"])
    assert store.list_bots(["alice"])[0]["avatar_id"] == bot["avatar_id"]


def test_chief_and_prebuilt_jarvis_get_body_avatar_00(tmp_path):
    store = WorkbenchStore(tmp_path / "wb.db")
    chief = store.create_bot("alice", {
        "name": "JARVIS", "avatar_id": "jarvis-family-00",
        "advanced_config": CHIEF_CFG})
    assert chief["avatar_id"] == "jarvis-family-00"
    chief2 = store.create_bot("alice", {
        "name": "总负责人", "advanced_config": CHIEF_CFG})
    assert chief2["avatar_id"] == "jarvis-family-00"
    # 同名不授本体（mascot-check 2026-12-26）：成员叫「贾维斯」
    # 仍是家族款；预建真标识是 id 前缀 jarvis-bot-*。
    namesake = store.create_bot("alice", {"name": "贾维斯"})
    assert namesake["avatar_id"] in MASCOT_AVATAR_IDS
    conn = sqlite3.connect(tmp_path / "wb.db")
    conn.execute(
        "UPDATE bots SET id='jarvis-bot-legacy', avatar_id='' WHERE id=?",
        (namesake["id"],))
    conn.commit(); conn.close()
    listed = {b["id"]: b for b in store.list_bots(["alice"])}
    assert listed["jarvis-bot-legacy"]["avatar_id"] == "jarvis-family-00"


def test_old_bot_without_avatar_backfilled_data_kept(tmp_path):
    db = tmp_path / "wb.db"
    store = WorkbenchStore(db)
    bot = store.create_bot("alice", {"name": "旧员工", "job": "会计"})
    conn = sqlite3.connect(db)
    conn.execute("UPDATE bots SET avatar_id = '' WHERE id = ?", (bot["id"],))
    conn.commit(); conn.close()
    listed = WorkbenchStore(db).list_bots(["alice"])
    assert listed[0]["avatar_id"] == default_avatar_id(bot["id"])
    assert listed[0]["name"] == "旧员工" and listed[0]["job"] == "会计"
    # 落库：直读 DB 已补，不靠前端临时回落
    raw = sqlite3.connect(db).execute(
        "SELECT avatar_id FROM bots WHERE id = ?", (bot["id"],)).fetchone()
    assert raw[0] == listed[0]["avatar_id"]


def test_clearing_avatar_falls_back_to_default(tmp_path):
    store = WorkbenchStore(tmp_path / "wb.db")
    bot = store.create_bot("alice", {"name": "阿澈",
                                     "avatar_id": "jarvis-family-05"})
    cleared = store.update_bot(["alice"], bot["id"], {"avatar_id": ""})
    assert cleared["avatar_id"] == default_avatar_id(bot["id"])
    unbound = store.set_bot_avatar_id(["alice"], bot["id"], "")
    assert unbound["avatar_id"] == default_avatar_id(bot["id"])


def test_frontend_never_letter_placeholder():
    adapter = _adapter_text()  # index 内嵌段（F-02）
    assert "jarvis-family-(0[0-9]|1[0-4])" in adapter  # 00 本体不被滤掉
    assert "defaultAvatarId(bot)" in adapter
    index = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    # ci-i: render entry is avatarAsset; fallback is recommended
    # family avatar or the egg body, never a letter placeholder.
    seg = index.split("function avatarAsset")[1][:400]
    assert 'class="avph"' not in seg and "charAt(0)" not in seg
    assert "EGG" in seg
    assert "recommendAvatar(e&&e.role,e&&e.desc)" in index
    # 清理版入口：chief 本体 00 映射蛋形本体图、无头像渲染时回落
    # 推荐家族头像——渲染层永不字母占位，不依赖迁移先跑。
    assert "id==='jarvis-family-00'" in index
    assert "AV_BY_ID[recommendAvatar(e&&e.role,e&&e.desc)]" in index
    assert "try{migrateAvatars()}" in index  # 顶层 init try 包裹（preview P0）


def test_packaging_requires_all_rig_assets():
    stage = (ROOT / "packaging/stage_payload.py").read_text(encoding="utf-8")
    ps1 = (ROOT / "packaging/build_windows_installer.ps1").read_text(
        encoding="utf-8")
    yml = (ROOT / ".github/workflows/windows-installer.yml").read_text(
        encoding="utf-8")
    for i in range(15):
        assert f"rig/assets/rig-{i:02d}/base.png" in stage
        assert f"rig\\assets\\rig-{i:02d}\\base.png" in ps1
        assert f"rig\\assets\\rig-{i:02d}\\base.png" in yml
