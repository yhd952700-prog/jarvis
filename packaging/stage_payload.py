#!/usr/bin/env python
"""组装 Windows 安装包 payload（程序目录内容）。

产物结构（``--out`` 默认 ``dist/payload``）::

    dist/payload/
      app/                     ← 安装到 D:\\Jarvis（回退 %LOCALAPPDATA%\\Programs\\Jarvis）的全部内容
        src/                   ← 网关 / 内核源码
        config/                ← 配置模板（已剔除任何凭据与密钥）
        ui2-workbench/         ← JARVIS 2.0 工作台（网关同源挂 /ui2）
        sidecar/               ← 双引擎 Node sidecar（零 npm 依赖，入口 src/server.ts）
        runtime-node/          ← 钉版 Node 24.24.0 运行时（node.exe + 官方 LICENSE）
        scripts/               ← 启动器 / 首次运行向导 / 身份注册
        runtime/               ← 离线 Python 运行时（含全部第三方依赖）
        capability-registry.yaml
        Jarvis.bat             ← 快捷方式目标
        START-HERE.txt         ← 首次使用说明（中文）
        assets/jarvis.ico      ← 安装器/快捷方式图标（由前端图标自动转换）
        install-manifest.json  ← 35 项必备文件 SHA256（随包安装，装后自检凭它比对）
      manifest.json            ← 本次构建的内容清单（不随安装复制）

设计约束
--------
* **不含任何密钥**：``config/auth_secrets.json``、``config/human_identities.json``、
  ``external_anchor/anchor_key.pem``、``docker.env`` 等一律不进包。
* **不含模型权重**：Ollama 模型 / 本地 GGUF 由用户自行安装，或首次运行时填
  API Key。这里只带运行时依赖。
* **离线可运行**：运行时来自构建机的 CPython 安装 + 当前 venv 里网关真实
  import 图命中的发行包，收件人无需装 Python、无需联网装依赖。
* 中间产物全部落在 ``dist/``（已被 .gitignore 忽略），不提交。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "dist" / "payload"
#: JARVIS 2.0 工作台源目录。网关 ``mount_ui2_workbench`` 按
#: ``<程序根>/ui2-workbench/index.html`` 挂载 /ui2；
#: 不随包复制时安装版 /ui2 静默不挂载（2026-12-17 打包盘点缺陷）。
UI2_WORKBENCH_DIR = REPO_ROOT / "ui2-workbench"
APP_ICON_ICO = REPO_ROOT / "packaging" / "assets" / "jarvis-app.ico"
LICENSES_DIR = REPO_ROOT / "packaging" / "licenses"
#: 前端 bundle 许可证全文（Monaco/xterm/Workbox 等懒加载 chunk）。
#: 与 packaging/licenses 同名文件逐字一致，随包取两目录并集，
#: 否则声明表引用的 licenses/Workbox-MIT.txt 等随包缺失。
FRONTEND_LICENSES_DIR = REPO_ROOT / "docs" / "compliance" / "licenses"
#: 双引擎 sidecar 源目录 + 钉版清单 + SBOM 登记（随包复制，见 copy_sidecar）。
SIDECAR_DIR = REPO_ROOT / "sidecar"
DUAL_ENGINE_MANIFEST = REPO_ROOT / "packaging" / "dual-engine-manifest.json"
DUAL_ENGINE_SBOM_REGISTRATION = (
    REPO_ROOT / "compliance" / "DUAL-ENGINE-SBOM.json"
)
#: 构建时暂存的官方 Node 发行目录（node.exe + LICENSE，不入库）；
#: 可用环境变量 JARVIS_NODE_RUNTIME_DIR 覆盖。CI 用 setup-node 钉版暂存。
NODE_RUNTIME_STAGING_DIR = REPO_ROOT / "packaging" / "node-runtime"
#: 增量去重引擎 restic 钉版清单 + 构建暂存（官方归档，不入库）；
#: 可用环境变量 JARVIS_RESTIC_ARCHIVE 覆盖归档路径，下载暂存见
#: packaging/fetch_restic.py（同清单 sha256 校验）。
RESTIC_MANIFEST = REPO_ROOT / "packaging" / "restic-manifest.json"
RESTIC_STAGING_DIR = REPO_ROOT / "packaging" / "restic-runtime"
RESTIC_LICENSE_TEXT = (
    REPO_ROOT / "packaging" / "licenses" / "restic-BSD-2-Clause.txt"
)
#: 电脑控制引擎 agent-desktop 钉版清单 + 构建暂存（官方归档，不入库）；
#: 可用环境变量 JARVIS_AGENT_DESKTOP_ARCHIVE 覆盖，下载暂存见
#: packaging/fetch_agent_desktop.py（同清单 sha256 校验）。上游 exe
#: 未签名，来源证明靠 attestation + 钉版哈希，见清单 signed=false。
AGENT_DESKTOP_MANIFEST = REPO_ROOT / "packaging" / "agent-desktop-manifest.json"
AGENT_DESKTOP_STAGING_DIR = REPO_ROOT / "packaging" / "agent-desktop-runtime"
AGENT_DESKTOP_LICENSE_TEXT = (
    REPO_ROOT / "packaging" / "licenses" / "Apache-2.0.txt"
)
#: Activepieces piece-http 钉版清单 + 运行时源目录（B15 正式包带
#: runtime node_modules）：node_modules 本体不入库，构建时由
#: packaging/fetch_activepieces_runtime.py 按 lock npm ci 暂存，
#: 或用 JARVIS_ACTIVEPIECES_RUNTIME_DIR 指向预构建 runtime 目录；
#: copy_activepieces_runtime 按 lock 精确集校验后随包。
ACTIVEPIECES_MANIFEST = REPO_ROOT / "packaging" / "activepieces-manifest.json"
ACTIVEPIECES_RUNTIME_DIR = (
    REPO_ROOT / "src" / "integrations" / "activepieces" / "runtime"
)


#: 上游 wheel **未随包**许可证文本的发行包：构建时把上游 LICENSE 原文补进
#: ``*.dist-info/licenses/``。key 为 METADATA ``Name`` 的小写形式，
#: value = (``licenses/`` 下的文件名, 上游来源链接)。
#:
#: 为什么必须补进 dist-info：许可证声明生成器（``third_party_notices``）与
#: SBOM 合规门禁（``sbom_audit.py --check``）都以「dist-info 里的真实文本」为准，
#: 补文件而不是放宽这两处校验。
DIST_INFO_LICENSE_SOURCES: Dict[str, Tuple[str, str]] = {
    "fastmcp-slim": (
        "fastmcp-slim-Apache-2.0.txt",
        "https://github.com/PrefectHQ/fastmcp/blob/main/LICENSE",
    ),
    "opentelemetry-util-http": (
        "opentelemetry-util-http-Apache-2.0.txt",
        "https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/LICENSE",
    ),
    # proxy_tools 0.1.0 只有 sdist，且 dist-info 里不带任何许可证文本
    # （METADATA 声明 MIT，上游实际文件 LICENSE.txt 是 BSD 正文，以实际文本为准）。
    # 不补的话 sbom_audit --check 会以「发行包无随包许可证文本」中止出包。
    # rouge_score 0.1.2 wheel 不带许可证文本（METADATA 声明
    # Apache-2.0），Windows CI 实测 sbom 闸中止出包；补 Apache 全文。
    "rouge_score": (
        "Apache-2.0.txt",
        "https://github.com/google-research/google-research/blob/master/LICENSE",
    ),
    "rouge-score": (
        "Apache-2.0.txt",
        "https://github.com/google-research/google-research/blob/master/LICENSE",
    ),
    "proxy_tools": (
        "proxy_tools-BSD.txt",
        "https://github.com/jtushman/proxy_tools/blob/master/LICENSE.txt",
    ),
    # odfpy 1.4.1 / sherpa-onnx-core 2.0.1 wheel 不带许可证文本，
    # 2026-12-21 payload 补齐惰性依赖后首次进包，sbom 闸实测中止；
    # 两者登记许可均为 Apache-2.0（odfpy 多许可选 Apache-2.0，
    # 见 oss-registry.yaml），补 Apache 全文。
    "odfpy": (
        "Apache-2.0.txt",
        "https://github.com/eea/odfpy/blob/master/LICENSE",
    ),
    "sherpa-onnx-core": (
        "Apache-2.0.txt",
        "https://github.com/k2-fsa/sherpa-onnx/blob/master/LICENSE",
    ),
    # tree-sitter-groovy 0.1.2（graphifyy 语言包，2026-12-22 tier1
    # 入发行锁）上游仓库无 LICENSE 文件、wheel 不带许可证文本，
    # Windows payload third_party_notices 校验中止出包（CI
    # 51100396102）；上游元数据声明 MIT，补 MIT 全文（版权行
    # Amaan Qureshi 2024，上游仓库创建/首发年份）。
    "tree-sitter-groovy": (
        "tree-sitter-groovy-MIT.txt",
        "https://github.com/amaanq/tree-sitter-groovy",
    ),
}

#: 产品自身的许可证（仓库根，按顺序取第一个存在的，统一落成 ``{app}\LICENSE``）。
#: 仓库里目前没有这类文件时**不伪造许可条款**：安装目录会缺 LICENSE，
#: 安装后自检（dist/release-gate/verify_installed_compliance.py）会把它列为缺项。
PRODUCT_LICENSE_NAMES: Tuple[str, ...] = (
    "LICENSE",
    "LICENSE.txt",
    "LICENSE.md",
    "COPYING",
    "COPYING.txt",
)

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.common.icon_value import ico_bytes_valid  # noqa: E402
from src.common.install_manifest import (  # noqa: E402
    INSTALL_MANIFEST_NAME,
    InstallManifestError,
    manifest_digest,
    write_install_manifest,
)
def _load_packaging_build_info():
    """加载同目录 build_info.py（构建一致性闸/注入/清单）。

    按文件路径加载，避免与 src.build_info
    （运行时只读入口）同名混淆。
    """
    import importlib.util

    path = Path(__file__).resolve().parent / "build_info.py"
    spec = importlib.util.spec_from_file_location("packaging_build_info", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


from src.upgrade.console_contract import (  # noqa: E402
    FRONTEND_CONTRACT_RELPATH,
    build_stamp,
    read_backend_contract_from_source,
    ui2_files_under,
)

#: 随程序走的源码目录。
SOURCE_DIRS: Tuple[str, ...] = ("src",)

#: ``src/`` 整树复制时排除的 JS/TS 测试文件。vendor 进 ``src/`` 的
#: 上游包（如 OpenClaw TS runtime）自带 ``*.test.ts``，上游 tsconfig
#: 本就 exclude 它们、运行时从不加载；随包只会白占体积，还会让上游
#: 脱敏用例里的顺序数字假密钥串触发交付树卫生门「疑似明文密钥」
#: 中止构建（2026-12-22 Windows run 51113817190）。sidecar 复制
#: 早已排除 ``*.test.ts``，此处与之同口径并覆盖 spec/JS 变体与
#: ``__tests__`` 目录，防下一个 vendor 包同类复发。Python 生产
#: 模块（如 ``src/integrations/test_field.py``）不在排除面。
#: ``build_release`` 的探测树复制必须用同一清单（回归钉子见
#: ``tests/test_payload_test_file_exclusion.py``）。
SOURCE_TEST_EXCLUDES: Tuple[str, ...] = (
    "*.test.ts", "*.spec.ts",
    "*.test.tsx", "*.spec.tsx",
    "*.test.mts", "*.spec.mts",
    "*.test.cts", "*.spec.cts",
    "*.test.js", "*.spec.js",
    "*.test.jsx", "*.spec.jsx",
    "*.test.mjs", "*.spec.mjs",
    "*.test.cjs", "*.spec.cjs",
    "__tests__",
)

#: 安装器装后自检的必备文件（与 src/desktop/diagnostics.py 的
#: _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步四处，见
#: tests/test_installer_required_files.py）。打包时对这 35 项逐项算 SHA256
#: 写进随包的 install-manifest.json（app 根，随安装复制）。
_INSTALL_REQUIRED_PATHS: tuple[str, ...] = (
    "src/__init__.py",
    "src/gateway/__init__.py",
    "src/desktop/__init__.py",
    "config/logging.yaml",
    "Jarvis.bat",
    "runtime/python.exe",
    "runtime/pythonw.exe",
    "scripts/jarvis_desktop.py",
    "ui2-workbench/index.html",
    "START-HERE.txt",
    # 双引擎随包必备：sidecar 入口 + 钉版 Node 运行时 + LICENSE/
    # 钉版清单/SBOM 登记（第八批 C，装后四处同步，manifest
    # payload 六项齐全）。
    "sidecar/src/server.ts",
    "go-engine/bin/jarvis-go-engine.exe",
    "runtime-node/node.exe",
    "runtime-node/LICENSE",
    "packaging/dual-engine-manifest.json",
    "compliance/DUAL-ENGINE-SBOM.json",
    # 增量去重引擎随包必备（B09）：钉版 restic 单 exe + BSD-2 全文 +
    # 钉版清单，缺一即增量备份静默不启用，装后自检必须拦住。
    "runtime-restic/restic.exe",
    "runtime-restic/LICENSE",
    "packaging/restic-manifest.json",
    # 电脑控制引擎随包必备：钉版 agent-desktop 单 exe + Apache-2.0
    # 全文 + 钉版清单，缺一即语义桌面控制静默不启用，自检必须拦住。
    "runtime-agent-desktop/agent-desktop.exe",
    "runtime-agent-desktop/LICENSE",
    "packaging/agent-desktop-manifest.json",
    # Activepieces piece 运行时随包必备（B15）：钉版 piece 的
    # node_modules 本体 + runner + 钉版清单，缺一 piece 执行面
    # 静默不可用（runtime_available=False），装后自检必须拦住。
    "src/integrations/activepieces/runtime/node_modules/@activepieces/piece-http/package.json",
    "src/integrations/activepieces/runtime/runner.cjs",
    "packaging/activepieces-manifest.json",
    # 图标随包必备（icon-check 20261226）：应用/快捷方式/卸载图标 +
    # PWA manifest 与双图标 + 桌宠/托盘五状态，缺一装完图标静默断链，
    # 装后哈希自检必须拦住。
    "assets/jarvis.ico",
    "ui2-workbench/manifest.webmanifest",
    "ui2-workbench/icons/icon-192.png",
    "ui2-workbench/icons/icon-512.png",
    "src/desktop/assets/xiaotie.ico",
    "src/desktop/assets/tray/idle.ico",
    "src/desktop/assets/tray/working.ico",
    "src/desktop/assets/tray/waiting.ico",
    "src/desktop/assets/tray/error.ico",
    "src/desktop/assets/tray/stopped.ico",
)

#: ``config/`` 里绝不进包的东西：凭据、身份登记表、私钥、容器环境变量。
#: 条目按**完整文件名**或 ``*.ext`` 匹配（见 ``_copy_config``）。
CONFIG_EXCLUDES: Tuple[str, ...] = (
    "production",       # 目录：生产部署脚本/验收清单
    "production.yaml",  # 文件：此前误写成 "production"，只挡住了同名目录
    "external_anchor",  # 目录：外部锚点记录与私钥
    "auth_secrets.json",
    "human_identities.json",
    "docker.env",
    "*.pem",
    "*.key",
    "*.lock",           # 运行时锁文件（如 auth_secrets.json.lock），不进包
    # 开发/部署侧的模板，安装版一律不用：随包会让用户改错文件、也会把
    # 构建机的运维拓扑（端口/告警规则/Grafana 面板）带出去。
    # 对应的打包后断言见 packaging/verify_payload_clean.py::FORBIDDEN_CONFIG_NAMES。
    "development.yaml",
    "testing.yaml",
    "crontab",
    "supervisor.conf",
    "nginx.conf",
    # 已从仓库删除的运维死副本（旧安装目录可能残留）：打包排除 +
    # purge 清扫 + verify 禁忌三处同批登记，缺一处升级就带回来。
    "prometheus.yml",
    "grafana-dashboard.json",
    "alert-rules.yaml",
)

#: 允许"当前 checkout 里没有可匹配对象"的防御性条目：它们保护的是运行时
#: 生成或开发机本地的文件，不能因为目录里暂时没有就删掉。其余条目必须能
#: 匹配 ``config/`` 里的真实文件/目录，否则视为失效（见
#: ``tests/test_stage_payload_config_excludes.py``）。
CONFIG_EXCLUDES_DEFENSIVE = frozenset(
    {
        "auth_secrets.json",
        "human_identities.json",
        "*.pem",
        "*.key",
        "*.lock",
        # config/docker.env 与 config/nginx.conf 已真删（活权威
        # .env.example / nginx.conf/jarvis.conf）；条目保留防构建机
        # 本地残留副本随包，故登记防御性而非删除排除项。
        "docker.env",
        "nginx.conf",
        # 上三份运维死副本已真删，条目保留防构建机本地残留随包，
        # 与 purge_installed_config 清扫清单同批（A43）。
        "prometheus.yml",
        "grafana-dashboard.json",
        "alert-rules.yaml",
    }
)

#: 仓库根需要随包的文件（roster 从包根读取；内核顶层模块被 src 直接 import）。
ROOT_FILES: Tuple[str, ...] = ("capability-registry.yaml", "error_types.py")

#: 版本/依赖声明。安装目录必须能自行确定版本：升级包应用的第一个前置就是
#: 读当前版本，缺了 ``pyproject.toml`` 会直接以“无法确定当前版本”失败。
ROOT_METADATA_FILES: Tuple[str, ...] = (
    "pyproject.toml",
    "requirements.txt",
    "oss-registry.yaml",
    # LGPL 书面要约与第三方归属声明（2026-12-18 新增于仓库根）；不随包则
    # 安装目录只有 LICENSE、缺 NOTICE，合规材料不完整。缺失时按可选跳过。
    "NOTICE.md",
)

#: 随包构建来源记录（程序根 ``build-info.json``）。安装树没有 ``.git``，
#: 关于页此前只能报 commit=None、拿 console/index.html 的 mtime 冒充构建
#: 时间，同版本号（2.0.0）的不同构建无法区分（2026-12-18 安装包 P0）。
BUILD_INFO_NAME = "build-info.json"

#: 开发机路径标记。仓库绝对路径出现在随包文件里属于打包缺陷（硬拦截）；
#: ``.venv`` 相关的是布局探测常量/用法示例，安装目录永远不会命中，记录备查。
DEV_PATH_MARKERS: Tuple[str, ...] = (
    "D:/Jarvis-AI-OS",
    "D:\\Jarvis-AI-OS",
    "D:\\\\Jarvis-AI-OS",   # 源码里被转义后的写法（文件实际内容是两个反斜杠）
    ".venv/Scripts",
    ".venv\\Scripts",
    ".venv\\\\Scripts",
)

#: 安装版运行时需要的脚本（向导 / 启动 / 身份注册 / 托盘自启 / HTTPS）。
PAYLOAD_SCRIPTS: Tuple[str, ...] = (
    # 图形化首启（默认入口：不读 stdin，双击即可完成账号/模型/数据目录）。
    "scripts/first_run_gui.py",
    # 命令行首启（--console 回退）。
    "scripts/first_run_wizard.py",
    "scripts/register_human_identity.py",
    "scripts/start_jarvis.py",
    "scripts/launch_installed.py",
    # 托盘自启入口：HKCU Run 项直接指向它，缺了就只能拉起网关、没有托盘。
    "scripts/jarvis_desktop.py",
    "scripts/ops/https_proxy.py",
    "scripts/gen_local_cert.py",
    # 运行时错误提示里点名要用户去跑的脚本：不随包就等于给用户一条
    # 装完后无路可走的命令（审计哈希迁移 / 审批令牌 / 备份 / 发布清单签名）。
    # 同一 Wi-Fi 手机访问（A 档）由网关进程内加载中继脚本；缺了这一行，
    # 设置里的开关在安装版上会直接报"找不到中继脚本"。
    "scripts/ops/lan_relay.py",
    "scripts/mobile_access.py",
    "scripts/migrate_p08_hash_alg.py",
    "scripts/issue_console_token.py",
    "scripts/ops/backup.py",
    "scripts/ops/sign_release_manifest.py",
    # 覆盖升级后按排除清单清理程序目录里的旧配置（安装器 [Run] 调用）。
    "scripts/purge_installed_config.py",
    # 覆盖升级后按 prune-manifest.json 删除「新版 payload 已剪掉」的旧文件
    # （安装器 [Run] 调用；全新安装时空转）。
    "scripts/purge_pruned_payload.py",
    "scripts/purge_upgrade_residue.py",  # 合并入口（安装器 [Run] 只调用一次）
    # 卸载前递归清 __pycache__（安装器 [UninstallRun] 调用；用 Python 而非
    # PowerShell，避免路径里的单引号/元字符破坏命令行）。
    "scripts/purge_pycache.py",
    # 服务未启动时也能出包的双击入口（离线诊断）。
    "scripts/collect_diagnostics.bat",
)

#: import 图看不到、但运行期确实会用的发行包（延迟导入 / 子进程入口）。
EXPLICIT_DISTS: Tuple[str, ...] = (
    "RestrictedPython",  # 沙箱子进程内导入
    "uvicorn",           # 启动器用 ``python -m uvicorn``
    "python-dotenv",     # 启动器读取 app.env
    "aiosqlite",         # 异步 SQLite 驱动（延迟导入）
    "cffi",              # cryptography 的 C 绑定（延迟导入 _cffi_backend）
    "h11",               # uvicorn 的 HTTP 协议实现（延迟导入）
    "click",             # uvicorn CLI 入口
    "websockets",        # 网关 WebSocket 路由（按需导入）
    "python-multipart",  # 表单/文件上传路由（按需导入）
    "jiter",             # openai 的 JSON 解析器，只在首次请求时导入
    "httpx",             # src/ai/providers.py 自建 Client（openai 只带 httpx2）
    "httpcore",          # httpx 的底层传输实现
    "anthropic",         # Anthropic provider（providers.py 方法体内延迟导入）
    "google-genai",      # Gemini provider（providers.py 方法体内延迟导入 google.genai）
    "python-docx",       # .docx 知识导入（模块名 docx）
    "lxml",              # python-docx 的 XML 后端
    "pypdf",             # .pdf 知识导入
    "sqlalchemy",        # 记忆/知识库 ORM（方法体内延迟导入）
    "greenlet",          # SQLAlchemy 的协程运行时
    "pywin32",           # 系统托盘 win32api/win32gui（importlib 延迟导入）
    # Run 50841878226 实证漏包三件：都在 requirements/pyproject 主依赖里，
    # 但只在函数体内惰性导入（more_itertools/requests_toolbelt）或非启动链
    # 模块顶层导入（portalocker），启动 import 图测不到。测量图已显式导入
    # （见 _MEASURE_CODE 末段），这里再登记一层兜底，与 anthropic/sqlalchemy
    # 双登记同式。防再漏回归：tests/test_stage_payload_lazy_deps.py。
    "more-itertools",    # src/common/chunking.py、windowing.py 函数体内导入
    "requests-toolbelt",  # src/common/multipart_form.py 顶层导入（非启动链）
    "portalocker",       # src/common/atomic_write.py 等顶层导入（非启动链）
    # 第一梯队A（2026-12-22）默认随包两引擎：启动 import 图测不到
    # （graphify 子进程 CLI、headroom 函数体内受保护导入），显式登记
    # 带上发行包。graphifyy 及其 tree-sitter 语言包/networkx 与
    # headroom 9 最小依赖中的 tiktoken/tomlkit/filelock 均在发行锁
    # （codegraph/context-compression extra）；headroom-ai 本体按裁剪
    # 设计不进声明面，由 prepare_release_venv.ps1 --no-deps 钉版
    # 0.46.0 装入发布 venv，钉版真相在
    # packaging/headroom-minimal-requirements.txt，SBOM trimmed 登记。
    "graphifyy",         # src/ai/code_graph.py 子进程 CLI（-m graphify）
    "networkx",          # graphifyy 传递依赖
    "tree-sitter",       # graphifyy 传递依赖（语言包基座）
    "tree-sitter-bash",
    "tree-sitter-c",
    "tree-sitter-c-sharp",
    "tree-sitter-cpp",
    "tree-sitter-elixir",
    "tree-sitter-fortran",
    "tree-sitter-go",
    "tree-sitter-groovy",
    "tree-sitter-java",
    "tree-sitter-javascript",
    "tree-sitter-json",
    "tree-sitter-julia",
    "tree-sitter-kotlin",
    "tree-sitter-lua",
    "tree-sitter-objc",
    "tree-sitter-php",
    "tree-sitter-powershell",
    "tree-sitter-python",
    "tree-sitter-ruby",
    "tree-sitter-rust",
    "tree-sitter-scala",
    "tree-sitter-swift",
    "tree-sitter-typescript",
    "tree-sitter-verilog",
    "tree-sitter-zig",
    "headroom-ai",       # src/ai/context_compression.py 受保护导入本体
    "tiktoken",          # headroom 最小依赖
    "tomlkit",           # headroom 最小依赖
    "filelock",          # headroom 最小依赖
)

#: 不属于任何发行包的伪模块（Cython 注入、Windows 解释器垫片、本仓库根模块）。
PSEUDO_MODULES: Set[str] = {
    "cython_runtime",
    "sitecustomize",
    "pywin32_bootstrap",
    "pywin32_system32",
    "error_types",  # 仓库根 error_types.py
}

#: 运行时不需要的标准库/工具目录（减小体积，不影响网关）。
STDLIB_SKIP_DIRS: Tuple[str, ...] = (
    "site-packages",
    "idlelib",
    "turtledemo",
    "lib2to3",
    "ensurepip",
    "curses",
    "msilib",
    "test",
)

_IGNORE = shutil.ignore_patterns(
    "__pycache__", "*.pyc", "*.pyo", "*.egg-info",
    "*.db", "*.db-wal", "*.db-shm", "*.sqlite3", "*.sqlite3-wal", "*.sqlite3-shm",
)

#: 复制第三方发行包（含无 RECORD 的回退分支）时额外剔除的上游测试内容。
_DIST_IGNORE = shutil.ignore_patterns(
    "__pycache__", "*.pyc", "*.pyo", "*.egg-info",
    "*.db", "*.db-wal", "*.db-shm", "*.sqlite3", "*.sqlite3-wal", "*.sqlite3-shm",
    "conftest.py", "tox.ini", "pytest.ini", "setup.cfg",
    "test", "tests", "testing", "test_*.py", "*_test.py",
)

#: 第三方发行包里只服务于上游测试、不属于运行时交付物的路径。
#: 上一版交付被审计出 344 个包内测试文件（pytest 用例/夹具/覆盖率配置），
#: 既撑大安装包，也让用户目录里出现和产品无关的脚本。
TEST_DIR_NAMES = frozenset({"test", "tests", "testing"})
TEST_FILE_NAMES = frozenset({"conftest.py", "tox.ini", "pytest.ini", "setup.cfg"})
TEST_FILE_GLOBS = ("test_*.py", "*_test.py")


def _is_test_artifact(relative: Path) -> bool:
    """发行包内的相对路径是否属于上游测试文件/目录。"""
    if any(part.lower() in TEST_DIR_NAMES for part in relative.parts[:-1]):
        return True
    name = relative.name.lower()
    if name in TEST_FILE_NAMES:
        return True
    return any(relative.match(pattern) for pattern in TEST_FILE_GLOBS)


# --------------------------------------------------------------------------- #
# 打包剪枝（A1–A13，见 docs/packaging-slimming-spec-20261108.md）
# --------------------------------------------------------------------------- #
#
# 为什么放在打包阶段而不是运行期：这些文件**从来没有被 import 过**，删的是安装
# 体积和首启杀软扫描面；一旦哪天真被 import 到，那是打包配置错了，必须当场炸掉。
# 所以这里同时产出两样东西：
#   * ``prune-manifest.json``（随包安装）：被删路径清单，供升级器清旧文件 + 运行期守卫读；
#   * ``_jarvis_prune_guard.py`` + ``.pth``（随包安装）：site 启动即注册 meta_path
#     查找器，命中清单模块时抛错，不让它退化成普通 ModuleNotFoundError 被吞掉。
#
# 开关：``--no-prune`` 或环境变量 ``JARVIS_PAYLOAD_PRUNE=0``（默认开，重建即回滚）。

@dataclass(frozen=True)
class PruneRule:
    """一条剪枝规则；``id`` 用于归因（哪条规则拿走了这个文件）。"""

    id: str
    title: str
    patterns: Tuple[str, ...] = ()
    suffixes: Tuple[str, ...] = ()
    tests_dirs: bool = False
    extra_modules: Tuple[str, ...] = ()
    mode: str = "block"
    enabled: bool = True
    note: str = ""


SITE_PACKAGES_PREFIX = "runtime/lib/site-packages/"

PRUNE_RULES: Tuple[PruneRule, ...] = (
    PruneRule(
        "A1", "pythonwin IDE 与 win32ui",
        patterns=("runtime/lib/site-packages/pythonwin/*",),
        extra_modules=("pythonwin", "win32ui", "pywin", "dde"),
        note="托盘只用 win32api/win32gui/win32con/win32file/win32pipe，另在 win32\\ 目录",
    ),
    PruneRule(
        "A2", "PyWin32 离线帮助",
        patterns=("runtime/lib/site-packages/pywin32.chm",),
        note="只有 win32help/pydoc 类工具会读 .chm",
    ),
    PruneRule(
        "A3", "示例目录（win32 / win32com / tcl tk / tix demos）",
        patterns=(
            "runtime/lib/site-packages/pythonwin/pywin/demos/*",
            "runtime/lib/site-packages/win32/demos/*",
            "runtime/lib/site-packages/win32com/demos/*",
            "runtime/lib/site-packages/win32comext/*/demos/*",
            "runtime/tcl/tix8.4.3/demos/*",
            "runtime/tcl/tk8.6/demos/*",
        ),
        note="示例脚本没有任何运行期入口",
    ),
    PruneRule(
        "A4", "lxml.objectify",
        patterns=("runtime/lib/site-packages/lxml/objectify*",),
        extra_modules=("lxml.objectify",),
        note="docx 只走 lxml.etree",
    ),
    PruneRule(
        "A5", "Tcl/Tix 扩展运行库",
        patterns=("runtime/tcl/tix8.4.3/*",),
        extra_modules=("tkinter.tix",),
        note="tix 自 3.7 废弃；首启 GUI 只用 tkinter + ttk",
    ),
    PruneRule(
        "A6", "win32comext 扩展包",
        patterns=("runtime/lib/site-packages/win32comext/*",),
        extra_modules=("win32comext",),
        note="COM 扩展（adsi/mapi/shell/…）零引用；core DLL 在 pywin32_system32",
    ),
    PruneRule(
        "A7", "adodbapi 与 isapi",
        patterns=("runtime/lib/site-packages/adodbapi/*", "runtime/lib/site-packages/isapi/*"),
        extra_modules=("adodbapi", "isapi"),
        note="数据库是 SQLite；isapi 是 IIS 扩展",
    ),
    PruneRule(
        "A8", "第三方包自带 tests/test",
        tests_dirs=True,
        note="不被任何 __init__ 链在运行期导入",
    ),
    PruneRule(
        "A9", "pydoc_data",
        patterns=("runtime/lib/pydoc_data/*",),
        extra_modules=("pydoc_data",),
        note="/docs 是 FastAPI Swagger，不用 pydoc",
    ),
    PruneRule(
        "A10", "zstandard",
        patterns=("runtime/lib/site-packages/zstandard/*",),
        extra_modules=("zstandard",),
        mode="observe",
        note="httpx 在 import 时以 try/ImportError 探测它：硬报错会让网关起不来，"
             "因此只记录不阻断（evt=prune.module_imported + 台账）",
    ),
    PruneRule(
        "A11", "watchfiles",
        patterns=("runtime/lib/site-packages/watchfiles/*",),
        extra_modules=("watchfiles",),
        enabled=False,
        note="实测回滚：uvicorn.supervisors 在顶层无条件 import watchfiles，"
             "删掉后 import uvicorn 直接失败（与是否带 --reload 无关）。保留 0.65 MiB。",
    ),
    PruneRule(
        "A12", "rich + pygments（整条回滚）",
        patterns=(
            "runtime/lib/site-packages/rich/*",
            "runtime/lib/site-packages/pygments/*",
            "runtime/lib/site-packages/rich_rst/*",
        ),
        extra_modules=("rich", "pygments", "rich_rst"),
        enabled=False,
        note="实测回滚：httpx/__init__.py → _main，在顶层无条件 ``import pygments.lexers``"
             " 与 ``import rich.console``（httpx 的 CLI extra 被打进了 wheel）。"
             "删任何一半都会让 import httpx 失败，因此整条保留（约 5.53 MiB）。"
             "要真正省下这块，得先让 httpx 以 base extra 重新安装，属于依赖面改动。",
    ),
    PruneRule(
        "A13", "类型桩 / C 头 / 静态库",
        suffixes=(".pyi", ".pxd", ".pyx", ".c", ".h", ".lib"),
        note="解释器运行期只加载 .py 与 .pyd",
    ),
)

PRUNE_MANIFEST_NAME = "prune-manifest.json"
PRUNE_GUARD_MODULE = "_jarvis_prune_guard"
PRUNE_GUARD_PTH = "jarvis_prune_guard.pth"


def _match_rule(rel: str) -> Tuple[PruneRule, str] | None:
    """按 A1→A13 顺序返回首个命中的规则（首命中归属，保证逐条可对账）。"""
    lower = rel.lower().replace("\\", "/")
    for rule in PRUNE_RULES:
        if not rule.enabled:
            continue
        if rule.patterns and any(fnmatchcase(lower, pattern) for pattern in rule.patterns):
            return rule, "pattern"
        if rule.tests_dirs and lower.startswith(SITE_PACKAGES_PREFIX):
            parts = lower[len(SITE_PACKAGES_PREFIX):].split("/")[:-1]
            if any(part in TEST_DIR_NAMES for part in parts):
                return rule, "tests-dir"
        if rule.suffixes and lower.startswith(SITE_PACKAGES_PREFIX):
            if lower.endswith(rule.suffixes):
                return rule, "suffix"
    return None


def _module_of(rel: str) -> str | None:
    """把被删文件路径换算成可导入模块名（.pyd / .py；``__init__`` 归到包名）。"""
    lower = rel.lower().replace("\\", "/")
    if lower.startswith("runtime/lib/pydoc_data/"):
        parts = lower[len("runtime/lib/pydoc_data/"):].split("/")
        prefix: List[str] = ["pydoc_data"]
    elif lower.startswith(SITE_PACKAGES_PREFIX):
        parts = lower[len(SITE_PACKAGES_PREFIX):].split("/")
        prefix = []
    else:
        return None
    filename = parts[-1]
    if not filename.endswith((".py", ".pyd")):
        # .pyi/.pxd/.pyx 不是可导入模块；删桩不能连带封掉同名包。
        return None
    stem = filename.split(".", 1)[0]
    if stem == "__init__":
        tail: List[str] = parts[:-1]
    else:
        tail = parts[:-1] + [stem]
    pieces = prefix + tail
    if not pieces:
        return None
    if any(piece.endswith((".dist-info", ".egg-info")) for piece in pieces):
        return None
    if not all(piece.isidentifier() or piece == "__init__" for piece in pieces):
        return None
    return ".".join(pieces)


def _prune_modules(paths: Iterable[str]) -> Dict[str, Dict[str, str]]:
    """由剪枝路径 + 规则里显式补充的模块名，生成「模块 → 归属规则」表。"""
    owners: Dict[str, Dict[str, str]] = {}
    for rel in paths:
        rule, _why = _match_rule(rel)  # type: ignore[misc]
        name = _module_of(rel)
        if name is None:
            continue
        current = owners.get(name)
        if current is None:
            owners[name] = {"rule": rule.id, "source": rel, "mode": rule.mode}
    for rule in PRUNE_RULES:
        if not rule.enabled:
            continue
        for name in rule.extra_modules:
            owners.setdefault(name, {
                "rule": rule.id,
                "source": "(目录级规则)",
                "mode": rule.mode,
            })
    # 父包已经整块被剪时，子模块不必重复登记（导入父包就会先爆）。
    minimal: Dict[str, Dict[str, str]] = {}
    for name in sorted(owners, key=lambda item: item.count(".")):
        if any(name.startswith(parent + ".") for parent in minimal):
            continue
        minimal[name] = owners[name]
    return minimal


def _remove_empty_dirs(app_dir: Path, paths: Iterable[str]) -> int:
    """只删除「因为剪枝才变空」的目录，避免误删结构目录。"""
    candidates: Set[Path] = set()
    for rel in paths:
        parent = (app_dir / rel).parent
        while parent != app_dir and app_dir in parent.parents:
            candidates.add(parent)
            parent = parent.parent
    removed = 0
    for directory in sorted(candidates, key=lambda item: len(item.parts), reverse=True):
        try:
            directory.rmdir()
            removed += 1
        except OSError:
            continue
    return removed


_PRUNE_GUARD_SOURCE = '''"""payload 剪枝守卫（由 packaging/stage_payload.py 生成，请勿手改）。

