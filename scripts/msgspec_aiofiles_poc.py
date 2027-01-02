"""Batch 28 whole-official POC: msgspec + aiofiles.

msgspec 0.23.0 (msgspec/msgspec, BSD-3-Clause verbatim
Copyright (c) 2021, Jim Crist-Harif in the wheel LICENSE;
Beta classifier) must prove its official surface whole:
Struct definition, msgspec.json Encoder/Decoder typed
roundtrip, msgspec.msgpack Encoder/Decoder, convert /
to_builtins, and ValidationError on a bad payload, with
the JSON bytes cross-checked against stdlib json.
aiofiles 25.1.0 (Tinche/aiofiles, Apache-2.0 verbatim in
the wheel LICENSE, NOTICE Copyright 2016 Tin Tvrtkovic)
must prove async open write/read, async line iteration,
seek/tell, aiofiles.os.path exists/getsize and
aiofiles.tempfile, cross-checked against sync pathlib.
Division: src/common/json_codec.py (pydantic-core) stays
the sole shipped JSON authority and pydantic stays the
validation authority -- msgspec is a class-3 duplicate
loser proven whole, never promoted to a second
serialization authority, src zero msgspec import. Sync
pathlib + atomic_write stay the shipped file authority --
aiofiles is a class-2 async-io preset only, src zero
aiofiles import, wiring needs QG/Hughes ruling.
"""
import asyncio
import json
import tempfile
from pathlib import Path
from typing import List, Optional

import aiofiles
import aiofiles.os
import aiofiles.ospath
import aiofiles.tempfile
import msgspec


class Item(msgspec.Struct):
    name: str
    qty: int
    tags: List[str] = []
    note: Optional[str] = None


def msgspec_part():
    assert msgspec.__version__ == "0.23.0", msgspec.__version__
    item = Item(name="widget", qty=3, tags=["a", "b"])
    enc = msgspec.json.Encoder()
    dec = msgspec.json.Decoder(Item)
    raw = enc.encode(item)
    assert dec.decode(raw) == item
    # Cross-check against stdlib json (the shipped
    # json_codec authority's semantic peer).
    assert json.loads(raw) == {
        "name": "widget", "qty": 3, "tags": ["a", "b"],
        "note": None}
    mp_enc = msgspec.msgpack.Encoder()
    mp_dec = msgspec.msgpack.Decoder(Item)
    assert mp_dec.decode(mp_enc.encode(item)) == item
    builtins = msgspec.to_builtins(item)
    assert builtins["qty"] == 3
    converted = msgspec.convert(
        {"name": "gadget", "qty": "5"}, type=Item,
        strict=False)
    assert converted.qty == 5
    try:
        dec.decode(b'{"name": 1, "qty": "x"}')
    except msgspec.ValidationError:
        pass
    else:
        raise AssertionError("bad payload must fail closed")
    return len(raw)


async def aiofiles_part(td):
    path = Path(td) / "poc.txt"
    async with aiofiles.open(path, mode="w") as f:
        await f.write("line-one\nline-two\nline-three\n")
    async with aiofiles.open(path, mode="r") as f:
        content = await f.read()
    assert content == "line-one\nline-two\nline-three\n"
    lines = []
    async with aiofiles.open(path, mode="r") as f:
        async for line in f:
            lines.append(line.strip())
    assert lines == ["line-one", "line-two", "line-three"]
    async with aiofiles.open(path, mode="rb") as f:
        await f.seek(9)
        assert await f.tell() == 9
        assert await f.read(8) == b"line-two"
    assert await aiofiles.ospath.exists(str(path))
    size = await aiofiles.ospath.getsize(str(path))
    assert size == len(content.encode())
    # Cross-check against sync pathlib authority.
    assert path.read_text(encoding="utf-8") == content
    async with aiofiles.tempfile.NamedTemporaryFile(
            mode="w+", delete=False) as tf:
        await tf.write("tmp-ok")
        tmp_name = tf.name
    assert Path(tmp_name).read_text() == "tmp-ok"
    Path(tmp_name).unlink()
    return size


def main():
    nbytes = msgspec_part()
    with tempfile.TemporaryDirectory() as td:
        size = asyncio.run(aiofiles_part(td))
    print(f"MSGSPEC_AIOFILES_POC msgspec=0.23.0 "
          f"json+msgpack+convert ok bytes={nbytes} "
          f"aiofiles=25.1.0 async-io ok size={size}")


if __name__ == "__main__":
    main()
