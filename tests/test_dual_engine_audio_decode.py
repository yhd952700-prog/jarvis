"""Audio decode judgement sole authority is TS core (183A)."""
from __future__ import annotations

import sys
import types

import pytest

from src.common.engines import EngineUnavailableError
from src.dual_engine import audio_decode_judgement as contract
from src.voice import audio_decode
from src.voice.audio_decode import decode_to_16k_mono


class _Arr:
    def __init__(self, size):
        self.size = size

    def reshape(self, _shape):
        return self

    def astype(self, _dtype):
        return self


class _Out:
    def __init__(self, size):
        self._size = size

    def to_ndarray(self):
        return _Arr(self._size)


class _Resampler:
    def __init__(self, sizes, flush=()):
        self._sizes = list(sizes)
        self._flush = list(flush)

    def resample(self, frame):
        if frame is None:
            return [_Out(s) for s in self._flush]
        return [_Out(self._sizes.pop(0))]


class _Stream:
    def __init__(self, kind):
        self.type = kind


class _Container:
    def __init__(self, streams, frames=(), decode_error=None):
        self.streams = streams
        self._frames = list(frames)
        self._decode_error = decode_error
        self.closed = False

    def decode(self, _stream):
        if self._decode_error is not None:
            raise self._decode_error
        return iter(self._frames)

    def close(self):
        self.closed = True


def _install(monkeypatch, container, sizes=(), flush=()):
    av = types.ModuleType("av")
    av.open = lambda _buf: container
    resampler_mod = types.SimpleNamespace(
        AudioResampler=lambda **_kw: _Resampler(sizes, flush))
    av.audio = types.SimpleNamespace(resampler=resampler_mod)
    np = types.ModuleType("numpy")
    np.float32 = "float32"
    np.concatenate = lambda chunks: ("concat", [c.size for c in chunks])
    np.ascontiguousarray = lambda samples, dtype=None: samples
    monkeypatch.setitem(sys.modules, "av", av)
    monkeypatch.setitem(sys.modules, "numpy", np)
    return container


def test_empty_open_and_no_stream(monkeypatch):
    container = _install(monkeypatch, _Container([_Stream("video")]))
    with pytest.raises(ValueError, match="录音是空的"):
        decode_to_16k_mono(b"")
    with pytest.raises(ValueError, match="没有声音轨道"):
        decode_to_16k_mono(b"fake")
    assert container.closed is True

    av = sys.modules["av"]

    def _boom(_buf):
        raise RuntimeError("bad container")

    av.open = _boom
    with pytest.raises(ValueError, match="读不出来"):
        decode_to_16k_mono(b"fake")


def test_engine_missing_fails_closed(monkeypatch):
    monkeypatch.setitem(sys.modules, "av", None)
    with pytest.raises(EngineUnavailableError):
        decode_to_16k_mono(b"fake")


def test_cap_wrap_passthrough_and_finish(monkeypatch):
    monkeypatch.setattr(audio_decode, "MAX_DECODED_SAMPLES", 10)
    container = _install(
        monkeypatch, _Container([_Stream("audio")], frames=[object()]),
        sizes=[11])
    with pytest.raises(ValueError, match="超过 20 分钟"):
        decode_to_16k_mono(b"fake")
    assert container.closed is True

    _install(
        monkeypatch,
        _Container([_Stream("audio")],
                   decode_error=RuntimeError("bad frame")))
    with pytest.raises(ValueError, match="解不出来"):
        decode_to_16k_mono(b"fake")

    _install(
        monkeypatch,
        _Container([_Stream("audio")],
                   decode_error=ValueError("original")))
    with pytest.raises(ValueError, match="original"):
        decode_to_16k_mono(b"fake")

    _install(
        monkeypatch, _Container([_Stream("audio")], frames=[object()]),
        sizes=[0])
    with pytest.raises(ValueError, match="没有声音"):
        decode_to_16k_mono(b"fake")

    _install(
        monkeypatch,
        _Container([_Stream("audio")], frames=[object(), object()]),
        sizes=[3, 4], flush=[5])
    monkeypatch.setattr(audio_decode, "MAX_DECODED_SAMPLES", 100)
    assert decode_to_16k_mono(b"fake") == ("concat", [3, 4, 5])


def test_core_unavailable_fails_closed(monkeypatch):
    _install(
        monkeypatch, _Container([_Stream("audio")], frames=[object()]),
        sizes=[3])

    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        decode_to_16k_mono(b"fake")
