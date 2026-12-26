import asyncio
import pytest
from fastapi import HTTPException
from src.gateway import voice as gv

class FakeUpload:
    def __init__(self, data): self._data=data; self.filename="r.wav"; self.reads=[]
    async def read(self, size=-1):
        self.reads.append(size)
        if size is None or size < 0:
            out, self._data = self._data, b""
            return out
        out, self._data = self._data[:size], self._data[size:]
        return out

def test_capped_read_rejects_oversize_without_full_read():
    cap = 25*1024*1024
    up = FakeUpload(b"x"*(cap+100))
    with pytest.raises(HTTPException) as ei:
        asyncio.run(gv._read_capped_audio(up))
    assert ei.value.status_code == 413
    assert up.reads and all(0 < s <= cap+1 for s in up.reads)

def test_capped_read_small_ok():
    up = FakeUpload(b"abc")
    assert asyncio.run(gv._read_capped_audio(up)) == b"abc"

def test_all_voice_uploads_use_capped_read():
    import inspect, pathlib
    src = pathlib.Path(gv.__file__).read_text(encoding="utf-8")
    assert ".read()" not in src.replace("_read_capped_audio", "")
    assert src.count("_read_capped_audio(") >= 7  # def + 6 endpoints
