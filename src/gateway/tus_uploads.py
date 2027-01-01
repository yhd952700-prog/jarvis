"""tus 1.0.0 断点续传服务端 —— 现有文件面之上的协议层（arch/tus）。

为什么按规范实现而不是嵌库（2026-12-21 审计证据，详见
``JOURNAL-arch-tus-20261221.md``）：

* ``tuspyserver``（PyPI 4.2.2）：单人维护小包、无 provenance、PyPI
  页未标许可；自有 ``files_dir`` + uid 存储模型，上传身份不绑定
  principal/Space，HEAD/PATCH/DELETE 无逐请求 membership 复验，
  完成靠 hook 搬移文件 = 第二存储权威，与 ``files.py`` 单权威 /
  Space 中性 404 口径冲突，包装等于 fork 其 router。
* ``@tus/server``（Node）：需 sidecar 第二进程 + 第二存储，Space/
  账号门要在 JS 再写一份 = 双权威，Windows 打包多一运行时。
* 结论：tus 是开放标准协议（tus.io 1.0.0，MIT），按官方规范在
  现有文件面权威之上实现最小服务端，不自创协议。前端
  ``tus-js-client`` 只认协议头，与本实现直接对接（界面接入排队
  由界面负责人线落地，本模块不动前端）。

实现面（core + creation + termination + expiration）：

* ``OPTIONS /v1/files/tus`` 能力发现（Tus-Version/Extension/Max-Size）。
* ``POST /v1/files/tus`` creation：``Upload-Length`` +
  ``Upload-Metadata``（``filename`` 必填，``path`` 目标目录、
  ``account`` 与 ``POST /v1/files/upload`` 表单同义）。
* ``HEAD /v1/files/tus/<id>`` 查 ``Upload-Offset`` 续传。
* ``PATCH /v1/files/tus/<id>`` 分片追加：offset 不符 409 不写。
* ``DELETE /v1/files/tus/<id>`` termination。
* 过期：未完成上传 24h 滑动过期（PATCH 刷新），
  ``Upload-Expires`` 告知客户端；过期分片由
  :func:`cleanup_expired_tus_uploads` 与创建时机会清扫回收。

与现有 upload 逐字同口径：Space/账号分区经 ``files._route`` +
``_assert_route_writable`` 收敛，非成员/他人会话一律中性 404；
10MB 上限（``files._MAX_UPLOAD_BYTES``，且 ``/v1/files`` 前缀已在
``http_limits`` upload 档内）；可执行后缀/存储工件拒绝；完成时
``upload_scan`` 扫描后 ``os.replace`` 落入同一分区、同名覆盖。
每次 HEAD/PATCH/DELETE 都按当前调用者重走 ``_route`` 复验
membership（中途被移出 Space 即 404），会话再绑 principal 本人。

分片隔离：``<workspace>/.data/tus_uploads/<id>.part`` + ``<id>.json``
（``.data`` 是运行期区，文件面列表/搜索不枚举、根视角直读 404，
与回收站同区）；id 为 uuid4 hex 且进路径前过形校验，穿越无门。
并发 PATCH 以进程内 per-upload 锁串行（单网关进程口径；多进程
同写一会话未验，见日志未验项）。
"""

from __future__ import annotations

import binascii
import contextlib
import json
import logging
import os
import stat
import threading
import time
import uuid
from email.utils import formatdate
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from src.common.expiry import epoch_expired
from src.common.http_headers import parse_nonneg_int_header

from . import files as files_mod
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.common.base64_codec import b64_decode
from src.common.upload_value import (
    MAX_METADATA_PAIRS,
    MAX_METADATA_RAW,
    MAX_RECORD_BYTES,
    judged_metadata_key,
    judged_metadata_value,
    judged_part_offset,
    judged_tus_record,
    judged_upload_id,
)
from src.common.policy_value import DOT_SEGMENTS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/files/tus", tags=["files-tus"])

TUS_VERSION = "1.0.0"
TUS_EXTENSIONS = "creation,termination,expiration"

#: 未完成上传滑动过期（秒）：PATCH 成功刷新。断点续传的隔夜恢复
#: 足够，过期分片不无限占盘。
_TUS_TTL_SECONDS = 24 * 3600

#: per-upload 进程内锁：并发 PATCH/DELETE/完成串行，offset 判定与
#: 追加之间无竞态窗口。
# mutex-check-c: entries are [lock, refs]; evicting/discarding an
# unlocked entry while a request had fetched the lock but not yet
# acquired it split one upload into two locks (concurrent PATCH).
_locks: Dict[str, list] = {}
_locks_guard = threading.Lock()


