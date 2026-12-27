"""技能分享包：导出/导入校验的唯一权威（V3 提前线 D 分片 C）。

取代手写市场面（``src/plugins/marketplace`` 的自创搜索/版本/md5/哈希链，
无生产调用方，已删除）与无签名 ``export_zip``。本模块只负责分享包的
**格式、内容寻址、签名与 Space 绑定**；条目路径/后缀/上限判定仍归
TS 技能包核心（经 ``skill_install.stage_upload``），技能语义解析仍归
``skill_import``（Agent Skills ``SKILL.md`` frontmatter），落盘仍归
``skill_install``，装后未启用 + 首跑审批仍归既有导入路径——不复刻、
不绕过。

成熟核心（均为已声明依赖，不新增下载）：
- ``packaging``（Apache-2.0/BSD）：版本解析/归一与兼容 SpecifierSet，
  不再手写版本比较。
- ``cryptography``（Apache-2.0/BSD）：Ed25519 签名/验签（RFC 8032，
  确定性签名，同输入同包字节）。
- 标准库 ``hashlib`` sha256：逐文件内容寻址 + 包摘要。

信任模型（fail-closed）：签名只证明完整性；导入还必须命中调用方给出
的受信签名者指纹集合（本机签名者，或用户带外核对后填入的指纹）。
无受信集合、指纹不符、算法未声明/未知、哈希不符、Space 不符，
一律拒绝整包，绝不降级为「无签名也装」。
"""

from __future__ import annotations
from src.common.hash_chain import canonical_bytes
from functools import partial

import base64
import hashlib
import io
import os
import zipfile
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
    load_pem_private_key,
)
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import Version

from .skill_manifest import SkillManifestError, normalize_permission_manifest
from src.common.base64_codec import b64_decode
from src.common.version_value import judged_version_text
from src.common.digest_value import package_digest_rows
from src.common.market_value import (
    share_blob, share_files, share_manifest, share_max_total,
    share_relpath, share_skill_id, share_text, share_trusted,
)

FORMAT = "jarvis-skill-share"
FORMAT_VERSION = 1
MANIFEST_NAME = "JARVIS-SHARE.json"
SIGNER_ALG = "ed25519"
#: Agent Skills 规范清单（与 skill_install._MANIFEST_NAMES 同口径）。
_SKILL_MANIFESTS = ("SKILL.md", "skill.json")
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


class SkillShareError(ValueError):
    """分享包校验失败。消息面向用户，必须能直接展示。"""


def _fail(message: str) -> None:
    raise SkillShareError(message)


_canonical = partial(canonical_bytes, ensure_ascii=False)


def signer_fingerprint(public_key: Ed25519PublicKey) -> str:
    raw = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return hashlib.sha256(raw).hexdigest()


def load_or_create_signer(path: str) -> Ed25519PrivateKey:
    """本机签名者私钥：不存在则生成并以 0600 落盘，存在则载入。

    载入失败（损坏/非 Ed25519）直接抛错，绝不静默换一把新钥匙冒充
    原签名者——换钥匙必须由用户显式删文件。
    """
    if type(path) is not str or not path or len(path) > 4096 or "\x00" in path:
        _fail("本机技能分享签名钥匙路径不合法，拒绝导出。")
    if os.path.islink(path) or (os.path.exists(path)
                                and not os.path.isfile(path)):
        _fail("本机技能分享签名钥匙路径不合法，拒绝导出。")
    if os.path.isfile(path):
        with open(path, "rb") as handle:
            raw_key = handle.read(65537)
        if len(raw_key) > 65536:
            _fail("本机技能分享签名钥匙文件过大，拒绝导出。")
        try:
            key = load_pem_private_key(raw_key, password=None)
        except ValueError:
            _fail("本机技能分享签名钥匙损坏，拒绝导出。")
        if not isinstance(key, Ed25519PrivateKey):
            _fail("本机技能分享签名钥匙不是 Ed25519，拒绝导出。")
        return key
    key = Ed25519PrivateKey.generate()
    directory = os.path.dirname(os.path.abspath(path))
    try:
        os.makedirs(directory, exist_ok=True)
    except OSError:
        _fail("本机技能分享签名钥匙目录不可用，拒绝导出。")
    pem = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, pem)
    finally:
        os.close(fd)
    return key


