"""
Medium Integration Adapter for Jarvis AI OS.

Provides integration with Medium API for publishing posts, retrieving user info,
managing publications, uploading images, and post formatting.
"""

from __future__ import annotations

import json
import os
import stat
import time
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Dict, List, Optional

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
from src.common.checksum_value import judged_md5_hex
from src.common.path_quote import quote_segment
from src.common.publish_value import (
    pub_base_url_or_raise, pub_count, pub_data_dict,
    pub_data_list, pub_epoch_ms, pub_content_type, pub_extra,
    pub_id, pub_id_or_raise, pub_image_bytes, pub_image_path,
    pub_errors_present, pub_number, pub_retry_after,
    pub_strict_json, pub_tags,
    pub_tags_or_raise, pub_text, pub_text_or_raise,
    pub_token_value, pub_url, pub_username_or_raise,
    pub_username_value, MAX_IMAGE_BYTES,
)

_USER_FIELDS = ("id", "username", "name", "url", "imageUrl")
_PUB_FIELDS = ("id", "name", "description", "url", "imageUrl")
_POST_FIELDS = ("id", "title", "url", "authorId", "publishedAt",
                "readingTime", "wordCount", "publishStatus",
                "contentFormat", "license", "canonicalUrl")


class MediumPostFormat(str, Enum):
    """Post content format types."""
    HTML = "html"
    MARKDOWN = "markdown"
    PLAIN = "plain"


class MediumPublishStatus(str, Enum):
    """Post publish status."""
    DRAFT = "draft"
    UNLISTED = "unlisted"
    PUBLIC = "public"


class MediumLicense(str, Enum):
    """Post license types."""
    ALL_RIGHTS_RESERVED = "all-rights-reserved"
    CC_40_BY = "cc-40-by"
    CC_40_BY_SA = "cc-40-by-sa"
    CC_40_BY_ND = "cc-40-by-nd"
    CC_40_BY_NC = "cc-40-by-nc"
    CC_40_BY_NC_SA = "cc-40-by-nc-sa"
    CC_40_BY_NC_ND = "cc-40-by-nc-nd"
    PUBLIC_DOMAIN = "public-domain"


@dataclass
class MediumUser:
    """Represents a Medium user."""
    id: str
    username: str
    name: str
    url: str = ""
    image_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MediumPublication:
    """Represents a Medium publication."""
    id: str
    name: str
    description: str = ""
    url: str = ""
    image_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MediumPost:
    """Represents a Medium post to create or retrieve."""
    title: str
    content: str = ""
    content_format: MediumPostFormat = MediumPostFormat.MARKDOWN
    tags: List[str] = field(default_factory=list)
    canonical_url: str = ""
    publish_status: MediumPublishStatus = MediumPublishStatus.PUBLIC
    license: MediumLicense = MediumLicense.ALL_RIGHTS_RESERVED
    notify_followers: bool = True
    id: str = ""
    url: str = ""
    author_id: str = ""
    published_at: Optional[int] = None
    reading_time: float = 0.0
    word_count: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MediumUploadedImage:
    """Represents an uploaded image on Medium."""
    url: str
    md5: str = ""

    def __post_init__(self):
        # 垃圾 url/md5 不骑行：容器/控制字符 url 归空，
        # md5 只认真 32hex（checksum_value 唯一权威）。
        # 只认 http(s) 真链接：javascript:/data: 绝不骑行，
        # evil str 子类钩子不跑（medium-check）。
        self.url = pub_url(self.url) if type(self.url) is str else ""
        self.md5 = judged_md5_hex(self.md5) or ""


