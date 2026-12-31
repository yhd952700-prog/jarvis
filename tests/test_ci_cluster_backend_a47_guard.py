"""Guard A47: parser-swap substring false positive, RMS blocks.

- ``"import re" not in src`` matched ``import read_bounded_bytes``
  (CI 52964883168 head cluster, 15 faces); the swap guard is now
  AST-level and also catches aliased/from imports.
- (epoch_not_yet_valid(False) was fixed by sibling other-a45
  during this batch; stripped here, not double-merged.)
- ``rms_volume`` shipped one IPC fact per sample; ~22k samples blew
  the payload cap, so a 2s/16k clip read as silence/too quiet.
"""
import math

import pytest

np = pytest.importorskip("numpy")


def test_parser_swap_guard_is_ast_level():
    import pathlib

    text = pathlib.Path(__file__).with_name(
        "test_real_job_mature_parser_swap_20261229.py").read_text(
            encoding="utf-8")
    assert "_assert_no_hand_regex" in text
    assert 'assert "import re" not in' not in text
    # The helper itself rejects real hand regex in every spelling
    # and accepts the bounded-read import that false-positived.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "parser_swap", pathlib.Path(__file__).with_name(
            "test_real_job_mature_parser_swap_20261229.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod._assert_no_hand_regex(
        "from src.common.atomic_write import read_bounded_bytes\n")
    for bad in ("import re\n", "import re as regex\n",
                "from re import findall\n", "x = re.findall('a', 'b')\n",
                "x = __import__('re')\n"):
        with pytest.raises(AssertionError):
            mod._assert_no_hand_regex(bad)


def test_rms_volume_long_clip_not_silence():
    from src.common.volume_value import rms_volume

    clip = (0.5 * np.sin(np.arange(32000) / 10)).astype(np.float32)
    assert rms_volume(clip) == pytest.approx(0.3535, abs=0.01)
    # Junk anywhere still reads as silence, even past one block.
    bad = clip.copy()
    bad[31000] = np.nan
    assert rms_volume(bad) == 0.0
    assert rms_volume([0.5] * 9000 + [True]) == 0.0
    assert rms_volume([]) == 0.0
    assert math.isfinite(rms_volume([1e308] * 5000))
