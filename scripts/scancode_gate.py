#!/usr/bin/env python3
"""源码级许可证扫描门（ScanCode Toolkit，开发期外部工具）。

背景（2026-12-25 开源队列复核 A 片）：现有供应链面是锁文件元数据口径
（scripts/generate_sbom.py + license_inventory.py 从 requirements/登记表
生成 SBOM），查不到「源码文件里实际写了什么许可证」——五家上游移植代码、
vendored 片段、次级 copyleft 目录（如 enterprise/ee/AGPL 区）靠人工登记，
没有机器扫描兜底。ScanCode Toolkit（Apache-2.0 代码、CC-BY-4.0 参考
数据集）做文件级 license/copyright 检测，正好补这一面；与 Syft 类
包清单扫描不重叠，本仓未装 Syft 也不因此引入第二套 SBOM 权威——
SBOM 唯一权威仍是 generate_sbom.py，本脚本只产门禁结论。

形态（仿 gitleaks 先例）：外部钉版工具，不进运行期依赖、不进
requirements.txt、不随包分发；oss-registry.yaml 以 tooling/shipped:false
登记。未装工具时 exit 2（没扫成不等于干净），绝不假装扫过。

口径（写死，改口径须改本 docstring + 测试 + 日志）：
- BLOCK（exit 1）：任一文件检出高风险许可证表达式，含 AGPL / SSPL /
  BUSL / BSL / Elastic-2.0 / Commons-Clause / CC-BY-NC 等非宽松标记，
  且不在 --allowlist 豁免清单（逐项 path+license+理由，无理由报错；
  license 为标记子串匹配：ScanCode 对聚合文本产出的巨型表达式逐字
  登记必然漂移，豁免按「该文件 + 该高风险标记」逐项登记，path 仍
  精确匹配，不做目录级通配）。
  GPL/LGPL 单独列 WARN 不硬挡：本仓有 LGPL 随包源（packaging/
  lgpl-sources）与 GPL 外部工具先例，硬挡会误伤已登记面；新引入
  GPL 仍须人工登记裁定，WARN 逐条列出不静默。
- WARN（只报不挡）：GPL/LGPL 检出、license 表达式含 unknown /
  no-assertion、工具报告 errors 非空。
- --report-only：BLOCK 逐条列出但 exit 0（基线摸底期）；工具跑不成
  （未装/版本不符/崩溃/输出不可解析）一律 exit 2，report-only 不掩盖。

用法（仓库根）::

    python scripts/scancode_gate.py src/integrations
    python scripts/scancode_gate.py --all-tracked --report-only
    python scripts/scancode_gate.py --from-json scan.json   # 复核既有报告

退出码：0 无 BLOCK（或 report-only）；1 有 BLOCK；2 工具/参数错误。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

#: 钉版：升级须重跑基线并更新 oss-registry.yaml 同版登记。
SCANCODE_PIN = "33.0.0"

#: 高风险标记（子串匹配，大小写不敏感）：命中即 BLOCK（豁免清单除外）。
BLOCK_MARKERS = (
    "agpl",
    "sspl",
    "busl",
    "business-source",
    "elastic-2.0",
    "commons-clause",
    "cc-by-nc",
    "cc-by-nd",
    "proprietary",
    "source-available",
)
#: WARN 标记：GPL 系（不含已 BLOCK 的 AGPL）与不确定检出。
WARN_MARKERS = ("gpl", "lgpl", "unknown", "no-assertion", "noassertion")


class GateError(RuntimeError):
    """工具/参数错误：exit 2，绝不降级为干净。"""


def classify_expression(expression: str) -> str:
    """把一条 license 表达式分档：block / warn / ok。

    AGPL 先于 GPL 判定（agpl 含 gpl 子串）；表达式含 OR 宽松支时仍按
    最严档报告——选宽松支须走豁免清单写明理由，不自动放行。
    """
    text = (expression or "").strip().lower()
    if not text:
        return "ok"
    if any(marker in text for marker in BLOCK_MARKERS):
        return "block"
    if any(marker in text for marker in WARN_MARKERS):
        return "warn"
    return "ok"


def load_allowlist(path: Path | None) -> list[dict]:
    """豁免清单：JSON 数组，每项 path/license/reason 三字段必填。"""
    if path is None:
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GateError(f"allowlist unreadable: {path}: {exc}") from exc
    if not isinstance(data, list):
        raise GateError(f"allowlist must be a JSON array: {path}")
    for i, item in enumerate(data):
        if not isinstance(item, dict) or not all(
            str(item.get(k) or "").strip() for k in ("path", "license", "reason")
        ):
            raise GateError(
                f"allowlist[{i}] needs non-empty path/license/reason: {item!r}"
            )
    return data


def _norm_path(path: str) -> str:
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path


def _is_exempt(finding: dict, allowlist: list[dict]) -> bool:
    # path 精确匹配（仅规范化 ./ 前缀与分隔符）；license 为标记子串：
    # 聚合文本的检出表达式是数十个许可的巨串，逐字登记随模板改动漂移，
    # 豁免的真实口径是「这个文件里这个高风险标记是数据/登记而非代码」。
    return any(
        _norm_path(finding["path"]) == _norm_path(str(item["path"]))
        and str(item["license"]).lower() in finding["license"].lower()
        for item in allowlist
    )


def parse_scancode_json(data: dict) -> list[dict]:
    """从 ScanCode JSON 报告抽逐文件 license 检出。

    兼容两代字段：新版 ``detected_license_expression`` /
    ``license_detections[].license_expression``，旧版
    ``licenses[].key`` / ``license_expressions``。结构不对即 GateError，
    不把空报告误读为干净。
    """
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise GateError("scancode report has no files[] array")
    findings: list[dict] = []
    for entry in data["files"]:
        if not isinstance(entry, dict):
            continue
        if entry.get("type") not in (None, "file"):
            continue
        path = str(entry.get("path") or "")
        expressions: list[str] = []
        detected = entry.get("detected_license_expression")
        if detected:
            expressions.append(str(detected))
        for det in entry.get("license_detections") or []:
            if isinstance(det, dict) and det.get("license_expression"):
                expressions.append(str(det["license_expression"]))
        for lic in entry.get("licenses") or []:
            if isinstance(lic, dict) and lic.get("key"):
                expressions.append(str(lic["key"]))
        for expr in entry.get("license_expressions") or []:
            expressions.append(str(expr))
        for expr in dict.fromkeys(expressions):  # 去重保序
            findings.append(
                {"path": path, "license": expr, "level": classify_expression(expr)}
            )
    return findings


def collect_scan_errors(data: dict) -> list[str]:
    """扫描错误三处来源全收：顶层 errors、headers[].errors、逐文件
    scan_errors。真报告（33.0.0 pilot 实证）错误只在后两处，只读顶层
    会把「有文件没扫成」误报为零错误。"""
    errors: list[str] = [str(e) for e in data.get("errors") or []]
    for header in data.get("headers") or []:
        if isinstance(header, dict):
            errors.extend(str(e) for e in header.get("errors") or [])
    for entry in data.get("files") or []:
        if isinstance(entry, dict):
            for err in entry.get("scan_errors") or []:
                errors.append(f"{entry.get('path', '?')}: {err}")
    return list(dict.fromkeys(errors))


def evaluate(findings: list[dict], allowlist: list[dict]) -> dict:
    blocks, warns, exempt = [], [], []
    for finding in findings:
        if finding["level"] == "block" and _is_exempt(finding, allowlist):
            exempt.append(finding)
        elif finding["level"] == "block":
            blocks.append(finding)
        elif finding["level"] == "warn":
            warns.append(finding)
    return {"block": blocks, "warn": warns, "exempt": exempt}


def find_scancode(explicit: str | None) -> str:
    exe = explicit or shutil.which("scancode")
    if not exe:
        raise GateError(
            "scancode not found on PATH; install the pinned dev tool "
            f"(pip install scancode-toolkit=={SCANCODE_PIN}) in an isolated "
            "venv — refusing to report a clean scan that never ran"
        )
    return exe


def check_version(exe: str) -> str:
    try:
        proc = subprocess.run(
            [exe, "--version"], check=False, capture_output=True, text=True, timeout=120
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GateError(f"scancode --version failed: {exc}") from exc
    out = (proc.stdout or "") + (proc.stderr or "")
    match = re.search(r"(\d+\.\d+\.\d+)", out)
    if proc.returncode != 0 or not match:
        raise GateError(f"scancode --version unparsable: {out.strip()[:200]!r}")
    version = match.group(1)
    if version != SCANCODE_PIN:
        raise GateError(
            f"scancode version {version} != pinned {SCANCODE_PIN}; "
            "upgrade the pin deliberately (baseline + oss-registry.yaml)"
        )
    return version


def tracked_targets(root: Path) -> list[str]:
    """--all-tracked 的扫描面：git 索引内全部 tracked 文件（相对 root）。

    未跟踪文件（本地草稿、构建产物、worktree 杂物）不进扫描面；
    索引里有但工作区已删的文件跳过（扫不存在的路径只会造假 errors）。
    非 git 目录 / git 失败一律 GateError，绝不退化为扫当前目录冒充全仓。
    """
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            check=False, capture_output=True, timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GateError(f"git ls-files failed in {root}: {exc}") from exc
    if proc.returncode != 0:
        raise GateError(
            f"git ls-files failed in {root} (exit {proc.returncode}): "
            f"{proc.stderr.decode('utf-8', 'replace').strip()[:300]!r}"
        )
    names = proc.stdout.decode("utf-8", "surrogateescape").split("\0")
    targets = [n for n in names if n and (root / n).is_file()]
    if not targets:
        raise GateError(f"no tracked files under {root}; refusing empty scan")
    return targets


def run_scancode(
    exe: str,
    targets: list[str],
    processes: int = 1,
    timeout: int = 30,
    ignores: list[str] | None = None,
    save_report: Path | None = None,
) -> dict:
    # 报告临时目录走 tempfile 默认（尊重 TMPDIR）：全仓报告可达数十 MB，
    # 调用方须把 TMPDIR 指到主盘，绝不落小 tmpfs。processes 默认 1，
    # 低负载主机上全仓扫描不抢核；提速须显式传 --processes。
    with tempfile.TemporaryDirectory(prefix="scancode-gate-") as tmp:
        report = Path(tmp) / "scan.json"
        cmd = [
            exe,
            "--license",
            "--copyright",
            "--processes",
            str(processes),
            "--json-pp",
            str(report),
            "--quiet",
            "--timeout",
            str(timeout),
        ]
        for pattern in ignores or []:
            cmd += ["--ignore", pattern]
        cmd += targets
        try:
            proc = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=3600)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GateError(f"scancode run failed: {exc}") from exc
        if not report.exists():
            raise GateError(
                f"scancode produced no report (exit {proc.returncode}): "
                f"{(proc.stderr or proc.stdout or '').strip()[:300]!r}"
            )
        try:
            data = json.loads(report.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise GateError(f"scancode report unparsable: {exc}") from exc
        if save_report is not None:
            save_report.parent.mkdir(parents=True, exist_ok=True)
            save_report.write_text(
                json.dumps(data, ensure_ascii=False), encoding="utf-8"
            )
        return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="*", help="paths to scan")
    parser.add_argument("--scancode", help="explicit scancode executable path")
    parser.add_argument("--allowlist", type=Path, help="exemption JSON array")
    parser.add_argument(
        "--from-json", type=Path, help="evaluate an existing ScanCode JSON report"
    )
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument(
        "--all-tracked", action="store_true",
        help="scan every git-tracked file under --repo-root (no targets)",
    )
    parser.add_argument(
        "--repo-root", type=Path, default=Path("."),
        help="git worktree root for --all-tracked (default: cwd)",
    )
    parser.add_argument(
        "--processes", type=int, default=1,
        help="ScanCode worker processes (default 1: low-load hosts)",
    )
    parser.add_argument(
        "--timeout", type=int, default=30,
        help="per-file ScanCode timeout seconds (default 30)",
    )
    parser.add_argument(
        "--ignore", action="append", default=[],
        help="ScanCode --ignore glob (repeatable; binaries/generated files)",
    )
    parser.add_argument(
        "--save-report", type=Path,
        help="also write the raw ScanCode JSON report to this path",
    )
    args = parser.parse_args(argv)
    if args.processes < 1:
        parser.error("--processes must be >= 1")
    if args.timeout < 1:
        parser.error("--timeout must be >= 1")
    if args.all_tracked and args.targets:
        parser.error("--all-tracked takes no positional targets")
    if args.all_tracked and args.from_json:
        parser.error("--all-tracked conflicts with --from-json")

    try:
        allowlist = load_allowlist(args.allowlist)
        if args.from_json:
            try:
                data = json.loads(args.from_json.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise GateError(f"report unreadable: {args.from_json}: {exc}") from exc
            version = "from-json"
        else:
            if args.all_tracked:
                targets = tracked_targets(args.repo_root)
            elif args.targets:
                targets = args.targets
            else:
                parser.error(
                    "targets required unless --from-json/--all-tracked is given"
                )
            exe = find_scancode(args.scancode)
            version = check_version(exe)
            data = run_scancode(
                exe,
                targets,
                processes=args.processes,
                timeout=args.timeout,
                ignores=args.ignore,
                save_report=args.save_report,
            )
        findings = parse_scancode_json(data)
        result = evaluate(findings, allowlist)
        scan_errors = collect_scan_errors(data)
    except GateError as exc:
        print(f"scancode_gate: ERROR {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(
            json.dumps(
                {
                    "tool": "scancode-toolkit",
                    "version": version,
                    "pin": SCANCODE_PIN,
                    "files_with_licenses": len({f["path"] for f in findings}),
                    "block": result["block"],
                    "warn": result["warn"],
                    "exempt": result["exempt"],
                    "scan_errors": scan_errors,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for level in ("block", "warn", "exempt"):
            for finding in result[level]:
                print(f"{level.upper()} {finding['path']}: {finding['license']}")
        print(
            f"scancode_gate: version={version} pin={SCANCODE_PIN} "
            f"block={len(result['block'])} warn={len(result['warn'])} "
            f"exempt={len(result['exempt'])} scan_errors={len(scan_errors)}"
        )
    if result["block"] and not args.report_only:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
