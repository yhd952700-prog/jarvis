"""age 备份加密唯一权威（2026-12-20 备份线）。

新备份一律经 age（pyrage = rage/Rust age 实现的 Python 绑定，MIT）
加密；旧 LHBAK1/LHBAK2 AES-GCM 格式只读解密、永不新写（见
backup_manager.decrypt_backup_bytes 的 legacy 分支）。

pyrage 只提供整段 bytes 接口，没有流式接口；大归档整份进内存会
回到流式重写前的峰值问题。因此这里按 1 MiB 明文分块逐块 age
加密，外层只做长度分帧：

    b"LHAGE1" + 每块 [4 字节大端密文长度][age 密文]

每块明文内嵌序号与末块标记（8 字节序号 + 1 字节末块标志 +
数据），解密逐块校验序号连续、末块恰好一块且为最后一块——
截断、重排、拼接都会在解密时被拒，不会拼出半份归档冒充完整。
加密本身（X25519 + ChaCha20-Poly1305）全在 age 内，本模块不
自研任何密码原语。
"""
from __future__ import annotations

import struct
from typing import BinaryIO

from src.common.crypto_value import judged_age_text, judged_crypto_bytes, judged_seed

AGE_MAGIC = b"LHAGE1"
_CHUNK_PLAIN = 1024 * 1024
_CHUNK_HEADER = struct.Struct(">QB")
_FRAME_LEN = struct.Struct(">I")
_MAX_FRAME = _CHUNK_PLAIN + 64 * 1024


def generate_identity() -> str:
    """生成一把新的 age X25519 身份（AGE-SECRET-KEY-...）。"""
    from pyrage import x25519

    return str(x25519.Identity.generate())


def recipient_of(identity: str) -> str:
    """身份对应的公开收件人（age1...）；身份格式不对抛 ValueError。"""
    from pyrage import x25519

    text = judged_age_text(identity)
    if text is None:
        raise ValueError("age 身份格式不对（应为 AGE-SECRET-KEY-...）")
    try:
        return str(x25519.Identity.from_str(text).to_public())
    except Exception as exc:
        raise ValueError("age 身份格式不对（应为 AGE-SECRET-KEY-...）") from exc


def _recipient(identity_or_recipient: str):
    from pyrage import x25519

    text = judged_age_text(identity_or_recipient)
    if text is None:
        raise ValueError("age 身份/收件人格式不对")
    try:
        if text.startswith("AGE-SECRET-KEY-"):
            return x25519.Identity.from_str(text).to_public()
        return x25519.Recipient.from_str(text)
    except Exception as exc:
        raise ValueError("age 身份/收件人格式不对") from exc


def _identity(identity: str):
    from pyrage import x25519

    text = judged_age_text(identity)
    if text is None:
        raise ValueError("age 身份格式不对（应为 AGE-SECRET-KEY-...）")
    try:
        return x25519.Identity.from_str(text)
    except Exception as exc:
        raise ValueError("age 身份格式不对（应为 AGE-SECRET-KEY-...）") from exc


def encrypt_age_bytes(plaintext: bytes, identity_or_recipient: str) -> bytes:
    """整段 age 加密（小数据面；大归档走 encrypt_age_stream）。"""
    import io

    data = judged_crypto_bytes(plaintext)
    if data is None:
        raise ValueError("age 明文必须是字节")
    out = io.BytesIO()
    encrypt_age_stream(io.BytesIO(data), identity_or_recipient, out)
    return out.getvalue()


def encrypt_age_stream(src: BinaryIO, identity_or_recipient: str, dest: BinaryIO) -> int:
    """流式 age 加密：分块逐块加密写出，返回写出的总字节数。"""
    from pyrage import encrypt

    recipient = _recipient(identity_or_recipient)
    dest.write(AGE_MAGIC)
    total = len(AGE_MAGIC)
    index = 0
    pending = judged_crypto_bytes(src.read(_CHUNK_PLAIN))
    if pending is None:
        raise ValueError("age 明文流必须是字节")
    while True:
        following = judged_crypto_bytes(src.read(_CHUNK_PLAIN))
        if following is None:
            raise ValueError("age 明文流必须是字节")
        final = not following
        block = _CHUNK_HEADER.pack(index, 1 if final else 0) + pending
        ciphertext = encrypt(block, [recipient])
        dest.write(_FRAME_LEN.pack(len(ciphertext)))
        dest.write(ciphertext)
        total += _FRAME_LEN.size + len(ciphertext)
        if final:
            return total
        pending = following
        index += 1


