"""shard12 guard: orphan pipeline_value judgement deleted, no dangling imports."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_pipeline_value_deleted():
    assert not (ROOT / "src/common/pipeline_value.py").exists()


def test_no_pipeline_value_imports_remain():
    offenders = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == "test_selfbuilt_swap_shard12.py":
                continue
            if "pipeline_value" in path.read_text(errors="ignore"):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
