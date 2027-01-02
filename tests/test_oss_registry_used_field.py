"""开源登记册 `used` 字段的机械一致性护栏（2026-09-13）。

背景：`oss-registry.yaml` 的 `used` 字段初版由**朴素扫描**得出，只认顶层 `import`，
于是把 `mem0ai` / `langgraph` 等**受保护导入**（写在
`try: ... except ImportError:` 里、缺失时优雅降级）误判为「src/ 零引用（假能力）」。
这些项实际都有引用，误判会把读者引向错误的「要么接线要么移除」结论。
（同批 `langfuse` 的受保护导入在遗留包 `src/adapters/observability/` 内，
该包与 langfuse 依赖已于 2026-12-17 P0-2 删除，登记改回 `used: no`
候选未接入；本护栏的 `used: no` 零引用断言正好机械守住这一事实。）

本护栏用与运行时一致的正则（**允许任意缩进**）重算引用，钉死两件事：

1. `used: no` 的组件在 `src/` 里**必须真的没有任何导入** —— 这正是能机械判定、
   且初版出错的方向；
2. `used` 取值必须落在文档化的枚举内。

**刻意不做**「`used: yes` 必须能在 src/ 找到导入」这条断言：`alembic` / `pytest` 等
是经配置或测试链使用的项目级依赖，不在 `src/` 里 import，硬断言会误伤。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src"
_REGISTRY = _REPO_ROOT / "oss-registry.yaml"

#: 允许任意缩进 —— 初版扫描漏掉 try 块内导入的根因就是只匹配了行首 import。
_IMPORT_RE = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)")

#: 动态导入同样是真引用：importlib.import_module("win32api")（tray.py）
#: 只扫 import/from 行看不见，used: no 若只被动态引用会假绿。
#: find_spec("...") 探针同理：src 里 graphify/headroom/llama_cpp 等
#: 可选依赖全靠它探活，只探不 import 也是真引用，漏扫同样假绿。
_DYNAMIC_IMPORT_RE = re.compile(
    r"""(?:import_module|__import__|\bfind_spec)\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: 子进程跑模块同样是真引用：``[sys.executable, "-m", "graphify"]``
#: （src/ai/code_graph.py）、``"-m", "pytest"``（src/selfmod/）这类
#: ``python -m pkg`` 调用不写 import 行，used: no 若只被这样跑会假绿。
_MODULE_RUN_RE = re.compile(r"""["']-m["']\s*,\s*["']([A-Za-z_][\w.]*)["']""")

#: ``sys.modules["pkg"]`` 字面量查表同样是真引用：
#: ``sys.modules["sherpa_onnx"]``（src/voice/sherpa_probe.py）、
#: ``sys.modules["faster_whisper"]``（src/voice/stt.py）不写 import 行，
#: used: no 若只被这样查表会假绿。变量下标 ``sys.modules[name]`` 不认。
#: ``sys.modules.get("pkg")`` 同理：src/kernels/plugin/__init__.py、
#: src/kernels/audit/__init__.py 都这样查表，只认下标会漏 .get 形态。
#: ``"pkg" in sys.modules`` 成员查表同理：src/voice/sherpa_probe.py
#: 查 ``"sherpa_onnx" in sys.modules``、src/voice/stt.py 查
#: ``"faster_whisper" in sys.modules``，只认下标/.get 会漏成员形态。
_SYS_MODULES_RE = re.compile(
    r"""sys\.modules\s*(?:\[\s*|\.get\s*\(\s*)["']([A-Za-z_][\w.]*)["']"""
    r"""|["']([A-Za-z_][\w.]*)["']\s+(?:not\s+)?in\s+sys\.modules\b"""
)

#: ``metadata.version("dist")`` / ``metadata.distribution("dist")``
#: 探针同样是真引用：src/ai/context_compression.py 查
#: ``metadata.version("headroom-ai")``、src/common/fulltext_search.py
#: 查 ``_metadata.version("tantivy")``，都不写 import 行；used: no
#: 若只被这样探活，零引用断言就会假绿。发行名连字符归一为下划线
#: 再与 import 名比对；变量参数与普通对象 ``cache.version(...)``
#: 不认（必须带 metadata 前缀）。同族按发行名查的
#: ``requires`` / ``files`` / ``metadata`` 同理：只认
#: version/distribution 时，used: no 若只被这样查依赖/文件清单
#: 同样假绿（entry_points 按 group 查、不认）。
_METADATA_RE = re.compile(
    r"""(?:importlib\.metadata|_?metadata)\s*\.\s*"""
    r"""(?:version|distribution|requires|files|metadata)"""
    r"""\s*\(\s*["']([A-Za-z_][\w.-]*)["']"""
)

#: 子进程内联代码 ``[python, "-c", "import pkg"]`` 同样是真引用：
#: src/selfupgrade/install.py 用它探活 playwright，不写 import 行，
#: used: no 若只被这样探活会假绿。只认 ``"-c"`` 后紧跟的代码
#: 字面量里的 import/from，裸字符串里的 import 字样不认。
_INLINE_CODE_RE = re.compile(r"""["']-c["']\s*,\s*["']([^"']*)["']""")
_INLINE_IMPORT_RE = re.compile(r"(?:^|;)\s*(?:import|from)\s+([A-Za-z_][\w.]*)")

