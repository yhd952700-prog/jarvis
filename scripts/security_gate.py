#!/usr/bin/env python3
"""合并门安全扫描单一入口（能力差距 P0-5，2026-12-20 分片A）。

四面一门，本地与 CI 同一入口、同一口径：

1. 密钥误提交 —— 复用 ``src/common/leak_scan.py`` 单出口（诊断包导出闸 /
   发布闸 / acceptance 验收共用的正向扫描规则表），逐行 ``scan_text``
   定位 ``file:line``，报告只写规则名与位置、绝不回显命中明文。
   规则不在本脚本复制第二份。
2. Python 静态 —— Bandit（Apache-2.0，钉版见 BANDIT_PIN，与 CI 既有
   security job 同版），默认扫全部非 tests 出货 Python（BANDIT_TARGETS）。
3. 依赖已知漏洞 —— pip-audit（Apache-2.0，钉版见 PIP_AUDIT_PIN），默认
   审 ``requirements.txt`` 锁版集合（``--no-deps`` 只审清单本身，与 CI
   既有口径一致：审的是发行那套，不是浮动现装一套）。
4. Actions 工作流 —— zizmor（MIT，钉版见 ZIZMOR_PIN）离线审
   ``.github/workflows`` + ``.github/actions``（template-injection /
   unpinned-uses / cache-poisoning 等）。钉版 2026-12-25 进 dev extra
   后一直无人真跑，2026-12-30 接线：Node 24 修复给发布工作流加的
   setup-node 漏 ``package-manager-cache: false``、既有 cache-poisoning
   守卫真红四处，正是无人跑审计器才漏到合并后。

分档口径（写死，改口径须改本 docstring + 测试 + 日志）：

- ``BLOCK`` 硬挡（exit 1）：密钥高置信命中（sk-/厂商前缀/AWS/JWT/
  私钥块/Bearer/Authorization/URL userinfo/脱敏残留/Cookie）与 KV 型
  字面量赋值（api_key = "..."）；Bandit HIGH（与 CI 既有门同硬度）；
  pip-audit 命中且有修复版的已知漏洞（锁版集合可直接升版修复，进合并
  即挡）；zizmor High。pip-audit 上游 JSON 不提供 CVSS 严重度，故「高危硬挡」以
  「已知漏洞 + 有修复版」为可执行口径，不自造严重度评分。
- ``WARN`` 只报不挡：KV 型表达式赋值（api_key=some_var，源码常态，
  2026-12-20 基线 src 610 命中中 467 为此类）；Bandit MEDIUM/LOW；
  pip-audit 无修复版的已知漏洞（挡了也无路，登记跟踪，上游出修复版
  后自动转 BLOCK）；zizmor Medium 及以下。
- 密钥面默认只扫新增行（--base 的 base...HEAD + 工作区 diff +
  未跟踪文件全量）：存量基线（sparse 范围实测 1518 条）不挡无关合并，
  新引入密钥当场硬挡；``--all`` 全量审计整文件扫，存量靠豁免登记。
- ``EXEMPT`` 豁免明示：命中 ``scripts/security-gate-exemptions.json``
  逐项登记（每项必须带理由，无理由豁免直接报错），报告逐条列出，
  不静默吞。``scope: all`` 的豁免只在 --all 审计生效，合并门 diff
  模式不生效。
- ``--report-only`` 先只报不挡（新面接入/基线摸底期用）：BLOCK 仍逐条
  列出但 exit 0。工具本身跑不成（未装/崩溃/输出不可解析/审计清单缺失）
  一律 exit 2 —— 没扫成不等于干净，report-only 也不掩盖。

密钥扫描双面（2026-12-20 第二轮语义合并定版）：本地合并门用 leak_scan
单出口扫新增行（规则不复制第二份）；CI 另跑钉版 Gitleaks 8.24.3 硬门
（.gitleaks.toml + .gitleaks-baseline.json 登记既有误报、--redact 不回显），
补熵检测面。两面同为硬挡，口径互补不重复：本地 diff 面挡新引入字面量，
CI 全量面挡存量外新泄漏。--hard 入口为 CI 统一报告（bandit/pip-audit/
gitleaks/zizmor 四扫描 + 假密钥自检），与本地四面入口同一脚本同一钉版。

工具只进开发门禁：pyproject ``dev`` extra 钉版声明、uv.lock 锁定，
不进运行期 dependencies、不进 requirements.txt（其生成口径只含
运行面 + google extra），产品运行面零新增。未装 dev extra 时回落
``uv tool run --from <钉版>``（与 CI 既有隔离运行同法），再无 uv 则
exit 2 并给出安装命令，绝不假装扫过。

用法（仓库根）::

    python scripts/security_gate.py                  # 密钥扫工作区改动
    python scripts/security_gate.py --base integration/jarvis-2.0
    python scripts/security_gate.py --all            # 密钥扫全部跟踪文件
    python scripts/security_gate.py --report-only    # 只报不挡
    python scripts/security_gate.py --json           # 机器可读报告

退出码：0 无 BLOCK（或 report-only）；1 有 BLOCK；2 工具/参数错误。
"""

