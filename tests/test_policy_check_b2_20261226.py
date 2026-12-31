"""policy-check-b 续 guards: selfmod path/gate canonicalisation."""
import pytest

from src.selfmod.gates import (
    classify_frontend_change, diff_stat, forbidden_reason,
    parse_test_counts, scan_added_lines,
)
from src.selfmod.models import FileEdit
from src.selfmod.paths import PathPolicy
from src.selfmod.errors import PathNotAllowed


def test_dot_segment_cannot_bypass_blocked_prefix(tmp_path):
    p = PathPolicy(tmp_path)
    for raw in ("./src/security/abac.py", "src/./security/abac.py",
                "./tests/test_x.py", "src//security/abac.py"):
        with pytest.raises(PathNotAllowed):
            p.normalise(raw)
    assert p.normalise("./src/common/ok.py") == "src/common/ok.py"


def test_case_and_windows_trailing_cannot_bypass(tmp_path):
    p = PathPolicy(tmp_path)
    for raw in ("SRC/SECURITY/abac.py", "src/security./abac.py",
                "src/security /abac.py", "TESTS/test_x.py",
                "x/PACKAGE.JSON", "x/Conftest.py", "deploy/SERVER.PEM",
                "src/common/ok.py:ads", "src/common/ok.py\x00"):
        with pytest.raises(PathNotAllowed):
            p.normalise(raw)


def test_blocked_prefixes_shape(tmp_path):
    assert PathPolicy(tmp_path, blocked_prefixes="src/security") \
        .blocked_prefixes == ("src/security",)
    p = PathPolicy(tmp_path, blocked_prefixes=[None, 123, "", "./src/security/"])
    assert p.blocked_prefixes == ("src/security",)
    with pytest.raises(PathNotAllowed):
        p.normalise("src/security/x.py")


def test_gate_dotfiles_not_stripped():
    for raw in (".env", ".github/workflows/ci.yml", ".selfmod-state/x",
                "SRC/SECURITY/x.py", "./src/security/x.py",
                "../src/security/x.py", "x/.env.local"):
        assert forbidden_reason(raw), raw
    assert forbidden_reason("frontend/ok.tsx") is None
    assert forbidden_reason(None)
    assert forbidden_reason(123)


def test_gate_garbage_diff_fail_closed():
    edit = FileEdit(path="frontend/a.tsx", content="x")
    assert classify_frontend_change([edit], None)["tier"] == "major"
    assert classify_frontend_change(None, "")["tier"] == "non-frontend"
    assert scan_added_lines(None)
    assert diff_stat(None)["changed_lines"] == 0
    assert parse_test_counts(None) == {}
