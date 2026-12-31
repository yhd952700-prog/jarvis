"""云备份快照：口令加密、可带走、带滚动保留的本地快照层（大升级第二季 V10）。

与既有两套备份的分工（只许这一套口径，不另起炉灶）
----------------------------------------------------
* ``src/backup/``（每日自动备份）：本机文件级归档，密钥是**机器绑定**的随机
  密钥（``backup.key``，DPAPI 包裹）——同机回滚用，**带不走**：换机解不开。
* ``src/gateway/account_backup.py``（账号凭据包）：口令加密的核心数据跨机迁移格式（JARVIS 核心数据迁移包 / Core Data Migration Package），
  用户手动导出一个文件、到新机导入认领；一次性、防重放、限次。
* **本模块（云备份快照）**：补的是两者之间的缺口——「定期把核心数据加密
  存成快照放在本地（将来可上传云盘），机器丢了/坏了也能在新机恢复核心数据」。
  实现上**完全复用凭据包的数据面与加密信封**：

  - 数据面 = ``export_bundle`` 的收集口径（与打磨第四轮迁移面逐项一致：
    身份/凭据哈希/模型配置元数据/工作区文件/员工/目标/知识库/工作台分组与
    Bot/企业知识文档/记忆/会话/内核记忆/个人画像），**模型 Key 一律不随包**
    这条老规矩原样继承；
  - 加密 = ``src.kernels.identity._backup`` 的信封（口令 →
    PBKDF2-HMAC-SHA256 派生 256-bit 密钥 → AES-256-GCM），快照文件本身
    就是一份合法的 JARVIS 核心数据迁移包，恢复直接走既有两条恢复路径，不新造解密口径；
  - 本模块只多做三件事：**快照落盘管理**（编号/清单/校验和）、**滚动保留**
    （默认 5 份，见 ``DEFAULT_RETENTION`` 的理由）、**恢复分发**
    （全新实例走认领 ``import_bundle``；已初始化实例走合并
    ``import_bundle_for_account``——只合不覆盖，与既有口径一致）。

硬约束
------
* 口令只来自调用方参数：**不落盘、不进日志、不进审计 details、不进快照
  元数据**；元数据（sidecar JSON）只有计数、时间、校验和这类可公开信息。
* 快照默认只存本地；**云端上传默认关**，本阶段只留接口与人话指引，
  不实际上传任何用户数据。
* 每份快照的 ``bundle_id`` 唯一：恢复沿用核心数据迁移包的防重放语义——同一份快照
  在同一实例上只能成功恢复一次（认领或合并都会写回执）。要再次恢复，
  用另一份快照，或先重新做一份快照。这是既有安全口径，不在本模块放宽。
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..kernels.identity import _accounts, get_identity_manager
from . import account_backup as _ab
from .account_context import (
    AccountContext,
)
from .account_context import (
    require_account_principal as _require_account_principal,
)

logger = logging.getLogger(__name__)

#: 快照元数据（sidecar）格式标记；信封本体沿用凭据包格式，不新造。
SNAPSHOT_META_FORMAT = "jarvis.cloud.snapshot.meta.v1"
#: 快照目录环境变量（测试/迁移可覆盖）；缺省在数据目录下 cloud-backups/。
SNAPSHOT_DIR_ENV = "JARVIS_CLOUD_BACKUP_DIR"
#: 保留份数环境变量，优先级高于 settings 文件。
RETENTION_ENV = "JARVIS_CLOUD_BACKUP_RETENTION"
#: 默认保留份数。理由：每份快照是核心数据迁移包（工作区文件也随包，体积可达数十
#: MB），5 份够覆盖「最近一周内若干个回滚点」又不至于把磁盘吃满；本机文件
#: 级自动备份（保留 7 天）是第一层，云备份快照是可带走的第二层，不需要密。
DEFAULT_RETENTION = 5
MIN_RETENTION = 1
MAX_RETENTION = 100

_SETTINGS_FILE = "settings.json"
_META_SUFFIX = ".meta.json"
_BUNDLE_SUFFIX = ".bundle.json"
_lock = threading.Lock()

_SNAPSHOT_ID_RE = re.compile(r"^snap-\d{8}T\d{6}Z-[0-9a-f]{6}$")
#: settings/sidecar 是小 JSON；超限即损坏/篡改，绝不无界读进内存。
_MAX_JSON_BYTES = 1024 * 1024


def _read_json_bounded(path: Path) -> Any:
    if path.stat().st_size > _MAX_JSON_BYTES:
        raise ValueError("json too large")
    with path.open("rb") as fh:
        raw = fh.read(_MAX_JSON_BYTES + 1)
    if len(raw) > _MAX_JSON_BYTES:
        raise ValueError("json too large")
    return json.loads(raw.decode("utf-8"))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso() -> str:
    return _now().isoformat()


def _error(status: int, code: str, message: str) -> _accounts.AccountError:
    return _accounts.AccountError(status, code, message)


# --------------------------------------------------------------------------- #
# 目录与设置
# --------------------------------------------------------------------------- #


def snapshots_dir() -> Path:
    """快照目录：环境变量优先，否则 ``<数据目录>/cloud-backups``。"""
    explicit = (os.environ.get(SNAPSHOT_DIR_ENV) or "").strip()
    if explicit:
        return Path(explicit).expanduser()
    from src.common.engines import data_dir

    return data_dir() / "cloud-backups"


def _settings_path() -> Path:
    return snapshots_dir() / _SETTINGS_FILE


def _read_settings() -> Dict[str, Any]:
    try:
        raw = _read_json_bounded(_settings_path())
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _write_settings(settings: Dict[str, Any]) -> None:
    from src.common.cloud_value import clean_settings

    settings = clean_settings(settings)
    target = _settings_path()
    try:
        snapshots_dir().mkdir(parents=True, exist_ok=True)
        from src.common.atomic_write import atomic_write_text

        atomic_write_text(
            target, json.dumps(settings, ensure_ascii=False, indent=2))
    except OSError:
        raise _error(500, "CLOUD_BACKUP_SETTINGS_FAILED",
                     "云备份设置保存失败，请重试")


def effective_retention() -> int:
    """保留份数：环境变量 > settings 文件 > 默认 5；越界钳制到 [1, 100]。"""
    raw_env = (os.environ.get(RETENTION_ENV) or "").strip()
    value: Any = None
    if raw_env:
        try:
            value = int(raw_env)
        except ValueError:
            value = None
    if value is None:
        value = _read_settings().get("retention")
    from src.common.snapshot_value import judged_retention

    return judged_retention(value, default=DEFAULT_RETENTION,
                            low=MIN_RETENTION, high=MAX_RETENTION)


def set_retention(count: int) -> int:
    """把保留份数写入 settings（聊天/设置页共用这一条路径）。"""
    if isinstance(count, bool) or not isinstance(count, int):
        raise _error(400, "CLOUD_BACKUP_RETENTION_INVALID", "保留份数必须是整数")
    number = max(MIN_RETENTION, min(MAX_RETENTION, count))
    with _lock:
        settings = _read_settings()
        settings["retention"] = number
        _write_settings(settings)
    return number


def cloud_upload_enabled() -> bool:
    """云端上传开关（默认关）。开启也只是允许调用上传接口，不代表已接通。"""
    from src.common.snapshot_value import judged_upload_enabled

    return judged_upload_enabled(
        _read_settings().get("cloud_upload_enabled", False))


# --------------------------------------------------------------------------- #
# 快照清单（sidecar 元数据：只有可公开信息，绝不含口令与内容）
# --------------------------------------------------------------------------- #


def _meta_path(snapshot_id: str) -> Path:
    return snapshots_dir() / f"{snapshot_id}{_META_SUFFIX}"


def _bundle_path(snapshot_id: str) -> Path:
    return snapshots_dir() / f"{snapshot_id}{_BUNDLE_SUFFIX}"


def _check_snapshot_id(snapshot_id: str) -> str:
    from src.common.snapshot_value import judged_snapshot_id

    text = judged_snapshot_id(snapshot_id)
    if text is None:
        raise _error(400, "CLOUD_BACKUP_SNAPSHOT_INVALID", "快照编号无效")
    return text


def _read_meta(snapshot_id: str) -> Dict[str, Any]:
    path = _meta_path(snapshot_id)
    try:
        raw = _read_json_bounded(path)
    except FileNotFoundError:
        raise _error(404, "CLOUD_BACKUP_SNAPSHOT_NOT_FOUND", "没有这份快照")
    except (OSError, ValueError):
        raise _error(500, "CLOUD_BACKUP_META_BROKEN", "快照清单损坏，无法读取")
    if not isinstance(raw, dict) or raw.get("format") != SNAPSHOT_META_FORMAT:
        raise _error(500, "CLOUD_BACKUP_META_BROKEN", "快照清单损坏，无法读取")
    from src.common.snapshot_value import clean_stored_meta

    return clean_stored_meta(raw)


def _snapshot_visible(meta: Dict[str, Any], actor: Optional[str],
                      is_root: bool = False) -> bool:
    """快照归属门（backend-five22）：actor=None 是内部调用
    （修剪/状态聚合）全集；对外面 root 全见，成员只见自己
    exported_by 的快照，无归属 legacy 只给 root。"""
    from src.common.snapshot_value import meta_visible

    return meta_visible(meta, actor, is_root)


def list_snapshots(actor: Optional[str] = None,
                   is_root: bool = False) -> List[Dict[str, Any]]:
    """按时间从新到旧列出快照元数据（不读包体；actor 给定时
    按归属过滤，label/计数不泄漏他人快照）。"""
    directory = snapshots_dir()
    if not directory.is_dir():
        return []
    metas: List[Dict[str, Any]] = []
    mtimes: Dict[str, int] = {}
    for path in directory.glob(f"*{_META_SUFFIX}"):
        try:
            raw = _read_json_bounded(path)
        except (OSError, ValueError):
            logger.warning("cloud backup meta unreadable: %s", path.name)
            continue
        from src.common.snapshot_value import (
            clean_stored_meta, meta_filename_matches,
        )

        file_id = path.name[: -len(_META_SUFFIX)]
        if (isinstance(raw, dict)
                and raw.get("format") == SNAPSHOT_META_FORMAT
                and meta_filename_matches(raw, file_id)):
            metas.append(clean_stored_meta(raw))
            try:
                mtimes[file_id] = path.stat().st_mtime_ns
            except OSError:
                mtimes[file_id] = 0
    from src.common.snapshot_value import meta_sort_key

    # Same-second snapshots share the id stamp and differ only by
    # random suffix: sorting by id alone pruned the newest at
    # random (retention test). File mtime breaks the tie in true
    # creation order; tampered created_at still never sorts.
    metas.sort(key=lambda m: (meta_sort_key(m),
                              mtimes.get(m.get("snapshot_id"), 0)),
               reverse=True)
    return [m for m in metas if _snapshot_visible(m, actor, is_root)]


def _public_meta(meta: Dict[str, Any]) -> Dict[str, Any]:
    """对外清单项：只给人看得懂的字段（形状判定 snapshot_value）。"""
    from src.common.snapshot_value import clean_public_meta

    return clean_public_meta(meta)


def cloud_backup_status(actor: Optional[str] = None,
                        is_root: bool = False) -> Dict[str, Any]:
    """云备份现状：几份快照、保留几份、云上传开没开。
    actor 给定时计数/latest 只数本人可见快照。"""
    metas = list_snapshots(actor=actor, is_root=is_root)
    from src.common.snapshot_value import clean_public_meta

    total = sum(clean_public_meta(meta)["bundle_bytes"] for meta in metas)
    return {
        "snapshots_dir": str(snapshots_dir()),
        "count": len(metas),
        "total_bytes": total,
        "retention": effective_retention(),
        "latest": _public_meta(metas[0]) if metas else None,
        "cloud_upload": {
            "enabled": cloud_upload_enabled(),
            "provider": None,
            "guidance": (
                "云端上传默认关：快照先存在本机。想放到云盘防丢，把快照目录"
                "里的 .bundle.json 文件拷进你的云盘即可（文件已加密，没口令"
                "打不开）；自动上传功能开启后会在这里显示进度。"
            ),
        },
    }


# --------------------------------------------------------------------------- #
# 创建 / 删除 / 修剪
# --------------------------------------------------------------------------- #


def create_snapshot(
    *,
    actor: str,
    scope: str,
    passphrase: str,
    is_root: bool,
    label: str = "",
) -> Dict[str, Any]:
    """做一份加密快照：收集与加密全部复用凭据包，本模块只负责落盘与保留。

    口令只在内存里传给 ``export_bundle``，不写任何文件与日志。

    流式落盘（FULLMARKS 泄漏修复）：导出经 ``sealed_bundle_to`` 直接
    写密封包文件，再分块拷进快照目录并随拷随算 sha256——旧路
    （dict 返回 + ``json.dumps`` + ``write_text``）在 15MB 包上峰值
    约 +66MB，全程不再物化 base64 回串。
    """
    import tempfile

    from src.common.cloud_value import (
        judged_actor, judged_label, judged_passphrase, judged_scope,
    )
    from src.common.upgrade_value import judged_flag

    actor_text = judged_actor(actor)
    scope_text = judged_scope(scope)
    passphrase_text = judged_passphrase(passphrase)
    label_text = judged_label(label)
    if (actor_text is None or scope_text is None
            or passphrase_text is None or label_text is None
            or not isinstance(is_root, bool)):
        raise _error(400, "CLOUD_BACKUP_CREATE_INVALID",
                     "快照参数无效")
    actor, scope, passphrase, label = (
        actor_text, scope_text, passphrase_text, label_text)
    is_root = judged_flag(is_root)
    manager = get_identity_manager()
    subtree = manager.subtree_principals(actor)
    with tempfile.TemporaryDirectory(prefix="jarvis_snapshot_") as tmp:
        sealed_tmp = os.path.join(tmp, "sealed.json")
        result = _ab.export_bundle(
            actor=actor,
            scope=scope,
            passphrase=passphrase,
            subtree=subtree,
            is_root=is_root,
            sealed_bundle_to=sealed_tmp,
        )
        digest = hashlib.sha256()
        stamp = _now().strftime("%Y%m%dT%H%M%SZ")
        snapshot_id = f"snap-{stamp}-{uuid.uuid4().hex[:6]}"
        # 同秒编号碰撞绝不覆盖已有快照：换随机后缀直到空位
        while (_bundle_path(snapshot_id).exists()
               or _meta_path(snapshot_id).exists()):
            snapshot_id = f"snap-{stamp}-{uuid.uuid4().hex[:6]}"
        from src.common.snapshot_value import (
            clean_create_result, clean_public_meta,
        )

        try:
            sealed_bytes = os.path.getsize(sealed_tmp)
        except OSError:
            raise _error(500, "CLOUD_BACKUP_CREATE_FAILED",
                         "快照创建失败，请重试")
        cleaned = clean_create_result(
            result, scope=scope, bundle_bytes=sealed_bytes)
        meta = {
            "format": SNAPSHOT_META_FORMAT,
            "snapshot_id": snapshot_id,
            "bundle_id": cleaned["bundle_id"],
            "created_at": _now_iso(),
            "label": clean_public_meta({"label": label})["label"],
            "scope": cleaned["scope"],
            "exported_by": actor,
            "members": cleaned["members"],
            "files": cleaned["files"],
            "bytes": cleaned["bytes"],
            "bundle_bytes": cleaned["bundle_bytes"],
            "bundle_sha256": "",
        }
        with _lock:
            try:
                directory = snapshots_dir()
                directory.mkdir(parents=True, exist_ok=True)
                with open(sealed_tmp, "rb") as src, open(
                    _bundle_path(snapshot_id), "wb"
                ) as dest:
                    while True:
                        chunk = src.read(256 * 1024)
                        if not chunk:
                            break
                        digest.update(chunk)
                        dest.write(chunk)
                meta["bundle_sha256"] = digest.hexdigest()
                from src.common.atomic_write import atomic_write_json

                atomic_write_json(_meta_path(snapshot_id), meta)
            except OSError:
                # 半成品绝不留孤儿包/清单，原始路径细节不回吐。
                for partial in (_bundle_path(snapshot_id),
                                _meta_path(snapshot_id)):
                    try:
                        partial.unlink()
                    except OSError:
                        pass
                raise _error(500, "CLOUD_BACKUP_CREATE_FAILED",
                             "快照创建失败，请重试")
            pruned = _prune_locked()
    manager.record_event(
        action="account.cloud_backup.snapshot_created",
        actor=actor,
        target=snapshot_id,
        outcome="allowed",
        details={
            "scope": meta["scope"],
            "members": meta["members"],
            "files": meta["files"],
            "bytes": meta["bytes"],
            "bundle_bytes": meta["bundle_bytes"],
            "pruned": pruned,
        },
    )
    return {
        "ok": True,
        "snapshot": _public_meta(meta),
        "pruned": pruned,
        "retention": effective_retention(),
        "notice": cleaned["notice"],
    }


def _prune_locked() -> List[str]:
    """滚动保留：超出保留份数的最旧快照连包带清单一起删。调用方须持锁。"""
    retention = effective_retention()
    metas = list_snapshots()
    pruned: List[str] = []
    for meta in metas[retention:]:
        from src.common.snapshot_value import judged_snapshot_id

        snapshot_id = judged_snapshot_id(meta.get("snapshot_id"))
        if snapshot_id is None:
            continue
        failed = False
        for path in (_bundle_path(snapshot_id), _meta_path(snapshot_id)):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                failed = True
                logger.warning("cloud backup prune failed: %s", path.name)
                break  # 包体没删掉就留清单，快照仍可见可重试
        if not failed:
            pruned.append(snapshot_id)
    return pruned


def delete_snapshot(*, actor: str, snapshot_id: str) -> Dict[str, Any]:
    """删一份快照（包体 + 清单）。他人快照中性 404 零副作用
    （backend-five22；root 不限）。"""
    from src.common.cloud_value import judged_actor

    actor_text = judged_actor(actor)
    if actor_text is None:
        raise _error(404, "CLOUD_BACKUP_SNAPSHOT_NOT_FOUND", "没有这份快照")
    actor = actor_text
    snapshot_id = _check_snapshot_id(snapshot_id)
    meta = _read_meta(snapshot_id)  # 不存在直接 404
    from .space_guard import principal_is_root

    if not _snapshot_visible(meta, actor, principal_is_root(actor)):
        raise _error(404, "CLOUD_BACKUP_SNAPSHOT_NOT_FOUND", "没有这份快照")
    with _lock:
        failed = False
        for path in (_bundle_path(snapshot_id), _meta_path(snapshot_id)):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                failed = True
                break  # 包体没删掉就留清单，不留看不见的孤儿包
        if failed:
            raise _error(500, "CLOUD_BACKUP_DELETE_FAILED",
                         "快照删除失败，请重试")
    get_identity_manager().record_event(
        action="account.cloud_backup.snapshot_deleted",
        actor=actor,
        target=snapshot_id,
        outcome="allowed",
        details={},
    )
    return {"ok": True, "snapshot_id": snapshot_id}


# --------------------------------------------------------------------------- #
# 恢复：分发到既有两条恢复路径，语义与凭据包完全一致
# --------------------------------------------------------------------------- #


def load_snapshot_bundle(snapshot_id: str) -> Dict[str, Any]:
    """读出快照包体并核对校验和；对不上直接拒绝，绝不把坏包送进恢复路径。"""
    snapshot_id = _check_snapshot_id(snapshot_id)
    meta = _read_meta(snapshot_id)
    from src.common.snapshot_value import bundle_size_matches, meta_matches

    bundle_path = _bundle_path(snapshot_id)
    try:
        # 先 stat 对账再读：篡改的巨型包绝不整读进内存才发现对不上。
        bundle_size = bundle_path.stat().st_size
        if not bundle_size_matches(meta, bundle_size):
            raise _error(
                400, "CLOUD_BACKUP_SNAPSHOT_CORRUPT",
                "快照文件校验对不上，可能已损坏；请换一份快照恢复")
        from src.common.atomic_write import read_bounded_bytes

        raw = read_bounded_bytes(bundle_path, bundle_size)
    except FileNotFoundError:
        raise _error(404, "CLOUD_BACKUP_SNAPSHOT_NOT_FOUND", "快照文件不见了")
    except OSError:
        raise _error(
            400, "CLOUD_BACKUP_SNAPSHOT_CORRUPT",
            "快照文件校验对不上，可能已损坏；请换一份快照恢复")

    digest = hashlib.sha256(raw).hexdigest()
    if (not meta_matches(meta, snapshot_id)
            or not bundle_size_matches(meta, len(raw))
            or digest != meta["bundle_sha256"]):
        raise _error(
            400,
            "CLOUD_BACKUP_SNAPSHOT_CORRUPT",
            "快照文件校验对不上，可能已损坏；请换一份快照恢复",
        )
    try:
        bundle = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise _error(
            400, "CLOUD_BACKUP_SNAPSHOT_CORRUPT", "快照文件已损坏，无法读取"
        )
    if not isinstance(bundle, dict):
        raise _error(
            400, "CLOUD_BACKUP_SNAPSHOT_CORRUPT", "快照文件已损坏，无法读取"
        )
    return bundle


def restore_snapshot(
    *,
    snapshot_id: str,
    passphrase: str,
    actor: Optional[str] = None,
) -> Dict[str, Any]:
    """从一份本地快照恢复。

    * 本机还没有账号树 → 走认领（``import_bundle``）：账号树、凭据、全部
      数据一次恢复，等同换机导入；
    * 本机已初始化 → 走合并（``import_bundle_for_account``，须给 ``actor``）：
      只把快照里属于本人的数据合回来，按主键去重、绝不覆盖现场数据、
      绝不碰账号树与登录密码。

    防重放沿用凭据包口径：同一份快照在同一实例只能成功恢复一次。
    """
    from src.common.cloud_value import (
        clean_restore_result, judged_actor, judged_passphrase,
    )

    passphrase_text = judged_passphrase(passphrase)
    if passphrase_text is None:
        raise _error(400, "CLOUD_BACKUP_PASSPHRASE_INVALID", "恢复口令无效")
    passphrase = passphrase_text
    if actor is not None:
        actor_text = judged_actor(actor)
        if actor_text is None:
            raise _error(400, "CLOUD_BACKUP_ACTOR_REQUIRED",
                         "本机已有账号，合并恢复需要先登录")
        actor = actor_text
    snapshot_id = _check_snapshot_id(snapshot_id)
    bundle = load_snapshot_bundle(snapshot_id)
    manager = get_identity_manager()
    if manager.account_root() is None:
        result = clean_restore_result(
            _ab.import_bundle(bundle=bundle, passphrase=passphrase))
        if result is None:
            raise _error(500, "CLOUD_BACKUP_RESTORE_FAILED",
                         "快照恢复失败，请重试")
        result["snapshot_id"] = snapshot_id
        result["restore_mode"] = "fresh_claim"
        return result
    if not actor:
        raise _error(
            400,
            "CLOUD_BACKUP_ACTOR_REQUIRED",
            "本机已有账号，合并恢复需要先登录",
        )
    result = clean_restore_result(_ab.import_bundle_for_account(
        bundle=bundle, passphrase=passphrase, actor=actor))
    if result is None:
        raise _error(500, "CLOUD_BACKUP_RESTORE_FAILED",
                     "快照恢复失败，请重试")
    result["snapshot_id"] = snapshot_id
    result["restore_mode"] = "existing_account_merge"
    return result


# --------------------------------------------------------------------------- #
# 云端上传：只留接口与指引，默认关，本阶段不实际上传
# --------------------------------------------------------------------------- #


def upload_snapshot(snapshot_id: str, *, provider: Any = None) -> Dict[str, Any]:
    """把一份快照上传到云端（接口占位）。

    默认关：开关没开直接返回人话指引；开关开了但还没有接入任何云盘
    提供方（``provider`` 为空）时如实返回「暂未接通」，绝不假报已上传。
    真正的提供方接入后，只需实现 ``provider.upload(path, meta)`` 并在
    这里注入，快照格式与本地管理都不用动。
    """
    snapshot_id = _check_snapshot_id(snapshot_id)
    meta = _read_meta(snapshot_id)
    if not cloud_upload_enabled():
        return {
            "ok": False,
            "status": "disabled",
            "snapshot_id": snapshot_id,
            "message": (
                "云端上传还没开启。快照已经安全存在本机；想先防丢，"
                "把这份快照文件拷进你的云盘就行（已加密，没口令打不开）："
                + str(_bundle_path(snapshot_id))
            ),
        }
    if provider is None:
        return {
            "ok": False,
            "status": "unavailable",
            "snapshot_id": snapshot_id,
            "message": "云端上传已开启，但还没有接通任何云盘，暂时传不了；快照仍在本机。",
        }
    from src.common.cloud_value import clean_upload_meta, clean_upload_result
    from src.common.snapshot_value import bundle_size_matches, meta_matches

    # 包体不存在/串号/校验对不上绝不调 provider 假报已上传。
    bundle_path = _bundle_path(snapshot_id)
    verified = meta_matches(meta, snapshot_id)
    if verified:
        try:
            digest = hashlib.sha256()
            size = 0
            with bundle_path.open("rb") as fh:
                while True:
                    chunk = fh.read(256 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    digest.update(chunk)
            verified = (bundle_size_matches(meta, size)
                        and digest.hexdigest() == meta["bundle_sha256"])
        except OSError:
            verified = False
    if not verified:
        return {"ok": False, "status": "failed",
                "snapshot_id": snapshot_id,
                "message": "快照文件不存在或校验对不上，没有上传；请换一份快照。"}
    try:
        raw_result = provider.upload(
            _bundle_path(snapshot_id), clean_upload_meta(meta))
    except Exception:  # noqa: BLE001 - provider 失败如实回，不泄细节
        return {"ok": False, "status": "failed",
                "snapshot_id": snapshot_id,
                "message": "云端上传失败，快照仍在本机。"}
    result = clean_upload_result(raw_result)
    if result is None:
        return {"ok": False, "status": "failed",
                "snapshot_id": snapshot_id,
                "message": "云端上传没有确认成功，快照仍在本机。"}
    return {"ok": True, "status": "uploaded",
            "snapshot_id": snapshot_id, "result": result}


# --------------------------------------------------------------------------- #
# 已登录接口：状态/清单/创建/恢复/删除/保留份数
# --------------------------------------------------------------------------- #

owner_router = APIRouter(prefix="/v1/owner/cloud-backup", tags=["owner"])


class _CreateSnapshotRequest(BaseModel):
    passphrase: str = Field(..., min_length=8, max_length=256)
    scope: str = "all"
    label: str = ""


class _RestoreSnapshotRequest(BaseModel):
    snapshot_id: str
    passphrase: str = Field(..., min_length=8, max_length=256)


class _RetentionRequest(BaseModel):
    retention: int


@owner_router.get("")
def cloud_backup_overview(
    context: AccountContext = Depends(_require_account_principal),
) -> Dict[str, Any]:
    """云备份现状 + 快照清单（已登录；只见本人/root 全集）。"""
    status = cloud_backup_status(actor=context.principal,
                                 is_root=context.is_root)
    status["snapshots"] = [
        _public_meta(meta) for meta in list_snapshots(
            actor=context.principal, is_root=context.is_root)]
    return status
