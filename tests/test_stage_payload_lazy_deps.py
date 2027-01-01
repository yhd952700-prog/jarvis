"""payload 测量图必须覆盖 src 内全部主依赖第三方导入（防惰性漏包）。

背景（Windows Runner Run 50841878226）：payload 缺 ``more_itertools`` /
``requests_toolbelt``——两者都在 ``requirements.txt`` / ``pyproject.toml``
主依赖里，但只在业务函数体内惰性导入（或在非启动链模块顶层导入），
``packaging/stage_payload.py`` 的 ``_MEASURE_CODE`` 启动 import 图测不到，
``EXPLICIT_DISTS`` 也没登记，于是静默漏包，装完一用就
``ModuleNotFoundError``。同类还有 ``portalocker``（``atomic_write`` 顶层
导入，但网关对它的导入在函数体内，测量图不保证带上）。

口径（本测试钉死，新增惰性依赖时先过这里）：

* ``src/`` 内导入的第三方模块，若其发行包在 ``pyproject.toml`` 主依赖
  （``[project] dependencies``）里，且导入是**硬导入**（无 try 保护）或
  **缺失即抛错**（try/except 后 raise 引擎不可用类错误，功能即死，
  与 ``limits`` 先例同类），则必须被 ``_MEASURE_CODE`` 显式导入
  （带上它与传递依赖），或其发行包登记在 ``EXPLICIT_DISTS``。
* **降级型**导入（except 后返回 None/False/走 fallback，缺了功能仍可用）
  与 optional-extra 依赖不强制进 payload，但必须在下面 allowlist 里
  登记理由；allowlist 不许拿来豁免硬导入/抛错型主依赖。
* 未声明的第三方模块（不在主依赖/optional/requirements 里）必须登记
  理由，防止新依赖悄悄溜进来无人打包。
"""

import ast
import functools
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src"
STAGE_PAYLOAD = REPO / "packaging" / "stage_payload.py"

#: 导入名 -> 发行包名（仅列两者不一致的；其余按小写 + 下划线转连字符）。
MODULE_TO_DIST = {
    "PIL": "pillow",
    "a2a": "a2a-sdk",
    "argon2": "argon2-cffi",
    "casbin": "pycasbin",
    "clr": "pythonnet",
    "clr_loader": "clr-loader",
    "dateutil": "python-dateutil",
    "docx": "python-docx",
    "dotenv": "python-dotenv",
    "email_validator": "email-validator",
    "fastmcp": "fastmcp-slim",
    "faster_whisper": "faster-whisper",
    "frontmatter": "python-frontmatter",
    "google": "google-genai",
    "graphiti_core": "graphiti-core",
    "http_ece": "http-ece",
    "jwt": "pyjwt",
    "kokoro_onnx": "kokoro-onnx",
    "llama_cpp": "llama-cpp-python",
    "markdown_it": "markdown-it-py",
    "mem0": "mem0ai",
    "more_itertools": "more-itertools",
    "odf": "odfpy",
    "opentelemetry": "opentelemetry-api",
    "phonenumbers": "phonenumberslite",
    "pptx": "python-pptx",
    "prometheus_client": "prometheus-client",
    "proxy_tools": "proxy-tools",
    "py_vapid": "py-vapid",
    "pydantic_ai": "pydantic-ai-slim",
    "pydantic_monty": "pydantic-monty-client",
    "rapidocr_onnxruntime": "rapidocr-onnxruntime",
    "requests_toolbelt": "requests-toolbelt",
    "rouge_score": "rouge-score",
    "sherpa_onnx": "sherpa-onnx",
    "sse_starlette": "sse-starlette",
    "webview": "pywebview",
    "yaml": "pyyaml",
    "zxingcpp": "zxing-cpp",
    "charset_normalizer": "charset-normalizer",
    "json_repair": "json-repair",
    "barcode": "python-barcode",
    "dns": "dnspython",
    "ruamel": "ruamel.yaml",
    "slugify": "python-slugify",
    "snappy": "python-snappy",
    "stl": "numpy-stl",
    "ulid": "python-ulid",
    "Bio": "biopython",
    "currency_converter": "currencyconverter",
    "kafka": "kafka-python",
    "nats": "nats-py",
    "opencc": "opencc-python-reimplemented",
}

#: pywin32 的顶层模块（发行包统一 pywin32，EXPLICIT_DISTS 整包兜底）。
PYWIN32_MODULES = {
    "win32api", "win32con", "win32crypt", "win32file", "win32gui",
    "win32pipe", "win32process", "win32security", "ntsecuritycon",
    "pywintypes", "pythoncom", "winerror",
}