_LOCKS_CAP = 512


def _lock_for(upload_id: str) -> threading.Lock:
    # lock-check-c: container ids crashed unhashable, and the table
    # grew unbounded per upload id. Judge the id shape and evict
    # idle (unreferenced) entries past the cap; a referenced lock
    # is never evicted, so exclusion for in-flight uploads holds.
    judged = judged_upload_id(upload_id)
    if judged is None:
        raise ValueError("invalid upload id")
    with _locks_guard:
        entry = _locks.get(judged)
        if not (type(entry) is list and len(entry) == 2
                and type(entry[0]) is type(threading.Lock())
                and type(entry[1]) is int and entry[1] >= 0):
            if len(_locks) >= _LOCKS_CAP:
                for key in list(_locks):
                    if len(_locks) < _LOCKS_CAP:
                        break
                    old = _locks[key]
                    # Evict idle entries past the cap even when a
                    # bare fetch counted a ref (lock-check-c bound:
                    # 600 fetches must not pin 600 locks). A lock
                    # actually held is never evicted; _upload_lock
                    # rechecks table identity after acquiring, so
                    # a fetched-then-evicted lock cannot split.
                    if not (type(old) is list and len(old) == 2
                            and type(old[0]) is type(threading.Lock())
                            and old[0].locked()):
                        del _locks[key]
            entry = [threading.Lock(), 0]
            _locks[judged] = entry
        entry[1] += 1
        return entry[0]


def _release_lock(upload_id: str, lock: threading.Lock) -> None:
    judged = judged_upload_id(upload_id)
    if judged is None:
        return
    with _locks_guard:
        entry = _locks.get(judged)
        if type(entry) is list and len(entry) == 2 \
                and entry[0] is lock and type(entry[1]) is int:
            entry[1] -= 1
            if entry[1] <= 0:
                _locks.pop(judged, None)


@contextlib.contextmanager
def _upload_lock(upload_id: str):
    while True:
        lock = _lock_for(upload_id)
        lock.acquire()
        judged = judged_upload_id(upload_id)
        with _locks_guard:
            entry = _locks.get(judged) if judged else None
            current = type(entry) is list and len(entry) == 2 \
                and entry[0] is lock
        if current:
            break
        # Evicted between fetch and acquire (cap pressure):
        # retry on the table's current lock, never split.
        lock.release()
        _release_lock(upload_id, lock)
    try:
        yield lock
    finally:
        lock.release()
        _release_lock(upload_id, lock)


def _tus_dir() -> str:
    return os.path.join(files_mod._workspace_root(), ".data", "tus_uploads")


def _part_path(upload_id: str) -> str:
    return os.path.join(_tus_dir(), upload_id + ".part")


def _record_path(upload_id: str) -> str:
    return os.path.join(_tus_dir(), upload_id + ".json")


