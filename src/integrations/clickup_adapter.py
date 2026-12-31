"""
ClickUp Integration Adapter for Jarvis AI OS.

Provides integration with ClickUp task management for tasks, lists, folders,
spaces, workspaces, comments, attachments, time tracking, checklists,
and custom fields.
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
from src.common.path_quote import quote_segment
from src.common.clickup_value import (
    clickup_attachment_or_raise, clickup_base_url_or_raise,
    clickup_bool_value, clickup_credential_or_none,
    clickup_dict_value, clickup_epoch_or_raise, clickup_epoch_value,
    clickup_extra_clean, clickup_features_or_raise,
    clickup_id_list_or_raise,
    clickup_id_or_raise, clickup_id_value, clickup_int_or_raise,
    clickup_int_value, clickup_json_loads, clickup_kwargs_or_raise,
    clickup_order_by_or_raise, clickup_page_or_raise,
    clickup_priority_or_raise, clickup_priority_value,
    clickup_result_or_raise, clickup_rows,
    clickup_string_list_or_raise, clickup_tag_names,
    clickup_text_or_raise, clickup_text_value, clickup_url_value,
    clickup_value_or_raise, crm_bool_or_raise, crm_retry_after,
)

_MAX_RESPONSE = 16 * 1024 * 1024


class ClickUpTaskPriority(int, Enum):
    """Task priority levels."""
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


class ClickUpTaskStatus(str, Enum):
    """Common task status types."""
    OPEN = "open"
    IN_PROGRESS = "in progress"
    REVIEW = "review"
    DONE = "done"
    CLOSED = "closed"


class ClickUpDependencyType(str, Enum):
    """Task dependency types."""
    WAITING_ON = "waiting_on"
    BLOCKING = "blocking"


@dataclass
class ClickUpTask:
    """Represents a ClickUp task."""
    id: str = ""
    name: str = ""
    description: str = ""
    text_content: str = ""
    status: str = ""
    status_color: str = ""
    priority: Optional[ClickUpTaskPriority] = None
    list_id: str = ""
    list_name: str = ""
    folder_id: str = ""
    folder_name: str = ""
    space_id: str = ""
    assignees: List[Dict[str, Any]] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    due_date: Optional[int] = None
    start_date: Optional[int] = None
    date_created: Optional[int] = None
    date_updated: Optional[int] = None
    date_closed: Optional[int] = None
    creator_id: int = 0
    url: str = ""
    time_estimate: int = 0
    time_spent: int = 0
    custom_fields: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpList:
    """Represents a ClickUp list."""
    id: str
    name: str = ""
    folder_id: str = ""
    folder_name: str = ""
    space_id: str = ""
    orderindex: int = 0
    statuses: List[Dict[str, Any]] = field(default_factory=list)
    content: str = ""
    priority: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpFolder:
    """Represents a ClickUp folder."""
    id: str
    name: str = ""
    space_id: str = ""
    orderindex: int = 0
    override_statuses: bool = False
    statuses: List[Dict[str, Any]] = field(default_factory=list)
    lists: List[ClickUpList] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpSpace:
    """Represents a ClickUp space."""
    id: str
    name: str = ""
    color: str = ""
    avatar: str = ""
    admin: bool = False
    archived: bool = False
    statuses: List[Dict[str, Any]] = field(default_factory=list)
    features: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpWorkspace:
    """Represents a ClickUp workspace (team)."""
    id: str
    name: str = ""
    color: str = ""
    avatar: str = ""
    members: List[Dict[str, Any]] = field(default_factory=list)
    roles: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpComment:
    """Represents a ClickUp comment."""
    id: str
    comment_text: str = ""
    task_id: str = ""
    user_id: int = 0
    user_name: str = ""
    user_email: str = ""
    date: Optional[int] = None
    reactions: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpTimeEntry:
    """Represents a ClickUp time entry."""
    id: str
    task_id: str = ""
    user_id: int = 0
    billable: bool = False
    start: Optional[int] = None
    end: Optional[int] = None
    duration: int = 0
    description: str = ""
    tags: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpChecklist:
    """Represents a ClickUp checklist."""
    id: str
    name: str = ""
    task_id: str = ""
    orderindex: int = 0
    items: List[Dict[str, Any]] = field(default_factory=list)
    resolved: int = 0
    unresolved: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ClickUpCustomField:
    """Represents a ClickUp custom field definition."""
    id: str
    name: str = ""
    type: str = ""
    type_config: Dict[str, Any] = field(default_factory=dict)
    date_created: Optional[int] = None
    hide_from_guests: bool = False
    required: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


class ClickUpAdapter(BaseIntegrationAdapter):
    """
    ClickUp integration adapter for Jarvis AI OS.

    Supports:
    - Tasks (CRUD)
    - Lists and folders
    - Spaces and workspaces
    - Comments and attachments
    - Time tracking
    - Checklists
    - Custom fields
    """

    _repr_extras = (('user', '_username'),)

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the ClickUp adapter.

        Args:
            config: Integration configuration. Must have api_key set
                    for the ClickUp personal API token.
        """
        if not isinstance(config, IntegrationConfig):
            raise TypeError("config must be IntegrationConfig")
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.API_KEY
        # clickup-check-b: credential never to arbitrary host.
        config.base_url = clickup_base_url_or_raise(
            config.base_url)
        super().__init__(config)
        self._user_id: Optional[int] = None
        self._username: Optional[str] = None
        self._workspace_id: Optional[str] = None
        self._cached_tasks: Dict[str, ClickUpTask] = BoundedTtlDict()
        self._cached_lists: Dict[str, ClickUpList] = BoundedTtlDict()

    @staticmethod
    def _cache_put(cache: Any, key: str, value: Any) -> None:
        """缓存篡改非 dict 时跳过，绝不写成功后崩致重试重复。"""
        if key and isinstance(cache, dict):
            try:
                cache[key] = value
            except Exception:
                pass

    def _require_id(self, entity: Any, what: str) -> Any:
        """空 id 应答绝不假成功（connect 同口径）。"""
        if not getattr(entity, "id", ""):
            raise self._handle_error(
                f"Invalid ClickUp {what} response: missing id")
        return entity

    def _require_result(self, result: Any, what: str) -> Dict[str, Any]:
        """err 信封绝不假成功（clickup-check-b）。"""
        try:
            return clickup_result_or_raise(result)
        except ValueError:
            raise self._handle_error(
                f"Invalid ClickUp {what} response: error envelope")

    def _judged_credential(self) -> str:
        """发送前重判定 base_url+凭据，篡改零发送。"""
        self.config.base_url = clickup_base_url_or_raise(
            self.config.base_url)
        credential = clickup_credential_or_none(
            self.config.api_key) or clickup_credential_or_none(
            self.config.access_token)
        if not credential:
            raise self._handle_error(
                "Request error: missing credential")
        return credential

    # ------------------------------------------------------------------
    # Base interface implementation
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        # Local credential preflight (base authority): missing
        # credentials are a human AuthenticationError, no network.
        self._validate_credentials()
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to ClickUp API...")

        try:
            result = self._api_call("user")
            user_data = clickup_dict_value(result, "user")
            user_id = clickup_int_value(user_data.get("id"))
            if user_id <= 0:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: invalid ClickUp user response")
            self._user_id = user_id
            self._username = clickup_text_value(
                user_data.get("username"), 255)
            teams = clickup_rows(result, "teams")
            self._workspace_id = (
                clickup_id_value(teams[0].get("id")) if teams else "")

            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to ClickUp as %s (workspace: %s)",
                self._username, self._workspace_id,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(
                f"Connection error: {type(e).__name__}")

    _disconnect_label = 'ClickUp'
    _disconnect_resets = {"_user_id": None, "_username": None, "_workspace_id": None, "_cached_tasks": BoundedTtlDict, "_cached_lists": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "username": clickup_text_value(self._username, 255),
            "user_id": max(0, clickup_int_value(self._user_id)),
            "workspace_id": clickup_id_value(self._workspace_id),
            "cached_tasks": len(self._cached_tasks)
            if isinstance(self._cached_tasks, dict) else 0,
            "cached_lists": len(self._cached_lists)
            if isinstance(self._cached_lists, dict) else 0,
        })

    _probe_args = ('user',)
    _probe_key = 'user'

    # ------------------------------------------------------------------
    # Tasks (CRUD)
    # ------------------------------------------------------------------

    def create_task(self, list_id: str,
                    name: str,
                    description: str = "",
                    priority: Optional[ClickUpTaskPriority] = None,
                    assignees: Optional[List[int]] = None,
                    tags: Optional[List[str]] = None,
                    due_date: Optional[int] = None,
                    start_date: Optional[int] = None,
                    status: str = "",
                    **kwargs: Any) -> ClickUpTask:
        list_id = clickup_id_or_raise(list_id, "list_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name")}
        if description is not None and description != "":
            payload["description"] = clickup_text_or_raise(
                description, "description", 100000, multiline=True)
        if priority is not None:
            payload["priority"] = clickup_priority_or_raise(priority)
        judged_assignees = clickup_id_list_or_raise(
            assignees, "assignees")
        if judged_assignees:
            payload["assignees"] = judged_assignees
        judged_tags = clickup_string_list_or_raise(tags, "tags")
        if judged_tags:
            payload["tags"] = judged_tags
        if due_date is not None:
            payload["due_date"] = clickup_epoch_or_raise(
                due_date, "due_date")
        if start_date is not None:
            payload["start_date"] = clickup_epoch_or_raise(
                start_date, "start_date")
        if status is not None and status != "":
            payload["status"] = clickup_text_or_raise(status, "status")
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"list/{quote_segment(list_id)}/task", data=payload,
            http_method="POST")
        task = self._require_id(self._parse_task(result), "task")
        self._cache_put(self._cached_tasks, task.id, task)
        return task

    def get_task(self, task_id: str,
                 include_subtasks: bool = False,
                 include_markdown_description: bool = False
                 ) -> ClickUpTask:
        task_id = clickup_id_or_raise(task_id, "task_id")
        params = {
            "include_subtasks": str(crm_bool_or_raise(
                include_subtasks, "include_subtasks")).lower(),
            "include_markdown_description": str(crm_bool_or_raise(
                include_markdown_description,
                "include_markdown_description")).lower(),
        }
        result = self._api_call(
            f"task/{quote_segment(task_id)}", params=params)
        task = self._require_id(self._parse_task(result), "task")
        self._cache_put(self._cached_tasks, task.id, task)
        return task

    def update_task(self, task_id: str,
                    name: Optional[str] = None,
                    description: Optional[str] = None,
                    status: Optional[str] = None,
                    priority: Optional[ClickUpTaskPriority] = None,
                    **kwargs: Any) -> ClickUpTask:
        task_id = clickup_id_or_raise(task_id, "task_id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = clickup_text_or_raise(name, "name")
        if description is not None:
            payload["description"] = clickup_text_or_raise(
                description, "description", 100000, multiline=True) \
                if description != "" else ""
        if status is not None:
            payload["status"] = clickup_text_or_raise(status, "status")
        if priority is not None:
            payload["priority"] = clickup_priority_or_raise(priority)
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        if not payload:
            raise ValueError("invalid clickup empty update")
        result = self._api_call(
            f"task/{quote_segment(task_id)}", data=payload,
            http_method="PUT")
        task = self._require_id(self._parse_task(result), "task")
        self._cache_put(self._cached_tasks, task.id, task)
        return task

    def delete_task(self, task_id: str) -> bool:
        task_id = clickup_id_or_raise(task_id, "task_id")
        self._require_result(self._api_call(
            f"task/{quote_segment(task_id)}", http_method="DELETE"),
            "delete task")
        if isinstance(self._cached_tasks, dict):
            self._cached_tasks.pop(task_id, None)
        return True

    def list_tasks(self, list_id: str,
                   archived: bool = False,
                   page: int = 0,
                   order_by: str = "created",
                   reverse: bool = True,
                   subtasks: bool = False,
                   statuses: Optional[List[str]] = None,
                   **kwargs: Any) -> Dict[str, Any]:
        list_id = clickup_id_or_raise(list_id, "list_id")
        params: Dict[str, Any] = {
            "archived": str(crm_bool_or_raise(
                archived, "archived")).lower(),
            "page": clickup_page_or_raise(page),
            "order_by": clickup_order_by_or_raise(order_by),
            "reverse": str(crm_bool_or_raise(
                reverse, "reverse")).lower(),
            "subtasks": str(crm_bool_or_raise(
                subtasks, "subtasks")).lower(),
        }
        judged_statuses = clickup_string_list_or_raise(
            statuses, "statuses")
        if judged_statuses:
            for i, status in enumerate(judged_statuses):
                params[f"statuses[{i}]"] = status
        params.update(clickup_kwargs_or_raise(params, kwargs))
        result = self._api_call(
            f"list/{quote_segment(list_id)}/task", params=params)
        tasks = [self._parse_task(t)
                 for t in clickup_rows(result, "tasks")]
        for task in tasks:
            self._cache_put(self._cached_tasks, task.id, task)
        return {
            "tasks": tasks,
            "last_page": clickup_bool_value(
                result.get("last_page") if type(result) is dict
                else None),
            "page": max(0, clickup_int_value(
                result.get("page") if type(result) is dict
                else None)),
        }

    def _parse_task(self, data: Dict[str, Any]) -> ClickUpTask:
        if type(data) is not dict:
            data = {}
        status_data = clickup_dict_value(data, "status")
        list_data = clickup_dict_value(data, "list")
        folder_data = clickup_dict_value(data, "folder")
        space_data = clickup_dict_value(data, "space")
        creator = clickup_dict_value(data, "creator")
        priority_id = clickup_priority_value(data.get("priority"))
        tags = clickup_tag_names(data)
        return ClickUpTask(
            id=clickup_id_value(data.get("id")),
            name=clickup_text_value(data.get("name")),
            description=clickup_text_value(
                data.get("description"), 100000),
            text_content=clickup_text_value(
                data.get("text_content"), 100000),
            status=clickup_text_value(status_data.get("status"), 255),
            status_color=clickup_text_value(
                status_data.get("color"), 64),
            priority=(ClickUpTaskPriority(priority_id)
                      if priority_id else None),
            list_id=clickup_id_value(list_data.get("id")),
            list_name=clickup_text_value(list_data.get("name")),
            folder_id=clickup_id_value(folder_data.get("id")),
            folder_name=clickup_text_value(folder_data.get("name")),
            space_id=clickup_id_value(space_data.get("id")),
            assignees=[clickup_extra_clean(row) for row in
                       clickup_rows(data, "assignees")],
            tags=tags,
            due_date=clickup_epoch_value(data.get("due_date")),
            start_date=clickup_epoch_value(data.get("start_date")),
            date_created=clickup_epoch_value(data.get("date_created")),
            date_updated=clickup_epoch_value(data.get("date_updated")),
            date_closed=clickup_epoch_value(data.get("date_closed")),
            creator_id=max(0, clickup_int_value(creator.get("id"))),
            url=clickup_url_value(data.get("url")),
            time_estimate=max(0, clickup_int_value(
                data.get("time_estimate"))),
            time_spent=max(0, clickup_int_value(
                data.get("time_spent"))),
            custom_fields=[clickup_extra_clean(row) for row in
                           clickup_rows(data, "custom_fields")],
            extra=clickup_extra_clean(data),
        )

    # ------------------------------------------------------------------
    # Lists and folders
    # ------------------------------------------------------------------

    def create_list(self, folder_id: str,
                    name: str,
                    content: str = "",
                    **kwargs: Any) -> ClickUpList:
        folder_id = clickup_id_or_raise(folder_id, "folder_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name")}
        if content is not None and content != "":
            payload["content"] = clickup_text_or_raise(
                content, "content", 100000, multiline=True)
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"folder/{quote_segment(folder_id)}/list", data=payload,
            http_method="POST")
        lst = self._require_id(self._parse_list(result), "list")
        self._cache_put(self._cached_lists, lst.id, lst)
        return lst

    def get_list(self, list_id: str) -> ClickUpList:
        list_id = clickup_id_or_raise(list_id, "list_id")
        result = self._api_call(f"list/{quote_segment(list_id)}")
        lst = self._require_id(self._parse_list(result), "list")
        self._cache_put(self._cached_lists, lst.id, lst)
        return lst

    def update_list(self, list_id: str,
                    name: Optional[str] = None,
                    **kwargs: Any) -> ClickUpList:
        list_id = clickup_id_or_raise(list_id, "list_id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = clickup_text_or_raise(name, "name")
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        if not payload:
            raise ValueError("invalid clickup empty update")
        result = self._api_call(
            f"list/{quote_segment(list_id)}", data=payload,
            http_method="PUT")
        lst = self._require_id(self._parse_list(result), "list")
        self._cache_put(self._cached_lists, lst.id, lst)
        return lst

    def delete_list(self, list_id: str) -> bool:
        list_id = clickup_id_or_raise(list_id, "list_id")
        self._require_result(self._api_call(
            f"list/{quote_segment(list_id)}", http_method="DELETE"),
            "delete list")
        if isinstance(self._cached_lists, dict):
            self._cached_lists.pop(list_id, None)
        return True

    def _parse_list(self, data: Dict[str, Any]) -> ClickUpList:
        if type(data) is not dict:
            data = {}
        folder = clickup_dict_value(data, "folder")
        space = clickup_dict_value(data, "space")
        return ClickUpList(
            id=clickup_id_value(data.get("id")),
            name=clickup_text_value(data.get("name")),
            folder_id=clickup_id_value(folder.get("id")),
            folder_name=clickup_text_value(folder.get("name")),
            space_id=clickup_id_value(space.get("id")),
            orderindex=max(0, clickup_int_value(
                data.get("orderindex"))),
            statuses=[clickup_extra_clean(row) for row in
                      clickup_rows(data, "statuses")],
            content=clickup_text_value(data.get("content"), 100000),
            extra=clickup_extra_clean(data),
        )

    def create_folder(self, space_id: str,
                      name: str,
                      **kwargs: Any) -> ClickUpFolder:
        space_id = clickup_id_or_raise(space_id, "space_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name")}
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"space/{quote_segment(space_id)}/folder", data=payload,
            http_method="POST")
        return self._require_id(self._parse_folder(result), "folder")

    def get_folder(self, folder_id: str) -> ClickUpFolder:
        folder_id = clickup_id_or_raise(folder_id, "folder_id")
        result = self._api_call(f"folder/{quote_segment(folder_id)}")
        return self._require_id(self._parse_folder(result), "folder")

    def update_folder(self, folder_id: str,
                      name: Optional[str] = None,
                      **kwargs: Any) -> ClickUpFolder:
        folder_id = clickup_id_or_raise(folder_id, "folder_id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = clickup_text_or_raise(name, "name")
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        if not payload:
            raise ValueError("invalid clickup empty update")
        result = self._api_call(
            f"folder/{quote_segment(folder_id)}", data=payload,
            http_method="PUT")
        return self._require_id(self._parse_folder(result), "folder")

    def delete_folder(self, folder_id: str) -> bool:
        folder_id = clickup_id_or_raise(folder_id, "folder_id")
        self._require_result(self._api_call(
            f"folder/{quote_segment(folder_id)}",
            http_method="DELETE"), "delete folder")
        return True

    def list_folders(self, space_id: str,
                     archived: bool = False) -> List[ClickUpFolder]:
        space_id = clickup_id_or_raise(space_id, "space_id")
        params = {"archived": str(crm_bool_or_raise(
            archived, "archived")).lower()}
        result = self._api_call(
            f"space/{quote_segment(space_id)}/folder", params=params)
        return [self._parse_folder(f)
                for f in clickup_rows(result, "folders")]

    def _parse_folder(self, data: Dict[str, Any]) -> ClickUpFolder:
        if type(data) is not dict:
            data = {}
        space = clickup_dict_value(data, "space")
        return ClickUpFolder(
            id=clickup_id_value(data.get("id")),
            name=clickup_text_value(data.get("name")),
            space_id=clickup_id_value(space.get("id")),
            orderindex=max(0, clickup_int_value(
                data.get("orderindex"))),
            override_statuses=clickup_bool_value(
                data.get("override_statuses")),
            statuses=[clickup_extra_clean(row) for row in
                      clickup_rows(data, "statuses")],
            lists=[self._parse_list(item)
                   for item in clickup_rows(data, "lists")],
            extra=clickup_extra_clean(data),
        )

    # ------------------------------------------------------------------
    # Spaces and workspaces
    # ------------------------------------------------------------------

    def create_space(self, workspace_id: str,
                     name: str,
                     multiple_assignees: bool = True,
                     features: Optional[Dict[str, Any]] = None,
                     **kwargs: Any) -> ClickUpSpace:
        workspace_id = clickup_id_or_raise(
            workspace_id, "workspace_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name"),
            "multiple_assignees": crm_bool_or_raise(
                multiple_assignees, "multiple_assignees"),
        }
        if features is not None and features != {}:
            payload["features"] = clickup_features_or_raise(features)
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"team/{quote_segment(workspace_id)}/space", data=payload,
            http_method="POST")
        return self._require_id(self._parse_space(result), "space")

    def get_space(self, space_id: str) -> ClickUpSpace:
        space_id = clickup_id_or_raise(space_id, "space_id")
        result = self._api_call(f"space/{quote_segment(space_id)}")
        return self._require_id(self._parse_space(result), "space")

    def update_space(self, space_id: str,
                     name: Optional[str] = None,
                     **kwargs: Any) -> ClickUpSpace:
        space_id = clickup_id_or_raise(space_id, "space_id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = clickup_text_or_raise(name, "name")
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        if not payload:
            raise ValueError("invalid clickup empty update")
        result = self._api_call(
            f"space/{quote_segment(space_id)}", data=payload,
            http_method="PUT")
        return self._require_id(self._parse_space(result), "space")

    def delete_space(self, space_id: str) -> bool:
        space_id = clickup_id_or_raise(space_id, "space_id")
        self._require_result(self._api_call(
            f"space/{quote_segment(space_id)}", http_method="DELETE"),
            "delete space")
        return True

    def list_spaces(self, workspace_id: str,
                    archived: bool = False) -> List[ClickUpSpace]:
        workspace_id = clickup_id_or_raise(
            workspace_id, "workspace_id")
        params = {"archived": str(crm_bool_or_raise(
            archived, "archived")).lower()}
        result = self._api_call(
            f"team/{quote_segment(workspace_id)}/space", params=params)
        return [self._parse_space(s)
                for s in clickup_rows(result, "spaces")]

    def _parse_space(self, data: Dict[str, Any]) -> ClickUpSpace:
        if type(data) is not dict:
            data = {}
        return ClickUpSpace(
            id=clickup_id_value(data.get("id")),
            name=clickup_text_value(data.get("name")),
            color=clickup_text_value(data.get("color"), 64),
            avatar=clickup_url_value(data.get("avatar")),
            admin=clickup_bool_value(data.get("admin")),
            archived=clickup_bool_value(data.get("archived")),
            statuses=[clickup_extra_clean(row) for row in
                      clickup_rows(data, "statuses")],
            features=clickup_extra_clean(
                clickup_dict_value(data, "features")),
            extra=clickup_extra_clean(data),
        )

    def list_workspaces(self) -> List[ClickUpWorkspace]:
        result = self._api_call("team")
        return [
            ClickUpWorkspace(
                id=clickup_id_value(t.get("id")),
                name=clickup_text_value(t.get("name")),
                color=clickup_text_value(t.get("color"), 64),
                avatar=clickup_text_value(t.get("avatar"), 2048),
                members=[clickup_extra_clean(row) for row in
                         clickup_rows(t, "members")],
                roles=[clickup_extra_clean(row) for row in
                       clickup_rows(t, "roles")],
                extra=clickup_extra_clean(t),
            )
            for t in clickup_rows(result, "teams")
        ]

    # ------------------------------------------------------------------
    # Comments and attachments
    # ------------------------------------------------------------------

    def create_comment(self, task_id: str,
                       comment_text: str,
                       assignee: Optional[int] = None,
                       notify_all: bool = False,
                       **kwargs: Any) -> ClickUpComment:
        task_id = clickup_id_or_raise(task_id, "task_id")
        text = clickup_text_or_raise(
            comment_text, "comment_text", 100000, multiline=True)
        payload: Dict[str, Any] = {"comment_text": text}
        if assignee is not None:
            payload["assignee"] = clickup_int_or_raise(
                assignee, "assignee", minimum=1)
        if crm_bool_or_raise(notify_all, "notify_all"):
            payload["notify_all"] = True
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"task/{quote_segment(task_id)}/comment", data=payload,
            http_method="POST")
        if type(result) is not dict:
            result = {}
        user = clickup_dict_value(result, "user")
        return self._require_id(ClickUpComment(
            id=clickup_id_value(result.get("id")),
            comment_text=text,
            task_id=task_id,
            user_id=max(0, clickup_int_value(user.get("id"))),
            date=clickup_epoch_value(result.get("date")),
            extra=clickup_extra_clean(result),
        ), "comment")

    def list_comments(self, task_id: str,
                      start: Optional[int] = None,
                      start_id: str = "") -> List[ClickUpComment]:
        task_id = clickup_id_or_raise(task_id, "task_id")
        params: Dict[str, Any] = {}
        if start is not None:
            params["start"] = clickup_epoch_or_raise(start, "start")
        if start_id is not None and start_id != "":
            params["start_id"] = clickup_id_or_raise(
                start_id, "start_id")
        result = self._api_call(
            f"task/{quote_segment(task_id)}/comment", params=params)
        comments = []
        for c in clickup_rows(result, "comments"):
            user = clickup_dict_value(c, "user")
            comments.append(ClickUpComment(
                id=clickup_id_value(c.get("id")),
                comment_text=clickup_text_value(
                    c.get("comment_text"), 100000),
                task_id=task_id,
                user_id=max(0, clickup_int_value(user.get("id"))),
                user_name=clickup_text_value(
                    user.get("username"), 255),
                user_email=clickup_text_value(user.get("email"), 320),
                date=clickup_epoch_value(c.get("date")),
                reactions=[clickup_extra_clean(row) for row in
                           clickup_rows(c, "reactions")],
                extra=clickup_extra_clean(c),
            ))
        return comments

    def delete_comment(self, task_id: str, comment_id: str) -> bool:
        task_id = clickup_id_or_raise(task_id, "task_id")
        comment_id = clickup_id_or_raise(comment_id, "comment_id")
        self._require_result(self._api_call(
            f"task/{quote_segment(task_id)}/comment/"
            f"{quote_segment(comment_id)}", http_method="DELETE"),
            "delete comment")
        return True

    def create_attachment(self, task_id: str,
                          filename: str,
                          file_data: bytes,
                          content_type: str = "application/octet-stream"
                          ) -> Dict[str, Any]:
        task_id = clickup_id_or_raise(task_id, "task_id")
        filename, file_data, content_type = \
            clickup_attachment_or_raise(
                filename, file_data, content_type)
        credential = self._judged_credential()
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(
            f"task/{quote_segment(task_id)}/attachment")
        body_bytes, multipart_content_type = encode_multipart_form([
            MultipartField("attachment", file_data, filename=filename,
                           content_type=content_type),
        ])
        headers = {
            "Authorization": credential,
            "Content-Type": multipart_content_type,
        }
        self._log_request(
            "POST", url, headers, f"<binary {len(file_data)} bytes>")
        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=body_bytes, headers=headers, method="POST")
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as r:
                raw = r.read(_MAX_RESPONSE + 1)
                if len(raw) > _MAX_RESPONSE:
                    raise self._handle_error(
                        "Attachment upload error: response too large")
                response_body = raw.decode("utf-8")
                self._log_response("POST", url, r.status, response_body)
                parsed = clickup_json_loads(response_body)
                if type(parsed) is not dict:
                    raise self._handle_error(
                        "Attachment upload error: invalid response")
                self._require_result(parsed, "attachment")
                cleaned = clickup_extra_clean(parsed)
                if not clickup_id_value(cleaned.get("id")):
                    raise self._handle_error(
                        "Attachment upload error: missing id")
                return cleaned
        except IntegrationError:
            raise
        except Exception as e:
            raise self._handle_error(
                f"Attachment upload error: {type(e).__name__}")

    # ------------------------------------------------------------------
    # Time tracking
    # ------------------------------------------------------------------

    def create_time_entry(self, workspace_id: str,
                          task_id: str,
                          start_time: int,
                          end_time: int,
                          description: str = "",
                          billable: bool = False,
                          **kwargs: Any) -> ClickUpTimeEntry:
        workspace_id = clickup_id_or_raise(
            workspace_id, "workspace_id")
        task_id = clickup_id_or_raise(task_id, "task_id")
        start_time = clickup_epoch_or_raise(start_time, "start_time")
        end_time = clickup_epoch_or_raise(end_time, "end_time")
        if end_time < start_time:
            raise ValueError("invalid clickup time range")
        payload: Dict[str, Any] = {
            "start": start_time,
            "end": end_time,
            "duration": end_time - start_time,
            "description": clickup_text_or_raise(
                description, "description", 10000, multiline=True)
            if description != "" else "",
            "billable": crm_bool_or_raise(billable, "billable"),
            "tid": task_id,
        }
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"team/{quote_segment(workspace_id)}/time_entries",
            data=payload, http_method="POST")
        return self._require_id(self._parse_time_entry(
            clickup_dict_value(result, "data"), task_id), "time entry")

    def _parse_time_entry(self, data: Dict[str, Any],
                          task_id: str = "") -> ClickUpTimeEntry:
        if type(data) is not dict:
            data = {}
        task = clickup_dict_value(data, "task")
        user = clickup_dict_value(data, "user")
        tags = clickup_tag_names(data)
        start = clickup_epoch_value(data.get("start"))
        end = clickup_epoch_value(data.get("end"))
        duration = max(0, clickup_int_value(data.get("duration")))
        if start is not None and end is not None:
            if end < start:
                end, duration = None, 0
            else:
                duration = min(duration, end - start)
        return ClickUpTimeEntry(
            id=clickup_id_value(data.get("id")),
            task_id=clickup_id_value(task.get("id")) or task_id,
            user_id=max(0, clickup_int_value(user.get("id"))),
            billable=clickup_bool_value(data.get("billable")),
            start=start,
            end=end,
            duration=duration,
            description=clickup_text_value(
                data.get("description"), 10000),
            tags=tags,
            extra=clickup_extra_clean(data),
        )

    def get_time_entries(self, workspace_id: str,
                         task_id: Optional[str] = None,
                         start_date: Optional[int] = None,
                         end_date: Optional[int] = None,
                         **kwargs: Any) -> List[ClickUpTimeEntry]:
        workspace_id = clickup_id_or_raise(
            workspace_id, "workspace_id")
        params: Dict[str, Any] = {}
        if task_id is not None and task_id != "":
            params["task_id"] = clickup_id_or_raise(
                task_id, "task_id")
        if start_date is not None:
            params["start_date"] = clickup_epoch_or_raise(
                start_date, "start_date")
        if end_date is not None:
            params["end_date"] = clickup_epoch_or_raise(
                end_date, "end_date")
        if "start_date" in params and "end_date" in params \
                and params["end_date"] < params["start_date"]:
            raise ValueError("invalid clickup time range")
        params.update(clickup_kwargs_or_raise(params, kwargs))
        result = self._api_call(
            f"team/{quote_segment(workspace_id)}/time_entries",
            params=params)
        return [self._parse_time_entry(e)
                for e in clickup_rows(result, "data")]

    # ------------------------------------------------------------------
    # Checklists
    # ------------------------------------------------------------------

    def _parse_checklist(self, data: Dict[str, Any],
                         task_id: str) -> ClickUpChecklist:
        if type(data) is not dict:
            data = {}
        return ClickUpChecklist(
            id=clickup_id_value(data.get("id")),
            name=clickup_text_value(data.get("name")),
            task_id=task_id,
            orderindex=max(0, clickup_int_value(
                data.get("orderindex"))),
            items=[clickup_extra_clean(row) for row in
                   clickup_rows(data, "items")],
            resolved=max(0, clickup_int_value(data.get("resolved"))),
            unresolved=max(0, clickup_int_value(
                data.get("unresolved"))),
            extra=clickup_extra_clean(data),
        )

    def create_checklist(self, task_id: str,
                         name: str,
                         **kwargs: Any) -> ClickUpChecklist:
        task_id = clickup_id_or_raise(task_id, "task_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name")}
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"task/{quote_segment(task_id)}/checklist", data=payload,
            http_method="POST")
        data = clickup_dict_value(result, "checklist") or result
        return self._require_id(
            self._parse_checklist(data, task_id), "checklist")

    def list_checklists(self, task_id: str) -> List[ClickUpChecklist]:
        task_id = clickup_id_or_raise(task_id, "task_id")
        result = self._api_call(
            f"task/{quote_segment(task_id)}/checklist")
        return [self._parse_checklist(c, task_id)
                for c in clickup_rows(result, "checklists")]

    def delete_checklist(self, task_id: str,
                         checklist_id: str) -> bool:
        task_id = clickup_id_or_raise(task_id, "task_id")
        checklist_id = clickup_id_or_raise(
            checklist_id, "checklist_id")
        self._require_result(self._api_call(
            f"task/{quote_segment(task_id)}/checklist/"
            f"{quote_segment(checklist_id)}", http_method="DELETE"),
            "delete checklist")
        return True

    def create_checklist_item(self, task_id: str,
                              checklist_id: str,
                              name: str,
                              parent: Optional[str] = None,
                              **kwargs: Any) -> Dict[str, Any]:
        task_id = clickup_id_or_raise(task_id, "task_id")
        checklist_id = clickup_id_or_raise(
            checklist_id, "checklist_id")
        payload: Dict[str, Any] = {
            "name": clickup_text_or_raise(name, "name")}
        if parent is not None and parent != "":
            payload["parent"] = clickup_id_or_raise(parent, "parent")
        payload.update(clickup_kwargs_or_raise(payload, kwargs))
        result = self._api_call(
            f"task/{quote_segment(task_id)}/checklist/"
            f"{quote_segment(checklist_id)}/checklist_item",
            data=payload, http_method="POST")
        cleaned = clickup_extra_clean(result)
        if not clickup_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Invalid ClickUp checklist item response: missing id")
        return cleaned

    # ------------------------------------------------------------------
    # Custom fields
    # ------------------------------------------------------------------

    def list_custom_fields(self, list_id: str) -> List[ClickUpCustomField]:
        list_id = clickup_id_or_raise(list_id, "list_id")
        result = self._api_call(
            f"list/{quote_segment(list_id)}/field")
        return [
            ClickUpCustomField(
                id=clickup_id_value(f.get("id")),
                name=clickup_text_value(f.get("name")),
                type=clickup_text_value(f.get("type"), 128),
                type_config=clickup_extra_clean(
                    clickup_dict_value(f, "type_config")),
                date_created=clickup_epoch_value(
                    f.get("date_created")),
                hide_from_guests=clickup_bool_value(
                    f.get("hide_from_guests")),
                required=clickup_bool_value(f.get("required")),
                extra=clickup_extra_clean(f),
            )
            for f in clickup_rows(result, "fields")
        ]

    def set_custom_field_value(self, task_id: str,
                               field_id: str,
                               value: Any) -> bool:
        task_id = clickup_id_or_raise(task_id, "task_id")
        field_id = clickup_id_or_raise(field_id, "field_id")
        self._require_result(self._api_call(
            f"task/{quote_segment(task_id)}/field/"
            f"{quote_segment(field_id)}",
            data={"value": clickup_value_or_raise(value)},
            http_method="POST"), "set custom field")
        return True

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        if http_method not in ("GET", "POST", "PUT", "DELETE"):
            raise ValueError("invalid clickup http_method")
        if params is not None and type(params) is not dict:
            raise ValueError("invalid clickup params")
        if data is not None and type(data) is not dict:
            raise ValueError("invalid clickup data")
        credential = self._judged_credential()
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"
        headers = {
            "Authorization": credential,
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
                    req, timeout=self.config.timeout) as response:
                raw = response.read(_MAX_RESPONSE + 1)
                if len(raw) > _MAX_RESPONSE:
                    raise self._handle_error(
                        "Request error: response too large")
                response_body = raw.decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body)
                if not response_body.strip():
                    return {}
                parsed = clickup_json_loads(response_body)
                if type(parsed) is not dict:
                    raise self._handle_error(
                        "Request error: invalid response")
                return parsed
        except urllib.error.HTTPError as e:
            raw = e.read(_MAX_RESPONSE + 1)
            response_body = raw[:_MAX_RESPONSE].decode(
                "utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                hits = clickup_int_value(
                    getattr(self, "_rate_limit_hits", 0))
                self._rate_limit_hits = max(0, hits) + 1
                retry = None
                if e.headers is not None:
                    retry = e.headers.get("Retry-After")
                raise RateLimitError(
                    "Rate limited by ClickUp",
                    retry_after=crm_retry_after(retry, 60),
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid ClickUp API key",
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
