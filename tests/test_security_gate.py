"""合并门安全扫描（scripts/security_gate.py）回归。

口径（与脚本 docstring 同一真相）：
- 密钥命中（src/common/leak_scan 单出口）硬挡；
- Bandit HIGH 硬挡，MEDIUM/LOW 只报；
- pip-audit 有修复版的已知漏洞硬挡，无修复版只报；
- --report-only 只报不挡；工具跑不成 exit 2（没扫成 != 干净）；
- 豁免逐项登记带理由，报告明示 EXEMPT，不静默吞。

本文件只用标准库 + leak_scan（纯标准库），最小环境可跑。假密钥一律
运行时拼接，源码里不留可被密钥扫描命中的字面量。
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE_PATH = REPO_ROOT / "scripts" / "security_gate.py"


def _load_gate():
    spec = importlib.util.spec_from_file_location("security_gate", GATE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["security_gate"] = module
    spec.loader.exec_module(module)
    return module


gate = _load_gate()

FAKE_KEY = "sk-" + "A1b2C3d4" * 4


# --------------------------------------------------------------------------- #
# 密钥面：leak_scan 单出口，定位 file:line，不回显明文
# --------------------------------------------------------------------------- #


def test_secret_hit_blocks_and_locates_without_echoing_value(tmp_path):
    (tmp_path / "config.py").write_text(
        'NAME = "demo"\nAPI = "' + FAKE_KEY + '"\n', encoding="utf-8"
    )
    findings = gate.scan_secrets(tmp_path, ["config.py"])
    assert len(findings) == 1
    finding = findings[0]
    assert finding.surface == "secrets"
    assert finding.tier == "BLOCK"
    assert finding.location == "config.py:2"
    assert FAKE_KEY not in finding.detail
    assert FAKE_KEY not in finding.location


def test_clean_and_benign_values_do_not_block(tmp_path):
    (tmp_path / "ok.py").write_text(
        'status = "configured"\nkey = "unset"\nname = "jarvis"\n',
        encoding="utf-8",
    )
    assert gate.scan_secrets(tmp_path, ["ok.py"]) == []


def test_secret_scan_skips_binary_and_missing_files(tmp_path):
    (tmp_path / "blob.bin").write_bytes(b"\x00\x01" + FAKE_KEY.encode())
    assert gate.scan_secrets(tmp_path, ["blob.bin", "missing.py"]) == []


# --------------------------------------------------------------------------- #
# Bandit 面：HIGH 硬挡，MEDIUM/LOW 只报
# --------------------------------------------------------------------------- #


def _bandit_payload():
    return {
        "results": [
            {
                "test_id": "B602",
                "test_name": "subprocess_popen_with_shell_equals_true",
                "issue_severity": "HIGH",
                "issue_confidence": "HIGH",
                "filename": "src/demo.py",
                "line_number": 12,
                "issue_text": "subprocess call with shell=True",
            },
            {
                "test_id": "B311",
                "test_name": "blacklist",
                "issue_severity": "LOW",
                "issue_confidence": "HIGH",
                "filename": "src/demo.py",
                "line_number": 20,
                "issue_text": "Standard pseudo-random generators are not suitable",
            },
        ]
    }


def test_bandit_high_blocks_low_warns():
    findings = gate.parse_bandit(_bandit_payload())
    by_id = {f.detail.split()[0]: f for f in findings}
    assert by_id["B602"].tier == "BLOCK"
    assert by_id["B602"].location == "src/demo.py:12"
    assert by_id["B311"].tier == "WARN"


# --------------------------------------------------------------------------- #
# pip-audit 面：有修复版硬挡，无修复版只报
# --------------------------------------------------------------------------- #


def _pip_audit_payload():
    return {
        "dependencies": [
            {
                "name": "demo-vuln",
                "version": "1.0.0",
                "vulns": [
                    {
                        "id": "PYSEC-2099-1",
                        "fix_versions": ["1.0.1"],
                        "aliases": ["CVE-2099-0001"],
                        "description": "demo",
                    }
                ],
            },
            {
                "name": "demo-nofix",
                "version": "2.0.0",
                "vulns": [
                    {
                        "id": "PYSEC-2099-2",
                        "fix_versions": [],
                        "aliases": [],
                        "description": "demo",
                    }
                ],
            },
            {"name": "demo-clean", "version": "3.0.0", "vulns": []},
        ]
    }


def test_pip_audit_fixable_blocks_unfixable_warns():
    findings = gate.parse_pip_audit(_pip_audit_payload())
    assert len(findings) == 2
    by_pkg = {f.location: f for f in findings}
    assert by_pkg["demo-vuln==1.0.0"].tier == "BLOCK"
    assert "PYSEC-2099-1" in by_pkg["demo-vuln==1.0.0"].detail
    assert "1.0.1" in by_pkg["demo-vuln==1.0.0"].detail
    assert by_pkg["demo-nofix==2.0.0"].tier == "WARN"


# --------------------------------------------------------------------------- #
# 豁免：逐项登记带理由，明示 EXEMPT 不静默吞；无理由豁免无效
# --------------------------------------------------------------------------- #


def test_exemption_marks_finding_exempt_with_reason(tmp_path):
    (tmp_path / "fixture.py").write_text('K = "' + FAKE_KEY + '"\n', encoding="utf-8")
    findings = gate.scan_secrets(tmp_path, ["fixture.py"])
    exemptions = [
        {
            "surface": "secrets",
            "path": "fixture.py",
            "reason": "测试夹具假密钥，非真凭据",
        }
    ]
    out = gate.apply_exemptions(findings, exemptions)
    assert out[0].tier == "EXEMPT"
    assert "测试夹具" in (out[0].exempt_reason or "")


def test_exemption_without_reason_is_rejected():
    with pytest.raises(ValueError):
        gate.validate_exemptions([{"surface": "secrets", "path": "x.py"}])


def test_repo_exemptions_file_entries_all_have_reasons():
    path = REPO_ROOT / "scripts" / "security-gate-exemptions.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    gate.validate_exemptions(data["exemptions"])


# --------------------------------------------------------------------------- #
# 单一入口 main：分档退出码
# --------------------------------------------------------------------------- #


def _clean_runner(cmd):
    if "zizmor" in " ".join(cmd):
        return 0, json.dumps([]), ""
    if "bandit" in " ".join(cmd):
        return 0, json.dumps({"results": []}), ""
    return 0, json.dumps({"dependencies": []}), ""


def _vuln_runner(cmd):
    if "zizmor" in " ".join(cmd):
        return 0, json.dumps([]), ""
    if "bandit" in " ".join(cmd):
        return 1, json.dumps(_bandit_payload()), ""
    return 1, json.dumps(_pip_audit_payload()), ""


def _make_repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "ok.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("demo-clean==3.0.0\n", encoding="utf-8")
    return tmp_path


def test_main_clean_repo_exits_zero(tmp_path, capsys):
    root = _make_repo(tmp_path)
    rc = gate.main(["--root", str(root), "--paths", "src/ok.py"], runner=_clean_runner)
    assert rc == 0
    assert "BLOCK=0" in capsys.readouterr().out


def test_main_blocking_findings_exit_one(tmp_path, capsys):
    root = _make_repo(tmp_path)
    (root / "src" / "bad.py").write_text('K = "' + FAKE_KEY + '"\n', encoding="utf-8")
    rc = gate.main(["--root", str(root), "--paths", "src/bad.py"], runner=_vuln_runner)
    out = capsys.readouterr().out
    assert rc == 1
    assert "BLOCK=" in out and "src/bad.py:1" in out
    assert FAKE_KEY not in out


def test_main_report_only_never_blocks(tmp_path):
    root = _make_repo(tmp_path)
    (root / "src" / "bad.py").write_text('K = "' + FAKE_KEY + '"\n', encoding="utf-8")
    rc = gate.main(
        ["--root", str(root), "--paths", "src/bad.py", "--report-only"],
        runner=_vuln_runner,
    )
    assert rc == 0


def test_main_tool_failure_is_exit_two_not_clean(tmp_path):
    root = _make_repo(tmp_path)

    def broken(cmd):
        return 2, "", "tool exploded"

    rc = gate.main(["--root", str(root), "--paths", "src/ok.py"], runner=broken)
    assert rc == 2


def test_main_json_report_is_machine_readable(tmp_path, capsys):
    root = _make_repo(tmp_path)
    rc = gate.main(
        ["--root", str(root), "--paths", "src/ok.py", "--json"], runner=_vuln_runner
    )
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert payload["counts"]["BLOCK"] >= 2
    assert payload["counts"]["WARN"] >= 2


# --------------------------------------------------------------------------- #
# 声明面一致性：dev extra 钉版 = 门禁脚本钉版 = CI 钉版；不进运行期依赖
# --------------------------------------------------------------------------- #


def test_dev_extra_pins_match_gate_and_stay_out_of_runtime():
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert gate.BANDIT_PIN in text
    assert gate.PIP_AUDIT_PIN in text
    runtime = text.split("[project.optional-dependencies]")[0]
    assert "bandit" not in runtime.split("dependencies = [", 1)[1]
    assert "pip-audit" not in runtime.split("dependencies = [", 1)[1]
    assert "dev = [" in text


def test_tools_registered_in_oss_registry_and_notice():
    registry = (REPO_ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    notice = (REPO_ROOT / "NOTICE.md").read_text(encoding="utf-8")
    for name in ("bandit", "pip-audit"):
        assert f"- name: {name}" in registry
        assert name in notice



def test_kv_expression_warns_but_literal_blocks(tmp_path):
    (tmp_path / "expr.py").write_text(
        "def f(api_key):\n    return call(api_key=api_key)\n", encoding="utf-8"
    )
    (tmp_path / "lit.py").write_text(
        'api_key = "' + "abcd1234" * 2 + '"\n', encoding="utf-8"
    )
    expr = gate.scan_secrets(tmp_path, ["expr.py"])
    lit = gate.scan_secrets(tmp_path, ["lit.py"])
    assert expr and all(f.tier == "WARN" for f in expr)
    assert lit and all(f.tier == "BLOCK" for f in lit)


def test_diff_added_lines_only_new_secret_blocks():
    diff = (
        "diff --git a/src/x.py b/src/x.py\n"
        "--- a/src/x.py\n"
        "+++ b/src/x.py\n"
        "@@ -1,0 +2,2 @@\n"
        "+VALUE = 1\n"
        '+K = "' + FAKE_KEY + '"\n'
    )
    added = gate.parse_diff_added_lines(diff)
    assert added[0] == ("src/x.py", 2, "VALUE = 1")
    findings = gate.scan_secret_lines(added)
    assert len(findings) == 1
    assert findings[0].tier == "BLOCK"
    assert findings[0].location == "src/x.py:3"


def test_all_scope_exemption_does_not_apply_in_diff_mode(tmp_path):
    (tmp_path / "fixture.py").write_text('K = "' + FAKE_KEY + '"\n', encoding="utf-8")
    exemptions = [
        {
            "surface": "secrets",
            "path": "tests/**",
            "scope": "all",
            "reason": "存量测试夹具假密钥基线登记",
        }
    ]
    findings = gate.scan_secrets(tmp_path, ["fixture.py"])
    # 路径不匹配时不豁免；scope=all 在 diff 模式即使匹配也不豁免。
    out = gate.apply_exemptions(
        [gate.Finding("secrets", "BLOCK", "tests/x.py:1", "sk 明文")],
        exemptions,
        mode="diff",
    )
    assert out[0].tier == "BLOCK"
    out = gate.apply_exemptions(
        [gate.Finding("secrets", "BLOCK", "tests/x.py:1", "sk 明文")],
        exemptions,
        mode="all",
    )
    assert out[0].tier == "EXEMPT"
    assert findings[0].tier == "BLOCK"


# --- CI 硬门面回归（integration 既有，语义合并保留）---
def test_pins_and_config_present():
    assert gate.BANDIT_PIN == "bandit==1.9.4"
    assert gate.PIP_AUDIT_PIN == "pip-audit==2.10.1"
    assert (REPO_ROOT / ".gitleaks.toml").exists()
    baseline = json.loads((REPO_ROOT / ".gitleaks-baseline.json").read_text())
    assert baseline and all(
        entry["Secret"] == "REDACTED" for entry in baseline)
    assert gate.PIP_AUDIT_IGNORE == ["CVE-2026-137940"]
    ci = (REPO_ROOT / ".github/workflows/ci.yml").read_text()
    assert "security_gate.py --hard" in ci
    assert "--baseline-path .gitleaks-baseline.json" in ci
    assert "--disable-pip" in ci
    assert "gitleaks" in ci.lower()


# 无修复版存量登记（2026-12-31 更新）：orjson 3.13.0 四条 PYSEC
# （4403/4404/4405/4406，含 CRITICAL CVE-2026-120506）已随 orjson
# 依赖移除整批删除登记——pip-audit 面（ci.yml / ci-cd.yml /
# PIP_AUDIT_IGNORE）只剩 pillow CVE-2026-137940（MODERATE）一条；
# .trivyignore 零条目（pillow 低于 HIGH 阈值不进 Trivy 面）。
# 登记面必须同批增删：pillow>=13.1.0 升级时本测试与登记同改。
_TRIVY_IGNORE_IDS = set()


def test_ignore_registrations_consistent_across_surfaces():
    for workflow in ("ci.yml", "ci-cd.yml"):
        text = (REPO_ROOT / ".github/workflows" / workflow).read_text()
        ids = re.findall(r"--ignore-vuln\s+(\S+)", text)
        assert sorted(ids) == sorted(gate.PIP_AUDIT_IGNORE), workflow
    entries = {}
    for line in (REPO_ROOT / ".trivyignore").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        entries[parts[0]] = parts[1:]
    assert set(entries) == _TRIVY_IGNORE_IDS
    for vuln_id, rest in entries.items():
        assert any(re.fullmatch(r"exp:\d{4}-\d{2}-\d{2}", p) for p in rest), \
            vuln_id


def test_unreachable_claims_behind_ignores_hold():
    # 登记理由的不可达面：pillow CVE 靠「从不调 ImageMath」；
    # orjson 已移除，src/scripts 出现 orjson 调用即回归。本测试先红，
    # 登记理由必须重估，不许静默失效。
    offenders = []
    for base in ("src", "scripts"):
        for path in sorted((REPO_ROOT / base).rglob("*.py")):
            if path.name == "security_gate.py":
                continue  # 登记注释本身提及 ImageMath
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "ImageMath" in text or "import orjson" in text or "orjson." in text:
                offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == []


def test_missing_tool_is_honest_not_pass(monkeypatch):
    monkeypatch.setattr(gate.shutil, "which", lambda _: None)
    for result in (gate.scan_bandit(REPO_ROOT), gate.scan_pip_audit(REPO_ROOT),
                   gate.scan_gitleaks(REPO_ROOT)):
        assert result["status"] == "missing"
        assert result["findings"] is None


def test_fake_secret_plant_detected_or_tool_missing():
    result = gate.self_test_fake_secret(REPO_ROOT)
    assert result["self_test"] == "fake-secret"
    if result["status"] == "ok":
        assert result["findings"] >= 1
        # Locations only -- never the secret value.
        assert "AKIA" not in json.dumps(result)
    else:
        assert result["status"] == "missing"


def test_gitleaks_trivy_official_pins_consistent():
    # Face: security scanning uses upstream gitleaks/trivy whole
    # official usage, one pin across every surface (no stale second
    # version hiding in a workflow).
    assert gate.GITLEAKS_PIN == "8.30.1"
    sha = "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
    trivy = ("aquasec/trivy:0.77.0@sha256:"
             "6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36")
    for rel in (".github/workflows/ci.yml", ".github/workflows/ci-cd.yml",
                ".github/workflows/tools-verify.yml"):
        text = (REPO_ROOT / rel).read_text()
        assert "8.24.3" not in text and "trivy:0.42.0" not in text, rel
    for rel in (".github/workflows/ci.yml", ".github/workflows/ci-cd.yml"):
        text = (REPO_ROOT / rel).read_text()
        assert trivy in text, rel
        assert sha in text, rel
    assert sha in (REPO_ROOT / ".github/workflows/tools-verify.yml").read_text()
    pre = (REPO_ROOT / ".pre-commit-config.yaml").read_text()
    assert "https://github.com/gitleaks/gitleaks" in pre
    assert "rev: v8.30.1" in pre


def test_gitleaks_trivy_pins_no_drift_anywhere():
    # QG P1:配套 surfaces must move with the pin -- count occurrences
    # and check NOTICE/registry/cluster51, not just substring presence.
    trivy = ("aquasec/trivy:0.77.0@sha256:"
             "6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36")
    ci = (REPO_ROOT / ".github/workflows/ci.yml").read_text()
    cicd = (REPO_ROOT / ".github/workflows/ci-cd.yml").read_text()
    assert ci.count(trivy) == 2 and cicd.count(trivy) == 1
    for rel in ("NOTICE.md", "oss-registry.yaml",
                "tests/test_ci_workflow_cluster51_guard.py"):
        text = (REPO_ROOT / rel).read_text()
        assert "8.24.3" not in text and "trivy:0.42.0" not in text, rel
    assert "Gitleaks 8.30.1" in (REPO_ROOT / "NOTICE.md").read_text()
    assert "Trivy 0.77.0" in (REPO_ROOT / "NOTICE.md").read_text()
    reg = (REPO_ROOT / "oss-registry.yaml").read_text()
    assert "- name: gitleaks\n    version: 8.30.1" in reg
    assert "- name: trivy\n    version: 0.77.0" in reg


def test_trivy_high_cves_fixed_by_override_not_ignored():
    # 2027-01-01 CI Security Scan 红：stanza CVE-2026-54499 /
    # transformers CVE-2026-145808 均有修复版，真修不登记。
    # 上游 argostranslate/garak 约束挡住自然升级，override 精确
    # 钉最小修复版；锁版必须与 override 一致，CVE 不许进
    # .trivyignore / PIP_AUDIT_IGNORE。
    import tomllib
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    overrides = pyproject["tool"]["uv"]["override-dependencies"]
    assert "stanza==1.12.2" in overrides
    assert "transformers==5.25.0" in overrides
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text())
    versions = {p["name"]: p["version"] for p in lock["package"]}
    assert versions["stanza"] == "1.12.2"
    assert versions["transformers"] == "5.25.0"
    assert "orjson" not in versions  # stanza>=1.15 传递 Critical 件
    trivyignore = (REPO_ROOT / ".trivyignore").read_text()
    assert "CVE-2026-54499" not in trivyignore
    assert "CVE-2026-145808" not in trivyignore
    assert "CVE-2026-54499" not in gate.PIP_AUDIT_IGNORE
    assert "CVE-2026-145808" not in gate.PIP_AUDIT_IGNORE