def _tus_headers(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    headers = {"Tus-Resumable": TUS_VERSION}
    if extra:
        headers.update(extra)
    return headers


def _check_version(request: Request) -> None:
    """tus 规范：版本不支持（含缺失）→ 412 + Tus-Version。"""
    if request.headers.get("tus-resumable") != TUS_VERSION:
        raise HTTPException(
            status_code=412, detail="unsupported tus version",
            headers={"Tus-Version": TUS_VERSION})


def _parse_metadata(raw: Optional[str]) -> Dict[str, str]:
    """Upload-Metadata：``key base64value`` 逗号分隔（规范格式）。

    upload-check: pairs/key/value bounded (upload_value), duplicate
    keys refused instead of last-wins ambiguity, non-str refused.
    """
    meta: Dict[str, str] = {}
    if raw is None or raw == "":
        return meta
    if not isinstance(raw, str) or len(raw) > MAX_METADATA_RAW:
        raise HTTPException(
            status_code=400, detail="Upload-Metadata 格式无效")
    pairs = [pair.strip() for pair in raw.split(",") if pair.strip()]
    if len(pairs) > MAX_METADATA_PAIRS:
        raise HTTPException(
            status_code=400, detail="Upload-Metadata 格式无效")
    for pair in pairs:
        parts = pair.split(None, 1)
        key = judged_metadata_key(parts[0])
        if key is None or key in meta:
            raise HTTPException(
                status_code=400, detail="Upload-Metadata 格式无效")
        if len(parts) == 1:
            meta[key] = ""
            continue
        try:
            value = b64_decode(parts[1].strip()).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            raise HTTPException(
                status_code=400, detail="Upload-Metadata 格式无效")
        judged = judged_metadata_value(value)
        if judged is None:
            raise HTTPException(
                status_code=400, detail="Upload-Metadata 格式无效")
        meta[key] = judged
    return meta


def _load_record(upload_id: str) -> Optional[Dict[str, Any]]:
    # upload-check: on-disk record judged as a whole (inner id must
    # equal the filename id, length within the upload cap, bounded
    # text, finite times); tampered records read as absent.
    if judged_upload_id(upload_id) is None:
        return None
    # tus-check: bound the record before parsing (a multi-MB pad
    # field was read whole, then dropped as an unknown key) and
    # judge expiry against now+TTL so a tampered far-future
    # expires_at cannot pin its .part forever.
    try:
        info = os.lstat(_record_path(upload_id))
        if not stat.S_ISREG(info.st_mode) \
                or info.st_size > MAX_RECORD_BYTES:
            return None
        with open(_record_path(upload_id), "rb") as fh:
            raw = fh.read(MAX_RECORD_BYTES + 1)
        if len(raw) > MAX_RECORD_BYTES:
            return None
        record = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError):
        return None
    return judged_tus_record(
        record, upload_id, files_mod._MAX_UPLOAD_BYTES,
        now=time.time(), max_ttl=_TUS_TTL_SECONDS)


def _save_record(record: Dict[str, Any]) -> None:
    judged = judged_tus_record(
        record, record.get("id") if isinstance(record, dict) else None,
        files_mod._MAX_UPLOAD_BYTES,
        now=time.time(), max_ttl=_TUS_TTL_SECONDS)
    if judged is None:
        raise ValueError("invalid upload record")
    record = judged
    os.makedirs(_tus_dir(), exist_ok=True)
    from src.common.atomic_write import atomic_write_text

    atomic_write_text(
        _record_path(record["id"]),
        json.dumps(record, ensure_ascii=False))


def _discard(upload_id: str) -> None:
    # upload-check: never join an unjudged id into a filesystem path.
    if judged_upload_id(upload_id) is None:
        return
    for path in (_part_path(upload_id), _record_path(upload_id)):
        try:
            os.unlink(path)
        except OSError:
            pass
    with _locks_guard:
        entry = _locks.get(upload_id)
        if not (type(entry) is list and len(entry) == 2
                and type(entry[1]) is int and entry[1] > 0):
            _locks.pop(upload_id, None)


def _offset_of(upload_id: str) -> Optional[int]:
    # tus-check: a missing .part is a resumable offset 0, but a
    # directory/symlink .part reported a fake offset (directory
    # size / link target size) and later crashed or wrote through
    # the link. Non-regular parts read None (tampered session).
    try:
        info = os.lstat(_part_path(upload_id))
    except FileNotFoundError:
        return 0
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode):
        return None
    return info.st_size


def _expires_header(record: Dict[str, Any]) -> str:
    return formatdate(float(record["expires_at"]), usegmt=True)


def _resolve_target(context: AccountContext, account: Optional[str],
                    path: str, filename: str) -> tuple[str, str]:
    """与 upload_file 同一收敛：_route + 可写门 + _resolve。

    返回 ``(abs_path, logical_path)``。非成员/越界由 _route/_resolve
    抛中性 404，与 upload 逐字一致。
    """
    files_mod._assert_safe_new_name(filename)
    route = files_mod._route(context, account, path, for_write=True)
    files_mod._assert_route_writable(context, route)
    rel_dir = route.inner
    files_mod._assert_safe_new_dir_path(rel_dir)
    files_mod._assert_not_internal_root_write(
        route, f"{rel_dir}/{filename}".strip("/") if rel_dir else filename)
    abs_dir = (
        files_mod._resolve(rel_dir, route.physical_root,
                           within_account=route.within_account,
                           context=context, mode=route.mode)
        if rel_dir else route.physical_root)
    os.makedirs(abs_dir, exist_ok=True)
    abs_path = files_mod._resolve(
        f"{rel_dir}/{filename}".strip("/") if rel_dir else filename,
        route.physical_root,
        within_account=route.within_account, context=context,
        mode=route.mode)
    logical_path = f"{route.prefix}/{rel_dir}/{filename}".strip("/")
    logical_path = "/".join(p for p in logical_path.split("/") if p)
    return abs_path, logical_path


