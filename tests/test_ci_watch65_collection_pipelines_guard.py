"""ci-watch65: pipelines face deleted (repay4-next16)配套 orphan tests removed.

Collection integrity went 45 -> 67 when the pipelines deletion synced
to public without its test配套. Pure pipelines tests are deleted;
mixed files keep their live-face sections only.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PURE_ORPHANS = [
    "test_aggregation_check_20261227.py",
    "test_builder_check_20261227.py",
    "test_csv_check_20261227.py",
    "test_pipeline_check_20261227.py",
    "test_pipeline_check_b_20261227.py",
    "test_pipeline_check_c_20261227.py",
    "test_pipeline_check_d_20261228.py",
    "test_pipeline_check_e_20261228.py",
    "test_pipeline_check_f_20261228.py",
    "test_pipelines.py",
    "test_pipelines_deep.py",
    "test_sink_check_20261227.py",
    "test_source_check_20261227.py",
    "test_source_check_d_20261228.py",
    "test_stage_check_20261228.py",
    "test_transform_check_20261227.py",
    "test_transform_check_c_20261228.py",
    "test_transform_check_d_20261228.py",
]

MIXED = [
    "test_jsonpointer_dot_path_authority_equivalence.py",
    "test_schema_check_guards.py",
    "test_callback_check_b_guards.py",
    "test_source_check_c_20261227.py",
]


def test_pipelines_face_and_pure_orphan_tests_gone():
    assert not (ROOT / "src" / "pipelines").exists()
    for name in PURE_ORPHANS:
        assert not (ROOT / "tests" / name).exists(), name


def test_mixed_files_no_pipelines_import():
    for name in MIXED:
        text = (ROOT / "tests" / name).read_text(encoding="utf-8")
        assert "from src.pipelines" not in text, name
        assert "import src.pipelines" not in text, name
        assert "from src.common import pipeline_value" not in text, name
        assert "from src.common.pipeline_value" not in text, name
