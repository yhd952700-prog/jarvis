"""yaml-check 20261227 guards: config parse shapes fail-closed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_yaml_value_rejects_alias_dup_oversize_nonmapping():
    from src.common.yaml_value import (
        environment_name, parse_yaml_mapping, parse_yaml_text,
    )
    assert parse_yaml_mapping("a: 1\n") == {"a": 1}
    assert parse_yaml_mapping("") == {}
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: &x [1]\nb: *x\n")  # alias expansion
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: 1\na: 2\n")  # duplicate key last-wins
    with pytest.raises(ValueError):
        parse_yaml_mapping("- just\n- a\n- list\n")
    with pytest.raises(ValueError):
        parse_yaml_mapping("a: " + "x" * 5000, max_bytes=1024)
    with pytest.raises(ValueError):
        parse_yaml_text("a: [unclosed\n")
    assert environment_name("../../etc/passwd") == "development"
    assert environment_name(" Production ") == "production"
    assert environment_name("prod-1_eu") == "prod-1_eu"
    assert environment_name("") == "development"
    assert environment_name("x" * 200) == "development"


def test_gateway_env_traversal_and_yaml_shapes(tmp_path, monkeypatch):
    from src.gateway import main as gw
    outside = tmp_path / "evil.yaml"
    outside.write_text("app:\n  environment: pwned\n", encoding="utf-8")
    monkeypatch.setenv("APP_ENV", "../../evil")
    cfg = gw._load_runtime_config_uncached()
    assert cfg["environment"] != "../../evil"
    dup = tmp_path / "dup.yaml"
    dup.write_text("a: 1\na: 2\n", encoding="utf-8")
    assert gw._read_yaml(dup) == {}
    alias = tmp_path / "alias.yaml"
    alias.write_text("a: &x [1]\nb: *x\n", encoding="utf-8")
    assert gw._read_yaml(alias) == {}


def test_plugin_env_traversal(tmp_path, monkeypatch):
    from src.kernels.plugin import _read_plugins_config
    monkeypatch.setenv("APP_ENV", "../../../tmp/evil")
    assert isinstance(_read_plugins_config(), dict)


def test_config_manager_reads_yaml_and_rejects_dup(tmp_path, monkeypatch):
    import src.config_manager as cm
    (tmp_path / "app.yaml").write_text("feature:\n  enabled: true\n", encoding="utf-8")
    (tmp_path / "bad.yml").write_text("a: 1\na: 2\n", encoding="utf-8")
    monkeypatch.setattr(cm, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cm, "ENV_FILE", tmp_path / "none.env")
    mgr = cm.ConfigManager.__new__(cm.ConfigManager)
    mgr._env_configs, mgr._file_configs = {}, {}
    mgr._load_config_files()
    assert mgr._file_configs.get("app") == {"feature": {"enabled": True}}
    assert "bad" not in mgr._file_configs


def test_pipeline_config_shapes(tmp_path):
    from src.pipelines.builder import PipelineBuilder
    for bad in ["x", None, [], {"stages": "abc"}, {"name": 123, "stages": []},
                {"stages": [{"type": 123}]}, {"stages": ["x"]}]:
        with pytest.raises((ValueError, TypeError)):
            PipelineBuilder.from_config(bad)
    p = tmp_path / "pipe.yaml"
    p.write_text("name: t\nstages: []\n", encoding="utf-8")
    assert PipelineBuilder.from_yaml_file(str(p)) is not None
    p.write_text("- not\n- mapping\n", encoding="utf-8")
    with pytest.raises((ValueError, TypeError)):
        PipelineBuilder.from_yaml_file(str(p))
    p.write_text("name: a\nname: b\nstages: []\n", encoding="utf-8")
    with pytest.raises((ValueError, TypeError)):
        PipelineBuilder.from_yaml_file(str(p))


def test_dataguard_no_content_echo_and_bounded(tmp_path):
    from src.upgrade.dataguard import verify_data_paths
    f = tmp_path / "x.yaml"
    f.write_text("secret_key: hunter2secret\nbad: [unclosed\n", encoding="utf-8")
    report = verify_data_paths([tmp_path])
    assert not report.ok
    assert all("hunter2secret" not in i.detail for i in report.issues)
    big = tmp_path / "big.yaml"
    big.write_text("a: " + "x" * (2 * 1024 * 1024) + "\n", encoding="utf-8")
    report = verify_data_paths([big])
    assert not report.ok


def test_logging_and_roster_and_contract_shapes(tmp_path):
    from src.common.backend_suggest_a import contract_status
    spec = tmp_path / "openapi.yaml"
    spec.write_text("- not\n- mapping\n", encoding="utf-8")
    assert contract_status(spec)["available"] is False
    spec.write_text("paths:\n  /a: {}\npaths:\n  /b: {}\n", encoding="utf-8")
    assert contract_status(spec)["available"] is False
