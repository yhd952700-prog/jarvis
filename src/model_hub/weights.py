"""本地模型权重管理（全球融合29分片B）：权重目录唯一权威。

职责：本地权重（GGUF 等）登记清单（大小/sha256/来源）、目录扫描
登记、下载续传（httpx Range，经 src/common/http_client 单出口）、
校验、删除/清理，以及把已装权重登记进 model_hub 为本地 provider
可选模型（model_hub 仍是供应商/模型唯一中心，本模块不另建第二套
provider 账本；凭证只引用——本地权重 auth_kind=none，无凭证原文）。

诚实口径：未装权重不编造 provider/模型；下载中断或 sha256 校验
失败只留 .part 与 partial 登记，绝不冒充完整可用文件；来源 URL
只存去 query/fragment 的形态（下载令牌不落登记）。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file

import hashlib
import json
import os
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlsplit, urlunsplit

from src.common.filename_value import single_component_name
from src.common.hash_value import judged_sha256, sha256_matches
from src.common.hub_value import (
    hub_label_or_none, sha256_or_none, size_or_zero,
    weight_source_or_empty, weight_status_or_missing,
)
from src.common.path_guard import resolve_guarded
from src.common.size_value import bounded_size, size_or_default
from src.common.policy_value import HTTP_SCHEMES

#: 权重目录环境变量（默认数据目录下 local-weights/）。
WEIGHTS_DIR_ENV = "JARVIS_LOCAL_WEIGHTS_DIR"

WEIGHT_FORMATS = {
    ".gguf": "gguf",
    ".safetensors": "safetensors",
    ".bin": "bin",
    ".onnx": "onnx",
    ".pt": "pytorch",
    ".pth": "pytorch",
    ".ckpt": "checkpoint",
}
STATUSES = ("available", "partial", "missing", "corrupt")
_CHUNK = 1024 * 1024
#: 单权重下载硬上限：无 expected_size 时也绝不无界填盘。
MAX_WEIGHT_BYTES = 256 * 1024 * 1024 * 1024


class WeightsError(Exception):
    """带机器可读 code 的权重管理错误（网关映射错误信封）。"""

    code = "weights_error"

    def __init__(self, message: str, code: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code

    def to_envelope(self) -> Dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message}}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def default_weights_root() -> Path:
    env = os.environ.get(WEIGHTS_DIR_ENV, "").strip()
    if env:
        return Path(env).expanduser()
    from src.common.data_paths import data_dir_or_default

    return Path(data_dir_or_default()) / "local-weights"


def _safe_filename(filename: str) -> str:
    # 单分量判定唯一权威 filename_value：反斜杠穿越/保留名/非法字符/
    # 控制字符/超长/容器一律拒，错误不回显原名（不 repr 骑行）。
    name = single_component_name(
        filename.strip() if isinstance(filename, str) else filename)
    if name is None or name.endswith(".part"):
        raise WeightsError("权重文件名不合法", code="bad_filename")
    if Path(name).suffix.lower() not in WEIGHT_FORMATS:
        raise WeightsError(
            f"不支持的权重格式（支持 {sorted(WEIGHT_FORMATS)}）",
            code="bad_format")
    return name


def _strip_url_secrets(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


class LocalWeightsManager:
    """权重目录登记/续传/校验/删除的唯一实现（线程锁串行写登记）。"""

    def __init__(self, root: Optional[Any] = None,
                 transport: Any = None,
                 validate_target: Any = None) -> None:
        self.root = Path(root).expanduser() if root else default_weights_root()
        self._transport = transport  # 测试注入 httpx MockTransport
        # SSRF 守卫：默认 net_guard 全验（私网/回环/元数据拒绝、DNS 钉住）；
        # 仅测试注入假上游时替换，生产路径不可绕过。
        self._validate_target = validate_target
        # RLock：scan/cleanup 持锁内调 summary->list 重入
        self._lock = threading.RLock()

    # -- 登记文件 ----------------------------------------------------- #
    @property
    def _registry_path(self) -> Path:
        return self.root / "registry.json"

    def _guarded_path(self, filename: Any) -> Path:
        """登记文件名经唯一权威守卫解析到权重目录内；越界即拒。

        登记文件可被篡改指向目录外（../、绝对路径、符号链接），
        一律 fail-closed，判定不本地复刻。
        """
        try:
            resolved = resolve_guarded(str(filename or ""), str(self.root))
        except Exception as exc:
            raise WeightsError(
                "权重路径不在权重目录内，拒绝处理",
                code="path_outside_weights_root") from exc
        path = Path(resolved)
        if path == Path(os.path.realpath(self.root)):
            raise WeightsError(
                "权重路径不在权重目录内，拒绝处理",
                code="path_outside_weights_root")
        return path

    def _load(self) -> List[Dict[str, Any]]:
        if not self._registry_path.is_file():
            return []
        try:
            data = load_json_file(self._registry_path)
            rows = data.get("weights") if isinstance(data, dict) else None
            if not isinstance(rows, list):
                raise ValueError("registry shape")
            return [r for r in rows if isinstance(r, dict)]
        except (OSError, ValueError) as exc:
            # 登记损坏 fail-closed：绝不静默当空清单后被下一次保存清零
            raise WeightsError(
                "权重登记文件损坏，拒绝覆盖（请先修复 registry.json）",
                code="registry_corrupt") from exc

    def _save(self, rows: List[Dict[str, Any]]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        from src.common.atomic_write import atomic_write_text

        atomic_write_text(
            self._registry_path,
            json.dumps({"weights": rows}, ensure_ascii=False, indent=1))

    def _public(self, row: Dict[str, Any]) -> Dict[str, Any]:
        # hub-check: whitelist view -- tampered registry rows never
        # ride secret/extra fields or garbage shapes into public.
        row = row if isinstance(row, dict) else {}
        out: Dict[str, Any] = {
            "id": hub_label_or_none(row.get("id"), 100),
            "filename": hub_label_or_none(row.get("filename"), 500),
            "format": hub_label_or_none(row.get("format"), 50),
            "size_bytes": size_or_zero(row.get("size_bytes")),
            "sha256": sha256_or_none(row.get("sha256")),
            "source": weight_source_or_empty(row.get("source")),
            "space_id": hub_label_or_none(row.get("space_id"), 200),
            "created_at": hub_label_or_none(row.get("created_at"), 100),
            "verified_at": hub_label_or_none(row.get("verified_at"), 100),
            "provider_id": hub_label_or_none(row.get("provider_id"), 200),
            "model_pk": hub_label_or_none(row.get("model_pk"), 200),
        }
        try:
            path = self._guarded_path(row.get("filename"))
        except WeightsError:
            out["status"] = "missing"
            out["available"] = False
            out["path"] = str(self.root)
            out["downloaded_bytes"] = 0
            return out
        status = weight_status_or_missing(row.get("status"))
        if status == "available" and not path.is_file():
            status = "missing"  # 文件已不在：如实降级，不冒充可用
        out["status"] = status
        out["available"] = status == "available" and path.is_file()
        out["path"] = str(path)
        part = Path(str(path) + ".part")
        out["downloaded_bytes"] = part.stat().st_size if part.is_file() \
            else (path.stat().st_size if path.is_file() else 0)
        return out

    def _visible(self, row: Dict[str, Any],
                 space_id: Optional[str]) -> bool:
        if space_id is None:
            return True
        judged_space = hub_label_or_none(space_id, 200)
        if judged_space is None:
            return False
        row_space = row.get("space_id") if isinstance(row, dict) else None
        return row_space is None or (
            hub_label_or_none(row_space, 200) == judged_space)

    def _find(self, rows: List[Dict[str, Any]], weight_id: str,
              space_id: Optional[str] = None) -> Dict[str, Any]:
        for row in rows:
            if row.get("id") == weight_id and self._visible(row, space_id):
                return row
        raise WeightsError(f"权重不存在: {weight_id}", code="weight_not_found")

    # -- 清单 --------------------------------------------------------- #
    def list(self, space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._public(r) for r in self._load()
                    if self._visible(r, space_id)]

    def summary(self, space_id: Optional[str] = None) -> Dict[str, Any]:
        rows = self.list(space_id)
        return {
            "total": len(rows),
            "available": sum(1 for r in rows if r["available"]),
            "partial": sum(1 for r in rows if r["status"] == "partial"),
            "total_bytes": sum(size_or_default(r.get("size_bytes"), 0)
                               for r in rows if r["available"]),
            "root": str(self.root),
        }

    # -- 登记 --------------------------------------------------------- #
    def _register_file(self, rows: List[Dict[str, Any]], path: Path,
                       source: Dict[str, Any],
                       space_id: Optional[str]) -> Dict[str, Any]:
        sha = _sha256_file(path)
        for row in rows:
            if row.get("sha256") == sha and row.get("space_id") == space_id \
                    and row.get("status") == "available":
                return row  # 同内容同作用域幂等，不复制第二份
        row = {
            "id": uuid.uuid4().hex[:16],
            "filename": path.name,
            "format": WEIGHT_FORMATS[path.suffix.lower()],
            "size_bytes": path.stat().st_size,
            "sha256": sha,
            "source": source,
            "status": "available",
            "space_id": space_id,
            "created_at": _now(),
            "verified_at": _now(),
            "provider_id": None,
            "model_pk": None,
        }
        rows.append(row)
        return row

    def register_local(self, path: str,
                       space_id: Optional[str] = None) -> Dict[str, Any]:
        src = Path(str(path or "")).expanduser()
        if not src.is_file():
            raise WeightsError(f"权重文件不存在: {path}",
                               code="weight_file_missing")
        name = _safe_filename(src.name)
        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            dest = self._guarded_path(name)
            if src.resolve() != dest.resolve():
                if dest.exists() and _sha256_file(dest) != _sha256_file(src):
                    raise WeightsError(
                        f"权重目录已有同名不同内容文件: {name}",
                        code="filename_conflict")
                if not dest.exists():
                    tmp = self._guarded_path(name + ".part")
                    with open(src, "rb") as fin, open(tmp, "wb") as fout:
                        shutil.copyfileobj(fin, fout, _CHUNK)
                    os.replace(tmp, dest)
            rows = self._load()
            row = self._register_file(
                rows, dest,
                {"kind": "local_file", "origin": str(src)}, space_id)
            self._save(rows)
            return self._public(row)

    def scan(self, space_id: Optional[str] = None) -> Dict[str, Any]:
        """登记权重目录内尚未登记的权重文件（.part/非权重跳过）。"""
        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            rows = self._load()
            known = {r.get("filename") for r in rows}
            registered = []
            for path in sorted(self.root.iterdir()):
                if not path.is_file() or path.name in known:
                    continue
                if path.suffix.lower() not in WEIGHT_FORMATS:
                    continue
                row = self._register_file(
                    rows, path, {"kind": "scan", "origin": str(path)},
                    space_id)
                registered.append(self._public(row))
            self._save(rows)
            return {"registered": registered,
                    "weights": [self._public(r) for r in rows
                                if self._visible(r, space_id)],
                    "summary": self.summary(space_id)}

    def _assert_download_target(self, url: str) -> None:
        if self._validate_target is not None:
            self._validate_target(url)
            return
        from src.ai.net_guard import assert_safe_runtime_target
        try:
            assert_safe_runtime_target(url, context="权重下载")
        except Exception as exc:
            raise WeightsError(f"下载地址被安全守卫拒绝: {exc}",
                               code="download_target_rejected") from exc

    # -- 下载续传 ----------------------------------------------------- #
    def download(self, url: str, filename: str,
                 expected_sha256: Optional[str] = None,
                 expected_size: Optional[int] = None,
                 space_id: Optional[str] = None) -> Dict[str, Any]:
        name = _safe_filename(filename)
        url = str(url or "").strip()
        if urlsplit(url).scheme not in HTTP_SCHEMES:
            raise WeightsError("下载地址必须是 http/https",
                               code="bad_download_url")
        if expected_sha256 is not None and expected_sha256 != "" \
                and judged_sha256(expected_sha256) is None:
            raise WeightsError("expected_sha256 必须是 64 位十六进制",
                               code="bad_sha256")
        # 尺寸判定唯一权威：坏 expected_size 下载前就拒，
        # 不等写满盘后 int(inf) 才崩。
        expected = None
        if expected_size is not None:
            expected = bounded_size(
                expected_size, low=1, high=MAX_WEIGHT_BYTES)
            if expected is None:
                raise WeightsError(
                    f"expected_size 不合法: {expected_size!r}",
                    code="bad_expected_size")
        from src.common.http_client import httpx_client

        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            dest = self._guarded_path(name)
            part = self._guarded_path(name + ".part")
            offset = part.stat().st_size if part.is_file() else 0
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            try:
                with httpx_client(self._transport, timeout=60.0,
                                  follow_redirects=False) as client:
                    # 手动跟随重定向：每一跳都重新过 SSRF 守卫，
                    # 防公网地址 302 跳进内网/云元数据。
                    current = url
                    for _hop in range(6):
                        self._assert_download_target(current)
                        stream = client.stream("GET", current,
                                               headers=headers)
                        resp = stream.__enter__()
                        if resp.status_code in (301, 302, 303, 307, 308):
                            location = resp.headers.get("location", "")
                            stream.__exit__(None, None, None)
                            if not location:
                                raise WeightsError(
                                    "下载重定向缺少 Location",
                                    code="download_failed")
                            current = urljoin(current, location)
                            continue
                        break
                    else:
                        raise WeightsError("下载重定向次数过多",
                                           code="download_failed")
                    try:
                        if resp.status_code == 416 and offset:
                            # .part 已达全长才定版；超长 .part 不是完整权重
                            crange = resp.headers.get("content-range", "")
                            total = crange.rsplit("/", 1)[-1].strip()
                            if total.isdigit() and int(total) != offset:
                                raise WeightsError(
                                    "本地 .part 长度与上游全长不符，"
                                    "保留待清理后重下",
                                    code="range_mismatch")
                        elif resp.status_code == 206 and offset:
                            crange = resp.headers.get("content-range", "")
                            if not crange.startswith(f"bytes {offset}-"):
                                raise WeightsError(
                                    "上游续传区间不符，保留 .part 待重试",
                                    code="range_mismatch")
                            self._write_stream(
                                resp, part, append=True,
                                cap=expected or MAX_WEIGHT_BYTES)
                        elif resp.status_code == 200:
                            # 上游不支持 Range：从头写，不拼错位内容
                            self._write_stream(
                                resp, part, append=False,
                                cap=expected or MAX_WEIGHT_BYTES)
                        else:
                            raise WeightsError(
                                f"下载失败：上游 HTTP {resp.status_code}",
                                code="download_failed")
                    finally:
                        stream.__exit__(None, None, None)
            except WeightsError:
                self._mark_partial(name, url, space_id)
                raise
            except Exception as exc:  # noqa: BLE001 - 中断保留 .part 可续
                self._mark_partial(name, url, space_id)
                raise WeightsError(
                    f"下载中断（已保留 .part，可续传）: {exc}",
                    code="download_interrupted") from exc
            size = part.stat().st_size if part.is_file() else 0
            if expected is not None and size != expected:
                self._mark_partial(name, url, space_id)
                raise WeightsError(
                    f"下载大小不符：得到 {size}，期望 {expected_size}"
                    "（保留 .part，不冒充完整）",
                    code="size_mismatch")
            sha = _sha256_file(part) if part.is_file() else ""
            if expected_sha256 and not sha256_matches(sha, expected_sha256):
                self._mark_partial(name, url, space_id)
                raise WeightsError(
                    "sha256 校验失败（保留 .part，不冒充完整权重）",
                    code="checksum_mismatch")
            os.replace(part, dest)
            # 同名文件已被新下载替换：旧登记（partial/旧 sha）一律失效，
            # 不留同名重复行冒充两份权重
            rows = [r for r in self._load()
                    if r.get("filename") != name]
            row = self._register_file(
                rows, dest,
                {"kind": "download", "url": _strip_url_secrets(url)},
                space_id)
            self._save(rows)
            return self._public(row)

    @staticmethod
    def _write_stream(resp: Any, part: Path, append: bool,
                      cap: int = MAX_WEIGHT_BYTES) -> None:
        # 边写边计数：超过上限立刻停，绝不把整包写满盘再判断。
        written = part.stat().st_size if append and part.is_file() else 0
        with open(part, "ab" if append else "wb") as fh:
            for chunk in resp.iter_bytes(_CHUNK):
                if written + len(chunk) > cap:
                    fh.write(chunk[:max(0, cap - written)])
                    raise WeightsError(
                        f"下载大小超过上限 {cap} 字节（保留 .part）",
                        code="size_mismatch")
                fh.write(chunk)
                written += len(chunk)

    def _mark_partial(self, name: str, url: str,
                      space_id: Optional[str]) -> None:
        rows = self._load()
        for row in rows:
            if row.get("filename") == name:
                # 已有同名登记（partial 或 available）不造第二行
                self._save(rows)
                return
        rows.append({
            "id": uuid.uuid4().hex[:16],
            "filename": name,
            "format": WEIGHT_FORMATS[Path(name).suffix.lower()],
            "size_bytes": 0,
            "sha256": None,
            "source": {"kind": "download",
                       "url": _strip_url_secrets(url)},
            "status": "partial",
            "space_id": space_id,
            "created_at": _now(),
            "verified_at": None,
            "provider_id": None,
            "model_pk": None,
        })
        self._save(rows)

    # -- 校验 / 删除 / 清理 ------------------------------------------- #
    def verify(self, weight_id: str,
               space_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            rows = self._load()
            row = self._find(rows, weight_id, space_id)
            path = self._guarded_path(row.get("filename"))
            if not path.is_file():
                row["status"] = "missing"
            elif not sha256_matches(_sha256_file(path), row.get("sha256")):
                # Empty/garbage recorded hash is unverifiable, never
                # available+verified (hash-check).
                row["status"] = "corrupt"
            else:
                row["status"] = "available"
                row["size_bytes"] = path.stat().st_size
                row["verified_at"] = _now()
            self._save(rows)
            return self._public(row)

    def delete(self, weight_id: str,
               space_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            rows = self._load()
            row = self._find(rows, weight_id, space_id)
            # 只删权重目录内文件，登记被篡改指向目录外一律拒绝
            path = self._guarded_path(row.get("filename"))
            freed = 0
            for target in (path, Path(str(path) + ".part")):
                if target.resolve().parent != Path(
                        os.path.realpath(self.root)):
                    raise WeightsError("权重路径不在权重目录内，拒绝删除",
                                       code="path_outside_weights_root")
                if target.is_file():
                    freed += target.stat().st_size
                    target.unlink()
            rows = [r for r in rows if r.get("id") != weight_id]
            self._save(rows)
            return {"deleted": True, "id": weight_id, "freed_bytes": freed}

    def cleanup(self, space_id: Optional[str] = None) -> Dict[str, Any]:
        """清 .part 残留与 missing 登记；available/corrupt 文件不动。"""
        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            rows = self._load()
            freed = 0
            removed_parts = 0
            for part in sorted(self.root.glob("*.part")):
                freed += part.stat().st_size
                part.unlink()
                removed_parts += 1
            kept, removed_missing = [], 0
            for row in rows:
                try:
                    path = self._guarded_path(row.get("filename"))
                    exists = path.is_file()
                except WeightsError:
                    exists = False  # 篡改指向目录外：按不存在处理，不碰外文件
                if row.get("status") in ("partial", "missing") \
                        and not exists:
                    removed_missing += 1
                    continue
                kept.append(row)
            self._save(kept)
            return {"removed_parts": removed_parts,
                    "removed_missing": removed_missing,
                    "freed_bytes": freed,
                    "summary": self.summary(space_id)}

    # -- model_hub 登记 ----------------------------------------------- #
    def register_provider(self, service: Any,
                          weight_id: Optional[str] = None,
                          space_id: Optional[str] = None) -> Dict[str, Any]:
        """已装权重 -> model_hub 本地 provider + 模型行（幂等）。

        未装（无 available 权重）诚实拒绝；provider 状态保持
        not_connected（未经真实推理验证，不冒充已连接）。
        """
        with self._lock:
            rows = self._load()
            chosen = [self._find(rows, weight_id, space_id)] \
                if weight_id else [r for r in rows
                                   if self._visible(r, space_id)]
            available = [r for r in chosen if self._public(r)["available"]]
            if not available:
                raise WeightsError(
                    "尚无已装本地权重，先登记/下载权重再登记为本地供应商",
                    code="no_local_weights")
            provider = None
            for cand in service.list_providers(space_id=space_id):
                if cand.get("adapter_type") == "local_weights":
                    provider = cand
                    break
            if provider is None:
                provider = service.create_provider(
                    display_name="本地模型权重",
                    adapter_type="local_weights",
                    protocol="custom",
                    base_url=None,
                    auth_kind="none",
                    space_id=space_id,
                )
            existing = {m.get("upstream_model_id"): m
                        for m in service.list_models()
                        if m.get("provider_id") == provider["provider_id"]}
            models = []
            for row in available:
                model = existing.get(row["filename"])
                if model is None:
                    model = service.create_model(
                        provider["provider_id"],
                        upstream_model_id=row["filename"],
                        display_name=row["filename"],
                        capabilities={},
                        capability_source="unknown",
                        source="local_weights",
                        space_id=space_id,
                    )
                row["provider_id"] = provider["provider_id"]
                row["model_pk"] = model["model_pk"]
                models.append(model)
            self._save(rows)
            return {"provider": provider, "models": models,
                    "weights": [self._public(r) for r in available]}


__all__ = ["LocalWeightsManager", "WeightsError", "WEIGHT_FORMATS",
           "WEIGHTS_DIR_ENV", "default_weights_root"]
