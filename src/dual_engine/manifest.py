"""双引擎版本清单校验：Python / Node / sidecar 版本锁定与升级回滚门。

清单本体在 ``packaging/dual-engine-manifest.json``（安装清单，只加清单
不改安装器逻辑）；本模块是其唯一校验器。规则：
- 三引擎版本必须精确钉死（x.y.z），范围/浮动（^ ~ >= * latest）拒绝。
- Python 须落在 pyproject ``>=3.12,<3.13``；随包 Node 钉版须
  >=24.24.0,<25（四家 TS 核心下限取严：Rakazo ^24.24、
  OpenClaw >=24.16<25、Paperclip >=24.11）。开发机现版可低于钉版
  （本机 v24.22.1 差距登记在 manifest node.local_gap），但清单
  钉版目标不许低于 24.24.0，payload 构建校验实装恰为钉版。
- 升级顺序固定：停 sidecar → 升 Python → 升 sidecar → 健康门；
  健康门失败必须回滚到上一清单版本，顺序/回滚/健康门缺一拒绝。
- 权威声明必须与 gate.AUTHORITY_DECLARATION 一致（Python 账本唯一
  真相、sidecar 无状态），清单不得另立第二真相。
"""

from __future__ import annotations
from src.common.atomic_write import read_bounded_text

import json
import re
from pathlib import Path
from typing import Any, Mapping

from packaging.version import Version

try:
    from src.dual_engine.gate import AUTHORITY_DECLARATION
except ImportError:  # pragma: no cover
    from .gate import AUTHORITY_DECLARATION  # type: ignore

SCHEMA_VERSION = 1
UPGRADE_ORDER = ("stop_sidecar", "upgrade_python", "upgrade_sidecar", "health_gate")
# Canonical x.y.z only (thirteenth C): whitespace-padded or
# leading-zero versions passed here while CI/stage read the
# registered string verbatim and disagreed.
_PINNED_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
#: 随包 Node 官方哈希登记的必备键（Windows payload 校验面）。
#: 第八批 C：登记集恰为三项（win-x64 exe / win-x64 zip / win-arm64
#: exe）——此前只要求 exe 一键，zip/arm64 登记可静默删除、未知键
#: 可任意加入，SHASUMS 对版面随之漂移。zip 键含钉版版本号，
#: 校验时按 node.version 模板展开。
REQUIRED_NODE_SHA256_KEYS = (
    "win-x64/node.exe", "node-v{version}-win-x64.zip",
    "win-arm64/node.exe")


def _pinned_version(v: Any) -> Version | None:
    """x.y.z 钉版门不变；解析/比较委托 packaging.Version（唯一版本权威）。"""
    if not isinstance(v, str) or not _PINNED_RE.match(v):
        return None
    return Version(v)


#: 登记键集恰为现行登记（第十批 C）：未知键/缺登记字段此前静默
#: 放行，清单面漂移无门；新增字段须同步改这里（fail-closed）。
_EXACT_KEYS = {
    "manifest": {"schema_version", "python", "node", "sidecar",
                 "bundling", "upgrade", "authority",
                 "vendored_dependencies", "sbom"},
    "python": {"version", "license", "note"},
    "node": {"version", "license", "engines", "source",
             "payload_executable", "payload_license", "pin_surfaces",
             "local_gap", "official_sha256", "license_sha256",
             "shasums_url", "sha256_note"},
    "sidecar": {"name", "version", "entry", "payload_dir",
                "npm_dependencies"},
    "bundling": {"status", "payload_paths", "staged_by",
                 "node_runtime_source", "formal_package_built", "note"},
    "upgrade": {"order", "rollback", "health_gate"},
    "upgrade.rollback": {"on_health_gate_failure", "previous_manifest"},
    "upgrade.health_gate": {"checks", "timeout_seconds"},
    "sbom": {"registration", "root_sbom", "notices"},
}