#: 降级型主依赖：缺失时代码走 fallback，不强制进 payload。理由逐条写明；
#: 哪天改成缺失即抛错，本测试会因分类变化自动要求补进测量图。
DEGRADE_ALLOWLIST = {
    "anyio": "网关线程池补丁降级跳过；且 starlette/fastapi 传递依赖必带",
    "hvac": "Vault 集成可选，缺失只告警禁用",
    "keyring": "OS 钥匙串可选，缺失返回 None 走文件存储",
    "mem0": "记忆引擎可选，缺失 _mem0_class=None 走自研记忆",
    "pydantic_monty": "沙箱后端可选，缺失返回错误结果不崩",
    "trafilatura": "网页提取有 _fallback 降级路径",
    "uiautomation": "电脑操控组件可选，缺失报 native_available=False",
}

#: 未在 pyproject 主依赖/optional 声明的第三方导入：登记理由，不强制打包。
UNDECLARED_ALLOWLIST = {
    "headroom": "上下文压缩引擎本体按裁剪设计不进声明面（--no-deps 随包，trimmed 集成）",
    "kokoro": "voice extra 只声明 kokoro-onnx；kokoro 本体未声明，TTS 惰性导入",
    "argostranslate": "离线翻译可选档，未装如实 unavailable，不进声明面随包",
    "plugins": "插件动态命名空间，不是发行包",
    "presidio_analyzer": "Presidio 面锁冲突（numpy<2.5 vs 核心>=2.5.5），"
    "[presidio] extra 为空、隔离哈希锁 packaging/"
    "ci-presidio-poc-requirements.txt；惰性导入缺失回落 redaction 唯一权威",
    "presidio_anonymizer": "同 presidio_analyzer：隔离锁、惰性降级，"
    "不进声明面随包",
}


def _dist_of(module: str) -> str:
    if module in PYWIN32_MODULES:
        return "pywin32"
    return MODULE_TO_DIST.get(module, module.lower().replace("_", "-"))


@functools.lru_cache(maxsize=1)
def _classify_src_imports():
    """扫描 src 全部第三方导入，按模块分类 hard / raise / degrade。"""
    stdlib = set(sys.stdlib_module_names)
    kinds = {}  # module -> set of occurrence kinds
    sites = {}  # module -> first site "path:line"
    def handler_kind(try_node):
        """try 的 except 是否接 ImportError 类，及接住后是否 raise。"""
        for handler in try_node.handlers:
            names = []
            if isinstance(handler.type, ast.Name):
                names = [handler.type.id]
            elif isinstance(handler.type, ast.Tuple):
                names = [
                    elt.id for elt in handler.type.elts
                    if isinstance(elt, ast.Name)
                ]
            elif handler.type is None:
                names = ["<bare>"]
            if set(names) & {
                "ImportError", "ModuleNotFoundError", "Exception", "<bare>",
            }:
                raises = any(
                    isinstance(sub, ast.Raise) for sub in ast.walk(handler)
                )
                return "raise" if raises else "degrade"
        return None

    for path in sorted(SRC.rglob("*.py")):
        try:
            tree = ast.parse(path.read_bytes())
        except SyntaxError:
            continue
        # 单遍 DFS 带上下文：guard = 最近一层接 ImportError 的 try 的
        # raise/degrade 定性（只作用于 try body，不作用于 except/else/finally）。
        stack = [(tree, None, False)]
        while stack:
            node, guard, type_checking = stack.pop()
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if type_checking:
                    continue
                if isinstance(node, ast.Import):
                    mods = [alias.name for alias in node.names]
                elif node.level == 0 and node.module:
                    mods = [node.module]
                else:
                    mods = []
                kind = guard or "hard"
                for mod in mods:
                    top = mod.split(".")[0]
                    if top in stdlib or top in ("src", "error_types"):
                        continue
                    kinds.setdefault(top, set()).add(kind)
                    sites.setdefault(top, f"{path.relative_to(REPO)}:{node.lineno}")
                continue
            if isinstance(node, ast.Try):
                inner = handler_kind(node) or guard
                for child in node.body:
                    stack.append((child, inner, type_checking))
                for child in node.handlers + node.orelse + node.finalbody:
                    stack.append((child, guard, type_checking))
                continue
            if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.unparse(node.test):
                for child in node.body:
                    stack.append((child, guard, True))
                for child in node.orelse:
                    stack.append((child, guard, type_checking))
                stack.append((node.test, guard, type_checking))
                continue
            for child in ast.iter_child_nodes(node):
                stack.append((child, guard, type_checking))
    return kinds, sites