class MediumAdapter(BaseIntegrationAdapter):
    """
    Medium integration adapter for Jarvis AI OS.

    Supports:
    - Publishing posts to user profile or publications
    - Getting user information
    - Listing user publications
    - Getting post details
    - Uploading images
    - Post formatting (Markdown/HTML)
    - Publication management
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the Medium adapter.

        Args:
            config: Integration configuration. Must have access_token set
                    for the Medium integration token.
        """
        if type(config) is not IntegrationConfig:
            raise ValueError("invalid publish config")
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        # 官方主机锁（medium-check-b）：evil/http/metadata
        # base 此前照收、Bearer 照发任意主机。
        config.base_url = pub_base_url_or_raise(config.base_url)
        super().__init__(config)
        self._user: Optional[MediumUser] = None
        self._publications: List[MediumPublication] = []
        self._cached_posts: Dict[str, MediumPost] = BoundedTtlDict()

    # ------------------------------------------------------------------
    # Base interface implementation
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """
        Establish connection to Medium API and validate credentials.

        Returns:
            True if connection successful.

        Raises:
            AuthenticationError: If token is invalid.
        """
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Medium API...")

        try:
            result = self._api_call("me")
            user_data = pub_data_dict(result)
            user = self._parse_user(user_data)
            if not user.id or not user.username:
                # 容器/垃圾身份绝不读已连接（publish-check）。
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: invalid Medium identity")
            self._user = user
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Medium as @%s (%s)",
                self._user.username, self._user.name,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {type(e).__name__}")

    _disconnect_label = 'Medium'
    _disconnect_resets = {"_user": None, "_publications": list, "_cached_posts": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        """
        Get current adapter status.

        Returns:
            IntegrationStatus with Medium-specific extra info.
        """
        user = self._user if type(self._user) is MediumUser else None
        return self._build_status({
            "username": pub_text(user.username, 256) if user else None,
            "user_id": pub_id(user.id) if user else None,
            "publications_count": (len(self._publications)
                                   if type(self._publications) is list
                                   else 0),
            "cached_posts": (len(self._cached_posts)
                             if type(self._cached_posts) in
                             (dict, BoundedTtlDict) else 0),
        })

    _probe_args = ('me',)
    _probe_key = 'data'

    # ------------------------------------------------------------------
    # User info
    # ------------------------------------------------------------------

    def get_user(self) -> Optional[MediumUser]:
        """
        Get the authenticated user information.

        Returns:
            MediumUser object, or None if not connected.
        """
        # 返回副本：调用方改 username 绝不毒化内部身份。
        if type(self._user) is not MediumUser:
            return None
        return replace(self._user, extra=dict(self._user.extra)
                       if type(self._user.extra) is dict else {})

    def get_user_by_username(self, username: str) -> MediumUser:
        """
        Get user information by username.

        Args:
            username: Medium username (without @).

        Returns:
            MediumUser object.
        """
        judged = pub_username_or_raise(username)
        result = self._api_call(
            f"users/@{quote_segment(judged)}")
        user = self._parse_user(pub_data_dict(result))
        # 错身份应答绝不骑行（publish-check-b：查 alice 回 bob）。
        if not user.id or user.username.casefold() != judged.casefold():
            raise self._handle_error("Medium user not found")
        return user

    @staticmethod
    def _parse_user(user_data: Dict[str, Any]) -> MediumUser:
        return MediumUser(
            id=pub_id(user_data.get("id")),
            username=pub_username_value(user_data.get("username")),
            name=pub_text(user_data.get("name"), 512),
            url=pub_url(user_data.get("url")),
            image_url=pub_url(user_data.get("imageUrl")),
            extra=pub_extra(user_data, _USER_FIELDS),
        )

    @staticmethod
    def _parse_publication(p: Any) -> Optional[MediumPublication]:
        if type(p) is not dict:
            return None
        pub = MediumPublication(
            id=pub_id(p.get("id")),
            name=pub_text(p.get("name"), 512),
            description=pub_text(p.get("description"), 5000),
            url=pub_url(p.get("url")),
            image_url=pub_url(p.get("imageUrl")),
            extra=pub_extra(p, _PUB_FIELDS),
        )
        return pub if pub.id else None

    # ------------------------------------------------------------------
    # Publications
    # ------------------------------------------------------------------

    def list_user_publications(self,
                               user_id: Optional[str] = None
                               ) -> List[MediumPublication]:
        """
        List publications for a user.

        Args:
            user_id: User ID. Defaults to authenticated user.

        Returns:
            List of MediumPublication objects.
        """
        uid = self._judged_uid(user_id)
        result = self._api_call(f"users/{quote_segment(uid)}/publications")
        if pub_errors_present(result):
            raise self._handle_error("Medium publications failed")
        publications = []
        seen = set()
        for row in pub_data_list(result):
            pub = self._parse_publication(row)
            if pub is not None and pub.id not in seen:
                seen.add(pub.id)
                publications.append(pub)
                if len(publications) >= 10000:
                    break

        if user_id is None or uid == pub_id(
                self._user.id if type(self._user) is MediumUser else ""):
            self._publications = [
                replace(pub, extra=dict(pub.extra))
                for pub in publications]

        return [replace(pub, extra=dict(pub.extra))
                for pub in publications]

    def get_publication(self, publication_id: str) -> MediumPublication:
        """
        Get a specific publication by ID.

        Args:
            publication_id: Publication ID.

        Returns:
            MediumPublication object.
        """
        pid = pub_id_or_raise(publication_id)
        result = self._api_call(
            f"publications/{quote_segment(pid)}")
        pub = self._parse_publication(pub_data_dict(result))
        if pub is None or pub.id != pid:
            raise self._handle_error("Medium publication not found")
        return pub

    def list_publication_contributors(self, publication_id: str
                                      ) -> List[Dict[str, Any]]:
        """
        List contributors for a publication.

        Args:
            publication_id: Publication ID.

        Returns:
            List of contributor data.
        """
        result = self._api_call(
            f"publications/{quote_segment(pub_id_or_raise(publication_id))}"
            "/contributors"
        )
        if pub_errors_present(result):
            raise self._handle_error("Medium contributors failed")
        rows = []
        seen = set()
        for row in pub_data_list(result):
            clean = pub_extra(
                row, ("id", "name", "username", "url", "imageUrl"))
            if clean.get("id") and clean["id"] not in seen:
                seen.add(clean["id"])
                rows.append(clean)
                if len(rows) >= 10000:
                    break
        return rows

    def _judged_uid(self, user_id: Optional[str]) -> str:
        if user_id is not None:
            return pub_id_or_raise(user_id, "user id")
        uid = pub_id(self._user.id
                     if type(self._user) is MediumUser else "")
        if not uid:
            raise self._handle_error("User ID is required")
        return uid

    # ------------------------------------------------------------------
    # Posts
    # ------------------------------------------------------------------

    def create_post(self, post: MediumPost,
                    user_id: Optional[str] = None) -> MediumPost:
        """
        Create a new post under a user's profile.

        Args:
            post: Post data to create.
            user_id: User ID. Defaults to authenticated user.

        Returns:
            Created MediumPost with ID and URL populated.
        """
        uid = self._judged_uid(user_id)
        payload = self._build_post_payload(post)
        result = self._api_call(
            f"users/{quote_segment(uid)}/posts",
            data=payload,
            http_method="POST",
        )
        post_data = pub_data_dict(result)
        created_post = self._parse_post_response(post_data)
        if not created_post.id:
            raise self._handle_error(
                "Medium create failed: invalid post identity")
        if type(self._cached_posts) in (dict, BoundedTtlDict):
            self._cached_posts[created_post.id] = \
                self._copy_post(created_post)
        return created_post

    def create_post_in_publication(self, post: MediumPost,
                                   publication_id: str) -> MediumPost:
        """
        Create a new post under a publication.

        Args:
            post: Post data to create.
            publication_id: Publication ID.

        Returns:
            Created MediumPost with ID and URL populated.
        """
        payload = self._build_post_payload(post)
        result = self._api_call(
            f"publications/{quote_segment(pub_id_or_raise(publication_id))}/posts",
            data=payload,
            http_method="POST",
        )
        post_data = pub_data_dict(result)
        created_post = self._parse_post_response(post_data)
        if not created_post.id:
            raise self._handle_error(
                "Medium create failed: invalid post identity")
        if type(self._cached_posts) in (dict, BoundedTtlDict):
            self._cached_posts[created_post.id] = \
                self._copy_post(created_post)
        return created_post

    def get_post(self, post_id: str) -> MediumPost:
        """
        Get post details by ID.

        Args:
            post_id: Post ID.

        Returns:
            MediumPost object with details.
        """
        pid = pub_id_or_raise(post_id)
        if type(self._cached_posts) in (dict, BoundedTtlDict):
            cached = self._cached_posts.get(pid)
            if type(cached) is MediumPost and cached.id == pid:
                return self._copy_post(cached)
        result = self._api_call(f"posts/{quote_segment(pid)}")
        post = self._parse_post_response(pub_data_dict(result))
        # 空/错 id 应答绝不假成功、绝不毒化缓存（此前
        # OTHER 顶替 p1 后真帖永远读不到）。
        if post.id != pid:
            raise self._handle_error("Medium post not found")
        if type(self._cached_posts) in (dict, BoundedTtlDict):
            self._cached_posts[pid] = self._copy_post(post)
        return post

    @staticmethod
    def _copy_post(post: MediumPost) -> MediumPost:
        # 返回/缓存副本：调用方改字段绝不毒化缓存
        # （publish-check-b，get_user 副本口径同面）。
        return replace(post, tags=list(post.tags)
                       if type(post.tags) is list else [],
                       extra=dict(post.extra)
                       if type(post.extra) is dict else {})

    def _build_post_payload(self, post: MediumPost) -> Dict[str, Any]:
        """
        Build the payload for creating a post.

        Args:
            post: MediumPost data.

        Returns:
            Dictionary payload for the API.
        """
        # 写面判定（publish-check）：垃圾形状发送前拒绝，
        # 绝不把容器标题/裸串 tags/字符串开关照发。
        if type(post) is not MediumPost \
                or type(post.content_format) is not MediumPostFormat \
                or type(post.publish_status) is not MediumPublishStatus \
                or type(post.license) is not MediumLicense \
                or type(post.notify_followers) is not bool:
            raise ValueError("invalid publish post shape")
        payload: Dict[str, Any] = {
            "title": pub_text_or_raise(post.title, "title", 1000),
            "content": pub_text_or_raise(
                post.content, "content", 1000000),
            "contentFormat": post.content_format.value,
            "publishStatus": post.publish_status.value,
            "license": post.license.value,
            "notifyFollowers": post.notify_followers,
        }
        tags = pub_tags_or_raise(post.tags)
        if tags:
            payload["tags"] = tags
        if post.canonical_url:
            canonical = pub_url(post.canonical_url)
            if not canonical:
                raise ValueError("invalid publish canonical url")
            payload["canonicalUrl"] = canonical
        return payload

    def _parse_post_response(self, data: Dict[str, Any]) -> MediumPost:
        """
        Parse a post response into a MediumPost object.

        Args:
            data: Raw API response data.

        Returns:
            MediumPost object.
        """
        # 读面清洗（publish-check）：垃圾不崩、不骑行；
        # 未知发布状态读草稿，绝不冒充已公开。
        if type(data) is not dict:
            data = {}
        fmt = data.get("contentFormat")
        status = data.get("publishStatus")
        lic = data.get("license")
        return MediumPost(
            title=pub_text(data.get("title"), 1000),
            content=pub_text(data.get("content"), 1000000),
            content_format=(MediumPostFormat(fmt)
                            if type(fmt) is str and fmt in
                            ("html", "markdown", "plain")
                            else MediumPostFormat.MARKDOWN),
            tags=pub_tags(data.get("tags")),
            canonical_url=pub_url(data.get("canonicalUrl")),
            publish_status=(MediumPublishStatus(status)
                            if type(status) is str and status in
                            ("draft", "unlisted", "public")
                            else MediumPublishStatus.DRAFT),
            license=(MediumLicense(lic) if type(lic) is str
                     and lic in {m.value for m in MediumLicense}
                     else MediumLicense.ALL_RIGHTS_RESERVED),
            id=pub_id(data.get("id")),
            url=pub_url(data.get("url")),
            author_id=pub_id(data.get("authorId")),
            published_at=pub_epoch_ms(data.get("publishedAt")),
            reading_time=pub_number(data.get("readingTime")),
            word_count=pub_count(data.get("wordCount")),
            extra=pub_extra(data, _POST_FIELDS),
        )

    def _judged_headers(self, content_type: str) -> Dict[str, str]:
        # 缺凭据先走统一预检人话报错（shelf S3-3），再复判
        # base/token：构造后篡改 evil 主机或 CRLF token
        # 绝不发送（medium-check-b）。
        self._validate_credentials()
        self.config.base_url = pub_base_url_or_raise(
            self.config.base_url)
        token = pub_token_value(self.config.access_token) \
            or pub_token_value(self.config.api_key)
        if not token:
            raise ValueError("invalid publish token")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "Accept": "application/json",
        }

    # ------------------------------------------------------------------
    # Image upload
    # ------------------------------------------------------------------

    def upload_image(self, image_data: bytes,
                     content_type: str = "image/png"
                     ) -> MediumUploadedImage:
        """
        Upload an image to Medium for use in posts.

        Args:
            image_data: Raw image bytes.
            content_type: MIME type of the image.

        Returns:
            MediumUploadedImage with URL and MD5.
        """
        content_type = pub_content_type(content_type)
        image_data = pub_image_bytes(image_data, content_type)
        headers = self._judged_headers(content_type)
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url("images")

        self._log_request("POST", url, headers, f"<binary {len(image_data)} bytes>")

        try:
            import urllib.request

            req = urllib.request.Request(
                url,
                data=image_data,
                headers=headers,
                method="POST",
            )

            with credential_safe_urlopen(
                req, timeout=self.config.timeout
            ) as response:
                raw_body = response.read(1024 * 1024)
                self._log_response(
                    "POST", url, response.status,
                    raw_body.decode("utf-8", errors="replace"))
                result = pub_strict_json(raw_body)

                if type(result) is not dict \
                        or type(result.get("data")) is not dict:
                    raise self._handle_error(
                        "Image upload failed",
                        status_code=response.status)

                img_data = result["data"]
                uploaded = MediumUploadedImage(
                    url=img_data.get("url", ""),
                    md5=img_data.get("md5", ""),
                )
                if not uploaded.url:
                    raise self._handle_error(
                        "Image upload failed: invalid image url",
                        status_code=response.status)
                return uploaded

        except IntegrationError:
            raise
        except Exception as e:
            raise self._handle_error(
                f"Image upload error: {type(e).__name__}")

    def upload_image_from_file(self, file_path: str,
                               content_type: str = "image/png"
                               ) -> MediumUploadedImage:
        """
        Upload an image from a local file path.

        Args:
            file_path: Path to the image file.
            content_type: MIME type of the image.

        Returns:
            MediumUploadedImage with URL and MD5.
        """
        path = pub_image_path(file_path)
        # 只认普通文件：目录崩/FIFO 永久挂死此前照开。
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("invalid publish image path")
            chunks = []
            remaining = MAX_IMAGE_BYTES + 1
            while remaining > 0:
                chunk = os.read(fd, min(1024 * 1024, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            image_data = b"".join(chunks)
        finally:
            os.close(fd)
        return self.upload_image(pub_image_bytes(image_data),
                                 content_type)

    # ------------------------------------------------------------------
    # Post formatting helpers
    # ------------------------------------------------------------------

    @staticmethod
    def format_markdown_post(title: str, body: str,
                             tags: Optional[List[str]] = None
                             ) -> MediumPost:
        """
        Helper to create a Markdown-formatted post.

        Args:
            title: Post title.
            body: Markdown body content.
            tags: Optional list of tags.

        Returns:
            MediumPost configured for Markdown.
        """
        return MediumPost(
            title=pub_text_or_raise(title, "title", 1000),
            content=pub_text_or_raise(body, "content", 1000000),
            content_format=MediumPostFormat.MARKDOWN,
            tags=pub_tags_or_raise(tags) if tags is not None else [],
        )

    @staticmethod
    def format_html_post(title: str, body: str,
                         tags: Optional[List[str]] = None
                         ) -> MediumPost:
        """
        Helper to create an HTML-formatted post.

        Args:
            title: Post title.
            body: HTML body content.
            tags: Optional list of tags.

        Returns:
            MediumPost configured for HTML.
        """
        return MediumPost(
            title=pub_text_or_raise(title, "title", 1000),
            content=pub_text_or_raise(body, "content", 1000000),
            content_format=MediumPostFormat.HTML,
            tags=pub_tags_or_raise(tags) if tags is not None else [],
        )

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        """
        Make a Medium API call.

        Args:
            path: API endpoint path.
            data: Request body data for POST/PUT.
            http_method: HTTP method to use.

        Returns:
            Parsed JSON response.

        Raises:
            IntegrationError: On API errors.
            RateLimitError: On rate limit exceeded.
        """
        if type(http_method) is not str or http_method not in (
                "GET", "POST", "PUT", "DELETE"):
            raise ValueError("invalid publish http method")
        if data is not None and type(data) is not dict:
            raise ValueError("invalid publish request data")
        headers = self._judged_headers(
            "application/json; charset=utf-8")
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        body = json.dumps(data, allow_nan=False) if data else None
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
                raw_body = response.read(16 * 1024 * 1024)
                self._log_response(
                    http_method, url, response.status,
                    raw_body.decode("utf-8", errors="replace"))
                result = pub_strict_json(raw_body)
                if type(result) is not dict:
                    raise ValueError("invalid publish response")
                return result

        except urllib.error.HTTPError as e:
            # 错误只报码：reason/body 的 secret 绝不骑行。
            try:
                e.read(65536)
            except Exception:
                pass
            self._log_response(http_method, url, e.code, "")
            if e.code == 429:
                self._rate_limit_hits += 1
                retry = None
                try:
                    retry = e.headers.get("Retry-After")
                except Exception:
                    retry = None
                raise RateLimitError(
                    "Rate limited by Medium",
                    retry_after=pub_retry_after(retry),
                    adapter_name=self.config.name,
                )
            if e.code == 401:
                raise self._handle_error(
                    "Authentication failed: invalid Medium token",
                    status_code=401)
            raise self._handle_error(
                f"HTTP error {e.code}", status_code=e.code)
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request error: {type(e).__name__}")

    def __repr__(self) -> str:
        user = self._user if type(self._user) is MediumUser else None
        status = self._status.value if type(
            self._status) is ConnectionStatus else "error"
        name = pub_text(getattr(self.config, "name", ""), 100)
        return (
            f"<MediumAdapter name={name} "
            f"status={status} "
            f"user=@{pub_username_value(user.username) if user else 'unknown'}>"
        )