def decrypt_age_bytes(blob: bytes, identity: str) -> bytes:
    """encrypt_age_* 的逆操作。错钥/截断/重排/拼接一律 ValueError 人话。"""
    from pyrage import decrypt

    blob = judged_crypto_bytes(blob)
    if blob is None or not blob.startswith(AGE_MAGIC):
        raise ValueError("不是 age 加密备份（魔数不对）")
    ident = _identity(identity)
    pos = len(AGE_MAGIC)
    parts: list[bytes] = []
    expected = 0
    seen_final = False
    while pos < len(blob):
        if seen_final:
            raise ValueError("age 备份损坏：末块之后还有数据（可能被拼接）")
        if pos + _FRAME_LEN.size > len(blob):
            raise ValueError("age 备份损坏：分帧长度被截断")
        (frame_len,) = _FRAME_LEN.unpack(blob[pos:pos + _FRAME_LEN.size])
        pos += _FRAME_LEN.size
        if frame_len == 0 or frame_len > _MAX_FRAME:
            raise ValueError("age 备份损坏：分帧长度不合理")
        if pos + frame_len > len(blob):
            raise ValueError("age 备份损坏：密文被截断")
        frame = blob[pos:pos + frame_len]
        pos += frame_len
        try:
            block = decrypt(frame, [ident])
        except Exception as exc:
            raise ValueError("age 备份解不开：钥匙不对或归档已损坏") from exc
        if len(block) < _CHUNK_HEADER.size:
            raise ValueError("age 备份损坏：块头缺失")
        index, final = _CHUNK_HEADER.unpack(block[:_CHUNK_HEADER.size])
        if index != expected:
            raise ValueError("age 备份损坏：块序不连续（可能被重排/拼接）")
        if final not in (0, 1):
            raise ValueError("age 备份损坏：末块标记不合法")
        seen_final = final == 1
        parts.append(block[_CHUNK_HEADER.size:])
        expected += 1
    if not seen_final:
        raise ValueError("age 备份损坏：缺少末块（可能被截断）")
    return b"".join(parts)


def is_age_blob(blob: bytes) -> bool:
    data = judged_crypto_bytes(blob)
    return data is not None and data.startswith(AGE_MAGIC)


_BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def identity_from_seed(seed: bytes) -> str:
    """32 字节种子 -> age 身份（bech32 编码，AGE-SECRET-KEY-...）。

    现有 backup.key 本就是机器绑定包裹的 32 字节随机种子；把它
    编码成 age 身份即可让新备份走 age、旧 LHBAK 归档继续用原
    种子只读解密，不换钥匙文件、不丢旧备份。bech32 只是编码，
    不是密码原语；身份合法性由 pyrage 解析时校验。
    """
    seed = judged_seed(seed)
    if seed is None:
        raise ValueError("age 种子必须是 32 字节")
    hrp = "age-secret-key-"
    # 8-bit -> 5-bit 分组
    acc = 0
    bits = 0
    data: list[int] = []
    for value in seed:
        acc = (acc << 8) | value
        bits += 8
        while bits >= 5:
            bits -= 5
            data.append((acc >> bits) & 31)
    if bits:
        data.append((acc << (5 - bits)) & 31)
    # bech32 校验和（BIP-173）
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    values = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp] + data
    chk = 1
    for v in values + [0] * 6:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            if (top >> i) & 1:
                chk ^= gen[i]
    polymod = chk ^ 1
    checksum = [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]
    return (hrp + "1" + "".join(_BECH32_CHARSET[d] for d in data + checksum)).upper()