from __future__ import annotations

import argparse
import fnmatch
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.common.leak_scan import BENIGN_VALUES, scan_text  # noqa: E402

#: 钉版与 pyproject dev extra、CI security job 三处一致（测试机械守住）。
#: 升级须三处同改并重跑本门 + tests/test_security_gate.py。
BANDIT_PIN = "bandit==1.9.4"
# Bandit HIGH 覆盖面单权威（cluster11）：全部非 tests 出货 Python，
# CI 三行与本脚本两面共用此名单，新增顶层 .py 目录须同批登记。
BANDIT_TARGETS = (
    "src", "plugins", "packaging", "scripts", "examples", "solutions", "Jarvis-O", "release-lock", "skills", "alembic", "sdk", "ui2-clean", "config", "ui2-workbench", "oss-ecosystem", "eap", "spikes", "fuzz", "main.py", "error_types.py",
)
PIP_AUDIT_PIN = "pip-audit==2.10.1"
ZIZMOR_PIN = "zizmor==1.33.1"
GITLEAKS_PIN = "8.24.3"  # MIT, Go binary; CI installs this pinned release.
# pip-audit baseline (2026-12-20): orjson 3.13.0 has 4 PYSEC advisories
# with NO fix version published. Reachability: JARVIS only calls
# orjson.dumps (json_codec single outlet); loads goes through
# pydantic-core, so PYSEC-2026-4403/4405 (loads) are unreachable.
# 4404/4406 (dumps buffer) remain theoretical until upstream ships a
# fix -- recheck on every orjson bump and drop ignores then.
# pillow 13.0.0 CVE-2026-137940 (2026-12-23): ImageMath DIV_I/MOD_I
# INT32_MIN/-1 overflow; fix 13.1.0 not yet on PyPI. JARVIS never
# calls ImageMath (grep src/ scripts/ = 0), unreachable. Drop ignore
# when pillow >=13.1.0 locks.
# Rechecked 2026-12-25 against PyPI: latest orjson 3.13.0 and pillow
# 13.0.0, so neither fix trigger (orjson>3.13.0, pillow>=13.1.0) is
# met and these registrations stand. The same five IDs must appear in
# ci.yml + ci-cd.yml --ignore-vuln; .trivyignore carries only the
# three HIGH/CRITICAL CVE aliases (111189 + pillow are MODERATE).
# tests/test_security_gate.py guards all four surfaces + the
# unreachable claims (no orjson.loads / ImageMath in src/).
PIP_AUDIT_IGNORE = ["PYSEC-2026-4403", "PYSEC-2026-4404",
                    "PYSEC-2026-4405", "PYSEC-2026-4406",
                    "CVE-2026-137940"]



SURFACES = ("secrets", "bandit", "pip-audit", "zizmor")
_MAX_SECRET_FILE_BYTES = 2 * 1024 * 1024


class ToolError(RuntimeError):
    """工具跑不成：exit 2，绝不冒充干净。"""


@dataclass
class Finding:
    surface: str
    tier: str  # BLOCK | WARN | EXEMPT
    location: str
    detail: str
    exempt_reason: str | None = None


# --------------------------------------------------------------------------- #
# 密钥面：leak_scan 单出口逐行定位
# --------------------------------------------------------------------------- #


