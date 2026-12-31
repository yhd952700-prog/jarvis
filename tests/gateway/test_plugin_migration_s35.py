"""S3-5 插件终账：plugin_migration 分类口径复核的回归测试。

S3-3 的 classify 是粗 AST 口径（import socket/urllib 即判联网、任一
第三方导入即判依赖阻塞、任一 __init__ 容器即判有状态），S3-5 逐个
源码复核后改为实证口径：

- 联网只认真实联网调用点 / requires_internet 声明；socket 本地换算
  与 urllib.parse 纯解析不算联网；真联网经入口 network:true +
  带 network 标记审批放行；凭据键把守核心能力的仍 blocked。
- 第三方依赖只认模块级硬导入；守卫式可选导入不阻塞。
- 文件写只认固定位置写与子进程；调用方参数路径的写不阻塞。
- 实例状态按写入点分 cache/derived/config（不阻塞）与 data（阻塞）。
"""

import os
import textwrap

import pytest

from src.gateway.plugin_migration import _analyze, classify, convert_plugin, inventory

REPO_PLUGINS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "plugins")
)


def _classify_source(tmp_path, source: str):
    path = tmp_path / "synthetic_plugin.py"
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    return classify(_analyze(str(path)))


_HEADER = '''
from ..plugin_base import BasePlugin, PluginMetadata


class SyntheticPlugin(BasePlugin):
    def __init__(self):
        super().__init__(PluginMetadata(
            name="synthetic", version="1.0.0", description="s",
            author="t", categories=["utility"], keywords=[],
            requires_internet={internet}, dependencies=[],
        ))
{extra}
'''


def _src(internet="False", extra=""):
    return _HEADER.format(internet=internet, extra=extra)


# ------------------------------------------------------------------ #
# 真实插件：25 个 blocked 的终账分类
# ------------------------------------------------------------------ #
EXPECTED = {
    # 原 blocked_stateful：写入点复核为派生/缓存/配置 → 可迁
    "anagram": "migratable",
    "currency": "migratable",
    "gitignore": "migratable",
    "markdown": "migratable",
    "markdown_table": "migratable",
    "morse": "migratable",
    "regex": "migratable",
    "translate": "migratable",
    # 原 blocked_stateful：跨调用累积数据 → 仍阻塞
    "calendar": "blocked_stateful",
    "dice": "blocked_stateful",
    "notes": "blocked_stateful",
    "todo": "blocked_stateful",
    # 原 blocked_network
    "ip_address": "migratable",   # 只有 socket.inet_pton/inet_ntop 本地换算
    "url": "migratable",          # 只有 urllib.parse 纯解析
    "qrcode": "migratable",       # urllib.parse.quote + 守卫式可选依赖
    "web_scraper": "migratable",  # 真联网，经 network:true + 联网审批放行
    "rss": "blocked_stateful",    # 联网口径已通，但 _seen_items 跨调用去重数据无处外置
    "weather": "blocked_network",  # 联网 + api_key 凭据键，技能入口无配置通道
    # 原 blocked_third_party_deps：全为守卫式可选导入 → 可迁
    "audio": "migratable",
    "excel": "migratable",
    "image": "migratable",
    "pdf": "migratable",
    "xml": "migratable",
    # 原 blocked_file_io：写目标源自调用方参数 → 可迁
    "base64": "migratable",
    # 子进程写盘不经审计钩子 → 仍阻塞
    "video": "blocked_file_io",
}


def test_blocked_25_final_verdicts():
    rows = {row["plugin"]: row for row in inventory(REPO_PLUGINS)}
    assert len(rows) == 60
    for name, status in EXPECTED.items():
        assert rows[name]["status"] == status, (name, rows[name]["status"], rows[name]["reason"])
    assert sum(1 for r in rows.values() if r["status"] == "migratable") == 53
    assert rows["web_scraper"]["needs_network"] is True
    assert rows["rss"]["needs_network"] is True
    assert rows["ip_address"]["needs_network"] is False
    assert rows["url"]["needs_network"] is False


