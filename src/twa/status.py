"""安卓 App（TWA）状态自查（大升级第二季 V3）。

回答三件事，必须件件有据、不许假报：

* PWA 底子齐不齐——直接读默认入口实际在服务的 ui2 工作台目录
  （ui2 为唯一前端权威；旧 console 只作回滚回落）里的
  ``manifest.webmanifest`` 与图标文件（TWA 复用的就是这套资产）。
* 打包套件到哪一步——读源码树 ``packaging/twa/`` 的配置文件：
  host 填了真实地址没有、assetlinks 指纹回填了没有。安装包（payload）
  里不带 ``packaging/``，此时如实报「套件在源码里」，指引照样给全。
* 还差什么——把缺口翻成人话步骤（HTTPS 入口 / 指纹部署 / 在 Windows
  上跑一键脚本），与 ``packaging/twa/README.md`` 同口径。

本模块只读文件、只解析 JSON，不联网、不生成任何密钥。

就绪判定（manifest display 与必备图标匹配、host/指纹占位裁定、
next_steps 选择序、ready_to_build）唯一权威是 TS 核心
``sidecar/src/twa-status.ts``（IPC ``twa.status``，双引擎
第五十一批 A 真移植，旧 Python 判定已删）；本模块只做文件
读取/JSON 解析/存在性与标记提取，并按 verdict kind 本地回填
人话文案。host 值、指纹值、包名、文件路径、密钥材料不进 IPC。
核心不可用即抛错 fail-closed，不编造就绪结论（聊天工具面
如实报 failed）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

#: 占位值的识别标记：host 还是 *.example.com、指纹还是 REPLACE_*，都算没填。
#: 标记存在性在此提取，是否算配好由 TS 核心裁定。
_PLACEHOLDER_MARKERS = ("example.com", "REPLACE")


def _judge(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    from src.dual_engine.twa_status import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


def inspect_pwa(console_dir: Optional[Path]) -> Dict[str, Any]:
    """检查一个 console 目录的 PWA 就绪度（manifest 合法 + 图标文件在位）。"""
    result: Dict[str, Any] = {
        "ready": False,
        "console_dir": str(console_dir) if console_dir else "",
        "name": "",
        "display": "",
        "theme_color": "",
        "icons_ok": False,
        "missing": [],
    }
    icons: List[Dict[str, Any]] = []
    icon_srcs: List[Any] = []
    parse_error = ""
    if console_dir is None:
        state = "no_dir"
    elif not (console_dir / "manifest.webmanifest").is_file():
        state = "no_manifest"
    else:
        try:
            manifest = json.loads(
                (console_dir / "manifest.webmanifest").read_text(
                    encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - 解析失败如实报，不编
            state = "parse_error"
            parse_error = str(exc)
        else:
            state = "ok"
            result["name"] = str(manifest.get("name") or "")
            result["display"] = str(manifest.get("display") or "")
            result["theme_color"] = str(manifest.get("theme_color") or "")
            for icon in manifest.get("icons") or []:
                src = icon.get("src")
                icon_srcs.append(src)
                icons.append({
                    "sizes": icon.get("sizes")
                    if isinstance(icon.get("sizes"), str) else None,
                    "purpose": str(icon.get("purpose") or ""),
                    "file_present": (
                        console_dir / str(src or "").lstrip("/")
                    ).is_file(),
                })
    verdict = _judge("inspect_pwa", {
        "manifest_state": state,
        "display": result["display"],
        "icons": icons,
    })
    for item in verdict["missing"]:
        kind = item["kind"]
        if kind == "no_dir":
            result["missing"].append("找不到正在服务的 console 目录")
        elif kind == "no_manifest":
            result["missing"].append("console 目录里没有 manifest.webmanifest")
        elif kind == "parse_error":
            result["missing"].append(
                f"manifest.webmanifest 解析失败：{parse_error}")
        elif kind == "display_not_standalone":
            result["missing"].append("manifest 的 display 不是 standalone")
        elif kind == "icon_entry_missing":
            result["missing"].append(
                f"manifest 缺 {item['sizes']} {item['purpose']} 图标条目")
        elif kind == "icon_file_missing":
            result["missing"].append(
                f"图标文件不在位：{icon_srcs[item['icon_index']]}")
    result["icons_ok"] = bool(verdict["icons_ok"])
    result["ready"] = bool(verdict["ready"])
    return result


def inspect_kit(kit_dir: Path) -> Dict[str, Any]:
    """检查 packaging/twa 打包套件：文件在位、host/指纹是否还是占位。"""
    result: Dict[str, Any] = {
        "present": kit_dir.is_dir(),
        "kit_dir": str(kit_dir),
        "package_id": "",
        "host": "",
        "host_configured": False,
        "assetlinks_filled": False,
        "build_script_present": False,
        "guide_present": False,
        "keystore_present": False,
    }
    facts: Dict[str, Any] = {
        "present": result["present"],
        "build_script_present": False,
        "guide_present": False,
        "keystore_present": False,
        "host_nonempty": False,
        "host_has_example_marker": False,
        "host_has_replace_marker": False,
        "fingerprint_count": 0,
        "fingerprint_placeholder_count": 0,
    }
    if result["present"]:
        facts["build_script_present"] = (kit_dir / "build-twa.ps1").is_file()
        facts["guide_present"] = (kit_dir / "README.md").is_file()
        #: keystore 正常情况下只该出现在 Hughes 的 Windows 打包机上；
        #: 源码树里出现 = 有误入库风险，状态里如实标红（见 next_steps）。
        facts["keystore_present"] = any(kit_dir.glob("*.keystore")) or any(
            kit_dir.glob("*.jks")
        )
        twa_manifest = kit_dir / "twa-manifest.json"
        if twa_manifest.is_file():
            try:
                config = json.loads(twa_manifest.read_text(encoding="utf-8"))
                result["package_id"] = str(config.get("packageId") or "")
                result["host"] = str(config.get("host") or "")
            except Exception:  # noqa: BLE001 - 坏配置按没配好处理
                pass
        facts["host_nonempty"] = bool(result["host"])
        facts["host_has_example_marker"] = (
            _PLACEHOLDER_MARKERS[0] in result["host"])
        facts["host_has_replace_marker"] = (
            _PLACEHOLDER_MARKERS[1] in result["host"])
        assetlinks = kit_dir / "assetlinks.json"
        if assetlinks.is_file():
            try:
                links = json.loads(assetlinks.read_text(encoding="utf-8"))
                fingerprints: List[str] = []
                for item in links if isinstance(links, list) else []:
                    target = item.get("target") or {}
                    fingerprints.extend(
                        target.get("sha256_cert_fingerprints") or [])
                facts["fingerprint_count"] = len(fingerprints)
                facts["fingerprint_placeholder_count"] = sum(
                    1 for fp in fingerprints
                    if any(marker in str(fp)
                           for marker in _PLACEHOLDER_MARKERS)
                )
            except Exception:  # noqa: BLE001
                pass
    verdict = _judge("inspect_kit", facts)
    result["present"] = bool(verdict["present"])
    result["host_configured"] = bool(verdict["host_configured"])
    result["assetlinks_filled"] = bool(verdict["assetlinks_filled"])
    result["build_script_present"] = bool(verdict["build_script_present"])
    result["guide_present"] = bool(verdict["guide_present"])
    result["keystore_present"] = bool(verdict["keystore_present"])
    return result


def twa_status() -> Dict[str, Any]:
    """汇总状态：PWA 就绪度 + 套件进度 + 人话下一步。与聊天工具同口径。"""
    from src.gateway.console_static import resolve_console_dist, resolve_ui2_dir

    # 默认入口是 ui2：PWA 底子按 ui2 实测；ui2 缺失时才回落旧 console
    # 回滚面并如实标注来源（退役删除批移除回落，见
    # docs/console-retirement-20261219.md）。
    ui2_dir = resolve_ui2_dir()
    pwa = inspect_pwa(ui2_dir if ui2_dir is not None else resolve_console_dist())
    pwa["source"] = "ui2" if ui2_dir is not None else "console"
    app_root = Path(__file__).resolve().parents[2]
    kit = inspect_kit(app_root / "packaging" / "twa")

    verdict = _judge("summarize", {
        "pwa_ready": pwa["ready"],
        "kit_present": kit["present"],
        "host_configured": kit["host_configured"],
        "keystore_present": kit["keystore_present"],
        "assetlinks_filled": kit["assetlinks_filled"],
    })
    step_texts = {
        "pwa_not_ready": (
            "先修 PWA 底子：" + "；".join(pwa["missing"] or ["console 未就绪"])
        ),
        "kit_absent": (
            "打包套件在源码仓库的 packaging/twa/ 里（安装包不带它）："
            "从源码里把整个 twa 文件夹复制到 Windows 电脑再往下走"
        ),
        "host_unconfigured": (
            "给贾维斯准备一个 HTTPS 入口（推荐 Tailscale Serve），"
            "把 twa-manifest.json 里的 host 与 webManifestUrl 改成真实地址"
        ),
        "keystore_warning": (
            "警告：套件目录里发现了签名密钥文件——它不该出现在源码树里，"
            "请立刻移走单独保管，并确认没有提交进仓库"
        ),
        "assetlinks_unfilled": (
            "在 Windows 上跑 build-twa.ps1 打包后，按 README 第 5 步取签名"
            "SHA-256 指纹、回填 assetlinks.json 并部署到站点 /.well-known/ 下"
        ),
        "ready": "配置已齐：在 Windows 上跑 build-twa.ps1 即可出安装包",
    }
    steps = [step_texts[kind] for kind in verdict["step_kinds"]]
    return {
        "pwa": pwa,
        "kit": kit,
        "ready_to_build": bool(verdict["ready_to_build"]),
        "next_steps": steps,
        "guide": (
            "完整步骤在源码 packaging/twa/README.md：HTTPS 入口 → 改两处地址 → "
            "一键打包 → 备份签名密钥 → 回填指纹部署 assetlinks → 真机验收。"
            "真机出包与安装属真机待验，本状态只报配置与文件事实。"
        ),
    }