#: KV 型规则（key= / api_key: 等）在源码里绝大多数是表达式赋值
#: （api_key=some_var，2026-12-20 基线实测 src 610 命中中 467 为表达式、
#: 仅 1 为引号字面量）。分档：KV 命中且值为引号字面量（>=8 字符、非
#: 良性状态词）才 BLOCK，表达式只 WARN；其余高置信规则（sk-/厂商前缀/
#: AWS/JWT/私钥块/Bearer/Authorization/URL userinfo/脱敏残留/Cookie）
#: 一律 BLOCK。规则本体仍只认 leak_scan，本层只做分档不复制规则。
_KV_LABELS = frozenset({
    "key= 明文", "带前缀 key 明文", '"key": 明文', "?key= 明文",
    # leak-check rounds added credential-field rules; same KV
    # tiering applies (quoted literal BLOCKs, expression WARNs).
    "凭据字段明文",
})
_KV_LITERAL = re.compile(
    r"(?i)(?:api[_-]?keys?|access[_-]?key|secret[_-]?key|azure[_-]?key|"
    r"subscription[_-]?key|passwords?|passwd|client[_-]?secret|"
    r"access[_-]?token|refresh[_-]?token|auth[_-]?token|secrets?|"
    r"token|credentials?|key)[\"']?\s*[=:]\s*[\"']([^\"']{8,})[\"']"
)


def _secret_tier(label: str, line: str) -> str:
    if label not in _KV_LABELS:
        return "BLOCK"
    match = _KV_LITERAL.search(line)
    if match and match.group(1).strip().lower() not in BENIGN_VALUES:
        return "BLOCK"
    return "WARN"


def scan_secret_lines(lines: list[tuple[str, int, str]]) -> list[Finding]:
    """扫 (相对路径, 行号, 行文本) 列表；报告不回显行文本。"""
    findings: list[Finding] = []
    for rel, lineno, line in lines:
        for label, count in scan_text(line).items():
            findings.append(
                Finding(
                    surface="secrets",
                    tier=_secret_tier(label, line),
                    location=f"{rel}:{lineno}",
                    detail=f"{label} x{count}（明文不回显）",
                )
            )
    return findings


def scan_secrets(root: Path, rel_paths: list[str]) -> list[Finding]:
    """逐文件逐行扫明文凭据；二进制/缺失/超大文件跳过（不冒充扫过由调用方记 note）。"""
    lines: list[tuple[str, int, str]] = []
    for rel in rel_paths:
        path = root / rel
        try:
            if not path.is_file() or path.stat().st_size > _MAX_SECRET_FILE_BYTES:
                continue
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:8192]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        lines.extend(
            (rel, lineno, line)
            for lineno, line in enumerate(text.splitlines(), start=1)
        )
    return scan_secret_lines(lines)


def parse_diff_added_lines(diff_text: str) -> list[tuple[str, int, str]]:
    """解析 unified diff（-U0）的新增行 -> (路径, 新文件行号, 行文本)。

    合并门密钥面默认只扫新增行：存量命中（基线 1518 条，绝大多数为
    测试夹具/表达式赋值/规则定义示例）不挡无关合并，新引入的密钥
    当场硬挡。全量审计走 --all + 豁免登记。
    """
    added: list[tuple[str, int, str]] = []
    current: str | None = None
    lineno = 0
    for raw in diff_text.splitlines():
        if raw.startswith("+++ b/"):
            current = raw[6:]
        elif raw.startswith("@@ "):
            match = re.search(r"\+(\d+)", raw)
            lineno = int(match.group(1)) if match else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            if current and current != "/dev/null":
                added.append((current, lineno, raw[1:]))
            lineno += 1
    return added


def _git_lines(root: Path, args: list[str]) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise ToolError(f"git {' '.join(args)} 失败: {proc.stderr.strip()[:200]}")
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _git_text(root: Path, args: list[str]) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode != 0:
        raise ToolError(f"git {' '.join(args)} 失败: {proc.stderr.strip()[:200]}")
    return proc.stdout


