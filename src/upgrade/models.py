"""Data contracts for the self-upgrade module."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from src.common.upgrade_value import (
    judged_channel, judged_count, judged_flag, judged_optional_text,
    judged_path_tuple, judged_release_size, judged_required_text,
    judged_sha256, judged_signature,
)

from .filemanifest import FileEntry, manifest_digest


def _req(value, name):
    out = judged_required_text(value)
    if out is None:
        raise ValueError(f"{name} must be non-empty text")
    return out


def _opt(value, name):
    out = judged_optional_text(value)
    if out is False:
        raise ValueError(f"{name} must be text or None")
    return out


def _count(value, name):
    out = judged_count(value)
    if out is None:
        raise ValueError(f"{name} must be a non-negative int")
    return out


def _channel(value):
    out = judged_channel(value)
    if out is None:
        raise ValueError("channel must be stable or testing")
    return out


class CheckStatus(str, Enum):
    UPDATE_AVAILABLE = "update_available"
    UP_TO_DATE = "up_to_date"
    NOT_CONFIGURED = "not_configured"
    UNREACHABLE = "unreachable"
    INVALID_MANIFEST = "invalid_manifest"
    VERSION_UNKNOWN = "version_unknown"


CHECK_STATUS_TEXT: Dict[CheckStatus, str] = {
    CheckStatus.UPDATE_AVAILABLE: "发现新版本",
    CheckStatus.UP_TO_DATE: "已是最新版本",
    CheckStatus.NOT_CONFIGURED: "未配置更新源，无法检查更新",
    CheckStatus.UNREACHABLE: "无法检查更新",
    CheckStatus.INVALID_MANIFEST: "发布清单无效，无法检查更新",
    CheckStatus.VERSION_UNKNOWN: "无法确定当前版本，无法检查更新",
}


class Phase(str, Enum):
    """User-visible upgrade phases (the exact text is in PHASE_TEXT)."""

    CHECKING = "checking"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    BACKING_UP = "backing_up"
    APPLYING = "applying"
    SELF_CHECKING = "self_checking"
    ROLLING_BACK = "rolling_back"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


PHASE_TEXT: Dict[Phase, str] = {
    Phase.CHECKING: "检查中",
    Phase.DOWNLOADING: "下载中",
    Phase.VERIFYING: "校验中",
    Phase.BACKING_UP: "备份中",
    Phase.APPLYING: "应用中",
    Phase.SELF_CHECKING: "自检中",
    Phase.ROLLING_BACK: "回滚中",
    Phase.COMPLETED: "完成",
    Phase.FAILED: "失败",
    Phase.ROLLED_BACK: "已回滚",
}


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    artifact: str
    sha256: str
    size: Optional[int] = None
    signature: Optional[str] = None
    signature_algorithm: Optional[str] = None
    notes: str = ""
    released_at: Optional[str] = None
    #: 包内每个文件的路径 / SHA256 / 大小；apply 前逐项校验。
    files: Optional[Tuple[FileEntry, ...]] = None
    #: 该版本写入的数据 schema 版本；缺失＝旧清单，按保守规则推断。
    data_schema_version: Optional[int] = None
    #: 更新通道：stable（稳定）/ testing（测试）。旧清单缺失时由
    #: sources 按预发布与否推断（见 channels.infer_channel）。
    channel: str = "stable"

    def __post_init__(self) -> None:
        set_ = object.__setattr__
        set_(self, "version", _req(self.version, "version"))
        set_(self, "artifact", _req(self.artifact, "artifact"))
        # sha256/size/signature/algorithm 垃圾原样保留，下载层按既有
        # 口径拒绝（download-check 守卫契约）；to_dict 清洗不骑行。
        sha = judged_sha256(self.sha256)
        if sha is not None:
            set_(self, "sha256", sha)
        notes = judged_optional_text(self.notes)
        if notes is False or notes is None:
            raise ValueError("notes must be text")
        set_(self, "notes", notes)
        set_(self, "released_at", _opt(self.released_at, "released_at"))
        if self.files is not None:
            if not isinstance(self.files, (tuple, list)) or not all(
                    isinstance(f, FileEntry) for f in self.files):
                raise ValueError("files must be FileEntry items or None")
            set_(self, "files", tuple(self.files))
        if self.data_schema_version is not None:
            set_(self, "data_schema_version",
                 _count(self.data_schema_version, "data_schema_version"))
        set_(self, "channel", _channel(self.channel))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "channel": self.channel,
            "artifact": self.artifact,
            "sha256": judged_sha256(self.sha256) or "",
            "size": (size if (size := judged_release_size(self.size)) != -1
                     else None),
            "signature": bool(judged_signature(self.signature)),
            "signature_algorithm": (
                alg if isinstance(
                    alg := judged_optional_text(self.signature_algorithm), str)
                else None),
            "notes": self.notes,
            "released_at": self.released_at,
            "files_count": len(self.files) if self.files else 0,
            "file_manifest_sha256": (
                manifest_digest(self.files) if self.files else None
            ),
            "data_schema_version": self.data_schema_version,
        }


@dataclass
class CheckResult:
    status: CheckStatus
    message: str
    current_version: Optional[str] = None
    latest_version: Optional[str] = None
    release: Optional[ReleaseInfo] = None
    source: str = ""
    offline: bool = False
    checked_at: str = ""
    #: 本次查版所用通道（stable / testing）。
    channel: str = "stable"

    def __post_init__(self) -> None:
        if isinstance(self.status, str) and not isinstance(self.status, CheckStatus):
            try:
                self.status = CheckStatus(self.status)
            except ValueError:
                raise ValueError("status must be a CheckStatus") from None
        if not isinstance(self.status, CheckStatus):
            raise ValueError("status must be a CheckStatus")
        if judged_optional_text(self.message) is False or self.message is None:
            raise ValueError("message must be text")
        self.current_version = _opt(self.current_version, "current_version")
        self.latest_version = _opt(self.latest_version, "latest_version")
        if self.release is not None and not isinstance(self.release, ReleaseInfo):
            raise ValueError("release must be ReleaseInfo or None")
        if judged_optional_text(self.source) is False or self.source is None:
            raise ValueError("source must be text")
        self.offline = judged_flag(self.offline)
        if judged_optional_text(self.checked_at) is False or self.checked_at is None:
            raise ValueError("checked_at must be text")
        self.channel = _channel(self.channel)

    @property
    def update_available(self) -> bool:
        return self.status is CheckStatus.UPDATE_AVAILABLE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "message": self.message,
            "channel": self.channel,
            "current_version": self.current_version,
            "latest_version": self.latest_version,
            "release": self.release.to_dict() if self.release else None,
            "source": self.source,
            "offline": self.offline,
            "checked_at": self.checked_at,
        }


@dataclass
class DownloadResult:
    path: str
    sha256: str
    size: int
    release: ReleaseInfo
    signature_verified: bool
    signature_note: str
    temporary: bool = False

    def __post_init__(self) -> None:
        self.path = _req(self.path, "path")
        sha = judged_sha256(self.sha256)
        if sha is None:
            raise ValueError("sha256 must be 64 hex chars")
        self.sha256 = sha
        self.size = _count(self.size, "size")
        if not isinstance(self.release, ReleaseInfo):
            raise ValueError("release must be ReleaseInfo")
        self.signature_verified = judged_flag(self.signature_verified)
        if judged_optional_text(self.signature_note) is False or self.signature_note is None:
            raise ValueError("signature_note must be text")
        self.temporary = judged_flag(self.temporary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "sha256": self.sha256,
            "size": self.size,
            "release": self.release.to_dict(),
            "signature_verified": self.signature_verified,
            "signature_note": self.signature_note,
            "temporary": self.temporary,
        }


@dataclass
class ApplyResult:
    record_id: str
    backup_id: str
    from_version: str
    to_version: str
    installed_files: int
    data_checked_files: int
    message: str = "升级完成，需重启后生效"
    self_check_passed: bool = True
    self_check_issues: int = 0
    #: 本次删除的旧版本遗留文件（相对安装根）。
    pruned_files: Tuple[str, ...] = ()
    #: 保留了但已不在新包清单里的文件：用户自建内容与暂不清理的旧文件。
    kept_stale_files: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        self.record_id = _req(self.record_id, "record_id")
        self.backup_id = _req(self.backup_id, "backup_id")
        self.from_version = _req(self.from_version, "from_version")
        self.to_version = _req(self.to_version, "to_version")
        self.installed_files = _count(self.installed_files, "installed_files")
        self.data_checked_files = _count(self.data_checked_files, "data_checked_files")
        if judged_optional_text(self.message) is False or self.message is None:
            raise ValueError("message must be text")
        self.self_check_passed = judged_flag(self.self_check_passed)
        self.self_check_issues = _count(self.self_check_issues, "self_check_issues")
        for name in ("pruned_files", "kept_stale_files"):
            out = judged_path_tuple(getattr(self, name))
            if out is None:
                raise ValueError(f"{name} must be a tuple of paths")
            setattr(self, name, out)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "backup_id": self.backup_id,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "installed_files": self.installed_files,
            "data_checked_files": self.data_checked_files,
            "message": self.message,
            "self_check_passed": self.self_check_passed,
            "self_check_issues": self.self_check_issues,
            "pruned_files": list(self.pruned_files),
            "kept_stale_files": list(self.kept_stale_files),
        }


@dataclass
class RollbackResult:
    record_id: str
    backup_id: str
    from_version: str
    to_version: str
    restored_files: int
    message: str = "已回滚到升级前版本"

    def __post_init__(self) -> None:
        self.record_id = _req(self.record_id, "record_id")
        self.backup_id = _req(self.backup_id, "backup_id")
        self.from_version = _req(self.from_version, "from_version")
        self.to_version = _req(self.to_version, "to_version")
        self.restored_files = _count(self.restored_files, "restored_files")
        if judged_optional_text(self.message) is False or self.message is None:
            raise ValueError("message must be text")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "backup_id": self.backup_id,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "restored_files": self.restored_files,
            "message": self.message,
        }


@dataclass
class DataGuardIssue:
    path: str
    kind: str
    detail: str

    def __post_init__(self) -> None:
        self.path = _req(self.path, "path")
        self.kind = _req(self.kind, "kind")
        if judged_optional_text(self.detail) is False or self.detail is None:
            raise ValueError("detail must be text")

    def to_dict(self) -> Dict[str, str]:
        return {"path": self.path, "kind": self.kind, "detail": self.detail}


@dataclass
class DataGuardReport:
    ok: bool
    files_checked: int = 0
    sqlite_checked: int = 0
    json_checked: int = 0
    yaml_checked: int = 0
    issues: List[DataGuardIssue] = field(default_factory=list)
    checked_at: str = ""

    def __post_init__(self) -> None:
        self.ok = judged_flag(self.ok)
        self.files_checked = _count(self.files_checked, "files_checked")
        self.sqlite_checked = _count(self.sqlite_checked, "sqlite_checked")
        self.json_checked = _count(self.json_checked, "json_checked")
        self.yaml_checked = _count(self.yaml_checked, "yaml_checked")
        if not isinstance(self.issues, (list, tuple)) or not all(
                isinstance(i, DataGuardIssue) for i in self.issues):
            raise ValueError("issues must be DataGuardIssue items")
        self.issues = list(self.issues)
        if judged_optional_text(self.checked_at) is False or self.checked_at is None:
            raise ValueError("checked_at must be text")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "files_checked": self.files_checked,
            "sqlite_checked": self.sqlite_checked,
            "json_checked": self.json_checked,
            "yaml_checked": self.yaml_checked,
            "issues": [issue.to_dict() for issue in self.issues],
            "checked_at": self.checked_at,
        }
