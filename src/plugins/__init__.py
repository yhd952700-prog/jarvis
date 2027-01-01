"""Plugins 包 —— JARVIS AI-OS 的插件实现集。

包含：
- ``base``：所有插件必须实现的 ``Plugin`` 抽象基类（即内核层别名成的
  ``PluginInterface``）；
- ``manager``：插件加载与管理；登记唯一权威在 ``src.kernels.plugin``；
- ``builtin``：随系统发布、可被插件加载器真实加载的内置插件。
"""

# Name-collision bridge (2026-12-31, route F root cause): the repo-root
# chat-plugins package is also named ``plugins`` (plugins/regex/...).
# tests/conftest.py puts src/ first on sys.path, so bare ``import plugins``
# binds THIS package and ``plugins.regex`` raised ModuleNotFoundError at
# collection on clean runners. Extending __path__ with the repo-root
# plugins/ directory makes both trees resolve under the one name, by
# declaration in the package itself -- never via a temporary PYTHONPATH.
# Production code still loads root plugins as ``jarvis_chat_plugins``
# (src/ai/tools/plugin_tools.py); renaming either tree needs its own ruling.
# See docs/testing/CI-TEST-ENVIRONMENT.md.
from pathlib import Path as _Path

_root_plugins = _Path(__file__).resolve().parents[2] / "plugins"
# ``import src.plugins.__init__`` (guardrails import sweep) executes
# this file as a plain submodule with no __path__; only the package
# execution carries one.
_pkg_path = globals().get("__path__")
if _pkg_path is not None and _root_plugins.is_dir() \
        and str(_root_plugins) not in _pkg_path:
    _pkg_path.append(str(_root_plugins))
