#!/usr/bin/env python3
"""依赖许可证清单生成 + 漂移检查（E21，与 E26 SBOM 对齐）。

三方对齐口径（与 scripts/generate_sbom.py 同一主锁源）：
- 主锁源 requirements.txt（uv pip compile 锁定）：清单逐项来自它；
- 许可证登记 oss-registry.yaml：按分发名查 license/risk，未登记标
  ``UNREGISTERED``（不编造许可证）；
- SBOM docs/compliance/sbom-cyclonedx.json：组件集 = 清单 + 7 个 native
  组件（generate_sbom.py NATIVE_COMPONENTS：lxml 静态链入 5 + runtime
  cpython/bzip2）+ 五家上游移植模块（generate_sbom.py ported-components
  步从 src/integrations/<family>/SBOM-<family>.json 合入，许可证/NOTICE
  以各家 LICENSE.txt / THIRD_PARTY_NOTICES.md 为准）+ dual-engine 组件
  （generate_sbom.py dual-engine 步从 compliance/DUAL-ENGINE-SBOM.json
  合入 sbom_action=append 项：Node runtime、sidecar 与五家 dual-engine
  移植；cpython 为 already_registered_native 不重复计）+ frontend 组件
  （generate_sbom.py FRONTEND_COMPONENTS：工作台 bundle 的 npm 包，
  cyclonedx-py 从 requirements 看不见；该表与 oss-registry.yaml
  category=frontend 登记交叉核对，是前端 SBOM 口径的单一真相）
  + dev-gate 组件（generate_sbom.py DEV_GATE_COMPONENTS）
  + trimmed 组件（generate_sbom.py TRIMMED_COMPONENTS：--no-deps
  裁剪式随包引擎 headroom-ai，不在 requirements 声明面）
  + oss-face 组件（generate_sbom.py OSS_FACE_COMPONENTS：逐面换开源
  npm 预置/可选 extra/CI 门禁二进制，2026-12-31 配套线补登记后
  本脚本同读该真相表，CI#458 shard9 14 项误报漂移根因），
  多/少/版本不符即漂移（--check exit 1）。
- ci-npm 清单（packaging/ci-npm-*/package.json+package-lock.json，
  CI-only 锁定安装）：清单 JSON/MD 带 ``ci_npm_manifests`` 段
  （直达依赖名/版/许可证/锁内包数，真相源 generate_sbom.py
  ci_npm_direct_deps 同读 manifests+locks）；items/count 口径仍为
  requirements 锁定包，ci-npm 直达依赖已在 SBOM oss-face 登记
  （scope=excluded），不重复计入 items。manifest 改版未再生
  清单即漂移（merge-gate CI 53307939206 防复发）。

口径差根因（2026-12-22 tier1 合入后 CI S片）：generate_sbom 新增
trimmed 类别（headroom-ai）并重生 SBOM，本脚本漂移口径未同步，
守卫把 headroom-ai 误报为「不在任何登记」。修法同 frontend：
本脚本读同一真相表（不复制名单）。

口径差根因（2026-12-20 be-add2 分片 C 修）：generate_sbom 于
backend-five21 新增 frontend 类别（13 项），本脚本的漂移口径
未同步跟上，守卫把 13 个前端组件误报为「不在任何登记」基线
红。修法是本脚本读同一真相表（不复制名单、不手改生成物）。

用法（仓库根）：
    python scripts/license_inventory.py           # 生成 compliance/LICENSE-INVENTORY.{md,json}
    python scripts/license_inventory.py --check   # 核对清单/SBOM/锁定依赖一致，漂移 exit 1

商标与用户协议最终文字等 Hughes/法务（W11）；本脚本只管许可证清单。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src.common.atomic_write import atomic_write_text  # noqa: E402
from src.common.license_value import (  # noqa: E402
    exact_text,
    judged_inventory_drift,
    judged_sbom_components,
)
REQUIREMENTS = REPO_ROOT / "requirements.txt"
REGISTRY = REPO_ROOT / "oss-registry.yaml"
SBOM = REPO_ROOT / "docs" / "compliance" / "sbom-cyclonedx.json"
OUT_MD = REPO_ROOT / "compliance" / "LICENSE-INVENTORY.md"
OUT_JSON = REPO_ROOT / "compliance" / "LICENSE-INVENTORY.json"

_PIN = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;]+)")

#: SBOM 中不来自 requirements 钉的 native 组件（与 generate_sbom.py
#: NATIVE_COMPONENTS 同表同版；改那边必须同步这里，漂移检查会红）。
NATIVE_COMPONENTS = {
    "libiconv": "1.17.1",
    "libxml2": "2.11.9",
    "libxslt": "1.1.45",
    "libexslt": "0.8.25",
    "zlib": "1.3.2",
    "cpython": "3.12.14",
    "bzip2": "1.0.8",
    # restic 官方单 exe 随包（generate_sbom.py NATIVE_COMPONENTS 第 8 项，
    # BSD-2-Clause；2026-12-21 CI D1 补登记，此前 --check 恒报漂移）。
    "restic": "0.20.0",
}

#: SBOM 中不来自 requirements 钉的 dev 门禁组件（与 generate_sbom.py
#: DEV_GATE_COMPONENTS 同表同版；pyproject dev extra，只进合并门
#: scripts/security_gate.py，SBOM scope=excluded 不随包分发，改那边
#: 必须同步这里，漂移检查会红）。
DEV_GATE_COMPONENTS = {
    "bandit": "1.9.4",
    "pip-audit": "2.10.1",
}

#: SBOM 中不来自 requirements 钉的 frontend 组件（与 generate_sbom.py
#: FRONTEND_COMPONENTS 同表同版；此前本脚本未登记该类，--check 对 13 个
#: frontend 组件恒报漂移，2026-12-20 P0-5 分片A 补齐同口径）。
FRONTEND_COMPONENTS = {
    "@tanstack/react-virtual": "3.15.4",
    "@tanstack/virtual-core": "3.22.2",
    "anser": "2.4.0",
    "react-markdown": "10.1.0",
    "remark-gfm": "4.0.1",
    "lowlight": "3.3.0",
    "hast-util-to-jsx-runtime": "2.3.7",
    "highlight.js": "11.11.2",
    "@fullcalendar/core": "6.1.15",
    "@fullcalendar/daygrid": "6.1.15",
    "@fullcalendar/list": "6.1.15",
    "@fullcalendar/react": "6.1.15",
    "@tanstack/react-table": "8.21.3",
    "@tanstack/table-core": "8.21.3",
    # three 3D 引擎（generate_sbom.py FRONTEND_COMPONENTS 第 14 项，
    # MIT，oss-registry category=frontend 同版；2026-12-21 CI D1 补登记）。
    "three": "0.187.0",
}


#: 五家上游移植登记（与 generate_sbom.py PORTED_UPSTREAM_FAMILIES 同表；
#: 每家 src/integrations/<family>/SBOM-<family>.json 是真相源，根 SBOM
#: 的 ported 组件由此合入，本检查按同一真相源核对，不另维护名单）。
PORTED_UPSTREAM_FAMILIES = (
    "hermes", "paperclip", "openclaw", "rakazo", "openmausbot",
)


def ported_components(root: Path = REPO_ROOT) -> Dict[str, str]:
    """移植模块名（``<family>/<stem>``，归一同 parse_sbom）-> 上游 commit。"""
    components: Dict[str, str] = {}
    for family in PORTED_UPSTREAM_FAMILIES:
        path = root / "src" / "integrations" / family / f"SBOM-{family}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        commit = str(data["upstream"]["commit"])
        for module in data["modules"]:
            stem = str(module.get("component_name")
                       or Path(str(module["jarvis_path"])).stem)
            components[_norm(f"{family}/{stem}")] = commit
    return components


#: dual-engine 登记（与 generate_sbom.py DUAL_ENGINE_SBOM 同一真相源；
#: sbom_action=append 项合入根 SBOM，already_registered_native 的
#: cpython 已在 NATIVE_COMPONENTS，不重复计）。
DUAL_ENGINE_SBOM = REPO_ROOT / "compliance" / "DUAL-ENGINE-SBOM.json"


def dual_engine_components(root: Path = REPO_ROOT) -> Dict[str, str]:
    """dual-engine 组件名（归一同 parse_sbom）-> 登记版本。"""
    path = root / "compliance" / "DUAL-ENGINE-SBOM.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("status") != "bundled":
        raise ValueError(
            "compliance/DUAL-ENGINE-SBOM.json status must be 'bundled', "
            f"got {data.get('status')!r}")
    components: Dict[str, str] = {}
    for entry in data.get("components") or []:
        if str(entry.get("sbom_action") or "") != "append":
            continue
        name = str(entry.get("sbom_component_name") or "")
        version = str(entry.get("version") or "")
        if not name or not version:
            raise ValueError(f"dual-engine component lacks name/version: {entry!r}")
        components[_norm(name)] = version
    return components


def frontend_components(root: Path = REPO_ROOT) -> Dict[str, str]:
    """frontend 组件名（归一同 parse_sbom）-> 登记版本。

    真相源是 generate_sbom.py 的 FRONTEND_COMPONENTS 表（它与
    oss-registry.yaml category=frontend 登记在 generate_sbom
    verify 里交叉核对）；本脚本直接导入该表读同一份名单，
    不复制、不另维护第二账本。表形状变更会在这里 loud fail。
    """
    module = _generate_sbom_module(root)
    components: Dict[str, str] = {}
    for entry in module.FRONTEND_COMPONENTS:
        name, version = str(entry[0]), str(entry[1])
        if not name or not version:
            raise ValueError(f"frontend component lacks name/version: {entry!r}")
        components[_norm(name)] = version
    return components


def _generate_sbom_module(root: Path):
    import importlib.util

    path = root / "scripts" / "generate_sbom.py"
    spec = importlib.util.spec_from_file_location("generate_sbom", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trimmed_components(root: Path = REPO_ROOT) -> Dict[str, str]:
    """trimmed 组件名（归一同 parse_sbom）-> 登记版本。

    真相源是 generate_sbom.py 的 TRIMMED_COMPONENTS 表（它与
    oss-registry.yaml category=context-compression 登记在
    generate_sbom verify 里交叉核对）；本脚本直接导入该表读
    同一份名单，不复制、不另维护第二账本。
    """
    module = _generate_sbom_module(root)
    components: Dict[str, str] = {}
    for entry in module.TRIMMED_COMPONENTS:
        name, version = str(entry[0]), str(entry[1])
        if not name or not version:
            raise ValueError(f"trimmed component lacks name/version: {entry!r}")
        components[_norm(name)] = version
    return components


def oss_face_components(root: Path = REPO_ROOT) -> Dict[str, str]:
    """oss-face 组件名（归一同 parse_sbom）-> 登记版本。

    真相源是 generate_sbom.py 的 OSS_FACE_COMPONENTS 表；本脚本
    直接导入该表读同一份名单，不复制、不另维护第二账本。
    """
    module = _generate_sbom_module(root)
    components: Dict[str, str] = {}
    for entry in module.OSS_FACE_COMPONENTS:
        name, version = str(entry[0]), str(entry[1])
        if not name or not version:
            raise ValueError(f"oss-face component lacks name/version: {entry!r}")
        components[_norm(name)] = version
    return components


def ci_npm_manifests(root: Path = REPO_ROOT) -> list:
    """ci-npm 清单直达依赖登记（真相源 generate_sbom 同读 locks）。

    只取清单段需要的字段；表形状变更会在这里 loud fail。
    """
    module = _generate_sbom_module(root)
    manifests = []
    for dep in module.ci_npm_direct_deps(root):
        manifests.append({
            "manifest": dep["manifest"],
            "lock": dep["lock"],
            "name": dep["name"],
            "version": dep["version"],
            "license": dep["license"],
            "locked_packages": dep["locked_packages"],
        })
    return manifests


def _norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def parse_requirements(path: Path = REQUIREMENTS) -> Dict[str, str]:
    pins: Dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _PIN.match(line.strip())
        if match:
            name = _norm(match.group(1))
            if name in pins:
                raise ValueError("requirements has a duplicate pin")
            pins[name] = match.group(2)
    return pins


def parse_registry(path: Path = REGISTRY) -> Dict[str, Dict[str, Any]]:
    """解析 oss-registry.yaml 的 components（name/license/risk）。"""
    entries: Dict[str, Dict[str, Any]] = {}
    current: Dict[str, Any] | None = None
    in_components = False
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("components:"):
            in_components = True
            section = "components"
            continue
        if line.startswith("non_python_components:"):
            section = "non_python_components"
            continue
        if not in_components:
            continue
        name_match = re.match(r"^\s*-\s+name:\s*(.+?)\s*$", line)
        if name_match:
            current = {"name": name_match.group(1).strip("'\"")}
            key = _norm(current["name"])
            if key in entries:
                # 跨段同名（caldav 双登记）：components 段是 pip 清单
                # 权威，后段不得覆盖其 license/risk；同段重复仍拒绝。
                if entries[key].get("_section") == section:
                    raise ValueError(
                        "registry has a duplicate component name")
                current = None
                continue
            current["_section"] = section
            entries[key] = current
            continue
        field_match = re.match(r"^\s+(license|risk):\s*(.+?)\s*$", line)
        if field_match and current is not None:
            if field_match.group(1) in current:
                raise ValueError("registry component has a duplicate field")
            current[field_match.group(1)] = field_match.group(2).strip("'\"")
    return entries


def parse_sbom(path: Path = SBOM) -> Dict[str, str]:
    return judged_sbom_components(
        json.loads(path.read_text(encoding="utf-8")))


def build_inventory(
    pins: Dict[str, str], registry: Dict[str, Dict[str, Any]],
    ci_npm: list | None = None,
) -> Dict[str, Any]:
    if ci_npm is None:
        ci_npm = ci_npm_manifests()
    items = []
    for name in sorted(pins):
        entry = registry.get(name) or {}
        license_text = exact_text(entry.get("license"), limit=4096)
        registered = bool(license_text) and license_text.lower() not in {
            "noassertion", "none", "false", "unknown",
            "unlicensed", "unregistered",
        }
        items.append(
            {
                "name": name,
                "version": pins[name],
                "license": license_text if registered else "UNREGISTERED",
                "risk": exact_text(entry.get("risk")) or "unknown",
                "registered": registered,
            }
        )
    return {
        "source": "requirements.txt (uv pip compile lock)",
        "registry": "oss-registry.yaml",
        "sbom": "docs/compliance/sbom-cyclonedx.json",
        "count": len(items),
        "unregistered": [i["name"] for i in items if not i["registered"]],
        "ci_npm_manifests": ci_npm,
        "items": items,
    }


def render_markdown(inventory: Dict[str, Any]) -> str:
    lines = [
        "# 依赖许可证清单（E21）",
        "",
        "> 由 `scripts/license_inventory.py` 生成，禁止手改。主锁源",
        "> `requirements.txt`，许可证登记 `oss-registry.yaml`，与 E26 SBOM",
        "> `docs/compliance/sbom-cyclonedx.json` 对齐；`--check` 查漂移。",
        f"> 共 {inventory['count']} 项，未登记 {len(inventory['unregistered'])} 项"
        "（标 UNREGISTERED，不编造许可证）。",
        "",
        "| 包 | 版本 | 许可证 | 风险 |",
        "|---|---|---|---|",
    ]
    for item in inventory["items"]:
        lines.append(
            f"| {item['name']} | {item['version']} | {item['license']} | {item['risk']} |"
        )
    ci_npm = inventory.get("ci_npm_manifests") or []
    if ci_npm:
        lines += [
            "",
            "## CI-only npm 锁定清单（packaging/ci-npm-*）",
            "",
            "> 直达依赖已在 SBOM 以 scope=excluded 登记，不计入上表"
            " count；锁内传递包的许可证/integrity 以各 package-lock.json 为准。",
            "",
            "| 清单 | 直达依赖 | 版本 | 许可证 | 锁内包数 |",
            "|---|---|---|---|---|",
        ]
        for dep in ci_npm:
            lines.append(
                f"| {dep['manifest']} | {dep['name']} | {dep['version']} "
                f"| {dep['license']} | {dep['locked_packages']} |"
            )
    return "\n".join(lines) + "\n"


def check_drift(
    pins: Dict[str, str],
    sbom: Dict[str, str],
    inventory: Dict[str, Any] | None = None,
    ported: Dict[str, str] | None = None,
    dual: Dict[str, str] | None = None,
    frontend: Dict[str, str] | None = None,
    dev_gate: Dict[str, str] | None = None,
    trimmed: Dict[str, str] | None = None,
    oss_face: Dict[str, str] | None = None,
    registry: Dict[str, Dict[str, Any]] | None = None,
    ci_npm: list | None = None,
) -> list[str]:
    """返回漂移说明列表；空 = 一致。

    ``ported=None`` 时按真相源（各家 SBOM-<family>.json）读移植模块，
    ``dual=None`` 时按真相源（compliance/DUAL-ENGINE-SBOM.json）读
    dual-engine 组件，``frontend=None`` 时按真相源
    （generate_sbom.py FRONTEND_COMPONENTS）读 frontend 组件，
    ``dev_gate`` 默认同表登记，``trimmed=None`` 时按真相源
    （generate_sbom.py TRIMMED_COMPONENTS）读 trimmed 组件，
    ``oss_face=None`` 时按真相源（generate_sbom.py
    OSS_FACE_COMPONENTS）读 oss-face 组件；
    合成测试可显式传
    ``ported={}``/``dual={}``/``frontend={}``/``dev_gate={}``/
    ``trimmed={}``/``oss_face={}`` 只核 pip/native 口径。
    """
    if ported is None:
        ported = ported_components()
    if dual is None:
        dual = dual_engine_components()
    if frontend is None:
        frontend = frontend_components()
    if dev_gate is None:
        dev_gate = dict(DEV_GATE_COMPONENTS)
    if trimmed is None:
        trimmed = trimmed_components()
    if oss_face is None:
        oss_face = oss_face_components()
    drift: list[str] = []
    for name in sorted(set(pins) - set(sbom)):
        drift.append(f"锁定依赖 {name}=={pins[name]} 不在 SBOM")
    for name in sorted(
        set(sbom) - set(pins) - set(NATIVE_COMPONENTS) - set(ported) - set(dual)
        - set(frontend) - set(dev_gate) - set(trimmed) - set(oss_face)
    ):
        drift.append(
            f"SBOM 组件 {name}=={sbom[name]} "
            "不在锁定依赖/native/移植登记/dual-engine/frontend/dev-gate/trimmed/oss-face 登记"
        )
    for label, table in (("frontend", frontend), ("dev-gate", dev_gate),
                         ("trimmed", trimmed), ("oss-face", oss_face)):
        for name in sorted(set(table) - set(sbom)):
            drift.append(f"{label} 组件 {name}=={table[name]} 不在 SBOM")
        for name in sorted(set(table) & set(sbom)):
            if table[name] != sbom[name]:
                drift.append(
                    f"{label} 版本漂移 {name}: 登记 {table[name]} "
                    f"vs SBOM {sbom[name]}"
                )
    for name in sorted(set(ported) - set(sbom)):
        drift.append(f"移植模块 {name}=={ported[name]} 不在 SBOM")
    for name in sorted(set(ported) & set(sbom)):
        if ported[name] != sbom[name]:
            drift.append(
                f"移植模块版本漂移 {name}: 登记 {ported[name]} vs SBOM {sbom[name]}"
            )
    for name in sorted(set(dual) - set(sbom)):
        drift.append(f"dual-engine 组件 {name}=={dual[name]} 不在 SBOM")
    for name in sorted(set(dual) & set(sbom)):
        if dual[name] != sbom[name]:
            drift.append(
                f"dual-engine 版本漂移 {name}: 登记 {dual[name]} vs SBOM {sbom[name]}"
            )
    for name in sorted(set(NATIVE_COMPONENTS) - set(sbom)):
        drift.append(f"native 组件 {name}=={NATIVE_COMPONENTS[name]} 不在 SBOM")
    for name in sorted(set(NATIVE_COMPONENTS) & set(sbom)):
        if NATIVE_COMPONENTS[name] != sbom[name]:
            drift.append(
                f"native 版本漂移 {name}: 登记 {NATIVE_COMPONENTS[name]} vs SBOM {sbom[name]}"
            )
    for name in sorted(set(pins) & set(sbom)):
        if pins[name] != sbom[name]:
            drift.append(f"版本漂移 {name}: 锁定 {pins[name]} vs SBOM {sbom[name]}")
    if inventory is not None:
        drift.extend(judged_inventory_drift(inventory, pins, registry))
        if ci_npm is None:
            ci_npm = ci_npm_manifests()
        if inventory.get("ci_npm_manifests") != ci_npm:
            drift.append(
                "清单文件 ci_npm_manifests 与 packaging/ci-npm-* "
                "manifests+locks 不一致（重新生成清单）")
    return drift


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只核对漂移")
    args = parser.parse_args(argv)
    try:
        pins = parse_requirements()
        registry = parse_registry()
    except (OSError, ValueError) as exc:
        print(f"许可证清单不可判定：{type(exc).__name__}")
        return 1
    inventory = build_inventory(pins, registry)
    if args.check:
        try:
            sbom = parse_sbom()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"许可证清单不可判定：{type(exc).__name__}")
            return 1
        committed = None
        if OUT_JSON.exists():
            try:
                committed = json.loads(OUT_JSON.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                print("许可证清单漂移：\n - 清单文件不可解析（重新生成清单）")
                return 1
        drift = check_drift(pins, sbom, committed, registry=registry)
        if drift:
            print("许可证清单漂移：")
            for line in drift:
                print(" -", line)
            return 1
        print(
            f"清单一致：{len(pins)} 项锁定依赖 + {len(NATIVE_COMPONENTS)} native"
            f" + {len(ported_components())} 移植模块"
            f" + {len(dual_engine_components())} dual-engine 组件"
            f" + {len(frontend_components())} frontend 组件"
            f" + {len(DEV_GATE_COMPONENTS)} dev-gate 组件"
            f" + {len(trimmed_components())} trimmed 组件"
            f" + {len(oss_face_components())} oss-face 组件"
            f"（含 {len(ci_npm_manifests())} ci-npm 直达依赖）"
            f" = SBOM 组件，清单文件一致；"
            f"未登记 {len(inventory['unregistered'])} 项"
        )
        return 0
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(OUT_MD, render_markdown(inventory))
    atomic_write_text(
        OUT_JSON,
        json.dumps(inventory, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    )
    print(
        f"已生成 {OUT_MD.relative_to(REPO_ROOT)} 与 {OUT_JSON.relative_to(REPO_ROOT)}"
        f"（{inventory['count']} 项，未登记 {len(inventory['unregistered'])} 项）"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