def test_previously_migrated_35_unchanged():
    rows = {row["plugin"]: row for row in inventory(REPO_PLUGINS)}
    for name in (
        "barcode changelog chess code_formatter compression cron csv diff emoji "
        "encryption_classic enigma json leetcode license lorem poker pronounceable "
        "sentiment summarizer timezone toml units yaml brainfuck caesar color hash "
        "number_base palindrome password roman_numeral semver slug uuid vigenere"
    ).split():
        assert rows[name]["status"] == "migratable", name
        assert rows[name]["needs_network"] is False, name


# ------------------------------------------------------------------ #
# 合成插件：口径边界
# ------------------------------------------------------------------ #
def test_hard_top_level_third_party_import_blocks(tmp_path):
    verdict = _classify_source(tmp_path, "import numpy\n" + _src())
    assert verdict["status"] == "blocked_third_party_deps"


def test_guarded_optional_import_does_not_block(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def initialize(self, config=None):
        try:
            import numpy
            self._has = True
        except ImportError:
            self._has = False
"""))
    assert verdict["status"] == "migratable"


def test_socket_local_conversion_is_not_network(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def check(self, ip):
        import socket
        return socket.inet_pton(socket.AF_INET6, ip)
"""))
    assert verdict["status"] == "migratable"
    assert verdict["needs_network"] is False


def test_real_network_call_marks_needs_network(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def fetch(self, url):
        import requests
        return requests.get(url, timeout=5)
"""))
    assert verdict["status"] == "migratable"
    assert verdict["needs_network"] is True


def test_credential_gated_network_blocks(tmp_path):
    verdict = _classify_source(tmp_path, _src(internet="True", extra="""
    def initialize(self, config=None):
        if config:
            self._api_key = config.get("api_key", "")
"""))
    assert verdict["status"] == "blocked_network"


def test_fixed_path_write_blocks(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def dump(self):
        with open("/var/tmp/fixed.txt", "w") as fh:
            fh.write("x")
"""))
    assert verdict["status"] == "blocked_file_io"


def test_caller_path_write_does_not_block(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def dump(self, filepath):
        with open(filepath, "wb") as fh:
            fh.write(b"x")
"""))
    assert verdict["status"] == "migratable"


def test_subprocess_blocks(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
    def run_it(self):
        import subprocess
        return subprocess.run(["ls"])
"""))
    assert verdict["status"] == "blocked_file_io"


def test_data_state_blocks(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
        self._items = {}

    def add(self, key, value):
        self._items[key] = value
"""))
    assert verdict["status"] == "blocked_stateful"


def test_cache_state_does_not_block(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
        self._pattern_cache = {}

    def get(self, key, factory):
        if key not in self._pattern_cache:
            self._pattern_cache[key] = factory(key)
        return self._pattern_cache[key]
"""))
    assert verdict["status"] == "migratable"


def test_derived_state_does_not_block(tmp_path):
    verdict = _classify_source(tmp_path, _src(extra="""
        self._index = {}

    def initialize(self, config=None):
        self._index = {w: w for w in ["a", "b"]}
"""))
    assert verdict["status"] == "migratable"


# ------------------------------------------------------------------ #
# 转换产物：network 声明随插件
# ------------------------------------------------------------------ #
def test_convert_emits_network_flag(tmp_path):
    out = str(tmp_path / "converted")
    web = convert_plugin(REPO_PLUGINS, "web_scraper", out)
    with open(os.path.join(web["package_dir"], "SKILL.md"), encoding="utf-8") as fh:
        assert "network: true" in fh.read()
    plain = convert_plugin(REPO_PLUGINS, "anagram", out)
    with open(os.path.join(plain["package_dir"], "SKILL.md"), encoding="utf-8") as fh:
        assert "network: false" in fh.read()


def test_convert_still_refuses_blocked(tmp_path):
    with pytest.raises(ValueError):
        convert_plugin(REPO_PLUGINS, "todo", str(tmp_path / "converted"))
    with pytest.raises(ValueError):
        convert_plugin(REPO_PLUGINS, "weather", str(tmp_path / "converted"))