def _owned_record(context: AccountContext,
                  upload_id: str) -> tuple[Dict[str, Any], str]:
    """取会话并复验归属：本人 + 当前 Space/账号门仍可写。

    不存在/他人/已移出 Space 一律中性 404（不可枚举）。返回
    ``(record, abs_path)``，abs_path 按当前路由重算（工作区搬移
    后仍落对分区）。
    """
    record = _load_record(upload_id)
    if record is None or record.get("principal") != context.principal:
        raise files_mod._neutral_not_found()
    abs_path, _ = _resolve_target(
        context, record.get("account"), record.get("path") or "",
        record["filename"])
    return record, abs_path


def _check_not_expired(record: Dict[str, Any]) -> None:
    if epoch_expired(record.get("expires_at") or 0):
        _discard(record["id"])
        raise HTTPException(status_code=410, detail="upload expired",
                            headers=_tus_headers())


def cleanup_expired_tus_uploads(now: Optional[float] = None) -> int:
    """清扫过期未完成上传（分片 + 记录），返回清除数。幂等。

    tus-check: garbage-named .json files were counted as removed
    on every sweep while staying on disk (fake count), and orphan
    .part files with no record were never reaped. Only sessions
    actually gone are counted; an orphan .part is reaped only
    once older than the TTL, because creation writes the .part
    before its record and a fresh orphan may be in flight.
    """
    if isinstance(now, bool) or not isinstance(now, (int, float)) \
            or now != now or now in (float("inf"), float("-inf")):
        now = time.time()
    removed = 0
    try:
        names = os.listdir(_tus_dir())
    except OSError:
        return 0
    record_ids = set()
    for name in names:
        if not name.endswith(".json"):
            continue
        upload_id = judged_upload_id(name[:-5])
        if upload_id is None:
            continue  # not a session file; never counted, not ours
        record_ids.add(upload_id)
        record = _load_record(upload_id)
        if record is None:
            # 损坏记录连同分片一并回收，不留孤儿占盘。
            with _upload_lock(upload_id):
                _discard(upload_id)
            if not os.path.exists(_record_path(upload_id)):
                removed += 1
            continue
        if epoch_expired(record.get("expires_at") or 0, now=now):
            with _upload_lock(upload_id):
                _discard(upload_id)
            if not os.path.exists(_record_path(upload_id)):
                removed += 1
    for name in names:
        if not name.endswith(".part"):
            continue
        upload_id = judged_upload_id(name[:-5])
        if upload_id is None or upload_id in record_ids:
            continue
        try:
            age = now - os.lstat(_part_path(upload_id)).st_mtime
        except OSError:
            continue
        if age <= _TUS_TTL_SECONDS:
            continue
        with _upload_lock(upload_id):
            # A record may have landed while we waited for the lock.
            if _load_record(upload_id) is not None:
                continue
            _discard(upload_id)
        if not os.path.lexists(_part_path(upload_id)):
            removed += 1
    return removed


def _finalize(context: AccountContext, record: Dict[str, Any],
              abs_path: str) -> None:
    """offset 达 length：扫描后原子落入目标分区（同名覆盖）。

    与 upload 同口径：``upload_scan`` 不过 → 422 且会话销毁，
    不留半截文件在目标区。
    """
    # tus-check: the .part must be a regular file of exactly the
    # declared length. An oversize/tampered part was read whole
    # (unbounded) and replaced the target past the declared
    # length and the upload cap; a missing/directory part crashed
    # as a bare 500. Mismatch is a neutral 409, target untouched.
    part = _part_path(record["id"])
    offset = _offset_of(record["id"])
    if judged_part_offset(offset, record.get("length")) is None \
            or offset != record.get("length"):
        if offset is not None and isinstance(record.get("length"), int) \
                and offset > record["length"]:
            _discard(record["id"])
        raise HTTPException(
            status_code=409, detail="upload incomplete",
            headers=_tus_headers())
    try:
        with open(part, "rb") as fh:
            content = fh.read(int(record["length"]) + 1)
    except OSError:
        raise HTTPException(
            status_code=409, detail="upload incomplete",
            headers=_tus_headers())
    if len(content) != int(record["length"]):
        raise HTTPException(
            status_code=409, detail="upload incomplete",
            headers=_tus_headers())
    from src.security.upload_scan import scan_bytes
    scan = scan_bytes(content, record["filename"])
    if not scan.ok:
        _discard(record["id"])
        raise HTTPException(
            status_code=422,
            detail="upload scan failed: " + ",".join(scan.findings),
            headers=_tus_headers())
    try:
        os.makedirs(os.path.dirname(abs_path) or ".", exist_ok=True)
        os.replace(part, abs_path)
    except OSError:
        # Session kept so the client can retry; no path leaks.
        raise HTTPException(
            status_code=500, detail="upload finalize failed",
            headers=_tus_headers())
    _discard(record["id"])
    logger.info("tus: completed %s (%d bytes) by %s",
                record.get("logical_path"), len(content),
                context.principal)