def _stage_payload_coverage():
    """从 stage_payload.py 静态读 _MEASURE_CODE 显式导入与 EXPLICIT_DISTS。"""
    tree = ast.parse(STAGE_PAYLOAD.read_text(encoding="utf-8"))
    measure_tops = set()
    explicit_dists = set()
    for node in tree.body:
        targets = []
        value = None
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets = [node.target.id]
            value = node.value
        if "_MEASURE_CODE" in targets and isinstance(value, ast.Constant):
            # _MEASURE_CODE 是 %-格式模板（%(pseudo)r 占位），先填空再解析。
            code_tree = ast.parse(value.value % {"pseudo": []})
            for sub in ast.walk(code_tree):
                if isinstance(sub, ast.Import):
                    for alias in sub.names:
                        measure_tops.add(alias.name.split(".")[0])
                elif isinstance(sub, ast.ImportFrom) and sub.module:
                    measure_tops.add(sub.module.split(".")[0])
        if "EXPLICIT_DISTS" in targets and value is not None:
            for elt in ast.literal_eval(value):
                explicit_dists.add(elt.lower().replace("_", "-"))
    assert measure_tops, "_MEASURE_CODE 显式导入解析为空，测试口径失效"
    assert explicit_dists, "EXPLICIT_DISTS 解析为空，测试口径失效"
    return measure_tops, explicit_dists


def _declared_dists():
    pyproject = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))

    def name_of(spec):
        match = re.match(r"([A-Za-z0-9_.\-]+)", spec.strip())
        return match.group(1).lower().replace("_", "-") if match else None

    main = {name_of(s) for s in pyproject["project"]["dependencies"]}
    optional = set()
    for specs in pyproject["project"].get("optional-dependencies", {}).values():
        optional.update(name_of(s) for s in specs)
    requirements = set()
    for line in (REPO / "requirements.txt").read_text(encoding="utf-8").splitlines():
        match = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:==|>=|<=|~=|\[)", line.strip())
        if match:
            requirements.add(match.group(1).lower().replace("_", "-"))
    return main, optional, requirements


def test_evidence_modules_are_measured_and_explicit():
    """Run 50841878226 实证三件：测量图显式导入 + EXPLICIT_DISTS 双登记。"""
    measure_tops, explicit_dists = _stage_payload_coverage()
    for module, dist in (
        ("more_itertools", "more-itertools"),
        ("requests_toolbelt", "requests-toolbelt"),
        ("portalocker", "portalocker"),
    ):
        assert module in measure_tops, (
            f"{module} 不在 _MEASURE_CODE 显式导入里，payload 会静默漏包"
        )
        assert dist in explicit_dists, f"{dist} 不在 EXPLICIT_DISTS 里"


def test_main_dep_hard_and_raise_imports_are_covered():
    kinds, sites = _classify_src_imports()
    measure_tops, explicit_dists = _stage_payload_coverage()
    main, _optional, _requirements = _declared_dists()
    missing = []
    for module in sorted(kinds):
        dist = _dist_of(module)
        if dist not in main:
            continue
        if not (kinds[module] & {"hard", "raise"}):
            continue
        if module in measure_tops or dist in explicit_dists:
            continue
        missing.append(
            f"{module} (dist={dist}, {sorted(kinds[module])}, {sites[module]})"
        )
    assert not missing, (
        "以下主依赖第三方模块在 src 内硬导入/缺失即抛错，但既不在 "
        "_MEASURE_CODE 显式导入、也不在 EXPLICIT_DISTS，payload 会漏包：\n"
        + "\n".join(missing)
        + "\n修法：把 import 加进 packaging/stage_payload.py 的 _MEASURE_CODE"
        "（带传递依赖），不要只加 EXPLICIT_DISTS。"
    )


def test_degrade_allowlist_only_covers_degrade_imports():
    kinds, _sites = _classify_src_imports()
    main, _optional, _requirements = _declared_dists()
    for module, reason in DEGRADE_ALLOWLIST.items():
        assert reason.strip(), f"{module} allowlist 理由为空"
        assert module in kinds, f"{module} 已不在 src 导入里，allowlist 过期请删"
        assert _dist_of(module) in main, f"{module} 不是主依赖，不该在降级 allowlist"
        assert not (kinds[module] & {"hard", "raise"}), (
            f"{module} 已是硬导入/缺失即抛错（{sorted(kinds[module])}），"
            "不许用降级 allowlist 豁免，必须补进 _MEASURE_CODE"
        )


def test_undeclared_third_party_imports_are_registered():
    kinds, sites = _classify_src_imports()
    main, optional, requirements = _declared_dists()
    undeclared = []
    for module in sorted(kinds):
        dist = _dist_of(module)
        if dist in main or dist in optional or dist in requirements:
            continue
        if module in UNDECLARED_ALLOWLIST:
            continue
        undeclared.append(f"{module} (dist={dist}, {sites[module]})")
    assert not undeclared, (
        "以下第三方模块未在 pyproject 主依赖/optional/requirements 声明，"
        "也未登记理由：\n" + "\n".join(undeclared)
    )
    for module, reason in UNDECLARED_ALLOWLIST.items():
        assert reason.strip(), f"{module} allowlist 理由为空"
        assert module in kinds, f"{module} 已不在 src 导入里，allowlist 过期请删"