安装包里被剪掉的第三方模块一旦真的被 import，这里会**当场报错**，而不是让
Python 抛一个普通的 ``ModuleNotFoundError`` 被上层 ``except ImportError`` 吞掉、
变成「某个功能静默消失」。可选依赖（例如 httpx 探测 zstandard）标记为
``observe``：保持 ImportError 语义让调用方正常降级，但每次都写一行
``evt=prune.module_imported`` 到 stderr 和台账 ``prune-import-ledger.jsonl``。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# 本文件位于 {app}/runtime/Lib/site-packages/，向上三级即程序根。
_MANIFEST = Path(__file__).resolve().parents[3] / "prune-manifest.json"
_LEDGER = _MANIFEST.with_name("prune-import-ledger.jsonl")


class PrunedPayloadImportError(RuntimeError):
    """被剪枝的模块被真实导入：打包配置错误，不是「可选依赖缺失」。"""


class PrunedOptionalImportError(ImportError):
    """可选依赖被剪枝：保持 ImportError 语义，但留下可追踪的记录。"""


def _load_modules() -> dict:
    try:
        data = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or not data.get("enabled"):
        return {}
    return data.get("modules") or {}


_MODULES = {str(key): dict(value) for key, value in _load_modules().items()}


def _record(name: str, info: dict) -> None:
    line = (
        "evt=prune.module_imported module=%s rule=%s source=%s mode=%s"
        % (name, info.get("rule", "?"), info.get("source", "?"), info.get("mode", "block"))
    )
    print(line, file=sys.stderr)
    try:
        with _LEDGER.open("a", encoding="utf-8") as handle:
            handle.write(line + "\\n")
    except OSError:
        pass


