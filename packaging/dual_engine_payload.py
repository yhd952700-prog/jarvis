"""双引擎随包面完整性门：payload / 安装树 / 升级包输入的单一校验。

第九批 C：此前 stage_payload 在组装时以 official_sha256 哈希门认版，
但组装之后的每一道门都只验存在——smoke_payload 核心门完全不看
双引擎、verify_payload_clean 与 make_release 只查五件在位。payload
在冒烟/清理/打包之间被损坏或顶替（node.exe 换件、manifest 改哈希
配对、LICENSE 假冒、sidecar 测试文件泄漏、runtime-node 多余二进制
随包）都能静默通过本地全链，只有手动触发的 windows CI artifact
核查验哈希。本模块是组装后各门共用的唯一校验：

* manifest payload 五件齐全（sidecar 入口 + node.exe + LICENSE +
  dual-engine-manifest + DUAL-ENGINE-SBOM）；
* payload manifest / SBOM 与仓库源文件逐字节一致（源在位时）——
  改 manifest 哈希再配对换 exe 的双件顶替在此中止；
* sidecar 随包集恰为源非测试全集且逐文件字节一致（源在位时，
  第十批 C）——此前只验形态，payload 删改非入口 TS 核心
  （budget-policy 等）smoke/verify/make_release 全放行；
* node.exe SHA256 == manifest 登记的官方 win-x64 哈希；
* LICENSE 全文哈希 == manifest 登记的官方 license_sha256
  （CRLF 归一化等价，第十一批 C：形态门拦不住截断/改尾）；
* manifest 本体过 src.dual_engine.manifest 唯一校验器
  （第十一批 C：源与 payload 同漂移时版本下限/键集此前无门），
  SBOM components 重名不 last-wins 藏漂移；
* SBOM 登记 status == bundled，且 node/sidecar/cpython 组件的
  版本与官方哈希与 manifest 对账（源登记漂移不随包）；
* sidecar/package.json 身份（name/private/type/scripts.start/
  engines 精确/零 npm 依赖）与 manifest 对账，键集/scripts/
  engines 精确（第十二批 C：preinstall 等额外脚本与 bin 等
  未知键源与 payload 同漂移时此前全放行）；
* SBOM 顶层键集精确、registration/root_sbom/notices 与 manifest
  sbom 登记对账，components 条目须为带 name/version/license
  的对象，node 组件 source/license/shasums_url 与 manifest
  对账（第十二批 C：非对象/无名条目此前静默忽略）；
* sidecar 随包形态白名单 .ts/.json/.md/.nvmrc、无 *.test.ts 泄漏、
  无 node_modules（第十二批 C：整集比对两边同排除 node_modules，
  其内 .ts/.json 此前本地全链放行）、无符号链接（含 manifest/
  SBOM 本体与 sidecar/runtime-node/packaging/compliance 祖先
  目录，第十三批 C）、无空目录残留、无非普通文件（FIFO 等）；
  runtime-node 恰为 node.exe + LICENSE 两件、无子目录、无符号
  链接；sidecar/.nvmrc 钉版面与 manifest 对账；manifest/SBOM/
  package.json 重复 JSON 键拒绝（各解析器 last-wins 不一致）。
* Windows 路径合法性（第十四批 C）：sidecar 随包路径不得含
  Windows 保留名（CON/PRN/AUX/NUL/COMn/LPTn）、非法字符
  （<>:"|?* 与反斜杠/控制符）、段尾点/空格，大小写不敏感
  碰撞（Budget-Policy.ts 与 budget-policy.ts 在 NTFS 同名）
  与 NODE_MODULES 大小写变体一律拒绝——Linux 暂存放行、
  Windows 解包/复制才爆或静默覆盖。tsconfig.json 须在位且
  形态精确（此前从不解析，commonjs/allowJs 漂移随包）、
  NOTICE.md 须在位带登记头；.ts/.md 须有效 UTF-8 且 .ts
  非空；SBOM 组件须带 type/sbom_action/sbom_component_name
  登记形态、许可在登记集、sidecar 许可 Proprietary、date
  为真实 ISO 日期，文本登记非空白；严格 JSON 另拒孤代理
  （各解析器对 \\ud800 的接受口径不一致）。
  畸形结构（section/scripts/engines 非对象等）一律记问题不裸抛。
* 导入图与随包形态精确（第十五批 C）：sidecar TS 只能静态导入
  node: 内置（逃逸面子进程/VM/网络等除外）与 sidecar/src 内
  存在的非测试 .ts——裸包/逃逸/缺失/.test.ts 导入与非字面
  动态 import 此前全链放行，零 npm 依赖契约只有 package.json
  一道门；随包文件恰为登记根文件 + src/**/*.ts，额外
  JSON/MD/根目录 TS 不随包。app 根与 packaging/compliance
  内大小写变体件（NTFS 解包碰撞）、随包文件硬链接（写穿
  树外）、NFC/NFD 碰撞与超长 Windows 路径、SBOM 组件
  未知键/字段类型漂移同批补门。
* 导入逃逸与登记完整性（第十六批 C）：注释夹在 import/from
  与说明符之间、转义/查询/百分号/反斜杠说明符、eval/Function/
  dlopen 此前绕过导入图；随包 TS 须自 server.ts 可达（登记的
  test-only command-hardline 除外），孤儿核心不随包；NOTICE.md
  只剩登记头、删光归属行此前放行，现逐核心核 stem 在位；
  SBOM 组件 sbom_component_name 重名、paths 绝对路径、
  ported_into 指向不存在件、license/notice 登记文件非
  integrations 形态、node payload_path/pinned_in 漂移、运行时
  专属键落到上游组件此前全放行。SBOM 校验抽为
  validate_sbom_registration 单一实现，stage 探测树同门复核
  （此前探测树只看 status，垃圾登记暂存成功）。
* 导入/登记/随包面续补（第十七批 C）：行注释夹在 import/from
  与说明符之间、含 ``!``/``\\u{...}`` 的裸包说明符、注释夹在
  eval/Function/require 与括号之间、globalThis["eval"]、
  constructor.constructor、process.binding 与 node:module/
  https/http2/repl 逃逸面此前绕过导入图；SBOM 组件删除/
  enterprise/ee 路径/家族与 type/action 身份漂移此前暂存
  成功，现与总 SBOM 登记面逐件对账（总 SBOM 在位时）；
  packaging/compliance 随包目录精确集（prev 清单须过校验器）
  与组装门 app 根符号链接同批补门，stage 复用树同门拒绝。
* 动态代码值形态与登记精确集（第十八批 C）：eval/Function
  作值传递（const e=eval、(0,eval)）、可选调用/标签模板、
  Unicode 转义标识符（ev\\u0061l）、globalThis/process
  方括号与字符串拼接访问、任意 .constructor（AsyncFunction
  构造器）、WebAssembly、Reflect 取 globalThis/process
  此前绕过名字加括号形态；node:wasi/sqlite/v8/sea/test/
  diagnostics_channel/async_hooks/trace_events/domain
  逃逸面内置此前放行。SBOM 组件身份集精确钉版：登记与
  总 SBOM 协调漂移（同改版本）此前双过，现逐件对登记集。

只读校验，不写树。返回问题列表，空 = 合格（fail-closed：任何
解析不确定都算问题）。
"""

from __future__ import annotations

import datetime
import hashlib
import json
import posixpath
import re
import sys
import unicodedata
from collections.abc import Iterable
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent

PAYLOAD_FILES = (
    "sidecar/src/server.ts",
    "go-engine/bin/jarvis-go-engine.exe",
    "runtime-node/node.exe",
    "runtime-node/LICENSE",
    "packaging/dual-engine-manifest.json",
    "compliance/DUAL-ENGINE-SBOM.json",
)

_LICENSE_MARKERS = (
    "Node.js is licensed for use as follows:",
    "Copyright Node.js contributors",
)

_DEP_FIELDS = (
    "dependencies", "devDependencies", "peerDependencies",
    "optionalDependencies", "bundledDependencies",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


#: Go engine payload binary (nineteenth C): first-party Go
#: stdlib-only sidecar, built per platform in CI. The form gate
#: is PE32+ win-amd64 -- a shell script / ELF / arm64 binary
#: renamed .exe previously had no gate at all because the
#: binary was never staged. Execution (engine.hello) is the
#: Windows smoke gate; form + exact set is this gate.
GO_ENGINE_PAYLOAD_PATH = "go-engine/bin/jarvis-go-engine.exe"
_GO_ENGINE_MIN_BYTES = 512 * 1024
_GO_ENGINE_MAX_BYTES = 64 * 1024 * 1024


def go_engine_pe_problems(path: Path) -> list[str]:
    """PE32+ win-amd64 form problems for the Go engine binary."""
    path = Path(path)
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            head = fh.read(4096)
    except OSError as exc:
        return [f"go-engine 二进制不可读 {path}: {exc}"]
    problems: list[str] = []
    if not _GO_ENGINE_MIN_BYTES <= size <= _GO_ENGINE_MAX_BYTES:
        problems.append(
            f"go-engine 二进制大小 {size} 不在登记界 "
            f"[{_GO_ENGINE_MIN_BYTES}, {_GO_ENGINE_MAX_BYTES}]")
    if len(head) < 0x40 or head[0:2] != b"MZ":
        return problems + ["go-engine 二进制缺 MZ 头（非 PE）"]
    pe_offset = int.from_bytes(head[0x3C:0x40], "little")
    if pe_offset + 24 > len(head):
        return problems + ["go-engine 二进制 PE 头偏移越界"]
    if head[pe_offset:pe_offset + 4] != b"PE\0\0":
        problems.append("go-engine 二进制缺 PE 签名")
    machine = int.from_bytes(
        head[pe_offset + 4:pe_offset + 6], "little")
    if machine != 0x8664:
        problems.append(
            f"go-engine 二进制 machine {machine:#06x} != "
            "win-amd64 0x8664")
    magic = int.from_bytes(
        head[pe_offset + 24:pe_offset + 26], "little")
    if magic != 0x20B:
        problems.append(
            f"go-engine 二进制 optional magic {magic:#06x} != "
            "PE32+ 0x20b")
    return problems


def license_sha256_normalized(data: bytes) -> str:
    """官方 LICENSE 全文哈希（CRLF 归一化等价，第十一批 C）。

    登记值取自 SHASUMS256 已核的官方发行 LICENSE（LF）；win zip
    内 LICENSE 字节形态未验，行尾 CRLF/LF 差异不作冒充通道，
    截断/改文归一化后仍不符。stage_payload 与本门共用此一实现。
    """
    return hashlib.sha256(
        data.replace(b"\r\n", b"\n")).hexdigest()


def _validate_manifest_registration(
        manifest: dict, candidates, problems: list) -> None:
    """manifest 本体过唯一校验器（第十一批 C）。

    此前组装门只核 status 与 SBOM 对账：源与 payload 同漂移
    （钉版跌破下限、登记键增删、哈希键集漂移）时字节同源仍
    成立，本地全链无门。校验器在源根/安装根/本模块仓库根
    任一在位处取；不在位或导入失败即记问题（fail-closed）。
    """
    for root in candidates:
        root = Path(root)
        if (root / "src" / "dual_engine" / "manifest.py").is_file():
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            break
    else:
        problems.append(
            "dual-engine manifest 校验器不在位"
            "（src/dual_engine/manifest.py），无法复核登记")
        return
    try:
        from src.dual_engine.manifest import validate_manifest
        errors = validate_manifest(manifest)
    except Exception as exc:  # noqa: BLE001 - fail-closed 登记
        problems.append(f"dual-engine manifest 校验器执行失败：{exc}")
        return
    for error in errors:
        problems.append(f"dual-engine manifest 登记不合规：{error}")


def _strict_object(pairs: list) -> dict:
    obj: dict = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def _reject_constant(name: str):
    raise ValueError(f"non-JSON constant {name}")


def _reject_surrogates(value) -> None:
    """孤代理拒绝（第十四批 C）：``\\ud800`` 是合法 JSON 转义
    却不是合法 Unicode 标量，Python 接受、Node/PowerShell
    口径不一，登记文本可对不同读者藏不同字节。成对代理
    （合法星平面字符转义）放行。"""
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


def strict_json_loads(text: str):
    """严格 JSON（第十三批 C）：重复键与 NaN/Infinity 常量拒绝。

    Python/PowerShell/Node 对重复键的 last-wins 口径不一致，
    重复登记键可对不同读者藏不同值；stage_payload 的 SBOM/
    package.json 读取共用本实现，不另复制判定。第十四批 C
    另拒孤代理字符串（见 _reject_surrogates）。
    """
    try:
        data = json.loads(
            text, object_pairs_hook=_strict_object,
            parse_constant=_reject_constant)
        _reject_surrogates(data)
    except RecursionError as exc:
        # Deeply nested registration JSON crashed the gate bare
        # (sixteenth C) instead of the registered refusal every
        # other malformed shape gets.
        raise ValueError("JSON nesting too deep") from exc
    return data


_WINDOWS_RESERVED = (
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"COM{digit}" for digit in range(10)}
    | {f"LPT{digit}" for digit in range(10)}
    # Superscript-digit device aliases are reserved by Win32 too
    # (fifteenth C).
    | {f"COM{digit}" for digit in "¹²³"}
    | {f"LPT{digit}" for digit in "¹²³"})
_WINDOWS_ILLEGAL = set('<>:"|?*\\')


