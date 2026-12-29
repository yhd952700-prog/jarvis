"""门禁编排：全量后端测试 + 前端 typecheck/build:islands + 导入检查。

判定沿用三态：``0=PASS``、``1=有差异/FAIL``、``3=NOT VERIFIED``（工具缺失/超时）。
任一 ``fail`` 立即停止（后续门禁不再跑），保证「不过就回退」的口径简单。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .models import SelfUpgradeGateResult


@dataclass
class GateSpec:
    name: str
    argv: list[str]
    cwd: Path
    timeout: float

    def __post_init__(self) -> None:
        from src.common.gate_value import gate_path, gate_text, gate_timeout

        name = gate_text(self.name, 200)
        if not name:
            raise ValueError("gate name must be text")
        self.name = name
        if (not isinstance(self.argv, (list, tuple)) or not self.argv
                or any(not isinstance(a, str) or not a for a in self.argv)):
            raise ValueError("gate argv must be a non-empty list of text")
        self.argv = list(self.argv)
        self.cwd = gate_path(self.cwd)
        self.timeout = gate_timeout(self.timeout)


def resolve_python() -> str:
    for candidate in (
        os.environ.get("JARVIS_RELEASE_PYTHON", ""),
        r"D:\cache\venvs\jarvis-release-20261108\Scripts\python.exe",
        str(Path(sys.executable)),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return sys.executable


def resolve_npm() -> str | None:
    return shutil.which("npm.cmd") or shutil.which("npm")


def build_gate_specs(repo: Path, include_frontend: bool = True) -> list[GateSpec]:
    from src.common.gate_value import gate_flag, gate_path

    repo = gate_path(repo)
    include_frontend = gate_flag(include_frontend)
    python = resolve_python()
    specs = [
        GateSpec("后端全量 pytest", [python, "-m", "pytest", "tests/", "-q"], repo, 4 * 3600),
        GateSpec(
            "自升级模块 pytest",
            [python, "-m", "pytest", "src/selfupgrade/tests", "-q"],
            repo,
            15 * 60,
        ),
        GateSpec("编译检查", [python, "-m", "compileall", "-q", "src"], repo, 10 * 60),
    ]
    import_test = repo / "tests" / "test_import_integrity.py"
    if import_test.is_file():
        specs.insert(2, GateSpec("导入完整性", [python, "-m", "pytest", str(import_test), "-q"], repo, 10 * 60))

    if include_frontend:
        npm = resolve_npm()
        # 现行前端源码真相：frontend/ islands 组件/构建层（ui2 作者源
        # ui2-clean/ 无 package 构建链；console 退役步5 自升门改指，
        # 旧 console-src 不再是自升级前端门）。
        frontend = repo / "frontend"
        if not (frontend / "package.json").is_file():
            # 源码树缺失是候选提交的真实缺陷，明确 FAIL 挡住升级；
            # 绝不静默跳过前端门禁，也绝不误报成「找不到 npm」。
            specs.append(GateSpec("前端类型检查", ["<missing frontend>"], frontend, 1))
        elif not npm:
            specs.append(GateSpec("前端类型检查", ["<missing npm>"], frontend, 1))
        else:
            specs.append(GateSpec("前端类型检查", [npm, "run", "typecheck"], frontend, 30 * 60))
            specs.append(GateSpec("前端构建", [npm, "run", "build:islands"], frontend, 30 * 60))
    return specs


def _tail(text: str, lines: int = 12) -> str:
    from src.common.gate_value import clean_tail

    return clean_tail(text, lines)


GOLDEN_GATE_NAME = "黄金任务回归"


def check_golden_regression_gate(status_provider=None) -> SelfUpgradeGateResult:
    """黄金回归门（Hughes 2026-12-19）：判定唯一走 golden_gate 适配层。

    基线已设且 blocked/无最近通过 -> fail（升级阻断）；
    无基线 -> skip 如实登记未验，绝不编 pass，也不阻断既有升级；
    最近通过 -> pass。状态不可读 fail-closed -> fail。
    """
    # 延迟导入：selfupgrade 在候选树/独立上下文运行，适配层缺失时
    # 如实 skip 登记（未验），不假装通过、也不误杀升级。
    try:
        from ..evaluation.golden_gate import check_golden_gate
    except ImportError:
        return SelfUpgradeGateResult(
            GOLDEN_GATE_NAME,
            ["golden-regression"],
            None,
            "skip",
            0.0,
            "黄金回归适配层不可用：未验 skip 登记",
        )
    from src.common.gate_value import gate_flag, gate_identity_or_none, gate_text

    try:
        decision = check_golden_gate("selfupgrade",
                                     status_provider=status_provider)
    except Exception:  # noqa: BLE001 - judgement crash: fail closed
        return SelfUpgradeGateResult(
            GOLDEN_GATE_NAME, ["golden-regression"], 1, "fail", 0.0,
            "黄金回归判定异常，fail-closed 阻断自升级")
    state = gate_identity_or_none(getattr(decision, "state", None)) or ""
    allowed = gate_flag(getattr(decision, "allowed", None))
    reason = gate_text(getattr(decision, "reason", None)) or "无原因登记"
    if state == "no_baseline" and allowed:
        return SelfUpgradeGateResult(
            GOLDEN_GATE_NAME, ["golden-regression"], None, "skip", 0.0, f"warning/skip：{reason}"
        )
    if allowed:
        return SelfUpgradeGateResult(
            GOLDEN_GATE_NAME, ["golden-regression"], 0, "pass", 0.0, reason
        )
    return SelfUpgradeGateResult(
        GOLDEN_GATE_NAME, ["golden-regression"], 1, "fail", 0.0, f"黄金任务回归阻断自升级：{reason}"
    )


def run_gates(
    repo: Path,
    *,
    include_frontend: bool = True,
    only: list[str] | None = None,
    golden_status_provider=None,
) -> list[SelfUpgradeGateResult]:
    from src.common.gate_value import clean_only, gate_flag, gate_path

    only = clean_only(only)
    include_frontend = gate_flag(include_frontend)
    repo = gate_path(repo)
    results: list[SelfUpgradeGateResult] = []
    # 黄金门最先跑：blocked 立即 fail 并停止后续门禁（不过就回退）。
    if not only or GOLDEN_GATE_NAME in only:
        golden = check_golden_regression_gate(golden_status_provider)
        results.append(golden)
        if golden.status == "fail":
            return results
    for spec in build_gate_specs(repo, include_frontend=include_frontend):
        if only and spec.name not in only:
            continue
        if spec.argv and spec.argv[0] == "<missing frontend>":
            results.append(
                SelfUpgradeGateResult(
                    spec.name,
                    spec.argv,
                    1,
                    "fail",
                    0.0,
                    f"前端源码缺失：{spec.cwd / 'package.json'} 不存在"
                    "（frontend/ 应随候选提交一起检出），前端门禁明确失败",
                )
            )
            break
        if spec.argv and spec.argv[0] == "<missing npm>":
            results.append(
                SelfUpgradeGateResult(spec.name, spec.argv, None, "not_verified", 0.0, "找不到 npm")
            )
            break
        import time

        started = time.monotonic()
        try:
            proc = subprocess.run(
                spec.argv,
                cwd=str(spec.cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=spec.timeout,
            )
            elapsed = time.monotonic() - started
            output = (proc.stdout or "") + "\n" + (proc.stderr or "")
            if proc.returncode == 0:
                status = "pass"
            else:
                status = "fail"
            result = SelfUpgradeGateResult(spec.name, spec.argv, proc.returncode, status, elapsed, _tail(output))
        except subprocess.TimeoutExpired as exc:
            elapsed = time.monotonic() - started
            output = ((exc.stdout or "") if isinstance(exc.stdout, str) else "") + "\n" + str(exc)
            result = SelfUpgradeGateResult(spec.name, spec.argv, None, "not_verified", elapsed, _tail(output))
        except FileNotFoundError as exc:
            elapsed = time.monotonic() - started
            result = SelfUpgradeGateResult(spec.name, spec.argv, None, "not_verified", elapsed, str(exc))
        results.append(result)
        if result.status == "fail":
            break
    if only and not results:
        # gate-check-d: a shadow/unknown only-name matched
        # no gate and the empty result list read as a pass.
        results.append(SelfUpgradeGateResult(
            "门禁选择", [], 1, "fail", 0.0,
            "only 未匹配任何门禁，明确失败不冒充通过"))
    return results