class _PruneFinder:
    """meta_path 首位查找器：命中的名字由我们负责报错，不再落到 PathFinder。"""

    def find_spec(self, fullname, path=None, target=None):
        info = _MODULES.get(fullname)
        if info is None:
            return None
        _record(fullname, info)
        detail = "被剪枝的模块 %s 被导入（规则 %s，来源 %s），该文件不在安装包中。" % (
            fullname, info.get("rule", "?"), info.get("source", "?"))
        if info.get("mode") == "observe":
            raise PrunedOptionalImportError(
                detail + " 这是可选依赖，调用方应降级；如需该能力请重新打包并关闭剪枝。")
        raise PrunedPayloadImportError(
            detail + " 这不是可选依赖缺失：请修正打包规则，或用 --no-prune 重新打包。")


if not any(type(item).__name__ == "_PruneFinder" for item in sys.meta_path):
    sys.meta_path.insert(0, _PruneFinder())
'''


def _write_prune_manifest(app_dir: Path, report: Dict[str, Any]) -> str:
    manifest = {
        "enabled": bool(report["enabled"]),
        "version": report.get("version", ""),
        "rules": [
            {"id": rule.id, "title": rule.title, "enabled": rule.enabled, "note": rule.note}
            for rule in PRUNE_RULES
        ],
        "paths": sorted(report.get("paths", [])),
        "modules": report.get("modules", {}),
        "stats": {
            "files": int(report.get("files", 0)),
            "freed_bytes": int(report.get("freed_bytes", 0)),
            "by_rule": report.get("by_rule", {}),
        },
    }
    target = app_dir / PRUNE_MANIFEST_NAME
    target.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
        newline="\n",
    )
    return str(target)


def _write_prune_guard(app_dir: Path) -> Tuple[Path, Path]:
    """落 site-packages 守卫 + 让 site 启动时执行它的 .pth。"""
    site_packages = app_dir / "runtime" / "Lib" / "site-packages"
    module = site_packages / f"{PRUNE_GUARD_MODULE}.py"
    module.write_text(_PRUNE_GUARD_SOURCE, encoding="utf-8", newline="\n")
    pth = site_packages / PRUNE_GUARD_PTH
    pth.write_text(f"import {PRUNE_GUARD_MODULE}\n", encoding="utf-8", newline="\n")
    return module, pth


def _guard_self_check(app_dir: Path, modules: Dict[str, Dict[str, str]]) -> Dict[str, Any]:
    """反证守卫真的会响：被剪模块必须报错；可选依赖必须仍可按 ImportError 降级。"""
    python = app_dir / "runtime" / "python.exe"
    result: Dict[str, Any] = {"block": None, "observe": None}

    def _run(module: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(python), "-c", f"import {module}"],
            cwd=str(app_dir), capture_output=True, text=True, timeout=60,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                 "OPIK_TRACK_DISABLE": "true",
                 "OPIK_ANALYTICS_ENABLE": "false",
                 "OPIK_SENTRY_ENABLE": "false"},
        )

    blocked = next((name for name, info in modules.items() if info.get("mode") == "block"), None)
    if blocked:
        proc = _run(blocked)
        result["block"] = {
            "module": blocked,
            "returncode": proc.returncode,
            "raised": "PrunedPayloadImportError" in (proc.stderr or ""),
            "output": (proc.stderr or "").strip().splitlines()[-1:] or [""],
        }
        if proc.returncode == 0 or not result["block"]["raised"]:
            raise SystemExit(
                f"剪枝守卫失效：import {blocked} 没有报错（returncode={proc.returncode}）。"
                "拒绝产出安装包。"
            )
    observed = next((name for name, info in modules.items() if info.get("mode") == "observe"), None)
    if observed:
        proc = _run(observed)
        result["observe"] = {
            "module": observed,
            "returncode": proc.returncode,
            "degradable": "PrunedOptionalImportError" in (proc.stderr or ""),
            "output": (proc.stderr or "").strip().splitlines()[-1:] or [""],
        }
        if proc.returncode == 0 or not result["observe"]["degradable"]:
            raise SystemExit(
                f"剪枝守卫的可选依赖分支异常：import {observed} 既没降级也没记录。"
                "拒绝产出安装包。"
            )
    return result


def _prune_payload(app_dir: Path, *, enabled: bool, version: str) -> Dict[str, Any]:
    """把 A1–A13 应用到刚复制好的 payload 树，并落清单/守卫。"""
    report: Dict[str, Any] = {
        "enabled": bool(enabled),
        "version": version,
        "rules": [rule.id for rule in PRUNE_RULES],
        "paths": [],
        "modules": {},
        "files": 0,
        "freed_bytes": 0,
        "by_rule": {},
        "empty_dirs_removed": 0,
        "guard_check": None,
    }
    if enabled:
        for path in sorted(app_dir.rglob("*")):
            if not path.is_file() or path.name == PRUNE_MANIFEST_NAME:
                continue
            rel = path.relative_to(app_dir).as_posix()
            hit = _match_rule(rel)
            if hit is None:
                continue
            rule, _why = hit
            try:
                size = path.stat().st_size
                path.unlink()
            except OSError as exc:
                print(f"[prune] 跳过无法删除的 {rel}: {exc}")
                continue
            report["paths"].append(rel)
            report["files"] += 1
            report["freed_bytes"] += size
            bucket = report["by_rule"].setdefault(rule.id, {"files": 0, "bytes": 0})
            bucket["files"] += 1
            bucket["bytes"] += size
        report["empty_dirs_removed"] = _remove_empty_dirs(app_dir, report["paths"])
    report["modules"] = _prune_modules(report["paths"])
    _write_prune_manifest(app_dir, report)
    if enabled:
        _write_prune_guard(app_dir)
        report["guard_check"] = _guard_self_check(app_dir, report["modules"])
    freed_mb = report["freed_bytes"] / (1024 * 1024)
    if enabled:
        detail = ", ".join(
            f"{rid} {info['files']} 个/{info['bytes'] / (1024 * 1024):.2f} MiB"
            for rid, info in report["by_rule"].items()
        )
        print(
            f"[prune] A1–A13 命中 {report['files']} 个文件 / {freed_mb:.2f} MiB，"
            f"清空目录 {report['empty_dirs_removed']} 个；{detail}"
        )
        guard = report["guard_check"]
        rolled_back = [rule.id for rule in PRUNE_RULES if not rule.enabled]
        if rolled_back:
            print(f"[prune] 已回滚规则 {', '.join(rolled_back)}（被真实 eager import 证明不可剪）")
        print(
            "[prune] 守卫生效：import "
            f"{guard['block']['module']} → 拒绝（{guard['block']['output'][0][:90]}）；"
            f"import {guard['observe']['module']} → 可选降级（{guard['observe']['output'][0][:90]}）"
        )
    else:
        print("[prune] 已按 --no-prune 关闭：候选文件全部保留（回滚模式）")
    return report


_MEASURE_CODE = r"""
import importlib.metadata as md
import json
import sys

sys.path.insert(0, ".")
import src.gateway.main  # noqa: F401
# 本机恢复证明通道只在 lifespan 里延迟导入；冒烟会真实启动它，
# 因此这里也要把模块与 pywin32 依赖拉进离线运行时。
import src.gateway.local_proof  # noqa: F401
import src.common.local_proof_ipc  # noqa: F401
import src.common.windows_acl  # noqa: F401
import ntsecuritycon  # noqa: F401
import win32api  # noqa: F401
import win32con  # noqa: F401
import win32file  # noqa: F401
import win32pipe  # noqa: F401
import win32security  # noqa: F401
import src.ai.providers  # noqa: F401
# The provider HTTP stack is imported lazily inside ``provider.chat()``; a
# startup-only import graph therefore misses ``httpx2`` and its transitive
# ``httpcore2`` / ``truststore``. Import them here so the offline runtime
# contains what a real chat call needs (openai==3.13 uses httpx2).
import openai  # noqa: F401
import httpx2  # noqa: F401
import httpcore2  # noqa: F401
import truststore  # noqa: F401
# ``src/ai/providers.py`` 另建一个 httpx.Client（代理/超时）后再交给 openai；
# 该导入发生在 ``provider.chat()`` 内部，启动图与 openai 的 httpx2 都覆盖不到，
# 漏掉时线上表现是「No module named 'httpx'」、对话与目标拆解全部失败。
import httpx  # noqa: F401
import httpcore  # noqa: F401
# 同类问题：以下第三方包只在业务函数体内延迟导入，启动图看不到，
# 但都属于 requirements.txt 里的运行期硬依赖，缺了就会在真实使用时抛
# ModuleNotFoundError（不是优雅降级）。放在这里让实测 import 图带上它们
# 及各自的传递依赖（docx->lxml、sqlalchemy->greenlet 等）。
import anthropic  # noqa: F401  # src/ai/providers.py 的 Anthropic provider
# google.genai 的 __init__ 里会 ``import google.auth``；只把 google-genai 记进
# EXPLICIT_DISTS 而不真实导入，google-auth / pyasn1-modules 等传递依赖不会被
# 测量到，离线运行时自检会以 ModuleNotFoundError: google.auth 失败。
import google.genai  # noqa: F401  # Gemini provider（方法体内延迟导入）
import docx  # noqa: F401       # python-docx：.docx 知识导入
import pypdf  # noqa: F401      # .pdf 知识导入
import sqlalchemy  # noqa: F401  # 记忆/知识库 ORM
import uvicorn  # noqa: F401
import uvicorn.main  # noqa: F401
import uvicorn.protocols.http.auto  # noqa: F401
import dotenv  # noqa: F401
import aiosqlite  # noqa: F401
# 下面五个同样只在业务路径/子进程里出现，启动图带不上：
#   requests         —— src/ai/model_discovery.py 模块顶层导入，但该模块不在启动链上；
#                       漏掉时 offline 运行时首调模型发现即 ModuleNotFoundError，
#                       其传递依赖 urllib3 / certifi / idna / charset_normalizer 也一并缺失。
#   fastmcp / mcp    —— src/adapters/mcp/mcp_adapter.py（模块体导入，适配器按需加载）。
#   prometheus_client—— src/observability/metrics.py（指标注册）。
#   psutil           —— src/selfmod/sandbox.py（沙箱子进程守卫）。
import requests  # noqa: F401
import fastmcp  # noqa: F401
import mcp  # noqa: F401
import prometheus_client  # noqa: F401
import psutil  # noqa: F401
# 桌面壳（pywebview 6.2.1）：窗口后端在 src/desktop/native_window.py:243 的函数体
# 里才 ``import webview``，启动图覆盖不到；而 pywebview 的 WinForms 后端又在
# 真正开窗时才经 pythonnet/clr_loader 调 .NET、经 bottle/proxy_tools 起本地
# HTTP 与 JS 桥。少任何一个，安装版双击后不是 ImportError 就是窗口起不来。
# 这里显式导入整条栈，让实测 import 图把 5 个发行包及其传递依赖带进 payload。
import webview  # noqa: F401
# limits: src/common/rate_counting.py 函数体内惰性 import，启动图覆盖
# 不到；缺它网关启动即 RateCountingError（Windows CI 2026-12-21 实测）。
import limits  # noqa: F401
import bottle  # noqa: F401
import proxy_tools  # noqa: F401
import clr_loader  # noqa: F401
import clr  # noqa: F401
# 主依赖惰性/非启动链导入全量补齐（2026-12-21 审计，Run 50841878226
# payload 缺 more_itertools/requests_toolbelt 实证）：src 内全部第三方
# 导入逐个核对 pyproject 主依赖——硬导入或「缺失即抛错」型（try/except
# 后 raise 引擎不可用，limits 先例）一律显式导入测量图，带上发行包与
# 传递依赖；降级型（except 后走 fallback）与 optional-extra 不进
# payload，登记在 tests/test_stage_payload_lazy_deps.py 的 allowlist。
# 新增惰性主依赖漏加这里，该回归测试会红。portalocker 在此列：
# atomic_write 顶层导入它，但网关对 atomic_write 的导入在函数体内，
# 启动图不保证带上，checkout venv 缺它时测量在此大声失败而非静默漏包。
import PIL  # noqa: F401
import a2a  # noqa: F401
import apprise  # noqa: F401
import apscheduler  # noqa: F401
import authlib  # noqa: F401
import av  # noqa: F401
import bcrypt  # noqa: F401
import bracex  # noqa: F401
import cachetools  # noqa: F401
import casbin  # noqa: F401
import charset_normalizer  # noqa: F401
import chinese_calendar  # noqa: F401
import croniter  # noqa: F401
import cryptography  # noqa: F401
import dateutil  # noqa: F401
import ddgs  # noqa: F401
import email_validator  # noqa: F401
import fastapi  # noqa: F401
import feedparser  # noqa: F401
import frontmatter  # noqa: F401
import graphiti_core  # noqa: F401
import http_ece  # noqa: F401
import hypothesis  # noqa: F401
import id_validator  # noqa: F401
import idna  # noqa: F401
import json5  # noqa: F401
import json_repair  # noqa: F401
import jsonpointer  # noqa: F401
import jsonschema  # noqa: F401
import jwt  # noqa: F401
import markdown_it  # noqa: F401
import more_itertools  # noqa: F401
import multidict  # noqa: F401
import nh3  # noqa: F401
import numpy  # noqa: F401
import odf  # noqa: F401
import olefile  # noqa: F401
import openpyxl  # noqa: F401
import opentelemetry  # noqa: F401
import opik  # noqa: F401
import orjson  # noqa: F401
import packaging  # noqa: F401
import platformdirs  # noqa: F401
import playwright  # noqa: F401
import portalocker  # noqa: F401
import price_parser  # noqa: F401
import dateparser  # noqa: F401
import validators  # noqa: F401
import currency_converter  # noqa: F401
import jinja2  # noqa: F401
import htmldate  # noqa: F401
import pefile  # noqa: F401
import markitdown  # noqa: F401
import cdp_use  # noqa: F401
import e2b  # noqa: F401
import langfuse  # noqa: F401
import docling_core  # noqa: F401
import faker  # noqa: F401
import pymongo  # noqa: F401
import asyncpg  # noqa: F401
import altair  # noqa: F401
import pika  # noqa: F401
import kafka  # noqa: F401
import nats  # noqa: F401
import faststream  # noqa: F401
import minio  # noqa: F401
import all2md  # noqa: F401
import creoleparser  # noqa: F401
import diskcache  # noqa: F401
import docutils  # noqa: F401
import gemtext  # noqa: F401
import hindsight_client  # noqa: F401
import latex2mathml  # noqa: F401
import markdownify  # noqa: F401
import segno  # noqa: F401
import sortedcontainers  # noqa: F401
import torrent_parser  # noqa: F401
import Bio  # noqa: F401
import tzfpy  # noqa: F401
import parsel  # noqa: F401
import tinytag  # noqa: F401
import pptx  # noqa: F401
import py_vapid  # noqa: F401
import pyasn1  # noqa: F401
import pybreaker  # noqa: F401
import pycrdt  # noqa: F401
import pydantic  # noqa: F401
import pydantic_core  # noqa: F401
import pyotp  # noqa: F401
import pypdfium2  # noqa: F401
import pyrage  # noqa: F401
import pysubs2  # noqa: F401
import pywebpush  # noqa: F401
import pywinauto  # noqa: F401
import redis  # noqa: F401
import regex  # noqa: F401
import reportlab  # noqa: F401
import requests_toolbelt  # noqa: F401
import rich  # noqa: F401
import rouge_score  # noqa: F401
import sacrebleu  # noqa: F401
import sherpa_onnx  # noqa: F401
import simpleeval  # noqa: F401
import sse_starlette  # noqa: F401
import starlette  # noqa: F401
import structlog  # noqa: F401
import svgelements  # noqa: F401
import tantivy  # noqa: F401
import tenacity  # noqa: F401
import vobject  # noqa: F401  # vCard 解析（src/office/business_card.py 缺失即抛错）
import watchfiles  # noqa: F401
import wcmatch  # noqa: F401
import yaml  # noqa: F401
import yarl  # noqa: F401
import zxingcpp  # noqa: F401
# 巡逻/真活新主依赖补齐（2026-12-30 ci-cluster-shard6）：单出口/真活硬导入
# 但不在启动链，测量图漏带会静默漏包；与 test_stage_payload_lazy_deps 同批。
import astral  # noqa: F401
import barcode  # noqa: F401
import base58  # noqa: F401
import bibtexparser  # noqa: F401
import bibliography_io  # noqa: F401
import borax  # noqa: F401
import brotli  # noqa: F401
import cbor2  # noqa: F401
import cn2an  # noqa: F401
import cron_descriptor  # noqa: F401
import deepdiff  # noqa: F401
import distro  # noqa: F401
import dns  # noqa: F401
import emoji  # noqa: F401
import ezdxf  # noqa: F401
import filetype  # noqa: F401
import fontTools  # noqa: F401
import fountain_parser  # noqa: F401
import gedcom7  # noqa: F401
import geographiclib  # noqa: F401
import geojson  # noqa: F401
import glom  # noqa: F401
import hijridate  # noqa: F401
import icalendar  # noqa: F401
import inflect  # noqa: F401
import jaconv  # noqa: F401
import jellyfish  # noqa: F401
import jmespath  # noqa: F401
import jsonpatch  # noqa: F401
import langcodes  # noqa: F401
import lz4  # noqa: F401
import msgpack  # noqa: F401
import mwparserfromhell  # noqa: F401
import nbformat  # noqa: F401
import opencc  # noqa: F401
import openlocationcode  # noqa: F401
import orgparse  # noqa: F401
import pangu  # noqa: F401
import phonenumbers  # noqa: F401
import pint  # noqa: F401
import py3langid  # noqa: F401
import pygltflib  # noqa: F401
import pygments  # noqa: F401
import pygments_step  # noqa: F401
import pygrok  # noqa: F401
import pylatexenc  # noqa: F401
import python_hosts  # noqa: F401
import qrcode  # noqa: F401
import rispy  # noqa: F401
import ruamel  # noqa: F401
import slugify  # noqa: F401
import snappy  # noqa: F401
import snowballstemmer  # noqa: F401
import sqids  # noqa: F401
import sqlparse  # noqa: F401
import sympy  # noqa: F401
import stl  # noqa: F401
import striprtf  # noqa: F401
import textile  # noqa: F401
import tinycss2  # noqa: F401
import tinyobjloader  # noqa: F401
import tldextract  # noqa: F401
import tree_sitter  # noqa: F401
import tree_sitter_pod  # noqa: F401
import ulid  # noqa: F401
import unidiff  # noqa: F401
import uniseg  # noqa: F401
import utm  # noqa: F401
import webcolors  # noqa: F401
import xxhash  # noqa: F401
import zstandard  # noqa: F401

stdlib = set(sys.stdlib_module_names)
pseudo = set(%(pseudo)r)
modules = {
    name.split(".", 1)[0]
    for name in sys.modules
    if not name.startswith(("src", "_"))
    and name.split(".", 1)[0] not in stdlib
    and name.split(".", 1)[0] not in pseudo
}
mapping = md.packages_distributions()
resolved = {}
unmapped = []
for module in sorted(modules):
    candidates = list(mapping.get(module) or [])
    if not candidates:
        try:
            candidates = [md.distribution(module).metadata["Name"]]
        except Exception:
            unmapped.append(module)
            continue
    for candidate in candidates:
        try:
            distribution = md.distribution(candidate)
        except Exception:
            unmapped.append(f"{module}->{candidate}")
            continue
        resolved[distribution.metadata["Name"] or candidate] = distribution.version
print("RESULT:" + json.dumps({"dists": resolved, "unmapped": unmapped}))
"""


def _measure_distributions() -> Tuple[Dict[str, str], List[str]]:
    """在子进程里按真实 import 图测量依赖，避免污染本进程。"""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OPIK_TRACK_DISABLE"] = "true"
    env["OPIK_ANALYTICS_ENABLE"] = "false"
    env["OPIK_SENTRY_ENABLE"] = "false"
    env.pop("PYTHONPATH", None)
    code = _MEASURE_CODE % {"pseudo": sorted(PSEUDO_MODULES)}
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        env=env,
    )
    if proc.returncode != 0:
        raise SystemExit(f"依赖测量失败：\n{proc.stdout}\n{proc.stderr}")
    for line in proc.stdout.splitlines():
        if line.startswith("RESULT:"):
            payload = json.loads(line[len("RESULT:"):])
            return payload["dists"], payload["unmapped"]
    raise SystemExit(f"依赖测量没有输出结果：\n{proc.stdout}\n{proc.stderr}")


def _copy_tree(source: Path, destination: Path, extra_ignore: Iterable[str] = ()) -> int:
    if destination.exists():
        shutil.rmtree(destination)
    ignore = _IGNORE
    if tuple(extra_ignore):
        ignore = shutil.ignore_patterns(*_IGNORE_SOURCES, *extra_ignore)
    shutil.copytree(source, destination, ignore=ignore)
    return sum(1 for entry in destination.rglob("*") if entry.is_file())


def _copy_licenses(app_dir: Path) -> int:
    """随包 licenses/ = packaging/licenses 与 docs/compliance/licenses 并集。

    同名文件两处逐字一致（守卫钉住）；前端 chunk 文本只在后者，
    运行时文本只在前者，任一单拷都会让声明引用落空。
    """
    destination = app_dir / "licenses"
    copied = _copy_tree(LICENSES_DIR, destination)
    if FRONTEND_LICENSES_DIR.is_dir():
        for source in sorted(FRONTEND_LICENSES_DIR.iterdir()):
            if source.is_file() and not (destination / source.name).is_file():
                shutil.copyfile(source, destination / source.name)
                copied += 1
    return copied


_IGNORE_SOURCES = (
    "__pycache__", "*.pyc", "*.pyo",
    "*.db", "*.db-wal", "*.db-shm", "*.sqlite3", "*.sqlite3-wal", "*.sqlite3-shm",
)


def copy_ui2_workbench(app_dir: Path) -> int:
    """把 JARVIS 2.0 工作台整树复制进安装树（/ui2 挂载前提）。

    缺 index.html 即显性失败（adapter 内嵌于 index）：少了它，装完打开 /ui2 不是
    404 就是白屏，绝不静默出一个没有 2.0 工作台的包。单文件构建脚本
    本身不随包（交付单文件由构建脚本另行生成，见
    ``build_windows_installer.ps1``）。
    """
    for rel in ("index.html", "sw.js",
                "manifest.webmanifest", "icons/icon-192.png",
                "icons/icon-512.png",
                "assets/living-3d.js",
                "assets/living3d/world/world.json",
                "assets/living3d/building/building-L1.glb",
                "assets/living3d/building/building-L2.glb",
                "assets/living3d/LICENSE",
                "assets/living3d/NOTICE-kantor-rpg.txt",
                "rig/rig-engine.js", "rig/assets/rig-00/base.png", "rig/assets/rig-01/base.png", "rig/assets/rig-02/base.png", "rig/assets/rig-03/base.png", "rig/assets/rig-04/base.png", "rig/assets/rig-05/base.png", "rig/assets/rig-06/base.png", "rig/assets/rig-07/base.png", "rig/assets/rig-08/base.png", "rig/assets/rig-09/base.png", "rig/assets/rig-10/base.png", "rig/assets/rig-11/base.png", "rig/assets/rig-12/base.png", "rig/assets/rig-13/base.png", "rig/assets/rig-14/base.png"):
        if not (UI2_WORKBENCH_DIR / rel).is_file():
            raise SystemExit(
                f"JARVIS 2.0 工作台缺失：{UI2_WORKBENCH_DIR / rel} 不存在，拒绝出包。"
            )
    # 家具 GLB 按 world.json 布局类型逐一校验：缺一即装完 3D
    # 办公室静默缺家具，拦包不静默（asset-check 20261226）。
    try:
        world = json.loads(
            (UI2_WORKBENCH_DIR / "assets/living3d/world/world.json")
            .read_text(encoding="utf-8"))
        fixture_types = {f["type"] for f in world["fixtures"]}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(
            f"JARVIS 3D 办公室布局不可读：{exc}，拒绝出包。") from exc
    for fixture_type in sorted(fixture_types):
        rel = f"assets/living3d/furniture/{fixture_type}.glb"
        if not (UI2_WORKBENCH_DIR / rel).is_file():
            raise SystemExit(
                f"JARVIS 3D 办公室家具缺失：{UI2_WORKBENCH_DIR / rel} "
                "不存在，拒绝出包。")
    return _copy_tree(
        UI2_WORKBENCH_DIR, app_dir / "ui2-workbench",
        extra_ignore=("build-single-file.py", "single-file.html"),
    )

def copy_restic(
    app_dir: Path,
    *,
    require: bool = True,
    archive_path: Path | None = None,
    manifest_path: Path | None = None,
) -> Dict[str, Any]:
    """把钉版 restic 官方归档校验后解进安装树（B09 二进制随包）。

    真相源是 ``packaging/restic-manifest.json``：版本 0.20.0、
    BSD-2-Clause、官方归档 sha256 钉版。归档由
    ``JARVIS_RESTIC_ARCHIVE`` 或 ``packaging/restic-runtime/`` 提供
    （下载暂存见 fetch_restic.py），本体不入库。Windows payload
    （``require=True``）缺失或 sha256 不符即中止出包，绝不静默出
    一个增量备份不启用的包；探测树 ``require=False`` 如实登记
    skipped-missing、不复制冒充。解出单 exe 落
    ``runtime-restic/restic.exe``，BSD-2 全文落
    ``runtime-restic/LICENSE``，钉版清单随包于
    ``packaging/restic-manifest.json``。
    """
    import zipfile

    manifest_file = Path(manifest_path) if manifest_path else RESTIC_MANIFEST
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"packaging/restic-manifest.json 无法解析：{exc}，拒绝出包。"
        ) from exc
    archive = (manifest.get("archives") or {}).get("windows_amd64") or {}
    if manifest.get("version") != "0.20.0" or \
            manifest.get("license") != "BSD-2-Clause" or \
            not archive.get("sha256") or not archive.get("member"):
        raise SystemExit("restic 钉版清单漂移（版本/许可证/哈希），拒绝出包。")
    if archive_path is None:
        env = os.environ.get("JARVIS_RESTIC_ARCHIVE", "").strip()
        archive_path = Path(env) if env else (
            RESTIC_STAGING_DIR / str(archive.get("file") or ""))
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        if require:
            raise SystemExit(
                f"restic 官方归档缺失：{archive_path} 不存在，拒绝出包"
                "（先跑 python packaging/fetch_restic.py 下载暂存，"
                "或设 JARVIS_RESTIC_ARCHIVE 指向已校验归档）。")
        return {"restic_version": manifest["version"],
                "restic_runtime": "skipped-missing"}
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if digest != archive["sha256"]:
        raise SystemExit(
            f"restic 归档 sha256 不符：实得 {digest}，清单钉版 "
            f"{archive['sha256']}，拒绝出包。")
    try:
        with zipfile.ZipFile(archive_path) as zf:
            payload = zf.read(archive["member"])
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        raise SystemExit(
            f"restic 归档内找不到 {archive['member']}：{exc}，拒绝出包。"
        ) from exc
    if not RESTIC_LICENSE_TEXT.is_file():
        raise SystemExit(
            f"restic 许可证全文缺失：{RESTIC_LICENSE_TEXT}，拒绝出包。")
    dest_dir = app_dir / "runtime-restic"
    if dest_dir.is_symlink():
        raise SystemExit("payload runtime-restic 是符号链接，拒绝出包。")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True)
    (dest_dir / "restic.exe").write_bytes(payload)
    shutil.copyfile(RESTIC_LICENSE_TEXT, dest_dir / "LICENSE")
    manifest_dest = app_dir / "packaging" / "restic-manifest.json"
    manifest_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_file, manifest_dest)
    return {"restic_version": manifest["version"],
            "restic_runtime": "bundled",
            "restic_sha256": digest}


def copy_agent_desktop(
    app_dir: Path,
    *,
    require: bool = True,
    archive_path: Path | None = None,
    manifest_path: Path | None = None,
) -> Dict[str, Any]:
    """把钉版 agent-desktop 官方归档校验后解进安装树（二进制随包）。

    真相源是 ``packaging/agent-desktop-manifest.json``：版本 1.4.1、
    Apache-2.0、官方归档与 exe 双 sha256 钉版。归档由
    ``JARVIS_AGENT_DESKTOP_ARCHIVE`` 或
    ``packaging/agent-desktop-runtime/`` 提供（下载暂存见
    fetch_agent_desktop.py），本体不入库。Windows payload
    （``require=True``）缺失或哈希不符即中止出包，绝不静默出一个
    语义桌面控制不启用的包；探测树 ``require=False`` 如实登记
    skipped-missing。上游 exe 未做 Authenticode 签名（清单
    signed=false 如实登记），来源证明靠 GitHub build attestation
    + 钉版哈希双门，正式包签名待 Hughes 证书决策。
    """
    import tarfile

    manifest_file = Path(manifest_path) if manifest_path else AGENT_DESKTOP_MANIFEST
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"packaging/agent-desktop-manifest.json 无法解析：{exc}，拒绝出包。"
        ) from exc
    archive = (manifest.get("archives") or {}).get("windows_amd64") or {}
    if manifest.get("version") != "1.4.1" or \
            manifest.get("license") != "Apache-2.0" or \
            not archive.get("sha256") or not archive.get("exe_sha256") or \
            not archive.get("member"):
        raise SystemExit("agent-desktop 钉版清单漂移（版本/许可证/哈希），拒绝出包。")
    if archive_path is None:
        env = os.environ.get("JARVIS_AGENT_DESKTOP_ARCHIVE", "").strip()
        archive_path = Path(env) if env else (
            AGENT_DESKTOP_STAGING_DIR / str(archive.get("file") or ""))
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        if require:
            raise SystemExit(
                f"agent-desktop 官方归档缺失：{archive_path} 不存在，拒绝出包"
                "（先跑 python packaging/fetch_agent_desktop.py 下载暂存，"
                "或设 JARVIS_AGENT_DESKTOP_ARCHIVE 指向已校验归档）。")
        return {"agent_desktop_version": manifest["version"],
                "agent_desktop_runtime": "skipped-missing"}
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if digest != archive["sha256"]:
        raise SystemExit(
            f"agent-desktop 归档 sha256 不符：实得 {digest}，清单钉版 "
            f"{archive['sha256']}，拒绝出包。")
    try:
        with tarfile.open(archive_path, "r:gz") as tf:
            member = tf.extractfile(archive["member"])
            payload = member.read() if member is not None else None
    except (OSError, KeyError, tarfile.TarError) as exc:
        raise SystemExit(
            f"agent-desktop 归档内找不到 {archive['member']}：{exc}，拒绝出包。"
        ) from exc
    if payload is None:
        raise SystemExit(
            f"agent-desktop 归档内找不到 {archive['member']}，拒绝出包。")
    exe_digest = hashlib.sha256(payload).hexdigest()
    if exe_digest != archive["exe_sha256"]:
        raise SystemExit(
            f"agent-desktop exe sha256 不符：实得 {exe_digest}，清单钉版 "
            f"{archive['exe_sha256']}，拒绝出包。")
    if not AGENT_DESKTOP_LICENSE_TEXT.is_file():
        raise SystemExit(
            f"agent-desktop 许可证全文缺失：{AGENT_DESKTOP_LICENSE_TEXT}，拒绝出包。")
    dest_dir = app_dir / "runtime-agent-desktop"
    if dest_dir.is_symlink():
        raise SystemExit("payload runtime-agent-desktop 是符号链接，拒绝出包。")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True)
    (dest_dir / "agent-desktop.exe").write_bytes(payload)
    shutil.copyfile(AGENT_DESKTOP_LICENSE_TEXT, dest_dir / "LICENSE")
    manifest_dest = app_dir / "packaging" / "agent-desktop-manifest.json"
    manifest_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_file, manifest_dest)
    return {"agent_desktop_version": manifest["version"],
            "agent_desktop_runtime": "bundled",
            "agent_desktop_sha256": digest,
            "agent_desktop_exe_sha256": exe_digest}


def copy_activepieces_runtime(
    app_dir: Path,
    *,
    require: bool = True,
    runtime_dir: Path | None = None,
    manifest_path: Path | None = None,
) -> Dict[str, Any]:
    """把钉版 Activepieces piece 运行时（node_modules）带进安装树（B15）。

    真相源是 ``packaging/activepieces-manifest.json``：piece 名/版本/
    MIT/lock sha256/integrity 钉版。node_modules 本体不入库：构建时
    先跑 ``packaging/fetch_activepieces_runtime.py``（按仓库
    ``runtime/package-lock.json`` npm ci），或用
    ``JARVIS_ACTIVEPIECES_RUNTIME_DIR`` 指向预构建 runtime 目录。
    本函数按 lock 的 packages 精确集校验暂存树（每包在位且版本
    与 lock 一致、lock 字节哈希与清单一致），拒绝 ee /
    piece-cloud-oauth2 / telemetry 件与符号链接；Windows payload
    （``require=True``）缺失或漂移即中止出包，绝不静默出一个
    piece 执行面不可用的包；探测树 ``require=False`` 如实登记
    skipped-missing。落点与 adapter 运行时路径一致：
    ``src/integrations/activepieces/runtime/``（package.json /
    package-lock.json / runner.cjs / node_modules），钉版清单随包
    于 ``packaging/activepieces-manifest.json``。
    """
    manifest_file = (Path(manifest_path) if manifest_path
                     else ACTIVEPIECES_MANIFEST)
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"packaging/activepieces-manifest.json 无法解析：{exc}，"
            "拒绝出包。") from exc
    if manifest.get("name") != "@activepieces/piece-http" or \
            manifest.get("version") != "0.13.8" or \
            manifest.get("license") != "MIT" or \
            not manifest.get("lock_sha256") or \
            not manifest.get("integrity"):
        raise SystemExit(
            "activepieces 钉版清单漂移（名/版本/许可证/哈希），拒绝出包。")
    if runtime_dir is None:
        env = os.environ.get("JARVIS_ACTIVEPIECES_RUNTIME_DIR", "").strip()
        runtime_dir = Path(env) if env else ACTIVEPIECES_RUNTIME_DIR
    runtime_dir = Path(runtime_dir)
    node_modules = runtime_dir / "node_modules"
    if not node_modules.is_dir():
        if require:
            raise SystemExit(
                f"activepieces runtime node_modules 缺失：{node_modules} "
                "不存在，拒绝出包（先跑 python "
                "packaging/fetch_activepieces_runtime.py 按 lock 暂存，"
                "或设 JARVIS_ACTIVEPIECES_RUNTIME_DIR 指向预构建 "
                "runtime 目录）。")
        return {"activepieces_version": manifest["version"],
                "activepieces_runtime": "skipped-missing"}
    lock_file = runtime_dir / "package-lock.json"
    try:
        lock_bytes = lock_file.read_bytes()
        lock = json.loads(lock_bytes)
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"activepieces runtime package-lock.json 无法解析：{exc}，"
            "拒绝出包。") from exc
    if hashlib.sha256(lock_bytes).hexdigest() != manifest["lock_sha256"]:
        raise SystemExit(
            "activepieces runtime lock sha256 与钉版清单不符，拒绝出包。")
    packages = {
        rel: meta for rel, meta in (lock.get("packages") or {}).items()
        if rel.startswith("node_modules/")
    }
    piece_rel = "node_modules/@activepieces/piece-http"
    if packages.get(piece_rel, {}).get("version") != manifest["version"] or \
            packages.get(piece_rel, {}).get("integrity") != \
            manifest["integrity"]:
        raise SystemExit(
            "activepieces lock 内 piece 版本/integrity 与钉版清单不符，"
            "拒绝出包。")
    # 精确集：暂存 node_modules 的包集必须恰为 lock 包集（.bin /
    # .package-lock.json 是 npm 本地元数据，不随包、也不算漂移）。
    staged: Set[str] = set()
    for path in node_modules.rglob("*"):
        rel = path.relative_to(runtime_dir).as_posix()
        parts = rel.split("/")
        if path.is_symlink():
            raise SystemExit(
                f"activepieces runtime 含符号链接 {rel}，拒绝出包。")
        if any(part in ("ee", "piece-cloud-oauth2", "telemetry")
               or part.startswith("piece-cloud-oauth2")
               for part in parts):
            raise SystemExit(
                f"activepieces runtime 含禁用件 {rel}"
                "（ee/cloud-oauth2/telemetry 永不随包），拒绝出包。")
        if len(parts) > 3 and parts[1].startswith("@"):
            staged.add("/".join(parts[:3]))
        elif len(parts) > 2 and not parts[1].startswith((".", "@")):
            staged.add("/".join(parts[:2]))
    if staged != set(packages):
        raise SystemExit(
            "activepieces runtime node_modules 包集与 lock 精确集不符："
            f"缺失 {sorted(set(packages) - staged)}，"
            f"多余 {sorted(staged - set(packages))}，拒绝出包。")
    for rel, meta in packages.items():
        pkg_file = runtime_dir / rel / "package.json"
        try:
            pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(
                f"activepieces runtime {rel}/package.json 无法解析："
                f"{exc}，拒绝出包。") from exc
        expected_name = rel[len("node_modules/"):]
        if pkg.get("name") != expected_name or \
                pkg.get("version") != meta.get("version"):
            raise SystemExit(
                f"activepieces runtime {rel} 名/版本漂移"
                f"（{pkg.get('name')}@{pkg.get('version')}），拒绝出包。")
    for name in ("package.json", "runner.cjs"):
        if not (runtime_dir / name).is_file():
            raise SystemExit(
                f"activepieces runtime 缺 {name}，拒绝出包。")
    dest = app_dir / "src" / "integrations" / "activepieces" / "runtime"
    if dest.is_symlink() or (dest / "node_modules").is_symlink():
        raise SystemExit(
            "payload activepieces runtime 是符号链接，拒绝出包。")
    dest.mkdir(parents=True, exist_ok=True)
    stale = dest / "node_modules"
    if stale.exists():
        shutil.rmtree(stale)
    for name in ("package.json", "package-lock.json", "runner.cjs"):
        shutil.copyfile(runtime_dir / name, dest / name)
    file_count = 0
    for rel in sorted(packages):
        source = runtime_dir / rel
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, target)
        file_count += sum(1 for p in target.rglob("*") if p.is_file())
    manifest_dest = app_dir / "packaging" / "activepieces-manifest.json"
    manifest_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_file, manifest_dest)
    return {"activepieces_version": manifest["version"],
            "activepieces_runtime": "bundled",
            "activepieces_files": file_count}


def copy_sidecar(
    app_dir: Path,
    *,
    require_node_runtime: bool = True,
    node_runtime_dir: Path | None = None,
    go_engine_bin: Path | None = None,
) -> Dict[str, Any]:
    """把双引擎 sidecar + 钉版 Node 运行时复制进安装树（入包登记）。

    真相源是 ``packaging/dual-engine-manifest.json``（钉版清单）+
    ``compliance/DUAL-ENGINE-SBOM.json``（bundled 登记）：构建时先用
    ``src.dual_engine.manifest`` 校验清单，再与 ``sidecar/package.json``
    的 version/engines/零依赖逐项对账，任一漂移即中止出包——绝不静默
    出一个 sidecar 缺失、Node 版本不对或带未登记 npm 依赖的包。

    Node 运行时本体不入库：构建时由 ``JARVIS_NODE_RUNTIME_DIR`` 或
    ``packaging/node-runtime/`` 提供官方发行目录（node.exe + LICENSE）。
    Windows payload（``require_node_runtime=True``）缺失即中止；认版
    唯一门是 manifest ``official_sha256`` 对暂存 ``node.exe`` 的哈希
    （非 exe 的 ``node`` 靠 ``--version`` 字符串可冒充，一律拒绝），
    LICENSE 须过官方全文哈希门（CRLF 归一化等价）。Linux 探测树传
    ``require_node_runtime=False``：复制 sidecar 源码；暂存运行时只
    认哈希验证过的 ``node.exe``，非 exe 暂存一律跳过不复制进
    ``runtime-node/``（探测树不冒充 Windows 运行时面），如实登记。
    复制后逐文件核对 payload sidecar 集 == 源非测试集，缺一即中止
    （新 TS 核心漏入包无静默通道）。
    """
    from src.dual_engine.manifest import (  # noqa: PLC0415
        assert_valid_manifest,
        compatibility_warnings,
    )

    # 严格 JSON 与组装后单一校验共用同一实现（第十三批 C：
    # 重复键/NaN 常量拒绝，不另复制判定）。
    packaging_dir = str(Path(__file__).resolve().parent)
    if packaging_dir not in sys.path:
        sys.path.insert(0, packaging_dir)
    from dual_engine_payload import (  # noqa: PLC0415
        MAX_SIDECAR_FILE_BYTES,
        payload_case_variant_problems,
        payload_registration_dir_problems,
        sidecar_import_problems,
        sidecar_shape_problems,
        sidecar_static_problems,
        sidecar_windows_path_problems,
        strict_json_loads,
        validate_sbom_registration,
    )

    # Source registration files must be real files (sixteenth
    # C): a symlinked/hardlinked manifest or SBOM registration
    # staged through a mutable target outside the repo, and
    # byte identity against that same target proved nothing.
    for source in (DUAL_ENGINE_MANIFEST,
                   DUAL_ENGINE_SBOM_REGISTRATION):
        if source.is_symlink() or (
                source.is_file() and source.stat().st_nlink > 1):
            raise SystemExit(
                f"双引擎源登记件 {source} 是符号链接/硬链接，"
                "拒绝出包（源登记面必须是仓库实文件）。")
    if SIDECAR_DIR.is_symlink():
        raise SystemExit(
            f"sidecar 源目录 {SIDECAR_DIR} 是符号链接，拒绝出包"
            "（随包源必须是仓库实目录）。")
    manifest = assert_valid_manifest(DUAL_ENGINE_MANIFEST)
    warnings = compatibility_warnings(manifest)
    if warnings:
        raise SystemExit(
            "双引擎清单兼容警告未清零，拒绝出包：" + "; ".join(warnings))
    if manifest.get("bundling", {}).get("status") != "bundled":
        raise SystemExit("双引擎清单 bundling.status 不是 bundled，拒绝出包。")
    # 畸形登记 fail-closed（第十一批 C）：SBOM/package.json 非
    # 对象或不可解析此前裸抛 AttributeError/JSONDecodeError，
    # 出包中止但无登记口径；一律 SystemExit 明示拒绝。
    try:
        registration = strict_json_loads(
            DUAL_ENGINE_SBOM_REGISTRATION.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"compliance/DUAL-ENGINE-SBOM.json 无法解析：{exc}，"
            "拒绝出包。") from exc
    if not isinstance(registration, dict) or \
            registration.get("status") != "bundled":
        raise SystemExit(
            "compliance/DUAL-ENGINE-SBOM.json status 不是 bundled，拒绝出包。")
    # SBOM registration gate on every staging path (sixteenth
    # C): the probe tree (no runtime copied) never reaches the
    # post-assembly gate, so a garbage/drifted registration
    # staged successfully behind a bundled status. Same single
    # implementation as the assembled gate.
    sbom_problems = validate_sbom_registration(
        registration, manifest, REPO_ROOT)
    if sbom_problems:
        raise SystemExit(
            "compliance/DUAL-ENGINE-SBOM.json 登记校验未通过，"
            "拒绝出包：" + "; ".join(sbom_problems))

    try:
        package = strict_json_loads(
            (SIDECAR_DIR / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"sidecar/package.json 无法解析：{exc}，拒绝出包。") from exc
    if not isinstance(package, dict):
        raise SystemExit(
            "sidecar/package.json 必须是 JSON 对象，拒绝出包。")
    # 键集精确（第十二批 C，与组装后单一校验同口径）：
    # preinstall 等额外 scripts、bin/exports 等未知键此前
    # stage 与组装门全放行，零依赖启动面只有 start 一项。
    if set(package) != {"description", "engines", "name",
                        "private", "scripts", "type", "version"}:
        raise SystemExit(
            "sidecar package.json 键集应恰为登记集，实为 "
            f"{sorted(str(key) for key in package)}，拒绝出包。")
    # 包身份单名（第八批 C）：package.json name 此前与 manifest/
    # SBOM/NOTICES 的 jarvis-node-sidecar 双名并存且无人核对；
    # private/type/scripts.start 是 supervisor 启动形态，漂移即
    # 随包 sidecar 起不来或被误发布，逐项钉死。
    if package.get("name") != manifest["sidecar"]["name"]:
        raise SystemExit(
            f"sidecar 包名漂移：package.json {package.get('name')!r} != "
            f"manifest {manifest['sidecar']['name']!r}，拒绝出包。")
    if not isinstance(package.get("description"), str) or \
            not package.get("description").strip():
        raise SystemExit(
            "sidecar package.json description 必须是非空字符串，拒绝出包。")
    if package.get("private") is not True:
        raise SystemExit("sidecar package.json private 必须为 true，拒绝出包。")
    if package.get("type") != "module":
        raise SystemExit("sidecar package.json type 必须为 module，拒绝出包。")
    scripts = package.get("scripts")
    if not isinstance(scripts, dict) or set(scripts) != {"start"} or \
            scripts.get("start") != "node src/server.ts":
        raise SystemExit(
            "sidecar scripts 应恰为 start='node src/server.ts' 一项，"
            "拒绝出包。")
    if package.get("version") != manifest["sidecar"]["version"]:
        raise SystemExit(
            f"sidecar 版本漂移：package.json {package.get('version')} != "
            f"manifest {manifest['sidecar']['version']}，拒绝出包。")
    for dep_field in ("dependencies", "devDependencies",
                      "peerDependencies", "optionalDependencies",
                      "bundledDependencies"):
        deps = package.get(dep_field)
        if deps:
            # 非对象依赖字段不裸抛（第十二批 C：sorted(int)
            # 此前 TypeError 崩出包，无登记口径）。
            names = sorted(deps) if isinstance(deps, dict) \
                else [repr(deps)]
            raise SystemExit(
                f"sidecar 出现 npm {dep_field}，未逐件登记 SBOM 前"
                f"拒绝出包：{names}")
    engines_obj = package.get("engines")
    if not isinstance(engines_obj, dict) or \
            set(engines_obj) != {"node"}:
        raise SystemExit(
            "sidecar engines 应恰为 node 一项，拒绝出包。")
    engines = str(engines_obj.get("node") or "")
    if engines != manifest["node"]["engines"]:
        # 子串判定（"24.24" in engines）会放行 "<24.24" 这类反向
        # 范围；engines 与 manifest 精确相等才算同一钉版面。
        raise SystemExit(
            f"sidecar engines.node {engines!r} != manifest "
            f"{manifest['node']['engines']!r}，拒绝出包。")
    entry = SIDECAR_DIR / "src" / "server.ts"
    if not entry.is_file() or manifest["sidecar"]["entry"] != "sidecar/src/server.ts":
        raise SystemExit(f"sidecar 入口缺失或清单入口漂移：{entry}，拒绝出包。")

    # 源文件形态白名单（第七批 C）：完整性等集门只核 payload ==
    # 源集，杂散文件（密钥/二进制/日志）进了源目录就会原样随包。
    # sidecar 随包面只有 TS 源码 + package/tsconfig JSON + NOTICE
    # + .nvmrc；其余形态与符号链接一律中止，新增形态须先登记。
    offenders = []
    source_relpaths = []
    for path in SIDECAR_DIR.rglob("*"):
        rel = path.relative_to(SIDECAR_DIR)
        if "node_modules" in rel.parts or path.name.endswith(".test.ts"):
            continue
        source_relpaths.append(rel.as_posix())
        if path.is_symlink():
            offenders.append(f"{rel.as_posix()} (symlink)")
        elif path.is_dir():
            # Empty source directories staged into the probe tree
            # (fourteenth C); the assembled gate flags them only
            # when a runtime is present.
            if not any(path.iterdir()):
                offenders.append(f"{rel.as_posix()} (empty directory)")
        elif not path.is_file():
            # FIFO/socket source entries crashed copytree with a
            # bare Error (fourteenth C), no registered refusal.
            offenders.append(f"{rel.as_posix()} (non-regular file)")
        elif path.stat().st_nlink > 1:
            # Hardlinked source aliases a mutable inode outside
            # the repo (sixteenth C, same class as the staged
            # runtime/target hardlink refusals).
            offenders.append(f"{rel.as_posix()} (hardlink)")
        elif path.stat().st_size > MAX_SIDECAR_FILE_BYTES:
            offenders.append(
                f"{rel.as_posix()} (over size ceiling)")
        elif rel.name != ".nvmrc" and \
                path.suffix not in (".ts", ".json", ".md"):
            offenders.append(rel.as_posix())
        elif path.suffix in (".ts", ".md"):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, ValueError):
                offenders.append(f"{rel.as_posix()} (invalid UTF-8)")
            else:
                if path.suffix == ".ts" and not text.strip():
                    offenders.append(f"{rel.as_posix()} (empty TS file)")
    # Windows path legality + static registration files, same
    # single implementation as the post-assembly gate
    # (fourteenth C): CON.ts / case collisions / NODE_MODULES
    # variants and missing/drifted tsconfig/NOTICE previously
    # staged successfully into the probe tree.
    offenders.extend(sidecar_windows_path_problems(source_relpaths))
    # Exact shape + static import graph (fifteenth C): extra
    # JSON/MD/root TS and bare/escaping/missing imports staged
    # successfully into the probe tree before.
    offenders.extend(sidecar_shape_problems(
        (rel, (SIDECAR_DIR / rel).is_dir()
         and not (SIDECAR_DIR / rel).is_symlink())
        for rel in source_relpaths))
    offenders.extend(sidecar_import_problems(SIDECAR_DIR))
    offenders.extend(sidecar_static_problems(SIDECAR_DIR))
    if offenders:
        raise SystemExit(
            f"sidecar 源含非随包形态文件 {sorted(offenders)}，"
            "拒绝出包（白名单 .ts/.json/.md/.nvmrc）。")
    # .nvmrc 钉版面（第十三批 C，与组装后单一校验同口径）：
    # 探测树不跑组装门，源 .nvmrc 漂移此前暂存成功。
    nvmrc = SIDECAR_DIR / ".nvmrc"
    if not nvmrc.is_file() or nvmrc.read_text(
            encoding="utf-8", errors="replace").strip() != \
            manifest["node"]["version"]:
        raise SystemExit(
            "sidecar/.nvmrc 钉版面与 manifest node.version 不一致，"
            "拒绝出包。")
    # 复用树目录符号链接（第十三批 C）：packaging/compliance 是
    # 链接时 manifest/SBOM 此前写穿到 app 树外且暂存报成功；
    # sidecar/runtime-node 是链接时 rmtree 裸抛 OSError。一律
    # 登记口径拒绝，不写穿、不裸崩。
    if app_dir.is_symlink():
        # Payload root symlink (sixteenth C): the thirteenth
        # batch refused symlinked dual-engine subdirectories,
        # but a symlinked app root itself wrote the whole
        # payload through to outside the intended tree and
        # reported success.
        raise SystemExit(
            f"payload 根 {app_dir} 是符号链接，拒绝出包"
            "（随包面必须是实目录，不指向树外可变目标）。")
    if app_dir.exists() and not app_dir.is_dir():
        raise SystemExit(
            f"payload 根 {app_dir} 不是目录，拒绝出包。")
    for rel in ("sidecar", "runtime-node", "packaging", "compliance",
                "go-engine", "go-engine/bin"):
        if (app_dir / rel).is_symlink():
            raise SystemExit(
                f"payload 目录 {rel} 是符号链接，拒绝出包"
                "（随包面必须是实目录，不指向树外可变目标）。")
        if (app_dir / rel).exists() and not (app_dir / rel).is_dir():
            # Reused-tree shape drift crashed rmtree/mkdir with a
            # bare OSError (fourteenth C), no registered refusal.
            raise SystemExit(
                f"payload 路径 {rel} 已存在但不是目录，拒绝出包。")
    # Target-file symlinks (fourteenth C): the thirteenth batch
    # refused symlinked ancestor directories, but a symlinked
    # manifest/SBOM target file still wrote through to outside
    # the app tree and reported success. A directory squatting
    # on the target path crashed copy2 bare.
    for rel in ("packaging/dual-engine-manifest.json",
                "compliance/DUAL-ENGINE-SBOM.json"):
        target = app_dir / rel
        if target.is_symlink() or \
                (target.is_file() and target.stat().st_nlink > 1) or \
                (target.exists() and not target.is_file()):
            raise SystemExit(
                f"payload 文件 {rel} 是符号链接/硬链接或非普通文件，"
                "拒绝出包（不写穿 app 树外）。")
    # Case-variant squatters (fifteenth C): a Sidecar/ or
    # packaging/DUAL-ENGINE-MANIFEST.json in the reused tree
    # coexists on Linux and collides on NTFS extraction.
    case_variants = payload_case_variant_problems(app_dir)
    if case_variants:
        raise SystemExit(
            "payload 含双引擎随包面大小写变体件，拒绝出包："
            + "; ".join(case_variants))
    # Registration-directory exact set (seventeenth C, same
    # single implementation as the assembled gate): unknown
    # packaging/compliance files in a reused tree rode the
    # payload silently; refuse before copying, never delete
    # an unknown file to make the tree fit.
    registration_dir_problems = \
        payload_registration_dir_problems(app_dir, REPO_ROOT)
    if registration_dir_problems:
        raise SystemExit(
            "payload 双引擎登记目录含未登记件，拒绝出包："
            + "; ".join(registration_dir_problems))
    # 清旧 runtime-node（第七批 C）：复用 payload 树时旧 node.exe/
    # 多余文件此前残留——探测树跳过非 exe 暂存时旧运行时仍冒充
    # Windows 面，正式树多余文件随包。本次暂存从空目录重建。
    stale_runtime = app_dir / "runtime-node"
    if stale_runtime.exists():
        shutil.rmtree(stale_runtime)
    # 清旧 sidecar（第八批 C，与 runtime-node 对称）：复用 payload
    # 树时旧 TS 核心残留此前靠完整性等集门中止（fail-closed 但
    # 暂存不可重入）；本次暂存从空目录重建，等集门仍复核结果。
    stale_sidecar = app_dir / "sidecar"
    if stale_sidecar.exists():
        shutil.rmtree(stale_sidecar)
    # 清旧 go-engine（第十九批 C，与 runtime-node 对称）：复用树
    # 旧二进制/多余件不残留冒充本次暂存。
    stale_go = app_dir / "go-engine"
    if stale_go.exists():
        shutil.rmtree(stale_go)
    sidecar_count = _copy_tree(
        SIDECAR_DIR, app_dir / "sidecar",
        extra_ignore=("*.test.ts", "node_modules"),
    )
    # Payload 完整性门：payload sidecar 集必须恰为源非测试集
    # （*.test.ts / node_modules 除外）。新 TS 核心（如
    # budget-policy.ts）漏入包、或测试文件误入包，都在此中止，
    # 不靠 CI 清单逐个点名（点名必漏新文件）。
    def _sidecar_relset(root: Path) -> set:
        return {
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file()
            and not path.name.endswith(".test.ts")
            and "node_modules" not in path.relative_to(root).parts
        }

    expected_files = _sidecar_relset(SIDECAR_DIR)
    staged_files = _sidecar_relset(app_dir / "sidecar")
    if staged_files != expected_files:
        raise SystemExit(
            "sidecar payload 与源非测试集不一致，拒绝出包："
            f"缺失 {sorted(expected_files - staged_files)}，"
            f"多余 {sorted(staged_files - expected_files)}。")
    leaked_tests = [
        path.relative_to(app_dir / "sidecar").as_posix()
        for path in (app_dir / "sidecar").rglob("*.test.ts")
    ]
    if leaked_tests:
        raise SystemExit(
            f"sidecar 测试文件误入 payload {sorted(leaked_tests)}，拒绝出包。")
    for source, rel in (
        (DUAL_ENGINE_MANIFEST, "packaging/dual-engine-manifest.json"),
        (DUAL_ENGINE_SBOM_REGISTRATION, "compliance/DUAL-ENGINE-SBOM.json"),
    ):
        target = app_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if target.read_bytes() != source.read_bytes():
            raise SystemExit(
                f"随包 {rel} 与源文件字节不一致，拒绝出包。")

    info: Dict[str, Any] = {
        "status": "bundled",
        "sidecar_files": sidecar_count,
        "sidecar_version": manifest["sidecar"]["version"],
        "node_pinned": manifest["node"]["version"],
        "node_runtime": "skipped-windows-only",
        "go_engine": "skipped-windows-only",
        "formal_package_built": False,
    }
    # Go engine binary staging (nineteenth C): file.sha256 sole
    # authority, fail-closed with no Python fallback -- yet no
    # staging surface carried the Windows binary, so installs
    # failed closed on every hash. Source is JARVIS_GO_ENGINE_BIN
    # or go-engine/bin/jarvis-go-engine.exe (CI builds win-amd64
    # from go-engine/go.mod); the PE32+ win-amd64 form gate is
    # the single dual_engine_payload implementation. Windows
    # payload missing/non-PE aborts; probe tree records the skip
    # and never copies a non-PE stand-in.
    from dual_engine_payload import go_engine_pe_problems  # noqa: PLC0415

    go_source = (
        Path(go_engine_bin).expanduser()
        if go_engine_bin is not None
        else Path(os.environ.get("JARVIS_GO_ENGINE_BIN")
                  or REPO_ROOT / "go-engine" / "bin"
                  / "jarvis-go-engine.exe"))
    if go_source.is_symlink() or (
            go_source.is_file()
            and go_source.stat().st_nlink > 1):
        raise SystemExit(
            f"go-engine 暂存二进制 {go_source} 是符号链接/硬链接，"
            "拒绝出包（暂存面必须是构建实文件）。")
    if not go_source.is_file():
        if require_node_runtime:
            raise SystemExit(
                f"go-engine 二进制未暂存：{go_source} 不存在"
                "（CI 按 go-engine/go.mod 编译 win-amd64，或设 "
                "JARVIS_GO_ENGINE_BIN 指向它），拒绝出无 Go 引擎的包"
                "（file.sha256 fail-closed 无回落）。")
    else:
        go_problems = go_engine_pe_problems(go_source)
        if go_problems:
            if require_node_runtime:
                raise SystemExit(
                    "go-engine 暂存二进制形态不合格，拒绝出包："
                    + "; ".join(go_problems))
            info["go_engine"] = "skipped-non-pe-staging"
        else:
            go_target = (app_dir / "go-engine" / "bin"
                         / "jarvis-go-engine.exe")
            go_target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(go_source, go_target)
            if go_target.read_bytes() != go_source.read_bytes():
                raise SystemExit(
                    "随包 go-engine/bin/jarvis-go-engine.exe "
                    "与暂存二进制字节不一致，拒绝出包。")
            info["go_engine"] = "bundled-pe-verified"
    staging = (
        Path(node_runtime_dir).expanduser()
        if node_runtime_dir is not None
        else Path(os.environ.get("JARVIS_NODE_RUNTIME_DIR")
                  or NODE_RUNTIME_STAGING_DIR)
    )
    executable = next(
        (staging / name for name in ("node.exe", "node")
         if (staging / name).is_file()),
        None,
    )
    license_file = staging / "LICENSE"
    # Staged runtime files must be real files (fifteenth C): a
    # symlinked/hardlinked node.exe or LICENSE aliases a mutable
    # target outside the staging directory between hash and copy.
    for staged in (executable, license_file):
        if staged is not None and staged.is_file() and (
                staged.is_symlink()
                or staged.stat().st_nlink > 1):
            raise SystemExit(
                f"钉版 Node 暂存件 {staged} 是符号链接/硬链接，"
                "拒绝出包（暂存面必须是官方发行实文件）。")
    if executable is None or not license_file.is_file():
        # 部分暂存（第八批 C）：暂存目录里已有 node.exe/node/LICENSE
        # 任一件却不齐，是操作错误而非「未暂存」——探测树此前静默
        # skipped-windows-only 掩盖它。完全未暂存（目录不存在/三件
        # 皆无）才允许探测树跳过；部分暂存两模式都中止。
        # Presence is lexists, not is_file (sixteenth C): a
        # broken-symlink/directory/FIFO node.exe or LICENSE, or
        # a staging path that is a plain file, previously read
        # as "not staged" and the probe tree skipped silently.
        present = [name for name in ("node.exe", "node", "LICENSE")
                   if os.path.lexists(staging / name)]
        if staging.exists() and not staging.is_dir():
            present = present or [f"{staging}（暂存路径不是目录）"]
        if present:
            raise SystemExit(
                f"钉版 Node 暂存不完整：{staging} 下只有 {present}，"
                "须 node.exe + LICENSE 齐全（官方 win-x64 发行目录），"
                "拒绝以部分暂存出包/探测。")
        if require_node_runtime:
            raise SystemExit(
                f"钉版 Node {manifest['node']['version']} 运行时未暂存："
                f"{staging} 下须有 node.exe + LICENSE（官方 win-x64 发行目录，"
                "或设 JARVIS_NODE_RUNTIME_DIR 指向它），拒绝出无 Node 的包。")
        return info
    if require_node_runtime and executable.name != "node.exe":
        # Windows payload 的唯一认版门是官方 SHA256（下）：非 exe 的
        # `node` 只能靠 --version 字符串自证，任何脚本都能冒充钉版，
        # 不许入正式包。Linux 探测树（require=False）仍可复制源码+
        # 本机 node 作探测，如实登记，不冒充 Windows 运行时。
        raise SystemExit(
            f"暂存运行时是 {executable.name} 而非官方 win-x64 node.exe："
            "正式包只认 manifest official_sha256 哈希门，"
            "拒绝以 --version 字符串冒充钉版出包。")
    if executable.name != "node.exe":
        # 探测树（require=False）同样不复制非 exe 暂存：脚本靠
        # --version 字符串自证钉版即可进 runtime-node/，探测树
        # 会冒充 Windows 运行时面。只认哈希验证过的 node.exe；
        # 非 exe 如实登记跳过，sidecar 源码已复制。
        info["node_runtime"] = "skipped-non-exe-staging"
        return info
    # 官方 SHA256 先行（fail-closed）：暂存 node.exe 必须与清单
    # node.official_sha256 登记的官方 win-x64/node.exe 哈希一致，
    # 跨平台暂存（Linux 上备 win exe）同样可验，不再有"未校验"档。
    if executable.name == "node.exe":
        expected = (manifest["node"].get("official_sha256") or {}).get(
            "win-x64/node.exe")
        digest = hashlib.sha256()
        with executable.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
        if not expected or digest.hexdigest() != expected:
            raise SystemExit(
                f"暂存 node.exe SHA256 {digest.hexdigest()} != 官方登记 "
                f"{expected}（{manifest['node'].get('shasums_url')}），"
                "拒绝出包：运行时来源不可信或版本不对。")
        info["node_runtime_sha256"] = "official-verified"
    # 能在本机跑就必须恰为钉版；跨平台暂存（如 Linux 上备 win exe）
    # 已由上面的官方哈希校验认版，执行校验如实记录为未跑。
    runnable = (executable.suffix == ".exe") == (sys.platform == "win32")
    if runnable:
        proc = subprocess.run(
            [str(executable), "--version"],
            capture_output=True, text=True, timeout=30)
        found = (proc.stdout or "").strip()
        if found != f"v{manifest['node']['version']}":
            raise SystemExit(
                f"暂存 Node 版本 {found!r} != 钉版 "
                f"v{manifest['node']['version']}，拒绝出包。")
        info["node_runtime"] = "bundled-version-verified"
    else:
        info["node_runtime"] = "bundled-sha256-verified"
    # LICENSE 内容门：随包 runtime-node/LICENSE 声称为官方全文，
    # 任意文件不得冒充。形态（许可头 + contributors 版权行）与
    # 全文哈希双门（第十一批 C：形态只看头 4KB，截断/改尾的假
    # 全文此前随包）；哈希与组装后单一校验共用同一实现，
    # CRLF 归一化等价（win zip 字节形态未验）。
    license_bytes = license_file.read_bytes()
    license_head = license_bytes[:4096].decode(
        "utf-8", errors="replace")
    if ("Node.js is licensed for use as follows:" not in license_head
            or "Copyright Node.js contributors" not in license_head):
        raise SystemExit(
            f"暂存 LICENSE {license_file} 不是官方 Node.js LICENSE "
            "形态（缺许可头/contributors 版权行），拒绝出包。")
    packaging_dir = str(Path(__file__).resolve().parent)
    if packaging_dir not in sys.path:
        sys.path.insert(0, packaging_dir)
    from dual_engine_payload import license_sha256_normalized  # noqa: PLC0415

    license_actual = license_sha256_normalized(license_bytes)
    if license_actual != manifest["node"].get("license_sha256"):
        raise SystemExit(
            f"暂存 LICENSE SHA256（CRLF 归一化）{license_actual} != "
            f"官方登记 {manifest['node'].get('license_sha256')}，"
            "拒绝出包：许可证全文来源不可信或被截断/改文。")
    runtime_dir = app_dir / "runtime-node"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(executable, runtime_dir / executable.name)
    shutil.copy2(license_file, runtime_dir / "LICENSE")
    # 复制后复核（第八批 C）：payload 本体哈希须仍为官方登记值，
    # 复制损坏/顶替不在此放行（windows CI payload 核查同门）。
    copied_hash = hashlib.sha256()
    with (runtime_dir / executable.name).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            copied_hash.update(chunk)
    copied_digest = copied_hash.hexdigest()
    if copied_digest != expected:
        raise SystemExit(
            f"payload node.exe SHA256 {copied_digest} != 官方登记 "
            f"{expected}，拒绝出包。")
    info["node_runtime_files"] = 2
    # 组装后单一校验复核（第十批 C）：copy_sidecar 此前只核集名
    # 与 node.exe 哈希，sidecar 复制字节损坏、SBOM 登记与 manifest
    # 漂移要等 smoke/verify 才爆（手动 stage 后直编安装器则无门）。
    # 运行时已入包时以 dual_engine_payload 同一门复核整面；
    # 探测树跳过运行时（上方已 return）不适用本门。
    packaging_dir = str(Path(__file__).resolve().parent)
    if packaging_dir not in sys.path:
        sys.path.insert(0, packaging_dir)
    from dual_engine_payload import check_dual_engine_payload  # noqa: PLC0415

    problems = check_dual_engine_payload(
        app_dir, source_root=REPO_ROOT,
        source_manifest=DUAL_ENGINE_MANIFEST,
        source_sbom=DUAL_ENGINE_SBOM_REGISTRATION,
        source_sidecar=SIDECAR_DIR)
    if problems:
        raise SystemExit(
            "双引擎随包面组装后复核未通过，拒绝出包："
            + "; ".join(problems))
    return info


def _reset_out(out_dir: Path) -> None:
    resolved = out_dir.resolve()
    if resolved == REPO_ROOT or resolved in REPO_ROOT.parents:
        raise SystemExit(f"拒绝清空 {resolved}：它与仓库根重叠")
    out_dir.mkdir(parents=True, exist_ok=True)
    for entry in out_dir.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def _compliance_script(name: str) -> Path:
    """定位合规脚本：``release-lock/release-gate/`` 为正典位置。

    ``sbom_audit.py`` 以 ``parents[2]`` 推仓库根，只有位于
    ``release-lock/release-gate/``（或历史发布目录 ``dist/release-gate/``）
    时推导才正确；复制到 ``packaging/`` 会把仓库根推错一层。因此这里
    直接定位正典路径，不依赖构建现场复制。``packaging/`` 仅作同名脚本
    的兜底（当前无此文件）。三处都不在时直接失败——发布构建不允许在
    缺少门禁的情况下继续。定位只依赖 REPO_ROOT，与当前工作目录无关，
    仓库根、CI 工作目录、门禁入口均可稳定执行。
    """
    candidates = (
        REPO_ROOT / "release-lock" / "release-gate" / name,
        REPO_ROOT / "dist" / "release-gate" / name,
        REPO_ROOT / "packaging" / name,
    )
    script = next((path for path in candidates if path.is_file()), None)
    if script is None:
        raise SystemExit(
            f"找不到合规脚本 {name}（release-lock/release-gate/、"
            "dist/release-gate/ 或 packaging/）；payload 组装中止。"
        )
    return script


def _run_compliance_gate(app_dir: Path) -> None:
    """组装完 payload 后核对“清单 ↔ 实装 ↔ 许可证文本”，不一致即中止。"""
    script = _compliance_script("sbom_audit.py")
    print(f"[gate] 合规核对 -> {script.name} --check")
    proc = subprocess.run(
        [sys.executable, str(script), "--check", "--app", str(app_dir)],
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise SystemExit("合规门禁未通过：清单/实装/许可证文本不一致，payload 组装中止。")


def _assert_brand_guard(app_dir: Path) -> None:
    """品牌字面硬门禁：旧主名/错字/死域名/旧版本号出现即中止打包。"""
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import brand_guard  # noqa: PLC0415  同目录脚本模块

    violations = brand_guard.scan(payload=app_dir, repo_root=REPO_ROOT)
    if violations:
        raise SystemExit(
            "品牌字面门禁未通过（payload 组装中止）：\n  " + "\n  ".join(violations)
        )
    print("      品牌门禁 -> 主名 / 版本 / 旧名 / 错字 / 死域名 全部通过")


def _seed_missing_dist_licenses(app_dir: Path) -> int:
    """把上游 LICENSE 原文补进缺文本的 ``*.dist-info/licenses/``。

    fastmcp-slim 与 opentelemetry-util-http 的 wheel 不带许可证文件，而
    ``third_party_notices`` / ``sbom_audit --check`` 都只认 dist-info 内的真实
    文本。这里按 ``DIST_INFO_LICENSE_SOURCES`` 显式补入（文本取自
    ``packaging/licenses/``，与随包 ``licenses/`` 目录同一份），不放宽任何校验。
    """
    site_packages = app_dir / "runtime" / "Lib" / "site-packages"
    seeded = 0
    for dist_info in sorted(site_packages.glob("*.dist-info")):
        metadata = dist_info / "METADATA"
        if not metadata.is_file():
            continue
        name = ""
        for line in metadata.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Name: "):
                name = line[len("Name: "):].strip()
                break
        source = DIST_INFO_LICENSE_SOURCES.get(name.lower())
        if not source:
            continue
        file_name, _url = source
        target = dist_info / "licenses" / file_name
        if target.is_file():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LICENSES_DIR / file_name, target)
        seeded += 1
    return seeded


def _copy_notices(app_dir: Path) -> int:
    """随包分发第三方许可证声明与运行时/前端许可证文本。

    声明文件由 :mod:`third_party_notices` 按 payload 里实际安装的
    ``*.dist-info`` 现场生成（不再手工维护版本表，避免与实装漂移）；
    OpenSSL / libffi / SQLite / Tcl-Tk / MSVC 与 React 的许可证全文放在
    ``licenses/``。Python 包自带的 ``*.dist-info/licenses/`` 已随运行时复制。
    """
    if not LICENSES_DIR.is_dir():
        raise SystemExit(f"缺少许可证文本目录：{LICENSES_DIR}")
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import third_party_notices  # noqa: PLC0415  同目录脚本模块

    # 先落许可证文本：生成器会校验 licenses/ 下的必需全文，顺序反过来会误报缺失。
    copied = _copy_licenses(app_dir)
    third_party_notices.write(app_dir)
    print(f"      THIRD-PARTY-NOTICES.txt 已按 {app_dir.name}/runtime 实装生成")
    return 1 + copied


def _iter_properties(node: Any) -> Iterable[Dict[str, Any]]:
    """递归遍历 CycloneDX 的属性节点（``{"name": ..., "value": ...}``）。"""
    if isinstance(node, dict):
        if isinstance(node.get("name"), str) and "value" in node:
            yield node
        for value in node.values():
            yield from _iter_properties(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_properties(item)


def _write_installed_sbom(app_dir: Path) -> int:
    """把本次构建的 CycloneDX SBOM 落到程序根（``{app}\\sbom-cyclonedx.json``）。

    装到本机后用户不联网也能核对“装了什么、各是什么许可证”。SBOM 由
    ``sbom_audit.py`` 针对**本次 payload**现算（不复制 ``dist/release-gate`` 的
    历史基线），写到临时目录后只搬运 ``sbom-cyclonedx.json`` 一个文件。

    构建机绝对路径不能进安装目录：``jarvis:audit-source-tree`` 改写为 ``.``，
    并在落盘前按 ``DEV_PATH_MARKERS`` 复核一次（命中即中止）。
    """
    script = _compliance_script("sbom_audit.py")
    with tempfile.TemporaryDirectory(prefix="jarvis-sbom-") as tmp:
        out_dir = Path(tmp) / "sbom"
        report = Path(tmp) / "report.md"
        proc = subprocess.run(
            [
                sys.executable, str(script),
                "--app", str(app_dir),
                "--out", str(out_dir),
                "--report", str(report),
            ],
            text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            raise SystemExit("SBOM 生成失败，payload 组装中止（详见上方输出）。")
        source = out_dir / "sbom-cyclonedx.json"
        if not source.is_file():
            raise SystemExit(f"SBOM 生成未产出 sbom-cyclonedx.json：{out_dir}")
        payload = json.loads(source.read_text(encoding="utf-8"))
        for prop in _iter_properties(payload):
            if prop.get("name") == "jarvis:audit-source-tree":
                prop["value"] = "."
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        markers = [marker for marker in DEV_PATH_MARKERS if marker in text]
        drive_paths = sorted(set(re.findall(r'[A-Za-z]:\\[^"]*', text)))
        if markers or drive_paths:
            leaked = "、".join(markers + drive_paths[:3])
            raise SystemExit(f"SBOM 里出现构建机路径，拒绝随安装包分发：{leaked}")
        target = app_dir / "sbom-cyclonedx.json"
        target.write_text(text, encoding="utf-8")
    size = target.stat().st_size
    print(f"      sbom-cyclonedx.json -> {size} 字节（{len(payload.get('components') or [])} 个组件）")
    return size


def _copy_product_license(app_dir: Path) -> int:
    """把产品自身的许可证统一落成 ``{app}\\LICENSE``（「关于与隐私」页按此文件名读取）。

    仓库根没有许可证文件时**不伪造**：打印缺项，由安装后自检把关。
    """
    for name in PRODUCT_LICENSE_NAMES:
        source = REPO_ROOT / name
        if source.is_file() and source.stat().st_size > 0:
            shutil.copy2(source, app_dir / "LICENSE")
            print(f"      产品许可证 -> LICENSE（源 {name}，{source.stat().st_size} 字节）")
            return 1
    print(
        "      !! 产品许可证缺失：仓库根没有 LICENSE/LICENSE.txt/COPYING —— 安装目录将缺 "
        "LICENSE；补齐后自动随包（本步骤不伪造许可条款）",
        file=sys.stderr,
    )
    return 0


#: 任何情况下都不允许进包的凭据/身份文件（相对程序根目录）。
FORBIDDEN_PAYLOAD_FILES: Tuple[str, ...] = (
    "config/auth_secrets.json",
    "config/human_identities.json",
    "config/app.env",
    "configs/mcp/servers.json",
    ".env",
)


def _assert_payload_hygiene(app_dir: Path) -> None:
    """出包前硬拦截：凭据、身份登记表、本地 MCP 配置不得随包。"""
    offenders = [rel for rel in FORBIDDEN_PAYLOAD_FILES if (app_dir / rel).exists()]
    for pattern in ("config/*.pem", "config/*.key"):
        offenders.extend(
            path.relative_to(app_dir).as_posix() for path in app_dir.glob(pattern)
        )
    if offenders:
        raise SystemExit("payload 内含禁止分发的凭据/身份文件：" + "、".join(offenders))


def _write_start_bat(app_dir: Path) -> None:
    bat = """@echo off
rem Jarvis - command-line troubleshooting entry (--console).
rem Normal users start from the desktop / Start-menu shortcut, which runs
rem runtime\\pythonw.exe directly and shows NO console window. This .bat is
rem only for --console troubleshooting on machines without a desktop session.
rem The console code page is switched to UTF-8 so the Chinese messages below
rem are readable on any system locale. This file never parses data-dir.txt
rem (UTF-8 with BOM); only the launcher reads it. Keep the first lines ASCII.
setlocal DisableDelayedExpansion
chcp 65001 >nul
rem Keep the install tree read-only: never write __pycache__ next to the app.
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
rem Capture %~dp0 ONCE while delayed expansion is off: the value is stored
rem verbatim even if it contains a literal exclamation mark.
set "LH_DIR=%~dp0"
setlocal EnableDelayedExpansion
rem Every later echo of the install path must use !LH_DIR! (delayed expansion).
rem Percent-expanding an unquoted %~dp0 that contains an ampersand or a caret
rem makes cmd treat the rest of the line as a new command; because a whole IF
rem block is parsed before it runs, even the "runtime missing" branch would
rem break the launcher on a path holding those characters (for example a
rem temporary folder named a+b&c(1)#2 plus a caret).
rem Keep the failure log bounded: retain only the previous failure as .1.
if exist "!LH_DIR!bootstrap.log" move /y "!LH_DIR!bootstrap.log" "!LH_DIR!bootstrap.log.1" >nul 2>nul
rem An explicit JARVIS_DATA_DIR still wins.
if not exist "runtime\\python.exe" (
    echo [FAIL] 安装文件不完整：缺少 runtime\\python.exe，程序无法启动。
    echo        修复：重新运行安装包，选择「修复安装」；或重新安装到同一位置（账号与数据会保留）。
    echo        安装位置：!LH_DIR!
    echo        日志：!LH_DIR!bootstrap.log
    echo.
    echo [FAIL] 安装文件不完整：缺少 runtime\\python.exe，请重新安装或修复安装。>> "!LH_DIR!bootstrap.log"
    echo 安装位置：!LH_DIR!>> "!LH_DIR!bootstrap.log"
    echo.
    echo 按任意键关闭此窗口。
    pause >nul
    exit /b 1
)
echo 这是命令行排障入口；正常使用请双击桌面快捷方式（不会出现本窗口）。
"runtime\\python.exe" "scripts\\launch_installed.py" %*
set "LH_CODE=%ERRORLEVEL%"
echo.
if not "%LH_CODE%"=="0" goto :lh_failed
rem 退出码 0 有两种：用户自己停掉服务，或双击时已经有实例在跑（重复启动）。
rem 这两种情况都不该再 pause —— 否则第二个窗口会一直挂着等按键。
exit /b 0
:lh_failed
echo [FAIL] 贾维斯未能正常启动（退出码 %LH_CODE%）。
echo        原因与堆栈见日志：!LH_DIR!bootstrap.log
echo.
echo 按任意键关闭此窗口。
pause >nul
exit /b %LH_CODE%
endlocal
"""
    (app_dir / "Jarvis.bat").write_text(bat, encoding="utf-8")


def _write_start_here(app_dir: Path, version: str) -> None:
    text = f"""Jarvis · 贾维斯 {version} —— 先看这里

1. 双击桌面 / 开始菜单里的快捷方式（托盘壳）。
   关闭窗口只会隐藏到托盘，服务继续运行；托盘菜单里可打开控制台 / 停止服务 / 退出。
   只有排障时才用本目录下的 Jarvis.bat（会打开命令行并带上 --console）。

2. 无账号、无注册、无登录墙：双击后直接打开控制台，预置 Jarvis 本体。
   唯一需要你决定的是连接模型（可跳过）：
   a) 跳过：先进入控制台，之后在「连接模型」里随时补，不需要重装；
   b) 本机 Ollama：先到 https://ollama.com 下载安装，再执行
      ollama pull qwen2.5:7b（约 2GB），并保持 Ollama 在运行；
   c) 云端 API Key（OpenAI 兼容，如 DeepSeek）：在「连接模型」填
      base_url、模型名和 API Key。DeepSeek 填
      base_url=https://api.deepseek.com/v1、模型名=deepseek-chat；
      Key 在 https://platform.deepseek.com 的「API Keys」页创建。
   数据目录默认 D:\\JarvisData（安装时已确认/改选，实际位置见
   程序目录 data-dir.txt），不需要再建账号或记密码。

3. 连接或跳过模型后，在控制台新建你的第一个 Bot（一句话职责 +
   选吉祥物），打开它的聊天即可开始。JARVIS 2.0 工作台同源挂在
   /ui2（随包 ui2-workbench/）；桌面快捷方式默认入口以发布说明为准。
   若端口被占用，窗口会说明占用情况，按提示处理后重试。

程序目录：默认 D:\\Jarvis。D 盘不可用时会回退：普通双击安装退到
          %LOCALAPPDATA%\\Programs\\Jarvis（当前用户目录，不需要管理员权限）；
          只有你主动「以管理员身份运行」安装包时，才退到 C:\\Program Files\\Jarvis。
          实际位置见安装向导「准备安装」页；回退安装还会在程序目录生成
          「安装位置说明.txt」。
数据目录：默认 D:\\JarvisData。安装向导会单独展示并让你确认/改选这个位置；
          D 盘不可用、或升级时读不到/写不进原来的数据目录时，安装器**不会**
          悄悄沿用原目录，而是说明原因并让你确认/改选。
          没有检测到可用非系统盘时，数据目录和备份目录都自动落到
          %LOCALAPPDATA%\\Jarvis，安装继续、不会中断，向导会提示
          「没有检测到非系统盘，数据与备份都在 C 盘，建议预留空间」。
          实际位置见程序目录下的 data-dir.txt；卸载默认保留，连续两次确认才会删除。
          升级备份目录：默认 <数据目录所在盘>:\\JarvisBackups（数据在 D 盘时
          即 D:\\JarvisBackups；安装器显式下发，不落 C 盘、也不会退回数据目录）。
          它只放升级前的自动备份，不是你的数据备份。没有可用非系统盘时随数据目录
          一起落到 %LOCALAPPDATA%\\Jarvis；/BACKUPS= 显式指定优先于默认推导。
          注意：备份与数据在同一块盘。磁盘损坏、分区丢失或勒索加密时备份会一起丢，
          无法用来恢复——这不是异地备份；要防灾请自己再复制到移动硬盘或另一台电脑。
          手动备份：退出后复制整个数据目录，必须同时带上 data\\model_config.key 与
          data\\model_registry.sqlite3，缺一个已存 Key 就解不开。
          已装在 C 盘的老用户覆盖安装时默认沿用原数据目录（保留数据），
          但可以在向导的「数据目录」页显式改到 D:\\JarvisData（旧数据不会自动搬过去）。
本安装包不含任何模型权重，也不含任何密钥。
加密边界：只有 API Key 用 AES-256-GCM 加密后保存在数据目录；
          对话、知识库、审计是本地明文 SQLite，依赖 Windows 账号权限保护。
联网说明：默认不主动联网。只有你自己配置云端模型后，对话内容与检索到的知识片段
          才会发到你填的 base_url；本机 Ollama 只连 127.0.0.1，完全不出网；
          不收集使用统计、不做遥测上报。
程序使用项目自签名证书（签名者 CN=LIUHAO GLOBAL）：安装不自动导入信任；
主动运行开始菜单「测试证书工具（安装信任）」、核对指纹并确认后才导入
当前用户存储。按微软口径自签名在 SmartScreen 上
等同未签名，仍可能提示“未知发布者”，点「更多信息 → 仍要运行」即可继续。
数据与隐私：在控制台设置里查看「关于与隐私」，可看到版本、数据目录、许可证、
          第三方组件声明与联网说明。
第三方软件许可证：优先在控制台「关于与隐私」查看；
程序目录里另有三份离线材料，断网也能打开：
  licenses\\                 第三方许可证全文（19 项）
  THIRD-PARTY-NOTICES.txt    逐项索引（含 LGPL 组件与源码要约位置）
  sbom-cyclonedx.json        软件物料清单（本安装包实际随包组件）
LICENSE 是本产品自身的许可证（若本版本未附带，说明产品许可条款尚未定稿，可向发布方索取）。
卸载默认保留以上许可证文件：它们是你的合规记录，不会随卸载删除。
若程序目录既没有 THIRD-PARTY-NOTICES.txt 也没有 licenses，说明是旧版本（0.1.0），
不影响使用，许可证清单可在发布页索取。
"""
    (app_dir / "START-HERE.txt").write_text(text, encoding="utf-8")


def _copy_config(config_src: Path, config_dst: Path) -> int:
    """复制配置模板，并剔除一切凭据/私钥与开发机路径。"""
    if not config_src.is_dir():
        raise SystemExit(f"缺少配置目录：{config_src}")
    config_dst.mkdir(parents=True, exist_ok=True)
    count = 0
    for entry in config_src.iterdir():
        name = entry.name
        if any(
            name == p
            or (p.startswith("*.") and name.endswith(p[1:]))
            for p in CONFIG_EXCLUDES
        ):
            continue
        if entry.is_dir():
            count += _copy_tree(entry, config_dst / name)
        else:
            destination = config_dst / name
            shutil.copy2(entry, destination)
            count += 1
            if destination.suffix.lower() == ".json":
                removed = _scrub_json_dev_metadata(destination)
                if removed:
                    print(f"      {name}: 移除 {removed} 个含开发机路径的内部字段")
    return count


def _scrub_json_dev_metadata(path: Path) -> int:
    """删除随包 JSON 里含开发机路径的 ``_`` 内部字段。

    ``config/model_pricing.json`` 里有 ``_how_to_verify`` 之类的开发说明，
    带的是构建机的仓库绝对路径。它不参与运行，但会跟着安装包分发出去，
    属于"夹带开发目录"缺陷，打包时必须清掉。
    """
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    removed = 0

    def walk(node: Any) -> None:
        nonlocal removed
        if isinstance(node, dict):
            for key in list(node):
                value = node[key]
                if (
                    isinstance(key, str)
                    and key.startswith("_")
                    and isinstance(value, str)
                    and any(marker in value for marker in DEV_PATH_MARKERS)
                ):
                    del node[key]
                    removed += 1
                    continue
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    if removed:
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return removed


def _audit_dev_paths(app_dir: Path) -> List[str]:
    """扫描随包文本文件里的开发机路径，返回 ``相对路径:行号:标记``。

    硬拦截只针对**仓库绝对路径**（``D:\\Jarvis-AI-OS``）出现在自有文件里；
    ``src/**`` 归业务侧所有，只记录不拦截。``.venv\\Scripts`` 是安装版
    布局探测/用法示例（安装目录会先命中 ``runtime\\pythonw.exe``），
    同样记录到清单里供人工核对。
    """
    suffixes = (".py", ".yaml", ".yml", ".json", ".txt", ".bat", ".md", ".cfg", ".ini", ".toml")
    hits: List[str] = []
    for path in app_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                continue
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            markers = [marker for marker in DEV_PATH_MARKERS if marker in line]
            if markers:
                hits.append(f"{path.relative_to(app_dir).as_posix()}:{number}:{markers[0]}")
                break
    return hits


def _copy_scripts(app_dir: Path) -> int:
    count = 0
    for rel in PAYLOAD_SCRIPTS:
        source = REPO_ROOT / rel
        if not source.is_file():
            raise SystemExit(f"缺少脚本：{source}")
        destination = app_dir / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        count += 1
    return count


def _copy_runtime(app_dir: Path) -> int:
    """复制构建机的 CPython 安装作为离线运行时（不含第三方包）。"""
    base = Path(sys.base_prefix)
    python_exe = base / "python.exe"
    if not python_exe.is_file():
        raise SystemExit(f"构建机 CPython 不完整，找不到 {python_exe}")

    runtime = app_dir / "runtime"
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True)

    for name in ("python.exe", "pythonw.exe", "python3.dll",
                 f"python{sys.version_info.major}{sys.version_info.minor}.dll",
                 "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        source = base / name
        if name == "LICENSE.txt" and not source.is_file():
            # 必备校验：LICENSE.txt 含 CPython PSF-2.0 与 bzip2 全文，
            # 缺失即包内缺许可证文本，必须中止而非静默少带。
            raise SystemExit(
                f"构建机 CPython 缺少 LICENSE.txt：{source}——"
                "该文件含 CPython/bzip2 许可证全文，缺失拒绝组装 payload。"
            )
        if source.is_file():
            shutil.copy2(source, runtime / name)

    shutil.copytree(
        base / "DLLs", runtime / "DLLs",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copytree(
        base / "Lib", runtime / "Lib",
        ignore=shutil.ignore_patterns(*STDLIB_SKIP_DIRS, "__pycache__"),
    )

    # 桌面状态窗口（tkinter）需要 Tcl/Tk 的数据目录；CPython 安装把它放在
    # 前缀下的 ``tcl/``，运行时前缀就是 ``runtime/``，所以原样搬过去。
    tcl_source = base / "tcl"
    if not tcl_source.is_dir():
        raise SystemExit(
            f"构建机 CPython 缺少 tcl 数据目录：{tcl_source}\n"
            "桌面壳依赖 tkinter，安装版无法在没有该目录时显示状态窗口。"
        )
    shutil.copytree(
        tcl_source, runtime / "tcl",
        ignore=shutil.ignore_patterns("__pycache__"),
    )

    (runtime / "README.txt").write_text(
        f"""离线 Python 运行时
===================
Python 版本：{sys.version.split()[0]}（Windows x64，随安装包分发）
第三方依赖：按网关真实 import 图从构建虚拟环境复制，完整清单与版本见
            安装目录上一级（程序根目录）的 THIRD-PARTY-NOTICES.txt。
还包含：桌面壳所需的 tkinter / Tcl-Tk 数据、pywin32（系统托盘）。
许可证：CPython 为 PSF License（见本目录 LICENSE.txt）；
        OpenSSL / libffi / SQLite / Tcl-Tk / MSVC 等运行时组件的许可证文本
        见程序根目录 licenses\\ 目录（THIRD-PARTY-NOTICES.txt 有逐项索引）。
        LICENSE.txt 中提到的 docs/license.tcltk 在本安装包中对应
        licenses\\Tcl-Tk-license.terms 与 tcl\\tk8.6\\license.terms。
本目录随安装包分发，收件人无需另行安装 Python。
""",
        encoding="utf-8",
    )
    return sum(1 for entry in runtime.rglob("*") if entry.is_file())


def _copy_distributions(app_dir: Path, dists: Dict[str, str]) -> Tuple[int, List[str], int]:
    """把命中的发行包文件复制进 runtime/Lib/site-packages（剔除上游测试文件）。"""
    import importlib.metadata as md

    target = app_dir / "runtime" / "Lib" / "site-packages"
    target.mkdir(parents=True, exist_ok=True)
    copied = 0
    skipped = 0
    missing: List[str] = []
    for name in sorted(dists):
        try:
            distribution = md.distribution(name)
        except Exception:
            missing.append(name)
            continue
        files = distribution.files
        if files is None:
            # 极少数包没有 RECORD：退回 top_level.txt 指向的顶层包 + dist-info 目录。
            base = Path(distribution.locate_file(""))
            candidates = [base / item for item in
                          (distribution.read_text("top_level.txt") or "").split()]
            dist_info = Path(getattr(distribution, "_path", ""))
            if dist_info.is_dir():
                candidates.append(dist_info)
            for candidate in candidates:
                if candidate.is_dir():
                    shutil.copytree(candidate, target / candidate.name,
                                    dirs_exist_ok=True, ignore=_DIST_IGNORE)
                elif candidate.is_file():
                    destination = target / candidate.name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(candidate, destination)
                    copied += 1
            continue
        for item in files:
            parts = Path(str(item)).parts
            if ".." in parts:
                continue
            source = Path(distribution.locate_file(item))
            if not source.is_file():
                continue
            try:
                relative = source.resolve().relative_to(
                    Path(distribution.locate_file("")).resolve()
                )
            except ValueError:
                continue
            if _is_test_artifact(relative):
                skipped += 1
                continue
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            copied += 1
    return copied, missing, skipped


def _validate_runtime(app_dir: Path) -> None:
    python = app_dir / "runtime" / "python.exe"
    pythonw = app_dir / "runtime" / "pythonw.exe"
    if not pythonw.is_file():
        raise SystemExit(
            f"离线运行时缺少 pythonw.exe：{pythonw}\n"
            "开机自启（HKCU Run）必须用无控制台的 pythonw。"
        )
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OPIK_TRACK_DISABLE"] = "true"
    env["OPIK_ANALYTICS_ENABLE"] = "false"
    env["OPIK_SENTRY_ENABLE"] = "false"
    # 自检覆盖三类真实入口：网关、桌面壳（tkinter）、托盘（pywin32）；
    # provider SDK 也逐个导入，避免"清单登记了、payload 里却没有"。
    # `tkinter.Tcl()` 会真正加载 Tcl 的 init 脚本，能验证 tcl 数据目录是否可用。
    code = (
        "import sys, tkinter, win32api, win32gui, win32con, pywintypes, "
        "uvicorn, uvicorn.main, uvicorn.protocols.http.auto, "
        "dotenv, aiosqlite, src.gateway.main, src.desktop.app, "
        "openai, httpx2, httpcore2, truststore, jiter, httpx, httpcore, "
        "anthropic, google.genai, docx, pypdf, sqlalchemy; "
        "tkinter.Tcl().eval('info patchlevel'); "
        "print(sys.version.split()[0])"
    )
    proc = subprocess.run(
        [str(python), "-c", code],
        cwd=str(app_dir), capture_output=True, text=True, env=env,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "离线运行时自检失败 —— 网关 / 桌面壳 / 托盘无法在该运行时中导入：\n"
            f"{proc.stdout}\n{proc.stderr}"
        )
    print(f"      运行时自检通过（Python {proc.stdout.strip()}，含 tkinter 与 pywin32）")


def _write_ico(source: Path, out: Path) -> bool:
    """把成品多帧 ICO 原样写入安装树。

    品牌线交付的 ``jarvis-app.ico`` 自带 16/20/24/32/48/64/256 七档，
    Windows 会按 DPI 自选最合适的一帧；不再拿单张 192 PNG 缩放封单帧，
    否则高 DPI 下任务栏/开始菜单图标会发糊。
    """
    # 图标源缺失/损坏即拒绝出包（icon-check 20261226）：此前静默
    # return False，两条出包路只少打一行日志，装完快捷方式/开始
    # 菜单/卸载图标全断链还无人知。
    if not source.is_file():
        raise SystemExit(f"应用图标缺失：{source} 不存在，拒绝出包。")
    data = source.read_bytes()
    # icon-check-c: judgement is icon_value's sole
    # authority; the weaker local container copy that
    # accepted garbage/truncated frame payloads is gone.
    if not ico_bytes_valid(data):
        raise SystemExit(f"应用图标损坏：{source} 不是合法 ICO，拒绝出包。")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return True


def collect_build_info(version: str) -> Dict[str, Any]:
    """本次构建的来源记录：版本 + commit + 构建时间（UTC）。

    commit 顺序：``JARVIS_BUILD_COMMIT``（发布线显式钉死）→ ``GITHUB_SHA``
    （CI checkout 的提交）→ 本地 ``git rev-parse HEAD``。三者都拿不到就
    如实记 ``None``/``unknown``，绝不编造。构建时间认 ``SOURCE_DATE_EPOCH``
    （可复现构建），否则取当前 UTC。
    """
    from datetime import datetime, timezone

    commit: str | None = None
    commit_source = "unknown"
    for env_name in ("JARVIS_BUILD_COMMIT", "GITHUB_SHA"):
        raw = (os.environ.get(env_name) or "").strip()
        if re.fullmatch(r"[0-9a-fA-F]{7,64}", raw):
            commit, commit_source = raw.lower(), env_name
            break
    if commit is None and (REPO_ROOT / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=10,
            )
            raw = proc.stdout.strip()
            if proc.returncode == 0 and re.fullmatch(r"[0-9a-fA-F]{7,64}", raw):
                commit, commit_source = raw.lower(), "git"
        except (OSError, subprocess.SubprocessError):
            pass
    epoch = (os.environ.get("SOURCE_DATE_EPOCH") or "").strip()
    if epoch.isdigit():
        built_at = datetime.fromtimestamp(int(epoch), timezone.utc)
    else:
        built_at = datetime.now(timezone.utc)
    return {
        "version": version,
        "commit": commit,
        "commit_source": commit_source,
        "build_time_utc": built_at.isoformat(timespec="seconds"),
        "build_time": built_at.isoformat(timespec="seconds"),
    }


def write_build_info(app_dir: Path, version: str) -> Dict[str, Any]:
    """把构建来源写进安装树根 ``build-info.json`` 并返回同一 dict。"""
    info = collect_build_info(version)
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / BUILD_INFO_NAME).write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return info


def build(out_dir: Path, version: str, prune: bool = True) -> int:
    app_dir = out_dir / "app"
    # 构建一致性闸（防旧产物混入）：HEAD/工作区干净度/ui2 资产/单文件
    # md5 任一不过即停，绝不带病出包。开发构建确需脏树时显式
    # JARVIS_BUILD_ALLOW_DIRTY=1，dirty 会如实写进 build-info.json。
    build_info_mod = _load_packaging_build_info()
    allow_dirty = os.environ.get("JARVIS_BUILD_ALLOW_DIRTY", "").strip() == "1"
    expect_branch = os.environ.get(
        "JARVIS_BUILD_EXPECT_BRANCH", "integration/jarvis-2.0"
    )
    try:
        preflight = build_info_mod.preflight(
            REPO_ROOT,
            expect_branch=expect_branch,
            expect_head=os.environ.get("JARVIS_BUILD_EXPECT_HEAD", ""),
            allow_dirty=allow_dirty,
        )
    except build_info_mod.BuildInfoError as exc:
        raise SystemExit(str(exc)) from exc
    if preflight["version"] != version:
        raise SystemExit(
            f"构建版本不一致：stage 参数 version={version}，"
            f"src/version.py={preflight['version']}，停止构建"
        )
    print(
        f"构建一致性闸通过：version={preflight['version']} "
        f"commit={preflight['commit'][:12]} branch={preflight['branch']} "
        f"dirty={preflight['dirty']} 单文件md5={preflight['single_file_md5']}"
    )
    _reset_out(out_dir)

    print("=" * 66)
    print("组装安装包 payload")
    print("=" * 66)

    dists, unmapped = _measure_distributions()
    for name in EXPLICIT_DISTS:
        import importlib.metadata as md

        try:
            distribution = md.distribution(name)
        except Exception:
            print(f"      !! 显式依赖未安装：{name}", file=sys.stderr)
            continue
        dists[distribution.metadata["Name"] or name] = distribution.version
    print(f"[1/5] 依赖测量：{len(dists)} 个发行包")
    if unmapped:
        print(f"      跳过非发行包模块：{unmapped}")

    print("[2/5] 复制源码与配置")
    for name in SOURCE_DIRS:
        count = _copy_tree(REPO_ROOT / name, app_dir / name,
                           extra_ignore=SOURCE_TEST_EXCLUDES)
        print(f"      {name:8s} -> {count} 个文件（已剔除 JS/TS 测试文件）")
    count = _copy_config(REPO_ROOT / "config", app_dir / "config")
    print(f"      config   -> {count} 个文件（已剔除凭据/私钥/容器配置）")
    for name in ROOT_FILES:
        shutil.copy2(REPO_ROOT / name, app_dir / name)
        print(f"      {name} -> 1 个文件")
    for name in ROOT_METADATA_FILES:
        source = REPO_ROOT / name
        if not source.is_file():
            print(f"      {name} -> 缺失（可选，跳过）")
            continue
        shutil.copy2(source, app_dir / name)
        print(f"      {name} -> 1 个文件")

    print("[3/5] 复制工作台与脚本（ui2 唯一前端，旧 console 已删）")
    ui2_count = copy_ui2_workbench(app_dir)
    print(f"      ui2-workbench -> {ui2_count} 个文件（/ui2 同源挂载）")
    backend_contract = read_backend_contract_from_source(
        (app_dir / "src" / "gateway" / "contract.py").read_text(encoding="utf-8")
    )

    def _tree_files(tree: str) -> dict:
        return {
            path.relative_to(app_dir).as_posix(): path.read_bytes()
            for path in (app_dir / tree).rglob("*")
            if path.is_file()
        }

    console_stamp = build_stamp(
        {},
        backend_contract=backend_contract, version=version,
        ui2_files=ui2_files_under(_tree_files("ui2-workbench")),
    )
    stamp_text = json.dumps(console_stamp, ensure_ascii=False, indent=2) + "\n"
    (app_dir / FRONTEND_CONTRACT_RELPATH).write_text(stamp_text, encoding="utf-8")
    print(
        f"      前端契约签章 -> api_contract={console_stamp['api_contract']}，"
        f"ui2 {console_stamp.get('ui2_files', 0)} 个文件"
    )
    restic_info = copy_restic(app_dir)
    print(f"      restic   -> {restic_info['restic_version']} "
          f"（{restic_info['restic_runtime']}，runtime-restic/restic.exe）")
    agent_desktop_info = copy_agent_desktop(app_dir)
    print(f"      agent-desktop -> {agent_desktop_info['agent_desktop_version']} "
          f"（{agent_desktop_info['agent_desktop_runtime']}，"
          "runtime-agent-desktop/agent-desktop.exe）")
    activepieces_info = copy_activepieces_runtime(app_dir)
    print(f"      activepieces -> {activepieces_info['activepieces_version']} "
          f"（{activepieces_info['activepieces_runtime']}，"
          "src/integrations/activepieces/runtime/node_modules）")
    sidecar_info = copy_sidecar(app_dir)
    print(f"      sidecar  -> {sidecar_info['sidecar_files']} 个文件"
          f"（v{sidecar_info['sidecar_version']}）+ runtime-node "
          f"Node {sidecar_info['node_pinned']}（{sidecar_info['node_runtime']}）")
    # 构建身份随包注入：安装树无 .git，关于页/健康端点/启动日志靠它核版。
    build_info_stamp = build_info_mod.stamp(
        REPO_ROOT,
        app_dir,
        expect_branch=expect_branch,
        expect_head=os.environ.get("JARVIS_BUILD_EXPECT_HEAD", ""),
        allow_dirty=allow_dirty,
    )
    print(
        f"      build-info.json -> version={build_info_stamp['version']} "
        f"commit={build_info_stamp['commit'][:12]} build_time={build_info_stamp['build_time']}"
    )
    script_count = _copy_scripts(app_dir)
    print(f"      scripts  -> {script_count} 个文件")

    print("[4/5] 组装离线 Python 运行时")
    runtime_count = _copy_runtime(app_dir)
    site_count, missing, test_skipped = _copy_distributions(app_dir, dists)
    print(f"      runtime  -> {runtime_count} 个文件（CPython 标准库）")
    print(f"      deps     -> {site_count} 个文件（{len(dists)} 个发行包，"
          f"剔除上游测试文件 {test_skipped} 个）")
    if missing:
        print(f"      !! 未能复制：{missing}", file=sys.stderr)
    prune_enabled = prune and os.environ.get("JARVIS_PAYLOAD_PRUNE", "1").strip().lower() not in {
        "0", "false", "off", "no",
    }
    prune_report = _prune_payload(app_dir, enabled=prune_enabled, version=version)
    _validate_runtime(app_dir)
    seeded = _seed_missing_dist_licenses(app_dir)
    if seeded:
        print(f"      许可证补齐 -> {seeded} 个发行包缺随包文本，已按上游 LICENSE 补入 dist-info")

    print("[5/5] 写入入口脚本与清单")
    _write_start_bat(app_dir)
    _write_start_here(app_dir, version)
    # build-info.json 已由上方 build_info_mod.stamp 写入（线2统一实现），此处不覆盖。
    notices_count = _copy_notices(app_dir)
    sbom_bytes = _write_installed_sbom(app_dir)
    license_count = _copy_product_license(app_dir)
    icon_ok = _write_ico(APP_ICON_ICO, app_dir / "assets" / "jarvis.ico")
    # 随包哈希清单：对 35 项必备文件逐项算 SHA256 写进安装树根（随包安装，
    # 装后自检与运行期诊断凭它比对；任一缺失即打包失败，不出坏包）。
    try:
        install_manifest = write_install_manifest(
            app_dir, _INSTALL_REQUIRED_PATHS, version
        )
    except InstallManifestError as exc:
        raise SystemExit(f"安装哈希清单生成失败（打包中止）：{exc}") from exc
    print(
        f"      安装哈希清单 -> {INSTALL_MANIFEST_NAME}"
        f"（{len(install_manifest['files'])} 项，"
        f"摘要 {manifest_digest(install_manifest['files'])[:12]}…）"
    )
    print(f"      入口     -> Jarvis.bat / START-HERE.txt"
          f"{' / assets/jarvis.ico' if icon_ok else ''}")
    print(f"      合规材料 -> THIRD-PARTY-NOTICES.txt / licenses（{notices_count} 个文件）"
          f" / sbom-cyclonedx.json（{sbom_bytes} 字节）"
          f"{' / LICENSE' if license_count else ' / LICENSE（缺，见上方警告）'}")
    _assert_brand_guard(app_dir)
    _run_compliance_gate(app_dir)
    _assert_payload_hygiene(app_dir)
    print("      凭据检查 -> 未发现 auth_secrets / human_identities / servers.json / .env")

    dev_hits = _audit_dev_paths(app_dir)
    blocking = [
        hit for hit in dev_hits
        if "Jarvis-AI-OS" in hit and not hit.startswith("src/")
    ]
    if blocking:
        raise SystemExit(
            "安装包夹带了开发机仓库路径（打包缺陷）：\n  "
            + "\n  ".join(blocking)
        )
    if dev_hits:
        print(f"      开发路径审计：{len(dev_hits)} 处（均为布局探测/注释，详见 manifest）")
        for hit in dev_hits[:10]:
            print(f"        - {hit}")
    else:
        print("      开发路径审计：未发现开发机路径")

    # 全文件 SHA256 构建清单（随包安装，装后可 verify 复算防旧文件覆盖）。
    build_manifest = build_info_mod.write_manifest(
        app_dir, app_dir / build_info_mod.BUILD_MANIFEST_NAME, build_info_stamp
    )
    build_info_mod.verify_manifest(
        app_dir, app_dir / build_info_mod.BUILD_MANIFEST_NAME
    )
    print(
        f"      build-manifest.json -> {build_manifest['file_count']} 个文件，"
        f"摘要 {build_manifest['digest'][:12]}…（已复算校验）"
    )

    total = sum(1 for entry in app_dir.rglob("*") if entry.is_file())
    size_mb = sum(
        entry.stat().st_size for entry in app_dir.rglob("*") if entry.is_file()
    ) / (1024 * 1024)
    # 入口文件存在性写进清单，供出包自检核对（升级按「新版缺失就删」处理，
    # 缺一个入口文件，装完的桌面快捷方式就会断）。
    entry_files = {
        rel: (app_dir / rel).is_file()
        for rel in ("Jarvis.bat", "START-HERE.txt", "assets/jarvis.ico",
                    "ui2-workbench/index.html",
                    # 双引擎五件全入清单（第九批 C）：此前只登记
                    # 入口 + node.exe，LICENSE/manifest/SBOM 缺失
                    # 时 dist 清单 entry_files 仍全 true。
                    "sidecar/src/server.ts", "runtime-node/node.exe",
                    "runtime-node/LICENSE",
                    "packaging/dual-engine-manifest.json",
                    "compliance/DUAL-ENGINE-SBOM.json",
                    BUILD_INFO_NAME)
    }

    manifest = {
        "version": version,
        "build": build_info_stamp,
        "build_manifest": {
            "name": build_info_mod.BUILD_MANIFEST_NAME,
            "files": build_manifest["file_count"],
            "digest": build_manifest["digest"],
        },
        "python": sys.version.split()[0],
        "base_python": str(Path(sys.base_prefix)),
        "distributions": dict(sorted(dists.items(), key=lambda kv: kv[0].lower())),
        "skipped_modules": unmapped,
        "file_count": total,
        "size_mb": round(size_mb, 1),
        "entry_files": entry_files,
        "install_manifest": {
            "name": INSTALL_MANIFEST_NAME,
            "files": len(install_manifest["files"]),
            "digest": manifest_digest(install_manifest["files"]),
        },
        "contains_model_weights": False,
        "contains_secrets": False,
        "desktop_entry": "scripts/jarvis_desktop.py",
        "ui2_workbench_files": ui2_count,
        "dual_engine": sidecar_info,
        "desktop_runtime": "runtime/pythonw.exe",
        "dev_path_hits": dev_hits,
        "prune": {
            "enabled": prune_report["enabled"],
            "files": prune_report["files"],
            "freed_mb": round(prune_report["freed_bytes"] / (1024 * 1024), 2),
            "by_rule": prune_report["by_rule"],
            "guard_check": prune_report["guard_check"],
        },
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print()
    print(f"payload 就绪：{app_dir}")
    print(f"  文件总数  {total}")
    print(f"  体积      {size_mb:.1f} MB")
    print(f"  清单      {out_dir / 'manifest.json'}")
    return 0


def _project_version() -> str:
    """版本号唯一可编辑真源：``src/version.py`` 的 ``APP_VERSION``。

    ``pyproject.toml`` 只是构建元数据的镜像。此前这里与
    ``build_windows_installer.ps1`` 各兜底一个 ``"0.1.1"`` 字面量，改版本时
    两处会悄悄漂移；现在只认真源，读不到就明确失败，不再静默用旧值。
    """
    source = (REPO_ROOT / "src" / "version.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', source, re.M)
    if not match:
        raise RuntimeError(
            "src/version.py 中找不到 APP_VERSION（版本号唯一真源缺失）"
        )
    return match.group(1)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="组装 Windows 安装包 payload")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help=f"输出目录（默认 {DEFAULT_OUT}）")
    parser.add_argument("--version", default="", help="版本号（默认读 src/version.py 的 APP_VERSION）")
    parser.add_argument(
        "--no-prune",
        action="store_true",
        help="关闭 A1–A13 剪枝（回滚用）：保留 pythonwin/rich/tests 等全部候选文件，"
             "也不写导入守卫。等价于 JARVIS_PAYLOAD_PRUNE=0。",
    )
    args = parser.parse_args(argv)
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    # 平台 fast-fail：本脚本复制构建机 Windows CPython 安装 + win32 运行时，
    # 并用 Windows python.exe 自检，Linux 上跑到一半才会炸——开头就明说。
    # Linux 交叉验证（升级包可重现 + makensis）请用 packaging/build_release.py。
    if sys.platform != "win32":
        raise SystemExit(
            "stage_payload.py 只能在 Windows 构建机上运行（复制构建机 CPython 安装 + "
            "win32 运行时并用 Windows python.exe 自检）。Linux 请用 "
            "packaging/build_release.py 做升级包可重现验证 + makensis 交叉编译。"
        )
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import toolchain  # noqa: PLC0415  工具链钉死表（packaging/toolchain.py）

    toolchain.require("windows")
    return build(
        Path(args.out).expanduser().resolve(),
        args.version or _project_version(),
        prune=not args.no_prune,
    )


if __name__ == "__main__":
    raise SystemExit(main())