def sidecar_windows_path_problems(relpaths: Iterable[str]) -> list[str]:
    """sidecar 随包路径的 Windows 合法性（第十四批 C，单一实现）。

    组装后校验与 stage_payload 源扫描共用：保留名/非法字符/
    段尾点空格在 Windows 复制或解包时失败或被静默改名，
    大小写碰撞在 NTFS 上同名覆盖，NODE_MODULES 大小写变体
    在 Windows 上就是 node_modules 未登记代码面。精确
    ``node_modules`` 段由既有门处理（源排除/随包拒绝），
    这里只报大小写变体。
    """
    problems: list[str] = []
    seen: dict = {}
    for rel in relpaths:
        # NFC/NFD spellings of one name collide on normalization-
        # insensitive extraction targets (fifteenth C); casefold
        # alone treats them as distinct paths.
        folded = unicodedata.normalize("NFC", rel).casefold()
        if folded in seen and seen[folded] != rel:
            problems.append(
                f"sidecar 路径大小写碰撞/Unicode 归一化碰撞"
                f"（Windows 同名）{seen[folded]} / {rel}")
        seen.setdefault(folded, rel)
        # Legacy MAX_PATH: even at a drive-root install
        # (D:\Jarvis\sidecar\ = 18 chars) a longer relative path
        # cannot be copied by non-long-path-aware tooling
        # (Inno Setup / PowerShell surfaces). Counted in UTF-16
        # code units (sixteenth C): astral characters are two
        # units on Windows, one Python character here.
        if len(rel.encode("utf-16-le")) // 2 > 240:
            problems.append(f"sidecar 路径过长（Windows MAX_PATH）{rel}")
        for segment in rel.split("/"):
            if not segment or segment in (".", ".."):
                problems.append(f"sidecar 路径段非法 {rel}")
                continue
            if segment.casefold() == "node_modules" and \
                    segment != "node_modules":
                problems.append(
                    f"sidecar 含 node_modules 大小写变体 {rel}")
            # Win32 strips trailing dots/spaces from the stem
            # too (sixteenth C): "CON .ts" / "COM1 .ts" are the
            # reserved device names, not ordinary files.
            if segment.split(".")[0].rstrip(". ").upper() \
                    in _WINDOWS_RESERVED:
                problems.append(
                    f"sidecar 路径含 Windows 保留名 {rel}")
            if segment != segment.rstrip(". ") or \
                    segment.startswith(" "):
                problems.append(
                    f"sidecar 路径段首/尾点/空格（Windows 改名）{rel}")
            # NTFS component limit is 255 UTF-16 code units.
            if len(segment.encode("utf-16-le")) // 2 > 255:
                problems.append(
                    f"sidecar 路径段过长（Windows 255 上限）{rel}")
            if any(char in _WINDOWS_ILLEGAL or ord(char) < 0x20
                   for char in segment):
                problems.append(
                    f"sidecar 路径含 Windows 非法字符 {rel}")
    return problems


#: sidecar 随包形态精确（第十五批 C）：登记根文件 + src 下
#: 非测试 TS。此前形态白名单只看后缀，额外 JSON（甚至无效
#: JSON）/MD/根目录 TS（tsconfig include 只含 src/**，直跑
#: 面根本不加载）都随包，登记面与随包面静默错位。
_SIDECAR_ROOT_FILES = {".nvmrc", "NOTICE.md", "package.json",
                       "tsconfig.json"}


def sidecar_shape_problems(entries: Iterable) -> list[str]:
    """entries: (relpath, is_dir) 可迭代；组装门与 stage 共用。"""
    problems: list[str] = []
    for rel, is_dir in entries:
        parts = rel.split("/")
        if "node_modules" in parts or rel.endswith(".test.ts"):
            continue  # 既有门处理（源排除/随包拒绝）
        if is_dir:
            if parts[0] != "src":
                problems.append(
                    f"sidecar 随包含未登记目录 {rel}")
        elif rel in _SIDECAR_ROOT_FILES or (
                len(parts) >= 2 and parts[0] == "src"
                and rel.endswith(".ts")):
            continue
        else:
            problems.append(
                f"sidecar 随包含未登记形态文件 {rel}"
                "（恰为登记根文件 + src/**/*.ts）")
    return problems


#: node: 内置逃逸面（第十五批 C）：子进程/VM/worker/网络/
#: inspector 等不进零依赖 sidecar 的静态导入图；其余 node:
#: 内置放行，新核心用 node:util 等不需改登记。
_NODE_ESCAPE_BUILTINS = {
    "async_hooks", "child_process", "cluster", "dgram",
    "diagnostics_channel", "dns", "domain", "http2", "https",
    "inspector", "module", "net", "repl", "sea", "sqlite",
    "test", "tls", "trace_events", "v8", "vm", "wasi",
    "worker_threads",
}
# Eighteenth C: wasi (wasm/native execution), sqlite (native
# DB -- a second truth), v8 (serialize/heap snapshot), sea
# (single-executable assets), test (mock/module-mocking
# harness), diagnostics_channel/async_hooks/trace_events
# (process-wide instrumentation hooks) and domain (deprecated
# global context hijack) imported freely past the denylist.
#: 唯一登记例外（治理接管分片 D）：job.execute 的 js.syntax_check
#: 只许 src/job.ts 导入 node:vm 且只编译不执行（new vm.Script）；
#: vm 执行面 API 在该文件出现即问题，其余文件导入 vm 仍拒绝。
_VM_COMPILE_ONLY_FILE = "src/job.ts"
#: OpenClaw payload subset A (2026-12-26): agent-loop closure
#: mechanically adapted into sidecar (bare specifiers rewritten
#: relative, type-only SDK/typebox faces stubbed locally).
#: agent.step switch stays OFF; subset is test-only registered
#: below, not reachable from server.ts by design. The sole
#: async_hooks value import is AsyncLocalStorage in the named
#: tool-execution-context file; every other file / API refused.
_ASYNC_HOOKS_ONLY_FILE = (
    "src/runtime/openclaw/agent-core/tool-execution-context.ts")
_ASYNC_HOOKS_FORBIDDEN_APIS = (
    "createHook", "executionAsyncId", "triggerAsyncId",
    "executionAsyncResource", "AsyncResource", "asyncWrapProviders",
)
_OPENCLAW_PAYLOAD_SUBSET = {
    "src/runtime/openclaw/agent-core/agent-loop-repeat-batch.ts",
    "src/runtime/openclaw/agent-core/agent-loop-steering.ts",
    "src/runtime/openclaw/agent-core/agent-loop-tool-execution.ts",
    "src/runtime/openclaw/agent-core/agent-loop.ts",
    "src/runtime/openclaw/agent-core/agent-stream-response.ts",
    "src/runtime/openclaw/agent-core/assistant-repetition-guard.ts",
    "src/runtime/openclaw/agent-core/dispatch-call.ts",
    "src/runtime/openclaw/agent-core/errors.ts",
    "src/runtime/openclaw/agent-core/harness/session/uuid.ts",
    "src/runtime/openclaw/agent-core/internal-hooks.ts",
    "src/runtime/openclaw/agent-core/operator-messages.ts",
    "src/runtime/openclaw/agent-core/reasoning.ts",
    "src/runtime/openclaw/agent-core/repetition-guard.ts",
    "src/runtime/openclaw/agent-core/runtime-deps.ts",
    "src/runtime/openclaw/agent-core/stream-steering.ts",
    "src/runtime/openclaw/agent-core/tool-batch-completion.ts",
    "src/runtime/openclaw/agent-core/tool-call-outcome.ts",
    "src/runtime/openclaw/agent-core/tool-execution-context.ts",
    "src/runtime/openclaw/agent-core/tool-interruption.ts",
    "src/runtime/openclaw/agent-core/tool-repeat-guard.ts",
    "src/runtime/openclaw/agent-core/turn-interruption.ts",
    "src/runtime/openclaw/agent-core/turn-taint.ts",
    "src/runtime/openclaw/agent-core/typebox-types.ts",
    "src/runtime/openclaw/agent-core/types.ts",
    "src/runtime/openclaw/agent-core/validation.ts",
    "src/runtime/openclaw/ai/diagnostics.ts",
    "src/runtime/openclaw/ai/internal/shared.ts",
    "src/runtime/openclaw/ai/provider-options.ts",
    "src/runtime/openclaw/ai/provider-types.ts",
    "src/runtime/openclaw/ai/providers/openai-cache-split.ts",
    "src/runtime/openclaw/ai/providers/openai-reasoning-effort.ts",
    "src/runtime/openclaw/ai/providers/openai-responses-terminal-usage.ts",
    "src/runtime/openclaw/ai/providers/openai-tool-projection.ts",
    "src/runtime/openclaw/ai/sdk-types.ts",
    "src/runtime/openclaw/ai/transports.ts",
    "src/runtime/openclaw/ai/types.ts",
    "src/runtime/openclaw/ai/utils/prompt-cache-stability.ts",
    "src/runtime/openclaw/ai/utils/sanitize-unicode.ts",
    "src/runtime/openclaw/ai/utils/system-prompt-cache-boundary.ts",
    "src/runtime/openclaw/ai/utils/usage.ts",
    "src/runtime/openclaw/llm-core/index.ts",
    "src/runtime/openclaw/llm-core/model-contracts/anthropic.ts",
    "src/runtime/openclaw/llm-core/model-data.ts",
    "src/runtime/openclaw/llm-core/types.ts",
    "src/runtime/openclaw/llm-core/usage-cost.ts",
    "src/runtime/openclaw/llm-core/utils/assistant-message-events.ts",
    "src/runtime/openclaw/llm-core/utils/diagnostics.ts",
    "src/runtime/openclaw/llm-core/utils/event-stream.ts",
    "src/runtime/openclaw/llm-core/utils/observe-async-iterator.ts",
    "src/runtime/openclaw/llm-core/utils/request-headers.ts",
    "src/runtime/openclaw/llm-core/standalone-runtime-profile.ts",
    "src/runtime/openclaw/llm-core/validation.ts",
    "src/runtime/openclaw/normalization-core/error-coercion.ts",
    "src/runtime/openclaw/normalization-core/json-schema.ts",
    "src/runtime/openclaw/normalization-core/number-coercion.ts",
    "src/runtime/openclaw/normalization-core/record-coerce.ts",
    "src/runtime/openclaw/normalization-core/stable-stringify.ts",
    "src/runtime/openclaw/normalization-core/string-coerce.ts",
    "src/runtime/openclaw/normalization-core/string-normalization.ts",
    "src/runtime/openclaw/normalization-core/stringified-error.ts",
}
_VM_EXECUTION_APIS = (
    "runInContext", "runInThisContext", "runInNewContext",
    "createContext", "compileFunction", "measureMemory",
)
# Specifier charset is restricted so prose/code like
# "close-from", "command-timeout" is not read as an import.# Comments (block and line) may sit between any keyword and
# the token it governs; Node resolves every such form, so the
# graph must too (seventeenth C: line comments evaded the
# sixteenth-batch block-comment gap).
_GAP = r"(?:\s|/\*.*?\*/|//[^\n]*(?:\n|$))*"# Sixteenth C: comments between import/from and the specifier
# (``from /*c*/ "evil-pkg"``), escaped specifiers
# (``"node:child_\u0070rocess"``), query/percent/backslash
# specifiers all evaded the fifteenth-batch graph. Seventeenth
# C: the restricted charset still let ``"evil!pkg"`` and
# ``"evil\u{70}kg"`` through unmatched -- capture the whole
# quoted specifier and let the canonical-form checks refuse
# it; a specifier Node would resolve is never invisible here.
_SPECIFIER_RE = re.compile(
    r"""(?:\bfrom|\bimport)""" + _GAP + r"""\(?""" + _GAP +
    # Relative specifiers may carry a space (a shipped file
    # name may); bare specifiers may not, and excluding
    # whitespace there keeps string data like "from", ", "
    # from reading as an import.
    r"""["'](\.\.?/[^"'\n]+|[^"'\s]+)["']""", re.DOTALL)
_DYNAMIC_NONLITERAL_RE = re.compile(
    r"\bimport" + _GAP + r"\(\s*(?![\"'])", re.DOTALL)
_REQUIRE_RE = re.compile(
    # Optional-call and tagged-template forms execute the same
    # loader (eighteenth C): require?.("fs"), require`fs`.
    r"\b(?:require|createRequire)" + _GAP +
    r"(?:\(|\?\.|`)", re.DOTALL)
# Dynamic-code escape surface (sixteenth C), same class as the
# fifteenth-batch require/createRequire refusal: eval/Function
# compile code outside the static graph, process.dlopen loads
# native code, import.meta.resolve resolves unregistered
# specifiers for a later non-literal import. Seventeenth C:
# comments between the name and the parenthesis, bracket-form
# globalThis["eval"]/["Function"], constructor.constructor
# (the Function constructor by another name) and
# process.binding/_linkedBinding (internal native modules)
# evaded the name-and-paren form.
_DYNAMIC_CODE_RE = re.compile(
    # Value forms (eighteenth C): const e = eval / (0, eval)(...)
    # / const F = Function never put a parenthesis after the
    # name, and eval?.(...) / eval`...` execute identically.
    # Quoted occurrences ("eval" program-name data, the
    # skill-draft detection regex /\b(eval|exec)\s*\(/) are not
    # the identifier and stay allowed.
    r"(?<![\w$.\"'])(?:eval|Function)(?![\w$\"'|])"
    r"|\bdlopen\b|\bWebAssembly\b"
    r"|import" + _GAP + r"\." + _GAP + r"meta" + _GAP +
    r"\." + _GAP + r"resolve" + _GAP + r"\("
    # Bracket access on globalThis/process (eighteenth C):
    # globalThis["ev" + "al"] and process["dlopen"] name no
    # literal the earlier forms could see. Dot access to
    # registered members (process.env) is unaffected.
    r"|\b(?:globalThis|process)" + _GAP + r"\["
    r"|\bglobalThis" + _GAP + r"\." + _GAP +
    r"(?:eval|Function)\b"
    # Any .constructor / ["constructor"] reach (eighteenth
    # C): (async () => {}).constructor is the AsyncFunction
    # constructor; class constructor definitions carry no dot.
    r"|\." + _GAP + r"constructor\b"
    r"|\[" + _GAP + r"""["']constructor["']""" + _GAP + r"\]"
    # Computed concat property access names nothing literal
    # (eighteenth C): ["constr" + "uctor"] reaches the same
    # constructor; no shipped core uses the form.
    r"|\[" + _GAP + r"""["'][^"'\n]*["']""" + _GAP + r"\+"
    # Computed concat property access names nothing literal
    # (eighteenth C): ["constr" + "uctor"] reaches the same
    # constructor; no shipped core uses the form.
    r"|\[" + _GAP + r"""["'][^"'\n]*["']""" + _GAP + r"\+"
    r"|\bprocess" + _GAP + r"\." + _GAP +
    r"(?:binding|_linkedBinding|dlopen)\b"
    r"|\bReflect" + _GAP + r"\." + _GAP +
    r"(?:get|apply)" + _GAP + r"\(" + _GAP +
    r"(?:globalThis|process)\b",
    re.DOTALL)
