"""ScanCode 源码级许可证门守卫（2026-12-25 开源队列复核 A 片）。

合成报告真咬合：AGPL/SSPL/BUSL 硬挡、GPL 只报、宽松放行、豁免须带
理由、工具未装/版本不符/报告结构不对一律 exit 2 不假装干净。
真实 ScanCode 二进制不在 CI 必装面（外部钉版工具，仿 gitleaks），
本测试只用合成 JSON + 假二进制走全判定链。
"""

from __future__ import annotations

import importlib.util
import json
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "scancode_gate.py"


def _load():
    spec = importlib.util.spec_from_file_location("scancode_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = _load()


def _report(tmp_path: Path, files: list[dict]) -> Path:
    path = tmp_path / "scan.json"
    path.write_text(json.dumps({"files": files, "errors": []}), encoding="utf-8")
    return path


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], check=False, capture_output=True, text=True
    )


def test_classify_levels():
    assert gate.classify_expression("agpl-3.0-only") == "block"
    assert gate.classify_expression("sspl-1.0") == "block"
    assert gate.classify_expression("busl-1.1") == "block"
    assert gate.classify_expression("cc-by-nc-4.0") == "block"
    assert gate.classify_expression("gpl-3.0-only") == "warn"
    assert gate.classify_expression("lgpl-2.1-or-later") == "warn"
    assert gate.classify_expression("apache-2.0") == "ok"
    assert gate.classify_expression("mit") == "ok"
    # OR 宽松支不自动放行：选支须走豁免清单写理由
    assert gate.classify_expression("apache-2.0 OR gpl-2.0-only") == "warn"


def test_agpl_blocks_and_report_only(tmp_path):
    report = _report(
        tmp_path,
        [
            {"path": "a.py", "type": "file",
             "detected_license_expression": "agpl-3.0-only"},
            {"path": "b.py", "type": "file",
             "detected_license_expression": "mit"},
        ],
    )
    proc = _run("--from-json", str(report))
    assert proc.returncode == 1
    assert "BLOCK a.py" in proc.stdout
    proc = _run("--from-json", str(report), "--report-only")
    assert proc.returncode == 0
    assert "BLOCK a.py" in proc.stdout


def test_gpl_warns_not_blocks(tmp_path):
    report = _report(
        tmp_path,
        [{"path": "c.c", "type": "file",
          "license_detections": [{"license_expression": "gpl-2.0-only"}]}],
    )
    proc = _run("--from-json", str(report))
    assert proc.returncode == 0
    assert "WARN c.c" in proc.stdout


def test_allowlist_requires_reason_and_exempts(tmp_path):
    report = _report(
        tmp_path,
        [{"path": "vendored/x.py", "type": "file",
          "detected_license_expression": "agpl-3.0-only"}],
    )
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"path": "vendored/x.py",
                                "license": "agpl-3.0-only"}]),
                   encoding="utf-8")
    assert _run("--from-json", str(report), "--allowlist", str(bad)).returncode == 2
    good = tmp_path / "good.json"
    good.write_text(
        json.dumps([{"path": "vendored/x.py", "license": "agpl-3.0-only",
                     "reason": "test fixture only, never shipped"}]),
        encoding="utf-8",
    )
    proc = _run("--from-json", str(report), "--allowlist", str(good))
    assert proc.returncode == 0
    assert "EXEMPT vendored/x.py" in proc.stdout


def test_malformed_report_is_error_not_clean(tmp_path):
    path = tmp_path / "scan.json"
    path.write_text(json.dumps({"nope": []}), encoding="utf-8")
    assert _run("--from-json", str(path)).returncode == 2


def test_missing_tool_is_error_not_clean(tmp_path):
    proc = _run("--scancode", str(tmp_path / "no-such-scancode"), str(tmp_path))
    assert proc.returncode == 2


def test_version_mismatch_is_error(tmp_path):
    fake = tmp_path / "scancode"
    fake.write_text("#!/bin/sh\necho 'ScanCode version 0.0.1'\n", encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    proc = _run("--scancode", str(fake), str(tmp_path))
    assert proc.returncode == 2
    assert "pinned" in proc.stderr


def _git_repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "tracked.py").write_text("# mit\n", encoding="utf-8")
    (tmp_path / "untracked.py").write_text("# agpl\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.py"], check=True
    )
    return tmp_path


def test_tracked_targets_excludes_untracked(tmp_path):
    repo = _git_repo(tmp_path)
    assert gate.tracked_targets(repo) == ["tracked.py"]


def test_tracked_targets_non_git_is_error(tmp_path):
    try:
        gate.tracked_targets(tmp_path)
    except gate.GateError:
        pass
    else:
        raise AssertionError("non-git dir must not degrade to a clean scan")


def test_all_tracked_cli_scans_only_tracked(tmp_path):
    repo = _git_repo(tmp_path)
    fake = tmp_path / "scancode"
    fake.write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = \"--version\" ]; then echo 'ScanCode version "
        + gate.SCANCODE_PIN + "'; exit 0; fi\n"
        "out=''; prev=''\n"
        "for a in \"$@\"; do if [ \"$prev\" = \"--json-pp\" ]; then out=\"$a\"; fi; "
        "prev=\"$a\"; done\n"
        "printf '%s' \"$@\" > \"$SCANCODE_ARGV_LOG\"\n"
        "printf '{\"files\": [{\"path\": \"tracked.py\", \"type\": \"file\", \"detected_license_expression\": \"mit\"}], \"errors\": []}' > \"$out\"\n",
        encoding="utf-8",
    )
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "argv.log"
    import os

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--all-tracked", "--report-only",
         "--repo-root", str(repo), "--scancode", str(fake)],
        check=False, capture_output=True, text=True,
        env={**os.environ, "SCANCODE_ARGV_LOG": str(log)},
    )
    assert proc.returncode == 0, proc.stderr
    argv = log.read_text(encoding="utf-8")
    assert "tracked.py" in argv
    assert "untracked.py" not in argv
    assert "--processes" in argv


