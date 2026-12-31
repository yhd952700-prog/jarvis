"""Download an artifact to a temporary directory and verify it.

Two guarantees, both user-visible:

* the artifact bytes must match the SHA256 from the release manifest; a mismatch
  is a hard failure and the file is deleted;
* signature state is reported honestly. With no signature we say
  ``仅哈希校验，无签名``. With a signature but no configured public key we say
  ``未验证签名`` rather than pretending it passed. With a key we do a real
  Ed25519 verification and a bad signature aborts the upgrade.
"""

from __future__ import annotations

import binascii
import http.client
import os
import shutil
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from src.common.atomic_write import read_bounded_bytes
from src.common.file_hash import sha256_file as _sha256_file

from .errors import ChecksumMismatch, ManifestError, SignatureError
from .models import DownloadResult, ReleaseInfo
from .sources import (
    ReleaseSource,
    open_validated_redirect,
    validate_remote_url,
)
from src.common.base64_codec import b64_decode
from src.common.download_value import (
    artifact_filename as _judged_artifact_filename,
    judged_location,
    judged_max_bytes,
    judged_public_key,
    judged_release_size,
    judged_sha256,
    judged_signature,
    judged_target_dir,
    judged_timeout,
)

_USER_AGENT = "Jarvis-AI-OS-Updater/1.0"
_CHUNK = 1024 * 1024
# Ed25519 verification needs the whole message in memory. Refuse to pretend to
# verify artifacts larger than this instead of risking an OOM.
_MAX_IN_MEMORY_SIGNATURE_BYTES = 512 * 1024 * 1024


def _artifact_filename(release: ReleaseInfo, location: str) -> str:
    return _judged_artifact_filename(release.version, location)


def _is_http(location: str) -> bool:
    lower = location.lower()
    return lower.startswith("http://") or lower.startswith("https://")


def _copy_local(source: Path, target: Path, max_bytes: int) -> int:
    written = 0
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with open(source, "rb") as src, os.fdopen(fd, "wb") as dst:
        while True:
            chunk = src.read(_CHUNK)
            if not chunk:
                break
            written += len(chunk)
            if written > max_bytes:
                raise ChecksumMismatch(f"发布包超过允许的大小上限（{max_bytes} 字节）")
            dst.write(chunk)
    return written