#: ``runpy.run_module("pkg")`` 同样是真引用：src/desktop/service.py
#: 以它拉起桌面 runner，不写 import 行；used: no 若只被这样跑
#: 会假绿。只认 runpy 前缀的字面量模块名，变量参数与普通对象
#: ``runner.run_module(...)`` 不认；run_path 跑的是文件路径不认。
_RUNPY_RE = re.compile(
    r"""runpy\s*\.\s*run_module\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``shutil.which("ffmpeg")`` 外部工具探活同样是真引用：
#: src/ai/tools/oss_tools.py 以它探 tesseract/ffmpeg/yt-dlp/piper，
#: src/backup/restic_engine.py 探 restic、src/gateway/remote_access.py
#: 探 tailscale，都不写 import 行；non_python 的 used: no 若只被
#: 这样引用会假绿。只认 shutil/_shutil 前缀的字面量可执行名，
#: 连字符归一为下划线（yt-dlp -> yt_dlp）；变量参数与普通对象
#: ``cache.which(...)`` 不认。参数写成路径 ``which("/usr/bin/tool")``
#: / ``which(r"C:\\Tools\\tool.exe")`` 同理：可执行名在路径末段，
#: 只认裸名会漏路径形探活。
_WHICH_RE = re.compile(
    r"""(?:shutil|_shutil)\s*\.\s*which\s*\(\s*[rR]?["']"""
    r"""(?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)["']"""
)

#: ``importlib.util.spec_from_file_location("pkg", path)`` 按名加载
#: 模块同样是真引用：src/gateway/lan_access.py 以它加载
#: ``"jarvis_lan_relay"``、src/workers/process_supervisor.py 加载
#: ``"jarvis_death_report"``，都不写 import 行；used: no 若只被
#: 这样加载会假绿。只认字面量模块名（裸名或 importlib.util
#: 前缀），变量参数与普通对象同名方法不认。
_SPEC_FROM_FILE_RE = re.compile(
    r"""(?<![\w.])(?:importlib\.util\s*\.\s*)?spec_from_file_location"""
    r"""\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``ctypes.CDLL("lib")`` / ``ctypes.WinDLL("kernel32")`` 原生库加载
#: 同样是真引用：src/desktop/dpi.py 以它加载 user32/shcore、
#: src/gateway/export_pool.py 加载 ``"libc.so.6"``、src/desktop/
#: auto_login.py 裸名 ``WinDLL("crypt32")``，都不写 import 行；
#: non_python 的 used: no 若只被这样加载会假绿。只认 ctypes 前缀
#: 或裸名的字面量库名（取点前段小写），变量参数与普通对象同名
#: 方法不认。
_CTYPES_DLL_RE = re.compile(
    r"""(?<![\w.])(?:ctypes\s*\.\s*)?(?:CDLL|WinDLL|PyDLL|OleDLL)"""
    r"""\s*\(\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*"""
    r"""([A-Za-z_][\w.-]*)["']"""
)

#: ``ctypes.windll.kernel32`` 属性式原生库加载同样是真引用：
#: src/common/atomic_write.py、src/desktop/app.py、src/gateway/
#: local_proof.py 都以 ``ctypes.windll.<lib>`` 直达系统库，不写
#: import 行也不写字面量库名；non_python 的 used: no 若只被这样
#: 加载会假绿。只认 ctypes 前缀的 windll/cdll/pydll/oledll 属性
#: 链（库名小写归一），普通对象同名属性不认。
_CTYPES_ATTR_RE = re.compile(
    r"""(?<![\w.])ctypes\s*\.\s*(?:windll|cdll|pydll|oledll)"""
    r"""\s*\.\s*(?!LoadLibrary\b)([A-Za-z_][\w-]*)"""
)

#: ``subprocess.run(["git", ...])`` argv[0] 字面量可执行名同样是
#: 真引用：src/build_info.py、src/desktop/about.py 以
#: ``subprocess.run(["git", "-C", ...])`` 直跑 git，
#: src/desktop/firewall.py 跑 ``"powershell.exe"``、
#: src/selfupgrade/rescue.py 跑 ``["cmd", "/c", ...]``，都不写
#: import 行也不经 shutil.which 探活；non_python 的 used: no 若
#: 只被这样直跑会假绿。只认 subprocess/_subprocess 前缀
#: run/Popen/call/check_output/check_call 的列表/元组首元素
#: 字面量（取点前段、连字符归一、小写），变量 argv、变量首元素
#: 与普通对象同名方法不认。首元素写成路径
#: ``["/usr/bin/git", ...]`` / ``[r"C:\Tools\git.exe"]`` 同理：
#: 可执行名在路径末段，只认裸名会漏路径形直跑。
_SUBPROCESS_ARGV0_RE = re.compile(
    r"""(?:subprocess|_subprocess)\s*\.\s*"""
    r"""(?:run|Popen|call|check_output|check_call)"""
    r"""\s*\(\s*[\[(]\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?"""
    r"""(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)["']"""
)

#: ``subprocess.run("ffmpeg -version", shell=True)`` 字符串命令同样
#: 是真引用：命令首词就是可执行名，不写 import 行也不写 argv 列表；
#: 扫描器只认列表/元组 argv[0] 时，non_python 的 used: no 若只被
#: 这样直跑会假绿。``getoutput`` / ``getstatusoutput`` 只收字符串
#: 命令，同理。只认 subprocess/_subprocess 前缀字符串字面量的首词
#: （取点前段、连字符归一、小写），变量命令与普通对象同名方法不认。
#: 首词写成路径 ``"/usr/bin/tool -x"`` 同理：可执行名在路径末段，
#: 只认裸名首词会漏路径形字符串命令。
_SUBPROCESS_STR_RE = re.compile(
    r"""(?:subprocess|_subprocess)\s*\.\s*"""
    r"""(?:run|Popen|call|check_output|check_call|getoutput|getstatusoutput)"""
    r"""\s*\(\s*[rR]?["']\s*(?:[A-Za-z]:)?[\\/]?"""
    r"""(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)(?:\s|["'])"""
)

#: ``os.system("ffmpeg -version")`` / ``os.popen(...)`` 字符串命令与
#: ``os.execv("tool", [...])`` / ``os.spawnl(mode, "tool", ...)`` 直跑
#: 同样是真引用：可执行名就写在字面量里，不写 import 行也不经
#: subprocess；扫描器只认 subprocess 两形时，non_python 的 used: no
#: 若只被这样直跑会假绿。只认 os/_os 前缀字面量（路径取末段、
#: .exe 取点前段、连字符归一、小写），变量命令与普通对象同名
#: 方法不认。
_OS_SYSTEM_RE = re.compile(
    r"""(?<![\w.])(?:os|_os)\s*\.\s*(?:system|popen)"""
    r"""\s*\(\s*[rR]?["']\s*(?:[A-Za-z]:)?[\\/]?"""
    r"""(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)(?:\s|["'])"""
)
_OS_EXEC_RE = re.compile(
    r"""(?<![\w.])(?:os|_os)\s*\.\s*exec[lvpe]*"""
    r"""\s*\(\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*"""
    r"""([A-Za-z_][\w.-]*)["']"""
    r"""|(?<![\w.])(?:os|_os)\s*\.\s*spawn[lvpe]*"""
    r"""\s*\(\s*[^,]+,\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?"""
    r"""(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)["']"""
)

#: ``asyncio.create_subprocess_exec("tool", ...)`` /
#: ``asyncio.create_subprocess_shell("tool -x")`` 异步直跑同样是
#: 真引用：可执行名写在字面量里，不写 import 行也不经 subprocess
#: 同步 API；扫描器只认 subprocess/os 两族时，non_python 的
#: used: no 若只被这样直跑会假绿。只认 asyncio/_asyncio 前缀
#: 字面量（路径取末段、.exe 取点前段、连字符归一、小写），
#: 变量命令与普通对象同名方法不认。首参/首词写成路径同理：
#: 可执行名在路径末段，只认裸名/正斜杠会漏路径形异步直跑。
_ASYNCIO_SUBPROCESS_RE = re.compile(
    r"""(?<![\w.])(?:asyncio|_asyncio)\s*\.\s*create_subprocess_exec"""
    r"""\s*\(\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*"""
    r"""([A-Za-z_][\w.-]*)["']"""
    r"""|(?<![\w.])(?:asyncio|_asyncio)\s*\.\s*create_subprocess_shell"""
    r"""\s*\(\s*[rR]?["']\s*(?:[A-Za-z]:)?[\\/]?"""
    r"""(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)(?:\s|["'])"""
)

#: ``os.startfile("tool.exe")`` Windows 直开同样是真引用：
#: src/computer/backends/windows.py、src/desktop/app.py 已用它
#: 打开固定目标；可执行名写在字面量路径末段里，不写 import 行
#: 也不经 subprocess/os.system。扫描器只认前述直跑族时，
#: non_python 的 used: no 若只被这样直开会假绿。只认 os/_os
#: 前缀字面量（正反斜杠路径取末段、.exe 取点前段、连字符归一、
#: 小写），变量目标与普通对象同名方法不认。
_OS_STARTFILE_RE = re.compile(
    r"""(?<![\w.])(?:os|_os)\s*\.\s*startfile"""
    r"""\s*\(\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*"""
    r"""([A-Za-z_][\w.-]*)["']"""
)

#: ``os.posix_spawn(path, argv, env)`` / ``os.posix_spawnp(...)``
#: POSIX 直跑同样是真引用：可执行名写在首参字面量路径末段里，
#: 不写 import 行也不经 subprocess；扫描器只认 os.system/exec*/
#: spawn*/startfile 时，non_python 的 used: no 若只被这样直跑
#: 会假绿。只认 os/_os 前缀字面量（正反斜杠路径取末段、.exe 取
#: 点前段、连字符归一、小写），变量路径与普通对象同名方法不认。
_OS_POSIX_SPAWN_RE = re.compile(
    r"""(?<![\w.])(?:os|_os)\s*\.\s*posix_spawnp?"""
    r"""\s*\(\s*[rR]?["'](?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*"""
    r"""([A-Za-z_][\w.-]*)["']"""
)

#: ``ctypes.util.find_library("ssl")`` 原生库探活同样是真引用：
#: 库名写在字面量里，不写 import 行（``from ctypes.util import
#: find_library`` 只留下 ctypes 根）也不经 CDLL 加载；扫描器只认
#: CDLL/windll 加载形时，non_python 的 used: no 若只被这样探活
#: 会假绿。只认 ctypes.util 前缀或裸名的字面量库名（取点前段、
#: 连字符归一、小写），变量参数与普通对象同名方法不认。
_FIND_LIBRARY_RE = re.compile(
    r"""(?<![\w.])(?:ctypes\s*\.\s*util\s*\.\s*)?find_library"""
    r"""\s*\(\s*["']([A-Za-z_][\w.-]*)["']"""
)

#: ``importlib.resources.files("pkg")`` 及其 legacy 同族
#: ``resources.path/read_text/read_binary/open_text/open_binary/
#: is_resource/contents("pkg", ...)`` / ``pkgutil.get_data("pkg", ...)``
#: 按包名字面量取包内数据同样是真引用：``from importlib import
#: resources`` 只留下 importlib 根，包名只出现在字面量里，不写
#: import 行；扫描器只认 import/动态导入形时，used: no 若只被
#: 这样引用会假绿。``pkg_resources.resource_*("pkg", ...)`` 同族。
#: 只认 resources/pkgutil/pkg_resources 前缀的字面量包名（取点
#: 前段），变量参数与普通对象同名方法不认；只认 files 时，
#: used: no 若只被 legacy resources 形取数据同样假绿。
_PACKAGE_DATA_RE = re.compile(
    r"""(?<![\w.])(?:(?:importlib\s*\.\s*)?resources\s*\.\s*"""
    r"""(?:files|path|read_text|read_binary|open_text|open_binary"""
    r"""|is_resource|contents)"""
    r"""|pkgutil\s*\.\s*get_data"""
    r"""|pkg_resources\s*\.\s*resource_\w+)"""
    r"""\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``importlib.machinery.SourceFileLoader("pkg", path)`` 按名加载
#: 模块同样是真引用：与 spec_from_file_location 同族，模块名只
#: 出现在字面量首参里，不写 import 行；扫描器只认
#: spec_from_file_location 形时，used: no 若只被这样加载会假绿。
#: ExtensionFileLoader / SourcelessFileLoader 同族。只认裸名或
#: machinery 前缀的字面量模块名（取点前段），变量参数与普通
#: 对象同名方法不认。
_LOADER_CLASS_RE = re.compile(
    r"""(?<![\w.])(?:(?:importlib\s*\.\s*)?machinery\s*\.\s*)?"""
    r"""(?:SourceFileLoader|ExtensionFileLoader|SourcelessFileLoader)"""
    r"""\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``pkgutil.find_loader("pkg")`` / ``pkgutil.get_loader("pkg")``
#: 按名字面量探活模块同样是真引用：与 find_spec 同族，模块名只
#: 出现在字面量里，不写 import 行（``import pkgutil`` 只留下
#: pkgutil 根）；扫描器只认 find_spec 形时，used: no 若只被
#: 这样探活会假绿。只认 pkgutil/_pkgutil 前缀的字面量模块名
#: （取点前段），变量参数与普通对象同名方法不认。
_PKGUTIL_LOADER_RE = re.compile(
    r"""(?<![\w.])(?:pkgutil|_pkgutil)\s*\.\s*(?:find_loader|get_loader)"""
    r"""\s*\(\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``pkg_resources.get_distribution("dist")`` / ``require("dist>=1")``
#: 按发行名字面量查已装发行版同样是真引用：与
#: importlib.metadata.version/distribution 同族，发行名只出现在
#: 字面量里，不写 import 行；扫描器只认 metadata 前缀形时，
#: used: no 若只被这样探活会假绿。只认 pkg_resources/_pkg_resources
#: 前缀的字面量发行名（连字符归一、取点前段、小写），变量参数与
#: 普通对象同名方法不认。
_PKG_RESOURCES_DIST_RE = re.compile(
    r"""(?<![\w.])(?:pkg_resources|_pkg_resources)\s*\.\s*"""
    r"""(?:get_distribution|require)\s*\(\s*["']([A-Za-z_][\w.-]*)"""
)


#: ``pkgutil.resolve_name("pkg.attr")`` / ``resolve_name("pkg:attr")``
#: 按名字面量解析并导入模块同样是真引用：与 import_module 同族，
#: 模块名只出现在字面量里，不写 import 行（``import pkgutil`` 只
#: 留下 pkgutil 根）；扫描器只认 import_module 形时，used: no 若
#: 只被这样解析导入会假绿。只认 pkgutil/_pkgutil 前缀的字面量
#: 模块名（取点/冒号前段），变量参数与普通对象同名方法不认。
_PKGUTIL_RESOLVE_RE = re.compile(
    r"""(?<![\w.])(?:pkgutil|_pkgutil)\s*\.\s*resolve_name"""
    r"""\s*\(\s*["']([A-Za-z_][\w.]*)"""
)

#: ``importlib.metadata.Distribution.from_name("dist")`` 按发行名
#: 字面量查已装发行版同样是真引用：与 metadata.version/distribution
#: 同族，发行名只出现在字面量里，不写 import 行；扫描器只认
#: version/distribution/requires/files/metadata 小写方法形时，
#: used: no 若只被这样探活会假绿。只认 metadata 前缀的
#: Distribution.from_name 字面量发行名（连字符归一、取点前段、
#: 小写），变量参数与普通对象同名方法不认。
_METADATA_DIST_FROM_NAME_RE = re.compile(
    r"""(?<![\w.])(?:importlib\s*\.\s*metadata|_?metadata)\s*\.\s*"""
    r"""Distribution\s*\.\s*from_name\s*\(\s*["']([A-Za-z_][\w.-]*)["']"""
)

#: ``pkg_resources.load_entry_point("dist", group, name)`` /
#: ``get_entry_info("dist", group, name)`` 按发行名字面量加载
#: 插件入口同样是真引用：与 get_distribution/require 同族，
#: 发行名只出现在字面量首参里，不写 import 行；扫描器只认
#: get_distribution/require 形时，used: no 若只被这样加载插件
#: 会假绿。只认 pkg_resources/_pkg_resources 前缀的字面量
#: 发行名（连字符归一、取点前段、小写），变量参数与普通对象
#: 同名方法不认。
_PKG_RESOURCES_ENTRY_POINT_RE = re.compile(
    r"""(?<![\w.])(?:pkg_resources|_pkg_resources)\s*\.\s*"""
    r"""(?:load_entry_point|get_entry_info)\s*\(\s*["']([A-Za-z_][\w.-]*)["']"""
)


#: ``importlib.metadata.distributions(name="dist")`` /
#: ``Distribution.discover(name="dist")`` 按发行名字面量过滤已装
#: 发行版同样是真引用：与 metadata.version/distribution 同族，
#: 发行名只出现在 name= 字面量里，不写 import 行；扫描器只认
#: version/distribution/requires/files/metadata/Distribution.from_name
#: 形时，used: no 若只被这样探活会假绿。只认 metadata 前缀的
#: distributions/discover 的 name= 字面量发行名（连字符归一、
#: 取点前段、小写），变量参数与普通对象同名方法不认。
_METADATA_DISTRIBUTIONS_RE = re.compile(
    r"""(?<![\w.])(?:importlib\s*\.\s*metadata|_?metadata)\s*\.\s*"""
    r"""(?:distributions|Distribution\s*\.\s*discover)"""
    r"""\s*\(\s*name\s*=\s*["']([A-Za-z_][\w.-]*)["']"""
)

#: ``metadata.version(distribution_name="dist")`` 关键字形按发行名
#: 字面量探活同样是真引用：与位置形 metadata.version("dist") 同族，
#: 发行名只出现在 distribution_name= 字面量里，不写 import 行；
#: 扫描器只认位置形时，used: no 若只被这样探活会假绿。
#: distribution/requires/files/metadata 同签名同理。只认 metadata
#: 前缀的 distribution_name= 字面量发行名（连字符归一、取点前段、
#: 小写），变量参数与普通对象同名方法不认。
_METADATA_KWARG_RE = re.compile(
    r"""(?<![\w.])(?:importlib\s*\.\s*metadata|_?metadata)\s*\.\s*"""
    r"""(?:version|distribution|requires|files|metadata)"""
    r"""\s*\(\s*distribution_name\s*=\s*["']([A-Za-z_][\w.-]*)["']"""
)

#: ``importlib.import_module(name="pkg")`` /
#: ``importlib.util.find_spec(name="pkg")`` 关键字形动态导入/探活
#: 同样是真引用：与位置形 import_module("pkg")/find_spec("pkg")
#: 同族，模块名只出现在 name= 字面量里，不写 import 行；扫描器
#: 只认位置形时，used: no 若只被这样导入/探活会假绿。只认裸名或
#: importlib/importlib.util 前缀的 name= 字面量模块名（取点前段），
#: 变量参数与普通对象同名方法不认。
_DYNAMIC_IMPORT_KWARG_RE = re.compile(
    r"""(?<![\w.])(?:(?:importlib\s*\.\s*(?:util\s*\.\s*)?|_importlib\s*\.\s*))?"""
    r"""(?:import_module|find_spec)"""
    r"""\s*\(\s*name\s*=\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``runpy.run_module(mod_name="pkg")`` 关键字形拉起模块同样是
#: 真引用：与位置形 runpy.run_module("pkg") 同族，模块名只出现
#: 在 mod_name= 字面量里，不写 import 行；扫描器只认位置形时，
#: used: no 若只被这样跑会假绿。只认 runpy/_runpy 前缀的
#: mod_name= 字面量模块名（取点前段），变量参数与普通对象同名
#: 方法不认；run_path 跑的是文件路径不认。
_RUNPY_KWARG_RE = re.compile(
    r"""(?<![\w.])(?:runpy|_runpy)\s*\.\s*run_module"""
    r"""\s*\(\s*mod_name\s*=\s*["']([A-Za-z_][\w.]*)["']"""
)

#: ``spec_from_file_location(name="pkg", location=path)`` /
#: ``SourceFileLoader(name="pkg", path=path)`` 关键字形按名加载
#: 模块同样是真引用：与位置形 spec_from_file_location("pkg", ...)
#: / SourceFileLoader("pkg", ...) 同族，模块名只出现在 name=
#: 字面量里，不写 import 行；扫描器只认位置形时，used: no 若只被
#: 这样加载会假绿。只认裸名或 importlib.util/machinery 前缀的
#: name= 字面量模块名（取点前段），变量参数与普通对象同名方法
#: 不认。ExtensionFileLoader / SourcelessFileLoader 同族。
_SPEC_LOADER_KWARG_RE = re.compile(
    r"""(?<![\w.])(?:(?:importlib\s*\.\s*(?:util|machinery)\s*\.\s*)"""
    r"""|(?:util|machinery)\s*\.\s*)?"""
    r"""(?:spec_from_file_location|SourceFileLoader"""
    r"""|ExtensionFileLoader|SourcelessFileLoader)"""
    r"""\s*\(\s*name\s*=\s*["']([A-Za-z_][\w.]*)["']"""
)


#: ``pkgutil.find_loader(fullname="pkg")`` /
#: ``pkgutil.get_loader(module_or_name="pkg")`` /
#: ``pkgutil.resolve_name(name="pkg:attr")`` 关键字形按模块名
#: 字面量探活/解析导入同样是真引用：与位置形同族，模块名只
#: 出现在 fullname=/module_or_name=/name= 字面量里，不写
#: import 行；扫描器只认位置形时，used: no 若只被这样探活/
#: 解析导入会假绿。只认 pkgutil/_pkgutil 前缀的关键字字面量
#: 模块名（取点/冒号前段），变量参数与普通对象同名方法不认。
_PKGUTIL_KWARG_RE = re.compile(
    r"""(?<![\w.])(?:pkgutil|_pkgutil)\s*\.\s*"""
    r"""(?:find_loader\s*\(\s*fullname"""
    r"""|get_loader\s*\(\s*module_or_name"""
    r"""|resolve_name\s*\(\s*name)"""
    r"""\s*=\s*["']([A-Za-z_][\w.]*)"""
)


#: ``__import__(name="pkg")`` 关键字形动态导入同样是真引用：
#: 与位置形 ``__import__("pkg")`` 同族，模块名只出现在 name=
#: 字面量里，不写 import 行；扫描器只认位置形与
#: import_module/find_spec 的 name= 形时，used: no 若只被这样
#: 导入会假绿。只认裸名 __import__ 的 name= 字面量模块名
#: （取点前段），变量参数与普通对象同名方法不认。
_DUNDER_IMPORT_KWARG_RE = re.compile(
    r"""(?<![\w.])__import__\s*\(\s*name\s*=\s*["']([A-Za-z_][\w.]*)["']"""
)


#: ``shutil.which(cmd="ffmpeg")`` 关键字形外部工具探活同样是
#: 真引用：与位置形 ``shutil.which("ffmpeg")`` 同族，可执行名
#: 只出现在 cmd= 字面量里，不写 import 行；扫描器只认位置形
#: 时，non_python 的 used: no 若只被这样探活会假绿。只认
#: shutil/_shutil 前缀的 cmd= 字面量可执行名（路径取末段、
#: .exe 取点前段、连字符归一、小写），变量参数与普通对象
#: 同名方法不认。
_WHICH_KWARG_RE = re.compile(
    r"""(?:shutil|_shutil)\s*\.\s*which\s*\(\s*cmd\s*=\s*[rR]?["']"""
    r"""(?:[A-Za-z]:)?[\\/]?(?:[\w.-]+[\\/])*([A-Za-z_][\w.-]*)["']"""
)


# AST 根治层（registry54）：前 44 轮逐个补正则形态（位置形→关键字形
# 一族一族漏）证明正则打地鼠到不了头——同一调用换个参数写法就假绿。
# 改用 ast 解析调用链 + 参数表统一提取：位置/关键字两种写法、表内
# 新关键字形一次覆盖。正则层保留作解析失败/字符串内代码的兜底
# （-c 内联、-m 列表、sys.modules 查表等非调用形仍靠正则）。
# 只认表内确切调用链，普通对象同名方法（cache.which 等）不误认；
# 变量参数不认。kind: module/dist/exe/cmd/argv 决定字面量归一方式。
_AST_CALLS = {}


def _ast_register(chains, kind, arg_index=0, kwargs=()):
    for chain in chains:
        _AST_CALLS[chain] = (kind, arg_index, kwargs)


# 等价名余面（registry83）：builtins/__builtins__ 前缀的
# __import__ name= 形、pydoc.Helper.help 类限定形、
# pkgutil.iter_importers 按包名导入、code.compile_command
# （codeop 同一函数再导出）都是已登记本体的等价名，只登记
# 本体漏认假绿。实跑 builtins.__import__/Helper.help/
# iter_importers('email.parser') 后 sys.modules 有该模块
# （iter_importers 导入包含包）；code.compile_command is
# codeop.compile_command 实查同一函数。普通对象与变量不认。
_ast_register(["__import__", "builtins.__import__",
               "__builtins__.__import__", "import_module",
               "_import_module", "importlib.import_module",
               "find_spec", "_find_spec",
               "importlib.util.find_spec"], "module", 0, ("name",))
_ast_register(["Helper.help", "pydoc.Helper.help"],
              "module", 1, ("request",))
_ast_register(["pkgutil.iter_importers", "_pkgutil.iter_importers"],
              "module", 0, ("fullname",))
_ast_register(["runpy.run_module", "_runpy.run_module"], "module", 0, ("mod_name",))
# pytest 按名导入面（registry85）：pytest.importorskip 的
# modname 按点分名字面量真导入模块（缺失才 skip），是
# import_module/find_spec 同族，只登记 import 行漏认假绿。
# 签名 inspect 实查 importorskip(modname, minversion=None,
# reason=None)；实跑 importorskip('email.parser') 后
# sys.modules 有该模块。普通对象与变量不认。
_ast_register(["importorskip", "pytest.importorskip"],
              "module", 0, ("modname",))
# bootstrap/runpy 私有按名面（registry86）：
# importlib._bootstrap._find_and_load/_find_spec 与
# runpy._run_module_as_main 的 name/mod_name 按点分名
# 字面量真导入/探活模块，是 import_module/find_spec/
# runpy.run_module 同族，只登记公开名漏认假绿。签名
# inspect 实查 _find_and_load(name, import_)、
# _find_spec(name, path, target=None)、
# _run_module_as_main(mod_name, alter_argv=True)；实跑
# _find_and_load('email.parser', __import__) 后
# sys.modules 有该模块。普通对象与变量参数不认。
_ast_register(["_find_and_load",
               "importlib._bootstrap._find_and_load",
               "_bootstrap._find_and_load",
               "importlib._bootstrap._find_spec",
               "_bootstrap._find_spec"],
              "module", 0, ("name",))
_ast_register(["_run_module_as_main", "runpy._run_module_as_main",
               "_runpy._run_module_as_main"],
              "module", 0, ("mod_name",))
# bootstrap 内部按名余面（registry87）：_gcd_import 是
# __import__ 的引擎本体、_find_and_load_unlocked 是
# _find_and_load 的无锁体、_builtin_from_name 按名造
# builtin 模块、_bootstrap._resolve_name 的 package 是
# 相对名锚点，都是 registry86 私有面的同族，只登记
# _find_and_load/_find_spec 漏认假绿。签名 inspect 实查
# _gcd_import(name, package=None, level=0)、
# _find_and_load_unlocked(name, import_)、
# _builtin_from_name(name)、_resolve_name(name, package,
# level)；实跑 _gcd_import('email.parser') 后 sys.modules
# 有该模块。裸 _resolve_name 与 src 自家函数同名不登记，
# 只认限定形。普通对象与变量参数不认。
_ast_register(["_gcd_import", "importlib._bootstrap._gcd_import",
               "_bootstrap._gcd_import",
               "_find_and_load_unlocked",
               "importlib._bootstrap._find_and_load_unlocked",
               "_bootstrap._find_and_load_unlocked",
               "_builtin_from_name",
               "importlib._bootstrap._builtin_from_name",
               "_bootstrap._builtin_from_name",
               "importlib._bootstrap._resolve_name",
               "_bootstrap._resolve_name"],
              "module", 0, ("name",))
# frozen 别名链按名面（registry88）：_frozen_importlib 是
# importlib._bootstrap 的同一模块（实查 is True）、
# _frozen_importlib_external 与 importlib._bootstrap_external
# 同一模块，_gcd_import/_find_and_load 等与外部 loader
# 构造经 frozen 链按名字面量真导入/加载，是 registry86/87
# 私有面与 machinery loader 同族，只登记 _bootstrap/
# machinery 链漏认假绿。importlib._bootstrap._new_module/
# ModuleSpec/spec_from_loader 按名造模块/spec 同族。
# 实跑 _frozen_importlib._gcd_import('json.decoder') 后
# sys.modules 有该模块。普通对象与变量参数不认。
for _fn in ("_gcd_import", "_find_and_load",
            "_find_and_load_unlocked", "_builtin_from_name",
            "_find_spec", "_resolve_name", "_new_module",
            "ModuleSpec", "spec_from_loader"):
    _ast_register([f"_frozen_importlib.{_fn}",
                   f"importlib._bootstrap.{_fn}"],
                  "module", 0, ("name",))
for _pre in ("importlib._bootstrap_external",
             "_frozen_importlib_external"):
    for _loader in ("SourceFileLoader", "ExtensionFileLoader",
                    "SourcelessFileLoader", "NamespaceLoader"):
        _ast_register([f"{_pre}.{_loader}"],
                      "module", 0, ("name", "fullname"))
# 模块属性别名链按名面（registry89）：zipimport 暴露
# _bootstrap/_bootstrap_external/_imp、importlib 暴露
# _imp、importlib.util 暴露 _imp、importlib.abc 暴露
# _bootstrap_external（实查 zipimport._bootstrap is
# _frozen_importlib），经这些别名链的 _gcd_import/外部
# loader 构造/_imp 按名探活与 registry88 frozen 链同一
# 本体，只登记 frozen/_bootstrap 链漏认假绿。实跑
# zipimport._bootstrap._gcd_import('json.decoder') 后
# sys.modules 有该模块。普通对象与变量参数不认。
for _fn in ("_gcd_import", "_find_and_load",
            "_find_and_load_unlocked", "_builtin_from_name",
            "_find_spec", "_resolve_name", "_new_module",
            "ModuleSpec", "spec_from_loader"):
    _ast_register([f"zipimport._bootstrap.{_fn}"],
                  "module", 0, ("name",))
for _pre in ("zipimport._bootstrap_external",
             "importlib.abc._bootstrap_external"):
    for _loader in ("SourceFileLoader", "ExtensionFileLoader",
                    "SourcelessFileLoader", "NamespaceLoader"):
        _ast_register([f"{_pre}.{_loader}"],
                      "module", 0, ("name", "fullname"))
for _pre in ("zipimport._imp", "importlib._imp",
             "importlib.util._imp"):
    for _fn in ("is_builtin", "is_frozen", "is_frozen_package",
                "find_frozen", "get_frozen_object", "init_frozen"):
        _ast_register([f"{_pre}.{_fn}"], "module", 0, ("name",))
_ast_register(["spec_from_file_location", "importlib.util.spec_from_file_location",
               "SourceFileLoader", "ExtensionFileLoader", "SourcelessFileLoader",
               "importlib.machinery.SourceFileLoader",
               "importlib.machinery.ExtensionFileLoader",
               "importlib.machinery.SourcelessFileLoader"], "module", 0, ("name",))
# spec 构造面（registry61）：spec_from_loader/ModuleSpec 按
# 模块名字面量造 spec，是 spec_from_file_location 的同族；
# _ctypes.dlopen 是 CDLL 的 C 层等价面按库名字面量加载。
_ast_register(["spec_from_loader", "importlib.util.spec_from_loader",
               "ModuleSpec", "importlib.machinery.ModuleSpec"],
              "module", 0, ("name",))
_ast_register(["_ctypes.dlopen"], "exe", 0, ("name",))
# pkgutil 遍历/NamespaceLoader 面（registry62）：walk_packages/
# iter_modules 的 prefix、NamespaceLoader 的 name 按包名字面量
# 引用，是 find_loader/spec 构造的同族，漏认假绿。
for _fn in ("walk_packages", "iter_modules"):
    _ast_register([f"pkgutil.{_fn}", f"_pkgutil.{_fn}"],
                  "module", 1, ("prefix",))
_ast_register(["NamespaceLoader", "importlib.machinery.NamespaceLoader"],
              "module", 0, ("name",))
# finder 类/旧加载器面（registry63）：BuiltinImporter 等
# finder 类 find_spec/find_module 按模块名字面量探活、
# pkgutil.ImpLoader 按名加载、zipimport.zipimporter 按归档名
# 加载，是 find_spec/spec 构造同族，漏认假绿。
for _finder in ("BuiltinImporter", "FrozenImporter", "PathFinder",
                "WindowsRegistryFinder"):
    for _fn in ("find_spec", "find_module"):
        _ast_register([f"{_finder}.{_fn}",
                       f"importlib.machinery.{_finder}.{_fn}"],
                      "module", 0, ("fullname",))
_ast_register(["ImpLoader", "pkgutil.ImpLoader", "_pkgutil.ImpLoader"],
              "module", 0, ("fullname",))
_ast_register(["zipimporter", "zipimport.zipimporter"],
              "exe", 0, ("path",))
# loader/finder 方法面（registry64）：FileFinder.find_spec、
# zipimporter 与 importlib.abc Loader 一族的方法按模块名
# 字面量加载/探活，是 finder 类/spec 构造同族，漏认假绿。
_ast_register(["FileFinder.find_spec",
               "importlib.machinery.FileFinder.find_spec"],
              "module", 0, ("fullname",))
for _fn in ("load_module", "find_spec", "get_code", "get_source",
            "is_package"):
    _ast_register([f"zipimporter.{_fn}", f"zipimport.zipimporter.{_fn}"],
                  "module", 0, ("fullname",))
for _loader in ("Loader", "InspectLoader", "SourceLoader",
                "ExecutionLoader", "FileLoader"):
    for _fn in ("load_module", "get_code", "get_source", "is_package"):
        _ast_register([f"{_loader}.{_fn}",
                       f"importlib.abc.{_loader}.{_fn}"],
                      "module", 0, ("fullname", "name"))
# resolve_name/loader 文件名面（registry65）：importlib.util.
# resolve_name 的 package 锚点定相对名根、Execution/Source/
# FileLoader 与 zipimporter 的 get_filename/get_resource_reader
# 按 fullname 查、ResourceLoader.load_module 按名加载，是
# find_spec/loader 方法同族，漏认假绿。签名 inspect 实查：
# resolve_name(name, package)、get_filename(fullname)（FileLoader
# name=None）、get_resource_reader(fullname/name=None)。
_ast_register(["resolve_name", "importlib.util.resolve_name"],
              "module", 0, ("name",))
for _loader in ("ExecutionLoader", "SourceLoader", "FileLoader"):
    _ast_register([f"{_loader}.get_filename",
                   f"importlib.abc.{_loader}.get_filename"],
                  "module", 0, ("fullname", "name"))
_ast_register(["FileLoader.get_resource_reader",
               "importlib.abc.FileLoader.get_resource_reader"],
              "module", 0, ("fullname", "name"))
for _fn in ("get_filename", "get_resource_reader"):
    _ast_register([f"zipimporter.{_fn}", f"zipimport.zipimporter.{_fn}"],
                  "module", 0, ("fullname",))
_ast_register(["ResourceLoader.load_module",
               "importlib.abc.ResourceLoader.load_module"],
              "module", 0, ("fullname",))
# EntryPoint 构造面（registry66）：importlib.metadata.
# EntryPoint(name, value, group) 的 value 与 pkg_resources.
# EntryPoint(name, module_name) 的第二参按模块名字面量引用、
# pkg_resources EntryPoint.parse("x = pkg:attr") 右侧是模块
# 名，是 load_entry_point 同族，漏认假绿。签名 inspect 实查：
# importlib.metadata EntryPoint(name, value, group)。
_ast_register(["EntryPoint", "importlib.metadata.EntryPoint",
               "metadata.EntryPoint", "_metadata.EntryPoint",
               "importlib_metadata.EntryPoint",
               "pkg_resources.EntryPoint", "_pkg_resources.EntryPoint"],
              "module", 1, ("value", "module_name"))
# pydoc 按名导入面（registry69）：pydoc.locate/safeimport
# 的 path 与 pydoc.resolve 的 thing 按点分名字面量真导入
# 模块，是 import_module/find_spec 同族，漏认假绿。签名
# inspect 实查：locate(path, forceload=0)、resolve(thing,
# forceload=0)、safeimport(path, forceload=0, cache={})。
_ast_register(["pydoc.locate", "pydoc.safeimport"],
              "module", 0, ("path",))
_ast_register(["pydoc.resolve"], "module", 0, ("thing",))
# pydoc 文档渲染按名导入面（registry74）：pydoc.render_doc/
# writedoc 的 thing 按点分名字面量经 locate 真导入模块，
# 是 pydoc.locate 同族，只登记 locate/resolve/safeimport
# 漏认假绿。签名 inspect 实查 render_doc(thing, ...)、
# writedoc(thing, forceload=0)；实跑 render_doc(
# 'json.decoder') 后 sys.modules 有该模块。
_ast_register(["pydoc.render_doc", "pydoc.writedoc"],
              "module", 0, ("thing",))
# pydoc help 按名导入面（registry75）：pydoc.help 的
# request 按点分名字面量经 Helper/locate 真导入模块，
# 是 pydoc.locate/render_doc 同族，只登记 locate/resolve/
# safeimport/render_doc/writedoc 漏认假绿。签名 inspect
# 实查 help(request=...)；实跑 pydoc.help(request=
# 'json.decoder') 后 sys.modules 有该模块。
_ast_register(["pydoc.help"], "module", 0, ("request",))
# 内置 help 按名导入面（registry79）：裸 help/builtins.help
# 的 request 按点分名字面量经 pydoc.Helper/locate 真导入
# 模块，是 pydoc.help 同族，只登记 pydoc.help 漏认假绿。
# 实跑 help('json.decoder') 与 help(request='json.decoder')
# 后 sys.modules 有该模块；签名 inspect 实查 (*args, **kwds)。
_ast_register(["help", "builtins.help", "__builtins__.help"],
              "module", 0, ("request",))
# pydoc doc/writedocs 按名导入面（registry76）：pydoc.doc
# 的 thing 经 render_doc/locate 真导入模块、pydoc.writedocs
# 的 pkgpath 是包名前缀字面量（walk_packages 前缀），是
# pydoc.locate/render_doc/help 同族，只登记 locate/resolve/
# safeimport/render_doc/writedoc/help 漏认假绿。签名 inspect
# 实查 doc(thing, ...)、writedocs(dir, pkgpath='')；实跑
# pydoc.doc('json.decoder') 后 sys.modules 有该模块。
_ast_register(["pydoc.doc"], "module", 0, ("thing",))
_ast_register(["pydoc.writedocs"], "module", 1, ("pkgpath",))
# mock.patch 按名导入面（registry77）：unittest.mock.patch
# 的 target 按点分名字面量经 _get_target/__import__ 真导入
# 目标模块，是 pydoc.locate/unittest 按名加载同族，只登记
# import 行漏认假绿。实跑 mock.patch(
# 'json.decoder.JSONDecoder.decode') 后 sys.modules 有
# json.decoder；patch.object/patch.dict 不按名导入不登记。
_ast_register(["patch", "mock.patch", "unittest.mock.patch"],
              "module", 0, ("target",))
# mock.patch.multiple 按名导入面（registry78）：patch.multiple
# 的 target 传字符串时经 _patch/_get_target 真导入目标模块，
# 是 mock.patch 同族，只登记 patch 本体漏认假绿。实跑
# patch.multiple('json.decoder', JSONDecoder=DEFAULT).start()
# 后 sys.modules 有 json.decoder；签名 inspect 实查
# multiple(target, spec=None, ...)。
_ast_register(["patch.multiple", "mock.patch.multiple",
               "unittest.mock.patch.multiple"],
              "module", 0, ("target",))
# doctest 按名导入面（registry73）：doctest.DocTestSuite
# 的 module 参传字符串时内部 __import__ 该模块，是
# unittest 按名加载/pydoc.locate 同族，漏认假绿。签名
# inspect 实查 DocTestSuite(module=None, ...)。
_ast_register(["DocTestSuite", "doctest.DocTestSuite"],
              "module", 0, ("module",))
# 具体 machinery loader 方法面（registry70）：Builtin/Frozen/
# Namespace/SourceFile/ExtensionFile/SourcelessFile loader 的
# get_code/get_source/is_package/load_module 与文件 loader 的
# get_filename/get_resource_reader 按 fullname/name 字面量
# 加载/探活，是 finder 类 find_spec 与 abc loader 方法同族，
# 只登记构造/find_spec 漏认假绿。签名 inspect 实查：
# get_code(fullname)、load_module(name=None)（文件 loader）、
# get_filename(name=None)。
for _loader in ("BuiltinImporter", "FrozenImporter", "NamespaceLoader",
                "SourceFileLoader", "ExtensionFileLoader",
                "SourcelessFileLoader"):
    for _fn in ("get_code", "get_source", "is_package", "load_module"):
        _ast_register([f"{_loader}.{_fn}",
                       f"importlib.machinery.{_loader}.{_fn}"],
                      "module", 0, ("fullname", "name"))
for _loader in ("SourceFileLoader", "ExtensionFileLoader",
                "SourcelessFileLoader"):
    for _fn in ("get_filename", "get_resource_reader"):
        _ast_register([f"{_loader}.{_fn}",
                       f"importlib.machinery.{_loader}.{_fn}"],
                      "module", 0, ("fullname", "name"))
_ast_register(["pkgutil.find_loader", "_pkgutil.find_loader"], "module", 0, ("fullname",))
_ast_register(["pkgutil.get_loader", "_pkgutil.get_loader"], "module", 0, ("module_or_name",))
_ast_register(["pkgutil.resolve_name", "_pkgutil.resolve_name"], "module", 0, ("name",))
_ast_register(["pkgutil.get_data", "_pkgutil.get_data"], "module", 0, ("package",))
_ast_register(["resources.files", "importlib.resources.files",
               "importlib_resources.files"], "module", 0, ("anchor", "package"))
for _fn in ("path", "read_text", "read_binary", "open_text", "open_binary",
            "is_resource", "contents"):
    _ast_register([f"resources.{_fn}", f"importlib.resources.{_fn}",
                   f"importlib_resources.{_fn}"],
                  "module", 0, ("anchor", "package"))
for _pre in ("metadata", "_metadata", "importlib.metadata",
             "importlib_metadata"):
    for _fn in ("version", "distribution", "requires", "files", "metadata"):
        _ast_register([f"{_pre}.{_fn}"], "dist", 0, ("distribution_name",))
    _ast_register([f"{_pre}.Distribution.from_name"], "dist", 0, ("name",))
    _ast_register([f"{_pre}.distributions", f"{_pre}.Distribution.discover"],
                  "dist", None, ("name",))
for _pre in ("pkg_resources", "_pkg_resources"):
    _ast_register([f"{_pre}.get_distribution"], "dist", 0, ("dist",))
    _ast_register([f"{_pre}.require"], "dist", 0, ("requirements",))
    _ast_register([f"{_pre}.load_entry_point", f"{_pre}.get_entry_info"],
                  "dist", 0, ("dist",))
_ast_register(["Requirement", "pkg_resources.Requirement",
               "_pkg_resources.Requirement",
               "packaging.requirements.Requirement"],
              "dist", 0, ("requirement_string",))
# Requirement.parse 按发行名面（registry91）：
# pkg_resources.Requirement.parse(s) 是 Requirement(s)
# 构造的类方法等价面、parse_requirements(strs) 按发行名
# 字面量列表批量解析，是 Requirement 构造/get_distribution
# 同族，只登记构造漏认假绿。签名 inspect 实查 parse(s)、
# parse_requirements(strs)；实跑 parse('probepkg>=1') 与
# parse_requirements(['secondpkg']) 均得 Requirement。
# 裸 parse_requirements 是自家函数名不认，普通对象与
# 变量参数不认。
_ast_register(["Requirement.parse", "pkg_resources.Requirement.parse",
               "_pkg_resources.Requirement.parse"],
              "dist", 0, ("s",))
_ast_register(["shutil.which", "_shutil.which"], "exe", 0, ("cmd",))
_ast_register(["find_library", "ctypes.util.find_library"], "exe", 0, ("name",))
for _fn in ("CDLL", "WinDLL", "PyDLL", "OleDLL"):
    _ast_register([_fn, f"ctypes.{_fn}"], "exe", 0, ("name",))
for _loader in ("cdll", "windll", "pydll", "oledll"):
    _ast_register([f"{_loader}.LoadLibrary",
                   f"ctypes.{_loader}.LoadLibrary"], "exe", 0, ("name",))
for _pre in ("subprocess", "_subprocess"):
    for _fn in ("run", "Popen", "call", "check_output", "check_call"):
        _ast_register([f"{_pre}.{_fn}"], "argv", 0, ("args",))
    for _fn in ("getoutput", "getstatusoutput"):
        _ast_register([f"{_pre}.{_fn}"], "cmd", 0, ("cmd",))
for _pre in ("os", "_os"):
    _ast_register([f"{_pre}.system"], "cmd", 0, ("command",))
    _ast_register([f"{_pre}.popen"], "cmd", 0, ("cmd",))
    _ast_register([f"{_pre}.startfile"], "exe", 0, ("filepath", "path"))
    _ast_register([f"{_pre}.posix_spawn", f"{_pre}.posix_spawnp"],
                  "exe", 0, ("path",))
# 旧等价面（registry59）：pty.spawn/distutils.spawn 是
# subprocess/shutil.which 的前身、get_entry_map 按发行名查、
# extend_path/declare_namespace 按包名声明，同族漏认假绿。
_ast_register(["pty.spawn"], "argv", 0, ("argv",))
for _pre in ("distutils.spawn", "setuptools._distutils.spawn", "spawn"):
    _ast_register([f"{_pre}.find_executable"], "exe", 0, ("executable",))
    _ast_register([f"{_pre}.spawn"], "argv", 0, ("cmd",))
_ast_register(["pkg_resources.get_entry_map",
               "_pkg_resources.get_entry_map"], "dist", 0, ("dist",))
# pkg_resources provider/脚本按名面（registry90）：
# get_provider(moduleOrReq) 传模块名字面量真导入该包取
# provider、run_script/run_main(requires, script_name)
# 按发行名字面量定位发行版跑其脚本，是 get_distribution/
# load_entry_point/resource_* 同族，只登记那几面漏认假绿。
# 签名 inspect 实查 get_provider(moduleOrReq)、
# run_script(requires, script_name)、run_main(requires,
# script_name)；实跑 get_provider('xml.etree') 后
# sys.modules 有该模块。普通对象与变量参数不认。
for _pre in ("pkg_resources", "_pkg_resources"):
    _ast_register([f"{_pre}.get_provider"],
                  "module", 0, ("moduleOrReq",))
    _ast_register([f"{_pre}.run_script", f"{_pre}.run_main"],
                  "dist", 0, ("requires",))
_ast_register(["pkgutil.extend_path", "_pkgutil.extend_path"],
              "module", 1, ("name",))
_ast_register(["pkg_resources.declare_namespace",
               "_pkg_resources.declare_namespace"],
              "module", 0, ("packageName",))
# py3 前旧等价面（registry60）：imp.* 是 importlib 前身按
# 模块名加载、commands/popen2/os.popen2-4 是 subprocess 前身
# 按命令字面量跑工具，同族漏认假绿。
for _fn in ("load_module", "find_module", "load_source",
            "load_compiled", "load_dynamic", "load_package",
            "new_module"):
    _ast_register([f"imp.{_fn}", f"_imp.{_fn}"], "module", 0, ("name",))
# imp frozen/builtin 按名面（registry71）：_imp/imp 的
# is_builtin/is_frozen/is_frozen_package/find_frozen/
# get_frozen_object/init_frozen/init_builtin 按模块名字面量
# 探活/初始化，是 imp.load_* 与 find_spec 同族，只登记
# load_* 漏认假绿。签名 inspect 实查 _imp 六函数 (name, /)
# 位置参（init_builtin 为 imp 旧面）。
for _fn in ("is_builtin", "is_frozen", "is_frozen_package",
            "find_frozen", "get_frozen_object", "init_frozen",
            "init_builtin"):
    _ast_register([f"imp.{_fn}", f"_imp.{_fn}"], "module", 0, ("name",))
for _fn in ("getoutput", "getstatusoutput"):
    _ast_register([f"commands.{_fn}"], "cmd", 0, ("cmd",))
for _fn in ("popen2", "popen3", "popen4", "Popen3", "Popen4"):
    _ast_register([f"popen2.{_fn}"], "cmd", 0, ("cmd",))
for _pre in ("os", "_os"):
    for _fn in ("popen2", "popen3", "popen4"):
        _ast_register([f"{_pre}.{_fn}"], "cmd", 0, ("cmd",))
_ast_register(["multiprocessing.set_executable"], "exe", 0, ("executable",))
_ast_register(["multiprocessing.spawn.set_executable"], "exe", 0, ("exe",))
for _pre in ("asyncio", "_asyncio"):
    _ast_register([f"{_pre}.create_subprocess_exec"], "exe", 0, ("program",))
    _ast_register([f"{_pre}.create_subprocess_shell"], "cmd", 0, ("cmd",))


def _ast_chain(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _ast_root(value, kind):
    if kind == "cmd":
        value = value.strip().split()[0] if value.strip() else ""
    if kind in ("exe", "cmd"):
        value = re.split(r"[\\/]", value)[-1]
        value = value.split(".")[0].replace("-", "_").lower()
    elif kind == "dist":
        m = re.match(r"[A-Za-z_][\w.-]*", value)
        value = (m.group(0) if m else "").replace("-", "_").split(".")[0].lower()
    else:
        m = re.match(r"[A-Za-z_]\w*", value)
        value = m.group(0) if m else ""
    return value or None


def _roots_from_ast(text):
    """AST 提取 import 与表内调用的字面量根名；解析失败返回空集。"""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call):
            chain = _ast_chain(node.func)
            spec = _AST_CALLS.get(chain) if chain else None
            if spec is None and chain and chain.startswith(
                    ("pkg_resources.resource_", "_pkg_resources.resource_")):
                spec = ("module", 0, ("package", "package_or_requirement"))
            if spec is None and chain and re.fullmatch(
                    r"_?os\.(exec[lvpe]*|spawn[lvpe]*)", chain):
                spec = ("exe", 1 if ".spawn" in chain else 0, ("path",))
            # EntryPoint.parse("x = pkg:attr") 的模块名在等号
            # 右侧，表内 arg0 归一会误认入口名，单独提取。
            if spec is None and chain in (
                    "EntryPoint.parse", "pkg_resources.EntryPoint.parse",
                    "_pkg_resources.EntryPoint.parse"):
                if node.args and isinstance(node.args[0], ast.Constant) \
                        and isinstance(node.args[0].value, str):
                    m = re.search(r"=\s*([A-Za-z_]\w*)", node.args[0].value)
                    if m:
                        roots.add(m.group(1))
                continue
            # unittest 按名加载面（registry72）：TestLoader.
            # loadTestsFromName/loadTestsFromNames 与 unittest.
            # main/TestProgram 的 module/defaultTest 按点分名
            # 字面量真导入模块，是 runpy.run_module/pydoc.locate
            # 同族，漏认假绿。签名 inspect 实查见元护栏注释；
            # 普通对象同名方法与变量参数不认。
            if spec is None and chain in (
                    "TestLoader.loadTestsFromName",
                    "unittest.TestLoader.loadTestsFromName",
                    "unittest.loader.TestLoader.loadTestsFromName",
                    "TestLoader.loadTestsFromNames",
                    "unittest.TestLoader.loadTestsFromNames",
                    "unittest.loader.TestLoader.loadTestsFromNames",
                    "unittest.main", "TestProgram",
                    "unittest.TestProgram",
                    "unittest.main.TestProgram"):
                if chain.endswith("loadTestsFromName"):
                    name_nodes = list(node.args[:1]) or [
                        kw.value for kw in node.keywords
                        if kw.arg == "name"]
                elif chain.endswith("loadTestsFromNames"):
                    seq = node.args[0] if node.args else next(
                        (kw.value for kw in node.keywords
                         if kw.arg == "names"), None)
                    name_nodes = list(seq.elts) if isinstance(
                        seq, (ast.List, ast.Tuple)) else []
                else:
                    name_nodes = list(node.args[:2]) + [
                        kw.value for kw in node.keywords
                        if kw.arg in ("module", "defaultTest")]
                for name_node in name_nodes:
                    if isinstance(name_node, ast.Constant) and isinstance(
                            name_node.value, str):
                        root = _ast_root(name_node.value, "module")
                        if root:
                            roots.add(root)
                continue
            # parse_requirements 列表形（registry91）：
            # pkg_resources.parse_requirements(strs) 的 strs
            # 是发行名字面量列表/元组，逐项提取；裸名是自家
            # 函数不认，单字符串形是误用（逐字迭代）不认。
            if spec is None and chain in (
                    "pkg_resources.parse_requirements",
                    "_pkg_resources.parse_requirements"):
                seq = node.args[0] if node.args else next(
                    (kw.value for kw in node.keywords
                     if kw.arg == "strs"), None)
                if isinstance(seq, (ast.List, ast.Tuple)):
                    for elt in seq.elts:
                        if isinstance(elt, ast.Constant) and isinstance(
                                elt.value, str):
                            root = _ast_root(elt.value, "dist")
                            if root:
                                roots.add(root)
                continue
            # exec/eval/compile/codeop.compile_command 的代码
            # 字面量里写的 import 是真引用（与 "-c" 内联同族，
            # registry67/68）：递归提取内层代码的根名，变量代码
            # 与普通对象不认。eval 靠嵌套 exec 进模块，builtins.
            # 前缀形与裸名等价；source= 关键字形只有 compile 与
            # codeop.compile_command 有（eval/exec 签名无关键字）。
            # runner 字符串代码面（registry80）：timeit 的
            # stmt/setup、cProfile/profile/pdb 的 statement、
            # Trace.run 的 cmd 字面量真执行，是 exec/compile
            # 内联同族，只认 exec/eval/compile 漏认假绿。签名
            # inspect 实查 timeit(stmt, setup)、run(statement)、
            # Trace.run(cmd)；实跑 setup/statement import 后
            # sys.modules 有该模块。普通对象与变量代码不认。
            # 调试/剖析/交互解释器实例方法面（registry81）：
            # bdb.Bdb.run/runeval/runctx、pdb.Pdb.run、
            # profile/cProfile.Profile.run 的 cmd/expr 与
            # code.InteractiveInterpreter.runsource、
            # InteractiveConsole.push/runsource 的 source/line
            # 字面量真执行，是 runner 字符串代码同族，只登记
            # 模块级 pdb.run/profile.run 漏认假绿。签名 inspect
            # 实查 Bdb.run(cmd)、Profile.run(cmd)、
            # runsource(source)、push(line)；实跑四形 import
            # 后 sys.modules 有该模块。类限定形代码在第二参。
            # runctx 余面（registry82）：cProfile/profile 模块级
            # runctx 的 statement、Profile/Trace/Pdb 类限定
            # runctx 的 cmd 字面量真执行，是 runner 字符串代码
            # 同族，只登记 run/runeval 与 Bdb.runctx 漏认假绿。
            # 签名 inspect 实查 runctx(statement, globals,
            # locals)、Profile.runctx(cmd, ...)、Trace.runctx
            # (cmd, ...)、Pdb.runctx 继承 Bdb.runctx(cmd, ...)；
            # 实跑 cProfile.runctx/Trace.runctx import 后
            # sys.modules 有该模块。普通对象与变量代码不认。
            if spec is None and chain in (
                    "exec", "eval", "compile",
                    "builtins.exec", "builtins.eval",
                    "builtins.compile", "__builtins__.exec",
                    "__builtins__.eval", "__builtins__.compile",
                    "codeop.compile_command",
                    "_codeop.compile_command",
                    "code.compile_command",
                    "timeit.timeit", "timeit.repeat", "timeit.Timer",
                    "cProfile.run", "profile.run",
                    "cProfile.runctx", "profile.runctx",
                    "pdb.run", "pdb.runeval",
                    "Trace.run", "trace.Trace.run",
                    "Trace.runctx", "trace.Trace.runctx",
                    "Bdb.run", "bdb.Bdb.run", "Bdb.runeval",
                    "bdb.Bdb.runeval", "Bdb.runctx", "bdb.Bdb.runctx",
                    "Pdb.run", "pdb.Pdb.run", "Pdb.runeval",
                    "pdb.Pdb.runeval", "Pdb.runctx", "pdb.Pdb.runctx",
                    "Profile.run", "profile.Profile.run",
                    "cProfile.Profile.run",
                    "Profile.runctx", "profile.Profile.runctx",
                    "cProfile.Profile.runctx",
                    "InteractiveInterpreter.runsource",
                    "code.InteractiveInterpreter.runsource",
                    "InteractiveConsole.runsource",
                    "code.InteractiveConsole.runsource",
                    "InteractiveConsole.push",
                    "code.InteractiveConsole.push"):
                if chain.startswith("timeit."):
                    code_args = list(node.args[:2]) + [
                        kw.value for kw in node.keywords
                        if kw.arg in ("stmt", "setup")]
                elif chain in ("Trace.run", "trace.Trace.run",
                               "Trace.runctx", "trace.Trace.runctx") or (
                        "." in chain and chain.split(".")[-2] in (
                            "Bdb", "Pdb", "Profile",
                            "InteractiveInterpreter",
                            "InteractiveConsole")):
                    code_args = list(node.args[1:2]) + [
                        kw.value for kw in node.keywords
                        if kw.arg in ("cmd", "expr", "source", "line")]
                else:
                    code_args = list(node.args[:1])
                    if not code_args and chain.endswith(
                            ("compile", "compile_command")):
                        code_args = [kw.value for kw in node.keywords
                                     if kw.arg == "source"]
                    if not code_args:
                        code_args = [kw.value for kw in node.keywords
                                     if kw.arg == "statement"]
                for code_arg in code_args:
                    if isinstance(code_arg, ast.Constant) and isinstance(
                            code_arg.value, str):
                        roots |= _roots_from_ast(code_arg.value)
                continue
            if spec is None:
                continue
            kind, arg_index, kwargs = spec
            arg = None
            if arg_index is not None and len(node.args) > arg_index:
                arg = node.args[arg_index]
            else:
                for kw in node.keywords:
                    if kw.arg in kwargs:
                        arg = kw.value
                        break
            # subprocess 的 executable= 覆盖 argv0 真正决定跑哪个
            # 程序，与 args 同批提取，漏认会假绿。
            if chain and re.fullmatch(
                    r"_?subprocess\.(run|Popen|call|check_output|check_call)",
                    chain):
                for kw in node.keywords:
                    if kw.arg == "executable" and isinstance(
                            kw.value, ast.Constant) and isinstance(
                            kw.value.value, str):
                        root = _ast_root(kw.value.value, "exe")
                        if root:
                            roots.add(root)
            # import_module/find_spec 的 package 是相对导入锚点
            # 包名字面量（位置第二参或 package=，registry84：
            # 此前只认 package=，位置形漏认），与 name 同批
            # 提取，漏认会假绿。签名 inspect 实查两者
            # (name, package=None)；实跑 import_module(
            # '.decoder', 'json') 后 sys.modules 有 json.decoder。
            if chain in ("import_module", "_import_module",
                         "importlib.import_module",
                         "find_spec", "_find_spec",
                         "importlib.util.find_spec"):
                pkg_nodes = list(node.args[1:2]) + [
                    kw.value for kw in node.keywords
                    if kw.arg == "package"]
                for pkg_node in pkg_nodes:
                    if isinstance(pkg_node, ast.Constant) and isinstance(
                            pkg_node.value, str):
                        root = _ast_root(pkg_node.value, "module")
                        if root:
                            roots.add(root)
            # resolve_name 的 package 是相对名锚点包名字面量
            # （位置第二参或 package=），与 name 同批提取。
            if chain in ("resolve_name", "importlib.util.resolve_name",
                         "_gcd_import",
                         "importlib._bootstrap._gcd_import",
                         "_bootstrap._gcd_import",
                         "importlib._bootstrap._resolve_name",
                         "_bootstrap._resolve_name",
                         "_frozen_importlib._gcd_import",
                         "_frozen_importlib._resolve_name",
                         "zipimport._bootstrap._gcd_import",
                         "zipimport._bootstrap._resolve_name"):
                pkg_arg = node.args[1] if len(node.args) > 1 else None
                if pkg_arg is None:
                    for kw in node.keywords:
                        if kw.arg == "package":
                            pkg_arg = kw.value
                            break
                if isinstance(pkg_arg, ast.Constant) and isinstance(
                        pkg_arg.value, str):
                    root = _ast_root(pkg_arg.value, "module")
                    if root:
                        roots.add(root)
            if arg is None:
                continue
            if kind == "argv" and isinstance(arg, (ast.List, ast.Tuple)):
                if arg.elts and isinstance(arg.elts[0], ast.Constant) and isinstance(arg.elts[0].value, str):
                    root = _ast_root(arg.elts[0].value, "exe")
                    if root:
                        roots.add(root)
            elif isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                root = _ast_root(arg.value, "cmd" if kind == "argv" else kind)
                if root:
                    roots.add(root)
    return roots


_USED_ENUM = {"yes", "partial", "guarded", "no"}


def _roots_from_text(text):
    """从一段源码里提取被导入的顶层模块名（含受保护与动态导入）。"""
    roots = set()
    for line in text.splitlines():
        # 分号与冒号后的一行式导入同样是真引用：
        # ``import csv; import hashlib`` / ``try: import json`` /
        # ``if True: from os import path`` 只认行首会漏掉后半截，
        # used: no 若只被这样引用会假绿。
        for segment in line.split(";"):
            stripped = segment.strip()
            if not stripped.startswith(("import ", "from ")) and ": " in stripped:
                tail = stripped.rsplit(": ", 1)[-1]
                if tail.startswith(("import ", "from ")):
                    stripped = tail
            m = _IMPORT_RE.match(stripped)
            if not m:
                continue
            roots.add(m.group(1).split(".")[0])
            # 逗号 import 的第二及以后模块同样是真引用：
            # ``import csv, hashlib`` 只抓第一个会让只被逗号引用的
            # used: no 组件假绿。
            if stripped.startswith("import "):
                for part in stripped[len("import ") :].split(","):
                    name = part.strip().split()[0] if part.strip() else ""
                    if re.fullmatch(r"[A-Za-z_][\w.]*", name):
                        roots.add(name.split(".")[0])
    for m in _DYNAMIC_IMPORT_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _MODULE_RUN_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _SYS_MODULES_RE.finditer(text):
        roots.add((m.group(1) or m.group(2)).split(".")[0])
    for m in _METADATA_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _INLINE_CODE_RE.finditer(text):
        for im in _INLINE_IMPORT_RE.finditer(m.group(1)):
            roots.add(im.group(1).split(".")[0])
    for m in _RUNPY_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _WHICH_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _SPEC_FROM_FILE_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _CTYPES_DLL_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _CTYPES_ATTR_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").lower())
    for m in _SUBPROCESS_ARGV0_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _SUBPROCESS_STR_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _OS_SYSTEM_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _OS_EXEC_RE.finditer(text):
        name = m.group(1) or m.group(2)
        roots.add(name.split(".")[0].replace("-", "_").lower())
    for m in _ASYNCIO_SUBPROCESS_RE.finditer(text):
        name = m.group(1) or m.group(2)
        roots.add(name.split(".")[0].replace("-", "_").lower())
    for m in _OS_STARTFILE_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _OS_POSIX_SPAWN_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _FIND_LIBRARY_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    for m in _PACKAGE_DATA_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _LOADER_CLASS_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _PKGUTIL_LOADER_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _PKG_RESOURCES_DIST_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _PKGUTIL_RESOLVE_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _METADATA_DIST_FROM_NAME_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _PKG_RESOURCES_ENTRY_POINT_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _METADATA_DISTRIBUTIONS_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _METADATA_KWARG_RE.finditer(text):
        roots.add(m.group(1).replace("-", "_").split(".")[0].lower())
    for m in _DYNAMIC_IMPORT_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _RUNPY_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _SPEC_LOADER_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _PKGUTIL_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _DUNDER_IMPORT_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0])
    for m in _WHICH_KWARG_RE.finditer(text):
        roots.add(m.group(1).split(".")[0].replace("-", "_").lower())
    roots |= _roots_from_ast(text)
    return roots


def _src_import_roots():
    """返回 src/ 下所有被导入的顶层模块名（含 try 块内的受保护导入）。"""
    roots = set()
    for path in _SRC.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace")
        roots |= _roots_from_text(text)
    return roots


def _registry():
    assert _REGISTRY.is_file(), f"登记册缺失：{_REGISTRY}"
    return yaml.safe_load(_REGISTRY.read_text(encoding="utf-8"))


def _components():
    return _registry().get("components", [])


def _used_no_entries():
    """used=no 全集：components + non_python_components 两截都要算。

    总数口径含 non_python 那一截（不钉死计数，登记册逐批增减）；
    零引用断言若只扫 components，pyobjc/qtpy/tomlkit 等 13 项被真引用也假绿。
    """
    data = _registry()
    return [
        comp
        for section in ("components", "non_python_components")
        for comp in data.get(section, [])
        if str(comp.get("used", "")).lower() == "no"
    ]


def _used_no_import_names():
    return {
        (comp.get("import_name") or comp["name"]).split(".")[0]
        for comp in _used_no_entries()
    }


def test_used_no_components_are_really_unreferenced():
    """`used: no` 的组件必须真的零引用，否则就是受保护导入被漏算。"""
    imports = _src_import_roots()
    offenders = []
    for comp in _used_no_entries():
        mod = (comp.get("import_name") or comp["name"]).split(".")[0]
        if mod in imports:
            offenders.append(f"{comp['name']} (import {mod})")
    assert not offenders, (
        "登记册把以下组件标为 `used: no`，但 src/ 里确有导入（大概率是写在 "
        f"try/except 里的受保护导入被漏算）：{offenders}。请改为 guarded / partial / yes。"
    )


def test_used_values_are_from_the_documented_enum():
    bad = {
        comp["name"]: comp.get("used")
        for comp in _components()
        if str(comp.get("used", "")).lower() not in _USED_ENUM
    }
    assert not bad, f"used 取值不在文档化枚举 {sorted(_USED_ENUM)} 内：{bad}"


def test_scanner_detects_guarded_imports():
    """元护栏：证明扫描器不是空转 —— 它必须能看见 ``try`` 块内的受保护导入。

    若这条挂了，说明 ``_src_import_roots`` 退化成了「只认顶层 import」，
    那么上面那条 ``used: no`` 断言就会变成永远通过的**假护栏** —— 这正是
    2026-09-13 初版把 mem0 / langgraph 误判为「零引用」的同款错误。
    """
    roots = _src_import_roots()
    assert "langgraph" in roots, "langgraph status 单出口 find_spec 探针须被扫描器看见（batch19）"
    assert "mem0" in roots, "扫描器看不到 src/knowledge/memory.py 里的受保护导入"
    # langfuse 旧遗留包 2026-12-17 删除后，2026-12-30 观测堆以
    # src/common/langfuse_status.py 单出口重新接入（登记 used: yes），
    # 扫描器必须看见其 __import__ 探针。
    assert "langfuse" in roots, "扫描器看不到 langfuse_status 的受保护导入"
    assert "phoenix" not in roots, "phoenix guarded import 随遗留包删除，src/ 不应再有其导入"
    assert "win32api" in roots, "扫描器看不到 win32api 的受保护/动态导入"


def test_scanner_covers_non_python_used_no():
    """元护栏：used=no 总数含 non_python_components 那一截（13 项），
    零引用断言若只扫 components，那 13 项被引用也假绿。"""
    names = _used_no_import_names()
    # tomlkit 2026-12-30 已真接入（src/common/toml_edit.py，登记
    # used: yes），不再是 used=no 示例；qtpy/objc 仍在 non_python
    # used=no 截内，证明该截仍被扫到。
    assert {"qtpy", "objc"} <= names
    assert "tomlkit" not in names


def test_scanner_detects_dynamic_imports():
    """元护栏：动态导入同样是真引用。

    只扫 import/from 行会漏掉 ``importlib.import_module("win32api")``
    （src/desktop/tray.py）这类引用；某个 ``used: no`` 组件若只被
    动态引用，上面那条零引用断言就会假绿。用合成文本钉死扫描器
    必须认 import_module / __import__ 的字符串字面量。
    """
    text = (
        'importlib.import_module("dynpkg.sub")\n'
        "__import__('otherpkg')\n"
        'x = "not_a_module"\n'
    )
    assert _roots_from_text(text) == {"dynpkg", "otherpkg"}


def test_scanner_detects_comma_imports():
    """元护栏：``import a, b`` 的 b 同样是真引用。

    只抓行首第一个模块时，某个 ``used: no`` 组件若只作为逗号
    import 的第二及以后项被引用，零引用断言就会假绿。
    """
    text = "import csv, hashlib as h, json.decoder\nfrom os import path\n"
    assert _roots_from_text(text) == {"csv", "hashlib", "json", "os"}


def test_scanner_detects_semicolon_and_colon_imports():
    """元护栏：分号/冒号后的一行式导入同样是真引用。

    ``import csv; import hashlib``、``try: import json``、
    ``if True: from os import path`` 只认行首 import 时后半截
    全漏，used: no 若只被这样引用，零引用断言就会假绿。
    """
    text = (
        "import csv; import hashlib\n"
        "try: import json\n"
        "except ImportError: pass\n"
        "if True: from os import path\n"
    )
    assert _roots_from_text(text) == {"csv", "hashlib", "json", "os"}


def test_scanner_detects_find_spec_probes():
    """元护栏：find_spec("...") 探针同样是真引用。

    可选依赖常用 ``importlib.util.find_spec("pkg")`` 探活后才导入；
    某个 ``used: no`` 组件若只被这样探到，零引用断言就会假绿。
    合成文本钉死扫描器必须认 find_spec 的字符串字面量，且不误认
    方法定义 ``def find_spec(self, ...)``。
    """
    text = (
        'importlib.util.find_spec("probepkg.sub")\n'
        "find_spec('barepkg')\n"
        "def find_spec(self, fullname): pass\n"
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_module_run_references():
    """元护栏：``python -m pkg`` 子进程引用同样是真引用。

    ``[sys.executable, "-m", "graphify"]``（src/ai/code_graph.py）
    不写 import 行；某个 ``used: no`` 组件若只被这样跑，零引用
    断言就会假绿。合成文本钉死扫描器必须认 ``"-m"`` 后紧跟的
    模块名字面量，且不误认 docker 内存参数 ``"-m", str(limit)``
    与 perl 选项集 ``"-m", "-x"``。
    """
    text = (
        'cmd = [sys.executable, "-m", "probepkg.sub"]\n'
        "cmd2 = (sys.executable, '-m', 'barepkg')\n"
        'docker = ["-m", str(memory_limit)]\n'
        'perl_opts = {"-m", "-x"}\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_sys_modules_lookups():
    """元护栏：``sys.modules["pkg"]`` 字面量查表同样是真引用。

    ``sys.modules["sherpa_onnx"]``（src/voice/sherpa_probe.py）不写
    import 行；某个 ``used: no`` 组件若只被这样查表，零引用断言就会
    假绿。合成文本钉死扫描器必须认字面量下标，且不误认变量下标
    ``sys.modules[name]`` 与普通 dict 查表 ``cache["pkg"]``。
    """
    text = (
        'x = sys.modules["probepkg.sub"] is not None\n'
        "y = sys.modules['barepkg']\n"
        "z = sys.modules[name]\n"
        'w = cache["not_a_module"]\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_sys_modules_get_lookups():
    """元护栏：``sys.modules.get("pkg")`` 查表同样是真引用。

    ``sys.modules.get("plugins")``（src/kernels/plugin/__init__.py）
    不写 import 行；扫描器只认下标形态时，某个 ``used: no`` 组件
    若只被 .get 查表，零引用断言就会假绿。合成文本钉死扫描器
    必须认 .get 字面量，且不误认变量参数 ``sys.modules.get(name)``
    与普通 dict 的 ``cache.get("pkg")``。
    """
    text = (
        'x = sys.modules.get("probepkg.sub")\n'
        "y = sys.modules.get('barepkg', None)\n"
        "z = sys.modules.get(name)\n"
        'w = cache.get("not_a_module")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_metadata_version_probes():
    """元护栏：``metadata.version("dist")`` 探针同样是真引用。

    ``metadata.version("headroom-ai")``（src/ai/context_compression.py）、
    ``_metadata.version("tantivy")``（src/common/fulltext_search.py）
    不写 import 行；扫描器只认 import 形态时，某个 ``used: no`` 组件
    若只被这样探活，零引用断言就会假绿。合成文本钉死扫描器必须认
    metadata 前缀的 version/distribution 字面量（连字符归一为
    下划线），且不误认变量参数与普通对象 ``cache.version("pkg")``。
    """
    text = (
        'v = metadata.version("probepkg")\n'
        "w = _metadata.distribution('bare-pkg')\n"
        "x = metadata.version(name)\n"
        'y = cache.version("not_a_module")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_pkg"}


def test_scanner_detects_metadata_dist_name_lookups():
    """元护栏：metadata 同族按发行名查同样是真引用。

    ``metadata.requires("dist")`` / ``metadata.files("dist")`` /
    ``metadata.metadata("dist")`` 与 version/distribution 同族，
    都按发行名探活；扫描器只认后两者时，某个 ``used: no`` 组件
    若只被这样查依赖/文件清单，零引用断言就会假绿。合成文本钉死
    扫描器必须认这三形（连字符归一为下划线），且不误认变量参数、
    普通对象同名方法与按 group 查的 entry_points。
    """
    text = (
        'a = metadata.requires("probepkg")\n'
        "b = _metadata.files('bare-pkg')\n"
        'c = importlib.metadata.metadata("thirdpkg")\n'
        "d = metadata.requires(name)\n"
        'e = cache.files("not_a_module")\n'
        'f = metadata.entry_points(group="console_scripts")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_pkg", "thirdpkg"}


def test_scanner_detects_sys_modules_membership():
    """元护栏：``"pkg" in sys.modules`` 成员查表同样是真引用。

    ``"sherpa_onnx" in sys.modules``（src/voice/sherpa_probe.py）、
    ``"faster_whisper" in sys.modules``（src/voice/stt.py）不写
    import 行；扫描器只认下标/.get 形态时，某个 ``used: no`` 组件
    若只被成员查表，零引用断言就会假绿。合成文本钉死扫描器必须认
    in / not in 字面量，且不误认变量成员 ``name in sys.modules``
    与普通容器成员 ``"pkg" in cache``。
    """
    text = (
        'a = "probepkg.sub" in sys.modules\n'
        "b = 'barepkg' not in sys.modules\n"
        "c = name in sys.modules\n"
        'd = "not_a_module" in cache\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_inline_code_imports():
    """元护栏：``[python, "-c", "import pkg"]`` 内联探活同样是真引用。

    src/selfupgrade/install.py 用 ``"-c", "import playwright"`` 探活，
    不写 import 行；扫描器只认 import 行时，某个 ``used: no`` 组件
    若只被这样探活，零引用断言就会假绿。合成文本钉死扫描器必须认
    ``"-c"`` 代码字面量里的 import/from，且不误认变量代码、
    无 import 的内联代码与裸字符串里的 import 字样。
    """
    text = (
        'a = [python, "-c", "import probepkg.sub"]\n'
        "b = [python, '-c', 'from barepkg import thing']\n"
        'c = [python, "-c", code_var]\n'
        'd = [python, "-c", "print(1)"]\n'
        'e = "import not_a_module"\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_runpy_run_module():
    """元护栏：``runpy.run_module("pkg")`` 同样是真引用。

    src/desktop/service.py 以 ``runpy.run_module('src.desktop._runner')``
    拉起桌面 runner，不写 import 行；扫描器只认 import 行时，某个
    ``used: no`` 组件若只被这样跑，零引用断言就会假绿。合成文本
    钉死扫描器必须认 runpy 字面量模块名，且不误认变量参数、
    普通对象同名方法与 run_path 文件路径。
    """
    text = (
        'a = runpy.run_module("probepkg.sub", run_name="__main__")\n'
        "b = runpy.run_module('barepkg')\n"
        "c = runpy.run_module(name)\n"
        'd = runner.run_module("not_a_module")\n'
        'e = runpy.run_path("scripts/not_a_module.py")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_shutil_which_probes():
    """元护栏：``shutil.which("tool")`` 外部工具探活同样是真引用。

    src/ai/tools/oss_tools.py 以 ``shutil.which("yt-dlp")`` 等探活
    外部工具、src/backup/restic_engine.py 探 ``"restic"``，不写
    import 行；扫描器只认 import 行时，non_python 的 used: no 若
    只被这样引用，零引用断言就会假绿。合成文本钉死扫描器必须认
    shutil/_shutil 前缀字面量（连字符归一），且不误认变量参数与
    普通对象同名方法。
    """
    text = (
        'a = shutil.which("probepkg")\n'
        "b = _shutil.which('bare-tool')\n"
        "c = shutil.which(name)\n"
        'd = cache.which("not_a_module")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool"}


def test_scanner_detects_spec_from_file_location():
    """元护栏：``spec_from_file_location("pkg", path)`` 同样是真引用。

    src/gateway/lan_access.py 以 ``importlib.util.
    spec_from_file_location("jarvis_lan_relay", path)`` 按名加载
    模块，不写 import 行；扫描器只认 import 行时，某个 ``used: no``
    组件若只被这样加载，零引用断言就会假绿。合成文本钉死扫描器
    必须认字面量模块名，且不误认变量参数与普通对象同名方法。
    """
    text = (
        'a = importlib.util.spec_from_file_location("probepkg.sub", p)\n'
        "b = spec_from_file_location('barepkg', p)\n"
        "c = importlib.util.spec_from_file_location(name, p)\n"
        'd = loader.spec_from_file_location("not_a_module", p)\n'
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg"}


def test_scanner_detects_ctypes_dll_loads():
    """元护栏：``ctypes.WinDLL("kernel32")`` 原生库加载同样是真引用。

    src/desktop/dpi.py 以 ``ctypes.WinDLL("user32")`` 加载系统库、
    src/gateway/export_pool.py 以 ``ctypes.CDLL("libc.so.6")`` 加载
    libc、src/desktop/auto_login.py 裸名 ``WinDLL("crypt32")``，
    都不写 import 行；扫描器只认 import 行时，non_python 的
    used: no 若只被这样加载，零引用断言就会假绿。合成文本钉死
    扫描器必须认 ctypes 前缀与裸名字面量，且不误认变量参数与
    普通对象同名方法。
    """
    text = (
        'a = ctypes.WinDLL("probepkg", use_last_error=True)\n'
        "b = CDLL('bare-lib.so.6')\n"
        "c = ctypes.CDLL(name)\n"
        'd = loader.CDLL("not_a_module")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_lib"}


def test_scanner_detects_ctypes_windll_attr_loads():
    """元护栏：``ctypes.windll.kernel32`` 属性式加载同样是真引用。

    src/common/atomic_write.py 以 ``ctypes.windll.kernel32``、
    src/desktop/app.py 以 ``ctypes.windll.shell32`` 直达系统库，
    不写 import 行也不写字面量库名；扫描器只认字面量 DLL 名时，
    non_python 的 used: no 若只被这样加载，零引用断言就会假绿。
    合成文本钉死扫描器必须认 ctypes 前缀属性链（库名小写归一），
    且不误认普通对象同名属性。
    """
    text = (
        "a = ctypes.windll.probepkg.GetThing()\n"
        "b = ctypes.cdll.BareLib\n"
        "c = loader.windll.not_a_module\n"
        "d = ctypes.windll\n"
    )
    assert _roots_from_text(text) == {"probepkg", "barelib"}


def test_scanner_detects_subprocess_argv0_literals():
    """元护栏：``subprocess.run(["tool", ...])`` 直跑同样是真引用。

    src/build_info.py 以 ``subprocess.run(["git", "-C", ...])`` 直跑
    git、src/desktop/firewall.py 跑 ``"powershell.exe"``，不写
    import 行也不经 shutil.which 探活；扫描器只认 import/which 时，
    non_python 的 used: no 若只被这样直跑，零引用断言就会假绿。
    合成文本钉死扫描器必须认 subprocess 前缀 argv[0] 字面量
    （.exe 取点前段、连字符归一），且不误认变量 argv、变量首元素
    与普通对象同名方法。
    """
    text = (
        'a = subprocess.run(["probepkg", "-x"])\n'
        "b = subprocess.Popen(['bare-tool.exe', '/c', t])\n"
        "c = subprocess.run(argv)\n"
        'd = subprocess.run([exe, "-x"])\n'
        'e = runner.run(["not_a_module", "-x"])\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool"}


def test_scanner_detects_subprocess_string_commands():
    """元护栏：``subprocess.run("tool -x", shell=True)`` 同样是真引用。

    字符串命令首词就是可执行名，不写 import 行也不写 argv 列表；
    扫描器只认列表/元组 argv[0] 时，non_python 的 used: no 若只被
    这样直跑，零引用断言就会假绿。合成文本钉死扫描器必须认
    subprocess 前缀字符串命令首词（.exe 取点前段、连字符归一），
    且不误认变量命令与普通对象同名方法。
    """
    text = (
        'a = subprocess.run("probepkg -x", shell=True)\n'
        "b = subprocess.getoutput('bare-tool.exe /c dir')\n"
        "c = subprocess.run(cmd, shell=True)\n"
        'd = runner.run("not_a_module -x", shell=True)\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool"}


def test_scanner_detects_os_system_and_exec_calls():
    """元护栏：``os.system("tool -x")`` / ``os.execv`` 直跑同样是真引用。

    可执行名写在字符串字面量首词或路径末段里，不写 import 行也
    不经 subprocess；扫描器只认 subprocess 两形时，non_python 的
    used: no 若只被这样直跑，零引用断言就会假绿。合成文本钉死
    扫描器必须认 os 前缀 system/popen/exec*/spawn* 字面量
    （路径取末段、.exe 取点前段、连字符归一），且不误认变量命令
    与普通对象同名方法。
    """
    text = (
        'a = os.system("probepkg -x")\n'
        "b = os.popen('bare-tool.exe /c dir')\n"
        'c = os.execv("/usr/bin/thirdpkg", ["thirdpkg"])\n'
        'd = os.spawnl(os.P_WAIT, "fourth-pkg", "fourth-pkg")\n'
        "e = os.system(cmd)\n"
        'f = runner.system("not_a_module -x")\n'
        "g = os.execv(path, argv)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_tool",
        "thirdpkg",
        "fourth_pkg",
    }


def test_scanner_detects_asyncio_subprocess_calls():
    """元护栏：asyncio 异步直跑同样是真引用。

    ``create_subprocess_exec`` 的可执行名写在首参字面量、
    ``create_subprocess_shell`` 写在字符串命令首词，都不写
    import 行也不经 subprocess 同步 API；扫描器只认
    subprocess/os 两族时，non_python 的 used: no 若只被这样
    直跑，零引用断言就会假绿。合成文本钉死扫描器必须认
    asyncio 前缀两形（路径取末段、.exe 取点前段、连字符
    归一），且不误认变量命令与普通对象同名方法。
    """
    text = (
        'a = await asyncio.create_subprocess_exec("probepkg", "-x")\n'
        "b = await asyncio.create_subprocess_shell('bare-tool.exe /c dir')\n"
        'c = await asyncio.create_subprocess_exec("/usr/bin/third-pkg")\n'
        "d = await asyncio.create_subprocess_exec(cmd, '-x')\n"
        'e = await runner.create_subprocess_exec("not_a_module")\n'
        "f = await asyncio.create_subprocess_shell(cmdline)\n"
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_os_startfile_calls():
    """元护栏：``os.startfile("tool.exe")`` Windows 直开同样是真引用。

    可执行名写在字面量路径末段里，不写 import 行也不经
    subprocess/os.system；扫描器只认前述直跑族时，non_python 的
    used: no 若只被这样直开，零引用断言就会假绿。合成文本钉死
    扫描器必须认 os 前缀字面量（正反斜杠路径取末段、.exe 取点
    前段、连字符归一），且不误认变量目标与普通对象同名方法。
    """
    text = (
        'a = os.startfile("probepkg.exe")\n'
        "b = os.startfile(r'C:\\Tools\\bare-tool.exe')\n"
        "c = _os.startfile('/usr/bin/third-pkg')\n"
        "d = os.startfile(target)\n"
        'e = runner.startfile("not_a_module.exe")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_os_posix_spawn_calls():
    """元护栏：``os.posix_spawn(path, argv, env)`` 直跑同样是真引用。

    可执行名写在首参字面量路径末段里，不写 import 行也不经
    subprocess；扫描器只认 os.system/exec*/spawn*/startfile 时，
    non_python 的 used: no 若只被这样直跑，零引用断言就会假绿。
    合成文本钉死扫描器必须认 os 前缀 posix_spawn/posix_spawnp
    字面量（路径取末段、.exe 取点前段、连字符归一），且不误认
    变量路径与普通对象同名方法。
    """
    text = (
        'a = os.posix_spawn("/usr/bin/probepkg", ["probepkg"], os.environ)\n'
        "b = os.posix_spawnp('bare-tool.exe', ['bare-tool'], os.environ)\n"
        'c = _os.posix_spawn("third-pkg", ["third-pkg"], {})\n'
        "d = os.posix_spawn(path, argv, os.environ)\n"
        'e = runner.posix_spawn("not_a_module", ["x"], {})\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_find_library_probes():
    """元护栏：``ctypes.util.find_library("ssl")`` 探活同样是真引用。

    库名写在字面量里，不写 import 行也不经 CDLL 加载；扫描器只认
    CDLL/windll 加载形时，non_python 的 used: no 若只被这样探活，
    零引用断言就会假绿。合成文本钉死扫描器必须认 ctypes.util
    前缀与裸名（from-import 形）字面量（取点前段、连字符归一），
    且不误认变量参数与普通对象同名方法。
    """
    text = (
        'a = ctypes.util.find_library("probepkg")\n'
        "b = find_library('bare-tool')\n"
        'c = ctypes.util.find_library("third-pkg.so.6")\n'
        "d = ctypes.util.find_library(libname)\n"
        'e = runner.find_library("not_a_module")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_subprocess_argv0_path_literals():
    """元护栏：argv[0] 写成路径的直跑同样是真引用。

    ``subprocess.run(["/usr/bin/tool", ...])`` 可执行名在路径末段
    里，不写 import 行；扫描器只认裸名 argv[0] 时，non_python 的
    used: no 若只被这样直跑，零引用断言就会假绿。合成文本钉死
    扫描器必须认 subprocess 前缀路径形 argv[0]（正反斜杠路径取
    末段、.exe 取点前段、连字符归一），且不误认变量首元素与
    普通对象同名方法。
    """
    text = (
        'a = subprocess.run(["/usr/bin/probepkg", "-x"])\n'
        "b = subprocess.Popen([r'C:\\Tools\\bare-tool.exe', '/c', t])\n"
        'c = _subprocess.call(("./third-pkg", "-x"))\n'
        'd = subprocess.run([exe, "-x"])\n'
        'e = runner.run(["/usr/bin/not_a_module", "-x"])\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}

def test_scanner_detects_subprocess_string_command_paths():
    """元护栏：字符串命令首词写成路径的直跑同样是真引用。

    ``subprocess.run("/usr/bin/tool -x", shell=True)`` 可执行名在
    路径末段里，不写 import 行；扫描器只认裸名首词时，
    non_python 的 used: no 若只被这样直跑，零引用断言就会假绿。
    合成文本钉死扫描器必须认 subprocess 前缀路径形字符串命令
    （正反斜杠路径取末段、.exe 取点前段、连字符归一），且不误认
    变量命令与普通对象同名方法。
    """
    text = (
        'a = subprocess.run("/usr/bin/probepkg -x", shell=True)\n'
        "b = subprocess.getoutput(r'C:\\Tools\\bare-tool.exe /c dir')\n"
        'c = _subprocess.call("./third-pkg -x", shell=True)\n'
        "d = subprocess.run(cmd, shell=True)\n"
        'e = runner.run("/usr/bin/not_a_module -x", shell=True)\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}

def test_scanner_detects_os_system_string_command_paths():
    """元护栏：os.system 字符串命令首词写成路径同样是真引用。

    ``os.system("/usr/bin/tool -x")`` 可执行名在路径末段里，
    不写 import 行；扫描器只认裸名首词时，non_python 的
    used: no 若只被这样直跑，零引用断言就会假绿。合成文本
    钉死扫描器必须认 os 前缀路径形字符串命令（正反斜杠路径
    取末段、.exe 取点前段、连字符归一），且不误认变量命令与
    普通对象同名方法。
    """
    text = (
        'a = os.system("/usr/bin/probepkg -x")\n'
        "b = os.popen(r'C:\\Tools\\bare-tool.exe /c dir')\n"
        'c = _os.system("./third-pkg -x")\n'
        "d = os.system(cmd)\n"
        'e = runner.system("/usr/bin/not_a_module -x")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_asyncio_subprocess_path_literals():
    """元护栏：asyncio 异步直跑写成路径同样是真引用。

    ``create_subprocess_exec(r"C:\\Tools\\tool.exe")`` 与
    ``create_subprocess_shell("/usr/bin/tool -x")`` 可执行名在
    路径末段里，不写 import 行；扫描器只认裸名/正斜杠形时，
    non_python 的 used: no 若只被这样直跑，零引用断言就会假绿。
    合成文本钉死扫描器必须认 asyncio 前缀路径形两式（正反斜杠
    路径取末段、.exe 取点前段、连字符归一），且不误认变量命令
    与普通对象同名方法。
    """
    text = (
        "a = await asyncio.create_subprocess_exec(r'C:\\Tools\\probepkg.exe')\n"
        'b = await asyncio.create_subprocess_shell("/usr/bin/bare-tool -x")\n'
        "c = await _asyncio.create_subprocess_shell(r'C:\\Tools\\third-pkg.exe /c dir')\n"
        "d = await asyncio.create_subprocess_exec(cmd, '-x')\n"
        'e = await runner.create_subprocess_shell("/usr/bin/not_a_module -x")\n'
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_os_exec_spawn_path_literals():
    """元护栏：os.exec*/spawn* 首参写成路径同样是真引用。

    ``os.execv(r"C:\\Tools\\tool.exe", [...])`` 与
    ``os.spawnl(os.P_WAIT, "/usr/bin/tool", ...)`` 可执行名在
    路径末段里，不写 import 行；扫描器只认裸名/正斜杠形时，
    non_python 的 used: no 若只被这样直跑，零引用断言就会假绿。
    合成文本钉死扫描器必须认 os 前缀路径形两式（正反斜杠路径
    取末段、.exe 取点前段、连字符归一），且不误认变量路径与
    普通对象同名方法。
    """
    text = (
        "a = os.execv(r'C:\\Tools\\probepkg.exe', ['probepkg'])\n"
        "b = os.spawnl(os.P_WAIT, '/usr/bin/bare-tool', 'bare-tool')\n"
        "c = _os.execve('./third-pkg', ['third-pkg'], env)\n"
        "d = os.execv(cmd, [cmd])\n"
        "e = runner.execv('/usr/bin/not_a_module', ['x'])\n"
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}


def test_scanner_detects_ctypes_dll_path_literals():
    """元护栏：ctypes 原生库加载写成路径同样是真引用。

    ``ctypes.CDLL("/usr/lib/libtool.so")`` 与
    ``ctypes.WinDLL(r"C:\\Tools\\tool.dll")`` 库名在路径末段里，
    不写 import 行；扫描器只认裸库名时，non_python 的 used: no
    若只被这样加载，零引用断言就会假绿。合成文本钉死扫描器必须
    认 ctypes 前缀与裸名路径形（正反斜杠路径取末段、扩展名取
    点前段、连字符归一），且不误认变量路径与普通对象同名方法。
    """
    text = (
        "a = ctypes.CDLL('/usr/lib/libprobepkg.so')\n"
        "b = ctypes.WinDLL(r'C:\\Tools\\bare-tool.dll')\n"
        "c = CDLL('./libthird-pkg.so')\n"
        "d = ctypes.CDLL(libpath)\n"
        "e = loader.CDLL('/usr/lib/libnot_a_module.so')\n"
    )
    assert _roots_from_text(text) == {"libprobepkg", "bare_tool", "libthird_pkg"}


def test_scanner_detects_shutil_which_path_literals():
    """元护栏：shutil.which 参数写成路径同样是真引用。

    ``shutil.which("/usr/bin/tool")`` 与
    ``shutil.which(r"C:\\Tools\\tool.exe")`` 可执行名在路径末段里，
    不写 import 行；扫描器只认裸名时，non_python 的 used: no
    若只被这样探活，零引用断言就会假绿。合成文本钉死扫描器必须
    认 shutil/_shutil 前缀路径形（正反斜杠路径取末段、.exe 取
    点前段、连字符归一），且不误认变量路径与普通对象同名方法。
    """
    text = (
        "a = shutil.which('/usr/bin/probepkg')\n"
        "b = shutil.which(r'C:\\Tools\\bare-tool.exe')\n"
        "c = _shutil.which('./third-pkg')\n"
        "d = shutil.which(toolpath)\n"
        "e = cache.which('/usr/bin/not_a_module')\n"
    )
    assert _roots_from_text(text) == {"probepkg", "bare_tool", "third_pkg"}

def test_scanner_detects_package_data_literals():
    """元护栏：按包名字面量取包内数据同样是真引用。

    ``importlib.resources.files("pkg")`` 与
    ``pkgutil.get_data("pkg", ...)`` 包名只出现在字面量里，
    不写 import 行；扫描器只认 import/动态导入形时，used: no
    若只被这样引用，零引用断言就会假绿。合成文本钉死扫描器
    必须认 resources/pkgutil/pkg_resources 前缀字面量包名
    （取点前段），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = importlib.resources.files('probepkg')\n"
        "b = resources.files('barepkg.sub')\n"
        "c = pkgutil.get_data('thirdpkg', 'data.txt')\n"
        "d = pkg_resources.resource_filename('fourthpkg', 'x')\n"
        "e = resources.files(pkgname)\n"
        "f = cache.files('not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
        "fourthpkg",
    }


def test_scanner_detects_loader_class_literals():
    """元护栏：Loader 类按名字面量加载模块同样是真引用。

    ``importlib.machinery.SourceFileLoader("pkg", path)`` 模块名
    只出现在字面量首参里，不写 import 行；扫描器只认
    spec_from_file_location 形时，used: no 若只被这样加载，
    零引用断言就会假绿。合成文本钉死扫描器必须认
    Source/Extension/SourcelessFileLoader 裸名与 machinery
    前缀字面量模块名（取点前段），且不误认变量参数与普通
    对象同名方法。
    """
    text = (
        "a = importlib.machinery.SourceFileLoader('probepkg', path)\n"
        "b = SourceFileLoader('barepkg.sub', path)\n"
        "c = machinery.ExtensionFileLoader('thirdpkg', path)\n"
        "d = importlib.machinery.SourcelessFileLoader('fourthpkg', path)\n"
        "e = SourceFileLoader(modname, path)\n"
        "f = loader.SourceFileLoader('not_a_module', path)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
        "fourthpkg",
    }


def test_scanner_detects_pkgutil_loader_literals():
    """元护栏：pkgutil 按名字面量探活模块同样是真引用。

    ``pkgutil.find_loader("pkg")`` / ``get_loader("pkg")`` 与
    find_spec 同族，模块名只出现在字面量里，不写 import 行；
    扫描器只认 find_spec 形时，used: no 若只被这样探活，
    零引用断言就会假绿。合成文本钉死扫描器必须认
    pkgutil/_pkgutil 前缀字面量模块名（取点前段），且不误认
    变量参数与普通对象同名方法。
    """
    text = (
        "a = pkgutil.find_loader('probepkg')\n"
        "b = pkgutil.get_loader('barepkg.sub')\n"
        "c = _pkgutil.find_loader('thirdpkg')\n"
        "d = pkgutil.find_loader(modname)\n"
        "e = cache.find_loader('not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
    }

def test_scanner_detects_pkg_resources_distribution_literals():
    """元护栏：pkg_resources 按发行名字面量探活同样是真引用。

    ``pkg_resources.get_distribution("dist")`` / ``require("dist>=1")``
    与 importlib.metadata.version 同族，发行名只出现在字面量里，
    不写 import 行；扫描器只认 metadata 前缀形时，used: no 若只被
    这样探活，零引用断言就会假绿。合成文本钉死扫描器必须认
    pkg_resources/_pkg_resources 前缀字面量发行名（连字符归一、
    取点前段、小写），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = pkg_resources.get_distribution('probepkg')\n"
        "b = pkg_resources.require('bare-pkg>=1')\n"
        "c = _pkg_resources.get_distribution('thirdpkg')\n"
        "d = pkg_resources.get_distribution(distname)\n"
        "e = cache.get_distribution('not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_pkg",
        "thirdpkg",
    }


def test_scanner_detects_pkgutil_resolve_name_literals():
    """元护栏：pkgutil 按名字面量解析导入模块同样是真引用。

    ``pkgutil.resolve_name("pkg.attr")`` / ``resolve_name("pkg:attr")``
    与 import_module 同族，模块名只出现在字面量里，不写 import 行；
    扫描器只认 import_module 形时，used: no 若只被这样解析导入，
    零引用断言就会假绿。合成文本钉死扫描器必须认
    pkgutil/_pkgutil 前缀字面量模块名（取点/冒号前段），且不误认
    变量参数与普通对象同名方法。
    """
    text = (
        "a = pkgutil.resolve_name('probepkg.sub:attr')\n"
        "b = pkgutil.resolve_name('barepkg.attr')\n"
        "c = _pkgutil.resolve_name('thirdpkg')\n"
        "d = pkgutil.resolve_name(modname)\n"
        "e = cache.resolve_name('not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
    }


def test_scanner_detects_metadata_distribution_from_name_literals():
    """元护栏：metadata 按发行名字面量查发行版同样是真引用。

    ``importlib.metadata.Distribution.from_name("dist")`` 与
    metadata.version/distribution 同族，发行名只出现在字面量里，
    不写 import 行；扫描器只认小写方法形时，used: no 若只被
    这样探活，零引用断言就会假绿。合成文本钉死扫描器必须认
    metadata 前缀 Distribution.from_name 字面量发行名（连字符
    归一、取点前段、小写），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = importlib.metadata.Distribution.from_name('probepkg')\n"
        "b = metadata.Distribution.from_name('bare-pkg')\n"
        "c = _metadata.Distribution.from_name('thirdpkg')\n"
        "d = metadata.Distribution.from_name(distname)\n"
        "e = cache.Distribution.from_name('not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_pkg",
        "thirdpkg",
    }


def test_scanner_detects_resources_legacy_package_data_literals():
    """元护栏：resources legacy 按包名字面量取数据同样是真引用。

    ``importlib.resources.path("pkg", ...)`` / ``read_text`` /
    ``contents`` 与 ``resources.files`` 同族，包名只出现在字面量
    里，不写 import 行；扫描器只认 files 形时，used: no 若只被
    这样引用，零引用断言就会假绿。合成文本钉死扫描器必须认
    resources 前缀 legacy 字面量包名（取点前段），且不误认
    变量参数与普通对象同名方法。
    """
    text = (
        "a = importlib.resources.path('probepkg', 'data.txt')\n"
        "b = resources.read_text('barepkg', 'x.txt')\n"
        "c = resources.contents('thirdpkg')\n"
        "d = resources.path(pkgname, 'x.txt')\n"
        "e = cache.resources.path('not_a_module', 'x.txt')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
    }


def test_scanner_detects_pkg_resources_entry_point_literals():
    """元护栏：pkg_resources 按发行名字面量加载插件入口同样是真引用。

    ``pkg_resources.load_entry_point("dist", group, name)`` /
    ``get_entry_info("dist", group, name)`` 与 get_distribution
    同族，发行名只出现在字面量首参里，不写 import 行；扫描器
    只认 get_distribution/require 形时，used: no 若只被这样
    加载插件，零引用断言就会假绿。合成文本钉死扫描器必须认
    pkg_resources/_pkg_resources 前缀字面量发行名（连字符归一、
    取点前段、小写），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = pkg_resources.load_entry_point('probepkg', 'console_scripts', 'x')\n"
        "b = pkg_resources.get_entry_info('bare-pkg', 'g', 'y')\n"
        "c = _pkg_resources.load_entry_point('thirdpkg', 'g', 'z')\n"
        "d = pkg_resources.load_entry_point(distname, 'g', 'w')\n"
        "e = cache.load_entry_point('not_a_module', 'g', 'v')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_pkg",
        "thirdpkg",
    }


def test_scanner_detects_metadata_distributions_name_literals():
    """元护栏：metadata 按发行名字面量过滤已装发行版同样是真引用。

    ``importlib.metadata.distributions(name="dist")`` /
    ``Distribution.discover(name="dist")`` 与 metadata.version
    同族，发行名只出现在 name= 字面量里，不写 import 行；扫描器
    只认 version/distribution/from_name 形时，used: no 若只被
    这样探活，零引用断言就会假绿。合成文本钉死扫描器必须认
    metadata 前缀 name= 字面量发行名（连字符归一、取点前段、
    小写），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = importlib.metadata.distributions(name='probepkg')\n"
        "b = metadata.distributions(name=\"bare-pkg\")\n"
        "c = _metadata.Distribution.discover(name='thirdpkg')\n"
        "d = metadata.distributions(name=distname)\n"
        "e = cache.distributions(name='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_pkg",
        "thirdpkg",
    }


def test_scanner_detects_metadata_distribution_name_kwarg_literals():
    """元护栏：metadata 关键字形按发行名字面量探活同样是真引用。

    ``metadata.version(distribution_name="dist")`` 与位置形
    metadata.version("dist") 同族，发行名只出现在
    distribution_name= 字面量里，不写 import 行；扫描器只认位置形
    时，used: no 若只被这样探活，零引用断言就会假绿。合成文本
    钉死扫描器必须认 metadata 前缀 distribution_name= 字面量
    发行名（连字符归一、取点前段、小写），且不误认变量参数与
    普通对象同名方法。
    """
    text = (
        "a = metadata.version(distribution_name='probepkg')\n"
        'b = importlib.metadata.distribution(distribution_name="bare-pkg")\n'
        "c = _metadata.requires(distribution_name='thirdpkg')\n"
        "d = metadata.version(distribution_name=distname)\n"
        "e = cache.version(distribution_name='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "bare_pkg",
        "thirdpkg",
    }


def test_scanner_detects_dynamic_import_name_kwarg_literals():
    """元护栏：动态导入关键字形按模块名字面量导入/探活同样是真引用。

    ``importlib.import_module(name="pkg")`` /
    ``importlib.util.find_spec(name="pkg")`` 与位置形
    import_module("pkg")/find_spec("pkg") 同族，模块名只出现在
    name= 字面量里，不写 import 行；扫描器只认位置形时，used: no
    若只被这样导入/探活，零引用断言就会假绿。合成文本钉死扫描器
    必须认裸名或 importlib 前缀 name= 字面量模块名（取点前段），
    且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = importlib.import_module(name='probepkg')\n"
        'b = importlib.util.find_spec(name="barepkg.sub")\n'
        "c = find_spec(name='thirdpkg')\n"
        "d = importlib.import_module(name=modname)\n"
        "e = cache.import_module(name='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
    }


def test_scanner_detects_runpy_mod_name_kwarg_literals():
    """元护栏：runpy 关键字形按模块名字面量拉起同样是真引用。

    ``runpy.run_module(mod_name="pkg")`` 与位置形
    runpy.run_module("pkg") 同族，模块名只出现在 mod_name=
    字面量里，不写 import 行；扫描器只认位置形时，used: no
    若只被这样跑，零引用断言就会假绿。合成文本钉死扫描器
    必须认 runpy 前缀 mod_name= 字面量模块名（取点前段），
    且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = runpy.run_module(mod_name='probepkg')\n"
        'b = _runpy.run_module(mod_name="barepkg.sub")\n'
        "c = runpy.run_module(mod_name=modname)\n"
        "d = cache.run_module(mod_name='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
    }


def test_scanner_detects_spec_loader_name_kwarg_literals():
    """元护栏：按名加载关键字形按模块名字面量加载同样是真引用。

    ``spec_from_file_location(name="pkg", location=path)`` /
    ``SourceFileLoader(name="pkg", path=path)`` 与位置形同族，
    模块名只出现在 name= 字面量里，不写 import 行；扫描器只认
    位置形时，used: no 若只被这样加载，零引用断言就会假绿。
    合成文本钉死扫描器必须认裸名或 importlib.util/machinery
    前缀 name= 字面量模块名（取点前段），且不误认变量参数与
    普通对象同名方法。
    """
    text = (
        "a = spec_from_file_location(name='probepkg', location='x.py')\n"
        'b = importlib.util.spec_from_file_location(name="barepkg.sub", location="x.py")\n'
        "c = SourceFileLoader(name='thirdpkg', path='x.py')\n"
        "d = machinery.ExtensionFileLoader(name='fourthpkg', path='x.so')\n"
        "e = spec_from_file_location(name=modname, location='x.py')\n"
        "f = cache.spec_from_file_location(name='not_a_module', location='x.py')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
        "fourthpkg",
    }


def test_scanner_detects_pkgutil_kwarg_literals():
    """元护栏：pkgutil 关键字形按模块名字面量探活/解析同样是真引用。

    ``pkgutil.find_loader(fullname="pkg")`` /
    ``pkgutil.get_loader(module_or_name="pkg")`` /
    ``pkgutil.resolve_name(name="pkg:attr")`` 与位置形同族，
    模块名只出现在关键字字面量里，不写 import 行；扫描器只认
    位置形时，used: no 若只被这样探活/解析导入，零引用断言
    就会假绿。合成文本钉死扫描器必须认 pkgutil 前缀关键字
    字面量模块名（取点/冒号前段），且不误认变量参数与普通
    对象同名方法。
    """
    text = (
        "a = pkgutil.find_loader(fullname='probepkg')\n"
        'b = pkgutil.get_loader(module_or_name="barepkg.sub")\n'
        "c = pkgutil.resolve_name(name='thirdpkg:attr')\n"
        "d = _pkgutil.resolve_name(name='fourthpkg.attr')\n"
        "e = pkgutil.find_loader(fullname=modname)\n"
        "f = cache.find_loader(fullname='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
        "thirdpkg",
        "fourthpkg",
    }


def test_scanner_detects_dunder_import_name_kwarg_literals():
    """元护栏：__import__ 关键字形动态导入同样是真引用。

    ``__import__(name="pkg")`` 与位置形 ``__import__("pkg")``
    同族，模块名只出现在 name= 字面量里，不写 import 行；
    扫描器只认位置形时，used: no 若只被这样导入，零引用断言
    就会假绿。合成文本钉死扫描器必须认裸名 __import__ 的
    name= 字面量模块名（取点前段），且不误认变量参数与普通
    对象同名方法。
    """
    text = (
        "a = __import__(name='probepkg')\n"
        'b = __import__(name="barepkg.sub")\n'
        "c = __import__(name=modname)\n"
        "d = cache.__import__(name='not_a_module')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "barepkg",
    }


def test_scanner_detects_shutil_which_cmd_kwarg_literals():
    """元护栏：shutil.which 关键字形外部工具探活同样是真引用。

    ``shutil.which(cmd="ffmpeg")`` 与位置形
    ``shutil.which("ffmpeg")`` 同族，可执行名只出现在 cmd=
    字面量里，不写 import 行；扫描器只认位置形时，
    non_python 的 used: no 若只被这样探活，零引用断言就会
    假绿。合成文本钉死扫描器必须认 shutil/_shutil 前缀
    cmd= 字面量可执行名（路径取末段、.exe 取点前段、连字符
    归一、小写），且不误认变量参数与普通对象同名方法。
    """
    text = (
        "a = shutil.which(cmd='probepkg')\n"
        'b = _shutil.which(cmd="/usr/bin/probe-tool")\n'
        "c = shutil.which(cmd=r'C:\\Tools\\bare-tool.exe')\n"
        "d = shutil.which(cmd=toolname)\n"
        "e = cache.which(cmd='not_a_tool')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg",
        "probe_tool",
        "bare_tool",
    }


def test_scanner_ast_layer_covers_kwarg_call_forms():
    """元护栏：AST 层统一认表内调用的关键字形字面量。

    前 44 轮正则逐族补形态仍漏 subprocess.run(args=[...]) /
    os.system(command=...) / CDLL(name=...) / resources.files(
    anchor=...) 等关键字写法，used: no 只被这样引用就假绿。
    AST 调用链+参数表一次覆盖位置/关键字两形；变量参数与
    普通对象同名方法不误认。
    """
    text = (
        "a = subprocess.run(args=['probepkg', '-x'])\n"
        "b = os.system(command='barepkg -x')\n"
        "c = ctypes.CDLL(name='libpkg')\n"
        "d = find_library(name='sslprobe')\n"
        "e = resources.files(anchor='anchor_pkg')\n"
        "f = pkgutil.get_data(package='datapkg', resource='x')\n"
        "g = metadata.Distribution.from_name(name='probe-dist')\n"
        "h = asyncio.create_subprocess_exec(program='execpkg')\n"
        "i = asyncio.create_subprocess_shell(cmd='shellpkg -x')\n"
        "j = pkg_resources.get_distribution(dist='dist-pkg')\n"
        "k = subprocess.run(args=[toolname])\n"
        "l = cache.run(args=['not_a_tool'])\n"
        "m = cache.system(command='not_a_tool2')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "barepkg", "libpkg", "sslprobe", "anchor_pkg",
        "datapkg", "probe_dist", "execpkg", "shellpkg", "dist_pkg",
    }


def test_scanner_detects_ctypes_loader_load_library():
    """元护栏：ctypes 加载器对象的 LoadLibrary 同样是真引用。

    ``ctypes.cdll.LoadLibrary("x")`` / ``ctypes.windll.LoadLibrary(
    name="x")`` 是 CDLL 的等价加载面，AST 表外漏认会让只被这样
    加载的 used: no 假绿；属性正则还会把 LoadLibrary 本身误报
    成库名。变量参数与普通对象同名方法不误认。
    """
    text = (
        "a = ctypes.cdll.LoadLibrary('probepkg')\n"
        "b = ctypes.windll.LoadLibrary(name='barepkg')\n"
        "c = cdll.LoadLibrary('libpkg.dll')\n"
        "d = ctypes.pydll.LoadLibrary(libname)\n"
        "e = cache.LoadLibrary('not_a_lib')\n"
    )
    assert _roots_from_text(text) == {"probepkg", "barepkg", "libpkg"}


def test_scanner_detects_importlib_backport_literals():
    # importlib_metadata/importlib_resources 是 stdlib 同族 backport 名：
    # 直呼 Distribution.from_name/distributions(name=)/files/read_text
    # 时发行/包名只在字面量里，表外漏认会假绿；普通对象同名不认。
    for src in (
        "import importlib_metadata\n"
        "x = importlib_metadata.Distribution.from_name('probepkg')\n",
        "import importlib_metadata\n"
        "x = list(importlib_metadata.distributions(name='probepkg'))\n",
        "import importlib_metadata\n"
        "x = importlib_metadata.version(distribution_name='probepkg')\n",
        "import importlib_resources\n"
        "x = importlib_resources.files('probepkg')\n",
        "import importlib_resources\n"
        "x = importlib_resources.read_text('probepkg', 'a.txt')\n",
        "import importlib_resources\n"
        "x = importlib_resources.files(anchor='probepkg')\n",
    ):
        assert "probepkg" in _roots_from_text(src), src
    assert "probepkg" not in _roots_from_text("x = cache.files('probepkg')\n")
    assert "probepkg" not in _roots_from_text(
        "import importlib_resources\nx = importlib_resources.files(pkg)\n")


def test_scanner_detects_requirement_and_resource_kwarg_literals():
    # Requirement("dist>=1") 按发行名字面量探活、pkg_resources
    # resource_* 的真关键字名是 package_or_requirement=：两族表外
    # 漏认会让只被这样引用的 used: no 假绿；普通对象同名不认。
    text = (
        "a = pkg_resources.Requirement('probepkg>=1')\n"
        "b = packaging.requirements.Requirement('bare-pkg')\n"
        "c = Requirement('thirdpkg[extra]')\n"
        "d = pkg_resources.resource_filename("
        "package_or_requirement='fourthpkg', resource_name='x')\n"
        "e = pkg_resources.Requirement(reqname)\n"
        "f = cache.Requirement('not_a_dist')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "bare_pkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_executable_override_literals():
    # subprocess 的 executable= 覆盖 argv0 真正决定跑哪个程序、
    # multiprocessing.set_executable 指定子进程解释器：可执行名
    # 只在字面量里，表外漏认会让只被这样引用的 used: no 假绿；
    # 变量参数与普通对象同名方法不认。
    text = (
        "a = subprocess.run(['placeholder'], executable='probepkg')\n"
        "b = subprocess.Popen(args=['x'], executable='/usr/bin/probe-tool')\n"
        "c = _subprocess.run(['x'], executable=r'C:\\Tools\\bare-tool.exe')\n"
        "d = multiprocessing.set_executable('thirdpkg')\n"
        "e = multiprocessing.spawn.set_executable(exe='fourthpkg')\n"
        "f = multiprocessing.set_executable(executable='fifthpkg')\n"
        "g = subprocess.run(['x'], executable=toolname)\n"
        "h = cache.run(['x'], executable='not_a_tool')\n"
        "i = cache.set_executable('not_a_tool2')\n"
    )
    assert _roots_from_text(text) == {
        "placeholder", "x", "probepkg", "probe_tool", "bare_tool",
        "thirdpkg", "fourthpkg", "fifthpkg",
    }


def test_scanner_detects_legacy_equivalent_literals():
    # 已登记面的旧等价面：pty.spawn 跑 argv0、distutils.spawn 的
    # find_executable/spawn 是 shutil.which/subprocess 的前身、
    # pkg_resources.get_entry_map 按发行名查、pkgutil.extend_path/
    # declare_namespace 按包名声明——字面量只在这些调用里，表外
    # 漏认会让只被这样引用的 used: no 假绿；普通对象同名不认。
    text = (
        "a = pty.spawn(['probepkg', '-x'])\n"
        "b = distutils.spawn.find_executable('probe-tool')\n"
        "c = spawn.find_executable(executable='thirdpkg')\n"
        "d = distutils.spawn.spawn(['fourthpkg', '-y'])\n"
        "e = pkg_resources.get_entry_map('fifthpkg')\n"
        "f = pkg_resources.get_entry_map(dist='sixthpkg')\n"
        "g = pkgutil.extend_path(__path__, 'seventhpkg.sub')\n"
        "h = pkg_resources.declare_namespace('eighthpkg')\n"
        "i = pty.spawn(argv=['ninthpkg'])\n"
        "j = cache.spawn(['not_a_tool'])\n"
        "k = cache.find_executable('not_a_tool2')\n"
        "l = pty.spawn(argv=toolname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "probe_tool", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg", "ninthpkg",
    }


def test_scanner_detects_pre_py3_legacy_literals():
    # py3 前旧等价面：imp.* 是 importlib 前身（按模块名字面量
    # 加载/查找）、commands.getoutput/getstatusoutput 与
    # popen2/os.popen2-4 是 subprocess 前身（命令字面量首词
    # 即工具名）——表外漏认会让只被这样引用的 used: no 假绿；
    # 普通对象同名方法与变量参数不认。
    text = (
        "a = imp.load_module('probepkg', None, None, None)\n"
        "b = imp.find_module(name='secondpkg')\n"
        "c = imp.load_source('thirdpkg', '/tmp/x.py')\n"
        "d = imp.load_package('fourthpkg', '/tmp/fourthpkg')\n"
        "e = imp.new_module(name='fifthpkg')\n"
        "f = imp.load_compiled('sixthpkg', '/tmp/x.pyc')\n"
        "g = imp.load_dynamic('seventhpkg', '/tmp/x.so')\n"
        "h = commands.getoutput('eighthpkg --version')\n"
        "i = commands.getstatusoutput(cmd='ninth-tool run')\n"
        "j = popen2.popen3('tenthpkg run')\n"
        "k = os.popen3(cmd='eleventhpkg run')\n"
        "l = popen2.Popen4('twelfthpkg run')\n"
        "m = cache.load_module('not_a_pkg')\n"
        "n = cache.getoutput('not_a_tool')\n"
        "o = imp.load_module(modname, None, None, None)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg", "fifthpkg",
        "sixthpkg", "seventhpkg", "eighthpkg", "ninth_tool",
        "tenthpkg", "eleventhpkg", "twelfthpkg",
    }


def test_scanner_detects_spec_construction_and_dlopen_literals():
    # spec 构造面与 dlopen：spec_from_loader/ModuleSpec 按模块名
    # 字面量造 spec（spec_from_file_location 已登记、这两形表外）、
    # _ctypes.dlopen 是 CDLL 的 C 层等价面按库名字面量加载——
    # 漏认会让只被这样引用的 used: no 假绿；普通对象同名方法
    # 与变量参数不认。src 内 ModuleSpec 只有变量形，不误伤。
    text = (
        "a = importlib.util.spec_from_loader('probepkg', loader)\n"
        "b = spec_from_loader(name='secondpkg', loader=loader)\n"
        "c = importlib.machinery.ModuleSpec('thirdpkg', loader)\n"
        "d = ModuleSpec(name='fourthpkg', loader=loader)\n"
        "e = _ctypes.dlopen('libfifthpkg.so')\n"
        "f = _ctypes.dlopen(name='libsixthpkg.so')\n"
        "g = cache.spec_from_loader('not_a_pkg', loader)\n"
        "h = cache.ModuleSpec('not_a_pkg2', loader)\n"
        "i = cache.dlopen('libnot_a_lib.so')\n"
        "j = importlib.util.spec_from_loader(modname, loader)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "libfifthpkg", "libsixthpkg",
    }


def test_scanner_detects_pkgutil_walk_and_namespace_loader_literals():
    # pkgutil 遍历 prefix 与 NamespaceLoader 按包名字面量引用、
    # import_module/find_spec 的 package= 相对锚点同样是真引用：
    # walk_packages/iter_modules 的 prefix、NamespaceLoader 的
    # name、相对导入锚点 package 只出现在字面量里，漏认会让
    # 只被这样引用的 used: no 假绿；普通对象同名方法与变量
    # 参数不认。src 内三形零命中，不误伤存量。
    text = (
        "a = list(pkgutil.walk_packages(path, 'probepkg.'))\n"
        "b = list(pkgutil.iter_modules(path, prefix='secondpkg.'))\n"
        "c = importlib.machinery.NamespaceLoader('thirdpkg', p, f)\n"
        "d = NamespaceLoader(name='fourthpkg', path=p, path_finder=f)\n"
        "e = importlib.import_module('.sub', package='fifthpkg')\n"
        "f = importlib.util.find_spec('.sub', package='sixthpkg')\n"
        "g = list(cache.walk_packages(path, 'not_a_pkg.'))\n"
        "h = cache.NamespaceLoader('not_a_pkg2', p, f)\n"
        "i = list(pkgutil.walk_packages(path, prefix_var))\n"
        "j = importlib.import_module('.sub', package=pkg_var)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg",
    }


def test_scanner_detects_finder_class_and_zipimporter_literals():
    # finder 类 find_spec/find_module 按模块名字面量探活、旧
    # pkgutil.ImpLoader 按名加载、zipimport.zipimporter 按归档名
    # 加载同样是真引用：模块/归档名只出现在字面量里，是
    # find_spec/spec 构造同族，漏认会让只被这样引用的 used: no
    # 假绿；普通对象同名方法与变量参数不认。src 内零命中。
    text = (
        "a = importlib.machinery.BuiltinImporter.find_spec('probepkg')\n"
        "b = FrozenImporter.find_spec(fullname='secondpkg')\n"
        "c = importlib.machinery.PathFinder.find_spec('thirdpkg', p)\n"
        "d = WindowsRegistryFinder.find_module('fourthpkg')\n"
        "e = pkgutil.ImpLoader('fifthpkg', f, fn, desc)\n"
        "f = zipimport.zipimporter('sixthpkg.zip')\n"
        "g = zipimporter(path='seventhpkg.egg')\n"
        "h = cache.BuiltinImporter.find_module('not_a_pkg')\n"
        "i = importlib.machinery.PathFinder.find_spec(name_var)\n"
        "j = cache.zipimporter('not_a_pkg2.zip')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }


def test_scanner_detects_loader_method_literals():
    # loader/finder 方法面按模块名字面量加载/探活同样是真引用：
    # FileFinder.find_spec、zipimporter 的 load_module/get_code
    # 等、importlib.abc Loader/InspectLoader/SourceLoader 的
    # load_module/get_code/get_source/is_package，模块名只出现
    # 在字面量里，是 finder 类/spec 构造同族，漏认会让只被这样
    # 引用的 used: no 假绿；普通对象同名方法与变量参数不认。
    # src 内各形零命中，不误伤存量。
    text = (
        "a = importlib.machinery.FileFinder.find_spec('probepkg', p)\n"
        "b = FileFinder.find_spec(fullname='secondpkg')\n"
        "c = zipimporter.load_module('thirdpkg')\n"
        "d = zipimport.zipimporter.get_code(fullname='fourthpkg')\n"
        "e = Loader.load_module('fifthpkg')\n"
        "f = importlib.abc.InspectLoader.get_source('sixthpkg')\n"
        "g = SourceLoader.is_package('seventhpkg')\n"
        "h = importlib.abc.FileLoader.load_module(name='eighthpkg')\n"
        "i = ExecutionLoader.get_code('ninthpkg')\n"
        "j = cache.Loader.load_module('not_a_pkg')\n"
        "k = zipimporter.get_code(name_var)\n"
        "l = cache.zipimporter.get_source('not_a_pkg2')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg",
    }


def test_scanner_detects_resolve_name_and_loader_filename_literals():
    # importlib.util.resolve_name 的 package 锚点、loader 的
    # get_filename/get_resource_reader 与 ResourceLoader.load_module
    # 按模块名字面量引用同样是真引用：相对名只靠 package 锚点
    # 定根、文件名/资源读取器按 fullname 查，是 find_spec/
    # loader 方法同族，漏认会让只被这样引用的 used: no 假绿；
    # 普通对象同名方法（email part.get_filename）与变量参数不认。
    # src 内各确切形零命中，不误伤存量。
    text = (
        "a = importlib.util.resolve_name('.sub', 'probepkg')\n"
        "b = importlib.util.resolve_name(name='.sub', package='secondpkg')\n"
        "c = resolve_name('thirdpkg.sub', None)\n"
        "d = ExecutionLoader.get_filename('fourthpkg')\n"
        "e = importlib.abc.FileLoader.get_resource_reader(name='fifthpkg')\n"
        "f = zipimporter.get_filename('sixthpkg')\n"
        "g = zipimport.zipimporter.get_resource_reader(fullname='seventhpkg')\n"
        "h = ResourceLoader.load_module('eighthpkg')\n"
        "i = importlib.abc.ResourceLoader.load_module(fullname='ninthpkg')\n"
        "j = SourceLoader.get_filename(fullname='tenthpkg')\n"
        "k = cache.Loader.get_filename('not_a_pkg')\n"
        "l = part.get_filename()\n"
        "m = importlib.util.resolve_name('.sub', pkgname)\n"
        "n = cache.zipimporter.get_resource_reader('not_a_pkg2')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg", "tenthpkg",
    }


def test_scanner_detects_entry_point_module_literals():
    # EntryPoint 构造/parse 的 value/module_name 按模块名字面量
    # 引用同样是真引用：importlib.metadata.EntryPoint(name,
    # value, group) 的 value 是 "pkg:attr"、pkg_resources.
    # EntryPoint(name, module_name) 的第二参是模块名、parse 的
    # "x = pkg:attr" 右侧是模块名，是 load_entry_point 同族，
    # 漏认会让只被这样引用的 used: no 假绿；普通对象同名构造
    # 与变量参数不认。src/scripts 内 EntryPoint 零命中。
    text = (
        "a = EntryPoint(name='x', value='probepkg:main', group='g')\n"
        "b = importlib.metadata.EntryPoint('x', 'secondpkg:main', 'g')\n"
        "c = pkg_resources.EntryPoint('x', 'thirdpkg')\n"
        "d = pkg_resources.EntryPoint(name='x', module_name='fourthpkg')\n"
        "e = EntryPoint.parse('x = fifthpkg:main')\n"
        "f = pkg_resources.EntryPoint.parse('x = sixthpkg:main')\n"
        "g = _pkg_resources.EntryPoint('x', 'seventhpkg.sub')\n"
        "h = cache.EntryPoint(name='x', value='not_a_pkg:main', group='g')\n"
        "i = EntryPoint(name='x', value=modname, group='g')\n"
        "j = cache.EntryPoint.parse('x = not_a_pkg2:main')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }


def test_scanner_detects_inline_code_literal_imports():
    # exec/compile/codeop.compile_command 的代码字面量里写的
    # import 同样是真引用：与子进程 "-c" 内联代码同族，模块名
    # 只出现在字符串里，不写 import 行；扫描器只认 "-c" 形时，
    # used: no 若只被这样导入会假绿。普通对象同名方法与变量
    # 代码不认。src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = exec('import probepkg')\n"
        "b = compile('from secondpkg import x', '<s>', 'exec')\n"
        "c = compile(source='import thirdpkg.sub', filename='<s>',"
        " mode='exec')\n"
        "d = codeop.compile_command('import fourthpkg')\n"
        "e = _codeop.compile_command(source='from fifthpkg import y')\n"
        "f = exec('import sixthpkg; import seventhpkg')\n"
        "g = cache.exec('import not_a_pkg')\n"
        "h = exec(code)\n"
        "i = compile(code, '<s>', 'exec')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }


def test_scanner_detects_eval_builtins_inline_imports():
    # eval 与 builtins.exec/eval/compile 的代码字面量里写的
    # import 是 exec/compile 内联同族（registry68）：eval 只能
    # 跑表达式，靠嵌套 exec('import x') 进模块；builtins. 前缀
    # 形与裸名等价。只认裸 exec/compile 时 used: no 若只被
    # 这样导入会假绿。普通对象同名方法与变量代码不认。
    # 签名 inspect 实查：eval(source, globals, locals, /) 无
    # 关键字形。src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = eval(\"exec('import probepkg')\")\n"
        "b = builtins.exec('import secondpkg')\n"
        "c = builtins.compile('from thirdpkg import x', '<s>',"
        " 'exec')\n"
        "d = builtins.eval(\"exec('import fourthpkg')\")\n"
        "e = __builtins__.exec('import fifthpkg')\n"
        "f = builtins.compile(source='import sixthpkg',"
        " filename='<s>', mode='exec')\n"
        "g = cache.eval(\"exec('import not_a_pkg')\")\n"
        "h = eval(code)\n"
        "i = builtins.exec(code)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg",
    }


def test_scanner_detects_pydoc_name_import_literals():
    # pydoc.locate/resolve/safeimport 按点分名字面量真导入
    # 模块（registry69）：locate/safeimport 的 path 与 resolve
    # 的 thing 都是模块名，是 import_module/find_spec 同族，
    # 只认 import 行与 import_module 时 used: no 若只被这样
    # 引用会假绿。普通对象同名方法与变量参数不认。签名
    # inspect 实查：locate(path, forceload=0)、resolve(thing,
    # forceload=0)、safeimport(path, forceload=0, cache={})。
    # src/scripts 内 pydoc.locate/resolve/safeimport 零命中
    # （git grep 核，仅 pydoc_data 字符串）。
    text = (
        "a = pydoc.locate('probepkg.sub')\n"
        "b = pydoc.resolve('secondpkg.attr')\n"
        "c = pydoc.safeimport('thirdpkg')\n"
        "d = pydoc.locate(path='fourthpkg')\n"
        "e = pydoc.resolve(thing='fifthpkg.sub')\n"
        "f = pydoc.safeimport(path='sixthpkg', forceload=1)\n"
        "g = cache.locate('not_a_pkg')\n"
        "h = pydoc.locate(modname)\n"
        "i = cache.resolve('not_a_pkg2')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg",
    }


def test_scanner_detects_machinery_loader_method_literals():
    # 具体 machinery loader 方法按 fullname 字面量加载/探活
    # 模块（registry70）：Builtin/Frozen/Namespace/SourceFile/
    # ExtensionFile/SourcelessFile 的 get_code/get_source/
    # is_package/load_module 与文件 loader 的 get_filename/
    # get_resource_reader(name=) 都是模块名，是 finder 类
    # find_spec 与 abc loader 方法同族，只登记构造与 find_spec
    # 时 used: no 若只被这样引用会假绿。普通对象同名方法与
    # 变量参数不认。签名 inspect 实查：get_code(fullname)、
    # load_module(name=None)（文件 loader）、get_filename(
    # name=None)。src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = BuiltinImporter.get_code('probepkg')\n"
        "b = importlib.machinery.FrozenImporter.load_module('secondpkg')\n"
        "c = NamespaceLoader.is_package(fullname='thirdpkg')\n"
        "d = SourceFileLoader.get_source('fourthpkg')\n"
        "e = ExtensionFileLoader.load_module(name='fifthpkg')\n"
        "f = SourcelessFileLoader.get_filename(name='sixthpkg')\n"
        "g = importlib.machinery.SourceFileLoader.get_resource_reader('seventhpkg')\n"
        "h = FrozenImporter.get_source(fullname='eighthpkg.sub')\n"
        "i = cache.SourceFileLoader.get_code('not_a_pkg')\n"
        "j = BuiltinImporter.get_code(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
    }


def test_scanner_detects_imp_frozen_builtin_name_literals():
    # _imp/imp 按模块名字面量探活/初始化 frozen/builtin 模块
    # （is_builtin/is_frozen/is_frozen_package/find_frozen/
    # get_frozen_object/init_frozen/init_builtin），是 imp.load_*
    # 与 find_spec 同族，只登记 load_* 时 used:no 只被这样引用
    # 会假绿。签名 inspect 实查 _imp 六函数均为 (name, /)
    # 位置参。src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = _imp.is_builtin('probepkg')\n"
        "b = _imp.is_frozen('secondpkg.sub')\n"
        "c = _imp.is_frozen_package('thirdpkg')\n"
        "d = _imp.find_frozen('fourthpkg')\n"
        "e = _imp.get_frozen_object('fifthpkg')\n"
        "f = _imp.init_frozen('sixthpkg')\n"
        "g = imp.init_builtin('seventhpkg')\n"
        "h = imp.is_frozen('eighthpkg')\n"
        "i = cache.is_frozen('not_a_module')\n"
        "j = _imp.is_builtin(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
    }


def test_scanner_detects_unittest_name_load_literals():
    # unittest 按点分名字面量真导入模块（registry72）：
    # TestLoader.loadTestsFromName(name)/loadTestsFromNames
    # (names 列表) 与 unittest.main/TestProgram 的 module/
    # defaultTest 都是模块名，是 runpy.run_module/pydoc.locate
    # 同族，只登记 import 行时 used:no 只被这样引用会假绿。
    # 签名 inspect 实查：loadTestsFromName(name, module=None)、
    # loadTestsFromNames(names, module=None)、TestProgram(
    # module='__main__', defaultTest=None, ...)。普通对象
    # 同名方法与变量参数不认。src/scripts 内此形零命中
    # （git grep 核）。
    text = (
        "a = unittest.TestLoader.loadTestsFromName('probepkg.test_x')\n"
        "b = TestLoader.loadTestsFromName(name='secondpkg.t')\n"
        "c = unittest.loader.TestLoader.loadTestsFromNames("
        "['thirdpkg.t', 'fourthpkg.t'])\n"
        "d = TestLoader.loadTestsFromNames(names=('fifthpkg.t',))\n"
        "e = unittest.main(module='sixthpkg')\n"
        "f = unittest.main(defaultTest='seventhpkg.t')\n"
        "g = TestProgram('eighthpkg', 'ninthpkg.t')\n"
        "h = cache.loadTestsFromName('not_a_module')\n"
        "i = unittest.TestLoader.loadTestsFromName(modname)\n"
        "j = unittest.main(module=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg",
    }


def test_scanner_detects_doctest_suite_name_literals():
    # doctest.DocTestSuite 按模块名字面量真导入模块
    # （registry73）：module 参传字符串时内部 __import__
    # 该模块，是 unittest 按名加载/pydoc.locate 同族，只
    # 登记 import 行时 used:no 只被这样引用会假绿。签名
    # inspect 实查 DocTestSuite(module=None, ...)；实跑
    # DocTestSuite('json.decoder') 后 sys.modules 有该
    # 模块。普通对象同名类与变量参数不认。src/scripts
    # 内此形零命中（git grep 核）。
    text = (
        "a = doctest.DocTestSuite('probepkg.sub')\n"
        "b = DocTestSuite(module='secondpkg')\n"
        "c = doctest.DocTestSuite('thirdpkg', None)\n"
        "d = cache.DocTestSuite('not_a_module')\n"
        "e = doctest.DocTestSuite(modname)\n"
        "f = doctest.DocTestSuite(module=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg",
    }


def test_scanner_detects_pydoc_render_name_literals():
    # pydoc.render_doc/writedoc 按点分名字面量真导入模块
    # （registry74）：thing 经 locate 导入，是 pydoc.locate
    # 同族，只登记 locate/resolve/safeimport 时 used:no
    # 只被这样引用会假绿。签名 inspect 实查 render_doc(
    # thing, ...)、writedoc(thing, forceload=0)；实跑
    # render_doc('json.decoder') 后 sys.modules 有该模块。
    # 普通对象同名方法与变量参数不认。src/scripts 内此形
    # 零命中（git grep 核）。
    text = (
        "a = pydoc.render_doc('probepkg.sub')\n"
        "b = pydoc.render_doc(thing='secondpkg')\n"
        "c = pydoc.writedoc('thirdpkg')\n"
        "d = pydoc.writedoc(thing='fourthpkg')\n"
        "e = cache.render_doc('not_a_module')\n"
        "f = pydoc.render_doc(modname)\n"
        "g = pydoc.writedoc(thing=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_pydoc_help_name_literals():
    # pydoc.help 按点分名字面量真导入模块（registry75）：
    # request 经 Helper.help/locate 导入，是 pydoc.locate/
    # render_doc 同族，只登记 locate/resolve/safeimport/
    # render_doc/writedoc 时 used:no 只被这样引用会假绿。
    # 签名 inspect 实查 help(request=...)；实跑
    # pydoc.help(request='json.decoder') 后 sys.modules
    # 有该模块。普通对象同名方法与变量参数不认。
    # src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = pydoc.help('probepkg.sub')\n"
        "b = pydoc.help(request='secondpkg')\n"
        "c = cache.help('not_a_module')\n"
        "d = pydoc.help(modname)\n"
        "e = pydoc.help(request=modname)\n"
    )
    assert _roots_from_text(text) == {"probepkg", "secondpkg"}

def test_scanner_detects_pydoc_doc_name_literals():
    # pydoc.doc/writedocs 按点分名字面量真导入模块
    # （registry76）：doc 的 thing 经 render_doc/locate
    # 导入、writedocs 的 pkgpath 是包名前缀，是 pydoc.
    # locate/render_doc/help 同族，只登记 locate/resolve/
    # safeimport/render_doc/writedoc/help 时 used:no 只被
    # 这样引用会假绿。签名 inspect 实查 doc(thing, ...)、
    # writedocs(dir, pkgpath='')；实跑 pydoc.doc(
    # 'json.decoder') 后 sys.modules 有该模块。普通对象
    # 同名方法与变量参数不认。src/scripts 内此形零命中
    # （git grep 核）。
    text = (
        "a = pydoc.doc('probepkg.sub')\n"
        "b = pydoc.doc(thing='secondpkg')\n"
        "c = pydoc.writedocs('docs', 'thirdpkg')\n"
        "d = pydoc.writedocs('docs', pkgpath='fourthpkg.sub')\n"
        "e = cache.doc('not_a_module')\n"
        "f = pydoc.doc(modname)\n"
        "g = pydoc.writedocs('docs', pkgpath=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_mock_patch_name_literals():
    # unittest.mock.patch 按点分名字面量真导入模块
    # （registry77）：target 经 _get_target/__import__ 导入
    # 目标模块，是 pydoc.locate/unittest 按名加载同族，只
    # 登记 import 行时 used:no 只被这样引用会假绿。实跑
    # mock.patch('json.decoder.JSONDecoder.decode') 后
    # sys.modules 有 json.decoder。普通对象同名方法与变量
    # 参数不认。src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = mock.patch('probepkg.sub.attr')\n"
        "b = unittest.mock.patch('secondpkg.attr')\n"
        "c = patch('thirdpkg.attr')\n"
        "d = mock.patch(target='fourthpkg.attr')\n"
        "e = cache.patch('not_a_module')\n"
        "f = mock.patch(modname)\n"
        "g = mock.patch(target=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_mock_patch_multiple_name_literals():
    # unittest.mock.patch.multiple 按点分名字面量真导入模块
    # （registry78）：target 传字符串时经 _patch/_get_target
    # 真导入目标模块，是 mock.patch 同族，只登记 patch
    # 本体漏认假绿。实跑 patch.multiple('json.decoder',
    # JSONDecoder=DEFAULT).start() 后 sys.modules 有
    # json.decoder；签名 inspect 实查 multiple(target,
    # spec=None, ...)。普通对象同名方法与变量参数不认；
    # patch.object/patch.dict 不按名导入不登记。src/scripts
    # 内此形零命中（git grep 核）。
    text = (
        "a = mock.patch.multiple('probepkg.sub', x=1)\n"
        "b = unittest.mock.patch.multiple('secondpkg', y=2)\n"
        "c = patch.multiple('thirdpkg.sub', z=3)\n"
        "d = mock.patch.multiple(target='fourthpkg', w=4)\n"
        "e = cache.patch.multiple('not_a_module', v=5)\n"
        "f = mock.patch.multiple(modname, u=6)\n"
        "g = mock.patch.multiple(target=modname, t=7)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_builtin_help_name_literals():
    # 内置 help 按点分名字面量真导入模块（registry79）：
    # 裸 help/builtins.help 的 request 经 pydoc.Helper/locate
    # 真导入模块，是 pydoc.help 同族，只登记 pydoc.help 时
    # used:no 只被这样引用会假绿。实跑 help('json.decoder')
    # 与 help(request='json.decoder') 后 sys.modules 有该
    # 模块。普通对象同名方法与变量参数不认。src/scripts 内
    # 此形零命中（git grep 核）。
    text = (
        "a = help('probepkg.sub')\n"
        "b = builtins.help('secondpkg')\n"
        "c = __builtins__.help('thirdpkg.sub')\n"
        "d = help(request='fourthpkg')\n"
        "e = cache.help('not_a_module')\n"
        "f = help(modname)\n"
        "g = help(request=modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_runner_string_code_imports():
    # timeit/cProfile/profile/pdb/Trace 的字符串代码里写的
    # import 是 exec/compile 内联同族（registry80）：stmt/setup/
    # statement/cmd 字面量真执行，模块名只出现在字符串里，
    # 只认 exec/eval/compile 时 used:no 只被这样导入会假绿。
    # 实跑 timeit.timeit(setup='import json.decoder') 与
    # cProfile.run('import email.parser') 后 sys.modules 有该
    # 模块；签名 inspect 实查 timeit(stmt, setup)、
    # cProfile.run(statement)、pdb.run(statement)、
    # Trace.run(cmd)。普通对象同名方法与变量代码不认。
    # src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = timeit.timeit('pass', setup='import probepkg')\n"
        "b = timeit.repeat(stmt='import secondpkg.sub')\n"
        "c = timeit.Timer('import thirdpkg', 'import fourthpkg')\n"
        "d = cProfile.run('import fifthpkg')\n"
        "e = profile.run(statement='from sixthpkg import x')\n"
        "f = pdb.run('import seventhpkg')\n"
        "g = pdb.runeval('__import__(\"eighthpkg\")')\n"
        "h = Trace.run(tracer, cmd='import ninthpkg')\n"
        "i = trace.Trace.run(tracer, 'import tenthpkg')\n"
        "j = cache.run('import not_a_pkg')\n"
        "k = timeit.timeit(code)\n"
        "l = cProfile.run(code)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg", "tenthpkg",
    }


def test_scanner_detects_debugger_profile_console_string_code():
    # bdb.Bdb/pdb.Pdb/profile.Profile/cProfile.Profile 的
    # run/runeval/runctx 与 code.InteractiveInterpreter/
    # InteractiveConsole 的 runsource/push 字符串代码里写的
    # import 是 runner 字符串代码同族（registry81）：cmd/
    # expr/source/line 字面量真执行，模块名只出现在字符串
    # 里，只登记模块级 pdb.run/profile.run 时 used:no 只被
    # 这样导入会假绿。实跑 Bdb.run/Profile.run/
    # InteractiveInterpreter.runsource/InteractiveConsole.push
    # import 后 sys.modules 有该模块；签名 inspect 实查
    # Bdb.run(cmd)、Profile.run(cmd)、runsource(source)、
    # push(line)。普通对象同名方法与变量代码不认。
    # src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = bdb.Bdb.run(dbg, 'import probepkg')\n"
        "b = Bdb.runeval(dbg, expr='__import__(\"secondpkg\")')\n"
        "c = bdb.Bdb.runctx(dbg, cmd='import thirdpkg.sub')\n"
        "d = pdb.Pdb.run(dbg, 'from fourthpkg import x')\n"
        "e = profile.Profile.run(prof, cmd='import fifthpkg')\n"
        "f = cProfile.Profile.run(prof, 'import sixthpkg')\n"
        "g = code.InteractiveInterpreter.runsource(it, 'import seventhpkg')\n"
        "h = InteractiveConsole.push(con, line='import eighthpkg')\n"
        "i = code.InteractiveConsole.runsource(con, source='import ninthpkg')\n"
        "j = cache.run(dbg, 'import not_a_pkg')\n"
        "k = bdb.Bdb.run(dbg, code)\n"
        "l = profile.Profile.run(prof, code)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg",
    }


def test_scanner_detects_runctx_string_code():
    # cProfile/profile 模块级 runctx 的 statement 与
    # Profile/Trace/Pdb 类限定 runctx 的 cmd 字符串代码里写
    # 的 import 是 runner 字符串代码同族（registry82）：
    # statement/cmd 字面量真执行，模块名只出现在字符串里，
    # 只登记 run/runeval 与 Bdb.runctx 时 used:no 只被这样
    # 导入会假绿。实跑 cProfile.runctx/Trace.runctx import
    # 后 sys.modules 有该模块；签名 inspect 实查
    # runctx(statement, globals, locals)、Profile.runctx
    # (cmd, ...)、Trace.runctx(cmd, ...)。普通对象同名
    # 方法与变量代码不认。src/scripts 内此形零命中
    # （git grep 核）。
    text = (
        "a = cProfile.runctx('import probepkg.sub', {}, {})\n"
        "b = profile.runctx(statement='from secondpkg import x',"
        " globals={}, locals={})\n"
        "c = cProfile.Profile.runctx(prof, 'import thirdpkg')\n"
        "d = profile.Profile.runctx(prof, cmd='import fourthpkg')\n"
        "e = Profile.runctx(prof, 'import fifthpkg')\n"
        "f = trace.Trace.runctx(tracer, cmd='import sixthpkg.sub')\n"
        "g = Trace.runctx(tracer, 'import seventhpkg')\n"
        "h = pdb.Pdb.runctx(dbg, 'import eighthpkg')\n"
        "i = Pdb.runctx(dbg, cmd='__import__(\"ninthpkg\")')\n"
        "j = cache.runctx('import not_a_pkg', {}, {})\n"
        "k = cProfile.runctx(code, {}, {})\n"
        "l = trace.Trace.runctx(tracer, code)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
        "ninthpkg",
    }


def test_scanner_detects_equivalent_name_imports():
    # 等价名余面（registry83）：builtins/__builtins__ 前缀
    # __import__ 的 name= 形、pydoc.Helper.help 类限定形、
    # pkgutil.iter_importers 按包名导入、code.compile_command
    # 字符串代码都是已登记本体的等价名，只登记本体时
    # used:no 只被这样引用会假绿。实跑 builtins.__import__/
    # Helper.help/iter_importers 后 sys.modules 有该模块；
    # code.compile_command is codeop.compile_command 同一
    # 函数。普通对象同名方法与变量参数不认。src/scripts 内
    # 此形零命中（git grep 核）。
    text = (
        "a = builtins.__import__(name='probepkg.sub')\n"
        "b = __builtins__.__import__(name='secondpkg')\n"
        "c = pydoc.Helper.help(h, 'thirdpkg.sub')\n"
        "d = Helper.help(h, request='fourthpkg')\n"
        "e = pkgutil.iter_importers('fifthpkg.sub')\n"
        "f = _pkgutil.iter_importers(fullname='sixthpkg')\n"
        "g = code.compile_command('import seventhpkg')\n"
        "h = code.compile_command(source='from eighthpkg import x')\n"
        "i = cache.help(h, 'not_a_pkg')\n"
        "j = cache.iter_importers('not_b_pkg')\n"
        "k = builtins.__import__(name=modname)\n"
        "l = pkgutil.iter_importers(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg", "eighthpkg",
    }


def test_scanner_detects_positional_package_anchor_imports():
    # 位置形 package 锚点面（registry84）：import_module/
    # find_spec 的第二参 package 按包名字面量定相对导入根，
    # 此前只认 package= 关键字形，位置形漏认；src 内
    # _import_module 别名形（from importlib import
    # import_module as _import_module）同族。签名 inspect
    # 实查 (name, package=None)；实跑 import_module(
    # '.decoder', 'json') 后 sys.modules 有 json.decoder。
    # 普通对象同名方法与变量参数不认。
    text = (
        "a = importlib.import_module('.sub', 'probepkg')\n"
        "b = import_module('.sub', 'secondpkg')\n"
        "c = importlib.util.find_spec('.sub', 'thirdpkg')\n"
        "d = find_spec('.sub', 'fourthpkg')\n"
        "e = _import_module('.sub', 'fifthpkg')\n"
        "f = _find_spec('.sub', package='sixthpkg')\n"
        "g = _import_module('seventhpkg.sub')\n"
        "h = cache.import_module('.sub', 'not_a_pkg')\n"
        "i = importlib.import_module('.sub', pkg_var)\n"
        "j = cache.find_spec('.sub', 'not_b_pkg')\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }


def test_scanner_detects_pytest_importorskip_imports():
    # pytest 按名导入面（registry85）：pytest.importorskip
    # 的 modname 按点分名字面量真导入模块（缺失才 skip），
    # 是 import_module/find_spec 同族，只登记 import 行时
    # used:no 只被这样引用会假绿。签名 inspect 实查
    # importorskip(modname, minversion=None, reason=None)；
    # 实跑 importorskip('email.parser') 后 sys.modules 有
    # 该模块。普通对象同名方法与变量参数不认。src/scripts
    # 内此形零命中（git grep 核）。
    text = (
        "a = pytest.importorskip('probepkg.sub')\n"
        "b = importorskip('secondpkg')\n"
        "c = pytest.importorskip(modname='thirdpkg.sub')\n"
        "d = importorskip(modname='fourthpkg')\n"
        "e = cache.importorskip('not_a_pkg')\n"
        "f = pytest.importorskip(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
    }


def test_scanner_detects_bootstrap_private_name_imports():
    # bootstrap/runpy 私有按名面（registry86）：
    # importlib._bootstrap._find_and_load/_find_spec 与
    # runpy._run_module_as_main 的 name/mod_name 按点分名
    # 字面量真导入/探活模块，是 import_module/find_spec/
    # runpy.run_module 同族，只登记公开名漏认假绿。签名
    # inspect 实查 _find_and_load(name, import_)、
    # _find_spec(name, path, target=None)、
    # _run_module_as_main(mod_name, alter_argv=True)；实跑
    # _find_and_load('email.parser', __import__) 后
    # sys.modules 有该模块。普通对象与变量参数不认。
    # src/scripts 内此形零命中（git grep 核）。
    text = (
        "a = importlib._bootstrap._find_and_load('probepkg.sub', __import__)\n"
        "b = _find_and_load('secondpkg', __import__)\n"
        "c = importlib._bootstrap._find_spec('thirdpkg.sub', None)\n"
        "d = runpy._run_module_as_main('fourthpkg')\n"
        "e = _run_module_as_main(mod_name='fifthpkg.sub')\n"
        "f = cache._find_and_load('not_a_pkg', __import__)\n"
        "g = runpy._run_module_as_main(mod_name)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg",
    }


def test_scanner_detects_bootstrap_engine_name_imports():
    # bootstrap 内部按名余面（registry87）：_gcd_import
    # （__import__ 引擎本体）/_find_and_load_unlocked/
    # _builtin_from_name/_bootstrap._resolve_name 的
    # name/package 按点分名字面量真导入/锚定模块，是
    # registry86 私有面同族，只登记 _find_and_load/
    # _find_spec 漏认假绿。签名 inspect 实查见登记处
    # 注释；实跑 _gcd_import('email.parser') 后
    # sys.modules 有该模块。裸 _resolve_name 与 src
    # 自家函数同名不登记。普通对象与变量参数不认。
    # src/scripts 内此形零命中（git grep 核，
    # _resolve_name 命中均为自家函数定义/调用）。
    text = (
        "a = importlib._bootstrap._gcd_import('probepkg.sub')\n"
        "b = _gcd_import(name='secondpkg')\n"
        "c = importlib._bootstrap._find_and_load_unlocked('thirdpkg.sub', __import__)\n"
        "d = _builtin_from_name('fourthpkg')\n"
        "e = importlib._bootstrap._resolve_name('.sub', 'fifthpkg', 1)\n"
        "f = _bootstrap._gcd_import('.sub', package='sixthpkg')\n"
        "g = cache._gcd_import('not_a_pkg')\n"
        "h = _gcd_import(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg",
    }


def test_scanner_detects_frozen_alias_name_imports():
    # frozen 别名链按名面（registry88）：_frozen_importlib
    # 与 importlib._bootstrap 同一模块、_frozen_importlib_
    # external 与 importlib._bootstrap_external 同一模块
    # （实查 is True），经 frozen 链的 _gcd_import/
    # _find_and_load 与外部 loader 构造按名字面量真导入/
    # 加载，importlib._bootstrap._new_module/ModuleSpec
    # 按名造模块/spec，是 registry86/87 私有面与
    # machinery loader 同族，只登记 _bootstrap/machinery
    # 链漏认假绿。实跑 _frozen_importlib._gcd_import(
    # 'json.decoder') 后 sys.modules 有该模块。普通对象
    # 与变量参数不认。src/scripts 内此形零命中。
    text = (
        "a = _frozen_importlib._gcd_import('probepkg.sub')\n"
        "b = _frozen_importlib._find_and_load('secondpkg', __import__)\n"
        "c = _frozen_importlib_external.SourceFileLoader('thirdpkg', path)\n"
        "d = importlib._bootstrap_external.NamespaceLoader('fourthpkg', [], None)\n"
        "e = _frozen_importlib.ModuleSpec('fifthpkg', None)\n"
        "f = importlib._bootstrap._new_module('sixthpkg')\n"
        "g = _frozen_importlib._gcd_import('.sub', package='seventhpkg')\n"
        "h = cache._gcd_import('not_a_pkg')\n"
        "i = _frozen_importlib._gcd_import(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }

def test_scanner_detects_module_attribute_alias_name_imports():
    # 模块属性别名链按名面（registry89）：zipimport 暴露
    # _bootstrap/_bootstrap_external/_imp、importlib/util
    # 暴露 _imp、importlib.abc 暴露 _bootstrap_external，
    # 经别名链的 _gcd_import/loader 构造/_imp 探活按名
    # 字面量真导入/加载，是 registry88 frozen 链同族，
    # 只登记 frozen 链漏认假绿。实跑 zipimport._bootstrap.
    # _gcd_import('json.decoder') 后 sys.modules 有该模块。
    # 普通对象与变量参数不认。src/scripts 内此形零命中。
    text = (
        "a = zipimport._bootstrap._gcd_import('probepkg.sub')\n"
        "b = zipimport._bootstrap_external.SourceFileLoader('secondpkg', path)\n"
        "c = zipimport._imp.is_builtin('thirdpkg')\n"
        "d = importlib._imp.init_frozen('fourthpkg')\n"
        "e = importlib.util._imp.is_frozen('fifthpkg')\n"
        "f = importlib.abc._bootstrap_external.NamespaceLoader('sixthpkg', [], None)\n"
        "g = zipimport._bootstrap._gcd_import('.sub', package='seventhpkg')\n"
        "h = cache._gcd_import('not_a_pkg')\n"
        "i = zipimport._bootstrap._gcd_import(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "thirdpkg", "fourthpkg",
        "fifthpkg", "sixthpkg", "seventhpkg",
    }


def test_scanner_detects_pkg_resources_provider_script_name_literals():
    # pkg_resources provider/脚本按名面（registry90）：
    # get_provider 的 moduleOrReq 按模块名字面量真导入、
    # run_script/run_main 的 requires 按发行名字面量定位
    # 发行版，是 get_distribution/load_entry_point 同族，
    # 只登记那几面漏认假绿。实跑 get_provider('xml.etree')
    # 后 sys.modules 有该模块。普通对象与变量参数不认。
    # src/scripts 内此形零命中。
    text = (
        "a = pkg_resources.get_provider('probepkg.sub')\n"
        "b = _pkg_resources.get_provider(moduleOrReq='secondpkg')\n"
        "c = pkg_resources.run_script('third-pkg', 'tool')\n"
        "d = _pkg_resources.run_main(requires='fourthpkg', script_name='tool')\n"
        "e = cache.get_provider('not_a_pkg')\n"
        "f = pkg_resources.get_provider(modname)\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "third_pkg", "fourthpkg",
    }


def test_scanner_detects_requirement_parse_name_literals():
    # Requirement.parse/parse_requirements 按发行名面
    # （registry91）：Requirement.parse(s) 是 Requirement(s)
    # 构造的类方法等价面、parse_requirements(strs) 按发行名
    # 字面量列表批量解析，是 Requirement 构造同族，只登记
    # 构造漏认假绿。裸 parse_requirements 是自家函数名、
    # 普通对象与变量参数不认。src/scripts 内此形零命中
    # （裸 parse_requirements 为自家函数）。
    text = (
        "a = pkg_resources.Requirement.parse('probepkg>=1')\n"
        "b = _pkg_resources.Requirement.parse(s='secondpkg')\n"
        "c = Requirement.parse('third-pkg>=2')\n"
        "d = list(pkg_resources.parse_requirements("
        "['fourthpkg>=1', 'fifth-pkg']))\n"
        "e = list(_pkg_resources.parse_requirements(strs=('sixthpkg',)))\n"
        "f = cache.Requirement.parse('not_a_pkg')\n"
        "g = pkg_resources.Requirement.parse(reqname)\n"
        "h = list(parse_requirements(['ownpkg']))\n"
    )
    assert _roots_from_text(text) == {
        "probepkg", "secondpkg", "third_pkg", "fourthpkg",
        "fifth_pkg", "sixthpkg",
    }
