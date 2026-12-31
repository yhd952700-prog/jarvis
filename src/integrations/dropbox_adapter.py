"""
Dropbox Integration Adapter for Jarvis AI OS.

Provides integration with Dropbox API for file upload/download, file/folder
listing, file metadata, sharing, search, revisions, users and teams,
and Paper docs.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.locale_value import (
    country_code_or_none, language_tag_or_none)
from src.common.dropbox_value import (
    DBX_MAX_DOWNLOAD_BYTES, DBX_MAX_PAPER_BYTES,
    DBX_MAX_RESPONSE_BYTES, DBX_MAX_UPLOAD_BYTES,
    crm_bool_or_raise, crm_limit_or_raise,
    dbx_api_base_or_raise, dbx_bool_value, dbx_bounded_body,
    dbx_content_base, dbx_count_value, dbx_cursor_or_raise,
    dbx_cursor_value,
    dbx_dict_value, dbx_doc_ids_value, dbx_entries,
    dbx_enum_or_raise, dbx_highlights_value,
    dbx_id_list_or_raise, dbx_id_or_raise,
    dbx_id_value, dbx_kwargs_or_raise, dbx_local_path_or_raise,
    dbx_optional_path, dbx_optional_text, dbx_path_or_raise,
    dbx_path_value, dbx_response_json, dbx_settings_or_raise,
    dbx_text_or_raise, dbx_text_value, dbx_token_or_raise,
    dbx_url_or_raise, dbx_url_value, dbx_write_mode_value,
)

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
    HmacHexWebhookMixin,
)


class DropboxWriteMode(str, Enum):
    """File write modes."""
    ADD = "add"
    OVERWRITE = "overwrite"
    UPDATE = "update"


class DropboxFileStatus(str, Enum):
    """File status values."""
    ACTIVE = "active"
    DELETED = "deleted"


class DropboxAccessLevel(str, Enum):
    """Shared link access levels."""
    VIEWER = "viewer"
    EDITOR = "editor"
    OWNER = "owner"
    VIEWER_NO_COMMENT = "viewer_no_comment"


class DropboxRequestedVisibility(str, Enum):
    """Shared link visibility types."""
    PUBLIC = "public"
    TEAM_ONLY = "team_only"
    PASSWORD = "password"
    TEAM_AND_PASSWORD = "team_and_password"
    SHARED_FOLDER_ONLY = "shared_folder_only"


@dataclass
class DropboxFileMetadata:
    """Represents a Dropbox file or folder metadata."""
    id: str = ""
    name: str = ""
    path_lower: str = ""
    path_display: str = ""
    size: int = 0
    server_modified: str = ""
    client_modified: str = ""
    rev: str = ""
    content_hash: str = ""
    is_downloadable: bool = True
    has_explicit_shared_members: bool = False
    media_info: Optional[Dict[str, Any]] = None
    sharing_info: Optional[Dict[str, Any]] = None
    is_deleted: bool = False
    is_folder: bool = False
    is_file: bool = True
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = dbx_id_value(self.id)
        self.name = dbx_text_value(self.name)
        self.path_lower = dbx_path_value(self.path_lower)
        self.path_display = dbx_path_value(self.path_display)
        self.size = dbx_count_value(self.size)
        self.server_modified = dbx_text_value(
            self.server_modified, 64)
        self.client_modified = dbx_text_value(
            self.client_modified, 64)
        self.rev = dbx_id_value(self.rev)
        self.content_hash = dbx_id_value(self.content_hash)
        self.is_downloadable = dbx_bool_value(
            self.is_downloadable, True)
        self.has_explicit_shared_members = dbx_bool_value(
            self.has_explicit_shared_members)
        self.media_info = dbx_dict_value(
            self.media_info) or None
        self.sharing_info = dbx_dict_value(
            self.sharing_info) or None
        self.is_deleted = dbx_bool_value(self.is_deleted)
        self.is_folder = dbx_bool_value(self.is_folder)
        self.is_file = dbx_bool_value(self.is_file, True)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxSharedLink:
    """Represents a Dropbox shared link."""
    url: str = ""
    name: str = ""
    path_lower: str = ""
    link_permissions: Dict[str, Any] = field(default_factory=dict)
    client_modified: str = ""
    server_modified: str = ""
    size: int = 0
    expires: str = ""
    id: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.url = dbx_url_value(self.url)
        self.name = dbx_text_value(self.name)
        self.path_lower = dbx_path_value(self.path_lower)
        self.link_permissions = dbx_dict_value(
            self.link_permissions)
        self.client_modified = dbx_text_value(
            self.client_modified, 64)
        self.server_modified = dbx_text_value(
            self.server_modified, 64)
        self.size = dbx_count_value(self.size)
        self.expires = dbx_text_value(self.expires, 64)
        self.id = dbx_id_value(self.id)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxFileRevision:
    """Represents a Dropbox file revision."""
    id: str = ""
    name: str = ""
    size: int = 0
    server_modified: str = ""
    client_modified: str = ""
    rev: str = ""
    is_downloadable: bool = True
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = dbx_id_value(self.id)
        self.name = dbx_text_value(self.name)
        self.size = dbx_count_value(self.size)
        self.server_modified = dbx_text_value(
            self.server_modified, 64)
        self.client_modified = dbx_text_value(
            self.client_modified, 64)
        self.rev = dbx_id_value(self.rev)
        self.is_downloadable = dbx_bool_value(
            self.is_downloadable, True)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxUser:
    """Represents a Dropbox user."""
    account_id: str = ""
    name: Dict[str, Any] = field(default_factory=dict)
    email: str = ""
    email_verified: bool = False
    profile_photo_url: str = ""
    country: str = ""
    locale: str = ""
    team_member_id: str = ""
    is_paired: bool = False
    account_type: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.account_id = dbx_id_value(self.account_id)
        self.name = dbx_dict_value(self.name)
        self.email = dbx_text_value(self.email)
        self.email_verified = dbx_bool_value(
            self.email_verified)
        self.profile_photo_url = dbx_url_value(
            self.profile_photo_url)
        # Locale/country delegate locale_value sole authority
        # (locale-check-b): junk/fullwidth second identity
        # rode raw text beside the judged code.
        self.country = country_code_or_none(self.country) or ""
        self.locale = language_tag_or_none(self.locale) or ""
        self.team_member_id = dbx_id_value(
            self.team_member_id)
        self.is_paired = dbx_bool_value(self.is_paired)
        self.account_type = dbx_dict_value(self.account_type)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxTeam:
    """Represents a Dropbox team."""
    id: str = ""
    name: str = ""
    num_teams: int = 0
    num_users: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = dbx_id_value(self.id)
        self.name = dbx_text_value(self.name)
        self.num_teams = dbx_count_value(self.num_teams)
        self.num_users = dbx_count_value(self.num_users)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxPaperDoc:
    """Represents a Dropbox Paper doc."""
    doc_id: str = ""
    owner: str = ""
    title: str = ""
    created_date: str = ""
    status: str = ""
    folder_id: str = ""
    revision: int = 0
    last_editor: str = ""
    last_modified_date: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.doc_id = dbx_id_value(self.doc_id)
        self.owner = dbx_text_value(self.owner)
        self.title = dbx_text_value(self.title)
        self.created_date = dbx_text_value(
            self.created_date, 64)
        self.status = dbx_text_value(self.status, 64)
        self.folder_id = dbx_id_value(self.folder_id)
        self.revision = dbx_count_value(self.revision)
        self.last_editor = dbx_text_value(self.last_editor)
        self.last_modified_date = dbx_text_value(
            self.last_modified_date, 64)
        self.extra = dbx_dict_value(self.extra)


@dataclass
class DropboxSearchResult:
    """Represents a Dropbox search result entry."""
    metadata: DropboxFileMetadata
    match_type: str = ""
    highlights: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        if type(self.metadata) is not DropboxFileMetadata:
            self.metadata = DropboxFileMetadata()
        self.match_type = dbx_text_value(self.match_type, 64)
        self.highlights = dbx_highlights_value(self.highlights)


class DropboxAdapter(HmacHexWebhookMixin, BaseIntegrationAdapter):
    """
    Dropbox integration adapter for Jarvis AI OS.

    Supports:
    - File upload and download
    - File/folder listing
    - File metadata
    - Sharing (shared links, shared folders)
    - Search
    - Revisions
    - Users and teams
    - Paper docs
    """

    _repr_extras = (('user', '_user_name'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        # base 钉死官方主机（dropbox-check-b）：evil base
        # 此前照收、令牌外发任意主机。
        config.base_url = dbx_api_base_or_raise(
            config.base_url or "https://api.dropboxapi.com/2")
        super().__init__(config)
        self._user_account_id: Optional[str] = None
        self._user_email: Optional[str] = None
        self._user_name: Optional[str] = None
        self._team_id: Optional[str] = None
        self._team_name: Optional[str] = None
        self._content_url = dbx_content_base()
        self._cached_metadata: Dict[str, DropboxFileMetadata] = BoundedTtlDict()

    def _token(self) -> str:
        return dbx_token_or_raise(
            self.config.access_token, self.config.api_key)

    def _auth_headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._token()}"}

    def _cache_put(self, key: str, meta: Any) -> None:
        if type(self._cached_metadata) in (dict, BoundedTtlDict):
            self._cached_metadata[key] = meta

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Dropbox API...")

        try:
            result = self._api_call("users/get_current_account")
            if type(result) is not dict:
                result = {}
            account_id = dbx_id_value(result.get("account_id"))
            if not account_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: no account identity")
            self._user_account_id = account_id
            self._user_email = dbx_text_value(
                result.get("email"))
            name = result.get("name")
            self._user_name = dbx_text_value(
                name.get("display_name")
                if type(name) is dict else None)
            team = result.get("team")
            if type(team) is dict:
                self._team_id = dbx_id_value(
                    team.get("id")) or None
                self._team_name = dbx_text_value(
                    team.get("name")) or None

            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Dropbox as %s (%s)",
                self._user_name, self._user_email,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Dropbox'
    _disconnect_resets = {"_user_account_id": None, "_user_email": None, "_user_name": None, "_team_id": None, "_team_name": None, "_cached_metadata": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        cache = self._cached_metadata
        return self._build_status({
            "user_name": dbx_text_value(self._user_name) or None,
            "user_email": dbx_text_value(self._user_email) or None,
            "user_account_id": dbx_id_value(
                self._user_account_id) or None,
            "team_id": dbx_id_value(self._team_id) or None,
            "team_name": dbx_text_value(self._team_name) or None,
            "cached_metadata": len(cache) if type(cache) in (
                dict, BoundedTtlDict) else 0,
        })

    _probe_args = ('users/get_current_account',)
    _probe_key = 'account_id'

    # ------------------------------------------------------------------
    # File metadata
    # ------------------------------------------------------------------

    def get_metadata(self, path: str,
                     include_media_info: bool = False,
                     include_deleted: bool = False,
                     include_has_explicit_shared_members: bool = False
                     ) -> DropboxFileMetadata:
        path = dbx_path_or_raise(path, allow_root=True)
        data: Dict[str, Any] = {
            "path": path,
            "include_media_info": crm_bool_or_raise(
                include_media_info, "include_media_info"),
            "include_deleted": crm_bool_or_raise(
                include_deleted, "include_deleted"),
            "include_has_explicit_shared_members":
                crm_bool_or_raise(
                    include_has_explicit_shared_members,
                    "include_has_explicit_shared_members"),
        }
        result = self._api_call(
            "files/get_metadata", data=data, http_method="POST"
        )
        metadata = self._parse_metadata(result)
        if metadata.id:
            self._cache_put(path, metadata)
        return metadata

    def _parse_metadata(self, data: Any) -> DropboxFileMetadata:
        if type(data) is not dict:
            data = {}
        is_folder = data.get(".tag", "") == "folder"
        is_file = data.get(".tag", "") == "file"
        return DropboxFileMetadata(
            id=data.get("id", ""),
            name=data.get("name", ""),
            path_lower=data.get("path_lower", ""),
            path_display=data.get("path_display", ""),
            size=data.get("size", 0),
            server_modified=data.get("server_modified", ""),
            client_modified=data.get("client_modified", ""),
            rev=data.get("rev", ""),
            content_hash=data.get("content_hash", ""),
            is_downloadable=data.get("is_downloadable", True),
            has_explicit_shared_members=data.get(
                "has_explicit_shared_members", False
            ),
            media_info=data.get("media_info"),
            sharing_info=data.get("sharing_info"),
            is_deleted=data.get(".tag", "") == "deleted",
            is_folder=is_folder,
            is_file=is_file,
            extra=data,
        )

    # ------------------------------------------------------------------
    # File upload/download
    # ------------------------------------------------------------------

    def upload_file(self, path: str,
                    file_data: bytes,
                    mode: DropboxWriteMode = DropboxWriteMode.ADD,
                    autorename: bool = True,
                    mute: bool = False,
                    strict_conflict: bool = False,
                    rev: str = "") -> DropboxFileMetadata:
        path = dbx_path_or_raise(path)
        if type(file_data) in (bytearray, memoryview):
            file_data = bytes(file_data)
        if type(file_data) is not bytes \
                or len(file_data) > DBX_MAX_UPLOAD_BYTES:
            raise ValueError("invalid dropbox file_data")
        mode = dbx_enum_or_raise(mode, DropboxWriteMode, "mode")
        mode_value = dbx_write_mode_value(mode.value, rev)
        autorename = crm_bool_or_raise(autorename, "autorename")
        mute = crm_bool_or_raise(mute, "mute")
        strict_conflict = crm_bool_or_raise(
            strict_conflict, "strict_conflict")
        self._check_rate_limit()
        self._mark_request()

        url = f"{dbx_content_base()}/files/upload"
        api_args = {
            "path": path,
            "mode": mode_value,
            "autorename": autorename,
            "mute": mute,
            "strict_conflict": strict_conflict,
        }
        headers = {
            **self._auth_headers(),
            "Content-Type": "application/octet-stream",
            "Dropbox-API-Arg": json.dumps(api_args),
        }

        self._log_request(
            "POST", url, headers,
            f"<binary {len(file_data)} bytes>",
        )

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url, data=file_data, headers=headers, method="POST"
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as r:
                body = dbx_bounded_body(r, DBX_MAX_RESPONSE_BYTES)
                self._log_response(
                    "POST", url, r.status,
                    body.decode("utf-8", errors="replace"))
                result = dbx_response_json(body)
                metadata = self._parse_metadata(result)
                if metadata.id:
                    self._cache_put(path, metadata)
                return metadata

        except urllib.error.HTTPError as e:
            response_body = e.read(65536).decode(
                "utf-8", errors="replace")
            self._log_response("POST", url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Dropbox",
                    retry_after=60,
                    adapter_name=self.config.name,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except Exception as e:
            raise self._handle_error(f"Upload error: {e}")

    def upload_file_from_path(self, local_path: str,
                              dropbox_path: str,
                              **kwargs: Any) -> DropboxFileMetadata:
        local_path = dbx_local_path_or_raise(local_path)
        kwargs.pop("approval_id", None)
        if set(kwargs) - {"mode", "autorename", "mute",
                          "strict_conflict", "rev"}:
            raise ValueError("unknown dropbox upload option")
        fd = os.open(local_path, os.O_RDONLY
                     | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            file_data = f.read(DBX_MAX_UPLOAD_BYTES + 1)
        if len(file_data) > DBX_MAX_UPLOAD_BYTES:
            raise ValueError("invalid dropbox file_data")
        return self.upload_file(dropbox_path, file_data, **kwargs)

    def download_file(self, path: str,
                      rev: str = "") -> bytes:
        path = dbx_path_or_raise(path)
        rev = dbx_optional_text(rev, "rev", 255)
        if rev and any(ch.isspace() for ch in rev):
            raise ValueError("invalid dropbox rev")
        self._check_rate_limit()
        self._mark_request()

        url = f"{dbx_content_base()}/files/download"
        api_args: Dict[str, Any] = {"path": path}
        if rev:
            api_args["rev"] = rev

        headers = {
            **self._auth_headers(),
            "Dropbox-API-Arg": json.dumps(api_args),
        }

        self._log_request("POST", url, headers, "<binary download>")

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url, data=b"", headers=headers, method="POST"
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as r:
                data = dbx_bounded_body(
                    r, DBX_MAX_DOWNLOAD_BYTES)
                # Metadata is in the response header; strict
                # JSON: duplicate keys never swap identity.
                meta_header = r.headers.get("Dropbox-API-Result", "{}")
                try:
                    metadata = dbx_response_json(
                        meta_header, 65536)
                except ValueError:
                    metadata = {}
                if type(metadata) is not dict:
                    metadata = {}
                self._log_response(
                    "POST", url, r.status,
                    f"<binary {len(data)} bytes>"
                )
                if metadata.get("name"):
                    meta = self._parse_metadata(metadata)
                    if meta.id:
                        self._cache_put(path, meta)
                return data

        except urllib.error.HTTPError as e:
            response_body = e.read(65536).decode(
                "utf-8", errors="replace")
            self._log_response("POST", url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Dropbox",
                    retry_after=60,
                    adapter_name=self.config.name,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except Exception as e:
            raise self._handle_error(f"Download error: {e}")

    def download_file_to_path(self, dropbox_path: str,
                              local_path: str,
                              **kwargs: Any) -> DropboxFileMetadata:
        local_path = dbx_local_path_or_raise(
            local_path, write=True)
        kwargs.pop("approval_id", None)
        if set(kwargs) - {"rev"}:
            raise ValueError("unknown dropbox download option")
        data = self.download_file(dropbox_path, **kwargs)
        if type(data) is not bytes \
                or len(data) > DBX_MAX_DOWNLOAD_BYTES:
            raise ValueError("invalid dropbox download")
        fd = os.open(local_path, os.O_WRONLY | os.O_CREAT
                     | os.O_TRUNC
                     | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return self.get_metadata(dropbox_path)

    # ------------------------------------------------------------------
    # File/folder listing
    # ------------------------------------------------------------------

    def list_folder(self, path: str = "",
                    recursive: bool = False,
                    include_media_info: bool = False,
                    include_deleted: bool = False,
                    include_has_explicit_shared_members: bool = False,
                    include_mounted_folders: bool = True,
                    limit: int = 2000,
                    **kwargs: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "path": dbx_path_or_raise(path, allow_root=True),
            "recursive": crm_bool_or_raise(
                recursive, "recursive"),
            "include_media_info": crm_bool_or_raise(
                include_media_info, "include_media_info"),
            "include_deleted": crm_bool_or_raise(
                include_deleted, "include_deleted"),
            "include_has_explicit_shared_members":
                crm_bool_or_raise(
                    include_has_explicit_shared_members,
                    "include_has_explicit_shared_members"),
            "include_mounted_folders": crm_bool_or_raise(
                include_mounted_folders,
                "include_mounted_folders"),
            "limit": crm_limit_or_raise(limit, 2000),
        }
        data.update(dbx_kwargs_or_raise(kwargs, {
            "include_non_downloadable_files": "bool"}))

        result = self._api_call(
            "files/list_folder", data=data, http_method="POST"
        )
        entries = [self._parse_metadata(e)
                   for e in dbx_entries(result)]
        for entry in entries:
            if entry.path_lower:
                self._cache_put(entry.path_lower, entry)
        if type(result) is not dict:
            result = {}
        return {
            "entries": entries,
            "cursor": dbx_cursor_value(result.get("cursor")) or "",
            "has_more": dbx_bool_value(result.get("has_more")),
        }

    def list_folder_continue(self, cursor: str) -> Dict[str, Any]:
        cursor = dbx_cursor_or_raise(cursor)
        result = self._api_call(
            "files/list_folder/continue",
            data={"cursor": cursor},
            http_method="POST",
        )
        entries = [self._parse_metadata(e)
                   for e in dbx_entries(result)]
        if type(result) is not dict:
            result = {}
        return {
            "entries": entries,
            "cursor": dbx_cursor_value(result.get("cursor")) or "",
            "has_more": dbx_bool_value(result.get("has_more")),
        }

    def list_folder_longpoll(self, cursor: str,
                             timeout: int = 30) -> Dict[str, Any]:
        cursor = dbx_cursor_or_raise(cursor)
        timeout = crm_limit_or_raise(timeout, 480)
        result = self._api_call(
            "files/list_folder/longpoll",
            data={"cursor": cursor, "timeout": timeout},
            http_method="POST",
        )
        if type(result) is not dict:
            result = {}
        return {
            "changes": dbx_bool_value(result.get("changes")),
            "backoff": dbx_count_value(result.get("backoff")),
        }

    # ------------------------------------------------------------------
    # Sharing
    # ------------------------------------------------------------------

    def create_shared_link(self, path: str,
                           settings: Optional[Dict[str, Any]] = None
                           ) -> DropboxSharedLink:
        data: Dict[str, Any] = {
            "path": dbx_path_or_raise(path)}
        cleaned = dbx_settings_or_raise(settings)
        if cleaned:
            data["settings"] = cleaned

        result = self._api_call(
            "sharing/create_shared_link_with_settings",
            data=data,
            http_method="POST",
        )
        return self._parse_shared_link(result)

    def get_shared_links(self, path: str = "",
                         direct_only: bool = False
                         ) -> List[DropboxSharedLink]:
        data: Dict[str, Any] = {
            "path": dbx_optional_path(path),
            "direct_only": crm_bool_or_raise(
                direct_only, "direct_only"),
        }
        result = self._api_call(
            "sharing/get_shared_links", data=data, http_method="POST"
        )
        rows = result.get("links") \
            if type(result) is dict else None
        if type(rows) is not list:
            rows = []
        return [self._parse_shared_link(link)
                for link in rows[:1000]
                if type(link) is dict]

    def modify_shared_link(self, url: str,
                           settings: Dict[str, Any]) -> DropboxSharedLink:
        data: Dict[str, Any] = {
            "url": dbx_url_or_raise(url),
            "settings": dbx_settings_or_raise(settings),
        }
        result = self._api_call(
            "sharing/modify_shared_link_settings",
            data=data,
            http_method="POST",
        )
        return self._parse_shared_link(result)

    def revoke_shared_link(self, url: str) -> bool:
        url = dbx_url_or_raise(url)
        self._api_call(
            "sharing/revoke_shared_link",
            data={"url": url},
            http_method="POST",
        )
        return True

    def _parse_shared_link(self, data: Any) -> DropboxSharedLink:
        if type(data) is not dict:
            data = {}
        permissions = data.get("link_permissions", {})
        return DropboxSharedLink(
            url=data.get("url", ""),
            name=data.get("name", ""),
            path_lower=data.get("path_lower", ""),
            link_permissions=permissions if permissions else {},
            client_modified=data.get("client_modified", ""),
            server_modified=data.get("server_modified", ""),
            size=data.get("size", 0),
            expires=data.get("expires", ""),
            id=data.get("id", ""),
            extra=data,
        )

    def share_folder(self, path: str,
                     force_async: bool = False,
                     **kwargs: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "path": dbx_path_or_raise(path),
            "force_async": crm_bool_or_raise(
                force_async, "force_async")}
        data.update(dbx_kwargs_or_raise(kwargs, {
            "member_policy": "text",
            "access_inheritance": "text",
            "shared_link_policy": "text",
            "acl_update_policy": "text"}))
        result = self._api_call(
            "sharing/share_folder", data=data, http_method="POST"
        )
        return dbx_dict_value(result)

    def list_shared_folders(self, limit: int = 1000,
                            **kwargs: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000)}
        data.update(dbx_kwargs_or_raise(
            kwargs, {"cursor": "id"}))
        result = self._api_call(
            "sharing/list_folders", data=data, http_method="POST"
        )
        if type(result) is not dict:
            result = {}
        return {
            "entries": dbx_entries(result),
            "cursor": dbx_cursor_value(result.get("cursor")),
        }

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(self, query: str,
               path: str = "",
               max_results: int = 100,
               file_status: DropboxFileStatus = DropboxFileStatus.ACTIVE,
               **kwargs: Any) -> Dict[str, Any]:
        file_status = dbx_enum_or_raise(
            file_status, DropboxFileStatus, "file_status")
        data: Dict[str, Any] = {
            "query": dbx_text_or_raise(query, "query", 1000),
            "max_results": crm_limit_or_raise(
                max_results, 1000),
        }
        options: Dict[str, Any] = {}
        cleaned_path = dbx_optional_path(path)
        if cleaned_path:
            options["path"] = cleaned_path
        options["file_status"] = file_status.value
        extra = dbx_kwargs_or_raise(
            kwargs, {"filename_only": "bool"})
        options.update(extra)
        data["options"] = options

        result = self._api_call(
            "files/search_v2", data=data, http_method="POST"
        )
        matches = result.get("matches") \
            if type(result) is dict else None
        if type(matches) is not list:
            matches = []
        search_results = []
        for m in matches[:1000]:
            if type(m) is not dict:
                continue
            meta_data = m.get("metadata")
            if type(meta_data) is not dict:
                continue
            file_meta = meta_data.get("metadata", meta_data)
            if type(file_meta) is not dict:
                continue
            metadata = self._parse_metadata(file_meta)
            if not metadata.id and not metadata.name:
                continue
            search_results.append(DropboxSearchResult(
                metadata=metadata,
                match_type=m.get(".tag", ""),
                highlights=m.get("highlights", []),
            ))
        if type(result) is not dict:
            result = {}
        return {
            "matches": search_results,
            "has_more": dbx_bool_value(result.get("has_more")),
            "cursor": dbx_cursor_value(result.get("cursor")),
        }

    # ------------------------------------------------------------------
    # Revisions
    # ------------------------------------------------------------------

    def list_revisions(self, path: str,
                       limit: int = 10,
                       mode: str = "path") -> Dict[str, Any]:
        if type(mode) is not str or mode not in ("path", "id"):
            raise ValueError("invalid dropbox mode")
        data: Dict[str, Any] = {
            "path": dbx_path_or_raise(path),
            "limit": crm_limit_or_raise(limit, 100),
            "mode": mode,
        }
        result = self._api_call(
            "files/list_revisions", data=data, http_method="POST"
        )
        revisions = [
            DropboxFileRevision(
                id=r.get("id", ""),
                name=r.get("name", ""),
                size=r.get("size", 0),
                server_modified=r.get("server_modified", ""),
                client_modified=r.get("client_modified", ""),
                rev=r.get("rev", ""),
                is_downloadable=r.get("is_downloadable", True),
                extra=r,
            )
            for r in dbx_entries(result)
        ]
        if type(result) is not dict:
            result = {}
        return {
            "revisions": revisions,
            "is_deleted": dbx_bool_value(
                result.get("is_deleted")),
            "server_deleted": dbx_text_value(
                result.get("server_deleted"), 64) or None,
        }

    def restore_file(self, path: str, rev: str) -> DropboxFileMetadata:
        path = dbx_path_or_raise(path)
        rev = dbx_id_or_raise(rev, "rev")
        result = self._api_call(
            "files/restore",
            data={"path": path, "rev": rev},
            http_method="POST",
        )
        return self._parse_metadata(result)

    # ------------------------------------------------------------------
    # Users and teams
    # ------------------------------------------------------------------

    def get_current_user(self) -> DropboxUser:
        result = self._api_call("users/get_current_account")
        return self._parse_user(result)

    def get_user(self, account_id: str) -> DropboxUser:
        account_id = dbx_id_or_raise(account_id, "account_id")
        result = self._api_call(
            "users/get_account",
            data={"account_id": account_id},
            http_method="POST",
        )
        return self._parse_user(result)

    def get_users_batch(self, account_ids: List[str]) -> List[DropboxUser]:
        account_ids = dbx_id_list_or_raise(
            account_ids, "account_ids")
        result = self._api_call(
            "users/get_account_batch",
            data={"account_ids": account_ids},
            http_method="POST",
        )
        if type(result) is not list:
            return []
        users = [self._parse_user(u) for u in result[:1000]
                 if type(u) is dict]
        return [u for u in users if u.account_id]

    def get_space_usage(self) -> Dict[str, Any]:
        result = self._api_call(
            "users/get_space_usage", http_method="POST")
        return dbx_dict_value(result)

    def _parse_user(self, data: Any) -> DropboxUser:
        if type(data) is not dict:
            data = {}
        return DropboxUser(
            account_id=data.get("account_id", ""),
            name=data.get("name", {}),
            email=data.get("email", ""),
            email_verified=data.get("email_verified", False),
            profile_photo_url=data.get("profile_photo_url", ""),
            country=data.get("country", ""),
            locale=data.get("locale", ""),
            team_member_id=data.get("team_member_id", ""),
            is_paired=data.get("is_paired", False),
            account_type=data.get("account_type", {}),
            extra=data,
        )

    def get_team_info(self) -> DropboxTeam:
        result = self._api_call("users/get_current_account")
        team = result.get("team") \
            if type(result) is dict else None
        if type(team) is not dict:
            team = {}
        return DropboxTeam(
            id=team.get("id", ""),
            name=team.get("name", ""),
            num_teams=team.get("num_teams", 0),
            num_users=team.get("num_users", 0),
            extra=team,
        )

    # ------------------------------------------------------------------
    # Paper docs
    # ------------------------------------------------------------------

    def list_paper_docs(self, filter_by: str = "",
                        sort_by: str = "modified",
                        sort_order: str = "descending",
                        limit: int = 1000,
                        **kwargs: Any) -> Dict[str, Any]:
        if type(filter_by) is not str or filter_by not in ("", "docs_created", "docs_accessed"):
            raise ValueError("invalid dropbox filter_by")
        if type(sort_by) is not str or sort_by not in ("accessed", "modified", "created"):
            raise ValueError("invalid dropbox sort_by")
        if type(sort_order) is not str or sort_order not in ("ascending", "descending"):
            raise ValueError("invalid dropbox sort_order")
        data: Dict[str, Any] = {
            "filter_by": {".tag": filter_by or "docs_created"},
            "sort_by": sort_by,
            "sort_order": sort_order,
            "limit": crm_limit_or_raise(limit, 1000),
        }
        data.update(dbx_kwargs_or_raise(kwargs, {}))

        result = self._api_call(
            "paper/docs/list", data=data, http_method="POST"
        )
        if type(result) is not dict:
            result = {}
        return {
            "doc_ids": dbx_doc_ids_value(
                result.get("doc_ids")),
            "cursor": dbx_cursor_value(result.get("cursor")),
            "has_more": dbx_bool_value(result.get("has_more")),
        }

    def get_paper_doc(self, doc_id: str,
                      export_format: str = "markdown") -> Dict[str, Any]:
        doc_id = dbx_id_or_raise(doc_id, "doc_id")
        if type(export_format) is not str or export_format not in ("markdown", "html"):
            raise ValueError("invalid dropbox export_format")
        self._check_rate_limit()
        self._mark_request()

        url = f"{dbx_content_base()}/paper/docs/download"
        api_args = {"doc_id": doc_id, "export_format": export_format}
        headers = {
            **self._auth_headers(),
            "Dropbox-API-Arg": json.dumps(api_args),
        }

        self._log_request("POST", url, headers, f"Paper doc: {doc_id}")

        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=b"", headers=headers, method="POST"
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as r:
                content = dbx_bounded_body(
                    r, DBX_MAX_PAPER_BYTES).decode("utf-8")
                self._log_response(
                    "POST", url, r.status,
                    f"<text {len(content)} chars>"
                )
                return {
                    "doc_id": doc_id,
                    "content": content,
                    "format": export_format,
                    "content_length": len(content),
                }
        except Exception as e:
            raise self._handle_error(f"Paper download error: {e}")

    def create_paper_doc(self, title: str,
                         content: str = "",
                         parent_folder_id: str = "") -> DropboxPaperDoc:
        title = dbx_text_or_raise(title, "title", 255)
        if type(content) is not str \
                or len(content) > DBX_MAX_PAPER_BYTES:
            raise ValueError("invalid dropbox content")
        parent_folder_id = dbx_optional_text(
            parent_folder_id, "parent_folder_id", 255)
        if parent_folder_id and any(
                ch.isspace() for ch in parent_folder_id):
            raise ValueError("invalid dropbox parent_folder_id")
        self._check_rate_limit()
        self._mark_request()

        url = f"{dbx_content_base()}/paper/docs/create"
        api_args: Dict[str, Any] = {"title": title}
        if parent_folder_id:
            api_args["parent_folder_id"] = parent_folder_id

        headers = {
            **self._auth_headers(),
            "Content-Type": "application/octet-stream",
            "Dropbox-API-Arg": json.dumps(api_args),
        }

        body = content.encode("utf-8")
        self._log_request("POST", url, headers, f"Paper doc create: {title}")

        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=body, headers=headers, method="POST"
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as r:
                body = dbx_bounded_body(r, DBX_MAX_RESPONSE_BYTES)
                self._log_response(
                    "POST", url, r.status,
                    body.decode("utf-8", errors="replace"))
                result = dbx_response_json(body)
                if type(result) is not dict:
                    result = {}
                return DropboxPaperDoc(
                    doc_id=result.get("doc_id", ""),
                    title=result.get("title", title),
                    revision=result.get("revision", 0),
                    extra=result,
                )
        except Exception as e:
            raise self._handle_error(f"Paper create error: {e}")

    # ------------------------------------------------------------------
    # Webhook verification
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "POST") -> Dict[str, Any]:
        self._check_rate_limit()
        self._mark_request()
        # 篡改 base_url 使用时再钉官方主机，令牌不外发。
        try:
            self.config.base_url = dbx_api_base_or_raise(
                self.config.base_url)
        except ValueError as exc:
            raise IntegrationError(
                "adapter base_url is invalid",
                adapter_name=self.config.name) from exc
        url = self._build_url(path)
        headers = {
            **self._auth_headers(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        body = json.dumps(data) if data else None
        self._log_request(http_method, url, headers, body)

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body else None,
                headers=headers,
                method=http_method,
            )

            with credential_safe_urlopen(
                req, timeout=self.config.timeout
            ) as response:
                body = dbx_bounded_body(
                    response, DBX_MAX_RESPONSE_BYTES)
                self._log_response(
                    http_method, url, response.status,
                    body.decode("utf-8", errors="replace"))
                if not body.strip():
                    return {}
                return dbx_response_json(body)

        except urllib.error.HTTPError as e:
            response_body = e.read(65536).decode(
                "utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Dropbox",
                    retry_after=60,
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid Dropbox token",
                    status_code=e.code,
                    response_body=response_body,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request error: {e}")