def _download_http(url: str, target: Path, timeout: float, max_bytes: int) -> int:
    # 建连前再校验一次：强制 https、拒绝私网/回环，30x 逐跳复检。
    validate_remote_url(url, context="发布包", resolve=True)
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    written = 0
    try:
        with open_validated_redirect(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if isinstance(status, bool) or status != 200:
                raise ManifestError(f"下载发布包返回 HTTP {status!r}")
            length = response.headers.get("Content-Length")
            expected = None
            if length is not None:
                text = str(length).strip()
                if not text.isdigit():
                    raise ManifestError(
                        f"下载发布包 Content-Length 不合法：{length!r}")
                expected = int(text)
                if expected > max_bytes:
                    raise ChecksumMismatch(
                        f"发布包声明大小 {expected} 超过上限 {max_bytes} 字节"
                    )
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as dst:
                while True:
                    chunk = response.read(_CHUNK)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > max_bytes:
                        raise ChecksumMismatch(
                            f"发布包超过允许的大小上限（{max_bytes} 字节）"
                        )
                    dst.write(chunk)
            if expected is not None and written != expected:
                raise ManifestError(
                    f"下载中断：声明 {expected} 字节，只收到 {written} 字节；"
                    "未做任何安装。")
    except urllib.error.HTTPError as exc:
        raise ManifestError(f"下载发布包返回 HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ManifestError(f"下载发布包失败：网络不可用（{exc}）") from exc
    except http.client.HTTPException as exc:
        # 连接在读完 Content-Length 之前被对端关掉（IncompleteRead 等）。
        # 这不是"清单写错了"，必须说清楚是下载中断，用户才会去重试。
        raise ManifestError(
            f"下载中断：连接提前断开，只收到 {written} 字节；未做任何安装。"
        ) from exc
    return written


def _decode_public_key(value: str | bytes) -> ed25519.Ed25519PublicKey:
    raw = value if isinstance(value, bytes) else value.encode("utf-8")
    try:
        if b"BEGIN PUBLIC KEY" in raw:
            key = serialization.load_pem_public_key(raw)
        else:
            key = ed25519.Ed25519PublicKey.from_public_bytes(
                b64_decode(raw)
            )
    except (ValueError, TypeError, binascii.Error) as exc:
        raise SignatureError(f"配置的 Ed25519 公钥无法解析：{exc}") from exc
    if not isinstance(key, ed25519.Ed25519PublicKey):
        raise SignatureError("配置的公钥不是 Ed25519 公钥")
    return key


def verify_signature(
    artifact: Path,
    release: ReleaseInfo,
    public_key: Optional[str | bytes],
) -> tuple[bool, str]:
    """Return ``(verified, note)`` without ever claiming an unverified signature."""
    signature = judged_signature(release.signature)
    if signature == "":
        raise SignatureError("发布清单 signature 形状不合法")
    if not signature:
        return False, "仅哈希校验，无签名"
    key_value = judged_public_key(public_key)
    if key_value is False:
        raise SignatureError("配置的 Ed25519 公钥形状不合法")
    if not key_value:
        return False, "发布清单包含签名，但未配置可信公钥，未验证签名（仅哈希校验）"
    algorithm = release.signature_algorithm
    if algorithm is not None and not isinstance(algorithm, str):
        raise SignatureError("发布清单 signature_algorithm 形状不合法")
    if (algorithm or "ed25519").lower() != "ed25519":
        raise SignatureError(
            f"不支持的签名算法：{algorithm!r}（当前仅支持 ed25519）"
        )
    try:
        size = artifact.stat().st_size
    except OSError as exc:
        raise SignatureError(f"发布包无法读取，签名未验证：{exc}") from exc
    if size > _MAX_IN_MEMORY_SIGNATURE_BYTES:
        raise SignatureError(
            f"发布包 {size} 字节过大，无法在内存中完成签名验证；拒绝声称签名已验证"
        )
    key = _decode_public_key(key_value)
    try:
        signature_bytes = b64_decode(signature.encode("utf-8"))
    except (ValueError, binascii.Error) as exc:
        raise SignatureError(f"发布清单 signature 不是合法 base64：{exc}") from exc
    try:
        # stat 判过上限仍有 TOCTOU：读本身按同一上限有界。
        artifact_bytes = read_bounded_bytes(
            artifact, _MAX_IN_MEMORY_SIGNATURE_BYTES)
    except OSError as exc:
        raise SignatureError(f"发布包无法读取，签名未验证：{exc}") from exc
    try:
        key.verify(signature_bytes, artifact_bytes)
    except InvalidSignature as exc:
        raise SignatureError("签名验证失败：发布包与签名不匹配，可能被篡改") from exc
    return True, "已使用配置的 Ed25519 公钥验证签名"


def download_release(
    source: ReleaseSource,
    release: ReleaseInfo,
    *,
    target_dir: str | Path | None = None,
    public_key: Optional[str | bytes] = None,
    timeout: float = 30.0,
    max_bytes: int = 2 * 1024 * 1024 * 1024,
) -> DownloadResult:
    """Download ``release`` and verify size, SHA256 and (if configured) signature."""
    timeout = judged_timeout(timeout)
    if timeout is None:
        raise ManifestError("下载 timeout 不合法")
    max_bytes = judged_max_bytes(max_bytes)
    if max_bytes is None:
        raise ManifestError("下载 max_bytes 不合法")
    release_size = judged_release_size(release.size)
    if release_size == -1:
        raise ManifestError("发布清单 size 不合法")
    release_sha = judged_sha256(release.sha256)
    if release_sha is None:
        raise ManifestError("发布清单 sha256 不合法")
    signature = judged_signature(release.signature)
    if signature == "":
        raise SignatureError("发布清单 signature 形状不合法")
    key_value = judged_public_key(public_key)
    if key_value is False:
        raise SignatureError("配置的 Ed25519 公钥形状不合法")
    location = judged_location(source.resolve_artifact(release))
    if location is None:
        raise ManifestError("发布包位置不合法")
    remote = _is_http(location)
    if remote:
        # 远端发布包是供应链边界：https + 私网拒绝 + 清单签名 + 可信公钥，
        # 缺一项就拒绝下载，不再允许“无签名只做哈希就继续”。
        validate_remote_url(location, context="发布包", resolve=False)
        if not signature:
            raise SignatureError(
                "远端发布包必须带 Ed25519 签名；清单未提供 signature，已拒绝下载。"
            )
        if not key_value:
            raise SignatureError(
                "远端发布包必须配置可信 Ed25519 公钥（JARVIS_UPGRADE_PUBLIC_KEY），"
                "否则无法验证来源，已拒绝下载。"
            )
    if target_dir is None:
        # 名字带 pid：进程被强杀时留下的目录可被启动清扫判定归属
        # （见 ``src/common/temp_sweep.py``）。
        temp_root = Path(
            tempfile.mkdtemp(prefix=f"jarvis-upgrade-download-{os.getpid()}-")
        )
    else:
        judged_dir = judged_target_dir(target_dir)
        if judged_dir is None:
            raise ManifestError("下载 target_dir 不合法")
        temp_root = judged_dir
        temp_root.mkdir(parents=True, exist_ok=True)
    temporary = target_dir is None
    target = temp_root / _artifact_filename(release, location)
    part = target.with_name(target.name + ".part")
    if target.is_symlink() or target.exists() or part.is_symlink() or part.exists():
        # 预存文件绝不覆盖/删除：同名已存在就拒绝，换目录重试。
        if temporary:
            shutil.rmtree(temp_root, ignore_errors=True)
        raise ManifestError(f"下载目标已存在，拒绝覆盖：{target}")

    try:
        if _is_http(location):
            written = _download_http(location, part, timeout, max_bytes)
        else:
            source_path = Path(location)
            if not source_path.is_file():
                raise ManifestError(f"发布包不存在：{source_path}")
            written = _copy_local(source_path, part, max_bytes)
        os.replace(part, target)

        if release_size is not None and written != release_size:
            if written < release_size:
                # 只收到一部分：绝大多数是网络中途断开。旧版本一个字节都没动。
                raise ChecksumMismatch(
                    f"下载未完成：清单 {release_size} 字节，实际只收到 {written} 字节"
                    "（连接中断）。程序未做任何改动，请重试。"
                )
            raise ChecksumMismatch(
                f"发布包大小不符：清单 {release_size} 字节，实际 {written} 字节"
                "（包被追加了内容或清单与包不匹配）"
            )
        digest = _sha256_file(target)
        if digest != release_sha:
            raise ChecksumMismatch(
                f"SHA256 校验失败：清单 {release_sha}，实际 {digest}"
            )
        verified, note = verify_signature(target, release, key_value)
        return DownloadResult(
            path=str(target),
            sha256=digest,
            size=written,
            release=release,
            signature_verified=verified,
            signature_note=note,
            temporary=temporary,
        )
    except BaseException:
        part.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
        if temporary:
            shutil.rmtree(temp_root, ignore_errors=True)
        raise


def cleanup_download(result: DownloadResult) -> None:
    """Remove a temporary download directory (safe to call twice).

    只认真 True 且父目录是本模块建的 jarvis-upgrade-download-* 临时
    目录；"false" 字符串/普通目录一律不删，防误删用户目录。
    """
    if getattr(result, "temporary", None) is not True:
        return
    raw = getattr(result, "path", None)
    if not isinstance(raw, str) or not raw:
        return
    parent = Path(raw).parent
    if not parent.name.startswith("jarvis-upgrade-download-"):
        return
    if parent.exists() and not parent.is_symlink():
        shutil.rmtree(parent, ignore_errors=True)
