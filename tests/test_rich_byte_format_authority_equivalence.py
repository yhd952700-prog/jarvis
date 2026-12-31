"""rich 字节大小格式化唯一权威等价/负测（全球扩展第二十五批分片 B）。

旧面五处手写 1024 单位循环：artifacts/cli ``_fmt_bytes``、
backup/backup_manager ``size_human``/``total_size_human``、
cli/status_commands ``_fmt_bytes``、desktop/diagnostics ``format_bytes``。
探针实测旧缺陷：NaN/inf 五面照单全收印 ``nan GB``/``inf TB`` 等；
负数四面四样（诊断钳 0、其余印负大小）；bool 当 1 B；超大值封顶
不一致（诊断封 GB 印 ``1048576.0 GB``、artifacts/status 封 TB、
backup 封 PB）；诊断面字符串输入直接 TypeError 崩溃。

新单出口 ``src.common.byte_format``：单位选取归 rich
``rich.filesize.pick_unit_and_suffix``（MIT，锁 15.0.0，已声明
used:yes，本批为 filesize 面扩面），外壳只做产品契约（有限非负
数值门、既有小数位/单位拼写版式、坏输入 fail-closed）。
"""

from __future__ import annotations

import pytest

from src.common.byte_format import ByteFormatError, format_byte_size


# ---------------------------------------------------------------------------
# 等价：既有版式逐字保持（旧输出为基准）
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "value,expected",
    [
        (0, "0 B"),
        (512, "512 B"),
        (1023, "1023 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (5 * 1024 * 1024, "5.0 MB"),
        (1024**3, "1.0 GB"),
        (1024**4, "1.0 TB"),
    ],
)
def test_integer_bytes_style_equivalence(value, expected) -> None:
    # artifacts/cli 与 desktop/diagnostics 既有版式：B 整数、其余 1 位小数
    assert format_byte_size(value, decimals=1, integer_bytes=True) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, "0.00 B"),
        (512, "512.00 B"),
        (1024, "1.00 KB"),
        (1536, "1.50 KB"),
        (5 * 1024 * 1024, "5.00 MB"),
        (1024**4, "1.00 TB"),
        (1024**5, "1.00 PB"),
    ],
)
def test_backup_style_equivalence(value, expected) -> None:
    assert format_byte_size(value, decimals=2) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, "0.0 B"),
        (512, "512.0 B"),
        (512.9, "512.9 B"),
        (1024, "1.0 KiB"),
        (1536, "1.5 KiB"),
        (5 * 1024 * 1024, "5.0 MiB"),
        (1024**4, "1.0 TiB"),
    ],
)
def test_status_binary_units_style_equivalence(value, expected) -> None:
    assert format_byte_size(value, decimals=1, binary_units=True) == expected


def test_huge_values_extend_units_not_cap() -> None:
    # 旧面封顶不一致（GB/TB/PB 三样），现统一进位到 EB/EiB
    assert format_byte_size(1024**5, decimals=1, integer_bytes=True) == "1.0 PB"
    assert format_byte_size(1024**6, decimals=2) == "1.00 EB"
    assert format_byte_size(1024**6, decimals=1, binary_units=True) == "1.0 EiB"
    assert format_byte_size(3 * 1024**6, decimals=1) == "3.0 EB"


# ---------------------------------------------------------------------------
# 负测：旧缺陷 fail-closed
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "bad",
    [
        -1,
        -5.0,
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        None,
        "512",
        b"512",
        [512],
        {"size": 512},
    ],
)
def test_invalid_values_fail_closed(bad) -> None:
    with pytest.raises(ByteFormatError):
        format_byte_size(bad)


@pytest.mark.parametrize("bad_decimals", [-1, 7, 1.5, True, "1", None])
def test_invalid_decimals_fail_closed(bad_decimals) -> None:
    with pytest.raises(ByteFormatError):
        format_byte_size(512, decimals=bad_decimals)


# ---------------------------------------------------------------------------
# 调用面契约：坏输入回各自既有兜底文案，绝不印 nan/负大小/崩溃
# ---------------------------------------------------------------------------

def test_artifacts_cli_contract() -> None:
    from src.artifacts.cli import _fmt_bytes

    assert _fmt_bytes(None) == "-"
    assert _fmt_bytes(1536) == "1.5 KB"
    assert _fmt_bytes(-5) == "-"
    assert _fmt_bytes(float("nan")) == "-"


def test_status_commands_contract() -> None:
    from src.cli.status_commands import _fmt_bytes

    assert _fmt_bytes(None) == "未知"
    assert _fmt_bytes("x") == "未知"
    assert _fmt_bytes(-5) == "未知"
    assert _fmt_bytes(float("inf")) == "未知"
    assert _fmt_bytes(1536) == "1.5 KiB"


def test_diagnostics_contract() -> None:
    from src.desktop.diagnostics import format_bytes

    assert format_bytes(512) == "512 B"
    assert format_bytes(1536) == "1.5 KB"
    assert format_bytes(5 * 1024 * 1024) == "5.0 MB"
    assert format_bytes(-5) == "0 B"
    assert format_bytes(float("nan")) == "0 B"
    assert format_bytes("512") == "0 B"  # type: ignore[arg-type]


def test_backup_contract() -> None:
    from src.backup.backup_manager import BackupMetadata, BackupStatistics

    meta = object.__new__(BackupMetadata)
    meta.size_bytes = 1536
    assert meta.size_human == "1.50 KB"
    meta.size_bytes = -5
    assert meta.size_human == "未知"
    meta.size_bytes = float("nan")  # type: ignore[assignment]
    assert meta.size_human == "未知"

    stats = BackupStatistics(total_size_bytes=5 * 1024 * 1024)
    assert stats.total_size_human == "5.00 MB"
    stats.total_size_bytes = -1
    assert stats.total_size_human == "未知"