def collect_secret_findings(
    root: Path, *, paths: list[str] | None, base: str | None, all_files: bool
) -> tuple[list[Finding], list[str], str]:
    """返回 (findings, notes, mode)。mode: all | paths | diff。

    diff（默认/--base）：只扫新增行 + 未跟踪文件全量，存量不挡合并；
    all/paths：整文件扫（审计/夹具验证），存量命中靠豁免登记逐项说明。
    """
    notes: list[str] = []
    if paths:
        return scan_secrets(root, list(paths)), notes, "paths"
    if all_files:
        listed = _git_lines(root, ["ls-files"])
        existing = [rel for rel in listed if (root / rel).is_file()]
        missing = len(listed) - len(existing)
        if missing:
            notes.append(
                f"密钥面跳过 {missing} 个不在工作区的文件（sparse/已删除，未冒充扫过）"
            )
        notes.append(f"密钥面全量扫描 {len(existing)} 个跟踪文件（leak_scan 单出口）")
        return scan_secrets(root, existing), notes, "all"
    diffs = []
    if base:
        diffs.append(_git_text(root, ["diff", "-U0", f"{base}...HEAD"]))
    diffs.append(_git_text(root, ["diff", "-U0", "HEAD"]))
    added: list[tuple[str, int, str]] = []
    for diff_text in diffs:
        added.extend(parse_diff_added_lines(diff_text))
    untracked = _git_lines(root, ["ls-files", "--others", "--exclude-standard"])
    notes.append(
        f"密钥面扫描新增行 {len(added)} 行 + 未跟踪文件 {len(untracked)} 个"
        "（leak_scan 单出口；存量命中不挡合并，全量审计用 --all）"
    )
    findings = scan_secret_lines(added)
    findings.extend(scan_secrets(root, untracked))
    return findings, notes, "diff"


# --------------------------------------------------------------------------- #
# Bandit / pip-audit 面：解析上游 JSON，不自造判定规则
# --------------------------------------------------------------------------- #


def parse_bandit(payload: dict) -> list[Finding]:
    findings = []
    for item in payload.get("results", []):
        severity = str(item.get("issue_severity", "")).upper()
        findings.append(
            Finding(
                surface="bandit",
                tier="BLOCK" if severity == "HIGH" else "WARN",
                location=f"{item.get('filename')}:{item.get('line_number')}",
                detail=(
                    f"{item.get('test_id')} {item.get('test_name')} "
                    f"[{severity}/{item.get('issue_confidence')}] "
                    f"{item.get('issue_text', '')}"
                ).strip(),
            )
        )
    return findings


def parse_pip_audit(payload: dict) -> list[Finding]:
    findings = []
    seen: set[tuple[str, str, str]] = set()
    for dep in payload.get("dependencies", []):
        for vuln in dep.get("vulns", []) or []:
            # 上游服务偶发同漏洞重复返回（2026-12-20 夹具实测），去重。
            key = (str(dep.get("name")), str(dep.get("version")),
                   str(vuln.get("id")))
            if key in seen:
                continue
            seen.add(key)
            fixes = vuln.get("fix_versions") or []
            aliases = ",".join(vuln.get("aliases") or [])
            findings.append(
                Finding(
                    surface="pip-audit",
                    tier="BLOCK" if fixes else "WARN",
                    location=f"{dep.get('name')}=={dep.get('version')}",
                    detail=(
                        f"{vuln.get('id')}"
                        + (f" ({aliases})" if aliases else "")
                        + (f" 修复版 {','.join(fixes)}" if fixes else " 无修复版，只报跟踪")
                    ),
                )
            )
    return findings


def _tool_cmd(module: str, binary: str, pin: str) -> list[str]:
    if importlib.util.find_spec(module) is not None:
        return [sys.executable, "-m", module]
    found = shutil.which(binary)
    if found:
        return [found]
    uv = shutil.which("uv")
    if uv:
        return [uv, "tool", "run", "--from", pin, binary]
    raise ToolError(
        f"{binary} 未安装且无 uv 回落；请先 pip install -e .[dev]（钉版 {pin}）"
    )


