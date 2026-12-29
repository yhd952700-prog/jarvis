"""账号凭据包：口令加密的整机迁移格式。

Why this module exists
----------------------
产品要求"主账号可以把整棵树打包带走，在另一台机器上导入认领"。这需要一个
**离线可解密、但落盘不可读**的格式，且必须防重放：

* 口令只来自请求体，**不落盘、不进日志**；
* 用 PBKDF2-HMAC-SHA256 派生 256-bit key，再用 AES-GCM 加密（带随机 nonce）；
* 包内带 ``bundle_id``（UUID4）与 ``issued_at``，导入侧持久化回执，重复导入
  直接拒绝；
* 解密失败不区分"口令错"与"包损坏"，避免成为口令 oracle。

格式（JSON，utf-8）::

    {
      "format": "jarvis.account.bundle.v1",
      "bundle_id": "...",
      "issued_at": "...",
      "kdf": {"algo": "pbkdf2-sha256", "iterations": 600000, "salt": "<b64>"},
      "cipher": "aes-256-gcm",
      "nonce": "<b64>",
      "payload": "<b64 密文>"
    }

包内 payload 才是明文清单（human identities / account tree / credentials /
models / files / memory）。本模块**不**决定要装什么，只负责加解密与封装校
验；收集与恢复在 ``IdentityManager`` / gateway 完成。
"""
from __future__ import annotations

import base64
import json
import os
import uuid
from typing import Any, Dict

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

from src.common.base64_codec import b64_encode as _b64, b64_decode
from src._time import utc_now

BUNDLE_FORMAT = "jarvis.account.bundle.v1"
KDF_ALGO = "pbkdf2-sha256"
KDF_ITERATIONS = 600_000
CIPHER = "aes-256-gcm"
MAX_BUNDLE_BYTES = 256 * 1024 * 1024  # 256MB：防止一次导入打爆内存
_PLAINTEXT_CHUNK = 256 * 1024  # 256KB：流式加密单次读块


class BundleError(Exception):
    """凭据包不可用。文案中性，不区分口令错/包损坏。"""

    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _unb64(text: Any) -> bytes:
    if not isinstance(text, str) or not text:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    try:
        return b64_decode(text.encode("ascii"))
    except Exception as exc:  # noqa: BLE001
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误") from exc


def _derive(password: str, salt: bytes,
            iterations: int | None = None) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERATIONS if iterations is None else iterations,
    )
    return kdf.derive(password.encode("utf-8"))


def _judged_password(password: Any) -> str:
    from src.common.backup_value import judged_passphrase

    text = judged_passphrase(password)
    if text is None or len(text) < 8:
        raise BundleError("BUNDLE_PASSPHRASE_WEAK", "口令至少需要 8 个字符")
    return text


def _judged_payload_file(payload_json_path: Any) -> str:
    from src.common.backup_value import judged_backup_path

    judged = judged_backup_path(payload_json_path)
    if judged is None or not judged.is_file() or judged.stat().st_size == 0:
        # 空文件封出的包解密后 json.loads 必失败，永不可导入
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    return str(judged)


def _seal(plaintext: bytes, password: str) -> dict[str, Any]:
    """AESGCM 封包（encrypt_bundle / encrypt_bundle_file 共用核心）。

    ``plaintext`` 是已序列化的 payload JSON 字节；调用方决定它来自内存
    dict 还是磁盘文件。口令校验与 KDF/随机盐/nonce 均在此一处，两种入口
    的包格式与解密路径完全一致。
    """
    text = _judged_password(password)
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive(text, salt)
    aad = BUNDLE_FORMAT.encode("utf-8")
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad)
    return {
        "format": BUNDLE_FORMAT,
        "bundle_id": str(uuid.uuid4()),
        "issued_at": utc_now().isoformat(),
        "kdf": {
            "algo": KDF_ALGO,
            "iterations": KDF_ITERATIONS,
            "salt": _b64(salt),
        },
        "cipher": CIPHER,
        "nonce": _b64(nonce),
        "payload": _b64(ciphertext),
    }