def _section(manifest: Mapping[str, Any], key: str,
             errors: list[str]) -> Mapping[str, Any]:
    """section 非对象记错误不裸抛（第十批 C：畸形结构此前
    AttributeError 崩校验器，fail-closed 承诺不成立）。"""
    value = manifest.get(key)
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        errors.append(f"{key} must be an object")
        return {}
    return value


def _exact_keys(label: str, section: Mapping[str, Any],
                errors: list[str]) -> None:
    expected = _EXACT_KEYS[label]
    if set(section) != expected:
        errors.append(
            f"{label} keys must be exactly {sorted(expected)}, "
            f"got {sorted(str(k) for k in section)}")


def _nonblank(value: Any) -> bool:
    """Text registration must carry content (fourteenth C):
    whitespace-only strings passed every non-empty text gate."""
    return isinstance(value, str) and bool(value.strip())


def _tuple_field(value: Any) -> tuple:
    """Registered list fields (sixteenth C): a non-iterable
    value (pin_surfaces=123) crashed tuple(...) bare instead
    of the registered refusal malformed sections get.
    Seventeenth C: the registered form is a JSON array; a
    tuple from a direct Python caller is not that form."""
    return tuple(value) if isinstance(value, list) else ()


#: Exact bundled pins (seventeenth C): the range gates alone
#: let a manifest re-pin Node/sidecar to a version no surface
#: ships (24.24.1 with the 24.24.0 hashes re-registered, the
#: Linux staging path never executes the exe to disagree).
#: These mirror protocol.PINNED_NODE_VERSION /
#: SIDECAR_VERSION (parity ties manifest to protocol); a pin
#: bump updates validator, protocol, hashes and pin surfaces
#: in one commit, fail-closed until then.
PINNED_NODE_VERSION_TEXT = "24.24.0"
PINNED_SIDECAR_VERSION_TEXT = "1.0.0"

#: Vendored runtime dependencies (OpenClaw vendor slice A,
#: 2026-12-23): typebox/libphonenumber-js sources ship with the
#: app tree beside their consumer, never as node_modules and
#: never as sidecar npm dependencies. Exact registration --
#: name/version/license/path/license_file/integrity -- so a
#: re-pin or path drift fails closed until validator, manifest,
#: SBOM, NOTICES and the payload tree hash move in one batch.
PINNED_VENDORED_DEPENDENCIES = (
    {
        "name": "typebox",
        "version": "1.4.5",
        "license": "MIT",
        "path": "src/integrations/openclaw/ts_runtime/vendor/deps/typebox",
        "license_file": (
            "src/integrations/openclaw/ts_runtime/vendor/licenses/"
            "typebox-LICENSE.txt"),
        "integrity": (
            "sha512-cRcb2hVtmv4XEQlXpKsEHYAjCHMKrhl1DFnCR50JiqUsd54OGk"
            "ipWGgeedUVbAzBlbIFnQN9AULbcIe2mRuVnA=="),
    },
    {
        "name": "libphonenumber-js",
        "version": "1.13.17",
        "license": "MIT",
        "path": (
            "src/integrations/openclaw/ts_runtime/vendor/deps/"
            "libphonenumber-js"),
        "license_file": (
            "src/integrations/openclaw/ts_runtime/vendor/licenses/"
            "libphonenumber-js-LICENSE.txt"),
        "integrity": (
            "sha512-V92dxRHhYTsHF5B6IjR8rtKW6qL7xKuERPFFqZt7XQl8A+Nikb"
            "wEzjhxGpM+R6JnWjaL7/wokWSdTG/eyYAscQ=="),
    },
)


