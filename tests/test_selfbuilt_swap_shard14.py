"""shard14 guard: orphan aggregation_value judgement deleted, no dangling imports."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_aggregation_value_deleted():
    assert not (ROOT / "src/common/aggregation_value.py").exists()


def test_no_aggregation_value_imports_remain():
    offenders = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == "test_selfbuilt_swap_shard14.py":
                continue
            if "aggregation_value" in path.read_text(errors="ignore"):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
