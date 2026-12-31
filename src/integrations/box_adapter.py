"""
Box Integration Adapter for Jarvis AI OS.

Provides integration with Box API for file upload/download, folder management,
file versioning, sharing and collaboration, comments, tasks, search,
and users and groups. 判定唯一权威 src/common/box_value.py
（box-check 20261226）：写面垃圾零调用拒绝，读面坏行跳过。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.box_value import (
    BOX_MAX_DOWNLOAD_BYTES, BOX_MAX_RESPONSE_BYTES,
    box_api_base_or_raise, box_bool_value, box_bounded_body,
    box_count_value, box_datetime_or_raise,
    box_dict_rows, box_dict_value, box_entries,
    box_enum_or_raise, box_enum_value, box_fields_or_raise,
    box_file_bytes_or_raise,
    box_id_or_raise, box_id_value,
    box_item_type_or_raise, box_kwargs_or_raise, box_optional_id,
    box_optional_text, box_response_json,
    box_string_list_or_raise, box_text_or_raise, box_text_value,
    box_token_or_raise, box_upload_base,
    box_upload_name_or_raise, box_url_value,
    crm_bool_or_raise, crm_limit_or_raise, crm_offset_or_raise,
)
from src.common.checksum_value import (
    judged_content_md5, judged_etag, judged_sha1_hex)
from src.common.multipart_form import MultipartField, encode_multipart_form
from .base_adapter import (
    credential_safe_urlopen,
    BoundedTtlDict,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.path_quote import quote_segment


def _content_md5_or_raise(value):
    """Content-MD5 只认真 base64/hex MD5；垃圾零调用拒绝不进头。"""
    if value is None or value == "":
        return ""
    judged = judged_content_md5(value)
    if judged is None:
        raise ValueError("invalid box content_md5")
    return judged


class BoxItemType(str, Enum):
    FILE = "file"
    FOLDER = "folder"
    WEB_LINK = "web_link"


class BoxItemStatus(str, Enum):
    ACTIVE = "active"
    TRASHED = "trashed"
    DELETED = "deleted"


class BoxAccessLevel(str, Enum):
    OPEN = "open"
    COMPANY = "company"
    COLLABORATORS = "collaborators"


class BoxPermission(str, Enum):
    EDITOR = "editor"
    VIEWER = "viewer"
    PREVIEWER = "previewer"
    UPLOADER = "uploader"
    PREVIEWER_UPLOADER = "previewer uploader"
    VIEWER_UPLOADER = "viewer uploader"
    CO_OWNER = "co-owner"
    OWNER = "owner"


class BoxTaskResolutionState(str, Enum):
    COMPLETED = "completed"
    INCOMPLETE = "incomplete"
    APPROVED = "approved"
    REJECTED = "rejected"


def _exact(data: Any) -> Dict[str, Any]:
    # evil dict 子类 get 钩子崩回吐 secret（box-check-b）
    return data if type(data) is dict else {}


def _parent_id(data: Dict[str, Any]) -> str:
    parent = _exact(data).get("parent")
    return box_id_value(parent.get("id")) \
        if type(parent) is dict else ""


def _path_rows(data: Dict[str, Any]) -> list:
    coll = _exact(data).get("path_collection")
    return box_dict_rows(coll.get("entries")) \
        if type(coll) is dict else []


@dataclass
class BoxFile:
    id: str = ""
    type: BoxItemType = BoxItemType.FILE
    name: str = ""
    description: str = ""
    size: int = 0
    parent_id: str = ""
    path: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    modified_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    modified_by: Dict[str, Any] = field(default_factory=dict)
    owned_by: Dict[str, Any] = field(default_factory=dict)
    status: BoxItemStatus = BoxItemStatus.ACTIVE
    sha1: str = ""
    etag: str = ""
    version_number: str = ""
    url: str = ""
    content_created_at: str = ""
    content_modified_at: str = ""
    shared_link: Optional[Dict[str, Any]] = None
    is_externally_owned: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = box_enum_value(
            self.type, BoxItemType, BoxItemType.FILE)
        self.name = box_text_value(self.name)
        self.description = box_text_value(self.description, 100000)
        self.size = box_count_value(self.size)
        self.parent_id = box_id_value(self.parent_id)
        self.path = box_dict_rows(self.path)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.created_by = box_dict_value(self.created_by)
        self.modified_by = box_dict_value(self.modified_by)
        self.owned_by = box_dict_value(self.owned_by)
        self.status = box_enum_value(
            self.status, BoxItemStatus, BoxItemStatus.ACTIVE)
        self.sha1 = judged_sha1_hex(self.sha1) or ""
        self.etag = judged_etag(self.etag) or ""
        self.version_number = box_text_value(
            self.version_number, 128)
        self.url = box_url_value(self.url)
        self.content_created_at = box_text_value(
            self.content_created_at, 64)
        self.content_modified_at = box_text_value(
            self.content_modified_at, 64)
        self.shared_link = box_dict_value(self.shared_link) \
            if self.shared_link is not None else None
        self.is_externally_owned = box_bool_value(
            self.is_externally_owned)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxFolder:
    id: str = ""
    type: BoxItemType = BoxItemType.FOLDER
    name: str = ""
    description: str = ""
    size: int = 0
    parent_id: str = ""
    path: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    modified_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    modified_by: Dict[str, Any] = field(default_factory=dict)
    owned_by: Dict[str, Any] = field(default_factory=dict)
    status: BoxItemStatus = BoxItemStatus.ACTIVE
    etag: str = ""
    item_status: str = "active"
    item_collection: Dict[str, Any] = field(default_factory=dict)
    shared_link: Optional[Dict[str, Any]] = None
    has_collaborations: bool = False
    is_externally_owned: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = box_enum_value(
            self.type, BoxItemType, BoxItemType.FOLDER)
        self.name = box_text_value(self.name)
        self.description = box_text_value(self.description, 100000)
        self.size = box_count_value(self.size)
        self.parent_id = box_id_value(self.parent_id)
        self.path = box_dict_rows(self.path)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.created_by = box_dict_value(self.created_by)
        self.modified_by = box_dict_value(self.modified_by)
        self.owned_by = box_dict_value(self.owned_by)
        self.status = box_enum_value(
            self.status, BoxItemStatus, BoxItemStatus.ACTIVE)
        self.etag = judged_etag(self.etag) or ""
        self.item_status = box_enum_value(
            self.item_status, BoxItemStatus,
            BoxItemStatus.ACTIVE).value
        self.item_collection = box_dict_value(self.item_collection)
        self.shared_link = box_dict_value(self.shared_link) \
            if self.shared_link is not None else None
        self.has_collaborations = box_bool_value(
            self.has_collaborations)
        self.is_externally_owned = box_bool_value(
            self.is_externally_owned)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxFileVersion:
    id: str = ""
    type: str = "file_version"
    name: str = ""
    size: int = 0
    created_at: str = ""
    modified_at: str = ""
    modified_by: Dict[str, Any] = field(default_factory=dict)
    version_number: str = ""
    sha1: str = ""
    trashed_at: str = ""
    purged_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "file_version"
        self.name = box_text_value(self.name)
        self.size = box_count_value(self.size)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.modified_by = box_dict_value(self.modified_by)
        self.version_number = box_text_value(
            self.version_number, 128)
        self.sha1 = judged_sha1_hex(self.sha1) or ""
        self.trashed_at = box_text_value(self.trashed_at, 64)
        self.purged_at = box_text_value(self.purged_at, 64)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxSharedLink:
    url: str = ""
    download_url: str = ""
    vanity_url: str = ""
    access: BoxAccessLevel = BoxAccessLevel.OPEN
    effective_access: str = ""
    is_password_enabled: bool = False
    is_download_preview_allowed: bool = True
    unshared_at: str = ""
    download_count: int = 0
    preview_count: int = 0
    permissions: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.url = box_url_value(self.url)
        self.download_url = box_url_value(self.download_url)
        self.vanity_url = box_text_value(self.vanity_url, 255)
        self.access = box_enum_value(
            self.access, BoxAccessLevel, BoxAccessLevel.OPEN)
        self.effective_access = box_text_value(
            self.effective_access, 64)
        self.is_password_enabled = box_bool_value(
            self.is_password_enabled)
        self.is_download_preview_allowed = box_bool_value(
            self.is_download_preview_allowed, default=True)
        self.unshared_at = box_text_value(self.unshared_at, 64)
        self.download_count = box_count_value(self.download_count)
        self.preview_count = box_count_value(self.preview_count)
        self.permissions = box_dict_value(self.permissions)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxCollaboration:
    id: str = ""
    type: str = "collaboration"
    role: BoxPermission = BoxPermission.VIEWER
    created_by: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    modified_at: str = ""
    expires_at: str = ""
    status: str = "accepted"
    accessible_by: Dict[str, Any] = field(default_factory=dict)
    item: Dict[str, Any] = field(default_factory=dict)
    acknowledged_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "collaboration"
        self.role = box_enum_value(
            self.role, BoxPermission, BoxPermission.VIEWER)
        self.created_by = box_dict_value(self.created_by)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.expires_at = box_text_value(self.expires_at, 64)
        self.status = box_text_value(self.status, 64) or "accepted"
        self.accessible_by = box_dict_value(self.accessible_by)
        self.item = box_dict_value(self.item)
        self.acknowledged_at = box_text_value(
            self.acknowledged_at, 64)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxComment:
    id: str = ""
    type: str = "comment"
    message: str = ""
    is_reply_comment: bool = False
    created_by: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    modified_at: str = ""
    item: Dict[str, Any] = field(default_factory=dict)
    tagged_message: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "comment"
        self.message = box_text_value(self.message, 100000)
        self.is_reply_comment = box_bool_value(
            self.is_reply_comment)
        self.created_by = box_dict_value(self.created_by)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.item = box_dict_value(self.item)
        self.tagged_message = box_text_value(
            self.tagged_message, 100000)
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxTask:
    id: str = ""
    type: str = "task"
    item: Dict[str, Any] = field(default_factory=dict)
    due_at: str = ""
    action: str = "review"
    message: str = ""
    task_assignment_collection: Dict[str, Any] = field(
        default_factory=dict)
    created_by: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    is_completed: bool = False
    rule: str = "all_assignees"
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "task"
        self.item = box_dict_value(self.item)
        self.due_at = box_text_value(self.due_at, 64)
        self.action = self.action if type(self.action) is str \
            and self.action in ("review", "complete") else "review"
        self.message = box_text_value(self.message, 100000)
        self.task_assignment_collection = box_dict_value(
            self.task_assignment_collection)
        self.created_by = box_dict_value(self.created_by)
        self.created_at = box_text_value(self.created_at, 64)
        self.is_completed = box_bool_value(self.is_completed)
        self.rule = self.rule if type(self.rule) is str \
            and self.rule in ("all_assignees", "any_assignee") \
            else "all_assignees"
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxUser:
    id: str = ""
    type: str = "user"
    name: str = ""
    login: str = ""
    created_at: str = ""
    modified_at: str = ""
    language: str = "en"
    space_amount: int = 0
    space_used: int = 0
    max_upload_size: int = 0
    status: str = "active"
    job_title: str = ""
    phone: str = ""
    address: str = ""
    avatar_url: str = ""
    timezone: str = ""
    role: str = "user"
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "user"
        self.name = box_text_value(self.name)
        self.login = box_text_value(self.login, 320)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        # Language delegates locale_value sole authority
        # (language-check-b 2026-12-28): junk/"null"/fullwidth/
        # underscore spellings presented beside the one tag
        # judgement Dropbox/Zendesk already delegate.
        from src.common.locale_value import language_tag_or_none

        self.language = language_tag_or_none(self.language) or "en"
        self.space_amount = box_count_value(self.space_amount)
        self.space_used = box_count_value(self.space_used)
        self.max_upload_size = box_count_value(self.max_upload_size)
        self.status = box_text_value(self.status, 64) or "active"
        self.job_title = box_text_value(self.job_title)
        self.phone = box_text_value(self.phone, 64)
        self.address = box_text_value(self.address, 1000)
        self.avatar_url = box_url_value(self.avatar_url)
        self.timezone = box_text_value(self.timezone, 64)
        self.role = box_text_value(self.role, 64) or "user"
        self.extra = box_dict_value(self.extra)


@dataclass
class BoxGroup:
    id: str = ""
    type: str = "group"
    name: str = ""
    description: str = ""
    provenance: str = ""
    external_sync_identifier: str = ""
    created_at: str = ""
    modified_at: str = ""
    memberships: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = box_id_value(self.id)
        self.type = "group"
        self.name = box_text_value(self.name)
        self.description = box_text_value(self.description, 100000)
        self.provenance = box_text_value(self.provenance, 255)
        self.external_sync_identifier = box_text_value(
            self.external_sync_identifier, 255)
        self.created_at = box_text_value(self.created_at, 64)
        self.modified_at = box_text_value(self.modified_at, 64)
        self.memberships = box_dict_rows(self.memberships)
        self.extra = box_dict_value(self.extra)


def _upload_name(value: Any, what: str = "name") -> str:
    return box_upload_name_or_raise(value, what)


def _file_bytes(value: Any) -> bytes:
    return box_file_bytes_or_raise(value)


def _page(result: Any) -> Dict[str, int]:
    data = _exact(result)
    return {
        "total_count": box_count_value(data.get("total_count")),
        "limit": box_count_value(data.get("limit")),
        "offset": box_count_value(data.get("offset")),
    }


class BoxAdapter(BaseIntegrationAdapter):
    """Box integration adapter for Jarvis AI OS."""

    _repr_extras = (('user', '_user_name'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        config.base_url = box_api_base_or_raise(config.base_url)
        super().__init__(config)
        self._user_id: Optional[str] = None
        self._user_name: Optional[str] = None
        self._user_login: Optional[str] = None
        self._enterprise_id: Optional[str] = None
        self._cached_files: Dict[str, BoxFile] = BoundedTtlDict()
        self._cached_folders: Dict[str, BoxFolder] = BoundedTtlDict()
        self._upload_url = box_upload_base()

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Box API...")
        try:
            result = self._api_call("users/me")
            data = _exact(result)
            user_id = box_id_value(data.get("id"))
            if not user_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: no user id in response")
            enterprise = data.get("enterprise")
            self._user_id = user_id
            self._user_name = box_text_value(data.get("name"))
            self._user_login = box_text_value(data.get("login"), 320)
            self._enterprise_id = box_id_value(
                enterprise.get("id")) \
                if type(enterprise) is dict else ""
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Box as %s (%s)",
                self._user_name, self._user_login)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Box'
    _disconnect_resets = {"_user_id": None, "_user_name": None, "_user_login": None, "_enterprise_id": None, "_cached_files": BoundedTtlDict, "_cached_folders": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        # 篡改 secret 身份/cache 字符串假计数（box-check-b）
        return self._build_status({
            "user_name": box_text_value(self._user_name) or None,
            "user_id": box_id_value(self._user_id) or None,
            "user_login": box_text_value(
                self._user_login, 320) or None,
            "enterprise_id": box_id_value(
                self._enterprise_id) or None,
            "cached_files": len(self._cached_files) if type(
                self._cached_files) is BoundedTtlDict else 0,
            "cached_folders": len(self._cached_folders) if type(
                self._cached_folders) is BoundedTtlDict else 0,
        })

    def _cache(self, name: str) -> BoundedTtlDict:
        cache = self.__dict__.get(name)
        if type(cache) is not BoundedTtlDict:
            cache = BoundedTtlDict()
            self.__dict__[name] = cache
        return cache

    def _token(self) -> str:
        return box_token_or_raise(
            self.config.access_token, self.config.api_key)

    def _pin_base(self) -> None:
        try:
            self.config.base_url = box_api_base_or_raise(
                self.config.base_url)
        except ValueError:
            raise self._handle_error(
                "invalid box api base") from None

    _probe_args = ('users/me',)
    _probe_key = 'id'

    # -- upload/download ------------------------------------------

    def _upload(self, url: str, fields: list,
                content_md5: str) -> BoxFile:
        self._check_rate_limit()
        self._mark_request()
        body, multipart_content_type = encode_multipart_form(fields)
        headers = {
            "Authorization": f"Bearer {self._token()}",
            "Content-Type": multipart_content_type,
        }
        if content_md5:
            headers["Content-MD5"] = content_md5
        self._log_request("POST", url, headers, "<binary upload>")
        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=body, headers=headers, method="POST")
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as r:
                body = box_bounded_body(r, BOX_MAX_RESPONSE_BYTES)
                self._log_response(
                    "POST", url, r.status,
                    body.decode("utf-8", errors="replace"))
                result = box_response_json(body)
                entries = box_entries(result)
                if entries:
                    box_file = self._parse_file(entries[0])
                    if box_file.id:
                        self._cache("_cached_files")[box_file.id] = box_file
                    return box_file
                raise self._handle_error(
                    "Upload failed: no entries returned")
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Upload error: {e}")

    def upload_file(self, parent_id: str, name: str,
                    file_data: bytes, content_md5: str = "",
                    description: str = "",
                    preflight_check: bool = False) -> BoxFile:
        parent_id = box_id_or_raise(parent_id, "parent_id")
        name = _upload_name(name)
        file_data = _file_bytes(file_data)
        content_md5 = _content_md5_or_raise(content_md5)
        description = box_optional_text(
            description, "description", 100000, multiline=True)
        crm_bool_or_raise(preflight_check, "preflight_check")
        attributes = json.dumps({
            "name": name, "parent": {"id": parent_id},
            "description": description})
        return self._upload(
            f"{box_upload_base()}/files/content",
            [MultipartField("attributes", attributes,
                            content_type="application/json"),
             MultipartField("file", file_data, filename=name,
                            content_type="application/octet-stream")],
            content_md5)

    def upload_new_version(self, file_id: str, file_data: bytes,
                           name: str = "",
                           content_md5: str = "") -> BoxFile:
        file_id = box_id_or_raise(file_id, "file_id")
        file_data = _file_bytes(file_data)
        content_md5 = _content_md5_or_raise(content_md5)
        fields = []
        if name:
            fields.append(MultipartField(
                "attributes",
                json.dumps({"name": _upload_name(name)}),
                content_type="application/json"))
        fields.append(MultipartField(
            "file", file_data, filename="file",
            content_type="application/octet-stream"))
        return self._upload(
            f"{box_upload_base()}/files/{quote_segment(file_id)}/content",
            fields, content_md5)

    def download_file(self, file_id: str,
                      version_id: str = "") -> bytes:
        file_id = box_id_or_raise(file_id, "file_id")
        version_id = box_optional_id(version_id, "version_id")
        self._check_rate_limit()
        self._mark_request()
        self._pin_base()
        url = self._build_url(
            f"files/{quote_segment(file_id)}/content")
        headers = {"Authorization": f"Bearer {self._token()}"}
        if version_id:
            from urllib.parse import urlencode
            url += f"?{urlencode({'version': version_id})}"
        self._log_request("GET", url, headers, "<binary download>")
        try:
            import urllib.request
            req = urllib.request.Request(
                url, headers=headers, method="GET")
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as r:
                data = box_bounded_body(
                    r, BOX_MAX_DOWNLOAD_BYTES)
                self._log_response(
                    "GET", url, r.status,
                    f"<binary {len(data)} bytes>")
                return data
        except Exception as e:
            raise self._handle_error(f"Download error: {e}")

    # -- file metadata --------------------------------------------

    def get_file(self, file_id: str, fields: str = "") -> BoxFile:
        file_id = box_id_or_raise(file_id, "file_id")
        params = {}
        if fields:
            params["fields"] = box_fields_or_raise(fields)
        if file_id in self._cache("_cached_files"):
            return self._cache("_cached_files")[file_id]
        result = self._api_call(
            f"files/{quote_segment(file_id)}", params=params)
        box_file = self._parse_file(result)
        if box_file.id:
            self._cache("_cached_files")[box_file.id] = box_file
        return box_file

    def _parse_file(self, data: Any) -> BoxFile:
        data = _exact(data)
        return BoxFile(
            id=data.get("id", ""), type=data.get("type", "file"),
            name=data.get("name", ""),
            description=data.get("description", ""),
            size=data.get("size", 0), parent_id=_parent_id(data),
            path=_path_rows(data),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            created_by=data.get("created_by", {}),
            modified_by=data.get("modified_by", {}),
            owned_by=data.get("owned_by", {}),
            status=data.get("item_status", "active"),
            sha1=data.get("sha1", ""), etag=data.get("etag", ""),
            version_number=data.get("version_number", ""),
            url=data.get("url", ""),
            content_created_at=data.get("content_created_at", ""),
            content_modified_at=data.get(
                "content_modified_at", ""),
            shared_link=data.get("shared_link"),
            is_externally_owned=data.get(
                "is_externally_owned", False),
            extra=data)

    # -- folders ----------------------------------------------------

    def create_folder(self, name: str,
                      parent_id: str = "0") -> BoxFolder:
        data = {"name": box_text_or_raise(name, "name"),
                "parent": {"id": box_id_or_raise(
                    parent_id, "parent_id")}}
        result = self._api_call("folders", data=data,
                                http_method="POST")
        folder = self._parse_folder(result)
        if folder.id:
            self._cache("_cached_folders")[folder.id] = folder
        return folder

    def get_folder(self, folder_id: str = "0",
                   fields: str = "") -> BoxFolder:
        folder_id = box_id_or_raise(folder_id, "folder_id")
        params = {}
        if fields:
            params["fields"] = box_fields_or_raise(fields)
        if folder_id in self._cache("_cached_folders"):
            return self._cache("_cached_folders")[folder_id]
        result = self._api_call(
            f"folders/{quote_segment(folder_id)}", params=params)
        folder = self._parse_folder(result)
        if folder.id:
            self._cache("_cached_folders")[folder.id] = folder
        return folder

    def update_folder(self, folder_id: str,
                      name: Optional[str] = None,
                      description: Optional[str] = None,
                      **kwargs: Any) -> BoxFolder:
        folder_id = box_id_or_raise(folder_id, "folder_id")
        data: Dict[str, Any] = {}
        if name is not None:
            data["name"] = box_text_or_raise(name, "name")
        if description is not None:
            data["description"] = box_text_or_raise(
                description, "description", 100000, multiline=True)
        data.update(box_kwargs_or_raise(kwargs, {
            "can_non_owners_invite": "bool",
            "can_non_owners_view_collaborators": "bool",
            "sync_state": "text", "folder_upload_email": "json",
            "shared_link": "json", "owned_by": "json",
            "item_status": "text"}))
        if not data:
            raise ValueError("box update_folder needs a field")
        result = self._api_call(
            f"folders/{quote_segment(folder_id)}", data=data,
            http_method="PUT")
        folder = self._parse_folder(result)
        if folder.id:
            self._cache("_cached_folders")[folder.id] = folder
        return folder

    def delete_folder(self, folder_id: str,
                      recursive: bool = False) -> bool:
        folder_id = box_id_or_raise(folder_id, "folder_id")
        crm_bool_or_raise(recursive, "recursive")
        params = {"recursive": str(recursive).lower()}
        self._api_call(
            f"folders/{quote_segment(folder_id)}", params=params,
            http_method="DELETE")
        if folder_id in self._cache("_cached_folders"):
            del self._cache("_cached_folders")[folder_id]
        return True

    def list_folder_items(self, folder_id: str = "0",
                          limit: int = 100, offset: int = 0,
                          fields: str = "",
                          **kwargs: Any) -> Dict[str, Any]:
        folder_id = box_id_or_raise(folder_id, "folder_id")
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000),
            "offset": crm_offset_or_raise(offset)}
        if fields:
            params["fields"] = box_fields_or_raise(fields)
        params.update(box_kwargs_or_raise(kwargs, {
            "sort": "text", "direction": "text",
            "usemarker": "bool", "marker": "text"}))
        result = self._api_call(
            f"folders/{quote_segment(folder_id)}/items",
            params=params)
        items = []
        for entry in box_entries(result):
            entry_type = entry.get("type")
            if entry_type == "folder":
                items.append(self._parse_folder(entry))
            elif entry_type == "file":
                items.append(self._parse_file(entry))
        return {"items": items, **_page(result)}

    def _parse_folder(self, data: Any) -> BoxFolder:
        data = _exact(data)
        return BoxFolder(
            id=data.get("id", ""), type=data.get("type", "folder"),
            name=data.get("name", ""),
            description=data.get("description", ""),
            size=data.get("size", 0), parent_id=_parent_id(data),
            path=_path_rows(data),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            created_by=data.get("created_by", {}),
            modified_by=data.get("modified_by", {}),
            owned_by=data.get("owned_by", {}),
            status=data.get("item_status", "active"),
            etag=data.get("etag", ""),
            item_status=data.get("item_status", "active"),
            item_collection=data.get("item_collection", {}),
            shared_link=data.get("shared_link"),
            has_collaborations=data.get("has_collaborations", False),
            is_externally_owned=data.get(
                "is_externally_owned", False),
            extra=data)

    # -- versions ---------------------------------------------------

    def _parse_version(self, data: Any) -> BoxFileVersion:
        data = _exact(data)
        return BoxFileVersion(
            id=data.get("id", ""), name=data.get("name", ""),
            size=data.get("size", 0),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            modified_by=data.get("modified_by", {}),
            version_number=data.get("version_number", ""),
            sha1=data.get("sha1", ""),
            trashed_at=data.get("trashed_at", ""),
            purged_at=data.get("purged_at", ""), extra=data)

    def list_file_versions(self, file_id: str, limit: int = 100,
                           offset: int = 0) -> Dict[str, Any]:
        file_id = box_id_or_raise(file_id, "file_id")
        params = {"limit": crm_limit_or_raise(limit, 1000),
                  "offset": crm_offset_or_raise(offset)}
        result = self._api_call(
            f"files/{quote_segment(file_id)}/versions",
            params=params)
        return {"versions": [self._parse_version(v)
                             for v in box_entries(result)],
                **_page(result)}

    def get_file_version(self, file_id: str,
                         version_id: str) -> BoxFileVersion:
        result = self._api_call(
            f"files/{quote_segment(box_id_or_raise(file_id, 'file_id'))}"
            f"/versions/{quote_segment(box_id_or_raise(version_id, 'version_id'))}")
        return self._parse_version(result)

    def promote_version(self, file_id: str,
                        version_id: str) -> BoxFile:
        data = {"type": "file_version",
                "id": box_id_or_raise(version_id, "version_id")}
        result = self._api_call(
            f"files/{quote_segment(box_id_or_raise(file_id, 'file_id'))}/versions/current",
            data=data, http_method="POST")
        box_file = self._parse_file(result)
        if box_file.id:
            self._cache("_cached_files")[box_file.id] = box_file
        return box_file

    # -- sharing / collaboration ------------------------------------

    def create_shared_link(
            self, item_type: str, item_id: str,
            access: BoxAccessLevel = BoxAccessLevel.OPEN,
            password: str = "", unshared_at: str = "",
            **kwargs: Any) -> BoxSharedLink:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        access = box_enum_or_raise(access, BoxAccessLevel, "access")
        data: Dict[str, Any] = {"access": access.value}
        if password:
            data["password"] = box_text_or_raise(
                password, "password", 255, allow_secret=True)
        if unshared_at:
            data["unshared_at"] = box_datetime_or_raise(
                unshared_at, "unshared_at")
        data.update(box_kwargs_or_raise(kwargs, {
            "vanity_name": "text", "permissions": "json"}))
        result = self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/add_shared_link",
            data=data, http_method="PUT")
        link_data = _exact(result).get("shared_link")
        link_data = link_data if type(link_data) is dict else {}
        return BoxSharedLink(
            url=link_data.get("url", ""),
            download_url=link_data.get("download_url", ""),
            vanity_url=link_data.get("vanity_url", ""),
            access=link_data.get("access", "open"),
            effective_access=link_data.get("effective_access", ""),
            is_password_enabled=link_data.get(
                "is_password_enabled", False),
            is_download_preview_allowed=link_data.get(
                "is_download_preview_allowed", True),
            unshared_at=link_data.get("unshared_at", ""),
            download_count=link_data.get("download_count", 0),
            preview_count=link_data.get("preview_count", 0),
            permissions=link_data.get("permissions", {}),
            extra=link_data)

    def delete_shared_link(self, item_type: str,
                           item_id: str) -> bool:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/remove_shared_link",
            http_method="PUT")
        return True

    def _parse_collaboration(self, data: Any) -> BoxCollaboration:
        data = _exact(data)
        return BoxCollaboration(
            id=data.get("id", ""), role=data.get("role", "viewer"),
            created_by=data.get("created_by", {}),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            expires_at=data.get("expires_at", ""),
            status=data.get("status", "accepted"),
            accessible_by=data.get("accessible_by", {}),
            item=data.get("item", {}),
            acknowledged_at=data.get("acknowledged_at", ""),
            extra=data)

    def create_collaboration(
            self, item_type: str, item_id: str,
            accessible_by_id: str, accessible_by_type: str = "user",
            role: BoxPermission = BoxPermission.VIEWER,
            can_view_path: bool = False,
            **kwargs: Any) -> BoxCollaboration:
        item_type = box_item_type_or_raise(item_type)
        if type(accessible_by_type) is not str \
                or accessible_by_type not in ("user", "group"):
            raise ValueError("invalid box accessible_by_type")
        role = box_enum_or_raise(role, BoxPermission, "role")
        crm_bool_or_raise(can_view_path, "can_view_path")
        data: Dict[str, Any] = {
            "item": {"type": item_type,
                     "id": box_id_or_raise(item_id, "item_id")},
            "accessible_by": {
                "type": accessible_by_type,
                "id": box_id_or_raise(
                    accessible_by_id, "accessible_by_id")},
            "role": role.value, "can_view_path": can_view_path}
        data.update(box_kwargs_or_raise(kwargs, {
            "expires_at": "datetime", "is_access_only": "bool"}))
        result = self._api_call("collaborations", data=data,
                                http_method="POST")
        return self._parse_collaboration(result)

    def list_collaborations(self, item_type: str, item_id: str,
                            limit: int = 100,
                            offset: int = 0) -> Dict[str, Any]:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        params = {"limit": crm_limit_or_raise(limit, 1000),
                  "offset": crm_offset_or_raise(offset)}
        result = self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/collaborations", params=params
        )
        return {
            "collaborations": [self._parse_collaboration(c) for c in box_entries(result)],
            **_page(result),
        }

    def delete_collaboration(self, collaboration_id: str) -> bool:
        collaboration_id = box_id_or_raise(
            collaboration_id, "collaboration_id")
        self._api_call(
            f"collaborations/{quote_segment(collaboration_id)}",
            http_method="DELETE")
        return True

    # Comments
    # ---------------------------------------------------------------

    def _parse_comment(self, data: Any) -> BoxComment:
        data = _exact(data)
        return BoxComment(
            id=data.get("id", ""), message=data.get("message", ""),
            is_reply_comment=data.get("is_reply_comment", False),
            created_by=data.get("created_by", {}),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            item=data.get("item", {}),
            tagged_message=data.get("tagged_message", ""),
            extra=data)

    def create_comment(self, item_type: str, item_id: str,
                       message: str,
                       tagged_message: str = "") -> BoxComment:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        data: Dict[str, Any] = {"message": box_text_or_raise(
            message, "message", 100000, multiline=True)}
        if tagged_message:
            data["tagged_message"] = box_text_or_raise(
                tagged_message, "tagged_message", 100000,
                multiline=True)
        result = self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/comments",
            data=data, http_method="POST")
        return self._parse_comment(result)

    def list_comments(self, item_type: str, item_id: str,
                      limit: int = 100,
                      offset: int = 0) -> Dict[str, Any]:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        params = {"limit": crm_limit_or_raise(limit, 1000),
                  "offset": crm_offset_or_raise(offset)}
        result = self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/comments",
            params=params)
        page = _page(result)
        return {"comments": [self._parse_comment(c)
                             for c in box_entries(result)],
                "total_count": page["total_count"]}

    def delete_comment(self, comment_id: str) -> bool:
        comment_id = box_id_or_raise(comment_id, "comment_id")
        self._api_call(
            f"comments/{quote_segment(comment_id)}",
            http_method="DELETE")
        return True

    # -- tasks --------------------------------------------------------

    def _parse_task(self, data: Any) -> BoxTask:
        data = _exact(data)
        return BoxTask(
            id=data.get("id", ""), item=data.get("item", {}),
            due_at=data.get("due_at", ""),
            action=data.get("action", "review"),
            message=data.get("message", ""),
            task_assignment_collection=data.get(
                "task_assignment_collection", {}),
            created_by=data.get("created_by", {}),
            created_at=data.get("created_at", ""),
            is_completed=data.get("is_completed", False),
            rule=data.get("rule", "all_assignees"), extra=data)

    def create_task(self, file_id: str, action: str = "review",
                    message: str = "", due_at: str = "",
                    rule: str = "all_assignees",
                    **kwargs: Any) -> BoxTask:
        if type(action) is not str \
                or action not in ("review", "complete"):
            raise ValueError("invalid box action")
        if type(rule) is not str \
                or rule not in ("all_assignees", "any_assignee"):
            raise ValueError("invalid box rule")
        data: Dict[str, Any] = {
            "item": {"type": "file",
                     "id": box_id_or_raise(file_id, "file_id")},
            "action": action,
            "message": box_optional_text(
                message, "message", 100000, multiline=True),
            "rule": rule}
        if due_at:
            data["due_at"] = box_datetime_or_raise(
                due_at, "due_at", future=False)
        data.update(box_kwargs_or_raise(kwargs, {}))
        result = self._api_call("tasks", data=data,
                                http_method="POST")
        return self._parse_task(result)

    def get_task(self, task_id: str) -> BoxTask:
        task_id = box_id_or_raise(task_id, "task_id")
        result = self._api_call(f"tasks/{quote_segment(task_id)}")
        return self._parse_task(result)

    def list_tasks(self, item_type: str, item_id: str,
                   limit: int = 100,
                   offset: int = 0) -> Dict[str, Any]:
        item_type = box_item_type_or_raise(item_type)
        item_id = box_id_or_raise(item_id, "item_id")
        params = {"limit": crm_limit_or_raise(limit, 1000),
                  "offset": crm_offset_or_raise(offset)}
        result = self._api_call(
            f"{quote_segment(item_type)}s/{quote_segment(item_id)}/tasks",
            params=params)
        page = _page(result)
        return {"tasks": [self._parse_task(t)
                          for t in box_entries(result)],
                "total_count": page["total_count"]}

    def delete_task(self, task_id: str) -> bool:
        task_id = box_id_or_raise(task_id, "task_id")
        self._api_call(f"tasks/{quote_segment(task_id)}",
                       http_method="DELETE")
        return True

    # Search
    # ---------------------------------------------------------------

    def search(self, query: str, limit: int = 30, offset: int = 0,
               type: str = "",
               content_types: Optional[List[str]] = None,
               ancestor_folder_ids: Optional[List[str]] = None,
               file_extensions: Optional[List[str]] = None,
               **kwargs: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "query": box_text_or_raise(query, "query", 1000),
            "limit": crm_limit_or_raise(limit, 200),
            "offset": crm_offset_or_raise(offset)}
        if type:
            if type(type) is not str or type not in (
                    "file", "folder", "web_link"):
                raise ValueError("invalid box type")
            data["type"] = type
        for key, value, id_items in (
                ("content_types", content_types, False),
                ("ancestor_folder_ids", ancestor_folder_ids, True),
                ("file_extensions", file_extensions, False)):
            cleaned = box_string_list_or_raise(
                value, key, id_items=id_items)
            if cleaned:
                data[key] = cleaned
        data.update(box_kwargs_or_raise(kwargs, {
            "fields": "string_list", "sort": "text",
            "direction": "text", "trash_content": "text",
            "owner_user_ids": "string_list",
            "created_at_range": "text",
            "updated_at_range": "text", "size_range": "text",
            "mdfilters": "json"}))
        result = self._api_call("search", data=data,
                                http_method="POST")
        items = []
        for entry in box_entries(result):
            if entry.get("type") == "file":
                items.append(self._parse_file(entry))
            elif entry.get("type") == "folder":
                items.append(self._parse_folder(entry))
        return {"entries": items, **_page(result)}

    # -- users / groups -----------------------------------------------

    def _parse_user(self, data: Any) -> BoxUser:
        data = _exact(data)
        return BoxUser(
            id=data.get("id", ""), name=data.get("name", ""),
            login=data.get("login", ""),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            language=data.get("language", "en"),
            space_amount=data.get("space_amount", 0),
            space_used=data.get("space_used", 0),
            max_upload_size=data.get("max_upload_size", 0),
            status=data.get("status", "active"),
            job_title=data.get("job_title", ""),
            phone=data.get("phone", ""),
            address=data.get("address", ""),
            avatar_url=data.get("avatar_url", ""),
            timezone=data.get("timezone", ""),
            role=data.get("role", "user"), extra=data)

    def get_current_user(self) -> BoxUser:
        return self._parse_user(self._api_call("users/me"))

    def get_user(self, user_id: str) -> BoxUser:
        user_id = box_id_or_raise(user_id, "user_id")
        return self._parse_user(
            self._api_call(f"users/{quote_segment(user_id)}"))

    def list_users(self, filter_term: str = "", limit: int = 100,
                   offset: int = 0,
                   **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000),
            "offset": crm_offset_or_raise(offset)}
        if filter_term:
            params["filter_term"] = box_text_or_raise(
                filter_term, "filter_term", 255)
        params.update(box_kwargs_or_raise(kwargs, {
            "fields": "text", "usemarker": "bool",
            "marker": "text"}))
        result = self._api_call("users", params=params)
        return {"users": [self._parse_user(u)
                          for u in box_entries(result)],
                **_page(result)}

    def _parse_group(self, data: Any) -> BoxGroup:
        data = _exact(data)
        return BoxGroup(
            id=data.get("id", ""), name=data.get("name", ""),
            description=data.get("description", ""),
            provenance=data.get("provenance", ""),
            external_sync_identifier=data.get(
                "external_sync_identifier", ""),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            memberships=data.get("memberships", []), extra=data)

    def list_groups(self, limit: int = 100, offset: int = 0,
                    filter_term: str = "",
                    **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000),
            "offset": crm_offset_or_raise(offset)}
        if filter_term:
            params["filter_term"] = box_text_or_raise(
                filter_term, "filter_term", 255)
        params.update(box_kwargs_or_raise(kwargs, {
            "fields": "text"}))
        result = self._api_call("groups", params=params)
        return {"groups": [self._parse_group(g)
                           for g in box_entries(result)],
                **_page(result)}

    def create_group(self, name: str, description: str = "",
                     provenance: str = "",
                     **kwargs: Any) -> BoxGroup:
        data: Dict[str, Any] = {
            "name": box_text_or_raise(name, "name")}
        if description:
            data["description"] = box_text_or_raise(
                description, "description", 100000, multiline=True)
        if provenance:
            data["provenance"] = box_text_or_raise(
                provenance, "provenance", 255)
        data.update(box_kwargs_or_raise(kwargs, {
            "external_sync_identifier": "text",
            "invitability_level": "text",
            "member_viewability_level": "text"}))
        result = self._api_call("groups", data=data,
                                http_method="POST")
        return self._parse_group(result)

    def delete_group(self, group_id: str) -> bool:
        group_id = box_id_or_raise(group_id, "group_id")
        self._api_call(f"groups/{quote_segment(group_id)}",
                       http_method="DELETE")
        return True

    # -- internal API call --------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        self._check_rate_limit()
        self._mark_request()
        self._pin_base()
        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"
        headers = {
            "Authorization": f"Bearer {self._token()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "BoxApi": "",
        }
        body = json.dumps(data) if data else None
        self._log_request(http_method, url, headers, body)
        try:
            import urllib.request
            import urllib.error
            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body else None,
                headers=headers, method=http_method)
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as response:
                body = box_bounded_body(
                    response, BOX_MAX_RESPONSE_BYTES)
                self._log_response(
                    http_method, url, response.status,
                    body.decode("utf-8", errors="replace"))
                parsed = box_response_json(body)
                return parsed if type(parsed) is dict else {}
        except urllib.error.HTTPError as e:
            response_body = e.read(65536).decode(
                "utf-8", errors="replace")
            self._log_response(http_method, url, e.code,
                               response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Box", retry_after=60,
                    adapter_name=self.config.name)
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid Box token",
                    status_code=e.code, response_body=response_body)
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code, response_body=response_body)
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request error: {e}")