def validate_manifest(manifest: Any) -> list[str]:
    """返回错误列表，空=合格。任何结构不确定都算错误（fail-closed）。"""
    errors: list[str] = []
    if not isinstance(manifest, Mapping):
        return ["manifest must be an object"]
    _exact_keys("manifest", manifest, errors)
    # bool is an int subclass: schema_version=true == 1 passed
    # (thirteenth C); the registration must be the exact int.
    if type(manifest.get("schema_version")) is not int or \
            manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")

    python = _section(manifest, "python", errors)
    _exact_keys("python", python, errors)
    pv = _pinned_version(python.get("version"))
    if pv is None:
        errors.append("python.version must be pinned x.y.z")
    elif not (Version("3.12.0") <= pv < Version("3.13.0")):
        errors.append("python.version must satisfy >=3.12,<3.13")
    if python.get("license") != "PSF-2.0":
        errors.append("python.license must be 'PSF-2.0'")
    # 文本登记字段须为非空字符串（第十二批 C：local_gap=123
    # 等非字符串登记此前放行，登记面漂移无门）。
    if not _nonblank(python.get("note")):
        errors.append("python.note must be a non-empty string")

    node = _section(manifest, "node", errors)
    _exact_keys("node", node, errors)
    nv = _pinned_version(node.get("version"))
    if nv is None:
        errors.append("node.version must be pinned x.y.z")
    elif not (Version("24.24.0") <= nv < Version("25.0.0")):
        errors.append("node.version must satisfy >=24.24.0,<25 "
                      "(Rakazo ^24.24 floor)")
    elif node.get("version") != PINNED_NODE_VERSION_TEXT:
        errors.append(
            f"node.version must be exactly "
            f"{PINNED_NODE_VERSION_TEXT} (bundled pin; a bump "
            "updates validator/protocol/hashes together)")
    if node.get("license") != "MIT":
        errors.append("node.license must be 'MIT' (SBOM registration)")
    # 官方 SHA256 登记 fail-closed：随包 node.exe 本体不入库，构建
    # 暂存与装后自检凭此哈希认版；缺失/畸形/键名与钉版不一致即拒。
    sha256 = node.get("official_sha256")
    if not isinstance(sha256, Mapping) or not sha256:
        errors.append("node.official_sha256 registration is required")
    else:
        version_text = (
            f"{nv.release[0]}.{nv.release[1]}.{nv.release[2]}"
            if nv is not None else "")
        required_keys = {
            key.format(version=version_text)
            for key in REQUIRED_NODE_SHA256_KEYS}
        for key in sorted(required_keys):
            if key not in sha256:
                errors.append(f"node.official_sha256 missing {key!r}")
        for key in sorted(set(sha256) - required_keys):
            errors.append(
                f"node.official_sha256 unknown key {key!r} "
                "(registered set is exactly the three official keys)")
        for key, value in sha256.items():
            if not isinstance(value, str) or not _SHA256_RE.match(value):
                errors.append(
                    f"node.official_sha256[{key!r}] must be 64-hex sha256")
            if nv is not None and "node-v" in str(key) and \
                    f"node-v{nv.release[0]}.{nv.release[1]}.{nv.release[2]}-" not in str(key):
                errors.append(
                    f"node.official_sha256 key {key!r} does not match "
                    f"pinned node version")
        # Distinct official artifacts never share a hash
        # (sixteenth C): the arm64 entry registering the x64
        # hash passed every format/cross-check gate.
        hash_values = [value for value in sha256.values()
                       if isinstance(value, str)]
        if len(set(hash_values)) != len(hash_values):
            errors.append(
                "node.official_sha256 values must be distinct "
                "per official artifact")
    # LICENSE 官方哈希登记（第十一批 C）：此前只有形态门（头两
    # 标记），截断/改尾的假全文可随包。登记值取自 SHASUMS256
    # 已核的官方发行 LICENSE 全文；校验按 CRLF 归一化等价
    # （win zip 内字节形态未验，行尾差异不作冒充通道）。
    license_sha256 = node.get("license_sha256")
    if not isinstance(license_sha256, str) or \
            not _SHA256_RE.match(license_sha256):
        errors.append("node.license_sha256 must be 64-hex sha256 "
                      "(official LICENSE full-text registration)")
    elif isinstance(sha256, Mapping) and \
            license_sha256 in sha256.values():
        errors.append("node.license_sha256 must not duplicate an "
                      "official artifact hash")
    shasums_url = str(node.get("shasums_url") or "")
    if nv is not None and shasums_url != (
            f"https://nodejs.org/dist/v{nv.release[0]}.{nv.release[1]}.{nv.release[2]}/"
            "SHASUMS256.txt"):
        errors.append("node.shasums_url must be the official "
                      "SHASUMS256.txt for the pinned version")

    # 随包面精确钉死（第七批 C）：payload 路径/入口/engines 漂移
    # 此前校验器不看，stage_payload 只查其中两项——清单改错一处
    # 即可静默出缺 SBOM/LICENSE 的包。期望值即现行登记，改随包面
    # 须同步改这里与各 required 面（parity 测试钉四面齐全）。
    if node.get("engines") != ">=24.24.0 <25":
        errors.append("node.engines must be '>=24.24.0 <25'")
    if nv is not None and node.get("source") != (
            f"https://nodejs.org/dist/v{nv.release[0]}.{nv.release[1]}.{nv.release[2]}/"):
        errors.append("node.source must be the official dist dir "
                      "for the pinned version")
    if node.get("payload_executable") != "runtime-node/node.exe":
        errors.append("node.payload_executable must be "
                      "'runtime-node/node.exe'")
    if node.get("payload_license") != "runtime-node/LICENSE":
        errors.append("node.payload_license must be "
                      "'runtime-node/LICENSE'")

    for field in ("local_gap", "sha256_note"):
        if not _nonblank(node.get(field)):
            errors.append(f"node.{field} must be a non-empty string")
    if _tuple_field(node.get("pin_surfaces")) != (
            "packaging/dual-engine-manifest.json",
            "sidecar/package.json engines", ".nvmrc", "sidecar/.nvmrc",
            "packaging/toolchain.py PINNED.node"):
        errors.append("node.pin_surfaces must be the registered "
                      "five pin surfaces")

    sidecar = _section(manifest, "sidecar", errors)
    _exact_keys("sidecar", sidecar, errors)
    if sidecar.get("name") != "jarvis-node-sidecar":
        errors.append("sidecar.name must be 'jarvis-node-sidecar' "
                      "(manifest/SBOM/NOTICES/package.json single name)")
    if _pinned_version(sidecar.get("version")) is None:
        errors.append("sidecar.version must be pinned x.y.z")
    elif sidecar.get("version") != PINNED_SIDECAR_VERSION_TEXT:
        errors.append(
            f"sidecar.version must be exactly "
            f"{PINNED_SIDECAR_VERSION_TEXT} (protocol "
            "SIDECAR_VERSION; a bump updates both together)")
    if sidecar.get("entry") != "sidecar/src/server.ts":
        errors.append("sidecar.entry must be 'sidecar/src/server.ts'")
    if sidecar.get("payload_dir") != "sidecar":
        errors.append("sidecar.payload_dir must be 'sidecar'")
    # Exact registration (thirteenth C): a "none; actually ..."
    # prefix passed while registering the opposite.
    if sidecar.get("npm_dependencies") != \
            "none (zero third-party dependencies)":
        errors.append("sidecar.npm_dependencies must register "
                      "'none (zero third-party dependencies)'")

    bundling = _section(manifest, "bundling", errors)
    _exact_keys("bundling", bundling, errors)
    if bundling.get("status") != "bundled":
        errors.append("bundling.status must be 'bundled'")
    if _tuple_field(bundling.get("payload_paths")) != (
            "sidecar/", "go-engine/bin/jarvis-go-engine.exe",
            "runtime-node/node.exe", "runtime-node/LICENSE",
            "packaging/dual-engine-manifest.json",
            "compliance/DUAL-ENGINE-SBOM.json"):
        errors.append("bundling.payload_paths must be the registered "
                      "dual-engine payload set")
    # Honest registration (fourteenth C): no formal package has
    # been built; manifest+SBOM drifting to true together passed
    # every gate while stage still records False. Flipping this
    # requires the formal-build change to update the validator
    # in the same commit (fail-closed, not a silent claim).
    if bundling.get("formal_package_built") is not False:
        errors.append("bundling.formal_package_built must be false "
                      "(no formal package built yet)")
    if bundling.get("staged_by") != (
            "packaging/stage_payload.py copy_sidecar (Windows payload "
            "require_node_runtime=True incl. go-engine PE binary; "
            "Linux probe tree copies sidecar sources, node/go "
            "runtimes recorded as Windows-only skip)"):
        errors.append("bundling.staged_by must register the "
                      "stage_payload copy_sidecar mechanism")
    for field in ("node_runtime_source", "note"):
        if not _nonblank(bundling.get(field)):
            errors.append(
                f"bundling.{field} must be a non-empty string")

    upgrade = _section(manifest, "upgrade", errors)
    _exact_keys("upgrade", upgrade, errors)
    if _tuple_field(upgrade.get("order")) != UPGRADE_ORDER:
        errors.append(f"upgrade.order must be {list(UPGRADE_ORDER)}")
    rollback = _section(upgrade, "rollback", errors)
    _exact_keys("upgrade.rollback", rollback, errors)
    if rollback.get("on_health_gate_failure") != "restore_previous_manifest":
        errors.append("upgrade.rollback.on_health_gate_failure must be "
                      "restore_previous_manifest")
    if rollback.get("previous_manifest") != (
            "packaging/dual-engine-manifest.prev.json"):
        errors.append("upgrade.rollback.previous_manifest must be "
                      "'packaging/dual-engine-manifest.prev.json'")
    health = _section(upgrade, "health_gate", errors)
    _exact_keys("upgrade.health_gate", health, errors)
    if _tuple_field(health.get("checks")) != (
            "python_imports", "sidecar_handshake", "gate_selftest",
            "space_isolation_probe"):
        errors.append("upgrade.health_gate.checks must be the "
                      "registered four checks (Space probe included)")
    timeout = health.get("timeout_seconds")
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        # Bounds (fourteenth C): 0.0001s or 1e9s both passed --
        # a health gate that times out instantly or never is
        # no gate. Registered value is the int 60; a float
        # registration (60.5) drifted the exact form
        # (sixteenth C, same rule as schema_version).
        errors.append("upgrade.health_gate.timeout_seconds must be "
                      "an int within [1, 3600]")

    authority = _section(manifest, "authority", errors)
    # 清单登记的是 AUTHORITY_DECLARATION 的七键子集（permission/
    # space_membership/approval_state 三键只在 gate 声明）；登记集
    # 恰为这七键，未知键不静默。
    if set(authority) != {
            "ledger_owner", "approval_owner", "sidecar_role",
            "sidecar_may_write_db", "sidecar_may_write_ledger",
            "second_truth_forbidden", "credentials"}:
        errors.append("authority keys must be exactly the "
                      "registered seven-key subset")
    for key in ("ledger_owner", "approval_owner", "sidecar_role",
                "sidecar_may_write_db", "sidecar_may_write_ledger",
                "second_truth_forbidden", "credentials"):
        # Type-exact (eighteenth C): 1/0 compare equal to
        # True/False in Python, so an int registration passed
        # while JSON readers on other surfaces saw a number,
        # not the declared boolean.
        if authority.get(key) != AUTHORITY_DECLARATION[key] or \
                type(authority.get(key)) is not \
                type(AUTHORITY_DECLARATION[key]):
            errors.append(f"authority.{key} must be "
                          f"{AUTHORITY_DECLARATION[key]!r}")

    vendored = manifest.get("vendored_dependencies")
    if not isinstance(vendored, list) or \
            len(vendored) != len(PINNED_VENDORED_DEPENDENCIES):
        errors.append(
            "vendored_dependencies must register exactly the "
            "pinned vendored set (typebox, libphonenumber-js)")
    else:
        for entry, pinned in zip(
                vendored, PINNED_VENDORED_DEPENDENCIES):
            if not isinstance(entry, Mapping) or \
                    set(entry) != set(pinned) | {"note"} or \
                    any(entry.get(key) != value
                        for key, value in pinned.items()) or \
                    not _nonblank(entry.get("note")):
                errors.append(
                    "vendored_dependencies entry must match the "
                    f"pinned registration for {pinned['name']!r} "
                    "(name/version/license/path/license_file/"
                    "integrity exact, note non-blank)")

    sbom = _section(manifest, "sbom", errors)
    _exact_keys("sbom", sbom, errors)
    if sbom.get("registration") != "compliance/DUAL-ENGINE-SBOM.json":
        errors.append("sbom.registration must be "
                      "'compliance/DUAL-ENGINE-SBOM.json'")
    if sbom.get("root_sbom") != "docs/compliance/sbom-cyclonedx.json":
        errors.append("sbom.root_sbom must be "
                      "'docs/compliance/sbom-cyclonedx.json'")
    if sbom.get("notices") != (
            "packaging/third-party-notices.template.txt section 8"):
        errors.append("sbom.notices must register the template "
                      "section 8 surface")
    return errors


