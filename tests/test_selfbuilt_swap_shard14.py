"""shard14 guard: orphan aggregation_value judgement deleted, no dangling imports."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_aggregation_value_deleted():
    assert not (ROOT / "src/common/aggregation_value.py").exists()


def test_no_aggregation_value_imports_remain():
    offenders = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == "test_selfbuilt_swap_shard14.py":
                continue
            if re.search(r"^\s*(?:from|import)\b[^\n]*\baggregation_value\b", path.read_text(errors="ignore"), re.M):  # import only; guard mentions are not imports
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
