"""voice-check-d guards: engine entry shapes fail-closed neutral."""
import pytest

SECRET = {"api_key": "SECRET123"}


def test_split_sentences_garbage_neutral():
    from src.voice.tts import split_sentences
    for bad in (SECRET, 123, None, ["a。"]):
        with pytest.raises(ValueError) as exc:
            split_sentences(bad)
        assert "SECRET123" not in str(exc.value)
    assert split_sentences("你好。再见。") == ["你好。", "再见。"]


def test_synthesize_garbage_neutral_no_secret_echo():
    from src.voice.tts import synthesize_speech
    for kwargs in ({"text": SECRET}, {"text": "hi", "voice": SECRET},
                   {"text": "hi", "speed": "fast"},
                   {"text": "hi", "speed": SECRET}):
        with pytest.raises(ValueError) as exc:
            synthesize_speech(**kwargs)
        assert "SECRET123" not in str(exc.value)


def test_transcribe_garbage_shape_before_engine():
    from src.voice.stt import transcribe_audio, transcribe_segments
    for fn in (transcribe_audio, transcribe_segments):
        for args in (("hello", "a.wav"), (b"x", SECRET),
                     (b"x", "a.wav", SECRET), (123, "a.wav")):
            with pytest.raises(ValueError) as exc:
                fn(*args)
            assert "SECRET123" not in str(exc.value)


def test_providers_garbage_neutral():
    from src.voice.providers import LocalTtsProvider, OpenAiTtsProvider
    with pytest.raises(ValueError) as exc:
        LocalTtsProvider().synthesize(SECRET)
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        OpenAiTtsProvider().synthesize("hi", speed=SECRET)
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        OpenAiTtsProvider().synthesize(SECRET)
    assert "SECRET123" not in str(exc.value)