def test_scan_errors_collected_from_headers_and_files(tmp_path):
    # 真报告形态（33.0.0 pilot）：错误在 headers[].errors 与逐文件
    # scan_errors，顶层无 errors——只读顶层会误报零错误。
    path = tmp_path / "scan.json"
    path.write_text(json.dumps({
        "headers": [{"errors": ["Path: compliance/DUAL-ENGINE-SBOM.json"]}],
        "files": [{
            "path": "compliance/DUAL-ENGINE-SBOM.json", "type": "file",
            "scan_errors": ["ERROR: timeout after 30 seconds"],
        }],
    }), encoding="utf-8")
    proc = _run("--from-json", str(path), "--report-only", "--json")
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert len(data["scan_errors"]) == 2
    assert any("DUAL-ENGINE-SBOM" in e for e in data["scan_errors"])


def test_pin_registered_in_oss_registry():
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: scancode-toolkit" in registry
    assert f"version: {gate.SCANCODE_PIN}" in registry


def test_allowlist_marker_matches_giant_expression(tmp_path):
    # 聚合文本检出是巨型表达式：豁免按 path 精确 + license 标记子串，
    # 别的路径同标记不豁免。
    report = _report(tmp_path, [
        {"path": "packaging/third_party_notices.py", "type": "file",
         "detected_license_expression":
             "lgpl-2.1 AND agpl-3.0-plus AND mongodb-sspl-1.0"},
        {"path": "src/evil.py", "type": "file",
         "detected_license_expression": "agpl-3.0-plus"},
    ])
    allow = tmp_path / "allow.json"
    allow.write_text(json.dumps([{
        "path": "packaging/third_party_notices.py",
        "license": "agpl-3.0-plus", "reason": "blacklist strings as data",
    }]), encoding="utf-8")
    proc = _run("--from-json", str(report), "--allowlist", str(allow))
    assert proc.returncode == 1  # src/evil.py still blocks
    assert "EXEMPT packaging/third_party_notices.py" in proc.stdout
    assert "BLOCK src/evil.py" in proc.stdout


def test_repo_allowlist_three_pilot_files():
    allow = gate.load_allowlist(ROOT / "compliance" / "scancode-allowlist.json")
    assert {a["path"] for a in allow} == {
        "packaging/third_party_notices.py",
        "packaging/third-party-notices.template.txt",
        "packaging/dual_engine_payload.py",
    }
    for item in allow:
        assert (ROOT / item["path"]).is_file()
        assert len(item["reason"]) > 20


def test_ci_workflow_shards_cover_repo_and_stay_nonblocking():
    wf = (ROOT / ".github" / "workflows" / "scancode.yml").read_text(
        encoding="utf-8")
    # 非阻断基线口径：continue-on-error + report-only，缺一即硬度漂移
    assert "continue-on-error: true" in wf
    assert "--report-only" in wf
    assert "persist-credentials: false" in wf
    assert "--require-hashes -r packaging/ci-scancode-requirements.txt" in wf
    assert "compliance/scancode-allowlist.json" in wf
    # 生成物 ignore 与 per-file timeout 在位
    assert "compliance/DUAL-ENGINE-SBOM.json" in wf
    assert "--timeout 60" in wf
    # 分片覆盖：matrix targets 里的顶层项 + root-files 动态面，
    # 必须盖住 git tracked 全部顶层目录（新顶层目录漏扫即红）
    import re
    targets = set()
    for line in wf.splitlines():
        m = re.search(r'targets: "([^"]+)"', line)
        if m and m.group(1) != "__ROOT_FILES__":
            targets.update(m.group(1).split())
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files"], check=True,
        capture_output=True, text=True).stdout.splitlines()
    top_dirs = {p.split("/")[0] for p in tracked if "/" in p}
    # git 对非 ASCII 路径加引号转义，顶层名带引号的是文件不是目录
    top_dirs = {d for d in top_dirs if not d.startswith('"')}
    # Screenshot evidence dirs are excluded from the public snapshot
    # sync, so they are not shard targets (PNG evidence, no licence
    # surface); every other tracked top-level dir must be covered.
    sync_excluded = {"w2-frontend-shots", "w3-frontend-shots",
                     "w4-frontend-shots", "shots-fe-cmd-20261219",
                     "shots-fe-cmd-merge-20261219"}
    # click-audit-bNNN dirs are the same screenshot-evidence class
    # (PNG only, excluded from the public snapshot sync).
    sync_excluded |= {d for d in top_dirs
                      if d.startswith("click-audit-")}
    assert not (targets & sync_excluded)
    missing = top_dirs - targets - sync_excluded
    assert not missing, f"scancode shards miss top-level dirs: {missing}"
    for t in targets:
        assert (ROOT / t).exists(), f"shard target gone: {t}"


def test_ci_scancode_requirements_hashed_and_pinned():
    req = (ROOT / "packaging" / "ci-scancode-requirements.txt").read_text(
        encoding="utf-8")
    assert f"scancode-toolkit=={gate.SCANCODE_PIN}" in req
    pkgs = [ln for ln in req.splitlines()
            if ln and not ln[0].isspace() and not ln.startswith("#")]
    assert len(pkgs) > 50
    for ln in pkgs:
        assert "==" in ln, ln
    assert req.count("--hash=sha256:") >= len(pkgs)
