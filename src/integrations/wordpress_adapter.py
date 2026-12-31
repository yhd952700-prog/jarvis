"""
WordPress Integration Adapter for Jarvis AI OS.

Provides integration with WordPress via REST API for posts, pages,
media upload, categories, tags, comments, and users.
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from src.common.path_quote import quote_segment
from src.common.multipart_form import (
    MultipartField,
    content_disposition_header,
    encode_multipart_form,
)
from .base_adapter import (
    credential_safe_urlopen,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.excerpt_value import (
    excerpt_text, int_list, int_or_zero, rendered_text)
from src.common.wordpress_value import (
    clean_extra, crm_bool_or_raise, crm_email_or_raise, crm_retry_after,
    wp_avatar_urls_value, wp_dict_value, wp_enum_or_raise,
    wp_filename_or_raise, wp_file_content_or_raise,
    wp_id_or_raise, wp_id_value, wp_int_list_or_none,
    wp_kwargs_or_raise, wp_optional_id_or_raise,
    wp_optional_text_or_raise, wp_optional_url_or_raise,
    wp_page_or_raise, wp_roles_or_none, wp_rows,
    wp_string_list_value, wp_text_or_raise, wp_total_value,
    wp_url_value)

_POST_STATUS = ("publish", "future", "draft", "pending",
                "private", "trash", "auto-draft", "inherit")
_COMMENT_STATUS = ("approved", "pending", "spam", "trash",
                   "hold", "approve")
_ORDERBY = ("date", "id", "include", "title", "slug", "modified",
            "relevance", "menu_order", "name", "count",
            "registered_date", "email", "url", "description",
            "parent", "author", "comment_count", "date_gmt",
            "post", "type", "status")
_CONTEXT = ("view", "edit", "embed")


def _list_params(page, per_page, order, orderby):
    return {"page": wp_page_or_raise(page, "page", 100000),
            "per_page": wp_page_or_raise(per_page, "per_page", 100),
            "order": wp_enum_or_raise(order, "order",
                                      ("asc", "desc")),
            "orderby": wp_enum_or_raise(orderby, "orderby",
                                        _ORDERBY)}


def _update_payload(kwargs, status_allowed=None):
    payload = wp_kwargs_or_raise(kwargs, {"id"})
    if status_allowed and "status" in payload:
        payload["status"] = wp_enum_or_raise(
            payload["status"], "status", status_allowed)
    if "sticky" in payload:
        payload["sticky"] = crm_bool_or_raise(
            payload["sticky"], "sticky")
    for key in ("categories", "tags"):
        if key in payload:
            payload[key] = wp_int_list_or_none(payload[key], key)
    if "roles" in payload:
        payload["roles"] = wp_roles_or_none(payload["roles"])
    return payload


class PostStatus(str, Enum):
    """WordPress post statuses."""
    PUBLISH = "publish"
    FUTURE = "future"
    DRAFT = "draft"
    PENDING = "pending"
    PRIVATE = "private"
    TRASH = "trash"


class PostType(str, Enum):
    """WordPress post types."""
    POST = "post"
    PAGE = "page"
    ATTACHMENT = "attachment"
    REVISION = "revision"
    NAV_MENU_ITEM = "nav_menu_item"
    CUSTOM_CSS = "custom_css"
    CUSTOMIZE_CHANGESSET = "customize_changeset"


class CommentStatus(str, Enum):
    """Comment statuses."""
    APPROVED = "approved"
    PENDING = "pending"
    SPAM = "spam"
    TRASH = "trash"


class CommentType(str, Enum):
    """Comment types."""
    COMMENT = "comment"
    PINGBACK = "pingback"
    TRACKBACK = "trackback"


@dataclass
class WPPost:
    """Represents a WordPress post."""
    id: int
    title: str
    content: str = ""
    excerpt: str = ""
    status: str = "draft"
    post_type: str = "post"
    slug: str = ""
    link: str = ""
    author_id: int = 0
    categories: List[int] = field(default_factory=list)
    tags: List[int] = field(default_factory=list)
    featured_media: int = 0
    format: str = "standard"
    comment_status: str = "open"
    ping_status: str = "open"
    date_gmt: str = ""
    modified_gmt: str = ""
    sticky: bool = False
    template: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # excerpt-check: direct construction judged same as parse.
        self.id = int_or_zero(self.id)
        self.title = rendered_text(self.title)
        self.content = rendered_text(self.content)
        self.excerpt = rendered_text(self.excerpt)
        self.author_id = int_or_zero(self.author_id)
        self.categories = int_list(self.categories)
        self.tags = int_list(self.tags)
        self.featured_media = int_or_zero(self.featured_media)
        self.sticky = self.sticky is True
        self.extra = clean_extra(self.extra)
        for _f in ("status", "post_type", "slug", "format",
                   "comment_status", "ping_status", "date_gmt",
                   "modified_gmt", "template"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))
        self.link = wp_url_value(self.link)


@dataclass
class WPPage:
    """Represents a WordPress page."""
    id: int
    title: str
    content: str = ""
    excerpt: str = ""
    status: str = "draft"
    slug: str = ""
    link: str = ""
    author_id: int = 0
    parent_id: int = 0
    featured_media: int = 0
    menu_order: int = 0
    comment_status: str = "open"
    ping_status: str = "open"
    date_gmt: str = ""
    modified_gmt: str = ""
    template: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = int_or_zero(self.id)
        self.title = rendered_text(self.title)
        self.content = rendered_text(self.content)
        self.excerpt = rendered_text(self.excerpt)
        self.author_id = int_or_zero(self.author_id)
        self.parent_id = int_or_zero(self.parent_id)
        self.featured_media = int_or_zero(self.featured_media)
        self.menu_order = int_or_zero(self.menu_order)
        self.extra = clean_extra(self.extra)
        for _f in ("status", "slug", "comment_status",
                   "ping_status", "date_gmt", "modified_gmt", "template"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))
        self.link = wp_url_value(self.link)


@dataclass
class WPMedia:
    """Represents a media attachment."""
    id: int
    title: str
    source_url: str = ""
    media_type: str = "image"
    mime_type: str = ""
    description: str = ""
    caption: str = ""
    alt_text: str = ""
    author_id: int = 0
    post_id: int = 0
    slug: str = ""
    link: str = ""
    date_gmt: str = ""
    media_details: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # wordpress-check: direct construction judged same as parse.
        self.id = wp_id_value(self.id)
        self.title = rendered_text(self.title)
        self.description = rendered_text(self.description)
        self.caption = rendered_text(self.caption)
        self.source_url = wp_url_value(self.source_url)
        self.link = wp_url_value(self.link)
        self.author_id = wp_id_value(self.author_id)
        self.post_id = wp_id_value(self.post_id)
        self.media_details = wp_dict_value(self.media_details)
        self.extra = clean_extra(self.extra)
        for _f in ("media_type", "mime_type", "alt_text", "slug",
                   "date_gmt"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))


@dataclass
class WPCategory:
    """Represents a category."""
    id: int
    name: str
    slug: str = ""
    description: str = ""
    parent: int = 0
    count: int = 0
    link: str = ""
    taxonomy: str = "category"
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = wp_id_value(self.id)
        self.parent = wp_id_value(self.parent)
        self.count = wp_id_value(self.count)
        self.link = wp_url_value(self.link)
        self.extra = clean_extra(self.extra)
        for _f in ("name", "slug", "description", "taxonomy"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))


@dataclass
class WPTag:
    """Represents a tag."""
    id: int
    name: str
    slug: str = ""
    description: str = ""
    count: int = 0
    link: str = ""
    taxonomy: str = "post_tag"
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = wp_id_value(self.id)
        self.count = wp_id_value(self.count)
        self.link = wp_url_value(self.link)
        self.extra = clean_extra(self.extra)
        for _f in ("name", "slug", "description", "taxonomy"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))


@dataclass
class WPComment:
    """Represents a comment."""
    id: int
    content: str
    post_id: int = 0
    author_name: str = ""
    author_email: str = ""
    author_url: str = ""
    author_ip: str = ""
    status: str = "pending"
    type_: str = "comment"
    parent: int = 0
    author_avatar_urls: Dict[str, str] = field(default_factory=dict)
    date_gmt: str = ""
    link: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = wp_id_value(self.id)
        self.content = rendered_text(self.content)
        self.post_id = wp_id_value(self.post_id)
        self.parent = wp_id_value(self.parent)
        self.author_url = wp_url_value(self.author_url)
        self.link = wp_url_value(self.link)
        self.author_avatar_urls = wp_avatar_urls_value(
            self.author_avatar_urls)
        self.extra = clean_extra(self.extra)
        for _f in ("author_name", "author_email", "author_ip",
                   "status", "type_", "date_gmt"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))


@dataclass
class WPUser:
    """Represents a WordPress user."""
    id: int
    username: str
    name: str = ""
    email: str = ""
    url: str = ""
    description: str = ""
    link: str = ""
    slug: str = ""
    roles: List[str] = field(default_factory=list)
    registered_date: str = ""
    avatar_urls: Dict[str, str] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = wp_id_value(self.id)
        self.url = wp_url_value(self.url)
        self.link = wp_url_value(self.link)
        self.roles = wp_string_list_value(self.roles)
        self.avatar_urls = wp_avatar_urls_value(self.avatar_urls)
        self.extra = clean_extra(self.extra)
        for _f in ("username", "name", "email", "description",
                   "slug", "registered_date"):
            setattr(self, _f, excerpt_text(getattr(self, _f)))


class WordPressAdapter(BaseIntegrationAdapter):
    """
    WordPress integration adapter for Jarvis AI OS.

    Supports WordPress REST API with:
    - Posts CRUD (create, list, update, delete)
    - Pages CRUD
    - Media upload and management
    - Categories and tags (taxonomies)
    - Comments management
    - Users management
    - Full REST API interface with authentication
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize WordPress adapter.

        Uses Application Passwords or Basic Auth for authentication.

        Args:
            config: Integration config.
                    base_url: WordPress site URL (e.g., https://example.com/wp-json/)
                    username: WordPress username
                    password: Application Password or regular password
                    auth_type: BASIC_AUTH (recommended with app passwords)
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BASIC_AUTH
        if config.base_url and not config.base_url.endswith("/"):
            config.base_url += "/"
        super().__init__(config)
        self._site_title: Optional[str] = None
        self._site_url: Optional[str] = None
        self._current_user_id: Optional[int] = None

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to WordPress and validate credentials."""
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to WordPress REST API...")

        try:
            # Get site info
            try:
                site_info = self._api_call("GET", "")
                if isinstance(site_info, dict):
                    self._site_title = excerpt_text(
                        site_info.get("name")) or None
                    self._site_url = wp_url_value(
                        site_info.get("url")) or None
            except Exception:
                pass

            # Validate credentials by fetching current user;
            # wordpress-check: id="false"/容器此前照样 CONNECTED。
            user_data = self._api_call("GET", "wp/v2/users/me")
            user_id = wp_id_value(
                user_data.get("id")
                if isinstance(user_data, dict) else None)
            if not user_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "WordPress current user identity invalid")
            self._current_user_id = user_id
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to WordPress as %s",
                excerpt_text(user_data.get("username")),
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'WordPress'
    _disconnect_resets = {"_site_title": None, "_site_url": None, "_current_user_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "site_title": self._site_title,
            "site_url": self._site_url,
            "current_user_id": self._current_user_id,
        })

    _probe_args = ('GET', 'wp/v2/users/me')
    _probe_key = 'id'

    # ------------------------------------------------------------------
    # Posts
    # ------------------------------------------------------------------

    def list_posts(self,
                   page: int = 1,
                   per_page: int = 10,
                   search: Optional[str] = None,
                   status: Optional[PostStatus] = None,
                   categories: Optional[List[int]] = None,
                   tags: Optional[List[int]] = None,
                   author: Optional[int] = None,
                   order: str = "desc",
                   orderby: str = "date",
                   after: Optional[str] = None,
                   before: Optional[str] = None,
                   slug: Optional[str] = None,
                   ) -> Tuple[List[WPPost], int, int]:
        """
        List posts with pagination and filters.

        Returns:
            Tuple of (posts list, total_count, total_pages).
        """
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if status:
            params["status"] = wp_enum_or_raise(
                status, "status", _POST_STATUS)
        if categories:
            params["categories"] = ",".join(
                str(c) for c in wp_int_list_or_none(
                    categories, "categories"))
        if tags:
            params["tags"] = ",".join(
                str(t) for t in wp_int_list_or_none(tags, "tags"))
        if author:
            params["author"] = wp_id_or_raise(author, "author")
        if after:
            params["after"] = wp_optional_text_or_raise(
                after, "after", 500)
        if before:
            params["before"] = wp_optional_text_or_raise(
                before, "before", 500)
        if slug:
            params["slug"] = wp_optional_text_or_raise(
                slug, "slug", 500)

        data, headers = self._api_call_with_headers("GET", "wp/v2/posts", params=params)
        posts = [self._parse_post(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return posts, total, total_pages

    def get_post(self, post_id: int,
                 context: str = "view") -> WPPost:
        """Get a post by ID."""
        data = self._api_call(
            "GET", f"wp/v2/posts/{quote_segment(wp_id_or_raise(post_id))}",
            params={"context": wp_enum_or_raise(
                context, "context", _CONTEXT)},
        )
        return self._parse_post(data)

    def get_post_by_slug(self, slug: str) -> Optional[WPPost]:
        """Get a post by slug."""
        posts, _, _ = self.list_posts(slug=slug, per_page=1)
        return posts[0] if posts else None

    def create_post(self, title: str,
                    content: str = "",
                    status: str = "draft",
                    excerpt: str = "",
                    categories: Optional[List[int]] = None,
                    tags: Optional[List[int]] = None,
                    featured_media: Optional[int] = None,
                    slug: Optional[str] = None,
                    date_gmt: Optional[str] = None,
                    format_: str = "standard",
                    comment_status: Optional[str] = None,
                    sticky: bool = False,
                    **kwargs: Any) -> WPPost:
        """Create a new post."""
        payload: Dict[str, Any] = {
            "title": wp_text_or_raise(title, "title", 1000),
            "content": wp_optional_text_or_raise(
                content, "content", 1000000, multiline=True),
            "status": wp_enum_or_raise(status, "status",
                                       _POST_STATUS, "draft"),
            "excerpt": wp_optional_text_or_raise(
                excerpt, "excerpt", 100000, multiline=True),
            "format": wp_optional_text_or_raise(
                format_, "format", 64) or "standard",
            "sticky": crm_bool_or_raise(sticky, "sticky"),
        }
        if categories:
            payload["categories"] = wp_int_list_or_none(
                categories, "categories")
        if tags:
            payload["tags"] = wp_int_list_or_none(tags, "tags")
        if featured_media is not None:
            payload["featured_media"] = wp_optional_id_or_raise(
                featured_media, "featured_media") or 0
        if slug:
            payload["slug"] = wp_optional_text_or_raise(
                slug, "slug", 200)
        if date_gmt:
            payload["date_gmt"] = wp_optional_text_or_raise(
                date_gmt, "date_gmt", 64)
        if comment_status:
            payload["comment_status"] = wp_enum_or_raise(
                comment_status, "comment_status",
                ("open", "closed"))
        payload.update(wp_kwargs_or_raise(
            kwargs, set(payload) | {"id", "author", "date",
                                    "modified", "link", "guid"}))

        data = self._api_call("POST", "wp/v2/posts", json_body=payload)
        return self._parse_post(data)

    def update_post(self, post_id: int, **kwargs: Any) -> WPPost:
        """Update a post."""
        data = self._api_call(
            "POST", f"wp/v2/posts/{quote_segment(wp_id_or_raise(post_id))}", json_body=_update_payload(kwargs, _POST_STATUS),
        )
        return self._parse_post(data)

    def delete_post(self, post_id: int, force: bool = False) -> bool:
        """
        Delete a post.

        Args:
            post_id: Post ID.
            force: If True, permanently delete (skip trash).

        Returns:
            True on success.
        """
        return self._call_bool(
            "DELETE", f"wp/v2/posts/{quote_segment(wp_id_or_raise(post_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def list_pages(self,
                   page: int = 1,
                   per_page: int = 10,
                   search: Optional[str] = None,
                   status: Optional[PostStatus] = None,
                   author: Optional[int] = None,
                   parent: Optional[int] = None,
                   order: str = "desc",
                   orderby: str = "date",
                   ) -> Tuple[List[WPPage], int, int]:
        """List pages."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if status:
            params["status"] = wp_enum_or_raise(
                status, "status", _POST_STATUS)
        if author:
            params["author"] = wp_id_or_raise(author, "author")
        if parent is not None:
            params["parent"] = wp_optional_id_or_raise(
                parent, "parent") or 0

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/pages", params=params,
        )
        pages = [self._parse_page(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return pages, total, total_pages

    def get_page(self, page_id: int,
                 context: str = "view") -> WPPage:
        """Get a page by ID."""
        data = self._api_call(
            "GET", f"wp/v2/pages/{quote_segment(wp_id_or_raise(page_id))}",
            params={"context": wp_enum_or_raise(
                context, "context", _CONTEXT)},
        )
        return self._parse_page(data)

    def create_page(self, title: str,
                    content: str = "",
                    status: str = "draft",
                    excerpt: str = "",
                    parent_id: int = 0,
                    featured_media: Optional[int] = None,
                    menu_order: int = 0,
                    slug: Optional[str] = None,
                    template: str = "",
                    **kwargs: Any) -> WPPage:
        """Create a new page."""
        if isinstance(menu_order, bool) or not isinstance(
                menu_order, int) or not -100000 <= menu_order <= 100000:
            raise ValueError("invalid wordpress menu_order")
        payload: Dict[str, Any] = {
            "title": wp_text_or_raise(title, "title", 1000),
            "content": wp_optional_text_or_raise(
                content, "content", 1000000, multiline=True),
            "status": wp_enum_or_raise(status, "status",
                                       _POST_STATUS, "draft"),
            "excerpt": wp_optional_text_or_raise(
                excerpt, "excerpt", 100000, multiline=True),
            "parent": wp_optional_id_or_raise(
                parent_id, "parent") or 0,
            "menu_order": menu_order,
            "template": wp_optional_text_or_raise(
                template, "template", 200),
        }
        if featured_media is not None:
            payload["featured_media"] = wp_optional_id_or_raise(
                featured_media, "featured_media") or 0
        if slug:
            payload["slug"] = wp_optional_text_or_raise(
                slug, "slug", 200)
        payload.update(wp_kwargs_or_raise(
            kwargs, set(payload) | {"id", "author", "date",
                                    "modified", "link", "guid"}))

        data = self._api_call("POST", "wp/v2/pages", json_body=payload)
        return self._parse_page(data)

    def update_page(self, page_id: int, **kwargs: Any) -> WPPage:
        """Update a page."""
        data = self._api_call(
            "POST", f"wp/v2/pages/{quote_segment(wp_id_or_raise(page_id))}", json_body=_update_payload(kwargs, _POST_STATUS),
        )
        return self._parse_page(data)

    def delete_page(self, page_id: int, force: bool = False) -> bool:
        """Delete a page. Returns True on success."""
        return self._call_bool(
            "DELETE", f"wp/v2/pages/{quote_segment(wp_id_or_raise(page_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Media upload
    # ------------------------------------------------------------------

    def list_media(self,
                   page: int = 1,
                   per_page: int = 10,
                   search: Optional[str] = None,
                   media_type: Optional[str] = None,
                   mime_type: Optional[str] = None,
                   author: Optional[int] = None,
                   order: str = "desc",
                   orderby: str = "date",
                   ) -> Tuple[List[WPMedia], int, int]:
        """List media items."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if media_type:
            params["media_type"] = wp_optional_text_or_raise(
                media_type, "media_type", 500)
        if mime_type:
            params["mime_type"] = wp_optional_text_or_raise(
                mime_type, "mime_type", 500)
        if author:
            params["author"] = wp_id_or_raise(author, "author")

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/media", params=params,
        )
        media = [self._parse_media(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return media, total, total_pages

    def get_media(self, media_id: int,
                  context: str = "view") -> WPMedia:
        """Get a media item by ID."""
        data = self._api_call(
            "GET", f"wp/v2/media/{quote_segment(wp_id_or_raise(media_id))}",
            params={"context": wp_enum_or_raise(
                context, "context", _CONTEXT)},
        )
        return self._parse_media(data)

    def upload_media(self, filename: str,
                     file_content: bytes,
                     title: Optional[str] = None,
                     caption: str = "",
                     description: str = "",
                     alt_text: str = "",
                     post_id: Optional[int] = None
                     ) -> WPMedia:
        """
        Upload a media file.

        Args:
            filename: Name of the file.
            file_content: Raw file bytes.
            title: Attachment title (defaults to filename).
            caption: Media caption.
            description: Media description.
            alt_text: Alt text for images.
            post_id: Optional post ID to attach to.

        Returns:
            Created WPMedia object.
        """
        filename = wp_filename_or_raise(filename)
        file_content = wp_file_content_or_raise(file_content)
        title = wp_optional_text_or_raise(title, "title", 1000)
        caption = wp_optional_text_or_raise(
            caption, "caption", 100000, multiline=True)
        description = wp_optional_text_or_raise(
            description, "description", 100000, multiline=True)
        alt_text = wp_optional_text_or_raise(alt_text, "alt_text", 1000)
        url = f"{self.config.base_url}wp/v2/media"
        target_post = wp_optional_id_or_raise(post_id, "post")
        if target_post:
            url += f"?post={target_post}"

        fields = [
            MultipartField("file", file_content, filename=filename,
                           content_type="application/octet-stream"),
            MultipartField("title", title or filename),
        ]
        if caption:
            fields.append(MultipartField("caption", caption))
        if description:
            fields.append(MultipartField("description", description))
        if alt_text:
            fields.append(MultipartField("alt_text", alt_text))
        body, multipart_content_type = encode_multipart_form(fields)

        self._check_rate_limit()
        self._mark_request()

        token = self._get_auth_token()
        headers = {
            "Authorization": token,
            "Content-Type": multipart_content_type,
            "Content-Disposition": content_disposition_header(filename),
            "Accept": "application/json",
        }

        self._log_request("POST", url, headers, f"<{len(file_content)} bytes>")

        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=body, headers=headers, method="POST",
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response("POST", url, resp.status, resp_body)
                data = json.loads(resp_body)
                return self._parse_media(data)
        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            raise self._handle_error(
                f"Media upload failed: {e.code}",
                status_code=e.code,
                response_body=resp_body,
            )

    def update_media(self, media_id: int, **kwargs: Any) -> WPMedia:
        """Update media metadata."""
        data = self._api_call(
            "POST", f"wp/v2/media/{quote_segment(wp_id_or_raise(media_id))}", json_body=_update_payload(kwargs),
        )
        return self._parse_media(data)

    def delete_media(self, media_id: int, force: bool = True) -> bool:
        """Delete a media item. Returns True on success."""
        return self._call_bool(
            "DELETE", f"wp/v2/media/{quote_segment(wp_id_or_raise(media_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------

    def list_categories(self,
                        page: int = 1,
                        per_page: int = 10,
                        search: Optional[str] = None,
                        parent: Optional[int] = None,
                        order: str = "asc",
                        orderby: str = "name",
                        hide_empty: bool = False,
                        ) -> Tuple[List[WPCategory], int, int]:
        """List categories."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if parent is not None:
            params["parent"] = wp_optional_id_or_raise(
                parent, "parent") or 0
        if crm_bool_or_raise(hide_empty, "hide_empty"):
            params["hide_empty"] = "true"

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/categories", params=params,
        )
        cats = [self._parse_category(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return cats, total, total_pages

    def get_category(self, category_id: int) -> WPCategory:
        """Get a category by ID."""
        data = self._api_call("GET", f"wp/v2/categories/{quote_segment(wp_id_or_raise(category_id))}")
        return self._parse_category(data)

    def create_category(self, name: str,
                        description: str = "",
                        parent: int = 0,
                        slug: Optional[str] = None) -> WPCategory:
        """Create a new category."""
        payload: Dict[str, Any] = {
            "name": wp_text_or_raise(name, "name", 200),
            "description": wp_optional_text_or_raise(
                description, "description", 1000, multiline=True),
            "parent": wp_optional_id_or_raise(parent, "parent") or 0}
        if slug:
            payload["slug"] = wp_optional_text_or_raise(
                slug, "slug", 200)

        data = self._api_call("POST", "wp/v2/categories", json_body=payload)
        return self._parse_category(data)

    def update_category(self, category_id: int, **kwargs: Any) -> WPCategory:
        """Update a category."""
        data = self._api_call(
            "POST", f"wp/v2/categories/{quote_segment(wp_id_or_raise(category_id))}", json_body=_update_payload(kwargs),
        )
        return self._parse_category(data)

    def delete_category(self, category_id: int, force: bool = True) -> bool:
        """Delete a category. Returns True on success."""
        return self._call_bool(
            "DELETE", f"wp/v2/categories/{quote_segment(wp_id_or_raise(category_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Tags
    # ------------------------------------------------------------------

    def list_tags(self,
                  page: int = 1,
                  per_page: int = 10,
                  search: Optional[str] = None,
                  order: str = "asc",
                  orderby: str = "name",
                  hide_empty: bool = False,
                  ) -> Tuple[List[WPTag], int, int]:
        """List tags."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if crm_bool_or_raise(hide_empty, "hide_empty"):
            params["hide_empty"] = "true"

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/tags", params=params,
        )
        tags = [self._parse_tag(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return tags, total, total_pages

    def get_tag(self, tag_id: int) -> WPTag:
        """Get a tag by ID."""
        data = self._api_call("GET", f"wp/v2/tags/{quote_segment(wp_id_or_raise(tag_id))}")
        return self._parse_tag(data)

    def create_tag(self, name: str,
                   description: str = "",
                   slug: Optional[str] = None) -> WPTag:
        """Create a new tag."""
        payload: Dict[str, Any] = {
            "name": wp_text_or_raise(name, "name", 200),
            "description": wp_optional_text_or_raise(
                description, "description", 1000, multiline=True)}
        if slug:
            payload["slug"] = wp_optional_text_or_raise(
                slug, "slug", 200)

        data = self._api_call("POST", "wp/v2/tags", json_body=payload)
        return self._parse_tag(data)

    def update_tag(self, tag_id: int, **kwargs: Any) -> WPTag:
        """Update a tag."""
        data = self._api_call(
            "POST", f"wp/v2/tags/{quote_segment(wp_id_or_raise(tag_id))}", json_body=_update_payload(kwargs),
        )
        return self._parse_tag(data)

    def delete_tag(self, tag_id: int, force: bool = True) -> bool:
        """Delete a tag. Returns True on success."""
        return self._call_bool(
            "DELETE", f"wp/v2/tags/{quote_segment(wp_id_or_raise(tag_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def list_comments(self,
                      page: int = 1,
                      per_page: int = 10,
                      search: Optional[str] = None,
                      status: Optional[CommentStatus] = None,
                      post_id: Optional[int] = None,
                      author_email: Optional[str] = None,
                      type_: Optional[CommentType] = None,
                      order: str = "desc",
                      orderby: str = "date_gmt",
                      ) -> Tuple[List[WPComment], int, int]:
        """List comments."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if status:
            params["status"] = wp_enum_or_raise(
                status, "status", _COMMENT_STATUS)
        if post_id:
            params["post"] = wp_id_or_raise(post_id, "post")
        if author_email:
            params["author_email"] = wp_optional_text_or_raise(
                author_email, "author_email", 500)
        if type_:
            params["type"] = wp_enum_or_raise(
                type_, "type", ("comment", "pingback",
                                "trackback"))

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/comments", params=params,
        )
        comments = [self._parse_comment(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return comments, total, total_pages

    def get_comment(self, comment_id: int) -> WPComment:
        """Get a comment by ID."""
        data = self._api_call("GET", f"wp/v2/comments/{quote_segment(wp_id_or_raise(comment_id))}")
        return self._parse_comment(data)

    def create_comment(self, content: str,
                       post_id: int,
                       author_name: str = "",
                       author_email: str = "",
                       author_url: str = "",
                       parent: int = 0,
                       status: str = "pending") -> WPComment:
        """Create a new comment."""
        payload: Dict[str, Any] = {
            "content": wp_text_or_raise(
                content, "content", 100000, multiline=True),
            "post": wp_id_or_raise(post_id, "post"),
            "parent": wp_optional_id_or_raise(parent, "parent") or 0,
            "status": wp_enum_or_raise(status, "status",
                                       _COMMENT_STATUS, "pending"),
        }
        if author_name:
            payload["author_name"] = wp_optional_text_or_raise(
                author_name, "author_name", 200)
        if author_email:
            payload["author_email"] = crm_email_or_raise(author_email)
        if author_url:
            payload["author_url"] = wp_optional_url_or_raise(
                author_url, "author_url")

        data = self._api_call("POST", "wp/v2/comments", json_body=payload)
        return self._parse_comment(data)

    def update_comment(self, comment_id: int, **kwargs: Any) -> WPComment:
        """Update a comment."""
        data = self._api_call(
            "POST", f"wp/v2/comments/{quote_segment(wp_id_or_raise(comment_id))}", json_body=_update_payload(kwargs, _COMMENT_STATUS),
        )
        return self._parse_comment(data)

    def delete_comment(self, comment_id: int, force: bool = False) -> bool:
        """Delete a comment. Returns True on success."""
        return self._call_bool(
            "DELETE", f"wp/v2/comments/{quote_segment(wp_id_or_raise(comment_id))}",
            params=({"force": "true"} if crm_bool_or_raise(
                force, "force") else None),
        )

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------

    def list_users(self,
                   page: int = 1,
                   per_page: int = 10,
                   search: Optional[str] = None,
                   roles: Optional[List[str]] = None,
                   order: str = "asc",
                   orderby: str = "name",
                   ) -> Tuple[List[WPUser], int, int]:
        """List users."""
        params: Dict[str, Any] = _list_params(
            page, per_page, order, orderby)
        if search:
            params["search"] = wp_optional_text_or_raise(
                search, "search", 500)
        if roles:
            params["roles"] = ",".join(wp_roles_or_none(roles))

        data, headers = self._api_call_with_headers(
            "GET", "wp/v2/users", params=params,
        )
        users = [self._parse_user(r) for r in wp_rows(data)]
        total = wp_total_value(headers, "X-WP-Total")
        total_pages = wp_total_value(headers, "X-WP-TotalPages")
        return users, total, total_pages

    def get_user(self, user_id: int,
                 context: str = "view") -> WPUser:
        """Get a user by ID."""
        data = self._api_call(
            "GET", f"wp/v2/users/{quote_segment(wp_id_or_raise(user_id))}",
            params={"context": wp_enum_or_raise(
                context, "context", _CONTEXT)},
        )
        return self._parse_user(data)

    def get_current_user(self) -> WPUser:
        """Get the currently authenticated user."""
        data = self._api_call("GET", "wp/v2/users/me")
        return self._parse_user(data)

    def create_user(self, username: str,
                    email: str,
                    password: str,
                    first_name: str = "",
                    last_name: str = "",
                    nickname: str = "",
                    description: str = "",
                    roles: Optional[List[str]] = None) -> WPUser:
        """Create a new user."""
        payload: Dict[str, Any] = {
            "username": wp_text_or_raise(username, "username", 60),
            "email": crm_email_or_raise(email),
            "password": wp_text_or_raise(password, "password", 500),
            "first_name": wp_optional_text_or_raise(
                first_name, "first_name", 100),
            "last_name": wp_optional_text_or_raise(
                last_name, "last_name", 100),
            "nickname": wp_optional_text_or_raise(
                nickname, "nickname", 100),
            "description": wp_optional_text_or_raise(
                description, "description", 1000, multiline=True),
        }
        if roles:
            payload["roles"] = wp_roles_or_none(roles)

        data = self._api_call("POST", "wp/v2/users", json_body=payload)
        return self._parse_user(data)

    def update_user(self, user_id: int, **kwargs: Any) -> WPUser:
        """Update a user."""
        data = self._api_call(
            "POST", f"wp/v2/users/{quote_segment(wp_id_or_raise(user_id))}", json_body=_update_payload(kwargs),
        )
        return self._parse_user(data)

    def delete_user(self, user_id: int, reassign: int = 0) -> bool:
        """Delete a user. Returns True on success.

        wordpress-check: reassign 此前根本没发，内容归属
        静默丢失；现校验后随 force=true 一起发送。"""
        params: Dict[str, Any] = {"force": "true"}
        target = wp_optional_id_or_raise(reassign, "reassign")
        if target:
            params["reassign"] = target
        return self._call_bool(
            "DELETE", f"wp/v2/users/{quote_segment(wp_id_or_raise(user_id))}",
            params=params)

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    def _parse_post(self, data: Dict[str, Any]) -> WPPost:
        if not isinstance(data, dict):
            data = {}
        return WPPost(
            id=data.get("id", 0),
            title=rendered_text(data.get("title")),
            content=rendered_text(data.get("content")),
            excerpt=rendered_text(data.get("excerpt")),
            status=data.get("status", "draft"),
            post_type=data.get("type", "post"),
            slug=data.get("slug", ""),
            link=data.get("link", ""),
            author_id=data.get("author", 0),
            categories=data.get("categories", []) or [],
            tags=data.get("tags", []) or [],
            featured_media=data.get("featured_media", 0),
            format=data.get("format", "standard"),
            comment_status=data.get("comment_status", "open"),
            ping_status=data.get("ping_status", "open"),
            date_gmt=data.get("date_gmt", ""),
            modified_gmt=data.get("modified_gmt", ""),
            sticky=data.get("sticky", False),
            template=data.get("template", ""),
            extra=data,
        )

    def _parse_page(self, data: Dict[str, Any]) -> WPPage:
        if not isinstance(data, dict):
            data = {}
        return WPPage(
            id=data.get("id", 0),
            title=rendered_text(data.get("title")),
            content=rendered_text(data.get("content")),
            excerpt=rendered_text(data.get("excerpt")),
            status=data.get("status", "draft"),
            slug=data.get("slug", ""),
            link=data.get("link", ""),
            author_id=data.get("author", 0),
            parent_id=data.get("parent", 0),
            featured_media=data.get("featured_media", 0),
            menu_order=data.get("menu_order", 0),
            comment_status=data.get("comment_status", "open"),
            ping_status=data.get("ping_status", "open"),
            date_gmt=data.get("date_gmt", ""),
            modified_gmt=data.get("modified_gmt", ""),
            template=data.get("template", ""),
            extra=data,
        )

    def _parse_media(self, data: Dict[str, Any]) -> WPMedia:
        if not isinstance(data, dict):
            data = {}
        return WPMedia(
            id=data.get("id", 0),
            title=rendered_text(data.get("title")),
            source_url=data.get("source_url", ""),
            media_type=data.get("media_type", ""),
            mime_type=data.get("mime_type", ""),
            description=rendered_text(data.get("description")),
            caption=rendered_text(data.get("caption")),
            alt_text=data.get("alt_text", ""),
            author_id=data.get("author", 0),
            post_id=data.get("post", 0),
            slug=data.get("slug", ""),
            link=data.get("link", ""),
            date_gmt=data.get("date_gmt", ""),
            media_details=data.get("media_details", {}) or {},
            extra=data,
        )

    def _parse_category(self, data: Dict[str, Any]) -> WPCategory:
        if not isinstance(data, dict):
            data = {}
        return WPCategory(
            id=data.get("id", 0),
            name=data.get("name", ""),
            slug=data.get("slug", ""),
            description=data.get("description", ""),
            parent=data.get("parent", 0),
            count=data.get("count", 0),
            link=data.get("link", ""),
            taxonomy=data.get("taxonomy", "category"),
            extra=data,
        )

    def _parse_tag(self, data: Dict[str, Any]) -> WPTag:
        if not isinstance(data, dict):
            data = {}
        return WPTag(
            id=data.get("id", 0),
            name=data.get("name", ""),
            slug=data.get("slug", ""),
            description=data.get("description", ""),
            count=data.get("count", 0),
            link=data.get("link", ""),
            taxonomy=data.get("taxonomy", "post_tag"),
            extra=data,
        )

    def _parse_comment(self, data: Dict[str, Any]) -> WPComment:
        if not isinstance(data, dict):
            data = {}
        return WPComment(
            id=data.get("id", 0),
            content=rendered_text(data.get("content")),
            post_id=data.get("post", 0),
            author_name=data.get("author_name", ""),
            author_email=data.get("author_email", ""),
            author_url=data.get("author_url", ""),
            author_ip=data.get("author_ip", ""),
            status=data.get("status", "pending"),
            type_=data.get("type", "comment"),
            parent=data.get("parent", 0),
            author_avatar_urls=data.get("author_avatar_urls", {}) or {},
            date_gmt=data.get("date_gmt", ""),
            link=data.get("link", ""),
            extra=data,
        )

    def _parse_user(self, data: Dict[str, Any]) -> WPUser:
        if not isinstance(data, dict):
            data = {}
        return WPUser(
            id=data.get("id", 0),
            username=data.get("username", ""),
            name=data.get("name", ""),
            email=data.get("email", ""),
            url=data.get("url", ""),
            description=data.get("description", ""),
            link=data.get("link", ""),
            slug=data.get("slug", ""),
            roles=data.get("roles", []) or [],
            registered_date=data.get("registered_date", ""),
            avatar_urls=data.get("avatar_urls", {}) or {},
            extra=data,
        )

    # ------------------------------------------------------------------
    # Internal API helpers
    # ------------------------------------------------------------------

    def _get_auth_token(self) -> str:
        """Get the Authorization header value."""
        if self.config.auth_type == AuthType.BASIC_AUTH:
            username = self.config.username or ""
            password = self.config.password or ""
            credentials = f"{username}:{password}".encode("utf-8")
            encoded = base64.b64encode(credentials).decode("utf-8")
            return f"Basic {encoded}"
        elif self.config.auth_type == AuthType.BEARER_TOKEN:
            token = self.config.access_token or self.config.api_key or ""
            return f"Bearer {token}"
        elif self.config.auth_type == AuthType.API_KEY and self.config.api_key:
            return f"Bearer {self.config.api_key}"
        return ""

    def _api_call_with_headers(self, method: str, path: str,
                               params: Optional[Dict[str, Any]] = None,
                               json_body: Optional[Dict[str, Any]] = None
                               ) -> Tuple[Any, Dict[str, str]]:
        """Make API call and return (data, headers)."""
        if params is not None and not isinstance(params, dict):
            raise ValueError("invalid wordpress params")
        if json_body is not None and not isinstance(json_body, dict):
            raise ValueError("invalid wordpress json_body")
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        headers = {
            "Authorization": self._get_auth_token(),
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }

        body_str = json.dumps(json_body) if json_body else ""
        self._log_request(method, url, headers, body_str or params)

        try:
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"

            data = body_str.encode("utf-8") if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method,
            )

            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(method, url, resp.status, resp_body)

                resp_headers = {k: v for k, v in resp.headers.items()}
                if resp.status == 204:
                    return {}, resp_headers
                if not resp_body:
                    return {}, resp_headers
                return json.loads(resp_body), resp_headers

        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)

            if e.code == 429:
                retry_after = crm_retry_after(
                    e.headers.get("Retry-After"), 1.0)
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"WordPress rate limited, retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name,
                )

            if e.code in (401, 403):
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    f"Authentication failed (HTTP {e.code})",
                    status_code=e.code,
                    response_body=resp_body,
                )

            raise self._handle_error(
                f"WordPress API error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=resp_body,
            )

    def _api_call(self, method: str, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  json_body: Optional[Dict[str, Any]] = None,
                  _retry_count: int = 0) -> Any:
        """Make a WordPress API call with retry."""
        data, _ = self._call_with_rate_limit_retry(
            lambda: self._api_call_with_headers(method, path, params, json_body),
            _retry_count,
        )
        return data
