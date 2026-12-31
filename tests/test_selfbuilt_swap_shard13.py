"""shard13 guard: orphan mlops_value judgement deleted, no dangling imports."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_mlops_value_deleted():
    assert not (ROOT / "src/common/mlops_value.py").exists()


def test_no_mlops_value_imports_remain():
    offenders = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == "test_selfbuilt_swap_shard13.py":
                continue
            if re.search(r"^\s*(?:from|import)\b[^\n]*\bmlops_value\b", path.read_text(errors="ignore"), re.M):  # import only; guard mentions are not imports
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
