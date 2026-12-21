"""补丁续清分片C：B29 终端单一权威 / B30 legacy Space 自动回填 /
console 十查推进（构建脱离 console-src、selfmod 改指、根 SW 注销策略）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="ignore")


# ---------------------------------------------------------------- B29
def test_b29_single_terminal_authority_no_pty():
    """终端后端唯一权威 = src/computer/terminal（Hermes 移植）；
    无真 PTY 实现（交互 shell 会绕逐命令审批，pywinpty 触发登记
    待真机），xterm 只是呈现层，不得出现第二终端面/假 pty。"""
    import subprocess
    out = subprocess.run(
        ["git", "grep", "-l", "-E",
         r"import pty|ptyprocess|winpty|conpty|openpty|forkpty",
         "HEAD", "--", "src"],
        cwd=ROOT, capture_output=True, text=True).stdout
    # 仅登记性注释可提及，生产代码零 PTY 导入/调用。
    for line in out.splitlines():
        path = line.split(":", 1)[-1]
        if not path.endswith(".py"):
            continue  # SBOM/NOTICE 登记面，非生产代码
        text = _read(path)
        for raw in text.splitlines():
            if any(k in raw for k in
                   ("ptyprocess", "winpty", "conpty", "openpty")):
                assert raw.strip().startswith(("#", '"', "'")) or \
                    "不做" in raw or "not ported" in raw or \
                    "耦合" in raw, (path, raw)
    svc = _read("src/computer/terminal/service.py")
    assert svc.count("class BotTerminalService") == 1
    island = _read("frontend/src/workbench/terminal-island.tsx")
    assert "no fake pty" in island
    assert "setInterval" not in island  # 无轮询假终端面


# ---------------------------------------------------------------- B30
def test_b30_gateway_adapter_auto_migrates_legacy_spaces(tmp_path,
                                                         monkeypatch):
    """legacy 协作空间首次经网关 adapter 即自动回填权威 Space：
    此前 migrate_legacy_spaces 无生产调用方，legacy 恒只读 409。"""
    from src.company_space import CompanySpaceStore
    from src.spaces.store import SpaceStore
    import src.gateway.spaces as gw

    legacy_path = str(tmp_path / "spaces.db")
    legacy = SpaceStore(legacy_path)
    old = legacy.create_space("boss", "老协作空间", intro="旧介绍")
    legacy.add_member(old["space_id"], "alice", "admin")
    legacy.add_task(old["space_id"], "老任务", "boss")

    auth = CompanySpaceStore(tmp_path / "company_space.db")
    monkeypatch.setattr(gw, "get_company_space_store", lambda: auth)
    monkeypatch.setattr(gw, "get_space_store", lambda: legacy)
    import src.spaces.store as store_mod
    monkeypatch.setattr(store_mod, "_space_store", legacy)
    monkeypatch.setattr(store_mod, "_default_db_path",
                        lambda: legacy_path)
    gw._reset_legacy_migration_state_for_tests()

    ad = gw._adapter()
    view = ad.get_space(old["space_id"], ["boss"])
    assert view is not None
    assert view["legacy"] is False and view["source"] == "company_space"
    assert view["intro"] == "旧介绍" and len(view["tasks"]) == 1
    # 回填后可写（不再恒 409），且只回填一次（幂等）。
    task = ad.add_task(old["space_id"], "新任务", "boss")
    assert task["title"] == "新任务"
    ad2 = gw._adapter()
    assert len(ad2.list_spaces(["boss"])) == 1
    auth.close()


# ------------------------------------------------------------- console
def test_console_build_surface_free_of_console_src():
    """十查·构建：Dockerfile/CI 不再构建 console-src（ui2 为唯一
    前端权威，frontend-gates 已 build:islands+typecheck；旧 dist
    只作回滚随包，删树批移除 COPY）。"""
    dockerfile = _read("Dockerfile")
    assert "console-src" not in dockerfile
    assert "COPY --chown=app:app ui2-workbench/ ./ui2-workbench/" \
        in dockerfile
    for rel in (".github/workflows/ci.yml",
                ".github/workflows/first-run-e2e.yml"):
        text = _read(rel)
        assert "console-src" not in text, rel
        assert "console-next" not in text, rel
        assert "JARVIS_CONSOLE_DIST" not in text, rel


def test_console_selfmod_repointed_to_frontend():
    """十查·插件/事件：selfmod 一期改指 frontend 文案面，二档
    tsx 展示层关闭（fe32 实测推荐），命令/G6 改 frontend 构建。"""
    from src.gateway.selfmod import (
        DEFAULT_TEST_COMMAND, is_phase1_allowed, is_phase2_allowed)
    assert is_phase1_allowed(
        "frontend/src/workbench/locales/en.json")
    assert not is_phase1_allowed("console-src/src/a.css")
    assert not is_phase1_allowed("frontend/src/workbench/x.tsx")
    assert not is_phase2_allowed(
        "console-src/src/components/Foo.tsx")
    assert not is_phase2_allowed("frontend/src/workbench/x.tsx")
    assert DEFAULT_TEST_COMMAND == \
        "npm --prefix frontend run build:islands"
    for rel in ("src/gateway/selfmod.py", "src/selfmod/gates.py",
                "src/selfmod/commands.py"):
        assert "console-src" not in _read(rel), rel


def test_console_root_sw_unregisters_when_legacy_absent(tmp_path):
    """十查·Worker：旧包缺失（删树批状态）时根 /sw.js 供自注销
    脚本清旧缓存，ui2 SW（/ui2/ scope）不受影响；旧包在位时
    行为不变（回滚面完整）。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.gateway.console_static import mount_console

    ui2 = tmp_path / "ui2-workbench"
    ui2.mkdir()
    (ui2 / "index.html").write_text("<html>ui2</html>",
                                    encoding="utf-8")
    app = FastAPI()
    mount_console(app, dist=tmp_path / "missing-console",
                  ui2_dir=ui2)
    with TestClient(app) as client:
        resp = client.get("/sw.js")
    assert resp.status_code == 200
    assert "unregister" in resp.text
    assert "jarvis-shell-" in resp.text
    assert resp.headers.get("cache-control", "").startswith(
        "no-cache")
