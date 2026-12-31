"""repay4-next24: tests of deleted src.pipelines must go with the face.

next16 deleted the 7293-line hand-written src/pipelines package but
left 12 test files whose only subject was that package; each has a
top-level ``from src.pipelines...`` import, so CI collection dies on
them. Mixed files that also test live code are left for later batches.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = [
    "tests/test_aggregation_check_20261227.py",
    "tests/test_builder_check_20261227.py",
    "tests/test_csv_check_20261227.py",
    "tests/test_pipeline_check_20261227.py",
    "tests/test_pipeline_check_b_20261227.py",
    "tests/test_pipeline_check_c_20261227.py",
    "tests/test_pipelines.py",
    "tests/test_pipelines_deep.py",
    "tests/test_sink_check_20261227.py",
    "tests/test_source_check_20261227.py",
    "tests/test_stage_check_20261228.py",
    "tests/test_transform_check_20261227.py",
]


def test_pipelines_only_tests_deleted():
    present = [rel for rel in FILES if (ROOT / rel).exists()]
    assert present == []


def test_shard_lists_have_no_deleted_tests():
    offenders = []
    shards = ROOT / "scripts/testshards/shards"
    if shards.is_dir():
        for p in sorted(shards.glob("*.txt")):
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip() in FILES:
                    offenders.append(f"{p.name}:{line.strip()}")
    assert offenders == []


def test_shard_and_workflow_test_refs_exist():
    """CI collection/孤儿簇硬门（2026-12-30）：分片清单与
    workflow 里写死的 tests/*.py 路径必须真实存在。删测试
    不同批删引用，pytest 收集期 exit 4 整片红（dual-engine
    breach_window、testshards S6-S9 九个已删文件即此病）。
    """
    import re

    offenders = []
    shards = ROOT / "scripts/testshards/shards"
    if shards.is_dir():
        for p in sorted(shards.glob("*.txt")):
            for line in p.read_text(encoding="utf-8").splitlines():
                rel = line.strip()
                if rel and not (ROOT / rel).exists():
                    offenders.append(f"{p.name}:{rel}")
    workflows = ROOT / ".github/workflows"
    if workflows.is_dir():
        for p in sorted(workflows.glob("*.yml")) + sorted(
                workflows.glob("*.yaml")):
            for rel in re.findall(r"tests/[\w./-]+\.py",
                                   p.read_text(encoding="utf-8")):
                if not (ROOT / rel).exists():
                    offenders.append(f"{p.name}:{rel}")
    assert offenders == []
