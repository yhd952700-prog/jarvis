"""guard/value cluster7: path:line mask must not backtrack
quadratically over a long plain token (critique long
strengths timed out in CI); the mask still exempts real
path:line refs and long labelled secrets still refuse."""
import time

from src.common.profile_value import _bare_identifier_shape
from src.common.score_value import critique_text_or_none
from src.common.session_value import secret_shaped_text


def test_long_plain_token_no_quadratic_backtrack():
    start = time.process_time()
    assert _bare_identifier_shape("x" * 20000) is False
    assert secret_shaped_text("word " + "x" * 20000) is False
    assert time.process_time() - start < 2.0


def test_path_line_ref_still_exempt():
    assert _bare_identifier_shape("src/common/policy.py:225") is True
    assert secret_shaped_text("see src/common/policy.py:225 ok") is False


def test_long_labelled_secret_still_refused():
    assert critique_text_or_none(
        "x" * 2000 + " magic_link ABC123456789 " + "y" * 1000) is None
    assert critique_text_or_none(
        "x" * 3000 + " sk-" + "A" * 40) is None
