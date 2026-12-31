"""恢复钥匙：本地加密备份的跨机恢复（Hughes 2026-12-21 批准）。

口径（Hughes 裁定）：备份只放本地、加密；恢复钥匙由 Hughes 本人
手写保管，不上云、不进聊天、不进备份包。

原状缺口：每日自动备份的归档密钥 ``backup.key`` 经机器绑定
（Windows DPAPI）包裹，换机器/换用户即打不开旧归档，没有任何
可由机主保管的恢复凭证。本模块补上这一件：

* ``export_recovery_key``：把归档密钥用机主口令加密包裹成一段
  可打印/手抄的文本（PBKDF2-HMAC-SHA256 600k 派生种子 + age 加密，
  复用既有 ``derive_backup_key`` 与 ``age_crypto`` 唯一权威，
  不自创密码学）。口令只在机主脑子里/手写纸上，程序不保存。
* ``import_recovery_key``：在新机器上用口令解开恢复钥匙，把归档
  密钥按本机机器绑定重新包裹落盘 ``backup.key``，旧的本地加密
  归档随即可恢复。已有不同密钥时默认拒绝覆盖（防误毁），
  须显式 ``overwrite=True``。
* 口令错误/文本损坏一律 fail-closed 抛中文 ``ValueError``，
  不写任何文件。

恢复钥匙文本本身不含明文密钥；拿到文本没有口令打不开，
拿到口令没有文本也无从下手——两件都归机主保管。
"""

from __future__ import annotations

import base64
import json
import os
import secrets
from pathlib import Path

from src.backup.age_crypto import decrypt_age_bytes, encrypt_age_bytes, identity_from_seed
from src.backup.auto_backup import (
    BACKUP_KEY_DPAPI_PURPOSE,
    BACKUP_KEY_FILENAME,
    load_backup_key,
)
from src.backup.backup_manager import derive_backup_key
from src.security.encryption import wrap_machine_bound
from src.common.base64_codec import b64_decode
from src.common.crypto_value import judged_passphrase_text, judged_recovery_payload

RECOVERY_KEY_FORMAT = "jarvis-recovery-key-v1"
_PBKDF2_ITERATIONS = 600_000
_HEADER = "-----JARVIS RECOVERY KEY-----"
_FOOTER = "-----END JARVIS RECOVERY KEY-----"


def _require_passphrase(passphrase: str) -> None:
    if judged_passphrase_text(passphrase, min_len=8) is None:
        raise ValueError("恢复口令至少 8 个字符；请用一句只有你知道的话，手写保管。")


def export_recovery_key(data_dir: Path | str, passphrase: str) -> str:
    """导出恢复钥匙文本（口令加密包裹归档密钥）。

    只读现有 ``backup.key``（缺失/解不开即抛错，不新建——没有备份
    就没有可恢复的东西）。返回可打印手抄的文本块。
    """
    _require_passphrase(passphrase)
    if not isinstance(data_dir, (str, Path)):
        raise ValueError("数据目录格式不对。")
    key = load_backup_key(Path(data_dir))
    salt = secrets.token_bytes(16)
    seed = derive_backup_key(passphrase, salt, iterations=_PBKDF2_ITERATIONS)
    blob = encrypt_age_bytes(key, identity_from_seed(seed))
    payload = {
        "format": RECOVERY_KEY_FORMAT,
        "kdf": "pbkdf2-hmac-sha256",
        "iterations": _PBKDF2_ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "blob": base64.b64encode(blob).decode("ascii"),
    }
    body = base64.b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    lines = [body[i: i + 64] for i in range(0, len(body), 64)]
    return "\n".join([_HEADER, *lines, _FOOTER]) + "\n"


