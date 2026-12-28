"""
Figma Integration Adapter for Jarvis AI OS.

Provides integration with Figma API for accessing file data, images, comments,
team projects, component/style libraries, and webhooks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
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
from src.common.path_quote import quote_segment
from src.common.page_value import page_cursor_or_raise, per_page_or_raise
from src.common.atomic_value import strict_json_loads
from src.common.figma_value import (
    crm_retry_after, figma_base_url_or_raise,
    figma_body_or_raise, figma_bool_param, figma_count_value,
    figma_depth_or_raise, figma_dict_value,
    figma_endpoint_or_raise, figma_error_envelope,
    figma_extra_clean, figma_geometry_or_raise,
    figma_id_list_or_raise, figma_id_or_raise,
    figma_id_value, figma_image_map_value, figma_int_value,
    figma_meta_or_raise, figma_nodes_value,
    figma_optional_id_or_raise, figma_params_or_raise,
    figma_rows, figma_scale_or_raise, figma_text_or_raise,
    figma_text_value, figma_timestamp_fresh, figma_url_value,
    figma_webhook_endpoint_value,
)
from src.common.integration_value import (
    config_int_or_default, credential_or_none,
)

_MAX_RESPONSE = 16 * 1024 * 1024


class FigmaNodeType(str, Enum):
    """Figma node types."""
    DOCUMENT = "DOCUMENT"
    CANVAS = "CANVAS"
    FRAME = "FRAME"
    GROUP = "GROUP"
    COMPONENT = "COMPONENT"
    COMPONENT_SET = "COMPONENT_SET"
    INSTANCE = "INSTANCE"
    RECTANGLE = "RECTANGLE"
    TEXT = "TEXT"
    VECTOR = "VECTOR"
    BOOLEAN_OPERATION = "BOOLEAN_OPERATION"
    STAR = "STAR"
    LINE = "LINE"
    ELLIPSE = "ELLIPSE"
    REGULAR_POLYGON = "REGULAR_POLYGON"
    SLICE = "SLICE"
    SLIC = "SLICE"  # 旧拼写别名（figma-check）
    SECTION = "SECTION"


class FigmaImageFormat(str, Enum):
    """Image export formats."""
    PNG = "png"
    JPG = "jpg"
    SVG = "svg"
    PDF = "pdf"


class FigmaWebhookEvent(str, Enum):
    """Figma webhook event types."""
    FILE_UPDATE = "FILE_UPDATE"
    FILE_COMMENT = "FILE_COMMENT"
    FILE_VERSION_UPDATE = "FILE_VERSION_UPDATE"
    LIBRARY_PUBLISH = "LIBRARY_PUBLISH"


@dataclass
class FigmaFile:
    """Represents a Figma file."""
    key: str
    name: str = ""
    last_modified: str = ""
    thumbnail_url: str = ""
    nodes: Dict[str, Any] = field(default_factory=dict)
    schema_version: int = 0
    role: str = ""
    editor_type: str = ""
    link_access: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaComment:
    """Represents a Figma comment."""
    id: str
    file_key: str
    body_text: str
    user_id: str = ""
    user_handle: str = ""
    user_img_url: str = ""
    created_at: str = ""
    resolved_at: str = ""
    order_id: str = ""
    parent_id: str = ""
    client_meta: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaProject:
    """Represents a Figma project."""
    id: str
    name: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaTeam:
    """Represents a Figma team."""
    id: str
    name: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaComponent:
    """Represents a Figma component."""
    key: str
    file_key: str = ""
    node_id: str = ""
    thumbnail_url: str = ""
    name: str = ""
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    user: Dict[str, Any] = field(default_factory=dict)
    containing_frame: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaStyle:
    """Represents a Figma style."""
    key: str
    file_key: str = ""
    node_id: str = ""
    style_type: str = ""
    name: str = ""
    description: str = ""
    thumbnail_url: str = ""
    user: Dict[str, Any] = field(default_factory=dict)
    updated_at: str = ""
    created_at: str = ""
    sort_position: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaWebhook:
    """Represents a Figma webhook."""
    id: str
    team_id: str
    event_type: FigmaWebhookEvent
    endpoint: str
    passcode: str = ""
    status: str = ""
    description: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


class FigmaAdapter(BaseIntegrationAdapter):
    """
    Figma integration adapter for Jarvis AI OS.

    Supports:
    - Getting file data and nodes
    - Getting file images (PNG, JPG, SVG, PDF exports)
    - Getting and posting comments
    - Getting team projects
    - Getting project files
    - Component and style libraries
    - Webhook management and verification
    """

    _repr_extras = (('user', '_handle'),)

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the Figma adapter.

        Args:
            config: Integration configuration. Must have access_token set
                    for the Figma personal access token.
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        # figma-check：任意 base_url 此前照收，token 发任意主机。
        config.base_url = figma_base_url_or_raise(config.base_url)
        super().__init__(config)
        self._user_id: Optional[str] = None
        self._handle: Optional[str] = None
        self._team_id: Optional[str] = None
        self._cached_files: Dict[str, FigmaFile] = BoundedTtlDict()
        self._webhook_endpoints: List[FigmaWebhook] = []

    # ------------------------------------------------------------------
    # Base interface implementation
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """
        Establish connection to Figma API and validate credentials.

        Returns:
            True if connection successful.

        Raises:
            AuthenticationError: If token is invalid.
        """
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Figma API...")

        try:
            result = self._api_call("me")
            user_id = figma_id_value(
                result.get("id") if isinstance(result, dict) else None)
            if not user_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: invalid response")
            self._user_id = user_id
            self._handle = figma_text_value(result.get("handle"), 255)
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Figma as %s (id: %s)",
                self._handle, self._user_id,
            )
            return True
        except IntegrationError:
            if self._status is ConnectionStatus.CONNECTING:
                self._status = ConnectionStatus.ERROR
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(
                f"Connection error: {type(e).__name__}")

    _disconnect_label = 'Figma'
    _disconnect_resets = {"_user_id": None, "_handle": None, "_team_id": None, "_cached_files": BoundedTtlDict, "_webhook_endpoints": list, "_session": None}

    def get_status(self) -> IntegrationStatus:
        """
        Get current adapter status.

        Returns:
            IntegrationStatus with Figma-specific extra info.
        """
        # figma-check：篡改状态容器此前骑行、字符串读假计数。
        return self._build_status({
            "user_handle": figma_text_value(
                getattr(self, "_handle", None), 255) or None,
            "user_id": figma_id_value(
                getattr(self, "_user_id", None)) or None,
            "team_id": figma_id_value(
                getattr(self, "_team_id", None)) or None,
            "cached_files": figma_count_value(
                getattr(self, "_cached_files", None)),
            "webhooks": figma_count_value(
                getattr(self, "_webhook_endpoints", None)),
        })

    _probe_args = ('me',)
    _probe_key = 'id'

    # ------------------------------------------------------------------
    # File data
    # ------------------------------------------------------------------

    def get_file(self, file_key: str,
                 version: Optional[str] = None,
                 ids: Optional[str] = None,
                 depth: Optional[int] = None,
                 geometry: str = "paths",
                 plugin_data: bool = False,
                 branch_data: bool = False) -> FigmaFile:
        """
        Get the document structure of a Figma file.

        Args:
            file_key: File key (from the URL).
            version: Specific version ID.
            ids: Comma-separated list of node IDs to include.
            depth: How many levels of children to include.
            geometry: Geometry export format (paths, outline, or paths+outline).
            plugin_data: Whether to include plugin data.
            branch_data: Whether to include branch data.

        Returns:
            FigmaFile with document structure.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        params: Dict[str, Any] = {
            "geometry": figma_geometry_or_raise(geometry),
            "plugin_data": figma_bool_param(plugin_data, "plugin_data"),
            "branch_data": figma_bool_param(branch_data, "branch_data"),
        }
        judged_version = figma_optional_id_or_raise(version, "version")
        if judged_version:
            params["version"] = judged_version
        if ids is not None:
            params["ids"] = ",".join(
                figma_id_list_or_raise(ids, "ids"))
        judged_depth = figma_depth_or_raise(depth)
        if judged_depth is not None:
            params["depth"] = judged_depth

        result = self._api_call(
            f"files/{quote_segment(judged_key)}", params=params)
        if not isinstance(result, dict):
            result = {}
        fig_file = FigmaFile(
            key=judged_key,
            name=figma_text_value(result.get("name")),
            last_modified=figma_text_value(
                result.get("lastModified"), 64),
            thumbnail_url=figma_url_value(
                result.get("thumbnailUrl")),
            nodes=figma_nodes_value(result.get("nodes")),
            schema_version=figma_int_value(
                result.get("schemaVersion")),
            role=figma_text_value(result.get("role"), 255),
            editor_type=figma_text_value(
                result.get("editorType"), 255),
            link_access=figma_text_value(
                result.get("linkAccess"), 255),
            extra=figma_extra_clean(result),
        )
        # figma-check-b: a tampered cache crashed get_file on
        # item assignment; recreate the bounded cache instead.
        if type(getattr(self, "_cached_files", None)) is not dict \
                and not isinstance(
                    getattr(self, "_cached_files", None),
                    BoundedTtlDict):
            self._cached_files = BoundedTtlDict()
        self._cached_files[judged_key] = fig_file
        return fig_file

    def get_file_nodes(self, file_key: str,
                       ids: List[str],
                       version: Optional[str] = None,
                       depth: Optional[int] = None,
                       geometry: str = "paths") -> Dict[str, Any]:
        """
        Get specific nodes from a file.

        Args:
            file_key: File key.
            ids: List of node IDs.
            version: Specific version.
            depth: How many levels of children.
            geometry: Geometry format.

        Returns:
            Dictionary of node ID to node data.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        params: Dict[str, Any] = {
            "ids": ",".join(figma_id_list_or_raise(ids, "ids")),
            "geometry": figma_geometry_or_raise(geometry),
        }
        judged_version = figma_optional_id_or_raise(version, "version")
        if judged_version:
            params["version"] = judged_version
        judged_depth = figma_depth_or_raise(depth)
        if judged_depth is not None:
            params["depth"] = judged_depth

        result = self._api_call(
            f"files/{quote_segment(judged_key)}/nodes",
            params=params)
        return figma_nodes_value(
            result.get("nodes") if isinstance(result, dict) else None)

    def get_file_versions(self, file_key: str) -> List[Dict[str, Any]]:
        """
        Get the version history of a file.

        Args:
            file_key: File key.

        Returns:
            List of version objects.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        result = self._api_call(
            f"files/{quote_segment(judged_key)}/versions")
        return [figma_extra_clean(row)
                for row in figma_rows(result, "versions")]

    # ------------------------------------------------------------------
    # File images
    # ------------------------------------------------------------------

    def get_file_images(self, file_key: str,
                        ids: List[str],
                        scale: float = 1.0,
                        format: FigmaImageFormat = FigmaImageFormat.PNG,
                        svg_include_id: bool = False,
                        svg_simplify_stroke: bool = True,
                        use_absolute_bounds: bool = False,
                        version: Optional[str] = None) -> Dict[str, str]:
        """
        Get rendered images for nodes in a file.

        Args:
            file_key: File key.
            ids: List of node IDs to render.
            scale: Image scale (1, 2, 3, or 4).
            format: Image format (png, jpg, svg, pdf).
            svg_include_id: Include node IDs in SVG.
            svg_simplify_stroke: Simplify strokes in SVG.
            use_absolute_bounds: Use absolute bounds.
            version: Specific file version.

        Returns:
            Dictionary mapping node IDs to image URLs.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        if not isinstance(format, FigmaImageFormat):
            raise ValueError("invalid figma format")
        params: Dict[str, Any] = {
            "ids": ",".join(figma_id_list_or_raise(ids, "ids")),
            "scale": figma_scale_or_raise(scale),
            "format": format.value,
            "svg_include_id": figma_bool_param(
                svg_include_id, "svg_include_id"),
            "svg_simplify_stroke": figma_bool_param(
                svg_simplify_stroke, "svg_simplify_stroke"),
            "use_absolute_bounds": figma_bool_param(
                use_absolute_bounds, "use_absolute_bounds"),
        }
        judged_version = figma_optional_id_or_raise(version, "version")
        if judged_version:
            params["version"] = judged_version

        result = self._api_call(
            f"images/{quote_segment(judged_key)}", params=params)
        return figma_image_map_value(
            result.get("images") if isinstance(result, dict)
            else None)

    def get_image_fills(self, file_key: str) -> Dict[str, str]:
        """
        Get URLs for all image fills in a file.

        Args:
            file_key: File key.

        Returns:
            Dictionary mapping image references to URLs.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        result = self._api_call(
            f"files/{quote_segment(judged_key)}/images")
        return figma_image_map_value(
            figma_dict_value(result, "meta").get("images"))

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def get_comments(self, file_key: str,
                     as_md: bool = False) -> List[FigmaComment]:
        """
        Get all comments on a file.

        Args:
            file_key: File key.
            as_md: Return comment body as Markdown.

        Returns:
            List of FigmaComment objects.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        params = {"as_md": figma_bool_param(as_md, "as_md")}
        result = self._api_call(
            f"files/{quote_segment(judged_key)}/comments",
            params=params)
        rows = []
        for row in figma_rows(result, "comments"):
            parsed = self._parse_comment(row, judged_key)
            if parsed is not None:
                rows.append(parsed)
        return rows

    @staticmethod
    def _parse_comment(c: Any, file_key: str) -> Optional[FigmaComment]:
        if not isinstance(c, dict):
            return None
        comment_id = figma_id_value(c.get("id"))
        if not comment_id or not isinstance(c.get("message"), str):
            return None
        user = figma_dict_value(c, "user")
        return FigmaComment(
            id=comment_id,
            file_key=file_key,
            body_text=figma_text_value(c.get("message"), 100000),
            user_id=figma_id_value(user.get("id")),
            user_handle=figma_text_value(user.get("handle"), 255),
            user_img_url=figma_url_value(user.get("img_url")),
            created_at=figma_text_value(c.get("created_at"), 64),
            resolved_at=figma_text_value(c.get("resolved_at"), 64),
            order_id=figma_text_value(c.get("order_id"), 255),
            parent_id=figma_id_value(c.get("parent_id")),
            client_meta=figma_extra_clean(
                figma_dict_value(c, "client_meta")),
            extra=figma_extra_clean(c),
        )

    def post_comment(self, file_key: str,
                     message: str,
                     client_meta: Optional[Dict[str, Any]] = None,
                     comment_id: Optional[str] = None) -> FigmaComment:
        """
        Post a comment on a file.

        Args:
            file_key: File key.
            message: Comment text.
            client_meta: Position data for the comment.
            comment_id: Parent comment ID for replies.

        Returns:
            Created FigmaComment.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        payload: Dict[str, Any] = {
            "message": figma_text_or_raise(
                message, "message", 10000, multiline=True)}
        judged_meta = figma_meta_or_raise(client_meta, "client_meta")
        if judged_meta:
            payload["client_meta"] = judged_meta
        judged_parent = figma_optional_id_or_raise(
            comment_id, "comment_id")
        if judged_parent:
            payload["comment_id"] = judged_parent

        result = self._api_call(
            f"files/{quote_segment(judged_key)}/comments",
            data=payload,
            http_method="POST",
        )
        parsed = self._parse_comment(result, judged_key)
        if parsed is None:
            raise self._handle_error(
                "Request error: invalid response")
        return parsed

    def delete_comment(self, file_key: str, comment_id: str) -> bool:
        """
        Delete a comment from a file.

        Args:
            file_key: File key.
            comment_id: Comment ID.

        Returns:
            True only if the response confirms the same comment id.
        """
        judged_key = figma_id_or_raise(file_key, "file_key")
        judged_id = figma_id_or_raise(comment_id, "comment_id")
        result = self._api_call(
            f"files/{quote_segment(judged_key)}/comments/"
            f"{quote_segment(judged_id)}",
            http_method="DELETE",
        )
        return isinstance(result, dict) and \
            figma_id_value(result.get("id")) == judged_id

    # ------------------------------------------------------------------
    # Teams and projects
    # ------------------------------------------------------------------

    def get_team_projects(self, team_id: str) -> List[FigmaProject]:
        """
        Get all projects in a team.

        Args:
            team_id: Team ID.

        Returns:
            List of FigmaProject objects.
        """
        judged_team = figma_id_or_raise(team_id, "team_id")
        result = self._api_call(
            f"teams/{quote_segment(judged_team)}/projects")
        rows = []
        for row in figma_rows(result, "projects"):
            project_id = figma_id_value(row.get("id"))
            if project_id:
                rows.append(FigmaProject(
                    id=project_id,
                    name=figma_text_value(row.get("name")),
                    extra=figma_extra_clean(row)))
        return rows

    def get_project_files(self, project_id: str,
                          branch_data: bool = False
                          ) -> List[Dict[str, Any]]:
        """
        Get all files in a project.

        Args:
            project_id: Project ID.
            branch_data: Include branch information.

        Returns:
            List of file data.
        """
        judged_project = figma_id_or_raise(project_id, "project_id")
        params = {"branch_data": figma_bool_param(
            branch_data, "branch_data")}
        result = self._api_call(
            f"projects/{quote_segment(judged_project)}/files",
            params=params)
        return [figma_extra_clean(row)
                for row in figma_rows(result, "files")]

    def _get_team_library(self, kind: str, team_id: str,
                          page_size: int, cursor: Optional[str]
                          ) -> Dict[str, Any]:
        """get_team_components/styles 唯一判定（backend-five22）。"""
        params: Dict[str, Any] = {
            "page_size": per_page_or_raise(page_size, 1000)}
        if cursor is not None:
            params["cursor"] = page_cursor_or_raise(cursor, 4096)
        judged_team = figma_id_or_raise(team_id, "team_id")
        result = self._api_call(
            f"teams/{quote_segment(judged_team)}/"
            f"{quote_segment(kind)}", params=params)
        return figma_extra_clean(result)

    def get_team_components(self, team_id: str,
                            page_size: int = 30,
                            cursor: Optional[str] = None
                            ) -> Dict[str, Any]:
        """Get all published components in a team library."""
        return self._get_team_library("components", team_id, page_size, cursor)

    def get_team_styles(self, team_id: str,
                        page_size: int = 30,
                        cursor: Optional[str] = None
                        ) -> Dict[str, Any]:
        """Get all published styles in a team library."""
        return self._get_team_library("styles", team_id, page_size, cursor)

    # ------------------------------------------------------------------
    # Components and styles
    # ------------------------------------------------------------------

    def get_component(self, component_key: str) -> FigmaComponent:
        """
        Get metadata on a specific component.

        Args:
            component_key: Component key.

        Returns:
            FigmaComponent object.
        """
        judged_key = figma_id_or_raise(
            component_key, "component_key")
        result = self._api_call(
            f"components/{quote_segment(judged_key)}")
        data = figma_dict_value(result, "meta")
        return FigmaComponent(
            key=figma_id_value(data.get("key")) or judged_key,
            file_key=figma_id_value(data.get("file_key")),
            node_id=figma_text_value(data.get("node_id"), 255),
            thumbnail_url=figma_url_value(
                data.get("thumbnail_url")),
            name=figma_text_value(data.get("name")),
            description=figma_text_value(
                data.get("description"), 100000),
            created_at=figma_text_value(data.get("created_at"), 64),
            updated_at=figma_text_value(data.get("updated_at"), 64),
            user=figma_extra_clean(figma_dict_value(data, "user")),
            containing_frame=figma_extra_clean(
                figma_dict_value(data, "containing_frame")),
            extra=figma_extra_clean(data),
        )

    def get_style(self, style_key: str) -> FigmaStyle:
        """
        Get metadata on a specific style.

        Args:
            style_key: Style key.

        Returns:
            FigmaStyle object.
        """
        judged_key = figma_id_or_raise(style_key, "style_key")
        result = self._api_call(
            f"styles/{quote_segment(judged_key)}")
        data = figma_dict_value(result, "meta")
        return FigmaStyle(
            key=figma_id_value(data.get("key")) or judged_key,
            file_key=figma_id_value(data.get("file_key")),
            node_id=figma_text_value(data.get("node_id"), 255),
            style_type=figma_text_value(data.get("style_type"), 255),
            name=figma_text_value(data.get("name")),
            description=figma_text_value(
                data.get("description"), 100000),
            thumbnail_url=figma_url_value(
                data.get("thumbnail_url")),
            user=figma_extra_clean(figma_dict_value(data, "user")),
            updated_at=figma_text_value(data.get("updated_at"), 64),
            created_at=figma_text_value(data.get("created_at"), 64),
            sort_position=figma_text_value(
                data.get("sort_position"), 255),
            extra=figma_extra_clean(data),
        )

    # ------------------------------------------------------------------
    # Webhooks
    # ------------------------------------------------------------------

    def create_webhook(self, team_id: str,
                       event_type: FigmaWebhookEvent,
                       endpoint: str,
                       passcode: str,
                       description: str = "") -> FigmaWebhook:
        """
        Create a new webhook for a team.

        Args:
            team_id: Team ID.
            event_type: Event type to listen for.
            endpoint: Webhook endpoint URL.
            passcode: Webhook passcode for verification.
            description: Webhook description.

        Returns:
            Created FigmaWebhook.
        """
        judged_team = figma_id_or_raise(team_id, "team_id")
        if not isinstance(event_type, FigmaWebhookEvent):
            raise ValueError("invalid figma event_type")
        judged_endpoint = figma_endpoint_or_raise(endpoint)
        judged_passcode = figma_text_or_raise(
            passcode, "passcode", 512, secret_ok=True)
        # figma-check：[]/{}/0/False 此前 falsy 照收读空。
        if not isinstance(description, str):
            raise ValueError("invalid figma description")
        judged_description = (
            figma_text_or_raise(description, "description", 1000)
            if description.strip() else "")
        payload: Dict[str, Any] = {
            "team_id": judged_team,
            "event_type": event_type.value,
            "endpoint": judged_endpoint,
            "passcode": judged_passcode,
            "description": judged_description,
        }

        result = self._api_call(
            "webhooks", data=payload, http_method="POST"
        )
        webhook_id = figma_id_value(
            result.get("id") if isinstance(result, dict) else None)
        if not webhook_id:
            raise self._handle_error(
                "Request error: invalid response")
        webhook = FigmaWebhook(
            id=webhook_id,
            team_id=judged_team,
            event_type=event_type,
            endpoint=judged_endpoint,
            passcode="",
            status=figma_text_value(result.get("status"), 255),
            description=judged_description,
            extra=figma_extra_clean(result),
        )
        if type(getattr(self, "_webhook_endpoints", None)) \
                is not list:
            self._webhook_endpoints = []
        self._webhook_endpoints.append(webhook)
        return webhook

    def list_webhooks(self, team_id: str) -> List[FigmaWebhook]:
        """
        List all webhooks for a team.

        Args:
            team_id: Team ID.

        Returns:
            List of FigmaWebhook objects.
        """
        judged_team = figma_id_or_raise(team_id, "team_id")
        result = self._api_call(
            f"teams/{quote_segment(judged_team)}/webhooks")
        rows = []
        seen = set()
        for row in figma_rows(result, "webhooks"):
            webhook_id = figma_id_value(row.get("id"))
            endpoint = figma_webhook_endpoint_value(
                row.get("endpoint"))
            try:
                event = FigmaWebhookEvent(row.get("event_type"))
            except (ValueError, TypeError):
                continue
            # figma-check-b: duplicate ids double-counted and a
            # row naming another team was presented as this
            # team's webhook.
            row_team = figma_id_value(row.get("team_id"))
            if not webhook_id or not endpoint \
                    or webhook_id in seen \
                    or (row_team and row_team != judged_team):
                continue
            seen.add(webhook_id)
            rows.append(FigmaWebhook(
                id=webhook_id,
                team_id=judged_team,
                event_type=event,
                endpoint=endpoint,
                passcode="",
                status=figma_text_value(row.get("status"), 255),
                description=figma_text_value(
                    row.get("description")),
                extra=figma_extra_clean(row)))
        return rows

    def delete_webhook(self, webhook_id: str) -> bool:
        """
        Delete a webhook.

        Args:
            webhook_id: Webhook ID.

        Returns:
            True if deletion was successful.
        """
        judged_id = figma_id_or_raise(webhook_id, "webhook_id")
        result = self._api_call(
            f"webhooks/{quote_segment(judged_id)}",
            http_method="DELETE")
        confirmed = isinstance(result, dict) and \
            figma_id_value(result.get("id")) == judged_id
        if confirmed:
            endpoints = getattr(self, "_webhook_endpoints", None)
            self._webhook_endpoints = [
                w for w in endpoints
                if getattr(w, "id", None) != judged_id] \
                if type(endpoints) is list else []
        return confirmed

    def verify_webhook(self, request_body: str,
                       x_figma_timestamp: str,
                       x_figma_signature: str,
                       passcode: str) -> bool:
        """
        Verify a Figma webhook request signature.

        Args:
            request_body: Raw request body.
            x_figma_timestamp: X-Figma-Timestamp header.
            x_figma_signature: X-Figma-Signature header.
            passcode: The webhook passcode.

        Returns:
            True if the webhook is verified.
        """
        # Slack 硬化模式：畸形签名（None/bytes/非ASCII/空）返回 False 不抛异常。
        if type(request_body) is not str \
                or len(request_body) > 1_000_000 \
                or type(x_figma_timestamp) is not str \
                or not x_figma_timestamp \
                or len(x_figma_timestamp) > 64 \
                or type(x_figma_signature) is not str \
                or not x_figma_signature \
                or len(x_figma_signature) > 512 \
                or type(passcode) is not str or not passcode \
                or len(passcode) > 512:
            return False
        # figma-check：远古/垃圾时间戳签名此前照过（重放）。
        if not figma_timestamp_fresh(
                x_figma_timestamp, time.time()):
            return False
        signed_content = f"{x_figma_timestamp}\n{request_body}"
        expected = hmac.new(
            passcode.encode("utf-8"),
            signed_content.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(
            x_figma_signature.encode("utf-8"), expected.encode("utf-8"))

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        """
        Make a Figma API call.

        Args:
            path: API endpoint path.
            params: Query parameters.
            data: Request body data.
            http_method: HTTP method.

        Returns:
            Parsed JSON response.

        Raises:
            IntegrationError: On API errors.
            RateLimitError: On rate limit exceeded.
        """
        if http_method not in ("GET", "POST", "PUT", "DELETE"):
            raise ValueError("invalid figma http_method")
        # figma-check：params 容器 secret 此前 repr 进 URL、
        # data NaN 照发、篡改 base_url/凭据照发任意主机。
        params = figma_params_or_raise(params) or None
        data = figma_body_or_raise(data)
        self.config.base_url = figma_base_url_or_raise(
            self.config.base_url)
        # Shared preflight first: missing credentials must fail
        # locally as AuthenticationError naming the missing
        # credential (base _validate_credentials via
        # _check_rate_limit), not as a generic request error.
        self._check_rate_limit()
        credential = credential_or_none(
            self.config.access_token, space=True) \
            or credential_or_none(self.config.api_key, space=True)
        if not credential:
            raise self._handle_error(
                "Request error: missing credential")
        self._mark_request()

        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"

        headers = {
            "X-Figma-Token": credential,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        body = json.dumps(data) if data is not None else None
        self._log_request(http_method, url, headers, body)

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body is not None else None,
                headers=headers,
                method=http_method,
            )

            with credential_safe_urlopen(
                req, timeout=config_int_or_default(
                    self.config.timeout, 30, 1, 3600)
            ) as response:
                raw = response.read(_MAX_RESPONSE + 1)
                if len(raw) > _MAX_RESPONSE:
                    raise self._handle_error(
                        "Request error: response too large")
                response_body = raw.decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body
                )
                if not response_body.strip():
                    return {}
                # figma-check：重复键 last-wins 换 id、NaN 照收、
                # err 信封读假成功。此前全照过。
                ok, parsed = strict_json_loads(response_body)
                if not ok or not isinstance(parsed, dict):
                    raise self._handle_error(
                        "Request error: invalid response")
                if figma_error_envelope(parsed):
                    raise self._handle_error(
                        "Request error: figma error response")
                return parsed

        except urllib.error.HTTPError as e:
            raw = e.read(_MAX_RESPONSE + 1)
            response_body = raw[:_MAX_RESPONSE].decode(
                "utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                hits = figma_int_value(
                    getattr(self, "_rate_limit_hits", 0))
                self._rate_limit_hits = max(0, hits) + 1
                retry = None
                if e.headers is not None:
                    retry = e.headers.get("Retry-After")
                raise RateLimitError(
                    "Rate limited by Figma",
                    retry_after=crm_retry_after(retry, 60),
                    adapter_name=self.config.name,
                )
            if e.code == 401 or e.code == 403:
                raise self._handle_error(
                    "Authentication failed: invalid Figma token",
                    status_code=e.code,
                    response_body=response_body,
                )
            raise self._handle_error(
                f"HTTP error {e.code}",
                status_code=e.code,
                response_body=response_body,
            )
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request error: {type(e).__name__}")
