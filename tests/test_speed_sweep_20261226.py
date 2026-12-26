import math
from unittest.mock import MagicMock, patch
from src.ai.tools import voice_tools


def test_bad_speed_never_reaches_provider():
    fake = MagicMock()
    with patch.object(voice_tools, "get_tts_provider", return_value=fake):
        for bad in (math.nan, math.inf, True, 0, -1, 99):
            r = voice_tools.voice_speak(text="hi", speed=bad)
            assert "语速" in str(r), (bad, r)
    fake.synthesize.assert_not_called()