def _default_runner(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    return proc.returncode, proc.stdout, proc.stderr


def _run_json_tool(name: str, cmd: list[str], runner) -> dict:
    rc, stdout, stderr = runner(cmd)
    # bandit/pip-audit 命中时 exit 1 且 JSON 照常输出；其余非零为工具错误。
    if rc not in (0, 1):
        raise ToolError(f"{name} exit {rc}: {(stderr or stdout).strip()[:300]}")
    try:
        return json.loads(stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ToolError(f"{name} 输出不是 JSON: {(stderr or stdout).strip()[:300]}") from exc


def run_bandit(root: Path, targets: list[str], runner) -> list[Finding]:
    if runner is _default_runner:
        cmd = _tool_cmd("bandit", "bandit", BANDIT_PIN)
    else:
        cmd = ["bandit"]
    cmd = [*cmd, "-r", *[str(root / t) if not Path(t).is_absolute() else t for t in targets],
           "-f", "json", "-q"]
    payload = _run_json_tool("bandit", cmd, runner)
    findings = parse_bandit(payload)
    # 位置归一为仓库相对路径，报告与豁免登记同口径。
    prefix = str(root) + "/"
    for finding in findings:
        if finding.location.startswith(prefix):
            finding.location = finding.location[len(prefix):]
    return findings


def run_pip_audit(root: Path, audit_file: str, runner) -> list[Finding]:
    req = Path(audit_file)
    if not req.is_absolute():
        req = root / req
    if not req.is_file():
        raise ToolError(f"pip-audit 审计清单不存在: {req}")
    if runner is _default_runner:
        cmd = _tool_cmd("pip_audit", "pip-audit", PIP_AUDIT_PIN)
    else:
        cmd = ["pip-audit"]
    # --disable-pip 与 --no-deps 搭配：不建 venv、不跑 pip 解析，
    # 只审钉版清单本身（本机实测缺它时 pip-audit 建 venv 会因环境失败）。
    cmd = [*cmd, "-r", str(req), "--no-deps", "--disable-pip",
           "--format", "json", "--progress-spinner", "off"]
    return parse_pip_audit(_run_json_tool("pip-audit", cmd, runner))


def parse_zizmor(payload: list) -> list[Finding]:
    findings = []
    for item in payload:
        severity = str((item.get("determinations") or {}).get("severity") or "")
        location = ".github/workflows"
        for loc in item.get("locations") or []:
            symbolic = loc.get("symbolic") or {}
            if symbolic.get("kind") != "Primary":
                continue
            key = (symbolic.get("key") or {}).get("Local") or {}
            path = key.get("verbatim_path")
            row = ((loc.get("concrete") or {}).get("location") or {}).get(
                "start_point", {}).get("row")
            if path:
                location = f"{path}:{row + 1}" if isinstance(row, int) else path
            break
        findings.append(Finding(
            surface="zizmor",
            tier="BLOCK" if severity == "High" else "WARN",
            location=location,
            detail=f"{item.get('ident')} [{severity}] {item.get('desc')}",
        ))
    return findings


def run_zizmor(root: Path, runner) -> list[Finding]:
    if runner is _default_runner:
        cmd = _tool_cmd("zizmor", "zizmor", ZIZMOR_PIN)
    else:
        cmd = ["zizmor"]
    # --offline: no GitHub API/audit of remote state, local files only.
    # --no-exit-codes: findings exit 0, tool failure exits nonzero --
    # severity lives in the JSON, not in zizmor's 11-14 exit ladder.
    cmd = [*cmd, "--offline", "--no-exit-codes", "--format", "json-v1",
           str(root / ".github/workflows"), str(root / ".github/actions")]
    rc, stdout, stderr = runner(cmd)
    if rc != 0:
        raise ToolError(f"zizmor exit {rc}: {(stderr or stdout).strip()[:300]}")
    try:
        payload = json.loads(stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ToolError(f"zizmor 输出不是 JSON: {(stderr or stdout).strip()[:300]}") from exc
    if not isinstance(payload, list):
        raise ToolError("zizmor 输出不是 finding 列表")
    findings = parse_zizmor(payload)
    prefix = str(root) + "/"
    for finding in findings:
        if finding.location.startswith(prefix):
            finding.location = finding.location[len(prefix):]
    return findings


# --------------------------------------------------------------------------- #
# 豁免登记：逐项带理由，明示不吞
# --------------------------------------------------------------------------- #


def validate_exemptions(exemptions: list[dict]) -> None:
    for entry in exemptions:
        if entry.get("surface") not in SURFACES:
            raise ValueError(f"豁免 surface 非法: {entry!r}")
        if not str(entry.get("reason") or "").strip():
            raise ValueError(f"豁免必须带理由，不静默吞: {entry!r}")
        if not entry.get("path") and not entry.get("contains"):
            raise ValueError(f"豁免必须限定 path 或 contains，禁止全面豁免: {entry!r}")
        if entry.get("scope", "any") not in ("any", "all"):
            raise ValueError(f"豁免 scope 只许 any/all: {entry!r}")


def apply_exemptions(
    findings: list[Finding], exemptions: list[dict], *, mode: str = "diff"
) -> list[Finding]:
    """scope=all 的豁免只在 --all 全量审计生效（存量基线登记），
    合并门 diff/paths 模式不生效——新引入同类命中仍硬挡。"""
    validate_exemptions(exemptions)
    for finding in findings:
        for entry in exemptions:
            if entry["surface"] != finding.surface:
                continue
            if entry.get("scope", "any") == "all" and mode != "all":
                continue
            path_part = finding.location.rsplit(":", 1)[0]
            if entry.get("path") and not (
                fnmatch.fnmatch(path_part, entry["path"])
                or fnmatch.fnmatch(finding.location, entry["path"])
            ):
                continue
            if entry.get("contains") and entry["contains"] not in (
                finding.detail + " " + finding.location
            ):
                continue
            finding.tier = "EXEMPT"
            finding.exempt_reason = str(entry["reason"])
            break
    return findings


def load_exemptions(root: Path, rel: str) -> tuple[list[dict], list[str]]:
    path = root / rel
    if not path.is_file():
        return [], [f"豁免登记不存在（{rel}），按零豁免执行"]
    data = json.loads(path.read_text(encoding="utf-8"))
    exemptions = data.get("exemptions", [])
    validate_exemptions(exemptions)
    return exemptions, []


# --------------------------------------------------------------------------- #
# 单一入口
# --------------------------------------------------------------------------- #


def main(argv: list[str] | None = None, runner=None) -> int:
    _argv = list(sys.argv[1:] if argv is None else argv)
    if any(x in _argv for x in ("--hard", "--self-test-fake-secret", "--out-dir")):
        return _main_hard_report(_argv)
    parser = argparse.ArgumentParser(description="合并门安全扫描：密钥 + Bandit + pip-audit + zizmor")
    parser.add_argument("--root", default=str(REPO_ROOT))
    parser.add_argument("--base", default=None, help="密钥面扫 base...HEAD + 工作区改动")
    parser.add_argument("--all", action="store_true", help="密钥面扫全部跟踪文件")
    parser.add_argument("--paths", nargs="*", default=None, help="密钥面只扫这些相对路径")
    parser.add_argument("--bandit-targets", nargs="*", default=list(BANDIT_TARGETS))
    parser.add_argument("--audit-file", default="requirements.txt")
    parser.add_argument("--exemptions", default="scripts/security-gate-exemptions.json")
    parser.add_argument("--skip", action="append", choices=SURFACES, default=[])
    parser.add_argument("--report-only", action="store_true", help="只报不挡")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    run = runner if runner is not None else _default_runner
    notes: list[str] = []
    findings: list[Finding] = []
    mode = "diff"
    try:
        exemptions, ex_notes = load_exemptions(root, args.exemptions)
        notes.extend(ex_notes)
        if "secrets" not in args.skip:
            secret_findings, file_notes, mode = collect_secret_findings(
                root, paths=args.paths, base=args.base, all_files=args.all
            )
            notes.extend(file_notes)
            findings.extend(secret_findings)
        else:
            notes.append("密钥面被 --skip 跳过（明示，非扫过）")
        if "bandit" not in args.skip:
            findings.extend(run_bandit(root, args.bandit_targets, run))
        else:
            notes.append("Bandit 面被 --skip 跳过（明示，非扫过）")
        if "pip-audit" not in args.skip:
            findings.extend(run_pip_audit(root, args.audit_file, run))
        else:
            notes.append("pip-audit 面被 --skip 跳过（明示，非扫过）")
        if "zizmor" not in args.skip:
            findings.extend(run_zizmor(root, run))
        else:
            notes.append("zizmor 面被 --skip 跳过（明示，非扫过）")
    except (ToolError, ValueError, json.JSONDecodeError) as exc:
        print(f"security-gate: 工具错误（没扫成 != 干净）: {exc}", file=sys.stderr)
        return 2

    findings = apply_exemptions(findings, exemptions, mode=mode)
    counts = {tier: sum(1 for f in findings if f.tier == tier)
              for tier in ("BLOCK", "WARN", "EXEMPT")}
    order = {"BLOCK": 0, "WARN": 1, "EXEMPT": 2}
    findings.sort(key=lambda f: (order[f.tier], f.surface, f.location))

    if args.json:
        print(json.dumps(
            {
                "counts": counts,
                "report_only": args.report_only,
                "notes": notes,
                "findings": [asdict(f) for f in findings],
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print("security-gate 合并门安全扫描（密钥 leak_scan + Bandit + pip-audit + zizmor）")
        for note in notes:
            print(f"  note: {note}")
        for finding in findings:
            line = f"[{finding.tier}] {finding.surface} {finding.location} {finding.detail}"
            if finding.exempt_reason:
                line += f" | 豁免理由: {finding.exempt_reason}"
            print(line)
        print(
            f"汇总 BLOCK={counts['BLOCK']} WARN={counts['WARN']} "
            f"EXEMPT={counts['EXEMPT']}"
            + ("（report-only，只报不挡）" if args.report_only else "")
        )
    if counts["BLOCK"] and not args.report_only:
        return 1
    return 0



# --- CI 硬门面（integration 既有装入，语义合并保留）---
def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)


def _uv() -> str | None:
    return shutil.which("uv")


def scan_bandit(root: Path) -> dict:
    uv = _uv()
    if uv is None and shutil.which("bandit") is None:
        return {"tool": "bandit", "status": "missing", "findings": None}
    cmd = (
        [uv, "tool", "run", "--from", BANDIT_PIN, "bandit"]
        if uv
        else ["bandit"]
    ) + ["-r", *BANDIT_TARGETS, "--severity-level", "high", "-f", "json", "-q"]
    proc = _run(cmd, root)
    try:
        data = json.loads(proc.stdout or "{}")
        results = data.get("results", [])
        return {
            "tool": "bandit",
            "status": "ok",
            "findings": len(results),
            "detail": [
                {
                    "test_id": r.get("test_id"),
                    "severity": r.get("issue_severity"),
                    "file": r.get("filename"),
                    "line": r.get("line_number"),
                }
                for r in results
            ],
        }
    except json.JSONDecodeError:
        return {"tool": "bandit", "status": "error", "findings": None,
                "detail": (proc.stderr or proc.stdout)[-500:]}


def scan_pip_audit(root: Path) -> dict:
    uv = _uv()
    if uv is None:
        return {"tool": "pip-audit", "status": "missing", "findings": None}
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / "audit-requirements.txt"
        exp = _run(
            [uv, "export", "--frozen", "--no-dev", "--no-emit-project",
             "--no-hashes", "-o", str(req)],
            root,
        )
        if exp.returncode != 0:
            return {"tool": "pip-audit", "status": "error", "findings": None,
                    "detail": exp.stderr[-500:]}
        # --disable-pip: audit the pinned list as-is. Without it pip-audit
        # dry-run-installs the set and dies building sdist-only wheels
        # (av==14.4.0, verified 2026-12-20) -- an error, not a CVE result.
        cmd = [uv, "tool", "run", "--from", PIP_AUDIT_PIN, "pip-audit",
               "-r", str(req), "--no-deps", "--disable-pip",
               "--progress-spinner", "off", "--format", "json"]
        for vuln_id in PIP_AUDIT_IGNORE:
            cmd += ["--ignore-vuln", vuln_id]
        proc = _run(cmd, root)
    try:
        data = json.loads(proc.stdout or "{}")
        vulns = [
            {"name": dep.get("name"), "version": dep.get("version"),
             "id": v.get("id")}
            for dep in data.get("dependencies", [])
            for v in dep.get("vulns", [])
        ]
        return {"tool": "pip-audit", "status": "ok",
                "findings": len(vulns), "detail": vulns}
    except json.JSONDecodeError:
        return {"tool": "pip-audit", "status": "error", "findings": None,
                "detail": (proc.stderr or proc.stdout)[-500:]}


def scan_zizmor(root: Path) -> dict:
    uv = _uv()
    if uv is None and shutil.which("zizmor") is None:
        return {"tool": "zizmor", "status": "missing", "findings": None}
    cmd = (
        [uv, "tool", "run", "--from", ZIZMOR_PIN, "zizmor"]
        if uv
        else ["zizmor"]
    ) + ["--offline", "--no-exit-codes", "--format", "json-v1",
         ".github/workflows", ".github/actions"]
    proc = _run(cmd, root)
    try:
        items = json.loads(proc.stdout or "[]")
        if proc.returncode != 0 or not isinstance(items, list):
            raise ValueError(proc.stderr[-300:])
        detail = []
        for item in items:
            path = line = None
            for loc in item.get("locations") or []:
                symbolic = loc.get("symbolic") or {}
                if symbolic.get("kind") != "Primary":
                    continue
                path = ((symbolic.get("key") or {}).get("Local") or {}).get(
                    "verbatim_path")
                row = ((loc.get("concrete") or {}).get("location") or {}).get(
                    "start_point", {}).get("row")
                line = row + 1 if isinstance(row, int) else None
                break
            detail.append({
                "ident": item.get("ident"),
                "severity": (item.get("determinations") or {}).get("severity"),
                "file": path,
                "line": line,
            })
        return {"tool": "zizmor", "status": "ok",
                "findings": len(items), "detail": detail}
    except (json.JSONDecodeError, ValueError):
        return {"tool": "zizmor", "status": "error", "findings": None,
                "detail": (proc.stderr or proc.stdout)[-500:]}


def scan_gitleaks(root: Path, target: Path | None = None) -> dict:
    exe = shutil.which("gitleaks")
    if exe is None:
        return {"tool": "gitleaks", "status": "missing", "findings": None,
                "detail": f"install pinned gitleaks {GITLEAKS_PIN} (MIT)"}
    scan_dir = target or root
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "gitleaks.json"
        # ci-bh: baseline fingerprints are repo-relative paths; an
        # absolute --source makes every File absolute and the baseline
        # never matches (89 phantom findings in CI). Scan "." with
        # cwd=root for the repo scan; temp self-test keeps its dir.
        cmd = [exe, "detect", "--no-git", "--redact",
               "--source", "." if target is None else str(scan_dir),
               "--report-format", "json", "--report-path", str(report)]
        config = root / ".gitleaks.toml"
        if target is None and config.exists():
            cmd += ["--config", str(config)]
        baseline = root / ".gitleaks-baseline.json"
        if target is None and baseline.exists():
            # Registered false positives (test fixtures / placeholders,
            # secrets REDACTED in the baseline). New leaks still block.
            cmd += ["--baseline-path", str(baseline)]
        proc = _run(cmd, root)
        findings = []
        if report.exists() and report.stat().st_size:
            try:
                findings = [
                    {"rule": f.get("RuleID"), "file": f.get("File"),
                     "line": f.get("StartLine")}
                    for f in json.loads(report.read_text())
                ]
            except json.JSONDecodeError:
                return {"tool": "gitleaks", "status": "error",
                        "findings": None, "detail": proc.stderr[-500:]}
        return {"tool": "gitleaks", "status": "ok",
                "findings": len(findings), "detail": findings}


def self_test_fake_secret(root: Path) -> dict:
    """Plant a clearly-fake key in a temp dir and verify gitleaks catches it."""
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "fake.txt"
        # Clearly fake, assembled at runtime so no literal secret lands in git.
        # NB: "AKIA"+"FAKE..." is allowlisted by gitleaks as an obvious
        # placeholder and is NOT caught (verified 2026-12-20); the plant
        # must look like a real key shape to prove detection works.
        fake.write_text("aws_access_key_id = " + "AKIA" + "Q7X2M9PL4KD8R3WZ\n")
        result = scan_gitleaks(root, target=Path(tmp))
    result["self_test"] = "fake-secret"
    return result


def _main_hard_report(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hard", action="store_true",
                    help="blocking mode: findings/missing tools exit 1")
    ap.add_argument("--out-dir", default="security-gate-report")
    ap.add_argument("--self-test-fake-secret", action="store_true")
    args = ap.parse_args(argv)

    results = [scan_bandit(REPO_ROOT), scan_pip_audit(REPO_ROOT),
               scan_gitleaks(REPO_ROOT), scan_zizmor(REPO_ROOT)]
    if args.self_test_fake_secret:
        results.append(self_test_fake_secret(REPO_ROOT))

    out = REPO_ROOT / args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "security-gate.json").write_text(
        json.dumps({"mode": "hard" if args.hard else "report-only",
                    "results": results}, indent=2, ensure_ascii=False))
    lines = ["# Security gate report",
             f"Mode: {'hard (blocking)' if args.hard else 'report-only (先报不挡)'}",
             ""]
    for r in results:
        lines.append(f"- {r['tool']}: status={r['status']} "
                     f"findings={r['findings']}")
    (out / "security-gate.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    if args.hard:
        bad = [r for r in results
               if not r.get("self_test")
               and (r["status"] != "ok" or (r["findings"] or 0) > 0)]
        # The fake-secret self-test must catch exactly the plant;
        # findings != 1 means detection itself is broken -> block.
        bad += [r for r in results
                if r.get("self_test")
                and (r["status"] != "ok" or r["findings"] != 1)]
        return 1 if bad else 0
    return 0



if __name__ == "__main__":
    raise SystemExit(main())