@router.options("")
def tus_options() -> Response:
    return Response(status_code=204, headers={
        "Tus-Version": TUS_VERSION,
        "Tus-Extension": TUS_EXTENSIONS,
        "Tus-Max-Size": str(files_mod._MAX_UPLOAD_BYTES),
    })


@router.post("", status_code=201)
def tus_create(
    request: Request,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _check_version(request)
    # tus-check: unadvertised extensions were silently ignored --
    # a checksum client believed integrity was verified and a
    # concat client believed parts would merge. Refuse instead.
    if request.headers.get("upload-concat") is not None \
            or request.headers.get("upload-checksum") is not None:
        raise HTTPException(
            status_code=400,
            detail="tus extension not supported",
            headers=_tus_headers())
    if request.headers.get("upload-defer-length") is not None:
        raise HTTPException(
            status_code=400,
            detail="creation-defer-length not supported",
            headers=_tus_headers())
    parsed_length = parse_nonneg_int_header(
        request.headers.get("upload-length"))
    length = parsed_length if parsed_length is not None else -1
    if length < 0:
        raise HTTPException(
            status_code=400, detail="Upload-Length 无效",
            headers=_tus_headers())
    if length > files_mod._MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(f"文件超过 {files_mod._MAX_UPLOAD_BYTES // (1024 * 1024)}"
                    "MB 上限"),
            headers=_tus_headers())
    meta = _parse_metadata(request.headers.get("upload-metadata"))
    filename = (meta.get("filename") or "").strip() \
        .replace("\\", "/").split("/")[-1].strip()
    if not filename or filename in DOT_SEGMENTS:
        raise HTTPException(status_code=422, detail="请选择要上传的文件",
                            headers=_tus_headers())
    try:
        files_mod._assert_safe_new_name(filename)
    except HTTPException as exc:
        raise HTTPException(
            status_code=exc.status_code, detail=exc.detail,
            headers=_tus_headers())
    path = meta.get("path") or ""
    account = meta.get("account") or None
    abs_path, logical_path = _resolve_target(context, account, path, filename)
    cleanup_expired_tus_uploads()  # 机会清扫，过期分片不占盘
    upload_id = uuid.uuid4().hex
    now = time.time()
    record = {
        "id": upload_id,
        "principal": context.principal,
        "account": account,
        "path": path,
        "filename": filename,
        "logical_path": logical_path,
        "length": length,
        "created_at": now,
        "expires_at": now + _TUS_TTL_SECONDS,
    }
    os.makedirs(_tus_dir(), exist_ok=True)
    with open(_part_path(upload_id), "wb"):
        pass
    _save_record(record)
    if length == 0:
        with _upload_lock(upload_id):
            _finalize(context, record, abs_path)
    return Response(status_code=201, headers=_tus_headers({
        "Location": f"/v1/files/tus/{upload_id}",
        "Upload-Offset": "0",
        "Upload-Expires": _expires_header(record),
    }))


@router.head("/{upload_id}")
def tus_head(
    upload_id: str,
    request: Request,
    context: AccountContext = Depends(require_account_principal),
) -> Response:
    _check_version(request)
    if judged_upload_id(upload_id) is None:
        raise files_mod._neutral_not_found()
    with _upload_lock(upload_id):
        record, _ = _owned_record(context, upload_id)
        _check_not_expired(record)
        offset = judged_part_offset(_offset_of(upload_id), record["length"])
        if offset is None:
            _discard(upload_id)
            raise files_mod._neutral_not_found()
        return Response(status_code=200, headers=_tus_headers({
            "Upload-Offset": str(offset),
            "Upload-Length": str(record["length"]),
            "Upload-Expires": _expires_header(record),
            "Cache-Control": "no-store",
        }))


