"""
Confluence Integration Adapter for Jarvis AI OS.

Provides integration with Confluence wiki for pages (CRUD), spaces management,
content search, attachments, comments, labels, templates, and users/groups.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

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
from src.common.confluence_value import (
    confluence_bool_value, confluence_content_type_header_or_raise,
    confluence_content_type_or_raise, confluence_cql_escape,
    confluence_dict_value, confluence_enum_or_raise,
    confluence_enum_value, confluence_expand_or_raise,
    confluence_filename_or_raise, confluence_id_or_raise,
    confluence_id_value, confluence_kwargs_or_raise,
    confluence_labels_or_raise, confluence_optional_id_or_raise,
    confluence_optional_text_or_raise, confluence_rows,
    confluence_space_key_or_raise, confluence_space_status_or_raise,
    confluence_space_type_or_raise, confluence_status_or_raise,
    confluence_string_list_value, confluence_text_or_raise,
    confluence_url_value, confluence_version_or_raise,
    crm_int_value, crm_limit_or_raise,
    crm_offset_or_raise, crm_retry_after, crm_text_value,
    crm_total_value,
)
from src.common.excerpt_value import clean_extra, excerpt_text
from src.common.path_quote import quote_segment


def _clean_dataclass(obj, text_fields, dict_fields, enum_fields):
    """数据类直构同判定：垃圾形状清洗读空，不 repr 骑行。"""
    for name, limit in text_fields.items():
        setattr(obj, name, crm_text_value(getattr(obj, name), limit))
    for name in dict_fields:
        setattr(obj, name, confluence_dict_value(getattr(obj, name)))
    for name, (cls, allowed, default) in enum_fields.items():
        setattr(obj, name, cls(confluence_enum_value(
            getattr(obj, name), allowed, default)))
    obj.extra = confluence_dict_value(obj.extra)


class ConfluenceContentStatus(str, Enum):
    """Content status values."""
    CURRENT = "current"
    DRAFT = "draft"
    HISTORICAL = "historical"
    TRASHED = "trashed"


class ConfluenceContentType(str, Enum):
    """Content types."""
    PAGE = "page"
    BLOGPOST = "blogpost"
    COMMENT = "comment"
    ATTACHMENT = "attachment"


class ConfluenceSpaceStatus(str, Enum):
    """Space status values."""
    CURRENT = "current"
    ARCHIVED = "archived"


class ConfluenceSpaceType(str, Enum):
    """Space types."""
    GLOBAL = "global"
    PERSONAL = "personal"


class ConfluenceSearchType(str, Enum):
    """Search result types."""
    CONTENT = "content"
    SPACE = "space"
    PERSON = "person"
    ATTACHMENT = "attachment"
    CUSTOM_CONTENT = "custom_content"


@dataclass
class ConfluencePage:
    """Represents a Confluence page."""
    id: str = ""
    type: ConfluenceContentType = ConfluenceContentType.PAGE
    title: str = ""
    status: ConfluenceContentStatus = ConfluenceContentStatus.CURRENT
    space_key: str = ""
    space_name: str = ""
    version_number: int = 0
    version_message: str = ""
    version_when: str = ""
    version_by: Dict[str, Any] = field(default_factory=dict)
    body_storage: str = ""
    body_view: str = ""
    body_editor: str = ""
    parent_id: str = ""
    parent_title: str = ""
    created_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    history_latest: bool = True
    labels: List[str] = field(default_factory=list)
    webui_url: str = ""
    tinyui_url: str = ""
    _links: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"title": 1000, "space_key": 255, "space_name": 1000,
             "version_message": 1000, "version_when": 64,
             "body_storage": 100000, "body_view": 100000,
             "body_editor": 100000, "parent_title": 1000,
             "created_at": 64},
            ["version_by", "created_by", "_links"],
            {"type": (ConfluenceContentType,
                      ("page", "blogpost", "comment", "attachment"),
                      "page"),
             "status": (ConfluenceContentStatus,
                        ("current", "draft", "historical", "trashed"),
                        "current")})
        self.id = confluence_id_value(self.id)
        self.parent_id = confluence_id_value(self.parent_id)
        self.version_number = max(0, crm_int_value(self.version_number))
        self.history_latest = self.history_latest is True
        self.labels = confluence_string_list_value(self.labels)
        self.webui_url = confluence_url_value(self.webui_url)
        self.tinyui_url = confluence_url_value(self.tinyui_url)


@dataclass
class ConfluenceSpace:
    """Represents a Confluence space."""
    id: int = 0
    key: str = ""
    name: str = ""
    type: ConfluenceSpaceType = ConfluenceSpaceType.GLOBAL
    status: ConfluenceSpaceStatus = ConfluenceSpaceStatus.CURRENT
    description: Dict[str, Any] = field(default_factory=dict)
    icon: Dict[str, Any] = field(default_factory=dict)
    homepage_id: str = ""
    created_at: str = ""
    author: Dict[str, Any] = field(default_factory=dict)
    _links: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"key": 255, "name": 1000, "created_at": 64},
            ["description", "icon", "author", "_links"],
            {"type": (ConfluenceSpaceType, ("global", "personal"),
                      "global"),
             "status": (ConfluenceSpaceStatus,
                        ("current", "archived"), "current")})
        self.id = max(0, crm_int_value(self.id))
        self.homepage_id = confluence_id_value(self.homepage_id)


@dataclass
class ConfluenceAttachment:
    """Represents a Confluence attachment."""
    id: str = ""
    type: ConfluenceContentType = ConfluenceContentType.ATTACHMENT
    title: str = ""
    status: ConfluenceContentStatus = ConfluenceContentStatus.CURRENT
    media_type: str = ""
    file_size: int = 0
    version_number: int = 0
    comment: str = ""
    download_url: str = ""
    webui_url: str = ""
    created_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"title": 1000, "media_type": 128, "comment": 1000,
             "created_at": 64},
            ["created_by"],
            {"type": (ConfluenceContentType,
                      ("page", "blogpost", "comment", "attachment"),
                      "attachment"),
             "status": (ConfluenceContentStatus,
                        ("current", "draft", "historical", "trashed"),
                        "current")})
        self.id = confluence_id_value(self.id)
        self.file_size = max(0, crm_int_value(self.file_size))
        self.version_number = max(0, crm_int_value(self.version_number))
        self.download_url = confluence_url_value(self.download_url)
        self.webui_url = confluence_url_value(self.webui_url)


@dataclass
class ConfluenceComment:
    """Represents a Confluence comment."""
    id: str = ""
    type: ConfluenceContentType = ConfluenceContentType.COMMENT
    title: str = ""
    body: str = ""
    status: ConfluenceContentStatus = ConfluenceContentStatus.CURRENT
    container_id: str = ""
    container_type: str = ""
    created_at: str = ""
    created_by: Dict[str, Any] = field(default_factory=dict)
    version_number: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"title": 1000, "body": 100000, "container_type": 64,
             "created_at": 64},
            ["created_by"],
            {"type": (ConfluenceContentType,
                      ("page", "blogpost", "comment", "attachment"),
                      "comment"),
             "status": (ConfluenceContentStatus,
                        ("current", "draft", "historical", "trashed"),
                        "current")})
        self.id = confluence_id_value(self.id)
        self.container_id = confluence_id_value(self.container_id)
        self.version_number = max(0, crm_int_value(self.version_number))


@dataclass
class ConfluenceLabel:
    """Represents a Confluence label."""
    label: str = ""
    name: str = ""
    prefix: str = "global"
    id: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"label": 255, "name": 255, "id": 255}, [], {})
        self.prefix = confluence_enum_value(
            self.prefix, ("global", "my", "team"), "global")


@dataclass
class ConfluenceTemplate:
    """Represents a Confluence template."""
    template_id: str = ""
    name: str = ""
    description: str = ""
    body: Dict[str, Any] = field(default_factory=dict)
    labels: List[str] = field(default_factory=list)
    space_key: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"template_id": 255, "name": 1000,
             "description": 10000, "space_key": 255},
            ["body"], {})
        self.labels = confluence_string_list_value(self.labels)


@dataclass
class ConfluenceUser:
    """Represents a Confluence user."""
    account_id: str = ""
    account_type: str = "atlassian"
    email: str = ""
    display_name: str = ""
    nickname: str = ""
    profile_picture: Dict[str, Any] = field(default_factory=dict)
    public_name: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(
            self,
            {"account_id": 255, "account_type": 64, "email": 320,
             "display_name": 1000, "nickname": 255,
             "public_name": 1000},
            ["profile_picture"], {})


@dataclass
class ConfluenceGroup:
    """Represents a Confluence group."""
    name: str = ""
    type: str = "group"
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _clean_dataclass(self, {"name": 1000, "type": 64}, [], {})


@dataclass
class ConfluenceSearchResult:
    """Represents a Confluence search result entry."""
    content: Optional[ConfluencePage] = None
    space: Optional[ConfluenceSpace] = None
    title: str = ""
    excerpt: str = ""
    url: str = ""
    result_type: str = ""
    result_global_container_title: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.title = excerpt_text(self.title)
        self.excerpt = excerpt_text(self.excerpt)
        self.url = confluence_url_value(excerpt_text(self.url))
        self.result_type = excerpt_text(self.result_type)
        self.result_global_container_title = excerpt_text(
            self.result_global_container_title)
        self.extra = clean_extra(self.extra)


class ConfluenceAdapter(BaseIntegrationAdapter):
    """
    Confluence integration adapter for Jarvis AI OS.

    Supports:
    - Pages (create, read, update, delete)
    - Spaces management
    - Content search (CQL)
    - Attachments
    - Comments
    - Labels
    - Templates
    - Users and groups
    """

    _repr_extras = (('user', '_user_display_name'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BASIC_AUTH
        if not config.base_url:
            config.base_url = "https://your-domain.atlassian.net/wiki/rest/api"
        super().__init__(config)
        self._user_account_id: Optional[str] = None
        self._user_email: Optional[str] = None
        self._user_display_name: Optional[str] = None
        self._cached_pages: Dict[str, ConfluencePage] = BoundedTtlDict()
        self._cached_spaces: Dict[str, ConfluenceSpace] = BoundedTtlDict()
        self._base_url = config.base_url

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Confluence API...")

        try:
            result = self._api_call("user/current")
            account_id = result.get("accountId") \
                if isinstance(result, dict) else None
            if not isinstance(account_id, str) \
                    or not account_id.strip() \
                    or len(account_id) > 255:
                # 无/垃圾 accountId 此前照样 CONNECTED（假身份）。
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: no account identity returned")
            self._user_account_id = account_id.strip()
            self._user_email = crm_text_value(result.get("email"), 320)
            self._user_display_name = crm_text_value(
                result.get("displayName"), 1000)
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Confluence as %s (%s)",
                self._user_display_name, self._user_email,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Confluence'
    _disconnect_resets = {"_user_account_id": None, "_user_email": None, "_user_display_name": None, "_cached_pages": BoundedTtlDict, "_cached_spaces": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "user_display_name": self._user_display_name,
            "user_email": self._user_email,
            "user_account_id": self._user_account_id,
            "cached_pages": len(self._cached_pages),
            "cached_spaces": len(self._cached_spaces),
        })

    _probe_args = ('user/current',)
    _probe_key = 'accountId'

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def create_page(self, title: str,
                    space_key: str,
                    body_storage: str = "",
                    parent_id: str = "",
                    status: ConfluenceContentStatus = ConfluenceContentStatus.CURRENT,
                    **kwargs: Any) -> ConfluencePage:
        data: Dict[str, Any] = {
            "type": "page",
            "title": confluence_text_or_raise(title, "title", 1000),
            "space": {"key": confluence_space_key_or_raise(space_key)},
            "status": confluence_status_or_raise(status, "current"),
        }
        body = confluence_optional_text_or_raise(
            body_storage, "body_storage", 1_000_000, multiline=True)
        if body:
            data["body"] = {
                "storage": {
                    "value": body,
                    "representation": "storage",
                }
            }
        parent = confluence_optional_id_or_raise(parent_id, "parent_id")
        if parent:
            data["ancestors"] = [{"id": parent}]
        data.update(confluence_kwargs_or_raise(kwargs, {
            "type", "title", "space", "status", "body", "ancestors",
            "id", "version"}))

        result = self._api_call("content", data=data, http_method="POST")
        page = self._parse_page(result)
        if page.id:
            self._cached_pages[page.id] = page
        return page

    def get_page(self, page_id: str,
                 expand: str = "body.storage,version,space,history",
                 status: str = "current") -> ConfluencePage:
        page_id = confluence_id_or_raise(page_id, "page_id")
        if page_id in self._cached_pages:
            return self._cached_pages[page_id]

        params = {"expand": confluence_expand_or_raise(expand),
                  "status": confluence_status_or_raise(status, "current")}
        result = self._api_call(f"content/{quote_segment(page_id)}", params=params)
        page = self._parse_page(result)
        if page.id:
            self._cached_pages[page.id] = page
        return page

    def update_page(self, page_id: str,
                    title: str,
                    version_number: int,
                    body_storage: str = "",
                    status: ConfluenceContentStatus = ConfluenceContentStatus.CURRENT,
                    version_message: str = "",
                    **kwargs: Any) -> ConfluencePage:
        page_id = confluence_id_or_raise(page_id, "page_id")
        title = confluence_text_or_raise(title, "title", 1000)
        version = confluence_version_or_raise(version_number)
        body = confluence_optional_text_or_raise(
            body_storage, "body_storage", 1_000_000, multiline=True)
        message = confluence_optional_text_or_raise(
            version_message, "version_message", 1000)
        extra = confluence_kwargs_or_raise(kwargs, {
            "type", "title", "space", "status", "body", "ancestors",
            "id", "version"})
        # First get the current page to know space key
        current = self.get_page(page_id)
        data: Dict[str, Any] = {
            "id": page_id,
            "type": "page",
            "title": title,
            "status": confluence_status_or_raise(status, "current"),
            "version": {
                "number": version,
                "message": message,
            },
            "space": {"key": current.space_key},
        }
        if body:
            data["body"] = {
                "storage": {
                    "value": body,
                    "representation": "storage",
                }
            }
        data.update(extra)

        result = self._api_call(
            f"content/{quote_segment(page_id)}", data=data, http_method="PUT"
        )
        page = self._parse_page(result)
        if page.id:
            self._cached_pages[page.id] = page
        return page

    def delete_page(self, page_id: str) -> bool:
        page_id = confluence_id_or_raise(page_id, "page_id")
        self._api_call(f"content/{quote_segment(page_id)}", http_method="DELETE")
        if page_id in self._cached_pages:
            del self._cached_pages[page_id]
        return True

    def list_pages(self, space_key: str = "",
                   title: str = "",
                   type: ConfluenceContentType = ConfluenceContentType.PAGE,
                   status: str = "current",
                   limit: int = 25,
                   start: int = 0,
                   expand: str = "version,space",
                   **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "type": confluence_content_type_or_raise(type, "page"),
            "status": confluence_status_or_raise(status, "current"),
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
            "expand": confluence_expand_or_raise(expand),
        }
        if space_key:
            params["spaceKey"] = confluence_space_key_or_raise(space_key)
        if title:
            params["title"] = confluence_text_or_raise(
                title, "title", 1000)
        params.update(confluence_kwargs_or_raise(kwargs, {
            "type", "status", "limit", "start", "expand",
            "spaceKey", "title"}))

        result = self._api_call("content", params=params)
        pages = [self._parse_page(p) for p in confluence_rows(result)]
        for page in pages:
            if page.id:
                self._cached_pages[page.id] = page

        return {
            "pages": pages,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
            "_links": confluence_dict_value(
                result.get("_links") if isinstance(result, dict)
                else None),
        }

    def _parse_page(self, data: Dict[str, Any]) -> ConfluencePage:
        if not isinstance(data, dict):
            data = {}
        space = data.get("space") if isinstance(
            data.get("space"), dict) else {}
        version = data.get("version") if isinstance(
            data.get("version"), dict) else {}
        body = data.get("body") if isinstance(
            data.get("body"), dict) else {}
        ancestors = data.get("ancestors")
        history = data.get("history") if isinstance(
            data.get("history"), dict) else {}
        links = data.get("_links") if isinstance(
            data.get("_links"), dict) else {}

        storage = body.get("storage") if isinstance(
            body.get("storage"), dict) else {}
        view = body.get("view") if isinstance(
            body.get("view"), dict) else {}
        editor = body.get("editor") if isinstance(
            body.get("editor"), dict) else {}

        parent = {}
        if isinstance(ancestors, list) and ancestors \
                and isinstance(ancestors[-1], dict):
            parent = ancestors[-1]

        return ConfluencePage(
            id=data.get("id", ""),
            type=data.get("type", "page"),
            title=data.get("title", ""),
            status=data.get("status", "current"),
            space_key=space.get("key", ""),
            space_name=space.get("name", ""),
            version_number=version.get("number", 0),
            version_message=version.get("message", ""),
            version_when=version.get("when", ""),
            version_by=version.get("by", {}),
            body_storage=storage.get("value", ""),
            body_view=view.get("value", ""),
            body_editor=editor.get("value", ""),
            parent_id=parent.get("id", ""),
            parent_title=parent.get("title", ""),
            created_at=history.get("createdDate", ""),
            created_by=history.get("createdBy", {}),
            history_latest=confluence_bool_value(
                history, "latest", True),
            webui_url=links.get("webui", ""),
            tinyui_url=links.get("tinyui", ""),
            _links=links,
            extra=data,
        )

    # ------------------------------------------------------------------
    # Spaces
    # ------------------------------------------------------------------

    def create_space(self, key: str,
                     name: str,
                     description: str = "",
                     space_type: ConfluenceSpaceType = ConfluenceSpaceType.GLOBAL,
                     **kwargs: Any) -> ConfluenceSpace:
        data: Dict[str, Any] = {
            "key": confluence_space_key_or_raise(key),
            "name": confluence_text_or_raise(name, "name", 1000),
            "type": confluence_space_type_or_raise(
                space_type, "global"),
        }
        desc = confluence_optional_text_or_raise(
            description, "description", 10000, multiline=True)
        if desc:
            data["description"] = {
                "plain": {
                    "value": desc,
                    "representation": "plain",
                }
            }
        data.update(confluence_kwargs_or_raise(kwargs, {
            "key", "name", "type", "description", "id", "status"}))

        result = self._api_call("space", data=data, http_method="POST")
        space = self._parse_space(result)
        if space.key:
            self._cached_spaces[space.key] = space
        return space

    def get_space(self, space_key: str,
                  expand: str = "description,icon,homepage") -> ConfluenceSpace:
        space_key = confluence_space_key_or_raise(space_key)
        if space_key in self._cached_spaces:
            return self._cached_spaces[space_key]

        params = {"expand": confluence_expand_or_raise(expand)}
        result = self._api_call(f"space/{quote_segment(space_key)}", params=params)
        space = self._parse_space(result)
        if space.key:
            self._cached_spaces[space.key] = space
        return space

    def update_space(self, space_key: str,
                     name: Optional[str] = None,
                     description: Optional[str] = None,
                     status: Optional[ConfluenceSpaceStatus] = None,
                     **kwargs: Any) -> ConfluenceSpace:
        space_key = confluence_space_key_or_raise(space_key)
        data: Dict[str, Any] = {}
        if name is not None:
            data["name"] = confluence_text_or_raise(name, "name", 1000)
        if description is not None:
            data["description"] = {
                "plain": {
                    "value": confluence_optional_text_or_raise(
                        description, "description", 10000,
                        multiline=True),
                    "representation": "plain",
                }
            }
        if status is not None:
            data["status"] = confluence_space_status_or_raise(status)
        data.update(confluence_kwargs_or_raise(kwargs, {
            "key", "name", "type", "description", "id", "status"}))

        result = self._api_call(
            f"space/{quote_segment(space_key)}", data=data, http_method="PUT"
        )
        space = self._parse_space(result)
        if space.key:
            self._cached_spaces[space.key] = space
        return space

    def delete_space(self, space_key: str) -> bool:
        space_key = confluence_space_key_or_raise(space_key)
        self._api_call(f"space/{quote_segment(space_key)}", http_method="DELETE")
        if space_key in self._cached_spaces:
            del self._cached_spaces[space_key]
        return True

    def list_spaces(self, space_type: str = "global",
                    status: str = "current",
                    limit: int = 25,
                    start: int = 0,
                    **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "type": confluence_space_type_or_raise(space_type, "global"),
            "status": confluence_space_status_or_raise(
                status, "current"),
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
        }
        params.update(confluence_kwargs_or_raise(kwargs, {
            "type", "status", "limit", "start"}))

        result = self._api_call("space", params=params)
        spaces = [self._parse_space(s) for s in confluence_rows(result)]
        for space in spaces:
            if space.key:
                self._cached_spaces[space.key] = space

        return {
            "spaces": spaces,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    def _parse_space(self, data: Dict[str, Any]) -> ConfluenceSpace:
        if not isinstance(data, dict):
            data = {}
        homepage = data.get("homepage") if isinstance(
            data.get("homepage"), dict) else {}
        return ConfluenceSpace(
            id=data.get("id", 0),
            key=data.get("key", ""),
            name=data.get("name", ""),
            type=data.get("type", "global"),
            status=data.get("status", "current"),
            description=data.get("description", {}),
            icon=data.get("icon", {}),
            homepage_id=homepage.get("id", ""),
            created_at=data.get("createdAt", ""),
            author=data.get("author", {}),
            _links=data.get("_links", {}),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Content search
    # ------------------------------------------------------------------

    def search(self, cql: str,
               limit: int = 25,
               start: int = 0,
               expand: str = "version,space",
               **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "cql": confluence_text_or_raise(cql, "cql", 4000),
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
            "expand": confluence_expand_or_raise(expand),
        }
        params.update(confluence_kwargs_or_raise(kwargs, {
            "cql", "limit", "start", "expand"}))

        result = self._api_call("content/search", params=params)
        search_results = []
        for r in confluence_rows(result):
            content = r.get("content", r)
            if not isinstance(content, dict):
                continue
            if content.get("type") in ("page", "blogpost"):
                page = self._parse_page(content)
                search_results.append(ConfluenceSearchResult(
                    content=page,
                    title=r.get("title", content.get("title", "")),
                    excerpt=r.get("excerpt", ""),
                    url=r.get("url", ""),
                    result_type=r.get("resultType", "content"),
                    result_global_container_title=r.get(
                        "resultGlobalContainerTitle", ""
                    ),
                    extra=r,
                ))

        return {
            "results": search_results,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
            "total_size": crm_total_value(result, "totalSize"),
        }

    def search_by_title(self, title: str,
                        space_key: str = "",
                        type: str = "page",
                        **kwargs: Any) -> Dict[str, Any]:
        cql = f'title="{confluence_cql_escape(title, "title")}"'
        if space_key:
            cql += ' and space="' + confluence_cql_escape(
                confluence_space_key_or_raise(space_key),
                "space_key") + '"'
        cql += " and type=" + confluence_content_type_or_raise(
            type, "page")
        return self.search(cql, **kwargs)

    # ------------------------------------------------------------------
    # Attachments
    # ------------------------------------------------------------------

    def create_attachment(self, container_id: str,
                          filename: str,
                          file_data: bytes,
                          content_type: str = "application/octet-stream",
                          comment: str = "") -> ConfluenceAttachment:
        container_id = confluence_id_or_raise(
            container_id, "container_id")
        filename = confluence_filename_or_raise(filename)
        if not isinstance(file_data, (bytes, bytearray)) \
                or not file_data:
            raise ValueError("invalid confluence file_data")
        content_type = confluence_content_type_header_or_raise(
            content_type)
        comment = confluence_optional_text_or_raise(
            comment, "comment", 1000)
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(f"content/{quote_segment(container_id)}/child/attachment")
        body, multipart_content_type = encode_multipart_form([
            MultipartField("file", bytes(file_data), filename=filename,
                           content_type=content_type),
        ])

        import base64
        username = self.config.username or ""
        password = self.config.password or self.config.api_key or ""
        credentials = f"{username}:{password}".encode("utf-8")
        encoded = base64.b64encode(credentials).decode("utf-8")

        headers = {
            "Authorization": f"Basic {encoded}",
            "X-Atlassian-Token": "no-check",
            "Content-Type": multipart_content_type,
        }
        if comment:
            headers["X-Comment"] = comment

        self._log_request("POST", url, headers, f"<binary {len(file_data)} bytes>")

        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=body, headers=headers, method="POST"
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as r:
                response_body = r.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response("POST", url, r.status, response_body)
                result = json.loads(response_body)
                results = confluence_rows(result)
                if results:
                    return self._parse_attachment(results[0])
                raise self._handle_error("Upload failed: no results")
        except IntegrationError:
            raise
        except Exception as e:
            raise self._handle_error(f"Attachment upload error: {e}")

    def list_attachments(self, container_id: str,
                         filename: str = "",
                         media_type: str = "",
                         limit: int = 25,
                         start: int = 0,
                         expand: str = "version",
                         **kwargs: Any) -> Dict[str, Any]:
        container_id = confluence_id_or_raise(
            container_id, "container_id")
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
            "expand": confluence_expand_or_raise(expand),
        }
        if filename:
            params["filename"] = confluence_filename_or_raise(filename)
        if media_type:
            params["mediaType"] = \
                confluence_content_type_header_or_raise(media_type)
        params.update(confluence_kwargs_or_raise(kwargs, {
            "limit", "start", "expand", "filename", "mediaType"}))

        result = self._api_call(
            f"content/{quote_segment(container_id)}/child/attachment", params=params
        )
        return {
            "attachments": [
                self._parse_attachment(a)
                for a in confluence_rows(result)
            ],
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    def _parse_attachment(self, data: Dict[str, Any]) -> ConfluenceAttachment:
        if not isinstance(data, dict):
            data = {}
        version = data.get("version") if isinstance(
            data.get("version"), dict) else {}
        links = data.get("_links") if isinstance(
            data.get("_links"), dict) else {}
        metadata = data.get("metadata") if isinstance(
            data.get("metadata"), dict) else {}
        history = data.get("history") if isinstance(
            data.get("history"), dict) else {}
        return ConfluenceAttachment(
            id=data.get("id", ""),
            type="attachment",
            title=data.get("title", ""),
            status=data.get("status", "current"),
            media_type=metadata.get("mediaType", ""),
            file_size=metadata.get("size", 0),
            version_number=version.get("number", 0),
            comment=version.get("message", ""),
            download_url=links.get("download", ""),
            webui_url=links.get("webui", ""),
            created_at=history.get("createdDate", ""),
            created_by=history.get("createdBy", {}),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def create_comment(self, container_id: str,
                       body_storage: str,
                       parent_comment_id: str = "") -> ConfluenceComment:
        container_id = confluence_id_or_raise(
            container_id, "container_id")
        data: Dict[str, Any] = {
            "type": "comment",
            "container": {"id": container_id, "type": "page"},
            "body": {
                "storage": {
                    "value": confluence_text_or_raise(
                        body_storage, "body_storage", 1_000_000,
                        multiline=True),
                    "representation": "storage",
                }
            },
        }
        parent = confluence_optional_id_or_raise(
            parent_comment_id, "parent_comment_id")
        if parent:
            data["ancestors"] = [{"id": parent}]

        result = self._api_call("content", data=data, http_method="POST")
        if not isinstance(result, dict):
            result = {}
        history = result.get("history") if isinstance(
            result.get("history"), dict) else {}
        version = result.get("version") if isinstance(
            result.get("version"), dict) else {}
        return ConfluenceComment(
            id=result.get("id", ""),
            title=result.get("title", ""),
            status=result.get("status", "current"),
            container_id=container_id,
            created_at=history.get("createdDate", ""),
            created_by=history.get("createdBy", {}),
            version_number=version.get("number", 0),
            extra=result,
        )

    def list_comments(self, container_id: str,
                      limit: int = 25,
                      start: int = 0,
                      expand: str = "body.storage",
                      **kwargs: Any) -> Dict[str, Any]:
        container_id = confluence_id_or_raise(
            container_id, "container_id")
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
            "expand": confluence_expand_or_raise(expand),
        }
        params.update(confluence_kwargs_or_raise(kwargs, {
            "limit", "start", "expand"}))

        result = self._api_call(
            f"content/{quote_segment(container_id)}/child/comment", params=params
        )
        comments = []
        for c in confluence_rows(result):
            body = c.get("body") if isinstance(
                c.get("body"), dict) else {}
            storage = body.get("storage") if isinstance(
                body.get("storage"), dict) else {}
            history = c.get("history") if isinstance(
                c.get("history"), dict) else {}
            version = c.get("version") if isinstance(
                c.get("version"), dict) else {}
            comments.append(ConfluenceComment(
                id=c.get("id", ""),
                title=c.get("title", ""),
                body=storage.get("value", ""),
                status=c.get("status", "current"),
                container_id=container_id,
                created_at=history.get("createdDate", ""),
                created_by=history.get("createdBy", {}),
                version_number=version.get("number", 0),
                extra=c,
            ))
        return {
            "comments": comments,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    def delete_comment(self, comment_id: str) -> bool:
        comment_id = confluence_id_or_raise(comment_id, "comment_id")
        self._api_call(f"content/{quote_segment(comment_id)}", http_method="DELETE")
        return True

    # ------------------------------------------------------------------
    # Labels
    # ------------------------------------------------------------------

    def add_labels(self, content_id: str,
                   labels: List[str],
                   prefix: str = "global") -> List[ConfluenceLabel]:
        content_id = confluence_id_or_raise(content_id, "content_id")
        prefix = confluence_enum_or_raise(
            prefix, "label prefix", ("global", "my", "team"), "global")
        data = [{"prefix": prefix, "name": label}
                for label in confluence_labels_or_raise(labels)]
        result = self._api_call(
            f"content/{quote_segment(content_id)}/label",
            data=data,
            http_method="POST",
        )
        return [
            ConfluenceLabel(
                label=entry.get("label", ""),
                name=entry.get("name", ""),
                prefix=entry.get("prefix", "global"),
                id=entry.get("id", ""),
                extra=entry,
            )
            for entry in confluence_rows(result)
        ]

    def list_labels(self, content_id: str,
                    prefix: str = "global",
                    limit: int = 200,
                    start: int = 0) -> Dict[str, Any]:
        content_id = confluence_id_or_raise(content_id, "content_id")
        params = {
            "prefix": confluence_enum_or_raise(
                prefix, "label prefix", ("global", "my", "team"),
                "global"),
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
        }
        result = self._api_call(
            f"content/{quote_segment(content_id)}/label", params=params
        )
        return {
            "labels": [
                ConfluenceLabel(
                    label=entry.get("label", ""),
                    name=entry.get("name", ""),
                    prefix=entry.get("prefix", "global"),
                    id=entry.get("id", ""),
                    extra=entry,
                )
                for entry in confluence_rows(result)
            ],
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    def remove_label(self, content_id: str, label_name: str) -> bool:
        content_id = confluence_id_or_raise(content_id, "content_id")
        label_name = confluence_labels_or_raise([label_name])[0]
        self._api_call(
            f"content/{quote_segment(content_id)}/label/{quote_segment(label_name)}",
            http_method="DELETE",
        )
        return True

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def list_content_templates(self, space_key: str = "",
                               limit: int = 25,
                               start: int = 0,
                               **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
        }
        if space_key:
            params["spaceKey"] = confluence_space_key_or_raise(space_key)
        params.update(confluence_kwargs_or_raise(kwargs, {
            "limit", "start", "spaceKey"}))

        result = self._api_call("template/page", params=params)
        templates = []
        for t in confluence_rows(result):
            space = t.get("space") if isinstance(
                t.get("space"), dict) else {}
            templates.append(ConfluenceTemplate(
                template_id=t.get("templateId", ""),
                name=t.get("name", ""),
                description=t.get("description", ""),
                body=t.get("body", {}),
                labels=t.get("labels", []),
                space_key=space.get("key", ""),
                extra=t,
            ))
        return {
            "templates": templates,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    # ------------------------------------------------------------------
    # Users and groups
    # ------------------------------------------------------------------

    def get_current_user(self) -> ConfluenceUser:
        result = self._api_call("user/current")
        return self._parse_user(result)

    def get_user(self, account_id: str = "",
                 key: str = "",
                 username: str = "") -> ConfluenceUser:
        params: Dict[str, Any] = {}
        if account_id:
            params["accountId"] = confluence_text_or_raise(
                account_id, "account_id", 255)
        if key:
            params["key"] = confluence_text_or_raise(key, "key", 255)
        if username:
            params["username"] = confluence_text_or_raise(
                username, "username", 255)
        if not params:
            raise ValueError("invalid confluence user lookup")

        result = self._api_call("user", params=params)
        return self._parse_user(result)

    def search_users(self, cql: str = "",
                     limit: int = 25,
                     start: int = 0,
                     **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
        }
        if cql:
            params["cql"] = confluence_text_or_raise(cql, "cql", 4000)
        params.update(confluence_kwargs_or_raise(kwargs, {
            "limit", "start", "cql"}))

        result = self._api_call("search/user", params=params)
        users = []
        for u in confluence_rows(result):
            user = u.get("user", u)
            if isinstance(user, dict):
                users.append(self._parse_user(user))
        return {
            "users": users,
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
            "total_size": crm_total_value(result, "totalSize"),
        }

    def _parse_user(self, data: Dict[str, Any]) -> ConfluenceUser:
        if not isinstance(data, dict):
            data = {}
        return ConfluenceUser(
            account_id=data.get("accountId", ""),
            account_type=data.get("accountType", "atlassian"),
            email=data.get("email", ""),
            display_name=data.get("displayName", ""),
            nickname=data.get("nickname", ""),
            profile_picture=data.get("profilePicture", {}),
            public_name=data.get("publicName", ""),
            extra=data,
        )

    def list_groups(self, limit: int = 25,
                    start: int = 0,
                    access_type: str = "",
                    **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 200),
            "start": crm_offset_or_raise(start),
        }
        if access_type:
            params["accessType"] = confluence_text_or_raise(
                access_type, "access_type", 64)
        params.update(confluence_kwargs_or_raise(kwargs, {
            "limit", "start", "accessType"}))

        result = self._api_call("group", params=params)
        return {
            "groups": [
                ConfluenceGroup(
                    name=g.get("name", ""),
                    type=g.get("type", "group"),
                    extra=g,
                )
                for g in confluence_rows(result)
            ],
            "size": crm_total_value(result, "size"),
            "limit": crm_total_value(result, "limit"),
            "start": crm_total_value(result, "start"),
        }

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Any] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"

        import base64
        username = self.config.username or ""
        password = self.config.password or self.config.api_key or ""
        credentials = f"{username}:{password}".encode("utf-8")
        encoded = base64.b64encode(credentials).decode("utf-8")

        headers = {
            "Authorization": f"Basic {encoded}",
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
                response_body = response.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body
                )
                if response_body:
                    parsed = json.loads(response_body)
                    if not isinstance(parsed, dict):
                        raise self._handle_error(
                            "Confluence returned a non-object response")
                    return parsed
                return {}

        except urllib.error.HTTPError as e:
            response_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Confluence",
                    retry_after=crm_retry_after(
                        e.headers.get("Retry-After")
                        if e.headers else None, 60),
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid Confluence credentials",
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
