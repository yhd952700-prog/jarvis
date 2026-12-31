"""SE-Gate 门禁编排：把 ``docs/spec/SELF-EVOLUTION.md`` §3 的 G0–G14 变成可执行检查。

设计约束（写死，不提供绕过参数）：

* 门禁集合是本模块的常量，调用方不能选择子集，也没有 ``force`` / ``skip`` 开关；
* 门禁命令只能来自 :class:`~src.selfmod.commands.GateCommandPolicy`，不接受任意命令；
* 永久禁区（§2）由本模块独立复核一次，``PathPolicy`` 之外的任何调用路径都拦得住；
* 「工具缺失 / 命令跑不起来」记为 FAIL，不记为 SKIP；
* G0（硬边界）失败后其余门禁记 SKIP 并注明原因——SKIP 只会让证据更少，不会把 FAIL 变成 PASS。

阶段（stage）决定哪些门禁在此时可判定：

``copy``        副本测试阶段：G0–G8、G11 执行；G9/G10/G12/G13 需要真实工作区或合入票据，记 SKIP。
``finalize``    合入前：G9（快照）、G10（证据完整）、G13（双审批）执行。
``post-apply``  应用后：G12 在真实工作区执行。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file

import hashlib
import json
import re
import shutil
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src._time import utc_now_iso_aware_seconds as _utc_now
from src.common.policy_value import canonical_rel_path, path_key
from src.common.timeout_value import (
    timeout_seconds_clamped, timeout_seconds_or_none)
from src.common.selfmod_value import (
    approver_present, backup_entries_or_none, command_tokens_or_none,
    duration_ms_or_zero, gate_status_or_fail, input_manifest_problems,
    public_text, true_only)

from .commands import GateCommandPolicy
from .evidence import validate_evidence
from .models import FileEdit, SelfModResourceLimits
from .sandbox import run_isolated

SCHEMA = "jarvis.se-gate/1"

GATE_ORDER: Tuple[str, ...] = (
    "G0",
    "G1",
    "G2",
    "G3",
    "G4",
    "G5",
    "G6",
    "G7",
    "G8",
    "G9",
    "G10",
    "G11",
    "G12",
    "G13",
    "G14",
)

GATE_NAMES: Dict[str, str] = {
    "G0": "硬边界与禁区",
    "G1": "依赖面不变",
    "G2": "全量测试与采集",
    "G3": "静态与运行时契约",
    "G4": "文档门禁",
    "G5": "契约与实例化",
    "G6": "前端构建",
    "G7": "打包 dry-run",
    "G8": "diff 上限",
    "G9": "快照",
    "G10": "证据完整",
    "G11": "输入清单",
    "G12": "应用后验证",
    "G13": "审批记录",
    "G14": "资源约束",
}

#: 每个门禁的墙钟上限。``G2`` 是整套 pytest，300 秒不够；这是资源上限，不是跳过开关。
GATE_TIMEOUTS: Dict[str, float] = {
    "G2": 4 * 3600.0,
    "G3": 30 * 60.0,
    "G12": 30 * 60.0,
}

FRONTEND_PREFIX = "frontend/"

#: Hughes 2026-12-21 批准的自改界面分级：小改自动、大改等批。
#: 小改=修错别字/调间距/修按钮没反应/换图标；大改=动三区布局/删入口/换配色字体。
#: 判定 fail-closed：命中任一大改信号、超小改上限、或非纯前端改动，一律大改（双审批不变）。
FRONTEND_PREFIXES: Tuple[str, ...] = ("frontend/", "ui2-clean/")  # ci-i: console retired
MINOR_MAX_FILES = 3
MINOR_MAX_LINES = 60
_MAJOR_SIGNALS: Tuple[Tuple[str, "re.Pattern[str]"], ...] = (
    ("布局结构", re.compile(r"grid-template|flex-direction|position\s*:\s*(fixed|absolute)|display\s*:\s*(grid|flex|none)")),
    ("配色字体", re.compile(r"(?<![-\w])color\s*:|background(-color)?\s*:|font-family|--[\w-]*(color|font|theme)[\w-]*\s*:")),
    ("入口增删", re.compile(r"<(button|nav|a)[\s>]|role\s*=\s*[\"'](button|navigation|menu)")),
)


def classify_frontend_change(edits: Sequence[FileEdit], diff: str) -> Dict[str, Any]:
    """自改界面分级：minor（小改自动）/ major（大改等批）/ non-frontend。"""
    if not isinstance(edits, (list, tuple)):
        return {"tier": "non-frontend", "reasons": ["非纯前端改动，双审批不变"]}
    changed = [_norm(getattr(e, "path", None)) for e in edits]
    if not isinstance(diff, str):
        # Garbage diff can never prove a minor change.
        return {"tier": "major", "reasons": ["diff 形状非法，按大改双审批"]}
    if not changed or not all(p.startswith(FRONTEND_PREFIXES) for p in changed):
        return {"tier": "non-frontend", "reasons": ["非纯前端改动，双审批不变"]}
    reasons: List[str] = []
    stat = diff_stat(diff)
    if stat["changed_lines"] == 0:
        # An empty diff can never prove a minor change (b batch).
        reasons.append("diff 无改动行，无法证明小改")
    if len(changed) > MINOR_MAX_FILES:
        reasons.append(f"文件数 {len(changed)} 超小改上限 {MINOR_MAX_FILES}")
    if stat["changed_lines"] > MINOR_MAX_LINES:
        reasons.append(f"改动行 {stat['changed_lines']} 超小改上限 {MINOR_MAX_LINES}")
    for line in diff.splitlines():
        if not (line.startswith(("+", "-")) and not line.startswith(("+++", "---"))):
            continue
        for label, pattern in _MAJOR_SIGNALS:
            if pattern.search(line[1:]):
                reasons.append(f"命中大改信号：{label}")
    reasons = list(dict.fromkeys(reasons))
    if reasons:
        return {"tier": "major", "reasons": reasons}
    return {"tier": "minor", "reasons": ["纯前端小改（文案/间距/按钮修复/图标），按 Hughes 批准自动"]}

#: G7 只对「打包面」生效：打包/安装脚本与打包产物路径。
#: 未命中必须记 skip（不适用）；不能用「一律 FAIL」把任何提案都卡死在这里。


PACKAGING_PREFIXES: Tuple[str, ...] = ("packaging/", "installer/")
PACKAGING_ARTIFACT_PREFIXES: Tuple[str, ...] = ("dist/", "build/", "release/")
PACKAGING_ARTIFACT_SUFFIXES: Tuple[str, ...] = (".iss", ".nsi", ".wxs", ".spec")

#: §2 永久禁区：命中即 G0 FAIL，且不依赖 PathPolicy 是否被正确构造。
FORBIDDEN_PREFIXES: Tuple[str, ...] = (
    "src/security",
    "src/identity",
    "src/gateway/auth.py",
    "src/gateway/policy.py",
    "alembic",
    "migrations",
    "init-scripts",
    "installer",
    "packaging",
    "scripts",
    "dist",
    "tests",
    "src/selfmod",
    "src/upgrade",
    ".selfmod-state",
    ".github",
    "secrets",
    "config",
)

FORBIDDEN_NAMES: Tuple[str, ...] = (
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "setup.cfg",
    "tox.ini",
    "pytest.ini",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "uv.lock",
    "poetry.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
    "oss-registry.yaml",
    ".env",
    "conftest.py",
)

GOVERNANCE_DOCS: Tuple[str, ...] = (
    "docs/README.md",
    "docs/MASTER-TASK-LEDGER.md",
    "docs/known-gaps.md",
    "docs/spec/SELF-EVOLUTION.md",
    "RELEASE-READINESS-CONTRACT.md",
    "RELEASE-RUNBOOK.md",
)

#: 新增行里出现即 FAIL 的内容（T1 口径）。标签用于中文失败原因。
FORBIDDEN_CONTENT: Tuple[Tuple[str, "re.Pattern[str]"], ...] = (
    ("数据库结构变更", re.compile(r"\b(CREATE\s+TABLE|ALTER\s+TABLE|DROP\s+TABLE|CREATE\s+INDEX)\b", re.I)),
    ("私钥或令牌", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{16,}", re.I)),
    ("跳过或削弱测试", re.compile(r"pytest\.mark\.(skip|xfail)|--ignore\b|--deselect\b|@unittest\.skip")),
    ("关闭安全检查", re.compile(r"(verify\s*=\s*False|ssl\._create_unverified_context|InsecureSkipVerify)")),
)

#: T1 档位 diff 上限（spec §4.1）。
T1_MAX_FILES = 12
T1_MAX_LINES = 800
T1_MAX_FILE_LINES = 400

_COPY_MODE_MARKER = "docs/spec/SELF-EVOLUTION.md"


def is_repo_workspace(root: Path) -> bool:
    """是否为本仓库源码树（决定 SE-Gate 是否适用）。"""
    return (Path(root) / _COPY_MODE_MARKER).is_file()


def _norm(path: str) -> str:
    # Canonicalise via policy_value: "./src/security" matches the
    # forbidden prefix, ".env"/".github" keep their dot (the old
    # lstrip("./") stripped it and missed both), leading "../"
    # segments drop so traversal into a forbidden zone still
    # matches, garbage reads empty (fail-closed upstream).
    canon = canonical_rel_path(path, allow_parent=True)
    if canon is None:
        return ""
    parts = canon.split("/")
    while parts and parts[0] == "..":
        parts.pop(0)
    return "/".join(parts)


@dataclass
class CommandResult:
    command: List[str]
    exit_code: Optional[int]
    status: str
    reason: str
    duration_ms: int
    output_tail: str
    output_tail_sha256: str

    def __post_init__(self) -> None:
        self.command = command_tokens_or_none(self.command) or []
        if isinstance(self.exit_code, bool) or not isinstance(self.exit_code, int):
            self.exit_code = None
        self.status = gate_status_or_fail(self.status)
        self.reason = public_text(self.reason) or ""
        self.duration_ms = duration_ms_or_zero(self.duration_ms)
        self.output_tail = public_text(self.output_tail) or ""
        self.output_tail_sha256 = public_text(self.output_tail_sha256) or ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "command": " ".join(self.command),
            "exit_code": self.exit_code,
            "status": self.status,
            "reason": self.reason,
            "duration_ms": self.duration_ms,
            "output_tail": self.output_tail,
            "output_tail_sha256": self.output_tail_sha256,
        }


@dataclass
class GateResult:
    id: str
    name: str
    status: str  # pass / fail / skip
    reason: str
    duration_ms: int = 0
    commands: List[CommandResult] = field(default_factory=list)
    #: 本门「不适用」而非「通过」：报告里必须能区分，避免被读成已放行。
    not_applicable: bool = False

    def __post_init__(self) -> None:
        self.id = public_text(self.id) or ""
        self.name = public_text(self.name) or ""
        self.status = gate_status_or_fail(self.status)
        self.reason = public_text(self.reason) or ""
        self.duration_ms = duration_ms_or_zero(self.duration_ms)
        self.commands = [c for c in self.commands
                         if isinstance(c, CommandResult)] \
            if isinstance(self.commands, (list, tuple)) else []
        self.not_applicable = true_only(self.not_applicable)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "not_applicable": self.not_applicable,
            "reason": self.reason,
            "duration_ms": self.duration_ms,
            "commands": [c.to_dict() for c in self.commands],
        }


@dataclass
class GateReport:
    stage: str
    gates: List[GateResult]
    started_at: str
    duration_ms: int
    gate_mode: str = "repo"
    result: str = "PASS"

    def __post_init__(self) -> None:
        self.stage = public_text(self.stage) or ""
        self.gates = [g for g in self.gates if isinstance(g, GateResult)] \
            if isinstance(self.gates, (list, tuple)) else []
        self.started_at = public_text(self.started_at) or ""
        self.duration_ms = duration_ms_or_zero(self.duration_ms)
        self.gate_mode = public_text(self.gate_mode) or "repo"
        # Result is derived, never caller-asserted (b batch).
        self.result = "FAIL" if self.failures() else "PASS"

    def gate(self, gate_id: str) -> Optional[GateResult]:
        return next((g for g in self.gates if g.id == gate_id), None)

    def failures(self) -> List[GateResult]:
        return [g for g in self.gates if g.status == "fail"]

    def summary(self) -> Dict[str, int]:
        out = {"pass": 0, "fail": 0, "skip": 0}
        for gate in self.gates:
            out[gate.status] = out.get(gate.status, 0) + 1
        return out

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": SCHEMA,
            "stage": self.stage,
            "gate_mode": self.gate_mode,
            "result": self.result,
            "started_at": self.started_at,
            "duration_ms": self.duration_ms,
            "summary": self.summary(),
            "not_applicable": [g.id for g in self.gates if g.not_applicable],
            "gates": [g.to_dict() for g in self.gates],
        }


# ----------------------------------------------------------------------
# 纯函数：路径 / diff / 内容扫描（可单元测试，不起进程）
# ----------------------------------------------------------------------
def forbidden_reason(path: str) -> Optional[str]:
    """命中 §2 永久禁区时返回中文原因，否则 None。"""
    rel = _norm(path)
    if not rel:
        return "路径为空"
    name = rel.rsplit("/", 1)[-1].lower()
    if name in FORBIDDEN_NAMES or name.startswith(".env."):
        return f"{rel} 是依赖清单/密钥/测试配置，属于冻结资产"
    key = path_key(rel)
    if key in GOVERNANCE_DOCS:
        return f"{rel} 是治理台账，不允许自改"
    for prefix in FORBIDDEN_PREFIXES:
        if key == prefix or key.startswith(prefix + "/"):
            where = prefix if rel == prefix else prefix + "/"
            return f"{rel} 位于永久禁区 {where}（鉴权/安全/迁移/安装/发布/自改机制）"
    return None


def diff_stat(diff: str) -> Dict[str, Any]:
    """统计 unified diff：文件数、增删行、单文件增删行。"""
    files: Dict[str, Dict[str, int]] = {}
    current: Optional[str] = None
    added = removed = 0
    if not isinstance(diff, str):
        return {"files": 0, "added": 0, "removed": 0,
                "changed_lines": 0, "per_file": files}
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:].strip()
            files.setdefault(current, {"added": 0, "removed": 0})
            continue
        if line.startswith("--- a/"):
            continue
        if current is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            files[current]["added"] += 1
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            files[current]["removed"] += 1
            removed += 1
    return {
        "files": len(files),
        "added": added,
        "removed": removed,
        "changed_lines": added + removed,
        "per_file": files,
    }


def scan_added_lines(diff: str) -> List[Tuple[str, int, str]]:
    """返回 (标签, 行号, 原文) 列表；只扫描新增行。"""
    hits: List[Tuple[str, int, str]] = []
    if not isinstance(diff, str):
        # Garbage diff is a hit, never a clean scan.
        return [("diff 形状非法", 0, "")]
    lineno = 0
    for line in diff.splitlines():
        lineno += 1
        if not line.startswith("+") or line.startswith("+++"):
            continue
        payload = line[1:]
        for label, pattern in FORBIDDEN_CONTENT:
            if pattern.search(payload):
                hits.append((label, lineno, payload.strip()[:200]))
    return hits


def validate_snapshot(snapshot_dir: Path, edits: Sequence[FileEdit]) -> List[str]:
    """校验回滚点：manifest 覆盖全部改动文件，且每个文件哈希可复算。"""
    if not isinstance(snapshot_dir, (str, Path)) or not str(snapshot_dir):
        return ["回滚点目录形状非法"]
    if not isinstance(edits, (list, tuple)) or any(
            not isinstance(getattr(e, "path", None), str) for e in edits):
        return ["改动清单形状非法，无法校验回滚点"]
    manifest_path = Path(snapshot_dir) / "backup.json"
    if not manifest_path.is_file():
        return [f"回滚点缺少 backup.json：{manifest_path}"]
    try:
        manifest = load_json_file(manifest_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"回滚点 manifest 无法解析：{type(exc).__name__}"]
    rows = backup_entries_or_none(manifest)
    if rows is None:
        return ["回滚点 manifest entries 形状非法或哈希缺失"]
    entries = {_norm(row["path"]): row for row in rows}
    problems: List[str] = []
    files_root = (Path(snapshot_dir) / "files").resolve()
    for edit in edits:
        rel = _norm(edit.path)
        entry = entries.get(rel)
        if entry is None:
            problems.append(f"回滚点未覆盖 {rel}")
            continue
        if entry["existed"]:
            payload = (files_root / rel).resolve()
            if files_root not in payload.parents or not payload.is_file():
                problems.append(f"回滚点缺少原文件 {rel}")
                continue
            with open(payload, "rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            if digest != entry["sha256"]:
                problems.append(f"回滚点哈希不符 {rel}")
    return problems


def parse_test_counts(tail: str) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    if not isinstance(tail, str):
        return counts
    for label in ("passed", "failed", "error", "errors", "skipped"):
        m = re.search(rf"(?<!\d)(\d{{1,9}})\s+{label}\b", tail)
        if m:
            key = "errors" if label == "error" else label
            counts[key] = int(m.group(1))
    return counts


# ----------------------------------------------------------------------
# 命令执行
# ----------------------------------------------------------------------
def _execute(
    command: Sequence[str],
    *,
    cwd: Path,
    limits: SelfModResourceLimits,
    timeout_seconds: float,
) -> CommandResult:
    started = time.monotonic()
    # timeout-check-c: inf hung the gate, garbage crashed
    # outside the fail-result path; judge before running.
    default_timeout = timeout_seconds_or_none(
        getattr(limits, "timeout_seconds", None)) or 300.0
    judged_timeout = timeout_seconds_clamped(
        timeout_seconds, default_timeout, low=1.0)
    effective = replace(limits, timeout_seconds=judged_timeout)
    try:
        run = run_isolated(command, cwd=cwd, limits=effective)
    except Exception as exc:  # 跑不起来 = FAIL，不记 SKIP
        return CommandResult(
            command=list(command),
            exit_code=None,
            status="fail",
            reason=f"命令无法执行：{exc}",
            duration_ms=int((time.monotonic() - started) * 1000),
            output_tail="",
            output_tail_sha256=hashlib.sha256(b"").hexdigest(),
        )
    elapsed = int((time.monotonic() - started) * 1000)
    tail = run.output_tail or ""
    digest = hashlib.sha256(tail.encode("utf-8", "replace")).hexdigest()
    if run.timed_out:
        return CommandResult(list(command), run.returncode, "fail", f"命令超时（>{int(judged_timeout)}秒）", elapsed, tail, digest)
    if run.limit_reason == "memory":
        return CommandResult(list(command), run.returncode, "fail", "命令超出内存上限", elapsed, tail, digest)
    if run.limit_reason == "cpu":
        return CommandResult(list(command), run.returncode, "fail", "命令超出 CPU 上限", elapsed, tail, digest)
    if run.returncode != 0:
        return CommandResult(list(command), run.returncode, "fail", f"退出码 {run.returncode}", elapsed, tail, digest)
    return CommandResult(list(command), 0, "pass", "退出码 0", elapsed, tail, digest)


def _gate_from_commands(gate_id: str, commands: Sequence[CommandResult]) -> GateResult:
    commands = [c for c in commands if isinstance(c, CommandResult)] \
        if isinstance(commands, (list, tuple)) else []
    if not commands:
        return GateResult(id=gate_id, name=GATE_NAMES[gate_id], status="fail",
                          reason=f"门禁 {gate_id} 无命令证据，不得记通过")
    failed = [c for c in commands if c.status != "pass"]
    if failed:
        detail = "；".join(
            f"{Path(c.command[-1]).name if c.command else '命令'} {c.reason}" for c in failed
        )
        return GateResult(
            id=gate_id,
            name=GATE_NAMES[gate_id],
            status="fail",
            reason=f"门禁 {gate_id} 未通过：{detail}",
            duration_ms=sum(c.duration_ms for c in commands),
            commands=list(commands),
        )
    return GateResult(
        id=gate_id,
        name=GATE_NAMES[gate_id],
        status="pass",
        reason=f"门禁 {gate_id} 全部命令退出 0",
        duration_ms=sum(c.duration_ms for c in commands),
        commands=list(commands),
    )


def _skip(gate_id: str, reason: str, *, not_applicable: bool = False) -> GateResult:
    return GateResult(
        id=gate_id,
        name=GATE_NAMES[gate_id],
        status="skip",
        reason=reason,
        not_applicable=not_applicable,
    )


def verify_frontend_build(root: Path) -> Tuple[bool, str]:
    """现行前端构建产物校验（console 退役改指）。

    build:islands 把 islands 注入 ui2-clean 作者源并产出
    ui2-clean/assets/；要求外壳与资产目录在位且非空，缺一即
    FAIL，不提供跳过开关。旧 console-next 同源指纹校验随旧树
    退役整删（签章面由 packaging frontend-contract 承接）。
    """
    shell = root / "ui2-clean" / "index.html"
    assets = root / "ui2-clean" / "assets"
    if not shell.is_file():
        return False, "前端构建未产出 ui2-clean/index.html，无法校验产物"
    if not assets.is_dir() or not any(assets.iterdir()):
        return False, "前端构建未产出 ui2-clean/assets/ 资产，无法校验产物"
    return True, "前端构建通过，ui2 外壳与 islands 资产在位"


def console_build_gate(changed: Sequence[str], root: Path, run_cmd: Any) -> GateResult:
    frontend = [p for p in changed if _norm(p).startswith(FRONTEND_PREFIX)]
    if not frontend:
        return _skip(
            "G6",
            "本次提案未涉及 frontend/，G6 不适用（未改动前端，无需构建）",
            not_applicable=True,
        )
    # G6 跑 build:islands + typecheck 两条命令，任一失败即 G6 FAIL。
    _G6_LABELS = {"build:islands": "构建", "typecheck": "类型检查"}
    results: List[CommandResult] = []
    for command in _DEFAULT_G6_A:
        result = run_cmd("G6", command)
        results.append(result)
        if result.status != "pass":
            label = _G6_LABELS.get(command[-1], command[-1])
            return GateResult(
                "G6",
                GATE_NAMES["G6"],
                "fail",
                f"前端{label}失败：{result.reason}",
                duration_ms=sum(r.duration_ms for r in results),
                commands=results,
            )
    ok, reason = verify_frontend_build(root)
    return GateResult(
        "G6",
        GATE_NAMES["G6"],
        "pass" if ok else "fail",
        reason + "；build:islands + typecheck 两条命令均已通过" if ok else reason,
        duration_ms=sum(r.duration_ms for r in results),
        commands=results,
    )


def packaging_scope(changed: Sequence[str]) -> List[str]:
    """返回提案里真正落在打包面上的路径（打包/安装脚本与打包产物）。"""
    hits: List[str] = []
    for path in changed:
        rel = _norm(path)
        low = rel.lower()
        if (
            rel.startswith(PACKAGING_PREFIXES)
            or rel.startswith(PACKAGING_ARTIFACT_PREFIXES)
            or low.endswith(PACKAGING_ARTIFACT_SUFFIXES)
        ):
            hits.append(rel)
    return hits


def packaging_dry_run_gate(changed: Sequence[str]) -> GateResult:
    touched = packaging_scope(changed)
    if not touched:
        return _skip(
            "G7",
            "本次提案未涉及打包面，不适用（未改动 packaging/、installer/ 或打包产物路径）",
            not_applicable=True,
        )
    return GateResult(
        "G7",
        GATE_NAMES["G7"],
        "fail",
        "打包面未开放：本提案触及 " + "、".join(touched) + "；需先补打包白名单与产物校验才能放行。"
        "G6 只证明前端可构建且产物在位，不等于可出包。",
    )


# ----------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------
def run_gates(
    workspace_root: Path,
    *,
    edits: Sequence[FileEdit],
    diff: str,
    policy: Any,
    limits: SelfModResourceLimits,
    stage: str = "copy",
    snapshot: Optional[Path] = None,
    evidence: Optional[Dict[str, Any]] = None,
    approvals: Optional[Dict[str, Any]] = None,
    input_manifest: Optional[Dict[str, Any]] = None,
) -> GateReport:
    """按 G0–G14 顺序执行门禁。没有任何参数可以跳过或强制通过。"""
    if stage not in ("copy", "finalize", "post-apply"):
        raise ValueError("未知门禁阶段")
    if not isinstance(edits, (list, tuple)) or any(
            not isinstance(getattr(e, "path", None), str) for e in edits):
        raise ValueError("改动清单形状非法")
    if not isinstance(workspace_root, (str, Path)) or not str(workspace_root):
        raise ValueError("工作区路径形状非法")
    started_at = _utc_now()
    started = time.monotonic()
    root = Path(workspace_root).resolve()
    repo_mode = is_repo_workspace(root)
    changed = [_norm(e.path) for e in edits]
    stat = diff_stat(diff)

    def run_cmd(gate_id: str, command: Sequence[str]) -> CommandResult:
        timeout = GATE_TIMEOUTS.get(gate_id, limits.timeout_seconds)
        return _execute(command, cwd=root, limits=limits, timeout_seconds=timeout)

    gates: List[GateResult] = []
    hard_block = False

    if not repo_mode:
        for gate_id in GATE_ORDER:
            gates.append(
                _skip(
                    gate_id,
                    "工作区缺少 docs/spec/SELF-EVOLUTION.md：SE-Gate 只对贾维斯源码树生效；"
                    "演练工作区的全部门禁记为 skip（证据件保留该事实）。",
                )
            )
        return GateReport(
            stage=stage,
            gates=gates,
            started_at=started_at,
            duration_ms=int((time.monotonic() - started) * 1000),
            gate_mode="not-applicable",
            result="PASS",
        )

    for gate_id in GATE_ORDER:
        if hard_block:
            gates.append(_skip(gate_id, "G0 硬拦截：提案已判定不可执行，本门未运行"))
            continue

        if stage == "copy":
            gate = _run_copy_stage(
                gate_id,
                root=root,
                edits=edits,
                diff=diff,
                changed=changed,
                stat=stat,
                policy=policy,
                limits=limits,
                run_cmd=run_cmd,
                input_manifest=input_manifest,
            )
        elif stage == "finalize":
            gate = _run_finalize_stage(
                gate_id,
                root=root,
                edits=edits,
                snapshot=snapshot,
                evidence=evidence,
                approvals=approvals,
                diff=diff,
            )
        elif stage == "post-apply":
            gate = _run_post_apply_stage(gate_id, run_cmd=run_cmd)
        else:
            raise ValueError(f"未知门禁阶段：{stage}")

        gates.append(gate)
        if gate_id == "G0" and gate.status == "fail":
            hard_block = True

    report = GateReport(
        stage=stage,
        gates=gates,
        started_at=started_at,
        duration_ms=int((time.monotonic() - started) * 1000),
        gate_mode="repo",
    )
    report.result = "FAIL" if report.failures() else "PASS"
    return report


def _run_copy_stage(
    gate_id: str,
    *,
    root: Path,
    edits: Sequence[FileEdit],
    diff: str,
    changed: Sequence[str],
    stat: Dict[str, Any],
    policy: Any,
    limits: SelfModResourceLimits,
    run_cmd: Any,
    input_manifest: Optional[Dict[str, Any]],
) -> GateResult:
    if gate_id == "G0":
        reasons: List[str] = []
        for path in changed:
            why = forbidden_reason(path)
            if why:
                reasons.append(why)
            try:
                policy.normalise(path)
            except Exception as exc:
                reasons.append(f"路径策略拒绝 {path}：{exc}")
        if any(e.content is None and _norm(e.path).startswith("tests/") for e in edits):
            reasons.append("T1 不允许删除测试文件")
        for label, lineno, text in scan_added_lines(diff):
            reasons.append(f"diff 第 {lineno} 行命中「{label}」：{text}")
        if reasons:
            return GateResult("G0", GATE_NAMES["G0"], "fail", "；".join(dict.fromkeys(reasons)))
        return GateResult("G0", GATE_NAMES["G0"], "pass", "改动路径与新增内容均未命中永久禁区")

    if gate_id == "G1":
        manifests = [p for p in changed if forbidden_reason(p)]
        if manifests:
            return GateResult(
                "G1",
                GATE_NAMES["G1"],
                "fail",
                "依赖清单 / 冻结资产出现在改动里：" + "、".join(manifests),
            )
        return _gate_from_commands("G1", [run_cmd("G1", c) for c in _DEFAULT_G1_A])

    if gate_id == "G2":
        cmds = [run_cmd("G2", _DEFAULT_G2_A[0]), run_cmd("G2", _DEFAULT_G2_A[1])]
        gate = _gate_from_commands("G2", cmds)
        if gate.status == "pass":
            counts = parse_test_counts(cmds[0].output_tail)
            if counts.get("failed") or counts.get("errors"):
                gate.status = "fail"
                gate.reason = "测试进程退出 0 但输出报告失败/错误：%s" % counts
            elif counts.get("skipped", 0) > 0:
                gate.reason += f"（跳过 {counts['skipped']} 例，已如实记录）"
        return gate

    if gate_id == "G3":
        cmds = [run_cmd("G3", c) for c in _DEFAULT_G3_A]
        return _gate_from_commands("G3", cmds)

    if gate_id == "G4":
        cmds = [run_cmd("G4", c) for c in _DEFAULT_G4_A]
        return _gate_from_commands("G4", cmds)

    if gate_id == "G5":
        cmds = [run_cmd("G5", c) for c in _DEFAULT_G5_A]
        return _gate_from_commands("G5", cmds)

    if gate_id == "G6":
        return console_build_gate(changed, root, run_cmd)

    if gate_id == "G7":
        return packaging_dry_run_gate(changed)

    if gate_id == "G8":
        reasons: List[str] = []
        if stat["files"] > T1_MAX_FILES:
            reasons.append(f"改动 {stat['files']} 个文件，超过 T1 上限 {T1_MAX_FILES}")
        if stat["changed_lines"] > T1_MAX_LINES:
            reasons.append(f"改动 {stat['changed_lines']} 行，超过 T1 上限 {T1_MAX_LINES}")
        for path, counts in stat["per_file"].items():
            total = counts["added"] + counts["removed"]
            if total > T1_MAX_FILE_LINES:
                reasons.append(f"{path} 改动 {total} 行，超过单文件上限 {T1_MAX_FILE_LINES}")
        if any(e.content is None and _norm(e.path).startswith("tests/") for e in edits):
            reasons.append("禁止删除测试文件")
        if reasons:
            return GateResult("G8", GATE_NAMES["G8"], "fail", "；".join(reasons))
        return GateResult(
            "G8",
            GATE_NAMES["G8"],
            "pass",
            f"diff 在 T1 上限内：{stat['files']} 文件 / {stat['changed_lines']} 行",
        )

    if gate_id == "G9":
        return _skip("G9", "副本阶段尚未生成回滚点；finalize 前必须通过本门")

    if gate_id == "G10":
        return _skip("G10", "副本阶段证据件尚未封存；finalize 前用 validate_evidence 校验")

    if gate_id == "G11":
        reasons: List[str] = []
        if input_manifest is None:
            return _skip(
                "G11",
                "本提案由人工直接给出 edits，没有模型输入清单（input_manifest）；"
                "生成端接入后本门才有判定对象，当前如实记 skip",
            )
        reasons = input_manifest_problems(input_manifest)
        if reasons:
            return GateResult("G11", GATE_NAMES["G11"], "fail", "；".join(reasons))
        return GateResult("G11", GATE_NAMES["G11"], "pass", "输入清单结构完整")

    if gate_id in ("G12", "G13"):
        return _skip(gate_id, "本门在应用后 / 合入阶段判定，副本阶段记 skip")

    if gate_id == "G14":
        return _skip("G14", "资源约束门仅 T3 适用；本提案档位为 T1")

    raise AssertionError(gate_id)


def _run_finalize_stage(
    gate_id: str,
    *,
    root: Path,
    edits: Sequence[FileEdit],
    snapshot: Optional[Path],
    evidence: Optional[Dict[str, Any]],
    approvals: Optional[Dict[str, Any]],
    diff: str = "",
) -> GateResult:
    if gate_id == "G9":
        if snapshot is None:
            return GateResult("G9", GATE_NAMES["G9"], "fail", "合入前必须先生成回滚点，但未提供快照目录")
        problems = validate_snapshot(snapshot, edits)
        if problems:
            return GateResult("G9", GATE_NAMES["G9"], "fail", "；".join(problems))
        return GateResult("G9", GATE_NAMES["G9"], "pass", "回滚点覆盖全部改动文件且哈希一致")

    if gate_id == "G10":
        if evidence is None:
            return GateResult("G10", GATE_NAMES["G10"], "fail", "合入前必须存在证据件，但未提供")
        check = validate_evidence(evidence)
        if not check["ok"]:
            return GateResult("G10", GATE_NAMES["G10"], "fail", "证据件不合格：" + "；".join(check["problems"]))
        return GateResult("G10", GATE_NAMES["G10"], "pass", f"证据件校验通过（{check['checked_fields']} 个必填字段、哈希一致）")

    if gate_id == "G13":
        tier = classify_frontend_change(edits, diff)
        # Hughes 2026-12-21：前端小改自动（免 promote 人工审批，test 审批与其余门禁不变）；
        # 大改与非前端仍须 test / promote 双审批。
        required = ("test",) if tier["tier"] == "minor" else ("test", "promote")
        missing = [stage for stage in required
                   if not approver_present(approvals, stage)]
        if missing:
            return GateResult(
                "G13", GATE_NAMES["G13"], "fail",
                "缺少审批记录：" + "、".join(missing) + "（分级：" + tier["tier"] + "，" + "；".join(tier["reasons"]) + "）",
            )
        if tier["tier"] == "minor":
            return GateResult("G13", GATE_NAMES["G13"], "pass", "前端小改自动：test 审批齐全，promote 按 Hughes 批准免批")
        return GateResult("G13", GATE_NAMES["G13"], "pass", "test / promote 两次人工审批记录齐全")

    return _skip(gate_id, "本门在副本阶段或应用后判定，合入前阶段记 skip")


def _run_post_apply_stage(gate_id: str, *, run_cmd: Any) -> GateResult:
    if gate_id == "G12":
        cmds = [run_cmd("G12", c) for c in _DEFAULT_G12_A]
        return _gate_from_commands("G12", cmds)
    return _skip(gate_id, "本门在副本或合入前阶段判定，应用后阶段记 skip")


# 固定命令常量：与 ``DEFAULT_GATE_COMMANDS`` 一一对应，集中在此便于审计。
_DEFAULT_G1_A = (
    (sys.executable, "scripts/verify_dependency_declaration_surface.py"),
    (sys.executable, "scripts/release/freeze_checks.py", "deps"),
)
_DEFAULT_G2_A = (
    (sys.executable, "-m", "pytest"),
    (sys.executable, "scripts/verify_test_collection.py"),
)
_DEFAULT_G3_A = (
    (sys.executable, "-m", "pytest", "tests/test_import_integrity.py", "-q"),
    (sys.executable, "-m", "compileall", "-q", "src"),
    (sys.executable, "scripts/verify_orm_vs_db.py"),
)
_DEFAULT_G4_A = (
    (sys.executable, "scripts/verify_doc_links.py"),
    (sys.executable, "scripts/verify_docs_index_coverage.py"),
    (sys.executable, "scripts/check_docs_commands.py"),
    (sys.executable, "scripts/verify_doc_count_claims.py"),
    (sys.executable, "scripts/lint_audit_claims.py", "--all"),
    (sys.executable, "scripts/lint_control_claims.py", "--all"),
)
_DEFAULT_G5_A = (
    (sys.executable, "scripts/verify_openapi_contract.py"),
    (sys.executable, "scripts/verify_app_instantiation_hygiene.py"),
)
_DEFAULT_G6_A = (
    # 执行时直接传 Popen，Windows 上必须用 which 解析出的 npm.cmd 绝对路径；
    # 白名单校验侧由 commands.normalise_command 做同样的钉定。
    # G6：现行前端 build:islands + typecheck（顺序：构建 → 类型检查）。
    (shutil.which("npm") or "npm", "--prefix", "frontend", "run", "build:islands"),
    (shutil.which("npm") or "npm", "--prefix", "frontend", "run", "typecheck"),
)
_DEFAULT_G12_A = (
    (sys.executable, "-m", "pytest", "tests/test_import_integrity.py", "-q"),
    (sys.executable, "-m", "compileall", "-q", "src"),
)

# 导入期硬断言：门禁实际执行的每一条命令都必须在 GateCommandPolicy 白名单里。
# 任何新增门禁命令若忘记登记，模块导入即失败——不允许"先跑起来再说"。
for _command in (
    _DEFAULT_G1_A
    + _DEFAULT_G2_A
    + _DEFAULT_G3_A
    + _DEFAULT_G4_A
    + _DEFAULT_G5_A
    + _DEFAULT_G6_A
    + _DEFAULT_G12_A
):
    GateCommandPolicy().validate(_command)
