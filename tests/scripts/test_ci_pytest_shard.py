"""CI 分片脚本的分区契约：互斥、并集恰为全量、计数均衡。

背景（2026-12-18）：ci.yml 的 test job 原串行跑全量约 14041 个用例 +
timeout 30min，结构性超时被 cancelled，下游门被 CRITICAL-5 watchdog
级联判红。改 12 片矩阵并行后，分片绝不能丢/重任何用例——本测试锁死
scripts/ci_pytest_shard.py 的 shard_slice 分区语义；真实全量收集的
计数对账由脚本运行时自检（解析数 != pytest 报告数即 exit 2）与 CI
日志每片 "runs X of Y" 承担。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_shard_module():
    spec = importlib.util.spec_from_file_location(
        "ci_pytest_shard", REPO_ROOT / "scripts" / "ci_pytest_shard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shard_mod = _load_shard_module()


@pytest.mark.parametrize("total,shards", [
    (36753, 32), (14041, 12), (14040, 12), (12, 12), (11, 12),
    (1, 12), (0, 12), (100, 1), (101, 7),
])
def test_shards_partition_full_collection(total, shards):
    nodeids = [f"tests/test_{i:05d}.py::test_case" for i in range(total)]
    slices = [shard_mod.shard_slice(nodeids, i, shards)
              for i in range(shards)]
    # 并集恰为全量（整文件贪心分配，片内保持排序）
    assert sorted(n for s in slices for n in s) == nodeids
    # 互斥：无重复
    assert sum(len(s) for s in slices) == total
    assert len({n for s in slices for n in s}) == total
    # 单测文件时计数均衡：任意两片相差至多 1
    sizes = [len(s) for s in slices]
    assert max(sizes) - min(sizes) <= 1


def test_shards_keep_files_whole_and_spread_heavy_files():
    """ci48: 字母连续切分把 skills/soc/startup 重文件堆进同一片
    (run 52556674611 shard 10/12 只跑 32% 即 45min cancelled)。
    整文件贪心分配必须:同文件不拆片、重文件分散、计数近均衡。"""
    nodeids = []
    # 4 个重文件(各 900)字母相邻 + 200 个轻文件(各 10)
    for f in range(4):
        nodeids += [f"tests/test_s{f}.py::test_{i}" for i in range(900)]
    for f in range(200):
        nodeids += [f"tests/test_a{f:03d}.py::test_{i}" for i in range(10)]
    nodeids.sort()
    slices = [shard_mod.shard_slice(nodeids, i, 32) for i in range(32)]
    # 同文件不拆片
    owner = {}
    for idx, sl in enumerate(slices):
        for n in sl:
            name = n.split("::", 1)[0]
            assert owner.setdefault(name, idx) == idx
    # 4 个重文件落在 4 个不同片
    assert len({owner[f"tests/test_s{f}.py"] for f in range(4)}) == 4
    # 计数近均衡:总 5600/32=175,最大片不超过重文件本身+轻文件填充
    sizes = [len(s) for s in slices]
    assert max(sizes) <= 900 + 10
    assert sum(sizes) == len(nodeids)


def test_shard_slice_rejects_out_of_range():
    with pytest.raises(ValueError):
        shard_mod.shard_slice(["a::b"], 12, 12)
    with pytest.raises(ValueError):
        shard_mod.shard_slice(["a::b"], 0, 0)
    with pytest.raises(ValueError):
        shard_mod.shard_slice(["a::b"], -1, 12)


def test_ci_workflow_shards_match_script_contract():
    """ci.yml 的矩阵分片数必须与命令里的 --shards 一致，且超时已放宽。

    矩阵腿数与 --shards 不一致会让某些分片无人跑（丢用例）或重复跑；
    这条把两处数字钉在一起，改一处漏一处即红。
    """
    ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8")
    assert "shard: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]" in ci
    assert "--shards 32" in ci
    assert "scripts/ci_pytest_shard.py" in ci
    # 串行全量直跑不得回归（那正是 30min 超时 cancelled 的根因）
    assert "python -m pytest tests/ -v --tb=short" not in ci


def test_shard_signal_death_named_not_opaque_241(monkeypatch, capsys):
    """CI 53208301051 shard31：pytest 被 SIGTERM，subprocess 报 -15，
    脚本原样返回使 shell 见 exit 241、无 FAILED 行可查。信号死亡
    必须点名并按 128+signal 退出（SIGTERM=143）。"""
    import subprocess as _sp

    monkeypatch.setattr(
        shard_mod, "collect_nodeids",
        lambda target: ["tests/test_a.py::test_one"])
    monkeypatch.setattr(
        shard_mod.subprocess, "run",
        lambda *a, **k: _sp.CompletedProcess(a[0], -15))
    rc = shard_mod.main(["--shard", "0", "--shards", "1", "tests/"])
    assert rc == 143
    assert "SIGTERM" in capsys.readouterr().err
