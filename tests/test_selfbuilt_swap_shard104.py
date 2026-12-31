"""shard104: startup_probe sandbox files via atomic_write sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/upgrade/startup_probe.py"
def test_probe_files_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    for bad in ('(src_dir / "__init__.py").write_text(',
                "runner.write_text(_RUNNER",
                'stop_file.write_text("stop"'):
        assert bad not in text
def test_probe_files_use_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    for good in ('atomic_write_text(src_dir / "__init__.py", "")',
                 "atomic_write_text(runner, _RUNNER)",
                 'atomic_write_text(stop_file, "stop")',
                 "from ..common.atomic_write import atomic_write_text"):
        assert good in text
