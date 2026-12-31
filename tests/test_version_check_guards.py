"""version-check 残留面守卫：数据 schema 版本标记判定。

前批 version-check 管产品版一致性/运行时钉版，registry-check-b 管
版本/迁移注册表；本批管 dataversion 标记形状：垃圾 schema_version
绝不写出读不回的标记、"false" 绝不放行降级、容器绝不 repr 骑行。
"""
import json

import pytest

from src.upgrade.dataversion import (
    DataSchemaState, ensure_data_readable, read_data_schema,
    stamp_data_schema, target_data_schema,
)
from src.upgrade.errors import DataSchemaError


def _marker(tmp_path, **over):
    raw = {"schema": "jarvis.data-schema/1", "version": 9,
           "written_by": "9.0.0", "updated_at": "2026-01-01T00:00:00Z"}
    raw.update(over)
    (tmp_path / "data-schema.json").write_text(json.dumps(raw))
    return tmp_path


def test_stamp_garbage_schema_version_never_writes_corrupt_marker(tmp_path):
    for bad in (-5, 0, True, 2.9, "3", ["3"], None):
        with pytest.raises(DataSchemaError):
            stamp_data_schema(tmp_path, app_version="2.0.2",
                              schema_version=bad)
        assert not (tmp_path / "data-schema.json").exists()
    with pytest.raises(DataSchemaError):
        stamp_data_schema(tmp_path, app_version=["2.0.2"], schema_version=2)
    assert not (tmp_path / "data-schema.json").exists()
    state = stamp_data_schema(tmp_path, app_version="2.0.2", schema_version=2)
    assert read_data_schema(tmp_path) == state


def test_read_container_fields_not_repr_riding(tmp_path):
    _marker(tmp_path, written_by={"token": "x"}, updated_at=["t"])
    with pytest.raises(DataSchemaError):
        read_data_schema(tmp_path)
    _marker(tmp_path, written_by=None, updated_at=None)
    state = read_data_schema(tmp_path)
    assert state.written_by == "" and state.updated_at == ""


def test_allow_downgrade_false_string_never_bypasses(tmp_path):
    _marker(tmp_path)
    for bad in ("false", 1, ["yes"]):
        with pytest.raises(DataSchemaError):
            ensure_data_readable(tmp_path, target_schema=2,
                                 allow_downgrade=bad)
    assert ensure_data_readable(
        tmp_path, target_schema=2, allow_downgrade=True).version == 9
    with pytest.raises(DataSchemaError):
        ensure_data_readable(tmp_path, target_schema="2")
    with pytest.raises(DataSchemaError):
        ensure_data_readable(tmp_path, target_schema=True)


def test_target_data_schema_garbage_rejected_not_coerced():
    for bad in (True, 2.9, "3", -1, 0, ["3"]):
        with pytest.raises(DataSchemaError):
            target_data_schema(bad, release_version="1.0.0",
                               current_version="2.0.0")
    assert target_data_schema(3, release_version="1.0.0",
                              current_version="2.0.0") == 3
    # 无声明：降级保守 1、升级沿用当前；垃圾版本串保守 1 不崩不冒充
    assert target_data_schema(None, release_version="1.0.0",
                              current_version="2.0.0") == 1
    assert target_data_schema(None, release_version="3.0.0",
                              current_version="2.0.0") == 2
    assert target_data_schema(None, release_version=["9.9"],
                              current_version="2.0.0") == 1


def test_direct_state_garbage_rejected():
    iso = "2026-12-28T00:00:00+00:00"
    with pytest.raises(ValueError):
        DataSchemaState(schema=["x"], version=2, written_by="2.0",
                        updated_at=iso)
    with pytest.raises(ValueError):
        DataSchemaState(schema="jarvis.data-schema/1", version="9",
                        written_by="2.0", updated_at=iso)
    with pytest.raises(ValueError):
        DataSchemaState(schema="jarvis.data-schema/1", version=2,
                        written_by={"token": 1}, updated_at=iso)
    with pytest.raises(ValueError):
        DataSchemaState(schema="jarvis.data-schema/1", version=2,
                        written_by="2.0", updated_at="t")
    ok = DataSchemaState(schema="jarvis.data-schema/1", version=2,
                         written_by="2.0", updated_at=iso)
    assert ok.to_dict()["version"] == 2
