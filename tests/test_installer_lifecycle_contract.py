"""安装生命周期测试契约（P0 线4，Linux 可验部分）。

Windows 真机生命周期在 scripts/acceptance/install_lifecycle_e2e.ps1
（L01~L13），由 windows-installer.yml 真编译后实装运行。本文件在 Linux 上
锁住三方口径不漂移：

* installer/jarvis.iss 的快捷方式目标 / 升级残留清理 / 卸载顺序 / 数据保留，
  必须与生命周期脚本的断言一致（改一边忘另一边即红）；
* windows-installer.yml 必须在编译后实装跑生命周期并传 ExpectedCommit，
  报告 artifact 无条件上传（失败也要有证据）；
* 脚本自身的护栏（拒绝真实 D:\\Jarvis / D:\\JarvisData、显式 /BACKUPS=、
  13 阶段齐全、FAIL 退出 1）；
* 可在 Linux 真跑的逻辑：DB 迁移未知 revision 阻断且字节不变（L10 同代码）、
  入口 HTML Cache-Control no-store（L06 口径）、about 在无 .git 安装树里
  commit 为 None（L05 为何必须靠构建 stamp 的实证）。
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LIFECYCLE = ROOT / "scripts" / "acceptance" / "install_lifecycle_e2e.ps1"
ISS = ROOT / "installer" / "jarvis.iss"
WORKFLOW = ROOT / ".github" / "workflows" / "windows-installer.yml"

EXPECTED_STAGES = [
    "L01-fresh-install",
    "L02-shortcut-target",
    "L03-seed-user-data",
    "L04-shortcut-launch",
    "L05-version-commit",
    "L06-stale-html-cache",
    "L07-upgrade-retains-data",
    "L08-port-occupied",
    "L09-stale-service-residue",
    "L10-db-migration-rollback",
    "L11-uninstall-residue",
    "L12-reinstall-retains-data",
    "L13-final-uninstall",
]


@pytest.fixture(scope="module")
def lifecycle() -> str:
    return LIFECYCLE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def iss() -> str:
    return ISS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_lifecycle_script_has_all_stages(lifecycle: str) -> None:
    for stage in EXPECTED_STAGES:
        assert stage in lifecycle, f"生命周期缺阶段 {stage}"
    # FAIL 必须非零退出，报告必须落 JSON。
    assert "if ($failCount -gt 0) { exit 1 }" in lifecycle
    assert "ConvertTo-Json" in lifecycle


def test_lifecycle_guards_real_user_dirs(lifecycle: str) -> None:
    # 不清用户数据：真实目录默认拒绝，只有显式开关才放行。
    assert "'D:\\Jarvis'" in lifecycle
    assert "'D:\\JarvisData'" in lifecycle
    assert "AllowRealDirs" in lifecycle
    # 数据在 C 盘而机器有 D 盘时，不传 /BACKUPS= 会被 PrepareToInstall 拒绝。
    assert '"/BACKUPS=$BackupDir"' in lifecycle
    assert '"/DATA=$DataDir"' in lifecycle
    assert '"/DIR=$InstallDir"' in lifecycle
    # 独立开始菜单组，不碰真实 Jarvis 组。
    assert "JarvisLifecycle" in lifecycle


def test_shortcut_target_matches_iss(lifecycle: str, iss: str) -> None:
    # iss [Icons] 桌面+开始菜单同式：pythonw + jarvis_desktop.py app。
    icon_lines = [line for line in iss.splitlines()
                  if "jarvis_desktop.py" in line and "pythonw.exe" in line]
    assert len(icon_lines) >= 2, "iss 快捷方式应至少桌面+开始菜单两处"
    for line in icon_lines:
        assert "{app}\\runtime\\pythonw.exe" in line
        assert 'app"' in line or " app" in line
    # 生命周期 L02/L04 按同一目标断言并实启。
    assert "runtime\\pythonw.exe" in lifecycle
    assert "jarvis_desktop" in lifecycle
    assert "Start-ViaShortcut" in lifecycle


def test_upgrade_residue_cleanup_matches_iss(lifecycle: str, iss: str) -> None:
    # L07 埋的旧残留必须正是 iss [InstallDelete] 清理的对象。
    assert 'Type: filesandordirs; Name: "{app}\\console\\assets"' in iss
    assert 'Type: files; Name: "{app}\\config\\production.yaml"' in iss
    assert "index-LIFECYCLEOLDHASH.js" in lifecycle
    assert "config\\production.yaml" in lifecycle
    # 数据目录卸载永不删除（L11 数据保留断言的依据）。
    assert 'Name: "{code:GetDataDir}"; Flags: uninsneveruninstall' in iss


def test_uninstall_order_matches_iss(iss: str) -> None:
    # [UninstallRun] 顺序：停进程 → 关自启 → 清 pycache（L11 残留核的前提）。
    stop = iss.index("src.desktop stop")
    autostart = iss.index("src.desktop autostart disable")
    pycache = iss.index("purge_pycache.py")
    assert stop < autostart < pycache


def test_workflow_runs_lifecycle_after_build(workflow: str) -> None:
    assert "install_lifecycle_e2e.ps1" in workflow
    # 编译步在前、生命周期实装在后。
    assert workflow.index("build_windows_installer.ps1") < workflow.index(
        "install_lifecycle_e2e.ps1")
    # 装后 Commit 硬验：CI 必须把 github.sha 传进去。
    assert "ExpectedCommit" in workflow
    assert "github.sha" in workflow
    # 失败也要上传生命周期报告取证。
    assert "lifecycle-report.json" in workflow
    assert "if: always()" in workflow


def test_iss_no_line_start_pascal_char_literal(iss: str) -> None:
    # ISPP 把行首 # 当预处理指令：Pascal 字符字面量 #13#10 出现在
    # 行首（哪怕缩进）即 "Unknown preprocessor directive" 编译中止
    # （run 50861465775 实证，integration 复发 5 处）。必须与上一行
    # 的字符串拼接同行（'...' + #13#10#13#10 +）。
    offenders = [
        f"line {number}: {line.strip()}"
        for number, line in enumerate(iss.splitlines(), start=1)
        if re.match(r"^\s*#\d", line)
    ]
    assert offenders == []


def test_iss_code_comments_have_no_braces_or_section_tags(iss: str) -> None:
    # [Code] 段注释里的花括号常量（{group}/{app}/{src} 等）会提前
    # 结束 Pascal { } 注释、余文成代码；行首 [InstallDelete] 之类
    # 注释行被 Inno 解析器当 section tag（run 50862946432 实证
    # "Invalid section tag"）。注释内常量一律写圆括号 (group)。
    lines = iss.splitlines()
    code_start = next(
        i for i, line in enumerate(lines) if line.strip() == "[Code]")
    offenders: list[str] = []
    in_comment = False
    for number in range(code_start + 1, len(lines)):
        line = lines[number]
        if re.match(r"^\s*\[[A-Za-z]+\]", line):
            offenders.append(f"line {number + 1}: {line.strip()}")
        in_string = False
        index = 0
        while index < len(line):
            char = line[index]
            if in_comment:
                if char == "{":
                    offenders.append(f"line {number + 1}: {line.strip()}")
                elif char == "}":
                    in_comment = False
            elif in_string:
                if char == "'":
                    if index + 1 < len(line) and line[index + 1] == "'":
                        index += 1
                    else:
                        in_string = False
            elif char == "'":
                in_string = True
            elif char == "{":
                in_comment = True
            elif char == "/" and line[index + 1:index + 2] == "/":
                break
            index += 1
    assert offenders == []


def test_iss_load_string_from_file_uses_ansistring(iss: str) -> None:
    # LoadStringFromFile 的 var 参数是 AnsiString：传 String 变量
    # 即 Inno 编译 Type mismatch（run 50867918936 line 1886 实证，
    # Manifest 同类在后）。读入后 UTF8Decode 转 String 再用。
    ansi_vars = set(re.findall(r"^\s*(\w+):\s*AnsiString;", iss, re.M))
    targets = re.findall(
        r"LoadStringFromFile\((?:[^()]|\([^()]*\))*?,\s*(\w+)\)", iss)
    assert targets, "LoadStringFromFile 调用点消失，契约失效"
    assert all(target in ansi_vars for target in targets), targets


def test_workflow_fetches_pinned_restic_before_build(workflow: str) -> None:
    # restic 归档不入库、stage_payload copy_restic require=True
    # 缺失即中止出包：workflow 必须在构建前自动下载+sha256 校验
    # 暂存（fetch_restic.py 按 restic-manifest.json 钉版 fail-closed）。
    assert "fetch_restic.py" in workflow
    assert workflow.index("fetch_restic.py") < workflow.index(
        "Build installer (payload")


def test_db_migration_unknown_revision_blocked_hash_identical(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    """L10 同逻辑在 Linux 真跑：未知 revision 阻断且字节不变。"""
    from src.upgrade.startup_migration import (
        StartupMigrationBlocked,
        ensure_data_migrated,
    )

    sandbox = tmp_path / "migration-sandbox"
    sandbox.mkdir()
    con = sqlite3.connect(str(sandbox / "jarvis_ai_os.db"))
    con.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
    con.execute("INSERT INTO alembic_version VALUES ('999_unknown')")
    con.execute("CREATE TABLE sentinel (id TEXT)")
    con.execute("INSERT INTO sentinel VALUES ('keep-me')")
    con.commit()
    con.close()
    (sandbox / "settings.json").write_text('{"k": "v"}', encoding="utf-8")

    def digest() -> str:
        h = hashlib.sha256()
        for p in sorted(sandbox.rglob("*")):
            if p.is_file():
                h.update(str(p.relative_to(sandbox)).encode())
                h.update(p.read_bytes())
        return h.hexdigest()

    before = digest()
    with pytest.raises(StartupMigrationBlocked):
        ensure_data_migrated(sandbox)
    assert digest() == before


def test_entry_html_cache_control_no_store() -> None:
    """L06 口径：入口 HTML 必须 no-store，旧壳不得被缓存复用。"""
    pytest.importorskip("fastapi")
    from src.gateway.console_static import cache_control_for

    for path in ("/", "/index.html"):
        assert cache_control_for(path) == "no-store", path


def test_about_commit_none_without_git_tree(tmp_path: Path) -> None:
    """L05 实证：安装树无 .git 时 about commit 恒 None，
    故装后验 Commit 必须靠构建 stamp（build-info/install-manifest），
    生命周期脚本在 -ExpectedCommit 给出且三处皆空时 FAIL 是正确行为。"""
    from src.desktop.about import collect_about

    about = collect_about(tmp_path)
    assert about["commit"] is None


def test_version_single_source() -> None:
    version_py = (ROOT / "src" / "version.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', version_py, re.MULTILINE)
    assert match, "src/version.py 必须有 APP_VERSION 唯一真源"
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{match.group(1)}"' in pyproject


def test_lifecycle_script_has_utf8_bom() -> None:
    """CI 用 Windows PowerShell 5.1 跑脚本：无 BOM 时中文字符串字面量
    （快捷方式名、端口占用正则）按 ANSI 解码必坏。与既有
    install_smoke_e2e.ps1 / build_windows_installer.ps1 同口径带 BOM。"""
    assert LIFECYCLE.read_bytes().startswith(b"\xef\xbb\xbf")


def test_startup_timeout_exceeds_desktop_shell_health_timeout(
    lifecycle: str, workflow: str
) -> None:
    """Run 50841878226 L07/L09/L12：生命周期 240s < 桌面壳健康等待
    DEFAULT_TIMEOUT 300s，壳还在等网关就绪就被判死。生命周期超时
    （脚本默认 + CI 传参 + 脚本内下限）必须大于桌面壳超时并留余量，
    覆盖快捷方式拉起/托盘初始化/health 轮询的额外开销。"""
    from src.desktop.service import DEFAULT_TIMEOUT

    margin = 60
    default = re.search(r"\[int\]\$StartupTimeoutSec = (\d+)", lifecycle)
    assert default, "生命周期脚本必须声明 StartupTimeoutSec 默认值"
    assert int(default.group(1)) >= DEFAULT_TIMEOUT + margin, (
        f"脚本默认 StartupTimeoutSec={default.group(1)}s 必须 >= "
        f"桌面壳 DEFAULT_TIMEOUT {DEFAULT_TIMEOUT:.0f}s + {margin}s 余量"
    )
    passed = re.findall(r'"-StartupTimeoutSec",\s*"(\d+)"', workflow)
    assert passed, "windows-installer.yml 必须显式传 StartupTimeoutSec"
    for value in passed:
        assert int(value) >= DEFAULT_TIMEOUT + margin, (
            f"CI 传 StartupTimeoutSec={value}s 必须 >= "
            f"桌面壳 DEFAULT_TIMEOUT {DEFAULT_TIMEOUT:.0f}s + {margin}s 余量"
        )
    # 脚本内下限：调用方传小了也自动抬到安全值，不靠调用方自觉。
    floor = re.search(r"if \(\$StartupTimeoutSec -lt (\d+)\)", lifecycle)
    assert floor, "生命周期脚本必须对 StartupTimeoutSec 设下限抬升"
    assert int(floor.group(1)) >= DEFAULT_TIMEOUT + margin


def test_l08_port_occupied_window_aligned_with_startup_timeout(
    lifecycle: str,
) -> None:
    """L08 端口占用窗口曾只有 90s：桌面壳换端口后等 health 最长
    DEFAULT_TIMEOUT 300s，90s 内看不到 instance.json/冲突标记不等于
    挂死。L08 观察窗必须与 StartupTimeoutSec 对齐。"""
    start = lifecycle.index("# L08")
    end = lifecycle.index("# L09")
    section = lifecycle[start:end]
    assert "AddSeconds($StartupTimeoutSec)" in section
    assert "AddSeconds(90)" not in section
    assert "90s 内" not in section


def test_wait_health_fast_fails_when_gateway_dies_mid_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """桌面壳等 health 期间网关进程已死必须快速失败，
    不能等满 DEFAULT_TIMEOUT（300s）才报。"""
    import time

    from src.desktop import service as service_mod
    from src.desktop.service import GatewayService

    monkeypatch.setattr(
        service_mod, "http_json", lambda *a, **k: {"ok": False, "body": None}
    )
    polls = iter([None, None, 1])

    class _DyingProc:
        returncode = 1

        def poll(self) -> int | None:
            return next(polls, 1)

    svc = GatewayService(port=18099, root=tmp_path)
    svc._proc = _DyingProc()  # type: ignore[assignment]
    started = time.monotonic()
    assert svc._wait_health(30.0) is False
    assert time.monotonic() - started < 5, "网关已死应快速失败，不得等满超时"
    assert svc.last_failure and svc.last_failure["exit_code"] == 1


def test_wait_health_fast_fails_without_gateway_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """进程句柄已不存在（并发 stop 清掉）时同样快速失败，
    不能对着空端口轮询等满超时。"""
    import time

    from src.desktop import service as service_mod
    from src.desktop.service import GatewayService

    monkeypatch.setattr(
        service_mod, "http_json", lambda *a, **k: {"ok": False, "body": None}
    )
    svc = GatewayService(port=18099, root=tmp_path)
    svc._proc = None
    started = time.monotonic()
    assert svc._wait_health(10.0) is False
    assert time.monotonic() - started < 5, "无网关进程应快速失败，不得等满超时"
