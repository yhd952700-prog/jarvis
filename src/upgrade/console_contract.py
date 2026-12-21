"""前后端契约签章与校验适配层：判定唯一权威在 TS 核心。

升级只替换后端、却把旧前端留在安装目录里，服务照样健康，但浏览器加载的是
旧界面。这种缺陷不会让 ``/v1/health`` 变红，所以必须单独设卡：安装树带
一份签章（主址 ``frontend-contract.json``，旧址
``console/console-contract.json`` 为过渡镜像、两处在位必须逐字节一致），
打包端生成，安装端在落盘前与落盘后校验，运行服务的 ``/v1/health``
``api_contract`` 必须与签章相同。纯开发/仓库布局不受此门禁约束，但仍
记录 ``not_applicable``。

判定（build_stamp 双面 present-only 签章选择与两面皆空拒绝、
verify_console_set 判定序、verify_health、verify_installed 适用性、
verify_package/files_under 条目选择）已真移植到
``sidecar/src/console-contract.ts``（Paperclip MIT validator 判定形式，
目录级许可核见 sidecar/NOTICE.md），Python 判定已删除。本模块只做
文件/ZIP IO、SHA256 指纹、ast 后端声明提取、签章解析与文案本地回填，
经 ``src/dual_engine/console_contract.py`` 调 TS 核心；只进 typed facts
（在位/相等/匹配布尔与条目 kind 枚举），路径、指纹、契约版本、发布
版本、签章原文不进 IPC。核心不可用时抛 FrontendContractError
fail-closed，绝不编造前后端一致结论，升级/自检据此拒绝。
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.dual_engine import console_contract as _contract
from src.dual_engine.computer import ComputerContractError

from .errors import UpgradeError

CONTRACT_SCHEMA = "jarvis.console-contract/1"
#: 过渡镜像址（旧校验器只认此处）；删除批随 console 树一并退役。
CONTRACT_RELPATH = "console/console-contract.json"
#: 签章主址（app 根，不进任一前端树、不被静态服务）。
FRONTEND_CONTRACT_RELPATH = "frontend-contract.json"
INDEX_RELPATH = "console/index.html"
UI2_INDEX_RELPATH = "ui2-workbench/index.html"
BACKEND_SOURCE_RELPATH = "src/gateway/contract.py"
_CONTRACT_ASSIGN = re.compile(
    r"""API_CONTRACT_VERSION\s*(?::\s*str\s*)?=\s*["']([^"']+)["']"""
)


class FrontendContractError(UpgradeError):
    """前端与后端不匹配，或包内缺少控制台产物。"""


def _call(method: str, params: Mapping[str, Any]) -> dict[str, Any]:
    try:
        verdict = _contract.default_client().call(
            method, _contract.GLOBAL_SPACE, params)
    except ComputerContractError as exc:
        raise FrontendContractError(
            f"前后端契约判定核心不可用，已拒绝继续：{exc}") from exc
    if not isinstance(verdict, dict) or "code" not in verdict:
        raise FrontendContractError(
            "前后端契约判定核心返回无效，已拒绝继续。")
    return verdict


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _select_files(
    mapping: Mapping[str, bytes],
) -> tuple[dict[str, bytes], dict[str, bytes]]:
    items = [(rel.replace("\\", "/"), data) for rel, data in mapping.items()]
    verdict = _call("files_select", {"entries": [
        {
            "stamp": rel in (CONTRACT_RELPATH, FRONTEND_CONTRACT_RELPATH),
            "console_prefix": rel.startswith("console/"),
            "ui2_prefix": rel.startswith("ui2-workbench/"),
        }
        for rel, _data in items
    ]})
    console = {items[i][0]: items[i][1] for i in verdict.get("console", [])}
    ui2 = {items[i][0]: items[i][1] for i in verdict.get("ui2", [])}
    return console, ui2


def console_files_under(mapping: Mapping[str, bytes]) -> dict[str, bytes]:
    """挑出 ``console/`` 下的文件，排除签章自身，键统一成 POSIX 相对路径。"""
    return _select_files(mapping)[0]


def ui2_files_under(mapping: Mapping[str, bytes]) -> dict[str, bytes]:
    """挑出 ``ui2-workbench/`` 下的文件，排除签章自身。"""
    return _select_files(mapping)[1]


def console_fingerprint(console_files: Mapping[str, bytes]) -> str:
    """对控制台文件集合做与顺序无关的稳定指纹。

    先按路径排序，再对每个文件写 ``路径 + 内容 SHA256``，最后整体再取一次
    SHA256。这样同一份构建产物无论在 ZIP 里还是解压到磁盘，指纹都一样。
    """
    digest = hashlib.sha256()
    for rel in sorted(console_files):
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256_bytes(console_files[rel]).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def read_backend_contract_from_source(source: str) -> str:
    """从 ``src/gateway/contract.py`` 源码里取 ``API_CONTRACT_VERSION``。

    用 ``ast`` 只用字面量赋值，不执行包里的代码；解析失败再退回正则，
    两次都失败就拒绝（不能默认放行）。
    """
    try:
        tree = ast.parse(source)
        for node in tree.body:
            targets = []
            if isinstance(node, ast.Assign):
                targets = node.targets
                value = node.value
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                targets = [node.target]
                value = node.value
            else:
                continue
            for target in targets:
                if isinstance(target, ast.Name) and target.id == "API_CONTRACT_VERSION":
                    literal = ast.literal_eval(value)
                    if isinstance(literal, str) and literal.strip():
                        return literal.strip()
    except (SyntaxError, ValueError):
        pass
    match = _CONTRACT_ASSIGN.search(source)
    if match:
        return match.group(1).strip()
    raise FrontendContractError(
        "无法从包内 src/gateway/contract.py 读取 API_CONTRACT_VERSION："
        "后端没有声明契约版本，无法判断前端是否匹配，已拒绝升级。"
    )


def build_stamp(
    console_files: Mapping[str, bytes],
    *,
    backend_contract: str,
    version: str,
    built_at: str | None = None,
    ui2_files: Mapping[str, bytes] | None = None,
) -> dict[str, Any]:
    """生成可直接写盘的签章内容（不含签章文件自身）。

    两面 present-only：传入哪面签哪面；两面皆空拒绝。旧校验器
    忽略 ui2_* 字段，console 在位时旧路径不变。
    """
    verdict = _call("build_stamp", {
        "console_present": bool(console_files),
        "ui2_present": bool(ui2_files),
    })
    if verdict["code"] != "ok":
        raise FrontendContractError(
            "控制台产物为空：升级包没有可用于校验的前端文件，已拒绝升级。"
        )
    stamp: dict[str, Any] = {
        "schema": CONTRACT_SCHEMA,
        "api_contract": str(backend_contract),
        "frontend_version": str(version),
        "built_at": built_at
        or datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    if verdict.get("sign_console"):
        stamp["console_fingerprint"] = console_fingerprint(console_files)
        stamp["console_files"] = len(console_files)
    if verdict.get("sign_ui2"):
        stamp["ui2_fingerprint"] = console_fingerprint(ui2_files or {})
        stamp["ui2_files"] = len(ui2_files or {})
    return stamp


def _count_fact(raw: Any, actual: int) -> tuple[bool, bool, Exception | None]:
    try:
        value = int(raw or 0)
    except (TypeError, ValueError) as exc:
        return False, False, exc
    return True, value == actual, None


def verify_console_set(
    all_files: Mapping[str, bytes],
    *,
    backend_contract: str | None = None,
    version: str | None = None,
    source: str = "升级包",
) -> dict[str, Any]:
    """校验一份「安装根整体文件集合」的前后端一致性。

    ``all_files`` 应包含前端面（``ui2-workbench/**`` 和/或
    ``console/**``）、签章与 ``src/gateway/contract.py``。
    返回值是签章内容，供写入 ledger 作为证据。
    """
    console_files, ui2_files = _select_files(all_files)
    raw_primary = all_files.get(FRONTEND_CONTRACT_RELPATH)
    raw_legacy = all_files.get(CONTRACT_RELPATH)
    raw_stamp = raw_primary if raw_primary is not None else raw_legacy
    stamp: Any = None
    parse_exc: Exception | None = None
    if raw_stamp is not None:
        try:
            stamp = json.loads(raw_stamp.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            parse_exc = exc
    stamp_dict: dict[str, Any] = stamp if isinstance(stamp, dict) else {}
    declared = str(stamp_dict.get("api_contract") or "").strip()
    backend_source = all_files.get(BACKEND_SOURCE_RELPATH)
    actual_backend: str | None = backend_contract
    extract_exc: FrontendContractError | None = None
    if backend_source is not None:
        try:
            actual_backend = read_backend_contract_from_source(
                backend_source.decode("utf-8", errors="replace"))
        except FrontendContractError as exc:
            extract_exc = exc
            actual_backend = None
    actual_console_fp = console_fingerprint(console_files)
    actual_ui2_fp = console_fingerprint(ui2_files)
    console_count = _count_fact(
        stamp_dict.get("console_files"), len(console_files))
    ui2_count = _count_fact(stamp_dict.get("ui2_files"), len(ui2_files))
    verdict = _call("verify_set", {
        "console_index_present": INDEX_RELPATH in all_files,
        "ui2_index_present": UI2_INDEX_RELPATH in all_files,
        "stamp_primary_present": raw_primary is not None,
        "stamp_legacy_present": raw_legacy is not None,
        "stamp_mirror_equal": raw_primary == raw_legacy,
        "stamp_parse_ok": parse_exc is None,
        "stamp_is_dict": isinstance(stamp, dict),
        "stamp_schema_match": stamp_dict.get("schema") == CONTRACT_SCHEMA,
        "backend_extract_ok": extract_exc is None,
        "backend_present": bool(actual_backend),
        "declared_eq_backend": declared == actual_backend,
        "console_files_present": bool(console_files),
        "console_declared": bool(stamp_dict.get("console_fingerprint")),
        "console_fingerprint_match":
            actual_console_fp == stamp_dict.get("console_fingerprint"),
        "console_count_parse_ok": console_count[0],
        "console_count_match": console_count[1],
        "ui2_files_present": bool(ui2_files),
        "ui2_declared": bool(stamp_dict.get("ui2_fingerprint")),
        "ui2_fingerprint_match":
            actual_ui2_fp == stamp_dict.get("ui2_fingerprint"),
        "ui2_count_parse_ok": ui2_count[0],
        "ui2_count_match": ui2_count[1],
        "version_given": version is not None,
        "version_match": str(stamp_dict.get("frontend_version") or "")
            == str(version),
    })
    code = verdict["code"]
    if code == "ok":
        return stamp_dict
    if code == "missing_index":
        raise FrontendContractError(
            f"{source}缺少控制台构建产物 {INDEX_RELPATH}（亦无 "
            f"{UI2_INDEX_RELPATH}）："
            "安装后界面会停留在旧版本（或直接空白），已拒绝继续。"
            "请用包含前端的安装树重新打包："
            "packaging/stage_payload.py → packaging/make_release.py --app-root。"
        )
    if code == "stamp_mirror_mismatch":
        raise FrontendContractError(
            f"{source}两处契约签章不一致（{FRONTEND_CONTRACT_RELPATH} ≠ "
            f"{CONTRACT_RELPATH}）：过渡镜像漂移，已拒绝继续。"
        )
    if code == "stamp_missing":
        raise FrontendContractError(
            f"{source}缺少前后端契约签章 {FRONTEND_CONTRACT_RELPATH}："
            "无法确认前端与后端属于同一次构建，已拒绝继续。"
        )
    if code == "stamp_unparseable":
        raise FrontendContractError(
            f"{source}的契约签章无法解析（{parse_exc}）：已拒绝继续。"
        ) from parse_exc
    if code == "stamp_schema":
        raise FrontendContractError(
            f"{source}的契约签章格式不正确（schema 必须是 {CONTRACT_SCHEMA}）：已拒绝继续。"
        )
    if code == "backend_unreadable" and extract_exc is not None:
        raise extract_exc
    if code == "backend_missing":
        raise FrontendContractError(
            f"{source}缺少后端契约声明（{BACKEND_SOURCE_RELPATH}）：已拒绝继续。"
        )
    if code == "contract_mismatch":
        raise FrontendContractError(
            f"前后端契约不一致：前端签章要求 API 契约 {declared!r}，"
            f"后端声明为 {actual_backend!r}。"
            "为避免界面与接口错配（例如旧界面调用新接口），已拒绝升级。"
        )
    if code == "console_missing_index":
        raise FrontendContractError(
            f"{source}缺少控制台构建产物 {INDEX_RELPATH}："
            "旧 console 在位却无入口，界面会空白，已拒绝继续。"
        )
    if code == "console_fingerprint":
        raise FrontendContractError(
            "控制台产物与契约签章不匹配"
            f"（签章 {stamp_dict.get('console_fingerprint')!r} ≠ 实际 {actual_console_fp!r}）。"
            "常见原因：旧前端被混进了新包，或打包后没有重新签章。已拒绝升级。"
        )
    if code == "console_count_invalid" and console_count[2] is not None:
        raise console_count[2]
    if code == "console_count":
        raise FrontendContractError(
            "控制台文件数量与契约签章不一致"
            f"（签章 {stamp_dict.get('console_files')} ≠ 实际 {len(console_files)}）。已拒绝升级。"
        )
    if code == "console_declared_absent":
        raise FrontendContractError(
            "契约签章声明了旧 console 指纹但包内无 console 文件："
            "前端面与签章不一致，已拒绝升级。"
        )
    if code == "ui2_missing_index":
        raise FrontendContractError(
            f"{source}缺少 ui2 构建产物 {UI2_INDEX_RELPATH}："
            "签章声明 ui2 面却无入口，界面会空白，已拒绝继续。"
        )
    if code == "ui2_fingerprint":
        raise FrontendContractError(
            "ui2 产物与契约签章不匹配"
            f"（签章 {stamp_dict.get('ui2_fingerprint')!r} ≠ 实际 {actual_ui2_fp!r}）。"
            "常见原因：旧 ui2 被混进了新包，或打包后没有重新签章。已拒绝升级。"
        )
    if code == "ui2_count_invalid" and ui2_count[2] is not None:
        raise ui2_count[2]
    if code == "ui2_count":
        raise FrontendContractError(
            "ui2 文件数量与契约签章不一致"
            f"（签章 {stamp_dict.get('ui2_files')} ≠ 实际 {len(ui2_files)}）。已拒绝升级。"
        )
    if code == "ui2_unsigned":
        raise FrontendContractError(
            "ui2 产物未签章（签章无 ui2 指纹）："
            "无法确认 ui2 与后端属于同一次构建，已拒绝升级。"
        )
    if code == "version_mismatch":
        raise FrontendContractError(
            "前端版本与本次发布版本不一致"
            f"（前端 {stamp_dict.get('frontend_version')!r} ≠ 发布 {version!r}）："
            "升级后界面不会更新，已拒绝升级。"
        )
    raise FrontendContractError(
        f"前后端契约判定返回未知结论 {code!r}，已拒绝继续。")


def verify_package(zip_file: Any, version: str) -> dict[str, Any]:
    """校验升级包（打开的 ``zipfile.ZipFile``）。"""
    names = list(zip_file.namelist())
    entries = []
    for name in names:
        normalized = name.replace("\\", "/")
        if normalized.startswith("console/"):
            kind = "console"
        elif normalized.startswith("ui2-workbench/"):
            kind = "ui2"
        elif normalized == BACKEND_SOURCE_RELPATH:
            kind = "backend"
        elif normalized == FRONTEND_CONTRACT_RELPATH:
            kind = "stamp"
        else:
            kind = "other"
        entries.append({"kind": kind, "is_dir": name.endswith("/")})
    verdict = _call("package_select", {"entries": entries})
    payload: dict[str, bytes] = {}
    for index in verdict.get("include", []):
        name = names[index]
        payload[name.replace("\\", "/")] = zip_file.read(name)
    return verify_console_set(payload, version=version, source="升级包")


def verify_installed(app_root: Path | str) -> tuple[bool, dict[str, Any], str]:
    """校验安装目录。返回 ``(是否适用, 签章, 说明)``。

    安装根既无 ``console/`` 也无 ``ui2-workbench/`` 时视为纯开发
    布局，不适用（返回 False），但调用方必须把
    ``not_applicable`` 记进 ledger，不能静默。
    """
    root = Path(app_root)
    verdict = _call("installed_applicable", {
        "console_dir_present": (root / "console").is_dir(),
        "ui2_dir_present": (root / "ui2-workbench").is_dir(),
    })
    if not verdict.get("applicable"):
        return False, {}, "安装根没有 console/ 与 ui2-workbench/（开发/便携布局），前后端契约门禁不适用"
    files: dict[str, bytes] = {}
    for tree in ("console", "ui2-workbench"):
        tree_dir = root / tree
        if tree_dir.is_dir():
            for path in tree_dir.rglob("*"):
                if path.is_file():
                    files[path.relative_to(root).as_posix()] = path.read_bytes()
    for rel in (FRONTEND_CONTRACT_RELPATH, BACKEND_SOURCE_RELPATH):
        target = root / rel
        if target.is_file():
            files[rel] = target.read_bytes()
    stamp = verify_console_set(files, source="安装目录")
    return True, stamp, ""


def verify_health_contract(
    stamp: Mapping[str, Any], health_body: Mapping[str, Any]
) -> None:
    """真实启动的服务必须在 /v1/health 上报告同一个 ``api_contract``。"""
    running = str(health_body.get("api_contract") or "").strip()
    expected = str(stamp.get("api_contract") or "").strip()
    verdict = _call("verify_health", {
        "running_present": bool(running),
        "running_eq_expected": running == expected,
    })
    code = verdict["code"]
    if code == "ok":
        return
    if code == "health_missing":
        raise FrontendContractError(
            "运行中的服务没有在 /v1/health 报告 api_contract："
            "无法确认前后端属于同一次构建，已拒绝放行。"
        )
    if code == "health_mismatch":
        raise FrontendContractError(
            f"运行中的后端契约 {running!r} 与安装目录前端签章 {expected!r} 不一致："
            "界面与接口可能错配，已拒绝放行。"
        )
    raise FrontendContractError(
        f"前后端契约判定返回未知结论 {code!r}，已拒绝放行。")
