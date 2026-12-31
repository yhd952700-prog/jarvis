"""Coverage evidence must not be a decorative external upload.

ci-cd's test job ran the real coverage gate (--cov-fail-under=80) and
then "Upload coverage" via codecov-action with no with: block at all:
no token, no use_oidc, and fail_ci_if_error unset (the action default
is false). Codecov has required auth since v4, so the upload could
only fail -- softly, step green, nothing uploaded, no badge anywhere
in the repo consuming it. A green step that publishes nothing is the
fake-evidence shape every other gate here rejects. The coverage.xml
now uploads as a run artifact (if-no-files-found: error), and any
future external coverage upload must fail CI on error and carry auth.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF_DIR = ROOT / ".github" / "workflows"


def _steps(text):
    return re.split(r"^      - ", text, flags=re.M)[1:]


def test_no_decorative_external_coverage_upload():
    for wf in sorted(WF_DIR.glob("*.yml")):
        for step in _steps(wf.read_text()):
            if "codecov/codecov-action@" not in step:
                continue
            assert "fail_ci_if_error: true" in step, (
                f"{wf.name}: codecov upload without fail_ci_if_error "
                "reports green while publishing nothing"
            )
            assert "token:" in step or "use_oidc: true" in step, (
                f"{wf.name}: codecov upload without token/OIDC cannot "
                "authenticate; the upload is decorative"
            )


def test_coverage_xml_kept_as_run_artifact():
    text = (WF_DIR / "ci-cd.yml").read_text()
    # cluster41: the threshold lives in the coverage combine job
    # (coverage report --fail-under=80 over 32 shard data files); the
    # old serial --cov-fail-under=80 rerun never produced a verdict.
    assert "coverage report --fail-under=80" in text, (
        "coverage gate must stay"
    )
    blocks = [s for s in _steps(text) if "name: coverage-xml" in s]
    assert len(blocks) == 1, "coverage.xml must upload as one artifact"
    block = blocks[0]
    assert "actions/upload-artifact@" in block
    assert "path: coverage.xml" in block
    assert "if-no-files-found: error" in block, (
        "missing coverage.xml must fail, not silently skip evidence"
    )
    assert "retention-days: 7" in block
