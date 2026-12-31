"""PyYAML 唯一 YAML 解析权威等价/负测（全球扩展第九批分片B）。

src/config_manager._load_config_files 原手写双 regex 扁平解析
configs/*.yml：嵌套键拍平泄漏顶层、列表/类型全丢（值恒字符串）、
注释行亦捕获。PyYAML 已声明（pyproject pyyaml>=6.0.1、锁 6.0.3、
oss-registry used:yes 且 action 明示始终 safe_load），logging_config/
skill_import/gateway 等处已为 YAML 权威，本片收敛最后一处手写面。
契约保持：文件名 stem 作键前缀、逐文件失败跳过并打印、空文件空
dict、.json 路径不变；非 dict 文档 fail-closed 跳过不猜。
"""

from __future__ import annotations

import inspect

import pytest

import src.config_manager as config_manager
from src.config_manager import ConfigManager


def _load(tmp_path, monkeypatch, files):
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    monkeypatch.setattr(config_manager, "CONFIG_DIR", tmp_path)
    manager = object.__new__(ConfigManager)
    manager._file_configs = {}
    manager._load_config_files()
    return manager._file_configs


# ---------------------------------------------------------------- authority pin
def test_no_handwritten_yaml_parsing_remains():
    # Sole authority moved to common.yaml_value (yaml-check
    # 2026-12-27): bounded SafeLoader, no aliases/dup keys.
    # config_manager must delegate, never parse YAML itself.
    source = inspect.getsource(config_manager)
    assert "parse_yaml_mapping" in source
    assert "finditer" not in source
    assert "yaml.safe_load" not in source
    from src.common import yaml_value
    authority = inspect.getsource(yaml_value)
    assert "SafeLoader" in authority


# ---------------------------------------------------------------- flat equivalence
def test_flat_string_values_preserved(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {"app.yml": 'name: jarvis\nlabel: "hello world"\nmode: development\n'},
    )
    assert loaded == {
        "app": {"name": "jarvis", "label": "hello world", "mode": "development"}
    }


def test_json_files_still_load(tmp_path, monkeypatch):
    loaded = _load(tmp_path, monkeypatch, {"app.json": '{"port": 8080}'})
    assert loaded == {"app": {"port": 8080}}


def test_empty_yaml_file_is_empty_dict(tmp_path, monkeypatch):
    loaded = _load(tmp_path, monkeypatch, {"app.yml": ""})
    assert loaded == {"app": {}}


# ---------------------------------------------------------------- yaml semantics
def test_scalar_types_are_real_yaml_types(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {"app.yml": "port: 8080\nenabled: true\nratio: 0.7\nmissing:\n"},
    )
    assert loaded == {
        "app": {"port": 8080, "enabled": True, "ratio": 0.7, "missing": None}
    }


def test_nested_mapping_not_flattened(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {"app.yml": "server:\n  host: 127.0.0.1\n  port: 9000\nname: jarvis\n"},
    )
    assert loaded == {
        "app": {"server": {"host": "127.0.0.1", "port": 9000}, "name": "jarvis"}
    }
    assert "host" not in loaded["app"]


def test_list_values_preserved(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {"app.yml": "origins:\n  - http://localhost:3000\n  - https://example.com\n"},
    )
    assert loaded == {
        "app": {"origins": ["http://localhost:3000", "https://example.com"]}
    }


def test_comment_lines_not_captured(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path, monkeypatch, {"app.yml": "# port: 9999\nport: 8080 # real\n"}
    )
    assert loaded == {"app": {"port": 8080}}


def test_quoted_value_with_colon(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path, monkeypatch, {"app.yml": 'url: "http://127.0.0.1:8080/path"\n'}
    )
    assert loaded == {"app": {"url": "http://127.0.0.1:8080/path"}}


def test_duplicate_keys_last_wins(tmp_path, monkeypatch):
    # Superseded stricter contract (yaml-check): duplicate keys
    # are rejected fail-closed, never last-wins silently.
    loaded = _load(tmp_path, monkeypatch, {"app.yml": "port: 1\nport: 2\n"})
    assert loaded == {}


def test_anchors_and_merge_keys(tmp_path, monkeypatch):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {
            "app.yml": (
                "defaults: &defaults\n  retries: 3\n"
                "worker:\n  <<: *defaults\n  name: w1\n"
            )
        },
    )
    # Superseded stricter contract (yaml-check): anchors/merge
    # aliases are rejected (alias-expansion surface), file skipped.
    assert loaded == {}


# ---------------------------------------------------------------- fail-closed
@pytest.mark.parametrize(
    "content",
    [
        "- just\n- a\n- list\n",  # 非 dict 文档不猜
        "just a scalar\n",
        "42\n",
        "x: !!python/object/apply:os.system ['echo pwned']\n",  # safe_load 拒绝
        "a: [unclosed\n",  # 语法错误
        "\t- tab indent is invalid yaml\n",
    ],
)
def test_bad_documents_skipped_not_guessed(tmp_path, monkeypatch, content):
    loaded = _load(
        tmp_path,
        monkeypatch,
        {"bad.yml": content, "good.yml": "name: jarvis\n"},
    )
    assert "bad" not in loaded
    assert loaded["good"] == {"name": "jarvis"}