_UNICODE_ESCAPE_RE = re.compile(
    r"\\u(?:\{([0-9a-fA-F]+)\}|([0-9a-fA-F]{4}))")


def _decode_identifier_escapes(text: str) -> str:
    """Unicode-escaped identifiers execute as the plain name
    (eighteenth C): ev\\u0061l("...") is eval to Node and was
    invisible to every name-based scan. Decode escapes before
    the dynamic-code/require scans only; specifier scans keep
    the original text (escaped specifiers stay non-canonical).
    """
    def _replace(match: re.Match) -> str:
        digits = match.group(1) or match.group(2)
        try:
            char = chr(int(digits, 16))
        except (ValueError, OverflowError):
            return match.group(0)
        return char if char.isalnum() or char in "_$" \
            else match.group(0)
    return _UNICODE_ESCAPE_RE.sub(_replace, text)
_NODE_SPECIFIER_RE = re.compile(r"node:[a-z0-9_]+(?:/[a-z0-9_]+)?")
#: Shipped TS reachable only from its test file, registered in
#: NOTICE/SBOM as the Hermes hardline port; every other shipped
#: core must be reachable from server.ts (sixteenth C) or it is
#: unregistered dead code riding the payload.
_TEST_ONLY_CORES = {"src/security/command-hardline.ts",
                    # OpenClaw host reverse-callback proxy
                    # (2026-12-23 ruling (a)): test-only until
                    # agent.step wiring acceptance; not
                    # reachable from server.ts by design.
                    "src/runtime/host-callback.ts",
                    # OpenClaw agent-core callback adapter face
                    # (residual slice A 2026-12-25): StreamFn/
                    # CompleteSimpleFn/AgentTool shapes over the
                    # host proxy; test-only until agent.step
                    # wiring acceptance, same as host-callback.
                    "src/runtime/agent-core-callbacks.ts"} | _OPENCLAW_PAYLOAD_SUBSET



def _is_type_only_import(text: str, specifier_match_start: int) -> bool:
    """Type-only import/export of a specifier (twenty-fifth C).

    ``import type { Socket } from "node:net"`` is erased at
    runtime -- no module is loaded, so the escape-builtin
    denylist must not refuse it (the staging probe aborted on
    server.ts's Socket type). A value import, a mixed
    ``import net, { type Socket }`` and a dynamic import all
    load the module and stay refused. Only the clause between
    the last statement boundary and the specifier is examined.
    """
    head = text[:specifier_match_start]
    boundary = max(head.rfind(";"), head.rfind("\n\n"))
    clause = head[boundary + 1:]
    keyword = None
    for match in re.finditer(r"\b(import|export)\b", clause):
        keyword = match
    if keyword is None:
        return False
    rest = clause[keyword.end():]
    # Strip comments so import /*c*/ type still reads type-only.
    rest = re.sub(r"/\*.*?\*/|//[^\n]*", " ", rest, flags=re.DOTALL)
    if re.match(r"\s+type\b", rest):
        # import type X / import type {X} / export type {X};
        # but `import type from "x"` binds a value named type.
        return not re.match(r"\s+type\s+from\b", rest + " from")
    brace = re.search(r"^\s*\{([^{}]*)\}\s*$", rest)
    if brace and keyword.group(1) == "import":
        entries = [e.strip() for e in brace.group(1).split(",")
                   if e.strip()]
        return bool(entries) and all(
            re.match(r"type\b", e) for e in entries)
    return False

def sidecar_import_problems(sidecar_root: Path) -> list[str]:
    """sidecar 静态导入图（第十五批 C，组装门与 stage 共用）。

    零 npm 依赖契约此前只有 package.json 一道门：TS 里写裸包
    导入、逃逸到 sidecar 外、指向缺失/.test.ts（随包集排除
    测试文件）或非字面动态 import，全链放行，装完 Node 解析
    才爆或拉入包外代码。静态字面导入只许 node: 内置（逃逸
    面除外）与 sidecar/src 内存在的非测试 .ts（大小写精确，
    Windows 不敏感解析掩盖的拼写错误在此拦）。
    """
    problems: list[str] = []
    sidecar_root = Path(sidecar_root)
    src_root = sidecar_root / "src"
    if not src_root.is_dir():
        return ["sidecar/src 缺失，导入图无法复核"]
    graph: dict[str, list[str]] = {}
    for path in sorted(src_root.rglob("*.ts")):
        if path.name.endswith(".test.ts") or path.is_symlink() \
                or not path.is_file():
            continue
        rel = path.relative_to(sidecar_root).as_posix()
        graph.setdefault(rel, [])
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue  # UTF-8 门另报
        if _DYNAMIC_NONLITERAL_RE.search(text):
            problems.append(
                f"sidecar {rel} 含非字面动态 import（导入图不可核）")
        decoded = _decode_identifier_escapes(text)
        if _REQUIRE_RE.search(decoded):
            problems.append(
                f"sidecar {rel} 含 require/createRequire"
                "（CJS 逃逸面不进静态导入图）")
        if _DYNAMIC_CODE_RE.search(decoded):
            problems.append(
                f"sidecar {rel} 含 eval/Function/dlopen/"
                "import.meta.resolve 动态代码逃逸面")
        if rel == _ASYNC_HOOKS_ONLY_FILE:
            for api in _ASYNC_HOOKS_FORBIDDEN_APIS:
                if api in decoded:
                    problems.append(
                        f"sidecar {rel} 含 async_hooks 仪器面 {api}"
                        "（payload A 只许 AsyncLocalStorage）")
        if rel == _VM_COMPILE_ONLY_FILE:
            for api in _VM_EXECUTION_APIS:
                if api in decoded:
                    problems.append(
                        f"sidecar {rel} 含 vm 执行面 {api}"
                        "（js.syntax_check 只编译不执行）")
        for spec_match in _SPECIFIER_RE.finditer(text):
            specifier = spec_match.group(1)
            if specifier.startswith("node:"):
                # Canonical form only (sixteenth C): an escaped
                # or query-bearing node: specifier resolves in
                # Node but names no registered builtin here.
                if not _NODE_SPECIFIER_RE.fullmatch(specifier):
                    problems.append(
                        f"sidecar {rel} 导入非规范 node: 说明符 "
                        f"{specifier!r}")
                    continue
                builtin = specifier[5:].split("/")[0]
                if builtin in _NODE_ESCAPE_BUILTINS and not (
                        builtin == "vm" and rel == _VM_COMPILE_ONLY_FILE
                ) and not (
                        builtin == "async_hooks"
                        and rel == _ASYNC_HOOKS_ONLY_FILE
                ) and not _is_type_only_import(text, spec_match.start()):
                    problems.append(
                        f"sidecar {rel} 导入 node:{builtin} 逃逸面内置")
                continue
            if not specifier.startswith(("./", "../")):
                problems.append(
                    f"sidecar {rel} 导入未登记裸包/绝对路径 "
                    f"{specifier!r}（零 npm 依赖契约）")
                continue
            target = posixpath.normpath(posixpath.join(
                posixpath.dirname(rel), specifier))
            if not target.startswith("src/") or \
                    not target.endswith(".ts") or \
                    target.endswith(".test.ts"):
                problems.append(
                    f"sidecar {rel} 导入逃逸/非随包目标 "
                    f"{specifier!r}")
            elif not (sidecar_root / target).is_file():
                problems.append(
                    f"sidecar {rel} 导入缺失目标 {specifier!r}")
            else:
                graph[rel].append(target)
    # Reachability (sixteenth C): a shipped core nothing imports
    # from the entry is unregistered dead code in the payload --
    # a new core whose server wiring was forgotten staged and
    # shipped silently. The one registered test-only core is
    # excepted by name, not by shape.
    reachable: set[str] = set()
    stack = ["src/server.ts"]
    while stack:
        current = stack.pop()
        if current in reachable or current not in graph:
            continue
        reachable.add(current)
        stack.extend(graph[current])
    for rel in sorted(set(graph) - reachable - _TEST_ONLY_CORES):
        problems.append(
            f"sidecar {rel} 自入口 server.ts 不可达"
            "（未登记孤儿核心不随包）")
    return problems


def payload_case_variant_problems(app_root: Path) -> list[str]:
    """随包面外层大小写变体（第十五批 C，组装门与 stage 共用）。

    sidecar 内部大小写碰撞第十四批已拦，但 app 根的 Sidecar/
    Runtime-Node 变体目录、packaging 内 manifest 变体文件在
    Linux 与正件共存、NTFS 解包时同名碰撞或静默覆盖。
    """
    problems: list[str] = []
    app_root = Path(app_root)
    surfaces = (
        (app_root, {"sidecar", "runtime-node", "packaging",
                    "compliance", "go-engine"}),
        (app_root / "go-engine", {"bin"}),
        (app_root / "go-engine" / "bin",
         {"jarvis-go-engine.exe"}),
        (app_root / "packaging", {"dual-engine-manifest.json"}),
        (app_root / "compliance", {"DUAL-ENGINE-SBOM.json"}),
    )
    for directory, names in surfaces:
        if not directory.is_dir() or directory.is_symlink():
            continue
        for entry in directory.iterdir():
            # Win32 strips trailing dots/spaces per segment
            # (sixteenth C): "sidecar " / "packaging." collide
            # with the registered name on extraction exactly
            # like a case variant does.
            folded = unicodedata.normalize(
                "NFC", entry.name).rstrip(". ").casefold()
            if folded in names and entry.name not in names:
                problems.append(
                    "双引擎随包面大小写变体件（Windows 同名碰撞）"
                    f"{entry.relative_to(app_root).as_posix()}")
    return problems


#: tsconfig 登记形态（第十四批 C）：erasable TS 直跑面，
#: module/allowJs 等漂移此前从不解析、随包静默。
_TSCONFIG = {
    "compilerOptions": {
        "target": "ES2024",
        "module": "NodeNext",
        "moduleResolution": "NodeNext",
        "lib": ["ES2024"],
        "strict": True,
        "noEmit": True,
        "allowImportingTsExtensions": True,
        "erasableSyntaxOnly": True,
        "verbatimModuleSyntax": True,
        "forceConsistentCasingInFileNames": True,
        "skipLibCheck": True,
    },
    "include": ["src/**/*.ts"],
}


def sidecar_static_problems(sidecar_root: Path) -> list[str]:
    """sidecar 静态登记件（第十四批 C，组装门与 stage 共用）。

    tsconfig.json 在位且形态恰为登记集、NOTICE.md 在位带
    登记头且有效 UTF-8——此前两者缺失/漂移在源与 payload
    同漂移时全链放行，第三方归属与 TS 直跑形态静默错位。
    """
    problems: list[str] = []
    sidecar_root = Path(sidecar_root)
    tsconfig = sidecar_root / "tsconfig.json"
    if not tsconfig.is_file() or tsconfig.is_symlink():
        problems.append("sidecar/tsconfig.json 缺失或是符号链接")
    else:
        parsed = _load_json(tsconfig, problems, "sidecar/tsconfig.json")
        if parsed is not None and parsed != _TSCONFIG:
            problems.append(
                "sidecar/tsconfig.json 形态应恰为登记集"
                "（NodeNext/erasableSyntaxOnly 直跑面）")
    notice = sidecar_root / "NOTICE.md"
    if not notice.is_file() or notice.is_symlink():
        problems.append("sidecar/NOTICE.md 缺失或是符号链接")
    else:
        try:
            text = notice.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            problems.append(f"sidecar/NOTICE.md 无法按 UTF-8 读取：{exc}")
        else:
            if not text.startswith(
                    "# Dual-engine sidecar third-party notices"):
                problems.append(
                    "sidecar/NOTICE.md 缺登记头"
                    "（第三方归属登记面漂移）")
            # Attribution completeness (sixteenth C): the header
            # alone passed with every attribution line deleted.
            # Each shipped core's stem must be named (brace forms
            # like approval/{computer-ask,...}.ts name the stem);
            # the two first-party dispatchers carry no upstream
            # attribution and are excepted by name.
            src_root = sidecar_root / "src"
            if src_root.is_dir():
                for path in sorted(src_root.rglob("*.ts")):
                    if path.name.endswith(".test.ts") or \
                            path.is_symlink() or not path.is_file():
                        continue
                    if path.stem in ("approval-dispatch",
                                     "security-dispatch"):
                        continue
                    if path.stem not in text:
                        problems.append(
                            "sidecar/NOTICE.md 未登记随包核心 "
                            f"{path.relative_to(sidecar_root).as_posix()}"
                            "（第三方归属登记不完整）")
    return problems


