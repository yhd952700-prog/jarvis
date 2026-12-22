"""First-Run 判定口径钉子（2026-12-22，run 50935407504）。

该 run 全部真实 E2E 检查 PASS，仅被吊销 / 额度耗尽 Key 两项 SKIP：
真实被吊销 Key 与耗尽额度结构性无法在 CI 取得，归类逻辑由
tests/test_gateway_models_api.py 单测覆盖。旧口径把这两项计入
E2E 未验证 -> exit 3 NOT VERIFIED -> workflow 永久红。

新口径：这两项属单测覆盖面，单列 [UNIT-COVERED] 如实说明未用真实
Key 验证、不宣称 E2E 实测；全部 E2E 检查 PASS 时 exit 0。
真 FAIL 仍 exit 1；真属 E2E 面却无法取证的 skip 仍 exit 3。
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _unit_covered_pair(mod):
    checks = mod.Checks()
    checks.unit_covered_item(
        "被吊销的 Key",
        "结构性无法在 CI 取得真实被吊销的 Key，未用真实 Key 验证；"
        "归类逻辑由 tests/test_gateway_models_api.py 单测覆盖",
    )
    checks.unit_covered_item(
        "额度耗尽的 Key",
        "结构性无法在 CI 耗尽真实账户额度，未用真实 Key 验证；"
        "归类逻辑由 tests/test_gateway_models_api.py 单测覆盖",
    )
    return checks


def test_all_e2e_pass_with_unit_covered_items_exits_zero(capsys):
    mod = _load("first_run_verdict_pass", "scripts/verify_first_run_e2e.py")
    checks = _unit_covered_pair(mod)
    checks.ok("真实对话（首次安装）", "ok")
    assert mod._report(checks) == 0
    out = capsys.readouterr().out
    assert "结果：PASS" in out
    assert "NOT VERIFIED" not in out
    # 如实列明单测覆盖，不宣称这两项 E2E 实测通过。
    assert "被吊销的 Key" in out and "额度耗尽的 Key" in out
    assert "单测覆盖" in out and "未在本脚本用真实 Key" in out
    assert checks.skips == []


def test_genuine_e2e_skip_still_exits_three(capsys):
    mod = _load("first_run_verdict_skip", "scripts/verify_first_run_e2e.py")
    checks = _unit_covered_pair(mod)
    checks.skip("控制台可打开", "缺 console/dist，无法取得证据")
    assert mod._report(checks) == 3
    out = capsys.readouterr().out
    assert "NOT VERIFIED" in out and "控制台可打开" in out


def test_genuine_failure_still_exits_one(capsys):
    mod = _load("first_run_verdict_fail", "scripts/verify_first_run_e2e.py")
    checks = _unit_covered_pair(mod)
    checks.fail("真实对话（首次安装）", "HTTP 500")
    assert mod._report(checks) == 1
    assert "结果：FAIL" in capsys.readouterr().out


def test_failure_plus_skip_still_exits_one():
    mod = _load("first_run_verdict_fail_skip", "scripts/verify_first_run_e2e.py")
    checks = mod.Checks()
    checks.fail("真实测试连接", "HTTP 500")
    checks.skip("控制台可打开", "缺 console/dist")
    assert mod._report(checks) == 1


def test_no_checks_at_all_exits_zero(capsys):
    mod = _load("first_run_verdict_empty", "scripts/verify_first_run_e2e.py")
    assert mod._report(mod.Checks()) == 0
    assert "结果：PASS" in capsys.readouterr().out


def test_revoked_and_quota_items_are_unit_covered_not_skips():
    s = _read("scripts/verify_first_run_e2e.py")
    assert 'checks.unit_covered_item(\n            "被吊销的 Key"' in s
    assert 'checks.unit_covered_item(\n            "额度耗尽的 Key"' in s
    assert 'checks.skip(\n            "被吊销的 Key"' not in s
    assert 'checks.skip(\n            "额度耗尽的 Key"' not in s


def test_unit_coverage_claim_points_at_real_cases():
    # 单测覆盖的宣称必须有实物：归类用例被删/改名时本钉子先红，
    # 不许脚本继续宣称单测覆盖而覆盖已不存在。
    s = _read("tests/test_gateway_models_api.py")
    assert '"401 this api key has been revoked"), "key_revoked"' in s
    assert '"403 account deactivated"), "key_revoked"' in s
    assert '"402 Payment Required: Insufficient Balance"), "quota_exhausted"' in s


def test_workflow_still_propagates_exit_code_and_reds_on_three():
    s = _read(".github/workflows/first-run-e2e.yml")
    assert 'exit "$code"' in s
    assert '[ "$code" -eq 3 ]' in s
    assert "::error::NOT VERIFIED (exit 3)" in s
    assert "[UNIT-COVERED]" in s