async def _read_capped_patch(request: Request,
                             cap: int) -> Optional[bytes]:
    """Stream a PATCH chunk, aborting as soon as ``cap`` is crossed.

    Returns ``None`` when the chunk exceeds the remaining declared
    length; at most ``cap`` bytes are ever buffered (cap is the
    remaining Upload-Length, itself <= ``files._MAX_UPLOAD_BYTES``).
    The old raw-body parameter read the whole chunk first
    (middleware upload tier allows 50 MiB) and checked afterwards.
    """
    parts = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > cap:
            return None
        parts.append(chunk)
    return b"".join(parts)


@router.patch("/{upload_id}")
async def tus_patch(
    upload_id: str,
    request: Request,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _check_version(request)
    if judged_upload_id(upload_id) is None:
        raise files_mod._neutral_not_found()
    if request.headers.get("upload-checksum") is not None:
        raise HTTPException(
            status_code=400,
            detail="tus extension not supported",
            headers=_tus_headers())
    content_type = (request.headers.get("content-type") or "") \
        .split(";")[0].strip().lower()
    if content_type != "application/offset+octet-stream":
        raise HTTPException(
            status_code=415,
            detail="Content-Type must be application/offset+octet-stream",
            headers=_tus_headers())
    parsed_offset = parse_nonneg_int_header(
        request.headers.get("upload-offset"))
    offset = parsed_offset if parsed_offset is not None else -1
    if offset < 0:
        raise HTTPException(status_code=400, detail="Upload-Offset 无效",
                            headers=_tus_headers())
    # Pre-check under the lock, stream outside it, then re-check
    # under the lock before writing: a racing PATCH that landed
    # meanwhile makes this one a 409 with nothing written, as
    # before. Both sync phases (threading-lock acquire, record
    # read, chunk append, atomic record save, finalize scan +
    # replace) run on the shared bounded file pool, never on the
    # gateway loop: a contended lock or slow disk stalled every
    # request (probe heartbeat gap 1.26s). Busy fails fast 503
    # retryable before writing; the client resumes by offset.

    def _precheck():
        with _upload_lock(upload_id):
            record, _ = _owned_record(context, upload_id)
            _check_not_expired(record)
            current = judged_part_offset(
                _offset_of(upload_id), record["length"])
            if current is None:
                _discard(upload_id)
                raise files_mod._neutral_not_found()
            if offset != current:
                # 规范：offset 不符 409 且不得改写已收字节。
                raise HTTPException(
                    status_code=409, detail="Upload-Offset mismatch",
                    headers=_tus_headers({"Upload-Offset": str(current)}))
            return current, int(record["length"]) - current

    current, remaining = await files_mod._run_file_blocking(_precheck)
    body = await _read_capped_patch(request, remaining)
    if body is None:
        raise HTTPException(
            status_code=413,
            detail="chunk exceeds Upload-Length",
            headers=_tus_headers({"Upload-Offset": str(current)}))

    def _write():
        with _upload_lock(upload_id):
            record, abs_path = _owned_record(context, upload_id)
            _check_not_expired(record)
            current = judged_part_offset(
                _offset_of(upload_id), record["length"])
            if current is None:
                _discard(upload_id)
                raise files_mod._neutral_not_found()
            if offset != current:
                raise HTTPException(
                    status_code=409, detail="Upload-Offset mismatch",
                    headers=_tus_headers({"Upload-Offset": str(current)}))
            if current + len(body) > int(record["length"]):
                raise HTTPException(
                    status_code=413,
                    detail="chunk exceeds Upload-Length",
                    headers=_tus_headers({"Upload-Offset": str(current)}))
            if body:
                with open(_part_path(upload_id), "ab") as sink:
                    sink.write(body)
            new_offset = current + len(body)
            record["expires_at"] = time.time() + _TUS_TTL_SECONDS
            _save_record(record)
            if new_offset == int(record["length"]):
                _finalize(context, record, abs_path)
            return Response(status_code=204, headers=_tus_headers({
                "Upload-Offset": str(new_offset),
                "Upload-Expires": _expires_header(record),
            }))

    return await files_mod._run_file_blocking(_write)


@router.delete("/{upload_id}")
def tus_delete(
    upload_id: str,
    request: Request,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    _check_version(request)
    if judged_upload_id(upload_id) is None:
        raise files_mod._neutral_not_found()
    with _upload_lock(upload_id):
        record, _ = _owned_record(context, upload_id)
        _discard(record["id"])
    return Response(status_code=204, headers=_tus_headers())