def compatibility_warnings(manifest: Mapping[str, Any]) -> list[str]:
    """兼容警告：钉版已满足 Rakazo ^24.24 时为空。

    validate_manifest 已把 <24.24 的钉版判为错误；本函数保留给
    旧清单/开发机现版的诊断口径，不再是放行通道。"""
    warnings: list[str] = []
    node = manifest.get("node")
    nv = _pinned_version(
        node.get("version") if isinstance(node, Mapping) else None)
    if nv is not None and nv < Version("24.24.0"):
        warnings.append(
            "node <24.24: Rakazo computer core requires ^24.24; "
            "upgrade Node before enabling it")
    return warnings


def _strict_object(pairs: list) -> dict[str, Any]:
    """Duplicate JSON keys refuse (thirteenth C): last-wins parsers
    disagree across Python/PowerShell/Node, so a duplicated
    registration key hides one value from each reader."""
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def _reject_constant(name: str) -> Any:
    raise ValueError(f"non-JSON constant {name}")


def _reject_surrogates(value: Any) -> None:
    """Lone-surrogate strings refuse (fourteenth C, same rule as
    packaging.dual_engine_payload.strict_json_loads; src cannot
    import packaging, so the check lives with each parser)."""
    if isinstance(value, str):
        index = 0
        while index < len(value):
            code = ord(value[index])
            if 0xD800 <= code <= 0xDBFF:
                if index + 1 >= len(value) or not (
                        0xDC00 <= ord(value[index + 1]) <= 0xDFFF):
                    raise ValueError("lone surrogate in JSON string")
                index += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                raise ValueError("lone surrogate in JSON string")
            index += 1
    elif isinstance(value, dict):
        for key, item in value.items():
            _reject_surrogates(key)
            _reject_surrogates(item)
    elif isinstance(value, list):
        for item in value:
            _reject_surrogates(item)


def load_manifest(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(
            read_bounded_text(path),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant)
        _reject_surrogates(data)
    except RecursionError as exc:
        # Deeply nested manifest JSON crashed bare (sixteenth C).
        raise ValueError("manifest JSON nesting too deep") from exc
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object")
    return data


def assert_valid_manifest(path: str | Path) -> dict[str, Any]:
    manifest = load_manifest(path)
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("dual-engine manifest invalid: " + "; ".join(errors))
    return manifest


def upgrade_plan(manifest: Mapping[str, Any]) -> list[str]:
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("dual-engine manifest invalid: " + "; ".join(errors))
    return list(UPGRADE_ORDER)