def _parse_recovery_key(text: str) -> dict:
    # Exact bounded text only: an evil str subclass crashed the
    # parse on its splitlines hook, duplicate JSON keys let the
    # later format win, and unbounded text/blob rode whole into
    # decode (recovery-check-b).  A real key block is ~1KB.
    if type(text) is not str or len(text) > 16384:
        raise ValueError("恢复钥匙文本损坏或抄错了，无法解析；请核对手写副本。")
    cleaned = "".join(
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("-----")
    )
    from src.common.atomic_value import strict_json_loads

    try:
        ok, payload = strict_json_loads(
            b64_decode(cleaned).decode("utf-8"))
        if not ok:
            raise ValueError("strict json")
    except Exception as exc:
        raise ValueError("恢复钥匙文本损坏或抄错了，无法解析；请核对手写副本。") from exc
    if not isinstance(payload, dict) or payload.get("format") != RECOVERY_KEY_FORMAT:
        raise ValueError("这不是 JARVIS 恢复钥匙文本（格式标记不对）。")
    if judged_recovery_payload(payload) is None \
            or len(payload["salt"]) > 512 \
            or len(payload["blob"]) > 8192:
        raise ValueError("恢复钥匙文本损坏或抄错了，无法解析；请核对手写副本。")
    return payload


def decrypt_recovery_key(text: str, passphrase: str) -> bytes:
    """用口令解开恢复钥匙，返回 32 字节归档密钥；错口令 fail-closed。"""
    _require_passphrase(passphrase)
    payload = _parse_recovery_key(text)
    try:
        salt = b64_decode(payload["salt"])
        blob = b64_decode(payload["blob"])
        iterations = payload["iterations"]
        if not 16 <= len(salt) <= 64:
            raise ValueError("salt length")
    except Exception as exc:
        raise ValueError("恢复钥匙文本损坏或抄错了，无法解析；请核对手写副本。") from exc
    seed = derive_backup_key(passphrase, salt, iterations=iterations)
    try:
        key = decrypt_age_bytes(blob, identity_from_seed(seed))
    except Exception as exc:
        raise ValueError("恢复口令不对，恢复钥匙打不开；没有写任何文件。") from exc
    if len(key) != 32:
        raise ValueError("恢复钥匙解出的密钥长度不对，文本可能已损坏；没有写任何文件。")
    return key


def import_recovery_key(
    data_dir: Path | str,
    text: str,
    passphrase: str,
    *,
    overwrite: bool = False,
) -> dict:
    """把恢复钥匙导入本机：归档密钥按本机机器绑定包裹落盘。

    已有 ``backup.key`` 且与恢复钥匙不同时默认拒绝（覆盖会让本机
    现有备份作废），须显式 ``overwrite=True``；相同则幂等成功。
    """
    if not isinstance(overwrite, bool):
        raise ValueError("overwrite 必须是真假值。")
    if not isinstance(data_dir, (str, Path)):
        raise ValueError("数据目录格式不对。")
    data_dir = Path(data_dir)
    key = decrypt_recovery_key(text, passphrase)
    key_path = data_dir / BACKUP_KEY_FILENAME
    if key_path.exists():
        try:
            existing = load_backup_key(data_dir)
        except ValueError:
            existing = None  # 本机解不开的旧密钥文件：正是恢复场景
        if existing == key:
            return {"status": "already_present", "key_path": str(key_path)}
        if existing is not None and not overwrite:
            raise ValueError(
                "本机已有一把不同的备份密钥，覆盖会让本机现有备份作废；"
                "确认要换成恢复钥匙这把，请显式 overwrite。"
            )
    data_dir.mkdir(parents=True, exist_ok=True)
    wrapped = wrap_machine_bound(key, purpose=BACKUP_KEY_DPAPI_PURPOSE)
    from src.common.atomic_write import atomic_write_bytes

    # temp-check: predictable .tmp followed planted symlinks;
    # atomic authority creates the key file 0600.
    atomic_write_bytes(key_path, wrapped)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass  # Windows 无 Unix 权限位，DPAPI 本身即保护
    # 落盘后立即回读校验：写进去的必须能解回同一把密钥。
    if load_backup_key(data_dir) != key:
        raise ValueError("恢复钥匙已写入但回读校验不一致，请勿使用这把钥匙恢复。")
    return {"status": "imported", "key_path": str(key_path)}