def _package_digest(files: Iterable[Mapping[str, Any]]) -> str:
    rows = package_digest_rows(
        list(files) if isinstance(files, (list, tuple)) else None)
    if rows is None:
        return ""
    payload = "".join(f"{path}\0{sha}\0{size}\n"
                      for path, sha, size in rows)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _check_relpath(rel: Any) -> str:
    judged = share_relpath(rel)
    if judged is None:
        _fail("分享包文件路径不合法，拒绝整包。")
    return judged


def _write_deterministic_zip(entries: Mapping[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=_ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, entries[name])
    return buffer.getvalue()


def _manifest_declaration(raw: Any) -> Any:
    if type(raw) is dict and raw.get("permissions") is not None:
        # Never list() a bare string into characters; garbage shapes
        # pass through to the schema authority and are refused there.
        def _seq(value):
            return list(value) if type(value) in (list, tuple) else value
        return {
            "actions": _seq(raw.get("permissions")),
            "files": _seq(raw.get("files") or []),
            "accounts": _seq(raw.get("accounts") or []),
            "network": _seq(raw.get("network") or []),
            "env": _seq(raw.get("env") or []),
            "filesystem": raw.get("filesystem") or "none",
            "subprocess": _seq(raw.get("subprocess") or []),
        }
    return raw


def build_share_package(
    files: Mapping[str, bytes],
    *,
    skill_id: str,
    name: str,
    version: str,
    space_id: str,
    signer: Ed25519PrivateKey,
    exported_at: str,
    requires: str = "",
    permission_manifest: Any = None,
) -> bytes:
    """把已安装技能的文件集打成签名分享包（确定性字节）。"""
    skill_id = share_skill_id(skill_id)
    if skill_id is None:
        _fail("技能 id 不合法，无法导出分享包。")
    space_id = share_text(space_id, 256)
    if space_id is None:
        _fail("分享包必须绑定一个 Space，拒绝无 Space 导出。")
    name = share_text(name, 500)
    exported_at = share_text(exported_at, 128)
    if name is None or exported_at is None:
        _fail("分享包名称/导出时间不合法，拒绝导出分享包。")
    if not isinstance(signer, Ed25519PrivateKey):
        _fail("分享包签名者不合法，拒绝导出分享包。")
    # 版本判定委托 version_value（version-check 续批 b）：只认真文本，
    # float/容器绝不强转，错误文案不回吐垃圾原文。
    judged = judged_version_text(version)
    if judged is None:
        _fail("技能版本不是合法版本，拒绝导出分享包。")
    normalized_version = str(Version(judged))
    if requires is None:
        requires = ""
    if type(requires) is not str or len(requires) > 500:
        _fail("兼容声明不合法，拒绝导出分享包。")
    if requires:
        if "===" in requires or ";" in requires:
            _fail("兼容声明不合法，拒绝导出分享包。")
        try:
            SpecifierSet(requires)
        except InvalidSpecifier:
            _fail("兼容声明不合法，拒绝导出分享包。")
    files = share_files(files)
    if not files:
        _fail("技能包里没有任何文件，拒绝导出分享包。")
    if not any(rel in _SKILL_MANIFESTS for rel in files):
        _fail("技能包缺少 SKILL.md / skill.json，拒绝导出分享包。")

    try:
        # 权限清单进签名面：导入方验签即验权限声明，篡改清单必破签。
        # 存量记录只有 canonical 列表时按列表收敛；结构化明细原样保留。
        declaration = _manifest_declaration(permission_manifest or {})
        normalized_manifest = normalize_permission_manifest(declaration)
    except SkillManifestError as exc:
        _fail(str(exc))
    file_rows = [
        {
            "path": rel,
            "sha256": hashlib.sha256(files[rel]).hexdigest(),
            "size": len(files[rel]),
        }
        for rel in sorted(files)
    ]
    public_key = signer.public_key()
    manifest: Dict[str, Any] = {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "skill_id": skill_id,
        "name": name,
        "version": normalized_version,
        "requires": requires,
        "permission_manifest": normalized_manifest,
        "space_id": space_id,
        "exported_at": exported_at,
        "files": file_rows,
        "package_digest": _package_digest(file_rows),
        "signer": {
            "alg": SIGNER_ALG,
            "public_key": base64.b64encode(
                public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
            ).decode("ascii"),
            "fingerprint": signer_fingerprint(public_key),
        },
    }
    manifest["signature"] = base64.b64encode(
        signer.sign(_canonical(manifest))
    ).decode("ascii")

    entries = {f"{skill_id}/{rel}": files[rel] for rel in files}
    entries[MANIFEST_NAME] = _canonical(manifest)
    return _write_deterministic_zip(entries)


@dataclass(frozen=True)
class VerifiedShare:
    manifest: Dict[str, Any]
    files: Dict[str, bytes]
    inner_zip: bytes


def verify_share_package(
    blob: bytes,
    *,
    expected_space_id: str,
    trusted_fingerprints: Iterable[str],
    max_total_bytes: int,
) -> VerifiedShare:
    """验签 + 验哈希 + Space/信任门，全过才返回内层技能包。

    ``inner_zip`` 是去掉分享清单、按原技能目录结构确定性重打的 zip，
    交既有 ``stage_upload`` 走 TS 核心条目判定与安全落盘。
    """
    trusted = share_trusted(trusted_fingerprints)
    if not trusted:
        _fail("没有受信签名者指纹，拒绝导入分享包（fail-closed）。")
    expected_space_id = share_text(expected_space_id, 256)
    if expected_space_id is None:
        _fail("导入分享包必须指定目标 Space，拒绝无 Space 导入。")
    max_total_bytes = share_max_total(max_total_bytes)
    if max_total_bytes is None:
        _fail("分享包总量上限不合法，拒绝整包。")
    blob = share_blob(blob)
    if blob is None:
        _fail("分享包不是有效的 zip 文件，拒绝整包。")
    try:
        archive = zipfile.ZipFile(io.BytesIO(blob))
    except zipfile.BadZipFile:
        _fail("分享包不是有效的 zip 文件，拒绝整包。")
    with archive:
        names = [info.filename for info in archive.infolist() if not info.is_dir()]
        if len(names) > 10001:
            _fail("分享包条目过多，拒绝整包。")
        if len(names) != len(set(names)):
            _fail("分享包里有重名条目，拒绝整包。")
        if names.count(MANIFEST_NAME) != 1:
            _fail(f"分享包缺少唯一的 {MANIFEST_NAME} 清单，拒绝整包。")
        total = sum(info.file_size for info in archive.infolist())
        if total > max_total_bytes:
            _fail("分享包解压后超过总量上限，拒绝整包。")
        manifest = share_manifest(archive.read(MANIFEST_NAME))
        if manifest is None:
            _fail("分享包清单不可解析，拒绝整包。")
        raw_entries = {
            name: archive.read(name) for name in names if name != MANIFEST_NAME
        }

    format_version = manifest.get("format_version")
    if manifest.get("format") != FORMAT or type(format_version) is not int \
            or format_version != FORMAT_VERSION:
        _fail("分享包格式/格式版本不识别，拒绝整包。")
    skill_id = share_skill_id(manifest.get("skill_id"))
    if skill_id is None:
        _fail("分享包技能 id 不合法，拒绝整包。")
    if share_text(manifest.get("name"), 500) is None or \
            share_text(manifest.get("exported_at"), 128) is None:
        _fail("分享包名称/导出时间不合法，拒绝整包。")
    if manifest.get("space_id") != expected_space_id:
        _fail("分享包绑定的 Space 与目标 Space 不一致，拒绝跨 Space 导入。")
    if judged_version_text(manifest.get("version")) is None:
        _fail("分享包版本不合法，拒绝整包。")
    requires = manifest.get("requires")
    if requires is None:
        requires = ""
    if type(requires) is not str or len(requires) > 500 \
            or "===" in requires or ";" in requires:
        _fail("分享包兼容声明不合法，拒绝整包。")
    if requires:
        try:
            SpecifierSet(requires)
        except InvalidSpecifier:
            _fail("分享包兼容声明不合法，拒绝整包。")

    signer = manifest.get("signer")
    if type(signer) is not dict:
        _fail("分享包签名者不合法，拒绝整包。")
    # 未声明/未知算法 = 未验证，绝不默认按 Ed25519 读（P0-8c 口径）。
    if signer.get("alg") != SIGNER_ALG:
        _fail("分享包签名算法未声明或不识别，拒绝整包。")
    if type(signer.get("public_key")) is not str or \
            type(manifest.get("signature")) is not str:
        _fail("分享包签名材料不合法，拒绝整包。")
    try:
        public_raw = b64_decode(signer["public_key"])
        signature = b64_decode(manifest["signature"])
    except ValueError:
        _fail("分享包签名材料不是合法 base64，拒绝整包。")
    if len(public_raw) != 32 or len(signature) != 64:
        _fail("分享包签名材料长度不合法，拒绝整包。")
    fingerprint = hashlib.sha256(public_raw).hexdigest()
    if type(signer.get("fingerprint")) is not str or \
            signer["fingerprint"].lower() != fingerprint:
        _fail("分享包签名者指纹与公钥不一致，拒绝整包。")
    if fingerprint not in trusted:
        _fail(
            "分享包签名者不在受信名单内，拒绝导入；"
            f"签名者指纹 {fingerprint}，带外核对后再填入导入。"
        )
    unsigned = {key: value for key, value in manifest.items() if key != "signature"}
    try:
        Ed25519PublicKey.from_public_bytes(public_raw).verify(
            signature, _canonical(unsigned)
        )
    except (InvalidSignature, ValueError):
        _fail("分享包签名验证失败，拒绝整包。")

    try:
        # 签名覆盖权限清单；验签后按词表收敛，非法声明整包拒绝。
        # 旧分享包无此字段按空清单读，内层包若声明权限会在导入面
        # 因清单不一致被拒，不静默放行。
        manifest["permission_manifest"] = normalize_permission_manifest(
            _manifest_declaration(manifest.get("permission_manifest"))
        )
    except SkillManifestError as exc:
        _fail(str(exc))

    rows = manifest.get("files")
    if type(rows) is not list or not rows or len(rows) > 10000:
        _fail("分享包文件清单为空，拒绝整包。")
    declared: Dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if type(row) is not dict:
            _fail("分享包文件清单条目不合法，拒绝整包。")
        rel = _check_relpath(row.get("path"))
        if rel in declared:
            _fail(f"分享包文件清单重名「{rel}」，拒绝整包。")
        declared[rel] = row
    if type(manifest.get("package_digest")) is not str or \
            _package_digest(rows) != manifest["package_digest"]:
        _fail("分享包摘要与文件清单不一致，拒绝整包。")
    if not any(rel in _SKILL_MANIFESTS for rel in declared):
        _fail("分享包缺少 SKILL.md / skill.json，拒绝整包。")

    prefix = f"{skill_id}/"
    actual: Dict[str, bytes] = {}
    for entry_name, data in raw_entries.items():
        if not entry_name.startswith(prefix):
            _fail(f"分享包条目「{entry_name}」不在技能目录内，拒绝整包。")
        actual[entry_name[len(prefix):]] = data
    if set(actual) != set(declared):
        _fail("分享包实际文件与清单不一致（多/少文件），拒绝整包。")
    for rel, data in actual.items():
        row = declared[rel]
        if len(data) != row.get("size") or hashlib.sha256(data).hexdigest() != row.get("sha256"):
            _fail(f"分享包文件「{rel}」哈希/大小与清单不一致，已被篡改，拒绝整包。")

    inner = _write_deterministic_zip(
        {f"{skill_id}/{rel}": actual[rel] for rel in actual}
    )
    # Whitelist rebuild: signed extra keys never ride into callers.
    clean_manifest = {
        key: manifest[key] for key in (
            "format", "format_version", "skill_id", "name", "version",
            "requires", "permission_manifest", "space_id", "exported_at",
            "package_digest",
        ) if key in manifest
    }
    clean_manifest["files"] = [
        {"path": row["path"], "sha256": row["sha256"], "size": row["size"]}
        for row in rows
    ]
    clean_manifest["signer"] = {
        key: signer[key] for key in ("alg", "public_key", "fingerprint")
    }
    return VerifiedShare(manifest=clean_manifest, files=actual,
                         inner_zip=inner)


def is_share_package(blob: bytes) -> bool:
    """zip 根部带分享清单即按分享包走验签路径（不许绕过验签直装）。"""
    if share_blob(blob) is None:
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            return MANIFEST_NAME in archive.namelist()
    except zipfile.BadZipFile:
        return False