def encrypt_bundle(payload: Dict[str, Any], password: str) -> Dict[str, Any]:
    """把 payload 加密成可导出 JSON。``password`` 不保存、不写日志。"""
    from src.common.backup_value import judged_json_object

    if judged_json_object(payload, _content_scan=False) is None:
        raise BundleError("BUNDLE_INVALID", "凭据包内容必须是对象")
    plaintext = json.dumps(
        payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return _seal(plaintext, password)


def _seal_streaming(payload_json_path: str, password: str) -> dict[str, Any]:
    """流式封包：分块读明文、分块 AES-GCM 加密、分块 base64。

    与 ``_seal`` 的包格式、KDF、解密路径完全一致（同一 key/nonce/aad；
    ``Cipher`` AES-GCM 增量加密与 ``AESGCM`` 一次性 encrypt 输出逐字节
    相同，见测试）。峰值只剩当前块（约 256KB 明文 + 256KB 密文 +
    base64 缓冲）与逐步增长的 base64 串；明文、密文永不同时整份在内存。
    base64 按 3 字节对齐分块写（余 0–2 字节留到下一块，末尾与 16 字节
    GCM tag 一起收尾，padding 只出现在最后）。
    """
    text = _judged_password(password)
    payload_json_path = _judged_payload_file(payload_json_path)
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive(text, salt)
    aad = BUNDLE_FORMAT.encode("utf-8")
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
    encryptor = cipher.encryptor()
    encryptor.authenticate_additional_data(aad)
    payload_b64 = ""
    leftover = bytearray()
    with open(payload_json_path, "rb") as handle:
        while True:
            chunk = handle.read(_PLAINTEXT_CHUNK)
            if not chunk:
                break
            ciphertext = encryptor.update(chunk)
            leftover += ciphertext
            aligned = len(leftover) // 3 * 3
            if aligned:
                payload_b64 += base64.b64encode(
                    bytes(leftover[:aligned])
                ).decode("ascii")
                del leftover[:aligned]
    encryptor.finalize()
    leftover += encryptor.tag
    if leftover:
        payload_b64 += base64.b64encode(bytes(leftover)).decode("ascii")
        leftover.clear()
    return {
        "format": BUNDLE_FORMAT,
        "bundle_id": str(uuid.uuid4()),
        "issued_at": utc_now().isoformat(),
        "kdf": {
            "algo": KDF_ALGO,
            "iterations": KDF_ITERATIONS,
            "salt": _b64(salt),
        },
        "cipher": CIPHER,
        "nonce": _b64(nonce),
        "payload": payload_b64,
    }


def encrypt_bundle_file(payload_json_path: str, password: str) -> dict[str, Any]:
    """加密磁盘上已序列化的 payload JSON 文件（流式导出路径）。

    与 encrypt_bundle 的唯一区别是明文来自文件而非内存 dict：大库导出
    时 payload JSON 约数十 MB，dict 形态常驻内存是网关 RSS 膨胀的主因
    之一（R4 RSS 修复）。包格式、KDF、解密路径与 encrypt_bundle 完全
    一致；调用方须保证文件内容是合法的 payload JSON（解密后 json.loads
    可得同一结构）。

    流式化（R1 导出加密段修复）：分块读、分块 AES-GCM 加密、分块 base64，
    明文与密文永不同时整份在内存；单次导出峰值由约 3.3× 载荷降至约
    1.3× 载荷（只剩随响应返回的 base64 串本身）+ 块缓冲。
    """
    return _seal_streaming(payload_json_path, password)


def seal_bundle_to_file(
    payload_json_path: str, password: str, out_path: str
) -> dict[str, Any]:
    """把 payload JSON 文件流式封包，直接写进磁盘上的密封包 JSON 文件。

    与 ``_seal_streaming`` 同款加密逻辑（同一 KDF、同一 Cipher-GCM 增量
    写法、同一 base64 三字节对齐分块），唯一区别是输出：密封包 JSON
    （含 base64 ``payload``）分块写进 ``out_path``，不再把 base64 回串
    攒成一个 str。字段顺序与值同 ``_seal_streaming`` 的返回 dict（format、
    bundle_id、issued_at、kdf、cipher、nonce、payload），供流式响应直接
    回传。返回小量元数据 ``{"bundle_id": ..., "issued_at": ...}``（不含
    payload）。改动一处加密逻辑时，两处须同步（见测试
    test_seal_bundle_to_file_matches_seal_streaming）。
    """
    text = _judged_password(password)
    payload_json_path = _judged_payload_file(payload_json_path)
    from src.common.backup_value import judged_backup_path

    judged_out = judged_backup_path(out_path)
    if judged_out is None:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    if os.path.realpath(payload_json_path) == os.path.realpath(judged_out):
        # 先开 out 会截断明文源，封出永不可导入的包
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    out_path = str(judged_out)
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive(text, salt)
    aad = BUNDLE_FORMAT.encode("utf-8")
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
    encryptor = cipher.encryptor()
    encryptor.authenticate_additional_data(aad)
    bundle_id = str(uuid.uuid4())
    issued_at = utc_now().isoformat()
    kdf = {
        "algo": KDF_ALGO,
        "iterations": KDF_ITERATIONS,
        "salt": _b64(salt),
    }
    with open(out_path, "wb") as out:
        out.write(b"{")
        out.write(
            b'"format": '
            + json.dumps(BUNDLE_FORMAT, ensure_ascii=False).encode("utf-8")
        )
        out.write(
            b', "bundle_id": '
            + json.dumps(bundle_id, ensure_ascii=False).encode("utf-8")
        )
        out.write(
            b', "issued_at": '
            + json.dumps(issued_at, ensure_ascii=False).encode("utf-8")
        )
        out.write(b', "kdf": ' + json.dumps(kdf, ensure_ascii=False).encode("utf-8"))
        out.write(
            b', "cipher": ' + json.dumps(CIPHER, ensure_ascii=False).encode("utf-8")
        )
        out.write(
            b', "nonce": ' + json.dumps(_b64(nonce), ensure_ascii=False).encode("utf-8")
        )
        out.write(b', "payload": "')
        leftover = bytearray()
        with open(payload_json_path, "rb") as handle:
            while True:
                chunk = handle.read(_PLAINTEXT_CHUNK)
                if not chunk:
                    break
                ciphertext = encryptor.update(chunk)
                leftover += ciphertext
                aligned = len(leftover) // 3 * 3
                if aligned:
                    out.write(base64.b64encode(bytes(leftover[:aligned])))
                    del leftover[:aligned]
        encryptor.finalize()
        leftover += encryptor.tag
        if leftover:
            out.write(base64.b64encode(bytes(leftover)))
            leftover.clear()
        out.write(b'"}')
    return {"bundle_id": bundle_id, "issued_at": issued_at}


def decrypt_bundle(bundle: Dict[str, Any], password: str) -> Dict[str, Any]:
    """校验封装并解密。任何失败都返回同一句中性文案。"""
    if not isinstance(bundle, dict):
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    if bundle.get("format") != BUNDLE_FORMAT:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    if bundle.get("cipher") != CIPHER:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    kdf = bundle.get("kdf") or {}
    if not isinstance(kdf, dict) or kdf.get("algo") != KDF_ALGO:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    from src.common.backup_value import (
        judged_json_object, judged_kdf_iterations, judged_passphrase)

    # 头部 iterations 必须真 int 且按头部派生（旧 200k 包兼容）；
    # 忽略头部会让篡改降强照样解密、抬常量又打不开旧包
    iterations = judged_kdf_iterations(kdf.get("iterations"))
    if iterations is None:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    salt = _unb64(kdf.get("salt"))
    nonce = _unb64(bundle.get("nonce"))
    ciphertext = _unb64(bundle.get("payload"))
    if len(salt) != 16 or len(nonce) != 12 or len(ciphertext) < 16:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    if len(ciphertext) > MAX_BUNDLE_BYTES:
        raise BundleError("BUNDLE_TOO_LARGE", "凭据包过大，无法导入", 413)
    text = judged_passphrase(password)
    if text is None:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    key = _derive(text, salt, iterations)
    try:
        plaintext = AESGCM(key).decrypt(
            nonce, ciphertext, BUNDLE_FORMAT.encode("utf-8")
        )
    except Exception as exc:  # noqa: BLE001 - invalid tag == wrong password
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误") from exc
    try:
        payload = json.loads(plaintext.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误") from exc
    if judged_json_object(payload, _content_scan=False) is None:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    return payload


def bundle_id_of(bundle: Dict[str, Any]) -> str:
    from src.common.backup_value import judged_backup_id

    if not isinstance(bundle, dict):
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    value = judged_backup_id(bundle.get("bundle_id"))
    if value is None:
        raise BundleError("BUNDLE_INVALID", "凭据包无效或口令错误")
    return value