#: Per-file size ceiling for shipped sidecar text (sixteenth
#: C): the largest real core is ~36 KB and NOTICE ~12 KB; a
#: multi-MB comment/blob appended to a registered file passed
#: every shape/import gate and bloated the payload silently.
MAX_SIDECAR_FILE_BYTES = 1_000_000


def _load_json(path: Path, problems: List[str], label: str) -> Optional[dict]:
    try:
        data = strict_json_loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problems.append(f"{label} 无法解析：{exc}")
        return None
    if not isinstance(data, dict):
        problems.append(f"{label} 必须是 JSON 对象")
        return None
    return data


def _section(data: dict, key: str, problems: List[str],
             label: str) -> dict:
    value = data.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        problems.append(f"{label}.{key} 必须是 JSON 对象")
        return {}
    return value


def _sidecar_relset(root: Path) -> set:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and not path.name.endswith(".test.ts")
        and "node_modules" not in path.relative_to(root).parts
    }


#: Registered component identity set, exact (eighteenth C):
#: the root-SBOM cross-check only proves the two registrations
#: agree with each other -- a coordinated drift (same fake
#: upstream commit in both) passed every gate. A new core
#: registers its identity here in the same batch that adds
#: the component, root SBOM entry and NOTICE line.
_REGISTERED_COMPONENTS = {
    ('node', '24.24.0', 'MIT', 'runtime', 'append', 'node'),
    ('rakazo', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-computer-recovery'),
    ('cpython', '3.12.14', 'PSF-2.0', 'runtime', 'already_registered_native', 'cpython'),
    ('jarvis-node-sidecar', '1.0.0', 'Proprietary', 'first_party', 'append', 'jarvis-node-sidecar'),
    ('openmausbot', 'a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11', 'Apache-2.0', 'upstream_security_port', 'append', 'openmausbot/dual-engine-permission-command'),
    ('openclaw', '66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b', 'MIT', 'upstream_security_port', 'append', 'openclaw/dual-engine-bind-spec'),
    ('openclaw-agent-loop-payload', '66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b', 'MIT', 'upstream_core_port', 'append', 'openclaw/dual-engine-agent-loop-payload'),
    ('hermes-agent', 'f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785', 'MIT', 'upstream_security_port', 'append', 'hermes/dual-engine-command-hardline'),
    ('paperclip', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_governance_model', 'append', 'paperclip/dual-engine-governance-form'),
    ('rakazo-computer-idle-wake', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-computer-idle-wake'),
    ('rakazo-routines-schedule', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-routines-schedule'),
    ('paperclip-budget-policy', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-budget-policy'),
    ('rakazo-account-email', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-account-email'),
    ('rakazo-member-policy', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-member-policy'),
    ('rakazo-message-pages', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-message-pages'),
    ('hermes-skill-draft', 'f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785', 'MIT', 'upstream_core_port', 'append', 'hermes/dual-engine-skill-draft'),
    ('openmausbot-skill-package-plan', 'a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11', 'Apache-2.0', 'upstream_core_port', 'append', 'openmausbot/dual-engine-skill-package-plan'),
    ('paperclip-workflow-definition', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-workflow-definition'),
    ('rakazo-natural-schedule', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-natural-schedule'),
    ('rakazo-reminder-time', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-reminder-time'),
    ('paperclip-bot-patrol', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-bot-patrol'),
    ('paperclip-audit-reconcile', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-audit-reconcile'),
    ('hermes-data-retention', 'f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785', 'MIT', 'upstream_core_port', 'append', 'hermes/dual-engine-data-retention'),
    ('paperclip-knowledge-abstention', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-knowledge-abstention'),
    ('paperclip-license-assessment', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-license-assessment'),
    ('agno-review-debate', '913d32f069ad1f7762e12e010662a1cb4a6b2aa8', 'Apache-2.0', 'upstream_core_port', 'append', 'agno/dual-engine-review-debate'),
    ('crewai-review-debate', 'bb07bbc1418718aea632550b16b7ec3194f1f46e', 'MIT', 'upstream_core_port', 'append', 'crewai/dual-engine-review-debate'),
    ('paperclip-version-change', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-version-change'),
    ('paperclip-intel-proposal', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-proposal'),
    ('paperclip-probation-gate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-probation-gate'),
    ('paperclip-intel-capability', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-capability'),
    ('paperclip-vendor-preset', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-vendor-preset'),
    ('paperclip-series-forecast', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-series-forecast'),
    ('paperclip-descriptive-stats', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-descriptive-stats'),
    ('paperclip-artifact-report', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-artifact-report'),
    ('paperclip-rate-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-rate-judgement'),
    ('paperclip-evaluation-metrics', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-evaluation-metrics'),
    ('paperclip-agreement-metrics', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-agreement-metrics'),
    ('paperclip-ops-token-report', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ops-token-report'),
    ('paperclip-evaluation-report', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-evaluation-report'),
    ('paperclip-fleet-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-fleet-status'),
    ('paperclip-radar-assessment', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-radar-assessment'),
    ('paperclip-cost-anomaly', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-anomaly'),
    ('paperclip-sizing-estimate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-sizing-estimate'),
    ('paperclip-planner-contract', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-planner-contract'),
    ('paperclip-l10k-benchmark', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-l10k-benchmark'),
    ('paperclip-key-limit', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-key-limit'),
    ('paperclip-governance-dispatch', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-governance-dispatch'),
    ('paperclip-automation-gate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-automation-gate'),
    ('paperclip-resource-steward', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-resource-steward'),
    ('paperclip-retention-policy', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-retention-policy'),
    ('paperclip-retention-planning', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-retention-planning'),
    ('paperclip-update-channel', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-update-channel'),
    ('paperclip-avatar-presentation', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-avatar-presentation'),
    ('paperclip-update-policy', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-update-policy'),
    ('paperclip-compat-matrix', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-compat-matrix'),
    ('paperclip-support-ticket', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-support-ticket'),
    ('paperclip-plugin-migration', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-plugin-migration'),
    ('paperclip-twa-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-twa-status'),
    ('paperclip-voice-settings', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-voice-settings'),
    ('paperclip-goal-notify', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-goal-notify'),
    ('paperclip-push-ledger', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-push-ledger'),
    ('paperclip-backend-d-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-backend-d-status'),
    ('paperclip-ops-overview', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ops-overview'),
    ('paperclip-daily-summary', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-daily-summary'),
    ('paperclip-balance-alerts', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-balance-alerts'),
    ('paperclip-search-fusion', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-search-fusion'),
    ('paperclip-evidence-chain', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-evidence-chain'),
    ('paperclip-dashboard-analytics', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-dashboard-analytics'),
    ('paperclip-usage-grouping', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-usage-grouping'),
    ('paperclip-ledger-drilldown', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ledger-drilldown'),
    ('paperclip-ops-activity', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ops-activity'),
    ('paperclip-ops-guard', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ops-guard'),
    ('paperclip-ops-fleet', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ops-fleet'),
    ('paperclip-rss-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-rss-status'),
    ('paperclip-connectivity-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-connectivity-status'),
    ('paperclip-reasoning-params', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-reasoning-params'),
    ('paperclip-model-pick', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-model-pick'),
    ('paperclip-routing-quality', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-routing-quality'),
    ('paperclip-verification-verdict', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-verification-verdict'),
    ('paperclip-roster-payload', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-roster-payload'),
    ('paperclip-local-model', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-local-model'),
    ('paperclip-status-render', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-status-render'),
    ('paperclip-benchmark-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-benchmark-judgement'),
    ('rakazo-layout-ratios', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-layout-ratios'),
    ('paperclip-knowledge-gate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-knowledge-gate'),
    ('paperclip-verification-checklist', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-verification-checklist'),
    ('paperclip-health-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-health-judgement'),
    ('paperclip-release-record', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-release-record'),
    ('hermes-delegation-registry', 'f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785', 'MIT', 'upstream_core_port', 'append', 'hermes/dual-engine-delegation-registry'),
    ('paperclip-golden-gate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-golden-gate'),
    ('paperclip-alert-rule', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-alert-rule'),
    ('paperclip-deletion-proof', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-deletion-proof'),
    ('paperclip-breach-window', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-breach-window'),
    ('paperclip-selfupgrade-state', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-selfupgrade-state'),
    ('paperclip-backup-retention', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-backup-retention'),
    ('paperclip-decision-twin', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-decision-twin'),
    ('paperclip-working-memory', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-working-memory'),
    ('paperclip-golden-regression', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-golden-regression'),
    ('paperclip-model-discovery', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-model-discovery'),
    ('paperclip-separation-audit', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-separation-audit'),
    ('paperclip-console-contract', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-console-contract'),
    ('paperclip-selfmod-evidence', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-selfmod-evidence'),
    ('paperclip-subtitle-segments', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-subtitle-segments'),
    ('paperclip-safe-name', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-safe-name'),
    ('paperclip-notify-shorten', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-notify-shorten'),
    ('paperclip-briefing-speech', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-briefing-speech'),
    ('paperclip-assignment-select', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-assignment-select'),
    ('paperclip-skill-usage', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-usage'),
    ('paperclip-skill-manifest', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-manifest'),
    ('paperclip-economy-billing', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-economy-billing'),
    ('paperclip-usage-report', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-usage-report'),
    ('paperclip-forecast-presentation', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-forecast-presentation'),
    ('paperclip-scenario-defaults', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-scenario-defaults'),
    ('paperclip-anomaly-thresholds', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-anomaly-thresholds'),
    ('paperclip-task-dimensions', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-task-dimensions'),
    ('paperclip-usage-spend', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-usage-spend'),
    ('paperclip-evaluation-aggregate', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-evaluation-aggregate'),
    ('paperclip-memory-sleep', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-memory-sleep'),
    ('paperclip-death-diagnosis', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-death-diagnosis'),
    ('paperclip-log-cluster', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-log-cluster'),
    ('paperclip-contract-expiry', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-contract-expiry'),
    ('paperclip-inbox-triage', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-inbox-triage'),
    ('paperclip-ledger-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ledger-judgement'),
    ('paperclip-document-limits', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-document-limits'),
    ('paperclip-mcp-preset', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-mcp-preset'),
    ('paperclip-offline-status', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-offline-status'),
    ('paperclip-chat-nav', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-chat-nav'),
    ('paperclip-owner-entries', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-owner-entries'),
    ('paperclip-plugin-list', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-plugin-list'),
    ('paperclip-meeting-link', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-meeting-link'),
    ('paperclip-project-summary', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-project-summary'),
    ('paperclip-connect-apps-summary', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-connect-apps-summary'),
    ('paperclip-employee-quality', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-employee-quality'),
    ('paperclip-team-summary', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-team-summary'),
    ('paperclip-upstream-error', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-upstream-error'),
    ('paperclip-file-classify', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-file-classify'),
    ('paperclip-model-failure-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-model-failure-judgement'),
    ('paperclip-difficulty-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-difficulty-judgement'),
    ('paperclip-perception-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-perception-judgement'),
    ('paperclip-rebuttal-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-rebuttal-judgement'),
    ('paperclip-routine-config-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-routine-config-judgement'),
    ('paperclip-office-layout-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-office-layout-judgement'),
    ('paperclip-registry-field-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-registry-field-judgement'),
    ('paperclip-scenario-validation-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-scenario-validation-judgement'),
    ('paperclip-org-snapshot-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-org-snapshot-judgement'),
    ('paperclip-seo-structure-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-seo-structure-judgement'),
    ('paperclip-org-template-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-org-template-judgement'),
    ('paperclip-skill-dependency-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-dependency-judgement'),
    ('paperclip-skill-draft-review-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-draft-review-judgement'),
    ('paperclip-knowledge-chunk-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-knowledge-chunk-judgement'),
    ('paperclip-upgrade-file-manifest-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-upgrade-file-manifest-judgement'),
    ('paperclip-markdown-structure-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-markdown-structure-judgement'),
    ('paperclip-deep-research-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-deep-research-judgement'),
    ('paperclip-cost-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-cli-judgement'),
    ('paperclip-org-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-org-cli-judgement'),
    ('paperclip-solution-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-solution-cli-judgement'),
    ('paperclip-reminders-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-reminders-cli-judgement'),
    ('paperclip-plan-steps-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-plan-steps-judgement'),
    ('paperclip-radar-ingest-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-radar-ingest-judgement'),
    ('paperclip-llm-evaluation-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-llm-evaluation-judgement'),
    ('paperclip-code-graph-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-code-graph-judgement'),
    ('paperclip-daily-brief-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-daily-brief-judgement'),
    ('paperclip-chaos-drill-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-chaos-drill-judgement'),
    ('paperclip-cost-metering-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-metering-judgement'),
    ('paperclip-suggest-c-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-suggest-c-judgement'),
    ('paperclip-github-digest-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-github-digest-judgement'),
    ('paperclip-shell-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-shell-cli-judgement'),
    ('paperclip-media-image-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-media-image-judgement'),
    ('paperclip-media-video-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-media-video-judgement'),
    ('paperclip-pdf-render-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pdf-render-judgement'),
    ('paperclip-llm-json-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-llm-json-judgement'),
    ('paperclip-barcode-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-barcode-judgement'),
    ('paperclip-intel-budget-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-budget-judgement'),
    ('paperclip-system-jobs-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-system-jobs-judgement'),
    ('paperclip-intel-weekly-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-weekly-judgement'),
    ('paperclip-cost-anomaly-job-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-anomaly-job-judgement'),
    ('paperclip-tick-trigger-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-tick-trigger-judgement'),
    ('paperclip-voice-translate-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-voice-translate-judgement'),
    ('paperclip-ocr-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ocr-judgement'),
    ('paperclip-diarization-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-diarization-judgement'),
    ('paperclip-audio-decode-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-audio-decode-judgement'),
    ('paperclip-tts-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-tts-judgement'),
    ('paperclip-session-lifecycle-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-session-lifecycle-judgement'),
    ('paperclip-brand-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-brand-judgement'),
    ('paperclip-skill-frontmatter-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-frontmatter-judgement'),
    ('paperclip-name-clean-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-name-clean-judgement'),
    ('paperclip-datetime-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-datetime-tool-judgement'),
    ('paperclip-knowledge-filetype-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-knowledge-filetype-judgement'),
    ('paperclip-memory-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-memory-tool-judgement'),
    ('paperclip-code-runner-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-code-runner-judgement'),
    ('paperclip-research-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-research-tool-judgement'),
    ('paperclip-builtin-wrapper-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-builtin-wrapper-judgement'),
    ('paperclip-byte-format-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-byte-format-judgement'),
    ('paperclip-csv-guard-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-csv-guard-judgement'),
    ('paperclip-pkce-verifier-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pkce-verifier-judgement'),
    ('paperclip-multipart-form-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-multipart-form-judgement'),
    ('paperclip-canary-gate-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-canary-gate-judgement'),
    ('paperclip-capacity-budget-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-capacity-budget-judgement'),
    ('paperclip-disk-full-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-disk-full-judgement'),
    ('paperclip-semver-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-semver-judgement'),
    ('paperclip-dr-readiness-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-dr-readiness-judgement'),
    ('paperclip-office-scheduling-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-office-scheduling-judgement'),
    ('paperclip-office-meeting-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-office-meeting-judgement'),
    ('paperclip-office-doc-comments-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-office-doc-comments-judgement'),
    ('paperclip-life-study-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-study-judgement'),
    ('paperclip-data-anomaly-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-data-anomaly-judgement'),
    ('paperclip-data-report-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-data-report-judgement'),
    ('paperclip-topo-sort-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-topo-sort-judgement'),
    ('paperclip-edge-readiness-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-edge-readiness-judgement'),
    ('paperclip-collab-edit-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-collab-edit-judgement'),
    ('paperclip-adapter-catalog-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-adapter-catalog-judgement'),
    ('paperclip-connections-status-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-connections-status-judgement'),
    ('rakazo-computer-status-judgement', '1cf4ae3349e602973d8212eb30edb941a26698b3', 'Apache-2.0', 'upstream_core_port', 'append', 'rakazo/dual-engine-computer-status-judgement'),
    ('paperclip-skill-library-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-library-judgement'),
    ('paperclip-phishing-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-phishing-judgement'),
    ('paperclip-path-rewrite-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-path-rewrite-judgement'),
    ('paperclip-memory-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-memory-cli-judgement'),
    ('paperclip-email-rules-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-email-rules-judgement'),
    ('paperclip-opinion-monitor-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-opinion-monitor-judgement'),
    ('paperclip-contract-review-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-contract-review-judgement'),
    ('paperclip-support-draft-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-support-draft-judgement'),
    ('paperclip-simultaneous-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-simultaneous-judgement'),
    ('paperclip-social-queue-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-social-queue-judgement'),
    ('paperclip-music-playlists-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-music-playlists-judgement'),
    ('paperclip-agent-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-agent-cli-judgement'),
    ('paperclip-skill-binding-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-binding-judgement'),
    ('paperclip-rss-subscription-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-rss-subscription-judgement'),
    ('paperclip-correction-rules-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-correction-rules-judgement'),
    ('paperclip-life-health-remind-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-health-remind-judgement'),
    ('paperclip-supplier-compare-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-supplier-compare-judgement'),
    ('paperclip-intel-report-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-report-judgement'),
    ('paperclip-model-registry-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-model-registry-judgement'),
    ('paperclip-ai-distill-retrieval-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ai-distill-retrieval-judgement'),
    ('paperclip-reasoning-chain-of-thought-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-reasoning-chain-of-thought-judgement'),
    ('paperclip-reasoning-deductive-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-reasoning-deductive-judgement'),
    ('paperclip-image-format-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-image-format-judgement'),
    ('paperclip-desktop-firewall-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-desktop-firewall-judgement'),
    ('paperclip-desktop-about-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-desktop-about-judgement'),
    ('paperclip-audio-metadata-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-audio-metadata-judgement'),
    ('paperclip-midi-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-midi-judgement'),
    ('paperclip-ingest-job-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ingest-job-judgement'),
    ('paperclip-event-json-safe-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-event-json-safe-judgement'),
    ('paperclip-signal-coalesce-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-signal-coalesce-judgement'),
    ('paperclip-kernels-registry-lookup-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-registry-lookup-judgement'),
    ('paperclip-kernels-init-shutdown-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-init-shutdown-judgement'),
    ('paperclip-kernels-transition-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-transition-judgement'),
    ('paperclip-kernels-drive-all-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-drive-all-judgement'),
    ('paperclip-kernels-snapshot-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-snapshot-judgement'),
    ('paperclip-kernels-lifecycle-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-kernels-lifecycle-judgement'),
    ('paperclip-alerts-list-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-alerts-list-judgement'),
    ('paperclip-owner-summary-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-owner-summary-judgement'),
    ('paperclip-competitor-watch-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-competitor-watch-judgement'),
    ('paperclip-invoice-fields-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-invoice-fields-judgement'),
    ('paperclip-intel-recommend-intent-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-recommend-intent-judgement'),
    ('paperclip-intel-evaluate-plan-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-evaluate-plan-judgement'),
    ('paperclip-context-budget-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-context-budget-judgement'),
    ('paperclip-intel-decision-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-intel-decision-judgement'),
    ('paperclip-duration-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-duration-value-judgement'),
    ('paperclip-pitch-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pitch-value-judgement'),
    ('paperclip-timbre-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-timbre-value-judgement'),
    ('paperclip-rate-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-rate-value-judgement'),
    ('paperclip-delivery-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-delivery-value-judgement'),
    ('paperclip-price-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-price-value-judgement'),
    ('paperclip-speech-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-speech-value-judgement'),
    ('paperclip-budget-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-budget-value-judgement'),
    ('paperclip-cost-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-value-judgement'),
    ('paperclip-checkpoint-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-checkpoint-value-judgement'),
    ('paperclip-usage-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-usage-value-judgement'),
    ('paperclip-remote-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-remote-value-judgement'),
    ('paperclip-circuit-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-circuit-value-judgement'),
    ('paperclip-voice-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-voice-value-judgement'),
    ('paperclip-callback-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-callback-value-judgement'),
    ('paperclip-warning-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-warning-value-judgement'),
    ('paperclip-volume-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-volume-value-judgement'),
    ('paperclip-bool-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-bool-value-judgement'),
    ('paperclip-count-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-count-value-judgement'),
    ('paperclip-size-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-size-value-judgement'),
    ('paperclip-ratio-value-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-ratio-value-judgement'),
    ('paperclip-money-amount-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-money-amount-judgement'),
    ('paperclip-pagination-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pagination-judgement'),
    ('paperclip-expiry-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-expiry-judgement'),
    ('paperclip-pool-bounds-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pool-bounds-judgement'),
    ('paperclip-error-detail-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-error-detail-judgement'),
    ('paperclip-acl-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-acl-judgement'),
    ('paperclip-totp-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-totp-judgement'),
    ('paperclip-tech-api-debug-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-tech-api-debug-judgement'),
    ('paperclip-tech-db-guard-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-tech-db-guard-judgement'),
    ('paperclip-money-time-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-money-time-judgement'),
    ('paperclip-global-legacy-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-global-legacy-judgement'),
    ('paperclip-upload-scan-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-upload-scan-judgement'),
    ('paperclip-calendar-store-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-calendar-store-judgement'),
    ('paperclip-office-esign-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-office-esign-judgement'),
    ('paperclip-life-household-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-household-judgement'),
    ('paperclip-life-shopping-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-shopping-judgement'),
    ('paperclip-life-trips-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-trips-judgement'),
    ('paperclip-cost-routing-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-cost-routing-judgement'),
    ('paperclip-avatar-id-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-avatar-id-judgement'),
    ('paperclip-no-window-flags-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-no-window-flags-judgement'),
    ('paperclip-listener-remove-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-listener-remove-judgement'),
    ('paperclip-alert-sinks-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-alert-sinks-judgement'),
    ('paperclip-stop-log-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-stop-log-judgement'),
    ('paperclip-window-icon-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-window-icon-judgement'),
    ('paperclip-tray-icons-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-tray-icons-judgement'),
    ('paperclip-upgrade-version-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-upgrade-version-judgement'),
    ('paperclip-html-text-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-html-text-judgement'),
    ('paperclip-link-header-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-link-header-judgement'),
    ('paperclip-web-extract-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-web-extract-judgement'),
    ('paperclip-center-status-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-center-status-judgement'),
    ('paperclip-iso-time-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-iso-time-judgement'),
    ('paperclip-artifacts-cli-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-artifacts-cli-judgement'),
    ('paperclip-search-tokens-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-search-tokens-judgement'),
    ('paperclip-correction-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-correction-judgement'),
    ('paperclip-build-info-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-build-info-judgement'),
    ('paperclip-dependency-probe-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-dependency-probe-judgement'),
    ('paperclip-sqlite-no-mmap-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-sqlite-no-mmap-judgement'),
    ('paperclip-pid-probe-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-pid-probe-judgement'),
    ('paperclip-system-metrics-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-system-metrics-judgement'),
    ('paperclip-dead-letter-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-dead-letter-judgement'),
    ('paperclip-percentile-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-percentile-judgement'),
    ('paperclip-chunking-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-chunking-judgement'),
    ('paperclip-windowing-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-windowing-judgement'),
    ('paperclip-dated-archive-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-dated-archive-judgement'),
    ('paperclip-text-decode-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-text-decode-judgement'),
    ('paperclip-life-care-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-life-care-judgement'),
    ('paperclip-voice-turns-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-voice-turns-judgement'),
    ('paperclip-business-card-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-business-card-judgement'),
    ('paperclip-survey-analysis-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-survey-analysis-judgement'),
    ('paperclip-feature-flags-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-feature-flags-judgement'),
    ('paperclip-text-table-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-text-table-judgement'),
    ('paperclip-resumable-upload-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-resumable-upload-judgement'),
    ('paperclip-image-batch-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-image-batch-judgement'),
    ('paperclip-graph-summary-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-graph-summary-judgement'),
    ('paperclip-market-intel-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-market-intel-judgement'),
    ('openmausbot-activity-rows-judgement', 'a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11', 'Apache-2.0', 'upstream_core_port', 'append', 'openmausbot/dual-engine-activity-rows-judgement'),
    ('paperclip-team-reconcile-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-team-reconcile-judgement'),
    ('paperclip-causal-world-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-causal-world-judgement'),
    ('paperclip-date-shape-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-date-shape-judgement'),
    ('paperclip-deep-research-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-deep-research-tool-judgement'),
    ('paperclip-plugin-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-plugin-tool-judgement'),
    ('paperclip-media-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-media-tool-judgement'),
    ('paperclip-file-tool-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-file-tool-judgement'),
    ('paperclip-vad-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-vad-judgement'),
    ('paperclip-stt-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-stt-judgement'),
    ('paperclip-task-priority-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-task-priority-judgement'),
    ('paperclip-reminder-settings-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-reminder-settings-judgement'),
    ('paperclip-daily-run-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-daily-run-judgement'),
    ('paperclip-interval-chain-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-interval-chain-judgement'),
    ('paperclip-morning-briefing-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-morning-briefing-judgement'),
    ('paperclip-content-patrol-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-content-patrol-judgement'),
    ('paperclip-skill-record-judgement', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-skill-record-judgement'),
    ('paperclip-teach-draft', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-teach-draft'),
    ('paperclip-aggregate-result', '76e93e69032b5e95ea6023fbfba7c8f02b5ffb77', 'MIT', 'upstream_core_port', 'append', 'paperclip/dual-engine-aggregate-result'),
    ('openclaw-utf16-slice', '66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b', 'MIT', 'upstream_core_port', 'append', 'openclaw/dual-engine-utf16-slice'),
    ('jarvis-go-engine', '1.0.0', 'Proprietary', 'first_party', 'append', 'jarvis-go-engine'),
    ('typebox', '1.4.5', 'MIT', 'vendored_dependency', 'append', 'typebox'),
    ('libphonenumber-js', '1.13.17', 'MIT', 'vendored_dependency', 'append', 'libphonenumber-js'),
}


#: Vendored runtime dependencies (OpenClaw vendor slice A,
#: 2026-12-23): typebox/libphonenumber-js sources ship with the
#: app tree beside the OpenClaw cores, never as node_modules.
#: Each tree is pinned by file count + tree sha256 over sorted
#: "relpath\\0file-sha256" lines; a coordinated drift of the
#: sources, manifest and SBOM still fails here until this
#: registry moves in the same batch.
_VENDORED_DEPS = {
    "typebox": {
        "version": "1.4.5",
        "root": "src/integrations/openclaw/ts_runtime/vendor/deps/typebox",
        "files": 1371,
        "tree_sha256": (
            "752b6d4d69efc18f0ffc97ca6029e25e1b5e3101feb7c0a6d7430c9"
            "1637d330b"),
    },
    "libphonenumber-js": {
        "version": "1.13.17",
        "root": (
            "src/integrations/openclaw/ts_runtime/vendor/deps/"
            "libphonenumber-js"),
        "files": 97,
        "tree_sha256": (
            "6b6165a131da1c6cde230340c7b34ea842ddfd505130e96c5815a55"
            "2e671c43b"),
    },
}
_BARE_DEP_SPECIFIER_RE = re.compile(
    r"""["'](?:typebox|libphonenumber-js)(?:/[^"']*)?["']""")
_RELATIVE_SPECIFIER_RE = re.compile(
    r"""(?:from|import)\s*\(?\s*["'](\.[^"']+)["']""")


def vendored_deps_problems(source_root: Path) -> list[str]:
    """Vendored dep trees exact (OpenClaw vendor slice A).

    Skipped only where the ts_runtime tree is absent (payload
    surfaces that never carried it); where present, each tree
    must match its registered count/tree hash, carry no
    node_modules/symlink/test file, its package.json must name
    the pinned version, every relative import inside the deps
    must resolve, and the OpenClaw cores must not reintroduce
    bare typebox/libphonenumber-js specifiers (which would
    silently require node_modules at runtime).
    """
    source_root = Path(source_root)
    ts_runtime = (source_root / "src" / "integrations" /
                  "openclaw" / "ts_runtime")
    if not ts_runtime.is_dir():
        return []
    problems: list[str] = []
    for name, registered in _VENDORED_DEPS.items():
        root = source_root / registered["root"]
        if not root.is_dir() or root.is_symlink():
            problems.append(
                f"vendored dependency {name} tree missing: "
                f"{registered['root']}")
            continue
        files = []
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root).as_posix()
            if "node_modules" in path.relative_to(root).parts:
                if path.is_file() or path.is_symlink():
                    problems.append(
                        f"vendored dependency {name} contains "
                        f"node_modules: {rel}")
                continue
            if path.is_symlink():
                problems.append(
                    f"vendored dependency {name} contains "
                    f"symlink: {rel}")
            elif path.is_file():
                if re.search(r"\.(test|spec)\.[cm]?[tj]sx?$", rel):
                    problems.append(
                        f"vendored dependency {name} contains "
                        f"test file: {rel}")
                files.append(rel)
            elif not path.is_dir():
                problems.append(
                    f"vendored dependency {name} contains "
                    f"non-regular file: {rel}")
        digest = hashlib.sha256()
        for rel in sorted(files):
            digest.update(
                f"{rel}\0{_sha256(root / rel)}\n".encode())
        if len(files) != registered["files"] or \
                digest.hexdigest() != registered["tree_sha256"]:
            problems.append(
                f"vendored dependency {name} tree drift: "
                f"{len(files)} files (registered "
                f"{registered['files']}), tree sha256 "
                f"{digest.hexdigest()} != registered "
                f"{registered['tree_sha256']}")
        package = _load_json(
            root / "package.json", problems,
            f"vendored dependency {name} package.json")
        if package is not None and (
                package.get("name") != name or
                package.get("version") != registered["version"] or
                package.get("license") != "MIT"):
            problems.append(
                f"vendored dependency {name} package.json "
                "identity drift (name/version/license)")
        for rel in files:
            if not rel.endswith((".mjs", ".js")):
                continue
            try:
                text = (root / rel).read_text(encoding="utf-8")
            except (OSError, ValueError):
                problems.append(
                    f"vendored dependency {name} file not "
                    f"valid UTF-8: {rel}")
                continue
            for match in _RELATIVE_SPECIFIER_RE.finditer(text):
                target = posixpath.normpath(posixpath.join(
                    posixpath.dirname(rel), match.group(1)))
                if target.startswith("../") or \
                        not (root / target).is_file():
                    problems.append(
                        f"vendored dependency {name} unresolved "
                        f"relative import {match.group(1)!r} "
                        f"in {rel}")
    cores = ts_runtime / "vendor" / "openclaw"
    if cores.is_dir():
        for path in sorted(cores.rglob("*.ts")):
            if path.is_symlink() or not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, ValueError):
                continue
            if _BARE_DEP_SPECIFIER_RE.search(text):
                problems.append(
                    "OpenClaw core reintroduced bare vendored-dep "
                    "specifier (node_modules would be required): "
                    f"{path.relative_to(source_root).as_posix()}")
    return problems


def validate_sbom_registration(
        registration: dict, manifest: dict,
        source_root: Path) -> list[str]:
    """SBOM 登记校验单一实现（第十六批 C 抽出）。

    此前本校验只在组装后单一校验内：stage 探测树
    （require_node_runtime=False、无运行时入包）只看 SBOM
    status，垃圾组件/漂移登记暂存成功、探测树冒充登记面。
    stage_payload 复制前与组装门共用本实现，不复制判定。
    ``source_root`` 为登记文件存在性核对的根（仓库根或安装
    根）；相关树不在位时跳过存在性核对，其余门照常。
    """
    problems: list[str] = []
    source_root = Path(source_root)
    bundling = _section(manifest, "bundling", problems,
                        "dual-engine-manifest")
    node = _section(manifest, "node", problems, "dual-engine-manifest")
    sidecar = _section(manifest, "sidecar", problems,
                       "dual-engine-manifest")
    python_reg = _section(manifest, "python", problems,
                          "dual-engine-manifest")
    if registration.get("status") != "bundled":
        problems.append(
            "compliance/DUAL-ENGINE-SBOM.json status 不是 bundled")
    # SBOM 顶层登记精确（第十二批 C）：未知顶层键与
    # registration/root_sbom/notices 漂移此前无门，源与
    # payload 同漂移时字节同源仍成立、登记面静默错位。
    sbom_keys = {
        "components", "date", "formal_package_built", "note",
        "notices", "registration", "root_sbom", "status",
        "vulnerability_handling"}
    if set(registration) != sbom_keys:
        problems.append(
            "DUAL-ENGINE-SBOM 顶层键集应恰为登记集，实为 "
            f"{sorted(str(key) for key in registration)}")
    # SBOM 文本登记形态（第十三批 C）：date/note 非字符串、
    # vulnerability_handling 非登记对象此前放行（与 manifest
    # 文本字段第十二批同类，登记面同漂移无门）。
    for field in ("date", "note"):
        if not isinstance(registration.get(field), str) or \
                not registration.get(field).strip():
            problems.append(
                f"DUAL-ENGINE-SBOM {field} 必须是非空字符串")
    # date 须为真实 ISO 日期（第十四批 C）："banana"/空白
    # 此前放行，登记日期面静默错位。
    try:
        registered_date = datetime.date.fromisoformat(
            str(registration.get("date") or ""))
    except ValueError:
        problems.append(
            "DUAL-ENGINE-SBOM date 必须是真实 ISO 日期")
    else:
        # A future registration date is a claim about work not
        # yet done (seventeenth C); one day of timezone grace.
        if registered_date > datetime.date.today() + \
                datetime.timedelta(days=1):
            problems.append(
                "DUAL-ENGINE-SBOM date 不得为未来日期")
    vuln = registration.get("vulnerability_handling")
    if not isinstance(vuln, dict) or set(vuln) != {"gate", "policy"} \
            or not all(isinstance(vuln.get(field), str)
                       and vuln.get(field).strip()
                       for field in ("gate", "policy")):
        problems.append(
            "DUAL-ENGINE-SBOM vulnerability_handling 必须是带 "
            "gate/policy 非空字符串的登记对象")
    sbom_reg = _section(manifest, "sbom", problems,
                        "dual-engine-manifest")
    if registration.get("registration") != "dual-engine" or \
            registration.get("root_sbom") != \
            sbom_reg.get("root_sbom") or \
            not str(registration.get("notices") or "").startswith(
                str(sbom_reg.get("notices") or "\0")):
        problems.append(
            "DUAL-ENGINE-SBOM registration/root_sbom/notices "
            "与 manifest sbom 登记不一致")
    # SBOM 登记与 manifest 对账（第十批 C）：此前只靠测试核对，
    # 源登记的 pin/哈希漂移可随包出门、总 SBOM 随之错版。
    if registration.get("formal_package_built") != \
            bundling.get("formal_package_built"):
        problems.append(
            "DUAL-ENGINE-SBOM formal_package_built 与 manifest "
            "bundling 登记不一致")
    components = registration.get("components")
    if not isinstance(components, list):
        problems.append("DUAL-ENGINE-SBOM components 必须是数组")
        components = []
    # 重名组件不 last-wins（第十一批 C）：同名两件时后件
    # 此前覆盖前件，漂移的那件可藏在登记里随包。
    # 条目形态（第十二批 C）：非对象/无名/缺版本或许可的
    # 条目此前被 names/by_name 静默忽略，未登记组件可藏在
    # 登记里随包、总 SBOM 派生随之错位。
    for entry in components:
        # 登记形态（第十四批 C）：仅 name/version/license 的
        # 垃圾组件此前放行——真实登记件必带 type/
        # sbom_action/sbom_component_name，许可在登记集
        # （新核心按登记形态入册自动覆盖，垃圾件无通道）。
        if not isinstance(entry, dict) or not all(
                isinstance(entry.get(field), str)
                and entry.get(field).strip()
                for field in ("name", "version", "license",
                              "type", "sbom_action",
                              "sbom_component_name")) or \
                entry.get("sbom_action") not in (
                    "append", "already_registered_native") or \
                entry.get("license") not in (
                    "MIT", "Apache-2.0", "PSF-2.0", "Proprietary"):
            problems.append(
                "DUAL-ENGINE-SBOM components 条目必须是带 "
                "name/version/license/type/sbom_action/"
                f"sbom_component_name 登记形态的对象：{entry!r:.80}")
        elif isinstance(entry, dict):
            # Family licence registry (fourteenth C): an
            # upstream component's licence drifting (rakazo
            # Apache-2.0 -> MIT) passed -- only node/cpython
            # were cross-checked. New cores from a registered
            # family are covered automatically; an unknown
            # family fails closed until registered here.
            name = str(entry.get("name") or "")
            expected_license = next(
                (license_name for prefix, license_name in (
                    ("rakazo", "Apache-2.0"),
                    ("openmausbot", "Apache-2.0"),
                    ("openclaw", "MIT"),
                    ("hermes", "MIT"),
                    ("paperclip", "MIT"),
                    ("agno", "Apache-2.0"),
                    ("crewai", "MIT"),
                    ("node", "MIT"),
                    ("cpython", "PSF-2.0"),
                    ("jarvis-node-sidecar", "Proprietary"),
                    ("jarvis-go-engine", "Proprietary"),
                    ("typebox", "MIT"),
                    ("libphonenumber-js", "MIT"),
                ) if name == prefix or name.startswith(prefix + "-")),
                None)
            if expected_license is None or \
                    entry.get("license") != expected_license:
                problems.append(
                    "DUAL-ENGINE-SBOM components 条目许可与登记"
                    f"家族不一致：{name!r} "
                    f"{entry.get('license')!r} != "
                    f"{expected_license!r}")
    # Component field exactness (fifteenth C): unknown keys
    # and mistyped optional fields (paths/ported_into/
    # delete_old/license_file/notice_file=null in the live
    # bot-patrol entry) passed every gate -- the registration
    # surface drifted silently under byte identity.
    _component_keys = {
        "candidate_scope", "compatibility", "delete_old",
        "existing_sbom", "license", "license_file",
        "license_note", "license_sha256", "name", "not_ported",
        "note", "notice_file", "notice_note", "official_sha256",
        "paths", "payload_path", "pinned_in", "ported_into",
        "sbom_action", "sbom_component_name", "shasums_url",
        "source", "type", "version"}
    _component_text = (
        "candidate_scope", "compatibility", "delete_old",
        "existing_sbom", "license_file", "license_note",
        "not_ported", "note", "notice_file", "notice_note",
        "payload_path", "pinned_in", "shasums_url", "source")
    for entry in components:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or "")
        if not set(entry) <= _component_keys or \
                entry.get("type") not in (
                    "runtime", "first_party",
                    "upstream_core_port",
                    "upstream_security_port",
                    "upstream_governance_model",
                    "vendored_dependency") or \
                any(field in entry and not (
                    isinstance(entry[field], str)
                    and entry[field].strip())
                    for field in _component_text) or \
                ("paths" in entry and not (
                    isinstance(entry["paths"], list)
                    and entry["paths"] and all(
                        isinstance(item, str) and item.strip()
                        and "\\" not in item
                        and ".." not in item.split("/")
                        # Upstream paths are repo-relative posix
                        # (sixteenth C): "/etc/passwd" and drive
                        # forms passed the fifteenth-batch shape.
                        and not item.startswith("/")
                        and not re.match(r"[A-Za-z]:", item)
                        and "" not in item.rstrip("/").split("/")
                        for item in entry["paths"]))) or \
                ("ported_into" in entry and not (
                    (isinstance(entry["ported_into"], str)
                     and entry["ported_into"].strip())
                    or (isinstance(entry["ported_into"], list)
                        and entry["ported_into"] and all(
                            isinstance(item, str)
                            and item.strip()
                            for item in entry["ported_into"])))) or \
                not re.fullmatch(
                    r"\d+\.\d+\.\d+"
                    if entry.get("type") in (
                        "runtime", "first_party",
                        "vendored_dependency")
                    else r"[0-9a-f]{40}",
                    str(entry.get("version") or "")) or \
                not (entry.get("sbom_component_name") == name
                     or re.fullmatch(
                         r"(rakazo|openmausbot|openclaw|hermes|agno|crewai|"
                         r"paperclip)/dual-engine-[a-z0-9-]+",
                         str(entry.get(
                             "sbom_component_name") or ""))):
            problems.append(
                "DUAL-ENGINE-SBOM components 条目键集/字段类型/"
                f"版本形态漂移：{name!r}")
        # Component identity (seventeenth C): type/action are
        # determined by which component this is, not free
        # registration text -- an upstream port re-typed as a
        # runtime with a semver version, cpython flipped to
        # append (double-registering in the root SBOM), or a
        # rakazo component claiming an openclaw root identity
        # all passed the shape gates.
        family = next(
            (prefix for prefix in (
                "rakazo", "openmausbot", "openclaw", "hermes",
                "paperclip", "agno", "crewai")
             if name == prefix or name.startswith(prefix + "-")),
            None)
        expected_identity = {
            "node": ({"runtime"}, "append"),
            "cpython": ({"runtime"}, "already_registered_native"),
            "jarvis-node-sidecar": ({"first_party"}, "append"),
            "jarvis-go-engine": ({"first_party"}, "append"),
            "typebox": ({"vendored_dependency"}, "append"),
            "libphonenumber-js": (
                {"vendored_dependency"}, "append"),
        }.get(name, (
            {"upstream_core_port", "upstream_security_port",
             "upstream_governance_model"}, "append"))
        sbom_name = str(entry.get("sbom_component_name") or "")
        if entry.get("type") not in expected_identity[0] or \
                entry.get("sbom_action") != expected_identity[1] or \
                (family is not None and not sbom_name.startswith(
                    family + "/dual-engine-")) or \
                (family is None and sbom_name != name):
            problems.append(
                "DUAL-ENGINE-SBOM components 条目身份漂移"
                f"（type/sbom_action/家族）：{name!r}")
        # enterprise/ee upstream trees are never consulted or
        # ported (Hughes licence boundary); a registered path
        # into one shipped silently (seventeenth C).
        registered_paths = []
        if isinstance(entry.get("paths"), list):
            registered_paths += [
                item for item in entry["paths"]
                if isinstance(item, str)]
            if len(set(registered_paths)) != \
                    len(registered_paths):
                problems.append(
                    "DUAL-ENGINE-SBOM components 条目 paths "
                    f"重复登记：{name!r}")
        ported_items = entry.get("ported_into")
        if isinstance(ported_items, str):
            registered_paths.append(
                ported_items.split(" (", 1)[0])
        elif isinstance(ported_items, list):
            registered_paths += [
                item.split(" (", 1)[0] for item in ported_items
                if isinstance(item, str)]
        for field in ("license_file", "notice_file",
                      "existing_sbom"):
            if isinstance(entry.get(field), str):
                registered_paths.append(entry[field])
        if any(segment.casefold() in ("enterprise", "ee")
               for item in registered_paths
               for segment in item.split("/")):
            problems.append(
                "DUAL-ENGINE-SBOM components 条目登记路径含 "
                f"enterprise/ee 禁区：{name!r}")
        # Registered licence/notice files must exist where the
        # integrations tree is in place (repo source or the
        # assembled payload's src/); a dangling registration
        # ships a notices surface pointing at nothing. The
        # registered form is src/integrations/... (sixteenth
        # C): a dangling path outside that tree previously
        # skipped the existence check entirely.
        for field in ("license_file", "notice_file",
                      "existing_sbom"):
            rel = entry.get(field)
            if isinstance(rel, str) and rel.strip() and not (
                    rel.startswith("src/integrations/")
                    and ".." not in rel.split("/")
                    and "\\" not in rel):
                problems.append(
                    "DUAL-ENGINE-SBOM components 条目登记文件"
                    f"形态漂移：{name!r} {field}={rel!r}")
            elif isinstance(rel, str) and (
                    source_root / "src" / "integrations").is_dir() \
                    and not (source_root / rel).is_file():
                problems.append(
                    "DUAL-ENGINE-SBOM components 条目登记"
                    f"文件不存在：{name!r} {field}={rel!r}")
        # Runtime-only registration keys belong to the node
        # component alone (sixteenth C): an upstream entry
        # carrying source/official_sha256/payload_path drifted
        # the registration surface with no cross-check at all.
        if name != "node" and set(entry) & {
                "compatibility", "license_note", "license_sha256",
                "official_sha256", "payload_path", "shasums_url",
                "source"}:
            problems.append(
                "DUAL-ENGINE-SBOM components 条目含 node 专属"
                f"登记键：{name!r}")
        if entry.get("version") == "0" * 40:
            problems.append(
                "DUAL-ENGINE-SBOM components 条目版本为全零"
                f"上游提交：{name!r}")
        # ported_into targets must exist where the source tree
        # is in place (sixteenth C): registration pointing at a
        # core that was never ported shipped silently. The
        # leading path token is the target; the parenthetical
        # is the IPC/adapter annotation.
        if (source_root / "src" / "dual_engine").is_dir():
            ported = entry.get("ported_into")
            items = ported if isinstance(ported, list) else \
                [ported] if isinstance(ported, str) else []
            for item in items:
                if not isinstance(item, str):
                    continue
                target = item.split(" (", 1)[0].strip()
                if target.startswith(("sidecar/", "src/")) and \
                        not (source_root / target).exists():
                    problems.append(
                        "DUAL-ENGINE-SBOM components 条目 "
                        f"ported_into 目标不存在：{name!r} {target!r}")
    names = [entry.get("name") for entry in components
             if isinstance(entry, dict)]
    duplicates = sorted({name for name in names
                         if names.count(name) > 1},
                        key=lambda name: str(name))
    if duplicates:
        problems.append(
            f"DUAL-ENGINE-SBOM components 重名 {duplicates}")
    # sbom_component_name is the root-SBOM identity (sixteenth
    # C): two components registering one root name merge
    # silently in the derived SBOM even with distinct names.
    sbom_names = [entry.get("sbom_component_name")
                  for entry in components
                  if isinstance(entry, dict)]
    sbom_duplicates = sorted(
        {name for name in sbom_names if sbom_names.count(name) > 1},
        key=lambda name: str(name))
    if sbom_duplicates:
        problems.append(
            "DUAL-ENGINE-SBOM components sbom_component_name "
            f"重名 {sbom_duplicates}")
    identity_set = {
        (entry.get("name"), entry.get("version"),
         entry.get("license"), entry.get("type"),
         entry.get("sbom_action"),
         entry.get("sbom_component_name"))
        for entry in components if isinstance(entry, dict)}
    if identity_set != _REGISTERED_COMPONENTS:
        problems.append(
            "DUAL-ENGINE-SBOM 组件身份集与登记集不一致："
            f"缺失 {sorted(_REGISTERED_COMPONENTS - identity_set, key=str)}，"
            f"多余 {sorted(identity_set - _REGISTERED_COMPONENTS, key=str)}")
    by_name = {
        entry.get("name"): entry for entry in components
        if isinstance(entry, dict)}
    node_reg = by_name.get("node") or {}
    if node_reg.get("version") != node.get("version") or \
            node_reg.get("official_sha256") != \
            node.get("official_sha256") or \
            node_reg.get("license_sha256") != \
            node.get("license_sha256") or \
            node_reg.get("license") != node.get("license") or \
            node_reg.get("source") != node.get("source") or \
            node_reg.get("shasums_url") != \
            node.get("shasums_url") or \
            node_reg.get("payload_path") != (
                f"{node.get('payload_executable')} "
                f"(+ {node.get('payload_license')})") or \
            node_reg.get("pinned_in") != \
            "packaging/dual-engine-manifest.json":
        problems.append(
            "DUAL-ENGINE-SBOM node 组件版本/官方哈希/许可/来源 "
            "与 manifest 登记不一致")
    sidecar_reg = by_name.get(sidecar.get("name")) or {}
    if sidecar_reg.get("version") != sidecar.get("version") or \
            sidecar_reg.get("license") != "Proprietary":
        problems.append(
            "DUAL-ENGINE-SBOM sidecar 组件版本/许可与 manifest "
            "登记不一致（自有件许可 Proprietary）")
    cpython_reg = by_name.get("cpython") or {}
    if cpython_reg.get("version") != python_reg.get("version") or \
            cpython_reg.get("license") != python_reg.get("license") or \
            cpython_reg.get("pinned_in") != \
            "packaging/dual-engine-manifest.json":
        problems.append(
            "DUAL-ENGINE-SBOM cpython 组件版本/许可与 manifest "
            "登记不一致")
    # Root-SBOM cross-check (seventeenth C): deleting an
    # upstream component from this registration staged
    # successfully -- every remaining entry was well-formed
    # and only a later regeneration test noticed. Where the
    # root SBOM is in place, the append set must match its
    # dual-engine registration entries exactly (name /
    # version / licence / dual-engine type), and the native
    # cpython entry must match the manifest pin. A new core
    # regenerates the root SBOM in the same batch, as the
    # sixteenth-batch merge already required.
    root_sbom = source_root / "docs" / "compliance" / \
        "sbom-cyclonedx.json"
    if root_sbom.is_file() and not root_sbom.is_symlink():
        try:
            root_data = strict_json_loads(
                root_sbom.read_text(encoding="utf-8"))
            root_components = root_data["components"]
            if not isinstance(root_components, list):
                raise ValueError("components must be an array")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            problems.append(
                f"总 SBOM 无法解析，登记对账失败：{exc}")
        else:
            root_dual = {}
            root_cpython = None
            for entry in root_components:
                if not isinstance(entry, dict):
                    continue
                properties = {
                    item.get("name"): item.get("value")
                    for item in entry.get("properties") or []
                    if isinstance(item, dict)}
                if properties.get("liuhao:registration") == \
                        "compliance/DUAL-ENGINE-SBOM.json":
                    licenses = entry.get("licenses") or []
                    license_id = None
                    if licenses and isinstance(licenses[0], dict):
                        license_id = (
                            licenses[0].get("license") or {}
                        ).get("id") or (
                            licenses[0].get("license") or {}
                        ).get("name")
                    # The generator omits the licence object
                    # for Proprietary (first-party) entries.
                    root_dual[entry.get("name")] = (
                        entry.get("version"),
                        license_id or "Proprietary",
                        properties.get(
                            "liuhao:dual-engine-type"))
                elif entry.get("name") == "cpython":
                    root_cpython = entry
            append_set = {
                entry.get("sbom_component_name"): (
                    entry.get("version"), entry.get("license"),
                    entry.get("type"))
                for entry in components
                if isinstance(entry, dict)
                and entry.get("sbom_action") == "append"}
            if append_set != root_dual:
                problems.append(
                    "DUAL-ENGINE-SBOM append 组件集与总 SBOM "
                    "双引擎登记面不一致："
                    f"缺失 {sorted(set(root_dual) - set(append_set), key=str)}，"
                    f"多余 {sorted(set(append_set) - set(root_dual), key=str)}，"
                    "漂移 "
                    f"{sorted((name for name in set(append_set) & set(root_dual) if append_set[name] != root_dual[name]), key=str)}")
            if root_cpython is None or \
                    root_cpython.get("version") != \
                    python_reg.get("version"):
                problems.append(
                    "总 SBOM cpython 版本与 manifest python "
                    "钉版不一致")
    # Vendored dep trees (OpenClaw vendor slice A): manifest /
    # SBOM registration above proves the paperwork agrees; the
    # shipped sources themselves must match the registered
    # trees where the ts_runtime tree is in place.
    problems.extend(vendored_deps_problems(source_root))

    return problems


def payload_registration_dir_problems(
        app_root: Path, source_root: Path | None = None,
) -> list[str]:
    """packaging/compliance 随包目录精确集（第十七批 C）。

    sidecar/runtime-node 早已精确集，packaging/compliance 只
    查大小写变体：复用树里多出的 packaging/evil.py 或
    compliance/evil.json 静默随包。登记面恰为 manifest
    （+ 升级回滚 prev 清单，在位时须过唯一校验器）与 SBOM
    各一件，无子目录/非普通文件/链接。stage 复用树与组装门
    共用本实现，stage 在复制前拒绝未知件（不静默删除）。
    """
    problems: list[str] = []
    app_root = Path(app_root)
    surfaces = (
        ("packaging", {"dual-engine-manifest.json",
                       "dual-engine-manifest.prev.json",
                       # restic 钉版清单随包必备（stage_payload
                       # REQUIRED_PAYLOAD_FILES），同为登记件。
                       "restic-manifest.json",
                       # activepieces 钉版清单随包必备（B15），
                       # 同为登记件。
                       "activepieces-manifest.json",
                       # agent-desktop 钉版清单随包必备
                       # （stage_payload REQUIRED_PAYLOAD_FILES），
                       # 同为登记件；漏登记致 Windows payload
                       # 组装拒绝出包（ci-am 2026-12-23）。
                       "agent-desktop-manifest.json"}),
        ("compliance", {"DUAL-ENGINE-SBOM.json"}),
    )
    for rel_dir, allowed in surfaces:
        directory = app_root / rel_dir
        if not directory.is_dir() or directory.is_symlink():
            continue  # 缺失/链接由既有门报告
        for entry in sorted(directory.iterdir(),
                            key=lambda item: item.name):
            rel = f"{rel_dir}/{entry.name}"
            if entry.name not in allowed:
                problems.append(
                    f"双引擎随包目录含未登记件 {rel}"
                    "（packaging/compliance 恰为登记件）")
            elif entry.is_symlink() or not entry.is_file():
                problems.append(
                    f"双引擎随包登记件非普通文件 {rel}")
            elif entry.stat().st_nlink > 1:
                problems.append(
                    f"双引擎随包登记件是硬链接 {rel}")
    prev = app_root / "packaging" / \
        "dual-engine-manifest.prev.json"
    if prev.is_file() and not prev.is_symlink():
        parsed = _load_json(
            prev, problems,
            "packaging/dual-engine-manifest.prev.json")
        if parsed is not None:
            candidates = [source_root, app_root, REPO_ROOT] \
                if source_root is not None else \
                [app_root, REPO_ROOT]
            _validate_manifest_registration(
                parsed, candidates, problems)
    return problems


def check_dual_engine_payload(
    app_root: Path, *, source_root: Optional[Path] = None,
    source_manifest: Optional[Path] = None,
    source_sbom: Optional[Path] = None,
    source_sidecar: Optional[Path] = None,
) -> List[str]:
    """校验组装后的双引擎随包面；返回问题列表，空 = 合格。

    ``source_root`` 为仓库根（默认本模块所在仓库）：payload 内的
    manifest / SBOM / sidecar 全集必须与源逐字节一致。源不在位时
    跳过同源核对（独立安装树自检），其余门照常。stage_payload
    复制后复核时显式传源三件（其清单路径可被构建参数覆盖）。
    """
    app_root = Path(app_root)
    source_root = REPO_ROOT if source_root is None \
        else Path(source_root)
    problems: List[str] = []
    # App root itself a symlink (seventeenth C): stage refused
    # it at copy time, but the assembled gate resolved through
    # it and reported only whatever the target lacked.
    if app_root.is_symlink():
        problems.append("双引擎随包根是符号链接")
    problems.extend(payload_registration_dir_problems(
        app_root, source_root))
    # 祖先目录符号链接（第十三批 C）：五件本体与树内链接已拦，
    # 但 sidecar/runtime-node/packaging/compliance 本身是指向
    # 树外的链接时全链放行，随包面指向可变外部目标。
    for rel in sorted({str(parent) for item in PAYLOAD_FILES
                       for parent in Path(item).parents
                       if str(parent) != "."}):
        if (app_root / rel).is_symlink():
            problems.append(f"双引擎随包目录是符号链接 {rel}")
    problems.extend(payload_case_variant_problems(app_root))
    for rel in PAYLOAD_FILES:
        if not (app_root / rel).is_file():
            problems.append(f"缺少双引擎随包文件 {rel}")
        elif (app_root / rel).stat().st_nlink > 1:
            # Hardlink (fifteenth C): same write-through class as
            # a symlink -- the payload file aliases a mutable
            # inode outside the app tree.
            problems.append(f"双引擎随包文件是硬链接 {rel}")
        elif (app_root / rel).is_symlink():
            # 第十二批 C：sidecar/runtime-node 内符号链接已拦，
            # manifest/SBOM 本体为符号链接（字节同源）此前放行——
            # 随包面必须是实文件，不指向树外可变目标。
            problems.append(f"双引擎随包文件是符号链接 {rel}")
    if problems:
        return problems

    identity_sources = (
        ("packaging/dual-engine-manifest.json",
         source_manifest or source_root
         / "packaging/dual-engine-manifest.json"),
        ("compliance/DUAL-ENGINE-SBOM.json",
         source_sbom or source_root / "compliance/DUAL-ENGINE-SBOM.json"),
    )
    for rel, source in identity_sources:
        source = Path(source)
        if source.is_file() and \
                (app_root / rel).read_bytes() != source.read_bytes():
            problems.append(f"随包 {rel} 与仓库源文件字节不一致")

    # sidecar 整集 + 内容同源（第十批 C）：形态白名单拦不住删改
    # 非入口核心——缺 budget-policy.ts 的 payload 此前冒烟/卫生/
    # 升级包三门全过，装完才在 fail-closed 路径上爆。源在位时
    # 随包集必须恰为源非测试全集且逐文件字节一致（与 stage
    # 组装门、windows CI 整集比对同口径，本地链中间亦有门）。
    sidecar_source = Path(source_sidecar) if source_sidecar \
        else source_root / "sidecar"
    if sidecar_source.is_dir():
        expected = _sidecar_relset(sidecar_source)
        staged = _sidecar_relset(app_root / "sidecar")
        if staged != expected:
            problems.append(
                "sidecar 随包集与源非测试全集不一致："
                f"缺失 {sorted(expected - staged)}，"
                f"多余 {sorted(staged - expected)}")
        for rel in sorted(expected & staged):
            if (app_root / "sidecar" / rel).read_bytes() != \
                    (sidecar_source / rel).read_bytes():
                problems.append(f"随包 sidecar/{rel} 与源文件字节不一致")

    manifest = _load_json(
        app_root / "packaging/dual-engine-manifest.json",
        problems, "packaging/dual-engine-manifest.json")
    registration = _load_json(
        app_root / "compliance/DUAL-ENGINE-SBOM.json",
        problems, "compliance/DUAL-ENGINE-SBOM.json")
    package = _load_json(
        app_root / "sidecar/package.json", problems, "sidecar/package.json")
    if manifest is None:
        return problems
    _validate_manifest_registration(
        manifest, (source_root, app_root, REPO_ROOT), problems)
    bundling = _section(manifest, "bundling", problems,
                        "dual-engine-manifest")
    node = _section(manifest, "node", problems, "dual-engine-manifest")
    sidecar = _section(manifest, "sidecar", problems,
                       "dual-engine-manifest")
    if bundling.get("status") != "bundled":
        problems.append("dual-engine-manifest bundling.status 不是 bundled")
    if registration is not None:
        problems.extend(validate_sbom_registration(
            registration, manifest, source_root))
    official = node.get("official_sha256")
    expected = official.get("win-x64/node.exe") \
        if isinstance(official, dict) else None
    actual = _sha256(app_root / "runtime-node/node.exe")
    if not expected or actual != expected:
        problems.append(
            f"runtime-node/node.exe SHA256 {actual} != 官方登记 {expected}")

    license_bytes = (app_root / "runtime-node/LICENSE").read_bytes()
    license_head = license_bytes[:4096].decode(
        "utf-8", errors="replace")
    if any(marker not in license_head for marker in _LICENSE_MARKERS):
        problems.append(
            "runtime-node/LICENSE 不是官方 Node.js LICENSE 形态")
    # 全文哈希门（第十一批 C）：形态门只看头 4KB，截断/改尾的
    # 假全文此前随包；归一化哈希须恰为 manifest 登记值。
    license_actual = license_sha256_normalized(license_bytes)
    if license_actual != node.get("license_sha256"):
        problems.append(
            f"runtime-node/LICENSE SHA256（CRLF 归一化）"
            f"{license_actual} != 官方登记 "
            f"{node.get('license_sha256')}")

    runtime_files = sorted(
        path.relative_to(app_root / "runtime-node").as_posix()
        for path in (app_root / "runtime-node").rglob("*") if path.is_file())
    if runtime_files != ["LICENSE", "node.exe"]:
        problems.append(
            f"runtime-node 随包集应恰为 node.exe + LICENSE，实为 "
            f"{runtime_files}")
    for path in (app_root / "runtime-node").rglob("*"):
        if path.is_symlink():
            problems.append(
                "runtime-node 随包含符号链接 "
                f"{path.relative_to(app_root).as_posix()}")
        elif path.is_dir():
            # 第十二批 C：空子目录此前放行，「恰两件」口径不全。
            problems.append(
                "runtime-node 随包含子目录 "
                f"{path.relative_to(app_root).as_posix()}")
        elif not path.is_file():
            # 第十三批 C：FIFO/套接字等非普通文件不在文件集里，
            # 「恰两件」比对看不见它。
            problems.append(
                "runtime-node 随包含非普通文件 "
                f"{path.relative_to(app_root).as_posix()}")

    # Go engine exact set + PE form (nineteenth C): the binary
    # was absent from every staging surface, so installs failed
    # closed on file.sha256; extra files beside it are the same
    # unregistered-binary class runtime-node already refuses.
    go_root = app_root / "go-engine"
    go_files = sorted(
        path.relative_to(go_root).as_posix()
        for path in go_root.rglob("*") if path.is_file()) \
        if go_root.is_dir() else []
    if go_files != ["bin/jarvis-go-engine.exe"]:
        problems.append(
            f"go-engine 随包集应恰为 bin/jarvis-go-engine.exe，"
            f"实为 {go_files}")
    if go_root.is_dir():
        for path in go_root.rglob("*"):
            rel = path.relative_to(app_root).as_posix()
            if path.is_symlink():
                problems.append(f"go-engine 随包含符号链接 {rel}")
            elif path.is_dir() and rel != "go-engine/bin":
                problems.append(f"go-engine 随包含子目录 {rel}")
            elif not path.is_dir() and not path.is_file():
                problems.append(f"go-engine 随包含非普通文件 {rel}")
    problems.extend(go_engine_pe_problems(
        app_root / GO_ENGINE_PAYLOAD_PATH))

    if package is not None:
        # 键集精确（第十二批 C）：preinstall 等额外 scripts、
        # bin/exports 等未知键源与 payload 同漂移时此前全放行
        # ——零依赖 sidecar 的启动面只有 start 一项。
        if set(package) != {"description", "engines", "name",
                            "private", "scripts", "type", "version"}:
            problems.append(
                "sidecar package.json 键集应恰为登记集，实为 "
                f"{sorted(str(key) for key in package)}")
        if package.get("name") != sidecar.get("name"):
            problems.append(
                f"sidecar 包名漂移：{package.get('name')!r} != "
                f"{sidecar.get('name')!r}")
        if not isinstance(package.get("description"), str) or \
                not package.get("description").strip():
            problems.append(
                "sidecar package.json description 必须是非空字符串")
        if package.get("private") is not True:
            problems.append("sidecar package.json private 必须为 true")
        if package.get("type") != "module":
            problems.append("sidecar package.json type 必须为 module")
        scripts = _section(package, "scripts", problems,
                           "sidecar/package.json")
        if set(scripts) != {"start"}:
            problems.append(
                "sidecar scripts 应恰为 start 一项，实为 "
                f"{sorted(str(key) for key in scripts)}")
        if scripts.get("start") != "node src/server.ts":
            problems.append(
                "sidecar scripts.start 必须为 'node src/server.ts'")
        if package.get("version") != sidecar.get("version"):
            problems.append(
                f"sidecar 版本漂移：{package.get('version')} != "
                f"{sidecar.get('version')}")
        engines_obj = _section(package, "engines", problems,
                               "sidecar/package.json")
        if set(engines_obj) != {"node"}:
            problems.append(
                "sidecar engines 应恰为 node 一项，实为 "
                f"{sorted(str(key) for key in engines_obj)}")
        engines = str(engines_obj.get("node") or "")
        if engines != node.get("engines"):
            problems.append(
                f"sidecar engines.node {engines!r} != manifest "
                f"{node.get('engines')!r}")
        for field in _DEP_FIELDS:
            deps = package.get(field)
            if deps:
                names = sorted(deps) if isinstance(deps, dict) \
                    else [repr(deps)]
                problems.append(
                    f"sidecar 出现未登记 npm {field}：{names}")

    sidecar_paths = list((app_root / "sidecar").rglob("*"))
    # Windows 路径合法性（第十四批 C）：保留名/非法字符/
    # 大小写碰撞/NODE_MODULES 变体在 Linux 全链放行、
    # Windows 复制/解包才爆或静默覆盖。
    problems.extend(sidecar_windows_path_problems(
        path.relative_to(app_root / "sidecar").as_posix()
        for path in sidecar_paths))
    problems.extend(sidecar_shape_problems(
        (path.relative_to(app_root / "sidecar").as_posix(),
         path.is_dir() and not path.is_symlink())
        for path in sidecar_paths))
    problems.extend(sidecar_import_problems(app_root / "sidecar"))
    problems.extend(sidecar_static_problems(app_root / "sidecar"))
    for path in sidecar_paths:
        rel = path.relative_to(app_root).as_posix()
        if any(part.casefold() == "node_modules" for part in
               path.relative_to(app_root / "sidecar").parts):
            # 第十二批 C：整集比对两边同排除 node_modules，其内
            # .ts/.json 形态白名单亦不拦——零 npm 依赖契约下
            # node_modules 任何内容都是未登记随包代码。第十四
            # 批 C：大小写变体在 Windows 上同为该目录。
            if path.is_file() or path.is_symlink() or \
                    path.name.casefold() == "node_modules":
                problems.append(
                    f"sidecar 随包含 node_modules 未登记代码 {rel}")
            continue
        if path.is_symlink():
            problems.append(f"sidecar 随包含符号链接 {rel}")
        elif not path.is_dir() and not path.is_file():
            problems.append(f"sidecar 随包含非普通文件 {rel}")
        elif path.is_dir() and not any(path.iterdir()):
            problems.append(f"sidecar 随包含空目录残留 {rel}")
        elif path.is_file():
            if path.stat().st_size > MAX_SIDECAR_FILE_BYTES:
                problems.append(
                    f"sidecar 随包文件超大小上限 {rel} "
                    f"({path.stat().st_size} > "
                    f"{MAX_SIDECAR_FILE_BYTES} 字节）")
            if path.stat().st_nlink > 1:
                problems.append(f"sidecar 随包含硬链接 {rel}")
            if path.name.casefold().endswith(".test.ts"):
                problems.append(f"sidecar 测试文件误入随包面 {rel}")
            elif path.name != ".nvmrc" and \
                    path.suffix not in (".ts", ".json", ".md"):
                problems.append(f"sidecar 随包含非白名单形态文件 {rel}")
            elif path.suffix in (".ts", ".md"):
                # 有效 UTF-8 且 .ts 非空（第十四批 C）：无效
                # 编码/空核心源与 payload 同漂移时字节同源
                # 仍成立，装完 Node 解析才爆。
                try:
                    text = path.read_text(encoding="utf-8")
                except (OSError, ValueError):
                    problems.append(
                        f"sidecar 随包文件非有效 UTF-8 {rel}")
                else:
                    if path.suffix == ".ts" and not text.strip():
                        problems.append(
                            f"sidecar 随包 TS 文件为空 {rel}")
    # .nvmrc 钉版面（第十三批 C）：manifest pin_surfaces 登记的
    # sidecar/.nvmrc 此前只验形态，源与 payload 同漂移（或独立
    # 安装树）时钉版面静默错位；内容须恰为 manifest 钉版。
    nvmrc = app_root / "sidecar" / ".nvmrc"
    try:
        nvmrc_text = nvmrc.read_text(
            encoding="utf-8", errors="replace").strip() \
            if nvmrc.is_file() else None
    except OSError:
        nvmrc_text = None
    if nvmrc_text != node.get("version"):
        problems.append(
            "sidecar/.nvmrc 钉版面与 manifest node.version 不一致")
    return problems
